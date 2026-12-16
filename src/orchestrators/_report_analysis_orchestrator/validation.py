"""Validation fallback and regeneration-loop execution for report analysis.

This module owns validation failure fallback, validation snapshot persistence,
and bounded artifact regeneration attempts.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import re
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from difflib import SequenceMatcher
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, List, Optional, Sequence

from src.contracts.claim_validation import normalize_claim_classification
from src.contracts.files import (
    DeleteFileRequest,
    ReadBytesRequest,
    ReadJsonRequest,
    WriteBytesRequest,
)
from src.contracts.pdf_text import PdfTextPage
from src.contracts.prompt_family_materialization import (
    PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
    PromptFamilyMaterializationRequest,
    PromptFamilyReuseRequest,
)
from src.contracts.public_editorial_quality import PublicEditorialQualityIssue
from src.contracts.regeneration import (
    ArtifactRegenerationRequest,
    FailureFingerprint,
    RegenerationAttemptResult,
    RegenerationCandidateAudit,
    RegenerationLoopState,
    RegenerationPlan,
    RegenerationTarget,
    RepairDecision,
    RepairDelta,
    RepairSeverityChange,
    candidate_rejection_fingerprint,
    repair_strategy_fingerprint,
)
from src.contracts.report_analysis import (
    AnalysisGenerationCommitRequest,
    AnalysisGenerationReadRequest,
    AnalysisPackPathRequest,
    AnalysisStorePackRequest,
)
from src.contracts.report_generation import ReportRuntimeState, VerifiedAuthorityContext
from src.contracts.report_identity import ReportTitleResolution
from src.contracts.schema_validation import SchemaValidateRequest
from src.contracts.semantic_ids import ReportId
from src.contracts.soft_copy_claim_provenance import (
    resolve_soft_copy_public_text_partition,
    soft_copy_claim_provenance_from_payload,
    soft_copy_material_sentences,
    soft_copy_public_text,
)
from src.contracts.structured_output import StructuredOutputExecutionRequest
from src.contracts.validation import (
    ValidationIssue,
    ValidationReport,
    ValidationRequest,
)
from src.generators._artifact_generator.storage import (
    ARTIFACT_ROOT_DEPENDENCIES,
    REGENERATION_PRIVATE_METADATA_ROOTS,
    build_canonical_regeneration_derived_artifacts,
    regeneration_dependent_roots,
)
from src.generators.artifact_normalization import (
    _ordered_item_evidence_ids,
    artifact_evidence_span_index,
    bind_artifact_evidence_spans,
    page_bound_direct_evidence_packs,
)
from src.generators.claim_validation_generator import (
    materialize_retained_claim_package,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.public_editorial_quality_generator import (
    evaluate_public_editorial_quality,
    merge_public_editorial_quality_validation,
    public_editorial_report_review_scope,
    public_editorial_semantic_review_items,
    quality_report_payload,
)
from src.generators.report_generation_dependencies import ReportAnalysisDependencies
from src.generators.report_generation_shared import merge_artifacts_into_payload
from src.generators.report_regeneration_generator import (
    _build_grounding_package,
    retained_grounding_evidence_ids_for_target,
    retained_soft_copy_claim_grounding_for_target,
)
from src.generators.structured_output_execution import (
    invoke_structured_output_model,
    recovery_prompt_bundle,
)
from src.generators.validation.regeneration_candidate import (
    CandidateIntegrityResult,
    retained_claim_repair_issues,
    validate_regeneration_candidate,
)
from src.orchestrators._report_analysis_orchestrator.payload import (
    _ensure_report_payload_complete,
)
from src.orchestrators._report_analysis_orchestrator.regeneration_plan import (
    _build_regeneration_plan,
    _build_target,
    _issue_insight_allowed_paths,
    _normalize_regeneration_issue,
    _soft_copy_claim_paths,
    _stable_target_strategy_fingerprint,
)
from src.orchestrators._report_analysis_orchestrator.shared import logger
from src.orchestrators.retry_orchestrator import RetryPolicy, run_with_retry
from src.services import file_service, prompt_service, report_analysis_store_service
from src.services.prompt_family_materialization_service import (
    materialize_prompt_family,
    read_reusable_prompt_family,
)
from src.services.schema_validator_service import (
    provider_output_schema,
    validate_schema,
)
from src.services.structured_output_service import execute_structured_output
from src.utils.artifact_diff import artifact_diff_paths as _artifact_diff_paths
from src.utils.cache_utils import sha256_json
from src.utils.editorial_identity import failed_insight_id
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event
from src.utils.verified_facts import (
    build_verified_authority_context,
    verified_facts_mode,
)

__all__ = [
    "_evaluate_and_store_public_editorial_quality",
    "_run_validation_regeneration_loop",
    "_run_validation_with_fallback",
    "_store_validation_snapshot",
    "_promote_regeneration_candidate",
    "_promote_validated_regeneration_candidate",
    "_store_regeneration_candidate_audit",
]

_VERIFIED_STRUCTURAL_VALIDATION_CODES = frozenset(
    {
        "verified_fact_snapshot_invalid",
        "verified_facts_canary_artifacts_missing",
        "verified_facts_canary_artifacts_invalid",
    }
)


def _verified_validation_request(validation_req: object) -> bool:
    return verified_facts_mode(
        getattr(validation_req, "artifacts", None),
        str(getattr(validation_req, "validation_mode", "") or ""),
    )


def _verified_structural_report_code(
    validation_req: object, report: ValidationReport
) -> str:
    if not _verified_validation_request(validation_req):
        return ""
    for issue in report.issues:
        for value in (issue.violation_type, issue.rule_id):
            code = str(value or "").strip()
            if code in _VERIFIED_STRUCTURAL_VALIDATION_CODES:
                return code
    return ""


_PUBLIC_EDITORIAL_REVIEW_NAMESPACE = "report_vs/validate/public_editorial_quality"
_PUBLIC_EDITORIAL_REVIEW_SCHEMA = "public_editorial_quality_review"
_PUBLIC_EDITORIAL_REVIEW_VALIDATOR = "public-editorial-quality:v31"
_PUBLIC_EDITORIAL_REVIEW_SCHEMA_VERSION = "3.3"
_PUBLIC_EDITORIAL_REVIEW_OUTPUT_SCHEMA_IDENTITY = "public_editorial_quality_review_v5"
_PUBLIC_EDITORIAL_REPORT_DIMENSIONS = (
    "material_coverage",
    "analytical_depth",
    "distinctness",
    "limitations",
)


@dataclass(frozen=True)
class _PromotionFileSnapshot:
    """Exact pre-promotion state for one canonical persistence path."""

    path: str
    existed: bool
    content: bytes = b""


@dataclass(frozen=True)
class _PublicEditorialReviewReuse:
    """Terminal semantic-review result tied to one complete input identity."""

    input_identity: str
    issues: tuple[PublicEditorialQualityIssue, ...]


def _public_editorial_review_input_identity(
    *,
    source_identity: str,
    verified_fact_digest: str,
    relevant_input_hash: str,
    configuration_policy_hash: str,
    prompt_content_hash: str,
    execution_identity: str,
) -> str:
    """Hash every semantic review input that can change its terminal result."""

    return sha256_json(
        {
            "source_identity": str(source_identity or "").strip(),
            "verified_fact_digest": str(verified_fact_digest or "").strip(),
            "relevant_input_hash": str(relevant_input_hash or "").strip(),
            "configuration_policy_hash": str(configuration_policy_hash or "").strip(),
            "prompt_content_hash": str(prompt_content_hash or "").strip(),
            "execution_identity": str(execution_identity or "").strip(),
            "validator": _PUBLIC_EDITORIAL_REVIEW_VALIDATOR,
            "schema": _PUBLIC_EDITORIAL_REVIEW_SCHEMA,
            "schema_version": _PUBLIC_EDITORIAL_REVIEW_SCHEMA_VERSION,
            "output_schema_identity": _PUBLIC_EDITORIAL_REVIEW_OUTPUT_SCHEMA_IDENTITY,
        }
    )


def _capture_public_editorial_review(
    capture: list[_PublicEditorialReviewReuse] | None,
    *,
    input_identity: str,
    issues: Sequence[PublicEditorialQualityIssue],
) -> None:
    if capture is not None:
        capture[:] = [
            _PublicEditorialReviewReuse(
                input_identity=input_identity,
                issues=tuple(issues),
            )
        ]


_PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_RULE_IDS = frozenset(
    {
        "public_editorial_quality.material_claim_evidence_missing",
        "public_editorial_quality.semantic_evidence_missing",
    }
)
_PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_CLASSES = frozenset(
    {
        "missing_evidence",
        "insufficient_evidence",
        "evidence_unavailable",
    }
)
_PUBLIC_EDITORIAL_SEMANTIC_RULE_ID = re.compile(
    r"^public_editorial_quality\.semantic_[a-z0-9_.-]+$"
)
_PUBLIC_EDITORIAL_ONLY_DIMENSIONS = frozenset({"analytical_depth", "distinctness"})


def _substantive_public_review_reason(value: object) -> bool:
    return bool(str(value or "").strip())


def _unbound_editorial_failure_allowed(
    *,
    classification: str,
    rule_id: str,
    hard_fail_class: str,
    evidence_ids: Sequence[str],
    expected_item: dict[str, Any],
) -> bool:
    """Allow only an independent, evidence-free editorial-quality failure."""

    return bool(
        not evidence_ids
        and not expected_item.get("evidence_ids")
        and not expected_item.get("verified_facts")
        and not expected_item.get("verified_fact_ids")
        and normalize_claim_classification(classification)
        in {"analyst_interpretation", "prescriptive_recommendation"}
        and _PUBLIC_EDITORIAL_SEMANTIC_RULE_ID.fullmatch(rule_id)
        and str(hard_fail_class or "").strip().casefold()
        in {"editorial_quality", "editorial_only"}
    )


def _public_editorial_review_failure_explanation(exc: AppError) -> str:
    """Expose bounded terminal review diagnostics without retaining model text."""

    context = exc.context if isinstance(exc.context, dict) else {}
    inner_error = str(context.get("error_class") or "").strip()
    parts = [f"terminal={exc.code}"]
    if inner_error and inner_error != exc.code:
        parts.append(f"inner={inner_error}")
    original_error = str(context.get("original_error_class") or "").strip()
    if original_error and original_error != inner_error:
        parts.append(f"original={original_error}")
    attempt_diagnostics = context.get("attempt_diagnostics")
    if isinstance(attempt_diagnostics, list):
        attempts: list[str] = []
        for diagnostic in attempt_diagnostics[:3]:
            if not isinstance(diagnostic, dict):
                continue
            mode = str(diagnostic.get("mode") or "").strip()
            error_class = str(diagnostic.get("error_class") or "").strip()
            parse_status = str(diagnostic.get("parse_status") or "").strip()
            provider_status = str(diagnostic.get("provider_status") or "").strip()
            label = ":".join(
                value
                for value in (mode, error_class, parse_status, provider_status)
                if value
            )
            details: list[str] = []
            for key in ("item_id", "expected_item_count", "actual_item_count"):
                value = diagnostic.get(key)
                if value not in (None, "", []):
                    details.append(f"{key}={value}")
            for key in (
                "missing_item_ids",
                "unexpected_item_ids",
                "duplicate_item_ids",
            ):
                value = diagnostic.get(key)
                if isinstance(value, list) and value:
                    details.append(f"{key}={','.join(str(item) for item in value[:3])}")
            if details:
                label += f" ({', '.join(details)})"
            if label:
                attempts.append(label)
        if attempts:
            parts.append(f"attempts={' | '.join(attempts)}")
    for key in (
        "item_id",
        "dimension",
        "theme",
        "expected_item_count",
        "actual_item_count",
        "expected_obligation_count",
        "actual_obligation_count",
    ):
        value = context.get(key)
        if value not in (None, "", []):
            parts.append(f"{key}={value}")
    for key in (
        "missing_evidence_ids",
        "unknown_evidence_ids",
        "unbound_evidence_ids",
        "invalid_insight_ids",
        "duplicate_insight_ids",
        "missing_obligation_ids",
        "duplicate_obligation_ids",
        "invalid_obligation_ids",
    ):
        value = context.get(key)
        if isinstance(value, list):
            identifiers = [str(item).strip() for item in value if str(item).strip()]
            if identifiers:
                parts.append(f"{key}={','.join(identifiers[:8])}")
    return (
        "Independent public-editorial semantic review failed closed: "
        + "; ".join(parts)
    )[:1200]


def _public_editorial_review_issue(
    *,
    report_id: str,
    item: dict[str, Any] | None,
    rule_id: str,
    severity: str,
    hard_fail_class: str,
    explanation: str,
    evidence_ids: list[str] | None = None,
    repair_target: str = "",
    classification: str = "",
) -> PublicEditorialQualityIssue:
    safe_item = item or {}
    retained_evidence_ids = list(
        evidence_ids
        if evidence_ids is not None
        else safe_item.get("evidence_ids") or []
    )
    has_bound_evidence = bool(
        retained_evidence_ids and str(safe_item.get("evidence_text") or "").strip()
    )
    editorial_classification = normalize_claim_classification(classification)
    evidence_absent = (
        rule_id in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_RULE_IDS
        or hard_fail_class in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_CLASSES
    )
    eligible = bool(
        repair_target
        and str(safe_item.get("public_item_id") or "").strip()
        and (
            has_bound_evidence
            or (
                editorial_classification
                in {"analyst_interpretation", "prescriptive_recommendation"}
                and not evidence_absent
            )
        )
    )
    return PublicEditorialQualityIssue(
        report_id=str(report_id),
        rule_id=rule_id,
        severity=severity,
        affected_artifact=str(safe_item.get("artifact") or "public_report"),
        affected_field=str(
            safe_item.get("repair_field") or safe_item.get("field") or "public_items"
        ),
        evidence_ids=retained_evidence_ids,
        explanation=explanation,
        repair_eligible=eligible,
        repair_status="not_requested" if eligible else "abstained",
        repair_target=str(repair_target) if eligible else "",
        public_item_id=str(safe_item.get("public_item_id") or ""),
        hard_fail_class=str(hard_fail_class or ""),
        classification=editorial_classification,
    )


def _validate_original_essential_obligation_assessments(
    *,
    payload: dict[str, Any],
    items: list[dict[str, Any]],
    report_scope: dict[str, Any],
) -> list[str]:
    """Validate semantic coverage of the immutable original plan obligations."""

    if str(report_scope.get("authority") or "").strip() != ("canonical_verified_facts"):
        return []
    coverage = report_scope.get("original_editorial_plan_coverage")
    obligations = (
        coverage.get("original_essential_obligations")
        if isinstance(coverage, dict)
        else None
    )
    if not isinstance(obligations, list) or not obligations:
        raise AppError(
            code="public_editorial_quality_obligation_contract_missing",
            message=(
                "Verified public review lacks immutable original essential "
                "obligation metadata"
            ),
            retryable=False,
        )
    assessments = payload.get("original_essential_obligation_assessments")
    if not isinstance(assessments, list):
        raise AppError(
            code="public_editorial_quality_obligation_review_incomplete",
            message=(
                "Verified public review omitted original essential obligation "
                "assessments"
            ),
            retryable=False,
            context={"expected_obligation_count": len(obligations)},
        )

    expected: dict[str, dict[str, Any]] = {}
    for obligation in obligations:
        if not isinstance(obligation, dict):
            raise AppError(
                code="public_editorial_quality_obligation_contract_invalid",
                message="Original essential obligation is malformed",
                retryable=False,
            )
        theme = str(obligation.get("theme") or obligation.get("id") or "").strip()
        if not theme or theme in expected:
            raise AppError(
                code="public_editorial_quality_obligation_contract_invalid",
                message="Original essential obligations lack unique stable identities",
                retryable=False,
                context={"theme": theme},
            )
        expected[theme] = obligation

    public_item_evidence: dict[str, set[str]] = {}
    malformed_item_evidence: set[str] = set()
    allowed_support_ids: set[str] = set()
    for item in items:
        item_id = str(item.get("public_item_id") or "").strip()
        if not item_id:
            continue
        evidence_ids = {
            str(value).strip()
            for value in item.get("evidence_ids") or []
            if str(value).strip()
        }
        if item.get("artifact") != "insights_final":
            continue
        item_field = str(item.get("field") or "").strip()
        if item_field not in {
            "text",
            "so_what",
            "now_what",
        } and not item_field.startswith("insights:"):
            continue
        aliases = {item_id}
        parts = item_id.split(":")
        if len(parts) >= 3 and parts[0] in {"insight", "insights"}:
            aliases.update(
                {
                    parts[1],
                    f"insight:{parts[1]}",
                    f"insights:{parts[1]}",
                }
            )
        for alias in aliases:
            allowed_support_ids.add(alias)
            public_item_evidence[alias] = evidence_ids
            raw_evidence = item.get("evidence_ids")
            if (
                not isinstance(raw_evidence, list)
                or any(
                    not isinstance(value, str) or not value or value != value.strip()
                    for value in raw_evidence
                )
                or len(raw_evidence) != len(evidence_ids)
            ):
                malformed_item_evidence.add(alias)

    assessment_themes = [
        str(assessment.get("theme") or "").strip()
        for assessment in assessments
        if isinstance(assessment, dict)
    ]
    duplicate_obligation_ids = sorted(
        {
            theme
            for theme in assessment_themes
            if theme and assessment_themes.count(theme) > 1
        }
    )
    missing_obligation_ids = sorted(set(expected) - set(assessment_themes))
    if len(assessments) != len(expected):
        raise AppError(
            code="public_editorial_quality_obligation_review_incomplete",
            message=(
                "Verified public review did not assess every original essential "
                "obligation"
            ),
            retryable=False,
            context={
                "expected_obligation_count": len(expected),
                "actual_obligation_count": len(assessments),
                "missing_obligation_ids": missing_obligation_ids,
                "duplicate_obligation_ids": duplicate_obligation_ids,
            },
        )
    seen: set[str] = set()
    statuses: list[str] = []
    for assessment in assessments:
        if not isinstance(assessment, dict):
            raise AppError(
                code="public_editorial_quality_obligation_review_incomplete",
                message="Original obligation assessment is malformed",
                retryable=False,
            )
        theme = str(assessment.get("theme") or "").strip()
        if theme not in expected or theme in seen:
            raise AppError(
                code="public_editorial_quality_obligation_review_mismatch",
                message=(
                    "Original obligation assessment has an unknown or duplicate theme"
                ),
                retryable=False,
                context={
                    "theme": theme,
                    "invalid_obligation_ids": [theme] if theme not in expected else [],
                    "duplicate_obligation_ids": [theme] if theme in seen else [],
                },
            )
        seen.add(theme)
        status = str(assessment.get("status") or "").strip()
        if status not in {"covered", "partial", "uncovered"}:
            raise AppError(
                code="public_editorial_quality_obligation_review_mismatch",
                message="Original obligation assessment has an invalid status",
                retryable=False,
                context={"theme": theme, "status": status},
            )
        explanation = str(assessment.get("explanation") or "").strip()
        if not _substantive_public_review_reason(explanation):
            raise AppError(
                code="public_editorial_quality_obligation_review_reason_missing",
                message="Original obligation assessment has no substantive explanation",
                retryable=False,
                context={"theme": theme},
            )
        obligation_evidence_ids = {
            str(value).strip()
            for value in expected[theme].get("evidence_ids") or []
            if str(value).strip()
        }
        obligation = expected[theme]
        explicit = (
            "required_evidence_ids" in obligation
            or "alternative_evidence_groups" in obligation
        )
        required_ids = obligation_evidence_ids
        alternative_groups: list[set[str]] = []
        if explicit:
            required = obligation.get("required_evidence_ids")
            groups = obligation.get("alternative_evidence_groups")
            raw_obligation_ids = obligation.get("evidence_ids")
            if not isinstance(required, list) or not isinstance(groups, list):
                raise AppError(
                    code="public_editorial_quality_obligation_contract_invalid",
                    message="Original obligation has malformed evidence requirements",
                    retryable=False,
                    context={"theme": theme},
                )
            valid = (
                isinstance(raw_obligation_ids, list)
                and all(
                    isinstance(value, str) and bool(value) and value == value.strip()
                    for value in raw_obligation_ids
                )
                and len(raw_obligation_ids) == len(obligation_evidence_ids)
            )
            if valid:
                valid = all(
                    isinstance(value, str) and bool(value) and value == value.strip()
                    for value in required
                ) and all(
                    isinstance(group, list)
                    and len(group) >= 2
                    and all(
                        isinstance(value, str)
                        and bool(value)
                        and value == value.strip()
                        for value in group
                    )
                    for group in groups
                )
            if valid:
                declared = required + [value for group in groups for value in group]
                valid = (
                    bool(declared)
                    and len(declared) == len(set(declared))
                    and set(declared) == obligation_evidence_ids
                )
            if not valid:
                raise AppError(
                    code="public_editorial_quality_obligation_contract_invalid",
                    message="Original obligation has malformed evidence requirements",
                    retryable=False,
                    context={"theme": theme},
                )
            required_ids = set(required)
            alternative_groups = [set(group) for group in groups]
            raw_assessment_ids = assessment.get("evidence_ids")
            if not isinstance(raw_assessment_ids, list) or any(
                not isinstance(value, str) or not value or value != value.strip()
                for value in raw_assessment_ids
            ):
                raise AppError(
                    code="public_editorial_quality_obligation_review_evidence_mismatch",
                    message="Original obligation assessment has malformed evidence IDs",
                    retryable=False,
                    context={"theme": theme},
                )
        assessment_evidence_ids = [
            str(value).strip()
            for value in assessment.get("evidence_ids") or []
            if str(value).strip()
        ]
        duplicate_evidence_ids = sorted(
            {
                evidence_id
                for evidence_id in assessment_evidence_ids
                if assessment_evidence_ids.count(evidence_id) > 1
            }
        )
        unauthorized_evidence_ids = sorted(
            set(assessment_evidence_ids) - obligation_evidence_ids
        )
        missing_evidence_ids = sorted(
            obligation_evidence_ids - set(assessment_evidence_ids)
        )
        if duplicate_evidence_ids or unauthorized_evidence_ids:
            raise AppError(
                code="public_editorial_quality_obligation_review_evidence_mismatch",
                message="Original obligation assessment cites unauthorized evidence",
                retryable=False,
                context={
                    "theme": theme,
                    "duplicate_evidence_ids": duplicate_evidence_ids,
                    "unknown_evidence_ids": unauthorized_evidence_ids,
                    "missing_evidence_ids": missing_evidence_ids,
                },
            )
        supporting_ids = [
            str(value).strip()
            for value in assessment.get("supporting_insight_ids") or []
            if str(value).strip()
        ]
        raw_supporting_ids = assessment.get("supporting_insight_ids")
        if explicit and (
            not isinstance(raw_supporting_ids, list)
            or any(
                not isinstance(value, str) or not value or value != value.strip()
                for value in raw_supporting_ids
            )
        ):
            raise AppError(
                code="public_editorial_quality_obligation_review_support_mismatch",
                message="Original obligation assessment has malformed supporting IDs",
                retryable=False,
                context={"theme": theme},
            )
        duplicate_insight_ids = sorted(
            {
                insight_id
                for insight_id in supporting_ids
                if supporting_ids.count(insight_id) > 1
            }
        )
        invalid_insight_ids = sorted(set(supporting_ids) - allowed_support_ids)
        if (
            duplicate_insight_ids
            or invalid_insight_ids
            or (explicit and set(supporting_ids) & malformed_item_evidence)
        ):
            raise AppError(
                code="public_editorial_quality_obligation_review_support_mismatch",
                message=(
                    "Original obligation assessment cites an unknown supporting item"
                ),
                retryable=False,
                context={
                    "theme": theme,
                    "duplicate_insight_ids": duplicate_insight_ids,
                    "invalid_insight_ids": invalid_insight_ids,
                    "missing_evidence_ids": missing_evidence_ids,
                },
            )
        supported_evidence_ids = (
            set().union(*(public_item_evidence[item_id] for item_id in supporting_ids))
            if supporting_ids
            else set()
        )
        unbound_evidence_ids = sorted(
            set(assessment_evidence_ids) - supported_evidence_ids
        )
        if unbound_evidence_ids:
            raise AppError(
                code="public_editorial_quality_obligation_review_support_mismatch",
                message=(
                    "Original obligation evidence is not bound to its supporting items"
                ),
                retryable=False,
                context={
                    "theme": theme,
                    "unbound_evidence_ids": unbound_evidence_ids,
                    "bound_evidence_ids": sorted(
                        supported_evidence_ids & obligation_evidence_ids
                    ),
                    "supporting_insight_ids": supporting_ids,
                    "missing_evidence_ids": missing_evidence_ids,
                },
            )
        if status == "covered" and (
            not required_ids <= set(assessment_evidence_ids)
            or any(
                not group.intersection(assessment_evidence_ids)
                for group in alternative_groups
            )
            or not obligation_evidence_ids
            or not supporting_ids
        ):
            raise AppError(
                code="public_editorial_quality_obligation_review_incomplete",
                message=(
                    "Covered obligation assessment does not account for every "
                    "authorized fact"
                ),
                retryable=False,
                context={
                    "theme": theme,
                    "missing_evidence_ids": missing_evidence_ids,
                },
            )
        if status == "partial" and not assessment_evidence_ids:
            raise AppError(
                code="public_editorial_quality_obligation_review_incomplete",
                message="Partial obligation assessment has no retained evidence",
                retryable=False,
                context={"theme": theme, "missing_evidence_ids": missing_evidence_ids},
            )
        if status == "uncovered" and (assessment_evidence_ids or supporting_ids):
            raise AppError(
                code="public_editorial_quality_obligation_review_status_conflict",
                message=(
                    "Uncovered obligation assessment cannot claim supporting evidence"
                ),
                retryable=False,
                context={"theme": theme},
            )
        statuses.append(status)
    if seen != set(expected):
        raise AppError(
            code="public_editorial_quality_obligation_review_incomplete",
            message="Verified public review omitted an original essential obligation",
            retryable=False,
            context={
                "missing_themes": sorted(set(expected) - seen),
                "missing_obligation_ids": sorted(set(expected) - seen),
            },
        )
    return statuses


def _validate_public_editorial_review_payload(
    payload: object,
    items: list[dict[str, Any]],
    ctx,
    report_scope: dict[str, Any] | None = None,
) -> None:
    if not isinstance(payload, dict) or not isinstance(
        payload.get("report_verdict"), dict
    ):
        raise AppError(
            code="public_editorial_quality_report_review_incomplete",
            message="Public editorial semantic review did not return a report verdict",
            retryable=False,
        )
    validate_schema(
        SchemaValidateRequest(
            schema_version="1.0",
            payload=payload,
            schema_name=_PUBLIC_EDITORIAL_REVIEW_SCHEMA,
        ),
        ctx,
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("verdicts"), list):
        raise AppError(
            code="public_editorial_quality_review_incomplete",
            message="Public editorial semantic review did not return verdicts",
            retryable=False,
        )
    expected = {
        str(item.get("public_item_id") or "").strip(): item
        for item in items
        if str(item.get("public_item_id") or "").strip()
    }
    verdicts = payload["verdicts"]
    expected_item_count = len(expected)
    actual_item_count = len(verdicts)
    actual: dict[str, dict[str, Any]] = {}
    for verdict in verdicts:
        if not isinstance(verdict, dict):
            raise AppError(
                code="public_editorial_quality_review_incomplete",
                message=(
                    "Public editorial semantic review contains a non-object verdict"
                ),
                retryable=False,
                context={
                    "expected_item_count": expected_item_count,
                    "actual_item_count": actual_item_count,
                },
            )
        item_id = str(verdict.get("item_id") or "").strip()
        if item_id not in expected or item_id in actual:
            context = {
                "item_id": item_id,
                "expected_item_count": expected_item_count,
                "actual_item_count": actual_item_count,
            }
            if item_id not in expected and item_id:
                context["unexpected_item_ids"] = [item_id]
            if item_id in actual:
                context["duplicate_item_ids"] = [item_id]
            raise AppError(
                code="public_editorial_quality_review_coverage_mismatch",
                message=(
                    "Public editorial semantic review has unknown or duplicate item IDs"
                ),
                retryable=False,
                context=context,
            )
        reason = str(verdict.get("reason") or "").strip()
        if not _substantive_public_review_reason(reason):
            raise AppError(
                code="public_editorial_quality_review_reason_missing",
                message="Public editorial semantic review reason is not substantive",
                retryable=False,
                context={"item_id": item_id},
            )
        evidence_ids = [
            str(value).strip()
            for value in verdict.get("evidence_ids") or []
            if str(value).strip()
        ]
        status = str(verdict.get("status") or "").strip()
        classification = str(verdict.get("classification") or "").strip()
        severity = str(verdict.get("severity") or "").strip()
        rule_id = str(verdict.get("rule_id") or "").strip()
        hard_fail_class = str(verdict.get("hard_fail_class") or "").strip()
        repair_target = str(verdict.get("repair_target") or "").strip()
        if hard_fail_class == "editorial_only" and (
            status != "fail"
            or normalize_claim_classification(classification)
            not in {"analyst_interpretation", "prescriptive_recommendation"}
        ):
            raise AppError(
                code="public_editorial_quality_review_status_conflict",
                message="Editorial-only disposition conflicts with the item verdict",
                retryable=False,
                context={"item_id": item_id},
            )
        if status == "pass" and (
            severity == "error" or rule_id or hard_fail_class or repair_target
        ):
            raise AppError(
                code="public_editorial_quality_review_status_conflict",
                message=(
                    "A passing public semantic verdict cannot contain failure "
                    "or repair fields"
                ),
                retryable=False,
                context={
                    "item_id": item_id,
                    "status_conflict_type": "item_pass_contains_failure_fields",
                },
            )
        if status in {"fail", "unresolved"} and severity != "error":
            raise AppError(
                code="public_editorial_quality_review_status_conflict",
                message="A failing public semantic verdict must be an error",
                retryable=False,
                context={
                    "item_id": item_id,
                    "status_conflict_type": "item_failure_severity_not_error",
                },
            )
        if status in {"fail", "unresolved"} and not (rule_id or hard_fail_class):
            raise AppError(
                code="public_editorial_quality_review_status_conflict",
                message=(
                    "A failing public semantic verdict must identify a failure "
                    "classification"
                ),
                retryable=False,
                context={
                    "item_id": item_id,
                    "status_conflict_type": "item_failure_classification_missing",
                },
            )
        if status == "pass" and classification == "factual_claim" and not evidence_ids:
            raise AppError(
                code="public_editorial_quality_review_evidence_missing",
                message=(
                    "Passing factual or interpretive public semantic verdicts "
                    "require retained evidence IDs"
                ),
                retryable=False,
                context={"item_id": item_id},
            )
        if (
            status in {"fail", "unresolved"}
            and not evidence_ids
            and rule_id not in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_RULE_IDS
            and hard_fail_class not in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_CLASSES
            and not _unbound_editorial_failure_allowed(
                classification=classification,
                rule_id=rule_id,
                hard_fail_class=hard_fail_class,
                evidence_ids=evidence_ids,
                expected_item=expected[item_id],
            )
        ):
            raise AppError(
                code="public_editorial_quality_review_evidence_missing",
                message=(
                    "Failing or unresolved public semantic verdicts require "
                    "retained evidence IDs unless the verdict explicitly "
                    "classifies evidence as missing or unavailable"
                ),
                retryable=False,
                context={"item_id": item_id},
            )
        allowed_evidence_ids = {
            str(value).strip()
            for value in expected[item_id].get("evidence_ids") or []
            if str(value).strip()
        }
        if not set(evidence_ids).issubset(allowed_evidence_ids):
            raise AppError(
                code="public_editorial_quality_review_evidence_mismatch",
                message=(
                    "Public editorial semantic review cites evidence not bound to "
                    "the item"
                ),
                retryable=False,
                context={"item_id": item_id},
            )
        expected_target = str(expected[item_id].get("repair_target") or "").strip()
        if repair_target and repair_target != expected_target:
            raise AppError(
                code="public_editorial_quality_review_repair_target_mismatch",
                message=(
                    "Public editorial semantic review selected an invalid repair target"
                ),
                retryable=False,
                context={"item_id": item_id},
            )
        actual[item_id] = verdict
    if set(actual) != set(expected):
        raise AppError(
            code="public_editorial_quality_review_coverage_mismatch",
            message="Public editorial semantic review did not cover every public item",
            retryable=False,
            context={
                "missing_item_ids": sorted(set(expected) - set(actual)),
                "unexpected_item_ids": sorted(set(actual) - set(expected)),
                "expected_item_count": expected_item_count,
                "actual_item_count": actual_item_count,
            },
        )

    obligation_statuses: list[str] = []
    if report_scope is not None:
        obligation_statuses = _validate_original_essential_obligation_assessments(
            payload=payload,
            items=items,
            report_scope=report_scope,
        )

    report_verdict = payload["report_verdict"]
    if report_scope is None:
        return
    report_status = str(report_verdict.get("status") or "").strip()
    report_severity = str(report_verdict.get("severity") or "").strip()
    report_rule_id = str(report_verdict.get("rule_id") or "").strip()
    report_hard_fail_class = str(report_verdict.get("hard_fail_class") or "").strip()
    report_reason = str(report_verdict.get("reason") or "").strip()
    if not _substantive_public_review_reason(report_reason):
        raise AppError(
            code="public_editorial_quality_report_review_reason_missing",
            message="Public editorial report verdict reason is not substantive",
            retryable=False,
        )
    if report_status == "pass" and (
        report_severity == "error"
        or report_rule_id
        or report_hard_fail_class
        or str(report_verdict.get("affected_item_id") or "").strip()
        or str(report_verdict.get("repair_target") or "").strip()
    ):
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message="A passing report verdict cannot contain failure or repair fields",
            retryable=False,
            context={"status_conflict_type": "report_pass_contains_failure_fields"},
        )
    if report_status in {"fail", "unresolved"} and report_severity != "error":
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message="A failing report verdict must be an error",
            retryable=False,
            context={"status_conflict_type": "report_failure_severity_not_error"},
        )
    report_evidence_ids = [
        str(value).strip()
        for value in report_verdict.get("evidence_ids") or []
        if str(value).strip()
    ]
    allowed_report_evidence_ids = {
        str(value.get("evidence_id") or "").strip()
        for value in report_scope.get("evidence_context") or []
        if isinstance(value, dict) and str(value.get("evidence_id") or "").strip()
    }
    allowed_report_evidence_ids.update(
        str(value).strip()
        for value in (report_scope.get("verified_facts") or {})
        if str(value).strip()
    )
    if not set(report_evidence_ids).issubset(allowed_report_evidence_ids):
        raise AppError(
            code="public_editorial_quality_report_review_evidence_mismatch",
            message="Public editorial report verdict cites unbound evidence",
            retryable=False,
        )
    if (
        report_status == "pass"
        and not report_evidence_ids
        and allowed_report_evidence_ids
    ):
        raise AppError(
            code="public_editorial_quality_report_review_evidence_missing",
            message="Passing report-level review requires retained source evidence",
            retryable=False,
        )
    dimensions = report_verdict.get("dimensions")
    if not isinstance(dimensions, dict) or set(dimensions) != set(
        _PUBLIC_EDITORIAL_REPORT_DIMENSIONS
    ):
        raise AppError(
            code="public_editorial_quality_report_review_incomplete",
            message="Report-level review did not cover every required dimension",
            retryable=False,
            context={
                "expected_dimension_count": len(_PUBLIC_EDITORIAL_REPORT_DIMENSIONS),
                "actual_dimension_count": (
                    len(dimensions) if isinstance(dimensions, dict) else 0
                ),
            },
        )
    dimension_statuses: list[str] = []
    for dimension_name in _PUBLIC_EDITORIAL_REPORT_DIMENSIONS:
        dimension = dimensions.get(dimension_name)
        if not isinstance(dimension, dict):
            raise AppError(
                code="public_editorial_quality_report_review_incomplete",
                message="Report-level review dimension is malformed",
                retryable=False,
                context={"dimension": dimension_name},
            )
        dimension_status = str(dimension.get("status") or "").strip()
        dimension_reason = str(dimension.get("reason") or "").strip()
        if not _substantive_public_review_reason(dimension_reason):
            raise AppError(
                code="public_editorial_quality_report_review_reason_missing",
                message="Report-level review dimension has no reason",
                retryable=False,
                context={"dimension": dimension_name},
            )
        dimension_statuses.append(dimension_status)
    failed_dimensions = {
        dimension_name
        for dimension_name, dimension_status in zip(
            _PUBLIC_EDITORIAL_REPORT_DIMENSIONS, dimension_statuses, strict=True
        )
        if dimension_status != "pass"
    }
    if report_hard_fail_class == "editorial_only" and (
        report_status != "fail"
        or not failed_dimensions
        or not failed_dimensions <= _PUBLIC_EDITORIAL_ONLY_DIMENSIONS
        or "unresolved" in dimension_statuses
    ):
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message="Editorial-only disposition conflicts with report dimensions",
            retryable=False,
        )
    if report_status == "pass" and any(
        status != "pass" for status in dimension_statuses
    ):
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message="A passing report verdict must pass every required dimension",
            retryable=False,
            context={"status_conflict_type": "report_pass_has_nonpassing_dimension"},
        )
    if report_status == "pass" and any(
        status != "covered" for status in obligation_statuses
    ):
        raise AppError(
            code="public_editorial_quality_obligation_review_status_conflict",
            message=(
                "A passing report verdict must cover every original essential "
                "obligation"
            ),
            retryable=False,
            context={"status_conflict_type": "report_pass_has_uncovered_obligation"},
        )
    if report_status in {"fail", "unresolved"} and all(
        status == "pass" for status in dimension_statuses
    ):
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message="A failed report verdict must identify a failed dimension",
            retryable=False,
            context={"status_conflict_type": "report_failure_has_no_failed_dimension"},
        )
    report_editorial_only = bool(
        report_status in {"fail", "unresolved"}
        and not report_evidence_ids
        and (
            report_hard_fail_class.casefold() == "editorial_only"
            or (
                report_hard_fail_class.casefold() == "report_editorial_acceptance"
                and report_rule_id.startswith("public_editorial_quality.report_")
            )
        )
        and failed_dimensions
        and failed_dimensions <= _PUBLIC_EDITORIAL_ONLY_DIMENSIONS
    )
    if (
        report_status in {"fail", "unresolved"}
        and not report_evidence_ids
        and report_rule_id not in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_RULE_IDS
        and report_hard_fail_class not in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_CLASSES
        and not report_editorial_only
    ):
        raise AppError(
            code="public_editorial_quality_report_review_evidence_missing",
            message=(
                "Failing or unresolved report-level review requires retained "
                "evidence unless the failed dimensions are purely editorial"
            ),
            retryable=False,
        )
    affected_item_id = str(report_verdict.get("affected_item_id") or "").strip()
    if affected_item_id and affected_item_id not in expected:
        raise AppError(
            code="public_editorial_quality_report_review_target_mismatch",
            message="Report-level review selected an unknown affected item",
            retryable=False,
            context={"item_id": affected_item_id},
        )
    repair_target = str(report_verdict.get("repair_target") or "").strip()
    repair_items = report_verdict.get("repair_items") or []
    if repair_items:
        if (
            report_status not in {"fail", "unresolved"}
            or report_hard_fail_class
            not in {
                "editorial_quality",
                "report_editorial_acceptance",
                "editorial_only",
                "coverage_gap",
            }
            or (
                report_hard_fail_class == "coverage_gap"
                and "material_coverage" not in failed_dimensions
            )
            or not failed_dimensions.intersection({"analytical_depth", "distinctness"})
            or affected_item_id
            or repair_target
        ):
            raise AppError(
                code="public_editorial_quality_report_review_target_mismatch",
                message=(
                    "Collective editorial repairs require an untargeted "
                    "failing report verdict"
                ),
                retryable=False,
            )
        nominated_ids: set[str] = set()
        for nomination in repair_items:
            item_id = str(nomination.get("item_id") or "").strip()
            item = expected.get(item_id)
            target = str(nomination.get("repair_target") or "").strip()
            evidence_ids = [
                str(value).strip() for value in nomination.get("evidence_ids") or []
            ]
            allowed_ids = {
                str(value).strip() for value in (item or {}).get("evidence_ids") or []
            }
            if (
                not item
                or item_id in nominated_ids
                or not target
                or item.get("artifact") != "insights_final"
                or target != "insights_bundle"
                or str(actual[item_id].get("classification") or "").strip()
                not in {"analyst_interpretation", "prescriptive_recommendation"}
                or (
                    actual[item_id].get("status") != "pass"
                    and actual[item_id].get("hard_fail_class")
                    not in {"editorial_quality", "editorial_only"}
                )
                or not str(
                    item.get("repair_field") or item.get("field") or ""
                ).endswith((".so_what", ".now_what"))
                or not str(item.get("evidence_text") or "").strip()
                or target != str(item.get("repair_target") or "").strip()
                or not str(nomination.get("reason") or "").strip()
                or not evidence_ids
                or not all(evidence_ids)
                or len(set(evidence_ids)) != len(evidence_ids)
                or not set(evidence_ids).issubset(allowed_ids)
            ):
                raise AppError(
                    code="public_editorial_quality_report_review_target_mismatch",
                    message=(
                        "Collective editorial repair nomination has invalid "
                        "scope or evidence"
                    ),
                    retryable=False,
                    context={"item_id": item_id},
                )
            nominated_ids.add(item_id)
    if repair_target and not affected_item_id:
        raise AppError(
            code="public_editorial_quality_report_review_target_mismatch",
            message="Unlocalized report-level defects cannot request repair",
            retryable=False,
        )
    if affected_item_id:
        affected_verdict = actual[affected_item_id]
        if repair_target and str(affected_verdict.get("status") or "").strip() not in {
            "fail",
            "unresolved",
        }:
            raise AppError(
                code="public_editorial_quality_report_review_target_mismatch",
                message=(
                    "A targeted report-level repair must identify an item with "
                    "a failing or unresolved item verdict"
                ),
                retryable=False,
                context={"item_id": affected_item_id},
            )
        expected_target = str(
            expected[affected_item_id].get("repair_target") or ""
        ).strip()
        if repair_target and repair_target != expected_target:
            raise AppError(
                code="public_editorial_quality_report_review_target_mismatch",
                message="Report-level review selected an invalid repair target",
                retryable=False,
                context={"item_id": affected_item_id},
            )
        if repair_target:
            item_repair_target = str(
                affected_verdict.get("repair_target") or ""
            ).strip()
            if item_repair_target != repair_target:
                raise AppError(
                    code="public_editorial_quality_report_review_target_mismatch",
                    message=(
                        "A targeted report-level repair must match the affected "
                        "item's authorized repair target"
                    ),
                    retryable=False,
                    context={"item_id": affected_item_id},
                )
            localized_targets = {
                item_id
                for item_id, verdict in actual.items()
                if str(verdict.get("repair_target") or "").strip()
            }
            if localized_targets != {affected_item_id}:
                raise AppError(
                    code="public_editorial_quality_report_review_target_mismatch",
                    message=(
                        "A report-level repair must have one unique localized "
                        "item target"
                    ),
                    retryable=False,
                    context={"item_id": affected_item_id},
                )
        item_evidence_ids = {
            str(value).strip()
            for value in expected[affected_item_id].get("evidence_ids") or []
            if str(value).strip()
        }
        if not set(report_evidence_ids).issubset(item_evidence_ids):
            raise AppError(
                code="public_editorial_quality_report_review_evidence_mismatch",
                message=(
                    "A targeted report-level repair must retain the affected "
                    "item's evidence bindings"
                ),
                retryable=False,
                context={"item_id": affected_item_id},
            )
    if report_status in {"fail", "unresolved"} and not (
        report_rule_id or report_hard_fail_class
    ):
        raise AppError(
            code="public_editorial_quality_report_review_status_conflict",
            message=("A failing report verdict must identify a failure classification"),
            retryable=False,
            context={"status_conflict_type": "report_failure_classification_missing"},
        )


def _public_editorial_semantic_review(
    *,
    runtime: ReportRuntimeState,
    artifacts: Dict[str, Any],
    ctx,
    openai_client: Any,
    verified_source_identity: str = "",
    verified_fact_digest: str = "",
    evidence_packs: Dict[str, Any] | None = None,
    semantic_review_reuse: _PublicEditorialReviewReuse | None = None,
    semantic_review_capture: list[_PublicEditorialReviewReuse] | None = None,
) -> list[PublicEditorialQualityIssue]:
    """Ask the existing structured-output path to judge public semantics.

    Deterministic code owns item identity, evidence membership, schema and
    retry/reuse bookkeeping.  The model owns the semantic pass/fail decision.
    """

    report_id = str(runtime.file.file_id)
    source_id = str(
        verified_source_identity or getattr(runtime.ctx, "source_identity_id", "") or ""
    ).strip()
    items = public_editorial_semantic_review_items(artifacts)
    if not items:
        # A report with no public editorial surfaces has nothing for this
        # review to assess. Existing artifact completeness/readiness gates own
        # whether that absence is acceptable; do not turn an intentionally
        # abstained non-public family into a semantic-review failure.
        empty_identity = _public_editorial_review_input_identity(
            source_identity=source_id,
            verified_fact_digest=verified_fact_digest,
            relevant_input_hash=sha256_json(
                {"public_items": [], "report_id": report_id}
            ),
            configuration_policy_hash="no_public_editorial_items",
            prompt_content_hash="",
            execution_identity="",
        )
        _capture_public_editorial_review(
            semantic_review_capture,
            input_identity=empty_identity,
            issues=[],
        )
        return []
    report_scope = public_editorial_report_review_scope(
        artifacts,
        items,
        source_identity=source_id,
        verified_fact_digest=verified_fact_digest,
        evidence_packs=evidence_packs,
    )
    review_items: list[dict[str, Any]] = []
    for item in items:
        review_item: dict[str, Any] = {
            "item_id": str(item.get("public_item_id") or "").strip(),
            "artifact": str(item.get("artifact") or ""),
            "field": str(item.get("field") or ""),
            "text": str(item.get("text") or ""),
            "evidence_ids": list(item.get("evidence_ids") or []),
            "evidence_text": str(item.get("evidence_text") or ""),
            "allowed_repair_target": str(item.get("repair_target") or "").strip(),
            "repair_target": str(item.get("repair_target") or "").strip(),
        }
        verified_facts = item.get("verified_facts")
        if isinstance(verified_facts, dict) and verified_facts:
            review_item["verified_fact_ids"] = sorted(
                str(value).strip() for value in verified_facts if str(value).strip()
            )
        public_copy_context = item.get("public_copy_context")
        if isinstance(public_copy_context, str) and public_copy_context:
            review_item["public_copy_context"] = public_copy_context
        review_items.append(review_item)
    relevant_input_hash = sha256_json(
        {
            "public_items": review_items,
            "report_scope": report_scope,
            "validator": _PUBLIC_EDITORIAL_REVIEW_VALIDATOR,
        }
    )
    if openai_client is None:
        unresolved_issues = [
            _public_editorial_review_issue(
                report_id=report_id,
                item=None,
                rule_id="public_editorial_quality.semantic_review_unresolved",
                severity="error",
                hard_fail_class="semantic_review_unresolved",
                explanation=(
                    "Independent public-editorial semantic review was not configured; "
                    "publication cannot rely on deterministic semantic heuristics."
                ),
            )
        ]
        no_client_identity = _public_editorial_review_input_identity(
            source_identity=source_id,
            verified_fact_digest=verified_fact_digest,
            relevant_input_hash=relevant_input_hash,
            configuration_policy_hash="semantic_review_unconfigured",
            prompt_content_hash="",
            execution_identity="",
        )
        _capture_public_editorial_review(
            semantic_review_capture,
            input_identity=no_client_identity,
            issues=unresolved_issues,
        )
        return unresolved_issues
    prompt_bundle = prepare_prompt_bundle(
        namespace=_PUBLIC_EDITORIAL_REVIEW_NAMESPACE,
        settings=runtime.settings,
        ctx=ctx,
        prompt_client=prompt_service,
        system_variables={
            "verified_mode": report_scope.get("authority") == "canonical_verified_facts"
        },
        user_variables={
            "public_items_json": json.dumps(
                {"public_items": review_items, "report_scope": report_scope},
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
            )
        },
        reload_if_changed=True,
    )
    output_schema = provider_output_schema(_PUBLIC_EDITORIAL_REVIEW_SCHEMA)
    configuration_policy_hash = sha256_json(
        {
            "execution_policy_hash": prompt_bundle.execution_policy.policy_hash,
            "execution_policy": asdict(prompt_bundle.execution_policy.policy),
            "routing_policy": asdict(prompt_bundle.routing_decision),
        }
    )
    input_identity = _public_editorial_review_input_identity(
        source_identity=source_id,
        verified_fact_digest=verified_fact_digest,
        relevant_input_hash=relevant_input_hash,
        configuration_policy_hash=configuration_policy_hash,
        prompt_content_hash=prompt_bundle.prompt_content_hash,
        execution_identity=prompt_bundle.execution_identity.execution_identity,
    )
    if (
        semantic_review_reuse is not None
        and semantic_review_reuse.input_identity == input_identity
    ):
        reused_issues = list(semantic_review_reuse.issues)
        _capture_public_editorial_review(
            semantic_review_capture,
            input_identity=input_identity,
            issues=reused_issues,
        )
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="public_editorial_quality_semantic_review_reused",
                module=logger.name,
                fields={
                    "file_id": report_id,
                    "input_identity": input_identity,
                    "issue_count": len(reused_issues),
                },
            )
        )
        return reused_issues
    reused_payload: dict[str, Any] | None = None
    if source_id:
        reuse = read_reusable_prompt_family(
            PromptFamilyReuseRequest(
                schema_version=PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                db_path=runtime.settings.reports_db,
                output_dir=runtime.settings.output_dir,
                report_id=report_id,
                report_slug=runtime.report_name,
                source_id=source_id,
                family_id=_PUBLIC_EDITORIAL_REVIEW_NAMESPACE,
                family_schema_version=_PUBLIC_EDITORIAL_REVIEW_SCHEMA_VERSION,
                processing_version="report_generation_checkpoint_v2",
                prompt_content_hash=prompt_bundle.prompt_content_hash,
                execution_identity=prompt_bundle.execution_identity.execution_identity,
                model_provider=str(prompt_bundle.execution_policy.policy.provider),
                model_name=prompt_bundle.resolved_model,
                model_policy_namespace="report_vs",
                routing_policy_version=prompt_bundle.execution_policy.policy_hash,
                validator_version=_PUBLIC_EDITORIAL_REVIEW_VALIDATOR,
                relevant_input_hash=relevant_input_hash,
                configuration_policy_hash=configuration_policy_hash,
            ),
            ctx,
        )
        if reuse.reusable:
            if not isinstance(reuse.output_payload, dict):
                candidate = None
            else:
                candidate = dict(reuse.output_payload)
            if candidate is not None:
                try:
                    _validate_public_editorial_review_payload(
                        candidate, items, ctx, report_scope
                    )
                except AppError:
                    pass
                else:
                    reused_payload = candidate

    recovery_attempted = False

    def call_model(mode: str, original_response: str, schema_errors: str):
        nonlocal recovery_attempted
        if mode != "primary":
            recovery_attempted = True
        bundle = prompt_bundle
        if mode != "primary":
            bundle = recovery_prompt_bundle(
                mode=mode,
                artifact_family="public_editorial_quality",
                schema_errors=schema_errors,
                original_response=original_response,
                output_schema=output_schema,
                source_evidence={
                    "public_items": review_items,
                    "report_scope": report_scope,
                },
                settings=runtime.settings,
                ctx=ctx,
                prompt_client=prompt_service,
                vector_store_id=None,
                public_editorial_authority_instructions=prompt_bundle.system_prompt,
            )
        return invoke_structured_output_model(
            openai_client=openai_client,
            prompt_bundle=bundle,
            settings=runtime.settings,
            ctx=ctx,
            vector_store_id=None,
            report_id=report_id,
            artifact_family="public_editorial_quality",
            stage=f"public_editorial_quality_{mode}",
            publisher_name=runtime.publisher_name,
            report_name=runtime.source_report_name or runtime.report_title,
            source_url=runtime.source_url,
            output_schema=output_schema,
            output_schema_identity=_PUBLIC_EDITORIAL_REVIEW_OUTPUT_SCHEMA_IDENTITY,
            repair_attempt={"primary": 0, "model_repair": 1, "regeneration": 2}[mode],
        )

    try:
        if reused_payload is None:
            recovery = execute_structured_output(
                StructuredOutputExecutionRequest(
                    schema_version="1.0",
                    report_id=report_id,
                    artifact_family="public_editorial_quality",
                    schema_name=_PUBLIC_EDITORIAL_REVIEW_SCHEMA,
                    model=prompt_bundle.resolved_model,
                    workflow="report_analysis",
                    prompt_family=prompt_bundle.routing_decision.namespace,
                    terminal_failure_code="public_editorial_quality_review_invalid_json",
                ),
                ctx,
                call_model=call_model,
                normalize_payload=lambda payload: (
                    dict(payload) if isinstance(payload, dict) else payload
                ),
                validate_payload=lambda payload: (
                    _validate_public_editorial_review_payload(
                        payload, items, ctx, report_scope
                    )
                ),
                is_substantive=lambda payload: (
                    isinstance(payload, dict)
                    and bool(payload.get("verdicts"))
                    and isinstance(payload.get("report_verdict"), dict)
                ),
                model_pricing=runtime.settings.model_pricing,
            )
            payload = recovery.payload
        else:
            payload = reused_payload
        _validate_public_editorial_review_payload(payload, items, ctx, report_scope)
    except AppError as exc:
        if exc.retryable:
            raise
        unresolved_issues = [
            _public_editorial_review_issue(
                report_id=report_id,
                item=None,
                rule_id="public_editorial_quality.semantic_review_unresolved",
                severity="error",
                hard_fail_class="semantic_review_unresolved",
                explanation=_public_editorial_review_failure_explanation(exc),
            )
        ]
        _capture_public_editorial_review(
            semantic_review_capture,
            input_identity=input_identity,
            issues=unresolved_issues,
        )
        return unresolved_issues

    if reused_payload is None and source_id and not recovery_attempted:
        materialize_prompt_family(
            PromptFamilyMaterializationRequest(
                schema_version=PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                db_path=runtime.settings.reports_db,
                output_dir=runtime.settings.output_dir,
                report_id=report_id,
                report_slug=runtime.report_name,
                source_id=source_id,
                family_id=_PUBLIC_EDITORIAL_REVIEW_NAMESPACE,
                family_schema_version=_PUBLIC_EDITORIAL_REVIEW_SCHEMA_VERSION,
                processing_version="report_generation_checkpoint_v2",
                output_payload=payload,
                system_prompt_hash=prompt_bundle.prompt_set.system.sha256,
                user_prompt_hash=prompt_bundle.prompt_set.user.sha256,
                prompt_content_hash=prompt_bundle.prompt_content_hash,
                prompt_dependency_manifest=asdict(prompt_bundle.dependency_manifest),
                execution_identity=prompt_bundle.execution_identity.execution_identity,
                execution_identity_manifest=asdict(prompt_bundle.execution_identity),
                prompt_policy_version=prompt_bundle.prompt_content_hash,
                model_name=prompt_bundle.resolved_model,
                model_provider=str(prompt_bundle.execution_policy.policy.provider),
                model_policy_namespace="report_vs",
                routing_policy_version=prompt_bundle.execution_policy.policy_hash,
                relevant_input_hash=relevant_input_hash,
                configuration_policy_hash=configuration_policy_hash,
                validator_version=_PUBLIC_EDITORIAL_REVIEW_VALIDATOR,
                validation_status="pass",
            ),
            ctx,
        )

    verdict_by_id = {
        str(verdict["item_id"]): verdict for verdict in payload["verdicts"]
    }
    item_by_id = {str(item.get("public_item_id")): item for item in items}
    issues: list[PublicEditorialQualityIssue] = []
    for item_id, verdict in sorted(verdict_by_id.items()):
        if verdict["status"] == "pass":
            continue
        raw_rule_id = str(verdict.get("rule_id") or "").strip()
        rule_id = (
            raw_rule_id
            if (
                raw_rule_id in _PUBLIC_EDITORIAL_EVIDENCE_ABSENCE_RULE_IDS
                or _PUBLIC_EDITORIAL_SEMANTIC_RULE_ID.fullmatch(raw_rule_id)
            )
            else "public_editorial_quality.semantic_review"
        )
        issues.append(
            _public_editorial_review_issue(
                report_id=report_id,
                item=item_by_id[item_id],
                rule_id=rule_id,
                severity=str(verdict.get("severity") or "error").strip(),
                hard_fail_class=(
                    str(verdict.get("hard_fail_class") or "").strip()
                    or "semantic_review_unresolved"
                ),
                explanation=str(verdict.get("reason") or "").strip(),
                evidence_ids=[
                    str(value).strip()
                    for value in verdict.get("evidence_ids") or []
                    if str(value).strip()
                ],
                repair_target=str(verdict.get("repair_target") or "").strip(),
                classification=str(verdict.get("classification") or "").strip(),
            )
        )
    report_verdict = payload.get("report_verdict")
    if isinstance(report_verdict, dict) and report_verdict.get("status") != "pass":
        report_dimensions = report_verdict.get("dimensions") or {}
        dimension_reason_parts: list[str] = []
        for dimension in _PUBLIC_EDITORIAL_REPORT_DIMENSIONS:
            dimension_value = report_dimensions.get(dimension, {})
            if str(dimension_value.get("status") or "").strip() != "pass":
                dimension_reason_parts.append(
                    f"{dimension}: {str(dimension_value.get('reason') or '').strip()}"
                )
        dimension_reasons = "; ".join(dimension_reason_parts)
        report_reason = str(report_verdict.get("reason") or "").strip()
        if dimension_reasons:
            report_reason = f"{report_reason} Dimensions: {dimension_reasons}"
        affected_item_id = str(report_verdict.get("affected_item_id") or "").strip()
        for nomination in report_verdict.get("repair_items") or []:
            item_id = str(nomination["item_id"]).strip()
            issues.append(
                _public_editorial_review_issue(
                    report_id=report_id,
                    item=item_by_id[item_id],
                    rule_id="public_editorial_quality.semantic_collective_editorial_repair",
                    severity="error",
                    hard_fail_class=str(
                        report_verdict.get("hard_fail_class") or ""
                    ).strip(),
                    explanation=str(nomination["reason"]).strip(),
                    evidence_ids=list(nomination["evidence_ids"]),
                    repair_target=str(nomination["repair_target"]).strip(),
                    classification=str(
                        verdict_by_id[item_id].get("classification") or ""
                    ).strip(),
                )
            )
        issues.append(
            _public_editorial_review_issue(
                report_id=report_id,
                item=item_by_id.get(affected_item_id),
                rule_id=(
                    str(report_verdict.get("rule_id") or "").strip()
                    if str(report_verdict.get("rule_id") or "")
                    .strip()
                    .startswith("public_editorial_quality.")
                    else "public_editorial_quality.report_acceptance"
                ),
                severity=str(report_verdict.get("severity") or "error").strip(),
                hard_fail_class=(
                    str(report_verdict.get("hard_fail_class") or "").strip()
                    or "report_editorial_acceptance"
                ),
                explanation=report_reason,
                evidence_ids=[
                    str(value).strip()
                    for value in report_verdict.get("evidence_ids") or []
                    if str(value).strip()
                ],
                repair_target=str(report_verdict.get("repair_target") or "").strip(),
                classification=str(
                    verdict_by_id.get(affected_item_id, {}).get("classification") or ""
                ).strip(),
            )
        )
    _capture_public_editorial_review(
        semantic_review_capture,
        input_identity=input_identity,
        issues=issues,
    )
    return issues


def _evaluate_and_store_public_editorial_quality(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    artifacts: Dict[str, Any],
    pack_name: str,
    ctx,
    openai_client=None,
    verified_source_identity: str = "",
    verified_fact_digest: str = "",
    evidence_packs: Dict[str, Any] | None = None,
    semantic_review_reuse: _PublicEditorialReviewReuse | None = None,
    semantic_review_capture: list[_PublicEditorialReviewReuse] | None = None,
) -> tuple[ValidationReport | None, str]:
    """Persist technical checks plus the independent semantic release gate."""
    if not isinstance(artifacts, dict):
        return None, ""
    canonical_source_identity = verified_source_identity
    canonical_fact_digest = verified_fact_digest
    if verified_source_identity:
        authority = build_verified_authority_context(
            artifacts,
            expected_source_identity=verified_source_identity,
        )
        if verified_fact_digest and (
            authority.verified_fact_digest != verified_fact_digest
        ):
            raise AppError(
                code="verified_fact_snapshot_invalid",
                message="Verified-facts editorial review received a stale fact digest",
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        canonical_source_identity = authority.source_identity
        canonical_fact_digest = authority.verified_fact_digest
    quality = evaluate_public_editorial_quality(
        report_id=str(runtime.file.file_id),
        artifacts=artifacts,
        disabled_rule_waivers=getattr(
            runtime.settings, "public_editorial_quality_disabled_rule_waivers", {}
        ),
    )
    semantic_issues = _public_editorial_semantic_review(
        runtime=runtime,
        artifacts=artifacts,
        ctx=ctx,
        openai_client=openai_client,
        verified_source_identity=canonical_source_identity,
        verified_fact_digest=canonical_fact_digest,
        evidence_packs=evidence_packs,
        semantic_review_reuse=semantic_review_reuse,
        semantic_review_capture=semantic_review_capture,
    )
    if semantic_issues:
        quality = replace(
            quality,
            issues=[*quality.issues, *semantic_issues],
            status="fail",
            publishable=False,
            hard_fail_count=quality.hard_fail_count
            + sum(bool(issue.hard_fail_class) for issue in semantic_issues),
        )
    stored = dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            payload=quality_report_payload(quality),
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path
    rule_ids = sorted({issue.rule_id for issue in quality.issues})
    logger.info(
        log_event(
            ctx,
            role="orchestrator",
            event="public_editorial_quality_evaluated",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "status": quality.status,
                "issue_count": len(quality.issues),
                "rule_ids": rule_ids,
                "validator_version": quality.validator_version,
                "quality_report_path": stored,
            },
        )
    )
    if quality.status == "fail":
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="public_editorial_quality_blocked",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "rule_ids": rule_ids,
                    "repairable_issue_count": sum(
                        issue.repair_eligible for issue in quality.issues
                    ),
                    "abstained_issue_count": sum(
                        issue.repair_status == "abstained" for issue in quality.issues
                    ),
                },
            )
        )
    if quality.disabled_rule_waivers:
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="public_editorial_quality_rule_waived",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "rule_ids": sorted(quality.disabled_rule_waivers),
                    "waiver_count": len(quality.disabled_rule_waivers),
                },
            )
        )
    issues = merge_public_editorial_quality_validation(
        ValidationReport(
            schema_version="1.1",
            status="pass",
            issues=[],
            severity="pass",
        ),
        quality,
    )
    return issues, stored


def _merge_public_editorial_quality(
    validation: ValidationReport,
    editorial_validation: ValidationReport | None,
    *,
    replace_existing: bool = False,
) -> ValidationReport:
    if editorial_validation is None:
        return validation
    all_existing_issues = list(validation.issues)
    existing_issues = (
        [
            issue
            for issue in all_existing_issues
            if not str(issue.rule_id or "").startswith("public_editorial_quality.")
        ]
        if replace_existing
        else all_existing_issues
    )
    validation_status = str(validation.status or "").strip().casefold()
    validation_failed = validation_status not in {"pass", "passed"}
    editorial_issue_prefix = "public_editorial_quality."
    existing_issues_are_editorial_only = bool(all_existing_issues) and all(
        str(issue.rule_id or "").startswith(editorial_issue_prefix)
        for issue in all_existing_issues
    )
    technical_failure = validation_failed and not (
        replace_existing and existing_issues_are_editorial_only
    )
    base_status = "fail" if technical_failure else "pass"
    base_severity = str(validation.severity or "").strip().casefold()
    if replace_existing:
        if any(
            str(issue.severity or "").strip().casefold() == "error"
            for issue in existing_issues
        ):
            base_status = "fail"
        if any(
            str(issue.severity or "").strip().casefold() == "error"
            for issue in existing_issues
        ):
            base_severity = "error"
        elif any(
            str(issue.severity or "").strip().casefold() == "warning"
            for issue in existing_issues
        ):
            base_severity = "warning"
        elif technical_failure and base_severity not in {"error", "warning", "info"}:
            # A failed technical validation without a usable diagnostic must
            # remain visibly blocking instead of becoming a diagnostic-free
            # pass during editorial-status reconciliation.
            base_severity = "error"
        elif not technical_failure:
            base_severity = "pass"
    elif base_severity not in {"error", "warning", "info"}:
        base_severity = "error" if technical_failure else "pass"
    editorial_status = str(editorial_validation.status or "").strip().casefold()
    editorial_failed = editorial_status not in {"pass", "passed"}
    return ValidationReport(
        schema_version=validation.schema_version,
        status="fail" if base_status == "fail" or editorial_failed else "pass",
        issues=existing_issues
        + [
            issue
            for issue in editorial_validation.issues
            if issue not in existing_issues
        ],
        severity=(
            "error"
            if (
                base_severity == "error"
                or str(editorial_validation.severity or "").strip().casefold()
                == "error"
            )
            else (
                "warning"
                if (
                    base_severity == "warning"
                    or str(editorial_validation.severity or "").strip().casefold()
                    == "warning"
                )
                else base_severity
            )
        ),
        source_path=validation.source_path,
    )


def _accepts_keyword(callable_obj, keyword: str) -> bool:
    try:
        parameters = inspect.signature(callable_obj).parameters
    except (TypeError, ValueError):
        return False
    return keyword in parameters or any(
        parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in parameters.values()
    )


def _validation_error_identity(error: Exception) -> tuple[str, str, str]:
    """Return bounded, non-content identity fields for validation failures."""
    error_code = (
        str(error.code)
        if isinstance(error, AppError)
        and re.fullmatch(r"[a-z0-9_.-]{1,80}", str(error.code or ""))
        else "validation_unexpected_error"
    )
    cause = error.cause if isinstance(error, AppError) and error.cause else error
    cause_code = ""
    if isinstance(cause, AppError):
        if re.fullmatch(r"[a-z0-9_.-]{1,80}", str(cause.code or "")):
            cause_code = str(cause.code)
        cause = cause.cause or cause
    cause_type = re.sub(r"[^A-Za-z0-9_.-]", "", type(cause).__name__)[:80]
    return error_code, cause_code, cause_type or "Exception"


def _safe_validation_retry_context(error: AppError) -> dict[str, str | float]:
    """Preserve recognized retry policy without copying arbitrary error context."""
    context = error.context if isinstance(error.context, dict) else {}
    safe: dict[str, str | float] = {}
    decision = str(context.get("retry_decision") or "").strip().lower()
    if decision in {"defer", "abort"}:
        safe["retry_decision"] = decision
    next_action = str(context.get("next_action") or "").strip().lower()
    if re.fullmatch(r"[a-z][a-z0-9_]{0,79}", next_action):
        safe["next_action"] = next_action
    for field in ("retry_after_seconds", "defer_seconds"):
        raw_value = context.get(field)
        if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float, str)):
            continue
        try:
            delay = float(raw_value)
        except (TypeError, ValueError, OverflowError):
            continue
        if math.isfinite(delay) and 0 <= delay <= 86_400:
            safe[field] = delay
    return safe


def _run_validation_with_fallback(
    *,
    runtime: ReportRuntimeState,
    mode_ctx,
    dependencies: ReportAnalysisDependencies,
    validation_req: ValidationRequest,
    pack_name: str,
    openai_client=None,
) -> ValidationReport:
    validation_attempts = 0
    kwargs = {}
    if openai_client is not None and _accepts_keyword(
        dependencies.run_validation, "openai_client"
    ):
        kwargs["openai_client"] = openai_client

    def run_validation() -> ValidationReport:
        nonlocal validation_attempts
        validation_attempts += 1
        try:
            return dependencies.run_validation(
                validation_req,
                runtime.settings,
                child_context(mode_ctx, task_id=f"{mode_ctx.task_id}:{pack_name}"),
                pack_name=pack_name,
                report_name=runtime.report_name,
                md5=runtime.md5,
                **kwargs,
            )
        except AppError as exc:
            error_code, cause_code, cause_type = _validation_error_identity(exc)
            raise AppError(
                code=error_code,
                message="Report validation execution failed",
                retryable=exc.retryable,
                severity=exc.severity,
                context={
                    "report_id": runtime.file.file_id,
                    "pack_name": pack_name,
                    "attempt_number": validation_attempts,
                    "cause_code": cause_code,
                    "cause_type": cause_type,
                    **_safe_validation_retry_context(exc),
                },
                cause=exc,
            ) from exc

    retry_policy = RetryPolicy(
        retries=1,
        base_delay_seconds=0.5,
        backoff_step_seconds=0.5,
        jitter_seconds=0.25,
    )
    try:
        result = run_with_retry(
            step_name=f"report_analysis_validation:{pack_name}",
            operation=run_validation,
            ctx=mode_ctx,
            logger=logger,
            module_name=logger.name,
            policy=retry_policy,
            retry_event="validation_retry",
            failure_event="validation_retry_exhausted",
            retry_fields_builder=lambda exc, attempt: {
                "step": f"report_analysis_validation:{pack_name}",
                "attempt": attempt + 1,
                "file_id": runtime.file.file_id,
                "pack_name": pack_name,
                "error_code": _validation_error_identity(exc)[0],
            },
            failure_fields_builder=lambda exc, attempt, retryable: {
                "step": f"report_analysis_validation:{pack_name}",
                "attempt": attempt + 1,
                "file_id": runtime.file.file_id,
                "pack_name": pack_name,
                "error_code": _validation_error_identity(exc)[0],
                "retryable": retryable,
            },
        )
        structural_code = _verified_structural_report_code(validation_req, result)
        if structural_code:
            raise AppError(
                code=structural_code,
                message="Verified-facts authority validation failed structurally",
                retryable=False,
                context={"report_id": runtime.file.file_id, "pack_name": pack_name},
            )
        return result
    except AppError as exc:
        error_code, cause_code, cause_type = _validation_error_identity(exc)
        if _verified_validation_request(validation_req) and error_code in (
            _VERIFIED_STRUCTURAL_VALIDATION_CODES
        ):
            raise AppError(
                code=error_code,
                message="Verified-facts authority validation failed structurally",
                retryable=False,
                severity=exc.severity,
                context={
                    "report_id": runtime.file.file_id,
                    "pack_name": pack_name,
                    "cause_code": cause_code,
                    "cause_type": cause_type,
                },
                cause=exc,
            ) from exc
        if exc.retryable:
            logger.warning(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="validation_retryable_error_propagated",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "pack_name": pack_name,
                        "error_code": error_code,
                        "cause_code": cause_code,
                        "cause_type": cause_type,
                        "attempt_count": validation_attempts,
                        "retryable": True,
                    },
                )
            )
            raise
        failure_code = error_code
        failure_message = f"Validation execution failed ({failure_code})."
        log_fields = {
            "error_code": failure_code,
            "cause_code": cause_code,
            "cause_type": cause_type,
            "retryable": False,
        }
    except Exception as exc:
        failure_code, cause_code, cause_type = _validation_error_identity(exc)
        failure_message = f"Validation execution failed unexpectedly ({cause_type})."
        log_fields = {
            "error_code": failure_code,
            "cause_code": cause_code,
            "cause_type": cause_type,
            "retryable": False,
        }

    logger.info(
        log_event(
            mode_ctx,
            role="orchestrator",
            event="validation_failed",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "mode": runtime.analysis_mode,
                "pack_name": pack_name,
                **log_fields,
            },
        )
    )
    fallback_path = dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            report_slug=runtime.report_name,
        ),
        mode_ctx,
    ).output_path
    fallback_report = ValidationReport(
        schema_version="1.1",
        status="fail",
        issues=[
            ValidationIssue(
                schema_version="1.0",
                message=failure_message,
                severity="error",
                affected_section="validation",
                rule_id="validation_execution",
                violation_type=failure_code,
            )
        ],
        severity="error",
        source_path=fallback_path,
    )
    try:
        dependencies.analysis_store_pack(
            AnalysisStorePackRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name=pack_name,
                payload=fallback_report.to_dict(),
                report_slug=runtime.report_name,
            ),
            mode_ctx,
        )
    except Exception as store_exc:  # pragma: no cover
        store_error_code, store_cause_code, store_cause_type = (
            _validation_error_identity(store_exc)
        )
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="validation_store_failed",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "error_code": store_error_code,
                    "cause_code": store_cause_code,
                    "cause_type": store_cause_type,
                    "mode": runtime.analysis_mode,
                },
            )
        )
    return fallback_report


def _candidate_artifacts_path(response) -> str:
    """Use the candidate-only response field; tolerate legacy test doubles."""

    return str(getattr(response, "candidate_artifacts_path", "") or "").strip()


def _require_candidate_artifacts_path(
    response, *, verified_mode: bool, report_id: object
) -> str:
    """Require durable candidate persistence before verified promotion."""

    path = _candidate_artifacts_path(response)
    if verified_mode and not path:
        raise AppError(
            code="verified_regeneration_candidate_persistence_missing",
            message=(
                "Verified regeneration requires a persisted candidate artifact "
                "path before promotion"
            ),
            retryable=False,
            context={"report_id": str(report_id)},
        )
    return path


def _candidate_validation_report(
    validation: ValidationReport,
    candidate: CandidateIntegrityResult,
) -> ValidationReport:
    severity_rank = {"info": 0, "warning": 1, "error": 2}
    issues_by_fingerprint: Dict[str, ValidationIssue] = {}
    for item in [*candidate.issues, *validation.issues]:
        fingerprint = _failure_fingerprint(item).key
        existing = issues_by_fingerprint.get(fingerprint)
        if existing is None or severity_rank.get(
            str(item.severity or "").strip().lower(), -1
        ) > severity_rank.get(str(existing.severity or "").strip().lower(), -1):
            issues_by_fingerprint[fingerprint] = item
    issues = list(issues_by_fingerprint.values())
    issue_severity = (
        "error"
        if any(item.severity == "error" for item in issues)
        else (
            "warning" if any(item.severity == "warning" for item in issues) else "pass"
        )
    )
    validation_failed = str(validation.status or "").strip().casefold() not in {
        "pass",
        "passed",
    }
    severity = issue_severity
    if issue_severity == "pass" and validation_failed:
        supplied_severity = str(validation.severity or "").strip().casefold()
        severity = (
            supplied_severity
            if supplied_severity
            in {
                "error",
                "warning",
                "info",
            }
            else "error"
        )
    return ValidationReport(
        schema_version=validation.schema_version,
        status="fail" if validation_failed or severity == "error" else "pass",
        issues=issues,
        severity=severity,
        source_path=validation.source_path,
    )


def _with_retained_claim_repair_diagnostics(
    report: ValidationReport,
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
) -> ValidationReport:
    diagnostics = retained_claim_repair_issues(artifacts, evidence_packs)
    known = {
        (
            issue.rule_id,
            issue.affected_section,
            issue.entity_id,
            tuple(issue.evidence_ids),
        )
        for issue in report.issues
    }
    added = [
        issue
        for issue in diagnostics
        if (
            issue.rule_id,
            issue.affected_section,
            issue.entity_id,
            tuple(issue.evidence_ids),
        )
        not in known
    ]
    if not added:
        return report
    return replace(
        report,
        status="fail",
        severity="error",
        issues=[*report.issues, *added],
    )


def _failure_fingerprint(issue: ValidationIssue) -> FailureFingerprint:
    return FailureFingerprint(
        rule_id=str(issue.rule_id or "validation").strip(),
        affected_section=str(issue.affected_section or "").strip(),
        entity_id=str(issue.entity_id or "").strip(),
        evidence_ids=sorted(
            str(value).strip() for value in issue.evidence_ids if str(value).strip()
        ),
    )


def _unchanged_candidate_claim_issues(
    promoted: Dict[str, Any],
    candidate: Dict[str, Any],
    issues: Sequence[ValidationIssue],
) -> List[ValidationIssue]:
    """Select candidate findings whose exact public claim remains promoted."""
    facts = promoted.get("verified_facts")
    if (
        not isinstance(facts, list)
        or not facts
        or facts != candidate.get("verified_facts")
    ):
        return []
    selected: List[ValidationIssue] = []
    fact_ids = [
        str(fact.get("fact_id") or "").strip()
        for fact in facts
        if isinstance(fact, dict)
    ]
    old_insights = promoted.get("insights_final")
    new_insights = candidate.get("insights_final")
    if isinstance(old_insights, list) and isinstance(new_insights, list):
        for issue in issues:
            if issue.rule_id != "grounding" or str(issue.severity).lower() != "error":
                continue
            for leaf in ("so_what", "now_what"):
                matches = [
                    item
                    for item in old_insights
                    if isinstance(item, dict)
                    and str(item.get("id") or "").strip()
                    and issue.affected_section == f"insights:{item['id']}.{leaf}"
                    and issue.entity_id == f"insight:{item['id']}:{leaf}"
                ]
                if len(matches) != 1:
                    continue
                old_item = matches[0]
                new_matches = [
                    item
                    for item in new_insights
                    if isinstance(item, dict) and item.get("id") == old_item["id"]
                ]
                evidence_ids = set(
                    old_item.get("evidence_ids") or [old_item.get("evidence_id")]
                )
                issue_ids = set(issue.evidence_ids)
                if (
                    len(new_matches) == 1
                    and old_item == new_matches[0]
                    and evidence_ids
                    and old_item.get("evidence_id") in evidence_ids
                    and issue_ids
                    and issue_ids <= evidence_ids
                    and all(
                        isinstance(evidence_id, str)
                        and evidence_id.startswith("verified-fact:")
                        and fact_ids.count(evidence_id.removeprefix("verified-fact:"))
                        == 1
                        and any(
                            isinstance(fact, dict)
                            and fact.get("fact_id")
                            == evidence_id.removeprefix("verified-fact:")
                            and str(fact.get("source_identity") or "").strip()
                            for fact in facts
                        )
                        for evidence_id in evidence_ids
                    )
                ):
                    selected.append(issue)
                break
    try:
        old_claims = soft_copy_claim_provenance_from_payload(
            promoted.get("soft_copy_claim_provenance")
        )
        new_claims = soft_copy_claim_provenance_from_payload(
            candidate.get("soft_copy_claim_provenance")
        )
    except (AppError, TypeError, ValueError):
        return selected
    for issue in issues:
        entity = str(issue.entity_id or "").strip()
        section = str(issue.affected_section or "").strip()
        family = (
            "summary"
            if section in {"tldr", "executive_summary", "card_tldr_compact"}
            else section.split(".", 1)[0]
        )
        editorial_factual_issue = (
            str(issue.rule_id or "").startswith("public_editorial_quality.semantic_")
            and normalize_claim_classification(issue.classification) == "factual_claim"
        )
        if (
            (issue.rule_id != "grounding" and not editorial_factual_issue)
            or str(issue.severity).lower() != "error"
            or not entity.startswith("soft_copy:")
            or family not in {"summary", "expert_comment", "linkedin_post"}
        ):
            continue
        old = [c for c in old_claims if c.claim_id == entity]
        new = [c for c in new_claims if c.claim_id == entity]
        if len(old) != 1 or len(new) != 1:
            continue
        a, b = old[0], new[0]
        if (
            a.artifact_family != family
            or b.artifact_family != family
            or (
                editorial_factual_issue
                and normalize_claim_classification(a.classification) != "factual_claim"
            )
            or a.text_hash != b.text_hash
            or a.classification != b.classification
            or a.evidence_ids != b.evidence_ids
            or a.source_spans != b.source_spans
            or sorted(issue.evidence_ids) != sorted(a.evidence_ids)
            or not a.evidence_ids
        ):
            continue
        old_paths = _soft_copy_claim_paths(
            family=family, entity_id=entity, artifacts=promoted
        )
        new_paths = _soft_copy_claim_paths(
            family=family, entity_id=entity, artifacts=candidate
        )
        section_path = (
            f"summary.{section}"
            if section in {"tldr", "executive_summary", "card_tldr_compact"}
            else section
        )
        matching = [
            p
            for p in old_paths
            if section == "summary" or p.split("[", 1)[0] == section_path
        ]
        if not matching or old_paths != new_paths:
            continue
        if len({p.split("[", 1)[0] for p in old_paths}) != len(old_paths):
            continue
        if family == "summary" and any(
            promoted.get("summary", {}).get(
                path.split("[", 1)[0].removeprefix("summary.")
            )
            != candidate.get("summary", {}).get(
                path.split("[", 1)[0].removeprefix("summary.")
            )
            for path in old_paths
        ):
            continue
        for path in matching:
            if path not in new_paths:
                continue
            bound_section = path.split("[", 1)[0]
            if family == "summary":
                field = bound_section.removeprefix("summary.")
                old_text = promoted.get("summary", {}).get(field)
                new_text = candidate.get("summary", {}).get(field)
            else:
                old_text = promoted.get(family)
                new_text = candidate.get(family)
            if isinstance(old_text, str) and old_text == new_text:
                bound_issue = replace(issue, affected_section=bound_section)
                if bound_issue not in selected:
                    selected.append(bound_issue)
    return selected


def _evidence_introduction_category(issue: ValidationIssue) -> str | None:
    """Classify evidence failures using stable rules and explicit reason codes."""

    rule_id = str(issue.rule_id or "").strip().lower()
    message = str(issue.message or "").strip()
    reason_match = re.match(r"^\[[^|\]]+\|([a-zA-Z0-9_.-]+)\]", message)
    reason = reason_match.group(1).lower() if reason_match else ""
    has_evidence_identity = any(str(value).strip() for value in issue.evidence_ids)

    if (
        (
            rule_id == "grounding"
            and reason in {"hallucinated_evidence_id", "unknown_evidence_id"}
        )
        or (
            has_evidence_identity
            and reason
            in {
                "unknown_evidence_reference",
                "missing_or_unknown_evidence_reference",
            }
        )
        or (
            rule_id == "claim_support"
            and bool(str(issue.entity_id or "").strip())
            and "references unknown evidence_id" in message.lower()
        )
    ):
        return "unknown_or_hallucinated_evidence_introduction"

    if (
        rule_id
        in {
            "soft_copy_claim_provenance",
            "regeneration_source_page",
            "provenance",
            "lineage",
        }
        or rule_id.startswith(("provenance.", "lineage."))
        or reason
        in {
            "provenance_coverage",
            "provenance_integrity",
            "source_page_mismatch",
            "lineage_missing",
            "lineage_invalid",
            "soft_copy_provenance_missing",
            "soft_copy_provenance_invalid",
            "soft_copy_provenance_ambiguous",
            "soft_copy_provenance_sentence_missing",
        }
    ):
        return "provenance_or_lineage_introduction"

    if (
        rule_id
        in {
            "grounding",
            "claim_support",
            "numbers",
            "regeneration_claim_support",
        }
        or rule_id.startswith("retained_claim.")
        or rule_id.startswith("public_editorial_quality.unsupported")
    ):
        return "unsupported_claim_evidence_introduction"
    return None


def _introduced_failure_categories(
    report: ValidationReport, delta: RepairDelta
) -> List[str]:
    """Return bounded categories for newly introduced hard issue fingerprints."""

    introduced_keys = {item.key for item in delta.introduced}
    return sorted(
        {
            category
            for issue in report.issues
            if str(issue.severity or "").strip().lower() == "error"
            and (category := _evidence_introduction_category(issue))
            and _failure_fingerprint(issue).key in introduced_keys
        }
    )


def _retained_claim_severity_by_fingerprint(
    report: ValidationReport,
) -> Dict[str, str]:
    """Return the strongest promoted severity for each retained-claim finding."""

    severity_rank = {"info": 0, "warning": 1, "error": 2}
    severities: Dict[str, str] = {}
    for issue in report.issues:
        if not str(issue.rule_id or "").startswith("retained_claim."):
            continue
        severity = str(issue.severity or "").strip().lower()
        if severity not in severity_rank:
            continue
        fingerprint = _failure_fingerprint(issue).key
        existing = severities.get(fingerprint)
        if existing is None or severity_rank[severity] > severity_rank[existing]:
            severities[fingerprint] = severity
    return severities


def _is_repair_delta_accountable_issue(issue: ValidationIssue) -> bool:
    """Exclude validation execution metadata from repair-failure accounting."""

    return str(issue.rule_id or "").strip() != "deferred_grounding_required"


def _repair_delta(before: ValidationReport, after: ValidationReport) -> RepairDelta:
    before_by_key = {
        _failure_fingerprint(item).key: item
        for item in before.issues
        if _is_repair_delta_accountable_issue(item)
    }
    after_by_key = {
        _failure_fingerprint(item).key: item
        for item in after.issues
        if _is_repair_delta_accountable_issue(item)
    }
    before_items = {
        key: _failure_fingerprint(item) for key, item in before_by_key.items()
    }
    after_items = {
        key: _failure_fingerprint(item) for key, item in after_by_key.items()
    }
    introduced_keys = after_items.keys() - before_items.keys()
    hard_after_keys = {
        _failure_fingerprint(item).key
        for item in after.issues
        if _is_repair_delta_accountable_issue(item)
        and str(item.severity or "").strip().lower() == "error"
    }
    return RepairDelta(
        resolved=[
            before_items[key]
            for key in sorted(before_items.keys() - after_items.keys())
        ],
        persisting=[
            after_items[key] for key in sorted(before_items.keys() & after_items.keys())
        ],
        introduced=[
            after_items[key] for key in sorted(after_items.keys() - before_items.keys())
        ],
        introduced_hard_failures=[
            after_items[key] for key in sorted(introduced_keys & hard_after_keys)
        ],
        severity_changes=[
            RepairSeverityChange(
                failure_fingerprint=key,
                before=before_by_key[key].severity,
                after=after_by_key[key].severity,
            )
            for key in sorted(before_items.keys() & after_items.keys())
            if before_by_key[key].severity != after_by_key[key].severity
        ],
    )


def _introduced_hard_failure_count(
    before: ValidationReport, after: ValidationReport
) -> int:
    before_keys = {
        _failure_fingerprint(issue).key
        for issue in before.issues
        if str(issue.severity or "").lower() == "error"
    }
    after_keys = {
        _failure_fingerprint(issue).key
        for issue in after.issues
        if str(issue.severity or "").lower() == "error"
    }
    return len(after_keys - before_keys)


def _candidate_validator_identity(runtime: ReportRuntimeState) -> str:
    """Stable identity for the deterministic and semantic promotion gates."""

    return ":".join(
        (
            "regeneration-candidate-v1",
            str(runtime.ctx.configuration_hash or ""),
            str(runtime.ctx.policy_hash or ""),
        )
    )


def _append_candidate_hash_repeat_issue(
    report: ValidationReport,
) -> ValidationReport:
    issue = ValidationIssue(
        message=(
            "[regeneration_candidate_hash_repeat] Candidate content repeated for "
            "the same promoted input and validator identity after rejection."
        ),
        severity="error",
        affected_section="regeneration_candidate",
        rule_id="regeneration_candidate_hash_repeat",
    )
    return replace(
        report,
        status="fail",
        severity="error",
        issues=[*report.issues, issue],
    )


def _planned_rejected_strategy_keys(
    plan,
    delta: RepairDelta,
    *,
    payload_overrides: Dict[str, str],
    candidate_evaluated: bool,
) -> set[str]:
    """Keep resolved optional-period removal available after rollback."""
    resolved = {item.key for item in delta.resolved}
    rejected: set[str] = set()
    for target in plan.targets:
        resolved_period_removal = (
            candidate_evaluated
            and target.target_section == "report_identity"
            and target.repair_action == "REMOVE_CLAIM"
            and target.repair_strategy == "safe_removal"
            and "time_period" in payload_overrides
            and payload_overrides["time_period"] == ""
            and bool(target.issues)
            and all(
                issue.affected_section.strip().lower() == "metadata.time_period"
                and issue.failure_fingerprint in resolved
                for issue in target.issues
            )
        )
        if resolved_period_removal:
            continue
        rejected.add(
            repair_strategy_fingerprint(
                [issue.failure_fingerprint for issue in target.issues],
                target.repair_strategy,
                target.selected_evidence_ids,
            )
        )
        rejected.add(
            _stable_target_strategy_fingerprint(
                target.target_section,
                target.repair_strategy,
                target.selected_evidence_ids,
                target.allowed_paths,
            )
        )
    return rejected


def _plan_strategy_fingerprint(plan) -> str:
    fingerprints = [
        issue.failure_fingerprint
        or _failure_fingerprint(
            ValidationIssue(
                message=issue.message,
                severity=issue.severity,
                affected_section=issue.affected_section,
                rule_id=issue.rule_id,
                entity_id=issue.entity_id,
                evidence_ids=issue.evidence_ids,
            )
        ).key
        for target in plan.targets
        for issue in target.issues
    ]
    evidence_ids = [
        evidence_id
        for target in plan.targets
        for evidence_id in target.selected_evidence_ids
    ]
    strategy = "+".join(target.repair_strategy for target in plan.targets)
    return repair_strategy_fingerprint(fingerprints, strategy, evidence_ids)


def _attempt_strategy_fingerprint(plan, regeneration_response) -> str:
    """Fingerprint the strategy/evidence this attempt actually used.

    The generator records the repair action, strategy, and evidence actually
    selected for the attempt.  A failed attempt therefore can never be retried
    under a different nominal label with the same effective inputs.
    """

    _action, strategy, actual_evidence, has_decisions = _executed_repair_metadata(
        regeneration_response
    )
    if not has_decisions and not strategy and not actual_evidence:
        return _plan_strategy_fingerprint(plan)
    fingerprints = [
        issue.failure_fingerprint
        or _failure_fingerprint(
            ValidationIssue(
                message=issue.message,
                severity=issue.severity,
                affected_section=issue.affected_section,
                rule_id=issue.rule_id,
                entity_id=issue.entity_id,
                evidence_ids=issue.evidence_ids,
            )
        ).key
        for target in plan.targets
        for issue in target.issues
    ]
    return repair_strategy_fingerprint(fingerprints, strategy, actual_evidence)


def _executed_repair_metadata(
    regeneration_response,
) -> tuple[str, str, list[str], bool]:
    """Return the repair action, strategy, and evidence actually executed.

    A response can retain planner-level metadata even when the generator
    abstained, removed a claim, or used a different evidence set. Once a
    decision record exists it is the authoritative execution record; the
    response-level fields are only the legacy fallback for older responses that
    predate decision records.
    """

    if regeneration_response is None:
        return "", "", [], False
    decisions = list(getattr(regeneration_response, "repair_decisions", []) or [])
    if decisions:
        actions = "+".join(
            dict.fromkeys(
                str(getattr(decision, "repair_action", "") or "").strip()
                for decision in decisions
                if str(getattr(decision, "repair_action", "") or "").strip()
            )
        )
        strategies = "+".join(
            dict.fromkeys(
                str(getattr(decision, "repair_strategy", "") or "").strip()
                for decision in decisions
                if str(getattr(decision, "repair_strategy", "") or "").strip()
            )
        )
        evidence_ids = list(
            dict.fromkeys(
                str(evidence_id).strip()
                for decision in decisions
                for evidence_id in (getattr(decision, "evidence_ids_used", []) or [])
                if str(evidence_id).strip()
            )
        )
        return actions, strategies, evidence_ids, True
    return (
        str(getattr(regeneration_response, "repair_action", "") or "").strip(),
        str(getattr(regeneration_response, "repair_strategy", "") or "").strip(),
        list(getattr(regeneration_response, "selected_evidence_ids", []) or []),
        False,
    )


_PAYLOAD_OVERRIDE_FIELDS = frozenset({"title", "publisher", "time_period"})


def _bounded_payload_overrides(overrides: object) -> Dict[str, str]:
    """Keep only bounded report-identity corrections from a repair attempt."""

    if not isinstance(overrides, dict):
        return {}
    return {
        str(field_name): str(value)
        for field_name, value in sorted(overrides.items())
        if field_name in _PAYLOAD_OVERRIDE_FIELDS
        and (
            (field_name == "time_period" and value == "")
            or (field_name != "time_period" and bool(str(value or "").strip()))
        )
    }


def _scope_changed_paths(
    before: Dict[str, Any], after: Dict[str, Any], allowed_paths: set[str]
) -> set[str]:
    """Align scoped claim replacements and unambiguous summary-map removals."""

    changed = _artifact_diff_paths(before, after)
    for field in _SOFT_COPY_DIFF_PATHS:
        prefix = f"{field}[claim_index="
        if not any(path.startswith(prefix) for path in allowed_paths):
            continue
        if not any(path.startswith(prefix) for path in changed):
            continue
        family, _, key = field.partition(".")
        values = []
        try:
            for artifacts in (before, after):
                value = artifacts.get(family)
                if key:
                    value = value.get(key) if isinstance(value, dict) else ""
                text = value if isinstance(value, str) else ""
                provenance = artifacts.get("soft_copy_claim_provenance")
                if provenance is None:
                    values.append(soft_copy_material_sentences(text))
                else:
                    claims = soft_copy_claim_provenance_from_payload(provenance)
                    values.append(
                        resolve_soft_copy_public_text_partition(
                            text=text,
                            retained_claims=[
                                claim
                                for claim in claims
                                if claim.artifact_family == family
                            ],
                        )
                    )
        except AppError:
            changed = {path for path in changed if not path.startswith(prefix)}
            changed.add(field)
            continue
        changed = {path for path in changed if not path.startswith(prefix)}
        if any(len(set(sentences)) != len(sentences) for sentences in values):
            changed.add(field)
            continue
        for operation, old_start, old_end, _new_start, _new_end in SequenceMatcher(
            a=values[0], b=values[1], autojunk=False
        ).get_opcodes():
            if operation == "equal":
                continue
            if operation == "insert":
                changed.add(field)
            else:
                changed.update(
                    f"{prefix}{index}]" for index in range(old_start, old_end)
                )
    before_summary = before.get("summary")
    after_summary = after.get("summary")
    if not isinstance(before_summary, dict) or not isinstance(after_summary, dict):
        return changed
    original = before_summary.get("claim_evidence_map")
    candidate = after_summary.get("claim_evidence_map")
    if not isinstance(original, list) or not isinstance(candidate, list):
        return changed
    if len(original) != len(candidate) + 1:
        return changed
    indices = {
        int(match.group(1))
        for path in allowed_paths
        if (match := re.fullmatch(r"summary\.claim_evidence_map\[(\d+)\]", path))
    }
    if len(indices) != 1:
        return changed
    removed = next(iter(indices))
    if removed >= len(original):
        return changed
    removed_row = original[removed]
    if original.count(removed_row) != 1 or removed_row in candidate:
        return changed
    prefix = "summary.claim_evidence_map["
    aligned = {path for path in changed if not path.startswith(prefix)}
    aligned.add(f"{prefix}{removed}]")
    remaining = [index for index in range(len(original)) if index != removed]
    for candidate_index, original_index in enumerate(remaining):
        aligned.update(
            _artifact_diff_paths(
                original[original_index],
                candidate[candidate_index],
                f"{prefix}{original_index}]",
            )
        )
    return aligned


def _scope_validation_report(
    *,
    before: Dict[str, Any],
    after: Dict[str, Any],
    plan,
    verified_derived_roots: frozenset[str] = frozenset(),
    deterministic_mutation_paths: Sequence[str] = (),
    doc_map: Dict[str, Any] | None = None,
    evidence_packs: Dict[str, Any] | None = None,
    repair_decisions: Sequence[RepairDecision] = (),
    declared_family_roots: frozenset[str] = frozenset(),
) -> ValidationReport:
    allowed_paths = {
        path.strip()
        for target in plan.targets
        for path in target.allowed_paths
        if str(path).strip()
    }
    verified_mutation_paths = _verified_deterministic_mutation_paths(
        paths=deterministic_mutation_paths,
        before=before,
        after=after,
        plan=plan,
        doc_map=doc_map or {},
        evidence_packs=evidence_packs or {},
        repair_decisions=repair_decisions,
    )
    allowed_paths.update(verified_mutation_paths)
    allowed_paths.update(declared_family_roots)
    changed_paths = _scope_changed_paths(before, after, allowed_paths)
    allowed_paths.update(
        path
        for path in changed_paths
        if any(
            verified_path.endswith((".evidence_spans", ".pages"))
            and (
                path.startswith(f"{verified_path}.")
                or path.startswith(f"{verified_path}[")
            )
            for verified_path in verified_mutation_paths
        )
    )
    changed_source_roots = {_path_root(path) for path in changed_paths} & {
        _path_root(value) for value in allowed_paths
    }
    declared_source_roots = {_path_root(value) for value in allowed_paths}
    dependent_roots = regeneration_dependent_roots(changed_source_roots)
    provenance_paths = (
        _scoped_soft_copy_provenance_paths(
            before=before,
            after=after,
            allowed_paths=allowed_paths,
            declared_family_roots=declared_family_roots,
        )
        if "soft_copy_claim_provenance" in verified_derived_roots
        else set()
    )
    violations = sorted(
        path
        for path in changed_paths
        if path not in provenance_paths
        and not _path_is_declared(path, allowed_paths, declared_family_roots)
        and not _is_allowed_derived_artifact_change(
            path=path,
            dependent_roots=dependent_roots,
            declared_source_roots=declared_source_roots,
            verified_derived_roots=verified_derived_roots,
        )
    )
    if not violations:
        return ValidationReport(
            schema_version="1.1", status="pass", issues=[], severity="pass"
        )
    return ValidationReport(
        schema_version="1.1",
        status="fail",
        severity="error",
        issues=[
            ValidationIssue(
                message=(
                    "[regeneration_scope_violation] Targeted repair changed an "
                    "undeclared artifact path"
                ),
                severity="error",
                affected_section=path,
                rule_id="regeneration_scope_violation",
            )
            for path in violations
        ],
    )


def _verified_deterministic_mutation_paths(
    *,
    paths: Sequence[str],
    before: Dict[str, Any],
    after: Dict[str, Any],
    plan,
    doc_map: Dict[str, Any] | None = None,
    evidence_packs: Dict[str, Any] | None = None,
    repair_decisions: Sequence[RepairDecision] = (),
) -> set[str]:
    """Allow only deterministic paths exactly rebuilt from retained state."""

    requested = {str(path).strip() for path in paths if str(path).strip()}
    if not requested:
        return set()
    verified: set[str] = set()
    rebind_targets = [
        target
        for target in plan.targets
        if target.target_section == "insights_bundle"
        and target.repair_action == "REBIND_EVIDENCE"
    ]
    if rebind_targets:
        if not isinstance(doc_map, dict) or not isinstance(evidence_packs, dict):
            return set()
        direct_evidence_packs = page_bound_direct_evidence_packs(
            evidence_packs, include_verified_facts=True
        )
        span_index = artifact_evidence_span_index(
            doc_map={}, evidence_packs=direct_evidence_packs
        )
        for target in rebind_targets:
            identities_for_target = {
                failed_insight_id(issue.entity_id, issue.affected_section)
                for issue in target.issues
            }
            identities_for_target.discard("")
            if len(identities_for_target) != 1:
                continue
            insight_id = next(iter(identities_for_target))
            path_prefix = f"insights_final[item={insight_id}]"
            target_paths = {
                path for path in requested if path.startswith(f"{path_prefix}.")
            }
            valid_paths = {
                f"{path_prefix}.evidence_id",
                f"{path_prefix}.evidence_ids",
                f"{path_prefix}.evidence",
                f"{path_prefix}.pages",
                f"{path_prefix}.evidence_spans",
            }
            if not target_paths or not target_paths <= valid_paths:
                continue
            before_items = [
                item
                for item in before.get("insights_final", [])
                if isinstance(item, dict)
                and str(item.get("id") or "").strip() == insight_id
            ]
            after_items = [
                item
                for item in after.get("insights_final", [])
                if isinstance(item, dict)
                and str(item.get("id") or "").strip() == insight_id
            ]
            if len(before_items) != 1 or len(after_items) != 1:
                continue
            before_item = before_items[0]
            after_item = after_items[0]
            planned_source_fields = {
                match.group(1)
                for path in target.allowed_paths
                if (
                    match := re.fullmatch(
                        rf"insights_final\[(?:item={re.escape(insight_id)}|\d+)\]\.([A-Za-z0-9_]+)",
                        path,
                    )
                )
            }
            if not any(
                before_item.get(field) != after_item.get(field)
                for field in planned_source_fields
            ):
                continue
            canonical = deepcopy(after_items[0])
            evidence_ids = _ordered_item_evidence_ids(canonical)
            target_allowed_paths = set(target.allowed_paths)
            target_decisions = [
                decision
                for decision in repair_decisions
                if decision.repair_action == "REBIND_EVIDENCE"
                and any(
                    changed_path.startswith(f"{path_prefix}.")
                    and changed_path in target_allowed_paths
                    for changed_path in decision.changed_paths
                )
            ]
            selected_evidence_ids = {
                str(value).strip().casefold()
                for decision in target_decisions
                for value in decision.evidence_ids_used
                if str(value).strip()
            }
            if not target_decisions:
                selected_evidence_ids = {
                    str(value).strip().casefold()
                    for value in target.selected_evidence_ids
                    if str(value).strip()
                }
            if not evidence_ids or any(
                evidence_id.casefold() not in selected_evidence_ids
                or not span_index.get(evidence_id.casefold())
                for evidence_id in evidence_ids
            ):
                continue
            canonical_ids: set[str] = set()
            for evidence_id in evidence_ids:
                eligible_spans = [
                    span
                    for span in span_index.get(evidence_id.casefold(), [])
                    if span.get("source_pack")
                    in {"findings", "quote_candidates", "verified_facts"}
                    and isinstance(span.get("page"), int)
                    and span["page"] > 0
                    and str(span.get("text") or "").strip()
                ]
                if not eligible_spans:
                    canonical_ids = set()
                    break
                canonical_ids.add(evidence_id.casefold())
            if canonical_ids != {
                evidence_id.casefold() for evidence_id in evidence_ids
            }:
                continue
            bind_artifact_evidence_spans(
                summary={},
                insights_candidates=[],
                insights_final=[canonical],
                quotes_final=[],
                doc_map={},
                evidence_packs=direct_evidence_packs,
            )
            canonical_span_ids = {
                str(span.get("evidence_id") or "").strip().casefold()
                for span in canonical.get("evidence_spans") or []
                if isinstance(span, dict)
            }
            if not canonical.get("evidence_spans") or not all(
                evidence_id.casefold() in canonical_span_ids
                for evidence_id in evidence_ids
            ):
                continue
            changed_fields = {
                field
                for field in ("evidence", "pages", "evidence_spans")
                if before_item.get(field) != after_item.get(field)
            }
            if any(
                before_item.get(field) != after_item.get(field)
                for field in ("evidence_id", "evidence_ids")
            ):
                changed_fields.update(
                    field
                    for field in ("evidence_id", "evidence_ids")
                    if f"{path_prefix}.{field}" in target_paths
                )
            expected_paths = {f"{path_prefix}.{field}" for field in changed_fields}
            if target_paths != expected_paths:
                continue
            if any(
                after_item.get(field) != canonical.get(field)
                for field in ("evidence", "pages", "evidence_spans")
            ):
                continue
            verified.update(expected_paths)

    verified.update(
        _verified_summary_copy_map_removals(
            requested=requested,
            before=before,
            after=after,
            plan=plan,
        )
    )

    remaining = requested - verified
    if not remaining:
        return verified
    removal_targets = [
        target
        for target in plan.targets
        if target.target_section == "insights_bundle"
        and target.repair_action == "REMOVE_CLAIM"
        and target.repair_strategy == "safe_removal"
    ]
    if len(removal_targets) != 1:
        return verified
    removed_ids = {
        failed_insight_id(issue.entity_id, issue.affected_section)
        for issue in removal_targets[0].issues
    }
    removed_ids.discard("")
    if len(removed_ids) != 1:
        return verified

    def identities(artifacts: Dict[str, Any], root: str) -> set[str]:
        values = artifacts.get(root)
        if not isinstance(values, list):
            return set()
        return {
            str(item.get("id") or item.get("insight_id") or "").strip()
            for item in values
            if isinstance(item, dict)
            and str(item.get("id") or item.get("insight_id") or "").strip()
        }

    candidate_additions = identities(after, "insights_candidates") - identities(
        before, "insights_candidates"
    )
    final_additions = identities(after, "insights_final") - identities(
        before, "insights_final"
    )
    shared_additions = candidate_additions & final_additions
    if len(shared_additions) > 1 or shared_additions.intersection(removed_ids):
        return verified
    expected = {
        f"insights_candidates[item={identity}]" for identity in shared_additions
    } | {f"insights_final[item={identity}]" for identity in shared_additions}
    # A replacement already present in the retained candidate pool needs only
    # an exact final-list insertion path.
    final_only_additions = final_additions - candidate_additions
    if len(final_only_additions) > 1 or final_only_additions.intersection(removed_ids):
        return verified
    if len(shared_additions | final_only_additions) > 1:
        return verified
    expected.update(
        f"insights_final[item={identity}]" for identity in final_only_additions
    )
    if remaining == expected:
        verified.update(expected)
    return verified


def _verified_summary_copy_map_removals(
    *,
    requested: set[str],
    before: Dict[str, Any],
    after: Dict[str, Any],
    plan,
) -> set[str]:
    """Verify exact map-row deletions caused by planned summary-copy removal."""

    map_path_pattern = re.compile(
        r"^summary\.claim_evidence_map\[(?:(?:item=)([^\]]+)|(\d+))\]$"
    )
    changed_map_paths = {
        path
        for path in _artifact_diff_paths(before, after)
        if map_path_pattern.fullmatch(path)
    }
    candidate_paths = requested & changed_map_paths
    if not candidate_paths:
        return set()

    before_summary = before.get("summary")
    after_summary = after.get("summary")
    if not isinstance(before_summary, dict) or not isinstance(after_summary, dict):
        return set()
    before_map = before_summary.get("claim_evidence_map")
    after_map = after_summary.get("claim_evidence_map")
    if not isinstance(before_map, list) or not isinstance(after_map, list):
        return set()
    try:
        original_claims = soft_copy_claim_provenance_from_payload(
            before.get("soft_copy_claim_provenance")
        )
        candidate_claims = soft_copy_claim_provenance_from_payload(
            after.get("soft_copy_claim_provenance")
        )
    except AppError:
        return set()

    public_hashes = {
        _summary_copy_text_hash(sentence)
        for sentence in soft_copy_material_sentences(
            soft_copy_public_text("summary", after_summary)
        )
    }
    active_bindings = {
        tuple(sorted(set(claim.evidence_ids)))
        for claim in candidate_claims
        if claim.artifact_family == "summary"
        and claim.text_hash in public_hashes
        and claim.evidence_ids
    }
    changed_indexes_by_path: dict[str, tuple[int, dict[str, Any]]] = {}
    for path in candidate_paths:
        match = map_path_pattern.fullmatch(path)
        if match is None:
            continue
        stable_id, raw_index = match.groups()
        if stable_id:
            matches = [
                (index, row)
                for index, row in enumerate(before_map)
                if isinstance(row, dict)
                and _summary_claim_row_id(row, index) == stable_id
            ]
            if len(matches) != 1:
                continue
            index, row = matches[0]
            if any(
                isinstance(candidate, dict)
                and _summary_claim_row_id(candidate, candidate_index) == stable_id
                for candidate_index, candidate in enumerate(after_map)
            ):
                continue
        else:
            index = int(raw_index)
            if index >= len(before_map) or not isinstance(before_map[index], dict):
                continue
            row = before_map[index]
        changed_indexes_by_path[path] = (index, row)

    if not changed_indexes_by_path:
        return set()

    verified: set[str] = set()
    for target in plan.targets:
        if target.target_section != "summary":
            continue
        issue_claim_ids = {
            str(issue.entity_id or "").strip()
            for issue in target.issues
            if str(issue.entity_id or "").strip()
        }
        if not issue_claim_ids:
            continue
        removed_claims = []
        for path in target.allowed_paths:
            match = re.fullmatch(
                r"summary\.(tldr|card_tldr_compact|executive_summary)"
                r"\[claim_index=(\d+)\]",
                str(path or "").strip(),
            )
            if match is None:
                continue
            field, raw_index = match.groups()
            old_sentences = soft_copy_material_sentences(
                before_summary.get(field)
                if isinstance(before_summary.get(field), str)
                else ""
            )
            index = int(raw_index)
            if index >= len(old_sentences):
                continue
            text_hash = _summary_copy_text_hash(old_sentences[index])
            claim_matches = [
                claim
                for claim in original_claims
                if claim.artifact_family == "summary"
                and claim.claim_id in issue_claim_ids
                and claim.text_hash == text_hash
                and claim.evidence_ids
            ]
            if len(claim_matches) == 1 and text_hash not in public_hashes:
                removed_claims.extend(claim_matches)
        for claim in removed_claims:
            evidence_ids = set(claim.evidence_ids)
            if (
                sum(
                    1
                    for candidate in original_claims
                    if candidate.artifact_family == "summary"
                    and set(candidate.evidence_ids) == evidence_ids
                )
                != 1
            ):
                continue
            binding = tuple(sorted(evidence_ids))
            if binding in active_bindings:
                continue
            matching_original_rows = [
                (index, row)
                for index, row in enumerate(before_map)
                if isinstance(row, dict)
                and _summary_claim_row_evidence_ids(row) == evidence_ids
                and _summary_copy_text_hash(str(row.get("claim") or ""))
                not in public_hashes
            ]
            if len(matching_original_rows) != 1:
                continue
            row_index, _row = matching_original_rows[0]
            matching_paths = [
                path
                for path, (index, _row) in changed_indexes_by_path.items()
                if index == row_index
            ]
            if len(matching_paths) != 1:
                continue
            path = matching_paths[0]
            verified.add(path)
    return verified


def _summary_copy_text_hash(value: str) -> str:
    normalized = " ".join(str(value or "").split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _summary_claim_row_id(row: dict[str, Any], index: int) -> str:
    return str(
        row.get("id")
        or row.get("insight_id")
        or row.get("key_figure_id")
        or row.get("claim_id")
        or f"claim_{index + 1}"
    ).strip()


def _summary_claim_row_evidence_ids(row: dict[str, Any]) -> set[str]:
    evidence_ids = {
        str(row.get("evidence_id") or "").strip()
        if isinstance(row.get("evidence_id"), str)
        else ""
    }
    values = row.get("evidence_ids")
    if isinstance(values, list):
        evidence_ids.update(
            str(value).strip() for value in values if isinstance(value, str)
        )
    for key in ("evidence_spans", "source_spans"):
        values = row.get(key)
        if isinstance(values, list):
            evidence_ids.update(
                str(value.get("evidence_id") or "").strip()
                for value in values
                if isinstance(value, dict) and isinstance(value.get("evidence_id"), str)
            )
    evidence_ids.discard("")
    return evidence_ids


def _path_root(path: str) -> str:
    return re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]


def _path_is_declared(
    path: str,
    allowed_paths: set[str],
    declared_family_roots: frozenset[str] = frozenset(),
) -> bool:
    deterministic_family_roots = {
        "toc_entries",
        "toc_topics",
        "toc_topics_expanded",
    }
    return any(
        path == allowed
        or (
            allowed in deterministic_family_roots
            and (path.startswith(f"{allowed}.") or path.startswith(f"{allowed}["))
        )
        or (
            allowed in declared_family_roots
            and (path.startswith(f"{allowed}.") or path.startswith(f"{allowed}["))
        )
        for allowed in allowed_paths
    )


def _is_allowed_derived_artifact_change(
    *,
    path: str,
    dependent_roots: frozenset[str],
    declared_source_roots: set[str],
    verified_derived_roots: frozenset[str],
) -> bool:
    """Allow only deterministic projections of an explicitly scoped repair."""

    root = _path_root(path)
    if root == "soft_copy_claim_provenance":
        return False
    dependencies: frozenset[str] = ARTIFACT_ROOT_DEPENDENCIES.get(root, frozenset())
    if root in REGENERATION_PRIVATE_METADATA_ROOTS:
        # These audit/cache records have their own integrity checks; they are
        # scoped to the declared family even when the public value is unchanged.
        return root in verified_derived_roots and bool(
            dependencies & declared_source_roots
        )
    return root in verified_derived_roots and root in dependent_roots


def _scoped_soft_copy_provenance_paths(
    *,
    before: Dict[str, Any],
    after: Dict[str, Any],
    allowed_paths: set[str],
    declared_family_roots: frozenset[str] = frozenset(),
) -> set[str]:
    """Bind added and removed provenance rows to explicitly scoped text changes."""
    payloads = [
        before.get("soft_copy_claim_provenance"),
        after.get("soft_copy_claim_provenance"),
    ]
    rows: list[dict[str, dict[str, Any]]] = []
    for payload in payloads:
        if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
            return set()
        index: dict[str, dict[str, Any]] = {}
        for row in payload["claims"]:
            if not isinstance(row, dict):
                return set()
            identity = row.get("claim_id")
            if not isinstance(identity, str) or not identity or identity in index:
                return set()
            index[identity] = row
        rows.append(index)

    try:
        claim_sets = [
            soft_copy_claim_provenance_from_payload(payload) for payload in payloads
        ]
    except AppError:
        return set()

    def partition(text: str, family: str, side: int) -> list[str]:
        return resolve_soft_copy_public_text_partition(
            text=text,
            retained_claims=[
                claim for claim in claim_sets[side] if claim.artifact_family == family
            ],
        )

    authorized: list[set[tuple[str, str]]] = [set(), set()]
    family_text: list[dict[str, list[str]]] = [{}, {}]
    summary_changed = False
    summary_changes_scoped = True
    for field in _SOFT_COPY_DIFF_PATHS:
        family = _path_root(field)
        values = []
        for side, (artifacts, family_sentences) in enumerate(
            zip((before, after), family_text, strict=True)
        ):
            value = artifacts.get(family)
            if family == "summary":
                value = (
                    value.get(field.split(".", 1)[1]) if isinstance(value, dict) else ""
                )
            try:
                sentences = partition(
                    value if isinstance(value, str) else "", family, side
                )
            except AppError:
                before_family = before.get(family)
                after_family = after.get(family)
                field_name = field.split(".", 1)[1] if "." in field else ""
                unchanged = (
                    isinstance(before_family, dict)
                    and isinstance(after_family, dict)
                    and before_family.get(field_name) == after_family.get(field_name)
                )
                if family != "summary" or not (
                    unchanged
                    or field in allowed_paths
                    or family in declared_family_roots
                ):
                    return set()
                # Summary provenance can span its joined fields; the combined
                # summary partition below remains the authority for row changes.
                sentences = soft_copy_material_sentences(
                    value if isinstance(value, str) else ""
                )
            values.append(sentences)
            family_sentences.setdefault(family, []).extend(sentences)
        for op, old_start, old_end, new_start, new_end in SequenceMatcher(
            a=values[0], b=values[1], autojunk=False
        ).get_opcodes():
            if op == "equal":
                continue
            if family == "summary":
                summary_changed = True
            indices = (range(old_start, old_end), range(new_start, new_end))
            paths = {f"{field}[claim_index={i}]" for i in indices[0]}
            if not (
                field in allowed_paths
                or family in declared_family_roots
                or (
                    paths
                    and all(_path_is_declared(path, allowed_paths) for path in paths)
                )
            ):
                if family == "summary":
                    summary_changes_scoped = False
                continue
            for side, group in enumerate(indices):
                authorized[side].update(
                    (family, _summary_copy_text_hash(values[side][i])) for i in group
                )

    # Summary provenance is built from the combined public summary, not each
    # field separately. Field boundaries need not be sentence boundaries.
    try:
        summary_sentences = [
            partition(
                soft_copy_public_text("summary", item.get("summary")), "summary", side
            )
            for side, item in enumerate((before, after))
        ]
    except AppError:
        return set()
    for side in (0, 1):
        family_text[side]["summary"] = summary_sentences[side]
        authorized[side] = {
            entry for entry in authorized[side] if entry[0] != "summary"
        }
    if summary_changed and summary_changes_scoped:
        for op, old_start, old_end, new_start, new_end in SequenceMatcher(
            a=summary_sentences[0], b=summary_sentences[1], autojunk=False
        ).get_opcodes():
            if op != "equal":
                for side, summary_indices in enumerate(
                    (range(old_start, old_end), range(new_start, new_end))
                ):
                    authorized[side].update(
                        ("summary", _summary_copy_text_hash(summary_sentences[side][i]))
                        for i in summary_indices
                    )

    result: set[str] = set()
    for side, (old, other) in enumerate(((rows[0], rows[1]), (rows[1], rows[0]))):
        for identity in old.keys() - other.keys():
            row = old[identity]
            row_family, text_hash = row.get("artifact_family"), row.get("text_hash")
            if not isinstance(row_family, str) or not isinstance(text_hash, str):
                continue
            sentences = family_text[side].get(row_family, [])
            other_sentences = family_text[1 - side].get(row_family, [])
            if (
                (row_family, text_hash) in authorized[side]
                and any(_summary_copy_text_hash(s) == text_hash for s in sentences)
                and all(
                    _summary_copy_text_hash(s) != text_hash for s in other_sentences
                )
                and sum(
                    r.get("artifact_family") == row_family
                    and r.get("text_hash") == text_hash
                    for r in old.values()
                )
                == 1
            ):
                result.add(f"soft_copy_claim_provenance.claims[item={identity}]")
    return result


def _verified_dependent_paths(
    *,
    before: Dict[str, Any],
    after: Dict[str, Any],
    plan,
    verified_derived_roots: frozenset[str],
) -> List[str]:
    allowed_paths = {
        path.strip()
        for target in plan.targets
        for path in target.allowed_paths
        if str(path).strip()
    }
    changed_paths = _artifact_diff_paths(before, after)
    changed_source_roots = {_path_root(path) for path in changed_paths} & {
        _path_root(value) for value in allowed_paths
    }
    declared_source_roots = {_path_root(value) for value in allowed_paths}
    dependent_roots = regeneration_dependent_roots(changed_source_roots)
    provenance_paths = (
        _scoped_soft_copy_provenance_paths(
            before=before, after=after, allowed_paths=allowed_paths
        )
        if "soft_copy_claim_provenance" in verified_derived_roots
        else set()
    )
    return sorted(
        path
        for path in changed_paths
        if path in provenance_paths
        or _is_allowed_derived_artifact_change(
            path=path,
            dependent_roots=dependent_roots,
            declared_source_roots=declared_source_roots,
            verified_derived_roots=verified_derived_roots,
        )
    )


_SOFT_COPY_DIFF_PATHS = frozenset(
    {
        "summary.tldr",
        "summary.card_tldr_compact",
        "summary.executive_summary",
        "expert_comment",
        "linkedin_post",
    }
)


def _validation_issue_keys(report: ValidationReport) -> list[str]:
    return sorted(
        {
            ":".join(
                value
                for value in (
                    str(item.rule_id or "validation").strip(),
                    str(item.affected_section or "").strip(),
                )
                if value
            )
            for item in report.issues
        }
    )


def _candidate_audit(
    *,
    runtime: ReportRuntimeState,
    attempt_index: int,
    transformation_scope: List[str],
    current_artifacts: Dict[str, Any],
    candidate_artifacts: Dict[str, Any],
    current_artifacts_path: str,
    candidate_artifacts_path: str,
    candidate_result: CandidateIntegrityResult,
    validation_report: ValidationReport | None = None,
    promotion_outcome: str = "candidate",
    plan=None,
    repair_delta: RepairDelta | None = None,
    strategy_fingerprint: str = "",
    latency_ms: int | None = None,
    regeneration_response=None,
) -> RegenerationCandidateAudit:
    report = validation_report or ValidationReport(
        schema_version="1.1",
        status="fail" if not candidate_result.passed else "pass",
        issues=list(candidate_result.issues),
        severity="error" if not candidate_result.passed else "pass",
    )
    (
        actual_action,
        actual_strategy,
        actual_evidence_ids,
        has_execution_decisions,
    ) = _executed_repair_metadata(regeneration_response)
    return RegenerationCandidateAudit(
        attempt_index=attempt_index,
        transformation_scope=list(transformation_scope),
        before_sha256=sha256_json(current_artifacts),
        after_sha256=sha256_json(candidate_artifacts),
        unchanged_family_sha256=_unchanged_claim_family_hashes(
            current_artifacts, candidate_artifacts
        ),
        current_artifacts_path=current_artifacts_path,
        candidate_artifacts_path=candidate_artifacts_path,
        validation_status=report.status,
        promotion_outcome=promotion_outcome,
        validation_issues=_validation_issue_keys(report),
        evidence_lineage=list(candidate_result.evidence_lineage),
        failure_fingerprints=[_failure_fingerprint(item).key for item in report.issues],
        repair_action=(
            actual_action
            or (
                "+".join(target.repair_action for target in plan.targets)
                if plan and not has_execution_decisions
                else ""
            )
        ),
        repair_strategy=(
            actual_strategy
            or (
                "+".join(target.repair_strategy for target in plan.targets)
                if plan and not has_execution_decisions
                else ""
            )
        ),
        allowed_paths=(
            sorted(
                {
                    *(path for target in plan.targets for path in target.allowed_paths),
                    *(
                        getattr(
                            regeneration_response, "deterministic_mutation_paths", []
                        )
                        if regeneration_response is not None
                        else []
                    ),
                }
            )
            if plan
            else []
        ),
        verified_dependent_paths=(
            _verified_dependent_paths(
                before=current_artifacts,
                after=candidate_artifacts,
                plan=plan,
                verified_derived_roots=candidate_result.verified_derived_roots,
            )
            if plan
            else []
        ),
        selected_evidence_ids=(
            sorted(set(actual_evidence_ids))
            if has_execution_decisions or actual_evidence_ids
            else (
                sorted(
                    {
                        value
                        for target in plan.targets
                        for value in target.selected_evidence_ids
                    }
                )
                if plan
                else []
            )
        ),
        quarantined_evidence_ids=(
            sorted(
                {
                    value
                    for target in plan.targets
                    for value in target.quarantined_evidence_ids
                }
            )
            if plan
            else []
        ),
        repair_delta=repair_delta or RepairDelta(),
        repair_decisions=(
            list(getattr(regeneration_response, "repair_decisions", []) or [])
            if regeneration_response is not None
            else []
        ),
        report_id=str(runtime.ctx.report_id or runtime.file.file_id),
        validation_run_id=str(runtime.ctx.validation_run_id or ""),
        cohort_id=str(runtime.ctx.cohort_id or ""),
        workflow_run_id=str(runtime.ctx.run_id or ""),
        configuration_hash=str(runtime.ctx.configuration_hash or ""),
        policy_hash=str(runtime.ctx.policy_hash or ""),
        producer_build_identity=str(runtime.ctx.producer_commit_sha or "workspace"),
        strategy_fingerprint=strategy_fingerprint,
        latency_ms=latency_ms,
    )


def _unchanged_claim_family_hashes(
    current_artifacts: Dict[str, Any], candidate_artifacts: Dict[str, Any]
) -> Dict[str, str]:
    """Retain byte-equivalence evidence for non-regenerated claim families."""

    return {
        family: before_hash
        for family in (
            "summary",
            "insights_candidates",
            "insights_final",
            "quotes_final",
        )
        if family in current_artifacts
        and family in candidate_artifacts
        and (before_hash := sha256_json(current_artifacts[family]))
        == sha256_json(candidate_artifacts[family])
    }


def _store_regeneration_candidate_audit(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    audit: RegenerationCandidateAudit,
    ctx,
) -> str:
    return dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=f"regeneration_candidate_audit_{audit.attempt_index}",
            payload=asdict(audit),
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path


def _promote_regeneration_candidate(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    candidate_artifacts: Dict[str, Any],
    ctx,
) -> str:
    """Atomically replace the current artifacts only after all gates pass.

    ``analysis_store_pack`` delegates to the canonical atomic file service;
    the prior current file remains readable until its final replacement wins.
    """

    return dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name="artifacts",
            payload=candidate_artifacts,
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path


def _load_candidate_claim_validation_for_promotion(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    candidate_validation_pack_name: str,
    expected_artifact_hash: str,
    expected_source_id: str = "",
    expected_source_md5: str = "",
    require_execution_identity: bool = False,
    candidate_artifacts: Dict[str, Any] | None = None,
    evidence_packs: Dict[str, Any] | None = None,
    ctx,
) -> Dict[str, Any]:
    """Load candidate grounding only when it matches the artifacts being promoted."""

    pack_name = f"{candidate_validation_pack_name}_retained_claim_validation_candidate"
    candidate_path = dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path
    try:
        payload = dependencies.read_json(
            ReadJsonRequest(schema_version="1.0", path=candidate_path),
            ctx,
        ).payload
    except AppError as exc:
        raise AppError(
            code="retained_claim_candidate_package_unavailable",
            message="Validated candidate grounding package could not be read",
            retryable=False,
            context={"pack_name": pack_name, "cause_code": exc.code},
            cause=exc,
        ) from exc
    if not isinstance(payload, dict):
        raise AppError(
            code="retained_claim_candidate_package_invalid",
            message="Validated candidate grounding package has an invalid payload",
            retryable=False,
            context={"pack_name": pack_name},
        )
    if payload.get("artifact_hash") != expected_artifact_hash:
        raise AppError(
            code="retained_claim_candidate_artifact_mismatch",
            message=(
                "Validated candidate grounding package does not match promoted "
                "artifacts"
            ),
            retryable=False,
            context={"pack_name": pack_name},
        )
    identity = payload.get("validation_identity")
    if require_execution_identity and not isinstance(identity, dict):
        raise AppError(
            code="retained_claim_candidate_execution_identity_missing",
            message="Validated candidate grounding package has no execution identity",
            retryable=False,
            context={"pack_name": pack_name},
        )
    if isinstance(identity, dict):
        expected_identity = {
            "report_id": str(runtime.file.file_id),
            "source_id": str(expected_source_id or "").strip(),
            "source_md5": str(expected_source_md5 or "").strip(),
            "configuration_hash": str(runtime.ctx.configuration_hash or ""),
            "policy_hash": str(runtime.ctx.policy_hash or ""),
        }
        mismatches = {
            field: {"expected": expected, "actual": identity.get(field)}
            for field, expected in expected_identity.items()
            if identity.get(field) != expected
        }
        if mismatches:
            raise AppError(
                code="retained_claim_candidate_execution_identity_mismatch",
                message=(
                    "Validated candidate grounding package has a stale execution "
                    "identity"
                ),
                retryable=False,
                context={"pack_name": pack_name, "mismatches": mismatches},
            )
    if require_execution_identity:
        if (
            not str(expected_source_id or "").strip()
            or not isinstance(candidate_artifacts, dict)
            or not isinstance(evidence_packs, dict)
        ):
            raise AppError(
                code="retained_claim_candidate_package_context_missing",
                message=(
                    "Verified promotion requires the candidate evidence context "
                    "for retained-claim package validation"
                ),
                retryable=False,
                context={"pack_name": pack_name},
            )
        materialized, failure_code = materialize_retained_claim_package(
            payload,
            report_id=str(runtime.file.file_id),
            artifacts=candidate_artifacts,
            evidence_packs=evidence_packs,
            final_html="",
            source_id=str(expected_source_id),
            source_md5=str(expected_source_md5 or ""),
            configuration_hash=str(runtime.ctx.configuration_hash or ""),
            policy_hash=str(runtime.ctx.policy_hash or ""),
            verified_facts_only=True,
        )
        if materialized is None:
            raise AppError(
                code="retained_claim_candidate_package_invalid",
                message=(
                    "Verified candidate retained-claim package is not current "
                    "for the candidate evidence snapshot"
                ),
                retryable=False,
                context={"pack_name": pack_name, "failure_code": failure_code},
            )
        if (
            materialized.get("readiness_status") != "awaiting_review"
            or materialized.get("unsupported_factual_count") != 0
            or materialized.get("unresolved_factual_count") != 0
        ):
            raise AppError(
                code="retained_claim_candidate_package_not_ready",
                message=(
                    "Verified candidate retained-claim package has unresolved "
                    "or unsupported material claims"
                ),
                retryable=False,
                context={
                    "pack_name": pack_name,
                    "unsupported_factual_count": materialized.get(
                        "unsupported_factual_count"
                    ),
                    "unresolved_factual_count": materialized.get(
                        "unresolved_factual_count"
                    ),
                },
            )
    return payload


def _load_promoted_claim_validation_for_reuse(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    expected_artifact_hash: str = "",
    ctx,
) -> Dict[str, Any] | None:
    """Load the package belonging to the currently promoted artifact set."""
    pack_name = "validation_retained_claim_validation_candidate"
    path = dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path
    _require_no_interrupted_promotion(runtime, dependencies, ctx)
    try:
        generation = report_analysis_store_service.read_generation(
            AnalysisGenerationReadRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                report_slug=runtime.report_name,
            ),
            ctx,
        )
    except AppError as exc:
        if exc.code != "analysis_generation_missing":
            raise
    else:
        path = generation.pack_paths.get(pack_name, "")
        if not path:
            return None
    try:
        payload = dependencies.read_json(
            ReadJsonRequest(schema_version="1.0", path=path),
            ctx,
        ).payload
    except AppError as exc:
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="validation_claim_reuse_prior_unavailable",
                module=logger.name,
                fields={"cause_code": exc.code},
            )
        )
        return None
    _require_no_interrupted_promotion(runtime, dependencies, ctx)
    if not isinstance(payload, dict):
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="validation_claim_reuse_prior_unavailable",
                module=logger.name,
                fields={"cause_code": "retained_claim_package_invalid"},
            )
        )
        return None
    if (
        expected_artifact_hash
        and payload.get("artifact_hash") != expected_artifact_hash
    ):
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="validation_claim_reuse_prior_unavailable",
                module=logger.name,
                fields={"cause_code": "retained_claim_package_artifact_mismatch"},
            )
        )
        return None
    return payload


def _promotion_marker_path(runtime, dependencies, ctx) -> str:
    path = _promotion_pack_path(
        runtime=runtime, dependencies=dependencies, pack_name="artifacts", ctx=ctx
    )
    return str(Path(path).parent / ".promotion-pending")


def _require_no_interrupted_promotion(runtime, dependencies, ctx) -> None:
    marker = _promotion_marker_path(runtime, dependencies, ctx)
    try:
        file_service.read_bytes(
            ReadBytesRequest(schema_version="1.0", path=marker), ctx
        )
    except AppError as exc:
        if exc.code == "file_not_found":
            return
        raise AppError(
            code="regeneration_promotion_recovery_failed",
            message="Cannot verify regeneration promotion state",
            retryable=False,
            cause=exc,
        ) from exc
    raise AppError(
        code="regeneration_promotion_recovery_failed",
        message="An incomplete regeneration promotion requires recovery",
        retryable=False,
        context={"marker_path": marker},
    )


def _release_promotion_marker(marker: str, owner: bytes, ctx) -> None:
    try:
        current = file_service.read_bytes(
            ReadBytesRequest(schema_version="1.0", path=marker), ctx
        ).content
        if current != owner:
            raise AppError(
                code="regeneration_promotion_recovery_failed",
                message=(
                    "Promotion marker ownership changed; manual recovery is required"
                ),
                retryable=False,
                context={"marker_path": marker},
            )
        file_service.delete_file(
            DeleteFileRequest(schema_version="1.0", path=marker), ctx
        )
    except AppError as exc:
        if exc.code == "regeneration_promotion_recovery_failed":
            raise
        raise AppError(
            code="regeneration_promotion_recovery_failed",
            message="Promotion marker could not be safely released",
            retryable=False,
            cause=exc,
        ) from exc


def _store_promoted_candidate_claim_validation(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    candidate_package: Dict[str, Any],
    ctx,
) -> str:
    """Atomically retain promoted candidate grounding for final materialization."""

    try:
        return dependencies.analysis_store_pack(
            AnalysisStorePackRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name="validation_retained_claim_validation_candidate",
                payload=candidate_package,
                report_slug=runtime.report_name,
            ),
            ctx,
        ).output_path
    except AppError as exc:
        raise AppError(
            code="retained_claim_candidate_promotion_failed",
            message="Promoted candidate grounding package could not be retained",
            retryable=False,
            context={"cause_code": exc.code},
            cause=exc,
        ) from exc


def _promotion_pack_path(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    pack_name: str,
    ctx,
) -> str:
    return dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path


def _capture_promotion_file_snapshots(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    current_artifacts_path: str,
    attempt_index: int,
    ctx,
) -> dict[str, _PromotionFileSnapshot]:
    """Capture presence and exact bytes before any canonical promotion write."""

    paths = {
        "artifacts": current_artifacts_path,
        "claim": _promotion_pack_path(
            runtime=runtime,
            dependencies=dependencies,
            pack_name="validation_retained_claim_validation_candidate",
            ctx=ctx,
        ),
        "validation": _promotion_pack_path(
            runtime=runtime,
            dependencies=dependencies,
            pack_name="validation",
            ctx=ctx,
        ),
        "audit": _promotion_pack_path(
            runtime=runtime,
            dependencies=dependencies,
            pack_name=f"regeneration_candidate_audit_{attempt_index}",
            ctx=ctx,
        ),
    }
    snapshots: dict[str, _PromotionFileSnapshot] = {}
    for name, path in paths.items():
        try:
            response = dependencies.read_bytes(
                ReadBytesRequest(schema_version="1.0", path=path),
                ctx,
            )
        except AppError as exc:
            if exc.code == "file_not_found":
                snapshots[name] = _PromotionFileSnapshot(path=path, existed=False)
                continue
            raise AppError(
                code="regeneration_promotion_snapshot_failed",
                message="Canonical promotion state could not be snapshotted",
                retryable=False,
                context={"file_role": name, "cause_code": exc.code},
                cause=exc,
            ) from exc
        content = getattr(response, "content", None)
        if not isinstance(content, bytes):
            raise AppError(
                code="regeneration_promotion_snapshot_invalid",
                message="Canonical promotion snapshot returned invalid file bytes",
                retryable=False,
                context={"file_role": name},
            )
        snapshots[name] = _PromotionFileSnapshot(
            path=path,
            existed=True,
            content=content,
        )
    return snapshots


def _restore_promotion_file_snapshots(
    *,
    dependencies: ReportAnalysisDependencies,
    snapshots: dict[str, _PromotionFileSnapshot],
    ctx,
) -> None:
    """Restore every captured path, including deletion of newly created files."""

    errors: list[Exception] = []
    for snapshot in snapshots.values():
        try:
            if snapshot.existed:
                dependencies.write_bytes(
                    WriteBytesRequest(
                        schema_version="1.0",
                        path=snapshot.path,
                        content=snapshot.content,
                    ),
                    ctx,
                )
            else:
                dependencies.delete_file(
                    DeleteFileRequest(
                        schema_version="1.0",
                        path=snapshot.path,
                        missing_ok=True,
                    ),
                    ctx,
                )
        except Exception as exc:  # pragma: no cover - exercised by fault tests
            errors.append(exc)
    if errors:
        first = errors[0]
        raise AppError(
            code="regeneration_promotion_inconsistent",
            message=(
                "A promoted regeneration could not be rolled back after a "
                "related artifact persistence failure."
            ),
            retryable=False,
            context={
                "rollback_error": type(first).__name__,
                "rollback_error_count": len(errors),
            },
            cause=first,
        ) from first


def _validate_regeneration_baseline(
    *,
    runtime: ReportRuntimeState,
    mode_ctx,
    base_payload,
    current_artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    vector_store_id: Optional[str],
    dependencies: ReportAnalysisDependencies,
    source_text: str = "",
    source_pages: Sequence[PdfTextPage] = (),
    source_title_resolution: ReportTitleResolution | None = None,
    validation_openai_client=None,
    source_identity: str = "",
    verified_source_identity: str = "",
    verified_fact_digest: str = "",
) -> ValidationReport:
    """Run the current production validation stack on unchanged artifacts."""

    baseline_ctx = child_context(
        mode_ctx, task_id=f"{mode_ctx.task_id}:validation_regen_baseline"
    )
    baseline_payload = merge_artifacts_into_payload(
        deepcopy(base_payload), current_artifacts
    )
    _ensure_report_payload_complete(
        baseline_payload,
        artifacts=current_artifacts,
        ctx=baseline_ctx,
        file_id=runtime.file.file_id,
        stage="validation_regen_baseline",
    )
    baseline_integrity = validate_regeneration_candidate(
        current_artifacts=current_artifacts,
        candidate_artifacts=current_artifacts,
        evidence_packs=evidence_packs,
        ctx=baseline_ctx,
        verified_facts_only=bool(verified_source_identity),
    )
    validation = _run_validation_with_fallback(
        runtime=runtime,
        mode_ctx=baseline_ctx,
        dependencies=dependencies,
        validation_req=ValidationRequest(
            schema_version="1.0",
            report_id=ReportId(runtime.file.file_id),
            report=baseline_payload,
            artifacts=current_artifacts,
            evidence_packs=evidence_packs,
            vector_store_id=vector_store_id,
            source_id=str(
                source_identity or runtime.ctx.source_identity_id or ""
            ).strip(),
            validation_mode=("verified_facts" if verified_source_identity else "full"),
            deterministic_grounding_passed=baseline_integrity.passed,
            publisher_name=runtime.publisher_name,
            report_name=runtime.source_report_name or runtime.report_title,
            source_url=runtime.source_url,
            source_text=source_text,
            source_pages=list(source_pages),
            source_title_resolution=source_title_resolution,
        ),
        pack_name="validation_regen_baseline",
        openai_client=validation_openai_client,
    )
    validation = _candidate_validation_report(validation, baseline_integrity)
    editorial_validation, _ = _evaluate_and_store_public_editorial_quality(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=current_artifacts,
        pack_name="public_editorial_quality_regen_baseline",
        ctx=baseline_ctx,
        openai_client=validation_openai_client,
        verified_source_identity=verified_source_identity,
        verified_fact_digest=verified_fact_digest,
        evidence_packs=evidence_packs,
    )
    validation = _merge_public_editorial_quality(validation, editorial_validation)
    return _with_retained_claim_repair_diagnostics(
        validation,
        current_artifacts,
        evidence_packs,
    )


def _preflight_empty_grounding_strategies(
    *,
    plan: RegenerationPlan,
    issues: List[ValidationIssue],
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    doc_map: Optional[Dict[str, Any]] = None,
    rejected_strategy_keys: set[str],
    broad_retry_available: bool,
    repair_memory: Sequence[RepairDelta] = (),
    verified_mode: bool | None = None,
) -> tuple[RegenerationPlan, list[tuple[str, str]]]:
    """Advance past model strategies whose canonical grounding package is empty."""

    skipped: list[tuple[str, str]] = []
    current_plan = plan
    while current_plan.mode == "targeted":
        split_targets: list[RegenerationTarget] = []
        split_applied = False
        for target in current_plan.targets:
            is_soft_copy_claim_target = (
                target.target_section in {"expert_comment", "linkedin_post"}
                and target.repair_strategy
                in {"current_evidence", "alternative_evidence"}
                and bool(target.quarantined_evidence_ids)
                and any(
                    re.fullmatch(r".+\[claim_index=\d+\]", path)
                    for path in target.allowed_paths
                )
            )
            if not is_soft_copy_claim_target:
                split_targets.append(target)
                continue
            claim_grounding = retained_soft_copy_claim_grounding_for_target(
                target=target,
                artifacts=artifacts,
                evidence_packs=evidence_packs,
                doc_map=doc_map or evidence_packs.get("doc_map", {}),
            )
            issue_claim_ids = {
                str(issue.entity_id or "").strip()
                for issue in target.issues
                if str(issue.entity_id or "").strip()
            }
            if not issue_claim_ids or issue_claim_ids != set(claim_grounding):
                split_targets.append(target)
                continue
            unsupported_claim_ids = {
                claim_id
                for claim_id, values in claim_grounding.items()
                if not values.get("evidence_ids")
            }
            if not unsupported_claim_ids:
                split_targets.append(target)
                continue
            supported_claim_ids = issue_claim_ids - unsupported_claim_ids
            unsupported_issues = [
                issue
                for issue in target.issues
                if str(issue.entity_id or "").strip() in unsupported_claim_ids
            ]
            unsupported_paths = sorted(
                path
                for claim_id in unsupported_claim_ids
                for path in claim_grounding[claim_id].get("allowed_paths", [])
            )
            if not unsupported_paths:
                split_targets.append(target)
                continue
            if supported_claim_ids:
                supported_issues = [
                    issue
                    for issue in target.issues
                    if str(issue.entity_id or "").strip() in supported_claim_ids
                ]
                # Partitioning changes the target identity and its writable
                # paths. Re-run the existing bounded planner for that exact
                # subset so a rejected strategy cannot reappear merely by
                # replacing the target dataclass.
                supported_target = _build_target(
                    target.target_section,
                    supported_issues,
                    rejected_strategy_keys,
                    artifacts,
                )
                if supported_target is not None:
                    split_targets.append(supported_target)
            split_targets.append(
                replace(
                    target,
                    issues=unsupported_issues,
                    repair_action="REMOVE_CLAIM",
                    repair_strategy="safe_removal",
                    allowed_paths=unsupported_paths,
                    selected_evidence_ids=[],
                )
            )
            split_applied = True
        if split_applied:
            current_plan = replace(current_plan, targets=split_targets)
            continue
        newly_rejected = False
        missing_target_ids: set[int] = set()
        for target in current_plan.targets:
            if target.repair_action == "ABSTAIN":
                continue
            if (
                target.repair_action == "REMOVE_CLAIM"
                and target.quarantined_evidence_ids
                and any(issue.rule_id == "grounding" for issue in target.issues)
            ):
                continue
            specialized_evidence_recovery = target.target_section in {
                "expert_comment",
                "linkedin_post",
            }
            navigation_context_target = target.target_section in {
                "topics",
                "report_identity",
            }
            if specialized_evidence_recovery or navigation_context_target:
                # Topic and report-identity section IDs are navigation/context
                # bindings, not canonical source evidence. They must not be
                # treated as missing factual evidence by this preflight.
                continue
            grounding_package = _build_grounding_package(
                target=target,
                prepared=None,
                artifacts=artifacts,
                evidence_packs=evidence_packs,
                doc_map=doc_map or evidence_packs.get("doc_map", {}),
            )
            missing_evidence_ids = grounding_package.get("missing_evidence_ids") or []
            required_evidence_ids = [
                evidence_id
                for issue in target.issues
                for evidence_id in issue.evidence_ids
                if str(evidence_id or "").strip()
            ]
            grounding_unavailable = (
                bool(missing_evidence_ids)
                or bool(
                    required_evidence_ids and not grounding_package.get("evidence_ids")
                )
                or bool(
                    target.quarantined_evidence_ids
                    and not grounding_package.get("evidence_ids")
                )
            )
            if grounding_unavailable and target.repair_action != "REBIND_EVIDENCE":
                strategy_key = repair_strategy_fingerprint(
                    [issue.failure_fingerprint for issue in target.issues],
                    target.repair_strategy,
                    target.selected_evidence_ids,
                )
                required_strategy_key = repair_strategy_fingerprint(
                    [issue.failure_fingerprint for issue in target.issues],
                    target.repair_strategy,
                    required_evidence_ids,
                )
                stable_strategy_keys = {
                    _stable_target_strategy_fingerprint(
                        target.target_section,
                        target.repair_strategy,
                        evidence_ids,
                        target.allowed_paths,
                    )
                    for evidence_ids in (
                        target.selected_evidence_ids,
                        required_evidence_ids,
                    )
                }
                grounding_strategy_key = repair_strategy_fingerprint(
                    [f"target:{target.target_section}"],
                    target.repair_strategy,
                    required_evidence_ids,
                )
                if (
                    strategy_key not in rejected_strategy_keys
                    and required_strategy_key not in rejected_strategy_keys
                    and grounding_strategy_key not in rejected_strategy_keys
                    and not stable_strategy_keys.intersection(rejected_strategy_keys)
                ):
                    rejected_strategy_keys.update(
                        {
                            strategy_key,
                            required_strategy_key,
                            grounding_strategy_key,
                            *stable_strategy_keys,
                        }
                    )
                    skipped.append((target.target_section, target.repair_strategy))
                    newly_rejected = True
                else:
                    missing_target_ids.add(id(target))
                continue
            is_summary_claim_map_target = (
                target.target_section == "summary"
                and bool(target.issues)
                and all(
                    issue.affected_section.startswith("summary.claim_evidence_map:")
                    for issue in target.issues
                )
            )
            is_insight_evidence_requiring = (
                target.target_section == "insights_bundle"
                and bool(target.quarantined_evidence_ids)
            )
            is_soft_copy_claim_evidence_requiring = (
                target.target_section in {"expert_comment", "linkedin_post"}
                and target.repair_strategy
                in {"current_evidence", "alternative_evidence"}
                and bool(target.quarantined_evidence_ids)
                and any(
                    re.fullmatch(r".+\[claim_index=\d+\]", path)
                    for path in target.allowed_paths
                )
            )
            if (
                not is_insight_evidence_requiring
                and (
                    not is_summary_claim_map_target
                    or target.repair_strategy
                    not in {"current_evidence", "alternative_evidence"}
                    or not target.quarantined_evidence_ids
                )
                and not is_soft_copy_claim_evidence_requiring
            ):
                continue
            evidence_ids = retained_grounding_evidence_ids_for_target(
                target=target,
                artifacts=artifacts,
                evidence_packs=evidence_packs,
                doc_map=doc_map or evidence_packs.get("doc_map", {}),
            )
            if evidence_ids:
                continue
            strategy_key = repair_strategy_fingerprint(
                [issue.failure_fingerprint for issue in target.issues],
                target.repair_strategy,
                target.selected_evidence_ids,
            )
            if strategy_key in rejected_strategy_keys:
                continue
            rejected_strategy_keys.add(strategy_key)
            skipped.append((target.target_section, target.repair_strategy))
            newly_rejected = True
        if not newly_rejected:
            if missing_target_ids:
                remaining_targets = [
                    target
                    for target in current_plan.targets
                    if id(target) not in missing_target_ids
                ]
                current_plan = replace(
                    current_plan,
                    mode="targeted" if remaining_targets else "skip",
                    targets=remaining_targets,
                    broad_retry_allowed=bool(remaining_targets)
                    and current_plan.broad_retry_allowed,
                )
            break
        current_plan = _build_regeneration_plan(
            issues=issues,
            artifacts=artifacts,
            broad_retry_available=broad_retry_available,
            rejected_strategy_keys=rejected_strategy_keys,
            repair_memory=repair_memory,
            verified_mode=verified_mode,
        )
    return current_plan, skipped


def _reconcile_candidate_key_figure_projections(
    *,
    before: Dict[str, Any],
    candidate: Dict[str, Any],
    evidence_packs: Dict[str, Any],
) -> None:
    """Verify projections already canonicalized before candidate persistence.

    Candidate finalization owns rebuilding derived roots. This post-persistence
    boundary is intentionally read-only: mutating the in-memory candidate here
    would make validation and the persisted candidate refer to different
    content hashes.
    """

    if "key_figures" not in candidate:
        return
    key_figure_sources = ARTIFACT_ROOT_DEPENDENCIES["key_figures"]
    source_changed = any(
        candidate.get(source_root) != before.get(source_root)
        for source_root in key_figure_sources
    )
    if not source_changed:
        # A soft-copy-only repair has no authority to alter key figures or
        # their chart cards. Reject any mismatch instead of restoring it.
        for root in ("key_figures", "chart_insight_cards"):
            if root in candidate and candidate.get(root) != before.get(root):
                raise AppError(
                    code="regeneration_candidate_projection_mismatch",
                    message=(
                        "Persisted regeneration candidate changed an unrelated "
                        f"derived projection: {root}."
                    ),
                    retryable=False,
                    context={"root": root},
                )
        return
    roots = {
        root for root in ("key_figures", "chart_insight_cards") if root in candidate
    }
    if not roots:
        return
    expected = build_canonical_regeneration_derived_artifacts(
        artifacts=candidate,
        evidence_packs=deepcopy(evidence_packs),
        roots=roots,
    )
    mismatched = sorted(root for root in roots if candidate.get(root) != expected[root])
    if mismatched:
        raise AppError(
            code="regeneration_candidate_projection_mismatch",
            message=(
                "Persisted regeneration candidate does not match canonical "
                "derived projections."
            ),
            retryable=False,
            context={"roots": mismatched},
        )


def _run_validation_regeneration_loop(
    *,
    runtime: ReportRuntimeState,
    mode_ctx,
    base_payload,
    current_artifacts: Dict[str, Any],
    current_validation_report: ValidationReport,
    evidence_packs: Dict[str, Any],
    source_status: Dict[str, Any],
    category_labels: List[str],
    vector_store_id: Optional[str],
    dependencies: ReportAnalysisDependencies,
    source_text: str = "",
    source_pages: Sequence[PdfTextPage] = (),
    source_title_resolution: ReportTitleResolution | None = None,
    validation_openai_client=None,
    regeneration_openai_client=None,
    discovery_evidence_packs: Optional[Dict[str, Any]] = None,
    source_identity: str = "",
    verified_source_identity: str = "",
    verified_fact_digest: str = "",
    verified_authority_context: VerifiedAuthorityContext | None = None,
    expected_generation: str | None = None,
) -> tuple[
    Dict[str, Any],
    ValidationReport,
    List[RegenerationAttemptResult],
    RegenerationLoopState,
    Dict[str, str],
    Dict[str, str],
]:
    # The explicit qualified identity is the trusted workflow signal.  The
    # artifact marker remains a compatibility signal for direct legacy callers,
    # but it cannot downgrade an admitted verified run when the marker is lost.
    verified_mode = bool(verified_source_identity) or verified_facts_mode(
        current_artifacts, ""
    )
    if verified_mode:
        structural_issues = [
            issue
            for issue in current_validation_report.issues
            if str(issue.rule_id or "") in _VERIFIED_STRUCTURAL_VALIDATION_CODES
            or str(issue.violation_type or "") in _VERIFIED_STRUCTURAL_VALIDATION_CODES
        ]
        if structural_issues:
            code = str(
                structural_issues[0].violation_type
                or structural_issues[0].rule_id
                or "verified_fact_snapshot_invalid"
            )
            raise AppError(
                code=code,
                message="Verified-facts structural validation cannot be regenerated",
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
    max_attempts = max(1, int(runtime.settings.validation_regeneration_max_attempts))
    attempts: List[RegenerationAttemptResult] = []
    evidence_paths: Dict[str, str] = {}
    broad_retry_used = False
    rejected_strategy_keys: set[str] = set()
    rejected_candidate_hashes: set[str] = set()
    repair_memory: List[RepairDelta] = []
    candidate_claim_issues: List[ValidationIssue] = []
    promoted_payload_overrides: Dict[str, str] = {}
    context_evidence_packs = discovery_evidence_packs or evidence_packs
    context_doc_map = (
        context_evidence_packs.get("doc_map", {})
        if isinstance(context_evidence_packs.get("doc_map", {}), dict)
        else {}
    )
    validation_source_identity = str(
        source_identity or runtime.ctx.source_identity_id or ""
    ).strip()
    current_artifacts_path = dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name="artifacts",
            report_slug=runtime.report_name,
        ),
        mode_ctx,
    ).output_path
    try:
        current_generation = report_analysis_store_service.read_generation(
            AnalysisGenerationReadRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                report_slug=runtime.report_name,
            ),
            mode_ctx,
        )
    except AppError as exc:
        if exc.code != "analysis_generation_missing":
            raise
        if expected_generation:
            raise AppError(
                code="analysis_generation_conflict",
                message="Analysis generation changed before repair",
                retryable=False,
            ) from exc
        pinned_generation = ""
    else:
        if (
            expected_generation is not None
            and current_generation.generation != expected_generation
        ):
            raise AppError(
                code="analysis_generation_conflict",
                message="Analysis generation changed before repair",
                retryable=False,
            )
        pinned_generation = current_generation.generation
        if current_generation.packs.get("artifacts") == current_artifacts:
            current_artifacts_path = current_generation.pack_paths["artifacts"]
    promoted_artifacts = deepcopy(current_artifacts)
    promoted_validation_report = current_validation_report
    working_artifacts = deepcopy(current_artifacts)
    # Editorially incomplete candidates may be refined privately within the
    # existing attempt limit; none is canonical or authorizes a wider repair.
    draft_plan: RegenerationPlan | None = None
    draft_path = ""
    draft_prompt_namespaces: tuple[str, ...] = ()
    promoted_claim_validation_package = _load_promoted_claim_validation_for_reuse(
        runtime=runtime,
        dependencies=dependencies,
        expected_artifact_hash=sha256_json(current_artifacts),
        ctx=mode_ctx,
    )
    logger.info(
        log_event(
            mode_ctx,
            role="orchestrator",
            event="validation_regen_loop_start",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "max_attempts": max_attempts,
                "initial_status": current_validation_report.status,
            },
        )
    )
    final_status = current_validation_report.status
    for attempt_index in range(1, max_attempts + 1):
        if current_validation_report.status == "pass":
            final_status = "pass"
            break
        current_validation_report = _with_retained_claim_repair_diagnostics(
            current_validation_report,
            working_artifacts,
            evidence_packs,
        )
        # The working report always describes the matching private artifact.
        planning_issues = [*current_validation_report.issues, *candidate_claim_issues]
        plan = _build_regeneration_plan(
            issues=planning_issues,
            artifacts=working_artifacts,
            broad_retry_available=not verified_mode and not broad_retry_used,
            rejected_strategy_keys=rejected_strategy_keys,
            repair_memory=(),
            verified_mode=verified_mode,
        )
        plan, empty_grounding_strategies = _preflight_empty_grounding_strategies(
            plan=plan,
            issues=planning_issues,
            artifacts=working_artifacts,
            evidence_packs=evidence_packs,
            doc_map=context_doc_map,
            rejected_strategy_keys=rejected_strategy_keys,
            broad_retry_available=not verified_mode and not broad_retry_used,
            repair_memory=(),
            verified_mode=verified_mode,
        )
        original_draft_paths = (
            {path for target in draft_plan.targets for path in target.allowed_paths}
            if draft_plan is not None
            else set()
        )
        nominated_draft_paths: set[str] = set()
        if draft_plan is not None:
            for issue in current_validation_report.issues:
                if (
                    issue.rule_id.startswith("public_editorial_quality.semantic_")
                    and issue.severity == "error"
                    and issue.violation_type == "editorial_only"
                    and normalize_claim_classification(issue.classification)
                    in {"analyst_interpretation", "prescriptive_recommendation"}
                    and issue.evidence_ids
                    and issue.repair_target == "linkedin_post"
                    and issue.affected_section == "linkedin_post"
                ):
                    nominated_draft_paths.update(
                        _soft_copy_claim_paths(
                            family="linkedin_post",
                            entity_id=issue.entity_id,
                            artifacts=working_artifacts,
                        )
                    )
                if (
                    issue.rule_id
                    != "public_editorial_quality.semantic_collective_editorial_repair"
                    or issue.severity != "error"
                    or issue.violation_type != "editorial_only"
                    or normalize_claim_classification(issue.classification)
                    not in {"analyst_interpretation", "prescriptive_recommendation"}
                    or not issue.evidence_ids
                ):
                    continue
                normalized_issue = _normalize_regeneration_issue(
                    issue, working_artifacts
                )
                nominated_draft_paths.update(
                    path
                    for path in _issue_insight_allowed_paths(
                        normalized_issue, working_artifacts
                    )
                    if path.startswith("insights_final[item=")
                    and path.endswith((".so_what", ".now_what"))
                )
        if draft_plan is not None and (
            plan.mode != "targeted"
            or any(target.repair_action != "REGENERATE_ITEM" for target in plan.targets)
            or not (
                {path for target in plan.targets for path in target.allowed_paths}
                - original_draft_paths
            ).issubset(nominated_draft_paths)
            or any(
                not target.issues
                or any(
                    issue.severity != "error"
                    or issue.violation_type != "editorial_only"
                    or normalize_claim_classification(issue.classification)
                    not in {"analyst_interpretation", "prescriptive_recommendation"}
                    or not issue.evidence_ids
                    for issue in target.issues
                )
                for target in plan.targets
            )
        ):
            # Only explicit, evidence-bound editorial review targets may add
            # paths to the private repair; no removal, rebind, or warning plan.
            plan = replace(plan, mode="skip")
        if empty_grounding_strategies:
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="validation_regen_empty_grounding_strategy_skipped",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "strategies": [
                            {"target": target, "strategy": strategy}
                            for target, strategy in empty_grounding_strategies
                        ],
                        "next_targets": [
                            target.target_section for target in plan.targets
                        ],
                    },
                )
            )
        public_issues = [
            issue
            for issue in current_validation_report.issues
            if str(issue.rule_id).startswith("public_editorial_quality.")
        ]
        if public_issues:
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="public_editorial_repair_requested",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "rule_ids": sorted({issue.rule_id for issue in public_issues}),
                        "target_sections": [
                            target.target_section for target in plan.targets
                        ],
                    },
                )
            )
        abstained_public_issues = [
            issue for issue in public_issues if not str(issue.repair_target).strip()
        ]
        if abstained_public_issues:
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="public_editorial_repair_abstained",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "rule_ids": sorted(
                            {issue.rule_id for issue in abstained_public_issues}
                        ),
                        "issue_count": len(abstained_public_issues),
                    },
                )
            )
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="validation_regen_plan_built",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "attempt_index": attempt_index,
                    "mode": plan.mode,
                    "targets": [target.target_section for target in plan.targets],
                    "target_details": _regeneration_target_details(plan.targets),
                    "unmappable_issue_count": len(plan.unmappable_issues),
                },
            )
        )
        if plan.mode == "skip":
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="validation_regen_skip_no_targets",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "issue_count": len(current_validation_report.issues),
                    },
                )
            )
            final_status = "skipped"
            break
        if plan.mode == "broad":
            broad_retry_used = True
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="validation_regen_unmappable_broad_retry",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "issue_count": len(plan.unmappable_issues),
                    },
                )
            )
        attempt_ctx = replace(
            child_context(
                mode_ctx, task_id=f"{mode_ctx.task_id}:regen:{attempt_index}"
            ),
            repair_attempt=attempt_index,
        )
        logger.info(
            log_event(
                attempt_ctx,
                role="orchestrator",
                event="validation_regen_attempt_start",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "attempt_index": attempt_index,
                    "mode": plan.mode,
                    "targets": [target.target_section for target in plan.targets],
                    "target_details": _regeneration_target_details(plan.targets),
                    "validation_before_status": current_validation_report.status,
                },
            )
        )
        validation_before_status = current_validation_report.status
        artifacts_before = deepcopy(working_artifacts)
        candidate_parent_path = draft_path or current_artifacts_path
        attempt_started = perf_counter()
        regeneration_kwargs = {}
        if regeneration_openai_client is not None and _accepts_keyword(
            dependencies.regenerate_artifacts, "openai_client"
        ):
            regeneration_kwargs["openai_client"] = regeneration_openai_client
        try:
            regeneration_response = dependencies.regenerate_artifacts(
                ArtifactRegenerationRequest(
                    report_id=ReportId(runtime.file.file_id),
                    report_name=runtime.report_name,
                    attempt_index=attempt_index,
                    plan=plan,
                    current_artifacts=working_artifacts,
                    doc_map=context_doc_map,
                    evidence_packs=evidence_packs,
                    settings=runtime.settings,
                    ctx=attempt_ctx,
                    source_status=source_status,
                    categories=category_labels,
                    vector_store_id=vector_store_id,
                    md5=runtime.md5,
                    publisher_name=runtime.publisher_name,
                    source_url=runtime.source_url,
                    source_title_resolution=source_title_resolution,
                    repair_memory=list(repair_memory),
                ),
                **regeneration_kwargs,
            )
        except AppError as exc:
            provenance_error: Exception | None = exc
            seen_errors: set[int] = set()
            while (
                isinstance(provenance_error, AppError)
                and provenance_error.code
                != "soft_copy_claim_provenance_coverage_invalid"
                and id(provenance_error) not in seen_errors
            ):
                seen_errors.add(id(provenance_error))
                provenance_error = provenance_error.cause
            is_provenance_failure = (
                isinstance(provenance_error, AppError)
                and provenance_error.code
                == "soft_copy_claim_provenance_coverage_invalid"
            )
            is_summary_projection_failure = (
                exc.code == "regeneration_deterministic_projection_failed"
                and exc.context.get("projection") == "summary_status_content"
            )
            if exc.retryable or not (
                is_provenance_failure or is_summary_projection_failure
            ):
                raise
            diagnostic_hashes: dict[str, str] = {}
            if is_provenance_failure and isinstance(provenance_error, AppError):
                for source_key, log_key in (
                    ("claim_sha256", "claim_sha256"),
                    ("public_text_sha256", "public_copy_sha256"),
                ):
                    value = provenance_error.context.get(source_key)
                    if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value):
                        diagnostic_hashes[log_key] = value
            logger.warning(
                log_event(
                    attempt_ctx,
                    role="orchestrator",
                    event="validation_regen_pre_candidate_failure",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "error_code": exc.code,
                        "projection": (
                            "soft_copy_claim_provenance"
                            if is_provenance_failure
                            else "summary_status_content"
                        ),
                        "input_sha256": sha256_json(artifacts_before),
                        "target_count": len(plan.targets),
                        "candidate_persisted": False,
                        **diagnostic_hashes,
                    },
                )
            )
            raise
        candidate_artifacts = regeneration_response.updated_artifacts
        if verified_source_identity:
            try:
                candidate_authority = build_verified_authority_context(
                    candidate_artifacts,
                    expected_source_identity=verified_source_identity,
                )
            except AppError as exc:
                raise AppError(
                    code="verified_fact_snapshot_invalid",
                    message=(
                        "Verified-facts regeneration candidate lost its authority "
                        "snapshot"
                    ),
                    retryable=False,
                    context={
                        "report_id": runtime.file.file_id,
                        "validation_code": exc.code,
                    },
                    cause=exc,
                ) from exc
            if verified_fact_digest and (
                candidate_authority.verified_fact_digest != verified_fact_digest
            ):
                raise AppError(
                    code="verified_fact_snapshot_invalid",
                    message=(
                        "Verified-facts regeneration candidate changed its fact digest"
                    ),
                    retryable=False,
                    context={"report_id": runtime.file.file_id},
                )
            if (
                verified_authority_context is not None
                and candidate_authority != verified_authority_context
            ):
                raise AppError(
                    code="verified_fact_snapshot_invalid",
                    message=(
                        "Verified-facts regeneration candidate changed its authority "
                        "snapshot"
                    ),
                    retryable=False,
                    context={"report_id": runtime.file.file_id},
                )
        _reconcile_candidate_key_figure_projections(
            before=artifacts_before,
            candidate=candidate_artifacts,
            evidence_packs=evidence_packs,
        )
        artifact_diff = _artifact_diff_summary(artifacts_before, candidate_artifacts)
        candidate_artifacts_path = _require_candidate_artifacts_path(
            regeneration_response,
            verified_mode=verified_mode,
            report_id=runtime.file.file_id,
        )
        candidate_enforced = bool(candidate_artifacts_path)
        deterministic_mutation_paths = tuple(
            getattr(regeneration_response, "deterministic_mutation_paths", []) or []
        )
        planned_summary_reconstructions = {
            match.group(1)
            for target in plan.targets
            if target.repair_action == "REGENERATE_ITEM"
            for path in target.allowed_paths
            if (
                match := re.fullmatch(
                    r"(summary\.(?:tldr|card_tldr_compact|executive_summary))"
                    r"\[claim_index=\d+\]",
                    path,
                )
            )
        }
        unsafe_deterministic_mutations = (
            set(deterministic_mutation_paths) - planned_summary_reconstructions
        )
        repair_decisions = tuple(
            getattr(regeneration_response, "repair_decisions", []) or []
        )
        (
            executed_action,
            executed_strategy,
            executed_evidence_ids,
            _has_execution_decisions,
        ) = _executed_repair_metadata(regeneration_response)
        abstained_noop_candidate = (
            executed_action == "ABSTAIN"
            and not regeneration_response.regenerated_sections
            and not deterministic_mutation_paths
        )
        verified_mutation_paths = _verified_deterministic_mutation_paths(
            paths=deterministic_mutation_paths,
            before=artifacts_before,
            after=candidate_artifacts,
            plan=plan,
            doc_map=context_doc_map,
            evidence_packs=evidence_packs,
            repair_decisions=repair_decisions,
        )
        removed_summary_claim_paths = {
            str(path)
            for target in plan.targets
            if target.target_section == "summary"
            and target.repair_action == "REMOVE_CLAIM"
            for path in target.allowed_paths
            if str(path).startswith("summary.claim_evidence_map[")
        }
        removed_summary_claim_paths.update(
            path
            for path in verified_mutation_paths
            if path.startswith("summary.claim_evidence_map[")
        )
        candidate_result = (
            validate_regeneration_candidate(
                current_artifacts=working_artifacts,
                candidate_artifacts=candidate_artifacts,
                evidence_packs=evidence_packs,
                ctx=attempt_ctx,
                planned_prompt_namespaces=tuple(
                    namespace
                    for target in plan.targets
                    for namespace in target.prompt_namespaces
                ),
                actual_prompt_namespaces=tuple(regeneration_response.prompt_namespaces),
                baseline_retained_claim_severities=(
                    _retained_claim_severity_by_fingerprint(current_validation_report)
                ),
                removed_insight_ids=tuple(regeneration_response.removed_insight_ids),
                removed_summary_claim_paths=tuple(sorted(removed_summary_claim_paths)),
                verified_facts_only=bool(verified_source_identity),
            )
            if candidate_enforced
            else CandidateIntegrityResult(issues=[], evidence_lineage=[])
        )
        candidate_audit_path = ""
        if candidate_enforced:
            candidate_audit_path = _store_regeneration_candidate_audit(
                runtime=runtime,
                dependencies=dependencies,
                audit=_candidate_audit(
                    runtime=runtime,
                    attempt_index=attempt_index,
                    transformation_scope=regeneration_response.regenerated_sections,
                    current_artifacts=working_artifacts,
                    candidate_artifacts=candidate_artifacts,
                    current_artifacts_path=candidate_parent_path,
                    candidate_artifacts_path=candidate_artifacts_path,
                    candidate_result=candidate_result,
                    regeneration_response=regeneration_response,
                    plan=plan,
                ),
                ctx=attempt_ctx,
            )
            evidence_paths[f"artifacts_regen_candidate_{attempt_index}"] = (
                candidate_artifacts_path
            )
            evidence_paths[f"regeneration_candidate_audit_{attempt_index}"] = (
                candidate_audit_path
            )
        if regeneration_response.artifacts_snapshot_path:
            evidence_paths[f"artifacts_regen_attempt_{attempt_index}"] = (
                regeneration_response.artifacts_snapshot_path
            )
        regenerated_payload = merge_artifacts_into_payload(
            deepcopy(base_payload), candidate_artifacts
        )
        payload_overrides = _bounded_payload_overrides(
            getattr(regeneration_response, "payload_overrides", {})
        )
        if payload_overrides:
            # Deterministic identity corrections are part of the candidate:
            # they are validated with it and promoted (or dropped) with it.
            for field_name, value in payload_overrides.items():
                setattr(regenerated_payload, field_name, str(value))
        validation_pack_name = (
            f"validation_regen_candidate_{attempt_index}"
            if candidate_enforced
            else "validation"
        )
        scope_validation = _scope_validation_report(
            before=artifacts_before,
            after=candidate_artifacts,
            plan=plan,
            verified_derived_roots=candidate_result.verified_derived_roots,
            deterministic_mutation_paths=deterministic_mutation_paths,
            doc_map=context_doc_map,
            evidence_packs=evidence_packs,
            repair_decisions=repair_decisions,
        )
        if draft_plan is not None:
            # Per-attempt scope is checked above.  Cumulative scope contains
            # only the original targets and the newly reviewed draft targets.
            cumulative_plan = replace(
                draft_plan, targets=[*draft_plan.targets, *plan.targets]
            )
            cumulative_result = validate_regeneration_candidate(
                current_artifacts=promoted_artifacts,
                candidate_artifacts=candidate_artifacts,
                evidence_packs=evidence_packs,
                ctx=attempt_ctx,
                planned_prompt_namespaces=tuple(
                    namespace
                    for target in cumulative_plan.targets
                    for namespace in target.prompt_namespaces
                ),
                actual_prompt_namespaces=tuple(
                    dict.fromkeys(
                        (
                            *draft_prompt_namespaces,
                            *regeneration_response.prompt_namespaces,
                        )
                    )
                ),
                baseline_retained_claim_severities=(
                    _retained_claim_severity_by_fingerprint(promoted_validation_report)
                ),
                verified_facts_only=True,
            )
            candidate_result = CandidateIntegrityResult(
                issues=[*candidate_result.issues, *cumulative_result.issues],
                evidence_lineage=[
                    *candidate_result.evidence_lineage,
                    *cumulative_result.evidence_lineage,
                ],
                verified_derived_roots=candidate_result.verified_derived_roots,
            )
            cumulative_scope = _scope_validation_report(
                before=promoted_artifacts,
                after=candidate_artifacts,
                plan=cumulative_plan,
                verified_derived_roots=cumulative_result.verified_derived_roots,
                doc_map=context_doc_map,
                evidence_packs=evidence_packs,
            )
            scope_validation = _merge_public_editorial_quality(
                scope_validation, cumulative_scope
            )
        payload_completeness_issue = None
        try:
            _ensure_report_payload_complete(
                regenerated_payload,
                artifacts=candidate_artifacts,
                ctx=attempt_ctx,
                file_id=runtime.file.file_id,
                stage=f"regeneration_attempt_{attempt_index}",
            )
        except AppError as exc:
            if exc.code != "report_payload_incomplete":
                raise
            missing_fields = [
                str(value).strip()
                for value in exc.context.get("missing_fields", [])
                if str(value).strip()
            ]
            missing_summary = ", ".join(missing_fields) or "required fields"
            payload_completeness_issue = ValidationIssue(
                schema_version="1.0",
                message=(
                    "[report_payload_incomplete] Candidate report payload is "
                    f"missing {missing_summary}."
                ),
                severity="error",
                affected_section="report_payload",
                rule_id="report_payload_incomplete",
                entity_id=str(runtime.file.file_id),
            )
        deterministic_candidate_rejection = bool(
            not candidate_result.passed
            or any(
                str(issue.severity or "").strip().lower() == "error"
                for issue in scope_validation.issues
            )
            or payload_completeness_issue is not None
            or abstained_noop_candidate
            or (
                draft_plan is not None
                and bool(payload_overrides or unsafe_deterministic_mutations)
            )
        )
        claim_reuse_eligible = bool(
            candidate_enforced
            and draft_plan is None
            and plan.mode == "targeted"
            and candidate_result.passed
            and not any(
                str(issue.severity or "").strip().lower() == "error"
                for issue in scope_validation.issues
            )
            and payload_completeness_issue is None
        )
        if deterministic_candidate_rejection:
            # A structurally inadmissible candidate is not eligible for either
            # provider validation or independent editorial review. Preserve
            # the baseline failure and merge the deterministic candidate
            # diagnostics below so the attempt remains auditable without
            # turning it into a misleading model/client failure.
            candidate_provider_validation = current_validation_report
        else:
            candidate_provider_validation = _run_validation_with_fallback(
                runtime=runtime,
                mode_ctx=attempt_ctx,
                dependencies=dependencies,
                validation_req=ValidationRequest(
                    schema_version="1.1",
                    report_id=ReportId(runtime.file.file_id),
                    report=regenerated_payload,
                    artifacts=candidate_artifacts,
                    evidence_packs=evidence_packs,
                    vector_store_id=vector_store_id,
                    source_id=validation_source_identity,
                    prior_claim_validation_package=(
                        promoted_claim_validation_package
                        if claim_reuse_eligible
                        else None
                    ),
                    prior_claim_validation_artifact_hash=(
                        sha256_json(working_artifacts) if claim_reuse_eligible else ""
                    ),
                    validation_mode=(
                        "verified_facts"
                        if verified_source_identity
                        else (
                            "inline_deterministic"
                            if deterministic_candidate_rejection
                            else "full"
                        )
                    ),
                    deterministic_grounding_passed=candidate_result.passed,
                    publisher_name=runtime.publisher_name,
                    report_name=runtime.source_report_name or runtime.report_title,
                    source_url=runtime.source_url,
                    source_text=source_text,
                    source_pages=list(source_pages),
                    source_title_resolution=source_title_resolution,
                ),
                pack_name=validation_pack_name,
                openai_client=(
                    None
                    if deterministic_candidate_rejection
                    else validation_openai_client
                ),
            )
        semantic_grounding_validation_status = (
            "not_evaluated_due_to_deterministic_failure"
            if deterministic_candidate_rejection
            else "evaluated"
        )
        candidate_validation_report = _candidate_validation_report(
            candidate_provider_validation, candidate_result
        )
        candidate_validation_report = _merge_public_editorial_quality(
            candidate_validation_report,
            scope_validation,
        )
        if deterministic_candidate_rejection:
            editorial_validation = None
            editorial_path = ""
        else:
            editorial_validation, editorial_path = (
                _evaluate_and_store_public_editorial_quality(
                    runtime=runtime,
                    dependencies=dependencies,
                    artifacts=candidate_artifacts,
                    pack_name=(
                        f"public_editorial_quality_regen_attempt_{attempt_index}"
                    ),
                    ctx=attempt_ctx,
                    openai_client=validation_openai_client,
                    verified_source_identity=verified_source_identity,
                    verified_fact_digest=verified_fact_digest,
                    evidence_packs=evidence_packs,
                )
            )
            candidate_validation_report = _merge_public_editorial_quality(
                candidate_validation_report, editorial_validation
            )
        if payload_completeness_issue is not None:
            candidate_validation_report = replace(
                candidate_validation_report,
                status="fail",
                severity="error",
                issues=[
                    *candidate_validation_report.issues,
                    payload_completeness_issue,
                ],
            )
        candidate_input_sha256 = sha256_json(artifacts_before)
        candidate_sha256 = sha256_json(candidate_artifacts)
        validator_identity = _candidate_validator_identity(runtime)
        rejection_fingerprint = candidate_rejection_fingerprint(
            candidate_sha256=candidate_sha256,
            input_sha256=candidate_input_sha256,
            validator_identity=validator_identity,
        )
        candidate_changed = candidate_sha256 != candidate_input_sha256
        repeated_candidate_hash = candidate_changed and (
            rejection_fingerprint in rejected_candidate_hashes
        )
        if repeated_candidate_hash:
            candidate_validation_report = _append_candidate_hash_repeat_issue(
                candidate_validation_report
            )
        candidate_validation_path = _store_validation_snapshot(
            runtime=runtime,
            dependencies=dependencies,
            report=candidate_validation_report,
            pack_name=validation_pack_name,
            ctx=attempt_ctx,
        )
        candidate_validation_report = replace(
            candidate_validation_report, source_path=candidate_validation_path
        )
        repair_delta = _repair_delta(
            current_validation_report, candidate_validation_report
        )
        repair_delta = replace(
            repair_delta,
            introduced_hard_failure_count=_introduced_hard_failure_count(
                current_validation_report, candidate_validation_report
            ),
        )
        strategy_fingerprint = _attempt_strategy_fingerprint(
            plan, regeneration_response
        )
        scope_failed = any(
            issue.rule_id == "regeneration_scope_violation"
            for issue in candidate_validation_report.issues
        )
        lineage_failure_rules = {
            "grounding",
            "soft_copy_claim_provenance",
            "regeneration_source_page",
            "regeneration_claim_support",
        }
        evidence_lineage_failed = bool(
            any(item.validation_issues for item in candidate_result.evidence_lineage)
            or any(
                item.rule_id in lineage_failure_rules
                for item in candidate_result.issues
            )
        )
        repair_delta = replace(
            repair_delta,
            mutation_scope_result="fail" if scope_failed else "pass",
            evidence_lineage_result="fail" if evidence_lineage_failed else "pass",
            introduced_failure_categories=_introduced_failure_categories(
                candidate_validation_report, repair_delta
            ),
            semantic_grounding_validation_status=(semantic_grounding_validation_status),
            repair_action=executed_action,
            repair_strategy=executed_strategy,
            evidence_ids_used=executed_evidence_ids,
            strategy_fingerprint=strategy_fingerprint,
            candidate_sha256=candidate_sha256,
            input_sha256=candidate_input_sha256,
            validator_identity=validator_identity,
        )
        # Reject the attempted combination and failed target strategies.
        # A validated optional-period removal that resolved its own issue may
        # be reapplied alongside a different target after atomic rollback.
        planned_strategy_keys = _planned_rejected_strategy_keys(
            plan,
            repair_delta,
            payload_overrides=payload_overrides,
            candidate_evaluated=(
                not deterministic_candidate_rejection
                and not scope_failed
                and not evidence_lineage_failed
            ),
        )
        if editorial_path:
            evidence_paths[
                f"public_editorial_quality_regen_attempt_{attempt_index}"
            ] = editorial_path
        validation_snapshot_path = _store_validation_snapshot(
            runtime=runtime,
            dependencies=dependencies,
            report=candidate_validation_report,
            pack_name=f"validation_regen_attempt_{attempt_index}",
            ctx=attempt_ctx,
        )
        evidence_paths[f"validation_regen_attempt_{attempt_index}"] = (
            validation_snapshot_path
        )
        promotion_outcome = "not_attempted"
        repeated_rejected_strategy = False
        artifacts_path = regeneration_response.artifacts_path
        if candidate_enforced:
            if candidate_validation_report.status == "pass":
                promotion_audit = _candidate_audit(
                    runtime=runtime,
                    attempt_index=attempt_index,
                    transformation_scope=regeneration_response.regenerated_sections,
                    current_artifacts=artifacts_before,
                    candidate_artifacts=candidate_artifacts,
                    current_artifacts_path=candidate_parent_path,
                    candidate_artifacts_path=candidate_artifacts_path,
                    candidate_result=candidate_result,
                    validation_report=candidate_validation_report,
                    promotion_outcome="promoted",
                    plan=plan,
                    repair_delta=repair_delta,
                    strategy_fingerprint=strategy_fingerprint,
                    regeneration_response=regeneration_response,
                    latency_ms=max(
                        0,
                        int((perf_counter() - attempt_started) * 1000),
                    ),
                )
                try:
                    (
                        artifacts_path,
                        canonical_validation_path,
                        retained_claim_candidate_path,
                        retained_claim_candidate,
                        promotion_audit_path,
                    ) = _promote_validated_regeneration_candidate(
                        runtime=runtime,
                        dependencies=dependencies,
                        candidate_artifacts=candidate_artifacts,
                        candidate_validation_report=candidate_validation_report,
                        candidate_validation_pack_name=validation_pack_name,
                        promoted_artifacts=promoted_artifacts,
                        promoted_validation_report=promoted_validation_report,
                        promoted_claim_validation_package=(
                            promoted_claim_validation_package
                        ),
                        current_artifacts_path=current_artifacts_path,
                        expected_generation=pinned_generation,
                        expected_source_id=validation_source_identity,
                        expected_source_md5=str(runtime.md5 or ""),
                        require_execution_identity=verified_mode,
                        evidence_packs=evidence_packs,
                        promotion_audit=promotion_audit,
                        ctx=attempt_ctx,
                    )
                except Exception as promotion_error:
                    if (
                        isinstance(promotion_error, AppError)
                        and promotion_error.code
                        == "regeneration_promotion_inconsistent"
                    ):
                        raise
                    try:
                        _store_regeneration_candidate_audit(
                            runtime=runtime,
                            dependencies=dependencies,
                            audit=_candidate_audit(
                                runtime=runtime,
                                attempt_index=attempt_index,
                                transformation_scope=(
                                    regeneration_response.regenerated_sections
                                ),
                                current_artifacts=working_artifacts,
                                candidate_artifacts=candidate_artifacts,
                                current_artifacts_path=candidate_parent_path,
                                candidate_artifacts_path=candidate_artifacts_path,
                                candidate_result=candidate_result,
                                validation_report=candidate_validation_report,
                                promotion_outcome="rolled_back",
                                plan=plan,
                                repair_delta=repair_delta,
                                strategy_fingerprint=strategy_fingerprint,
                                regeneration_response=regeneration_response,
                                latency_ms=max(
                                    0,
                                    int((perf_counter() - attempt_started) * 1000),
                                ),
                            ),
                            ctx=attempt_ctx,
                        )
                    except Exception as audit_error:
                        logger.warning(
                            log_event(
                                attempt_ctx,
                                role="orchestrator",
                                event="validation_regen_promotion_audit_failed",
                                module=logger.name,
                                fields={"cause_code": type(audit_error).__name__},
                            )
                        )
                    raise
                promotion_state = (
                    candidate_artifacts,
                    replace(
                        candidate_validation_report,
                        source_path=canonical_validation_path,
                    ),
                    artifacts_path,
                )
                (
                    promoted_artifacts,
                    promoted_validation_report,
                    current_artifacts_path,
                ) = promotion_state
                working_artifacts = promoted_artifacts
                current_validation_report = promoted_validation_report
                promoted_claim_validation_package = retained_claim_candidate
                promotion_outcome = "promoted"
                evidence_paths["artifacts"] = artifacts_path
                evidence_paths["validation"] = canonical_validation_path
                evidence_paths["validation_retained_claim_validation_candidate"] = (
                    retained_claim_candidate_path
                )
                candidate_audit_path = promotion_audit_path
                promoted_payload_overrides = payload_overrides
            else:
                promotion_outcome = "rolled_back"
                artifacts_path = current_artifacts_path
                blocking_issues = [
                    issue
                    for issue in candidate_validation_report.issues
                    if str(issue.severity or "").strip().lower() == "error"
                ]
                retain_draft = bool(
                    verified_source_identity
                    and verified_fact_digest
                    and verified_authority_context is not None
                    and candidate_enforced
                    and attempt_index < max_attempts
                    and plan.mode == "targeted"
                    and plan.targets
                    and all(
                        target.repair_action == "REGENERATE_ITEM"
                        for target in plan.targets
                    )
                    and not deterministic_candidate_rejection
                    and not unsafe_deterministic_mutations
                    and not payload_overrides
                    and candidate_changed
                    and not repeated_candidate_hash
                    and editorial_validation is not None
                    and candidate_provider_validation.status == "pass"
                    and blocking_issues
                    and all(
                        str(issue.violation_type or "") == "editorial_only"
                        and str(issue.entailment_outcome or "").strip().casefold()
                        not in {"contradicted", "not_established"}
                        and (
                            normalize_claim_classification(issue.classification)
                            in {"analyst_interpretation", "prescriptive_recommendation"}
                            or (
                                not str(issue.classification or "").strip()
                                and issue.affected_section == "public_items"
                                and not issue.entity_id
                                and not issue.repair_target
                            )
                        )
                        for issue in blocking_issues
                    )
                )
                if retain_draft:
                    # The generator stores before downstream reconciliation.
                    # A private draft's recorded parent must describe exactly
                    # the artifact subsequently used by the planner.
                    try:
                        stored_candidate = dependencies.read_json(
                            ReadJsonRequest(
                                schema_version="1.0", path=candidate_artifacts_path
                            ),
                            attempt_ctx,
                        ).payload
                    except AppError:
                        retain_draft = False
                    else:
                        retain_draft = sha256_json(stored_candidate) == candidate_sha256
                if retain_draft:
                    draft_plan = deepcopy(
                        replace(
                            draft_plan, targets=[*draft_plan.targets, *plan.targets]
                        )
                        if draft_plan is not None
                        else plan
                    )
                    draft_path = candidate_artifacts_path
                    draft_prompt_namespaces = tuple(
                        dict.fromkeys(
                            (
                                *draft_prompt_namespaces,
                                *regeneration_response.prompt_namespaces,
                            )
                        )
                    )
                    working_artifacts = deepcopy(candidate_artifacts)
                    current_validation_report = candidate_validation_report
                    promotion_outcome = "candidate"
                else:
                    working_artifacts = deepcopy(promoted_artifacts)
                    current_validation_report = promoted_validation_report
                    draft_plan = None
                    draft_path = ""
                    draft_prompt_namespaces = ()
                # The attempt fingerprint describes the actual strategy and
                # evidence used.  Re-detecting it here means the attempt
                # repeated an already-rejected combination under another
                # nominal label; stop instead of burning further attempts.
                repeated_rejected_strategy = strategy_fingerprint in (
                    rejected_strategy_keys
                )
                if not retain_draft:
                    rejected_strategy_keys.add(strategy_fingerprint)
                    rejected_strategy_keys.update(planned_strategy_keys)
                repair_memory.append(repair_delta)
                candidate_claim_issues = (
                    _unchanged_candidate_claim_issues(
                        promoted_artifacts,
                        candidate_artifacts,
                        candidate_validation_report.issues,
                    )
                    if verified_mode
                    and not deterministic_candidate_rejection
                    and not retain_draft
                    else []
                )
                if candidate_changed:
                    rejected_candidate_hashes.add(rejection_fingerprint)
                # Deterministic identity corrections are candidate-scoped: a
                # rolled-back candidate leaves the promoted identity untouched.
                promoted_payload_overrides = {}
                candidate_audit_path = _store_regeneration_candidate_audit(
                    runtime=runtime,
                    dependencies=dependencies,
                    audit=_candidate_audit(
                        runtime=runtime,
                        attempt_index=attempt_index,
                        transformation_scope=regeneration_response.regenerated_sections,
                        current_artifacts=artifacts_before,
                        candidate_artifacts=candidate_artifacts,
                        current_artifacts_path=candidate_parent_path,
                        candidate_artifacts_path=candidate_artifacts_path,
                        candidate_result=candidate_result,
                        validation_report=candidate_validation_report,
                        promotion_outcome=promotion_outcome,
                        plan=plan,
                        repair_delta=repair_delta,
                        strategy_fingerprint=strategy_fingerprint,
                        regeneration_response=regeneration_response,
                        latency_ms=max(
                            0, int((perf_counter() - attempt_started) * 1000)
                        ),
                    ),
                    ctx=attempt_ctx,
                )
        else:
            # Legacy dependency doubles predate candidate promotion. Production
            # regeneration always supplies candidate_artifacts_path above.
            promoted_artifacts = candidate_artifacts
            working_artifacts = candidate_artifacts
            promoted_validation_report = candidate_validation_report
            current_validation_report = promoted_validation_report
            if artifacts_path:
                current_artifacts_path = artifacts_path
                pinned_generation = Path(artifacts_path).parent.name
                evidence_paths["artifacts"] = artifacts_path
            if current_validation_report.source_path:
                evidence_paths["validation"] = current_validation_report.source_path
        attempt_result = RegenerationAttemptResult(
            attempt_index=attempt_index,
            plan_mode=plan.mode,
            regenerated_sections=regeneration_response.regenerated_sections,
            validation_before_status=validation_before_status,
            validation_after_status=current_validation_report.status,
            artifacts_path=artifacts_path,
            artifacts_snapshot_path=regeneration_response.artifacts_snapshot_path,
            validation_path=current_validation_report.source_path,
            validation_snapshot_path=validation_snapshot_path,
            candidate_artifacts_path=candidate_artifacts_path,
            candidate_audit_path=candidate_audit_path,
            promotion_outcome=(
                "not_attempted"
                if promotion_outcome == "candidate"
                else promotion_outcome
            ),
            failure_fingerprints=[
                _failure_fingerprint(issue).key
                for issue in current_validation_report.issues
            ],
            repair_delta=repair_delta,
            strategy_fingerprint=strategy_fingerprint,
            latency_ms=max(0, int((perf_counter() - attempt_started) * 1000)),
        )
        attempts.append(attempt_result)
        if repeated_rejected_strategy or repeated_candidate_hash:
            logger.info(
                log_event(
                    attempt_ctx,
                    role="orchestrator",
                    event=(
                        "validation_regen_rejected_candidate_hash_repeated"
                        if repeated_candidate_hash
                        else "validation_regen_equivalent_strategy_rejected"
                    ),
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "strategy_fingerprint": strategy_fingerprint,
                        "candidate_sha256": candidate_sha256,
                    },
                )
            )
            break
        logger.info(
            log_event(
                attempt_ctx,
                role="orchestrator",
                event="validation_regen_attempt_complete",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "attempt_index": attempt_index,
                    "mode": plan.mode,
                    "regenerated_sections": regeneration_response.regenerated_sections,
                    "prompt_namespaces": regeneration_response.prompt_namespaces,
                    "artifacts_path": artifacts_path,
                    "candidate_artifacts_path": candidate_artifacts_path,
                    "candidate_audit_path": candidate_audit_path,
                    "promotion_outcome": promotion_outcome,
                    "artifacts_snapshot_path": (
                        regeneration_response.artifacts_snapshot_path
                    ),
                    "artifact_diff": artifact_diff,
                    "validation_after_status": current_validation_report.status,
                },
            )
        )
        if public_issues:
            logger.info(
                log_event(
                    attempt_ctx,
                    role="orchestrator",
                    event="public_editorial_repair_completed",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "regenerated_sections": (
                            regeneration_response.regenerated_sections
                        ),
                    },
                )
            )
        if editorial_validation is not None:
            logger.info(
                log_event(
                    attempt_ctx,
                    role="orchestrator",
                    event="public_editorial_repair_revalidated",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                        "status": current_validation_report.status,
                        "quality_report_path": editorial_path,
                    },
                )
            )
        if current_validation_report.status == "pass":
            logger.info(
                log_event(
                    attempt_ctx,
                    role="orchestrator",
                    event="validation_regen_pass",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "attempt_index": attempt_index,
                    },
                )
            )
            final_status = "pass"
            break
        final_status = current_validation_report.status

    max_reached = (
        current_validation_report.status != "pass" and len(attempts) >= max_attempts
    )

    if max_reached:
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="validation_regen_max_attempts_reached",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "attempt_count": len(attempts),
                    "max_attempts": max_attempts,
                    "remaining_status": current_validation_report.status,
                    "unresolved_sections": [
                        issue.affected_section
                        for issue in current_validation_report.issues
                    ],
                },
            )
        )
        final_status = "fail"
    loop_state = RegenerationLoopState(
        attempt_count=len(attempts),
        max_attempts=max_attempts,
        final_status=final_status,
        max_reached=max_reached,
    )
    return (
        promoted_artifacts,
        promoted_validation_report,
        attempts,
        loop_state,
        evidence_paths,
        promoted_payload_overrides,
    )


def _regeneration_target_details(targets) -> List[Dict[str, Any]]:
    details: List[Dict[str, Any]] = []
    for target in targets:
        rule_ids = sorted(
            {
                str(issue.rule_id or "").strip()
                for issue in target.issues
                if str(issue.rule_id or "").strip()
            }
        )
        details.append(
            {
                "target_section": target.target_section,
                "regenerate_steps": list(target.regenerate_steps),
                "prompt_namespaces": list(target.prompt_namespaces),
                "rule_ids": rule_ids,
            }
        )
    return details


def _artifact_diff_summary(
    before: Dict[str, Any],
    after: Dict[str, Any],
) -> Dict[str, List[str]]:
    before_keys = set(before.keys()) if isinstance(before, dict) else set()
    after_keys = set(after.keys()) if isinstance(after, dict) else set()
    common = before_keys & after_keys
    return {
        "added_keys": sorted(after_keys - before_keys),
        "removed_keys": sorted(before_keys - after_keys),
        "changed_keys": sorted(
            key for key in common if before.get(key) != after.get(key)
        ),
    }


def _store_validation_snapshot(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    report: ValidationReport,
    pack_name: str,
    ctx,
) -> str:
    output_path = dependencies.analysis_pack_path(
        AnalysisPackPathRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            report_slug=runtime.report_name,
        ),
        ctx,
    ).output_path
    payload = report.to_dict()
    payload["source_path"] = output_path
    dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=pack_name,
            payload=payload,
            report_slug=runtime.report_name,
        ),
        ctx,
    )
    return output_path


def _promote_validated_regeneration_candidate(
    *,
    runtime: ReportRuntimeState,
    dependencies: ReportAnalysisDependencies,
    candidate_artifacts: Dict[str, Any],
    candidate_validation_report: ValidationReport,
    candidate_validation_pack_name: str,
    promoted_artifacts: Dict[str, Any],
    promoted_validation_report: ValidationReport,
    promoted_claim_validation_package: Dict[str, Any] | None,
    current_artifacts_path: str,
    expected_generation: str | None = None,
    expected_source_id: str = "",
    expected_source_md5: str = "",
    require_execution_identity: bool = False,
    evidence_packs: Dict[str, Any] | None = None,
    promotion_audit: RegenerationCandidateAudit | None = None,
    ctx,
) -> tuple[str, str, str, Dict[str, Any], str]:
    """Commit the validated artifact, grounding, validation, and audit together."""

    if require_execution_identity:
        if not str(expected_source_id or "").strip() or not isinstance(
            evidence_packs, dict
        ):
            raise AppError(
                code="retained_claim_candidate_package_context_missing",
                message=(
                    "Verified promotion requires the candidate evidence context "
                    "for retained-claim package validation"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        if str(candidate_validation_report.status or "").casefold() not in {
            "pass",
            "passed",
        }:
            raise AppError(
                code="retained_claim_candidate_validation_not_passed",
                message=(
                    "Verified regeneration promotion requires a passing current "
                    "validation report"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        if not str(candidate_validation_report.source_path or "").strip():
            raise AppError(
                code="retained_claim_candidate_validation_artifact_missing",
                message=(
                    "Verified regeneration promotion requires the persisted "
                    "candidate validation artifact"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        try:
            persisted_validation = dependencies.read_json(
                ReadJsonRequest(
                    schema_version="1.0",
                    path=str(candidate_validation_report.source_path),
                ),
                ctx,
            ).payload
        except AppError as exc:
            raise AppError(
                code="retained_claim_candidate_validation_artifact_invalid",
                message=(
                    "Verified regeneration promotion could not read the current "
                    "candidate validation artifact"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id, "cause_code": exc.code},
                cause=exc,
            ) from exc
        if not isinstance(persisted_validation, dict) or sha256_json(
            persisted_validation
        ) != sha256_json(candidate_validation_report.to_dict()):
            raise AppError(
                code="retained_claim_candidate_validation_artifact_stale",
                message=(
                    "Verified regeneration promotion found a stale candidate "
                    "validation artifact"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        for validation_issue in candidate_validation_report.issues:
            rule_id = str(validation_issue.rule_id or "").strip().lower()
            code = str(validation_issue.violation_type or "").strip().lower()
            if rule_id == "grounding" and (
                code.startswith("grounding_")
                or code.startswith("validation_grounding_")
            ):
                raise AppError(
                    code="retained_claim_candidate_grounding_contract_failed",
                    message=(
                        "Verified regeneration promotion cannot proceed after a "
                        "grounding contract failure"
                    ),
                    retryable=False,
                    context={
                        "report_id": runtime.file.file_id,
                        "grounding_code": code,
                    },
                )

    _require_no_interrupted_promotion(runtime, dependencies, ctx)
    retained_claim_candidate = _load_candidate_claim_validation_for_promotion(
        runtime=runtime,
        dependencies=dependencies,
        candidate_validation_pack_name=candidate_validation_pack_name,
        expected_artifact_hash=sha256_json(candidate_artifacts),
        expected_source_id=expected_source_id,
        expected_source_md5=expected_source_md5,
        require_execution_identity=require_execution_identity,
        candidate_artifacts=candidate_artifacts,
        evidence_packs=evidence_packs,
        ctx=ctx,
    )
    if promotion_audit is None:
        raise AppError(
            code="regeneration_promotion_audit_missing",
            message="Validated regeneration promotion requires a final audit",
            retryable=False,
            context={"report_id": runtime.file.file_id},
        )
    parent = Path(current_artifacts_path).parent
    if expected_generation is None:
        expected_generation = (
            parent.name if parent.parent.name == ".generations" else ""
        )
    audit_name = f"regeneration_candidate_audit_{promotion_audit.attempt_index}"
    committed = report_analysis_store_service.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            report_slug=runtime.report_name,
            expected_generation=expected_generation,
            packs={
                "artifacts": candidate_artifacts,
                "validation": candidate_validation_report.to_dict(),
                **(
                    {"authoritative_evidence": evidence_packs}
                    if evidence_packs is not None
                    else {}
                ),
                "validation_retained_claim_validation_candidate": (
                    retained_claim_candidate
                ),
                audit_name: asdict(promotion_audit),
            },
        ),
        ctx,
        write_bytes=dependencies.write_bytes,
    )
    return (
        committed.pack_paths["artifacts"],
        committed.pack_paths["validation"],
        committed.pack_paths["validation_retained_claim_validation_candidate"],
        retained_claim_candidate,
        committed.pack_paths[audit_name],
    )
