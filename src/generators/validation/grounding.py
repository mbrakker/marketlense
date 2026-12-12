from __future__ import annotations

import hashlib
import json
import re
import threading
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from copy import deepcopy
from dataclasses import asdict, replace
from typing import Any, Callable, List, Mapping, Sequence, cast

from src.contracts.claim_validation import (
    CLAIM_GROUNDING_VALIDATOR_VERSION,
    ClaimSemanticGroundingResult,
    ClaimSemanticInput,
    ClaimSemanticOutcome,
    ClaimSemanticValidationIdentity,
    ClaimValidationPackage,
    normalize_claim_classification,
    semantic_claim_disposition,
)
from src.contracts.pdf_text import PdfTextPage
from src.contracts.prompt_family_materialization import (
    PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
    PromptFamilyMaterializationRequest,
    PromptFamilyReuseRequest,
)
from src.contracts.protected_facts import (
    PROTECTED_FACT_DIMENSIONS,
    ProtectedFactComparison,
)
from src.contracts.schema_validation import SchemaValidateRequest
from src.contracts.soft_copy_claim_provenance import (
    resolve_soft_copy_public_text_partition,
    soft_copy_claim_provenance_from_payload,
    soft_copy_material_sentences,
    soft_copy_sentence_hash,
)
from src.contracts.structured_output import StructuredOutputExecutionRequest
from src.contracts.validation import (
    SOURCE_AUTHORITY_VIOLATIONS,
    ValidationIssue,
    ValidationRequest,
)
from src.generators.artifact_normalization import artifact_evidence_span_index
from src.generators.claim_validation_generator import (
    apply_retained_claim_semantic_results,
    metric_claim_text,
    retained_claim_semantic_evidence_hash,
    retained_claim_semantic_inputs,
    reuse_retained_claim_semantic_results,
    validate_retained_claims,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.report_title_resolution_generator import (
    is_generic_report_title,
    resolve_report_title,
    source_backed_title,
)
from src.generators.structured_output_execution import (
    invoke_structured_output_model,
    recovery_prompt_bundle,
)
from src.services.prompt_family_materialization_service import (
    materialize_prompt_family,
    read_reusable_prompt_family,
)
from src.services.schema_validator_service import (
    provider_output_schema,
    validate_schema,
)
from src.services.structured_output_service import execute_structured_output
from src.utils.cache_utils import sha256_json
from src.utils.editorial_identity import insight_entity_id
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event
from src.utils.quantity import extract_quantities
from src.utils.text_normalization import normalize_for_lookup, normalize_text

from .evidence import sanitize_citation_tokens
from .models import EvidenceWindow, ValidationRuntime
from .shared import (
    GROUNDING_HARD_FAILURES,
    LOGGER_NAME,
    METRIC_ATTRIBUTION_RE,
    ensure_dict,
    grounding_retrieval_mode,
    issue,
    logger,
    s,
    section_policy,
)
from .verified_facts import (
    VERIFIED_FACT_EVIDENCE_PREFIX,
    canonical_evidence_map,
    canonical_verified_evidence_packs,
    fact_for_evidence_id,
    validated_verified_facts,
    verified_facts_mode,
)

RULE_ID = "grounding"
GROUNDING_FAMILY_SCHEMA_VERSION = "1.9"
GROUNDING_OUTPUT_SCHEMA_IDENTITY = "grounding_validation_output_v7"
GROUNDING_VALIDATOR_VERSION = CLAIM_GROUNDING_VALIDATOR_VERSION
GROUNDING_MAX_CLAIMS_PER_CALL = 4
GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL = 8
VERIFIED_GROUNDING_MAX_CLAIMS_PER_CALL = 1
VERIFIED_GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL = 1
_NON_SUBSTANTIVE_GROUNDING_REASONS = frozenset(
    {
        "ok",
        "yes",
        "no",
        "true",
        "false",
        "valid",
        "invalid",
        "supported",
        "unsupported",
        "entailed",
        "contradicted",
        "not established",
        "supported by evidence",
        "supported by source evidence",
        "semantic entailed",
        "semantic contradicted",
        "semantic not established",
    }
)


def _grounding_reason_is_substantive(value: object) -> bool:
    normalized = normalize_for_lookup(value)
    return bool(normalized) and normalized not in _NON_SUBSTANTIVE_GROUNDING_REASONS


def _artifact_evidence_ids(item: object) -> list[str]:
    """Return the primary-first evidence IDs retained on one artifact row."""

    if not isinstance(item, dict):
        return []
    values: list[str] = []
    primary = s(item.get("evidence_id")).strip()
    if primary:
        values.append(primary)
    raw_ids = item.get("evidence_ids")
    if isinstance(raw_ids, list):
        values.extend(s(value).strip() for value in raw_ids)
    return list(dict.fromkeys(value for value in values if value))


def grounding_authority_policy(verified_mode: bool) -> str:
    """Describe the sole factual authority for the grounding prompt."""

    if verified_mode:
        return (
            "VERIFIED mode: use only attached canonical verified facts as factual "
            "authority; do not retrieve or reinterpret the original PDF."
        )
    return (
        "LEGACY mode: use attached evidence and corroborate chart/table associations "
        "with file_search and the original visual when supplied evidence may contain "
        "a tuple error. Bind chart/table values by visible row, callout, connector, "
        "or legend "
        "key; OCR order alone is not the tuple. Confirm label reversals visually; "
        "unreadable or ambiguous layouts are not_established."
    )


def _grounding_text_matches(expected: str, actual: str) -> bool:
    """Match provider text without treating case-only normalization as drift."""

    return expected == actual or expected.casefold() == actual.casefold()


def _grounding_batches(
    audit_payload: dict,
    semantic_inputs: Sequence[ClaimSemanticInput],
    verified_mode: bool = False,
) -> list[tuple[dict, list[ClaimSemanticInput]]]:
    """Split the canonical public inventories under the provider output ceiling."""

    max_claims_per_call = (
        VERIFIED_GROUNDING_MAX_CLAIMS_PER_CALL
        if verified_mode
        else GROUNDING_MAX_CLAIMS_PER_CALL
    )
    max_public_items_per_call = (
        VERIFIED_GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL
        if verified_mode
        else GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL
    )
    claim_entries = list(audit_payload.get("retained_claims_to_ground") or [])
    public_items = list(audit_payload.get("public_factual_items") or [])
    claim_pairs = list(zip(semantic_inputs, claim_entries, strict=True))
    claim_groups = [
        claim_pairs[index : index + max_claims_per_call]
        for index in range(0, len(claim_pairs), max_claims_per_call)
    ] or [[]]
    public_groups = [
        public_items[index : index + max_public_items_per_call]
        for index in range(0, len(public_items), max_public_items_per_call)
    ] or [[]]
    batch_count = max(len(claim_groups), len(public_groups))
    batches: list[tuple[dict, list[ClaimSemanticInput]]] = []
    canonical_verified_facts = audit_payload.get("canonical_verified_facts")
    for index in range(batch_count):
        claim_group = claim_groups[index] if index < len(claim_groups) else []
        public_group = public_groups[index] if index < len(public_groups) else []
        batch_payload: dict[str, Any] = {
            "public_factual_items": public_group,
            "retained_claims_to_ground": [
                entry for _semantic_input, entry in claim_group
            ],
        }
        if isinstance(canonical_verified_facts, dict):
            evidence_ids = [
                s(evidence_id)
                for item in public_group
                if isinstance(item, dict)
                for evidence_id in item.get("evidence_ids", [])
                if s(evidence_id).startswith(VERIFIED_FACT_EVIDENCE_PREFIX)
            ]
            evidence_ids.extend(
                s(evidence_id)
                for _semantic_input, entry in claim_group
                for evidence_id in entry.get("evidence_ids", [])
                if s(evidence_id).startswith(VERIFIED_FACT_EVIDENCE_PREFIX)
            )
            fact_ids = dict.fromkeys(
                evidence_id.removeprefix(VERIFIED_FACT_EVIDENCE_PREFIX)
                for evidence_id in evidence_ids
            )
            batch_payload["canonical_verified_facts"] = {
                fact_id: canonical_verified_facts[fact_id]
                for fact_id in fact_ids
                if fact_id in canonical_verified_facts
            }
        batches.append(
            (
                batch_payload,
                [semantic_input for semantic_input, _entry in claim_group],
            )
        )
    return batches


def _split_grounding_batch(
    batch_spec: tuple[dict, list[ClaimSemanticInput]],
) -> list[tuple[dict, list[ClaimSemanticInput]]]:
    """Split one failed batch once, preserving its canonical fact scope."""

    batch_payload, semantic_inputs = batch_spec
    claim_entries = list(batch_payload.get("retained_claims_to_ground") or [])
    public_items = list(batch_payload.get("public_factual_items") or [])
    if len(claim_entries) != len(semantic_inputs):
        return []
    if len(claim_entries) <= 1 and len(public_items) <= 1:
        return []

    claim_pairs = list(zip(semantic_inputs, claim_entries, strict=True))
    claim_midpoint = (len(claim_pairs) + 1) // 2
    public_midpoint = (len(public_items) + 1) // 2
    claim_groups = (
        [claim_pairs[:claim_midpoint], claim_pairs[claim_midpoint:]]
        if claim_pairs
        else [[], []]
    )
    public_groups = (
        [public_items[:public_midpoint], public_items[public_midpoint:]]
        if public_items
        else [[], []]
    )
    canonical_verified_facts = batch_payload.get("canonical_verified_facts")
    split_batches: list[tuple[dict, list[ClaimSemanticInput]]] = []
    for claim_group, public_group in zip(claim_groups, public_groups, strict=True):
        if not claim_group and not public_group:
            continue
        scoped_payload: dict[str, Any] = {
            "public_factual_items": public_group,
            "retained_claims_to_ground": [
                entry for _semantic_input, entry in claim_group
            ],
        }
        if isinstance(canonical_verified_facts, dict):
            evidence_ids = [
                s(evidence_id)
                for item in public_group
                if isinstance(item, dict)
                for evidence_id in item.get("evidence_ids", [])
                if s(evidence_id).startswith(VERIFIED_FACT_EVIDENCE_PREFIX)
            ]
            evidence_ids.extend(
                s(evidence_id)
                for _semantic_input, entry in claim_group
                for evidence_id in entry.get("evidence_ids", [])
                if s(evidence_id).startswith(VERIFIED_FACT_EVIDENCE_PREFIX)
            )
            fact_ids = dict.fromkeys(
                evidence_id.removeprefix(VERIFIED_FACT_EVIDENCE_PREFIX)
                for evidence_id in evidence_ids
            )
            scoped_payload["canonical_verified_facts"] = {
                fact_id: canonical_verified_facts[fact_id]
                for fact_id in fact_ids
                if fact_id in canonical_verified_facts
            }
        split_batches.append(
            (
                scoped_payload,
                [semantic_input for semantic_input, _entry in claim_group],
            )
        )
    return split_batches


def _deduplicate_verified_evidence(batch_payload: dict) -> dict:
    """Share identical evidence text while retaining every source-page reference."""

    scoped = deepcopy(batch_payload)
    for claim in scoped.get("retained_claims_to_ground", []):
        if not isinstance(claim, dict) or not isinstance(
            claim.get("retained_evidence"), list
        ):
            continue
        compact: list[Any] = []
        seen: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        for reference in claim["retained_evidence"]:
            if not isinstance(reference, dict) or set(reference) != {
                "evidence_id",
                "text_hash",
                "source_pack",
                "page",
                "text",
            }:
                compact.append(reference)
                continue
            fields = tuple(
                reference[name]
                for name in ("evidence_id", "text_hash", "source_pack", "text")
            )
            page = reference["page"]
            if not all(isinstance(value, str) and value for value in fields) or not (
                page is None or (type(page) is int and page > 0)
            ):
                compact.append(reference)
                continue
            key = cast(tuple[str, str, str, str], fields)
            prior = seen.get(key)
            if prior is None:
                prior = dict(reference)
                compact.append(prior)
                seen[key] = prior
            else:
                if "pages" not in prior:
                    prior["pages"] = [prior.pop("page")]
                prior["pages"].append(page)
        claim["retained_evidence"] = compact
    return scoped


def _grounding_batch_prompt_variables(
    grounding_batches: Sequence[tuple[dict, list[ClaimSemanticInput]]],
    *,
    evidence_texts: Sequence[str],
    authority_policy: str,
    verified_mode: bool,
) -> list[dict[str, str]]:
    """Build the scoped prompt variables shared by primary and recovery calls."""

    evidence_json = (
        "[]" if verified_mode else json.dumps(list(evidence_texts), ensure_ascii=False)
    )
    return [
        {
            "report_json": json.dumps(
                _deduplicate_verified_evidence(batch_payload)
                if verified_mode
                else batch_payload,
                ensure_ascii=False,
            ),
            "evidence_json": evidence_json,
            "authority_policy": authority_policy,
            "verified_mode": "true" if verified_mode else "",
        }
        for batch_payload, _batch_semantic_inputs in grounding_batches
    ]


_GROUNDING_NO_VIOLATION_VALUES = frozenset(
    {"none", "no_violation", "no_violation_detected"}
)


def _adapt_grounding_model_payload(
    payload: object,
    *,
    audit_payload: Mapping[str, Any],
    semantic_inputs: Sequence[ClaimSemanticInput],
    retained_item_ids: Mapping[str, str],
    expected_public_items: Sequence[Mapping[str, Any]],
    ctx,
) -> dict[str, Any]:
    """Adapt one raw provider verdict into the existing internal pair shape.

    The provider owns one semantic verdict per item.  The legacy internal
    representation still exposes ``unsupported`` for downstream consumers, so
    this boundary derives that projection only after the raw schema and exact
    inventory coverage have passed.
    """

    validate_schema(
        SchemaValidateRequest(
            schema_version="1.0",
            payload=payload,
            schema_name="grounding_validation_output",
        ),
        ctx,
    )
    if not isinstance(payload, dict):
        raise AppError(
            code="grounding_claim_check_coverage_invalid",
            message="Grounding response must be an object",
            retryable=False,
            context={"coverage_failure_category": "missing_verdict"},
        )
    checks = payload.get("checks")
    if not isinstance(checks, list):
        raise AppError(
            code="grounding_claim_check_coverage_invalid",
            message="Grounding response must contain a checks array",
            retryable=False,
            context={"coverage_failure_category": "missing_verdict"},
        )
    grounding_items = _grounding_item_inventory(audit_payload)
    expected_ids = {
        retained_item_ids[semantic_input.candidate.claim_id]
        for semantic_input in semantic_inputs
    }
    expected_ids.update(
        s(item.get("item_id"))
        for item in expected_public_items
        if isinstance(item, Mapping) and s(item.get("item_id"))
    )
    returned_ids = [
        s(item.get("item_id")) for item in checks if isinstance(item, Mapping)
    ]
    returned_id_set = {item_id for item_id in returned_ids if item_id}
    duplicate_ids = sorted(
        item_id for item_id in returned_id_set if returned_ids.count(item_id) > 1
    )
    unknown_ids = sorted(returned_id_set - expected_ids)
    missing_ids = sorted(expected_ids - returned_id_set)
    if duplicate_ids or unknown_ids or missing_ids:
        category = (
            "duplicate_verdict"
            if duplicate_ids
            else "unknown_item_id"
            if unknown_ids
            else "missing_verdict"
        )
        raise AppError(
            code="grounding_claim_check_coverage_invalid",
            message="Grounding response must contain exactly one verdict per item",
            retryable=False,
            context={
                "coverage_failure_category": category,
                "duplicate_item_ids": duplicate_ids,
                "unknown_item_ids": unknown_ids,
                "missing_claim_ids": missing_ids,
                "expected_item_count": len(expected_ids),
                "returned_check_count": len(checks),
            },
        )

    normalized_checks: list[dict[str, Any]] = []
    unsupported: list[dict[str, Any]] = []
    for raw_check in checks:
        if not isinstance(raw_check, dict):
            raise AppError(
                code="grounding_claim_check_coverage_invalid",
                message="Grounding checks must be objects",
                retryable=False,
                context={"coverage_failure_category": "incomplete_semantic_fields"},
            )
        item_id = s(raw_check.get("item_id"))
        canonical_item = grounding_items.get(item_id)
        if not canonical_item:
            raise AppError(
                code="grounding_claim_check_coverage_invalid",
                message="Grounding verdict has no canonical inventory item",
                retryable=False,
                context={
                    "coverage_failure_category": "unknown_item_id",
                    "unknown_item_ids": [item_id],
                },
            )
        outcome = normalize_entailment_outcome(s(raw_check.get("entailment_outcome")))
        raw_violation_type = s(raw_check.get("violation_type")).strip().casefold()
        if outcome == "entailed":
            if raw_violation_type not in _GROUNDING_NO_VIOLATION_VALUES:
                raise AppError(
                    code="grounding_claim_check_coverage_invalid",
                    message=(
                        "Entailed grounding verdicts require an explicit no-violation "
                        "value"
                    ),
                    retryable=False,
                    context={
                        "coverage_failure_category": "incomplete_semantic_fields",
                        "item_ids": [item_id],
                        "missing_or_invalid_fields": [f"{item_id}:violation_type"],
                    },
                )
            violation_type = "none"
        else:
            violation_type = normalize_violation_type(raw_violation_type)
            if not violation_type or violation_type == "none":
                raise AppError(
                    code="grounding_claim_check_coverage_invalid",
                    message=(
                        "Non-entailed grounding verdicts require a valid model-owned "
                        "violation type"
                    ),
                    retryable=False,
                    context={
                        "coverage_failure_category": "incomplete_semantic_fields",
                        "item_ids": [item_id],
                        "missing_or_invalid_fields": [f"{item_id}:violation_type"],
                    },
                )
        check = dict(raw_check)
        check["item_id"] = item_id
        check["section"] = s(canonical_item.get("section")) or "grounding"
        check["text"] = s(canonical_item.get("text"))
        check["evidence_ids"] = list(canonical_item.get("evidence_ids") or [])
        check["violation_type"] = violation_type
        normalized_checks.append(check)
        if outcome != "entailed":
            unsupported.append(
                {
                    "item_id": item_id,
                    "section": check["section"],
                    "text": check["text"],
                    "classification": check["classification"],
                    "entailment_outcome": outcome,
                    "violation_type": violation_type,
                    "proposition_status": check.get("proposition_status"),
                    "protected_facts": deepcopy(check.get("protected_facts")),
                    "reason": check.get("reason", ""),
                }
            )
    return {"checks": normalized_checks, "unsupported": unsupported}


def _claim_prompt_content_hashes(
    grounding_batches: Sequence[tuple[dict, list[ClaimSemanticInput]]],
    prompt_bundles: Sequence[Any],
) -> dict[str, str]:
    hashes_by_claim_id: dict[str, list[str]] = {}
    for (_batch_payload, semantic_inputs), prompt_bundle in zip(
        grounding_batches, prompt_bundles, strict=True
    ):
        for semantic_input in semantic_inputs:
            hashes_by_claim_id.setdefault(semantic_input.candidate.claim_id, []).append(
                str(prompt_bundle.prompt_content_hash or "")
            )
    return {
        claim_id: hashes[0] if len(hashes) == 1 else ""
        for claim_id, hashes in hashes_by_claim_id.items()
    }


def _prompt_bundle_execution_context(prompt_bundle: Any) -> dict[str, str]:
    """Return the execution identity actually used by one prompt bundle."""

    return {
        "prompt_content_hash": str(prompt_bundle.prompt_content_hash or ""),
        "execution_identity": str(
            prompt_bundle.execution_identity.execution_identity or ""
        ),
        "model_provider": str(prompt_bundle.execution_policy.policy.provider),
        "model_name": str(prompt_bundle.resolved_model or ""),
        "configuration_policy_identity": sha256_json(
            {
                "execution_policy_hash": prompt_bundle.execution_policy.policy_hash,
                "execution_policy": asdict(prompt_bundle.execution_policy.policy),
                "routing_policy": asdict(prompt_bundle.routing_decision),
            }
        ),
    }


def _claim_prompt_execution_contexts(
    grounding_batches: Sequence[tuple[dict, list[ClaimSemanticInput]]],
    prompt_bundles: Sequence[Any],
) -> dict[str, dict[str, str]]:
    """Bind each claim to its one current primary batch execution."""

    contexts_by_claim_id: dict[str, list[dict[str, str]]] = {}
    for (_batch_payload, semantic_inputs), prompt_bundle in zip(
        grounding_batches, prompt_bundles, strict=True
    ):
        context = _prompt_bundle_execution_context(prompt_bundle)
        for semantic_input in semantic_inputs:
            contexts_by_claim_id.setdefault(
                semantic_input.candidate.claim_id, []
            ).append(context)
    output: dict[str, dict[str, str]] = {}
    for claim_id, contexts in contexts_by_claim_id.items():
        unique_contexts = {tuple(sorted(context.items())) for context in contexts}
        if len(unique_contexts) == 1:
            output[claim_id] = dict(contexts[0])
    return output


def run_grounding_rule(runtime: ValidationRuntime) -> List[ValidationIssue]:
    verified_mode = bool(getattr(runtime.prepared, "verified_facts_mode", False))
    evidence_packs = (
        runtime.prepared.authority_evidence_packs
        if verified_mode
        else runtime.request.evidence_packs
    )
    request = (
        replace(
            runtime.request,
            evidence_packs=evidence_packs,
            source_text="",
            source_pages=[],
        )
        if verified_mode
        else runtime.request
    )
    package = validate_retained_claims(
        request.artifacts,
        evidence_packs,
        source_identity=runtime.source_id,
        verified_facts_only=verified_mode,
    )
    semantic_inputs = retained_claim_semantic_inputs(
        package,
        evidence_packs,
        source_identity=runtime.source_id,
        source_pages=request.source_pages,
    )
    runtime.retained_claim_validation = package

    def retain_claim_results(updated: ClaimValidationPackage) -> None:
        runtime.retained_claim_validation = updated

    issues = run_grounding_check(
        request=request,
        settings=runtime.settings,
        grounding_use_vector_store=runtime.prepared.grounding_use_vector_store,
        evidence_texts=runtime.prepared.evidence_texts,
        evidence_windows=runtime.prepared.evidence_windows,
        prompt_client=runtime.prompt_client,
        openai_client=runtime.openai_client,
        ctx=runtime.ctx,
        source_id=runtime.source_id,
        source_md5=str(getattr(runtime, "source_md5", "") or ""),
        vector_store_content_hash=runtime.vector_store_content_hash,
        retained_claim_package=package,
        retained_claim_inputs=semantic_inputs,
        retained_claim_validation_sink=retain_claim_results,
    )
    issues.extend(
        _deterministic_claim_validation_issues(
            runtime.retained_claim_validation or package,
            verified_mode=verified_mode,
        )
    )
    return issues


def _deterministic_claim_validation_issues(
    package: ClaimValidationPackage,
    *,
    verified_mode: bool = False,
) -> List[ValidationIssue]:
    """Expose deterministic retained-claim failures to candidate validation."""
    issues: List[ValidationIssue] = []
    verified_structural_checks = {
        "evidence_reference_completeness",
        "soft_copy_provenance_integrity",
    }
    for result in package.results:
        candidate = result.candidate
        if result.deterministic_status != "unsupported":
            continue
        for check in result.checks:
            if check.status != "failed":
                continue
            if verified_mode and check.name not in verified_structural_checks:
                continue
            rule_id = f"retained_claim.{check.name}"
            issues.append(
                ValidationIssue(
                    schema_version="1.0",
                    message=(
                        f"[{rule_id}] Retained factual claim failed deterministic "
                        f"validation: {check.reason}."
                    ),
                    severity="error",
                    affected_section=(
                        candidate.affected_section or candidate.source_family
                    ),
                    rule_id=rule_id,
                    violation_type="unsupported_factual_claim",
                    entity_id=candidate.claim_id,
                    evidence_ids=list(
                        dict.fromkeys(
                            reference.evidence_id
                            for reference in candidate.evidence_references
                            if reference.evidence_id
                        )
                    ),
                )
            )
    return issues


def _exactly_evidenced_claims(
    semantic_inputs: Sequence[ClaimSemanticInput],
    *,
    verified_mode: bool = False,
) -> set[str]:
    """Return no semantic bypasses.

    The argument remains for call-site compatibility and audit readability, but
    exact text containment is not entailment.  The existing grounding model
    must adjudicate both legacy and verified claims, including exact copies
    whose population, attribution, timeframe or causal meaning can differ.
    """

    del semantic_inputs, verified_mode
    return set()


def run_grounding_check(
    request: ValidationRequest,
    settings,
    grounding_use_vector_store: bool,
    evidence_texts: Sequence[str],
    evidence_windows: Sequence[EvidenceWindow],
    prompt_client,
    openai_client,
    ctx,
    source_id: str = "",
    source_md5: str = "",
    vector_store_content_hash: str = "",
    prompt_family_reuse_reader=read_reusable_prompt_family,
    prompt_family_materializer=materialize_prompt_family,
    retained_claim_package: ClaimValidationPackage | None = None,
    retained_claim_inputs: list[ClaimSemanticInput] | None = None,
    retained_claim_validation_sink: Callable[[ClaimValidationPackage], None]
    | None = None,
) -> List[ValidationIssue]:
    issues: List[ValidationIssue] = []
    prompt_ctx = child_context(ctx, task_id=f"{ctx.task_id}:grounding")
    prompt_namespace = "report_vs/validate/grounding"
    artifacts = request.artifacts if isinstance(request.artifacts, dict) else {}
    verified_mode = verified_facts_mode(artifacts, request.validation_mode)
    max_claims_per_call = (
        VERIFIED_GROUNDING_MAX_CLAIMS_PER_CALL
        if verified_mode
        else GROUNDING_MAX_CLAIMS_PER_CALL
    )
    max_public_items_per_call = (
        VERIFIED_GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL
        if verified_mode
        else GROUNDING_MAX_PUBLIC_ITEMS_PER_CALL
    )
    evidence_packs = request.evidence_packs
    verified_facts: dict[str, dict[str, Any]] = {}
    if verified_mode:
        grounding_use_vector_store = False
        verified_facts = validated_verified_facts(
            artifacts,
            evidence_packs,
            expected_source_identity=str(request.source_id or ""),
        )
        evidence_packs = canonical_verified_evidence_packs(verified_facts)
        request = replace(
            request,
            evidence_packs=evidence_packs,
            source_text="",
            source_pages=[],
        )
        evidence_texts = tuple(canonical_evidence_map(verified_facts).values())
    if retained_claim_package is None:
        retained_claim_package = validate_retained_claims(
            artifacts,
            evidence_packs,
            source_identity=source_id or request.source_id,
            verified_facts_only=verified_mode,
        )
    if retained_claim_inputs is None:
        retained_claim_inputs = retained_claim_semantic_inputs(
            retained_claim_package,
            evidence_packs,
            source_identity=source_id or request.source_id,
        )
    if verified_mode:
        _validate_verified_semantic_inputs(
            retained_claim_package,
            retained_claim_inputs,
            verified_facts,
            evidence_packs,
            source_identity=(source_id or request.source_id),
        )
    audit_payload = grounding_payload(
        request,
        artifacts,
        retained_claim_inputs=retained_claim_inputs,
    )
    public_item_ids = _public_item_ids(audit_payload.get("public_factual_items"))
    provenance_defects = [
        item
        for item in audit_payload.get("public_factual_items") or []
        if isinstance(item, dict) and item.get("provenance_error")
    ]
    if provenance_defects:
        for item in provenance_defects:
            issues.append(
                issue(
                    rule_id=RULE_ID,
                    message=(
                        "[public_claim|missing_material_evidence] "
                        "Verified public copy has no unambiguous atomic provenance: "
                        f"{s(item.get('text'))[:200]}"
                    ),
                    severity="error",
                    section=s(item.get("section") or "grounding"),
                    violation_type="missing_material_evidence",
                    entity_id=s(item.get("item_id")),
                )
            )
        return issues
    retained_item_ids = _retained_claim_grounding_item_ids(
        retained_claim_inputs,
        set(public_item_ids.values()),
    )
    retained_entity_ids = {
        item_id: claim_id for claim_id, item_id in retained_item_ids.items()
    }
    grounding_items_by_id = _grounding_item_inventory(audit_payload)
    grounding_item_evidence_ids = {
        item_id: list(item.get("evidence_ids") or [])
        for item_id, item in grounding_items_by_id.items()
    }
    grounding_batches = _grounding_batches(
        audit_payload, retained_claim_inputs, verified_mode=verified_mode
    )
    authority_policy = grounding_authority_policy(verified_mode)
    batch_prompt_vars = _grounding_batch_prompt_variables(
        grounding_batches,
        evidence_texts=evidence_texts,
        authority_policy=authority_policy,
        verified_mode=verified_mode,
    )

    def prepare_batch_bundle(variables: dict[str, str]):
        return prepare_prompt_bundle(
            namespace=prompt_namespace,
            policy_namespace=(
                f"{prompt_namespace}/verified" if verified_mode else None
            ),
            settings=settings,
            ctx=prompt_ctx,
            prompt_client=prompt_client,
            system_variables=variables,
            user_variables={
                key: value
                for key, value in variables.items()
                if key != "authority_policy"
            },
        )

    prompt_bundles = [
        prepare_batch_bundle(variables) for variables in batch_prompt_vars
    ]
    prompt_bundle = prompt_bundles[0]
    prompt_content_hash_by_claim_id = _claim_prompt_content_hashes(
        grounding_batches, prompt_bundles
    )
    execution_context_by_claim_id = _claim_prompt_execution_contexts(
        grounding_batches, prompt_bundles
    )
    full_grounding_batch_count = len(grounding_batches)
    configuration_policy_hash = _prompt_bundle_execution_context(prompt_bundle)[
        "configuration_policy_identity"
    ]
    retrieval_identity = sha256_json(
        {
            "use_vector_store": grounding_use_vector_store,
            "vector_store_id": request.vector_store_id or ""
            if grounding_use_vector_store
            else "",
            "vector_store_content_hash": vector_store_content_hash
            if grounding_use_vector_store
            else "",
            "retrieval_mode": grounding_retrieval_mode(grounding_use_vector_store),
        }
    )
    if retained_claim_package is None:
        retained_claim_package = validate_retained_claims(
            artifacts,
            evidence_packs,
            source_identity=source_id or request.source_id,
            verified_facts_only=verified_mode,
        )
    retained_claim_package, retained_claim_inputs, reuse_telemetry = (
        reuse_retained_claim_semantic_results(
            retained_claim_package,
            retained_claim_inputs,
            request.prior_claim_validation_package,
            expected_prior_artifact_hash=request.prior_claim_validation_artifact_hash,
            report_id=str(request.report_id),
            source_id=source_id or request.source_id,
            source_md5=source_md5,
            configuration_hash=str(ctx.configuration_hash or ""),
            policy_hash=str(ctx.policy_hash or ""),
            prompt_family=prompt_namespace,
            prompt_execution_identity=(
                prompt_bundle.execution_identity.execution_identity
            ),
            model_provider=str(prompt_bundle.execution_policy.policy.provider),
            model_name=prompt_bundle.resolved_model,
            configuration_policy_identity=configuration_policy_hash,
            retrieval_identity=retrieval_identity,
            prompt_content_hash_by_claim_id=prompt_content_hash_by_claim_id,
            execution_context_by_claim_id=execution_context_by_claim_id,
            require_matching_artifact_hash=verified_mode,
        )
    )

    def reuse_counter(name: str) -> int:
        value = reuse_telemetry.get(name, 0)
        return value if isinstance(value, int) and not isinstance(value, bool) else 0

    reused_validation_results = reuse_counter("reused_validation_results")
    if reused_validation_results:
        audit_payload = grounding_payload(
            request,
            artifacts,
            retained_claim_inputs=retained_claim_inputs,
        )
        public_item_ids = _public_item_ids(audit_payload.get("public_factual_items"))
        retained_item_ids = _retained_claim_grounding_item_ids(
            retained_claim_inputs,
            set(public_item_ids.values()),
        )
        retained_entity_ids = {
            item_id: claim_id for claim_id, item_id in retained_item_ids.items()
        }
        grounding_batches = _grounding_batches(
            audit_payload, retained_claim_inputs, verified_mode=verified_mode
        )
        batch_prompt_vars = _grounding_batch_prompt_variables(
            grounding_batches,
            evidence_texts=evidence_texts,
            authority_policy=authority_policy,
            verified_mode=verified_mode,
        )
        prompt_bundles = [
            prepare_batch_bundle(variables) for variables in batch_prompt_vars
        ]
        prompt_bundle = prompt_bundles[0]
        prompt_content_hash_by_claim_id = _claim_prompt_content_hashes(
            grounding_batches, prompt_bundles
        )
        execution_context_by_claim_id = _claim_prompt_execution_contexts(
            grounding_batches, prompt_bundles
        )
    reuse_telemetry["grounding_calls_avoided"] = max(
        0, full_grounding_batch_count - len(grounding_batches)
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="prompt_selected",
            module=LOGGER_NAME,
            fields={
                "namespace": prompt_namespace,
                "system_path": prompt_bundle.prompt_set.system.path,
                "system_sha256": prompt_bundle.prompt_set.system.sha256,
                "user_path": prompt_bundle.prompt_set.user.path,
                "user_sha256": prompt_bundle.prompt_set.user.sha256,
            },
        )
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="prompt_rendered_identity",
            module=LOGGER_NAME,
            fields={
                "prompt_content_hash": prompt_bundle.prompt_content_hash,
                "execution_identity": (
                    prompt_bundle.execution_identity.execution_identity
                ),
            },
        )
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="model_resolved",
            module=LOGGER_NAME,
            fields={
                "namespace": prompt_namespace,
                "resolved_model": prompt_bundle.resolved_model,
                "default_model": settings.openai_model,
            },
        )
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="grounding_request_config",
            module=LOGGER_NAME,
            fields={
                "model": prompt_bundle.resolved_model,
                "temperature": prompt_bundle.effective_temperature,
                "vector_store_id_present": bool(request.vector_store_id),
                "setting_enabled": bool(
                    getattr(settings, "validation_grounding_use_vector_store", False)
                ),
                "grounding_use_vector_store": grounding_use_vector_store,
                "retrieval_mode": grounding_retrieval_mode(grounding_use_vector_store),
                "seed": prompt_bundle.effective_seed,
                "execution_policy_hash": prompt_bundle.execution_policy.policy_hash,
            },
        )
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="grounding_batches_planned",
            module=LOGGER_NAME,
            fields={
                "batch_count": len(grounding_batches),
                "retained_claim_count": len(retained_claim_inputs),
                "public_item_count": len(public_item_ids),
                "max_claims_per_batch": max_claims_per_call,
                "max_public_items_per_batch": max_public_items_per_call,
                "configured_global_max_in_flight": int(
                    getattr(settings, "validation_grounding_global_max_in_flight", 1)
                ),
                "configured_global_min_interval_ms": int(
                    getattr(settings, "validation_grounding_global_min_interval_ms", 0)
                ),
            },
        )
    )
    logger.info(
        log_event(
            prompt_ctx,
            role="generator",
            event="validation_claim_reuse_decided",
            module=LOGGER_NAME,
            fields={
                "total_candidate_claims": reuse_counter("total_candidate_claims"),
                "reused_validation_results": reused_validation_results,
                "newly_validated_claims": reuse_counter("newly_validated_claims"),
                "grounding_calls_avoided": reuse_counter("grounding_calls_avoided"),
                "semantic_validation_calls_avoided": reuse_counter(
                    "semantic_validation_calls_avoided"
                ),
                "reuse_fallback_reason_counts": reuse_telemetry.get(
                    "reuse_fallback_reason_counts", {}
                ),
            },
        )
    )
    vector_provenance_verified = not grounding_use_vector_store or bool(
        str(vector_store_content_hash or "").strip()
    )
    relevant_input_identity: dict[str, Any] = {
        "grounding_payload": audit_payload,
        "evidence_texts": list(evidence_texts),
        "vector_store_id": request.vector_store_id or "",
        "vector_store_content_hash": vector_store_content_hash,
        "retrieval_mode": grounding_retrieval_mode(grounding_use_vector_store),
        "authority_mode": "verified_facts" if verified_mode else "legacy",
        "authority_policy": authority_policy,
        "batch_policy": {
            "schema_version": "1.0",
            "max_claims_per_call": max_claims_per_call,
            "max_public_items_per_call": max_public_items_per_call,
        },
    }
    if verified_mode:
        relevant_input_identity["evidence_context_scope"] = "linked_batch_v1"
    relevant_input_hash = sha256_json(relevant_input_identity)
    try:
        output_schema = provider_output_schema("grounding_validation_output")
        _validate_semantic_input_identities(retained_claim_inputs)

        def validate_grounding_payload(
            payload: object,
            expected_inputs: Sequence[ClaimSemanticInput] | None = None,
            expected_public_items: Sequence[Mapping[str, Any]] | None = None,
            *,
            ctx=prompt_ctx,
            diagnostic_phase: str = "aggregate",
            diagnostic_batch_index: int | None = None,
            diagnostic_prompt_bundle=None,
        ) -> None:
            public_items_for_validation = (
                audit_payload.get("public_factual_items", [])
                if expected_public_items is None
                else expected_public_items
            )
            _validate_grounding_check_coverage(
                payload,
                retained_claim_inputs if expected_inputs is None else expected_inputs,
                retained_item_ids,
                tuple(
                    s(item.get("item_id"))
                    for item in public_items_for_validation
                    if isinstance(item, dict)
                ),
                expected_public_items=public_items_for_validation,
                require_public_coverage=True,
                diagnostic_context={
                    "phase": diagnostic_phase,
                    "batch_index": diagnostic_batch_index,
                    "schema_identity": GROUNDING_OUTPUT_SCHEMA_IDENTITY,
                    "prompt_content_hash": str(
                        getattr(
                            diagnostic_prompt_bundle or prompt_bundle,
                            "prompt_content_hash",
                            "",
                        )
                        or ""
                    ),
                    "execution_identity": str(
                        getattr(
                            getattr(
                                diagnostic_prompt_bundle or prompt_bundle,
                                "execution_identity",
                                None,
                            ),
                            "execution_identity",
                            "",
                        )
                        or ""
                    ),
                    "relevant_input_hash": relevant_input_hash,
                },
            )

        reused_payload = None
        if source_id and vector_provenance_verified:
            reuse = prompt_family_reuse_reader(
                PromptFamilyReuseRequest(
                    schema_version=PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                    db_path=settings.reports_db,
                    output_dir=settings.output_dir,
                    report_id=str(request.report_id),
                    report_slug=request.report_name or str(request.report_id),
                    source_id=source_id,
                    family_id=prompt_namespace,
                    family_schema_version=GROUNDING_FAMILY_SCHEMA_VERSION,
                    processing_version="validation_rule_v8",
                    prompt_content_hash=prompt_bundle.prompt_content_hash,
                    execution_identity=prompt_bundle.execution_identity.execution_identity,
                    model_provider=str(prompt_bundle.execution_policy.policy.provider),
                    model_name=prompt_bundle.resolved_model,
                    model_policy_namespace="report_vs",
                    routing_policy_version=prompt_bundle.execution_policy.policy_hash,
                    validator_version=GROUNDING_VALIDATOR_VERSION,
                    relevant_input_hash=relevant_input_hash,
                    configuration_policy_hash=configuration_policy_hash,
                ),
                prompt_ctx,
            )
            if reuse.reusable:
                candidate_payload = dict(reuse.output_payload)
                try:
                    validate_grounding_payload(candidate_payload)
                except AppError as exc:
                    logger.info(
                        log_event(
                            prompt_ctx,
                            role="generator",
                            event="grounding_prompt_family_reuse_rejected",
                            module=LOGGER_NAME,
                            fields={"family_id": prompt_namespace, "reason": exc.code},
                        )
                    )
                else:
                    reused_payload = candidate_payload
                    logger.info(
                        log_event(
                            prompt_ctx,
                            role="generator",
                            event="grounding_prompt_family_reused",
                            module=LOGGER_NAME,
                            fields={
                                "family_id": prompt_namespace,
                                "reason": reuse.reason,
                            },
                        )
                    )
        recovery_attempted = False
        if reused_payload is None:
            response_payload: dict[str, Any] = {"unsupported": [], "checks": []}
            batch_jobs = [
                (batch_index, batch_spec, batch_vars, batch_bundle)
                for batch_index, (batch_spec, batch_vars, batch_bundle) in enumerate(
                    zip(
                        grounding_batches,
                        batch_prompt_vars,
                        prompt_bundles,
                        strict=True,
                    ),
                    start=1,
                )
            ]
            configured_limit = max(
                1,
                int(
                    getattr(
                        settings,
                        "validation_grounding_global_max_in_flight",
                        1,
                    )
                ),
            )
            max_workers = min(configured_limit, len(batch_jobs))
            batch_failure_event = threading.Event()
            batch_failure_lock = threading.Lock()

            def _execute_batch(
                batch_index: int,
                batch_spec: tuple[dict, list[ClaimSemanticInput]],
                batch_vars: dict[str, str],
                batch_bundle,
                *,
                stage_suffix: str = "",
            ) -> tuple[int, Any, bool, dict[str, dict[str, str]]]:
                _batch_payload, batch_semantic_inputs = batch_spec
                stage_token = f"{batch_index:02d}{stage_suffix}"
                batch_task_id = f"{prompt_ctx.task_id}:batch:{stage_token}:grounding"
                batch_ctx = child_context(
                    prompt_ctx,
                    task_id=batch_task_id,
                )
                batch_recovery_attempted = False
                last_call_bundle = batch_bundle

                def call_model(
                    mode: str,
                    original_response: str,
                    schema_errors: str,
                    *,
                    variables=batch_vars,
                    base_bundle=batch_bundle,
                    call_index=stage_token,
                ):
                    nonlocal batch_recovery_attempted, last_call_bundle
                    if mode != "primary":
                        batch_recovery_attempted = True
                    bundle = base_bundle
                    if mode != "primary":
                        bundle = recovery_prompt_bundle(
                            mode=mode,
                            artifact_family="validation_grounding",
                            schema_errors=schema_errors,
                            original_response=original_response,
                            output_schema=output_schema,
                            source_evidence={
                                "report_json": variables["report_json"],
                                "evidence_json": variables["evidence_json"],
                                "authority_policy": variables["authority_policy"],
                            },
                            settings=settings,
                            ctx=batch_ctx,
                            prompt_client=prompt_client,
                            grounding_authority_instructions=base_bundle.system_prompt,
                            policy_namespace=(
                                f"{prompt_namespace}/verified"
                                if verified_mode
                                else None
                            ),
                            vector_store_id=(
                                request.vector_store_id
                                if grounding_use_vector_store
                                else None
                            ),
                        )
                    last_call_bundle = bundle
                    return invoke_structured_output_model(
                        openai_client=openai_client,
                        prompt_bundle=bundle,
                        settings=settings,
                        ctx=batch_ctx,
                        vector_store_id=(
                            request.vector_store_id
                            if grounding_use_vector_store
                            else None
                        ),
                        report_id=str(request.report_id),
                        artifact_family="validation_grounding",
                        stage=(f"validation_grounding_batch_{call_index}_{mode}"),
                        publisher_name=request.publisher_name,
                        report_name=request.report_name,
                        source_url=request.source_url,
                        output_schema=output_schema,
                        output_schema_identity=GROUNDING_OUTPUT_SCHEMA_IDENTITY,
                        repair_attempt={
                            "primary": 0,
                            "model_repair": 1,
                            "regeneration": 2,
                        }[mode],
                    )

                def validate_recovery_payload(payload: Any) -> None:
                    validate_grounding_payload(
                        payload,
                        batch_semantic_inputs,
                        batch_spec[0].get("public_factual_items") or [],
                        ctx=batch_ctx,
                        diagnostic_phase="batch",
                        diagnostic_batch_index=batch_index,
                        diagnostic_prompt_bundle=last_call_bundle,
                    )

                def normalize_batch_payload(payload: Any) -> dict[str, Any]:
                    try:
                        return _adapt_grounding_model_payload(
                            payload,
                            audit_payload=batch_spec[0],
                            semantic_inputs=batch_semantic_inputs,
                            retained_item_ids=retained_item_ids,
                            expected_public_items=(
                                batch_spec[0].get("public_factual_items") or []
                            ),
                            ctx=batch_ctx,
                        )
                    except AppError as exc:
                        error_context = (
                            exc.context if isinstance(exc.context, dict) else {}
                        )
                        error_context.setdefault(
                            "expected_claim_count", len(batch_semantic_inputs)
                        )
                        error_context.setdefault(
                            "expected_public_item_count",
                            len(batch_spec[0].get("public_factual_items") or []),
                        )
                        error_context.setdefault("phase", "batch")
                        error_context.setdefault("batch_index", batch_index)
                        exc.context = error_context
                        raise

                recovery = execute_structured_output(
                    StructuredOutputExecutionRequest(
                        schema_version="1.0",
                        report_id=str(request.report_id),
                        artifact_family="validation_grounding",
                        schema_name="grounding_validation_output",
                        model=batch_bundle.resolved_model,
                        workflow="report_analysis",
                        prompt_family=batch_bundle.routing_decision.namespace,
                        terminal_failure_code="validation_grounding_invalid_json",
                    ),
                    batch_ctx,
                    call_model=call_model,
                    normalize_payload=normalize_batch_payload,
                    validate_payload=validate_recovery_payload,
                    is_substantive=lambda payload: (
                        isinstance(payload, dict)
                        and isinstance(payload.get("checks"), list)
                    ),
                    model_pricing=settings.model_pricing,
                )
                execution_context = _prompt_bundle_execution_context(last_call_bundle)

                return (
                    batch_index,
                    recovery.payload,
                    batch_recovery_attempted,
                    {
                        semantic_input.candidate.claim_id: execution_context
                        for semantic_input in batch_semantic_inputs
                    },
                )

            def execute_batch(
                batch_index: int,
                batch_spec: tuple[dict, list[ClaimSemanticInput]],
                batch_vars: dict[str, str],
                batch_bundle,
                *,
                stage_suffix: str = "",
            ) -> tuple[int, Any, bool, dict[str, dict[str, str]]]:
                try:
                    return _execute_batch(
                        batch_index,
                        batch_spec,
                        batch_vars,
                        batch_bundle,
                        stage_suffix=stage_suffix,
                    )
                except AppError as exc:
                    error_context = exc.context if isinstance(exc.context, dict) else {}
                    is_coverage_failure = bool(
                        error_context.get("coverage_failure_category")
                        or error_context.get("original_error_class")
                        == "grounding_claim_check_coverage_invalid"
                        or error_context.get("error_class")
                        == "grounding_claim_check_coverage_invalid"
                    )
                    split_specs = (
                        _split_grounding_batch(batch_spec)
                        if is_coverage_failure
                        else []
                    )
                    if split_specs:
                        split_results: list[
                            tuple[Any, bool, dict[str, dict[str, str]]]
                        ] = []
                        for split_index, split_spec in enumerate(split_specs, start=1):
                            split_vars = _grounding_batch_prompt_variables(
                                [split_spec],
                                evidence_texts=evidence_texts,
                                authority_policy=authority_policy,
                                verified_mode=verified_mode,
                            )[0]
                            split_bundle = prepare_batch_bundle(split_vars)
                            (
                                _split_index,
                                split_payload,
                                split_recovered,
                                split_execution_context,
                            ) = execute_batch(
                                batch_index,
                                split_spec,
                                split_vars,
                                split_bundle,
                                stage_suffix=(f"{stage_suffix}_split{split_index}"),
                            )
                            split_results.append(
                                (
                                    split_payload,
                                    split_recovered,
                                    split_execution_context,
                                )
                            )
                        merged_payload: dict[str, list[Any]] = {
                            "unsupported": [],
                            "checks": [],
                        }
                        merged_execution_context: dict[str, dict[str, str]] = {}
                        for (
                            split_payload,
                            _split_recovered,
                            split_execution_context,
                        ) in split_results:
                            merged_payload["unsupported"].extend(
                                split_payload.get("unsupported") or []
                            )
                            merged_payload["checks"].extend(
                                split_payload.get("checks") or []
                            )
                            merged_execution_context.update(split_execution_context)
                        return (
                            batch_index,
                            merged_payload,
                            True,
                            merged_execution_context,
                        )
                    with batch_failure_lock:
                        batch_failure_event.set()
                    raise
                except Exception:
                    with batch_failure_lock:
                        batch_failure_event.set()
                    raise

            def annotate_batch_failure(
                batch_index: int,
                batch_spec: tuple[dict, list[ClaimSemanticInput]],
                exc: Exception,
            ) -> None:
                if not isinstance(exc, AppError):
                    return
                batch_payload, semantic_inputs = batch_spec
                context = exc.context if isinstance(exc.context, dict) else {}
                context.setdefault("batch_index", batch_index)
                context.setdefault(
                    "batch_input_fingerprint",
                    sha256_json(
                        {
                            "claim_ids": [
                                semantic_input.candidate.claim_id
                                for semantic_input in semantic_inputs
                            ],
                            "public_item_ids": [
                                s(item.get("item_id"))
                                for item in batch_payload.get(
                                    "public_factual_items", []
                                )
                                if isinstance(item, dict)
                            ],
                            "canonical_fact_ids": sorted(
                                batch_payload.get("canonical_verified_facts", {})
                            )
                            if isinstance(
                                batch_payload.get("canonical_verified_facts"), dict
                            )
                            else [],
                        }
                    ),
                )
                context.setdefault("source_identity", source_id or request.source_id)
                if source_md5:
                    context.setdefault("source_md5", source_md5)
                exc.context = context

            batch_results: dict[int, tuple[Any, bool, dict[str, dict[str, str]]]] = {}
            batch_failures: list[tuple[int, Exception]] = []
            next_batch = 0
            pending: dict[Future, int] = {}
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                while next_batch < max_workers:
                    with batch_failure_lock:
                        if batch_failure_event.is_set():
                            break
                        batch_index, batch_spec, batch_vars, batch_bundle = batch_jobs[
                            next_batch
                        ]
                        pending[
                            executor.submit(
                                execute_batch,
                                batch_index,
                                batch_spec,
                                batch_vars,
                                batch_bundle,
                            )
                        ] = batch_index
                        next_batch += 1

                while pending:
                    completed, _not_completed = wait(
                        pending, return_when=FIRST_COMPLETED
                    )
                    for future in sorted(completed, key=pending.__getitem__):
                        batch_index = pending.pop(future)
                        try:
                            (
                                _index,
                                payload,
                                batch_recovery_attempted,
                                batch_execution_context,
                            ) = future.result()
                        except Exception as exc:
                            annotate_batch_failure(
                                batch_index,
                                batch_jobs[batch_index - 1][1],
                                exc,
                            )
                            batch_failures.append((batch_index, exc))
                        else:
                            batch_results[batch_index] = (
                                payload,
                                batch_recovery_attempted,
                                batch_execution_context,
                            )

                    if batch_failures:
                        for future, batch_index in sorted(
                            pending.items(), key=lambda item: item[1]
                        ):
                            if future.cancel():
                                continue
                            try:
                                (
                                    _index,
                                    payload,
                                    batch_recovery_attempted,
                                    batch_execution_context,
                                ) = future.result()
                            except Exception as exc:
                                annotate_batch_failure(
                                    batch_index,
                                    batch_jobs[batch_index - 1][1],
                                    exc,
                                )
                                batch_failures.append((batch_index, exc))
                            else:
                                batch_results[batch_index] = (
                                    payload,
                                    batch_recovery_attempted,
                                    batch_execution_context,
                                )
                        pending.clear()
                        _failure_index, failure = min(
                            batch_failures, key=lambda item: item[0]
                        )
                        if isinstance(failure, AppError):
                            failure_context = (
                                failure.context
                                if isinstance(failure.context, dict)
                                else {}
                            )
                            failure_context["successful_sibling_batch_count"] = len(
                                batch_results
                            )
                            failure_context["failed_batch_count"] = len(batch_failures)
                            failure.context = failure_context
                        raise failure

                    while next_batch < len(batch_jobs) and len(pending) < max_workers:
                        with batch_failure_lock:
                            if batch_failure_event.is_set():
                                break
                            batch_index, batch_spec, batch_vars, batch_bundle = (
                                batch_jobs[next_batch]
                            )
                            pending[
                                executor.submit(
                                    execute_batch,
                                    batch_index,
                                    batch_spec,
                                    batch_vars,
                                    batch_bundle,
                                )
                            ] = batch_index
                            next_batch += 1

            response_execution_context_by_claim_id: dict[str, dict[str, str]] = {}
            for batch_index in sorted(batch_results):
                (
                    payload,
                    batch_recovery_attempted,
                    batch_execution_context,
                ) = batch_results[batch_index]
                recovery_attempted = recovery_attempted or batch_recovery_attempted
                response_payload["unsupported"].extend(payload.get("unsupported") or [])
                response_payload["checks"].extend(payload.get("checks") or [])
                response_execution_context_by_claim_id.update(batch_execution_context)
            validate_grounding_payload(response_payload)
        else:
            response_payload = reused_payload
            response_execution_context_by_claim_id = dict(execution_context_by_claim_id)
        unsupported: list[Any] = response_payload.get("unsupported") or []
        checks: list[Any] = response_payload.get("checks") or []
        if (
            reused_payload is None
            and source_id
            and vector_provenance_verified
            and not recovery_attempted
        ):
            prompt_family_materializer(
                PromptFamilyMaterializationRequest(
                    schema_version=PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                    db_path=settings.reports_db,
                    output_dir=settings.output_dir,
                    report_id=str(request.report_id),
                    report_slug=request.report_name or str(request.report_id),
                    source_id=source_id,
                    family_id=prompt_namespace,
                    family_schema_version=GROUNDING_FAMILY_SCHEMA_VERSION,
                    processing_version="validation_rule_v8",
                    output_payload=response_payload,
                    system_prompt_hash=prompt_bundle.prompt_set.system.sha256,
                    user_prompt_hash=prompt_bundle.prompt_set.user.sha256,
                    prompt_content_hash=prompt_bundle.prompt_content_hash,
                    prompt_dependency_manifest=asdict(
                        prompt_bundle.dependency_manifest
                    ),
                    execution_identity=prompt_bundle.execution_identity.execution_identity,
                    execution_identity_manifest=asdict(
                        prompt_bundle.execution_identity
                    ),
                    prompt_policy_version=prompt_bundle.prompt_content_hash,
                    model_name=prompt_bundle.resolved_model,
                    model_provider=str(prompt_bundle.execution_policy.policy.provider),
                    model_policy_namespace="report_vs",
                    routing_policy_version=prompt_bundle.execution_policy.policy_hash,
                    relevant_input_hash=relevant_input_hash,
                    configuration_policy_hash=configuration_policy_hash,
                    validator_version=GROUNDING_VALIDATOR_VERSION,
                    validation_status="pass",
                ),
                prompt_ctx,
            )
        semantic_results = _retained_claim_semantic_results(
            {"checks": checks, "unsupported": unsupported},
            retained_claim_inputs,
            unsupported=unsupported,
            retained_item_ids=retained_item_ids,
            source_identity=source_id or request.source_id,
            prompt_family=prompt_namespace,
            execution_identity=prompt_bundle.execution_identity.execution_identity,
            validator_version=GROUNDING_VALIDATOR_VERSION,
            model_provider=str(prompt_bundle.execution_policy.policy.provider),
            model_name=prompt_bundle.resolved_model,
            configuration_policy_identity=configuration_policy_hash,
            relevant_input_hash=relevant_input_hash,
            retrieval_identity=retrieval_identity,
            prompt_content_hash_by_claim_id=prompt_content_hash_by_claim_id,
            execution_context_by_claim_id=response_execution_context_by_claim_id,
        )
        updated_claim_package = apply_retained_claim_semantic_results(
            retained_claim_package,
            retained_claim_inputs,
            semantic_results,
        )
        blocking_retained_claim_ids = {
            result.candidate.claim_id
            for result in updated_claim_package.results
            if result.candidate.factual
            and result.semantic_validator_used
            and result.status in {"unresolved", "unsupported"}
        }
        if retained_claim_validation_sink is not None:
            retained_claim_validation_sink(updated_claim_package)
        logger.info(
            log_event(
                prompt_ctx,
                role="generator",
                event="grounding_response",
                module=LOGGER_NAME,
                fields={
                    "has_json": True,
                    "unsupported_count": len(unsupported)
                    if isinstance(unsupported, list)
                    else 0,
                },
            )
        )
        unsupported_item_ids = {
            s(entry.get("item_id"))
            for entry in unsupported
            if isinstance(entry, dict) and s(entry.get("item_id"))
        }
        public_items_by_id = {
            s(item.get("item_id")): item
            for item in audit_payload.get("public_factual_items") or []
            if isinstance(item, dict) and s(item.get("item_id"))
        }
        failed_check_item_ids: set[str] = set()
        if isinstance(checks, list):
            for entry in checks:
                if not isinstance(entry, dict):
                    continue
                item_id = s(entry.get("item_id"))
                canonical_item = grounding_items_by_id.get(item_id, {})
                section = (
                    s(canonical_item.get("section"))
                    or s(entry.get("section"))
                    or "grounding"
                )
                comparison = ProtectedFactComparison.from_payload(
                    entry.get("protected_facts"),
                    proposition_status=s(entry.get("proposition_status")),
                )
                outcome = normalize_entailment_outcome(
                    s(entry.get("entailment_outcome"))
                )
                classification = normalize_claim_classification(
                    s(entry.get("classification"))
                )
                if not classification or not outcome:
                    raise AppError(
                        code="grounding_claim_verdict_incomplete",
                        message=(
                            "Grounding check lacks model-owned classification or "
                            "entailment outcome"
                        ),
                        retryable=False,
                        context={"item_id": s(entry.get("item_id"))},
                    )
                public_item = public_items_by_id.get(item_id)
                if (
                    verified_mode
                    and public_item is not None
                    and classification == "factual_claim"
                    and outcome == "entailed"
                    and not public_item.get("evidence_ids")
                ):
                    text = s(entry.get("text"))
                    issues.append(
                        issue(
                            rule_id=RULE_ID,
                            message=(
                                "[factual_claim|missing_material_evidence] "
                                "Factual public copy has no retained evidence ID: "
                                f"{text[:200]}"
                            ),
                            severity="error",
                            section=section,
                            violation_type="missing_material_evidence",
                            entity_id=retained_entity_ids.get(item_id, item_id)
                            if canonical_item
                            else _public_item_id_for_failure(
                                section, text, public_item_ids
                            ),
                            evidence_ids=canonical_item.get("evidence_ids", ()),
                            classification=classification,
                            entailment_outcome=outcome,
                        )
                    )
                    failed_check_item_ids.add(item_id)
                    continue
                if outcome != "entailed" and item_id in unsupported_item_ids:
                    continue
                model_violation_type = normalize_violation_type(
                    s(entry.get("violation_type") or entry.get("failure_type"))
                )
                disposition = semantic_claim_disposition(
                    classification=classification,
                    outcome=outcome,
                    violation_type=model_violation_type,
                    protected_facts=comparison,
                )
                incompatible_dimensions = comparison.incompatible_dimensions
                if outcome == "entailed" and disposition in {
                    "supported",
                    "not_applicable",
                }:
                    continue
                text = s(entry.get("text"))
                unresolved = (
                    outcome == "not_established"
                    and comparison.proposition_status != "incompatible"
                    and not incompatible_dimensions
                )
                violation_type = (
                    model_violation_type
                    if model_violation_type in SOURCE_AUTHORITY_VIOLATIONS
                    else "not_established"
                    if unresolved
                    else model_violation_type
                    if model_violation_type
                    else "contradicted"
                    if incompatible_dimensions or outcome == "contradicted"
                    else "unsupported_factual_claim"
                )
                dimension_text = (
                    f" Protected dimensions: {', '.join(incompatible_dimensions)}."
                    if incompatible_dimensions
                    else ""
                )
                reason = s(entry.get("reason") or "Unsupported factual claim")
                entity_id = (
                    retained_entity_ids.get(item_id, item_id)
                    if canonical_item
                    else _public_item_id_for_failure(section, text, public_item_ids)
                )
                issues.append(
                    issue(
                        rule_id=RULE_ID,
                        message=(
                            f"[{normalize_claim_classification(s(entry.get('classification')))}|"
                            f"{violation_type}]"
                            f" {reason}.{dimension_text}: {text[:200]}"
                        ),
                        severity="error"
                        if verified_mode
                        and retained_entity_ids.get(item_id)
                        in blocking_retained_claim_ids
                        else grounding_issue_severity(
                            section_policy_value=section_policy(section),
                            classification=classification or "factual_claim",
                            violation_type=violation_type,
                            text=text,
                        ),
                        section=section,
                        violation_type=violation_type,
                        entity_id=entity_id,
                        evidence_ids=canonical_item.get("evidence_ids", ()),
                        classification=classification,
                        entailment_outcome=outcome,
                    )
                )
                failed_check_item_ids.add(item_id)
        if isinstance(unsupported, list):
            for entry in unsupported:
                if not isinstance(entry, dict):
                    continue
                item_id = s(entry.get("item_id"))
                if item_id in failed_check_item_ids:
                    continue
                canonical_item = grounding_items_by_id.get(item_id, {})
                text = s(entry.get("text"))
                section = (
                    s(canonical_item.get("section"))
                    or s(entry.get("section"))
                    or "grounding"
                )
                reason = s(entry.get("reason") or "Unsupported sentence")
                current_policy = section_policy(section)
                comparison = ProtectedFactComparison.from_payload(
                    entry.get("protected_facts"),
                    proposition_status=s(entry.get("proposition_status")),
                )
                classification = normalize_claim_classification(
                    s(entry.get("classification"))
                )
                if not classification:
                    # A provider omission is not a licence to infer a softer
                    # editorial class from wording.  Treat it conservatively as
                    # factual and fail closed below.
                    classification = "factual_claim"
                entailment_outcome = normalize_entailment_outcome(
                    s(entry.get("entailment_outcome"))
                )
                violation_type = normalize_violation_type(
                    s(entry.get("violation_type") or entry.get("failure_type"))
                )
                if (
                    not classification
                    or entailment_outcome
                    not in {
                        "contradicted",
                        "not_established",
                    }
                    or not violation_type
                ):
                    raise AppError(
                        code="grounding_claim_verdict_incomplete",
                        message=(
                            "Unsupported grounding verdict lacks model-owned "
                            "classification or violation type"
                        ),
                        retryable=False,
                        context={"item_id": s(entry.get("item_id"))},
                    )
                if (
                    entailment_outcome == "contradicted"
                    and violation_type not in SOURCE_AUTHORITY_VIOLATIONS
                ):
                    violation_type = "contradicted"
                elif (
                    entailment_outcome == "not_established"
                    and classification == "factual_claim"
                    and violation_type in {"", "unsupported_factual_claim"}
                ):
                    violation_type = "not_established"
                dimension_text = (
                    " Protected dimensions: "
                    f"{', '.join(comparison.incompatible_dimensions)}."
                    if comparison.incompatible_dimensions
                    else ""
                )
                severity = grounding_issue_severity(
                    section_policy_value=current_policy,
                    classification=classification,
                    violation_type=violation_type,
                    text=text,
                )
                if (
                    verified_mode
                    and retained_entity_ids.get(item_id) in blocking_retained_claim_ids
                ):
                    severity = "error"
                if severity == "pass":
                    continue
                if text:
                    entity_id = (
                        retained_entity_ids.get(item_id, item_id)
                        if canonical_item
                        else _public_item_id_for_failure(section, text, public_item_ids)
                    )
                    issues.append(
                        issue(
                            rule_id=RULE_ID,
                            message=(
                                f"[{classification}|{violation_type}] "
                                f"{reason}.{dimension_text}: {text[:200]}"
                            ),
                            severity=severity,
                            section=section,
                            violation_type=violation_type,
                            entity_id=entity_id,
                            evidence_ids=canonical_item.get("evidence_ids", ()),
                            classification=classification,
                            entailment_outcome=entailment_outcome,
                        )
                    )
    except AppError as exc:
        if exc.retryable:
            logger.info(
                log_event(
                    prompt_ctx,
                    role="generator",
                    event="grounding_retryable_error_propagated",
                    module=LOGGER_NAME,
                    fields={
                        "code": exc.code,
                        "error_class": type(exc.cause or exc).__name__,
                    },
                )
            )
            raise
        error_context = exc.context if isinstance(exc.context, dict) else {}
        inner_error_class = s(error_context.get("error_class"))
        failure_message = f"Grounding check failed ({exc.code})."
        if inner_error_class:
            failure_message += f" (cause: {inner_error_class})"
        diagnostic_parts: list[str] = []
        coverage_category = s(error_context.get("coverage_failure_category"))
        if coverage_category:
            diagnostic_parts.append(f"coverage={coverage_category}")
        batch_index_value: object = error_context.get("batch_index")
        if isinstance(batch_index_value, int) and not isinstance(
            batch_index_value, bool
        ):
            diagnostic_parts.append(f"batch={batch_index_value}")
        for key in (
            "missing_claim_ids",
            "missing_or_ambiguous_public_item_ids",
            "unknown_item_ids",
            "duplicate_item_ids",
            "incomplete_verdict_ids",
            "missing_or_invalid_fields",
            "protected_dimensions",
        ):
            values = error_context.get(key)
            if not isinstance(values, list):
                continue
            bounded_ids = [s(value).strip() for value in values if s(value).strip()]
            if bounded_ids:
                diagnostic_parts.append(
                    f"{key}={','.join(bounded_ids[:8])}"
                    + (",..." if len(bounded_ids) > 8 else "")
                )
        for key in (
            "phase",
            "schema_identity",
            "prompt_content_hash",
            "execution_identity",
            "relevant_input_hash",
            "batch_input_fingerprint",
        ):
            value = s(error_context.get(key)).strip()
            if value:
                diagnostic_parts.append(f"{key}={value[:128]}")
        for key in (
            "expected_claim_count",
            "returned_check_count",
            "expected_public_item_count",
            "returned_unsupported_count",
        ):
            count_value: object = error_context.get(key)
            if isinstance(count_value, int) and not isinstance(count_value, bool):
                diagnostic_parts.append(f"{key}={count_value}")
        if diagnostic_parts:
            failure_message += " [" + "; ".join(diagnostic_parts) + "]"
        failure_item_ids = {
            s(item_id)
            for key in (
                "missing_or_ambiguous_public_item_ids",
                "unknown_item_ids",
                "item_ids",
                "incomplete_verdict_ids",
            )
            for item_id in error_context.get(key, [])
            if s(item_id) in grounding_item_evidence_ids
        }
        failure_evidence_ids = list(
            dict.fromkeys(
                evidence_id
                for item_id in sorted(failure_item_ids)
                for evidence_id in grounding_item_evidence_ids[item_id]
            )
        )
        logger.info(
            log_event(
                prompt_ctx,
                role="generator",
                event="grounding_failed",
                module=LOGGER_NAME,
                fields={
                    "code": exc.code,
                    "inner_error_class": inner_error_class,
                    "repair_attempt": error_context.get("repair_attempt", 0),
                    "batch_index": error_context.get("batch_index", 0),
                    "batch_input_fingerprint": error_context.get(
                        "batch_input_fingerprint", ""
                    ),
                    "source_identity": error_context.get(
                        "source_identity", source_id or request.source_id
                    ),
                    "source_md5_present": bool(error_context.get("source_md5")),
                    "coverage_failure_category": error_context.get(
                        "coverage_failure_category", ""
                    ),
                    "returned_check_count": len(
                        error_context.get("returned_check_ids", [])
                    ),
                    "returned_unsupported_count": len(
                        error_context.get("returned_unsupported_item_ids", [])
                    ),
                    "missing_claim_count": error_context.get("missing_claim_count", 0),
                    "missing_or_ambiguous_public_item_count": error_context.get(
                        "missing_or_ambiguous_public_item_count", 0
                    ),
                },
            )
        )
        issues.append(
            issue(
                rule_id=RULE_ID,
                message=failure_message,
                severity=(
                    "error"
                    if verified_mode
                    else (
                        "warning" if request.deterministic_grounding_passed else "error"
                    )
                ),
                section="grounding",
                violation_type=exc.code,
                evidence_ids=failure_evidence_ids,
            )
        )
    return issues


def _validate_semantic_input_identities(
    semantic_inputs: Sequence[ClaimSemanticInput],
) -> None:
    """Reject claim IDs that name conflicting semantic grounding inputs."""

    identities: dict[str, tuple[object, ...]] = {}
    for semantic_input in semantic_inputs:
        candidate = semantic_input.candidate
        identity = (
            candidate.source_family,
            candidate.text,
            candidate.text_hash,
            candidate.kind,
            candidate.factual,
            tuple(candidate.evidence_references),
            semantic_input.evidence_hash,
            semantic_input.source_identity,
        )
        prior = identities.get(candidate.claim_id)
        if prior is not None and prior != identity:
            raise AppError(
                code="grounding_claim_identity_ambiguous",
                message=("A retained claim ID refers to conflicting text or evidence"),
                retryable=False,
                context={"missing_claim_ids": [candidate.claim_id]},
            )
        identities[candidate.claim_id] = identity


def _validate_verified_semantic_inputs(
    package: ClaimValidationPackage,
    semantic_inputs: Sequence[ClaimSemanticInput],
    facts: Mapping[str, Mapping[str, Any]],
    evidence_packs: dict,
    *,
    source_identity: str,
) -> None:
    """Bind supplied semantic inputs to the current verified-fact snapshot."""

    expected_source_identity = next(
        (
            str(fact.get("source_identity") or "").strip()
            for fact in facts.values()
            if str(fact.get("source_identity") or "").strip()
        ),
        "",
    )
    if (
        source_identity
        and expected_source_identity
        and source_identity.casefold() != expected_source_identity.casefold()
    ):
        raise AppError(
            code="grounding_verified_semantic_input_invalid",
            message="Verified semantic inputs use a conflicting source identity",
            retryable=False,
        )

    candidates_by_id: dict[str, list[Any]] = {}
    for result in package.results:
        candidates_by_id.setdefault(result.candidate.claim_id, []).append(
            result.candidate
        )

    canonical_evidence_texts = canonical_evidence_map(facts)

    expected_inputs: list[tuple[Any, tuple[str, ...], str, str]] = []
    for result in package.results:
        candidate = result.candidate
        if result.deterministic_status != "unresolved" or (
            not candidate.evidence_references and not candidate.allow_unbound_evidence
        ):
            continue
        evidence_texts = tuple(
            canonical_evidence_texts.get(reference.evidence_id, "")
            for reference in candidate.evidence_references
        )
        if not all(evidence_texts):
            continue
        evidence_hash = retained_claim_semantic_evidence_hash(
            candidate,
            evidence_packs,
        )
        expected_identity = (candidate, evidence_texts, evidence_hash, source_identity)
        if not any(
            expected_identity[0] == existing[0]
            and expected_identity[1:] == existing[1:]
            for existing in expected_inputs
        ):
            expected_inputs.append(expected_identity)

    for semantic_input in semantic_inputs:
        candidate = semantic_input.candidate
        matching_candidates = candidates_by_id.get(candidate.claim_id, [])
        if not matching_candidates or not any(
            candidate == expected for expected in matching_candidates
        ):
            raise AppError(
                code="grounding_verified_semantic_input_invalid",
                message=(
                    "Verified semantic inputs do not match retained claim identities"
                ),
                retryable=False,
                context={"claim_id": candidate.claim_id},
            )
        if (
            expected_source_identity
            and semantic_input.source_identity.casefold()
            != expected_source_identity.casefold()
        ):
            raise AppError(
                code="grounding_verified_semantic_input_invalid",
                message="Verified semantic inputs use a stale source identity",
                retryable=False,
                context={"claim_id": candidate.claim_id},
            )

        expected_evidence_hash = retained_claim_semantic_evidence_hash(
            candidate, evidence_packs
        )
        expected_evidence_texts = tuple(
            canonical_evidence_texts.get(reference.evidence_id, "")
            for reference in candidate.evidence_references
        )
        if (
            semantic_input.evidence_hash != expected_evidence_hash
            or tuple(semantic_input.evidence_texts) != expected_evidence_texts
            or (
                not candidate.allow_unbound_evidence
                and not all(expected_evidence_texts)
            )
        ):
            raise AppError(
                code="grounding_verified_semantic_input_invalid",
                message=(
                    "Verified semantic inputs are not bound to canonical fact evidence"
                ),
                retryable=False,
                context={"claim_id": candidate.claim_id},
            )

        for index, expected in enumerate(expected_inputs):
            if (
                candidate == expected[0]
                and tuple(semantic_input.evidence_texts) == expected[1]
                and semantic_input.evidence_hash == expected[2]
                and semantic_input.source_identity == expected[3]
            ):
                expected_inputs.pop(index)
                break
        else:
            raise AppError(
                code="grounding_verified_semantic_input_invalid",
                message="Verified semantic inputs are incomplete or not eligible",
                retryable=False,
                context={"claim_id": candidate.claim_id},
            )

    if expected_inputs:
        raise AppError(
            code="grounding_verified_semantic_input_invalid",
            message="Verified semantic inputs omit canonical retained claims",
            retryable=False,
            context={
                "claim_ids": [item[0].claim_id for item in expected_inputs],
            },
        )


def _grounding_coverage_diagnostics(
    payload: object,
    *,
    expected_claims: Mapping[str, str],
    expected_public: Mapping[str, str],
    checks_by_id: Mapping[str, Sequence[Mapping[str, Any]]],
    unsupported_by_id: Mapping[str, Sequence[Mapping[str, Any]]],
    category: str,
    diagnostic_context: Mapping[str, Any] | None = None,
    **details: object,
) -> dict[str, Any]:
    """Build bounded diagnostics for a rejected grounding batch.

    Only stable identities, counts, field names, and dimension names are kept;
    provider responses, prompts, and source text never enter the diagnostic.
    """

    del payload
    returned_check_ids = list(checks_by_id)
    returned_unsupported_ids = list(unsupported_by_id)
    duplicate_ids = sorted(
        {item_id for item_id, entries in checks_by_id.items() if len(entries) > 1}
        | {
            item_id
            for item_id, entries in unsupported_by_id.items()
            if len(entries) > 1
        }
    )
    text_mismatch_ids: list[str] = []
    for item_id, expected_text in {**expected_claims, **expected_public}.items():
        entries = checks_by_id.get(item_id, ())
        if len(entries) != 1:
            continue
        entry = entries[0]
        if not _grounding_text_matches(expected_text, s(entry.get("text"))):
            text_mismatch_ids.append(item_id)
    context: dict[str, Any] = {
        "coverage_failure_category": category,
        "expected_claim_ids": list(expected_claims)[:32],
        "expected_public_item_ids": list(expected_public)[:32],
        "returned_check_ids": returned_check_ids[:32],
        "returned_unsupported_item_ids": returned_unsupported_ids[:32],
        "expected_claim_count": len(expected_claims),
        "expected_public_item_count": len(expected_public),
        "returned_check_count": sum(len(entries) for entries in checks_by_id.values()),
        "returned_unsupported_count": sum(
            len(entries) for entries in unsupported_by_id.values()
        ),
        "duplicate_item_ids": duplicate_ids[:32],
        "text_mismatch_ids": list(dict.fromkeys(text_mismatch_ids))[:32],
    }
    if isinstance(diagnostic_context, Mapping):
        for key in (
            "phase",
            "schema_identity",
            "prompt_content_hash",
            "execution_identity",
            "relevant_input_hash",
            "batch_input_fingerprint",
        ):
            value = diagnostic_context.get(key)
            if isinstance(value, str) and value:
                context[key] = value
        batch_index = diagnostic_context.get("batch_index")
        if isinstance(batch_index, int) and not isinstance(batch_index, bool):
            context["batch_index"] = batch_index
    for key, value in details.items():
        if isinstance(value, list):
            context[key] = list(dict.fromkeys(str(item) for item in value))[:32]
        elif isinstance(value, int) and not isinstance(value, bool):
            context[key] = value
        else:
            if isinstance(value, str) and value:
                context[key] = value
    return context


def _grounding_semantic_field_defects(
    entry: Mapping[str, Any],
    *,
    valid_classifications: set[str],
    valid_outcomes: set[str],
) -> tuple[list[str], list[str]]:
    """Return bounded structural field and protected-dimension defects."""

    invalid_fields: list[str] = []
    protected_dimensions: list[str] = []
    if s(entry.get("classification")) not in valid_classifications:
        invalid_fields.append("classification")
    if s(entry.get("entailment_outcome")) not in valid_outcomes:
        invalid_fields.append("entailment_outcome")
    outcome = s(entry.get("entailment_outcome"))
    violation_type = s(entry.get("violation_type") or entry.get("failure_type"))
    if outcome == "entailed":
        if violation_type.casefold() not in _GROUNDING_NO_VIOLATION_VALUES:
            invalid_fields.append("violation_type")
    elif outcome in valid_outcomes and not normalize_violation_type(violation_type):
        invalid_fields.append("violation_type")
    if s(entry.get("proposition_status")) not in {
        "compatible",
        "incompatible",
        "unknown",
    }:
        invalid_fields.append("proposition_status")
    if not _grounding_reason_is_substantive(entry.get("reason")):
        invalid_fields.append("reason")
    protected_facts = entry.get("protected_facts")
    if not isinstance(protected_facts, Mapping):
        invalid_fields.append("protected_facts")
        protected_dimensions.extend(PROTECTED_FACT_DIMENSIONS)
    else:
        for name in PROTECTED_FACT_DIMENSIONS:
            dimension = protected_facts.get(name)
            if not isinstance(dimension, Mapping):
                invalid_fields.append(f"protected_facts.{name}")
                protected_dimensions.append(name)
                continue
            dimension_defect = False
            for field_name in ("claim_value", "evidence_value", "status"):
                if field_name not in dimension:
                    invalid_fields.append(f"protected_facts.{name}.{field_name}")
                    dimension_defect = True
            if s(dimension.get("status")) not in {
                "compatible",
                "incompatible",
                "unknown",
                "not_applicable",
            }:
                invalid_fields.append(f"protected_facts.{name}.status")
                dimension_defect = True
            if dimension_defect:
                protected_dimensions.append(name)
    return invalid_fields, protected_dimensions


def _grounding_check_has_complete_semantic_fields(
    entry: Mapping[str, Any],
    *,
    valid_classifications: set[str],
    valid_outcomes: set[str],
) -> bool:
    """Return whether one model check has the complete semantic contract."""

    invalid_fields, _protected_dimensions = _grounding_semantic_field_defects(
        entry,
        valid_classifications=valid_classifications,
        valid_outcomes=valid_outcomes,
    )
    return not invalid_fields


def _validate_grounding_check_coverage(
    payload: object,
    semantic_inputs: Sequence[ClaimSemanticInput],
    retained_item_ids: Mapping[str, str],
    allowed_public_item_ids: Sequence[str] = (),
    expected_public_items: Sequence[Mapping[str, Any]] = (),
    require_public_coverage: bool = False,
    diagnostic_context: Mapping[str, Any] | None = None,
) -> None:
    """Require exact structured coverage for retained and verified public claims."""

    if not isinstance(payload, dict):
        return
    expected = {
        retained_item_ids[semantic_input.candidate.claim_id]: (
            semantic_input.candidate.text
        )
        for semantic_input in semantic_inputs
    }
    valid_classifications = {
        "factual_claim",
        "analyst_interpretation",
        "prescriptive_recommendation",
    }
    valid_outcomes = {"entailed", "contradicted", "not_established"}
    public_items = list(expected_public_items)
    if not public_items and isinstance(payload.get("public_factual_items"), list):
        public_items = [
            item for item in payload["public_factual_items"] if isinstance(item, dict)
        ]
    expected_public: dict[str, str] = {}
    for item in public_items:
        item_id = s(item.get("item_id"))
        text = s(item.get("text"))
        if not item_id or not text:
            raise AppError(
                code="grounding_claim_check_coverage_invalid",
                message="Verified public grounding items require stable IDs and text",
                retryable=False,
            )
        prior = expected_public.get(item_id)
        if prior is not None and prior != text:
            raise AppError(
                code="grounding_claim_check_coverage_invalid",
                message="Verified public grounding IDs refer to conflicting text",
                retryable=False,
                context={"item_id": item_id},
            )
        expected_public[item_id] = text
    checks = payload.get("checks")
    unsupported = payload.get("unsupported")
    checks_by_id: dict[str, list[dict[str, Any]]] = {}
    if isinstance(checks, list):
        for check in checks:
            if isinstance(check, dict) and s(check.get("item_id")):
                checks_by_id.setdefault(s(check.get("item_id")), []).append(check)
    unsupported_by_id: dict[str, list[dict[str, Any]]] = {}
    if isinstance(unsupported, list):
        for entry in unsupported:
            if isinstance(entry, dict) and s(entry.get("item_id")):
                unsupported_by_id.setdefault(s(entry["item_id"]), []).append(entry)

    def diagnostics(category: str, **details: object) -> dict[str, Any]:
        return _grounding_coverage_diagnostics(
            payload,
            expected_claims=expected,
            expected_public=expected_public,
            checks_by_id=checks_by_id,
            unsupported_by_id=unsupported_by_id,
            category=category,
            diagnostic_context=diagnostic_context,
            **details,
        )

    def raise_coverage(
        category: str,
        item_ids: Sequence[str] = (),
        *,
        public: bool = False,
        message: str = "Verified grounding response does not satisfy its contract",
        **details: object,
    ) -> None:
        normalized_item_ids = [s(item_id) for item_id in item_ids if s(item_id)]
        if normalized_item_ids:
            details.setdefault("item_ids", normalized_item_ids)
            details.setdefault("incomplete_verdict_ids", normalized_item_ids)
            if public:
                details.setdefault(
                    "missing_or_ambiguous_public_item_ids", normalized_item_ids
                )
                details.setdefault(
                    "missing_or_ambiguous_public_item_count",
                    len(normalized_item_ids),
                )
        raise AppError(
            code="grounding_claim_check_coverage_invalid",
            message=message,
            retryable=False,
            context=diagnostics(category, **details),
        )

    def unsupported_pair_matches(
        check: Mapping[str, Any], unsupported_entry: Mapping[str, Any]
    ) -> bool:
        """Require the model-owned unsupported record to mirror its check."""

        check_violation = s(check.get("violation_type") or check.get("failure_type"))
        unsupported_violation = normalize_violation_type(
            s(
                unsupported_entry.get("violation_type")
                or unsupported_entry.get("failure_type")
            )
        )
        return (
            _grounding_text_matches(
                s(check.get("text")), s(unsupported_entry.get("text"))
            )
            and s(unsupported_entry.get("classification")) in valid_classifications
            and s(unsupported_entry.get("classification"))
            == s(check.get("classification"))
            and s(unsupported_entry.get("entailment_outcome"))
            == s(check.get("entailment_outcome"))
            and s(unsupported_entry.get("entailment_outcome"))
            in {"contradicted", "not_established"}
            and (
                not check_violation
                or normalize_violation_type(check_violation) == unsupported_violation
            )
            and bool(unsupported_violation)
            and _grounding_reason_is_substantive(unsupported_entry.get("reason"))
        )

    allowed_item_ids = set(expected)
    allowed_item_ids.update(expected_public)
    allowed_item_ids.update(
        item_id for item_id in allowed_public_item_ids if s(item_id)
    )
    if not require_public_coverage and isinstance(
        payload.get("public_factual_items"), list
    ):
        allowed_item_ids.update(
            s(item.get("item_id"))
            for item in payload["public_factual_items"]
            if isinstance(item, dict) and s(item.get("item_id"))
        )
    response_entries = [
        entry
        for field_name in ("checks", "unsupported")
        for entry in (payload.get(field_name) or [])
        if isinstance(entry, dict)
    ]
    if require_public_coverage and any(
        not s(entry.get("item_id")) for entry in response_entries
    ):
        raise_coverage(
            "missing_verdict",
            ["<missing>"],
            public=True,
            message="Verified grounding responses require stable item identifiers",
        )
    unknown_item_ids = {
        s(entry.get("item_id"))
        for entry in response_entries
        if s(entry.get("item_id")) and s(entry.get("item_id")) not in allowed_item_ids
    }
    if require_public_coverage and unknown_item_ids:
        raise_coverage(
            "unknown_item_id",
            sorted(unknown_item_ids),
            public=True,
            message="Grounding response contains an unknown item identifier",
            unknown_item_ids=sorted(unknown_item_ids),
        )
    duplicate_item_ids = sorted(
        {item_id for item_id, entries in checks_by_id.items() if len(entries) > 1}
        | {
            item_id
            for item_id, entries in unsupported_by_id.items()
            if len(entries) > 1
        }
    )
    if duplicate_item_ids:
        raise_coverage(
            "duplicate_verdict",
            duplicate_item_ids,
            public=any(item_id in expected_public for item_id in duplicate_item_ids),
            message="Grounding responses must contain one verdict per item per list",
        )
    if expected:
        missing_claim_ids: list[str] = []
        retained_text_mismatch_ids: list[str] = []
        retained_incomplete_ids: list[str] = []
        retained_incomplete_fields: list[str] = []
        retained_incomplete_dimensions: list[str] = []
        retained_pair_mismatch_ids: list[str] = []
        retained_fact_conflict_ids: list[str] = []
        retained_conflict_dimensions: list[str] = []
        for claim_id, text in expected.items():
            matching_checks = checks_by_id.get(claim_id, [])
            matching_unsupported = unsupported_by_id.get(claim_id, [])
            if len(matching_checks) != 1:
                missing_claim_ids.append(claim_id)
                continue
            verdict = matching_checks[0]
            if not _grounding_text_matches(text, s(verdict.get("text"))):
                retained_text_mismatch_ids.append(claim_id)
                missing_claim_ids.append(claim_id)
                continue
            if not _grounding_check_has_complete_semantic_fields(
                verdict,
                valid_classifications=valid_classifications,
                valid_outcomes=valid_outcomes,
            ):
                retained_incomplete_ids.append(claim_id)
                field_defects, dimension_defects = _grounding_semantic_field_defects(
                    verdict,
                    valid_classifications=valid_classifications,
                    valid_outcomes=valid_outcomes,
                )
                retained_incomplete_fields.extend(
                    f"{claim_id}:{field}" for field in field_defects
                )
                retained_incomplete_dimensions.extend(dimension_defects)
                missing_claim_ids.append(claim_id)
                continue
            if (
                s(verdict.get("entailment_outcome")) != "entailed"
                and (
                    len(matching_unsupported) != 1
                    or not unsupported_pair_matches(verdict, matching_unsupported[0])
                )
            ) or (
                s(verdict.get("entailment_outcome")) == "entailed"
                and matching_unsupported
            ):
                retained_pair_mismatch_ids.append(claim_id)
                missing_claim_ids.append(claim_id)
                continue
            comparison = ProtectedFactComparison.from_payload(
                verdict.get("protected_facts"),
                proposition_status=s(verdict.get("proposition_status")),
            )
            disposition = semantic_claim_disposition(
                classification=s(verdict.get("classification")),
                outcome=s(verdict.get("entailment_outcome")),
                violation_type=normalize_violation_type(
                    s(verdict.get("violation_type") or verdict.get("failure_type"))
                ),
                protected_facts=comparison,
            )
            if s(
                verdict.get("entailment_outcome")
            ) == "entailed" and disposition not in {"supported", "not_applicable"}:
                retained_fact_conflict_ids.append(claim_id)
                retained_conflict_dimensions.extend(
                    name
                    for name, dimension in comparison.dimensions.items()
                    if dimension.status == "incompatible"
                    or (dimension.status == "unknown" and dimension.claim_value)
                    or (
                        dimension.status == "not_applicable"
                        and s(verdict.get("classification")) == "factual_claim"
                        and dimension.claim_value
                    )
                )
                missing_claim_ids.append(claim_id)
        if missing_claim_ids:
            if retained_text_mismatch_ids:
                raise_coverage(
                    "text_identity_mismatch",
                    retained_text_mismatch_ids,
                    message=(
                        "Grounding retained-claim verdict text must match the "
                        "authoritative item text"
                    ),
                    missing_claim_ids=missing_claim_ids,
                    missing_claim_count=len(missing_claim_ids),
                )
            if retained_pair_mismatch_ids:
                raise_coverage(
                    "unsupported_pair_mismatch",
                    retained_pair_mismatch_ids,
                    message=(
                        "Grounding retained-claim unsupported entries must pair "
                        "with their semantic verdict"
                    ),
                    missing_claim_ids=missing_claim_ids,
                    missing_claim_count=len(missing_claim_ids),
                )
            if retained_fact_conflict_ids:
                raise_coverage(
                    "entailed_protected_fact_conflict",
                    retained_fact_conflict_ids,
                    message=(
                        "An entailed retained claim conflicts with protected "
                        "factual dimensions"
                    ),
                    missing_claim_ids=missing_claim_ids,
                    missing_claim_count=len(missing_claim_ids),
                    protected_dimensions=retained_conflict_dimensions,
                )
            if retained_incomplete_ids:
                raise_coverage(
                    "incomplete_semantic_fields",
                    retained_incomplete_ids,
                    message="Retained grounding verdicts are semantically incomplete",
                    missing_claim_ids=missing_claim_ids,
                    missing_claim_count=len(missing_claim_ids),
                    missing_or_invalid_fields=retained_incomplete_fields,
                    protected_dimensions=retained_incomplete_dimensions,
                )
            raise_coverage(
                "missing_verdict",
                missing_claim_ids,
                message=(
                    "Grounding must return exactly one identity-matching semantic "
                    "verdict for each retained claim"
                ),
                missing_claim_ids=missing_claim_ids,
                missing_claim_count=len(missing_claim_ids),
            )
    if not require_public_coverage or not expected_public:
        return
    if require_public_coverage:
        malformed_checks: list[str] = []
        malformed_check_fields: list[str] = []
        malformed_check_dimensions: list[str] = []
        if isinstance(checks, list):
            for entry in checks:
                if not isinstance(entry, dict):
                    continue
                field_defects, dimension_defects = _grounding_semantic_field_defects(
                    entry,
                    valid_classifications=valid_classifications,
                    valid_outcomes=valid_outcomes,
                )
                if field_defects:
                    item_id = s(entry.get("item_id")) or "<missing>"
                    malformed_checks.append(item_id)
                    malformed_check_fields.extend(
                        f"{item_id}:{field}" for field in field_defects
                    )
                    malformed_check_dimensions.extend(dimension_defects)
        if malformed_checks:
            raise_coverage(
                "incomplete_semantic_fields",
                malformed_checks,
                public=True,
                message=(
                    "Verified grounding checks require complete semantic fields "
                    "and a substantive reason"
                ),
                missing_or_invalid_fields=malformed_check_fields,
                protected_dimensions=malformed_check_dimensions,
            )
        non_entailing_checks = []
        if isinstance(checks, list):
            for entry in checks:
                if not isinstance(entry, dict):
                    continue
                if s(entry.get("entailment_outcome")) == "entailed":
                    continue
                item_id = s(entry.get("item_id"))
                matching_unsupported = unsupported_by_id.get(item_id, [])
                if len(matching_unsupported) != 1 or not unsupported_pair_matches(
                    entry, matching_unsupported[0]
                ):
                    non_entailing_checks.append(item_id or "<missing>")
        if non_entailing_checks:
            raise_coverage(
                "unsupported_pair_mismatch",
                non_entailing_checks,
                public=True,
                message=(
                    "Non-entailed grounding verdicts must be represented as "
                    "model-owned unsupported entries"
                ),
            )
        malformed_unsupported = (
            [
                s(entry.get("item_id")) or "<missing>"
                for entry in unsupported
                if isinstance(entry, dict)
                and (
                    s(entry.get("classification")) not in valid_classifications
                    or s(entry.get("entailment_outcome"))
                    not in {"contradicted", "not_established"}
                    or not normalize_violation_type(
                        s(entry.get("violation_type") or entry.get("failure_type"))
                    )
                    or not _grounding_reason_is_substantive(entry.get("reason"))
                )
            ]
            if isinstance(unsupported, list)
            else []
        )
        if malformed_unsupported:
            malformed_unsupported_fields: list[str] = []
            if isinstance(unsupported, list):
                for entry in unsupported:
                    if not isinstance(entry, dict):
                        continue
                    item_id = s(entry.get("item_id")) or "<missing>"
                    defects: list[str] = []
                    if s(entry.get("classification")) not in valid_classifications:
                        defects.append("classification")
                    if s(entry.get("entailment_outcome")) not in {
                        "contradicted",
                        "not_established",
                    }:
                        defects.append("entailment_outcome")
                    if not normalize_violation_type(
                        s(entry.get("violation_type") or entry.get("failure_type"))
                    ):
                        defects.append("violation_type")
                    if not _grounding_reason_is_substantive(entry.get("reason")):
                        defects.append("reason")
                    malformed_unsupported_fields.extend(
                        f"{item_id}:{field}" for field in defects
                    )
            raise_coverage(
                "incomplete_semantic_fields",
                malformed_unsupported,
                public=True,
                message="Verified unsupported grounding verdicts are incomplete",
                missing_or_invalid_fields=malformed_unsupported_fields,
            )
    public_missing_ids: list[str] = []
    public_text_mismatch_ids: list[str] = []
    public_pair_mismatch_ids: list[str] = []
    public_incomplete_ids: list[str] = []
    public_incomplete_fields: list[str] = []
    public_incomplete_dimensions: list[str] = []
    public_fact_conflict_ids: list[str] = []
    public_conflict_dimensions: list[str] = []
    for item_id, text in expected_public.items():
        matching_checks = checks_by_id.get(item_id, [])
        matching_unsupported = unsupported_by_id.get(item_id, [])
        if matching_checks:
            check = matching_checks[0]
            if not _grounding_text_matches(text, s(check.get("text"))):
                public_text_mismatch_ids.append(item_id)
                continue
            classification = s(check.get("classification"))
            outcome = s(check.get("entailment_outcome"))
            if not _grounding_check_has_complete_semantic_fields(
                check,
                valid_classifications=valid_classifications,
                valid_outcomes=valid_outcomes,
            ):
                public_incomplete_ids.append(item_id)
                field_defects, dimension_defects = _grounding_semantic_field_defects(
                    check,
                    valid_classifications=valid_classifications,
                    valid_outcomes=valid_outcomes,
                )
                public_incomplete_fields.extend(
                    f"{item_id}:{field}" for field in field_defects
                )
                public_incomplete_dimensions.extend(dimension_defects)
                continue
            if matching_unsupported:
                unsupported_entry = matching_unsupported[0]
                if (
                    outcome == "entailed"
                    or len(matching_unsupported) != 1
                    or not unsupported_pair_matches(check, unsupported_entry)
                ):
                    public_pair_mismatch_ids.append(item_id)
                    continue
            comparison = ProtectedFactComparison.from_payload(
                check.get("protected_facts"),
                proposition_status=s(check.get("proposition_status")),
            )
            disposition = semantic_claim_disposition(
                classification=classification,
                outcome=outcome,
                violation_type=normalize_violation_type(
                    s(check.get("violation_type") or check.get("failure_type"))
                ),
                protected_facts=comparison,
            )
            if outcome == "entailed" and (
                disposition not in {"supported", "not_applicable"}
            ):
                public_fact_conflict_ids.append(item_id)
                public_conflict_dimensions.extend(
                    name
                    for name, dimension in comparison.dimensions.items()
                    if dimension.status == "incompatible"
                    or (dimension.status == "unknown" and dimension.claim_value)
                    or (
                        dimension.status == "not_applicable"
                        and classification == "factual_claim"
                        and dimension.claim_value
                    )
                )
        elif matching_unsupported:
            unsupported_entry = matching_unsupported[0]
            if not _grounding_text_matches(text, s(unsupported_entry.get("text"))):
                public_text_mismatch_ids.append(item_id)
            elif (
                s(unsupported_entry.get("classification")) not in valid_classifications
                or s(unsupported_entry.get("entailment_outcome"))
                not in {"contradicted", "not_established"}
                or not normalize_violation_type(
                    s(
                        unsupported_entry.get("violation_type")
                        or unsupported_entry.get("failure_type")
                    )
                )
                or not _grounding_reason_is_substantive(unsupported_entry.get("reason"))
            ):
                public_incomplete_ids.append(item_id)
        else:
            public_missing_ids.append(item_id)
    if public_text_mismatch_ids:
        raise_coverage(
            "text_identity_mismatch",
            public_text_mismatch_ids,
            public=True,
            message="Grounding verdict text must match the authoritative item text",
        )
    if public_pair_mismatch_ids:
        raise_coverage(
            "unsupported_pair_mismatch",
            public_pair_mismatch_ids,
            public=True,
            message=(
                "Grounding checks and unsupported entries must form one matching pair"
            ),
        )
    if public_fact_conflict_ids:
        raise_coverage(
            "entailed_protected_fact_conflict",
            public_fact_conflict_ids,
            public=True,
            message=(
                "An entailed grounding check conflicts with protected "
                "factual dimensions"
            ),
            protected_dimensions=public_conflict_dimensions,
        )
    if public_incomplete_ids:
        raise_coverage(
            "incomplete_semantic_fields",
            public_incomplete_ids,
            public=True,
            message="Grounding public-item verdicts are semantically incomplete",
            missing_or_invalid_fields=public_incomplete_fields,
            protected_dimensions=public_incomplete_dimensions,
        )
    if public_missing_ids:
        raise_coverage(
            "missing_verdict",
            public_missing_ids,
            public=True,
            message=(
                "Verified grounding must return one identity-matching verdict "
                "for every public item"
            ),
        )


def _retained_claim_semantic_results(
    verdict_payload: object,
    semantic_inputs: Sequence[ClaimSemanticInput],
    *,
    unsupported: object = None,
    retained_item_ids: Mapping[str, str],
    source_identity: str,
    prompt_family: str,
    execution_identity: str,
    validator_version: str,
    model_provider: str,
    model_name: str,
    configuration_policy_identity: str,
    relevant_input_hash: str,
    retrieval_identity: str,
    prompt_content_hash_by_claim_id: dict[str, str],
    execution_context_by_claim_id: Mapping[str, Mapping[str, str]] | None = None,
) -> list[ClaimSemanticGroundingResult]:
    verdicts_by_id: dict[str, list[dict[str, Any]]] = {}
    if isinstance(verdict_payload, dict):
        raw_checks = verdict_payload.get("checks")
        raw_unsupported = verdict_payload.get("unsupported")
        check_entries = raw_checks if isinstance(raw_checks, list) else []
        unsupported_entries = (
            raw_unsupported if isinstance(raw_unsupported, list) else []
        )
        entries = [*check_entries, *unsupported_entries]
    else:
        check_entries = verdict_payload if isinstance(verdict_payload, list) else []
        unsupported_entries = []
        entries = check_entries
    unsupported_by_id: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        item_id = s(entry.get("item_id"))
        if item_id:
            verdicts_by_id.setdefault(item_id, []).append(entry)
    for entry in unsupported_entries:
        if not isinstance(entry, dict):
            continue
        item_id = s(entry.get("item_id"))
        if item_id:
            unsupported_by_id.setdefault(item_id, []).append(entry)
    semantic_results: list[ClaimSemanticGroundingResult] = []
    for semantic_input in semantic_inputs:
        candidate = semantic_input.candidate
        execution_context = None
        if execution_context_by_claim_id is not None:
            execution_context = execution_context_by_claim_id.get(candidate.claim_id)
            if not execution_context:
                continue
            claim_prompt_content_hash = s(execution_context.get("prompt_content_hash"))
            claim_execution_identity = s(execution_context.get("execution_identity"))
            claim_model_provider = s(execution_context.get("model_provider"))
            claim_model_name = s(execution_context.get("model_name"))
            claim_configuration_policy_identity = s(
                execution_context.get("configuration_policy_identity")
            )
            if not all(
                (
                    claim_prompt_content_hash,
                    claim_execution_identity,
                    claim_model_provider,
                    claim_model_name,
                    claim_configuration_policy_identity,
                )
            ):
                continue
        else:
            claim_prompt_content_hash = prompt_content_hash_by_claim_id.get(
                candidate.claim_id, ""
            )
            claim_execution_identity = execution_identity
            claim_model_provider = model_provider
            claim_model_name = model_name
            claim_configuration_policy_identity = configuration_policy_identity
        if not re.fullmatch(r"[0-9a-f]{64}", claim_prompt_content_hash):
            continue
        retained_item_id = retained_item_ids.get(candidate.claim_id, "")
        matching = verdicts_by_id.get(retained_item_id, [])
        matching_checks = [
            entry
            for entry in check_entries
            if isinstance(entry, dict) and s(entry.get("item_id")) == retained_item_id
        ]
        matching_unsupported = [
            entry
            for entry in unsupported_entries
            if isinstance(entry, dict) and s(entry.get("item_id")) == retained_item_id
        ]
        if len(matching_checks) > 1 or len(matching_unsupported) > 1:
            continue
        if not matching:
            continue
        entry = matching_checks[0] if matching_checks else matching_unsupported[0]
        if matching_checks and matching_unsupported:
            # The accepted check carries the protected-fact tuple; the paired
            # unsupported row carries the model's explicit editorial failure
            # subtype.  Preserve both parts of the one semantic verdict.
            entry = {
                **matching_checks[0],
                **{
                    key: matching_unsupported[0][key]
                    for key in (
                        "classification",
                        "entailment_outcome",
                        "violation_type",
                        "failure_type",
                        "reason",
                    )
                    if key in matching_unsupported[0]
                },
            }
        outcome = normalize_entailment_outcome(s(entry.get("entailment_outcome")))
        classification = normalize_claim_classification(s(entry.get("classification")))
        if not classification:
            rejected = unsupported_by_id.get(retained_item_id, [])
            if len(rejected) == 1:
                classification = normalize_claim_classification(
                    s(rejected[0].get("classification"))
                )
                if not outcome:
                    outcome = normalize_entailment_outcome(
                        s(rejected[0].get("entailment_outcome"))
                    )
                entry = {**rejected[0], **entry}
        violation_type = normalize_violation_type(
            s(entry.get("violation_type") or entry.get("failure_type"))
        )
        if not violation_type and outcome == "not_established":
            violation_type = "not_established"
        if (
            not outcome
            or not classification
            or not _grounding_text_matches(candidate.text, s(entry.get("text")))
        ):
            continue
        identity = ClaimSemanticValidationIdentity(
            schema_version="1.1",
            claim_id=candidate.claim_id,
            claim_text_hash=candidate.text_hash,
            evidence_ids=[
                reference.evidence_id for reference in candidate.evidence_references
            ],
            evidence_hash=semantic_input.evidence_hash,
            source_identity=source_identity,
            prompt_family=prompt_family,
            prompt_content_hash=claim_prompt_content_hash,
            execution_identity=claim_execution_identity,
            validator_version=validator_version,
            model_provider=claim_model_provider,
            model_name=claim_model_name,
            configuration_policy_identity=claim_configuration_policy_identity,
            relevant_input_hash=relevant_input_hash,
            retrieval_identity=retrieval_identity,
        )
        comparison = ProtectedFactComparison.from_payload(
            entry.get("protected_facts"),
            proposition_status=s(entry.get("proposition_status")),
        )
        disagreement = (
            "entailed_with_incompatible_proposition"
            if outcome == "entailed" and comparison.proposition_status == "incompatible"
            else ""
        )
        semantic_results.append(
            ClaimSemanticGroundingResult(
                schema_version="1.0",
                outcome=cast(ClaimSemanticOutcome, outcome),
                reason=s(entry.get("reason")),
                identity=identity,
                protected_facts=comparison,
                classification=classification,
                violation_type=violation_type,
                disagreement=disagreement,
            )
        )
    return semantic_results


def grounding_payload(
    request: ValidationRequest,
    artifacts: dict,
    *,
    retained_claim_inputs: Sequence[ClaimSemanticInput] | None = None,
) -> dict:
    verified_mode = verified_facts_mode(artifacts, request.validation_mode)
    verified_facts: dict[str, dict[str, Any]] = {}
    evidence_packs = request.evidence_packs
    if verified_mode:
        verified_facts = validated_verified_facts(
            artifacts,
            evidence_packs,
            expected_source_identity=str(request.source_id or ""),
        )
        evidence_packs = canonical_verified_evidence_packs(verified_facts)
        request = replace(
            request,
            evidence_packs=evidence_packs,
            source_text="",
            source_pages=[],
        )
    if retained_claim_inputs is None:
        package = validate_retained_claims(
            artifacts,
            evidence_packs,
            source_identity=request.source_id,
            verified_facts_only=verified_mode,
        )
        retained_claim_inputs = retained_claim_semantic_inputs(
            package,
            evidence_packs,
            source_identity=request.source_id,
        )
    summary = artifacts.get("summary") if isinstance(artifacts, dict) else {}
    insights_raw = (
        artifacts.get("insights_final") if isinstance(artifacts, dict) else []
    )
    insights: List[dict] = []
    verified_evidence = canonical_evidence_map(verified_facts)
    for insight in insights_raw if isinstance(insights_raw, list) else []:
        if not isinstance(insight, dict):
            continue
        metric = ensure_dict(insight.get("metric"))
        evidence_ids = _artifact_evidence_ids(insight)
        evidence_id = evidence_ids[0] if evidence_ids else ""
        fact = fact_for_evidence_id(verified_facts, evidence_id)
        authoritative_metric = (
            ensure_dict(fact.get("metric"))
            if isinstance(fact, dict) and isinstance(fact.get("metric"), dict)
            else metric
        )
        metric_payload = (
            deepcopy(authoritative_metric)
            if verified_mode and isinstance(fact, dict)
            else {
                "value": s(authoritative_metric.get("value")),
                "unit": s(authoritative_metric.get("unit")),
                "timeframe": s(authoritative_metric.get("timeframe")),
                "trend": s(authoritative_metric.get("trend")),
                "sample_size": s(authoritative_metric.get("sample_size")),
                "geography": s(authoritative_metric.get("geography")),
                "segment": s(authoritative_metric.get("segment")),
                "subject": s(authoritative_metric.get("subject")),
                "cohort": s(authoritative_metric.get("cohort")),
                "denominator": s(authoritative_metric.get("denominator")),
                "observation_status": s(authoritative_metric.get("observation_status")),
                "observations": authoritative_metric.get("observations")
                if isinstance(authoritative_metric.get("observations"), list)
                else [],
            }
        )
        insight_payload: dict[str, Any] = {
            "id": s(insight.get("id")),
            "text": s(insight.get("text")),
            "evidence_id": evidence_id,
            "evidence": (
                "\n".join(
                    verified_evidence.get(bound_id, "")
                    for bound_id in evidence_ids
                    if verified_evidence.get(bound_id, "")
                )
                if verified_mode
                else verified_evidence.get(evidence_id, s(insight.get("evidence")))
            ),
            "metric": metric_payload,
            "so_what": sanitize_citation_tokens(s(insight.get("so_what"))),
            "now_what": sanitize_citation_tokens(s(insight.get("now_what"))),
        }
        if isinstance(insight.get("evidence_ids"), list) and evidence_ids:
            insight_payload["evidence_ids"] = evidence_ids
        insights.append(insight_payload)
    raw_claim_evidence_map = (
        summary.get("claim_evidence_map") if isinstance(summary, dict) else []
    )
    claim_evidence_map: Any = raw_claim_evidence_map
    if verified_mode and isinstance(raw_claim_evidence_map, list):
        canonical_claim_evidence_map: list[dict[str, Any]] = []
        for entry in raw_claim_evidence_map:
            if not isinstance(entry, dict):
                continue
            canonical_entry = dict(entry)
            evidence_id = s(canonical_entry.get("evidence_id"))
            canonical_entry["evidence"] = verified_evidence.get(evidence_id, "")
            canonical_claim_evidence_map.append(canonical_entry)
        claim_evidence_map = canonical_claim_evidence_map
    summary_clean: dict[str, Any] = {
        "tldr": s(summary.get("tldr")) if isinstance(summary, dict) else "",
        "executive_summary": sanitize_citation_tokens(
            s(summary.get("executive_summary"))
        )
        if isinstance(summary, dict)
        else "",
        "card_tldr_compact": sanitize_citation_tokens(
            s(summary.get("card_tldr_compact"))
        )
        if isinstance(summary, dict)
        else "",
        "claim_evidence_map": claim_evidence_map,
    }
    title_is_canonical = (
        verified_mode
        or _matches_canonical_doc_map_identity(
            request.report.title, request.evidence_packs.get("doc_map"), field="title"
        )
        or _matches_explicit_source_title(request.report.title, request)
    )
    publisher_is_canonical = verified_mode or _matches_canonical_doc_map_identity(
        request.report.publisher,
        request.evidence_packs.get("doc_map"),
        field="publisher",
    )
    payload = {
        "tldr": request.report.tldr,
        "insights_final": insights,
        "quotes_final": artifacts.get("quotes_final")
        if isinstance(artifacts, dict)
        else [],
        "summary": summary_clean,
        "expert_comment": sanitize_citation_tokens(
            s(artifacts.get("expert_comment") if isinstance(artifacts, dict) else "")
        ),
        "linkedin_post": sanitize_citation_tokens(
            s(artifacts.get("linkedin_post") if isinstance(artifacts, dict) else "")
        ),
    }
    if verified_mode:
        payload["canonical_verified_facts"] = deepcopy(verified_facts)
    # This remains one batched grounding call.  The explicit inventory prevents
    # public projections such as figures and downstream prose from becoming
    # invisible merely because they are not top-level analysis artifacts.
    if not title_is_canonical and request.report.title:
        payload["title"] = request.report.title
    if not publisher_is_canonical and request.report.publisher:
        payload["publisher"] = request.report.publisher
    public_factual_items = _public_factual_items(
        artifacts=artifacts,
        evidence_packs=request.evidence_packs,
        source_pages=request.source_pages,
        report_title=("" if title_is_canonical else request.report.title),
        publisher=("" if publisher_is_canonical else request.report.publisher),
        report_time_period=(
            s(getattr(request.report, "time_period", "")) if verified_mode else ""
        ),
        insights=insights,
        summary=summary_clean,
        verified_facts=verified_facts,
        strict_atomic_provenance=verified_mode,
    )
    payload["public_factual_items"] = public_factual_items
    public_item_ids = {
        s(item.get("item_id"))
        for item in public_factual_items
        if isinstance(item, dict) and s(item.get("item_id"))
    }
    retained_item_ids = _retained_claim_grounding_item_ids(
        retained_claim_inputs, public_item_ids
    )
    payload["retained_claims_to_ground"] = [
        {
            "item_id": retained_item_ids[semantic_input.candidate.claim_id],
            "section": semantic_input.candidate.affected_section
            or semantic_input.candidate.source_family,
            "text": semantic_input.candidate.text,
            "text_hash": semantic_input.candidate.text_hash,
            "evidence_ids": [
                reference.evidence_id
                for reference in semantic_input.candidate.evidence_references
            ],
            "evidence_hash": semantic_input.evidence_hash,
            "retained_evidence": [
                {
                    "evidence_id": reference.evidence_id,
                    "text_hash": reference.text_hash,
                    "source_pack": reference.source_pack,
                    "page": reference.page,
                    "text": evidence_text,
                }
                for reference, evidence_text in zip(
                    semantic_input.candidate.evidence_references,
                    semantic_input.evidence_texts,
                    strict=True,
                )
            ],
        }
        for semantic_input in retained_claim_inputs
    ]
    return payload


def _retained_claim_grounding_item_ids(
    semantic_inputs: Sequence[ClaimSemanticInput], public_item_ids: set[str]
) -> dict[str, str]:
    """Keep provider identities distinct when inventories contain the same ID."""

    assigned = set(public_item_ids)
    output: dict[str, str] = {}
    for semantic_input in semantic_inputs:
        candidate = semantic_input.candidate
        claim_id = candidate.claim_id
        provider_id = claim_id
        if provider_id in assigned:
            identity = {
                "claim_id": claim_id,
                "claim_text_hash": candidate.text_hash,
                "evidence_hash": semantic_input.evidence_hash,
                "source_identity": semantic_input.source_identity,
            }
            suffix = hashlib.sha256(
                json.dumps(
                    identity, ensure_ascii=True, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")
            ).hexdigest()
            provider_id = f"retained_claim:{suffix}"
            collision_index = 1
            while provider_id in assigned:
                provider_id = f"retained_claim:{suffix}:{collision_index}"
                collision_index += 1
        assigned.add(provider_id)
        output[claim_id] = provider_id
    return output


def _matches_canonical_doc_map_identity(
    public_value: object, doc_map: object, *, field: str
) -> bool:
    """Match only an unambiguous, non-generic DocMap identity value."""
    public_key = _identity_match_key(public_value)
    canonical_value = _canonical_doc_map_identity(doc_map, field=field)
    return bool(public_key and canonical_value) and public_key == _identity_match_key(
        canonical_value
    )


def _canonical_doc_map_identity(doc_map: object, *, field: str) -> str:
    """Return the existing unambiguous retained identity comparison value."""
    if not isinstance(doc_map, dict):
        return ""
    candidate = doc_map
    for key in ("doc_map", "docmap", "docMap"):
        wrapped = doc_map.get(key)
        if isinstance(wrapped, dict):
            candidate = wrapped
            break
    document = candidate.get("document")
    document = document if isinstance(document, dict) else {}
    aliases = (
        ("title", "report_title", "document_title", "document_name", "name")
        if field == "title"
        else (
            "publisher",
            "document_publisher",
            "document_organization",
            "document_organisation",
            "organization",
            "organisation",
        )
    )
    values = [str(candidate.get(key) or "").strip() for key in aliases]
    if field == "title":
        values.extend(str(document.get(key) or "").strip() for key in ("title", "name"))
    else:
        values.extend(
            str(document.get(key) or "").strip()
            for key in ("publisher", "organization", "organisation")
        )
    values = [value for value in values if value]
    canonical_keys = {_identity_match_key(value) for value in values}
    if len(canonical_keys) != 1:
        return ""
    canonical_value = values[0]
    if field == "title" and is_generic_report_title(canonical_value):
        return ""
    return canonical_value


def _matches_explicit_source_title(
    public_value: object, request: ValidationRequest
) -> bool:
    """Accept a title only when the resolver found the same visible cover title.

    DocMap is a generated navigation artifact and can mistake a contents-page
    heading for document identity.  The source-page title resolver is already
    the canonical deterministic identity boundary, so a matching explicit
    cover title establishes the public title even when the DocMap is stale or
    conflicting.
    """

    public_key = _identity_match_key(public_value)
    if not public_key:
        return False
    if request.source_title_resolution is not None:
        approved_title = source_backed_title(request.source_title_resolution)
        return bool(approved_title) and public_key == _identity_match_key(
            approved_title
        )
    if not request.source_pages:
        return False
    resolution = resolve_report_title(
        file_name="",
        source_report_name="",
        pdf_metadata={},
        pages=[
            (page.page_number, page.text)
            for page in request.source_pages
            if page.page_number > 0 and page.text.strip()
        ],
    )
    explicit_title = str(resolution.explicit_source_title or "").strip()
    return bool(explicit_title) and public_key == _identity_match_key(explicit_title)


def _identity_match_key(value: object) -> str:
    """Apply the punctuation/casing normalization used by source title matching."""
    return re.sub(r"[^a-z0-9]", "", s(value).casefold())


def _public_factual_items(
    *,
    artifacts: dict,
    evidence_packs: dict,
    source_pages: Sequence[PdfTextPage] = (),
    report_title: str,
    publisher: str,
    report_time_period: str = "",
    insights: Sequence[dict],
    summary: dict[str, Any],
    verified_facts: Mapping[str, Mapping[str, Any]] | None = None,
    strict_atomic_provenance: bool = False,
) -> List[dict]:
    """Material public claims with their exact retained evidence payloads."""
    items: List[dict] = []
    verified_evidence_by_id = canonical_evidence_map(verified_facts or {})
    source_page_texts = {
        int(page.page_number): s(page.text)
        for page in source_pages
        if getattr(page, "page_number", 0) and s(getattr(page, "text", ""))
    }
    doc_map = ensure_dict(evidence_packs.get("doc_map"))
    roles = ensure_dict(doc_map.get("provenance_roles"))
    publisher_name = s(roles.get("publisher_name"))
    publisher_proof = [
        entry
        for entry in roles.get("evidence", [])
        if isinstance(entry, dict)
        and entry.get("role") in {"publisher", "report_owner"}
        and _identity_match_key(entry.get("name"))
        == _identity_match_key(publisher_name)
        and s(entry.get("evidence_locator"))
        and s(entry.get("evidence_hash"))
    ]
    source_identity = (
        {"publisher_name": publisher_name, "provenance_evidence": publisher_proof}
        if roles.get("status") == "resolved" and publisher_name and publisher_proof
        else {}
    )
    try:
        soft_copy_claims = soft_copy_claim_provenance_from_payload(
            artifacts.get("soft_copy_claim_provenance")
        )
    except AppError:
        soft_copy_claims = []

    def add(
        item_id: str,
        section: str,
        text: object,
        evidence_ids: Sequence[str] = (),
        evidence_text: object = "",
        declared_classification: str = "",
        public_copy_context: object = None,
    ) -> None:
        claim = sanitize_citation_tokens(s(text))
        if claim:
            if verified_evidence_by_id:
                normalized_evidence_ids = [
                    s(evidence_id) for evidence_id in evidence_ids if s(evidence_id)
                ]
                normalized_classification = normalize_claim_classification(
                    declared_classification
                )
                if declared_classification and not normalized_classification:
                    raise AppError(
                        code="grounding_public_item_classification_invalid",
                        message=(
                            "Verified public grounding items require a known claim "
                            "classification"
                        ),
                        retryable=False,
                        context={"item_id": item_id},
                    )
                unbound_editorial_copy = (
                    normalized_classification
                    in {"analyst_interpretation", "prescriptive_recommendation"}
                    and not normalized_evidence_ids
                )
                if (not normalized_evidence_ids and not unbound_editorial_copy) or (
                    not unbound_editorial_copy
                    and (
                        any(
                            evidence_id not in verified_evidence_by_id
                            for evidence_id in normalized_evidence_ids
                        )
                        or not s(evidence_text)
                    )
                ):
                    raise AppError(
                        code="grounding_public_item_evidence_invalid",
                        message=(
                            "Verified public grounding items require one or more "
                            "known authoritative evidence bindings"
                        ),
                        retryable=False,
                        context={"item_id": item_id},
                    )
            item: dict[str, Any] = {
                "item_id": item_id,
                "section": section,
                "text": claim,
                "evidence_ids": [value for value in evidence_ids if value],
                "retained_evidence": s(evidence_text),
            }
            if verified_facts and public_copy_context:
                item["public_copy_context"] = public_copy_context
            normalized_classification = normalize_claim_classification(
                declared_classification
            )
            if declared_classification and not normalized_classification:
                raise AppError(
                    code="grounding_public_item_classification_invalid",
                    message="Public grounding item has an unknown claim classification",
                    retryable=False,
                    context={"item_id": item_id},
                )
            if normalized_classification:
                item["declared_classification"] = normalized_classification
            if source_identity:
                item["source_identity"] = source_identity
            if any(
                existing.get("item_id") == item_id
                and existing.get("text") == claim
                and existing.get("evidence_ids") == item["evidence_ids"]
                and existing.get("retained_evidence") == item["retained_evidence"]
                and existing.get("declared_classification", "")
                == item.get("declared_classification", "")
                and existing.get("source_identity", {})
                == item.get("source_identity", {})
                for existing in items
            ):
                return
            items.append(item)

    def add_soft_copy_sentences(
        family: str,
        section: str,
        text: object,
        fallback_evidence_ids: Sequence[str],
        fallback_evidence_text: object,
        evidence_by_id: dict[str, str],
    ) -> None:
        public_text = sanitize_citation_tokens(s(text))
        claims_by_hash: dict[str, list[Any]] = {}
        family_claims = []
        for claim in soft_copy_claims:
            if claim.artifact_family == family:
                family_claims.append(claim)
                claims_by_hash.setdefault(claim.text_hash, []).append(claim)
        partition_failed = False
        try:
            sentences = resolve_soft_copy_public_text_partition(
                text=public_text, retained_claims=family_claims
            )
        except AppError:
            partition_failed = True
            sentences = soft_copy_material_sentences(public_text)
        matched = [
            []
            if partition_failed
            else claims_by_hash.get(
                soft_copy_sentence_hash(sentence),
                [],
            )
            for sentence in sentences
        ]
        if sentences and all(len(values) == 1 for values in matched):
            for sentence, values in zip(sentences, matched, strict=True):
                claim = values[0]
                provenance_evidence = (
                    [
                        verified_evidence_by_id[evidence_id]
                        for evidence_id in claim.evidence_ids
                        if evidence_id in verified_evidence_by_id
                    ]
                    if verified_evidence_by_id
                    else [
                        s(span.get("text"))
                        for span in claim.source_spans
                        if s(span.get("evidence_id")) in claim.evidence_ids
                        and s(span.get("text"))
                    ]
                )
                add(
                    claim.claim_id,
                    section,
                    sentence,
                    claim.evidence_ids,
                    "\n".join(provenance_evidence)
                    if provenance_evidence
                    else "\n".join(
                        evidence_by_id[evidence_id]
                        for evidence_id in claim.evidence_ids
                        if evidence_id in evidence_by_id
                    ),
                    claim.classification,
                    public_text,
                )
            return
        if not sentences:
            return
        if strict_atomic_provenance or "soft_copy_claim_provenance" in artifacts:
            provenance_error_text = sanitize_citation_tokens(s(text))
            if provenance_error_text:
                items.append(
                    {
                        "item_id": (
                            f"{family}:{section}:provenance-error:"
                            f"{soft_copy_sentence_hash(provenance_error_text)[:16]}"
                        ),
                        "section": section,
                        "text": provenance_error_text,
                        "evidence_ids": [],
                        "retained_evidence": "",
                        "provenance_error": (
                            "grounding_public_claim_provenance_invalid"
                        ),
                    }
                )
            return
        add(
            family if family != "summary" else f"summary:{section}",
            section,
            text,
            fallback_evidence_ids,
            fallback_evidence_text,
        )

    evidence_spans = artifact_evidence_span_index(
        doc_map=ensure_dict(evidence_packs.get("doc_map")),
        evidence_packs=evidence_packs,
    )

    def retained_evidence_text_for_id(
        evidence_id: str,
        *,
        statement: str = "",
        fallback: str = "",
    ) -> str:
        """Combine concise retained copy with authoritative source spans."""

        if verified_evidence_by_id:
            return verified_evidence_by_id.get(evidence_id, "")

        spans = evidence_spans.get(evidence_id.casefold(), [])
        ordered_packs = (
            "findings_statement",
            "source_pdf",
            "findings",
            "doc_map",
        )
        texts: list[str] = []
        for source_pack in ordered_packs:
            texts.extend(
                s(span.get("text"))
                for span in spans
                if s(span.get("source_pack")) == source_pack and s(span.get("text"))
            )
        for span in spans:
            page = span.get("page")
            if isinstance(page, int) and page in source_page_texts:
                texts.append(source_page_texts[page])
        if statement:
            texts.append(statement)
        if fallback:
            texts.append(fallback)
        return "\n".join(dict.fromkeys(texts))

    def retained_evidence_text_for_ids(
        evidence_ids: Sequence[str], *, statement: str = "", fallback: str = ""
    ) -> str:
        texts: list[str] = []
        for index, evidence_id in enumerate(evidence_ids):
            texts.append(
                retained_evidence_text_for_id(
                    evidence_id,
                    statement=statement if index == 0 else "",
                    fallback=fallback if index == 0 else "",
                )
            )
        return "\n".join(dict.fromkeys(text for text in texts if text))

    summary_evidence = [
        entry
        for entry in (
            summary.get("claim_evidence_map", [])
            if isinstance(summary.get("claim_evidence_map", []), list)
            else []
        )
        if isinstance(entry, dict)
    ]
    evidence_ids = [s(entry.get("evidence_id")) for entry in summary_evidence]
    summary_evidence_by_id = {
        s(entry.get("evidence_id")): retained_evidence_text_for_id(
            s(entry.get("evidence_id")),
            fallback=s(entry.get("evidence")),
        )
        for entry in summary_evidence
    }
    evidence_text = "\n".join(summary_evidence_by_id.values())
    for field_name in ("tldr", "card_tldr_compact", "executive_summary"):
        add_soft_copy_sentences(
            "summary",
            field_name,
            summary.get(field_name),
            evidence_ids,
            evidence_text,
            summary_evidence_by_id,
        )
    insight_evidence = (
        verified_evidence_by_id
        if verified_evidence_by_id
        else {
            s(insight.get("evidence_id")): s(insight.get("evidence"))
            for insight in insights
        }
    )
    insight_statements = {
        s(insight.get("evidence_id")): s(insight.get("text"))
        for insight in insights
        if s(insight.get("evidence_id")) and s(insight.get("text"))
    }

    def evidence_text_for_id(evidence_id: str) -> str:
        return retained_evidence_text_for_id(
            evidence_id,
            statement=insight_statements.get(evidence_id, ""),
            fallback=insight_evidence.get(evidence_id, ""),
        )

    for insight in insights:
        insight_id = insight_entity_id(insight)
        evidence_ids = _artifact_evidence_ids(insight)
        for field_name in ("text", "so_what", "now_what"):
            declared_classification = {
                "text": "factual_claim",
                "so_what": "analyst_interpretation",
                "now_what": "prescriptive_recommendation",
            }[field_name]
            add(
                f"insight:{insight_id}:{field_name}",
                f"insights:{insight_id}.{field_name}",
                insight.get(field_name),
                evidence_ids,
                retained_evidence_text_for_ids(
                    evidence_ids,
                    fallback=s(insight.get("evidence")),
                ),
                declared_classification,
                {
                    field: sanitize_citation_tokens(s(insight.get(field)))
                    for field in ("text", "so_what", "now_what")
                    if s(insight.get(field))
                },
            )
    for index, figure in enumerate(artifacts.get("key_figures", []), start=1):
        if not isinstance(figure, dict):
            continue
        evidence_ids = _artifact_evidence_ids(figure)
        add(
            f"key_figure:{index}:figure",
            f"key_figures:{index}.figure",
            metric_claim_text(
                figure,
                include_observations=bool(verified_facts),
                label_fields=bool(verified_facts),
            ),
            evidence_ids,
            retained_evidence_text_for_ids(evidence_ids),
        )
        add(
            f"key_figure:{index}:why_it_matters",
            f"key_figures:{index}.why_it_matters",
            figure.get("why_it_matters"),
            evidence_ids,
            retained_evidence_text_for_ids(evidence_ids),
        )
    if verified_evidence_by_id:
        for index, metric in enumerate(artifacts.get("metric_spine", []), start=1):
            if not isinstance(metric, dict):
                continue
            evidence_ids = _artifact_evidence_ids(metric)
            add(
                f"metric_spine:{index}:metric",
                f"metric_spine:{index}",
                metric_claim_text(metric, include_observations=True, label_fields=True),
                evidence_ids,
                retained_evidence_text_for_ids(evidence_ids),
            )
    for family in ("expert_comment", "linkedin_post"):
        add_soft_copy_sentences(
            family,
            family,
            artifacts.get(family),
            list(insight_evidence),
            "\n".join(insight_evidence.values()),
            insight_evidence,
        )
    if report_time_period and verified_evidence_by_id:
        add(
            "metadata:time_period",
            "metadata.time_period",
            f"Data period: {report_time_period}",
            list(verified_evidence_by_id),
            "\n".join(verified_evidence_by_id.values()),
            "factual_claim",
        )
    for field, public_value in (("title", report_title), ("publisher", publisher)):
        canonical_value = _canonical_doc_map_identity(doc_map, field=field)
        add(
            f"metadata:{field}",
            f"metadata.{field}",
            public_value,
            [f"doc_map:{field}"] if canonical_value else [],
            canonical_value,
            "factual_claim",
        )
    return items


def _public_item_ids(items: object) -> dict[tuple[str, str], str]:
    """Index the retained atomic public inventory for failure attribution."""

    indexed: dict[tuple[str, str], str] = {}
    if not isinstance(items, list):
        return indexed
    for entry in items:
        if not isinstance(entry, dict):
            continue
        section = s(entry.get("section"))
        text = s(entry.get("text"))
        item_id = s(entry.get("item_id"))
        if section and text and item_id:
            indexed[(section, text)] = item_id
    return indexed


def _public_item_evidence_ids(items: object) -> dict[str, list[str]]:
    """Index authoritative evidence IDs for retained public items."""

    indexed: dict[str, list[str]] = {}
    if not isinstance(items, list):
        return indexed
    for entry in items:
        if not isinstance(entry, dict):
            continue
        item_id = s(entry.get("item_id"))
        if not item_id:
            continue
        evidence_ids = _artifact_evidence_ids(entry)
        if evidence_ids:
            indexed[item_id] = evidence_ids
    return indexed


def _grounding_item_inventory(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Index the canonical grounding inventory, including retained claims."""

    indexed: dict[str, dict[str, Any]] = {}
    for field_name in ("retained_claims_to_ground", "public_factual_items"):
        entries = payload.get(field_name)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            item_id = s(entry.get("item_id"))
            if not item_id:
                continue
            indexed[item_id] = {
                "section": s(entry.get("section")) or "grounding",
                "text": s(entry.get("text")),
                "evidence_ids": _artifact_evidence_ids(entry),
                "kind": "retained" if field_name.startswith("retained") else "public",
            }
    return indexed


def _public_item_id_for_failure(
    section: str,
    text: str,
    public_item_ids: dict[tuple[str, str], str],
) -> str:
    """Return an atomic public item ID only for an exact audited assertion."""

    direct = public_item_ids.get((s(section), s(text)))
    if direct:
        return direct
    matches = {
        item_id
        for (item_section, item_text), item_id in public_item_ids.items()
        if item_text == s(text)
        and (
            item_section == s(section)
            or item_section.endswith(s(section))
            or s(section).endswith(item_section)
        )
    }
    if len(matches) == 1:
        return next(iter(matches))
    text_matches = {
        item_id
        for (_, item_text), item_id in public_item_ids.items()
        if item_text == s(text)
    }
    return next(iter(text_matches)) if len(text_matches) == 1 else ""


def normalize_entailment_outcome(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in {"entailed", "contradicted", "not_established"}:
        return normalized
    return ""


def infer_claim_classification(section_key: str, text: str) -> str:
    lowered = normalize_text(text)
    policy = section_policy(section_key)
    if policy == "soft":
        if re.search(
            (
                r"\b(should|must|need to|recommend|recommended|prioriti[sz]e|"
                r"consider|action|next step|implement)\b"
            ),
            lowered,
        ):
            return "prescriptive_recommendation"
        return "factual_claim"
    if (
        policy == "mixed"
        and not METRIC_ATTRIBUTION_RE.search(lowered)
        and re.search(
            r"\b(should|could|may|might|consider|recommend|priority)\b", lowered
        )
    ):
        return "analyst_interpretation"
    return "factual_claim"


def normalize_violation_type(value: str) -> str:
    normalized = value.strip().lower()
    mapping = {
        "hallucinated_entity_or_event": "hallucinated_entity_or_event",
        "hallucination": "hallucinated_entity_or_event",
        "unsupported_number": "unsupported_number",
        "new_number": "unsupported_number",
        "misattributed_quote": "misattributed_quote",
        "quote_misattribution": "misattributed_quote",
        "report_directive_misattribution": "report_directive_misattribution",
        "report_said_x": "report_directive_misattribution",
        "unsupported_factual_claim": "unsupported_factual_claim",
        "factual_claim": "unsupported_factual_claim",
        "unsupported_causal_outcome": "unsupported_causal_outcome",
        "unsupported_causality": "unsupported_causal_outcome",
        "unsupported_certainty": "unsupported_certainty",
        "unsupported_operational_or_financial_benefit": (
            "unsupported_operational_or_financial_benefit"
        ),
        "unsupported_financial_benefit": "unsupported_operational_or_financial_benefit",
        "unsupported_operational_benefit": (
            "unsupported_operational_or_financial_benefit"
        ),
        "numerically_inconsistent": "numerically_inconsistent",
        "numeric_inconsistency": "numerically_inconsistent",
        "contradicted": "contradicted",
        "contradiction": "contradicted",
        "not_established": "not_established",
        "unresolved_factual_claim": "not_established",
        "invalid_comparison": "invalid_comparison",
        "invalid_comparator": "invalid_comparison",
        "missing_material_evidence": "missing_material_evidence",
        "missing_evidence": "missing_material_evidence",
        "hallucinated_evidence_id": "hallucinated_evidence_id",
        "unknown_evidence_id": "hallucinated_evidence_id",
        "evidence_retrieval_failure": "evidence_retrieval_failure",
        "non_fatal_interpretation": "non_fatal_interpretation",
    }
    return mapping.get(normalized, "")


def infer_violation_type(
    *,
    section_key: str,
    classification: str,
    text: str,
    reason: str,
) -> str:
    text_l = normalize_text(text)
    reason_l = normalize_text(reason)
    combined = f"{text_l} {reason_l}"
    if (
        is_report_directive_misattribution(text_l)
        or "report instruct" in combined
        or "report recommends" in combined
    ):
        return "report_directive_misattribution"
    if "invalid comparison" in combined or "incompatible comparison" in combined:
        return "invalid_comparison"
    if "numeric inconsisten" in combined or "numerically inconsisten" in combined:
        return "numerically_inconsistent"
    if "missing material evidence" in combined:
        return "missing_material_evidence"
    if "evidence id" in combined and any(
        keyword in combined for keyword in ("hallucin", "unknown", "invented")
    ):
        return "hallucinated_evidence_id"
    if "contradict" in combined:
        return "contradicted"
    if section_key.startswith("quotes") or "quote" in combined:
        return "misattributed_quote"
    if extract_quantities(text) and any(
        keyword in combined
        for keyword in ("number", "metric", "value", "figure", "percent", "unsupported")
    ):
        return "unsupported_number"
    if any(
        keyword in combined
        for keyword in (
            "hallucin",
            "invented",
            "made up",
            "contradict",
            "not in evidence",
            "unsupported fact",
            "entity",
            "event",
        )
    ):
        return "hallucinated_entity_or_event"
    if classification == "factual_claim":
        return "unsupported_factual_claim"
    return "non_fatal_interpretation"


def is_report_directive_misattribution(text: str) -> bool:
    return bool(
        re.search(
            r"\breport\s+(says|said|states|stated|instructs|instructed|requires|required|recommends|recommended)\b",
            normalize_text(text),
        )
    )


def grounding_issue_severity(
    *,
    section_policy_value: str,
    classification: str,
    violation_type: str,
    text: str,
) -> str:
    if violation_type in GROUNDING_HARD_FAILURES:
        editorial_classification = classification in {
            "analyst_interpretation",
            "prescriptive_recommendation",
        }
        protected_integrity_failures = {
            "hallucinated_entity_or_event",
            "hallucinated_evidence_id",
            "contradicted",
            "invalid_comparison",
            "misattributed_quote",
            "missing_material_evidence",
            "numerically_inconsistent",
            "report_directive_misattribution",
            "unsupported_factual_claim",
            "unsupported_number",
            "unsupported_causal_outcome",
            "unsupported_operational_or_financial_benefit",
        }
        if (
            editorial_classification
            and section_policy_value in {"soft", "mixed"}
            and violation_type not in protected_integrity_failures
        ):
            return "info"
        return "error"
    if violation_type == "not_established":
        if classification in {
            "analyst_interpretation",
            "prescriptive_recommendation",
        } and section_policy_value in {"soft", "mixed"}:
            return "info"
        return "error"
    if violation_type == "evidence_retrieval_failure":
        return "error"
    if section_policy_value == "soft" and classification in {
        "analyst_interpretation",
        "prescriptive_recommendation",
    }:
        return "info"
    if section_policy_value == "mixed" and classification in {
        "analyst_interpretation",
        "prescriptive_recommendation",
    }:
        return "info"
    if violation_type == "non_fatal_interpretation":
        return "info"
    return "warning"
