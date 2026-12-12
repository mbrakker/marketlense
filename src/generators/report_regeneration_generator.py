from __future__ import annotations

import hashlib
import json
import logging
import re
from contextlib import suppress
from copy import deepcopy
from dataclasses import asdict, dataclass, field, replace
from difflib import SequenceMatcher
from typing import Any, Callable, Dict, List, Sequence

from src.contracts.claim_validation import normalize_claim_classification
from src.contracts.regeneration import (
    ArtifactRegenerationRequest,
    ArtifactRegenerationResponse,
    RegenerationIssue,
    RegenerationTarget,
    RepairDecision,
    RepairPatchOperation,
)
from src.contracts.report_models import REQUIRED_REPORT_PAYLOAD_INSIGHTS
from src.contracts.run_context import RunContext
from src.contracts.soft_copy_claim_provenance import (
    SoftCopyClaimProvenance,
    resolve_soft_copy_public_text_partition,
    soft_copy_claim_provenance_from_payload,
    soft_copy_material_sentences,
    soft_copy_public_text,
    soft_copy_sentence_hash,
    valid_soft_copy_evidence_selection,
)
from src.contracts.validation import ValidationRequest
from src.generators._artifact_generator.storage import (
    _soft_copy_claim_provenance_payload,
    finalize_regeneration_candidate_artifacts,
)
from src.generators.artifact_generator import (
    apply_artifact_family_policy,
    assemble_artifacts_payload,
    build_toc_artifacts,
    render_artifact_json_model,
    store_artifacts_payload,
)
from src.generators.artifact_normalization import (
    _is_complete_short_sentence,
    _ordered_item_evidence_ids,
    artifact_base_variables,
    artifact_evidence_span_index,
    artifact_quote_candidates,
    artifact_vector_store_enabled,
    bind_artifact_evidence_spans,
    build_expert_synthesis_context,
    build_verified_fact_doc_map,
    discard_location_only_insights,
    discard_location_only_quotes,
    eligible_final_insight_candidates,
    fallback_artifact_insights_from_findings,
    normalize_artifact_editorial_plan,
    normalize_artifact_evidence_ids,
    normalize_artifact_insights,
    normalize_artifact_quotes,
    normalize_artifact_source_status,
    normalize_artifact_summary,
    normalize_artifact_toc_entries,
    normalize_artifact_topics,
    normalize_expert_domain,
    remap_editorial_plan_to_verified_facts,
    restore_artifact_insight_factual_fields,
    select_artifact_insights,
    strip_linkedin_inline_reference_ids,
    validate_final_insight_candidate_lineage,
)
from src.generators.artifact_normalization import (
    page_bound_direct_evidence_packs as _page_bound_direct_evidence_packs,
)
from src.generators.artifact_prompt_provenance import (
    ARTIFACT_PROMPT_VALIDATOR_VERSION,
    artifact_family_for_producing_namespace,
    artifact_prompt_identity,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.public_editorial_quality_generator import (
    evaluate_public_editorial_quality,
)
from src.generators.report_generation_shared import resolve_doc_map_metadata
from src.generators.report_title_resolution_generator import source_backed_title
from src.generators.soft_copy_claim_provenance import (
    retained_soft_copy_claims_cover_text,
)
from src.generators.validation.evidence import retrieve_evidence_windows
from src.generators.validation.preparation import prepare_validation_inputs
from src.generators.validation.regeneration_candidate import (
    canonical_verified_editorial_plan_revision,
)
from src.generators.verified_claims_canary import project_verified_facts_as_insights
from src.services import prompt_service, report_analysis_store_service
from src.utils.analysis_family import family_is_abstained
from src.utils.cache_utils import sha256_json
from src.utils.coercion import string_value as _s
from src.utils.editorial_identity import failed_insight_id
from src.utils.errors import AppError
from src.utils.json_utils import dump_json_text as _dump_json
from src.utils.logging import child_context, log_event
from src.utils.model_client_contract import require_injected_model_client

logger = logging.getLogger("market_lense.report_regeneration_generator")


@dataclass
class _RegenerationState:
    toc_entries: List[Dict[str, Any]]
    toc_topics: List[str]
    topic_briefs: List[Dict[str, Any]]
    editorial_plan: Dict[str, Any]
    summary: Dict[str, Any]
    insights_candidates: List[Dict[str, Any]]
    insights_final: List[Dict[str, Any]]
    quotes_final: List[Dict[str, Any]]
    cover_semantics: Dict[str, Any]
    expert_comment: str
    linkedin_post: str
    source_status: Dict[str, Any]
    visual_authority_candidates: List[Dict[str, Any]] = field(default_factory=list)
    visual_authority_facts: List[Dict[str, Any]] = field(default_factory=list)
    visual_authority_evidence_packs: Dict[str, Any] = field(default_factory=dict)
    visual_authority_digest: str = ""
    regenerated_sections: List[str] = field(default_factory=list)
    prompt_namespaces: List[str] = field(default_factory=list)
    prompt_identities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    producing_prompt_identities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    regeneration_prompt_requirements: Dict[str, str] = field(default_factory=dict)
    soft_copy_claim_bindings: Dict[str, List[Dict[str, Any]]] = field(
        default_factory=dict
    )
    soft_copy_prompt_identities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    soft_copy_generation_attempts: Dict[str, int] = field(default_factory=dict)
    existing_soft_copy_claim_provenance: Dict[str, Any] = field(default_factory=dict)
    working_soft_copy_claim_provenance: Dict[str, Any] | None = None
    replaced_soft_copy_families: List[str] = field(default_factory=list)
    replaced_soft_copy_claim_ids: Dict[str, List[str]] = field(default_factory=dict)
    soft_copy_repair_texts: Dict[str, List[str]] = field(default_factory=dict)
    soft_copy_repair_lineage: Dict[str, str] = field(default_factory=dict)
    soft_copy_evidence_selections: Dict[str, Dict[str, Any]] = field(
        default_factory=dict
    )
    payload_overrides: Dict[str, Any] = field(default_factory=dict)
    selected_evidence_ids: List[str] = field(default_factory=list)
    removed_insight_ids: set[str] = field(default_factory=set)
    repair_decisions: List[RepairDecision] = field(default_factory=list)
    deterministic_repairs: List[str] = field(default_factory=list)
    deterministic_mutation_paths: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class _RegenerationRuntime:
    request: ArtifactRegenerationRequest
    safe_doc_map: Dict[str, Any]
    safe_evidence: Dict[str, Any]
    base_vars: Dict[str, Any]
    quote_candidates: List[Dict[str, Any]]
    expert_domain: str
    artifact_use_vector_store: bool
    openai_client: Any
    prompt_client: Any


@dataclass(frozen=True)
class _RegenerationHandlerExecution:
    handler: "_RegenerationHandler"
    runtime: _RegenerationRuntime
    state: _RegenerationState
    target: RegenerationTarget
    target_ctx: RunContext
    grounding_package: Dict[str, Any]


@dataclass(frozen=True)
class _SoftCopyClaimRepair:
    """One retained sentence that can be safely repaired in place."""

    artifact_family: str
    claim: SoftCopyClaimProvenance
    text: str
    start: int
    end: int
    issue: RegenerationIssue
    issues: tuple[RegenerationIssue, ...] = ()


@dataclass(frozen=True)
class _ClaimRepairProposal:
    """The only provider-authored content allowed for an atomic claim repair."""

    action: str
    replacement_text: str
    evidence_ids_used: List[str]
    schema_version: str = "1.0"
    no_op: bool = False


@dataclass(frozen=True)
class _RegenerationHandler:
    target_section: str
    prompt_namespaces: tuple[str, ...]
    current_section_payload: Callable[[Dict[str, Any]], Any]
    extra_fix_checklist: tuple[str, ...]
    handle: Callable[[_RegenerationHandlerExecution], None]


def regenerate_artifacts(
    request: ArtifactRegenerationRequest,
    *,
    openai_client=None,
    prompt_client=prompt_service,
    analysis_store=report_analysis_store_service,
) -> ArtifactRegenerationResponse:
    ctx = request.ctx
    safe_artifacts = (
        deepcopy(request.current_artifacts)
        if isinstance(request.current_artifacts, dict)
        else {}
    )
    safe_doc_map = request.doc_map if isinstance(request.doc_map, dict) else {}
    safe_evidence = (
        deepcopy(request.evidence_packs)
        if isinstance(request.evidence_packs, dict)
        else {}
    )
    # Regeneration helpers may enrich working evidence while assembling a
    # candidate. Keep an immutable per-attempt copy for deterministic
    # projection rebuilding so the finalizer and candidate validator consume
    # the same retained evidence, independent of helper mutations.
    canonical_evidence = deepcopy(safe_evidence)
    availability = normalize_artifact_source_status(
        request.source_status,
        request.settings,
        has_density=isinstance(request.source_status, dict)
        and (
            "text_density" in request.source_status
            or "density_threshold" in request.source_status
        ),
        vector_store_id=request.vector_store_id,
    )
    artifact_use_vector_store = artifact_vector_store_enabled(
        settings=request.settings,
        vector_store_id=request.vector_store_id,
    )
    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_regeneration_start",
            module=logger.name,
            fields={
                "report_id": request.report_id,
                "attempt_index": request.attempt_index,
                "plan_mode": request.plan.mode,
                "targets": [target.target_section for target in request.plan.targets],
            },
        )
    )

    expert_domain = normalize_expert_domain(request.categories)
    fallback_toc_bundle = build_toc_artifacts(doc_map=safe_doc_map)
    state = _build_regeneration_state(
        safe_artifacts=safe_artifacts,
        fallback_toc_bundle=fallback_toc_bundle,
        source_status=availability,
    )
    active_doc_map = safe_doc_map
    active_evidence = safe_evidence
    quote_candidates = artifact_quote_candidates(safe_evidence)
    topics_authorized = any(
        target.target_section == "topics" for target in request.plan.targets
    )
    if state.visual_authority_digest:
        if (
            not state.visual_authority_facts
            or not state.visual_authority_evidence_packs
        ):
            raise AppError(
                code="visual_authority_regeneration_metadata_invalid",
                message=(
                    "Verified-mode regeneration requires the complete visual fact "
                    "snapshot and evidence pack"
                ),
                retryable=False,
            )
        active_doc_map = build_verified_fact_doc_map(safe_doc_map)
        active_evidence = deepcopy(state.visual_authority_evidence_packs)
        canonical_evidence = deepcopy(active_evidence)
        quote_candidates = []
        state.editorial_plan = remap_editorial_plan_to_verified_facts(
            state.editorial_plan,
            state.visual_authority_facts,
        )
        if topics_authorized:
            fallback_toc_bundle = build_toc_artifacts(doc_map=active_doc_map)
            state.toc_entries = normalize_artifact_toc_entries(
                fallback_toc_bundle.get("toc_entries")
            )
            state.toc_topics = normalize_artifact_topics(
                fallback_toc_bundle.get("toc_topics")
            )
            state.topic_briefs = _copy_list(
                fallback_toc_bundle.get("toc_topics_expanded")
            )
    base_vars = artifact_base_variables(active_doc_map, active_evidence)
    base_vars.pop("canonical_evidence_ids_json", None)
    _apply_visual_authority_pool(state)
    # Regeneration must preserve the model-owned plan.  Deterministic section
    # reshuffling would make a semantic editorial decision outside the LLM.
    state.editorial_plan = normalize_artifact_editorial_plan(state.editorial_plan)
    if state.visual_authority_digest:
        base_vars["_visual_authority_digest"] = state.visual_authority_digest
    runtime = _RegenerationRuntime(
        request=request,
        safe_doc_map=active_doc_map,
        safe_evidence=active_evidence,
        base_vars=base_vars,
        quote_candidates=quote_candidates,
        expert_domain=expert_domain,
        artifact_use_vector_store=artifact_use_vector_store,
        openai_client=openai_client,
        prompt_client=prompt_client,
    )

    for target in request.plan.targets:
        if state.soft_copy_repair_texts or state.replaced_soft_copy_families:
            state.working_soft_copy_claim_provenance = (
                _soft_copy_claim_provenance_payload(
                    summary=state.summary,
                    expert_comment=state.expert_comment,
                    linkedin_post=state.linkedin_post,
                    doc_map=runtime.safe_doc_map,
                    evidence_packs=runtime.safe_evidence,
                    bindings=state.soft_copy_claim_bindings,
                    prompt_identities=state.soft_copy_prompt_identities,
                    generation_attempts=state.soft_copy_generation_attempts,
                    existing_provenance=state.existing_soft_copy_claim_provenance,
                    replaced_families=state.replaced_soft_copy_families,
                    replaced_claim_ids=state.replaced_soft_copy_claim_ids,
                    repair_texts=state.soft_copy_repair_texts,
                    repair_lineage=state.soft_copy_repair_lineage,
                    regeneration_attempt=request.attempt_index,
                )
            )
        target_ctx = child_context(
            ctx, task_id=f"{ctx.task_id}:{target.target_section}"
        )
        logger.info(
            log_event(
                target_ctx,
                role="generator",
                event="artifact_regeneration_target_start",
                module=logger.name,
                fields={
                    "target_section": target.target_section,
                    "regenerate_steps": list(target.regenerate_steps),
                    "issue_count": len(target.issues),
                },
            )
        )
        current_artifact_state = _artifact_state_from_state(state)
        prepared = _prepare_grounding(
            request,
            current_artifact_state,
            evidence_packs=runtime.safe_evidence,
        )
        grounding_package = _build_grounding_package(
            target=target,
            prepared=prepared,
            artifacts=current_artifact_state,
            evidence_packs=runtime.safe_evidence,
            doc_map=runtime.safe_doc_map,
        )
        handler = _resolve_regeneration_handler(target.target_section)
        repair_decision_count = len(state.repair_decisions)
        execution = _RegenerationHandlerExecution(
            handler=handler,
            runtime=runtime,
            state=state,
            target=target,
            target_ctx=target_ctx,
            grounding_package=grounding_package,
        )
        specialized_evidence_recovery = (
            target.target_section
            in {
                "expert_comment",
                "linkedin_post",
            }
            or target.repair_action == "REBIND_EVIDENCE"
        )
        grounding_preflight_abstained = bool(
            grounding_package.get("missing_evidence_ids")
            and target.repair_action not in {"REMOVE_CLAIM", "ABSTAIN"}
            and not specialized_evidence_recovery
        )
        if grounding_preflight_abstained:
            _record_claim_execution(
                execution,
                target=target,
                action="ABSTAIN",
                strategy="required_evidence_unavailable",
            )
            logger.info(
                log_event(
                    target_ctx,
                    role="generator",
                    event="artifact_regeneration_grounding_unavailable",
                    module=logger.name,
                    fields={
                        "target_section": target.target_section,
                        "missing_evidence_ids": list(
                            grounding_package.get("missing_evidence_ids") or []
                        ),
                    },
                )
            )
        else:
            handler.handle(execution)
        # The attempt fingerprint must describe the evidence actually used,
        # not the planned evidence, so a failed strategy cannot be repeated
        # under another nominal label.
        target_decisions = list(state.repair_decisions[repair_decision_count:])
        if target_decisions:
            state.selected_evidence_ids.extend(
                evidence_id
                for decision in target_decisions
                for evidence_id in decision.evidence_ids_used
            )
        else:
            state.selected_evidence_ids.extend(
                grounding_package.get("evidence_ids") or []
            )
        logger.info(
            log_event(
                target_ctx,
                role="generator",
                event="artifact_regeneration_target_complete",
                module=logger.name,
                fields={
                    "target_section": target.target_section,
                    "regenerated_sections": list(state.regenerated_sections),
                },
            )
        )

    (
        summary,
        insights_candidates,
        insights_final,
        quotes_final,
        expert_comment,
        linkedin_post,
        family_status,
    ) = apply_artifact_family_policy(
        summary=state.summary,
        insights_candidates=state.insights_candidates,
        insights_final=state.insights_final,
        quotes_final=state.quotes_final,
        expert_comment=state.expert_comment,
        linkedin_post=state.linkedin_post,
    )
    insights_candidates = discard_location_only_insights(insights_candidates)
    insights_final = discard_location_only_insights(insights_final)
    quotes_final = discard_location_only_quotes(quotes_final)
    cache_meta = deepcopy(safe_artifacts.get("_cache"))
    if not isinstance(cache_meta, dict):
        cache_meta = {}
    cached_prompts = cache_meta.get("prompts")
    prompts = dict(cached_prompts) if isinstance(cached_prompts, dict) else {}
    if state.prompt_identities:
        prompts.update(state.prompt_identities)
        cache_meta["prompts"] = prompts
    if state.producing_prompt_identities:
        cache_meta["producing_prompt_identities"] = state.producing_prompt_identities
    if state.regeneration_prompt_requirements:
        cache_meta["regeneration_prompt_requirements"] = (
            state.regeneration_prompt_requirements
        )
    if state.visual_authority_facts:
        existing_visual_cache = cache_meta.get("visual_authority_canary")
        visual_cache = (
            deepcopy(existing_visual_cache)
            if isinstance(existing_visual_cache, dict)
            else {}
        )
        visual_cache.update(
            {
                "enabled": True,
                "digest": state.visual_authority_digest,
                "verified_fact_digest": state.visual_authority_digest,
                "verified_facts": deepcopy(state.visual_authority_facts),
                "verified_evidence_packs": deepcopy(
                    state.visual_authority_evidence_packs
                ),
            }
        )
        cache_meta["visual_authority_canary"] = visual_cache
    updated_artifacts = assemble_artifacts_payload(
        report_id=request.report_id,
        report_name=request.report_name,
        doc_map=runtime.safe_doc_map,
        evidence_packs=runtime.safe_evidence,
        toc_bundle={
            "toc_entries": state.toc_entries,
            "toc_topics": state.toc_topics,
            "toc_topics_expanded": state.topic_briefs,
        },
        editorial_plan=state.editorial_plan,
        summary=summary,
        cover_semantics=state.cover_semantics,
        insights_candidates=insights_candidates,
        insights_final=insights_final,
        quotes_final=quotes_final,
        expert_comment=expert_comment,
        linkedin_post=linkedin_post,
        source_status=availability,
        family_status=family_status,
        category_ids=safe_artifacts.get("categories")
        if isinstance(safe_artifacts.get("categories"), list)
        else [],
        ctx=ctx,
        cache_meta=cache_meta,
        soft_copy_claim_bindings=state.soft_copy_claim_bindings,
        soft_copy_prompt_identities=state.soft_copy_prompt_identities,
        soft_copy_generation_attempts=state.soft_copy_generation_attempts,
        existing_soft_copy_claim_provenance=state.existing_soft_copy_claim_provenance,
        replaced_soft_copy_families=state.replaced_soft_copy_families,
        replaced_soft_copy_claim_ids=state.replaced_soft_copy_claim_ids,
        soft_copy_repair_texts=state.soft_copy_repair_texts,
        soft_copy_repair_lineage=state.soft_copy_repair_lineage,
        verified_facts=state.visual_authority_facts,
        regeneration_attempt=request.attempt_index,
        validate_references=False,
        visual_authority_canary=bool(state.visual_authority_facts),
    )
    assembled_abstained_family_status = {
        family: deepcopy(status)
        for family, status in (
            updated_artifacts.get("family_status", {})
            if isinstance(updated_artifacts.get("family_status"), dict)
            else {}
        ).items()
        if isinstance(status, dict)
        and _s(status.get("status")).strip().casefold() == "abstained"
    }
    _preserve_atomic_target_families(
        updated_artifacts=updated_artifacts,
        state=state,
        plan=request.plan,
        original_artifacts=request.current_artifacts,
        additional_paths=state.deterministic_mutation_paths,
    )
    if state.visual_authority_candidates:
        # Verified authority constrains the roster, but the scope-merged
        # family remains the source for item content.  Copying ``state`` here
        # would reintroduce provider changes to untouched admitted siblings.
        admitted_ids = {
            _s(item.get("id")).strip()
            for item in state.visual_authority_candidates
            if isinstance(item, dict) and _s(item.get("id")).strip()
        }
        for root in ("insights_candidates", "insights_final"):
            items = updated_artifacts.get(root)
            if not isinstance(items, list):
                continue
            updated_artifacts[root] = [
                deepcopy(item)
                for item in items
                if isinstance(item, dict)
                and _s(item.get("id")).strip() in admitted_ids
                and _s(item.get("id")).strip() not in state.removed_insight_ids
            ]
    authorized_source_roots = {
        re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]
        for target in request.plan.targets
        for path in target.allowed_paths
    }
    authorized_source_roots.update(
        re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]
        for path in state.deterministic_mutation_paths
    )
    legacy_target_roots = {
        "summary": {"summary"},
        "insights_bundle": {"insights_candidates", "insights_final"},
        "quotes": {"quotes_final"},
        "expert_comment": {"expert_comment"},
        "linkedin_post": {"linkedin_post"},
        "cover_semantics": {"cover_semantics"},
        "topics": {"toc_entries", "toc_topics", "toc_topics_expanded"},
    }
    for target in request.plan.targets:
        if target.allowed_paths:
            continue
        authorized_source_roots.update(
            legacy_target_roots.get(target.target_section, set())
        )
    atomic_source_patch = {
        root: deepcopy(updated_artifacts[root])
        for root in sorted(authorized_source_roots)
        if root in updated_artifacts
    }
    if state.visual_authority_digest and topics_authorized:
        # A verified TOC is rebuilt only for an explicitly scoped topics repair.
        # Other verified repairs must preserve the promoted baseline roots.
        for root in ("toc_entries", "toc_topics", "toc_topics_expanded"):
            if root in updated_artifacts:
                atomic_source_patch[root] = deepcopy(updated_artifacts[root])
    summary_claim_map_is_patched = False
    summary_claim_map_item_indices: List[int] | None = []
    for target in request.plan.targets:
        if target.target_section != "summary":
            continue
        if not target.allowed_paths:
            summary_claim_map_is_patched = True
            summary_claim_map_item_indices = None
            break
        for path in target.allowed_paths:
            normalized_path = str(path).strip()
            if normalized_path == "summary":
                summary_claim_map_is_patched = True
                summary_claim_map_item_indices = None
                break
            if not normalized_path.startswith("summary.claim_evidence_map"):
                continue
            summary_claim_map_is_patched = True
            item_path_match = re.match(
                r"^(summary\.claim_evidence_map\[[^\]]+\])", normalized_path
            )
            if item_path_match and summary_claim_map_item_indices is not None:
                summary_claim_map_item_indices.append(
                    _summary_claim_map_item_index(
                        original_family=request.current_artifacts.get("summary"),
                        full_path=item_path_match.group(1),
                    )
                )
        if summary_claim_map_item_indices is None:
            break
    if summary_claim_map_item_indices is not None:
        for path in state.deterministic_mutation_paths:
            normalized_path = str(path).strip()
            if not normalized_path.startswith("summary.claim_evidence_map"):
                continue
            summary_claim_map_is_patched = True
            item_path_match = re.match(
                r"^(summary\.claim_evidence_map\[[^\]]+\])", normalized_path
            )
            if item_path_match:
                summary_claim_map_item_indices.append(
                    _summary_claim_map_item_index(
                        original_family=request.current_artifacts.get("summary"),
                        full_path=item_path_match.group(1),
                    )
                )
            else:
                summary_claim_map_item_indices = None
                break
    finalized_derived_paths = finalize_regeneration_candidate_artifacts(
        promoted_baseline=request.current_artifacts,
        candidate_artifacts=updated_artifacts,
        evidence_packs=canonical_evidence,
        atomic_source_patch=atomic_source_patch,
        regeneration_attempt=request.attempt_index,
        verified_mode=bool(state.visual_authority_digest),
        summary_claim_map_is_patched=summary_claim_map_is_patched,
        summary_claim_map_item_indices=summary_claim_map_item_indices,
    )
    if assembled_abstained_family_status:
        final_family_status = updated_artifacts.setdefault("family_status", {})
        if isinstance(final_family_status, dict):
            for family, status in assembled_abstained_family_status.items():
                family_roots = legacy_target_roots.get(family, {family})
                if family_roots.intersection(authorized_source_roots) or any(
                    target.target_section == family for target in request.plan.targets
                ):
                    final_family_status[family] = status
    _assert_summary_family_consistency(updated_artifacts)
    if state.soft_copy_evidence_selections:
        # This is private candidate-audit provenance, never rendered public copy.
        updated_artifacts["_repair_evidence_selection"] = {
            key: state.soft_copy_evidence_selections[key]
            for key in sorted(state.soft_copy_evidence_selections)
        }
    if state.visual_authority_digest:
        original_plan = request.current_artifacts.get("editorial_plan")
        candidate_editorial_plan = updated_artifacts.get("editorial_plan")
        if isinstance(original_plan, dict) and isinstance(
            candidate_editorial_plan, dict
        ):
            with suppress(AppError):
                updated_artifacts["editorial_plan"] = (
                    canonical_verified_editorial_plan_revision(
                        current_artifacts=request.current_artifacts,
                        candidate_artifacts=updated_artifacts,
                        original_plan=original_plan,
                        candidate_editorial_plan=candidate_editorial_plan,
                    )
                )
                # Candidate validation remains the authoritative issue
                # boundary; invalid plans are preserved for rejection.
    candidate_artifacts_path = store_artifacts_payload(
        analysis_store=analysis_store,
        output_dir=request.settings.output_dir,
        report_id=request.report_id,
        report_name=request.report_name,
        payload=updated_artifacts,
        ctx=ctx,
        pack_name=f"artifacts_regen_candidate_{request.attempt_index}",
    )
    response = ArtifactRegenerationResponse(
        updated_artifacts=updated_artifacts,
        regenerated_sections=list(dict.fromkeys(state.regenerated_sections)),
        prompt_namespaces=state.prompt_namespaces,
        artifacts_path="",
        artifacts_snapshot_path=candidate_artifacts_path,
        candidate_artifacts_path=candidate_artifacts_path,
        repair_action=_actual_repair_action(state, request),
        repair_strategy=_actual_repair_strategy(state, request),
        removed_insight_ids=sorted(state.removed_insight_ids),
        selected_evidence_ids=_unique_strings(state.selected_evidence_ids),
        repair_decisions=list(state.repair_decisions),
        payload_overrides=deepcopy(state.payload_overrides),
        deterministic_mutation_paths=sorted(set(state.deterministic_mutation_paths)),
    )
    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_regeneration_complete",
            module=logger.name,
            fields={
                "report_id": request.report_id,
                "attempt_index": request.attempt_index,
                "regenerated_sections": state.regenerated_sections,
                "candidate_artifacts_path": candidate_artifacts_path,
                "finalized_derived_path_count": len(finalized_derived_paths),
            },
        )
    )
    return response


_DETERMINISTIC_REPAIR_ACTIONS = {
    "canonical_identity": "COPY_CANONICAL_SOURCE_VALUE",
    "canonical_quote_restore": "COPY_CANONICAL_SOURCE_VALUE",
    "canonical_metric_copy": "CORRECT_PROTECTED_FACT",
    "canonical_identity_abstained": "ABSTAIN",
    "safe_abstain": "ABSTAIN",
}


def _actual_repair_action(
    state: _RegenerationState, request: ArtifactRegenerationRequest
) -> str:
    if state.repair_decisions:
        return "+".join(
            dict.fromkeys(item.repair_action for item in state.repair_decisions)
        )
    for label in state.deterministic_repairs:
        action = _DETERMINISTIC_REPAIR_ACTIONS.get(label)
        if action:
            return action
    targets = request.plan.targets
    if (
        state.prompt_namespaces
        and targets
        and targets[0].repair_action
        in {
            "COPY_CANONICAL_SOURCE_VALUE",
            "CORRECT_PROTECTED_FACT",
        }
    ):
        return "REGENERATE_ITEM"
    return targets[0].repair_action if targets else "REGENERATE_ITEM"


def _actual_repair_strategy(
    state: _RegenerationState, request: ArtifactRegenerationRequest
) -> str:
    if state.repair_decisions:
        return "+".join(
            dict.fromkeys(item.repair_strategy for item in state.repair_decisions)
        )
    if state.deterministic_repairs:
        return "+".join(dict.fromkeys(state.deterministic_repairs))
    targets = request.plan.targets
    if (
        state.prompt_namespaces
        and targets
        and targets[0].repair_action
        in {
            "COPY_CANONICAL_SOURCE_VALUE",
            "CORRECT_PROTECTED_FACT",
        }
    ):
        return "current_evidence_escalation"
    return targets[0].repair_strategy if targets else "current_evidence"


def _prepare_grounding(
    request: ArtifactRegenerationRequest,
    artifacts: Dict[str, Any],
    *,
    evidence_packs: Dict[str, Any] | None = None,
):
    validation_request = ValidationRequest(
        schema_version="1.0",
        report_id=request.report_id,
        report=_regeneration_report_stub(artifacts),
        artifacts=artifacts,
        evidence_packs=(
            evidence_packs
            if isinstance(evidence_packs, dict)
            else request.evidence_packs
        ),
        vector_store_id=request.vector_store_id,
        publisher_name=request.publisher_name,
        report_name=request.report_name,
        source_url=request.source_url,
        source_title_resolution=request.source_title_resolution,
    )
    return prepare_validation_inputs(
        validation_request,
        request.settings,
        request.ctx,
        md5=request.md5,
    )


def _regeneration_report_stub(artifacts: Dict[str, Any]):
    from src.generators.report_generation_shared import base_payload

    payload = base_payload("", 0, "", "")
    summary_abstained = family_is_abstained(artifacts, "summary")
    insights_abstained = family_is_abstained(artifacts, "insights_bundle")
    quotes_abstained = family_is_abstained(artifacts, "quotes")
    summary = _copy_dict(artifacts.get("summary"))
    if not summary_abstained and _s(summary.get("tldr")).strip():
        payload.tldr = _s(summary.get("tldr"))
    if not summary_abstained and _s(summary.get("executive_summary")).strip():
        payload.commentary = _s(summary.get("executive_summary"))
    payload.insights = []
    if not insights_abstained:
        payload.insights = [
            _s(entry.get("text"))
            for entry in _copy_list(artifacts.get("insights_final"))[
                :REQUIRED_REPORT_PAYLOAD_INSIGHTS
            ]
            if isinstance(entry, dict)
        ]
    while len(payload.insights) < REQUIRED_REPORT_PAYLOAD_INSIGHTS:
        payload.insights.append("")
    quotes = _copy_list(artifacts.get("quotes_final"))
    if not quotes_abstained and quotes and isinstance(quotes[0], dict):
        payload.quote.text = _s(quotes[0].get("text"))
        payload.quote.author = _s(
            quotes[0].get("speaker") or quotes[0].get("author") or "Unknown"
        )
    return payload


def _assert_summary_family_consistency(artifacts: Dict[str, Any]) -> None:
    """Keep summary content, status, and sentence provenance in one state."""

    family_status = artifacts.get("family_status")
    summary_status = (
        family_status.get("summary") if isinstance(family_status, dict) else None
    )
    if not isinstance(summary_status, dict):
        return
    status = _s(summary_status.get("status")).strip().casefold()
    summary = artifacts.get("summary")
    summary = summary if isinstance(summary, dict) else {}
    raw_provenance = artifacts.get("soft_copy_claim_provenance")
    claims = soft_copy_claim_provenance_from_payload(raw_provenance)
    summary_claims = [claim for claim in claims if claim.artifact_family == "summary"]
    public_content_present = bool(
        any(
            _s(summary.get(field_name)).strip()
            for field_name in (
                "tldr",
                "card_tldr_compact",
                "executive_summary",
            )
        )
        or summary.get("claim_evidence_map")
    )
    if status == "abstained":
        if public_content_present or summary_claims:
            raise AppError(
                code="regeneration_deterministic_projection_failed",
                message=(
                    "An abstained summary cannot retain public copy or summary "
                    "claim provenance after atomic regeneration."
                ),
                retryable=False,
                context={
                    "projection": "summary_status_content",
                    "status": "abstained",
                    "public_content_present": public_content_present,
                    "summary_provenance_claim_count": len(summary_claims),
                },
            )
        return
    if status == "generated" and not retained_soft_copy_claims_cover_text(
        text=soft_copy_public_text("summary", summary),
        claims=summary_claims,
    ):
        raise AppError(
            code="soft_copy_claim_provenance_coverage_invalid",
            message=(
                "A generated summary must retain exact provenance for every "
                "material public sentence."
            ),
            retryable=False,
            context={
                "artifact_family": "summary",
                "status": "generated",
            },
        )


def _build_grounding_package(
    *,
    target: RegenerationTarget,
    prepared,
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any],
) -> Dict[str, Any]:
    current_section = _current_section_payload(target.target_section, artifacts)
    quarantined_ids = _unique_strings(
        evidence_id
        for issue in target.issues
        for evidence_id in issue.excluded_evidence_ids
    )
    failed_ids = {
        _normalized_evidence_id(evidence_id)
        for evidence_id in quarantined_ids
        if _normalized_evidence_id(evidence_id)
    }
    issue_pages = _unique_ints(page for issue in target.issues for page in issue.pages)
    search_text = " ".join(
        part
        for part in (
            _section_text(current_section),
            " ".join(issue.message for issue in target.issues),
        )
        if part
    )
    if (
        target.target_section == "insights_bundle"
        and target.repair_action == "REBIND_EVIDENCE"
    ):
        evidence_packs = _page_bound_direct_evidence_packs(
            evidence_packs, include_verified_facts=True
        )
        doc_map = {}
    rebind_to_alternative = target.repair_strategy == "alternative_evidence"
    if rebind_to_alternative and quarantined_ids:
        relevant_evidence = _replacement_evidence_entries(
            evidence_packs=evidence_packs,
            excluded_evidence_ids=failed_ids,
            search_text=search_text,
            pages=issue_pages,
            section=target.target_section,
        )
        missing_evidence_ids: List[str] = []
    else:
        if quarantined_ids:
            relevant_evidence = _replacement_evidence_entries(
                evidence_packs=evidence_packs,
                excluded_evidence_ids=set(quarantined_ids),
                search_text=search_text,
                pages=issue_pages,
                section=target.target_section,
            )
            missing_evidence_ids = []
        else:
            relevant_evidence, missing_evidence_ids = (
                _collect_required_relevant_evidence_entries(
                    target.issues, evidence_packs, doc_map
                )
            )
    if not relevant_evidence and target.target_section in {
        "summary",
        "expert_comment",
        "linkedin_post",
    }:
        relevant_evidence = _replacement_evidence_entries(
            evidence_packs=evidence_packs,
            excluded_evidence_ids=failed_ids
            if rebind_to_alternative
            else set(quarantined_ids),
            search_text=" ".join(
                part
                for part in (
                    search_text,
                    _dump_json(artifacts.get("editorial_plan") or {}),
                    _dump_json(artifacts.get("insights_final") or []),
                )
                if part
            ),
            pages=issue_pages,
            section=target.target_section,
        )
    evidence_ids = _unique_strings(
        evidence_id
        for entry in relevant_evidence
        for evidence_id in _entry_evidence_ids(entry)
    )
    required_evidence_ids = _unique_strings(
        evidence_id for issue in target.issues for evidence_id in issue.evidence_ids
    )
    evidence_windows = (
        []
        if quarantined_ids or prepared is None
        else retrieve_evidence_windows(search_text, prepared.evidence_windows)
    )
    return {
        "current_section": current_section,
        "relevant_evidence": relevant_evidence,
        "evidence_windows": [
            {"idx": window.idx, "text": window.text} for window in evidence_windows[:4]
        ],
        "evidence_ids": evidence_ids,
        "required_evidence_ids": required_evidence_ids,
        "missing_evidence_ids": missing_evidence_ids,
        "quarantined_evidence_ids": quarantined_ids,
        "pages": issue_pages,
    }


def retained_grounding_evidence_ids_for_target(
    *,
    target: RegenerationTarget,
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any],
) -> List[str]:
    """Return evidence IDs selected by the canonical package for quarantined targets.

    The orchestrator uses this deterministic preflight to avoid model calls for
    repair strategies that have no retained evidence to work with. The actual
    regeneration still builds its package through the same canonical builder.
    """

    if not target.quarantined_evidence_ids:
        return []
    if target.target_section in {"expert_comment", "linkedin_post"} and any(
        re.fullmatch(r".+\[claim_index=\d+\]", path) for path in target.allowed_paths
    ):
        return _unique_strings(
            evidence_id
            for values in retained_soft_copy_claim_grounding_for_target(
                target=target,
                artifacts=artifacts,
                evidence_packs=evidence_packs,
                doc_map=doc_map,
            ).values()
            for evidence_id in values.get("evidence_ids", [])
        )
    package = _build_grounding_package(
        target=target,
        prepared=None,
        artifacts=artifacts,
        evidence_packs=evidence_packs,
        doc_map=doc_map,
    )
    if package.get("missing_evidence_ids"):
        return []
    if target.target_section == "summary":
        claims = _copy_dict(artifacts.get("summary")).get("claim_evidence_map")
        claim_targets = _summary_claim_map_targets_for_claims(
            claims, _summary_repair_issues(target)
        )
        if claim_targets is not None:
            return _unique_strings(
                evidence_id
                for _index, claim, issues in claim_targets
                for evidence_id in _summary_claim_map_grounding_package(
                    claim=claim,
                    issues=issues,
                    grounding_package=package,
                ).get("evidence_ids", [])
            )
    return _unique_strings(package.get("evidence_ids") or [])


def retained_soft_copy_claim_grounding_for_target(
    *,
    target: RegenerationTarget,
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any],
) -> Dict[str, Dict[str, List[str]]]:
    """Return claim-scoped retained support and exact sentence paths.

    Soft-copy regeneration resolves each failed sentence independently.  The
    orchestrator uses this same canonical builder to partition mixed targets:
    claims with no retained support may take the already-authorized removal
    strategy, while supported sibling claims keep their normal repair path.
    """

    if target.target_section not in {"expert_comment", "linkedin_post"}:
        return {}
    try:
        claims = soft_copy_claim_provenance_from_payload(
            artifacts.get("soft_copy_claim_provenance")
        )
    except AppError:
        return {}
    claims_by_id: Dict[str, List[SoftCopyClaimProvenance]] = {}
    for claim in claims:
        if claim.artifact_family == target.target_section:
            claims_by_id.setdefault(claim.claim_id, []).append(claim)
    current_text = _s(artifacts.get(target.target_section))
    claim_data: Dict[str, Dict[str, List[str]]] = {}
    sentence_data: Dict[str, List[tuple[int, str]]] = {}
    try:
        spans = _soft_copy_sentence_spans(
            current_text,
            retained_claims=[
                c for c in claims if c.artifact_family == target.target_section
            ],
        )
    except AppError:
        return {}
    for index, (_start, _end, sentence) in enumerate(spans):
        sentence_data.setdefault(
            soft_copy_sentence_hash(sentence),
            [],
        ).append((index, sentence))
    for issue in target.issues:
        claim_id = _s(issue.entity_id).strip()
        matching_claims = claims_by_id.get(claim_id, [])
        if len(matching_claims) != 1 or claim_id in claim_data:
            continue
        claim = matching_claims[0]
        sentence_matches = sentence_data.get(claim.text_hash, [])
        sentence_info = sentence_matches[0] if len(sentence_matches) == 1 else None
        claim_text = sentence_info[1] if sentence_info is not None else ""
        package = _build_soft_copy_claim_evidence_package(
            claim=claim,
            issue=issue,
            artifacts=artifacts,
            evidence_packs=evidence_packs,
            quarantined_evidence_ids=tuple(target.quarantined_evidence_ids),
            doc_map=doc_map,
            claim_text=claim_text,
        )
        paths = (
            [f"{target.target_section}[claim_index={sentence_info[0]}]"]
            if sentence_info is not None
            else []
        )
        claim_data[claim_id] = {
            "evidence_ids": _unique_strings(package.get("evidence_ids") or []),
            "allowed_paths": paths,
        }
    return claim_data


MAX_SOFT_COPY_CLAIM_EVIDENCE_ENTRIES = 4

_EDITORIAL_ONLY_REPAIR_RULES = frozenset(
    {"public_editorial_quality.semantic_generic_copy"}
)
_EDITORIAL_ONLY_CLASSIFICATIONS = frozenset(
    {"analyst_interpretation", "prescriptive_recommendation"}
)


def _editorial_only_repair_authorized(
    *, claim: SoftCopyClaimProvenance, issue: RegenerationIssue, claim_text: str
) -> bool:
    """Allow an unbound repair only for one independently approved copy issue."""

    return bool(
        claim.classification in {"interpretive", "recommendation"}
        and normalize_claim_classification(issue.classification)
        in _EDITORIAL_ONLY_CLASSIFICATIONS
        and str(issue.rule_id or "").strip().casefold() in _EDITORIAL_ONLY_REPAIR_RULES
        and str(issue.violation_type or "").strip().casefold()
        not in {
            "missing_evidence",
            "insufficient_evidence",
            "evidence_unavailable",
            "unsupported_factual_claim",
            "unsupported_number",
            "unsupported_causal_outcome",
            "provenance",
            "lineage",
        }
        and str(issue.entity_id or "").strip() == claim.claim_id
        and not claim.evidence_ids
        and not issue.evidence_ids
        and bool(claim_text.strip())
        and soft_copy_sentence_hash(claim_text) == claim.text_hash
    )


def _build_soft_copy_claim_evidence_package(
    *,
    claim: SoftCopyClaimProvenance,
    issue: RegenerationIssue,
    artifacts: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    quarantined_evidence_ids: tuple[str, ...],
    doc_map: Dict[str, Any] | None = None,
    claim_text: str = "",
) -> Dict[str, Any]:
    """Build one bounded, deterministic retained-evidence package for a claim."""

    quarantined = {
        _normalized_evidence_id(evidence_id)
        for evidence_id in quarantined_evidence_ids
        if _normalized_evidence_id(evidence_id)
    }
    evidence_by_id = _retained_evidence_entries_by_id(evidence_packs, doc_map)
    direct_ids = _unique_strings([*claim.evidence_ids, *issue.evidence_ids])
    parent_ids = _soft_copy_parent_evidence_ids(
        claim=claim, artifacts=artifacts, claim_text=claim_text
    )

    editorial_only_repair = _editorial_only_repair_authorized(
        claim=claim, issue=issue, claim_text=claim_text
    )

    if editorial_only_repair:
        provenance: dict[str, Any] = {
            "schema_version": "1.0",
            "claim_id": claim.claim_id,
            "strategy": "editorial_only",
            "direct_evidence_ids": [],
            "parent_evidence_ids": [],
            "quarantined_evidence_ids": sorted(quarantined),
            "selected_evidence_ids": [],
            "selected_evidence_entries": [],
        }
        provenance["package_sha256"] = _canonical_evidence_hash(provenance)
        return {
            "relevant_evidence": [],
            "evidence_ids": [],
            "evidence_selection": provenance,
            "editorial_only_repair": True,
        }

    def resolved(ids: List[str]) -> List[Dict[str, Any]]:
        selected: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for evidence_id in ids:
            normalized_id = _normalized_evidence_id(evidence_id)
            entry = evidence_by_id.get(normalized_id)
            if not normalized_id or normalized_id in quarantined or entry is None:
                continue
            if normalized_id not in seen:
                seen.add(normalized_id)
                selected.append(entry)
            if len(selected) == MAX_SOFT_COPY_CLAIM_EVIDENCE_ENTRIES:
                break
        return selected

    selected = resolved(direct_ids)
    strategy = "claim_evidence_ids" if selected else ""
    if not selected:
        selected = resolved(parent_ids)
        strategy = "parent_insight_or_theme" if selected else ""
    if not selected:
        selected = _typed_compatible_evidence_entries(
            evidence_by_id=evidence_by_id,
            quarantined_ids=quarantined,
            search_text=" ".join((claim_text, issue.message)),
            require_relevance=True,
        )
        strategy = "typed_compatibility_fallback" if selected else "abstain"

    evidence_ids = [_entry_evidence_id(entry) for entry in selected]
    provenance = {
        "schema_version": "1.0",
        "claim_id": claim.claim_id,
        "strategy": strategy,
        "direct_evidence_ids": direct_ids,
        "parent_evidence_ids": parent_ids,
        "quarantined_evidence_ids": sorted(quarantined),
        "selected_evidence_ids": evidence_ids,
        "selected_evidence_entries": _canonical_evidence_entries(selected),
    }
    provenance["package_sha256"] = _canonical_evidence_hash(provenance)
    return {
        "relevant_evidence": selected,
        "evidence_ids": evidence_ids,
        "evidence_selection": provenance,
        "editorial_only_repair": False,
    }


def _claim_scoped_grounding_package(
    execution: _RegenerationHandlerExecution,
    repair: _SoftCopyClaimRepair,
) -> Dict[str, Any]:
    """Replace target-wide evidence with the failed claim's retained support."""

    package = dict(execution.grounding_package)
    is_evidence_rebind = execution.target.repair_action == "REBIND_EVIDENCE"
    evidence_packs = execution.runtime.safe_evidence
    doc_map = execution.runtime.safe_doc_map
    if is_evidence_rebind:
        # A section summary is generated metadata, not direct source evidence
        # for rebinding a factual public claim. Keep this path on the retained
        # source findings and quotes that can be bound to source spans.
        direct_packs = {
            name: evidence_packs[name]
            for name in ("findings", "quote_candidates")
            if isinstance(evidence_packs.get(name), dict)
        }
        direct_spans = artifact_evidence_span_index(
            doc_map={}, evidence_packs=direct_packs
        )
        page_bound_ids = {
            evidence_id
            for evidence_id, spans in direct_spans.items()
            if any(
                span.get("source_pack")
                in {
                    "findings",
                    "quote_candidates",
                    "verified_facts",
                }
                and isinstance(span.get("page"), int)
                and span["page"] > 0
                and _s(span.get("text")).strip()
                for span in spans
            )
        }
        evidence_packs = {}
        for name, root_key in (
            ("findings", "findings"),
            ("quote_candidates", "quote_candidates"),
        ):
            payload = direct_packs.get(name)
            entries = payload.get(root_key) if isinstance(payload, dict) else None
            if isinstance(payload, dict) and isinstance(entries, list):
                evidence_packs[name] = {
                    **payload,
                    root_key: [
                        entry
                        for entry in entries
                        if isinstance(entry, dict)
                        and _normalized_evidence_id(_entry_evidence_id(entry))
                        in page_bound_ids
                    ],
                }
        doc_map = {}
    selected = _build_soft_copy_claim_evidence_package(
        claim=repair.claim,
        issue=repair.issue,
        artifacts=_artifact_state_from_state(execution.state),
        evidence_packs=evidence_packs,
        quarantined_evidence_ids=tuple(
            dict.fromkeys(
                evidence_id
                for issue in repair.issues or (repair.issue,)
                for evidence_id in issue.excluded_evidence_ids
            )
        ),
        doc_map=doc_map,
        claim_text=repair.text,
    )
    selection = selected["evidence_selection"]
    package.update(selected)
    package["quarantined_evidence_ids"] = list(selection["quarantined_evidence_ids"])
    package["evidence_windows"] = []
    execution.state.soft_copy_evidence_selections[
        f"{repair.artifact_family}:{repair.claim.claim_id}"
    ] = selection
    return package


def _normalized_evidence_id(value: object) -> str:
    return _s(value).strip().casefold()


_VOLATILE_EVIDENCE_FIELDS = frozenset(
    {
        "_cache",
        "cache_key",
        "created_at",
        "created_at_utc",
        "generated_at",
        "generated_at_utc",
        "path",
        "retrieved_at",
        "retrieved_at_utc",
        "run_id",
        "span_id",
        "task_id",
        "trace_id",
        "updated_at",
        "updated_at_utc",
    }
)


def _canonical_evidence_entries(entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return the selected package content in stable, non-volatile form."""

    return [_canonical_evidence_value(entry) for entry in entries]


def _canonical_evidence_value(value: Any, *, field_name: str = "") -> Any:
    if isinstance(value, dict):
        return {
            key: _canonical_evidence_value(item, field_name=key)
            for key, item in sorted(value.items())
            if key not in _VOLATILE_EVIDENCE_FIELDS
        }
    if isinstance(value, list):
        items = [_canonical_evidence_value(item) for item in value]
        if field_name in {"evidence_ids", "pages"}:
            return sorted(items, key=_canonical_json)
        return items
    return value


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _canonical_evidence_hash(payload: Dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def _retained_evidence_entries_by_id(
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any] | None,
) -> Dict[str, Dict[str, Any]]:
    """Canonicalize retained entries independently of input mapping order."""

    candidates: List[Dict[str, Any]] = []
    for pack_name in sorted(evidence_packs):
        candidates.extend(_all_pack_entries(pack_name, evidence_packs[pack_name]))
    candidates.extend(_doc_map_section_evidence_entries(doc_map or {}))
    ordered = sorted(
        candidates,
        key=lambda entry: (
            _normalized_evidence_id(_entry_evidence_id(entry)),
            _s(entry.get("pack_name")),
            _dump_json(entry),
        ),
    )
    result: Dict[str, Dict[str, Any]] = {}
    for entry in ordered:
        evidence_id = _normalized_evidence_id(_entry_evidence_id(entry))
        if evidence_id and evidence_id not in result:
            result[evidence_id] = entry
    return result


def _doc_map_section_evidence_entries(
    doc_map: Dict[str, Any], target_ids: set[str] | None = None
) -> List[Dict[str, Any]]:
    """Return canonical retained DocMap entries in their existing package shape."""

    entries: List[Dict[str, Any]] = []
    normalized_target_ids = (
        {_normalized_evidence_id(value) for value in target_ids if _s(value).strip()}
        if target_ids is not None
        else None
    )
    for section in doc_map.get("sections") or []:
        if not isinstance(section, dict):
            continue
        section_id = _s(section.get("id")).strip()
        if not section_id or (
            normalized_target_ids is not None
            and _normalized_evidence_id(section_id) not in normalized_target_ids
        ):
            continue
        entries.append(
            {
                "pack_name": "doc_map",
                "id": section_id,
                "title": _s(section.get("title")),
                "summary": _s(section.get("summary")),
                "pages": list(section.get("pages") or []),
            }
        )
    return entries


def _soft_copy_parent_evidence_ids(
    *, claim: SoftCopyClaimProvenance, artifacts: Dict[str, Any], claim_text: str
) -> List[str]:
    """Resolve declared parent insight/theme links before lexical fallback."""

    parent_insight_ids: set[str] = set()
    parent_theme_ids: set[str] = set()
    for span in claim.source_spans:
        for key in ("insight_id", "parent_insight_id"):
            value = _s(span.get(key)).strip()
            if value:
                parent_insight_ids.add(value)
        for key in ("theme_id", "parent_theme_id", "theme"):
            value = _s(span.get(key)).strip()
            if value:
                parent_theme_ids.add(value)

    insight_entries = [
        entry
        for entry in artifacts.get("insights_final") or []
        if isinstance(entry, dict)
    ]
    theme_entries = [
        entry
        for entry in _copy_dict(artifacts.get("editorial_plan")).get("themes") or []
        if isinstance(entry, dict)
    ]
    evidence_ids: List[str] = []
    for insight in sorted(
        insight_entries, key=lambda entry: _s(entry.get("id")).strip()
    ):
        if _s(insight.get("id")).strip() not in parent_insight_ids:
            continue
        evidence_ids.extend(_entry_declared_evidence_ids(insight))
    for theme in sorted(
        theme_entries,
        key=lambda entry: _s(
            entry.get("id") or entry.get("theme_id") or entry.get("theme")
        ).strip(),
    ):
        theme_id = _s(
            theme.get("id") or theme.get("theme_id") or theme.get("theme")
        ).strip()
        if theme_id not in parent_theme_ids:
            continue
        evidence_ids.extend(_entry_declared_evidence_ids(theme))
    return _unique_strings(evidence_ids)


def _entry_declared_evidence_ids(entry: Dict[str, Any]) -> List[str]:
    values = [entry.get("evidence_id")]
    values.extend(entry.get("evidence_ids") or [])
    return _unique_strings(value for value in values if _s(value).strip())


def _typed_compatible_evidence_entries(
    *,
    evidence_by_id: Dict[str, Dict[str, Any]],
    quarantined_ids: set[str],
    search_text: str,
    metric: Dict[str, Any] | None = None,
    pages: List[int] | None = None,
    section: str = "",
    exclude_ids: set[str] | None = None,
    require_relevance: bool = False,
) -> List[Dict[str, Any]]:
    """Return bounded, identity-valid repair alternatives for the repair LLM.

    This is deliberately a candidate-discovery boundary.  Text overlap and
    string-parsed protected dimensions cannot decide whether an alternative
    supports a rewritten proposition; the existing repair call and its
    independent grounding validation own that judgment.
    """

    def unwrap(entry: Dict[str, Any]) -> Dict[str, Any]:
        payload = entry.get("entry") if isinstance(entry, dict) else None
        return payload if isinstance(payload, dict) else entry

    del search_text, metric, pages, section, require_relevance
    blocked = {
        _normalized_evidence_id(evidence_id)
        for evidence_id in (*quarantined_ids, *(exclude_ids or set()))
    }
    eligible = [
        (evidence_id, unwrap(entry))
        for evidence_id, entry in evidence_by_id.items()
        if evidence_id not in blocked
    ]
    eligible.sort(key=lambda item: (item[0], _canonical_json(item[1])))
    return [
        entry for _evidence_id, entry in eligible[:MAX_SOFT_COPY_CLAIM_EVIDENCE_ENTRIES]
    ]


def _lexically_relevant_evidence_entries(
    *,
    evidence_by_id: Dict[str, Dict[str, Any]],
    quarantined_ids: set[str],
    search_text: str,
) -> List[Dict[str, Any]]:
    """Compatibility-ranked fallback for claim-scoped soft-copy repairs."""

    return _typed_compatible_evidence_entries(
        evidence_by_id=evidence_by_id,
        quarantined_ids=quarantined_ids,
        search_text=search_text,
        require_relevance=True,
    )


def _replacement_evidence_entries(
    *,
    evidence_packs: Dict[str, Any],
    excluded_evidence_ids: set[str],
    search_text: str,
    pages: List[int] | None = None,
    section: str = "",
) -> List[Dict[str, Any]]:
    """Select bounded, source-retained alternatives after a fidelity failure."""

    evidence_by_id: Dict[str, Dict[str, Any]] = {}
    for pack_name, pack in evidence_packs.items():
        for wrapped in _all_pack_entries(pack_name, pack):
            entry = wrapped.get("entry")
            if not isinstance(entry, dict):
                continue
            evidence_id = _normalized_evidence_id(_entry_evidence_id(wrapped))
            if not evidence_id or evidence_id in excluded_evidence_ids:
                continue
            evidence_by_id.setdefault(evidence_id, entry)
    return _typed_compatible_evidence_entries(
        evidence_by_id=evidence_by_id,
        quarantined_ids=excluded_evidence_ids,
        search_text=search_text,
        pages=pages,
        section=section,
    )


def _all_pack_entries(pack_name: str, value: Any) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    if isinstance(value, list):
        for item in value:
            entries.extend(_all_pack_entries(pack_name, item))
        return entries
    if not isinstance(value, dict):
        return entries
    if _s(value.get("id") or value.get("evidence_id") or value.get("fact_id")).strip():
        entries.append({"pack_name": pack_name, "entry": value})
    for nested in value.values():
        if isinstance(nested, (dict, list)):
            entries.extend(_all_pack_entries(pack_name, nested))
    return entries


def _entry_evidence_id(entry: Dict[str, Any]) -> str:
    payload = entry.get("entry") if isinstance(entry, dict) else None
    payload = payload if isinstance(payload, dict) else entry
    payload = payload if isinstance(payload, dict) else {}
    return _s(
        payload.get("id")
        or payload.get("evidence_id")
        or (
            f"verified-fact:{_s(payload.get('fact_id')).strip()}"
            if _s(entry.get("pack_name")).strip() == "verified_facts"
            and _s(payload.get("fact_id")).strip()
            else ""
        )
    ).strip()


def _entry_evidence_ids(entry: Dict[str, Any]) -> List[str]:
    payload = entry.get("entry") if isinstance(entry, dict) else None
    payload = payload if isinstance(payload, dict) else entry
    if not isinstance(payload, dict):
        return []
    values: List[Any] = [
        payload.get("id"),
        payload.get("evidence_id"),
    ]
    values.extend(payload.get("evidence_ids") or [])
    if (
        _s(entry.get("pack_name")).strip() == "verified_facts"
        and _s(payload.get("fact_id")).strip()
    ):
        values.append(f"verified-fact:{_s(payload.get('fact_id')).strip()}")
    return _unique_strings(values)


def _merge_evidence_entry(
    existing: Dict[str, Any], incoming: Dict[str, Any]
) -> Dict[str, Any]:
    merged = deepcopy(existing)
    existing_payload = merged.get("entry")
    incoming_payload = incoming.get("entry")
    if not isinstance(existing_payload, dict) or not isinstance(incoming_payload, dict):
        return merged
    existing_ids = {
        _normalized_evidence_id(value) for value in _entry_evidence_ids(merged)
    }
    additional_ids = [
        value
        for value in _entry_evidence_ids(incoming)
        if _normalized_evidence_id(value) not in existing_ids
    ]
    if additional_ids:
        evidence_ids = existing_payload.get("evidence_ids")
        if not isinstance(evidence_ids, list):
            evidence_ids = []
            existing_payload["evidence_ids"] = evidence_ids
        evidence_ids.extend(
            value for value in additional_ids if value not in evidence_ids
        )
    for merge_field in ("pages", "evidence_spans", "source_spans"):
        incoming_values = incoming_payload.get(merge_field)
        if not isinstance(incoming_values, list):
            continue
        current_values = existing_payload.get(merge_field)
        if not isinstance(current_values, list):
            existing_payload[merge_field] = deepcopy(incoming_values)
            continue
        for value in incoming_values:
            if value not in current_values:
                current_values.append(deepcopy(value))
    return merged


def _collect_required_relevant_evidence_entries(
    issues: List[RegenerationIssue],
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any],
) -> tuple[List[Dict[str, Any]], List[str]]:
    required = _unique_strings(
        evidence_id
        for issue in issues
        for evidence_id in issue.evidence_ids
        if _s(evidence_id).strip()
    )
    if not required:
        return [], []
    required_keys = {_normalized_evidence_id(value) for value in required}
    selected_entries: List[Dict[str, Any]] = []
    selected_indexes: Dict[str, int] = {}
    source_entries: List[Dict[str, Any]] = []
    pack_names = [
        name
        for name in ("findings", "verified_facts", "quote_candidates")
        if name in evidence_packs
    ]
    pack_names.extend(name for name in evidence_packs if name not in pack_names)
    for pack_name in pack_names:
        source_entries.extend(_all_pack_entries(pack_name, evidence_packs[pack_name]))
    if isinstance(doc_map, dict):
        source_entries.extend(_doc_map_section_evidence_entries(doc_map, required_keys))
    for entry in source_entries:
        entry_ids = _entry_evidence_ids(entry)
        matching_ids = [
            evidence_id
            for evidence_id in entry_ids
            if _normalized_evidence_id(evidence_id) in required_keys
        ]
        if not matching_ids:
            continue
        matching_keys = {
            _normalized_evidence_id(evidence_id) for evidence_id in matching_ids
        }
        existing_indexes = {
            selected_indexes[key] for key in matching_keys if key in selected_indexes
        }
        if existing_indexes:
            representative_index = min(existing_indexes)
            selected_entries[representative_index] = _merge_evidence_entry(
                selected_entries[representative_index], entry
            )
        else:
            representative_index = len(selected_entries)
            selected_entries.append(deepcopy(entry))
        for key in matching_keys:
            selected_indexes[key] = representative_index
    ordered_entries: List[Dict[str, Any]] = []
    emitted_entry_indexes: set[int] = set()
    for evidence_id in required:
        key = _normalized_evidence_id(evidence_id)
        selected_index = selected_indexes.get(key)
        if selected_index is None:
            continue
        if selected_index in emitted_entry_indexes:
            continue
        emitted_entry_indexes.add(selected_index)
        ordered_entries.append(selected_entries[selected_index])
    # A composite source entry can satisfy several required IDs.  The first
    # representative is emitted once, while its complete ID list remains in
    # the package's required/evidence ID projections.
    selected_keys = {
        _normalized_evidence_id(evidence_id)
        for entry in ordered_entries
        for evidence_id in _entry_evidence_ids(entry)
    }
    missing = [
        evidence_id
        for evidence_id in required
        if _normalized_evidence_id(evidence_id) not in selected_keys
    ]
    return ordered_entries, missing


def _collect_relevant_evidence_entries(
    issues: List[RegenerationIssue],
    evidence_packs: Dict[str, Any],
    doc_map: Dict[str, Any],
) -> List[Dict[str, Any]]:
    entries, _missing = _collect_required_relevant_evidence_entries(
        issues, evidence_packs, doc_map
    )
    return entries


def _collect_pack_entries(
    pack_name: str,
    pack: Any,
    target_ids: set[str],
) -> List[Dict[str, Any]]:
    if not target_ids:
        return []
    normalized_target_ids = {
        _normalized_evidence_id(value) for value in target_ids if _s(value).strip()
    }
    return [
        entry
        for entry in _all_pack_entries(pack_name, pack)
        if any(
            _normalized_evidence_id(evidence_id) in normalized_target_ids
            for evidence_id in _entry_evidence_ids(entry)
        )
    ]


def _artifact_state(
    *,
    toc_entries: List[Dict[str, Any]],
    toc_topics: List[str],
    toc_topics_expanded: List[Dict[str, Any]],
    summary: Dict[str, Any],
    insights_candidates: List[Dict[str, Any]],
    insights_final: List[Dict[str, Any]],
    quotes_final: List[Dict[str, Any]],
    cover_semantics: Dict[str, Any],
    expert_comment: str,
    linkedin_post: str,
    source_status: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "schema_version": "1.0",
        "toc_entries": deepcopy(toc_entries),
        "toc_topics": deepcopy(toc_topics),
        "toc_topics_expanded": deepcopy(toc_topics_expanded),
        "summary": deepcopy(summary),
        "insights_candidates": deepcopy(insights_candidates),
        "insights_final": deepcopy(insights_final),
        "quotes_final": deepcopy(quotes_final),
        "cover_semantics": deepcopy(cover_semantics),
        "expert_comment": expert_comment,
        "linkedin_post": linkedin_post,
        "source_status": deepcopy(source_status),
    }


def _artifact_state_from_state(state: _RegenerationState) -> Dict[str, Any]:
    return _artifact_state(
        toc_entries=state.toc_entries,
        toc_topics=state.toc_topics,
        toc_topics_expanded=state.topic_briefs,
        summary=state.summary,
        insights_candidates=state.insights_candidates,
        insights_final=state.insights_final,
        quotes_final=state.quotes_final,
        cover_semantics=state.cover_semantics,
        expert_comment=state.expert_comment,
        linkedin_post=state.linkedin_post,
        source_status=state.source_status,
    )


def _current_section_payload(target_section: str, artifacts: Dict[str, Any]) -> Any:
    return _resolve_regeneration_handler(target_section).current_section_payload(
        artifacts
    )


def _issues_json(issues: Sequence[RegenerationIssue]) -> str:
    return _dump_json([asdict(issue) for issue in issues])


def _fix_checklist_json(target: RegenerationTarget) -> str:
    checklist = [
        "Address every listed validator failure directly.",
        "Remove unsupported claims instead of softening them.",
        "Use only grounded evidence from the supplied package.",
        "Preserve the required JSON schema exactly.",
    ]
    checklist.extend(
        _resolve_regeneration_handler(target.target_section).extra_fix_checklist
    )
    return _dump_json(checklist)


def _section_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    return _dump_json(value)


def _copy_dict(value: Any) -> Dict[str, Any]:
    return deepcopy(value) if isinstance(value, dict) else {}


def _copy_list(value: Any) -> List[Any]:
    return deepcopy(value) if isinstance(value, list) else []


def _unique_strings(values) -> List[str]:
    unique: List[str] = []
    seen: set[str] = set()
    for value in values:
        token = _s(value).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        unique.append(token)
    return unique


def _unique_ints(values) -> List[int]:
    unique: List[int] = []
    seen: set[int] = set()
    for value in values:
        if not isinstance(value, int) or value in seen:
            continue
        seen.add(value)
        unique.append(value)
    return unique


def _preserve_atomic_target_families(
    *,
    updated_artifacts: Dict[str, Any],
    state: _RegenerationState,
    plan,
    original_artifacts: Dict[str, Any],
    additional_paths: Sequence[str] = (),
) -> None:
    """Apply targeted changes onto the exact current artifact family."""

    family_state = {
        "summary": state.summary,
        "insights_candidates": state.insights_candidates,
        "insights_final": state.insights_final,
        "quotes_final": state.quotes_final,
        "expert_comment": state.expert_comment,
        "linkedin_post": state.linkedin_post,
    }
    allowed_roots = {
        re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]
        for target in plan.targets
        for path in target.allowed_paths
    }
    summary_claim_removal_paths = {
        str(path)
        for target in plan.targets
        if target.target_section == "summary" and target.repair_action == "REMOVE_CLAIM"
        for path in target.allowed_paths
        if re.fullmatch(
            r"summary\.claim_evidence_map\[(?:item=[^\]]+|\d+)\](?:\.claim)?",
            str(path or ""),
        )
    }
    summary_claim_removal_paths.update(
        str(path)
        for path in additional_paths
        if re.fullmatch(
            r"summary\.claim_evidence_map\[(?:item=[^\]]+|\d+)\]",
            str(path or ""),
        )
    )
    paths_by_root: Dict[str, List[str]] = {}
    planner_fields = {
        re.sub(r"\[[^\]]*\]", "", str(path or ""))
        for target in plan.targets
        for path in target.allowed_paths
    }
    state_only_paths = {
        str(path or "")
        for path in additional_paths
        if re.sub(r"\[[^\]]*\]", "", str(path or "")) not in planner_fields
    }
    for target in plan.targets:
        for allowed_path in target.allowed_paths:
            root = re.split(r"[.\[]", str(allowed_path or ""), maxsplit=1)[0]
            paths_by_root.setdefault(root, []).append(str(allowed_path or ""))
        if not target.allowed_paths:
            legacy_roots = {
                "summary": ("summary",),
                "insights_bundle": ("insights_candidates", "insights_final"),
                "quotes": ("quotes_final",),
                "expert_comment": ("expert_comment",),
                "linkedin_post": ("linkedin_post",),
            }.get(target.target_section, ())
            for root in legacy_roots:
                paths_by_root[root] = [root]
                allowed_roots.add(root)
    for path in additional_paths:
        root = re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]
        if root in family_state and root in original_artifacts:
            paths_by_root.setdefault(root, []).append(str(path))
            allowed_roots.add(root)
    for root, paths in paths_by_root.items():
        if root not in family_state or root not in original_artifacts:
            continue
        if root in paths:
            updated_artifacts[root] = deepcopy(
                updated_artifacts.get(root, family_state[root])
            )
            continue
        merged_family = deepcopy(original_artifacts[root])
        if root == "summary":
            claim_map_removals = [
                path.removesuffix(".claim")
                for path in paths
                if path in summary_claim_removal_paths
            ]
            claim_map_removals.sort(
                key=lambda path: _summary_claim_map_item_index(
                    original_family=original_artifacts[root], full_path=path
                ),
                reverse=True,
            )
            for removal_path in claim_map_removals:
                merged_family = _remove_summary_claim_map_item(
                    summary=merged_family, full_path=removal_path
                )

        def claim_path_order(path: str) -> tuple[int, int, str]:
            match = re.search(r"\[claim_index=(\d+)\]$", path)
            if match is None:
                return (1, 0, path)
            return (0, -int(match.group(1)), path)

        # A deletion or replacement can change the sentence indexes in the
        # merged copy. Apply sentence-scoped mutations from right to left so
        # each remaining planner path still refers to its original sentence.
        for allowed_path in sorted(paths, key=claim_path_order):
            if allowed_path in summary_claim_removal_paths:
                continue
            source_for_copy = (
                family_state[root]
                if allowed_path in state_only_paths
                else updated_artifacts.get(root, family_state[root])
            )
            original_claims = None
            target_claims = None
            if (
                root in {"summary", "expert_comment", "linkedin_post"}
                and "[claim_index=" in allowed_path
            ):
                original_claims = [
                    c
                    for c in soft_copy_claim_provenance_from_payload(
                        original_artifacts.get("soft_copy_claim_provenance")
                    )
                    if c.artifact_family == root
                ]
                target_claims = [
                    c
                    for c in soft_copy_claim_provenance_from_payload(
                        updated_artifacts.get("soft_copy_claim_provenance")
                    )
                    if c.artifact_family == root
                ]
                original_claims += target_claims
            merged_family = _copy_allowed_mutation_path(
                original_family=merged_family,
                target_family=source_for_copy,
                full_path=allowed_path,
                root=root,
                original_claims=original_claims,
                target_claims=target_claims,
            )
        updated_artifacts[root] = merged_family
    for root, value in family_state.items():
        if root not in allowed_roots:
            updated_artifacts[root] = deepcopy(original_artifacts.get(root, value))


def _summary_claim_map_item_index(*, original_family: Any, full_path: str) -> int:
    match = re.fullmatch(
        r"summary\.claim_evidence_map\[(?:(item=)([^\]]+)|(\d+))\](?:\.claim)?",
        full_path,
    )
    claims = (
        original_family.get("claim_evidence_map")
        if isinstance(original_family, dict)
        else None
    )
    index = None
    if match is not None and isinstance(claims, list):
        if match.group(1):
            identity = match.group(2)
            matches = [
                position
                for position, claim in enumerate(claims)
                if isinstance(claim, dict)
                and identity
                in {
                    _s(claim.get("id")).strip(),
                    _s(claim.get("claim_id")).strip(),
                }
            ]
            index = matches[0] if len(matches) == 1 else None
        else:
            requested_index = int(match.group(3))
            index = requested_index if requested_index < len(claims) else None
    if index is None:
        raise AppError(
            code="regeneration_target_item_unresolved",
            message="A planned summary safe-removal item no longer resolves.",
            retryable=False,
            context={"path": full_path, "reason": "summary_removal_item_unresolved"},
        )
    return index


def _remove_summary_claim_map_item(*, summary: Any, full_path: str) -> Any:
    index = _summary_claim_map_item_index(original_family=summary, full_path=full_path)
    summary["claim_evidence_map"].pop(index)
    return summary


def _copy_allowed_mutation_path(
    *,
    original_family: Any,
    target_family: Any,
    full_path: str,
    root: str,
    original_claims=None,
    target_claims=None,
) -> Any:
    """Copy one declared value from assembly onto its last-promoted family."""

    identity_fields = (
        ("id", "insight_id")
        if root in {"insights_candidates", "insights_final"}
        else None
    )
    path = full_path[len(root) :].lstrip(".")
    if not path:
        return deepcopy(target_family)
    item_root_match = re.fullmatch(r"\[(?:item=)?([^\]]+)\]", path)
    if (
        item_root_match
        and isinstance(original_family, list)
        and isinstance(target_family, list)
    ):
        selector = item_root_match.group(1)
        original_index = _mutation_list_index(
            original_family, selector, identity_fields=identity_fields
        )
        target_index = _mutation_list_index(
            target_family, selector, identity_fields=identity_fields
        )
        if original_index is None and target_index is not None:
            original_family.append(deepcopy(target_family[target_index]))
            return original_family
        if original_index is not None and (
            target_index is None or target_family[target_index] is None
        ):
            original_family.pop(original_index)
            return original_family
        if identity_fields is not None:
            if original_index is not None and target_index is not None:
                original_family[original_index] = deepcopy(target_family[target_index])
            return original_family
    claim_index_match = re.search(r"\[claim_index=(\d+)\]$", path)
    if claim_index_match:
        field_path = path[: claim_index_match.start()]
        original_text = _read_mutation_path(
            original_family, field_path, identity_fields=identity_fields
        )
        target_text = _read_mutation_path(
            target_family, field_path, identity_fields=identity_fields
        )
        index = int(claim_index_match.group(1))
        if not isinstance(original_text, str) or not isinstance(target_text, str):
            return original_family
        original_spans = _soft_copy_sentence_spans(
            original_text, retained_claims=original_claims
        )
        target_spans = _soft_copy_sentence_spans(
            target_text, retained_claims=target_claims
        )
        target_sentences = [span[2] for span in target_spans]
        if index >= len(original_spans):
            return original_family
        matcher = SequenceMatcher(
            a=[span[2] for span in original_spans],
            b=target_sentences,
            autojunk=False,
        )
        repaired_text = original_text
        for operation, old_start, old_end, new_start, new_end in matcher.get_opcodes():
            if operation == "equal":
                continue
            if old_start <= index < old_end:
                start = original_spans[old_start][0]
                end = original_spans[old_end - 1][1]
                replacement = (
                    target_text[
                        target_spans[new_start][0] : target_spans[new_end - 1][1]
                    ]
                    if new_start < new_end and len(target_spans) >= new_end
                    else ""
                )
                if new_start == new_end and end < len(original_text):
                    separator = re.match(r"\s+", original_text[end:])
                    end += len(separator.group(0)) if separator else 0
                elif new_start == new_end:
                    start = len(original_text[:start].rstrip())
                repaired_text = (
                    original_text[:start] + replacement + original_text[end:]
                )
                break
            if operation == "insert" and old_start == index and new_start < new_end:
                insertion = (
                    target_text[
                        target_spans[new_start][0] : target_spans[new_end - 1][1]
                    ]
                    if len(target_spans) >= new_end
                    else ""
                )
                insertion_at = (
                    original_spans[index][0]
                    if index < len(original_spans)
                    else len(original_text)
                )
                repaired_text = (
                    original_text[:insertion_at]
                    + insertion
                    + original_text[insertion_at:]
                )
                break
        if not field_path:
            return repaired_text
        return _write_mutation_path(
            original_family,
            field_path,
            repaired_text,
            identity_fields=identity_fields,
        )
    return _write_mutation_path(
        original_family,
        path,
        _read_mutation_path(target_family, path, identity_fields=identity_fields),
        identity_fields=identity_fields,
    )


def _mutation_path_tokens(path: str) -> List[tuple[str, str | None]]:
    tokens: List[tuple[str, str | None]] = []
    for part in path.split("."):
        match = re.fullmatch(r"([^\[\]]+)(?:\[(?:item=)?([^\]]+)\])?", part)
        if match is None:
            return []
        tokens.append((match.group(1), match.group(2)))
    return tokens


def _resolve_mutation_child(
    value: Any,
    key: str,
    selector: str | None,
    *,
    identity_fields: Sequence[str] | None = None,
) -> Any:
    child = value.get(key) if isinstance(value, dict) else None
    if selector is None:
        return child
    if not isinstance(child, list):
        return None
    if selector.isdigit():
        numeric_index = int(selector)
        return child[numeric_index] if 0 <= numeric_index < len(child) else None
    matching_index = _mutation_list_index(
        child, selector, identity_fields=identity_fields
    )
    return child[matching_index] if matching_index is not None else None


def _read_mutation_path(
    value: Any, path: str, *, identity_fields: Sequence[str] | None = None
) -> Any:
    list_match = re.match(r"^\[(?:item=)?([^\]]+)\](?:\.(.*))?$", path)
    if list_match and isinstance(value, list):
        index = _mutation_list_index(
            value, list_match.group(1), identity_fields=identity_fields
        )
        if index is None:
            return None
        child = value[index]
        remainder = list_match.group(2)
        return (
            child
            if remainder is None
            else _read_mutation_path(child, remainder, identity_fields=identity_fields)
        )
    tokens = _mutation_path_tokens(path)
    current = value
    for key, selector in tokens:
        current = _resolve_mutation_child(
            current, key, selector, identity_fields=identity_fields
        )
    return current


def _write_mutation_path(
    value: Any,
    path: str,
    replacement: Any,
    *,
    identity_fields: Sequence[str] | None = None,
) -> Any:
    list_match = re.match(r"^\[(?:item=)?([^\]]+)\](?:\.(.*))?$", path)
    if list_match and isinstance(value, list):
        index = _mutation_list_index(
            value, list_match.group(1), identity_fields=identity_fields
        )
        if index is None:
            return value
        remainder = list_match.group(2)
        if remainder is None:
            value[index] = deepcopy(replacement)
        else:
            value[index] = _write_mutation_path(
                value[index],
                remainder,
                replacement,
                identity_fields=identity_fields,
            )
        return value
    tokens = _mutation_path_tokens(path)
    if not tokens:
        return value
    current = value
    for key, selector in tokens[:-1]:
        current = _resolve_mutation_child(
            current, key, selector, identity_fields=identity_fields
        )
        if current is None:
            return value
    key, selector = tokens[-1]
    if selector is None:
        if isinstance(current, dict):
            current[key] = deepcopy(replacement)
        return value
    items = current.get(key) if isinstance(current, dict) else None
    if not isinstance(items, list):
        return value
    if selector.isdigit():
        index = int(selector)
        if 0 <= index < len(items):
            items[index] = deepcopy(replacement)
        return value
    index = _mutation_list_index(items, selector, identity_fields=identity_fields)
    if index is not None:
        items[index] = deepcopy(replacement)
    return value


def _mutation_list_index(
    values: List[Any],
    selector: str,
    *,
    identity_fields: Sequence[str] | None = None,
) -> int | None:
    if selector.isdigit():
        index = int(selector)
        return index if 0 <= index < len(values) else None
    selector_fields = identity_fields or (
        "id",
        "insight_id",
        "key_figure_id",
        "claim_id",
        "evidence_id",
    )
    matching = [
        index
        for index, item in enumerate(values)
        if isinstance(item, dict)
        and selector in {_s(item.get(field)).strip() for field in selector_fields}
    ]
    return matching[0] if len(matching) == 1 else None


def _restore_final_insight_evidence_bindings(
    *,
    final_insights: List[Dict[str, Any]],
    candidate_insights: List[Dict[str, Any]],
    prior_final_insights: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Restore only a missing final-insight binding from the same stable ID.

    Regeneration intentionally lets the model rewrite final-insight editorial
    wording.  It must not, however, discard a retained evidence binding when
    the regenerated candidate (or the prior final insight) has the same stable
    identity.  Unknown or conflicting model-supplied IDs stay untouched for
    the normal grounding gate to reject.
    """
    binding_fields = ("evidence_id", "evidence", "evidence_spans", "pages")
    bindings: Dict[str, Dict[str, Any]] = {}
    # The just-regenerated candidate is the current source of truth; it
    # intentionally overrides a compatible prior final binding.
    for source in (prior_final_insights, candidate_insights):
        for insight in source:
            if not isinstance(insight, dict):
                continue
            insight_id = _s(insight.get("id")).strip()
            evidence_id = _s(insight.get("evidence_id")).strip()
            if not insight_id or not evidence_id:
                continue
            bindings[insight_id] = {
                field_name: deepcopy(insight[field_name])
                for field_name in binding_fields
                if field_name in insight
            }

    restored: List[Dict[str, Any]] = []
    for insight in final_insights:
        if not isinstance(insight, dict):
            continue
        repaired = dict(insight)
        insight_id = _s(repaired.get("id")).strip()
        if not _s(repaired.get("evidence_id")).strip() and insight_id in bindings:
            repaired.update(deepcopy(bindings[insight_id]))
        restored.append(repaired)
    return restored


def _restore_missing_final_insight_roster(
    *,
    selected_insights: List[Dict[str, Any]],
    prior_final_insights: List[Dict[str, Any]],
    eligible_candidate_insights: List[Dict[str, Any]],
    preserve_unknown_metric_fields: bool = False,
) -> List[Dict[str, Any]]:
    """Restore only prior IDs that remain in the eligible candidate pool.

    A model can emit a duplicate ID while selecting a fixed-size final roster.
    If that displaces another prior material insight, restore its final wording
    only when the same ID still resolves to an eligible source-bound candidate.
    The candidate supplies all protected factual fields; a prior final record
    alone is never evidence of current eligibility.
    """
    prior_by_id = {
        insight_id: deepcopy(item)
        for item in prior_final_insights
        if isinstance(item, dict)
        and (insight_id := _s(item.get("id")).strip())
        and _s(item.get("text")).strip()
    }
    if not prior_by_id:
        return selected_insights
    eligible_ids = {
        insight_id
        for item in eligible_candidate_insights
        if isinstance(item, dict) and (insight_id := _s(item.get("id")).strip())
    }

    selected = [deepcopy(item) for item in selected_insights if isinstance(item, dict)]
    selected_ids = [_s(item.get("id")).strip() for item in selected]
    missing_ids = [
        insight_id
        for insight_id in prior_by_id
        if insight_id in eligible_ids and insight_id not in set(selected_ids)
    ]
    if not missing_ids:
        return selected

    replace_indexes = [
        index
        for index, insight_id in enumerate(selected_ids)
        if insight_id in selected_ids[:index] or insight_id not in prior_by_id
    ]
    for index, insight_id in zip(replace_indexes, missing_ids, strict=False):
        selected[index] = restore_artifact_insight_factual_fields(
            prior_by_id[insight_id],
            eligible_candidate_insights,
            preserve_unknown_metric_fields=preserve_unknown_metric_fields,
        )
    return selected


def _merge_regenerated_insights_by_stable_id(
    *,
    current_insights: List[Dict[str, Any]],
    regenerated_insights: List[Dict[str, Any]],
    append_new: bool = False,
    preserve_factual_fields: bool = False,
) -> List[Dict[str, Any]]:
    """Promote only explicit stable-ID replacements during targeted repair."""

    replacements = {
        _s(item.get("id")).strip(): item
        for item in regenerated_insights
        if isinstance(item, dict) and _s(item.get("id")).strip()
    }
    merged: List[Dict[str, Any]] = []
    for current in current_insights:
        if not isinstance(current, dict):
            continue
        stable_id = _s(current.get("id")).strip()
        replacement = replacements.get(stable_id)
        if replacement is not None and preserve_factual_fields:
            replacement = restore_artifact_insight_factual_fields(
                replacement, [current], preserve_unknown_metric_fields=True
            )
        merged.append(deepcopy(replacement if replacement is not None else current))
    if append_new:
        current_ids = {
            _s(item.get("id")).strip()
            for item in current_insights
            if isinstance(item, dict)
        }
        merged.extend(
            deepcopy(item)
            for item in regenerated_insights
            if isinstance(item, dict) and _s(item.get("id")).strip() not in current_ids
        )
    return merged


def _build_regeneration_state(
    *,
    safe_artifacts: Dict[str, Any],
    fallback_toc_bundle: Dict[str, Any],
    source_status: Dict[str, Any],
) -> _RegenerationState:
    toc_entries = normalize_artifact_toc_entries(safe_artifacts.get("toc_entries"))
    if not toc_entries:
        toc_entries = normalize_artifact_toc_entries(
            fallback_toc_bundle.get("toc_entries")
        )
    toc_topics = normalize_artifact_topics(safe_artifacts.get("toc_topics"))
    if not toc_topics:
        toc_topics = normalize_artifact_topics(fallback_toc_bundle.get("toc_topics"))
    topic_briefs = _copy_list(safe_artifacts.get("toc_topics_expanded"))
    if not topic_briefs:
        topic_briefs = _copy_list(fallback_toc_bundle.get("toc_topics_expanded"))
    soft_copy_evidence_selections = _retained_soft_copy_evidence_selections(
        safe_artifacts.get("_repair_evidence_selection")
    )
    raw_cache = safe_artifacts.get("_cache")
    raw_producing_identities = (
        raw_cache.get("producing_prompt_identities")
        if isinstance(raw_cache, dict)
        else None
    )
    raw_regeneration_requirements = (
        raw_cache.get("regeneration_prompt_requirements")
        if isinstance(raw_cache, dict)
        else None
    )
    raw_visual_authority = (
        raw_cache.get("visual_authority_canary")
        if isinstance(raw_cache, dict)
        else None
    )
    visual_authority_enabled = isinstance(raw_visual_authority, dict) and (
        raw_visual_authority.get("enabled") is True
    )
    visual_authority_facts = (
        _copy_list(raw_visual_authority.get("verified_facts"))
        if isinstance(raw_visual_authority, dict)
        else []
    )
    if not visual_authority_facts:
        visual_authority_facts = _copy_list(safe_artifacts.get("verified_facts"))
    visual_authority_evidence_packs = (
        _copy_dict(raw_visual_authority.get("verified_evidence_packs"))
        if isinstance(raw_visual_authority, dict)
        else {}
    )
    visual_authority_candidates = (
        project_verified_facts_as_insights(visual_authority_facts)
        if visual_authority_facts
        else []
    )
    visual_authority_digest = (
        _s(raw_visual_authority.get("digest")).strip()
        if isinstance(raw_visual_authority, dict)
        else ""
    )
    if visual_authority_enabled and (
        not visual_authority_facts
        or not visual_authority_evidence_packs
        or not visual_authority_digest
    ):
        raise AppError(
            code="visual_authority_regeneration_metadata_invalid",
            message=(
                "Enabled verified-mode regeneration requires the complete visual "
                "fact snapshot, evidence pack, and digest"
            ),
            retryable=False,
        )
    if visual_authority_facts and not visual_authority_digest:
        source_identities = sorted(
            {
                _s(fact.get("source_identity")).strip()
                for fact in visual_authority_facts
                if isinstance(fact, dict) and _s(fact.get("source_identity")).strip()
            }
        )
        visual_authority_digest = sha256_json(
            {
                "source_identity": (
                    source_identities[0]
                    if len(source_identities) == 1
                    else source_identities
                ),
                "verified_facts": visual_authority_facts,
            }
        )
    return _RegenerationState(
        toc_entries=toc_entries,
        toc_topics=toc_topics,
        topic_briefs=topic_briefs,
        editorial_plan=normalize_artifact_editorial_plan(
            safe_artifacts.get("editorial_plan")
        ),
        summary=_copy_dict(safe_artifacts.get("summary")),
        insights_candidates=_copy_list(safe_artifacts.get("insights_candidates")),
        insights_final=_copy_list(safe_artifacts.get("insights_final")),
        visual_authority_candidates=visual_authority_candidates,
        visual_authority_facts=visual_authority_facts,
        visual_authority_evidence_packs=visual_authority_evidence_packs,
        visual_authority_digest=visual_authority_digest,
        quotes_final=_copy_list(safe_artifacts.get("quotes_final")),
        cover_semantics=_copy_dict(safe_artifacts.get("cover_semantics")),
        expert_comment=_s(safe_artifacts.get("expert_comment")),
        linkedin_post=_s(safe_artifacts.get("linkedin_post")),
        source_status=deepcopy(source_status),
        existing_soft_copy_claim_provenance=_copy_dict(
            safe_artifacts.get("soft_copy_claim_provenance")
        ),
        producing_prompt_identities={
            str(family): deepcopy(identity)
            for family, identity in raw_producing_identities.items()
            if isinstance(family, str) and isinstance(identity, dict)
        }
        if isinstance(raw_producing_identities, dict)
        else {},
        regeneration_prompt_requirements={
            str(family): str(namespace)
            for family, namespace in raw_regeneration_requirements.items()
            if isinstance(family, str) and isinstance(namespace, str)
        }
        if isinstance(raw_regeneration_requirements, dict)
        else {},
        soft_copy_evidence_selections=soft_copy_evidence_selections,
    )


def _apply_visual_authority_pool(
    state: _RegenerationState, *, restore_insight_ids: set[str] | None = None
) -> None:
    """Keep canary regeneration on the admitted stable-ID candidate pool."""

    if not state.visual_authority_candidates:
        return
    authoritative = {
        _s(item.get("id")).strip(): item
        for item in state.visual_authority_candidates
        if isinstance(item, dict) and _s(item.get("id")).strip()
    }
    if not authoritative or not state.visual_authority_digest:
        raise AppError(
            code="visual_authority_regeneration_metadata_invalid",
            message="Visual authority regeneration metadata is incomplete",
            retryable=False,
        )

    def constrain(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        constrained: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            insight_id = _s(item.get("id")).strip()
            if insight_id in state.removed_insight_ids:
                continue
            retained = authoritative.get(insight_id)
            if retained is None or insight_id in seen:
                continue
            current = deepcopy(item)
            if restore_insight_ids is not None and insight_id in restore_insight_ids:
                current = restore_artifact_insight_factual_fields(
                    current,
                    [retained],
                    preserve_unknown_metric_fields=bool(state.visual_authority_digest),
                )
            constrained.append(current)
            seen.add(insight_id)
        return constrained

    # The admitted pool is a source-of-truth constraint for items that the
    # attempt already contains.  It is not permission to reconstruct omitted
    # or unselected candidates, which would turn a scoped repair into a roster
    # mutation and make untouched paths fail the transactional scope check.
    state.insights_candidates = constrain(state.insights_candidates)
    state.insights_final = constrain(state.insights_final)


def _target_insight_ids(target: RegenerationTarget, root: str) -> set[str]:
    """Return stable insight IDs explicitly writable by one repair target."""

    prefix = f"{root}[item="
    ids = {
        path.removeprefix(prefix).split("]", 1)[0].strip()
        for path in target.allowed_paths
        if path.startswith(prefix) and "]" in path
    }
    ids.discard("")
    ids.update(
        failed_insight_id(issue.entity_id, issue.affected_section)
        for issue in target.issues
        if failed_insight_id(issue.entity_id, issue.affected_section)
    )
    return ids


def _retained_soft_copy_evidence_selections(value: object) -> Dict[str, Dict[str, Any]]:
    """Restore only private selection records with the retained audit shape."""

    if not isinstance(value, dict):
        return {}
    valid: Dict[str, Dict[str, Any]] = {}
    for key, selection in value.items():
        if not isinstance(key, str) or not valid_soft_copy_evidence_selection(
            key, selection
        ):
            continue
        valid[key] = deepcopy(selection)
    return valid


def _render_regeneration_model(
    *,
    execution: _RegenerationHandlerExecution,
    namespace: str,
    variables: Dict[str, Any],
    ctx: RunContext,
    repair_call: bool = True,
) -> Dict[str, Any]:
    request = execution.runtime.request
    active_target = _active_repair_target(execution, variables)
    decision_grounding = execution.grounding_package
    if repair_call:
        call_grounding = variables.get("grounding_package_json")
        try:
            parsed_grounding = json.loads(call_grounding) if call_grounding else None
        except (TypeError, ValueError):
            parsed_grounding = None
        if isinstance(parsed_grounding, dict):
            decision_grounding = parsed_grounding
    current_repair_artifacts = (
        _current_repair_artifacts(execution.state) if repair_call else {}
    )
    if repair_call and active_target.repair_action == "REBIND_EVIDENCE":
        # Evidence IDs, spans, pages, and evidence arrays are rebuilt from the
        # retained direct-source package after the model response.  They are
        # deterministic binding paths, not provider-writable scalar leaves.
        # Keep them in the original target for post-model rebinding and scope
        # accounting, but do not present list-valued leaves to the scalar
        # repair-decision contract.
        active_target = replace(
            active_target,
            allowed_paths=[
                path
                for path in active_target.allowed_paths
                if (
                    (resolved := _read_repair_path(current_repair_artifacts, path))[0]
                    and isinstance(resolved[1], str)
                )
            ],
        )
    if repair_call and not active_target.allowed_paths:
        raise _repair_decision_error(execution, "repair_scope_partition_invalid")
    if repair_call:
        _validate_model_writable_paths(
            execution=execution,
            target=active_target,
            current_artifacts=current_repair_artifacts,
        )
    required_protected_fields = (
        _required_repair_protected_fields(current_repair_artifacts, active_target)
        if repair_call
        else []
    )
    if repair_call and (
        not active_target.allowed_paths or required_protected_fields is None
    ):
        raise _repair_decision_error(execution, "repair_scope_partition_invalid")
    openai_client = require_injected_model_client(
        execution.runtime.openai_client,
        scope="artifact_regeneration",
    )
    if repair_call:
        variables = {
            **variables,
            "repair_context_json": _dump_json(
                {
                    "allowed_paths": active_target.allowed_paths,
                    "repair_action": execution.target.repair_action,
                    "repair_strategy": execution.target.repair_strategy,
                    "allowed_evidence_ids": _repair_allowed_evidence_ids(
                        decision_grounding,
                        active_target.quarantined_evidence_ids,
                    ),
                    "quarantined_evidence_ids": list(
                        active_target.quarantined_evidence_ids
                    ),
                    "failure_classes": sorted(
                        {
                            issue.rule_id
                            for issue in execution.target.issues
                            if issue.rule_id
                        }
                    ),
                }
            ),
            "prior_repair_memory_json": _dump_json(
                _repair_memory_prompt_payload(request.repair_memory)
            ),
        }
    atomic_claim_repair = repair_call and _is_atomic_claim_repair_scope(
        variables, active_target
    )
    prepared = prepare_prompt_bundle(
        namespace=namespace,
        settings=request.settings,
        ctx=ctx,
        prompt_client=execution.runtime.prompt_client,
        system_variables=variables,
        user_variables=variables,
        retrieval_mode=(
            "vector_store"
            if execution.runtime.artifact_use_vector_store and request.vector_store_id
            else "chat_json"
        ),
        temperature=request.settings.temperature,
        seed=request.settings.openai_seed,
        timeout_seconds=request.settings.openai_timeout_seconds,
        output_contract_schema_version="artifact_json:1.0",
        validator_version=ARTIFACT_PROMPT_VALIDATOR_VERSION,
    )
    identity = artifact_prompt_identity(
        prepared=prepared,
        relevant_input_hash=sha256_json(
            {
                "namespace": namespace,
                "variables": variables,
                "vector_store_id": request.vector_store_id
                if execution.runtime.artifact_use_vector_store
                else "",
            }
        ),
    )
    execution.state.prompt_identities[namespace] = identity
    artifact_family = artifact_family_for_producing_namespace(namespace)
    execution.state.producing_prompt_identities[artifact_family] = identity
    execution.state.regeneration_prompt_requirements[artifact_family] = namespace
    compact_claim_repair = bool(
        atomic_claim_repair
        and active_target.allowed_paths
        and active_target.allowed_paths[0].startswith("summary.card_tldr_compact[")
    )

    def validate_compact_proposal(payload: Dict[str, Any]) -> None:
        proposal = payload.get("claim_repair_proposal")
        if (
            isinstance(proposal, dict)
            and proposal.get("action") == "replace"
            and not _is_complete_short_sentence(
                _s(proposal.get("replacement_text")), limit=18
            )
        ):
            raise AppError(
                code="summary_compact_repair_invalid",
                message=(
                    "The replacement must be one complete sentence of at most 18 words."
                ),
                retryable=False,
            )

    result = render_artifact_json_model(
        namespace=namespace,
        variables=variables,
        settings=request.settings,
        ctx=ctx,
        openai_client=openai_client,
        prompt_client=execution.runtime.prompt_client,
        allow_vector_store=execution.runtime.artifact_use_vector_store,
        vector_store_id=request.vector_store_id,
        publisher_name=request.publisher_name,
        report_name=request.report_name,
        source_url=request.source_url,
        prepared_prompt_bundle=prepared,
        response_contract_name=(
            "regeneration_claim_repair_proposal"
            if atomic_claim_repair
            else ("regeneration_repair_decision" if repair_call else "")
        ),
        response_contract_identity_version=("v1" if atomic_claim_repair else "v5"),
        payload_validator=validate_compact_proposal if compact_claim_repair else None,
        allow_contract_recovery=compact_claim_repair,
    )
    if not repair_call:
        return result
    claim_action = ""
    claim_replacement_text = ""
    if atomic_claim_repair:
        try:
            proposal = _validated_claim_repair_proposal(
                result.get("claim_repair_proposal"),
                execution=execution,
                grounding_package=decision_grounding,
                target=active_target,
            )
        except AppError as exc:
            rejection_reason = _provider_rejection_reason(exc)
            if not rejection_reason:
                raise
            decision = _record_claim_execution(
                execution,
                target=active_target,
                action="ABSTAIN",
                strategy=f"provider_rejected:{rejection_reason}",
            )
            return {
                "_claim_repair_action": "abstain",
                "_claim_repair_replacement_text": "",
                "_claim_repair_no_op": False,
                "_provider_rejection_reason": rejection_reason,
                "_repair_decision": decision,
            }
        claim_action = proposal.action
        claim_replacement_text = proposal.replacement_text
        if proposal.action in {"abstain", "remove"}:
            _record_claim_execution(
                execution,
                target=active_target,
                action=("REMOVE_CLAIM" if proposal.action == "remove" else "ABSTAIN"),
                strategy=(
                    "claim_proposal_remove"
                    if proposal.action == "remove"
                    else "claim_proposal_no_op"
                    if proposal.no_op
                    else "claim_proposal_abstain"
                ),
                changed_paths=(
                    list(active_target.allowed_paths)
                    if proposal.action == "remove"
                    else []
                ),
            )
            return {
                "_claim_repair_action": proposal.action,
                "_claim_repair_replacement_text": proposal.replacement_text,
                "_claim_repair_no_op": proposal.no_op,
            }
        path = active_target.allowed_paths[0]
        decision_payload = {
            "schema_version": proposal.schema_version,
            "evidence_ids_used": proposal.evidence_ids_used,
            "changed_paths": [path],
            "minimal_patch": [
                {"op": "replace", "path": path, "value": proposal.replacement_text}
            ],
        }
        decision = _validated_repair_decision(
            decision_payload,
            execution=execution,
            current_artifacts=_current_repair_artifacts(execution.state),
            grounding_package=decision_grounding,
            target=active_target,
        )
    else:
        try:
            decision = _validated_repair_decision(
                result.get("repair_decision"),
                execution=execution,
                current_artifacts=_current_repair_artifacts(execution.state),
                grounding_package=decision_grounding,
                target=active_target,
            )
        except AppError as exc:
            rejection_reason = _provider_rejection_reason(exc)
            if not rejection_reason:
                raise
            root_key = {
                "report_vs/artifacts/regenerate/summary": "summary",
                "report_vs/artifacts/regenerate/insights_candidates": (
                    "insights_candidates"
                ),
                "report_vs/artifacts/regenerate/insights_final": "insights_final",
                "report_vs/artifacts/regenerate/quotes": "quotes_final",
                "report_vs/artifacts/regenerate/expert_comment": "expert_comment",
                "report_vs/artifacts/regenerate/linkedin_post": "linkedin_post",
            }.get(namespace)
            if not root_key:
                raise
            decision = _record_claim_execution(
                execution,
                target=active_target,
                action="ABSTAIN",
                strategy=f"provider_rejected:{rejection_reason}",
            )
            return {
                root_key: deepcopy(
                    _current_repair_artifacts(execution.state)[root_key]
                ),
                "_repair_decision": decision,
                "_provider_rejection_reason": rejection_reason,
            }
    patched_artifacts = _apply_repair_decision_patch(
        current_artifacts=_current_repair_artifacts(execution.state),
        decision=decision,
    )
    execution.state.repair_decisions.append(decision)
    root_key = {
        "report_vs/artifacts/regenerate/summary": "summary",
        "report_vs/artifacts/regenerate/insights_candidates": "insights_candidates",
        "report_vs/artifacts/regenerate/insights_final": "insights_final",
        "report_vs/artifacts/regenerate/quotes": "quotes_final",
        "report_vs/artifacts/regenerate/expert_comment": "expert_comment",
        "report_vs/artifacts/regenerate/linkedin_post": "linkedin_post",
    }.get(namespace)
    if not root_key or root_key not in patched_artifacts:
        raise _repair_decision_error(execution, "repair_patch_root_unresolved")
    claim_index_operation = next(
        (
            operation
            for operation in decision.minimal_patch
            if re.search(r"\[claim_index=\d+\]$", operation.path)
        ),
        None,
    )
    if claim_index_operation is not None and root_key in {
        "summary",
        "expert_comment",
        "linkedin_post",
    }:
        replacement = claim_index_operation.value
        claim_path = re.fullmatch(
            r"(.+)\[claim_index=(\d+)\]", claim_index_operation.path
        )
        if claim_path:
            base_path, raw_index = claim_path.groups()
            found, original_text = _read_repair_path(
                _current_repair_artifacts(execution.state), base_path
            )
            if (
                found
                and isinstance(original_text, str)
                and (
                    root_key != "summary"
                    or not execution.state.existing_soft_copy_claim_provenance
                )
            ):
                replacement = _preserve_soft_copy_claim_boundary(
                    original_text, int(raw_index), replacement
                )
        if root_key == "summary":
            field = claim_index_operation.path.split(".", 1)[1].split("[", 1)[0]
            root_value: Any = {field: replacement}
        else:
            root_value = replacement
    else:
        root_value = patched_artifacts[root_key]
    if atomic_claim_repair and claim_action == "replace":
        if (
            root_key == "summary"
            and isinstance(root_value, dict)
            and re.search(r"\[claim_index=\d+\]$", active_target.allowed_paths[0])
        ):
            field_match = re.match(
                r"^summary\.([^.\[]+)", active_target.allowed_paths[0]
            )
            if field_match:
                claim_replacement_text = _s(root_value.get(field_match.group(1)))
        elif isinstance(root_value, str):
            claim_replacement_text = root_value
    return {
        root_key: root_value,
        "_repair_decision": decision,
        "_claim_repair_action": claim_action,
        "_claim_repair_replacement_text": claim_replacement_text,
        "_editorial_only_repair": bool(
            decision_grounding.get("editorial_only_repair") is True
        ),
    }


def _repair_allowed_evidence_ids(
    grounding_package: Dict[str, Any], target_quarantined_ids: List[str]
) -> List[str]:
    """Expose the exact retained evidence whitelist used by repair validation."""

    raw_package_ids = grounding_package.get("evidence_ids", [])
    package_ids = _unique_strings(
        raw_package_ids if isinstance(raw_package_ids, list) else []
    )
    relevant_entries = grounding_package.get("relevant_evidence", [])
    relevant_ids = (
        {
            _normalized_evidence_id(_entry_evidence_id(entry))
            for entry in relevant_entries
            if isinstance(entry, dict)
        }
        if isinstance(relevant_entries, list)
        else set()
    )
    raw_quarantined_ids = grounding_package.get("quarantined_evidence_ids", [])
    quarantined_ids = set(
        _unique_strings(
            raw_quarantined_ids if isinstance(raw_quarantined_ids, list) else []
        )
    )
    quarantined_ids.update(_unique_strings(target_quarantined_ids))
    return [
        evidence_id
        for evidence_id in package_ids
        if evidence_id not in quarantined_ids
        and _normalized_evidence_id(evidence_id) in relevant_ids
    ]


def _active_repair_target(
    execution: _RegenerationHandlerExecution, variables: Dict[str, Any]
) -> RegenerationTarget:
    """Narrow multi-claim planner scope to the one claim in this provider call."""

    raw_scope = variables.get("claim_repair_scope_json")
    try:
        scope = json.loads(raw_scope) if raw_scope else {}
    except (TypeError, ValueError):
        scope = {}
    if not isinstance(scope, dict):
        return execution.target
    mode = scope.get("mode")
    paths = list(execution.target.allowed_paths)
    active_path = ""
    if mode == "claim":
        failed_claim = _s(scope.get("failed_claim")).strip()
        family = execution.target.target_section
        field = _s(scope.get("field")).strip()
        stable_paths = [
            path
            for path in paths
            if "[claim_index=" in path
            or ("[item=" in path and path.rsplit(".", 1)[-1] in {"text", "claim"})
        ]
        if family == "summary" and field in {
            "tldr",
            "card_tldr_compact",
            "executive_summary",
        }:
            field_prefix = f"summary.{field}[claim_index="
            stable_paths = [
                path for path in stable_paths if path.startswith(field_prefix)
            ]
        matches = []
        for path in stable_paths:
            found, value = _read_repair_path(
                _current_repair_artifacts(execution.state), path
            )
            if found and isinstance(value, str) and value.strip() == failed_claim:
                matches.append(path)
        if len(matches) == 1:
            active_path = matches[0]
        elif len(matches) > 1 and family == "summary":
            raise _repair_decision_error(
                execution, "atomic_repair_target_unresolved_or_ambiguous"
            )
        elif not matches and failed_claim:
            if family == "summary" and field in {
                "tldr",
                "card_tldr_compact",
                "executive_summary",
            }:
                base_path = f"summary.{field}"
                found, text = _read_repair_path(
                    _current_repair_artifacts(execution.state), base_path
                )
            elif family in {"expert_comment", "linkedin_post"}:
                base_path = family
                found, text = _read_repair_path(
                    _current_repair_artifacts(execution.state), base_path
                )
            else:
                base_path, found, text = "", False, ""
            sentence_matches = (
                [
                    (index, sentence)
                    for index, (_start, _end, sentence) in enumerate(
                        _soft_copy_sentence_spans(text)
                    )
                    if _normalized_soft_copy_text(sentence)
                    == _normalized_soft_copy_text(failed_claim)
                ]
                if found and isinstance(text, str)
                else []
            )
            candidate_path = (
                f"{base_path}[claim_index={sentence_matches[0][0]}]"
                if len(sentence_matches) == 1
                else ""
            )
            if candidate_path and any(
                candidate_path == allowed
                or candidate_path.startswith(allowed + ".")
                or candidate_path.startswith(allowed + "[")
                for allowed in paths
            ):
                active_path = candidate_path
    elif mode == "claim_map_item":
        claim_id = _s(scope.get("claim_id")).strip()
        matches = [
            path
            for path in paths
            if f"[item={claim_id}]" in path or f"[{claim_id}]" in path
        ]
        if len(matches) == 1:
            active_path = matches[0]
        elif not matches and claim_id:
            claims = execution.state.summary.get("claim_evidence_map")
            claims = claims if isinstance(claims, list) else []
            indexed_matches = [
                (index, claim)
                for index, claim in enumerate(claims)
                if isinstance(claim, dict)
                and claim_id
                in {
                    _s(claim.get("id")).strip(),
                    _s(claim.get("claim_id")).strip(),
                    str(index + 1),
                }
            ]
            fields_to_change = scope.get("fields_to_change")
            field = (
                _s(fields_to_change[0]).strip()
                if isinstance(fields_to_change, list) and fields_to_change
                else "claim"
            )
            if len(indexed_matches) == 1 and field == "claim":
                index, claim = indexed_matches[0]
                identity = _s(claim.get("id") or claim.get("claim_id")).strip()
                item_selector = f"item={identity}" if identity else str(index)
                candidate_path = f"summary.claim_evidence_map[{item_selector}].claim"
                if any(
                    candidate_path == allowed
                    or candidate_path.startswith(allowed + ".")
                    or candidate_path.startswith(allowed + "[")
                    for allowed in paths
                ):
                    active_path = candidate_path
    if not active_path:
        if mode in {"claim", "claim_map_item"}:
            raise _repair_decision_error(
                execution, "atomic_repair_target_unresolved_or_ambiguous"
            )
        return execution.target
    raw_grounding = variables.get("grounding_package_json")
    try:
        grounding = json.loads(raw_grounding) if raw_grounding else {}
    except (TypeError, ValueError):
        grounding = {}
    quarantined = (
        list(grounding.get("quarantined_evidence_ids", []))
        if isinstance(grounding, dict)
        else list(execution.target.quarantined_evidence_ids)
    )
    return replace(
        execution.target,
        allowed_paths=[active_path],
        quarantined_evidence_ids=quarantined,
    )


def _is_atomic_claim_repair_scope(
    variables: Dict[str, Any], target: RegenerationTarget
) -> bool:
    """Return whether this provider call is limited to one retained claim leaf."""

    raw_scope = variables.get("claim_repair_scope_json")
    try:
        scope = json.loads(raw_scope) if raw_scope else {}
    except (TypeError, ValueError):
        scope = {}
    return bool(
        isinstance(scope, dict)
        and scope.get("mode") in {"claim", "claim_map_item"}
        and len(target.allowed_paths) == 1
    )


def _current_repair_artifacts(state: _RegenerationState) -> Dict[str, Any]:
    artifacts = {
        "summary": deepcopy(state.summary),
        "insights_candidates": deepcopy(state.insights_candidates),
        "insights_final": deepcopy(state.insights_final),
        "quotes_final": deepcopy(state.quotes_final),
        "expert_comment": state.expert_comment,
        "linkedin_post": state.linkedin_post,
    }
    provenance = getattr(state, "working_soft_copy_claim_provenance", None)
    if provenance is None:
        provenance = getattr(state, "existing_soft_copy_claim_provenance", None)
    if provenance is not None:
        artifacts["soft_copy_claim_provenance"] = deepcopy(provenance)
    return artifacts


def _repair_memory_prompt_payload(memory) -> List[Dict[str, Any]]:
    """Return bounded, content-free retry memory for the next model call."""

    def identities(values) -> List[Dict[str, Any]]:
        return [
            {
                "fingerprint": item.key,
                "rule_id": item.rule_id,
                "affected_section": item.affected_section,
                "entity_id": item.entity_id,
                "evidence_ids": item.evidence_ids[:8],
            }
            for item in values[:8]
        ]

    return [
        {
            "resolved": identities(delta.resolved),
            "persisting": identities(delta.persisting),
            "introduced": identities(delta.introduced),
            "severity_changes": [
                {
                    "failure_fingerprint": item.failure_fingerprint,
                    "before": item.before,
                    "after": item.after,
                }
                for item in delta.severity_changes[:8]
            ],
            "mutation_scope_result": delta.mutation_scope_result,
            "evidence_lineage_result": delta.evidence_lineage_result,
            "repair_action": delta.repair_action,
            "repair_strategy": delta.repair_strategy,
            "strategy_fingerprint": delta.strategy_fingerprint,
            "evidence_ids_used": delta.evidence_ids_used[:8],
            "candidate_sha256": delta.candidate_sha256,
            "input_sha256": delta.input_sha256,
            "validator_identity": delta.validator_identity,
        }
        for delta in memory[-3:]
    ]


def _repair_decision_error(
    execution: _RegenerationHandlerExecution,
    reason: str,
    *,
    path: str = "",
) -> AppError:
    context = {
        "report_id": execution.runtime.request.report_id,
        "target_section": execution.target.target_section,
        "reason": reason,
    }
    if path:
        context["path"] = path
    return AppError(
        code="regeneration_repair_decision_invalid",
        message=(
            "Model repair decision or minimal patch failed deterministic validation."
        ),
        retryable=False,
        context=context,
    )


_EXPECTED_PROVIDER_REJECTION_REASONS = frozenset(
    {
        "claim_proposal_missing",
        "claim_proposal_contract_invalid",
        "claim_proposal_action_payload_invalid",
        "claim_proposal_replacement_missing",
        "claim_proposal_removal_not_permitted",
        "evidence_not_retained_or_quarantined",
        "evidence_not_bound_to_repair_leaf",
        "decision_missing",
        "planner_metadata_in_provider_decision",
        "decision_contract_invalid",
        "patch_operation_unsupported",
        "duplicate_patch_path",
        "duplicate_evidence_identity",
        "changed_path_outside_allowed_paths",
        "patch_target_unresolved_or_ambiguous",
        "patch_target_not_atomic",
        "patch_value_over_broad",
        "patch_has_no_effect",
    }
)


def _provider_rejection_reason(error: AppError) -> str:
    context = error.context if isinstance(error.context, dict) else {}
    reason = str(context.get("reason") or "").strip()
    return reason if reason in _EXPECTED_PROVIDER_REJECTION_REASONS else ""


def _record_claim_execution(
    execution: _RegenerationHandlerExecution,
    *,
    target: RegenerationTarget,
    action: str,
    strategy: str,
    evidence_ids: Sequence[str] = (),
    changed_paths: Sequence[str] = (),
) -> RepairDecision:
    """Record the deterministic result of one claim proposal.

    Claim proposals do not own target paths or provenance.  This record keeps
    the planner's target separate from the action that actually occurred so
    retries and candidate audits cannot report a planned regeneration when the
    result was a removal, abstention, or no-op.
    """

    failure_class = next(
        (issue.rule_id for issue in target.issues if issue.rule_id),
        "claim_repair",
    )
    protected_fields = _required_repair_protected_fields(
        _current_repair_artifacts(execution.state), target
    )
    normalized_strategy = str(strategy or "").strip()
    planned_strategy = str(target.repair_strategy or "").strip()
    if (
        action == "ABSTAIN"
        and planned_strategy
        and normalized_strategy
        and normalized_strategy not in {"safe_abstain", "safe_removal"}
        and not normalized_strategy.startswith(f"{planned_strategy}:")
    ):
        normalized_strategy = f"{planned_strategy}:{normalized_strategy}"
    decision = RepairDecision(
        diagnosed_failure_class=failure_class,
        repair_action=action,
        repair_strategy=normalized_strategy,
        evidence_ids_used=list(dict.fromkeys(str(value) for value in evidence_ids)),
        protected_fields=list(protected_fields or []),
        changed_paths=list(dict.fromkeys(str(value) for value in changed_paths)),
        minimal_patch=[],
    )
    execution.state.repair_decisions.append(decision)
    return decision


def _replace_rejected_claim_decision(
    execution: _RegenerationHandlerExecution,
    *,
    proposed_decision: object,
    strategy: str,
) -> None:
    """Replace a validated patch record when the proposal is rejected later."""

    if (
        execution.state.repair_decisions
        and execution.state.repair_decisions[-1] == proposed_decision
    ):
        execution.state.repair_decisions.pop()
    _record_claim_execution(
        execution,
        target=execution.target,
        action="ABSTAIN",
        strategy=strategy,
    )


def _validated_claim_repair_proposal(
    payload: object,
    *,
    execution: _RegenerationHandlerExecution,
    grounding_package: Dict[str, Any],
    target: RegenerationTarget | None = None,
) -> _ClaimRepairProposal:
    """Validate the narrow provider contract for one claim-level repair.

    The provider supplies wording and selected retained evidence only. Target
    identity, patch paths, provenance shape, and protected fields remain owned
    by deterministic regeneration code.
    """

    if not isinstance(payload, dict):
        raise _repair_decision_error(execution, "claim_proposal_missing")
    expected_keys = {
        "schema_version",
        "action",
        "replacement_text",
        "evidence_ids_used",
    }
    if set(payload) != expected_keys:
        raise _repair_decision_error(execution, "claim_proposal_contract_invalid")
    schema_version = payload.get("schema_version")
    action = payload.get("action")
    replacement_text = payload.get("replacement_text")
    evidence_ids = payload.get("evidence_ids_used")
    if (
        not isinstance(schema_version, str)
        or schema_version.strip() != "1.0"
        or action not in {"replace", "remove", "abstain"}
        or not isinstance(replacement_text, str)
        or not isinstance(evidence_ids, list)
        or any(
            not isinstance(value, str) or not value.strip() for value in evidence_ids
        )
        or len(evidence_ids) != len(set(evidence_ids))
    ):
        raise _repair_decision_error(execution, "claim_proposal_contract_invalid")
    normalized_evidence_ids = [value.strip() for value in evidence_ids]
    target = target or execution.target
    if action in {"remove", "abstain"}:
        if replacement_text.strip() or normalized_evidence_ids:
            raise _repair_decision_error(
                execution, "claim_proposal_action_payload_invalid"
            )
        if action == "remove" and target.repair_action != "REMOVE_CLAIM":
            raise _repair_decision_error(
                execution, "claim_proposal_removal_not_permitted"
            )
        return _ClaimRepairProposal(
            action=action,
            replacement_text="",
            evidence_ids_used=[],
            schema_version=schema_version.strip(),
        )
    editorial_only_repair = grounding_package.get("editorial_only_repair") is True
    if not replacement_text.strip() or (
        not normalized_evidence_ids and not editorial_only_repair
    ):
        raise _repair_decision_error(execution, "claim_proposal_replacement_missing")
    if editorial_only_repair and normalized_evidence_ids:
        raise _repair_decision_error(
            execution, "editorial_only_repair_must_remain_unbound"
        )
    package_ids = {
        value.strip()
        for value in grounding_package.get("evidence_ids", [])
        if isinstance(value, str) and value.strip()
    }
    quarantined_ids = {
        value.strip()
        for value in [
            *target.quarantined_evidence_ids,
            *grounding_package.get("quarantined_evidence_ids", []),
        ]
        if isinstance(value, str) and value.strip()
    }
    if not set(normalized_evidence_ids) <= package_ids or set(
        normalized_evidence_ids
    ).intersection(quarantined_ids):
        raise _repair_decision_error(execution, "evidence_not_retained_or_quarantined")
    if len(target.allowed_paths) != 1:
        raise _repair_decision_error(execution, "claim_proposal_target_not_atomic")
    state = getattr(execution, "state", None)
    if state is not None:
        found, current = _read_repair_path(
            _current_repair_artifacts(state), target.allowed_paths[0]
        )
        if (
            found
            and isinstance(current, str)
            and current.strip() == replacement_text.strip()
        ):
            return _ClaimRepairProposal(
                action="abstain",
                replacement_text="",
                evidence_ids_used=[],
                schema_version=schema_version.strip(),
                no_op=True,
            )
    return _ClaimRepairProposal(
        action="replace",
        replacement_text=replacement_text.strip(),
        evidence_ids_used=normalized_evidence_ids,
        schema_version=schema_version.strip(),
    )


def _validated_repair_decision(
    payload: object,
    *,
    execution: _RegenerationHandlerExecution,
    current_artifacts: Dict[str, Any],
    grounding_package: Dict[str, Any],
    target: RegenerationTarget | None = None,
) -> RepairDecision:
    if not isinstance(payload, dict):
        raise _repair_decision_error(execution, "decision_missing")
    if "protected_fields" in payload or "claim_provenance" in payload:
        raise _repair_decision_error(execution, "planner_metadata_in_provider_decision")
    target = target or execution.target
    planned_failure_class = next(
        (issue.rule_id for issue in target.issues if issue.rule_id), ""
    )
    if not planned_failure_class:
        raise _repair_decision_error(execution, "failure_class_not_in_plan")
    required_protected = _required_repair_protected_fields(current_artifacts, target)
    try:
        raw_patch = payload["minimal_patch"]
        if not isinstance(raw_patch, list):
            raise TypeError("minimal_patch_not_array")
        patch = []
        for item in raw_patch:
            if not isinstance(item, dict):
                raise TypeError("minimal_patch_operation_invalid")
            value = item["value"]
            if not isinstance(value, str):
                raise TypeError("minimal_patch_value_not_string")
            patch.append(
                RepairPatchOperation(
                    op=str(item["op"]),
                    path=str(item["path"]),
                    value=value,
                )
            )
        decision = RepairDecision(
            schema_version=str(payload["schema_version"]),
            diagnosed_failure_class=planned_failure_class,
            # Action and strategy are selected by the deterministic planner.
            # The provider echoes them in the response contract, but cannot
            # change or invalidate the planner's choice through duplicate
            # metadata.
            repair_action=target.repair_action,
            repair_strategy=target.repair_strategy,
            evidence_ids_used=[
                str(value).strip() for value in payload["evidence_ids_used"]
            ],
            protected_fields=required_protected or [],
            # This provider-reported field duplicates the exact patch paths.
            # Parse its shape for contract completeness, then derive the
            # authoritative value from minimal_patch below.
            changed_paths=[str(value).strip() for value in payload["changed_paths"]],
            minimal_patch=patch,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise _repair_decision_error(execution, "decision_contract_invalid") from exc

    failure_classes = {issue.rule_id for issue in target.issues if issue.rule_id}
    if decision.diagnosed_failure_class not in failure_classes:
        raise _repair_decision_error(execution, "failure_class_not_in_plan")
    if not target.allowed_paths:
        raise _repair_decision_error(execution, "allowed_paths_missing")
    if not decision.minimal_patch or any(
        item.op != "replace" or not item.path for item in decision.minimal_patch
    ):
        raise _repair_decision_error(execution, "patch_operation_unsupported")
    operation_paths = [item.path for item in decision.minimal_patch]
    if len(operation_paths) != len(set(operation_paths)):
        raise _repair_decision_error(execution, "duplicate_patch_path")
    # `changed_paths` is model-authored duplicate metadata. Scope remains
    # enforced by each actual operation's exact membership in allowed_paths;
    # never let an inaccurate summary field reject a legal scalar patch or
    # authorize a path the patch itself does not contain.
    decision = replace(decision, changed_paths=operation_paths)
    if not decision.evidence_ids_used == list(
        dict.fromkeys(decision.evidence_ids_used)
    ):
        raise _repair_decision_error(execution, "duplicate_evidence_identity")
    package_ids = {
        str(value).strip()
        for value in grounding_package.get("evidence_ids", [])
        if str(value).strip()
    }
    quarantined = {
        str(value).strip()
        for value in (
            list(target.quarantined_evidence_ids)
            + list(grounding_package.get("quarantined_evidence_ids", []))
        )
        if str(value).strip()
    }
    if not set(decision.evidence_ids_used) <= package_ids or set(
        decision.evidence_ids_used
    ).intersection(quarantined):
        raise _repair_decision_error(execution, "evidence_not_retained_or_quarantined")
    # A grouped provider response has one evidence list, not an evidence list
    # per patch.  Each selected ID must therefore be authorized for every
    # nominated insight leaf that the response changes.
    nomination_evidence: Dict[str, set[str]] = {}
    for issue in target.issues:
        if (
            issue.rule_id
            != "public_editorial_quality.semantic_collective_editorial_repair"
        ):
            continue
        insight_id = failed_insight_id(issue.entity_id, issue.affected_section)
        leaf = _insight_issue_field(issue.entity_id, issue.affected_section)
        if not insight_id or leaf not in {"so_what", "now_what"}:
            continue
        path = f"insights_final[item={insight_id}].{leaf}"
        nomination_evidence.setdefault(path, set()).update(
            _normalized_evidence_id(value)
            for value in issue.evidence_ids
            if _normalized_evidence_id(value)
        )
    if nomination_evidence:
        used_ids = {
            _normalized_evidence_id(value) for value in decision.evidence_ids_used
        }
        for operation in decision.minimal_patch:
            if operation.path in nomination_evidence and (
                not used_ids
                or not used_ids.issubset(nomination_evidence[operation.path])
            ):
                raise _repair_decision_error(
                    execution, "evidence_not_bound_to_repair_leaf"
                )
    for operation in decision.minimal_patch:
        if operation.path not in target.allowed_paths:
            raise _repair_decision_error(
                execution, "changed_path_outside_allowed_paths"
            )
        found, previous = _read_repair_path(current_artifacts, operation.path)
        if not found:
            raise _repair_decision_error(
                execution, "patch_target_unresolved_or_ambiguous"
            )
        claim_path = bool(re.fullmatch(r".+\[claim_index=\d+\]", operation.path))
        item_or_family_path = operation.path.endswith("]") and not claim_path
        if isinstance(previous, (dict, list)) or item_or_family_path:
            raise _repair_decision_error(execution, "patch_target_not_atomic")
        if isinstance(operation.value, (dict, list)):
            raise _repair_decision_error(execution, "patch_value_over_broad")

    if required_protected is None:
        raise _repair_decision_error(execution, "repair_scope_partition_invalid")
    if not _repair_decision_protected_fields_are_complete(decision, required_protected):
        raise _repair_decision_error(execution, "protected_fields_incomplete")
    candidate = deepcopy(current_artifacts)
    if not _write_repair_operations(candidate, decision.minimal_patch):
        raise _repair_decision_error(execution, "patch_application_failed")
    if not _repair_protected_fields_preserved(
        before=current_artifacts, after=candidate, paths=required_protected
    ):
        raise _repair_decision_error(execution, "protected_field_changed")
    if candidate == current_artifacts:
        raise _repair_decision_error(execution, "patch_has_no_effect")
    return decision


def _validate_model_writable_paths(
    *,
    execution: _RegenerationHandlerExecution,
    target: RegenerationTarget,
    current_artifacts: Dict[str, Any],
) -> None:
    """Require every provider-writable path to resolve to one retained string."""

    paths = target.allowed_paths
    if any(not isinstance(path, str) or not path for path in paths):
        raise _repair_decision_error(execution, "model_writable_path_invalid")
    if len(paths) != len(set(paths)):
        raise _repair_decision_error(execution, "model_writable_paths_not_unique")
    for path in paths:
        found, current = _read_repair_path(current_artifacts, path)
        if not found:
            raise _repair_decision_error(
                execution,
                "model_writable_path_unresolved_or_ambiguous",
                path=path,
            )
        if not isinstance(current, str):
            raise _repair_decision_error(
                execution,
                "model_writable_path_not_string",
                path=path,
            )


def _repair_protected_fields_preserved(
    *, before: Dict[str, Any], after: Dict[str, Any], paths: List[str]
) -> bool:
    claim_paths: Dict[str, List[int]] = {}
    exact_paths: List[str] = []
    for path in paths:
        match = re.fullmatch(r"(.+)\[claim_index=(\d+)\]", path)
        if match:
            base_path, raw_index = match.groups()
            claim_paths.setdefault(base_path, []).append(int(raw_index))
        else:
            exact_paths.append(path)
    for path in exact_paths:
        before_found, before_value = _read_repair_path(before, path)
        after_found, after_value = _read_repair_path(after, path)
        if not before_found or not after_found or before_value != after_value:
            return False
    for base_path, indices in claim_paths.items():
        before_found, before_text = _read_repair_path(before, base_path)
        after_found, after_text = _read_repair_path(after, base_path)
        if (
            not before_found
            or not after_found
            or not isinstance(before_text, str)
            or not isinstance(after_text, str)
        ):
            return False
        before_spans = _repair_text_spans(before, base_path, before_text)
        if base_path in _REPAIR_SOFT_COPY_PATHS and before.get(
            "soft_copy_claim_provenance"
        ):
            protected = [
                before_text[before_spans[index][0] : before_spans[index][1]]
                for index in indices
                if index < len(before_spans)
            ]
            if len(protected) != len(indices):
                return False
            if any(
                after_text.count(text) < protected.count(text)
                for text in set(protected)
            ):
                return False
            continue
        after_spans = _soft_copy_sentence_spans(after_text)
        required_values = [
            before_text[start:end].strip()
            for index in indices
            if index < len(before_spans)
            for start, end, *_ in [before_spans[index]]
        ]
        candidate_values = [
            after_text[start:end].strip() for start, end, *_ in after_spans
        ]
        remaining = list(candidate_values)
        for expected in required_values:
            if expected not in remaining:
                return False
            remaining.remove(expected)
    return True


def _repair_decision_protected_fields_are_complete(
    decision: RepairDecision, required_fields: Sequence[str]
) -> bool:
    """Check a planner-populated immutable leaf complement on an internal decision."""

    return set(decision.protected_fields) == set(required_fields)


def _apply_repair_decision_patch(
    *, current_artifacts: Dict[str, Any], decision: RepairDecision
) -> Dict[str, Any]:
    """Apply only operations already proven legal against this promoted state."""

    patched = deepcopy(current_artifacts)
    if not _write_repair_operations(patched, decision.minimal_patch):
        raise AppError(
            code="regeneration_repair_decision_invalid",
            message="Validated repair patch could not be applied to its target.",
            retryable=False,
            context={"reason": "patch_application_failed"},
        )
    return patched


def _required_repair_protected_fields(
    artifacts: Dict[str, Any], target: RegenerationTarget
) -> List[str] | None:
    writable = set(target.allowed_paths)
    if not writable:
        return None
    roots = {_repair_path_root(path) for path in writable}
    protected: set[str] = set()
    for root in roots:
        if root not in artifacts:
            return None
        leaves = _repair_leaf_paths(artifacts[root], root, artifacts=artifacts)
        if not writable.intersection(leaves):
            return None
        if any(
            path not in leaves for path in writable if _repair_path_root(path) == root
        ):
            return None
        protected.update(leaves - writable)
    for path in writable:
        found, value = _read_repair_path(artifacts, path)
        if not found or isinstance(value, (dict, list)):
            return None
    return sorted(protected)


def _repair_path_root(path: str) -> str:
    return re.split(r"[.\[]", str(path or ""), maxsplit=1)[0]


_REPAIR_SOFT_COPY_PATHS = frozenset(
    {
        "summary.tldr",
        "summary.card_tldr_compact",
        "summary.executive_summary",
        "expert_comment",
        "linkedin_post",
    }
)


def _repair_leaf_paths(value: Any, path: str, *, artifacts=None) -> set[str]:
    """Flatten one retained artifact family into its immutable leaf paths."""

    if isinstance(value, str) and path in _REPAIR_SOFT_COPY_PATHS:
        spans = _repair_text_spans(artifacts, path, value)
        return (
            {f"{path}[claim_index={index}]" for index in range(len(spans))}
            if spans
            else {path}
        )
    if isinstance(value, dict):
        if not value:
            return {path}
        return {
            leaf
            for key, child in value.items()
            for leaf in _repair_leaf_paths(child, f"{path}.{key}", artifacts=artifacts)
        }
    if isinstance(value, list):
        if not value:
            return {path}
        leaves: set[str] = set()
        for index, child in enumerate(value):
            identity = (
                next(
                    (
                        str(child.get(key) or "").strip()
                        for key in (
                            "id",
                            "insight_id",
                            "key_figure_id",
                            "claim_id",
                        )
                        if str(child.get(key) or "").strip()
                    ),
                    "",
                )
                if isinstance(child, dict)
                else ""
            )
            selector = f"[item={identity}]" if identity else f"[{index}]"
            leaves.update(
                _repair_leaf_paths(child, f"{path}{selector}", artifacts=artifacts)
            )
        return leaves
    return {path}


def _repair_text_spans(artifacts: Any, path: str, text: str):
    family = path.split(".", 1)[0]
    retained = None
    if (
        family in {"summary", "expert_comment", "linkedin_post"}
        and isinstance(artifacts, dict)
        and "soft_copy_claim_provenance" in artifacts
    ):
        claims = soft_copy_claim_provenance_from_payload(
            artifacts.get("soft_copy_claim_provenance")
        )
        retained = [claim for claim in claims if claim.artifact_family == family]
    return _soft_copy_sentence_spans(text, retained_claims=retained)


def _read_repair_path(value: Any, path: str) -> tuple[bool, Any]:
    claim_match = re.fullmatch(r"(.+)\[claim_index=(\d+)\]", path)
    if claim_match:
        base_path, raw_index = claim_match.groups()
        found, text = _read_repair_path(value, base_path)
        if not found or not isinstance(text, str):
            return False, None
        spans = _repair_text_spans(value, base_path, text)
        index = int(raw_index)
        return (
            (True, text[spans[index][0] : spans[index][1]])
            if index < len(spans)
            else (False, None)
        )
    tokens = _mutation_path_tokens(path)
    if not tokens:
        return False, None
    current = value
    for key, selector in tokens:
        if not isinstance(current, dict) or key not in current:
            return False, None
        current = current[key]
        if selector is None:
            continue
        if not isinstance(current, list):
            return False, None
        if selector.isdigit():
            index = int(selector)
            if index >= len(current):
                return False, None
        else:
            matches = [
                index
                for index, item in enumerate(current)
                if isinstance(item, dict)
                and selector
                in {
                    _s(item.get(field)).strip()
                    for field in (
                        "id",
                        "insight_id",
                        "key_figure_id",
                        "claim_id",
                        "evidence_id",
                    )
                }
            ]
            if len(matches) != 1:
                return False, None
            index = matches[0]
        current = current[index]
    return True, current


def _write_repair_operations(
    value: Dict[str, Any], operations: Sequence[RepairPatchOperation]
) -> bool:
    """Resolve all claim offsets against the same unmodified family state."""
    claim_edits: Dict[str, List[tuple[int, int, str]]] = {}
    original_texts: Dict[str, str] = {}
    original_spans: Dict[str, Any] = {}
    direct_paths = {operation.path for operation in operations}
    for operation in operations:
        match = re.fullmatch(r"(.+)\[claim_index=(\d+)\]", operation.path)
        if not match:
            continue
        base_path, raw_index = match.groups()
        if base_path in direct_paths or not isinstance(operation.value, str):
            return False
        found, text = _read_repair_path(value, base_path)
        if not found or not isinstance(text, str):
            return False
        if base_path not in original_spans:
            original_spans[base_path] = _repair_text_spans(value, base_path, text)
        spans = original_spans[base_path]
        index = int(raw_index)
        if index >= len(spans):
            return False
        start, end = spans[index][:2]
        replacement = (
            operation.value.strip()
            if base_path in _REPAIR_SOFT_COPY_PATHS
            and value.get("soft_copy_claim_provenance")
            else _preserve_soft_copy_claim_boundary(text, index, operation.value)
        )
        original_texts[base_path] = text
        edits = claim_edits.setdefault(base_path, [])
        if any(
            start < other_end and other_start < end
            for other_start, other_end, _ in edits
        ):
            return False
        edits.append((start, end, replacement))
    for base_path, edits in claim_edits.items():
        text = original_texts[base_path]
        for start, end, replacement in sorted(edits, reverse=True):
            text = text[:start] + replacement + text[end:]
        _write_mutation_path(value, base_path, text)
    for operation in operations:
        if re.fullmatch(r"(.+)\[claim_index=(\d+)\]", operation.path):
            continue
        if not _write_repair_path(value, operation.path, operation.value):
            return False
    return True


def _write_repair_path(value: Dict[str, Any], path: str, replacement: Any) -> bool:
    claim_match = re.fullmatch(r"(.+)\[claim_index=(\d+)\]", path)
    if claim_match:
        base_path, raw_index = claim_match.groups()
        found, text = _read_repair_path(value, base_path)
        if not found or not isinstance(text, str) or not isinstance(replacement, str):
            return False
        spans = _repair_text_spans(value, base_path, text)
        index = int(raw_index)
        if index >= len(spans):
            return False
        start, end = spans[index][:2]
        replacement = (
            replacement.strip()
            if base_path in _REPAIR_SOFT_COPY_PATHS
            and value.get("soft_copy_claim_provenance")
            else _preserve_soft_copy_claim_boundary(text, index, replacement)
        )
        _write_mutation_path(value, base_path, text[:start] + replacement + text[end:])
        return True
    found, _ = _read_repair_path(value, path)
    if not found:
        return False
    _write_mutation_path(value, path, replacement)
    return True


def _preserve_soft_copy_claim_boundary(text: str, index: int, replacement: str) -> str:
    """Keep a repaired claim separate from its untouched following sentence."""

    spans = _soft_copy_sentence_spans(text)
    if index >= len(spans):
        return replacement.strip()
    _, end, original_sentence = spans[index]
    normalized = replacement.strip()
    if not text[end:].strip() or not normalized or normalized[-1] in ".!?":
        return normalized
    original_terminal = original_sentence.rstrip()[-1:]
    return normalized + (original_terminal if original_terminal in ".!?" else ".")


def _verified_authority_evidence_aliases(
    state: _RegenerationState,
) -> Dict[str, str]:
    """Resolve discovery-era evidence aliases to one admitted fact binding."""

    canonical_by_fact: Dict[str, set[str]] = {}
    for pack in state.visual_authority_evidence_packs.values():
        if not isinstance(pack, dict):
            continue
        entries = pack.get("findings")
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            fact_id = _s(entry.get("verified_fact_id")).strip()
            evidence_id = _s(entry.get("id")).strip()
            if fact_id and evidence_id:
                canonical_by_fact.setdefault(fact_id, set()).add(evidence_id)

    aliases: Dict[str, set[str]] = {}
    for fact in state.visual_authority_facts:
        if not isinstance(fact, dict):
            continue
        fact_id = _s(fact.get("fact_id")).strip()
        canonical_ids = canonical_by_fact.get(fact_id, set())
        if not fact_id or len(canonical_ids) != 1:
            continue
        canonical_id = next(iter(canonical_ids))
        provenance = fact.get("provenance")
        discovery_ids = (
            provenance.get("discovery_evidence_ids")
            if isinstance(provenance, dict)
            else []
        )
        aliases.setdefault(fact_id.casefold(), set()).add(canonical_id)
        if isinstance(discovery_ids, list):
            for discovery_id in discovery_ids:
                alias = _s(discovery_id).strip()
                if alias:
                    aliases.setdefault(alias.casefold(), set()).add(canonical_id)
    return {
        alias: next(iter(canonical_ids))
        for alias, canonical_ids in aliases.items()
        if len(canonical_ids) == 1
    }


def _normalize_state_evidence_ids(execution: _RegenerationHandlerExecution) -> None:
    normalize_artifact_evidence_ids(
        summary=execution.state.summary,
        insights_candidates=execution.state.insights_candidates,
        insights_final=execution.state.insights_final,
        quotes_final=execution.state.quotes_final,
        doc_map=execution.runtime.safe_doc_map,
        evidence_packs=execution.runtime.safe_evidence,
        editorial_plan=execution.state.editorial_plan,
        soft_copy_claim_provenance=execution.state.existing_soft_copy_claim_provenance,
        context_anchors=(
            _verified_authority_evidence_aliases(execution.state)
            if execution.state.visual_authority_digest
            else None
        ),
    )


def _record_soft_copy_claim_bindings(
    execution: _RegenerationHandlerExecution,
    *,
    artifact_family: str,
    namespace: str,
    result: Dict[str, Any],
    repaired_claim: _SoftCopyClaimRepair | None = None,
    repaired_text: str = "",
) -> None:
    decision = result.get("_repair_decision")
    bindings = result.get("_soft_copy_claim_bindings")
    declared_bindings = (
        [dict(item) for item in bindings if isinstance(item, dict)]
        if isinstance(bindings, list)
        else []
    )
    if repaired_claim is not None:
        normalized_repaired = _normalized_soft_copy_text(repaired_text)
        if not isinstance(decision, RepairDecision):
            raise _repair_decision_error(execution, "repair_decision_missing")
        declared_bindings = (
            _repair_claim_bindings(
                text=repaired_text,
                classification=repaired_claim.claim.classification,
                evidence_ids=decision.evidence_ids_used,
                allow_unbound_editorial=(result.get("_editorial_only_repair") is True),
                declared_atomic=True,
            )
            or []
        )
        if not declared_bindings:
            raise _repair_decision_error(
                execution, "repaired_claim_binding_not_deterministic"
            )
        repaired_claim_id = (
            f"soft_copy:{artifact_family}:"
            f"{soft_copy_sentence_hash(normalized_repaired)[:16]}"
        )
        if repaired_claim_id == repaired_claim.claim.claim_id:
            return
        if repaired_claim_id != repaired_claim.claim.claim_id:
            _rebuild_soft_copy_repair_selection(
                execution=execution,
                artifact_family=artifact_family,
                original_claim=repaired_claim.claim,
                repaired_claim_id=repaired_claim_id,
                selected_evidence_ids=decision.evidence_ids_used,
            )
            execution.state.replaced_soft_copy_claim_ids.setdefault(
                artifact_family, []
            ).append(repaired_claim.claim.claim_id)
            execution.state.soft_copy_repair_texts.setdefault(
                artifact_family, []
            ).append(repaired_text)
            execution.state.soft_copy_repair_lineage[
                f"{artifact_family}:{repaired_claim_id}"
            ] = repaired_claim.claim.claim_id
            execution.state.selected_evidence_ids.extend(decision.evidence_ids_used)
    if repaired_claim is not None:
        execution.state.soft_copy_claim_bindings.setdefault(artifact_family, []).extend(
            declared_bindings
        )
    else:
        if not isinstance(decision, RepairDecision):
            raise _repair_decision_error(execution, "repair_decision_missing")
        public_output = result.get(artifact_family)
        public_text = soft_copy_public_text(artifact_family, public_output)
        if artifact_family == "linkedin_post":
            public_text = strip_linkedin_inline_reference_ids(public_text)
        try:
            existing_claims = soft_copy_claim_provenance_from_payload(
                execution.state.existing_soft_copy_claim_provenance
            )
        except AppError as exc:
            raise _repair_decision_error(
                execution, "retained_claim_provenance_invalid"
            ) from exc
        family_claims = [
            claim
            for claim in existing_claims
            if claim.artifact_family == artifact_family
        ]
        family_bindings = _deterministic_family_soft_copy_bindings(
            artifact_family=artifact_family,
            text=public_text,
            selected_evidence_ids=decision.evidence_ids_used,
            existing_claims=family_claims,
        )
        if family_bindings is None:
            raise _repair_decision_error(
                execution, "family_claim_binding_not_deterministic"
            )
        public_hashes = {
            soft_copy_sentence_hash(sentence)
            for sentence in soft_copy_material_sentences(public_text)
        }
        retained_hashes = {
            claim.text_hash
            for claim in family_claims
            if claim.text_hash in public_hashes
        }
        repaired_hashes = {
            soft_copy_sentence_hash(binding["claim"]) for binding in family_bindings
        }
        if public_hashes != retained_hashes | repaired_hashes:
            raise _repair_decision_error(
                execution, "family_claim_binding_coverage_incomplete"
            )
        before_output = _current_repair_artifacts(execution.state).get(artifact_family)
        before_text = soft_copy_public_text(artifact_family, before_output)
        if artifact_family == "linkedin_post":
            before_text = strip_linkedin_inline_reference_ids(before_text)
        before_sentences = soft_copy_material_sentences(before_text)
        after_sentences = soft_copy_material_sentences(public_text)
        for code, old_start, old_end, new_start, new_end in SequenceMatcher(
            a=before_sentences, b=after_sentences, autojunk=False
        ).get_opcodes():
            if code == "equal" or old_end - old_start != 1 or new_end - new_start != 1:
                continue
            old_hash = soft_copy_sentence_hash(before_sentences[old_start])
            predecessors = [
                claim for claim in family_claims if claim.text_hash == old_hash
            ]
            new_hash = soft_copy_sentence_hash(after_sentences[new_start])
            if len(predecessors) == 1 and new_hash in repaired_hashes:
                repaired_claim_id = f"soft_copy:{artifact_family}:{new_hash[:16]}"
                execution.state.soft_copy_repair_lineage[
                    f"{artifact_family}:{repaired_claim_id}"
                ] = predecessors[0].claim_id
        stale_claim_ids = [
            claim.claim_id
            for claim in family_claims
            if claim.text_hash not in public_hashes
        ]
        if not public_text:
            _mark_soft_copy_family_replaced(execution, artifact_family)
        else:
            replaced_ids = execution.state.replaced_soft_copy_claim_ids.setdefault(
                artifact_family, []
            )
            replaced_ids.extend(
                claim_id for claim_id in stale_claim_ids if claim_id not in replaced_ids
            )
            if family_bindings:
                execution.state.soft_copy_claim_bindings.setdefault(
                    artifact_family, []
                ).extend(family_bindings)
                execution.state.soft_copy_repair_texts.setdefault(
                    artifact_family, []
                ).extend(binding["claim"] for binding in family_bindings)
                execution.state.selected_evidence_ids.extend(decision.evidence_ids_used)
    execution.state.soft_copy_prompt_identities[artifact_family] = dict(
        execution.state.prompt_identities.get(namespace) or {}
    )
    execution.state.soft_copy_generation_attempts[artifact_family] = max(
        1, int(result.get("_soft_copy_generation_attempt") or 1)
    )


def _mark_soft_copy_family_replaced(
    execution: _RegenerationHandlerExecution, artifact_family: str
) -> None:
    """Retire every prior provenance claim when a family is replaced or removed."""
    if artifact_family not in execution.state.replaced_soft_copy_families:
        execution.state.replaced_soft_copy_families.append(artifact_family)


def _normalized_soft_copy_text(value: object) -> str:
    return " ".join(str(value or "").split())


def _valid_claim_replacement(
    *,
    classification: str,
    text: str,
    evidence_ids: Sequence[str],
    allow_unbound_editorial: bool = False,
    declared_atomic: bool = False,
) -> bool:
    """Validate the classification and evidence for a claim-scoped reply."""

    return (
        _repair_claim_bindings(
            text=text,
            classification=classification,
            evidence_ids=evidence_ids,
            allow_unbound_editorial=allow_unbound_editorial,
            declared_atomic=declared_atomic,
        )
        is not None
    )


def _repair_claim_bindings(
    *,
    classification: str,
    text: str,
    evidence_ids: Sequence[str],
    allow_unbound_editorial: bool = False,
    declared_atomic: bool = False,
) -> List[Dict[str, Any]] | None:
    """Build one semantic binding from retained identity and selected IDs."""

    normalized_text = _normalized_soft_copy_text(text)
    sentences = soft_copy_material_sentences(normalized_text)
    normalized_classification = normalize_claim_classification(classification)
    persisted_classification = {
        "factual_claim": "factual",
        "analyst_interpretation": "interpretive",
        "prescriptive_recommendation": "recommendation",
    }.get(normalized_classification, "")
    if (
        not normalized_text
        or (
            not declared_atomic
            and (len(sentences) != 1 or sentences[0] != normalized_text)
        )
        or not persisted_classification
    ):
        return None
    selected_ids = _unique_strings(evidence_ids)
    if normalized_classification == "factual_claim" and not selected_ids:
        return None
    if (
        normalized_classification in _EDITORIAL_ONLY_CLASSIFICATIONS
        and not selected_ids
        and not allow_unbound_editorial
    ):
        return None
    return [
        {
            "claim": normalized_text,
            "classification": persisted_classification,
            "evidence_ids": selected_ids,
        }
    ]


def _deterministic_family_soft_copy_bindings(
    *,
    artifact_family: str,
    text: str,
    selected_evidence_ids: Sequence[str],
    existing_claims: Sequence[SoftCopyClaimProvenance],
) -> List[Dict[str, Any]] | None:
    """Bind changed family sentences while leaving exact retained claims alone."""

    claims_by_hash: Dict[str, List[SoftCopyClaimProvenance]] = {}
    for claim in existing_claims:
        if claim.artifact_family == artifact_family:
            claims_by_hash.setdefault(claim.text_hash, []).append(claim)
    bindings: List[Dict[str, Any]] = []
    seen_hashes: set[str] = set()
    for sentence in soft_copy_material_sentences(_normalized_soft_copy_text(text)):
        text_hash = soft_copy_sentence_hash(sentence)
        if text_hash in seen_hashes:
            continue
        seen_hashes.add(text_hash)
        retained = claims_by_hash.get(text_hash, [])
        if len(retained) == 1:
            continue
        if retained:
            return None
        sentence_bindings = _repair_claim_bindings(
            classification="factual",
            text=sentence,
            evidence_ids=selected_evidence_ids,
        )
        if sentence_bindings is None:
            return None
        bindings.extend(sentence_bindings)
    return bindings


def _rebuild_soft_copy_repair_selection(
    *,
    execution: _RegenerationHandlerExecution,
    artifact_family: str,
    original_claim: SoftCopyClaimProvenance,
    repaired_claim_id: str,
    selected_evidence_ids: Sequence[str],
) -> None:
    """Bind the private repair selection to the deterministic claim record."""

    key = f"{artifact_family}:{original_claim.claim_id}"
    selection = execution.state.soft_copy_evidence_selections.get(key)
    if not valid_soft_copy_evidence_selection(
        key, selection, require_selected_evidence_entries=True
    ):
        raise _repair_decision_error(execution, "repair_selection_missing_or_invalid")
    assert isinstance(selection, dict)
    selected_ids = _unique_strings(selected_evidence_ids)
    editorial_only_selection = selection.get("strategy") == "editorial_only"
    if original_claim.classification == "factual" and not selected_ids:
        raise _repair_decision_error(execution, "factual_repair_evidence_missing")
    if (
        original_claim.classification in {"interpretive", "recommendation"}
        and not selected_ids
        and not editorial_only_selection
    ):
        raise _repair_decision_error(
            execution, "editorial_repair_evidence_selection_invalid"
        )
    entries_by_id: Dict[str, List[Dict[str, Any]]] = {}
    for entry in selection.get("selected_evidence_entries", []):
        if not isinstance(entry, dict):
            continue
        evidence_id = _entry_evidence_id(entry)
        if evidence_id:
            entries_by_id.setdefault(evidence_id.casefold(), []).append(entry)
    selected_entries: List[Dict[str, Any]] = []
    for evidence_id in selected_ids:
        matches = entries_by_id.get(evidence_id.casefold(), [])
        if len(matches) != 1:
            raise _repair_decision_error(
                execution, "evidence_not_retained_or_quarantined"
            )
        selected_entries.append(deepcopy(matches[0]))
    rebuilt = deepcopy(selection)
    rebuilt["selected_evidence_ids"] = selected_ids
    rebuilt["selected_evidence_entries"] = selected_entries
    rebuilt.pop("repaired_claim_id", None)
    hash_payload = {
        field: value for field, value in rebuilt.items() if field != "package_sha256"
    }
    rebuilt["package_sha256"] = _canonical_evidence_hash(hash_payload)
    rebuilt["repaired_claim_id"] = repaired_claim_id
    if not valid_soft_copy_evidence_selection(
        key, rebuilt, require_selected_evidence_entries=True
    ):
        raise _repair_decision_error(execution, "repair_selection_rebuild_invalid")
    execution.state.soft_copy_evidence_selections[key] = rebuilt


def _soft_copy_sentence_spans(
    text: str, *, retained_claims=None
) -> List[tuple[int, int, str]]:
    """Return byte-preserving spans on the canonical provenance sentence grid."""
    sentences = resolve_soft_copy_public_text_partition(
        text=text, retained_claims=retained_claims
    )
    spans: List[tuple[int, int, str]] = []
    cursor = 0
    for sentence in sentences:
        pattern = r"\s+".join(re.escape(token) for token in sentence.split())
        match = re.search(pattern, text[cursor:])
        if match is None:
            return []
        span_start = cursor + match.start()
        span_end = cursor + match.end()
        candidate = text[span_start:span_end]
        spans.append((span_start, span_end, candidate))
        cursor = span_end
    return spans


# Keep one model decision per claim while supporting the largest retained
# multi-claim failure fixture (six distinct claims) without family rewrites.
MAX_SOFT_COPY_CLAIM_REPAIRS = 6


def _soft_copy_claim_repairs(
    execution: _RegenerationHandlerExecution,
    *,
    artifact_family: str,
    text: str,
    issues: List[RegenerationIssue] | None = None,
    summary_claim_map_targets: List[tuple[int, Dict[str, Any], List[RegenerationIssue]]]
    | None = None,
) -> List[_SoftCopyClaimRepair] | None:
    """Resolve every distinct, unambiguous failed sentence in one soft family."""

    target_issues = issues if issues is not None else execution.target.issues
    if not target_issues or not text:
        return None
    try:
        claims = soft_copy_claim_provenance_from_payload(
            execution.state.working_soft_copy_claim_provenance
            if execution.state.working_soft_copy_claim_provenance is not None
            else execution.state.existing_soft_copy_claim_provenance
        )
    except AppError:
        return None
    claims_by_hash: Dict[str, List[SoftCopyClaimProvenance]] = {}
    claims_by_id: Dict[str, List[SoftCopyClaimProvenance]] = {}
    for claim in claims:
        if claim.artifact_family == artifact_family:
            claims_by_hash.setdefault(claim.text_hash, []).append(claim)
            claims_by_id.setdefault(claim.claim_id, []).append(claim)
    candidates: List[_SoftCopyClaimRepair] = []
    try:
        sentence_spans = _soft_copy_sentence_spans(
            text,
            retained_claims=[c for c in claims if c.artifact_family == artifact_family],
        )
    except AppError:
        return None
    for start, end, sentence in sentence_spans:
        matched_claims = claims_by_hash.get(soft_copy_sentence_hash(sentence))
        if matched_claims is None or len(matched_claims) != 1:
            if artifact_family != "summary" or not summary_claim_map_targets:
                return None
            continue
        candidates.append(
            _SoftCopyClaimRepair(
                artifact_family=artifact_family,
                claim=matched_claims[0],
                text=sentence,
                start=start,
                end=end,
                issue=target_issues[0],
            )
        )
    if not candidates and not summary_claim_map_targets:
        return None

    def uniquely_matched(
        values: List[_SoftCopyClaimRepair],
    ) -> _SoftCopyClaimRepair | None:
        return values[0] if len(values) == 1 else None

    resolved: List[_SoftCopyClaimRepair] = []
    for issue in target_issues:
        entity_id = str(issue.entity_id or "").strip()
        matched = (
            uniquely_matched(
                [
                    candidate
                    for candidate in candidates
                    if entity_id == candidate.claim.claim_id
                ]
            )
            if entity_id
            else None
        )
        if matched is None and entity_id:
            matched = uniquely_matched(
                [
                    candidate
                    for candidate in candidates
                    if entity_id == candidate.claim.text_hash
                ]
            )
        if matched is None:
            attributed = str(issue.affected_section or "").split(":", 1)
            attributed_text = (
                _normalized_soft_copy_text(attributed[1])
                if len(attributed) == 2
                else ""
            )
            message = str(issue.message or "")
            matched = uniquely_matched(
                [
                    candidate
                    for candidate in candidates
                    if (
                        attributed_text
                        and attributed_text
                        == _normalized_soft_copy_text(candidate.text)
                    )
                    or candidate.text in message
                ]
            )
        if matched is None:
            issue_evidence_ids = {
                str(evidence_id).strip().casefold()
                for evidence_id in issue.evidence_ids
                if str(evidence_id).strip()
            }
            matched = uniquely_matched(
                [
                    candidate
                    for candidate in candidates
                    if issue_evidence_ids
                    and issue_evidence_ids.intersection(
                        evidence_id.casefold()
                        for evidence_id in candidate.claim.evidence_ids
                    )
                ]
            )
        if (
            matched is None
            and artifact_family == "summary"
            and summary_claim_map_targets
            and entity_id
        ):
            linked_targets = [
                (claim, map_issues)
                for _index, claim, map_issues in summary_claim_map_targets
                if any(
                    _s(map_issue.entity_id).strip() == entity_id
                    for map_issue in map_issues
                )
            ]
            stale_claims = claims_by_id.get(entity_id, [])
            if len(linked_targets) == 1 and len(stale_claims) == 1:
                mapped_text = _normalized_soft_copy_text(
                    linked_targets[0][0].get("claim")
                )
                matching_spans = [
                    span
                    for span in sentence_spans
                    if _normalized_soft_copy_text(span[2]) == mapped_text
                ]
                if mapped_text and len(matching_spans) == 1:
                    start, end, sentence = matching_spans[0]
                    current_hash = soft_copy_sentence_hash(sentence)
                    if stale_claims[0].text_hash != current_hash:
                        matched = _SoftCopyClaimRepair(
                            artifact_family=artifact_family,
                            claim=stale_claims[0],
                            text=sentence,
                            start=start,
                            end=end,
                            issue=issue,
                            issues=(issue,),
                        )
        if matched is None:
            return None
        prior_index = next(
            (
                index
                for index, prior in enumerate(resolved)
                if prior.claim.claim_id == matched.claim.claim_id
            ),
            None,
        )
        if prior_index is not None:
            prior = resolved[prior_index]
            resolved[prior_index] = replace(prior, issues=prior.issues + (issue,))
            continue
        resolved.append(
            _SoftCopyClaimRepair(
                artifact_family=matched.artifact_family,
                claim=matched.claim,
                text=matched.text,
                start=matched.start,
                end=matched.end,
                issue=issue,
                issues=(issue,),
            )
        )
    return resolved if len(resolved) <= MAX_SOFT_COPY_CLAIM_REPAIRS else None


def _claim_has_repair_support(
    grounding_package: Dict[str, Any],
) -> bool:
    """A scoped repair proceeds only with its selected retained support."""

    return bool(
        grounding_package.get("relevant_evidence")
        or grounding_package.get("editorial_only_repair") is True
    )


def _uses_safe_removal(execution: _RegenerationHandlerExecution) -> bool:
    """A rejected strategy never earns another unsupported paraphrase."""

    return execution.target.repair_action in {"REMOVE_CLAIM", "ABSTAIN"}


def _has_soft_copy_claim_leaf_target(
    execution: _RegenerationHandlerExecution,
) -> bool:
    return any(
        re.fullmatch(r".+\[claim_index=\d+\]", path)
        for path in execution.target.allowed_paths
    )


def _replace_soft_copy_claim(
    text: str, repair: _SoftCopyClaimRepair, replacement: str
) -> str:
    return f"{text[: repair.start]}{replacement.strip()}{text[repair.end :]}"


def _remove_soft_copy_claim(text: str, repair: _SoftCopyClaimRepair) -> str:
    """Delete only the failed span and one adjacent separator when needed."""

    if repair.end < len(text):
        separator = re.match(r"\s+", text[repair.end :])
        end = repair.end + (len(separator.group(0)) if separator else 0)
        return f"{text[: repair.start]}{text[end:]}"
    prefix = text[: repair.start]
    return prefix.rstrip()


def _mark_soft_copy_claim_removed(
    execution: _RegenerationHandlerExecution, repair: _SoftCopyClaimRepair
) -> None:
    removed_ids = execution.state.replaced_soft_copy_claim_ids.setdefault(
        repair.artifact_family, []
    )
    if repair.claim.claim_id not in removed_ids:
        removed_ids.append(repair.claim.claim_id)


def _reconstruct_soft_copy_claims(
    text: str,
    repairs: List[_SoftCopyClaimRepair],
    replacements: Dict[str, str | None],
) -> str:
    """Apply original offsets right-to-left, preserving every untouched byte."""

    reconstructed = text
    for repair in sorted(repairs, key=lambda item: item.start, reverse=True):
        replacement = replacements.get(repair.claim.claim_id)
        reconstructed = (
            _remove_soft_copy_claim(reconstructed, repair)
            if replacement is None
            else _replace_soft_copy_claim(reconstructed, repair, replacement)
        )
    return reconstructed


def _summary_claim_repairs(
    execution: _RegenerationHandlerExecution,
    *,
    issues: List[RegenerationIssue] | None = None,
    summary_claim_map_targets: List[tuple[int, Dict[str, Any], List[RegenerationIssue]]]
    | None = None,
) -> Dict[str, List[_SoftCopyClaimRepair]] | None:
    """Resolve summary-field claims, requiring sentence identity for removal."""

    fields = ("tldr", "card_tldr_compact", "executive_summary")
    grouped: Dict[str, List[RegenerationIssue]] = {}
    target_issues = (
        _summary_repair_issues(execution.target) if issues is None else issues
    )
    if _uses_safe_removal(execution) and target_issues:
        # Family-level quality findings can share a field target with an exact
        # copy finding. They cannot identify a sentence to delete; leave them
        # for the candidate's full validation gate instead of guessing here.
        try:
            retained_claims = soft_copy_claim_provenance_from_payload(
                execution.state.existing_soft_copy_claim_provenance
            )
        except AppError:
            return None
        retained_ids = {
            claim.claim_id
            for claim in retained_claims
            if claim.artifact_family == "summary"
        }
        retained_hashes = {
            claim.text_hash
            for claim in retained_claims
            if claim.artifact_family == "summary"
        }
        target_issues = [
            issue
            for issue in target_issues
            if str(issue.entity_id or "").strip() in retained_ids
            or str(issue.entity_id or "").strip() in retained_hashes
        ]
        if not target_issues:
            return None
    resolved: Dict[str, List[_SoftCopyClaimRepair]] = {}
    try:
        retained_claims = soft_copy_claim_provenance_from_payload(
            execution.state.existing_soft_copy_claim_provenance
        )
    except AppError:
        retained_claims = []
    for issue in target_issues:
        entity_id = str(issue.entity_id or "").strip()
        matching_claims = [
            claim
            for claim in retained_claims
            if claim.artifact_family == "summary"
            and entity_id in {claim.claim_id, claim.text_hash}
        ]
        exact_matches = 0
        if len(matching_claims) == 1:
            claim = matching_claims[0]
            for path in execution.target.allowed_paths:
                path_match = re.fullmatch(
                    r"summary\.(tldr|card_tldr_compact|executive_summary)"
                    r"\[claim_index=(\d+)\]",
                    path,
                )
                if not path_match:
                    continue
                field, raw_index = path_match.groups()
                try:
                    spans = _soft_copy_sentence_spans(
                        _s(execution.state.summary.get(field)),
                        retained_claims=[
                            c for c in retained_claims if c.artifact_family == "summary"
                        ],
                    )
                except AppError:
                    return None
                index = int(raw_index)
                if index >= len(spans):
                    continue
                start, end, sentence = spans[index]
                sentence_hash = soft_copy_sentence_hash(sentence)
                if sentence_hash != claim.text_hash:
                    continue
                field_repairs = resolved.setdefault(field, [])
                prior = next(
                    (
                        position
                        for position, repair in enumerate(field_repairs)
                        if repair.claim.claim_id == claim.claim_id
                        and repair.start == start
                        and repair.end == end
                    ),
                    None,
                )
                if prior is not None:
                    existing = field_repairs[prior]
                    field_repairs[prior] = replace(
                        existing, issues=existing.issues + (issue,)
                    )
                else:
                    field_repairs.append(
                        _SoftCopyClaimRepair(
                            artifact_family="summary",
                            claim=claim,
                            text=sentence,
                            start=start,
                            end=end,
                            issue=issue,
                            issues=(issue,),
                        )
                    )
                exact_matches += 1
        if exact_matches:
            continue
        if matching_claims and _has_soft_copy_claim_leaf_target(execution):
            return None
        affected = str(issue.affected_section or "").casefold()
        field = next(
            (
                candidate
                for candidate in fields
                if affected in {candidate, f"summary.{candidate}"}
            ),
            "",
        )
        if not field:
            return None
        grouped.setdefault(field, []).append(issue)
    exact_claim_ids = {
        repair.claim.claim_id for repairs in resolved.values() for repair in repairs
    }
    claim_ids: set[str] = set()
    for field, issues in grouped.items():
        repairs = _soft_copy_claim_repairs(
            execution,
            artifact_family="summary",
            text=_s(execution.state.summary.get(field)),
            issues=issues,
            summary_claim_map_targets=summary_claim_map_targets,
        )
        if repairs is None:
            return None
        if not _uses_safe_removal(execution) and any(
            repair.claim.claim_id in claim_ids
            and repair.claim.claim_id not in exact_claim_ids
            for repair in repairs
        ):
            return None
        claim_ids.update(repair.claim.claim_id for repair in repairs)
        resolved.setdefault(field, []).extend(repairs)
    return resolved


def _expand_summary_repairs_to_duplicate_fields(
    execution: _RegenerationHandlerExecution,
    repairs_by_field: Dict[str, List[_SoftCopyClaimRepair]],
) -> Dict[str, List[_SoftCopyClaimRepair]]:
    """Remove every public occurrence of a failed summary claim identity."""

    if not _uses_safe_removal(execution) or not any(
        str(repair.issue.rule_id or "").strip().casefold() == "grounding"
        for repairs in repairs_by_field.values()
        for repair in repairs
    ):
        return repairs_by_field
    fields = ("tldr", "card_tldr_compact", "executive_summary")
    expanded = {field: list(repairs) for field, repairs in repairs_by_field.items()}
    retained_claims = [
        claim
        for claim in soft_copy_claim_provenance_from_payload(
            execution.state.existing_soft_copy_claim_provenance
        )
        if claim.artifact_family == "summary"
    ]
    for repairs in repairs_by_field.values():
        for repair in repairs:
            for summary_field in fields:
                text = _s(execution.state.summary.get(summary_field))
                if _normalized_soft_copy_text(
                    repair.text
                ) not in _normalized_soft_copy_text(text):
                    continue
                matching = [
                    (start, end, sentence)
                    for start, end, sentence in _soft_copy_sentence_spans(
                        text, retained_claims=retained_claims
                    )
                    if soft_copy_sentence_hash(sentence) == repair.claim.text_hash
                ]
                if not matching:
                    continue
                existing = expanded.setdefault(summary_field, [])
                for start, end, sentence in matching:
                    index = next(
                        index
                        for index, span in enumerate(
                            _soft_copy_sentence_spans(
                                text, retained_claims=retained_claims
                            )
                        )
                        if span[:2] == (start, end)
                    )
                    if (
                        f"summary.{summary_field}[claim_index={index}]"
                        not in execution.target.allowed_paths
                    ):
                        raise _repair_decision_error(
                            execution, "repair_scope_partition_invalid"
                        )
                    if any(
                        item.claim.claim_id == repair.claim.claim_id
                        and item.start == start
                        and item.end == end
                        for item in existing
                    ):
                        continue
                    existing.append(
                        replace(repair, text=sentence, start=start, end=end)
                    )
    return expanded


def _retained_summary_claim_replacement(
    execution: _RegenerationHandlerExecution,
    *,
    field: str,
    excluded_claim_ids: set[str],
) -> tuple[str, str] | None:
    """Reuse one already retained, source-bound summary claim for an empty card."""

    claims = execution.state.summary.get("claim_evidence_map")
    try:
        provenance = soft_copy_claim_provenance_from_payload(
            execution.state.existing_soft_copy_claim_provenance
        )
    except AppError:
        return None
    span_index = artifact_evidence_span_index(
        doc_map=execution.runtime.safe_doc_map,
        evidence_packs=execution.runtime.safe_evidence,
    )
    provenance_by_hash: Dict[str, List[SoftCopyClaimProvenance]] = {}
    for retained in provenance:
        if retained.artifact_family == "summary":
            provenance_by_hash.setdefault(retained.text_hash, []).append(retained)
    word_limit = 18 if field == "card_tldr_compact" else 45
    candidates: list[tuple[str, str, list[int] | None]] = []
    if isinstance(claims, list):
        for mapped_claim in claims:
            if not isinstance(mapped_claim, dict):
                continue
            candidates.append(
                (
                    _normalized_soft_copy_text(mapped_claim.get("claim")),
                    _s(mapped_claim.get("evidence_id")).strip(),
                    [
                        int(page)
                        for page in mapped_claim.get("pages", [])
                        if isinstance(page, int) and page > 0
                    ]
                    if isinstance(mapped_claim.get("pages"), list)
                    else [],
                )
            )
    for summary_field in ("tldr", "card_tldr_compact", "executive_summary"):
        for sentence in soft_copy_material_sentences(
            _s(execution.state.summary.get(summary_field))
        ):
            candidates.append((_normalized_soft_copy_text(sentence), "", None))

    for sentence, evidence_id, mapped_pages in candidates:
        sentences = soft_copy_material_sentences(sentence)
        if (
            not sentence
            or len(sentences) != 1
            or sentences[0] != sentence
            or len(sentence.split()) > word_limit
        ):
            continue
        text_hash = soft_copy_sentence_hash(sentence)
        matching = [
            retained
            for retained in provenance_by_hash.get(text_hash, [])
            if retained.claim_id not in excluded_claim_ids
            and retained.classification == "factual"
            and retained.evidence_ids
            and (not evidence_id or evidence_id in retained.evidence_ids)
        ]
        if len(matching) != 1:
            continue
        retained = matching[0]
        canonical_spans = [
            span
            for retained_evidence_id in retained.evidence_ids
            for span in span_index.get(retained_evidence_id.casefold(), [])
        ]
        if not canonical_spans:
            continue
        expected_spans = tuple(
            dict(span)
            for retained_evidence_id in retained.evidence_ids
            for span in span_index.get(retained_evidence_id.casefold(), [])
        )
        if retained.source_spans != expected_spans:
            continue
        expected_pages = list(
            dict.fromkeys(
                int(span["page"])
                for span in canonical_spans
                if isinstance(span.get("page"), int) and span["page"] > 0
            )
        )
        if (
            mapped_pages is not None
            and expected_pages
            and mapped_pages != expected_pages
        ):
            continue
        return sentence, retained.claim_id
    return None


def _summary_claim_map_targets(
    execution: _RegenerationHandlerExecution,
    *,
    issues: List[RegenerationIssue] | None = None,
) -> List[tuple[int, Dict[str, Any], List[RegenerationIssue]]] | None:
    """Resolve every failed claim-map issue to one stable summary item."""

    claims = execution.state.summary.get("claim_evidence_map")
    target_issues = (
        _summary_repair_issues(execution.target) if issues is None else issues
    )
    baseline_summary = execution.runtime.request.current_artifacts.get("summary")
    baseline_claims = (
        baseline_summary.get("claim_evidence_map")
        if isinstance(baseline_summary, dict)
        else None
    )
    baseline_targets = _summary_claim_map_targets_for_claims(
        baseline_claims, target_issues
    )
    if (
        baseline_targets is None
        or not isinstance(baseline_claims, list)
        or not isinstance(claims, list)
    ):
        return None
    resolved = []
    for _index, baseline_claim, claim_issues in baseline_targets:
        stable_id = _s(baseline_claim.get("id") or baseline_claim.get("claim_id"))
        if stable_id:
            matches = [
                index
                for index, claim in enumerate(claims)
                if isinstance(claim, dict)
                and _s(claim.get("id") or claim.get("claim_id")) == stable_id
            ]
        else:
            # Position-only identities belong to the original list. Match the
            # exact original row after earlier removals, never its shifted index.
            if baseline_claims.count(baseline_claim) != 1:
                return None
            matches = [
                index for index, claim in enumerate(claims) if claim == baseline_claim
            ]
        if len(matches) != 1:
            return None
        index = matches[0]
        resolved.append((index, claims[index], claim_issues))
    return sorted(resolved, key=lambda item: item[0])


def _summary_claim_map_targets_for_claims(
    claims: Any,
    target_issues: List[RegenerationIssue],
) -> List[tuple[int, Dict[str, Any], List[RegenerationIssue]]] | None:
    """Resolve claim-map issues to stable rows without an execution context."""

    if not isinstance(claims, list) or not target_issues:
        return None
    grouped: Dict[int, List[RegenerationIssue]] = {}
    for issue in target_issues:
        identity = ""
        entity_match = re.fullmatch(r"summary_claim:(.+)", _s(issue.entity_id).strip())
        affected_match = re.match(
            r"^summary\.claim_evidence_map:([^.:]+)",
            _s(issue.affected_section).strip(),
        )
        index_match = re.match(
            r"^summary(?:\.)?\.?(?:claim_evidence_map)\[(\d+)\]",
            _s(issue.affected_section).strip(),
        )
        if entity_match:
            identity = entity_match.group(1)
        elif affected_match:
            identity = affected_match.group(1)
        elif index_match:
            identity = str(int(index_match.group(1)) + 1)
        if not identity:
            return None
        matches = [
            index
            for index, claim in enumerate(claims)
            if isinstance(claim, dict)
            and identity
            in {
                _s(claim.get("id")).strip(),
                _s(claim.get("claim_id")).strip(),
                str(index + 1),
            }
        ]
        if len(matches) != 1:
            return None
        grouped.setdefault(matches[0], []).append(issue)
    return [(index, claims[index], issues) for index, issues in sorted(grouped.items())]


def _summary_repair_issues(target: RegenerationTarget) -> List[RegenerationIssue]:
    """Keep summary repair claims inside the planner's blocking scope."""

    blocking_issues = [
        issue
        for issue in target.issues
        if str(issue.severity or "").strip().lower() == "error"
    ]
    return blocking_issues or list(target.issues)


def _regenerate_summary_claim_map_items(
    execution: _RegenerationHandlerExecution,
    targets: List[tuple[int, Dict[str, Any], List[RegenerationIssue]]],
    namespace: str,
) -> None:
    claims = execution.state.summary.get("claim_evidence_map") or []
    if _uses_safe_removal(execution):
        _remove_summary_claim_map_targets(execution.state.summary, targets)
        execution.state.regenerated_sections.append("summary")
        return
    # Work from the highest original index down so an explicit removal cannot
    # shift the identity of a later target.  Stable IDs remain authoritative;
    # descending order is the minimal protection for legacy index-only map
    # entries that are otherwise uniquely resolved by the planner.
    for index, claim, issues in sorted(targets, key=lambda item: item[0], reverse=True):
        grounding_package = _summary_claim_map_grounding_package(
            claim=claim,
            issues=issues,
            grounding_package=execution.grounding_package,
        )
        if not grounding_package.get("evidence_ids"):
            _record_claim_execution(
                execution,
                target=execution.target,
                action="ABSTAIN",
                strategy="claim_support_unavailable",
            )
            continue
        result = _render_regeneration_model(
            execution=execution,
            namespace=namespace,
            ctx=execution.target_ctx,
            variables={
                **execution.runtime.base_vars,
                "attempt_index": execution.runtime.request.attempt_index,
                "target_section": execution.target.target_section,
                "current_section_json": _dump_json({"claim_evidence_map": [claim]}),
                "claim_repair_scope_json": _dump_json(
                    {
                        "mode": "claim_map_item",
                        "claim_id": _s(
                            claim.get("id") or claim.get("claim_id") or index + 1
                        ),
                        "fields_to_change": ["claim"],
                        "preserve_sibling_claims": True,
                    }
                ),
                "failure_reasons_json": _issues_json(issues),
                "fix_checklist_json": _fix_checklist_json(execution.target),
                "grounding_package_json": _dump_json(grounding_package),
                "editorial_plan_json": _dump_json(execution.state.editorial_plan),
            },
        )
        claim_action = _s(result.get("_claim_repair_action")).strip()
        if claim_action == "abstain":
            continue
        if claim_action == "remove":
            claims.pop(index)
            continue
        if claim_action == "replace":
            repaired_text = _s(result.get("_claim_repair_replacement_text")).strip()
        else:
            repaired_summary = result.get("summary")
            repaired_items = (
                repaired_summary.get("claim_evidence_map")
                if isinstance(repaired_summary, dict)
                else None
            )
            if not isinstance(repaired_items, list) or not repaired_items:
                raise AppError(
                    code="regeneration_target_item_unresolved",
                    message="Targeted summary claim repair returned no claim item.",
                    retryable=False,
                    context={"report_id": execution.runtime.request.report_id},
                )
            stable_id = _s(claim.get("id") or claim.get("claim_id")).strip()
            if stable_id:
                matching = [
                    item
                    for item in repaired_items
                    if isinstance(item, dict)
                    and _s(item.get("id") or item.get("claim_id")).strip() == stable_id
                ]
            elif (
                len(repaired_items) == len(claims)
                and 0 <= index < len(repaired_items)
                and isinstance(repaired_items[index], dict)
            ):
                matching = [repaired_items[index]]
            else:
                matching = []
            if len(matching) != 1:
                raise AppError(
                    code="regeneration_target_item_unresolved",
                    message="Targeted summary claim repair returned an ambiguous item.",
                    retryable=False,
                    context={"report_id": execution.runtime.request.report_id},
                )
            repaired_text = _s(matching[0].get("claim")).strip()
        if not repaired_text:
            raise AppError(
                code="regeneration_target_item_unresolved",
                message="Targeted summary claim repair returned an empty claim.",
                retryable=False,
                context={"report_id": execution.runtime.request.report_id},
            )
        decision = result.get("_repair_decision")
        if not isinstance(decision, RepairDecision) or not _valid_claim_replacement(
            classification=_s(claim.get("classification") or "factual"),
            text=repaired_text,
            evidence_ids=decision.evidence_ids_used,
            allow_unbound_editorial=(result.get("_editorial_only_repair") is True),
        ):
            _replace_rejected_claim_decision(
                execution,
                proposed_decision=decision,
                strategy="claim_proposal_rejected",
            )
            continue
        if repaired_text == _s(claim.get("claim")).strip():
            # Preserve the no-op candidate so the validation orchestrator can
            # reject this strategy and advance its bounded ladder to rebinding
            # or safe removal. Raising here bypasses those planner-owned paths.
            continue
        claims[index] = {**claim, "claim": repaired_text}
    execution.state.regenerated_sections.append("summary")
    execution.state.prompt_namespaces.append(namespace)


def _summary_claim_map_grounding_package(
    *,
    claim: Dict[str, Any],
    issues: List[RegenerationIssue],
    grounding_package: Dict[str, Any],
) -> Dict[str, Any]:
    """Limit a claim-map repair to the source bindings on that exact row."""

    claim_evidence_id_values: list[Any] = []
    raw_claim_evidence_ids = claim.get("evidence_ids")
    if isinstance(raw_claim_evidence_ids, list):
        claim_evidence_id_values.extend(raw_claim_evidence_ids)
    claim_evidence_id_values.append(claim.get("evidence_id"))
    for span in claim.get("source_spans") or claim.get("evidence_spans") or []:
        if isinstance(span, dict):
            claim_evidence_id_values.append(span.get("evidence_id"))
    for issue in issues:
        claim_evidence_id_values.extend(issue.evidence_ids)
    claim_evidence_ids = _unique_strings(claim_evidence_id_values)
    allowed_ids = {
        _normalized_evidence_id(evidence_id)
        for evidence_id in claim_evidence_ids
        if _normalized_evidence_id(evidence_id)
    }
    relevant_evidence = [
        entry
        for entry in grounding_package.get("relevant_evidence", [])
        if isinstance(entry, dict)
        and _normalized_evidence_id(_entry_evidence_id(entry)) in allowed_ids
    ]
    evidence_ids = _unique_strings(
        _entry_evidence_id(entry) for entry in relevant_evidence
    )
    issue_pages = _unique_ints(page for issue in issues for page in issue.pages)
    return {
        "current_section": {"claim_evidence_map": [deepcopy(claim)]},
        "relevant_evidence": relevant_evidence,
        # Query windows are target-wide; exact claim bindings are the only
        # admissible evidence for this atomic map-row repair.
        "evidence_windows": [],
        "evidence_ids": evidence_ids,
        "quarantined_evidence_ids": _unique_strings(
            evidence_id
            for issue in issues
            for evidence_id in issue.excluded_evidence_ids
        ),
        "pages": issue_pages,
    }


def _remove_summary_claim_map_targets(
    summary: Dict[str, Any],
    targets: List[tuple[int, Dict[str, Any], List[RegenerationIssue]]],
) -> None:
    claims = summary.get("claim_evidence_map")
    if not isinstance(claims, list):
        return
    removed = {index for index, _claim, _issues in targets}
    summary["claim_evidence_map"] = [
        claim for index, claim in enumerate(claims) if index not in removed
    ]


def _handle_summary_regeneration(execution: _RegenerationHandlerExecution) -> None:
    namespace = execution.handler.prompt_namespaces[0]
    original_summary = deepcopy(execution.state.summary)
    if _uses_safe_removal(execution):
        repair_issues = _summary_repair_issues(execution.target)
        claim_map_issues = [
            issue
            for issue in repair_issues
            if re.match(
                r"^summary\.claim_evidence_map(?:[:\[])",
                _s(issue.affected_section).strip(),
            )
        ]
        copy_issues = [
            issue for issue in repair_issues if issue not in claim_map_issues
        ]
        if not repair_issues:
            _raise_summary_safe_removal_target_unresolved(execution)
        claim_map_targets = (
            _summary_claim_map_targets(execution, issues=claim_map_issues)
            if claim_map_issues
            else []
        )
        scoped_repairs = _summary_claim_repairs(
            execution,
            issues=copy_issues,
            summary_claim_map_targets=claim_map_targets or [],
        )
        if scoped_repairs is not None:
            scoped_repairs = _expand_summary_repairs_to_duplicate_fields(
                execution, scoped_repairs
            )
        if claim_map_targets is None or scoped_repairs is None:
            _raise_summary_safe_removal_target_unresolved(execution)
        if claim_map_targets:
            _remove_summary_claim_map_targets(
                execution.state.summary, claim_map_targets
            )
        if not scoped_repairs:
            execution.state.regenerated_sections.append("summary")
            return
    else:
        claim_map_targets = _summary_claim_map_targets(execution)
        if claim_map_targets is not None:
            if _repair_public_copy_for_summary_map_target(execution, claim_map_targets):
                return
            _regenerate_summary_claim_map_items(execution, claim_map_targets, namespace)
            return
        scoped_repairs = _summary_claim_repairs(execution)
    if scoped_repairs is not None:
        removed_summary_claim_ids: set[str] = set()
        failed_summary_claim_ids = {
            repair.claim.claim_id
            for repairs in scoped_repairs.values()
            for repair in repairs
        }
        used_retained_replacement_ids: set[str] = set()
        shared_claim_replacements: Dict[str, str | None] = {}
        for field, repairs in scoped_repairs.items():
            prior_field_text = _s(execution.state.summary.get(field))
            replacements: Dict[str, str | None] = {}
            for repair in repairs:
                if repair.claim.claim_id in replacements:
                    continue
                if repair.claim.claim_id in shared_claim_replacements:
                    replacements[repair.claim.claim_id] = shared_claim_replacements[
                        repair.claim.claim_id
                    ]
                    continue
                if _uses_safe_removal(execution):
                    replacements[repair.claim.claim_id] = None
                    shared_claim_replacements[repair.claim.claim_id] = None
                    _mark_soft_copy_claim_removed(execution, repair)
                    continue
                claim_grounding = _claim_scoped_grounding_package(execution, repair)
                if not _claim_has_repair_support(claim_grounding):
                    _record_claim_execution(
                        execution,
                        target=execution.target,
                        action="ABSTAIN",
                        strategy="claim_support_unavailable",
                    )
                    replacements[repair.claim.claim_id] = repair.text
                    shared_claim_replacements[repair.claim.claim_id] = repair.text
                    continue
                selected_evidence_ids = set(claim_grounding["evidence_ids"])
                result = _render_regeneration_model(
                    execution=execution,
                    namespace=namespace,
                    ctx=execution.target_ctx,
                    variables={
                        **execution.runtime.base_vars,
                        "attempt_index": execution.runtime.request.attempt_index,
                        "target_section": execution.target.target_section,
                        "current_section_json": _dump_json(execution.state.summary),
                        "claim_repair_scope_json": _dump_json(
                            {
                                "mode": "claim",
                                "field": field,
                                "failed_claim": repair.text,
                                "preserve_sibling_claims": True,
                            }
                        ),
                        "failure_reasons_json": _issues_json(repair.issues),
                        "fix_checklist_json": _fix_checklist_json(execution.target),
                        "grounding_package_json": _dump_json(claim_grounding),
                        "editorial_plan_json": _dump_json(
                            _claim_scoped_editorial_plan(
                                execution.state.editorial_plan, selected_evidence_ids
                            )
                        ),
                    },
                )
                repaired_summary = result.get("summary")
                claim_action = _s(result.get("_claim_repair_action")).strip()
                repaired_text = (
                    _s(result.get("_claim_repair_replacement_text"))
                    if claim_action == "replace"
                    else (
                        _s(repaired_summary.get(field))
                        if isinstance(repaired_summary, dict)
                        else ""
                    )
                )
                if claim_action == "abstain":
                    replacement = repair.text
                    replacements[repair.claim.claim_id] = replacement
                    shared_claim_replacements[repair.claim.claim_id] = replacement
                    continue
                if claim_action == "remove":
                    replacements[repair.claim.claim_id] = None
                    shared_claim_replacements[repair.claim.claim_id] = None
                    _mark_soft_copy_claim_removed(execution, repair)
                    continue
                decision = result.get("_repair_decision")
                if not isinstance(
                    decision, RepairDecision
                ) or not _valid_claim_replacement(
                    classification=repair.claim.classification,
                    text=repaired_text,
                    evidence_ids=decision.evidence_ids_used,
                    allow_unbound_editorial=(
                        result.get("_editorial_only_repair") is True
                    ),
                    declared_atomic=True,
                ):
                    _replace_rejected_claim_decision(
                        execution,
                        proposed_decision=decision,
                        strategy="claim_proposal_rejected",
                    )
                    replacements[repair.claim.claim_id] = repair.text
                    shared_claim_replacements[repair.claim.claim_id] = repair.text
                    continue
                _record_soft_copy_claim_bindings(
                    execution,
                    artifact_family="summary",
                    namespace=namespace,
                    result=result,
                    repaired_claim=repair,
                    repaired_text=repaired_text,
                )
                replacements[repair.claim.claim_id] = repaired_text
                shared_claim_replacements[repair.claim.claim_id] = repaired_text
            reconstructed = _reconstruct_soft_copy_claims(
                _s(execution.state.summary.get(field)), repairs, replacements
            )
            if not reconstructed.strip() and field in {
                "tldr",
                "card_tldr_compact",
            }:
                retained_replacement = _retained_summary_claim_replacement(
                    execution,
                    field=field,
                    excluded_claim_ids=(
                        failed_summary_claim_ids | used_retained_replacement_ids
                    ),
                )
                if retained_replacement is None:
                    raise AppError(
                        code="summary_safe_removal_no_supported_replacement",
                        message=(
                            "Summary safe removal would empty a required field and "
                            "no retained source-bound claim can replace it."
                        ),
                        retryable=False,
                        context={
                            "report_id": execution.runtime.request.report_id,
                            "field": f"summary.{field}",
                        },
                    )
                replacement, replacement_claim_id = retained_replacement
                used_retained_replacement_ids.add(replacement_claim_id)
                replacements[repairs[-1].claim.claim_id] = replacement
                reconstructed = _reconstruct_soft_copy_claims(
                    _s(execution.state.summary.get(field)), repairs, replacements
                )
            execution.state.summary[field] = reconstructed
            removed_summary_claim_ids.update(
                claim_id
                for claim_id, replacement in replacements.items()
                if replacement is None
            )
            if reconstructed != prior_field_text:
                mutation_path = f"summary.{field}"
                if mutation_path not in execution.state.deterministic_mutation_paths:
                    execution.state.deterministic_mutation_paths.append(mutation_path)
        summary_map = execution.state.summary.get("claim_evidence_map")
        if isinstance(summary_map, list):
            for path in execution.target.allowed_paths:
                match = re.fullmatch(
                    r"(summary\.claim_evidence_map\[[^\]]+\])\.claim", path
                )
                if not match:
                    continue
                index = _summary_claim_map_item_index(
                    original_family=execution.state.summary, full_path=match.group(1)
                )
                if index is None or index >= len(summary_map):
                    continue
                row = summary_map[index]
                if not isinstance(row, dict):
                    continue
                row_hash = soft_copy_sentence_hash(row.get("claim"))
                matching = [
                    repair
                    for repairs in scoped_repairs.values()
                    for repair in repairs
                    if repair.claim.text_hash == row_hash
                    and set(repair.claim.evidence_ids)
                    == _summary_claim_map_evidence_ids(row)
                ]
                claim_ids = {repair.claim.claim_id for repair in matching}
                if len(claim_ids) != 1:
                    continue
                map_replacement = shared_claim_replacements.get(next(iter(claim_ids)))
                if not map_replacement:
                    continue
                binding_ids = [
                    set(_unique_strings(binding.get("evidence_ids", [])))
                    for binding in execution.state.soft_copy_claim_bindings.get(
                        "summary", []
                    )
                    if soft_copy_sentence_hash(binding.get("claim"))
                    == soft_copy_sentence_hash(map_replacement)
                ]
                if binding_ids and all(
                    ids == set(matching[0].claim.evidence_ids) for ids in binding_ids
                ):
                    row["claim"] = map_replacement
        _retire_removed_summary_claim_map_rows(
            execution=execution,
            repaired_summary=execution.state.summary,
            original_summary=original_summary,
            removed_claim_ids=sorted(removed_summary_claim_ids),
        )
        execution.state.regenerated_sections.append("summary")
        execution.state.prompt_namespaces.append(namespace)
        return
    if _uses_safe_removal(execution):
        _raise_summary_safe_removal_target_unresolved(execution)
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json(execution.state.summary),
            "claim_repair_scope_json": _dump_json({"mode": "family"}),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
            "editorial_plan_json": _dump_json(execution.state.editorial_plan),
        },
    )
    decision = result.get("_repair_decision")
    if isinstance(decision, RepairDecision):
        result = {
            **result,
            "summary": _apply_repair_decision_patch(
                current_artifacts=_current_repair_artifacts(execution.state),
                decision=decision,
            )["summary"],
        }
    if not _record_atomic_summary_claim_bindings(
        execution, namespace=namespace, result=result
    ):
        _record_soft_copy_claim_bindings(
            execution,
            artifact_family="summary",
            namespace=namespace,
            result=result,
        )
    execution.state.summary = normalize_artifact_summary(result.get("summary"))
    execution.state.regenerated_sections.append("summary")
    execution.state.prompt_namespaces.append(namespace)


def _repair_public_copy_for_summary_map_target(
    execution: _RegenerationHandlerExecution,
    targets: List[tuple[int, Dict[str, Any], List[RegenerationIssue]]],
) -> bool:
    """Repair the retained public claim before updating its matching map row."""

    public_paths = [
        path
        for path in execution.target.allowed_paths
        if re.fullmatch(
            r"summary\.(?:tldr|card_tldr_compact|executive_summary)"
            r"\[claim_index=\d+\]",
            path,
        )
    ]
    if not public_paths:
        return False
    if len(targets) != 1:
        raise _repair_decision_error(
            execution, "atomic_repair_target_unresolved_or_ambiguous"
        )
    index, map_claim, issues = targets[0]
    original_text = _normalized_soft_copy_text(map_claim.get("claim"))
    map_evidence_ids = _summary_claim_map_evidence_ids(map_claim)
    retained = [
        claim
        for claim in soft_copy_claim_provenance_from_payload(
            execution.state.existing_soft_copy_claim_provenance
        )
        if claim.artifact_family == "summary"
        and claim.text_hash == soft_copy_sentence_hash(original_text)
        and map_evidence_ids
        and map_evidence_ids.issubset(set(claim.evidence_ids))
    ]
    if not original_text or len(retained) != 1:
        raise _repair_decision_error(
            execution, "atomic_repair_target_unresolved_or_ambiguous"
        )
    current = _current_repair_artifacts(execution.state)
    for path in public_paths:
        found, value = _read_repair_path(current, path)
        if not found or _normalized_soft_copy_text(value) != original_text:
            raise _repair_decision_error(
                execution, "atomic_repair_target_unresolved_or_ambiguous"
            )

    public_issues = [
        replace(issue, entity_id=retained[0].claim_id, affected_section=public_paths[0])
        for issue in issues
    ]
    public_target = replace(
        execution.target, issues=public_issues, allowed_paths=public_paths
    )
    _handle_summary_regeneration(replace(execution, target=public_target))
    replacement_ids = [
        key.split(":", 1)[1]
        for key, predecessor in execution.state.soft_copy_repair_lineage.items()
        if key.startswith("summary:") and predecessor == retained[0].claim_id
    ]
    if not replacement_ids:
        return True
    bindings = [
        binding
        for binding in execution.state.soft_copy_claim_bindings.get("summary", [])
        if f"soft_copy:summary:{soft_copy_sentence_hash(binding.get('claim'))[:16]}"
        in replacement_ids
    ]
    if len(bindings) != 1 or set(bindings[0].get("evidence_ids") or []) != set(
        retained[0].evidence_ids
    ):
        raise _repair_decision_error(execution, "repair_selection_rebuild_invalid")
    map_claims = execution.state.summary.get("claim_evidence_map")
    if not isinstance(map_claims, list) or index >= len(map_claims):
        raise _repair_decision_error(
            execution, "atomic_repair_target_unresolved_or_ambiguous"
        )
    map_claims[index] = {**map_claim, "claim": bindings[0]["claim"]}
    map_paths = [
        path
        for path in execution.target.allowed_paths
        if path.startswith("summary.claim_evidence_map[")
        and _summary_claim_map_item_index(
            original_family=execution.state.summary, full_path=path
        )
        == index
    ]
    if len(map_paths) != 1:
        raise _repair_decision_error(
            execution, "atomic_repair_target_unresolved_or_ambiguous"
        )
    execution.state.deterministic_mutation_paths.append(map_paths[0])
    return True


def _raise_summary_safe_removal_target_unresolved(
    execution: _RegenerationHandlerExecution,
) -> None:
    raise AppError(
        code="summary_safe_removal_target_unresolved",
        message=(
            "Summary safe removal could not resolve the exact retained claim "
            "authorized by the regeneration plan."
        ),
        retryable=False,
        context={
            "report_id": execution.runtime.request.report_id,
            "allowed_path_count": len(execution.target.allowed_paths),
        },
    )


def _record_atomic_summary_claim_bindings(
    execution: _RegenerationHandlerExecution,
    *,
    namespace: str,
    result: Dict[str, Any],
) -> bool:
    """Rebuild changed summary bindings from retained identity and selected IDs."""

    decision = result.get("_repair_decision")
    repaired_summary = result.get("summary")
    if not isinstance(decision, RepairDecision) or not isinstance(
        repaired_summary, dict
    ):
        return False
    patch_operations = [
        operation
        for operation in decision.minimal_patch
        if re.fullmatch(
            r"summary\.(?:tldr|card_tldr_compact|executive_summary)"
            r"(?:\[claim_index=\d+\])?",
            operation.path,
        )
        and isinstance(operation.value, str)
    ]
    if not patch_operations:
        return False
    current_artifacts = _current_repair_artifacts(execution.state)
    public_sentences = set(
        soft_copy_material_sentences(soft_copy_public_text("summary", repaired_summary))
    )
    retained_claims = soft_copy_claim_provenance_from_payload(
        execution.state.working_soft_copy_claim_provenance
        if execution.state.working_soft_copy_claim_provenance is not None
        else execution.state.existing_soft_copy_claim_provenance
    )
    # Hashes in the retained contract are over normalized sentence text. Derive
    # the live hashes and retire only prior claims no longer present anywhere in
    # the public summary family.
    public_hashes = {soft_copy_sentence_hash(sentence) for sentence in public_sentences}
    retained_by_hash: Dict[str, List[SoftCopyClaimProvenance]] = {}
    for claim in retained_claims:
        if claim.artifact_family == "summary":
            retained_by_hash.setdefault(claim.text_hash, []).append(claim)
    repaired_bindings: List[Dict[str, Any]] = []
    repaired_lineage: Dict[str, str] = {}
    for operation in patch_operations:
        found, previous = _read_repair_path(current_artifacts, operation.path)
        if not found or not isinstance(previous, str):
            return False
        before_sentences = soft_copy_material_sentences(previous)
        after_sentences = soft_copy_material_sentences(operation.value)
        matcher = SequenceMatcher(a=before_sentences, b=after_sentences, autojunk=False)
        for code, old_start, old_end, new_start, new_end in matcher.get_opcodes():
            if code == "equal" or new_start == new_end:
                continue
            old_sentences = before_sentences[old_start:old_end]
            new_sentences = after_sentences[new_start:new_end]
            for new_text in new_sentences:
                repaired_hash = soft_copy_sentence_hash(new_text)
                existing_matches = retained_by_hash.get(repaired_hash, [])
                if len(existing_matches) == 1:
                    continue
                if existing_matches or not decision.evidence_ids_used:
                    return False
                bindings = _repair_claim_bindings(
                    text=new_text,
                    classification="factual",
                    evidence_ids=decision.evidence_ids_used,
                )
                if bindings is None:
                    return False
                repaired_bindings.extend(bindings)
                if len(old_sentences) == 1 and len(new_sentences) == 1:
                    old_hash = soft_copy_sentence_hash(old_sentences[0])
                    predecessors = retained_by_hash.get(old_hash, [])
                    if len(predecessors) == 1:
                        repaired_claim_id = f"soft_copy:summary:{repaired_hash[:16]}"
                        repaired_lineage[f"summary:{repaired_claim_id}"] = predecessors[
                            0
                        ].claim_id

    stale_claim_ids = [
        claim.claim_id
        for claim in retained_claims
        if claim.artifact_family == "summary" and claim.text_hash not in public_hashes
    ]
    _retire_removed_summary_claim_map_rows(
        execution=execution,
        repaired_summary=repaired_summary,
        original_summary=current_artifacts.get("summary", {}),
        removed_claim_ids=stale_claim_ids,
        additional_bindings=repaired_bindings,
    )
    retained_hashes = {
        claim.text_hash
        for claim in retained_claims
        if claim.artifact_family == "summary" and claim.text_hash in public_hashes
    }
    repaired_hashes = {
        soft_copy_sentence_hash(binding["claim"]) for binding in repaired_bindings
    }
    if public_hashes != retained_hashes | repaired_hashes:
        return False
    replaced_claim_ids = execution.state.replaced_soft_copy_claim_ids.setdefault(
        "summary", []
    )
    replaced_claim_ids.extend(
        claim_id for claim_id in stale_claim_ids if claim_id not in replaced_claim_ids
    )
    stale_hashes = {
        claim.text_hash
        for claim in retained_claims
        if claim.claim_id in stale_claim_ids
    }
    if stale_hashes:
        execution.state.soft_copy_claim_bindings["summary"] = [
            binding
            for binding in execution.state.soft_copy_claim_bindings.get("summary", [])
            if soft_copy_sentence_hash(binding.get("claim")) not in stale_hashes
        ]
    execution.state.soft_copy_claim_bindings.setdefault("summary", []).extend(
        repaired_bindings
    )
    execution.state.soft_copy_repair_lineage.update(repaired_lineage)
    execution.state.soft_copy_prompt_identities["summary"] = dict(
        execution.state.prompt_identities.get(namespace) or {}
    )
    execution.state.soft_copy_generation_attempts["summary"] = max(
        1, int(result.get("_soft_copy_generation_attempt") or 1)
    )
    execution.state.soft_copy_repair_texts.setdefault("summary", []).extend(
        binding["claim"] for binding in repaired_bindings
    )
    return True


def _summary_claim_map_evidence_ids(claim: Dict[str, Any]) -> set[str]:
    """Read direct evidence identities from one retained summary-map row."""

    evidence_ids = {
        _s(claim.get("evidence_id")).strip()
        if isinstance(claim.get("evidence_id"), str)
        else ""
    }
    raw_ids = claim.get("evidence_ids")
    if isinstance(raw_ids, list):
        evidence_ids.update(
            _s(value).strip() for value in raw_ids if isinstance(value, str)
        )
    for span_key in ("evidence_spans", "source_spans"):
        spans = claim.get(span_key)
        if isinstance(spans, list):
            evidence_ids.update(
                _s(span.get("evidence_id")).strip()
                for span in spans
                if isinstance(span, dict) and isinstance(span.get("evidence_id"), str)
            )
    evidence_ids.discard("")
    return evidence_ids


def _retire_removed_summary_claim_map_rows(
    *,
    execution: _RegenerationHandlerExecution,
    repaired_summary: Dict[str, Any],
    original_summary: Dict[str, Any],
    removed_claim_ids: Sequence[str],
    additional_bindings: Sequence[Dict[str, Any]] = (),
) -> None:
    """Remove only a unique evidence-map row bound to removed public copy."""

    removed_ids = set(removed_claim_ids)
    summary_map = repaired_summary.get("claim_evidence_map")
    original_map = original_summary.get("claim_evidence_map")
    if (
        not removed_ids
        or not isinstance(summary_map, list)
        or not isinstance(original_map, list)
    ):
        return
    retained_claims = soft_copy_claim_provenance_from_payload(
        execution.state.existing_soft_copy_claim_provenance
    )
    removed_claims = [
        claim
        for claim in retained_claims
        if claim.artifact_family == "summary"
        and claim.claim_id in removed_ids
        and claim.evidence_ids
    ]
    public_text = soft_copy_public_text("summary", repaired_summary)
    public_hashes = {
        soft_copy_sentence_hash(sentence)
        for sentence in soft_copy_material_sentences(public_text)
    }
    public_claims = [
        claim
        for claim in retained_claims
        if claim.artifact_family == "summary"
        and claim.text_hash in public_hashes
        and claim.claim_id not in removed_ids
    ]
    active_evidence_bindings = {
        tuple(sorted(set(claim.evidence_ids)))
        for claim in public_claims
        if claim.evidence_ids
    }
    active_evidence_bindings.update(
        tuple(sorted(set(_unique_strings(binding.get("evidence_ids", [])))))
        for binding in [
            *execution.state.soft_copy_claim_bindings.get("summary", []),
            *additional_bindings,
        ]
        if binding.get("evidence_ids")
    )
    remove_indexes: set[int] = set()
    for removed_claim in removed_claims:
        evidence_ids = set(removed_claim.evidence_ids)
        if (
            sum(
                1
                for claim in retained_claims
                if claim.artifact_family == "summary"
                and set(claim.evidence_ids) == evidence_ids
            )
            != 1
        ):
            continue
        matching_indexes = [
            index
            for index, raw in enumerate(summary_map)
            if index < len(original_map)
            and raw == original_map[index]
            and isinstance(raw, dict)
            and _summary_claim_map_evidence_ids(raw) == evidence_ids
            and soft_copy_sentence_hash(_s(raw.get("claim"))) not in public_hashes
        ]
        if len(matching_indexes) != 1:
            continue
        map_index = matching_indexes[0]
        map_claim_hash = soft_copy_sentence_hash(summary_map[map_index].get("claim"))
        if any(
            set(claim.evidence_ids) == evidence_ids or claim.text_hash == map_claim_hash
            for claim in public_claims
        ) or any(
            evidence_ids.issubset(binding) for binding in active_evidence_bindings
        ):
            continue
        remove_indexes.add(map_index)
    if remove_indexes:
        repaired_summary["claim_evidence_map"] = [
            raw for index, raw in enumerate(summary_map) if index not in remove_indexes
        ]
        stable_ids = [
            str(raw.get("id") or raw.get("claim_id") or "").strip()
            if isinstance(raw, dict)
            else ""
            for raw in summary_map
        ]
        stable_ids_are_unique = bool(
            stable_ids and all(stable_ids) and len(stable_ids) == len(set(stable_ids))
        )
        for index in sorted(remove_indexes):
            selector = (
                f"item={stable_ids[index]}" if stable_ids_are_unique else str(index)
            )
            mutation_path = f"summary.claim_evidence_map[{selector}]"
            if mutation_path not in execution.state.deterministic_mutation_paths:
                execution.state.deterministic_mutation_paths.append(mutation_path)


def _handle_topics_regeneration(execution: _RegenerationHandlerExecution) -> None:
    toc_bundle = build_toc_artifacts(doc_map=execution.runtime.safe_doc_map)
    execution.state.toc_entries = normalize_artifact_toc_entries(
        toc_bundle.get("toc_entries")
    )
    execution.state.toc_topics = normalize_artifact_topics(toc_bundle.get("toc_topics"))
    execution.state.topic_briefs = _copy_list(toc_bundle.get("toc_topics_expanded"))
    execution.state.regenerated_sections.extend(
        ["toc_entries", "toc_topics", "toc_topics_expanded"]
    )


def _restore_failed_insight_metrics_deterministically(
    execution: _RegenerationHandlerExecution,
) -> bool:
    """Copy protected insight metric fields from their retained binding.

    Copy only declared metric and scalar evidence leaves from one uniquely
    retained same-stable-ID candidate. Ambiguous identity or missing source
    fields keep the generative path.
    """

    if execution.target.repair_action != "CORRECT_PROTECTED_FACT":
        return False
    retained_by_id: Dict[str, List[Dict[str, Any]]] = {}
    for insight in execution.state.insights_candidates:
        if not isinstance(insight, dict):
            continue
        insight_id = _s(insight.get("id")).strip()
        metric = insight.get("metric")
        if insight_id and isinstance(metric, dict) and _s(metric.get("value")).strip():
            retained_by_id.setdefault(insight_id, []).append(insight)
    corrected_any = False
    requested_paths = {
        (match.group(1), match.group(2))
        for path in execution.target.allowed_paths
        if (
            match := re.fullmatch(
                r"insights_final\[item=([^\]]+)\]\.(metric\.[A-Za-z0-9_]+|evidence_id|evidence)",
                path,
            )
        )
    }
    requested_metric_paths = {
        field_path.removeprefix("metric.")
        for _, field_path in requested_paths
        if field_path.startswith("metric.")
    }
    if not requested_paths or not requested_metric_paths:
        return False
    for issue in execution.target.issues:
        insight_id = failed_insight_id(issue.entity_id, issue.affected_section)
        if not insight_id:
            return False
        target_matches = [
            insight
            for insight in execution.state.insights_final
            if isinstance(insight, dict) and _s(insight.get("id")).strip() == insight_id
        ]
        retained_matches = retained_by_id.get(insight_id, [])
        if len(target_matches) != 1 or len(retained_matches) != 1:
            return False
        target_insight = target_matches[0]
        retained = retained_matches[0]
        allowed_fields = {
            field_path
            for target_id, field_path in requested_paths
            if target_id == insight_id
        }
        current_metric = target_insight.get("metric")
        current_metric = current_metric if isinstance(current_metric, dict) else {}
        retained_metric = retained.get("metric")
        retained_metric = retained_metric if isinstance(retained_metric, dict) else {}
        drifted_fields = {
            field_name
            for field_name in requested_metric_paths
            if f"metric.{field_name}" in allowed_fields
            if field_name in retained_metric
            and current_metric.get(field_name) != retained_metric[field_name]
        }
        changed_bindings = {
            field_name
            for field_name in ("evidence_id", "evidence")
            if field_name in allowed_fields
            and field_name in retained
            and target_insight.get(field_name) != retained[field_name]
        }
        if not drifted_fields and not changed_bindings:
            continue
        if drifted_fields:
            target_insight["metric"] = {
                **current_metric,
                **{
                    field_name: deepcopy(retained_metric[field_name])
                    for field_name in drifted_fields
                },
            }
        for field_name in changed_bindings:
            target_insight[field_name] = deepcopy(retained[field_name])
        evidence_id = _s(retained.get("evidence_id")).strip()
        if "evidence_id" in changed_bindings and evidence_id:
            execution.state.selected_evidence_ids.append(evidence_id)
        corrected_any = True
    if not corrected_any:
        return False
    execution.state.deterministic_repairs.append("canonical_metric_copy")
    execution.state.regenerated_sections.append("insights_final")
    logger.info(
        log_event(
            execution.target_ctx,
            role="generator",
            event="artifact_regeneration_insight_metrics_copied",
            module=logger.name,
            fields={
                "report_id": execution.runtime.request.report_id,
                "model_calls": 0,
            },
        )
    )
    return True


def _handle_insights_bundle_regeneration(
    execution: _RegenerationHandlerExecution,
) -> None:
    _apply_visual_authority_pool(execution.state)
    if _uses_safe_removal(execution):
        if _abstain_failed_insight_implications(execution):
            return
        _remove_failed_insight_with_retained_replacement(execution)
        return
    if _restore_failed_insight_metrics_deterministically(execution):
        return
    if execution.target.repair_action == "CORRECT_PROTECTED_FACT":
        raise AppError(
            code="no_material_repair_available",
            message=(
                "The canonical insight metric has no changed supported leaf to copy."
            ),
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    candidates_namespace, final_namespace = execution.handler.prompt_namespaces
    if _regenerate_one_final_insight(execution, final_namespace):
        return
    prior_final_insights = deepcopy(execution.state.insights_final)
    candidates_ctx = child_context(
        execution.target_ctx, task_id=f"{execution.target_ctx.task_id}:candidates"
    )
    candidates_result = _render_regeneration_model(
        execution=execution,
        namespace=candidates_namespace,
        ctx=candidates_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json(execution.state.insights_candidates),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
            "editorial_plan_json": _dump_json(execution.state.editorial_plan),
        },
    )
    target_count = max(
        REQUIRED_REPORT_PAYLOAD_INSIGHTS,
        len(execution.state.editorial_plan["themes"]),
    )
    regenerated_candidates = normalize_artifact_insights(
        candidates_result.get("insights_candidates"),
        prefix="candidate",
        verified_mode=bool(execution.state.visual_authority_digest),
    )
    execution.state.insights_candidates = _merge_regenerated_insights_by_stable_id(
        current_insights=execution.state.insights_candidates,
        regenerated_insights=regenerated_candidates,
        append_new=not bool(execution.state.visual_authority_candidates),
        preserve_factual_fields=bool(execution.state.visual_authority_digest),
    )
    _apply_visual_authority_pool(
        execution.state,
        restore_insight_ids=_target_insight_ids(
            execution.target, "insights_candidates"
        ),
    )
    execution.state.insights_candidates = select_artifact_insights(
        final_insights=execution.state.insights_candidates,
        candidate_insights=(
            []
            if execution.state.visual_authority_candidates
            else fallback_artifact_insights_from_findings(
                execution.runtime.safe_evidence.get("findings"),
                limit=target_count * 2,
                editorial_plan=execution.state.editorial_plan,
                evidence_fidelity=execution.runtime.safe_evidence.get(
                    "evidence_fidelity"
                ),
                covered_evidence_ids=[
                    _s(item.get("evidence_id"))
                    for item in execution.state.insights_candidates
                    if isinstance(item, dict)
                ],
            )
        ),
        editorial_plan=execution.state.editorial_plan,
        verified_mode=bool(execution.state.visual_authority_digest),
    )
    _apply_visual_authority_pool(
        execution.state,
        restore_insight_ids=_target_insight_ids(
            execution.target, "insights_candidates"
        ),
    )
    eligible_candidate_insights = eligible_final_insight_candidates(
        execution.state.insights_candidates,
        verified_mode=bool(execution.state.visual_authority_digest),
    )
    execution.state.insights_candidates = eligible_candidate_insights
    final_ctx = child_context(
        execution.target_ctx, task_id=f"{execution.target_ctx.task_id}:final"
    )
    final_result = _render_regeneration_model(
        execution=execution,
        namespace=final_namespace,
        ctx=final_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json(execution.state.insights_final),
            "insights_candidates_json": _dump_json(execution.state.insights_candidates),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
            "editorial_plan_json": _dump_json(execution.state.editorial_plan),
            "final_insight_target_count": target_count,
        },
    )
    regenerated_final = _restore_final_insight_evidence_bindings(
        final_insights=normalize_artifact_insights(
            final_result.get("insights_final"),
            prefix="insight",
            verified_mode=bool(execution.state.visual_authority_digest),
        ),
        candidate_insights=eligible_candidate_insights,
        prior_final_insights=[],
    )
    validate_final_insight_candidate_lineage(
        final_insights=regenerated_final,
        candidate_insights=eligible_candidate_insights,
    )
    execution.state.insights_final = _merge_regenerated_insights_by_stable_id(
        current_insights=execution.state.insights_final,
        regenerated_insights=regenerated_final,
    )
    execution.state.insights_final = _restore_missing_final_insight_roster(
        selected_insights=select_artifact_insights(
            final_insights=execution.state.insights_final,
            candidate_insights=eligible_candidate_insights,
            editorial_plan=execution.state.editorial_plan,
            require_final_candidate_lineage=True,
            verified_mode=bool(execution.state.visual_authority_digest),
        ),
        prior_final_insights=prior_final_insights,
        eligible_candidate_insights=eligible_candidate_insights,
        preserve_unknown_metric_fields=bool(execution.state.visual_authority_digest),
    )
    _apply_visual_authority_pool(
        execution.state,
        restore_insight_ids=_target_insight_ids(execution.target, "insights_final"),
    )
    execution.state.regenerated_sections.extend(
        ["insights_candidates", "insights_final"]
    )
    execution.state.prompt_namespaces.extend([candidates_namespace, final_namespace])


def _abstain_failed_insight_implications(
    execution: _RegenerationHandlerExecution,
) -> bool:
    """Clear only validator-rejected implication leaves after repair exhaustion."""

    issues = list(execution.target.issues)
    blocking = [
        issue
        for issue in issues
        if str(issue.severity or "").strip().lower() == "error"
    ]
    if not blocking or any(
        str(issue.rule_id or "").strip().lower() != "grounding"
        or _insight_issue_field(issue.entity_id, issue.affected_section)
        not in {"so_what", "now_what"}
        for issue in issues
    ):
        return False

    allowed_paths = set(execution.target.allowed_paths)
    planned_mutations: dict[str, tuple[Dict[str, Any], str]] = {}
    for issue in blocking:
        insight_id = failed_insight_id(issue.entity_id, issue.affected_section)
        field = _insight_issue_field(issue.entity_id, issue.affected_section)
        if not insight_id or field not in {"so_what", "now_what"}:
            return False
        path_matches = [
            path
            for path in allowed_paths
            if re.fullmatch(
                rf"insights_(?:final|candidates)\[item={re.escape(insight_id)}\]\."
                rf"{re.escape(field)}",
                path,
            )
        ]
        if len(path_matches) != 1:
            return False
        root = path_matches[0].split("[", 1)[0]
        items = getattr(execution.state, root)
        matches = [
            item
            for item in items
            if isinstance(item, dict) and _s(item.get("id")).strip() == insight_id
        ]
        if len(matches) != 1 or not _s(matches[0].get(field)).strip():
            return False
        planned_mutations[path_matches[0]] = (matches[0], field)

    for path, (insight, field) in planned_mutations.items():
        insight[field] = ""
        execution.state.deterministic_mutation_paths.append(path)
    execution.state.deterministic_repairs.append("safe_removal")
    execution.state.regenerated_sections.extend(
        root
        for root in ("insights_candidates", "insights_final")
        if any(path.startswith(f"{root}[") for path in planned_mutations)
    )
    logger.info(
        log_event(
            execution.target_ctx,
            role="generator",
            event="artifact_regeneration_implication_abstained",
            module=logger.name,
            fields={
                "report_id": execution.runtime.request.report_id,
                "field_count": len(planned_mutations),
                "model_calls": 0,
            },
        )
    )
    return True


def _insight_issue_field(entity_id: str, affected_section: str) -> str:
    entity_parts = str(entity_id or "").split(":")
    if len(entity_parts) >= 3 and entity_parts[0] == "insight":
        return ":".join(entity_parts[2:]).strip()
    match = re.match(r"^insights:[^.:]+\.(.+)$", str(affected_section or ""))
    return match.group(1).strip() if match else ""


def _regenerate_one_final_insight(
    execution: _RegenerationHandlerExecution, namespace: str
) -> bool:
    """Regenerate only a uniquely identified final insight and its failed fields."""

    insight_ids = {
        failed_insight_id(issue.entity_id, issue.affected_section)
        for issue in execution.target.issues
    }
    insight_ids.discard("")
    if len(insight_ids) != 1:
        return False
    insight_id = next(iter(insight_ids))
    matches = [
        (index, item)
        for index, item in enumerate(execution.state.insights_final)
        if isinstance(item, dict) and _s(item.get("id")).strip() == insight_id
    ]
    if len(matches) != 1:
        return False
    index, original = matches[0]
    mutable_paths = {
        match.group(1)
        for path in execution.target.allowed_paths
        if (
            match := re.fullmatch(
                rf"insights_final\[(?:item={re.escape(insight_id)}|\d+)\]\.(.+)",
                path,
            )
        )
    }
    if not mutable_paths:
        raise AppError(
            code="no_material_repair_available",
            message="Atomic insight repair has no legal writable leaf.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    candidate = next(
        (
            item
            for item in execution.state.insights_candidates
            if isinstance(item, dict) and _s(item.get("id")).strip() == insight_id
        ),
        None,
    )
    selected_evidence_ids = {
        _s(value).strip()
        for issue in execution.target.issues
        for value in issue.evidence_ids
        if _s(value).strip()
    }
    if execution.target.repair_action == "REBIND_EVIDENCE":
        mutable_paths.update(
            field_name
            for field_name in (
                "evidence_id",
                "evidence_ids",
                "evidence",
                "evidence_spans",
                "pages",
            )
            if f"insights_final[item={insight_id}].{field_name}"
            in execution.target.allowed_paths
        )
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json([original]),
            "insights_candidates_json": _dump_json([candidate] if candidate else []),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(
                {
                    key: value
                    for key, value in execution.grounding_package.items()
                    if key != "current_section"
                }
            ),
            "editorial_plan_json": _dump_json(
                _claim_scoped_editorial_plan(
                    execution.state.editorial_plan, selected_evidence_ids
                )
            ),
            "final_insight_target_count": 1,
        },
    )
    executed_decision = result.get("_repair_decision")
    if (
        isinstance(executed_decision, RepairDecision)
        and executed_decision.repair_action == "ABSTAIN"
    ):
        execution.state.prompt_namespaces.append(namespace)
        return True
    regenerated = normalize_artifact_insights(
        result.get("insights_final"),
        prefix="insight",
        verified_mode=bool(execution.state.visual_authority_digest),
    )
    matching = [
        item for item in regenerated if _s(item.get("id")).strip() == insight_id
    ]
    if not matching and len(regenerated) == 1:
        matching = regenerated
    if len(matching) != 1:
        raise AppError(
            code="regeneration_target_item_unresolved",
            message="Atomic insight regeneration did not return its stable target.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    repaired = deepcopy(original)
    rejected_required_text_patch = False
    for field_path in mutable_paths:
        regenerated_value = _insight_path_value(matching[0], field_path)
        if regenerated_value is not _MISSING_REPAIR_VALUE:
            if (
                field_path == "text"
                and _has_required_insight_text(original.get("text"))
                and not _has_required_insight_text(regenerated_value)
            ):
                rejected_required_text_patch = True
                continue
            _set_insight_path_value(repaired, field_path, deepcopy(regenerated_value))
    repaired["id"] = insight_id
    if execution.target.repair_action == "REBIND_EVIDENCE":
        # A changed scalar primary ID must not inherit a stale prior
        # multi-fact list when the model omits that list from its response.
        # The validated decision's retained-ID selection is the authoritative
        # proposal; the canonical source package below remains authoritative
        # for the actual spans.
        primary_binding_path = f"insights_final[item={insight_id}].evidence_id"
        decision_changes_primary = isinstance(
            executed_decision, RepairDecision
        ) and any(
            operation.path == primary_binding_path
            for operation in executed_decision.minimal_patch
        )
        if decision_changes_primary:
            # A provider patch to the primary binding is checked against its
            # canonical page below; a conflicting decision selection must not
            # be silently preferred over that explicit patch.
            rebound_evidence_ids = _ordered_item_evidence_ids(matching[0])
        else:
            rebound_evidence_ids = (
                list(executed_decision.evidence_ids_used)
                if isinstance(executed_decision, RepairDecision)
                else []
            )
        if not rebound_evidence_ids:
            rebound_evidence_ids = _ordered_item_evidence_ids(matching[0])
        if not rebound_evidence_ids:
            rebound_evidence_ids = _ordered_item_evidence_ids(repaired)
        rebound_evidence_ids = list(dict.fromkeys(rebound_evidence_ids))
        package_evidence_ids = {
            _s(value).strip().casefold()
            for value in execution.grounding_package.get("evidence_ids", [])
            if _s(value).strip()
        }
        quarantined_evidence_ids = {
            _s(value).strip().casefold()
            for value in (
                list(execution.target.quarantined_evidence_ids)
                + list(execution.grounding_package.get("quarantined_evidence_ids", []))
            )
            if _s(value).strip()
        }
        direct_evidence_packs = _page_bound_direct_evidence_packs(
            execution.runtime.safe_evidence,
            include_verified_facts=True,
        )
        canonical_span_index = artifact_evidence_span_index(
            doc_map={},
            evidence_packs=direct_evidence_packs,
        )
        canonical_spans: List[Dict[str, Any]] = []
        for rebound_evidence_id in rebound_evidence_ids:
            eligible_spans = [
                span
                for span in canonical_span_index.get(rebound_evidence_id.casefold(), [])
                if span.get("source_pack")
                in {
                    "findings",
                    "quote_candidates",
                    "verified_facts",
                }
                and isinstance(span.get("page"), int)
                and span["page"] > 0
                and _s(span.get("text")).strip()
            ]
            if not eligible_spans:
                canonical_spans = []
                break
            canonical_spans.extend(eligible_spans)
        if (
            not rebound_evidence_ids
            or any(
                evidence_id.casefold() not in package_evidence_ids
                or evidence_id.casefold() in quarantined_evidence_ids
                for evidence_id in rebound_evidence_ids
            )
            or not canonical_spans
        ):
            if not rebound_evidence_ids:
                reason = "missing_evidence_ids"
            elif any(
                value.casefold() in quarantined_evidence_ids
                for value in rebound_evidence_ids
            ):
                reason = "quarantined_evidence"
            elif any(
                value.casefold() not in package_evidence_ids
                for value in rebound_evidence_ids
            ):
                reason = "evidence_outside_package"
            else:
                reason = "missing_canonical_span"
            raise AppError(
                code="regeneration_evidence_rebind_unresolved",
                message=(
                    "The selected evidence is not an eligible retained direct source "
                    "finding with a canonical page for insight rebinding."
                ),
                retryable=False,
                context={
                    "report_id": execution.runtime.request.report_id,
                    "insight_id": insight_id,
                    "evidence_ids": rebound_evidence_ids,
                    "reason": reason,
                },
            )
        repaired["evidence_id"] = rebound_evidence_ids[0]
        if (
            f"insights_final[item={insight_id}].evidence_ids"
            in execution.target.allowed_paths
        ):
            repaired["evidence_ids"] = list(rebound_evidence_ids)
        canonical_insight = deepcopy(repaired)
        bind_artifact_evidence_spans(
            summary={},
            insights_candidates=[],
            insights_final=[canonical_insight],
            quotes_final=[],
            doc_map={},
            evidence_packs=direct_evidence_packs,
        )
        rebound_spans = canonical_insight.get("evidence_spans")
        rebound_span_ids = {
            _s(span.get("evidence_id")).strip().casefold()
            for span in rebound_spans or []
            if isinstance(span, dict)
        }
        if not all(
            evidence_id.casefold() in rebound_span_ids
            for evidence_id in rebound_evidence_ids
        ):
            raise AppError(
                code="regeneration_evidence_rebind_unresolved",
                message=(
                    "The selected direct evidence could not be bound to a canonical "
                    "source page for insight rebinding."
                ),
                retryable=False,
                context={
                    "report_id": execution.runtime.request.report_id,
                    "insight_id": insight_id,
                    "evidence_ids": rebound_evidence_ids,
                },
            )
        for field_name in (
            "evidence_id",
            "evidence_ids",
            "evidence",
            "pages",
            "evidence_spans",
        ):
            if field_name in {"evidence_id", "evidence_ids"} and (
                f"insights_final[item={insight_id}].{field_name}"
                not in execution.target.allowed_paths
            ):
                continue
            if canonical_insight.get(field_name) == original.get(field_name):
                continue
            repaired[field_name] = deepcopy(canonical_insight.get(field_name))
            if field_name != "evidence_id":
                execution.state.deterministic_mutation_paths.append(
                    f"insights_final[item={insight_id}].{field_name}"
                )
    if execution.state.visual_authority_candidates:
        authoritative = next(
            (
                item
                for item in execution.state.visual_authority_candidates
                if isinstance(item, dict) and _s(item.get("id")).strip() == insight_id
            ),
            None,
        )
        if authoritative is None:
            raise AppError(
                code="visual_authority_regeneration_candidate_missing",
                message="The repaired insight is outside the admitted visual pool.",
                retryable=False,
                context={"report_id": execution.runtime.request.report_id},
            )
        repaired = restore_artifact_insight_factual_fields(
            repaired,
            [authoritative],
            preserve_unknown_metric_fields=bool(
                execution.state.visual_authority_digest
            ),
        )
    if not any(
        _insight_path_value(repaired, field_path)
        != _insight_path_value(original, field_path)
        for field_path in mutable_paths
    ):
        if rejected_required_text_patch:
            logger.info(
                log_event(
                    execution.target_ctx,
                    role="generator",
                    event="artifact_regeneration_insight_repair_rejected",
                    module=logger.name,
                    fields={
                        "report_id": execution.runtime.request.report_id,
                        "insight_id": insight_id,
                        "reason": "required_text_empty",
                        "candidate_unchanged": True,
                    },
                )
            )
            _replace_rejected_claim_decision(
                execution,
                proposed_decision=executed_decision,
                strategy="required_text_empty",
            )
            execution.state.prompt_namespaces.append(namespace)
            return True
        raise AppError(
            code="regeneration_target_item_unchanged",
            message="Atomic insight regeneration did not change its declared field.",
            retryable=False,
            context={
                "report_id": execution.runtime.request.report_id,
                "target_id": insight_id,
                "allowed_paths": sorted(execution.target.allowed_paths),
                "attempted_paths": sorted(mutable_paths),
                "evidence_ids": sorted(
                    {
                        _s(value).strip()
                        for issue in execution.target.issues
                        for value in issue.evidence_ids
                        if _s(value).strip()
                    }
                ),
                "pre_hash": sha256_json(original),
                "post_hash": sha256_json(repaired),
                "rejection_category": "target_item_unchanged_after_restoration",
            },
        )
    execution.state.insights_final[index] = repaired
    execution.state.regenerated_sections.append("insights_final")
    execution.state.prompt_namespaces.append(namespace)
    return True


def _has_required_insight_text(value: Any) -> bool:
    text = _s(value).strip()
    return bool(text) and text.casefold() != "not available from text"


_MISSING_REPAIR_VALUE = object()


def _insight_path_value(insight: Dict[str, Any], path: str) -> Any:
    current: Any = insight
    for segment in path.split("."):
        if not isinstance(current, dict) or segment not in current:
            return _MISSING_REPAIR_VALUE
        current = current[segment]
    return current


def _set_insight_path_value(insight: Dict[str, Any], path: str, value: Any) -> None:
    segments = path.split(".")
    current = insight
    for segment in segments[:-1]:
        child = current.get(segment)
        if not isinstance(child, dict):
            return
        current = child
    current[segments[-1]] = value


def _remove_failed_insight_with_retained_replacement(
    execution: _RegenerationHandlerExecution,
) -> None:
    """Remove one failed stable ID and fill its slot from retained source copy."""

    failed_ids = {
        failed_insight_id(issue.entity_id, issue.affected_section)
        for issue in execution.target.issues
    }
    failed_ids.discard("")
    final_ids = {
        _s(item.get("id")).strip()
        for item in execution.state.insights_final
        if isinstance(item, dict)
    }
    if len(failed_ids) != 1 or not failed_ids <= final_ids:
        raise AppError(
            code="insight_safe_removal_target_unresolved",
            message="Safe removal requires one existing failed final insight ID.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    failed_id = next(iter(failed_ids))
    retained_final = [
        deepcopy(item)
        for item in execution.state.insights_final
        if isinstance(item, dict) and _s(item.get("id")).strip() != failed_id
    ]
    retained_candidates = [
        deepcopy(item)
        for item in execution.state.insights_candidates
        if isinstance(item, dict) and _s(item.get("id")).strip() != failed_id
    ]
    target_count = max(
        REQUIRED_REPORT_PAYLOAD_INSIGHTS,
        len(execution.state.editorial_plan["themes"]),
    )
    evidence_by_id = _retained_evidence_entries_by_id(
        execution.runtime.safe_evidence, execution.runtime.safe_doc_map
    )
    pool = [
        *retained_candidates,
        *fallback_artifact_insights_from_findings(
            execution.runtime.safe_evidence.get("findings"),
            limit=target_count * 2,
            editorial_plan=execution.state.editorial_plan,
            evidence_fidelity=execution.runtime.safe_evidence.get("evidence_fidelity"),
            covered_evidence_ids=[
                _s(item.get("evidence_id"))
                for item in [*retained_final, *retained_candidates]
                if isinstance(item, dict)
            ],
        ),
    ]
    selected = retained_final
    replacement = None
    if len(selected) < target_count:
        retained_quality = evaluate_public_editorial_quality(
            report_id=execution.runtime.request.report_id,
            artifacts={"insights_final": retained_final},
        )
        retained_quality_failures = {
            (
                issue.rule_id,
                issue.public_item_id,
                issue.affected_field,
                issue.explanation,
            )
            for issue in retained_quality.issues
            if issue.affected_artifact == "insights_final"
        }
        occupied_ids = {_s(item.get("id")).strip() for item in selected}
        for candidate in pool:
            candidate_id = _s(candidate.get("id")).strip()
            evidence_id = _normalized_evidence_id(candidate.get("evidence_id"))
            if (
                not candidate_id
                or candidate_id == failed_id
                or candidate_id in occupied_ids
                or not _s(candidate.get("text")).strip()
                or not _s(candidate.get("evidence")).strip()
                or evidence_id not in evidence_by_id
            ):
                continue
            support = evidence_by_id[evidence_id]
            support_pages = set(support.get("pages") or [])
            candidate_pages = set(candidate.get("pages") or [])
            if support_pages and (
                not candidate_pages or not candidate_pages <= support_pages
            ):
                continue
            proposed = select_artifact_insights(
                final_insights=[*retained_final, candidate],
                candidate_insights=[],
                editorial_plan=execution.state.editorial_plan,
            )
            if len(proposed) != target_count or candidate_id not in {
                _s(item.get("id")).strip() for item in proposed
            }:
                continue
            quality = evaluate_public_editorial_quality(
                report_id=execution.runtime.request.report_id,
                artifacts={"insights_final": proposed},
            )
            if any(
                issue.affected_artifact == "insights_final"
                and (
                    issue.rule_id,
                    issue.public_item_id,
                    issue.affected_field,
                    issue.explanation,
                )
                not in retained_quality_failures
                for issue in quality.issues
            ):
                continue
            selected = proposed
            replacement = deepcopy(candidate)
            break
        if replacement is None:
            raise AppError(
                code="insight_safe_removal_no_replacement",
                message=(
                    "No distinct supported retained insight can fill the removed "
                    "final slot."
                ),
                retryable=False,
                context={
                    "report_id": execution.runtime.request.report_id,
                    "insight_id": failed_id,
                },
            )
    retained_candidate_ids = {
        _s(item.get("id")).strip()
        for item in retained_candidates
        if isinstance(item, dict)
    }
    execution.state.removed_insight_ids.add(failed_id)
    execution.state.insights_candidates = retained_candidates
    if replacement is not None and _s(replacement.get("id")).strip() not in {
        _s(item.get("id")).strip() for item in retained_candidates
    }:
        execution.state.insights_candidates.append(replacement)
    execution.state.insights_final = selected
    if replacement is not None:
        replacement_id = _s(replacement.get("id")).strip()
        if replacement_id not in retained_candidate_ids:
            execution.state.deterministic_mutation_paths.append(
                f"insights_candidates[item={replacement_id}]"
            )
        execution.state.deterministic_mutation_paths.append(
            f"insights_final[item={replacement_id}]"
        )
    execution.state.regenerated_sections.extend(
        ["insights_candidates", "insights_final"]
    )
    execution.state.deterministic_repairs.append("safe_removal")
    logger.info(
        log_event(
            execution.target_ctx,
            role="generator",
            event="artifact_regeneration_insight_removed",
            module=logger.name,
            fields={
                "report_id": execution.runtime.request.report_id,
                "removed_insight_id": failed_id,
                "replacement_insight_id": _s(replacement.get("id"))
                if replacement
                else "",
                "model_calls": 0,
            },
        )
    )


def _handle_report_identity_regeneration(
    execution: _RegenerationHandlerExecution,
) -> None:
    """Repair identity or remove an unsupported optional period without a model.

    A metadata.title/metadata.publisher grounding failure is uniquely
    source-provable: the retained doc map already carries the deterministically
    resolved canonical source title and publisher. Copying that value is the
    cheapest safe repair; an unsupported period has no canonical replacement
    and is omitted. Broad regeneration of unrelated families is not justified.
    """

    identity = _public_report_identity(execution.runtime.safe_doc_map)
    approved_title = source_backed_title(
        execution.runtime.request.source_title_resolution
    )
    if approved_title:
        identity["title"] = approved_title
    period_removal = (
        execution.target.repair_action == "REMOVE_CLAIM"
        and execution.target.repair_strategy == "safe_removal"
        and all(
            str(issue.affected_section or "").strip().lower() == "metadata.time_period"
            for issue in execution.target.issues
        )
        and bool(execution.target.issues)
    )
    if (
        execution.target.repair_action != "COPY_CANONICAL_SOURCE_VALUE"
        and not period_removal
    ):
        # The deterministic correction was already rejected for this failure
        # fingerprint: abstain under the planned terminal strategy instead of
        # repeating the same correction under another nominal label.
        execution.state.deterministic_repairs.append(
            execution.target.repair_strategy or "canonical_identity_abstained"
        )
        execution.state.regenerated_sections.append("report_identity")
        return
    wanted_fields = {
        str(issue.affected_section or "").strip().lower().removeprefix("metadata.")
        for issue in execution.target.issues
    }
    resolved: Dict[str, Any] = {}
    if "time_period" in wanted_fields:
        # A rejected optional date has no canonical replacement. Abstain rather
        # than invent a period; retained facts still carry their own timeframes.
        resolved["time_period"] = ""
    for field_name in ("title", "publisher"):
        if wanted_fields and field_name not in wanted_fields:
            continue
        canonical_value = _s(identity.get(field_name)).strip()
        if canonical_value:
            resolved[field_name] = canonical_value
    if resolved:
        execution.state.payload_overrides.update(resolved)
        if "time_period" in resolved:
            execution.state.deterministic_repairs.append("safe_removal")
        if set(resolved) - {"time_period"}:
            execution.state.deterministic_repairs.append("canonical_identity")
        execution.state.regenerated_sections.append("report_identity")
        logger.info(
            log_event(
                execution.target_ctx,
                role="generator",
                event="artifact_regeneration_identity_repaired",
                module=logger.name,
                fields={
                    "report_id": execution.runtime.request.report_id,
                    "fields": sorted(resolved),
                    "model_calls": 0,
                },
            )
        )
        return
    # No canonical identity is retained: abstain explicitly rather than let a
    # later retry invent a title.
    execution.state.deterministic_repairs.append(
        "canonical_identity_abstained"
        if execution.target.repair_strategy == "canonical_identity"
        else (execution.target.repair_strategy or "canonical_identity_abstained")
    )
    execution.state.regenerated_sections.append("report_identity")


def _resolve_failed_quote_entry(
    execution: _RegenerationHandlerExecution,
    issue: RegenerationIssue,
) -> Dict[str, Any] | None:
    entity_id = _s(issue.entity_id).strip()
    affected = _s(issue.affected_section).strip().casefold()
    quote_id = affected.split(":", 1)[1].strip() if ":" in affected else ""
    message = _s(issue.message)
    if quote_id.isdigit():
        index = int(quote_id) - 1
        if 0 <= index < len(execution.state.quotes_final):
            quote = execution.state.quotes_final[index]
            if isinstance(quote, dict):
                return quote
    matches: List[Dict[str, Any]] = []
    for quote in execution.state.quotes_final:
        if not isinstance(quote, dict):
            continue
        candidate_ids = {
            _s(quote.get("id")).strip(),
            _s(quote.get("evidence_id")).strip(),
        }
        if entity_id and entity_id in candidate_ids:
            matches.append(quote)
            continue
        if quote_id and quote_id in candidate_ids:
            matches.append(quote)
            continue
        quote_text = _normalized_soft_copy_text(_s(quote.get("text")))
        if quote_text and quote_text in _normalized_soft_copy_text(message):
            matches.append(quote)
    if len(matches) != 1:
        return None
    return matches[0]


def _failed_quote_entries(
    execution: _RegenerationHandlerExecution,
) -> List[tuple[RegenerationIssue, Dict[str, Any]]] | None:
    """Resolve each failed quote issue to exactly one retained quote entry."""

    resolved: List[tuple[RegenerationIssue, Dict[str, Any]]] = []
    for issue in execution.target.issues:
        failed_entry = _resolve_failed_quote_entry(execution, issue)
        if failed_entry is None:
            return None
        resolved.append((issue, failed_entry))
    return resolved


def _retained_quote_candidate_for(
    execution: _RegenerationHandlerExecution, quote_entry: Dict[str, Any]
) -> Dict[str, Any] | None:
    evidence_id = _normalized_evidence_id(quote_entry.get("evidence_id"))
    quarantined = {
        _normalized_evidence_id(value)
        for value in execution.target.quarantined_evidence_ids
        if _normalized_evidence_id(value)
    }
    if evidence_id and evidence_id not in quarantined:
        matching_ids = [
            candidate
            for candidate in execution.runtime.quote_candidates
            if isinstance(candidate, dict)
            and _normalized_evidence_id(
                candidate.get("id") or candidate.get("evidence_id")
            )
            == evidence_id
        ]
        if len(matching_ids) == 1 and _s(matching_ids[0].get("text")).strip():
            return matching_ids[0]
    quote_text = _normalized_soft_copy_text(_s(quote_entry.get("text")))
    if not quote_text:
        return None
    exact_text_matches: List[Dict[str, Any]] = []
    for candidate in execution.runtime.quote_candidates:
        if not isinstance(candidate, dict):
            continue
        candidate_id = _normalized_evidence_id(
            candidate.get("id") or candidate.get("evidence_id")
        )
        candidate_text = _normalized_soft_copy_text(_s(candidate.get("text")))
        if (
            candidate_id
            and candidate_id not in quarantined
            and candidate_text == quote_text
        ):
            exact_text_matches.append(candidate)
    return exact_text_matches[0] if len(exact_text_matches) == 1 else None


def _restore_failed_quotes_deterministically(
    execution: _RegenerationHandlerExecution,
) -> bool:
    """Restore each failed quote verbatim from its retained source candidate.

    Exact source-supported quote failures are uniquely source-provable.  When
    every failed quote resolves to one retained quote candidate bound to the
    same evidence id, copying that candidate repairs the failure with zero
    model calls.  Any ambiguous or unresolvable case returns False so the
    normal evidence-backed rewrite path runs instead.
    """

    if execution.target.repair_action != "COPY_CANONICAL_SOURCE_VALUE":
        return False
    resolved = _failed_quote_entries(execution)
    if resolved is None:
        return False
    restored: List[Dict[str, Any]] = []
    for quote in execution.state.quotes_final:
        match = next(
            ((issue, entry) for issue, entry in resolved if entry is quote),
            None,
        )
        if match is None:
            restored.append(quote)
            continue
        _issue, failed_entry = match
        candidate = _retained_quote_candidate_for(execution, failed_entry)
        if candidate is None:
            return False
        repaired = quote
        repaired["text"] = _s(candidate.get("text")).strip()
        speaker = _s(candidate.get("speaker")).strip()
        if speaker:
            repaired["speaker"] = speaker
        page = candidate.get("page")
        if isinstance(page, int) and page > 0:
            repaired["page"] = page
        candidate_id = _s(candidate.get("id") or candidate.get("evidence_id")).strip()
        if candidate_id:
            repaired["evidence_id"] = candidate_id
        source_pack = _s(candidate.get("source_pack")).strip()
        if source_pack:
            repaired["source_pack"] = source_pack
        restored.append(repaired)
        execution.state.selected_evidence_ids.extend(
            [
                _s(candidate.get("id") or candidate.get("evidence_id")).strip(),
                _s(failed_entry.get("evidence_id")).strip(),
            ]
        )
    execution.state.quotes_final = restored
    execution.state.deterministic_repairs.append("canonical_quote_restore")
    execution.state.regenerated_sections.append("quotes")
    logger.info(
        log_event(
            execution.target_ctx,
            role="generator",
            event="artifact_regeneration_quotes_restored",
            module=logger.name,
            fields={
                "report_id": execution.runtime.request.report_id,
                "restored_quote_count": len(resolved),
                "model_calls": 0,
            },
        )
    )
    return True


def _handle_quotes_regeneration(execution: _RegenerationHandlerExecution) -> None:
    if _restore_failed_quotes_deterministically(execution):
        return
    if _regenerate_one_quote(execution):
        return
    quarantined_ids = set(
        execution.grounding_package.get("quarantined_evidence_ids") or []
    )
    retained_candidates = _without_quarantined_evidence(
        execution.runtime.quote_candidates, quarantined_ids
    )
    if not retained_candidates:
        resolved = _failed_quote_entries(execution)
        if resolved is None:
            execution.state.quotes_final = []
        else:
            failed_entries = {id(entry) for _issue, entry in resolved}
            execution.state.quotes_final = [
                quote
                for quote in execution.state.quotes_final
                if id(quote) not in failed_entries
            ]
        execution.state.deterministic_repairs.append("safe_abstain")
        execution.state.regenerated_sections.append("quotes")
        return
    namespace = execution.handler.prompt_namespaces[0]
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json(execution.state.quotes_final),
            "quote_candidates_json": _dump_json(
                _without_quarantined_evidence(
                    execution.runtime.quote_candidates, quarantined_ids
                )
            ),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
        },
    )
    execution.state.quotes_final = normalize_artifact_quotes(result.get("quotes_final"))
    execution.state.regenerated_sections.append("quotes")
    execution.state.prompt_namespaces.append(namespace)


def _regenerate_one_quote(execution: _RegenerationHandlerExecution) -> bool:
    """Patch one uniquely resolved quote while retaining all quote siblings."""

    resolved = _failed_quote_entries(execution)
    if resolved is None or len(resolved) != 1:
        return False
    _issue, failed_entry = resolved[0]
    index = next(
        (
            position
            for position, quote in enumerate(execution.state.quotes_final)
            if quote is failed_entry
        ),
        None,
    )
    if index is None:
        return False
    namespace = execution.handler.prompt_namespaces[0]
    quarantined_ids = set(
        execution.grounding_package.get("quarantined_evidence_ids") or []
    )
    candidates = _without_quarantined_evidence(
        execution.runtime.quote_candidates, quarantined_ids
    )
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            **execution.runtime.base_vars,
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "current_section_json": _dump_json([failed_entry]),
            "quote_candidates_json": _dump_json(candidates),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
        },
    )
    regenerated = normalize_artifact_quotes(result.get("quotes_final"))
    if not regenerated:
        raise AppError(
            code="regeneration_target_item_unresolved",
            message="Atomic quote regeneration did not return its stable target.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    stable_id = _s(failed_entry.get("id") or failed_entry.get("evidence_id")).strip()
    replacement = next(
        (
            quote
            for quote in regenerated
            if stable_id
            and _s(quote.get("id") or quote.get("evidence_id")).strip() == stable_id
        ),
        None,
    )
    if replacement is None:
        target_evidence_id = _s(failed_entry.get("evidence_id")).strip().casefold()
        evidence_matches = [
            quote
            for quote in regenerated
            if target_evidence_id
            and _s(quote.get("evidence_id")).strip().casefold() == target_evidence_id
        ]
        if len(evidence_matches) == 1:
            replacement = evidence_matches[0]
    if replacement is None and len(regenerated) == 1:
        replacement = regenerated[0]
    if replacement is None:
        raise AppError(
            code="regeneration_target_item_unresolved",
            message="Atomic quote regeneration returned an ambiguous target.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    # Quote repair changes the text claim. Keep the retained quote's source
    # binding and speaker/citation metadata, which the model cannot safely
    # reconstruct from a text-only answer.
    replacement_text = _s(replacement.get("text")).strip()
    replacement = deepcopy(failed_entry)
    replacement["text"] = replacement_text
    if not replacement["text"]:
        raise AppError(
            code="regeneration_target_item_unresolved",
            message="Atomic quote regeneration returned empty text.",
            retryable=False,
            context={"report_id": execution.runtime.request.report_id},
        )
    execution.state.quotes_final[index] = replacement
    execution.state.regenerated_sections.append("quotes")
    execution.state.prompt_namespaces.append(namespace)
    return True


def _handle_cover_semantics_regeneration(
    execution: _RegenerationHandlerExecution,
) -> None:
    """Refresh the cover fingerprint from retained, already-grounded artifacts."""
    namespace = execution.handler.prompt_namespaces[0]
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        repair_call=False,
        variables={
            **execution.runtime.base_vars,
            "summary_json": _dump_json(execution.state.summary),
            "insights_final_json": _dump_json(execution.state.insights_final),
            "categories_json": _dump_json(execution.runtime.request.categories),
            "region": _s(
                execution.runtime.safe_doc_map.get("region")
                or execution.runtime.safe_doc_map.get("geography")
            ).strip(),
            "covered_period": _s(
                execution.runtime.safe_doc_map.get("covered_period")
                or execution.runtime.safe_doc_map.get("time_period")
                or execution.runtime.safe_doc_map.get("period")
            ).strip(),
        },
    )
    cover = result.get("cover_semantics")
    execution.state.cover_semantics = dict(cover) if isinstance(cover, dict) else {}
    execution.state.regenerated_sections.append("cover_semantics")
    execution.state.prompt_namespaces.append(namespace)


def _handle_expert_comment_regeneration(
    execution: _RegenerationHandlerExecution,
) -> None:
    _normalize_state_evidence_ids(execution)
    blocking_issues = [
        issue
        for issue in execution.target.issues
        if str(issue.severity or "").strip().lower() == "error"
    ]
    # A warning-only sibling target still needs the claim-level repair path;
    # mixed targets remain scoped to their blocking issues.
    claim_issues = blocking_issues or list(execution.target.issues)
    claim_repairs = _soft_copy_claim_repairs(
        execution,
        artifact_family="expert_comment",
        text=execution.state.expert_comment,
        issues=claim_issues,
    )
    if claim_repairs is None and _has_soft_copy_claim_leaf_target(execution):
        raise _repair_decision_error(execution, "repair_scope_partition_invalid")
    namespace = execution.handler.prompt_namespaces[0]
    if claim_repairs is not None:
        replacements: Dict[str, str | None] = {}
        if _uses_safe_removal(execution):
            for repair in claim_repairs:
                replacements[repair.claim.claim_id] = None
                _mark_soft_copy_claim_removed(execution, repair)
        else:
            expert_synthesis_context = _exclude_quarantined_expert_context(
                build_expert_synthesis_context(
                    editorial_plan=execution.state.editorial_plan,
                    insights_final=execution.state.insights_final,
                    doc_map=execution.runtime.safe_doc_map,
                    evidence_packs=execution.runtime.safe_evidence,
                ),
                set(execution.grounding_package.get("quarantined_evidence_ids") or []),
            )
            for repair in claim_repairs:
                claim_grounding = _claim_scoped_grounding_package(execution, repair)
                if not _claim_has_repair_support(claim_grounding):
                    _record_claim_execution(
                        execution,
                        target=execution.target,
                        action="ABSTAIN",
                        strategy="claim_support_unavailable",
                    )
                    replacements[repair.claim.claim_id] = repair.text
                    continue
                selected_evidence_ids = set(claim_grounding["evidence_ids"])
                result = _render_regeneration_model(
                    execution=execution,
                    namespace=namespace,
                    ctx=execution.target_ctx,
                    variables={
                        "attempt_index": execution.runtime.request.attempt_index,
                        "target_section": execution.target.target_section,
                        "editorial_plan_json": _dump_json(
                            _claim_scoped_editorial_plan(
                                execution.state.editorial_plan, selected_evidence_ids
                            )
                        ),
                        "expert_synthesis_context_json": _dump_json(
                            _claim_scoped_expert_context(
                                expert_synthesis_context, selected_evidence_ids
                            )
                        ),
                        "expert_domain": execution.runtime.expert_domain,
                        "current_section_text": repair.text,
                        "claim_repair_scope_json": _dump_json(
                            {
                                "mode": "claim",
                                "failed_claim": repair.text,
                                "public_context": _reconstruct_soft_copy_claims(
                                    execution.state.expert_comment,
                                    [
                                        item
                                        for item in claim_repairs
                                        if item.claim.claim_id in replacements
                                    ],
                                    replacements,
                                ),
                                "preserve_sibling_claims": True,
                            }
                        ),
                        "failure_reasons_json": _issues_json(repair.issues),
                        "fix_checklist_json": _fix_checklist_json(execution.target),
                        "grounding_package_json": _dump_json(claim_grounding),
                    },
                )
                claim_action = _s(result.get("_claim_repair_action")).strip()
                if claim_action == "abstain":
                    replacement = repair.text
                    replacements[repair.claim.claim_id] = replacement
                    continue
                if claim_action == "remove":
                    replacements[repair.claim.claim_id] = None
                    _mark_soft_copy_claim_removed(execution, repair)
                    continue
                repaired_text = _s(
                    result.get("_claim_repair_replacement_text")
                    if claim_action == "replace"
                    else result.get("expert_comment")
                )
                decision = result.get("_repair_decision")
                if not isinstance(
                    decision, RepairDecision
                ) or not _valid_claim_replacement(
                    classification=repair.claim.classification,
                    text=repaired_text,
                    evidence_ids=decision.evidence_ids_used,
                    declared_atomic=claim_action == "replace",
                    allow_unbound_editorial=(
                        result.get("_editorial_only_repair") is True
                    ),
                ):
                    _replace_rejected_claim_decision(
                        execution,
                        proposed_decision=decision,
                        strategy="claim_proposal_rejected",
                    )
                    replacements[repair.claim.claim_id] = repair.text
                    continue
                _record_soft_copy_claim_bindings(
                    execution,
                    artifact_family="expert_comment",
                    namespace=namespace,
                    result=result,
                    repaired_claim=repair,
                    repaired_text=repaired_text,
                )
                replacements[repair.claim.claim_id] = repaired_text
        execution.state.expert_comment = _reconstruct_soft_copy_claims(
            execution.state.expert_comment, claim_repairs, replacements
        )
        execution.state.regenerated_sections.append("expert_comment")
        execution.state.prompt_namespaces.append(namespace)
        return
    if _uses_safe_removal(execution):
        execution.state.expert_comment = ""
        _mark_soft_copy_family_replaced(execution, "expert_comment")
        execution.state.regenerated_sections.append("expert_comment")
        return
    expert_synthesis_context = build_expert_synthesis_context(
        editorial_plan=execution.state.editorial_plan,
        insights_final=execution.state.insights_final,
        doc_map=execution.runtime.safe_doc_map,
        evidence_packs=execution.runtime.safe_evidence,
    )
    expert_synthesis_context = _exclude_quarantined_expert_context(
        expert_synthesis_context,
        set(execution.grounding_package.get("quarantined_evidence_ids") or []),
    )
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "editorial_plan_json": _dump_json(execution.state.editorial_plan),
            "expert_synthesis_context_json": _dump_json(expert_synthesis_context),
            "expert_domain": execution.runtime.expert_domain,
            "current_section_text": execution.state.expert_comment,
            "claim_repair_scope_json": _dump_json({"mode": "family"}),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
        },
    )
    _record_soft_copy_claim_bindings(
        execution,
        artifact_family="expert_comment",
        namespace=namespace,
        result=result,
    )
    regenerated_text = _s(result.get("expert_comment"))
    execution.state.expert_comment = regenerated_text
    execution.state.regenerated_sections.append("expert_comment")
    execution.state.prompt_namespaces.append(namespace)


def _handle_key_figures_regeneration(execution: _RegenerationHandlerExecution) -> None:
    """Rebuild the deterministic Key Figure projection without rewriting editorial."""

    execution.state.regenerated_sections.append("key_figures")


def _exclude_quarantined_expert_context(
    context: Dict[str, Any], excluded_evidence_ids: set[str]
) -> Dict[str, Any]:
    if not excluded_evidence_ids:
        return context
    normalized_excluded = {
        _normalized_evidence_id(value) for value in excluded_evidence_ids
    }
    safe_context = deepcopy(context)
    for theme in safe_context.get("themes") or []:
        if isinstance(theme, dict):
            theme["evidence"] = [
                entry
                for entry in theme.get("evidence") or []
                if _normalized_evidence_id(entry.get("evidence_id"))
                not in normalized_excluded
            ]
    for key in ("insight_implications", "limitations", "counter_signals"):
        safe_context[key] = [
            entry
            for entry in safe_context.get(key) or []
            if not isinstance(entry, dict)
            or _normalized_evidence_id(entry.get("evidence_id"))
            not in normalized_excluded
        ]
    return safe_context


def _claim_scoped_editorial_plan(
    editorial_plan: Dict[str, Any], selected_evidence_ids: set[str]
) -> Dict[str, Any]:
    """Keep only selected retained theme bindings in a scoped repair prompt."""

    plan = deepcopy(editorial_plan)
    normalized_selected = {
        _normalized_evidence_id(value) for value in selected_evidence_ids
    }
    plan["themes"] = [
        {
            **theme,
            "evidence_ids": [
                evidence_id
                for evidence_id in theme.get("evidence_ids") or []
                if _normalized_evidence_id(evidence_id) in normalized_selected
            ],
        }
        for theme in plan.get("themes") or []
        if isinstance(theme, dict)
        and any(
            _normalized_evidence_id(evidence_id) in normalized_selected
            for evidence_id in theme.get("evidence_ids") or []
        )
    ]
    return plan


def _claim_scoped_expert_context(
    context: Dict[str, Any], selected_evidence_ids: set[str]
) -> Dict[str, Any]:
    """Keep an Expert View repair from receiving unrelated report evidence."""

    allowed_ids = {_normalized_evidence_id(value) for value in selected_evidence_ids}
    scoped = deepcopy(context)
    scoped["themes"] = [
        {
            **theme,
            "evidence": [
                entry
                for entry in theme.get("evidence") or []
                if isinstance(entry, dict)
                and _normalized_evidence_id(entry.get("evidence_id")) in allowed_ids
            ],
        }
        for theme in scoped.get("themes") or []
        if isinstance(theme, dict)
        and any(
            isinstance(entry, dict)
            and _normalized_evidence_id(entry.get("evidence_id")) in allowed_ids
            for entry in theme.get("evidence") or []
        )
    ]
    for key in ("insight_implications", "limitations", "counter_signals"):
        scoped[key] = [
            entry
            for entry in scoped.get(key) or []
            if isinstance(entry, dict)
            and _normalized_evidence_id(entry.get("evidence_id")) in allowed_ids
        ]
    return scoped


def _handle_linkedin_post_regeneration(
    execution: _RegenerationHandlerExecution,
) -> None:
    _normalize_state_evidence_ids(execution)
    blocking_issues = [
        issue
        for issue in execution.target.issues
        if str(issue.severity or "").strip().lower() == "error"
    ]
    # A warning-only sibling target still needs the claim-level repair path;
    # mixed targets remain scoped to their blocking issues.
    claim_issues = blocking_issues or list(execution.target.issues)
    claim_repairs = _soft_copy_claim_repairs(
        execution,
        artifact_family="linkedin_post",
        text=execution.state.linkedin_post,
        issues=claim_issues,
    )
    if claim_repairs is None and _has_soft_copy_claim_leaf_target(execution):
        raise _repair_decision_error(execution, "repair_scope_partition_invalid")
    namespace = execution.handler.prompt_namespaces[0]
    if claim_repairs is not None:
        replacements: Dict[str, str | None] = {}
        for repair in claim_repairs:
            if _uses_safe_removal(execution):
                replacements[repair.claim.claim_id] = None
                _mark_soft_copy_claim_removed(execution, repair)
                continue
            claim_grounding = _claim_scoped_grounding_package(execution, repair)
            if not _claim_has_repair_support(claim_grounding):
                _record_claim_execution(
                    execution,
                    target=execution.target,
                    action="ABSTAIN",
                    strategy="claim_support_unavailable",
                )
                replacements[repair.claim.claim_id] = repair.text
                continue
            selected_evidence_ids = set(claim_grounding["evidence_ids"])
            result = _render_regeneration_model(
                execution=execution,
                namespace=namespace,
                ctx=execution.target_ctx,
                variables={
                    "attempt_index": execution.runtime.request.attempt_index,
                    "target_section": execution.target.target_section,
                    "editorial_plan_json": _dump_json(
                        _claim_scoped_editorial_plan(
                            execution.state.editorial_plan, selected_evidence_ids
                        )
                    ),
                    "report_identity_json": _dump_json(
                        _public_report_identity(execution.runtime.safe_doc_map)
                    ),
                    "current_section_text": repair.text,
                    "claim_repair_scope_json": _dump_json(
                        {
                            "mode": "claim",
                            "failed_claim": repair.text,
                            "public_context": _reconstruct_soft_copy_claims(
                                execution.state.linkedin_post,
                                [
                                    item
                                    for item in claim_repairs
                                    if item.claim.claim_id in replacements
                                ],
                                replacements,
                            ),
                            "preserve_sibling_claims": True,
                        }
                    ),
                    "failure_reasons_json": _issues_json(repair.issues),
                    "fix_checklist_json": _fix_checklist_json(execution.target),
                    "grounding_package_json": _dump_json(claim_grounding),
                },
            )
            claim_action = _s(result.get("_claim_repair_action")).strip()
            if claim_action == "abstain":
                replacement = repair.text
                replacements[repair.claim.claim_id] = replacement
                continue
            if claim_action == "remove":
                replacements[repair.claim.claim_id] = None
                _mark_soft_copy_claim_removed(execution, repair)
                continue
            repaired_text = strip_linkedin_inline_reference_ids(
                _s(
                    result.get("_claim_repair_replacement_text")
                    if claim_action == "replace"
                    else result.get("linkedin_post")
                )
            )
            decision = result.get("_repair_decision")
            if not isinstance(decision, RepairDecision) or not _valid_claim_replacement(
                classification=repair.claim.classification,
                text=repaired_text,
                evidence_ids=decision.evidence_ids_used,
                declared_atomic=claim_action == "replace",
                allow_unbound_editorial=(result.get("_editorial_only_repair") is True),
            ):
                _replace_rejected_claim_decision(
                    execution,
                    proposed_decision=decision,
                    strategy="claim_proposal_rejected",
                )
                replacements[repair.claim.claim_id] = repair.text
                continue
            _record_soft_copy_claim_bindings(
                execution,
                artifact_family="linkedin_post",
                namespace=namespace,
                result=result,
                repaired_claim=repair,
                repaired_text=repaired_text,
            )
            replacements[repair.claim.claim_id] = repaired_text
        execution.state.linkedin_post = _reconstruct_soft_copy_claims(
            execution.state.linkedin_post, claim_repairs, replacements
        )
        execution.state.regenerated_sections.append("linkedin_post")
        execution.state.prompt_namespaces.append(namespace)
        return
    if _uses_safe_removal(execution):
        execution.state.linkedin_post = ""
        _mark_soft_copy_family_replaced(execution, "linkedin_post")
        execution.state.regenerated_sections.append("linkedin_post")
        return
    result = _render_regeneration_model(
        execution=execution,
        namespace=namespace,
        ctx=execution.target_ctx,
        variables={
            "attempt_index": execution.runtime.request.attempt_index,
            "target_section": execution.target.target_section,
            "editorial_plan_json": _dump_json(execution.state.editorial_plan),
            "report_identity_json": _dump_json(
                _public_report_identity(execution.runtime.safe_doc_map)
            ),
            "current_section_text": execution.state.linkedin_post,
            "claim_repair_scope_json": _dump_json({"mode": "family"}),
            "failure_reasons_json": _issues_json(execution.target.issues),
            "fix_checklist_json": _fix_checklist_json(execution.target),
            "grounding_package_json": _dump_json(execution.grounding_package),
        },
    )
    _record_soft_copy_claim_bindings(
        execution,
        artifact_family="linkedin_post",
        namespace=namespace,
        result=result,
    )
    regenerated_text = strip_linkedin_inline_reference_ids(
        _s(result.get("linkedin_post"))
    )
    execution.state.linkedin_post = regenerated_text
    execution.state.regenerated_sections.append("linkedin_post")
    execution.state.prompt_namespaces.append(namespace)


def _without_quarantined_evidence(value: Any, excluded_evidence_ids: set[str]) -> Any:
    if not excluded_evidence_ids:
        return value
    if isinstance(value, list):
        return [
            _without_quarantined_evidence(item, excluded_evidence_ids)
            for item in value
            if not (
                isinstance(item, dict)
                and _s(item.get("evidence_id") or item.get("id")).strip()
                in excluded_evidence_ids
            )
        ]
    if isinstance(value, dict):
        return {
            key: _without_quarantined_evidence(item, excluded_evidence_ids)
            for key, item in value.items()
        }
    return value


def _public_report_identity(doc_map: Dict[str, Any]) -> Dict[str, str]:
    identity = {
        key: _s(doc_map.get(key)).strip()
        for key in (
            "title",
            "report_title",
            "publisher",
            "author",
            "edition",
            "publication_date",
            "covered_period",
            "region",
            "scope",
            "source_url",
        )
        if _s(doc_map.get(key)).strip()
    }
    resolved_title, resolved_publisher, _, _ = resolve_doc_map_metadata(doc_map)
    if resolved_title:
        identity["title"] = resolved_title
    else:
        identity.pop("title", None)
    if resolved_publisher:
        identity["publisher"] = resolved_publisher
    else:
        identity.pop("publisher", None)
    return identity


def _topics_section_payload(artifacts: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "toc_entries": _copy_list(artifacts.get("toc_entries")),
        "toc_topics": _copy_list(artifacts.get("toc_topics")),
        "toc_topics_expanded": _copy_list(artifacts.get("toc_topics_expanded")),
    }


def _summary_section_payload(artifacts: Dict[str, Any]) -> Dict[str, Any]:
    return _copy_dict(artifacts.get("summary"))


def _insights_bundle_section_payload(artifacts: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "insights_candidates": _copy_list(artifacts.get("insights_candidates")),
        "insights_final": _copy_list(artifacts.get("insights_final")),
    }


def _key_figures_section_payload(artifacts: Dict[str, Any]) -> List[Dict[str, Any]]:
    return _copy_list(artifacts.get("key_figures"))


def _quotes_section_payload(artifacts: Dict[str, Any]) -> List[Dict[str, Any]]:
    return _copy_list(artifacts.get("quotes_final"))


def _cover_semantics_section_payload(artifacts: Dict[str, Any]) -> Dict[str, Any]:
    return _copy_dict(artifacts.get("cover_semantics"))


def _expert_comment_section_payload(artifacts: Dict[str, Any]) -> str:
    return _s(artifacts.get("expert_comment"))


def _linkedin_post_section_payload(artifacts: Dict[str, Any]) -> str:
    return _s(artifacts.get("linkedin_post"))


_REGENERATION_HANDLER_REGISTRY: Dict[str, _RegenerationHandler] = {
    "summary": _RegenerationHandler(
        target_section="summary",
        prompt_namespaces=("report_vs/artifacts/regenerate/summary",),
        current_section_payload=_summary_section_payload,
        extra_fix_checklist=(),
        handle=_handle_summary_regeneration,
    ),
    "topics": _RegenerationHandler(
        target_section="topics",
        prompt_namespaces=(),
        current_section_payload=_topics_section_payload,
        extra_fix_checklist=(),
        handle=_handle_topics_regeneration,
    ),
    "insights_bundle": _RegenerationHandler(
        target_section="insights_bundle",
        prompt_namespaces=(
            "report_vs/artifacts/regenerate/insights_candidates",
            "report_vs/artifacts/regenerate/insights_final",
        ),
        current_section_payload=_insights_bundle_section_payload,
        extra_fix_checklist=(
            "Each final insight must map cleanly to evidence_id and supporting "
            "evidence text.",
        ),
        handle=_handle_insights_bundle_regeneration,
    ),
    "key_figures": _RegenerationHandler(
        target_section="key_figures",
        prompt_namespaces=(),
        current_section_payload=_key_figures_section_payload,
        extra_fix_checklist=(
            "Keep only source-backed, distinct metrics that pass label/value "
            "relationship fidelity.",
        ),
        handle=_handle_key_figures_regeneration,
    ),
    "quotes": _RegenerationHandler(
        target_section="quotes",
        prompt_namespaces=("report_vs/artifacts/regenerate/quotes",),
        current_section_payload=_quotes_section_payload,
        extra_fix_checklist=(
            "Quotes must be verbatim or clearly supported by source evidence.",
        ),
        handle=_handle_quotes_regeneration,
    ),
    "cover_semantics": _RegenerationHandler(
        target_section="cover_semantics",
        prompt_namespaces=("report_vs/artifacts/cover_semantics",),
        current_section_payload=_cover_semantics_section_payload,
        extra_fix_checklist=(),
        handle=_handle_cover_semantics_regeneration,
    ),
    "expert_comment": _RegenerationHandler(
        target_section="expert_comment",
        prompt_namespaces=("report_vs/artifacts/regenerate/expert_comment",),
        current_section_payload=_expert_comment_section_payload,
        extra_fix_checklist=(
            "Do not introduce new claims that are absent from the updated "
            "summary/insights/quotes.",
        ),
        handle=_handle_expert_comment_regeneration,
    ),
    "linkedin_post": _RegenerationHandler(
        target_section="linkedin_post",
        prompt_namespaces=("report_vs/artifacts/regenerate/linkedin_post",),
        current_section_payload=_linkedin_post_section_payload,
        extra_fix_checklist=(
            "Do not introduce new claims that are absent from the updated "
            "summary/insights/quotes.",
        ),
        handle=_handle_linkedin_post_regeneration,
    ),
    "report_identity": _RegenerationHandler(
        target_section="report_identity",
        prompt_namespaces=(),
        current_section_payload=lambda artifacts: {},
        extra_fix_checklist=(),
        handle=_handle_report_identity_regeneration,
    ),
}


def _resolve_regeneration_handler(target_section: str) -> _RegenerationHandler:
    handler = _REGENERATION_HANDLER_REGISTRY.get(target_section)
    if handler is None:
        raise AppError(
            code="artifact_regeneration_target_unsupported",
            message=(
                f"Unsupported artifact regeneration target_section: {target_section}"
            ),
            retryable=False,
            context={"target_section": target_section},
        )
    return handler
