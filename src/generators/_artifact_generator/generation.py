from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, wait
from copy import deepcopy
from hashlib import sha256
from threading import Lock
from time import perf_counter
from typing import Any, Dict, List, Optional, TypedDict, cast

from src.contracts.artifact_generation import (
    ArtifactRenderTask,
    EditorialCoverageChallengeRequest,
    EditorialCoverageChallengeResponse,
)
from src.contracts.config import AppSettings
from src.contracts.prompt_family_materialization import (
    PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
    PromptFamilyReuseRequest,
)
from src.contracts.report_models import REQUIRED_REPORT_PAYLOAD_INSIGHTS
from src.contracts.run_context import RunContext
from src.contracts.soft_copy_claim_provenance import (
    SOFT_COPY_PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
    SoftCopyPromptFamilyMaterialization,
    soft_copy_claim_bindings_match_public_text_grid,
    soft_copy_prompt_family_materialization_from_payload,
)
from src.contracts.verified_claims import VISUAL_ADMISSION_POLICY_VERSION
from src.generators._artifact_generator.family_policy import (
    apply_artifact_family_policy,
)
from src.generators._artifact_generator.rendering import render_artifact_json_model
from src.generators._artifact_generator.storage import (
    _artifact_cache_meta,
    _complete_summary_bindings_from_exact_direct_claims,
    _dump_json,
    _has_evidence_content,
    _load_cached_artifacts,
    _s,
    _summary_has_unbound_copy,
    _validate_card_tldrs,
    _validate_cover_semantics,
    assemble_artifacts_payload,
    derive_metric_spine_from_insights,
    store_artifacts_payload,
)
from src.generators._artifact_generator.toc import build_toc_artifacts
from src.generators.artifact_normalization import (
    EDITORIAL_PLAN_TRANSFORM_VERSION,
    MIN_FINAL_ARTIFACT_INSIGHTS,
    adaptive_final_insight_target_count,
    artifact_base_variables,
    artifact_quote_candidates,
    artifact_retrieval_mode,
    artifact_vector_store_enabled,
    bind_artifact_evidence_spans,
    build_expert_synthesis_context,
    build_verified_fact_doc_map,
    discard_location_only_insights,
    discard_location_only_quotes,
    editorial_plan_theme_bindings,
    eligible_final_insight_candidates,
    fallback_artifact_insights_from_evidence,
    fallback_artifact_quotes_from_candidates,
    final_insight_editorial_coverage,
    normalize_artifact_editorial_plan,
    normalize_artifact_evidence_ids,
    normalize_artifact_insights,
    normalize_artifact_quotes,
    normalize_artifact_source_status,
    normalize_artifact_summary,
    normalize_editorial_theme_coverage_assessment,
    normalize_expert_domain,
    preserve_public_source_displays,
    resolve_editorial_coverage_challenge,
    restore_artifact_insight_factual_fields,
    select_artifact_insights,
    soft_copy_context_evidence_anchors,
    strip_linkedin_inline_reference_ids,
    supported_fidelity_evidence_ids,
    validate_artifact_candidate_evidence_ids,
    validate_editorial_plan_evidence_ids,
    validate_final_insight_candidate_lineage,
    validate_final_insight_editorial_coverage,
    validate_substantive_editorial_theme_coverage,
    validate_verified_editorial_plan,
    validate_verified_editorial_plan_revision,
)
from src.generators.artifact_prompt_provenance import (
    ARTIFACT_PROMPT_VALIDATOR_VERSION,
    artifact_prompt_identity,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.verified_claims_canary import project_verified_facts_as_insights
from src.services import prompt_service, report_analysis_store_service
from src.services.prompt_family_materialization_service import (
    read_reusable_prompt_family,
)
from src.services.schema_validator_service import validate_evidence_references
from src.utils.cache_utils import sha256_json
from src.utils.costing import estimate_cost_usd, estimate_text_tokens
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event, new_run_context
from src.utils.model_client_contract import require_injected_model_client
from src.utils.structured_output import StructuredOutputFailure
from src.utils.text_normalization import normalize_text
from src.utils.verified_facts import (
    PROTECTED_METRIC_FIELDS,
    VERIFIED_FACT_EVIDENCE_PREFIX,
    canonical_verified_evidence_packs,
    fact_for_evidence_id,
    validated_verified_facts,
)

logger = logging.getLogger("market_lense.artifact_generator")


def _validate_focused_insight_analysis(response: Any, insight_id: str) -> None:
    if (
        not isinstance(response, dict)
        or response.get("id") != insight_id
        or any(
            not isinstance(response.get(key), str) or not response[key].strip()
            for key in ("so_what", "now_what")
        )
    ):
        raise AppError(
            code="verified_analysis_output_invalid",
            message=(
                "Focused insight analysis must contain both editorial leaves "
                "for the requested identity"
            ),
            retryable=False,
            context={"insight_id": insight_id},
        )


def _author_verified_insight_analysis(
    insights: list[dict[str, Any]],
    verified_facts: list[dict[str, Any]],
    render: Callable[[dict[str, Any]], dict[str, Any]],
) -> list[dict[str, Any]]:
    """Author editorial leaves against each insight's exact verified facts."""

    facts = {str(fact.get("fact_id") or "").strip(): fact for fact in verified_facts}
    if "" in facts or len(facts) != len(verified_facts):
        raise AppError(
            code="verified_analysis_fact_identity_invalid",
            message="Verified fact identities must be unique and nonempty",
            retryable=False,
        )
    analysis_inputs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for insight in insights:
        insight_id = str(insight.get("id") or "").strip()
        primary = str(insight.get("evidence_id") or "").strip()
        evidence_ids = list(
            dict.fromkeys([primary, *(insight.get("evidence_ids") or [])])
        )
        bound = [
            fact_for_evidence_id(facts, evidence_id) for evidence_id in evidence_ids
        ]
        if (
            not insight_id
            or insight_id in seen
            or not primary
            or not bound
            or any(fact is None for fact in bound)
        ):
            raise AppError(
                code="verified_analysis_binding_invalid",
                message=(
                    "Insight analysis requires unique identities and exact "
                    "verified fact bindings"
                ),
                retryable=False,
                context={"insight_id": insight_id},
            )
        seen.add(insight_id)
        analysis_inputs.append(
            {
                "id": insight_id,
                "finding": str(insight.get("text") or ""),
                "facts": deepcopy(bound),
            }
        )
    result = deepcopy(insights)
    for item, request in zip(result, analysis_inputs, strict=True):
        response = render(request)
        _validate_focused_insight_analysis(response, request["id"])
        item.update({key: response[key].strip() for key in ("so_what", "now_what")})
    return result


def _classify_verified_semantic_recovery(
    *, assessment: Any, error_context: Dict[str, Any]
) -> str:
    """Choose one bounded recovery path from the validated coverage assessment."""

    if bool(error_context.get("assessment_contract_failure")):
        return "fail_closed"
    if bool(error_context.get("evidence_insufficiency")):
        return "quarantine"
    payload = assessment if isinstance(assessment, dict) else {}
    diagnosis = str(payload.get("diagnosis") or "").strip().casefold()
    action = str(payload.get("recovery_action") or "").strip().casefold()
    if action == "quarantine" or diagnosis == "insufficient_evidence":
        return "quarantine"
    if action == "replan" and diagnosis in {
        "redundant_optional_theme",
        "infeasible_plan",
    }:
        return "replan"
    if action == "targeted_rewrite" and diagnosis in {
        "planned_theme_execution",
        "material_report_completeness",
    }:
        return "targeted_rewrite"
    return "fail_closed"


def _validate_verified_optional_soft_copy(payload: Dict[str, Any], family: str) -> None:
    """Apply the final verified-copy coverage contract during bounded recovery."""
    if not soft_copy_claim_bindings_match_public_text_grid(
        artifact_family=family,
        public_output=payload.get(family),
        claim_bindings=payload.get("claim_provenance"),
    ):
        raise AppError(
            code="soft_copy_claim_provenance_coverage_invalid",
            message="Soft-copy claim provenance must cover the public prose",
            retryable=False,
            context={"artifact_family": family},
        )


def _verified_limitation_evidence_ids(
    verified_facts: Sequence[Dict[str, Any]],
) -> list[str]:
    return [
        f"verified-fact:{_s(fact.get('fact_id')).strip()}"
        for fact in verified_facts
        if isinstance(fact, dict)
        and _s(fact.get("fact_id")).strip()
        and any(_s(value).strip() for value in fact.get("qualifiers") or [])
    ]


def _verified_editorial_obligation_context(
    editorial_plan: Dict[str, Any],
    candidate_insights: Sequence[Dict[str, Any]],
    verified_facts: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build compact, deterministic obligations for verified final writing.

    The plan remains the source of editorial meaning and candidate feasibility;
    verified facts contribute only the source-backed proposition context that is
    needed to develop an obligation without repeating the full evidence packs.
    """

    candidate_by_id = {
        _s(candidate.get("id")).strip(): candidate
        for candidate in candidate_insights
        if isinstance(candidate, dict) and _s(candidate.get("id")).strip()
    }
    fact_by_id = {
        _s(fact.get("fact_id")).strip(): fact
        for fact in verified_facts
        if isinstance(fact, dict) and _s(fact.get("fact_id")).strip()
    }
    fact_ids_in_order: list[str] = []
    candidate_bindings: dict[str, Dict[str, Any]] = {}
    themes: list[Dict[str, Any]] = []
    plan_themes = (
        editorial_plan.get("themes") if isinstance(editorial_plan, dict) else []
    )
    plan_themes = plan_themes if isinstance(plan_themes, list) else []
    bindings = editorial_plan_theme_bindings(editorial_plan)

    for index, binding in enumerate(bindings):
        raw_theme = (
            plan_themes[index]
            if index < len(plan_themes) and isinstance(plan_themes[index], dict)
            else {}
        )
        feasible_ids = [
            candidate_id
            for candidate_id in binding.get("feasible_candidate_ids", [])
            if candidate_id in candidate_by_id
        ]
        exact_evidence_ids = [
            _s(evidence_id).strip()
            for evidence_id in raw_theme.get("evidence_ids", [])
            if _s(evidence_id).strip()
            and normalize_text(evidence_id) in binding.get("reference_keys", set())
        ]
        if not exact_evidence_ids:
            exact_evidence_ids = sorted(
                _s(evidence_id).strip()
                for evidence_id in binding.get("reference_keys", set())
                if _s(evidence_id).strip()
            )
        theme_fact_ids: list[str] = []
        for candidate_id in feasible_ids:
            candidate = candidate_by_id[candidate_id]
            evidence_ids = [
                _s(candidate.get("evidence_id")).strip(),
                *[
                    _s(value).strip()
                    for value in candidate.get("evidence_ids", [])
                    if _s(value).strip()
                ],
            ]
            evidence_ids = list(dict.fromkeys(value for value in evidence_ids if value))
            fact_id = _s(candidate.get("verified_fact_id")).strip()
            verified_fact = candidate.get("verified_fact")
            if not fact_id and isinstance(verified_fact, dict):
                fact_id = _s(verified_fact.get("fact_id")).strip()
            if not fact_id:
                for evidence_id in evidence_ids:
                    if evidence_id.startswith("verified-fact:"):
                        fact_id = evidence_id.removeprefix("verified-fact:")
                        break
            canonical_ids = [
                value.removeprefix("verified-fact:")
                for value in evidence_ids
                if value.startswith("verified-fact:")
            ]
            if canonical_ids and fact_id not in canonical_ids:
                raise AppError(
                    code="verified_editorial_candidate_binding_conflict",
                    message="Editorial candidate fact does not match its evidence IDs",
                    retryable=False,
                    context={"candidate_id": candidate_id},
                )
            bound_fact_ids = list(dict.fromkeys([fact_id] + canonical_ids))
            for bound_fact_id in bound_fact_ids:
                if bound_fact_id in fact_by_id:
                    theme_fact_ids.append(bound_fact_id)
                    if bound_fact_id not in fact_ids_in_order:
                        fact_ids_in_order.append(bound_fact_id)
            candidate_bindings[candidate_id] = {
                "candidate_id": candidate_id,
                "evidence_ids": evidence_ids,
                "verified_fact_id": fact_id,
            }
        themes.append(
            {
                "theme": _s(binding.get("theme")).strip(),
                "importance": _s(binding.get("importance")).strip(),
                "coverage_obligation": _s(binding.get("coverage_obligation")).strip(),
                "evidence_ids": list(dict.fromkeys(exact_evidence_ids)),
                **{
                    field: deepcopy(raw_theme[field])
                    for field in (
                        "required_evidence_ids",
                        "alternative_evidence_groups",
                    )
                    if field in raw_theme
                },
                "feasible_candidate_ids": feasible_ids,
                "merge_group": _s(binding.get("merge_group")).strip(),
                "verified_fact_ids": list(dict.fromkeys(theme_fact_ids)),
            }
        )

    authoritative_facts = []
    for fact_id in fact_ids_in_order:
        fact = fact_by_id[fact_id]
        authoritative_facts.append(
            {
                "fact_id": fact_id,
                "statement": _s(fact.get("statement")).strip(),
                "metric": deepcopy(fact.get("metric") or {}),
                "qualifiers": deepcopy(fact.get("qualifiers") or []),
            }
        )
    theme_fact_id_set = set(fact_ids_in_order)
    additional_admitted_facts: list[Dict[str, Any]] = []
    additional_fact_ids: set[str] = set()
    for candidate in candidate_insights:
        if not isinstance(candidate, dict):
            continue
        candidate_id = _s(candidate.get("id")).strip()
        primary_evidence_id = _s(candidate.get("evidence_id")).strip()
        fact_id = _s(candidate.get("verified_fact_id")).strip()
        verified_fact = candidate.get("verified_fact")
        if not fact_id and isinstance(verified_fact, dict):
            fact_id = _s(verified_fact.get("fact_id")).strip()
        if not fact_id:
            for evidence_id in [
                primary_evidence_id,
                *(
                    _s(value).strip()
                    for value in candidate.get("evidence_ids", [])
                    if _s(value).strip()
                ),
            ]:
                if evidence_id.startswith("verified-fact:"):
                    fact_id = evidence_id.removeprefix("verified-fact:")
                    break
        if not candidate_id or not primary_evidence_id or not fact_id:
            continue
        evidence_ids = [
            primary_evidence_id,
            *(_s(value).strip() for value in candidate.get("evidence_ids", [])),
        ]
        fact_bindings = [
            (value.removeprefix("verified-fact:"), value)
            for value in evidence_ids
            if value.startswith("verified-fact:")
        ]
        if fact_bindings and fact_id not in {item[0] for item in fact_bindings}:
            raise AppError(
                code="verified_editorial_candidate_binding_conflict",
                message="Editorial candidate fact does not match its evidence IDs",
                retryable=False,
                context={"candidate_id": candidate_id},
            )
        if not fact_bindings:
            fact_bindings = [(fact_id, primary_evidence_id)]
        for bound_fact_id, bound_evidence_id in fact_bindings:
            if (
                bound_fact_id in theme_fact_id_set
                or bound_fact_id in additional_fact_ids
                or bound_fact_id not in fact_by_id
            ):
                continue
            fact = fact_by_id[bound_fact_id]
            additional_admitted_facts.append(
                {
                    "fact_id": bound_fact_id,
                    "candidate_id": candidate_id,
                    "evidence_id": bound_evidence_id,
                    "statement": _s(fact.get("statement")).strip(),
                    "metric": deepcopy(fact.get("metric") or {}),
                    "qualifiers": deepcopy(fact.get("qualifiers") or []),
                }
            )
            additional_fact_ids.add(bound_fact_id)
    return {
        "themes": themes,
        "candidate_bindings": list(candidate_bindings.values()),
        "authoritative_facts": authoritative_facts,
        "additional_admitted_facts": additional_admitted_facts,
    }


def _repair_evidence_identity(value: Any) -> str:
    """Normalize a repair binding with the same finding-ID prefix rules as plans."""

    return normalize_text(value).removeprefix("evidence:findings:")


def _repair_verified_fact_identity(value: Any) -> str:
    identity = _repair_evidence_identity(value)
    if not identity:
        return ""
    return (
        identity
        if identity.startswith("verified-fact:")
        else f"verified-fact:{identity}"
    )


def _scoped_candidate_binding_ids(candidate: Dict[str, Any]) -> set[str]:
    identities = {
        _repair_evidence_identity(candidate.get("evidence_id")),
        *(
            _repair_evidence_identity(value)
            for value in candidate.get("evidence_ids") or []
        ),
        _repair_verified_fact_identity(candidate.get("verified_fact_id")),
    }
    verified_fact = candidate.get("verified_fact")
    if isinstance(verified_fact, dict):
        identities.add(_repair_verified_fact_identity(verified_fact.get("fact_id")))
    return {identity for identity in identities if identity}


def _scoped_material_gap_bindings(error_context: Dict[str, Any]) -> list[set[str]]:
    """Return only validated, source-bound material gap identities."""

    return [
        record["identities"] for record in _scoped_material_gap_records(error_context)
    ]


def _scoped_material_gap_records(error_context: Dict[str, Any]) -> list[Dict[str, Any]]:
    """Preserve validated gap bindings for deterministic scoped repair context."""

    raw_gaps = error_context.get("material_gaps")
    if not isinstance(raw_gaps, list):
        return []
    records: list[Dict[str, Any]] = []
    for gap in raw_gaps:
        if not isinstance(gap, dict) or not _s(gap.get("explanation")).strip():
            continue
        fact_ids = gap.get("verified_fact_ids")
        evidence_ids = gap.get("evidence_ids")
        if (
            not isinstance(fact_ids, list)
            or not isinstance(evidence_ids, list)
            or not fact_ids
            or not evidence_ids
        ):
            continue
        identities = {
            _repair_verified_fact_identity(value)
            for value in fact_ids
            if _repair_verified_fact_identity(value)
        }
        identities.update(
            _repair_evidence_identity(value)
            for value in evidence_ids
            if _repair_evidence_identity(value)
        )
        if identities:
            records.append(
                {
                    "identities": identities,
                    "verified_fact_ids": [
                        _s(value).strip() for value in fact_ids if _s(value).strip()
                    ],
                    "evidence_ids": [
                        _s(value).strip() for value in evidence_ids if _s(value).strip()
                    ],
                    "final_insight_ids": [
                        _s(value).strip()
                        for value in gap.get("final_insight_ids", [])
                        if _s(value).strip()
                    ],
                    "explanation": _s(gap.get("explanation")).strip(),
                }
            )
    return records


def _verified_semantic_repair_focal_facts(
    *,
    material_gaps: Any,
    repair_scope: Dict[str, Any],
    verified_facts: Sequence[Dict[str, Any]],
    candidate_insights: Sequence[Dict[str, Any]],
    current_insights: Sequence[Dict[str, Any]],
) -> list[Dict[str, Any]]:
    """Build compact source-bound fact context for one scoped repair."""

    if not isinstance(material_gaps, list):
        return []
    authorized_ids = {
        _s(value).strip()
        for value in repair_scope.get("authorized_candidate_ids", [])
        if _s(value).strip()
    }
    current_ids = {
        _s(insight.get("id")).strip()
        for insight in current_insights
        if isinstance(insight, dict) and _s(insight.get("id")).strip()
    }
    candidates = [
        candidate
        for candidate in candidate_insights
        if isinstance(candidate, dict)
        and _s(candidate.get("id")).strip() in authorized_ids
    ]

    facts_by_identity = {
        _repair_verified_fact_identity(fact.get("fact_id")): fact
        for fact in verified_facts
        if isinstance(fact, dict)
        and _repair_verified_fact_identity(fact.get("fact_id"))
        and _s(fact.get("statement")).strip()
    }
    focal_facts: list[Dict[str, Any]] = []
    for gap in material_gaps:
        if not isinstance(gap, dict):
            continue
        fact_ids = gap.get("verified_fact_ids")
        evidence_ids = gap.get("evidence_ids")
        explanation = _s(gap.get("explanation")).strip()
        if (
            not isinstance(fact_ids, list)
            or not isinstance(evidence_ids, list)
            or not explanation
        ):
            continue
        gap_identities = {
            _repair_verified_fact_identity(value)
            for value in fact_ids
            if _repair_verified_fact_identity(value)
        }
        gap_identities.update(
            _repair_evidence_identity(value)
            for value in evidence_ids
            if _repair_evidence_identity(value)
        )
        if not gap_identities:
            continue
        affected_final_ids = [
            _s(value).strip()
            for value in gap.get("final_insight_ids", [])
            if _s(value).strip() in current_ids
        ]
        for fact_identity, matching_fact in facts_by_identity.items():
            if fact_identity not in gap_identities:
                continue
            fact_evidence_identity = _repair_evidence_identity(fact_identity)
            fact_evidence_id = next(
                (
                    _s(value).strip()
                    for value in evidence_ids
                    if _repair_evidence_identity(value) == fact_evidence_identity
                ),
                "",
            )
            if not fact_evidence_id:
                continue
            matching_candidates = [
                candidate
                for candidate in candidates
                if _s(candidate.get("evidence_id")).strip()
                and fact_evidence_identity
                in {
                    _repair_evidence_identity(value)
                    for value in (
                        candidate.get("evidence_id"),
                        *(candidate.get("evidence_ids") or []),
                    )
                }
            ]
            if not matching_candidates:
                continue
            exact_candidate_ids = [
                _s(candidate.get("id")).strip() for candidate in matching_candidates
            ]
            exact_candidate_ids = list(
                dict.fromkeys(value for value in exact_candidate_ids if value)
            )
            focal_facts.append(
                {
                    "fact_id": _s(matching_fact.get("fact_id")).strip(),
                    "statement": _s(matching_fact.get("statement")).strip(),
                    "metric": deepcopy(matching_fact.get("metric")),
                    "qualifiers": deepcopy(matching_fact.get("qualifiers")),
                    "evidence_id": fact_evidence_id,
                    "authorized_candidate_ids": exact_candidate_ids,
                    "affected_final_insight_ids": affected_final_ids,
                    "gap_explanation": explanation,
                }
            )
    return focal_facts


def _build_semantic_repair_scope(
    *,
    editorial_plan: Dict[str, Any],
    assessment: Any,
    error_context: Dict[str, Any],
    current_insights: Sequence[Dict[str, Any]],
    candidate_insights: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Bind a semantic negative assessment to the smallest repairable roster."""

    payload = assessment if isinstance(assessment, dict) else {}
    diagnosis = _s(payload.get("diagnosis")).strip().casefold()
    recovery_action = _s(payload.get("recovery_action")).strip().casefold()
    if recovery_action == "replan" and diagnosis in {
        "redundant_optional_theme",
        "infeasible_plan",
    }:
        return {
            "mode": "replan",
            "targeted_insight_ids": [],
            "allowed_addition_candidate_ids": [],
            "authorized_candidate_ids": [],
            "authorized_evidence_ids": [],
            "affected_themes": [],
            "theme_scopes": [],
            "material_gap_scopes": [],
        }

    current_ids = [
        _s(insight.get("id")).strip()
        for insight in current_insights
        if isinstance(insight, dict) and _s(insight.get("id")).strip()
    ]
    current_id_set = set(current_ids)
    eligible_by_id = {
        _s(candidate.get("id")).strip(): candidate
        for candidate in eligible_final_insight_candidates(list(candidate_insights))
        if _s(candidate.get("id")).strip()
    }
    assessments = payload.get("theme_coverage")
    assessments = assessments if isinstance(assessments, list) else []
    assessment_by_theme = {
        normalize_text(item.get("theme")): item
        for item in assessments
        if isinstance(item, dict) and normalize_text(item.get("theme"))
    }
    context_target_ids: set[str] = set()
    for key in (
        "affected_insight_ids",
        "supporting_insight_ids",
        "invalid_insight_ids",
    ):
        values = error_context.get(key)
        if isinstance(values, list):
            context_target_ids.update(
                _s(value).strip() for value in values if _s(value).strip()
            )
    omitted_themes = {
        normalize_text(value)
        for value in error_context.get("omitted_themes", [])
        if _s(value).strip()
    }
    omitted_themes.update(
        normalize_text(value)
        for value in error_context.get("omitted_essential_themes", [])
        if _s(value).strip()
    )
    material_gap_records = _scoped_material_gap_records(error_context)

    targeted_ids: list[str] = []
    additions: list[str] = []
    authorized_evidence_ids: list[str] = []
    affected_themes: list[str] = []
    theme_scopes: list[Dict[str, Any]] = []
    planned_theme_identity_sets: list[set[str]] = []
    raw_themes = [
        theme for theme in editorial_plan.get("themes", []) if isinstance(theme, dict)
    ]
    for binding, raw_theme in zip(
        editorial_plan_theme_bindings(editorial_plan), raw_themes, strict=True
    ):
        theme = _s(binding.get("theme")).strip()
        theme_key = normalize_text(theme)
        theme_identity_set = {
            _repair_evidence_identity(value)
            for value in (
                *binding.get("reference_keys", set()),
                *binding.get("coverage_keys", set()),
            )
            if _repair_evidence_identity(value)
        }
        planned_theme_identity_sets.append(theme_identity_set)
        assessment_item = assessment_by_theme.get(theme_key)
        status = _s((assessment_item or {}).get("status")).strip().casefold()
        supporting_ids = {
            _s(value).strip()
            for value in (assessment_item or {}).get("supporting_insight_ids", [])
            if _s(value).strip()
        }
        binding_candidate_ids = [
            candidate_id
            for candidate_id in binding.get("feasible_candidate_ids", [])
            if candidate_id in eligible_by_id
        ]
        binding_target_ids = [
            insight_id
            for insight_id in current_ids
            if insight_id in binding_candidate_ids
            and (
                insight_id in context_target_ids
                or (status in {"partial", "uncovered"} and insight_id in supporting_ids)
            )
        ]
        if status in {"partial", "uncovered"} and not binding_target_ids:
            binding_target_ids = [
                insight_id
                for insight_id in current_ids
                if insight_id in context_target_ids
                and insight_id in binding_candidate_ids
            ]
        if status == "uncovered" and not supporting_ids and not binding_target_ids:
            binding_target_ids = [
                insight_id
                for insight_id in current_ids
                if insight_id in binding_candidate_ids
            ]
        # A validated material gap may identify a source-bound candidate even
        # when the model marked its planned theme as covered.  Keep the
        # authorization exact: revise the matching current ID or add the
        # matching unselected candidate only.
        binding_additions: list[str] = []
        theme_evidence_ids = {
            _repair_evidence_identity(value)
            for value in binding.get("reference_keys", set())
            if _repair_evidence_identity(value)
        }
        theme_evidence_ids.update(
            _repair_evidence_identity(value)
            for value in binding.get("coverage_keys", set())
            if _repair_evidence_identity(value)
        )
        if material_gap_records:
            for gap_record in material_gap_records:
                gap_ids = gap_record["identities"]
                if not gap_ids.intersection(theme_evidence_ids):
                    continue
                for candidate_id in binding_candidate_ids:
                    candidate_ids = _scoped_candidate_binding_ids(
                        eligible_by_id[candidate_id]
                    )
                    if not (
                        candidate_ids.intersection(gap_ids)
                        and candidate_ids.intersection(theme_evidence_ids)
                    ):
                        continue
                    if candidate_id in current_id_set:
                        if candidate_id not in binding_target_ids:
                            binding_target_ids.append(candidate_id)
                    else:
                        binding_additions.append(candidate_id)
        is_affected = (
            bool(binding_target_ids)
            or bool(binding_additions)
            or status in {"partial", "uncovered"}
        )
        if not is_affected and theme_key in omitted_themes:
            status = "uncovered"
            is_affected = True
        if not is_affected:
            continue
        affected_themes.append(theme)
        binding_evidence_ids = [
            _s(value).strip()
            for value in raw_theme.get("evidence_ids", [])
            if _s(value).strip()
        ]
        for candidate_id in binding_candidate_ids:
            candidate = eligible_by_id[candidate_id]
            binding_evidence_ids.extend(
                _s(value).strip()
                for value in (
                    candidate.get("evidence_id"),
                    *(candidate.get("evidence_ids") or []),
                )
                if _s(value).strip()
            )
        binding_evidence_ids = list(dict.fromkeys(binding_evidence_ids))
        authorized_evidence_ids.extend(binding_evidence_ids)
        targeted_ids.extend(binding_target_ids)
        # An uncovered theme with no model-supported IDs may authorize both
        # revision of an existing feasible row and addition of feasible rows
        # that are not in the current roster.  The scoped patch validator and
        # merge preserve every other row and let the model choose which of
        # these source-bound alternatives is needed.
        if status == "uncovered" and not supporting_ids:
            binding_additions.extend(
                candidate_id
                for candidate_id in binding_candidate_ids
                if candidate_id not in current_id_set
            )
        binding_additions = list(dict.fromkeys(binding_additions))
        additions.extend(binding_additions)
        theme_scopes.append(
            {
                "theme": theme,
                "status": status,
                "importance": _s(binding.get("importance")).strip(),
                "coverage_obligation": _s(binding.get("coverage_obligation")).strip(),
                "evidence_ids": sorted(set(binding_evidence_ids)),
                "feasible_candidate_ids": binding_candidate_ids,
                "targeted_insight_ids": list(dict.fromkeys(binding_target_ids)),
                "allowed_addition_candidate_ids": binding_additions,
            }
        )

    material_gap_scopes: list[Dict[str, Any]] = []
    for gap_record in material_gap_records:
        gap_ids = gap_record["identities"]
        gap_evidence_ids = {
            _repair_evidence_identity(value)
            for value in gap_record["evidence_ids"]
            if _repair_evidence_identity(value)
        }
        exact_candidates = [
            candidate
            for candidate in eligible_by_id.values()
            if _scoped_candidate_binding_ids(candidate).intersection(gap_ids)
            and _s(candidate.get("evidence_id")).strip()
            and any(
                _repair_evidence_identity(value) in gap_evidence_ids
                for value in (
                    candidate.get("evidence_id"),
                    *(candidate.get("evidence_ids") or []),
                )
            )
        ]
        exact_candidate_ids = [
            _s(candidate.get("id")).strip()
            for candidate in exact_candidates
            if _s(candidate.get("id")).strip()
        ]
        exact_candidate_ids = list(dict.fromkeys(exact_candidate_ids))
        gap_final_ids = set(gap_record["final_insight_ids"])
        gap_target_ids = [
            insight_id
            for insight_id in current_ids
            if insight_id in exact_candidate_ids
            and (not gap_final_ids or insight_id in gap_final_ids)
        ]
        gap_additions = [
            candidate_id
            for candidate_id in exact_candidate_ids
            if candidate_id not in current_id_set
        ]
        gap_authorized_ids = list(dict.fromkeys(gap_target_ids + gap_additions))
        gap_authorized_evidence_ids = [
            _s(value).strip()
            for candidate in exact_candidates
            if _s(candidate.get("id")).strip() in gap_authorized_ids
            for value in (
                candidate.get("evidence_id"),
                *(candidate.get("evidence_ids") or []),
            )
            if _s(value).strip()
        ]
        targeted_ids.extend(gap_target_ids)
        additions.extend(gap_additions)
        authorized_evidence_ids.extend(gap_authorized_evidence_ids)
        material_gap_scopes.append(
            {
                "theme": "",
                "scope_type": "material_report_completeness",
                "status": (
                    "partially_mapped"
                    if any(
                        gap_ids.intersection(theme_ids)
                        for theme_ids in planned_theme_identity_sets
                    )
                    else "unmapped"
                ),
                "importance": "report",
                "coverage_obligation": gap_record["explanation"],
                "evidence_ids": list(gap_record["evidence_ids"]),
                "verified_fact_ids": list(gap_record["verified_fact_ids"]),
                "gap_explanation": gap_record["explanation"],
                "feasible_candidate_ids": exact_candidate_ids,
                "targeted_insight_ids": gap_target_ids,
                "allowed_addition_candidate_ids": gap_additions,
                "authorized_candidate_ids": gap_authorized_ids,
            }
        )

    # Assessment diagnostics can identify an affected existing entry without
    # repeating the theme row.  Keep it local only when it is source-bound to a
    # feasible candidate in the accepted plan.
    for insight_id in context_target_ids:
        if (
            insight_id in current_id_set
            and insight_id not in targeted_ids
            and any(
                insight_id in scope["feasible_candidate_ids"] for scope in theme_scopes
            )
        ):
            targeted_ids.append(insight_id)

    targeted_ids = list(dict.fromkeys(targeted_ids))
    additions = list(dict.fromkeys(additions))
    authorized_evidence_ids = list(dict.fromkeys(authorized_evidence_ids))
    scopes = [*theme_scopes, *material_gap_scopes]
    if (
        recovery_action != "targeted_rewrite"
        or not scopes
        or not (targeted_ids or additions)
    ):
        return {
            "mode": "fail_closed",
            "targeted_insight_ids": targeted_ids,
            "allowed_addition_candidate_ids": additions,
            "authorized_candidate_ids": list(dict.fromkeys(targeted_ids + additions)),
            "authorized_evidence_ids": authorized_evidence_ids,
            "affected_themes": list(dict.fromkeys(affected_themes)),
            "theme_scopes": theme_scopes,
            "material_gap_scopes": material_gap_scopes,
        }
    return {
        "mode": "targeted_rewrite",
        "targeted_insight_ids": targeted_ids,
        "allowed_addition_candidate_ids": additions,
        "authorized_candidate_ids": list(dict.fromkeys(targeted_ids + additions)),
        "authorized_evidence_ids": authorized_evidence_ids,
        "affected_themes": list(dict.fromkeys(affected_themes)),
        "theme_scopes": theme_scopes,
        "material_gap_scopes": material_gap_scopes,
    }


def _validate_scoped_insight_patch(
    payload: Dict[str, Any],
    *,
    repair_scope: Dict[str, Any],
    candidate_insights: Sequence[Dict[str, Any]],
) -> None:
    """Validate only the identity/provenance contract of a localized patch."""

    patch = payload.get("insights_final") if isinstance(payload, dict) else None
    if not isinstance(patch, list) or not patch:
        raise AppError(
            code="artifact_final_insight_repair_invalid",
            message="Localized final-insight repair must return a non-empty patch",
            retryable=False,
            context={
                "rule_id": "verified_insight_repair.nonempty_patch",
                "field": "insights_final",
                "status": "empty",
            },
        )
    for item in patch:
        if (
            not isinstance(item, dict)
            or not _s(item.get("id")).strip()
            or not _s(item.get("text")).strip()
        ):
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message=(
                    "Localized final-insight repair entries require stable IDs and text"
                ),
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.entry_shape",
                    "field": "insights_final.entry",
                    "invalid_insight_ids": [_s(item.get("id")).strip()]
                    if isinstance(item, dict) and _s(item.get("id")).strip()
                    else [],
                },
            )
    ids = [_s(item.get("id")).strip() for item in patch]
    if len(ids) != len(set(ids)):
        raise AppError(
            code="artifact_final_insight_repair_invalid",
            message="Localized final-insight repair contains duplicate IDs",
            retryable=False,
            context={
                "rule_id": "verified_insight_repair.duplicate_ids",
                "field": "insights_final.id",
                "duplicate_insight_ids": sorted(
                    {item for item in ids if ids.count(item) > 1}
                ),
            },
        )
    targeted_ids = {
        _s(value).strip()
        for value in repair_scope.get("targeted_insight_ids", [])
        if _s(value).strip()
    }
    additions = {
        _s(value).strip()
        for value in repair_scope.get("allowed_addition_candidate_ids", [])
        if _s(value).strip()
    }
    authorized_ids = targeted_ids | additions
    candidate_by_id = {
        _s(candidate.get("id")).strip(): candidate
        for candidate in eligible_final_insight_candidates(list(candidate_insights))
        if _s(candidate.get("id")).strip()
    }
    allowed_evidence_ids = {
        normalize_text(value)
        for value in repair_scope.get("authorized_evidence_ids", [])
        if _s(value).strip()
    }
    for item_id, item in zip(ids, patch, strict=True):
        if item_id not in authorized_ids:
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message="Localized final-insight repair changed an unauthorized ID",
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.authorized_id",
                    "field": "insights_final.id",
                    "invalid_insight_ids": [item_id],
                },
            )
        candidate = candidate_by_id.get(item_id)
        if candidate is None:
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message=(
                    "Localized final-insight repair selected an ineligible candidate"
                ),
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.eligible_candidate",
                    "field": "insights_final.id",
                    "invalid_insight_ids": [item_id],
                },
            )
        primary = _s(item.get("evidence_id")).strip()
        candidate_primary = _s(candidate.get("evidence_id")).strip()
        if normalize_text(primary) != normalize_text(candidate_primary):
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message=(
                    "Localized final-insight repair changed the primary evidence "
                    "binding"
                ),
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.primary_evidence",
                    "field": "insights_final.evidence_id",
                    "mismatched_primary_evidence_ids": [item_id],
                },
            )
        evidence_ids = [primary, *(item.get("evidence_ids") or [])]
        if any(
            normalize_text(value) not in allowed_evidence_ids for value in evidence_ids
        ):
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message=(
                    "Localized final-insight repair used evidence outside its scope"
                ),
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.supporting_evidence",
                    "field": "insights_final.evidence_ids",
                    "invalid_insight_ids": [item_id],
                    "unauthorized_evidence_ids": [
                        value
                        for value in evidence_ids
                        if normalize_text(value) not in allowed_evidence_ids
                    ],
                },
            )
        raw_metric = item.get("metric")
        if isinstance(raw_metric, dict):
            authoritative = restore_artifact_insight_factual_fields(
                item,
                list(candidate_insights),
                preserve_unknown_metric_fields=True,
            )
            authoritative_metric = authoritative.get("metric")
            if isinstance(authoritative_metric, dict):
                conflicts = {
                    field_name: raw_metric[field_name]
                    for field_name in PROTECTED_METRIC_FIELDS
                    if field_name in raw_metric
                    and raw_metric[field_name] not in (None, "", [], {})
                    and raw_metric[field_name] != authoritative_metric.get(field_name)
                }
                if conflicts:
                    raise AppError(
                        code="artifact_final_insight_repair_invalid",
                        message=(
                            "Localized final-insight repair changed protected factual "
                            "fields"
                        ),
                        retryable=False,
                        context={
                            "rule_id": "verified_insight_repair.protected_metric",
                            "field": "insights_final.metric",
                            "invalid_insight_ids": [item_id],
                            "protected_dimensions": sorted(conflicts),
                        },
                    )

    try:
        validate_final_insight_candidate_lineage(
            final_insights=patch,
            candidate_insights=list(candidate_insights),
        )
    except AppError as exc:
        source_context = exc.context if isinstance(exc.context, dict) else {}
        context: dict[str, Any] = {
            "rule_id": "verified_insight_repair.lineage",
            "field": "insights_final",
        }
        for key in (
            "invalid_insight_ids",
            "duplicate_insight_ids",
            "mismatched_primary_evidence_ids",
            "unauthorized_evidence_ids",
        ):
            value = source_context.get(key)
            if isinstance(value, list) and value:
                context[key] = [
                    str(item).strip() for item in value if str(item).strip()
                ]
        raise AppError(
            code="artifact_final_insight_repair_invalid",
            message=(
                "Localized final-insight repair failed candidate lineage validation"
            ),
            retryable=False,
            context=context,
        ) from exc


def _merge_scoped_insight_repair(
    *,
    current_insights: Sequence[Dict[str, Any]],
    repaired_insights: Sequence[Dict[str, Any]],
    repair_scope: Dict[str, Any],
    raw_repaired_insights: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Apply a validated patch without changing unrelated roster entries."""

    current = [deepcopy(item) for item in current_insights]
    patch = [deepcopy(item) for item in repaired_insights]
    raw_patch = (
        [deepcopy(item) for item in raw_repaired_insights]
        if raw_repaired_insights is not None
        else patch
    )
    current_ids = [
        _s(item.get("id")).strip() for item in current if isinstance(item, dict)
    ]
    patch_ids = [_s(item.get("id")).strip() for item in patch if isinstance(item, dict)]
    all_ids = current_ids + patch_ids
    if len(current_ids) != len(set(current_ids)) or len(patch_ids) != len(
        set(patch_ids)
    ):
        raise AppError(
            code="artifact_final_insight_repair_invalid",
            message="Localized final-insight repair cannot merge duplicate IDs",
            retryable=False,
            context={
                "rule_id": "verified_insight_repair.merge_duplicates",
                "field": "insights_final.id",
                "duplicate_insight_ids": sorted(
                    {
                        item_id
                        for item_id in all_ids
                        if item_id and all_ids.count(item_id) > 1
                    }
                ),
            },
        )
    targeted_ids = {
        _s(value).strip()
        for value in repair_scope.get("targeted_insight_ids", [])
        if _s(value).strip()
    }
    additions = {
        _s(value).strip()
        for value in repair_scope.get("allowed_addition_candidate_ids", [])
        if _s(value).strip()
    }
    current_id_set = set(current_ids)
    for item_id in patch_ids:
        if item_id in current_id_set and item_id not in targeted_ids:
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message="Localized final-insight repair mutated an unaffected entry",
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.unaffected_entry",
                    "field": "insights_final.id",
                    "invalid_insight_ids": [item_id],
                    "status": "unaffected_mutation",
                },
            )
        if item_id not in current_id_set and item_id not in additions:
            raise AppError(
                code="artifact_final_insight_repair_invalid",
                message="Localized final-insight repair added an unauthorized entry",
                retryable=False,
                context={
                    "rule_id": "verified_insight_repair.unauthorized_addition",
                    "field": "insights_final.id",
                    "invalid_insight_ids": [item_id],
                    "status": "unauthorized_addition",
                },
            )
    patch_by_id = dict(zip(patch_ids, patch, strict=True))
    raw_patch_by_id = {
        _s(item.get("id")).strip(): item
        for item in raw_patch
        if isinstance(item, dict) and _s(item.get("id")).strip()
    }

    def merge_existing_item(
        item_id: str, current_item: Dict[str, Any]
    ) -> Dict[str, Any]:
        normalized_item = patch_by_id.get(item_id)
        if normalized_item is None:
            return current_item
        raw_item = raw_patch_by_id.get(item_id, normalized_item)
        merged_item = deepcopy(current_item)
        for field_name in raw_item:
            if field_name in {"id"}:
                value = normalized_item.get(field_name, raw_item[field_name])
            elif raw_item[field_name] in (None, "", [], {}):
                # Explicit empty values are intentional patch operations.  Do
                # not let normalization-generated defaults turn them into a
                # request to preserve the prior editorial field.
                value = deepcopy(raw_item[field_name])
            else:
                value = deepcopy(normalized_item.get(field_name, raw_item[field_name]))
            merged_item[field_name] = value
        return merged_item

    merged = [
        merge_existing_item(item_id, item)
        for item_id, item in zip(current_ids, current, strict=True)
    ]
    merged.extend(
        item
        for item_id, item in zip(patch_ids, patch, strict=True)
        if item_id not in current_id_set
    )
    if merged == current:
        raise AppError(
            code="artifact_final_insight_repair_invalid",
            message="Localized final-insight repair did not change the roster",
            retryable=False,
            context={
                "rule_id": "verified_insight_repair.merge",
                "field": "insights_final",
                "status": "unchanged",
            },
        )
    return merged


ArtifactTaskRenderer = Callable[[ArtifactRenderTask], Dict[str, Any]]
ArtifactStepExecutor = Callable[
    [Sequence[ArtifactRenderTask], ArtifactTaskRenderer, RunContext, str],
    Dict[str, Dict[str, Any]],
]
ArtifactTaskSubmitter = Callable[
    [ArtifactRenderTask, ArtifactTaskRenderer, RunContext, str],
    Future[Dict[str, Any]],
]


class PromptFamilyUsageTelemetry(TypedDict):
    """Bounded model-usage accounting for one artifact prompt family."""

    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    actual_model_calls: int
    execution_time_ms: int
    expected_input_tokens: int


class PromptFamilyReuseTelemetry(TypedDict):
    """Bounded reuse decision and usage telemetry persisted with artifacts."""

    requested_families: list[str]
    reused_families: list[str]
    regenerated_families: list[str]
    regeneration_reasons: dict[str, str]
    model_calls_avoided: int
    actual_model_calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    execution_time_ms: int
    family_usage: dict[str, PromptFamilyUsageTelemetry]


class _ThemeCoverageDiagnostic(TypedDict):
    theme: str
    priority: Any
    fact_ids: List[str]


class _ModelThemeAssessment(TypedDict):
    theme: str
    status: str
    resolution: str
    importance: str
    supporting_insight_ids: List[str]
    reason: str


_ARTIFACT_FAMILY_ROOTS = {
    "report_vs/artifacts/editorial_plan": "editorial_plan",
    "report_vs/artifacts/summary": "summary",
    "report_vs/artifacts/insights_candidates": "insights_candidates",
    "report_vs/artifacts/quotes": "quotes_final",
    "report_vs/artifacts/insights_final": "insights_final",
    "report_vs/artifacts/editorial_theme_coverage": "theme_coverage",
    "report_vs/artifacts/cover_semantics": "cover_semantics",
    "report_vs/artifacts/expert_comment": "expert_comment",
    "report_vs/artifacts/linkedin_post": "linkedin_post",
}
_SOFT_COPY_NAMESPACES = {
    "report_vs/artifacts/summary": "summary",
    "report_vs/artifacts/expert_comment": "expert_comment",
    "report_vs/artifacts/linkedin_post": "linkedin_post",
}
_QUOTE_FAST_PATH_PRODUCER = "deterministic_quote_fast_path"
_QUOTE_FAST_PATH_VERSION = "1.0"


def _quote_candidate_pool_plan(
    evidence_packs: Dict[str, Any],
) -> tuple[str, list[dict[str, Any]], str, bool]:
    raw_pack = evidence_packs.get("quote_candidates")
    if not isinstance(raw_pack, dict):
        return "held", [], "quote_candidate_pack_missing", False
    raw_status = raw_pack.get("family_status")
    if not isinstance(raw_status, dict):
        # Preserve the legacy model path for older retained packs without status.
        return "model", [], "quote_candidate_status_missing", True
    if (
        str(raw_status.get("family") or "") != "quote_candidates"
        or str(raw_status.get("source") or "") != "evidence_pack"
    ):
        return "held", [], "quote_candidate_status_invalid", False
    status = str(raw_status.get("status") or "").strip().casefold()
    reason = str(raw_status.get("reason") or "").strip()
    raw_candidates = raw_pack.get("quote_candidates")
    if not isinstance(raw_candidates, list):
        return "held", [], "quote_candidate_list_missing", False
    if status == "abstained":
        if not raw_candidates and reason:
            return "complete_empty", [], "quote_candidates_not_found", False
        return "held", [], "quote_abstention_incomplete", False
    if status != "generated":
        return "held", [], f"quote_candidate_status_{status or 'missing'}", False
    if not raw_candidates:
        return "held", [], "generated_quote_candidate_list_empty", False

    eligible: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    by_text: dict[str, str] = {}
    for raw_candidate in raw_candidates:
        if not isinstance(raw_candidate, dict):
            return "held", [], "quote_candidate_invalid", False
        quote_id = str(
            raw_candidate.get("id") or raw_candidate.get("evidence_id") or ""
        ).strip()
        text = str(raw_candidate.get("text") or "")
        source = str(raw_candidate.get("source") or "").strip()
        page = raw_candidate.get("page")
        if (
            not quote_id
            or not text.strip()
            or (
                page is not None
                and (not isinstance(page, int) or isinstance(page, bool))
            )
        ):
            return "held", [], "quote_candidate_incomplete", False
        if page is not None and page < 1:
            return "held", [], "quote_candidate_location_invalid", False
        if not source or source.casefold() in {"unknown", "unspecified"}:
            return "model", [], "quote_attribution_ambiguous", False
        candidate = {**raw_candidate, "id": quote_id, "source": source}
        previous_id = by_id.get(quote_id)
        if previous_id is not None:
            if (
                previous_id.get("text") == text
                and str(previous_id.get("source") or "").casefold() == source.casefold()
                and previous_id.get("page") == page
            ):
                continue
            return "model", [], "quote_id_conflict", False
        text_key = " ".join(text.split()).casefold()
        previous_source = by_text.get(text_key)
        if previous_source is not None:
            if previous_source != source.casefold():
                return "model", [], "quote_attribution_conflict", False
            continue
        by_id[quote_id] = candidate
        by_text[text_key] = source.casefold()
        eligible.append(candidate)
    if len(eligible) > 3:
        return "model", [], "quote_pool_exceeds_fast_path_limit", True
    return "fast_path", eligible, "", False


def _render_insights_candidates_or_defer_to_fallback(
    task: ArtifactRenderTask, renderer: ArtifactTaskRenderer
) -> Dict[str, Any]:
    """Allow only candidate JSON exhaustion to fall back to approved evidence."""
    try:
        return renderer(task)
    except StructuredOutputFailure as exc:
        if task.step_name != "insights_candidates":
            raise
        logger.warning(
            log_event(
                task.ctx,
                role="generator",
                event="artifact_insights_candidates_deferred_to_source_fallback",
                module=logger.name,
                fields={
                    "failure_code": exc.code,
                    "repair_attempt": exc.context.get("repair_attempt", 0),
                },
            )
        )
        attempt_diagnostics = exc.context.get("attempt_diagnostics")
        attempt_diagnostics = (
            deepcopy(attempt_diagnostics)
            if isinstance(attempt_diagnostics, list)
            else []
        )
        final_attempt = (
            attempt_diagnostics[-1]
            if attempt_diagnostics and isinstance(attempt_diagnostics[-1], dict)
            else {}
        )
        final_structure = final_attempt.get("artifact_response_structure")
        final_structure = (
            deepcopy(final_structure)
            if isinstance(final_structure, dict)
            else {
                "expected_root_present": None,
                "root_value_type": "unavailable",
                "raw_candidate_count": 0,
                "normalized_candidate_count": 0,
                "location_only_candidates_removed": 0,
                "invalid_evidence_reference_candidates_rejected": 0,
            }
        )
        deferred: Dict[str, Any] = {
            "insights_candidates": [],
            "_deferred_to_source_fallback": True,
            "_artifact_response_structure": final_structure,
            "_structured_output_recovery": {
                "attempts": min(
                    3, max(1, int(exc.context.get("repair_attempt", 0) or 0) + 1)
                ),
                "disposition": "recovery_exhausted",
                "error_class": str(
                    exc.context.get("error_class")
                    or exc.code
                    or "structured_output_failure"
                ),
            },
        }
        if attempt_diagnostics:
            deferred["_structured_output_attempt_diagnostics"] = attempt_diagnostics
        return deferred


def _candidate_selection_covers_plan(
    candidates: Sequence[Dict[str, Any]],
    editorial_plan: Dict[str, Any],
    required_count: int,
    *,
    source_findings: Any = None,
    evidence_fidelity: Any = None,
) -> bool:
    """Return whether the primary candidate set meets the existing minimum."""

    if len(candidates) < required_count:
        return False
    candidate_evidence_ids = {
        normalize_text(candidate.get("evidence_id")).removeprefix("evidence:findings:")
        for candidate in candidates
        if isinstance(candidate, dict) and normalize_text(candidate.get("evidence_id"))
    }
    for binding in editorial_plan_theme_bindings(
        editorial_plan,
        source_findings=source_findings,
        eligible_finding_ids=supported_fidelity_evidence_ids(evidence_fidelity),
    ):
        theme_evidence_ids = set(binding["coverage_keys"])
        if theme_evidence_ids and not candidate_evidence_ids.intersection(
            theme_evidence_ids
        ):
            return False
    return True


def _canonical_finding_evidence_key(value: Any) -> str:
    """Compare finding IDs across their public and namespaced forms."""

    return normalize_text(value).removeprefix("evidence:findings:")


def _execute_artifact_tasks_serial(
    tasks: Sequence[ArtifactRenderTask],
    render_task: ArtifactTaskRenderer,
    ctx: RunContext,
    batch_name: str,
) -> Dict[str, Dict[str, Any]]:
    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_step_batch_serial",
            module=logger.name,
            fields={
                "batch_name": batch_name,
                "steps": [task.step_name for task in tasks],
            },
        )
    )
    return {task.step_name: render_task(task) for task in tasks}


def _collect_completed_artifact_tasks(
    pending: Dict[str, Future],
    completed: Dict[str, Dict[str, Any]],
    *,
    step_executor: Any,
) -> List[str]:
    """Collect one completion wave and cancel queued work on its first error."""
    if not pending:
        return []
    done, _ = wait(tuple(pending.values()), return_when=FIRST_COMPLETED)
    order = {
        name: index
        for index, name in enumerate(
            (
                "summary",
                "insights_candidates",
                "quotes",
                "insights_final",
                "expert_comment",
                "linkedin_post",
                "cover_semantics",
            )
        )
    }
    names = sorted(
        (name for name, future in pending.items() if future in done),
        key=lambda name: (order.get(name, len(order)), name),
    )
    for name in names:
        future = pending.pop(name)
        try:
            completed[name] = future.result()
        except Exception:
            for queued in pending.values():
                queued.cancel()
            cancel_pending = getattr(step_executor, "cancel_pending", None)
            if callable(cancel_pending):
                cancel_pending()
            raise
    return names


def _summary_prioritized_evidence_json(
    evidence_packs: Dict[str, Any], editorial_plan: Dict[str, Any]
) -> str:
    """Put direct findings for the first theme ahead of broader source context."""

    themes = editorial_plan.get("themes") or []
    first_theme = next(
        (
            theme
            for theme in themes
            if isinstance(theme, dict) and theme.get("priority") == 1
        ),
        None,
    )
    priority_ids = [
        str(evidence_id).strip().casefold()
        for evidence_id in (first_theme or {}).get("evidence_ids", [])
        if str(evidence_id).strip()
    ]
    findings_pack = evidence_packs.get("findings")
    if not priority_ids or not isinstance(findings_pack, dict):
        return _dump_json(evidence_packs)
    findings = findings_pack.get("findings")
    if not isinstance(findings, list):
        return _dump_json(evidence_packs)

    def priority(row: Any) -> int:
        if not isinstance(row, dict):
            return len(priority_ids)
        identifiers = {
            str(row.get("id") or "").strip().casefold(),
            str(row.get("section_id") or "").strip().casefold(),
        }
        return next(
            (
                index
                for index, evidence_id in enumerate(priority_ids)
                if evidence_id in identifiers
            ),
            len(priority_ids),
        )

    ordered = sorted(findings, key=priority)
    if ordered == findings:
        return _dump_json(evidence_packs)
    return _dump_json(
        {
            "findings": {**findings_pack, "findings": ordered},
            **{
                key: value for key, value in evidence_packs.items() if key != "findings"
            },
        }
    )


def _selected_verified_summary_evidence_json(
    *,
    final_insights: Sequence[Dict[str, Any]],
    verified_facts: Sequence[Dict[str, Any]],
) -> str:
    """Build the verified summary context from exact selected fact bindings."""

    facts_by_id = {
        _s(fact.get("fact_id")).strip(): fact
        for fact in verified_facts
        if isinstance(fact, dict) and _s(fact.get("fact_id")).strip()
    }
    selected_facts: dict[str, Dict[str, Any]] = {}
    unresolved_evidence_ids: list[str] = []
    for insight in final_insights:
        if not isinstance(insight, dict):
            continue
        supporting_evidence_ids = insight.get("evidence_ids")
        evidence_ids = [
            _s(insight.get("evidence_id")).strip(),
            *[
                _s(value).strip()
                for value in (
                    supporting_evidence_ids
                    if isinstance(supporting_evidence_ids, list)
                    else []
                )
                if _s(value).strip()
            ],
        ]
        for evidence_id in dict.fromkeys(evidence_ids):
            if not evidence_id.startswith(VERIFIED_FACT_EVIDENCE_PREFIX):
                unresolved_evidence_ids.append(evidence_id)
                continue
            fact_id = evidence_id.removeprefix(VERIFIED_FACT_EVIDENCE_PREFIX)
            fact = facts_by_id.get(fact_id)
            if fact is None:
                unresolved_evidence_ids.append(evidence_id)
                continue
            selected_facts[fact_id] = fact
    if unresolved_evidence_ids:
        raise AppError(
            code="artifact_final_insight_lineage_invalid",
            message=(
                "Verified summary evidence must resolve every selected insight "
                "binding to an admitted verified fact"
            ),
            retryable=False,
            context={
                "unresolved_verified_evidence_ids": list(
                    dict.fromkeys(unresolved_evidence_ids)
                )
            },
        )
    return _dump_json(canonical_verified_evidence_packs(selected_facts))


def _semantic_theme_coverage_insights_json(
    final_insights: List[Dict[str, Any]],
    *,
    authoritative_facts: Sequence[Dict[str, Any]] | None = None,
) -> str:
    """Expose final copy with its complete authoritative fact relationship."""

    fact_by_evidence_id = {
        f"verified-fact:{_s(fact.get('fact_id')).strip()}": fact
        for fact in authoritative_facts or []
        if isinstance(fact, dict) and _s(fact.get("fact_id")).strip()
    }
    verified_mode = authoritative_facts is not None
    rendered_insights = []
    for insight in final_insights:
        item = {
            key: insight[key]
            for key in (
                "id",
                "text",
                "so_what",
                "now_what",
                "evidence_id",
                "evidence_ids",
                "metric",
                "metric_public_copy",
                "coverage_role",
                "report_type_lens",
            )
            if key in insight
        }
        raw_evidence_ids = insight.get("evidence_ids")
        additional_evidence_ids = (
            raw_evidence_ids if isinstance(raw_evidence_ids, list) else []
        )
        evidence_ids = [
            _s(insight.get("evidence_id")).strip(),
            *[
                _s(value).strip()
                for value in additional_evidence_ids
                if _s(value).strip()
            ],
        ]
        authorities = [
            fact_by_evidence_id[evidence_id]
            for evidence_id in dict.fromkeys(evidence_ids)
            if evidence_id in fact_by_evidence_id
        ]
        if authorities:
            item["verified_fact_ids"] = [
                _s(authority.get("fact_id")).strip() for authority in authorities
            ]
            if len(authorities) == 1:
                authority = authorities[0]
                item["metric"] = deepcopy(authority.get("metric") or {})
                item["verified_fact_id"] = _s(authority.get("fact_id")).strip()
                item["verified_proposition"] = _s(authority.get("statement")).strip()
            else:
                item.pop("metric", None)
                item.pop("verified_fact_id", None)
                item.pop("verified_proposition", None)
        elif verified_mode:
            item.pop("metric", None)
        rendered_insights.append(item)

    return _dump_json(rendered_insights)


def generate_artifacts(
    report_id: str,
    doc_map: Dict[str, Any],
    evidence_packs: Dict[str, Any],
    settings: AppSettings,
    *,
    report_name: Optional[str] = None,
    md5: Optional[str] = None,
    vector_store_id: Optional[str] = None,
    vector_store_content_hash: Optional[str] = None,
    source_status: Optional[Dict[str, Any]] = None,
    categories: Optional[List[str]] = None,
    category_ids: Optional[List[str]] = None,
    ctx: Optional[RunContext] = None,
    publisher_name: str = "",
    source_url: str = "",
    openai_client=None,
    prompt_client=prompt_service,
    analysis_store=report_analysis_store_service,
    artifact_step_executor: Optional[ArtifactStepExecutor] = None,
    prompt_family_reuse_reader=read_reusable_prompt_family,
    visual_authority_admitter: Optional[
        Callable[[Sequence[Dict[str, Any]]], Any]
    ] = None,
    coverage_gap_challenger: Optional[
        Callable[
            [EditorialCoverageChallengeRequest], EditorialCoverageChallengeResponse
        ]
    ] = None,
    provisional_evidence: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ctx = ctx or new_run_context(task_id=f"artifacts:{report_id}")
    # MD5 remains available for artifact cache operations below, but never as
    # prompt-family provenance.
    source_identity_id = str(ctx.source_identity_id or "").strip()
    openai_client = require_injected_model_client(
        openai_client,
        scope="artifact_generator",
    )
    artifact_generation_started_at = perf_counter()
    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_generate_start",
            module=logger.name,
            fields={"report_id": report_id, "has_vector_store": bool(vector_store_id)},
        )
    )
    safe_doc_map = doc_map or {}
    safe_evidence = evidence_packs or {}
    provisional_mode = visual_authority_admitter is not None and isinstance(
        provisional_evidence, dict
    )
    if provisional_mode and provisional_evidence is not None:
        safe_evidence = deepcopy(safe_evidence)
        provisional_entries = provisional_evidence.get("findings", [])
        provisional_findings = [
            deepcopy(entry["finding"])
            for entry in provisional_entries
            if isinstance(entry, dict) and isinstance(entry.get("finding"), dict)
        ]
        safe_evidence["findings"] = {"findings": provisional_findings}
        safe_evidence.pop("evidence_fidelity", None)
    active_doc_map = safe_doc_map
    active_evidence = safe_evidence
    reference_evidence_packs = {**active_evidence, "doc_map": active_doc_map}
    # Bounded aliases for the insight/metric-spine identifiers that the
    # soft-copy prompt context itself exposes beside one retained evidence ID
    # each.  Populated once those inputs exist; consulted at render time.
    context_anchor_evidence_ids: Dict[str, str] = {}
    candidate_allowed_evidence_ids: List[str] = []

    def validate_required_evidence_references(
        payload: Dict[str, Any], task_ctx: RunContext
    ) -> None:
        validate_evidence_references(payload, reference_evidence_packs, task_ctx)

    def validate_summary_payload(payload: Dict[str, Any], task_ctx: RunContext) -> None:
        normalize_required_evidence_references(payload)
        prune_supplementary_unbound_summary_claims(payload)
        validate_required_evidence_references(payload, task_ctx)
        validate_soft_copy_provenance_references(payload, task_ctx)
        if visual_authority_admitter is not None:
            summary = normalize_artifact_summary(payload.get("summary"))
            raw_summary = payload.get("summary")
            if (
                isinstance(raw_summary, dict)
                and _s(raw_summary.get("card_tldr_compact")).strip()
            ):
                # Validate the model's actual card before normalization can
                # replace an invalid card with an unrelated claim-map entry.
                summary["card_tldr_compact"] = _s(raw_summary.get("card_tldr_compact"))
            _validate_card_tldrs(summary, summary_abstained=False, ctx=task_ctx)
            bindings, recovered = _complete_summary_bindings_from_exact_direct_claims(
                summary=summary, bindings=payload.get("claim_provenance")
            )
            if _summary_has_unbound_copy(summary=summary, claim_bindings=bindings):
                raise AppError(
                    code="soft_copy_claim_provenance_coverage_invalid",
                    message=(
                        "Summary claim provenance must cover the public "
                        "summary sentences"
                    ),
                    retryable=False,
                )
            if recovered:
                payload["claim_provenance"] = bindings
        else:
            _validate_card_tldrs(
                normalize_artifact_summary(payload.get("summary")),
                summary_abstained=False,
                ctx=task_ctx,
            )

    def normalize_required_evidence_references(payload: Dict[str, Any]) -> None:
        """Canonicalize model reference aliases before enforcing their contract."""

        def list_field(name: str) -> List[Dict[str, Any]]:
            value = payload.get(name)
            return cast(List[Dict[str, Any]], value) if isinstance(value, list) else []

        summary = payload.get("summary")
        editorial_plan = payload.get("editorial_plan")
        soft_copy_claim_provenance = payload.get("soft_copy_claim_provenance")
        normalize_artifact_evidence_ids(
            summary=summary if isinstance(summary, dict) else {},
            insights_candidates=list_field("insights_candidates"),
            insights_final=list_field("insights_final"),
            quotes_final=list_field("quotes_final"),
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
            editorial_plan=(
                editorial_plan if isinstance(editorial_plan, dict) else None
            ),
            soft_copy_claim_provenance=(
                soft_copy_claim_provenance
                if isinstance(soft_copy_claim_provenance, dict)
                else None
            ),
        )

    def prune_supplementary_unbound_summary_claims(
        payload: Dict[str, Any],
    ) -> None:
        """Keep the established deterministic prune without hiding total failure.

        Span binding has always removed isolated, unbound entries from an
        otherwise grounded summary claim map.  Run that repair at the summary
        boundary so its remaining references can be validated before the
        structured-output service decides whether a model repair is needed.
        If every claim is unbound, retain the original payload: dropping the
        entire map would conceal the unsupported model output instead of
        routing it through the bounded repair path.
        """

        summary = payload.get("summary")
        if not isinstance(summary, dict):
            return
        repaired_summary = deepcopy(summary)
        span_stats = bind_artifact_evidence_spans(
            summary=repaired_summary,
            insights_candidates=[],
            insights_final=[],
            quotes_final=[],
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
        )
        if span_stats.get("pruned_claim_count", 0) > 0 and repaired_summary.get(
            "claim_evidence_map"
        ):
            summary.clear()
            summary.update(repaired_summary)

    def validate_soft_copy_provenance_references(
        payload: Dict[str, Any], task_ctx: RunContext
    ) -> None:
        """Validate model-declared private bindings at their family boundary."""

        bindings = payload.get("claim_provenance")
        provenance = {
            "claims": bindings if isinstance(bindings, list) else [],
        }
        normalize_artifact_evidence_ids(
            summary={},
            insights_candidates=[],
            insights_final=[],
            quotes_final=[],
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
            soft_copy_claim_provenance=provenance,
            context_anchors=context_anchor_evidence_ids,
        )
        validate_evidence_references(
            {"soft_copy_claim_provenance": provenance},
            reference_evidence_packs,
            task_ctx,
        )

    def validate_editorial_plan(
        payload: Dict[str, Any],
        task_ctx: RunContext,
        *,
        verified_boundary: bool = False,
    ) -> None:
        normalize_required_evidence_references(payload)
        normalize_artifact_editorial_plan(payload.get("editorial_plan"))
        plan_evidence_ids = (
            {
                _s(value).strip() if verified_boundary else normalize_text(value)
                for value in candidate_allowed_evidence_ids
                if isinstance(value, str) and normalize_text(value)
            }
            if visual_authority_admitter is not None
            else canonical_evidence_ids
        )
        validate_editorial_plan_evidence_ids(
            payload.get("editorial_plan"), plan_evidence_ids
        )
        if verified_boundary:
            candidate_evidence_by_id: Dict[str, set[str]] = {}
            for candidate in visual_authority_admitted_candidates:
                if not isinstance(candidate, dict):
                    continue
                candidate_id = _s(candidate.get("id")).strip()
                if not candidate_id:
                    continue
                evidence_ids = {
                    _s(candidate.get("evidence_id")).strip(),
                    *{
                        _s(value).strip()
                        for value in candidate.get("evidence_ids", [])
                        if _s(value).strip()
                    },
                }
                fact_id = _s(candidate.get("verified_fact_id")).strip()
                if fact_id:
                    evidence_ids.add(f"verified-fact:{fact_id}")
                candidate_evidence_by_id[candidate_id] = {
                    value for value in evidence_ids if value
                }
            limitation_ids = set(
                _verified_limitation_evidence_ids(visual_authority_verified_facts)
            )
            normalized_verified_plan = validate_verified_editorial_plan(
                payload.get("editorial_plan"),
                canonical_evidence_ids=plan_evidence_ids,
                admitted_candidate_ids={
                    _s(candidate.get("id")).strip()
                    for candidate in visual_authority_admitted_candidates
                    if isinstance(candidate, dict) and _s(candidate.get("id")).strip()
                },
                admitted_limitation_evidence_ids=limitation_ids,
                admitted_candidate_evidence_ids=candidate_evidence_by_id,
                require_fact_requirements=True,
            )
            payload["editorial_plan"] = normalized_verified_plan
        validate_required_evidence_references(payload, task_ctx)

    has_density_input = isinstance(source_status, dict) and (
        "text_density" in source_status or "density_threshold" in source_status
    )
    availability = normalize_artifact_source_status(
        source_status,
        settings,
        has_density=has_density_input,
        vector_store_id=vector_store_id,
    )
    artifact_use_vector_store = artifact_vector_store_enabled(
        settings=settings, vector_store_id=vector_store_id
    )
    step_executor = artifact_step_executor or _execute_artifact_tasks_serial

    family_reuse: dict[str, dict[str, object]] = {}
    producing_prompt_identities: dict[str, dict[str, object]] = {}
    family_outputs: dict[str, object] = {}
    transient_prompt_identities: dict[str, dict[str, object]] = {}
    transient_family_reuse: dict[str, dict[str, object]] = {}
    soft_copy_claim_bindings: dict[str, list[dict[str, object]]] = {}
    soft_copy_prompt_identities: dict[str, dict[str, object]] = {}
    soft_copy_generation_attempts: dict[str, int] = {}
    family_reuse_telemetry: PromptFamilyReuseTelemetry = {
        "requested_families": [],
        "reused_families": [],
        "regenerated_families": [],
        "regeneration_reasons": {},
        "model_calls_avoided": 0,
        "actual_model_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "estimated_cost_usd": 0.0,
        "execution_time_ms": 0,
        "family_usage": {},
    }
    family_state_lock = Lock()
    final_selection_coverage: Dict[str, Any] = {}

    def semantic_theme_coverage_insights_json(
        final_insights: List[Dict[str, Any]],
        *,
        authoritative_facts: Sequence[Dict[str, Any]] | None = None,
    ) -> str:
        return _semantic_theme_coverage_insights_json(
            final_insights,
            authoritative_facts=authoritative_facts,
        )

    def update_family_reuse(
        namespace: str, *, transient: bool = False, **fields: object
    ) -> None:
        with family_state_lock:
            target = (
                transient_family_reuse.setdefault(namespace, {})
                if transient
                else family_reuse[namespace]
            )
            target.update(fields)

    def record_family_output(namespace: str, payload: object) -> None:
        with family_state_lock:
            family_outputs[namespace] = payload

    def final_insights_for_coverage(
        final_insights: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        if visual_authority_admitter is None:
            return final_insights
        # Verified final prose must come from the final-insights model.  The
        # admitted candidates are used only as the authoritative factual
        # lineage for restoration; inserting a candidate projection here
        # would silently publish an un-authored fallback.
        return select_artifact_insights(
            final_insights=final_insights,
            candidate_insights=insights_candidates,
            editorial_plan=editorial_plan,
            require_final_candidate_lineage=True,
            preserve_all=True,
            verified_mode=True,
        )

    def render_task(task: ArtifactRenderTask) -> Dict[str, Any]:
        payload_validator = None
        if task.step_name in {"insights_candidates", "insights_final", "quotes"}:

            def payload_validator(payload: Dict[str, Any]) -> None:
                normalize_required_evidence_references(payload)
                if task.step_name == "insights_candidates":
                    payload["insights_candidates"] = discard_location_only_insights(
                        payload.get("insights_candidates")
                    )
                    validate_artifact_candidate_evidence_ids(
                        payload.get("insights_candidates"),
                        candidate_allowed_evidence_ids,
                    )
                elif task.step_name == "insights_final":
                    payload["insights_final"] = discard_location_only_insights(
                        payload.get("insights_final")
                    )
                elif task.step_name == "quotes":
                    payload["quotes_final"] = discard_location_only_quotes(
                        payload.get("quotes_final")
                    )
                validate_required_evidence_references(payload, task.ctx)
                if task.step_name == "insights_final":
                    validate_final_insight_candidate_lineage(
                        final_insights=payload.get("insights_final") or [],
                        candidate_insights=insights_candidates,
                    )
                    if visual_authority_admitter is not None:
                        validate_final_insight_editorial_coverage(
                            final_insights=payload.get("insights_final") or [],
                            candidate_insights=insights_candidates,
                            editorial_plan=editorial_plan,
                        )

        elif task.step_name == "summary":

            def payload_validator(payload: Dict[str, Any]) -> None:
                validate_summary_payload(payload, task.ctx)

        elif task.step_name in {"expert_comment", "linkedin_post"}:

            def payload_validator(payload: Dict[str, Any]) -> None:
                validate_soft_copy_provenance_references(payload, task.ctx)
                if visual_authority_admitter is not None:
                    _validate_verified_optional_soft_copy(payload, task.step_name)

        elif task.step_name == "cover_semantics":

            def payload_validator(payload: Dict[str, Any]) -> None:
                _validate_cover_semantics(payload.get("cover_semantics"), ctx=task.ctx)

        return _render_insights_candidates_or_defer_to_fallback(
            task,
            lambda current_task: resolve_or_render_family(
                namespace=current_task.namespace,
                variables=current_task.variables,
                ctx=current_task.ctx,
                payload_validator=payload_validator,
                allow_reuse=not (
                    provisional_mode and current_task.step_name == "insights_candidates"
                ),
                persist_family_output=not (
                    provisional_mode and current_task.step_name == "insights_candidates"
                ),
                repair_namespace=(
                    "report_vs/artifacts/cover_semantics_repair"
                    if current_task.step_name == "cover_semantics"
                    else ""
                ),
            ),
        )

    def resolve_or_render_family(
        *,
        namespace: str,
        variables: Dict[str, Any],
        ctx: RunContext,
        payload_validator=None,
        repair_namespace: str = "",
        response_contract_name: str = "",
        response_contract_identity_version: str = "v1",
        allow_reuse: bool = True,
        persist_family_output: bool = True,
    ) -> Dict[str, Any]:
        """Resolve one exact retained family before entering model recovery."""
        family_use_vector_store = artifact_use_vector_store and namespace != (
            "report_vs/artifacts/insight_analysis"
        )
        root_key = (
            "insights_candidates"
            if namespace == "report_vs/artifacts/insights_candidates/visual_discovery"
            else "insight_analysis"
            if namespace == "report_vs/artifacts/insight_analysis"
            else _ARTIFACT_FAMILY_ROOTS[namespace]
        )
        prepared = prepare_prompt_bundle(
            namespace=namespace,
            settings=settings,
            ctx=ctx,
            prompt_client=prompt_client,
            system_variables=variables,
            user_variables=variables,
            retrieval_mode=(
                "vector_store"
                if family_use_vector_store and vector_store_id
                else "chat_json"
            ),
            temperature=settings.temperature,
            seed=settings.openai_seed,
            timeout_seconds=settings.openai_timeout_seconds,
            output_contract_schema_version=(
                (
                    "editorial_theme_coverage_output:1.5"
                    if response_contract_name == "editorial_theme_coverage_output"
                    else f"{response_contract_name}:1.0"
                )
                if response_contract_name
                else "artifact_json:1.0"
            ),
            validator_version=(
                f"{response_contract_name}:{response_contract_identity_version}"
                if response_contract_name
                else ARTIFACT_PROMPT_VALIDATOR_VERSION
            ),
        )
        vector_provenance_verified = not family_use_vector_store or bool(
            str(vector_store_content_hash or "").strip()
        )
        relevant_input_hash = (
            sha256_json(
                {
                    "family_id": namespace,
                    "variables": variables,
                    "vector_store_id": (
                        vector_store_id if family_use_vector_store else ""
                    ),
                    "vector_store_content_hash": (
                        vector_store_content_hash if family_use_vector_store else ""
                    ),
                }
            )
            if vector_provenance_verified
            else ""
        )
        identity = artifact_prompt_identity(
            prepared=prepared,
            relevant_input_hash=relevant_input_hash,
            validator_version=(
                f"{response_contract_name}:{response_contract_identity_version}"
                if response_contract_name
                else ARTIFACT_PROMPT_VALIDATOR_VERSION
            ),
        )
        model_provider = str(identity["model_provider"])
        model_policy_namespace = str(identity["model_policy_namespace"])
        with family_state_lock:
            if persist_family_output or namespace not in family_reuse:
                family_reuse[namespace] = identity
                producing_prompt_identities[namespace] = dict(identity)
            else:
                transient_prompt_identities[namespace] = dict(identity)
                transient_family_reuse.setdefault(namespace, {}).update(
                    {"prompt_identity": dict(identity)}
                )
            requested = family_reuse_telemetry["requested_families"]
            assert isinstance(requested, list)
            requested.append(namespace)
        if allow_reuse and source_identity_id and vector_provenance_verified:
            reuse = prompt_family_reuse_reader(
                PromptFamilyReuseRequest(
                    schema_version=PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                    db_path=settings.reports_db,
                    output_dir=settings.output_dir,
                    report_id=report_id,
                    report_slug=report_name or report_id,
                    source_id=source_identity_id,
                    family_id=namespace,
                    family_schema_version="1.0",
                    processing_version="report_generation_checkpoint_v2",
                    prompt_content_hash=prepared.prompt_content_hash,
                    execution_identity=prepared.execution_identity.execution_identity,
                    model_provider=model_provider,
                    model_name=prepared.resolved_model,
                    model_policy_namespace=model_policy_namespace,
                    routing_policy_version=prepared.execution_policy.policy_hash,
                    validator_version=str(identity["validator_version"]),
                    relevant_input_hash=relevant_input_hash,
                    configuration_policy_hash=str(
                        identity["configuration_policy_hash"]
                    ),
                ),
                ctx,
            )
        else:
            reuse = None
        reuse_rejection_reason = ""
        soft_copy_family = _SOFT_COPY_NAMESPACES.get(namespace)
        retained_soft_copy = (
            soft_copy_prompt_family_materialization_from_payload(reuse.output_payload)
            if reuse is not None and reuse.reusable and soft_copy_family
            else None
        )
        if (
            reuse is not None
            and reuse.reusable
            and soft_copy_family
            and retained_soft_copy is None
        ):
            reuse = None
            update_family_reuse(
                namespace,
                transient=not persist_family_output,
                soft_copy_reuse_rejected=True,
                soft_copy_reuse_rejection_reason="soft_copy_provenance_missing",
            )
        elif (
            reuse is not None
            and reuse.reusable
            and soft_copy_family
            and retained_soft_copy is not None
            and not soft_copy_claim_bindings_match_public_text_grid(
                artifact_family=soft_copy_family,
                public_output=retained_soft_copy.public_output,
                claim_bindings=retained_soft_copy.claim_provenance,
            )
        ):
            reuse = None
            update_family_reuse(
                namespace,
                transient=not persist_family_output,
                soft_copy_reuse_rejected=True,
                soft_copy_reuse_rejection_reason="soft_copy_provenance_incompatible",
            )
        if reuse is not None and reuse.reusable:
            public_output = (
                retained_soft_copy.public_output
                if retained_soft_copy is not None
                else (
                    reuse.output_payload
                    if response_contract_name == "editorial_theme_coverage_output"
                    else (
                        reuse.output_payload.get(root_key)
                        if response_contract_name
                        and isinstance(reuse.output_payload, dict)
                        and root_key in reuse.output_payload
                        else reuse.output_payload
                    )
                )
            )
            if payload_validator is not None:
                cached_payload = (
                    dict(public_output)
                    if response_contract_name == "editorial_theme_coverage_output"
                    and isinstance(public_output, dict)
                    else {root_key: public_output}
                )
                if (
                    visual_authority_admitter is not None
                    and soft_copy_family in {"expert_comment", "linkedin_post"}
                    and retained_soft_copy is not None
                ):
                    cached_payload["claim_provenance"] = [
                        dict(binding) for binding in retained_soft_copy.claim_provenance
                    ]
                try:
                    payload_validator(cached_payload)
                except AppError as error:
                    reuse_rejection_reason = f"cached_payload_validation:{error.code}"
                    reuse = None
                else:
                    public_output = (
                        cached_payload
                        if response_contract_name == "editorial_theme_coverage_output"
                        else cached_payload.get(root_key)
                    )
                    if response_contract_name == "editorial_theme_coverage_output":
                        public_output = normalize_editorial_theme_coverage_assessment(
                            payload=public_output,
                            editorial_plan=editorial_plan,
                        )
            if reuse is None:
                update_family_reuse(
                    namespace,
                    cache_reuse_rejected=True,
                    cache_reuse_rejection_reason=reuse_rejection_reason,
                )
        if reuse is not None and reuse.reusable:
            with family_state_lock:
                reused = family_reuse_telemetry["reused_families"]
                assert isinstance(reused, list)
                reused.append(namespace)
                family_reuse_telemetry["model_calls_avoided"] = (
                    int(family_reuse_telemetry["model_calls_avoided"]) + 1
                )
                family_reuse[namespace].update(
                    decision="reused",
                    artifact_id=reuse.artifact_id,
                    output_hash=reuse.output_hash,
                )
            if persist_family_output:
                record_family_output(
                    namespace,
                    public_output
                    if response_contract_name == "editorial_theme_coverage_output"
                    else reuse.output_payload,
                )
            if soft_copy_family and retained_soft_copy is not None:
                with family_state_lock:
                    soft_copy_claim_bindings[soft_copy_family] = [
                        dict(binding) for binding in retained_soft_copy.claim_provenance
                    ]
                    soft_copy_prompt_identities[soft_copy_family] = dict(
                        retained_soft_copy.producing_prompt_identity
                    )
                    soft_copy_generation_attempts[soft_copy_family] = (
                        retained_soft_copy.generation_attempt
                    )
            logger.info(
                log_event(
                    ctx,
                    role="generator",
                    event="artifact_prompt_family_reused",
                    module=logger.name,
                    fields={"family_id": namespace, "artifact_id": reuse.artifact_id},
                )
            )
            if response_contract_name == "editorial_theme_coverage_output":
                return cast(dict[str, Any], public_output)
            return {root_key: public_output}
        reason = (
            "transient_repair_no_reuse"
            if not allow_reuse
            else (
                (
                    str(
                        family_reuse[namespace].get("soft_copy_reuse_rejection_reason")
                        or "soft_copy_provenance_missing"
                    )
                    if family_reuse[namespace].get("soft_copy_reuse_rejected")
                    else str(
                        family_reuse[namespace].get("cache_reuse_rejection_reason")
                        or "cached_payload_validation_failed"
                    )
                    if family_reuse[namespace].get("cache_reuse_rejected")
                    else reuse.reason
                )
                if (
                    reuse is not None
                    or family_reuse[namespace].get("soft_copy_reuse_rejected")
                    or family_reuse[namespace].get("cache_reuse_rejected")
                )
                else (
                    "vector_store_provenance_missing"
                    if not vector_provenance_verified
                    else "source_identity_missing"
                )
            )
        )
        with family_state_lock:
            regenerated = family_reuse_telemetry["regenerated_families"]
            reasons = family_reuse_telemetry["regeneration_reasons"]
            assert isinstance(regenerated, list) and isinstance(reasons, dict)
            regenerated.append(namespace)
            reasons[namespace] = reason
        input_tokens = estimate_text_tokens(
            f"{prepared.system_prompt}\n{prepared.user_prompt}"
        )
        update_family_reuse(
            namespace,
            transient=not persist_family_output,
            decision="regenerated",
            regeneration_reason=reason,
        )

        def observe_response(response, elapsed_ms: float, mode: str) -> None:
            if mode != "primary":
                update_family_reuse(
                    namespace,
                    transient=not persist_family_output,
                    recovery_attempted=True,
                )
            actual_input = int(getattr(response, "input_tokens", 0) or 0)
            actual_output = int(getattr(response, "output_tokens", 0) or 0)
            tool_calls = int(getattr(response, "tool_calls", 0) or 0)
            cost = estimate_cost_usd(
                str(getattr(response, "model", "") or prepared.resolved_model),
                actual_input,
                actual_output,
                tool_calls,
                settings.model_pricing,
            )
            with family_state_lock:
                usage = family_reuse_telemetry["family_usage"]
                assert isinstance(usage, dict)
                family_usage = usage.setdefault(
                    namespace,
                    {
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "estimated_cost_usd": 0.0,
                        "actual_model_calls": 0,
                        "execution_time_ms": 0,
                        "expected_input_tokens": input_tokens,
                    },
                )
                assert isinstance(family_usage, dict)
                family_usage["input_tokens"] += actual_input
                family_usage["output_tokens"] += actual_output
                family_usage["estimated_cost_usd"] = round(
                    float(family_usage["estimated_cost_usd"]) + cost, 8
                )
                family_usage["actual_model_calls"] += 1
                family_usage["execution_time_ms"] += max(0, round(elapsed_ms))

        rendered = render_artifact_json_model(
            namespace=namespace,
            variables=variables,
            settings=settings,
            ctx=ctx,
            openai_client=openai_client,
            prompt_client=prompt_client,
            allow_vector_store=family_use_vector_store,
            vector_store_id=vector_store_id,
            publisher_name=publisher_name,
            report_name=report_name or "",
            source_url=source_url,
            report_id=report_id,
            payload_validator=payload_validator,
            repair_namespace=repair_namespace,
            prepared_prompt_bundle=prepared,
            response_observer=observe_response,
            response_contract_name=response_contract_name,
            response_contract_identity_version=response_contract_identity_version,
        )
        if response_contract_name == "editorial_theme_coverage_output":
            rendered = normalize_editorial_theme_coverage_assessment(
                payload=rendered,
                editorial_plan=editorial_plan,
            )
            rendered_family_output: object = rendered
        else:
            rendered_family_output = rendered.get(root_key)
        if soft_copy_family:
            bindings = rendered.get("_soft_copy_claim_bindings")
            claim_bindings = (
                [dict(item) for item in bindings if isinstance(item, dict)]
                if isinstance(bindings, list)
                else []
            )
            prompt_identity = dict(identity)
            generation_attempt = max(
                1, int(rendered.get("_soft_copy_generation_attempt") or 1)
            )
            rendered_family_output = SoftCopyPromptFamilyMaterialization(
                schema_version=SOFT_COPY_PROMPT_FAMILY_MATERIALIZATION_SCHEMA_VERSION,
                public_output=rendered.get(root_key),
                claim_provenance=claim_bindings,
                producing_prompt_identity=prompt_identity,
                generation_attempt=generation_attempt,
            ).to_payload()
            with family_state_lock:
                soft_copy_claim_bindings[soft_copy_family] = claim_bindings
                soft_copy_prompt_identities[soft_copy_family] = prompt_identity
                soft_copy_generation_attempts[soft_copy_family] = generation_attempt
        if persist_family_output:
            record_family_output(namespace, rendered_family_output)
        return rendered

    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_vector_store_mode",
            module=logger.name,
            fields={
                "enabled": artifact_use_vector_store,
                "vector_store_id_present": bool(vector_store_id),
                "setting_enabled": bool(
                    getattr(settings, "artifacts_use_vector_store", False)
                ),
            },
        )
    )
    if (
        has_density_input
        and availability["density_threshold"]
        and availability["text_density"] < availability["density_threshold"]
    ):
        availability["not_available"] = True
        availability["reason"] = (
            availability["reason"] or "text_density_below_threshold"
        )
    evidence_present = _has_evidence_content(safe_doc_map, safe_evidence)
    availability["evidence_present"] = evidence_present
    expert_domain = normalize_expert_domain(categories)
    cache_key = ""
    cache_meta = None
    if md5:
        cache_meta = _artifact_cache_meta(
            md5=md5,
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
            availability=availability,
            expert_domain=expert_domain,
            category_ids=category_ids or [],
            retrieval_mode=artifact_retrieval_mode(artifact_use_vector_store),
            settings=settings,
            prompt_client=prompt_client,
            ctx=ctx,
        )
        cache_key = sha256_json(cache_meta)
        cached = (
            None
            if visual_authority_admitter is not None
            else _load_cached_artifacts(
                output_dir=settings.output_dir,
                report_id=report_id,
                report_name=report_name,
                cache_key=cache_key,
                expected_cache_meta=cache_meta,
                ctx=ctx,
                analysis_store=analysis_store,
            )
        )
        if cached is not None:

            def cached_list_field(name: str) -> List[Dict[str, Any]]:
                value = cached.get(name)
                return (
                    cast(List[Dict[str, Any]], value) if isinstance(value, list) else []
                )

            cached_summary = cached.get("summary")
            cached_editorial_plan = cached.get("editorial_plan")
            cached_soft_copy_claim_provenance = cached.get("soft_copy_claim_provenance")
            normalize_artifact_evidence_ids(
                summary=(cached_summary if isinstance(cached_summary, dict) else {}),
                insights_candidates=cached_list_field("insights_candidates"),
                insights_final=cached_list_field("insights_final"),
                quotes_final=cached_list_field("quotes_final"),
                doc_map=safe_doc_map,
                evidence_packs=safe_evidence,
                editorial_plan=(
                    cached_editorial_plan
                    if isinstance(cached_editorial_plan, dict)
                    else None
                ),
                soft_copy_claim_provenance=(
                    cached_soft_copy_claim_provenance
                    if isinstance(cached_soft_copy_claim_provenance, dict)
                    else None
                ),
            )
            logger.info(
                log_event(
                    ctx,
                    role="generator",
                    event="artifact_cache_hit",
                    module=logger.name,
                    fields={"report_id": report_id},
                )
            )
            return cached
    fallback_reasons: List[str] = []
    if availability["not_available"] and availability["reason"]:
        fallback_reasons.append(availability["reason"])
    if not evidence_present:
        fallback_reasons.append("evidence_packs_empty")
    if fallback_reasons and not vector_store_id:
        availability["not_available"] = True
        availability["reason"] = ",".join(sorted(set(fallback_reasons)))
        logger.info(
            log_event(
                ctx,
                role="generator",
                event="artifact_inputs_unavailable",
                module=logger.name,
                fields={
                    "report_id": report_id,
                    "reason": availability["reason"],
                    "text_density": availability["text_density"],
                    "density_threshold": availability["density_threshold"],
                    "evidence_present": evidence_present,
                },
            )
        )
        raise AppError(
            code="artifact_inputs_unavailable",
            message=(
                "Artifact generation requires extractable text or evidence-backed "
                "inputs"
            ),
            retryable=False,
            context={
                "report_id": report_id,
                "reason": availability["reason"],
                "text_density": availability["text_density"],
                "density_threshold": availability["density_threshold"],
                "evidence_present": evidence_present,
                "vector_store_id_present": bool(vector_store_id),
            },
        )

    base_vars = artifact_base_variables(
        safe_doc_map,
        safe_evidence,
        require_fidelity=visual_authority_admitter is not None and not provisional_mode,
        provisional_evidence=provisional_evidence if provisional_mode else None,
    )
    canonical_evidence_ids_json = base_vars.pop("canonical_evidence_ids_json", "[]")
    candidate_allowed_evidence_ids_json = base_vars.pop(
        "candidate_allowed_evidence_ids_json", "[]"
    )
    candidate_allowed_evidence_ids_value = json.loads(
        candidate_allowed_evidence_ids_json
    )
    candidate_allowed_evidence_ids = (
        candidate_allowed_evidence_ids_value
        if isinstance(candidate_allowed_evidence_ids_value, list)
        else []
    )
    canonical_evidence_ids = {
        normalize_text(value)
        for value in json.loads(canonical_evidence_ids_json)
        if isinstance(value, str) and normalize_text(value)
    }
    editorial_plan_ctx = child_context(ctx, task_id=f"{ctx.task_id}:editorial_plan")
    editorial_plan_evidence_ids_json = (
        candidate_allowed_evidence_ids_json
        if visual_authority_admitter is not None
        else canonical_evidence_ids_json
    )
    editorial_plan_result = resolve_or_render_family(
        namespace="report_vs/artifacts/editorial_plan",
        variables={
            **base_vars,
            "canonical_evidence_ids_json": editorial_plan_evidence_ids_json,
        },
        ctx=editorial_plan_ctx,
        allow_reuse=not provisional_mode,
        persist_family_output=not provisional_mode,
        payload_validator=lambda payload: validate_editorial_plan(
            payload, editorial_plan_ctx
        ),
    )
    raw_editorial_plan = editorial_plan_result.get("editorial_plan")
    # Theme meaning and editorial coverage are model-owned.  Keep this
    # deterministic step to schema/identity normalization only; section-band
    # reshuffling would be a semantic override before the next LLM boundary.
    editorial_plan = normalize_artifact_editorial_plan(raw_editorial_plan)
    # In verified mode this remains a discovery-only guide.  The authoritative
    # plan is generated again from the admitted verified-fact snapshot below.
    discovery_editorial_plan = deepcopy(editorial_plan)
    editorial_plan_transform_identity = {
        "transform": "normalize_and_stabilize_editorial_plan",
        "version": EDITORIAL_PLAN_TRANSFORM_VERSION,
        "input_hash": sha256_json(raw_editorial_plan),
        "output_hash": sha256_json(editorial_plan),
    }
    editorial_plan_identity = family_reuse["report_vs/artifacts/editorial_plan"]
    editorial_plan_dependency_hash = sha256_json(
        {
            "family_id": "report_vs/artifacts/editorial_plan",
            "producing_identity": {
                key: editorial_plan_identity.get(key)
                for key in (
                    "family_schema_version",
                    "processing_version",
                    "prompt_content_hash",
                    "execution_identity",
                    "model_provider",
                    "model_name",
                    "model_policy_namespace",
                    "routing_policy_version",
                    "validator_version",
                    "relevant_input_hash",
                    "configuration_policy_hash",
                )
            },
            "transform": editorial_plan_transform_identity,
        }
    )
    editorial_plan_dependency_vars = {
        "_editorial_plan_dependency_hash": editorial_plan_dependency_hash
    }
    editorial_plan_json = _dump_json(editorial_plan)
    final_insight_target_count = max(
        REQUIRED_REPORT_PAYLOAD_INSIGHTS, len(editorial_plan["themes"])
    )
    # Keep more eligible opportunities available to the final editorial
    # selection than the published roster requires.  The final model still
    # receives the existing target count; this bound only prevents a valid
    # source-backed alternative from being discarded before visual admission
    # or final selection can consider it.
    candidate_pool_target = min(12, max(10, final_insight_target_count))
    raw_findings = safe_evidence.get("findings")
    raw_finding_entries = (
        raw_findings.get("findings") if isinstance(raw_findings, dict) else raw_findings
    )
    quote_fallback_pack = (
        safe_evidence.get("quote_candidates")
        if not isinstance(raw_finding_entries, list) or not raw_finding_entries
        else None
    )
    eligible_candidate_findings = fallback_artifact_insights_from_evidence(
        raw_findings,
        quote_fallback_pack,
        limit=candidate_pool_target,
        editorial_plan=editorial_plan,
        evidence_fidelity=safe_evidence.get("evidence_fidelity"),
        require_fidelity=visual_authority_admitter is not None and not provisional_mode,
    )
    candidate_evidence_sufficient = (
        len(eligible_candidate_findings) >= MIN_FINAL_ARTIFACT_INSIGHTS
    )
    summary_evidence_json = _summary_prioritized_evidence_json(
        safe_evidence, editorial_plan
    )

    insights_final_ctx = child_context(ctx, task_id=f"{ctx.task_id}:insights_final")

    quote_candidates = artifact_quote_candidates(safe_evidence)
    quote_plan, fast_path_quote_candidates, quote_reason, allow_quote_fallback = (
        _quote_candidate_pool_plan(safe_evidence)
    )
    # Verified-mode output cannot contain raw quote candidates.  Do not spend
    # a downstream quote call on discovery-only evidence when the visual fact
    # admission callback is active.
    quote_model_required = quote_plan == "model" and visual_authority_admitter is None
    deterministic_quote_plan = quote_plan in {"fast_path", "complete_empty", "held"}
    quotes_final: List[Dict[str, Any]] = (
        fallback_artifact_quotes_from_candidates(
            {"quote_candidates": fast_path_quote_candidates}, limit=3
        )
        if quote_plan == "fast_path"
        else []
    )
    quote_dependency_hash = sha256_json(safe_evidence.get("quote_candidates"))
    quote_producer_identity = {
        "producer": _QUOTE_FAST_PATH_PRODUCER,
        "producer_version": _QUOTE_FAST_PATH_VERSION,
        "dependency_hash": quote_dependency_hash,
        "decision": quote_plan,
        "reason_code": quote_reason,
    }
    if deterministic_quote_plan:
        family_reuse["report_vs/artifacts/quotes"] = {
            **quote_producer_identity,
            "decision": ("deterministic" if quote_plan == "fast_path" else quote_plan),
        }
        if quote_plan == "fast_path":
            logger.info(
                log_event(
                    ctx,
                    role="generator",
                    event="artifact_quotes_completed_deterministically",
                    module=logger.name,
                    fields={
                        "quote_count": len(quotes_final),
                        "producer_version": _QUOTE_FAST_PATH_VERSION,
                    },
                )
            )
        elif quote_plan == "complete_empty":
            logger.info(
                log_event(
                    ctx,
                    role="generator",
                    event="artifact_quotes_abstained_no_candidates",
                    module=logger.name,
                    fields={"reason_code": quote_reason},
                )
            )
        else:
            logger.info(
                log_event(
                    ctx,
                    role="generator",
                    event="artifact_quotes_held_incomplete_candidate_pool",
                    module=logger.name,
                    fields={"reason_code": quote_reason},
                )
            )
    quote_family_variables = {
        "quote_candidates_json": _dump_json(quote_candidates),
        "doc_map_json": base_vars["doc_map_json"],
        "evidence_json": _dump_json(
            {"quote_candidates": safe_evidence.get("quote_candidates", {})}
        ),
    }

    toc_bundle = build_toc_artifacts(doc_map=safe_doc_map)
    toc_topics = [entry["display_title"] for entry in toc_bundle["toc_entries"]]

    stage_one_tasks = [
        ArtifactRenderTask(
            schema_version="1.0",
            step_name="insights_candidates",
            namespace=(
                "report_vs/artifacts/insights_candidates/visual_discovery"
                if provisional_mode
                else "report_vs/artifacts/insights_candidates"
            ),
            variables={
                **base_vars,
                **editorial_plan_dependency_vars,
                "editorial_plan_json": editorial_plan_json,
                "candidate_allowed_evidence_ids_json": (
                    candidate_allowed_evidence_ids_json
                ),
                **(
                    {"candidate_pool_target": str(candidate_pool_target)}
                    if provisional_mode
                    else {}
                ),
                "_candidate_evidence_sufficient": str(
                    candidate_evidence_sufficient
                ).lower(),
            },
            ctx=child_context(ctx, task_id=f"{ctx.task_id}:insights_candidates"),
        ),
    ]
    quote_task = None
    if quote_model_required:
        quote_task = ArtifactRenderTask(
            schema_version="1.0",
            step_name="quotes",
            namespace="report_vs/artifacts/quotes",
            variables=quote_family_variables,
            ctx=child_context(ctx, task_id=f"{ctx.task_id}:quotes"),
        )
        stage_one_tasks.append(quote_task)
    submit_artifact_task = cast(
        Optional[ArtifactTaskSubmitter],
        getattr(step_executor, "submit_task", None),
    )
    dependency_dag_enabled = submit_artifact_task is not None
    dag_worker_limit = max(1, int(getattr(step_executor, "max_workers", 1)))
    pending_artifact_tasks: Dict[str, Future] = {}
    completed_artifact_tasks: Dict[str, Dict[str, Any]] = {}
    if dependency_dag_enabled:

        def submit_dag_task(task: ArtifactRenderTask, batch_name: str) -> None:
            assert submit_artifact_task is not None
            future = submit_artifact_task(task, render_task, ctx, batch_name)
            pending_artifact_tasks[task.step_name] = future

        quote_submitted = quote_task is None
        # Keep quote generation off the candidate critical path when only two
        # workers are available.  With three or more workers it can run beside
        # candidate generation without delaying final insight selection.
        first_stage_tasks = (
            stage_one_tasks if dag_worker_limit >= 3 else stage_one_tasks[:1]
        )
        for task in first_stage_tasks:
            submit_dag_task(task, "stage_one")
        quote_submitted = len(first_stage_tasks) == len(stage_one_tasks)
        while "insights_candidates" not in completed_artifact_tasks:
            _collect_completed_artifact_tasks(
                pending_artifact_tasks,
                completed_artifact_tasks,
                step_executor=step_executor,
            )
        stage_one_results = {
            name: completed_artifact_tasks[name]
            for name in ("summary", "insights_candidates", "quotes")
            if name in completed_artifact_tasks
        }
    else:
        stage_one_results = step_executor(
            stage_one_tasks,
            render_task,
            ctx,
            "stage_one",
        )

    insights_candidates = normalize_artifact_insights(
        stage_one_results.get("insights_candidates", {}).get("insights_candidates"),
        prefix="candidate",
        verified_mode=visual_authority_admitter is not None,
    )
    insights_candidates = [
        candidate
        for candidate in insights_candidates
        if _s(candidate.get("text")).strip()
    ]
    initial_candidate_count = len(insights_candidates)
    candidate_stage_output = stage_one_results.get("insights_candidates")
    candidate_stage_output = (
        candidate_stage_output if isinstance(candidate_stage_output, dict) else {}
    )
    candidate_generation_deferred = bool(
        candidate_stage_output.get("_deferred_to_source_fallback")
    )
    recovery_metadata = candidate_stage_output.get("_structured_output_recovery")
    recovery_metadata = recovery_metadata if isinstance(recovery_metadata, dict) else {}
    response_structure = candidate_stage_output.get("_artifact_response_structure")
    response_structure = (
        response_structure if isinstance(response_structure, dict) else {}
    )
    attempt_diagnostics = candidate_stage_output.get(
        "_structured_output_attempt_diagnostics"
    )
    attempt_diagnostics = (
        deepcopy(attempt_diagnostics) if isinstance(attempt_diagnostics, list) else []
    )
    recovery_attempts = max(1, int(recovery_metadata.get("attempts") or 1))
    recovery_disposition = _s(recovery_metadata.get("disposition")).strip()
    recovery_error_class = _s(recovery_metadata.get("error_class")).strip()
    recovery_attempted = recovery_attempts > 1 or recovery_disposition in {
        "deterministic_repair",
        "model_repair",
        "regeneration",
        "recovery_exhausted",
    }
    candidate_generation_audit: Dict[str, Any] = {
        "model_output_count": initial_candidate_count,
        "model_output_status": (
            "structured_output_failure_deferred"
            if candidate_generation_deferred
            else "accepted_after_recovery"
            if initial_candidate_count and recovery_attempted
            else "abstained_insufficient_evidence"
            if not initial_candidate_count and recovery_disposition == "abstained"
            else "accepted_non_empty"
            if initial_candidate_count
            else "accepted_empty_after_normalization"
        ),
        "candidate_evidence_sufficient": candidate_evidence_sufficient,
        "expected_root_present": response_structure.get("expected_root_present"),
        "root_value_type": response_structure.get("root_value_type", "unknown"),
        "raw_candidate_count": int(
            response_structure.get("raw_candidate_count") or initial_candidate_count
        ),
        "normalized_candidate_count": int(
            response_structure.get("normalized_candidate_count")
            or initial_candidate_count
        ),
        "location_only_candidates_removed": int(
            response_structure.get("location_only_candidates_removed") or 0
        ),
        "invalid_evidence_reference_candidates_rejected": int(
            response_structure.get("invalid_evidence_reference_candidates_rejected")
            or 0
        ),
        "eligible_supported_findings_available": candidate_evidence_sufficient,
        "structured_output_attempts": recovery_attempts,
        "structured_output_recovery_attempted": recovery_attempted,
        "structured_output_recovery_disposition": recovery_disposition,
        "structured_output_error_class": recovery_error_class,
        "accepted_abstention": recovery_disposition == "abstained",
        "model_repair_attempted": recovery_attempted,
        "model_repair_outcome": recovery_disposition,
        "fallback_invoked": False,
        "raw_model_output_retained": False,
    }
    if attempt_diagnostics:
        candidate_generation_audit["structured_output_attempt_diagnostics"] = (
            attempt_diagnostics
        )
    fallback_limit = candidate_pool_target
    primary_selected_candidates = (
        insights_candidates
        if provisional_mode
        else select_artifact_insights(
            final_insights=insights_candidates,
            candidate_insights=[],
            editorial_plan=editorial_plan,
            preserve_all=visual_authority_admitter is not None,
            source_findings=safe_evidence.get("findings"),
            max_count=candidate_pool_target,
        )
    )
    primary_selection_adequate = _candidate_selection_covers_plan(
        primary_selected_candidates,
        editorial_plan,
        MIN_FINAL_ARTIFACT_INSIGHTS,
        source_findings=safe_evidence.get("findings"),
        evidence_fidelity=safe_evidence.get("evidence_fidelity"),
    )
    candidate_evidence_ids = {
        normalize_text(candidate.get("evidence_id")).removeprefix("evidence:findings:")
        for candidate in insights_candidates
        if isinstance(candidate, dict) and normalize_text(candidate.get("evidence_id"))
    }
    eligible_candidate_evidence_ids = {
        normalize_text(candidate.get("evidence_id")).removeprefix("evidence:findings:")
        for candidate in eligible_candidate_findings
        if isinstance(candidate, dict) and normalize_text(candidate.get("evidence_id"))
    }
    uncovered_theme_bindings = [
        binding
        for binding in editorial_plan_theme_bindings(
            editorial_plan,
            source_findings=safe_evidence.get("findings"),
            eligible_finding_ids=supported_fidelity_evidence_ids(
                safe_evidence.get("evidence_fidelity")
            ),
        )
        if binding["coverage_keys"]
        and not candidate_evidence_ids.intersection(binding["coverage_keys"])
    ]
    candidate_supplement_limit = max(
        candidate_pool_target - len(candidate_evidence_ids),
        len(uncovered_theme_bindings),
        1 if not primary_selection_adequate else 0,
    )
    candidate_supplement_limit = min(
        candidate_supplement_limit,
        len(eligible_candidate_evidence_ids - candidate_evidence_ids),
    )
    if provisional_mode:
        candidate_supplement_limit = 0
    fallback_attempted = candidate_supplement_limit > 0
    fallback_candidates: List[Dict[str, Any]] = []
    if candidate_supplement_limit > 0:
        covered_candidate_evidence_ids = [
            _s(candidate.get("evidence_id"))
            for candidate in insights_candidates
            if isinstance(candidate, dict)
        ]
        fallback_candidates = fallback_artifact_insights_from_evidence(
            raw_findings,
            quote_fallback_pack,
            limit=min(fallback_limit, candidate_supplement_limit),
            editorial_plan=editorial_plan,
            evidence_fidelity=safe_evidence.get("evidence_fidelity"),
            covered_evidence_ids=covered_candidate_evidence_ids,
            require_fidelity=visual_authority_admitter is not None
            and not provisional_mode,
        )
    if provisional_mode or (primary_selection_adequate and not fallback_candidates):
        insights_candidates = primary_selected_candidates
        fallback_reason = "primary_adequate"
    else:
        fallback_reason = (
            "structured_output_failure"
            if candidate_generation_deferred
            else "candidate_pool_incomplete"
            if primary_selection_adequate
            else "primary_incomplete"
        )
        insights_candidates = select_artifact_insights(
            final_insights=insights_candidates,
            candidate_insights=fallback_candidates,
            editorial_plan=editorial_plan,
            preserve_all=visual_authority_admitter is not None,
            source_findings=safe_evidence.get("findings"),
            max_count=candidate_pool_target,
        )
    fallback_evidence_keys = {
        _canonical_finding_evidence_key(item.get("evidence_id"))
        for item in fallback_candidates
        if isinstance(item, dict)
        and _canonical_finding_evidence_key(item.get("evidence_id"))
    }
    selected_evidence_keys = {
        _canonical_finding_evidence_key(candidate.get("evidence_id"))
        for candidate in insights_candidates
        if isinstance(candidate, dict)
        and _canonical_finding_evidence_key(candidate.get("evidence_id"))
    }
    retained_fallback_ids = selected_evidence_keys.intersection(fallback_evidence_keys)
    unresolved_theme_bindings = [
        binding["theme"]
        for binding in editorial_plan_theme_bindings(
            editorial_plan,
            source_findings=safe_evidence.get("findings"),
            eligible_finding_ids=supported_fidelity_evidence_ids(
                safe_evidence.get("evidence_fidelity")
            ),
        )
        if binding["coverage_keys"]
        and not {
            normalize_text(candidate.get("evidence_id")).removeprefix(
                "evidence:findings:"
            )
            for candidate in insights_candidates
            if isinstance(candidate, dict)
            and normalize_text(candidate.get("evidence_id"))
        }.intersection(binding["coverage_keys"])
    ]
    candidate_generation_audit.update(
        {
            "fallback_candidate_count": len(fallback_candidates),
            "fallback_invoked": fallback_attempted,
            "fallback_reason": (
                "candidate_opportunities_not_retained"
                if fallback_attempted
                and fallback_candidates
                and not retained_fallback_ids
                else fallback_reason
            ),
            "candidate_pool_target": candidate_pool_target,
            "candidate_opportunity_count": len(eligible_candidate_findings),
            "selected_candidate_count": len(insights_candidates),
            "candidate_pool_bound": candidate_pool_target,
            "missing_theme_opportunities": [
                binding["theme"] for binding in uncovered_theme_bindings
            ],
            "supplementation_attempted_count": len(fallback_candidates),
            "supplementation_retained_count": len(retained_fallback_ids),
            "supplementation_unresolved_themes": unresolved_theme_bindings,
            "selected_candidate_source": (
                "model_and_fallback"
                if initial_candidate_count and retained_fallback_ids
                else "model"
                if initial_candidate_count
                else "fallback"
                if retained_fallback_ids
                else "none"
            ),
        }
    )
    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_insights_candidate_source",
            module=logger.name,
            fields={
                "model_output_count": initial_candidate_count,
                "fallback_candidate_count": len(fallback_candidates),
                "selected_candidate_count": len(insights_candidates),
                "selected_candidate_source": candidate_generation_audit[
                    "selected_candidate_source"
                ],
                "model_output_status": candidate_generation_audit[
                    "model_output_status"
                ],
            },
        )
    )
    visual_authority_digest = ""
    visual_authority_audit: Dict[str, Any] = {}
    visual_authority_admitted_candidates: List[Dict[str, Any]] = []
    visual_authority_verified_facts: List[Dict[str, Any]] = []
    visual_authority_evidence_packs: Dict[str, Any] = {}
    final_insight_allowed_candidate_ids: List[str] = []

    def validate_verified_final_insight_count(
        final_insights: List[Dict[str, Any]], *, stage: str
    ) -> None:
        """Keep verified output aligned with the existing five-insight contract."""

        selected_ids = {
            _s(insight.get("id")).strip()
            for insight in final_insights
            if isinstance(insight, dict)
            and _s(insight.get("id")).strip()
            and _s(insight.get("text")).strip()
        }
        required_count = adaptive_final_insight_target_count(editorial_plan)
        if len(selected_ids) >= required_count:
            return
        raise AppError(
            code="visual_authority_coverage_insufficient",
            message=(
                "Verified final insight generation did not produce the existing "
                "minimum meaningful insight count"
            ),
            retryable=False,
            context={
                "report_id": report_id,
                "required_count": required_count,
                "selected_count": len(selected_ids),
                "admitted_count": len(final_insight_allowed_candidate_ids),
                "coverage_reason": "verified_final_insights_below_minimum",
                "stage": stage,
            },
        )

    if visual_authority_admitter is not None:
        admission = visual_authority_admitter(deepcopy(insights_candidates))
        visual_authority_admitted_candidates = getattr(
            admission, "admitted_candidates", []
        )
        visual_authority_digest = _s(getattr(admission, "digest", "")).strip()
        visual_authority_audit = deepcopy(getattr(admission, "audit", {}))
        visual_authority_verified_facts = getattr(admission, "verified_facts", [])
        visual_authority_evidence_packs = getattr(
            admission, "verified_evidence_packs", {}
        )
        if (
            not visual_authority_digest
            or not isinstance(visual_authority_admitted_candidates, list)
            or not isinstance(visual_authority_verified_facts, list)
            or not isinstance(visual_authority_evidence_packs, dict)
        ):
            raise AppError(
                code="visual_authority_admission_malformed",
                message=(
                    "Visual authority admission must return a verified-fact "
                    "snapshot and evidence pack"
                ),
                retryable=False,
                context={"report_id": report_id},
            )
        if not visual_authority_verified_facts or not visual_authority_evidence_packs:
            raise AppError(
                code="visual_authority_coverage_insufficient",
                message=(
                    "Visual authority admission has no verified facts to support "
                    "the report"
                ),
                retryable=False,
                context={
                    "report_id": report_id,
                    "coverage_reason": visual_authority_audit.get(
                        "terminal_error", "no_verified_facts"
                    ),
                    "outcome_counts": visual_authority_audit.get("outcome_counts", {}),
                    "quarantined": visual_authority_audit.get("quarantined", []),
                },
            )
        validated_facts = validated_verified_facts(
            {"verified_facts": visual_authority_verified_facts},
            visual_authority_evidence_packs,
        )
        visual_authority_verified_facts = list(validated_facts.values())
        visual_authority_admitted_candidates = project_verified_facts_as_insights(
            visual_authority_verified_facts
        )
        active_doc_map = build_verified_fact_doc_map(safe_doc_map)
        active_evidence = deepcopy(visual_authority_evidence_packs)
        reference_evidence_packs = {**active_evidence, "doc_map": active_doc_map}
        editorial_plan_coverage: Dict[str, Any] = {
            "planning_mode": "verified_facts",
            "authoritative": True,
            "verified_fact_count": len(visual_authority_verified_facts),
            "verified_fact_ids": [
                _s(fact.get("fact_id")).strip()
                for fact in visual_authority_verified_facts
                if _s(fact.get("fact_id")).strip()
            ],
            "discovery_guide_retained": True,
        }
        verified_fact_evidence_ids = [
            f"verified-fact:{_s(fact.get('fact_id')).strip()}"
            for fact in visual_authority_verified_facts
            if _s(fact.get("fact_id")).strip()
        ]
        verified_limitation_evidence_ids_json = _dump_json(
            _verified_limitation_evidence_ids(visual_authority_verified_facts)
        )
        # The post-admission plan uses the same family and schema, but its
        # phase marker, verified-fact snapshot, and canonical ID vocabulary are
        # part of the prompt inputs. This prevents a discovery-stage family
        # materialization from being reused as the authoritative plan.
        candidate_allowed_evidence_ids = list(verified_fact_evidence_ids)
        canonical_evidence_ids = set(verified_fact_evidence_ids)
        verified_plan_ctx = child_context(
            ctx, task_id=f"{ctx.task_id}:verified:editorial_plan"
        )
        try:
            verified_plan_result = resolve_or_render_family(
                namespace="report_vs/artifacts/editorial_plan",
                variables={
                    **base_vars,
                    "doc_map_json": _dump_json(active_doc_map),
                    "evidence_json": _dump_json(active_evidence),
                    "canonical_evidence_ids_json": _dump_json(
                        verified_fact_evidence_ids
                    ),
                    "verified_facts_json": _dump_json(visual_authority_verified_facts),
                    "verified_limitation_evidence_ids_json": (
                        verified_limitation_evidence_ids_json
                    ),
                    "discovery_editorial_plan_json": _dump_json(
                        discovery_editorial_plan
                    ),
                    "admitted_candidate_ids_json": _dump_json(
                        [
                            _s(candidate.get("id")).strip()
                            for candidate in visual_authority_admitted_candidates
                            if isinstance(candidate, dict)
                            and _s(candidate.get("id")).strip()
                        ]
                    ),
                    "editorial_plan_phase": "verified_facts",
                    "original_essential_obligations_json": "[]",
                },
                ctx=verified_plan_ctx,
                payload_validator=lambda payload: validate_editorial_plan(
                    payload, verified_plan_ctx, verified_boundary=True
                ),
            )
        except AppError as error:
            error.context.update(
                {
                    "planning_mode": "verified_facts",
                    "verified_fact_count": len(verified_fact_evidence_ids),
                    "verified_fact_ids": verified_fact_evidence_ids,
                    "planning_failure_reason": error.code,
                }
            )
            raise
        raw_editorial_plan = verified_plan_result.get("editorial_plan")
        editorial_plan = normalize_artifact_editorial_plan(raw_editorial_plan)
        original_verified_editorial_plan = deepcopy(editorial_plan)
        original_essential_obligations = [
            {
                "theme": theme["theme"],
                "evidence_ids": list(theme["evidence_ids"]),
                "importance": theme.get("importance", "essential"),
                "coverage_obligation": theme.get("coverage_obligation", ""),
                **{
                    field: deepcopy(theme[field])
                    for field in (
                        "required_evidence_ids",
                        "alternative_evidence_groups",
                    )
                    if field in theme
                },
            }
            for theme in editorial_plan["themes"]
            if theme.get("importance", "essential") == "essential"
        ]
        editorial_plan_coverage.update(
            {
                "planned_themes": [
                    theme["theme"] for theme in editorial_plan["themes"]
                ],
                "planned_theme_bindings": deepcopy(editorial_plan["themes"]),
                "supported_theme_count": len(editorial_plan["themes"]),
                "unsupported_theme_count": 0,
                "original_plan_identity": sha256_json(original_verified_editorial_plan),
                "original_editorial_plan": deepcopy(original_verified_editorial_plan),
                "original_essential_obligations": deepcopy(
                    original_essential_obligations
                ),
            }
        )
        editorial_plan_identity = family_reuse["report_vs/artifacts/editorial_plan"]
        editorial_plan_coverage["admitted_candidate_count"] = len(
            visual_authority_admitted_candidates
        )
        visual_authority_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        candidate_generation_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        editorial_plan_json = _dump_json(editorial_plan)
        # The verified-fact plan is authoritative for the final editorial
        # roster.  Discovery determines only how many independent alternatives
        # we retain for admission; it must not freeze the final target before
        # the verified plan has been accepted.
        final_insight_target_count = adaptive_final_insight_target_count(editorial_plan)
        base_vars = artifact_base_variables(active_doc_map, active_evidence)
        base_vars.pop("canonical_evidence_ids_json", None)
        base_vars.pop("candidate_allowed_evidence_ids_json", None)
        summary_evidence_json = _summary_prioritized_evidence_json(
            active_evidence, editorial_plan
        )
        toc_bundle = build_toc_artifacts(doc_map=active_doc_map)
        toc_topics = [entry["display_title"] for entry in toc_bundle["toc_entries"]]
        editorial_plan_transform_identity = {
            "transform": "normalize_and_stabilize_editorial_plan_verified_facts",
            "version": EDITORIAL_PLAN_TRANSFORM_VERSION,
            "input_hash": sha256_json(raw_editorial_plan),
            "output_hash": sha256_json(editorial_plan),
            "verified_fact_digest": visual_authority_digest,
        }
        editorial_plan_dependency_hash = sha256_json(
            {
                "family_id": "report_vs/artifacts/editorial_plan",
                "producing_identity": {
                    key: editorial_plan_identity.get(key)
                    for key in (
                        "family_schema_version",
                        "processing_version",
                        "prompt_content_hash",
                        "execution_identity",
                        "model_provider",
                        "model_name",
                        "model_policy_namespace",
                        "routing_policy_version",
                        "validator_version",
                        "relevant_input_hash",
                        "configuration_policy_hash",
                    )
                },
                "transform": editorial_plan_transform_identity,
            }
        )
        editorial_plan_dependency_vars = {
            "_editorial_plan_dependency_hash": editorial_plan_dependency_hash,
            "_visual_authority_digest": visual_authority_digest,
        }

        def refresh_verified_editorial_plan_dependencies(
            raw_plan: Any,
            normalized_plan: Dict[str, Any],
            *,
            phase: str,
        ) -> None:
            """Rebind plan-dependent families after the one allowed replan."""

            nonlocal editorial_plan_json
            nonlocal editorial_plan_dependency_hash
            nonlocal editorial_plan_dependency_vars
            nonlocal editorial_plan_identity
            nonlocal editorial_plan_transform_identity
            editorial_plan_json = _dump_json(normalized_plan)
            editorial_plan_identity = family_reuse["report_vs/artifacts/editorial_plan"]
            editorial_plan_transform_identity = {
                "transform": "normalize_and_stabilize_editorial_plan_verified_facts",
                "version": EDITORIAL_PLAN_TRANSFORM_VERSION,
                "phase": phase,
                "input_hash": sha256_json(raw_plan),
                "output_hash": sha256_json(normalized_plan),
                "verified_fact_digest": visual_authority_digest,
            }
            editorial_plan_dependency_hash = sha256_json(
                {
                    "family_id": "report_vs/artifacts/editorial_plan",
                    "producing_identity": {
                        key: editorial_plan_identity.get(key)
                        for key in (
                            "family_schema_version",
                            "processing_version",
                            "prompt_content_hash",
                            "execution_identity",
                            "model_provider",
                            "model_name",
                            "model_policy_namespace",
                            "routing_policy_version",
                            "validator_version",
                            "relevant_input_hash",
                            "configuration_policy_hash",
                        )
                    },
                    "transform": editorial_plan_transform_identity,
                }
            )
            editorial_plan_dependency_vars = {
                "_editorial_plan_dependency_hash": editorial_plan_dependency_hash,
                "_visual_authority_digest": visual_authority_digest,
            }

        def validate_verified_plan_revision(
            revised_plan: Dict[str, Any],
        ) -> None:
            """Keep the one conditional replan inside the admitted fact roster."""
            candidate_evidence_by_id = {
                _s(candidate.get("id")).strip(): {
                    normalize_text(value)
                    for value in [
                        _s(candidate.get("evidence_id")).strip(),
                        *[
                            _s(item).strip()
                            for item in candidate.get("evidence_ids", [])
                            if _s(item).strip()
                        ],
                        (
                            f"verified-fact:{_s(candidate.get('verified_fact_id')).strip()}"
                            if _s(candidate.get("verified_fact_id")).strip()
                            else ""
                        ),
                    ]
                    if value
                }
                for candidate in visual_authority_admitted_candidates
                if isinstance(candidate, dict) and _s(candidate.get("id")).strip()
            }
            limitation_ids = set(
                _verified_limitation_evidence_ids(visual_authority_verified_facts)
            )
            normalized_revised_plan = validate_verified_editorial_plan_revision(
                original_verified_editorial_plan,
                revised_plan,
                canonical_evidence_ids={
                    normalize_text(value) for value in canonical_evidence_ids
                },
                admitted_candidate_ids={
                    _s(candidate.get("id")).strip()
                    for candidate in visual_authority_admitted_candidates
                    if isinstance(candidate, dict) and _s(candidate.get("id")).strip()
                },
                admitted_limitation_evidence_ids=limitation_ids,
                admitted_candidate_evidence_ids=candidate_evidence_by_id,
            )
            revised_plan.clear()
            revised_plan.update(normalized_revised_plan)

        validate_verified_plan_revision(editorial_plan)

        quote_candidates = []
        quotes_final = []
        quote_model_required = False
        deterministic_quote_plan = True
        quote_reason = "verified_facts_only"
        quote_dependency_hash = sha256_json(None)
        quote_producer_identity = {
            "producer": _QUOTE_FAST_PATH_PRODUCER,
            "producer_version": _QUOTE_FAST_PATH_VERSION,
            "dependency_hash": quote_dependency_hash,
            "decision": "complete_empty",
            "reason_code": quote_reason,
        }
        insights_candidates = select_artifact_insights(
            final_insights=visual_authority_admitted_candidates,
            candidate_insights=[],
            editorial_plan=editorial_plan,
            preserve_all=True,
            verified_mode=True,
        )
        candidate_generation_audit.update(
            {
                "admitted_verified_fact_candidate_count": len(
                    visual_authority_admitted_candidates
                ),
                "post_admission_candidate_count": len(insights_candidates),
            }
        )
        eligible_candidates = eligible_final_insight_candidates(insights_candidates)
        editorial_plan_coverage["available_final_alternatives"] = len(
            eligible_candidates
        )
        visual_authority_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        candidate_generation_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        final_insight_allowed_candidate_ids = [
            _s(candidate.get("id")).strip()
            for candidate in eligible_candidates
            if _s(candidate.get("id")).strip()
        ]
        required_verified_insight_count = adaptive_final_insight_target_count(
            editorial_plan
        )
        if len(final_insight_allowed_candidate_ids) < required_verified_insight_count:
            raise AppError(
                code="visual_authority_coverage_insufficient",
                message=(
                    "Visual authority admission does not meet the existing minimum "
                    "insight coverage requirement"
                ),
                retryable=False,
                context={
                    "report_id": report_id,
                    "required_count": required_verified_insight_count,
                    "admitted_count": len(final_insight_allowed_candidate_ids),
                    "coverage_reason": "verified_facts_below_minimum_insight_count",
                },
            )
        # Admission can reduce the candidate roster below the generic report
        # target.  In verified mode the final model may only select from the
        # exact, evidence-bound IDs that survived that admission.
        final_insight_target_count = min(
            final_insight_target_count, len(final_insight_allowed_candidate_ids)
        )
        if cache_meta is None:
            cache_meta = {}
        cache_meta["visual_authority_digest"] = visual_authority_digest
        cache_key = sha256_json(cache_meta)
        logger.info(
            log_event(
                ctx,
                role="generator",
                event="visual_authority_canary_admitted",
                module=logger.name,
                fields={
                    "report_id": report_id,
                    "admitted_count": len(insights_candidates),
                    "evaluated_count": visual_authority_audit.get("evaluated_count", 0),
                    "quarantined_count": visual_authority_audit.get(
                        "quarantined_count", 0
                    ),
                },
            )
        )
    completed_candidate_count = len(
        [candidate for candidate in insights_candidates if _s(candidate.get("text"))]
    )
    if completed_candidate_count > initial_candidate_count:
        logger.info(
            log_event(
                ctx,
                role="generator",
                event=(
                    "artifact_insights_candidates_completed_from_findings"
                    if completed_candidate_count > initial_candidate_count
                    else "artifact_insights_candidates_incomplete"
                ),
                module=logger.name,
                fields={
                    "initial_candidate_count": initial_candidate_count,
                    "candidate_count": completed_candidate_count,
                },
            )
        )
    if quote_model_required and not dependency_dag_enabled:
        quotes_final = normalize_artifact_quotes(
            stage_one_results.get("quotes", {}).get("quotes_final")
        )
        if not quotes_final and allow_quote_fallback:
            quotes_final = fallback_artifact_quotes_from_candidates(
                active_evidence.get("quote_candidates")
            )
            if quotes_final:
                logger.info(
                    log_event(
                        ctx,
                        role="generator",
                        event="artifact_quotes_completed_from_retained_candidates",
                        module=logger.name,
                        fields={"quote_count": len(quotes_final)},
                    )
                )

    verified_editorial_obligations = (
        _verified_editorial_obligation_context(
            editorial_plan,
            insights_candidates,
            visual_authority_verified_facts,
        )
        if visual_authority_admitter is not None
        else {}
    )
    insights_final_vars = {
        **base_vars,
        **editorial_plan_dependency_vars,
        "editorial_plan_json": editorial_plan_json,
        "insights_candidates_json": _dump_json(
            [
                {key: value for key, value in insight.items() if key != "verified_fact"}
                for insight in insights_candidates
            ]
            if visual_authority_admitter is not None
            else insights_candidates
        ),
        "final_insight_target_count": final_insight_target_count,
        "verified_mode": visual_authority_admitter is not None,
        "final_insight_allowed_candidate_ids_json": _dump_json(
            final_insight_allowed_candidate_ids
        ),
        "verified_editorial_obligations_json": (
            _dump_json(verified_editorial_obligations)
            if visual_authority_admitter is not None
            else ""
        ),
    }

    def validate_final_insight_references(payload: Dict[str, Any]) -> None:
        normalize_required_evidence_references(payload)
        validate_required_evidence_references(payload, insights_final_ctx)
        validate_final_insight_candidate_lineage(
            final_insights=payload.get("insights_final") or [],
            candidate_insights=insights_candidates,
        )
        if visual_authority_admitter is not None:
            validate_final_insight_editorial_coverage(
                final_insights=payload.get("insights_final") or [],
                candidate_insights=insights_candidates,
                editorial_plan=editorial_plan,
            )

    insights_final_result: Dict[str, Any]
    if dependency_dag_enabled:
        insights_final_task = ArtifactRenderTask(
            schema_version="1.0",
            step_name="insights_final",
            namespace="report_vs/artifacts/insights_final",
            variables=insights_final_vars,
            ctx=insights_final_ctx,
        )
        submit_dag_task(insights_final_task, "insights_final")
        if quote_task is not None and not quote_submitted:
            submit_dag_task(quote_task, "stage_one")
            quote_submitted = True
        while "insights_final" not in completed_artifact_tasks:
            _collect_completed_artifact_tasks(
                pending_artifact_tasks,
                completed_artifact_tasks,
                step_executor=step_executor,
            )
        insights_final_result = completed_artifact_tasks["insights_final"]
    else:
        insights_final_result = resolve_or_render_family(
            namespace="report_vs/artifacts/insights_final",
            variables=insights_final_vars,
            ctx=insights_final_ctx,
            payload_validator=validate_final_insight_references,
        )
    normalized_final_insights = normalize_artifact_insights(
        insights_final_result.get("insights_final"),
        prefix="insight",
        verified_mode=visual_authority_admitter is not None,
    )
    insights_final = (
        final_insights_for_coverage(normalized_final_insights)
        if visual_authority_admitter is not None
        else select_artifact_insights(
            final_insights=normalized_final_insights,
            candidate_insights=insights_candidates,
            editorial_plan=editorial_plan,
            require_final_candidate_lineage=True,
            verified_mode=False,
        )
    )
    if visual_authority_admitter is not None:
        validate_verified_final_insight_count(insights_final, stage="initial_selection")

        def render_focused_analysis(request: dict[str, Any]) -> dict[str, Any]:
            def validate_focused_payload(payload: dict[str, Any]) -> None:
                _validate_focused_insight_analysis(
                    payload.get("insight_analysis"), request["id"]
                )

            response = resolve_or_render_family(
                namespace="report_vs/artifacts/insight_analysis",
                variables={"insight_analysis_input_json": _dump_json(request)},
                ctx=child_context(
                    ctx, task_id=f"{ctx.task_id}:focused_insight_analysis"
                ),
                payload_validator=validate_focused_payload,
                response_contract_name="verified_insight_analysis_output",
                allow_reuse=False,
                persist_family_output=False,
            )
            return cast(dict[str, Any], response["insight_analysis"])

        insights_final = _author_verified_insight_analysis(
            insights_final, visual_authority_verified_facts, render_focused_analysis
        )
    semantic_theme_coverage: Dict[str, Any] = {}
    semantic_theme_repair: Dict[str, Any] = {}

    def material_gap_identity_lists(value: Any) -> Dict[str, List[str]]:
        """Keep only source-bound IDs when carrying gap diagnostics forward."""

        if not isinstance(value, list):
            value = []
        return {
            key: sorted(
                {
                    _s(item).strip()
                    for gap in value
                    if isinstance(gap, dict)
                    for item in gap.get(source_key, [])
                    if _s(item).strip()
                }
            )
            for key, source_key in (
                ("material_gap_fact_ids", "verified_fact_ids"),
                ("material_gap_evidence_ids", "evidence_ids"),
                ("material_gap_insight_ids", "final_insight_ids"),
            )
        }

    def semantic_coverage_diagnostics(
        final_insights: List[Dict[str, Any]],
        *,
        assessment: Any = None,
        stage: str,
        terminal_classification: str,
        failure_class: str = "",
        roster_change: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Build bounded, ID-only diagnostics for a coverage terminal outcome."""

        eligible_by_id = {
            _s(candidate.get("id")).strip(): candidate
            for candidate in eligible_final_insight_candidates(insights_candidates)
            if _s(candidate.get("id")).strip()
        }

        def evidence_ids(item: Dict[str, Any]) -> List[str]:
            values = [_s(item.get("evidence_id")).strip()]
            raw_values = item.get("evidence_ids")
            if isinstance(raw_values, list):
                values.extend(_s(value).strip() for value in raw_values)
            return list(dict.fromkeys(value for value in values if value))

        roster = []
        for insight in final_insights:
            if not isinstance(insight, dict):
                continue
            insight_id = _s(insight.get("id")).strip()
            if not insight_id:
                continue
            authoritative = eligible_by_id.get(insight_id, insight)
            fact_id = _s(authoritative.get("verified_fact_id")).strip()
            verified_fact = authoritative.get("verified_fact")
            if not fact_id and isinstance(verified_fact, dict):
                fact_id = _s(verified_fact.get("fact_id")).strip()
            authoritative_evidence_ids = evidence_ids(authoritative)
            final_evidence_ids = evidence_ids(insight)
            roster.append(
                {
                    "id": insight_id,
                    "bound_fact_id": fact_id,
                    "authoritative_primary_evidence_id": (
                        authoritative_evidence_ids[0]
                        if authoritative_evidence_ids
                        else ""
                    ),
                    "authoritative_evidence_ids": authoritative_evidence_ids,
                    "bound_evidence_ids": final_evidence_ids
                    or authoritative_evidence_ids,
                }
            )

        admitted_fact_ids = {
            _s(fact.get("fact_id")).strip()
            for fact in relevant_verified_facts
            if _s(fact.get("fact_id")).strip()
        }
        raw_themes = editorial_plan.get("themes", [])
        planned_themes: List[_ThemeCoverageDiagnostic] = [
            {
                "theme": _s(binding.get("theme")).strip(),
                "priority": binding.get("priority"),
                "fact_ids": sorted(
                    {
                        evidence_id.removeprefix(VERIFIED_FACT_EVIDENCE_PREFIX)
                        for value in theme.get("evidence_ids", [])
                        if (evidence_id := _s(value).strip()).startswith(
                            VERIFIED_FACT_EVIDENCE_PREFIX
                        )
                        and evidence_id.removeprefix(VERIFIED_FACT_EVIDENCE_PREFIX)
                        in admitted_fact_ids
                    }
                ),
            }
            for binding, theme in zip(
                editorial_plan_theme_bindings(editorial_plan), raw_themes, strict=True
            )
        ]
        planned_theme_ids = sorted(
            {
                fact_id
                for theme in planned_themes
                for fact_id in theme["fact_ids"]
                if fact_id
            }
        )
        model_assessments: List[_ModelThemeAssessment] = []
        raw_assessments = (
            assessment.get("theme_coverage") if isinstance(assessment, dict) else []
        )
        if isinstance(raw_assessments, list):
            for item in raw_assessments:
                if not isinstance(item, dict):
                    continue
                model_assessments.append(
                    {
                        "theme": _s(item.get("theme")).strip(),
                        "status": _s(item.get("status")).strip(),
                        "resolution": _s(item.get("resolution")).strip(),
                        "importance": _s(item.get("importance")).strip(),
                        "supporting_insight_ids": [
                            _s(value).strip()
                            for value in item.get("supporting_insight_ids", [])
                            if _s(value).strip()
                        ],
                        "reason": _s(item.get("explanation")).strip()[:240],
                    }
                )
        selection = final_insight_editorial_coverage(
            final_insights=final_insights,
            candidate_insights=insights_candidates,
            editorial_plan=editorial_plan,
        )
        theme_fact_ids = {
            theme["theme"]: set(theme["fact_ids"])
            for theme in planned_themes
            if theme["theme"]
        }
        omitted_theme_names = {
            _s(theme).strip()
            for theme in selection["omitted_themes"]
            if _s(theme).strip()
        }
        omitted_theme_names.update(
            item["theme"]
            for item in model_assessments
            if item["theme"] and item["status"].lower() != "covered"
        )
        omitted_theme_ids = sorted(
            {
                fact_id
                for theme in omitted_theme_names
                for fact_id in theme_fact_ids.get(_s(theme).strip(), set())
                if fact_id
            }
        )
        essential_fact_ids = {
            fact_id
            for binding, planned in zip(
                editorial_plan_theme_bindings(editorial_plan),
                planned_themes,
                strict=True,
            )
            if _s(binding.get("importance")).strip().casefold() == "essential"
            for fact_id in planned["fact_ids"]
        }
        omitted_essential_fact_ids = sorted(
            fact_id for fact_id in omitted_theme_ids if fact_id in essential_fact_ids
        )
        recovery_attempts = semantic_theme_repair.get("attempts", {})
        recovery_attempt_count = (
            sum(
                value
                for value in recovery_attempts.values()
                if isinstance(value, int) and not isinstance(value, bool)
            )
            if isinstance(recovery_attempts, dict)
            else 0
        )
        recovery_path = _s(semantic_theme_repair.get("recovery_kind")).strip()
        if not recovery_path:
            recovery_path = "not_attempted"
        if isinstance(assessment, dict) and "material_gaps" in assessment:
            material_gap_ids = material_gap_identity_lists(
                assessment.get("material_gaps")
            )
        else:
            material_gap_ids = {
                key: [
                    _s(item).strip()
                    for item in semantic_theme_repair.get(key, [])
                    if _s(item).strip()
                ]
                for key in (
                    "material_gap_fact_ids",
                    "material_gap_evidence_ids",
                    "material_gap_insight_ids",
                )
            }
        return {
            "stage": stage,
            "assessment_phase": "semantic_theme_coverage",
            "terminal_classification": terminal_classification,
            "failure_class": failure_class or terminal_classification,
            "repair_stage": stage,
            "disposition": terminal_classification,
            "target_count": final_insight_target_count,
            "planned_themes": planned_themes,
            "planned_theme_ids": planned_theme_ids,
            "original_plan_identity": sha256_json(original_verified_editorial_plan),
            "current_plan_identity": sha256_json(editorial_plan),
            "original_essential_obligations": deepcopy(original_essential_obligations),
            "admitted_fact_ids": sorted(
                _s(fact.get("fact_id")).strip()
                for fact in relevant_verified_facts
                if _s(fact.get("fact_id")).strip()
            ),
            "omitted_theme_ids": omitted_theme_ids,
            "omitted_essential_fact_ids": omitted_essential_fact_ids,
            "selected_candidate_ids": [item["id"] for item in roster],
            "eligible_candidate_ids": sorted(eligible_by_id),
            "selected_count": len(roster),
            "final_roster_count": len(roster),
            "recovery_path": recovery_path,
            "recovery_attempt_count": recovery_attempt_count,
            "final_roster": roster,
            "theme_verdicts": model_assessments,
            "original_essential_obligation_assessments": deepcopy(
                assessment.get("original_essential_obligation_assessments", [])
                if isinstance(assessment, dict)
                else []
            ),
            "report_completeness": (
                _s(assessment.get("report_completeness")).strip()
                if isinstance(assessment, dict)
                else ""
            ),
            "diagnosis": (
                _s(assessment.get("diagnosis")).strip()
                if isinstance(assessment, dict)
                else ""
            ),
            "recovery_action": (
                _s(assessment.get("recovery_action")).strip()
                if isinstance(assessment, dict)
                else ""
            ),
            **material_gap_ids,
            "missing_themes": selection["omitted_themes"],
            "substitutions": deepcopy(roster_change or {}),
            "recovery_attempts": deepcopy(semantic_theme_repair.get("attempts", {})),
            "replan": deepcopy(semantic_theme_repair.get("replan", {})),
        }

    def run_verified_replan_insights(
        trigger_error: AppError,
        assessment: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Apply the one admitted replan before asking for rewritten insights."""

        nonlocal editorial_plan
        nonlocal editorial_plan_json
        nonlocal final_insight_target_count
        nonlocal summary_evidence_json
        diagnosis = _s(assessment.get("diagnosis")).strip().casefold()
        recovery_action = _s(assessment.get("recovery_action")).strip().casefold()
        semantic_theme_repair["replan"] = {
            "attempted": True,
            "attempt": 1,
            "status": "in_progress",
            "trigger": {
                "diagnosis": diagnosis,
                "recovery_action": recovery_action,
            },
        }
        semantic_theme_repair.setdefault("attempts", {})["replan"] = 1
        replan_feedback = {
            "failure": {
                "code": trigger_error.code,
                "message": trigger_error.message,
                "diagnosis": diagnosis,
                "recovery_action": recovery_action,
            },
            "independent_assessment": assessment,
            "original_editorial_plan": original_verified_editorial_plan,
            "original_essential_obligations": original_essential_obligations,
            "immutable_admitted_candidate_ids": final_insight_allowed_candidate_ids,
        }
        try:
            revised_plan_result = resolve_or_render_family(
                namespace="report_vs/artifacts/editorial_plan",
                variables={
                    **base_vars,
                    "doc_map_json": _dump_json(active_doc_map),
                    "evidence_json": _dump_json(active_evidence),
                    "canonical_evidence_ids_json": _dump_json(
                        verified_fact_evidence_ids
                    ),
                    "verified_facts_json": _dump_json(visual_authority_verified_facts),
                    "verified_limitation_evidence_ids_json": (
                        verified_limitation_evidence_ids_json
                    ),
                    "discovery_editorial_plan_json": _dump_json(
                        discovery_editorial_plan
                    ),
                    "admitted_candidate_ids_json": _dump_json(
                        final_insight_allowed_candidate_ids
                    ),
                    "immutable_admitted_candidate_ids_json": _dump_json(
                        final_insight_allowed_candidate_ids
                    ),
                    "original_editorial_plan_json": _dump_json(
                        original_verified_editorial_plan
                    ),
                    "original_essential_obligations_json": _dump_json(
                        original_essential_obligations
                    ),
                    "coverage_failure_assessment_json": _dump_json(replan_feedback),
                    "editorial_plan_phase": "verified_replan",
                },
                ctx=child_context(
                    ctx,
                    task_id=f"{ctx.task_id}:semantic_repair:editorial_plan",
                ),
                payload_validator=lambda payload: validate_editorial_plan(
                    payload,
                    child_context(
                        ctx,
                        task_id=f"{ctx.task_id}:semantic_repair:editorial_plan:validation",
                    ),
                    verified_boundary=True,
                ),
            )
            revised_raw_plan = revised_plan_result.get("editorial_plan")
            revised_plan = normalize_artifact_editorial_plan(revised_raw_plan)
            validate_verified_plan_revision(revised_plan)
        except AppError as replan_error:
            semantic_theme_repair["replan"]["status"] = "failed"
            semantic_theme_repair["status"] = "blocked_incomplete_roster"
            semantic_theme_repair["terminal_classification"] = (
                "semantic_theme_repair_exhausted"
            )
            replan_error.context["semantic_theme_repair"] = deepcopy(
                semantic_theme_repair
            )
            raise

        editorial_plan = revised_plan
        refresh_verified_editorial_plan_dependencies(
            revised_raw_plan,
            editorial_plan,
            phase="verified_replan",
        )
        final_insight_target_count = adaptive_final_insight_target_count(editorial_plan)
        if final_insight_target_count > len(final_insight_allowed_candidate_ids):
            error = AppError(
                code="visual_authority_coverage_insufficient",
                message=(
                    "Verified editorial replanning requires more distinct insights "
                    "than the admitted candidate roster supports"
                ),
                retryable=False,
                context={
                    "required_count": final_insight_target_count,
                    "admitted_count": len(final_insight_allowed_candidate_ids),
                    "coverage_reason": "verified_replan_candidate_shortfall",
                },
            )
            semantic_theme_repair["replan"]["status"] = "failed"
            semantic_theme_repair["status"] = "blocked_incomplete_roster"
            error.context["semantic_theme_repair"] = deepcopy(semantic_theme_repair)
            raise error from trigger_error
        insights_final_vars.update(
            editorial_plan_dependency_vars,
            editorial_plan_json=editorial_plan_json,
            final_insight_target_count=final_insight_target_count,
            verified_editorial_obligations_json=_dump_json(
                _verified_editorial_obligation_context(
                    editorial_plan,
                    insights_candidates,
                    visual_authority_verified_facts,
                )
            ),
        )
        summary_evidence_json = _summary_prioritized_evidence_json(
            active_evidence, editorial_plan
        )
        editorial_plan_coverage.update(
            {
                "planned_themes": [
                    theme["theme"] for theme in editorial_plan["themes"]
                ],
                "planned_theme_bindings": deepcopy(editorial_plan["themes"]),
                "supported_theme_count": len(editorial_plan["themes"]),
                "replanned": True,
            }
        )
        visual_authority_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        candidate_generation_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        return resolve_or_render_family(
            namespace="report_vs/artifacts/insights_final",
            variables={
                **insights_final_vars,
                "current_insights_final_json": _dump_json(insights_final),
                "semantic_theme_coverage_feedback_json": _dump_json(replan_feedback),
            },
            ctx=child_context(
                ctx,
                task_id=f"{ctx.task_id}:semantic_repair:replanned_insights_final",
            ),
            payload_validator=validate_final_insight_references,
        )

    theme_bindings = editorial_plan_theme_bindings(editorial_plan)
    relevant_verified_facts = [
        fact for fact in visual_authority_verified_facts if isinstance(fact, dict)
    ]

    def build_theme_coverage_variables(
        current_insights: List[Dict[str, Any]],
    ) -> Dict[str, str]:
        """Build coverage inputs from the currently accepted plan and roster."""

        return {
            "editorial_plan_json": editorial_plan_json,
            "insights_final_json": semantic_theme_coverage_insights_json(
                current_insights,
                authoritative_facts=visual_authority_verified_facts,
            ),
            "verified_facts_json": _dump_json(relevant_verified_facts),
            "original_essential_obligations_json": _dump_json(
                original_essential_obligations
            ),
        }

    def theme_coverage_payload_validator(
        current_insights: List[Dict[str, Any]],
        *,
        require_original_obligation_assessment: bool,
    ) -> Callable[[Dict[str, Any]], None]:
        """Apply the existing coverage validator at the response boundary.

        Structural/identity failures must enter bounded structured recovery.
        A valid semantic negative is deliberately allowed through so the
        existing targeted-repair, replan, or quarantine decision can act on it.
        """

        def validate(payload: Dict[str, Any]) -> None:
            normalized = normalize_editorial_theme_coverage_assessment(
                payload=payload,
                editorial_plan=editorial_plan,
                candidate_insights=insights_candidates,
            )
            payload.clear()
            payload.update(normalized)
            try:
                validate_substantive_editorial_theme_coverage(
                    payload=payload,
                    editorial_plan=editorial_plan,
                    final_insights=current_insights,
                    candidate_insights=insights_candidates,
                    original_essential_obligations=original_essential_obligations,
                    require_original_obligation_assessment=(
                        require_original_obligation_assessment
                    ),
                )
            except AppError as error:
                if bool(error.context.get("assessment_contract_failure")):
                    raise

        return validate

    coverage_challenge_audit: Dict[str, Any] = {}
    coverage_challenge_history: List[Dict[str, Any]] = []

    def challenge_coverage(
        assessment: Dict[str, Any],
        *,
        require_original_obligation_assessment: bool,
        stage: str,
    ) -> Dict[str, Any]:
        nonlocal coverage_challenge_audit
        if not (
            coverage_gap_challenger is not None
            and assessment.get("report_completeness") == "incomplete"
            and assessment.get("diagnosis") == "material_report_completeness"
        ):
            return assessment
        try:
            validate_substantive_editorial_theme_coverage(
                payload=assessment,
                editorial_plan=editorial_plan,
                final_insights=insights_final,
                candidate_insights=insights_candidates,
                original_essential_obligations=original_essential_obligations,
                require_original_obligation_assessment=require_original_obligation_assessment,
            )
        except AppError as original_error:
            if (
                original_error.code != "artifact_final_insight_coverage_invalid"
                or original_error.context.get("assessment_contract_failure")
                is not False
                or not original_error.context.get("material_gaps")
            ):
                raise
            try:
                response = coverage_gap_challenger(
                    EditorialCoverageChallengeRequest(
                        schema_version="1.0",
                        original_assessment=deepcopy(assessment),
                        editorial_plan=deepcopy(editorial_plan),
                        final_insights=deepcopy(insights_final),
                        candidate_insights=deepcopy(insights_candidates),
                        verified_facts=deepcopy(relevant_verified_facts),
                        original_essential_obligations=deepcopy(
                            original_essential_obligations
                        ),
                        require_original_obligation_assessment=require_original_obligation_assessment,
                        ctx=child_context(
                            ctx, task_id=f"{ctx.task_id}:{stage}:coverage_challenge"
                        ),
                    )
                )
            except StructuredOutputFailure as challenge_error:
                challenge_cause = challenge_error.context.get(
                    "original_error_class"
                ) or challenge_error.context.get("error_class")
                if (
                    challenge_error.code != "artifact_structured_output_invalid"
                    or challenge_cause
                    not in {
                        "editorial_coverage_challenge_invalid",
                        "artifact_final_insight_coverage_invalid",
                    }
                ):
                    raise
                entry: Dict[str, Any] = {
                    "schema_version": "1.0",
                    "original_assessment_sha256": sha256_json(assessment),
                    "effective_assessment_sha256": sha256_json(assessment),
                    "challenge_response_sha256": "",
                    "verdicts": [],
                    "verdict_details": [],
                    "request_id": "",
                    "prompt_identity": {},
                    "failure_code": challenge_cause,
                }
                coverage_challenge_history.append(entry)
                coverage_challenge_audit = {
                    **entry,
                    "history": deepcopy(coverage_challenge_history),
                }
                return assessment
            if (
                not isinstance(response, EditorialCoverageChallengeResponse)
                or response.schema_version != "1.0"
            ):
                raise AppError(
                    code="editorial_coverage_challenge_invalid",
                    message="Coverage challenge returned an invalid contract",
                    retryable=False,
                ) from original_error
            effective = resolve_editorial_coverage_challenge(
                original_assessment=assessment,
                challenge={"verdicts": response.verdicts},
                editorial_plan=editorial_plan,
                candidate_insights=insights_candidates,
                final_insights=insights_final,
                original_essential_obligations=original_essential_obligations,
                require_original_obligation_assessment=require_original_obligation_assessment,
            )
            entry = {
                "schema_version": "1.0",
                "original_assessment_sha256": sha256_json(assessment),
                "effective_assessment_sha256": sha256_json(effective),
                "challenge_response_sha256": sha256_json(response.verdicts),
                "verdicts": [item.get("verdict") for item in response.verdicts],
                "verdict_details": [
                    {
                        "gap_index": item.get("gap_index"),
                        "verdict": item.get("verdict"),
                        "supporting_insight_id": item.get("supporting_insight_id"),
                        "supporting_quote_sha256": sha256(
                            item.get("supporting_quote", "").encode("utf-8")
                        ).hexdigest(),
                        "explanation_sha256": sha256(
                            item.get("explanation", "").encode("utf-8")
                        ).hexdigest(),
                    }
                    for item in response.verdicts
                ],
                "request_id": response.request_id,
                "prompt_identity": deepcopy(response.prompt_identity),
            }
            coverage_challenge_history.append(entry)
            coverage_challenge_audit = {
                **entry,
                "history": deepcopy(coverage_challenge_history),
            }
            return effective
        return assessment

    if (
        visual_authority_admitter is not None
        and theme_bindings
        and relevant_verified_facts
    ):
        theme_coverage_variables = build_theme_coverage_variables(insights_final)
        semantic_theme_coverage_result = resolve_or_render_family(
            namespace="report_vs/artifacts/editorial_theme_coverage",
            variables=theme_coverage_variables,
            ctx=child_context(
                ctx,
                task_id=f"{ctx.task_id}:editorial_theme_coverage",
            ),
            response_contract_name="editorial_theme_coverage_output",
            response_contract_identity_version="v7",
            payload_validator=theme_coverage_payload_validator(
                insights_final,
                require_original_obligation_assessment=bool(
                    semantic_theme_repair.get("replan", {}).get("attempted")
                ),
            ),
        )
        semantic_theme_coverage_result = challenge_coverage(
            semantic_theme_coverage_result,
            stage="initial",
            require_original_obligation_assessment=bool(
                semantic_theme_repair.get("replan", {}).get("attempted")
            ),
        )
        try:
            semantic_theme_coverage = validate_substantive_editorial_theme_coverage(
                payload=semantic_theme_coverage_result,
                editorial_plan=editorial_plan,
                final_insights=insights_final,
                candidate_insights=insights_candidates,
                original_essential_obligations=original_essential_obligations,
                require_original_obligation_assessment=bool(
                    semantic_theme_repair.get("replan", {}).get("attempted")
                ),
            )
        except AppError as error:
            error.context["coverage_diagnostics"] = semantic_coverage_diagnostics(
                insights_final,
                assessment=semantic_theme_coverage_result,
                stage="initial_selection",
                terminal_classification="semantic_theme_repair_requested",
                failure_class=error.code,
            )
            recovery_kind = _classify_verified_semantic_recovery(
                assessment=semantic_theme_coverage_result,
                error_context=error.context,
            )
            coverage_diagnostics = error.context.get("coverage_diagnostics")
            if isinstance(coverage_diagnostics, dict):
                coverage_diagnostics["recovery_path"] = recovery_kind
                coverage_diagnostics["recovery_attempt_count"] = 0
            omitted_themes = error.context.get("omitted_themes")
            if not isinstance(omitted_themes, list) or not omitted_themes:
                omitted_themes = error.context.get("omitted_central_themes")
            if (
                error.code != "artifact_final_insight_coverage_invalid"
                or recovery_kind in {"fail_closed", "quarantine"}
                or (
                    recovery_kind not in {"replan", "targeted_rewrite"}
                    and (not isinstance(omitted_themes, list) or not omitted_themes)
                )
            ):
                error.context["semantic_theme_repair"] = {
                    "attempted": False,
                    "status": "quarantined"
                    if recovery_kind == "quarantine"
                    else "blocked_incomplete_roster",
                    "terminal_classification": (
                        "evidence_insufficiency"
                        if recovery_kind == "quarantine"
                        else "semantic_theme_recovery_contract_invalid"
                    ),
                    "recovery_kind": recovery_kind,
                    "diagnosis": _s(
                        semantic_theme_coverage_result.get("diagnosis")
                    ).strip(),
                    "recovery_action": _s(
                        semantic_theme_coverage_result.get("recovery_action")
                    ).strip(),
                    **material_gap_identity_lists(
                        error.context.get("material_gaps", [])
                    ),
                }
                raise
            if not isinstance(omitted_themes, list):
                omitted_themes = []
            omitted_central_themes = error.context.get("omitted_central_themes")
            if not isinstance(omitted_central_themes, list):
                omitted_central_themes = []
            semantic_theme_repair = {
                "attempted": True,
                "status": "in_progress",
                "attempts": {
                    "targeted_rewrite": 0,
                    "replan": 0,
                },
                "reason_code": error.code,
                "recovery_kind": recovery_kind,
                "diagnosis": _s(
                    semantic_theme_coverage_result.get("diagnosis")
                ).strip(),
                "recovery_action": _s(
                    semantic_theme_coverage_result.get("recovery_action")
                ).strip(),
                "omitted_themes": [
                    _s(theme).strip() for theme in omitted_themes if _s(theme).strip()
                ],
                "omitted_central_themes": [
                    _s(theme).strip()
                    for theme in omitted_central_themes
                    if _s(theme).strip()
                ],
                **material_gap_identity_lists(error.context.get("material_gaps", [])),
            }
            repair_scope = _build_semantic_repair_scope(
                editorial_plan=editorial_plan,
                assessment=semantic_theme_coverage_result,
                error_context=error.context,
                current_insights=insights_final,
                candidate_insights=insights_candidates,
            )
            targeted_insight_ids = list(repair_scope.get("targeted_insight_ids", []))
            if recovery_kind == "targeted_rewrite" and repair_scope.get("mode") != (
                "targeted_rewrite"
            ):
                semantic_theme_repair.update(
                    {
                        "status": "blocked_incomplete_roster",
                        "terminal_classification": (
                            "semantic_theme_repair_scope_invalid"
                        ),
                        "repair_scope": deepcopy(repair_scope),
                    }
                )
                error.context["semantic_theme_repair"] = deepcopy(semantic_theme_repair)
                raise error
            semantic_theme_repair["targeted_insight_ids"] = targeted_insight_ids
            semantic_theme_repair["repair_scope"] = deepcopy(repair_scope)
            scoped_candidate_ids = set(repair_scope.get("authorized_candidate_ids", []))
            semantic_theme_focal_facts = _verified_semantic_repair_focal_facts(
                material_gaps=error.context.get("material_gaps", []),
                repair_scope=repair_scope,
                verified_facts=visual_authority_verified_facts,
                candidate_insights=insights_candidates,
                current_insights=insights_final,
            )
            targeted_final_insights = [
                deepcopy(insight)
                for insight in insights_final
                if _s(insight.get("id")).strip() in set(targeted_insight_ids)
            ]
            eligible_admitted_candidate_alternatives = [
                {
                    key: candidate[key]
                    for key in (
                        "id",
                        "text",
                        "evidence_id",
                        "evidence_ids",
                        "metric",
                        "coverage_role",
                        "report_type_lens",
                    )
                    if key in candidate
                }
                for candidate in eligible_final_insight_candidates(insights_candidates)
                if _s(candidate.get("id")).strip() in scoped_candidate_ids
            ]
            # The repair model needs only the independent diagnosis, exact
            # source-bound gaps, and affected theme identities.  Scope,
            # focal facts, candidate alternatives, and authorized IDs remain
            # separate canonical inputs below.
            repair_feedback = {
                "diagnosis": semantic_theme_repair["diagnosis"],
                "material_gaps": deepcopy(error.context.get("material_gaps", [])),
                "affected_theme_ids": list(repair_scope.get("affected_themes", [])),
            }

            def validate_scoped_final_insight_patch(
                payload: Dict[str, Any],
            ) -> None:
                normalize_required_evidence_references(payload)
                validate_required_evidence_references(payload, insights_final_ctx)
                _validate_scoped_insight_patch(
                    payload,
                    repair_scope=repair_scope,
                    candidate_insights=insights_candidates,
                )

            repaired_result = (
                run_verified_replan_insights(
                    error,
                    semantic_theme_coverage_result,
                )
                if recovery_kind == "replan"
                else resolve_or_render_family(
                    namespace="report_vs/artifacts/insights_final",
                    variables={
                        **insights_final_vars,
                        "insights_candidates_json": _dump_json(
                            eligible_admitted_candidate_alternatives
                        ),
                        "final_insight_allowed_candidate_ids_json": _dump_json(
                            repair_scope.get("authorized_candidate_ids", [])
                        ),
                        "verified_editorial_obligations_json": "",
                        "current_insights_final_json": "",
                        "semantic_theme_targeted_insight_ids_json": _dump_json(
                            targeted_insight_ids
                        ),
                        "semantic_theme_targeted_insights_json": _dump_json(
                            targeted_final_insights
                        ),
                        "semantic_theme_repair_scope_json": _dump_json(repair_scope),
                        "semantic_theme_focal_facts_json": _dump_json(
                            semantic_theme_focal_facts
                        ),
                        "semantic_theme_allowed_patch_ids_json": _dump_json(
                            repair_scope.get("authorized_candidate_ids", [])
                        ),
                        "semantic_theme_coverage_feedback_json": _dump_json(
                            repair_feedback
                        ),
                    },
                    ctx=child_context(
                        ctx,
                        task_id=f"{ctx.task_id}:semantic_repair:insights_final",
                    ),
                    payload_validator=validate_scoped_final_insight_patch,
                    allow_reuse=False,
                    persist_family_output=False,
                )
            )
            semantic_theme_repair["attempts"]["targeted_rewrite"] = (
                0 if recovery_kind == "replan" else 1
            )
            raw_repaired_insights = repaired_result.get("insights_final")
            repaired_insights = normalize_artifact_insights(
                raw_repaired_insights,
                prefix="insight",
                verified_mode=True,
            )
            if recovery_kind == "targeted_rewrite":
                _validate_scoped_insight_patch(
                    {"insights_final": repaired_insights},
                    repair_scope=repair_scope,
                    candidate_insights=insights_candidates,
                )
                repaired_insights = _merge_scoped_insight_repair(
                    current_insights=insights_final,
                    repaired_insights=repaired_insights,
                    raw_repaired_insights=(
                        raw_repaired_insights
                        if isinstance(raw_repaired_insights, list)
                        else []
                    ),
                    repair_scope=repair_scope,
                )
                semantic_theme_repair["transient_prompt_identity"] = deepcopy(
                    transient_prompt_identities.get(
                        "report_vs/artifacts/insights_final", {}
                    )
                )
                semantic_theme_repair["transient_family_reuse"] = deepcopy(
                    transient_family_reuse.get("report_vs/artifacts/insights_final", {})
                )
            before_ids = {
                _s(insight.get("id")).strip()
                for insight in insights_final
                if isinstance(insight, dict) and _s(insight.get("id")).strip()
            }
            after_ids = {
                _s(insight.get("id")).strip()
                for insight in repaired_insights
                if isinstance(insight, dict) and _s(insight.get("id")).strip()
            }
            semantic_theme_repair["roster_change"] = {
                "before_count": len(insights_final),
                "after_count": len(repaired_insights),
                "added_ids": sorted(after_ids - before_ids),
                "displaced_ids": sorted(before_ids - after_ids),
            }
            if recovery_kind == "targeted_rewrite":
                insights_final = [
                    restore_artifact_insight_factual_fields(
                        insight,
                        insights_candidates,
                        preserve_unknown_metric_fields=True,
                    )
                    for insight in repaired_insights
                ]
                validate_final_insight_references({"insights_final": insights_final})
            else:
                insights_final = final_insights_for_coverage(repaired_insights)
            validate_verified_final_insight_count(
                insights_final, stage="semantic_repair"
            )
            theme_coverage_variables = build_theme_coverage_variables(insights_final)
            semantic_theme_coverage_result = resolve_or_render_family(
                namespace="report_vs/artifacts/editorial_theme_coverage",
                variables=theme_coverage_variables,
                ctx=child_context(
                    ctx,
                    task_id=f"{ctx.task_id}:semantic_repair:editorial_theme_coverage",
                ),
                response_contract_name="editorial_theme_coverage_output",
                response_contract_identity_version="v7",
                payload_validator=theme_coverage_payload_validator(
                    insights_final,
                    require_original_obligation_assessment=bool(
                        semantic_theme_repair.get("replan", {}).get("attempted")
                    ),
                ),
            )
            semantic_theme_coverage_result = challenge_coverage(
                semantic_theme_coverage_result,
                stage="semantic_repair",
                require_original_obligation_assessment=bool(
                    semantic_theme_repair.get("replan", {}).get("attempted")
                ),
            )
            try:
                semantic_theme_coverage = validate_substantive_editorial_theme_coverage(
                    payload=semantic_theme_coverage_result,
                    editorial_plan=editorial_plan,
                    final_insights=insights_final,
                    candidate_insights=insights_candidates,
                    original_essential_obligations=original_essential_obligations,
                    require_original_obligation_assessment=bool(
                        semantic_theme_repair.get("replan", {}).get("attempted")
                    ),
                )
            except AppError as coverage_error:
                material_gaps = coverage_error.context.get("material_gaps")
                if isinstance(material_gaps, list):
                    semantic_theme_repair.update(
                        material_gap_identity_lists(material_gaps)
                    )
                recovery_action = (
                    _s(semantic_theme_coverage_result.get("recovery_action"))
                    .strip()
                    .casefold()
                )
                diagnosis = (
                    _s(semantic_theme_coverage_result.get("diagnosis"))
                    .strip()
                    .casefold()
                )
                should_replan = recovery_action == "replan" or diagnosis in {
                    "redundant_optional_theme",
                    "infeasible_plan",
                }
                should_replan = should_replan and not bool(
                    semantic_theme_repair.get("replan", {}).get("attempted")
                )
                replan_succeeded = False
                if should_replan:
                    semantic_theme_repair["replan"] = {
                        "attempted": True,
                        "attempt": 1,
                        "status": "in_progress",
                        "trigger": {
                            "diagnosis": diagnosis,
                            "recovery_action": recovery_action,
                        },
                    }
                    semantic_theme_repair.setdefault("attempts", {})["replan"] = 1
                    replan_feedback = {
                        "failure": {
                            "code": coverage_error.code,
                            "message": coverage_error.message,
                            "diagnosis": diagnosis,
                            "recovery_action": recovery_action,
                        },
                        "independent_assessment": semantic_theme_coverage_result,
                        "original_editorial_plan": original_verified_editorial_plan,
                        "immutable_admitted_candidate_ids": (
                            final_insight_allowed_candidate_ids
                        ),
                    }
                    try:
                        revised_plan_result = resolve_or_render_family(
                            namespace="report_vs/artifacts/editorial_plan",
                            variables={
                                **base_vars,
                                "doc_map_json": _dump_json(active_doc_map),
                                "evidence_json": _dump_json(active_evidence),
                                "canonical_evidence_ids_json": _dump_json(
                                    verified_fact_evidence_ids
                                ),
                                "verified_facts_json": _dump_json(
                                    visual_authority_verified_facts
                                ),
                                "verified_limitation_evidence_ids_json": (
                                    verified_limitation_evidence_ids_json
                                ),
                                "discovery_editorial_plan_json": _dump_json(
                                    discovery_editorial_plan
                                ),
                                "admitted_candidate_ids_json": _dump_json(
                                    final_insight_allowed_candidate_ids
                                ),
                                "immutable_admitted_candidate_ids_json": _dump_json(
                                    final_insight_allowed_candidate_ids
                                ),
                                "original_editorial_plan_json": _dump_json(
                                    original_verified_editorial_plan
                                ),
                                "coverage_failure_assessment_json": _dump_json(
                                    replan_feedback
                                ),
                                "original_essential_obligations_json": _dump_json(
                                    original_essential_obligations
                                ),
                                "editorial_plan_phase": "verified_replan",
                            },
                            ctx=child_context(
                                ctx,
                                task_id=f"{ctx.task_id}:semantic_repair:editorial_plan",
                            ),
                            payload_validator=lambda payload: validate_editorial_plan(
                                payload,
                                child_context(
                                    ctx,
                                    task_id=f"{ctx.task_id}:semantic_repair:editorial_plan:validation",
                                ),
                                verified_boundary=True,
                            ),
                        )
                        revised_raw_plan = revised_plan_result.get("editorial_plan")
                        revised_plan = normalize_artifact_editorial_plan(
                            revised_raw_plan
                        )
                        validate_verified_plan_revision(revised_plan)
                    except AppError as replan_error:
                        semantic_theme_repair["replan"]["status"] = "failed"
                        semantic_theme_repair["status"] = "blocked_incomplete_roster"
                        semantic_theme_repair["terminal_classification"] = (
                            "semantic_theme_repair_exhausted"
                        )
                        replan_error.context["semantic_theme_repair"] = deepcopy(
                            semantic_theme_repair
                        )
                        raise

                    editorial_plan = revised_plan
                    refresh_verified_editorial_plan_dependencies(
                        revised_raw_plan,
                        editorial_plan,
                        phase="verified_replan",
                    )
                    final_insight_target_count = adaptive_final_insight_target_count(
                        editorial_plan
                    )
                    if final_insight_target_count > len(
                        final_insight_allowed_candidate_ids
                    ):
                        raise AppError(
                            code="visual_authority_coverage_insufficient",
                            message=(
                                "Verified editorial replanning requires more distinct "
                                "insights than the admitted candidate roster supports"
                            ),
                            retryable=False,
                            context={
                                "required_count": final_insight_target_count,
                                "admitted_count": len(
                                    final_insight_allowed_candidate_ids
                                ),
                                "coverage_reason": (
                                    "verified_replan_candidate_shortfall"
                                ),
                            },
                        ) from coverage_error
                    insights_final_vars.update(
                        editorial_plan_dependency_vars,
                        editorial_plan_json=editorial_plan_json,
                        final_insight_target_count=final_insight_target_count,
                        verified_editorial_obligations_json=_dump_json(
                            _verified_editorial_obligation_context(
                                editorial_plan,
                                insights_candidates,
                                visual_authority_verified_facts,
                            )
                        ),
                    )
                    summary_evidence_json = _summary_prioritized_evidence_json(
                        active_evidence, editorial_plan
                    )
                    editorial_plan_coverage.update(
                        {
                            "planned_themes": [
                                theme["theme"] for theme in editorial_plan["themes"]
                            ],
                            "planned_theme_bindings": deepcopy(
                                editorial_plan["themes"]
                            ),
                            "supported_theme_count": len(editorial_plan["themes"]),
                            "replanned": True,
                        }
                    )
                    visual_authority_audit["editorial_plan_coverage"] = deepcopy(
                        editorial_plan_coverage
                    )
                    candidate_generation_audit["editorial_plan_coverage"] = deepcopy(
                        editorial_plan_coverage
                    )
                    replanned_result = resolve_or_render_family(
                        namespace="report_vs/artifacts/insights_final",
                        variables={
                            **insights_final_vars,
                            "current_insights_final_json": _dump_json(insights_final),
                            "semantic_theme_coverage_feedback_json": _dump_json(
                                replan_feedback
                            ),
                        },
                        ctx=child_context(
                            ctx,
                            task_id=f"{ctx.task_id}:semantic_repair:replanned_insights_final",
                        ),
                        payload_validator=validate_final_insight_references,
                    )
                    replanned_insights = normalize_artifact_insights(
                        replanned_result.get("insights_final"),
                        prefix="insight",
                        verified_mode=True,
                    )
                    before_replan_ids = {
                        _s(insight.get("id")).strip()
                        for insight in insights_final
                        if isinstance(insight, dict) and _s(insight.get("id")).strip()
                    }
                    after_replan_ids = {
                        _s(insight.get("id")).strip()
                        for insight in replanned_insights
                        if isinstance(insight, dict) and _s(insight.get("id")).strip()
                    }
                    semantic_theme_repair["replan"]["roster_change"] = {
                        "before_count": len(insights_final),
                        "after_count": len(replanned_insights),
                        "added_ids": sorted(after_replan_ids - before_replan_ids),
                        "displaced_ids": sorted(before_replan_ids - after_replan_ids),
                    }
                    insights_final = final_insights_for_coverage(replanned_insights)
                    validate_verified_final_insight_count(
                        insights_final, stage="semantic_replan"
                    )
                    theme_bindings = editorial_plan_theme_bindings(editorial_plan)
                    theme_coverage_variables = build_theme_coverage_variables(
                        insights_final
                    )
                    semantic_theme_coverage_result = resolve_or_render_family(
                        namespace="report_vs/artifacts/editorial_theme_coverage",
                        variables=theme_coverage_variables,
                        ctx=child_context(
                            ctx,
                            task_id=f"{ctx.task_id}:semantic_repair:replanned_editorial_theme_coverage",
                        ),
                        response_contract_name="editorial_theme_coverage_output",
                        response_contract_identity_version="v7",
                        payload_validator=theme_coverage_payload_validator(
                            insights_final,
                            require_original_obligation_assessment=True,
                        ),
                    )
                    semantic_theme_coverage_result = challenge_coverage(
                        semantic_theme_coverage_result,
                        stage="semantic_replan",
                        require_original_obligation_assessment=True,
                    )
                    try:
                        semantic_theme_coverage = (
                            validate_substantive_editorial_theme_coverage(
                                payload=semantic_theme_coverage_result,
                                editorial_plan=editorial_plan,
                                final_insights=insights_final,
                                candidate_insights=insights_candidates,
                                original_essential_obligations=(
                                    original_essential_obligations
                                ),
                                require_original_obligation_assessment=True,
                            )
                        )
                    except AppError as replan_coverage_error:
                        semantic_theme_repair["replan"]["status"] = "failed"
                        semantic_theme_repair["status"] = "blocked_incomplete_roster"
                        semantic_theme_repair["terminal_classification"] = (
                            "semantic_theme_repair_exhausted"
                        )
                        replan_coverage_error.context["coverage_diagnostics"] = (
                            semantic_coverage_diagnostics(
                                insights_final,
                                assessment=semantic_theme_coverage_result,
                                stage="semantic_replan",
                                terminal_classification=(
                                    "semantic_theme_repair_exhausted"
                                ),
                                failure_class=replan_coverage_error.code,
                                roster_change=semantic_theme_repair.get(
                                    "replan", {}
                                ).get("roster_change"),
                            )
                        )
                        replan_coverage_error.context["semantic_theme_repair"] = (
                            deepcopy(semantic_theme_repair)
                        )
                        raise
                    semantic_theme_repair["replan"]["status"] = "succeeded"
                    replan_succeeded = True

                if not replan_succeeded:
                    semantic_theme_repair["status"] = "blocked_incomplete_roster"
                    semantic_theme_repair["terminal_classification"] = (
                        "semantic_theme_repair_exhausted"
                    )
                    coverage_error.context["coverage_diagnostics"] = (
                        semantic_coverage_diagnostics(
                            insights_final,
                            assessment=semantic_theme_coverage_result,
                            stage="semantic_repair",
                            terminal_classification=("semantic_theme_repair_exhausted"),
                            failure_class=coverage_error.code,
                            roster_change=semantic_theme_repair.get("roster_change"),
                        )
                    )
                    coverage_error.context["semantic_theme_repair"] = deepcopy(
                        semantic_theme_repair
                    )
                    raise coverage_error
            if recovery_kind == "replan":
                semantic_theme_repair["replan"]["status"] = "succeeded"
            semantic_theme_repair["status"] = "succeeded"
    if visual_authority_admitter is not None:
        final_selection_coverage.clear()
        try:
            validate_final_insight_editorial_coverage(
                final_insights=insights_final,
                candidate_insights=insights_candidates,
                editorial_plan=editorial_plan,
                coverage_diagnostics=final_selection_coverage,
            )
        except AppError as error:
            error.context["coverage_diagnostics"] = semantic_coverage_diagnostics(
                insights_final,
                assessment=semantic_theme_coverage,
                stage="final_selection",
                terminal_classification="final_editorial_coverage_invalid",
                failure_class=error.code,
                roster_change=semantic_theme_repair.get("roster_change"),
            )
            raise
        if semantic_theme_coverage:
            final_selection_coverage["semantic_assessment"] = semantic_theme_coverage
        if coverage_challenge_audit:
            final_selection_coverage["coverage_challenge"] = deepcopy(
                coverage_challenge_audit
            )
        if semantic_theme_repair:
            final_selection_coverage["semantic_repair"] = deepcopy(
                semantic_theme_repair
            )
        editorial_plan_coverage["final_selected_theme_coverage"] = deepcopy(
            final_selection_coverage
        )
        visual_authority_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )
        candidate_generation_audit["editorial_plan_coverage"] = deepcopy(
            editorial_plan_coverage
        )

    selected_lead_insight = next(
        (insight for insight in insights_final if _s(insight.get("text")).strip()),
        {},
    )
    selected_lead_insight_json = _dump_json(
        {
            key: selected_lead_insight[key]
            for key in (
                "id",
                "text",
                "evidence_id",
                "evidence_ids",
            )
            if key in selected_lead_insight
        }
    )
    selected_final_insights_json = _dump_json(
        [
            {
                key: insight[key]
                for key in (
                    "id",
                    "text",
                    "evidence_id",
                    "evidence_ids",
                    "metric",
                )
                if key in insight
            }
            for insight in insights_final
        ]
    )
    selected_summary_evidence_json = (
        _selected_verified_summary_evidence_json(
            final_insights=insights_final,
            verified_facts=visual_authority_verified_facts,
        )
        if visual_authority_admitter is not None
        else summary_evidence_json
    )
    summary_task = ArtifactRenderTask(
        schema_version="1.0",
        step_name="summary",
        namespace="report_vs/artifacts/summary",
        variables={
            **base_vars,
            **editorial_plan_dependency_vars,
            "evidence_json": selected_summary_evidence_json,
            "editorial_plan_json": editorial_plan_json,
            "selected_lead_insight_json": selected_lead_insight_json,
            "selected_final_insights_json": (
                selected_final_insights_json
                if visual_authority_admitter is not None
                else "[]"
            ),
            "verified_mode": visual_authority_admitter is not None,
        },
        ctx=child_context(ctx, task_id=f"{ctx.task_id}:summary"),
    )
    if dependency_dag_enabled:
        submit_dag_task(summary_task, "summary")
    else:
        summary_result = resolve_or_render_family(
            namespace="report_vs/artifacts/summary",
            variables=summary_task.variables,
            ctx=summary_task.ctx,
            payload_validator=lambda payload: validate_summary_payload(
                payload, summary_task.ctx
            ),
        )
        summary = normalize_artifact_summary(summary_result.get("summary"))
    cover_insights_final_json = _dump_json(insights_final)
    cover_semantics_ctx = child_context(ctx, task_id=f"{ctx.task_id}:cover_semantics")

    def make_cover_semantics_task(summary_value: Dict[str, Any]) -> ArtifactRenderTask:
        return ArtifactRenderTask(
            schema_version="1.0",
            step_name="cover_semantics",
            namespace="report_vs/artifacts/cover_semantics",
            variables={
                **base_vars,
                "summary_json": _dump_json(summary_value),
                "insights_final_json": cover_insights_final_json,
                "categories_json": _dump_json(categories or []),
                "region": _s(
                    active_doc_map.get("region") or active_doc_map.get("geography")
                ).strip(),
                "covered_period": _s(
                    active_doc_map.get("covered_period")
                    or active_doc_map.get("time_period")
                    or active_doc_map.get("period")
                ).strip(),
            },
            ctx=cover_semantics_ctx,
        )

    cover_semantics_result: Dict[str, Any]
    distribution_results: Dict[str, Dict[str, Any]] = {}
    if dependency_dag_enabled:
        # Soft-copy families consume a fully canonical, bound snapshot.  Work
        # on local copies so the final package's normalization remains one
        # deterministic pass over all artifact families.
        distribution_candidates = deepcopy(insights_candidates)
        distribution_insights = deepcopy(insights_final)
        normalize_artifact_evidence_ids(
            summary={},
            insights_candidates=distribution_candidates,
            insights_final=distribution_insights,
            quotes_final=[],
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
            editorial_plan=editorial_plan,
        )
        bind_artifact_evidence_spans(
            summary={},
            insights_candidates=distribution_candidates,
            insights_final=distribution_insights,
            quotes_final=[],
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
        )
        if visual_authority_admitter is None:
            preserve_public_source_displays(
                summary={},
                insights_final=distribution_insights,
                expert_comment="",
                linkedin_post="",
            )
        metric_spine = derive_metric_spine_from_insights(
            distribution_insights,
            editorial_plan=editorial_plan,
            verified_mode=visual_authority_admitter is not None,
            verified_facts=visual_authority_verified_facts,
        )
        metric_spine_json = _dump_json(metric_spine)
        context_anchor_evidence_ids.clear()
        context_anchor_evidence_ids.update(
            soft_copy_context_evidence_anchors(
                insights_final=distribution_insights,
                metric_spine=metric_spine,
            )
        )
        expert_synthesis_context = build_expert_synthesis_context(
            editorial_plan=editorial_plan,
            insights_final=distribution_insights,
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
        )
        distribution_tasks = [
            ArtifactRenderTask(
                schema_version="1.0",
                step_name="expert_comment",
                namespace="report_vs/artifacts/expert_comment",
                variables={
                    **editorial_plan_dependency_vars,
                    "editorial_plan_json": editorial_plan_json,
                    "expert_synthesis_context_json": _dump_json(
                        expert_synthesis_context
                    ),
                    "metric_spine_json": metric_spine_json,
                    "expert_domain": expert_domain,
                },
                ctx=child_context(ctx, task_id=f"{ctx.task_id}:expert_comment"),
            ),
            ArtifactRenderTask(
                schema_version="1.0",
                step_name="linkedin_post",
                namespace="report_vs/artifacts/linkedin_post",
                variables={
                    **editorial_plan_dependency_vars,
                    "editorial_plan_json": editorial_plan_json,
                    "doc_map_json": base_vars["doc_map_json"],
                    "insights_final_json": _dump_json(distribution_insights),
                    "metric_spine_json": metric_spine_json,
                },
                ctx=child_context(ctx, task_id=f"{ctx.task_id}:linkedin_post"),
            ),
        ]
        for task in distribution_tasks:
            submit_dag_task(task, "distribution")

        if "summary" in completed_artifact_tasks:
            summary = normalize_artifact_summary(
                completed_artifact_tasks["summary"].get("summary")
            )
        else:
            while "summary" not in completed_artifact_tasks:
                _collect_completed_artifact_tasks(
                    pending_artifact_tasks,
                    completed_artifact_tasks,
                    step_executor=step_executor,
                )
            summary = normalize_artifact_summary(
                completed_artifact_tasks["summary"].get("summary")
            )
        submit_dag_task(make_cover_semantics_task(summary), "cover_semantics")

        while pending_artifact_tasks:
            _collect_completed_artifact_tasks(
                pending_artifact_tasks,
                completed_artifact_tasks,
                step_executor=step_executor,
            )
        stage_one_results = {
            name: completed_artifact_tasks[name]
            for name in ("summary", "insights_candidates", "quotes")
            if name in completed_artifact_tasks
        }
        if quote_model_required:
            quotes_final = normalize_artifact_quotes(
                stage_one_results.get("quotes", {}).get("quotes_final")
            )
        if quote_model_required and not quotes_final and allow_quote_fallback:
            quotes_final = fallback_artifact_quotes_from_candidates(
                active_evidence.get("quote_candidates")
            )
            if quotes_final:
                logger.info(
                    log_event(
                        ctx,
                        role="generator",
                        event="artifact_quotes_completed_from_retained_candidates",
                        module=logger.name,
                        fields={"quote_count": len(quotes_final)},
                    )
                )
        distribution_results = {
            name: completed_artifact_tasks[name]
            for name in ("expert_comment", "linkedin_post")
        }
        cover_semantics_result = completed_artifact_tasks["cover_semantics"]
        cover_semantics = _validate_cover_semantics(
            cover_semantics_result.get("cover_semantics"),
            ctx=ctx,
        )
    else:
        cover_semantics_result = render_task(make_cover_semantics_task(summary))
        cover_semantics = _validate_cover_semantics(
            cover_semantics_result.get("cover_semantics"),
            ctx=ctx,
        )
    evidence_id_stats = normalize_artifact_evidence_ids(
        summary=summary,
        insights_candidates=insights_candidates,
        insights_final=insights_final,
        quotes_final=quotes_final,
        doc_map=active_doc_map,
        evidence_packs=active_evidence,
        editorial_plan=editorial_plan,
    )
    if evidence_id_stats.get("normalized_count", 0) > 0:
        logger.info(
            log_event(
                ctx,
                role="generator",
                event="artifact_evidence_ids_normalized",
                module=logger.name,
                fields=evidence_id_stats,
            )
        )
    evidence_span_stats = bind_artifact_evidence_spans(
        summary=summary,
        insights_candidates=insights_candidates,
        insights_final=insights_final,
        quotes_final=quotes_final,
        doc_map=active_doc_map,
        evidence_packs=active_evidence,
    )
    if (
        evidence_span_stats.get("bound_count", 0) > 0
        or evidence_span_stats.get("unbound_count", 0) > 0
    ):
        logger.info(
            log_event(
                ctx,
                role="generator",
                event="artifact_evidence_spans_bound",
                module=logger.name,
                fields=evidence_span_stats,
            )
        )
    # Canonical evidence is now bound, so source-display preservation can
    # replace any generated insight number that exceeds its linked record
    # before it feeds downstream public-copy families.
    if visual_authority_admitter is None:
        preserve_public_source_displays(
            summary=summary,
            insights_final=insights_final,
            expert_comment="",
            linkedin_post="",
        )
    if not dependency_dag_enabled:
        metric_spine = derive_metric_spine_from_insights(
            insights_final,
            editorial_plan=editorial_plan,
            verified_mode=visual_authority_admitter is not None,
            verified_facts=visual_authority_verified_facts,
        )
        metric_spine_json = _dump_json(metric_spine)
        context_anchor_evidence_ids.clear()
        context_anchor_evidence_ids.update(
            soft_copy_context_evidence_anchors(
                insights_final=insights_final,
                metric_spine=metric_spine,
            )
        )
        expert_synthesis_context = build_expert_synthesis_context(
            editorial_plan=editorial_plan,
            insights_final=insights_final,
            doc_map=active_doc_map,
            evidence_packs=active_evidence,
        )

        distribution_results = step_executor(
            [
                ArtifactRenderTask(
                    schema_version="1.0",
                    step_name="expert_comment",
                    namespace="report_vs/artifacts/expert_comment",
                    variables={
                        **editorial_plan_dependency_vars,
                        "editorial_plan_json": editorial_plan_json,
                        "expert_synthesis_context_json": _dump_json(
                            expert_synthesis_context
                        ),
                        "metric_spine_json": metric_spine_json,
                        "expert_domain": expert_domain,
                    },
                    ctx=child_context(ctx, task_id=f"{ctx.task_id}:expert_comment"),
                ),
                ArtifactRenderTask(
                    schema_version="1.0",
                    step_name="linkedin_post",
                    namespace="report_vs/artifacts/linkedin_post",
                    variables={
                        **editorial_plan_dependency_vars,
                        "editorial_plan_json": editorial_plan_json,
                        "doc_map_json": base_vars["doc_map_json"],
                        "insights_final_json": _dump_json(insights_final),
                        "metric_spine_json": metric_spine_json,
                    },
                    ctx=child_context(ctx, task_id=f"{ctx.task_id}:linkedin_post"),
                ),
            ],
            render_task,
            ctx,
            "distribution",
        )
    expert_result = distribution_results.get("expert_comment", {})
    linkedin_result = distribution_results.get("linkedin_post", {})
    expert_comment = _s(expert_result.get("expert_comment"))
    linkedin_post = strip_linkedin_inline_reference_ids(
        _s(linkedin_result.get("linkedin_post"))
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
        summary=summary,
        insights_candidates=insights_candidates,
        insights_final=insights_final,
        quotes_final=quotes_final,
        expert_comment=expert_comment,
        linkedin_post=linkedin_post,
    )
    if deterministic_quote_plan:
        record_family_output(
            "report_vs/artifacts/quotes", {"quotes_final": quotes_final}
        )

    family_order = tuple(_ARTIFACT_FAMILY_ROOTS)
    if provisional_mode:
        family_order += ("report_vs/artifacts/insights_candidates/visual_discovery",)
    family_reuse = {
        family: family_reuse[family]
        for family in family_order
        if family in family_reuse
    }
    producing_prompt_identities = {
        family: producing_prompt_identities[family]
        for family in family_order
        if family in producing_prompt_identities
    }
    family_outputs = {
        family: family_outputs[family]
        for family in family_order
        if family in family_outputs
    }
    family_usage = family_reuse_telemetry["family_usage"]
    assert isinstance(family_usage, dict)
    family_reuse_telemetry["family_usage"] = {
        family: family_usage[family]
        for family in family_order
        if family in family_usage
    }
    family_reuse_telemetry["requested_families"] = sorted(
        family_reuse_telemetry["requested_families"]
    )
    family_reuse_telemetry["reused_families"] = sorted(
        family_reuse_telemetry["reused_families"]
    )
    family_reuse_telemetry["regenerated_families"] = sorted(
        family_reuse_telemetry["regenerated_families"]
    )
    reasons = family_reuse_telemetry["regeneration_reasons"]
    assert isinstance(reasons, dict)
    family_reuse_telemetry["regeneration_reasons"] = dict(sorted(reasons.items()))
    usage_values = list(family_reuse_telemetry["family_usage"].values())
    family_reuse_telemetry["model_calls_avoided"] = len(
        family_reuse_telemetry["reused_families"]
    )
    family_reuse_telemetry["actual_model_calls"] = sum(
        int(value["actual_model_calls"]) for value in usage_values
    )
    family_reuse_telemetry["input_tokens"] = sum(
        int(value["input_tokens"]) for value in usage_values
    )
    family_reuse_telemetry["output_tokens"] = sum(
        int(value["output_tokens"]) for value in usage_values
    )
    family_reuse_telemetry["estimated_cost_usd"] = round(
        sum(float(value["estimated_cost_usd"]) for value in usage_values), 8
    )
    family_reuse_telemetry["execution_time_ms"] = sum(
        int(value["execution_time_ms"]) for value in usage_values
    )
    soft_copy_claim_bindings = {
        family: soft_copy_claim_bindings[family]
        for family in _SOFT_COPY_NAMESPACES.values()
        if family in soft_copy_claim_bindings
    }
    soft_copy_prompt_identities = {
        family: soft_copy_prompt_identities[family]
        for family in _SOFT_COPY_NAMESPACES.values()
        if family in soft_copy_prompt_identities
    }
    soft_copy_generation_attempts = {
        family: soft_copy_generation_attempts[family]
        for family in _SOFT_COPY_NAMESPACES.values()
        if family in soft_copy_generation_attempts
    }

    family_transformations = {
        "report_vs/artifacts/editorial_plan": editorial_plan_transform_identity
    }
    if deterministic_quote_plan:
        family_transformations["report_vs/artifacts/quotes"] = quote_producer_identity
    artifacts_payload = assemble_artifacts_payload(
        report_id=report_id,
        report_name=report_name,
        doc_map=active_doc_map,
        evidence_packs=active_evidence,
        toc_bundle=toc_bundle,
        editorial_plan=editorial_plan,
        summary=summary,
        cover_semantics=cover_semantics,
        insights_candidates=insights_candidates,
        insights_final=insights_final,
        quotes_final=quotes_final,
        expert_comment=expert_comment,
        linkedin_post=linkedin_post,
        source_status=availability,
        family_status=family_status,
        category_ids=category_ids,
        ctx=ctx,
        cache_meta={
            **(cache_meta or {}),
            "key": cache_key,
            "candidate_generation": deepcopy(candidate_generation_audit),
            "family_reuse": family_reuse,
            "producing_prompt_identities": producing_prompt_identities,
            "family_outputs": family_outputs,
            "family_transformations": family_transformations,
            "family_reuse_telemetry": family_reuse_telemetry,
            **(
                {
                    "visual_authority_canary": {
                        "enabled": True,
                        "admission_policy_version": VISUAL_ADMISSION_POLICY_VERSION,
                        "digest": visual_authority_digest,
                        "verified_fact_digest": visual_authority_digest,
                        "verified_facts": deepcopy(visual_authority_verified_facts),
                        "verified_evidence_packs": deepcopy(
                            visual_authority_evidence_packs
                        ),
                        "admitted_candidates": deepcopy(
                            visual_authority_admitted_candidates
                        ),
                        "audit": deepcopy(visual_authority_audit),
                    }
                }
                if visual_authority_admitter is not None
                else {}
            ),
        },
        soft_copy_claim_bindings=soft_copy_claim_bindings,
        soft_copy_prompt_identities=soft_copy_prompt_identities,
        soft_copy_generation_attempts=soft_copy_generation_attempts,
        verified_facts=visual_authority_verified_facts,
        visual_authority_canary=visual_authority_admitter is not None,
    )
    store_artifacts_payload(
        analysis_store=analysis_store,
        output_dir=settings.output_dir,
        report_id=report_id,
        report_name=report_name,
        payload=artifacts_payload,
        ctx=ctx,
    )

    logger.info(
        log_event(
            ctx,
            role="generator",
            event="artifact_generate_complete",
            module=logger.name,
            fields={
                "report_id": report_id,
                "generation_duration_ms": round(
                    (perf_counter() - artifact_generation_started_at) * 1000,
                    3,
                ),
                "topics": len(toc_topics),
                "toc_entries": len(toc_bundle["toc_entries"]),
                "insight_candidates": len(insights_candidates),
                "insights_final": len(insights_final),
                "prompt_family_reuse": {
                    "requested": len(family_reuse_telemetry["requested_families"]),
                    "reused": len(family_reuse_telemetry["reused_families"]),
                    "regenerated": len(family_reuse_telemetry["regenerated_families"]),
                    "model_calls_avoided": family_reuse_telemetry[
                        "model_calls_avoided"
                    ],
                    "actual_model_calls": family_reuse_telemetry["actual_model_calls"],
                    "input_tokens": family_reuse_telemetry["input_tokens"],
                    "output_tokens": family_reuse_telemetry["output_tokens"],
                    "estimated_cost_usd": family_reuse_telemetry["estimated_cost_usd"],
                    "execution_time_ms": family_reuse_telemetry["execution_time_ms"],
                },
            },
        )
    )
    return artifacts_payload
