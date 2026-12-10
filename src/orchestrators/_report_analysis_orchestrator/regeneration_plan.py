"""Validation issue to artifact-regeneration target mapping.

This module owns deterministic regeneration-plan construction and grounding
lookup used by the report-analysis validation repair loop.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import replace
from typing import Any, Dict, List, Sequence

from src.contracts.regeneration import (
    FailureFingerprint,
    RegenerationIssue,
    RegenerationPlan,
    RegenerationTarget,
    RepairDelta,
    repair_strategy_fingerprint,
)
from src.contracts.soft_copy_claim_provenance import (
    resolve_soft_copy_public_text_partition,
    soft_copy_claim_provenance_from_payload,
    soft_copy_material_sentences,
)
from src.contracts.validation import SOURCE_AUTHORITY_VIOLATIONS, ValidationIssue
from src.utils.editorial_identity import (
    failed_insight_id,
    insight_entity_id,
    insight_entity_id_from_public_item_id,
)
from src.utils.errors import AppError
from src.utils.verified_facts import (
    fact_for_evidence_id,
    validated_verified_facts,
    verified_facts_mode,
)

__all__ = [
    "BROAD_TARGETS",
    "RULE_ID_RE",
    "TARGET_ORDER",
    "_build_regeneration_plan",
    "_build_target",
    "_issue_grounding",
    "_normalize_regeneration_issue",
    "_stable_target_strategy_fingerprint",
    "_target_prompt_namespaces",
    "_target_section",
    "_target_steps",
]


def _target_section(affected_section: str) -> str:
    section = str(affected_section or "").strip().lower()
    if not section:
        return ""
    if section in {"metadata.title", "metadata.publisher"} or (
        section.startswith("metadata.")
    ):
        # Report identity fields are repaired from canonical source identity,
        # never by regenerating an unrelated claim-bearing family.
        return "report_identity"
    if (
        section.startswith("topics")
        or section.startswith("toc_entries")
        or section.startswith("toc_topics")
        or section.startswith("toc_topics_expanded")
    ):
        return "topics"
    if section in {"tldr", "executive_summary", "claim_evidence_map"}:
        return "summary"
    if section.startswith("summary"):
        return "summary"
    if section.startswith("insights"):
        return "insights_bundle"
    if section.startswith("key_figures"):
        # Key Figures are a canonical projection. Repair the linked source
        # insight, then let finalization rebuild the projection.
        return "insights_bundle"
    if section.startswith("key_data_insights"):
        return "insights_bundle"
    if section.startswith("claims_list"):
        return "insights_bundle"
    if section.startswith("quotes"):
        return "quotes"
    if section.startswith("expert_comment"):
        return "expert_comment"
    if section.startswith("linkedin_post"):
        return "linkedin_post"
    return ""


def _lookup_insight_grounding(
    insight_id: str,
    artifacts: Dict[str, Any],
) -> tuple[List[str], List[int]]:
    insight_id = str(insight_id or "").split(".", 1)[0].strip()
    # An unqualified insights issue has no safe retained item identity.  Do
    # not turn it into a report-wide evidence package by walking every item.
    if not insight_id:
        return [], []
    matching_bindings: List[List[str]] = []
    for key in ("insights_final", "insights_candidates"):
        for entry in artifacts.get(key) or []:
            if not isinstance(entry, dict):
                continue
            entry_id = insight_entity_id(entry)
            if entry_id != insight_id:
                continue
            matching_bindings.append(_evidence_ids_for_item(entry))
    if not matching_bindings:
        return [], []
    binding_keys = {
        tuple(sorted(value.casefold() for value in binding if value))
        for binding in matching_bindings
    }
    if len(binding_keys) > 1:
        # A final/candidate duplicate with a different evidence binding is an
        # ambiguous repair authority.  Do not pool both bindings and let the
        # model choose between unrelated facts.
        return [], []
    evidence_ids = matching_bindings[0]
    return evidence_ids, _pages_for_evidence_ids(evidence_ids, artifacts)


def _lookup_topic_grounding(
    topic_index: str,
    artifacts: Dict[str, Any],
) -> tuple[List[str], List[int]]:
    evidence_ids: List[str] = []
    pages: List[int] = []
    toc_entries = artifacts.get("toc_entries") or []
    if isinstance(toc_entries, list) and toc_entries:
        for entry in toc_entries:
            if not isinstance(entry, dict):
                continue
            section_id = str(entry.get("section_id") or "").strip()
            if topic_index and not topic_index.isdigit() and section_id != topic_index:
                continue
            if section_id and section_id not in evidence_ids:
                evidence_ids.append(section_id)
            for page in entry.get("pages") or []:
                if isinstance(page, int) and page not in pages:
                    pages.append(page)
            if topic_index and not topic_index.isdigit():
                return evidence_ids, pages
    topic_briefs = artifacts.get("toc_topics_expanded") or []
    resolved_index = int(topic_index) - 1 if topic_index.isdigit() else -1
    for idx, entry in enumerate(topic_briefs):
        if not isinstance(entry, dict):
            continue
        if resolved_index >= 0 and idx != resolved_index:
            continue
        section_id = str(entry.get("section_id") or "").strip()
        if section_id and section_id not in evidence_ids:
            evidence_ids.append(section_id)
        for page in entry.get("pages") or []:
            if isinstance(page, int) and page not in pages:
                pages.append(page)
        if resolved_index >= 0:
            break
    return evidence_ids, pages


def _pages_for_evidence_ids(
    evidence_ids: List[str], artifacts: Dict[str, Any]
) -> List[int]:
    """Return pages attached to the exact retained evidence identities."""

    requested = {
        str(value).strip().casefold() for value in evidence_ids if str(value).strip()
    }
    if not requested:
        return []
    pages: List[int] = []

    # A verified fact is the authoritative page binding.  Do not let a stale
    # projection with the same ID add unrelated pages to a canonical fact.
    canonical_ids: set[str] = set()
    try:
        facts = validated_verified_facts(artifacts)
    except AppError:
        facts = {}
    for raw_evidence_id in evidence_ids:
        evidence_id = str(raw_evidence_id or "").strip()
        fact = fact_for_evidence_id(facts, evidence_id)
        if fact is None:
            continue
        canonical_ids.add(evidence_id.casefold())
        for page in fact.get("supporting_physical_pages") or []:
            if isinstance(page, int) and page > 0 and page not in pages:
                pages.append(page)

    metadata_requested = requested - canonical_ids

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            direct_declared = [value.get("evidence_id")]
            direct_declared.extend(value.get("evidence_ids") or [])
            direct_ids = {
                str(item or "").strip().casefold()
                for item in direct_declared
                if str(item or "").strip()
            }
            span_declared = [
                span.get("evidence_id")
                for span in value.get("evidence_spans") or []
                if isinstance(span, dict)
            ]
            matches = {
                str(item or "").strip().casefold()
                for item in [*direct_declared, *span_declared]
                if str(item or "").strip()
            }
            requested_matches = metadata_requested.intersection(matches)
            if requested_matches:
                single_direct_id = (
                    next(iter(direct_ids), "") if len(direct_ids) == 1 else ""
                )
                raw_pages = value.get("pages")
                composite_direct_ids_match = direct_ids == metadata_requested
                if (
                    single_direct_id in metadata_requested or composite_direct_ids_match
                ) and isinstance(raw_pages, list):
                    for page in raw_pages:
                        if isinstance(page, int) and page > 0 and page not in pages:
                            pages.append(page)
                page = value.get("page")
                if (
                    (
                        single_direct_id in metadata_requested
                        or composite_direct_ids_match
                    )
                    and isinstance(page, int)
                    and page > 0
                    and page not in pages
                ):
                    pages.append(page)
                for span in value.get("evidence_spans") or []:
                    if not isinstance(span, dict):
                        continue
                    span_id = str(span.get("evidence_id") or "").strip().casefold()
                    span_page = span.get("page")
                    if (
                        span_id in metadata_requested
                        and isinstance(span_page, int)
                        and span_page > 0
                        and span_page not in pages
                    ) or (
                        not span_id
                        and single_direct_id in metadata_requested
                        and isinstance(span_page, int)
                        and span_page > 0
                        and span_page not in pages
                    ):
                        pages.append(span_page)
                for span in value.get("source_spans") or []:
                    if not isinstance(span, dict):
                        continue
                    span_id = str(span.get("evidence_id") or "").strip().casefold()
                    span_page = span.get("page")
                    if (
                        (
                            span_id in metadata_requested
                            or (not span_id and single_direct_id in metadata_requested)
                        )
                        and isinstance(span_page, int)
                        and span_page > 0
                        and span_page not in pages
                    ):
                        pages.append(span_page)
            for child in value.values():
                if isinstance(child, (dict, list)):
                    walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(artifacts)
    return pages


def _evidence_ids_for_item(item: Dict[str, Any]) -> List[str]:
    """Return an item's primary, composite, and explicitly spanned IDs."""

    values: List[Any] = [item.get("evidence_id")]
    values.extend(item.get("evidence_ids") or [])
    values.extend(
        span.get("evidence_id")
        for span in item.get("evidence_spans") or []
        if isinstance(span, dict)
    )
    return list(
        dict.fromkeys(str(value).strip() for value in values if str(value).strip())
    )


def _issue_grounding(
    affected_section: str,
    artifacts: Dict[str, Any],
    entity_id: str = "",
) -> tuple[List[str], List[int]]:
    section = str(affected_section or "").strip()
    if not section:
        return [], []
    resolved_entity_id = str(entity_id or "").strip()
    if section.startswith("key_figures") or resolved_entity_id.startswith(
        "key_figure:"
    ):
        source = _key_figure_source_insight(section, resolved_entity_id, artifacts)
        if source is None:
            return [], []
        insight = source[2]
        evidence_ids = _evidence_ids_for_item(insight)
        return evidence_ids, _pages_for_evidence_ids(evidence_ids, artifacts)
    if resolved_entity_id:
        try:
            claims = soft_copy_claim_provenance_from_payload(
                artifacts.get("soft_copy_claim_provenance")
            )
        except AppError:
            claims = []
        matching = [claim for claim in claims if claim.claim_id == resolved_entity_id]
        if len(matching) == 1:
            claim = matching[0]
            claim_evidence_ids = list(claim.evidence_ids)
            claim_pages = list(
                dict.fromkeys(
                    int(span["page"])
                    for span in claim.source_spans
                    if isinstance(span, dict) and isinstance(span.get("page"), int)
                )
            )
            return claim_evidence_ids, claim_pages
    public_insight_id = insight_entity_id_from_public_item_id(resolved_entity_id)
    if public_insight_id:
        return _lookup_insight_grounding(public_insight_id, artifacts)
    lower_section = section.lower()
    if (
        lower_section.startswith("topics")
        or lower_section.startswith("toc_entries")
        or lower_section.startswith("toc_topics")
        or lower_section.startswith("toc_topics_expanded")
    ):
        topic_index = section.split(":", 1)[1].strip() if ":" in section else ""
        return _lookup_topic_grounding(topic_index, artifacts)
    summary_claim_entry = _summary_claim_entry(section, artifacts)
    if summary_claim_entry is not None:
        _, summary_claim = summary_claim_entry
        raw_evidence_ids = summary_claim.get("evidence_ids")
        summary_claim_evidence_ids = (
            [str(value).strip() for value in raw_evidence_ids if str(value).strip()]
            if isinstance(raw_evidence_ids, list)
            else []
        )
        evidence_id = str(summary_claim.get("evidence_id") or "").strip()
        if evidence_id and evidence_id not in summary_claim_evidence_ids:
            summary_claim_evidence_ids.append(evidence_id)
        return summary_claim_evidence_ids, _pages_for_evidence_ids(
            summary_claim_evidence_ids, artifacts
        )
    if lower_section in {
        "tldr",
        "executive_summary",
        "claim_evidence_map",
    } or lower_section.startswith("summary"):
        # A broad summary path does not identify one retained claim.  Returning
        # report-wide evidence here would let a repair bind to an unrelated
        # claim, so the safe result is an abstention package.
        return [], []
    if lower_section.startswith("insights"):
        insight_id = section.split(":", 1)[1].strip() if ":" in section else ""
        return _lookup_insight_grounding(insight_id, artifacts)
    if lower_section.startswith("quotes"):
        quote_id = section.split(":", 1)[1].strip() if ":" in section else ""
        return _lookup_quote_grounding(quote_id, artifacts)
    return [], []


def _summary_claim_entry(
    section: str, artifacts: Dict[str, Any]
) -> tuple[int, Dict[str, Any]] | None:
    """Resolve a validator summary-claim path to its exact retained item."""

    legacy_match = re.match(
        r"^summary\.claim_evidence_map:([^.:]+)(?:\.|$)", section, re.IGNORECASE
    )
    indexed_match = re.match(
        r"^summary\.claim_evidence_map\[([^\]]+)\](?:\.|$)",
        section,
        re.IGNORECASE,
    )
    summary_value = artifacts.get("summary")
    summary = summary_value if isinstance(summary_value, dict) else {}
    claims = summary.get("claim_evidence_map")
    if not isinstance(claims, list):
        return None

    if indexed_match:
        identity = indexed_match.group(1).strip()
        if identity.startswith("item="):
            identity = identity[len("item=") :]
        elif identity.isdigit():
            index = int(identity)
            if index < len(claims) and isinstance(claims[index], dict):
                return index, claims[index]
            return None
        matching_claims = [
            (index, claim)
            for index, claim in enumerate(claims)
            if isinstance(claim, dict)
            and identity
            in {
                str(claim.get("id") or "").strip(),
                str(claim.get("claim_id") or "").strip(),
            }
        ]
        return matching_claims[0] if len(matching_claims) == 1 else None

    if legacy_match:
        identity = legacy_match.group(1).strip()
        matching_claims = [
            (index, claim)
            for index, claim in enumerate(claims)
            if isinstance(claim, dict)
            and (
                identity
                in {
                    str(claim.get("id") or "").strip(),
                    str(claim.get("claim_id") or "").strip(),
                }
                or (
                    not str(claim.get("id") or claim.get("claim_id") or "").strip()
                    and identity.isdigit()
                    and int(identity) == index + 1
                )
            )
        ]
        return matching_claims[0] if len(matching_claims) == 1 else None
    return None


RULE_ID_RE = re.compile(r"^\[([^\]]+)\]")


def _extract_rule_id(message: str) -> str:
    match = RULE_ID_RE.match(str(message or "").strip())
    if match:
        return str(match.group(1)).strip().lower()
    return "unknown"


TARGET_ORDER = [
    "topics",
    "summary",
    "insights_bundle",
    "key_figures",
    "quotes",
    "expert_comment",
    "linkedin_post",
    "report_identity",
]


BROAD_TARGETS = [
    "summary",
    "insights_bundle",
    "quotes",
    "expert_comment",
    "linkedin_post",
]

SUPPORTED_TARGETS = set(TARGET_ORDER)

REGENERATION_SEVERITY_ORDER = {"error": 0, "warning": 1}

RULE_TARGETS = {
    "claim_support": ["summary"],
    "metrics": ["insights_bundle"],
    "quotes": ["quotes"],
    "semantic": ["insights_bundle", "quotes"],
}

_VERIFIED_GROUNDING_CONTRACT_CODES = frozenset(
    {
        "grounding_claim_check_coverage_invalid",
        "grounding_claim_identity_ambiguous",
        "grounding_claim_verdict_incomplete",
        "grounding_public_claim_provenance_invalid",
        "grounding_public_item_classification_invalid",
        "grounding_public_item_evidence_invalid",
        "grounding_verified_semantic_input_invalid",
        "validation_grounding_invalid_json",
    }
)

NUMBER_RULE_TARGETS = ["summary", "expert_comment", "linkedin_post"]


def _normalize_regeneration_issue(
    issue: ValidationIssue,
    artifacts: Dict[str, Any],
) -> RegenerationIssue:
    derived_evidence_ids, pages = _issue_grounding(
        issue.affected_section, artifacts, issue.entity_id
    )
    supplied_evidence_ids = [
        str(value).strip() for value in issue.evidence_ids if str(value).strip()
    ]
    # Validator evidence is already the canonical binding for the failed
    # claim.  Derived artifact lookup is only a recovery path when the
    # validator could not attach an ID; it must never replace a multi-fact
    # binding with an earlier singular projection.
    evidence_ids = supplied_evidence_ids or derived_evidence_ids
    if supplied_evidence_ids:
        pages = _pages_for_evidence_ids(supplied_evidence_ids, artifacts)
    excluded_evidence_ids = (
        list(evidence_ids) if _quarantines_failed_evidence(issue) else []
    )
    is_insight_text = (
        _insight_issue_field(issue.entity_id, issue.affected_section) == "text"
    )
    is_figure_copy = str(issue.entity_id or "").startswith("key_figure:")
    claim_verdict = getattr(issue, "entailment_outcome", "") in {
        "contradicted",
        "not_established",
    }
    # Missing material support may describe the public claim, not a broken
    # source binding. The canonical identity checks below decide whether the
    # retained evidence itself remains available to a wording repair.
    source_failure = issue.violation_type in (
        SOURCE_AUTHORITY_VIOLATIONS - {"missing_material_evidence"}
    )
    if (
        excluded_evidence_ids
        and issue.rule_id == "grounding"
        and (
            (claim_verdict and not source_failure)
            or (
                issue.violation_type in {"not_established", "unsupported_factual_claim"}
                and (is_insight_text or is_figure_copy)
            )
        )
        and verified_facts_mode(artifacts)
        and supplied_evidence_ids
        and set(supplied_evidence_ids) == set(derived_evidence_ids)
    ):
        try:
            facts = validated_verified_facts(artifacts)
        except AppError:
            facts = {}
        if facts and all(
            fact_for_evidence_id(facts, value) is not None for value in evidence_ids
        ):
            excluded_evidence_ids = []
    fingerprint_section = issue.affected_section
    fingerprint_entity_id = issue.entity_id
    if str(issue.entity_id or "").startswith("soft_copy:"):
        family = (
            "summary"
            if str(issue.affected_section or "").strip().startswith("summary")
            else str(issue.affected_section or "").strip().split(".", 1)[0]
        )
        stable_claim_path = _soft_copy_claim_path(
            family=family,
            entity_id=issue.entity_id,
            artifacts=artifacts,
        )
        if stable_claim_path:
            # Claim IDs include the current sentence hash. Repairs change that
            # hash, while the sentence slot and validator rule stay the same.
            # Fingerprint the stable slot so bounded retries can move on to
            # the planner's existing safe-removal strategy after a rejection.
            fingerprint_section = stable_claim_path
            fingerprint_entity_id = ""
    if re.match(
        r"^summary\.claim_evidence_map(?::|\[)",
        str(issue.affected_section or ""),
        re.IGNORECASE,
    ):
        # Map paths carry a stable item identity; the validator's entity ID
        # may be the changing evidence binding and must not split the retry.
        fingerprint_entity_id = ""
    fingerprint = FailureFingerprint(
        rule_id=issue.rule_id or _extract_rule_id(issue.message),
        affected_section=fingerprint_section,
        entity_id=fingerprint_entity_id,
        evidence_ids=sorted(evidence_ids),
    )
    return RegenerationIssue(
        rule_id=issue.rule_id or _extract_rule_id(issue.message),
        affected_section=issue.affected_section,
        message=issue.message,
        severity=issue.severity,
        repair_target=issue.repair_target,
        entity_id=issue.entity_id,
        evidence_ids=evidence_ids,
        excluded_evidence_ids=excluded_evidence_ids,
        pages=pages,
        failure_fingerprint=fingerprint.key,
        violation_type=str(issue.violation_type or ""),
        classification=str(issue.classification or ""),
    )


def _quarantines_failed_evidence(issue: ValidationIssue) -> bool:
    """Keep a rejected binding out of the next atomic repair prompt."""

    rule_id = str(issue.rule_id or "").strip().lower() or _extract_rule_id(
        issue.message
    )
    violation_type = str(issue.violation_type or "").strip().lower()
    if rule_id == "public_editorial_quality.duplicate_insight":
        # The wording duplicates a sibling; their shared source is still valid.
        return False
    if rule_id == "grounding" and violation_type == "contradicted":
        # A contradicted statement needs correction against the same source;
        # quarantine is appropriate for unsupported bindings, not a wording
        # contradiction that the retained source can correct.
        return False
    if rule_id == "grounding" and violation_type in {
        "not_established",
        "unsupported_factual_claim",
        "contradicted",
    }:
        issue_field = _insight_issue_field(issue.entity_id, issue.affected_section)
        entity_id = str(issue.entity_id or "").strip()
        if issue_field in {"so_what", "now_what"} or entity_id.startswith("soft_copy:"):
            # A semantic grounding failure on retained public wording is a
            # repairable claim defect. Keep the authoritative source available
            # so the existing targeted repair can correct or remove only the
            # unsupported wording. Source-identity and protected-fact failures
            # still quarantine through their dedicated validation rules.
            return False
    if rule_id.startswith("retained_claim."):
        # A baseline retained-claim finding may be intentionally downgraded to
        # a warning for an unchanged claim.  Keep its source available so the
        # bounded repair can preserve that warning; only a blocking evidence
        # failure may quarantine the binding.
        return (
            str(issue.severity or "").strip().lower() == "error"
            and rule_id == "retained_claim.evidence_reference_completeness"
        )
    if rule_id.startswith("public_editorial_quality."):
        # Public-editorial findings describe a defect in a retained projection
        # (wording, metric scope, or analytical quality), not a rejection of
        # the source binding itself.  Keep the authoritative evidence available
        # so the scoped repair can correct the public leaf.  Binding rejection
        # remains owned by the grounding/retained-claim validators above.
        return False
    return str(issue.severity or "").strip().lower() == "error" and (
        rule_id == "grounding" or rule_id in {"numbers", "metrics"}
    )


def _target_steps(target_key: str) -> List[str]:
    if target_key == "topics":
        return ["toc_entries", "toc_topics", "toc_topics_expanded"]
    if target_key == "summary":
        return ["summary"]
    if target_key == "insights_bundle":
        return ["insights_candidates", "insights_final"]
    if target_key == "key_figures":
        return ["key_figures"]
    if target_key == "quotes":
        return ["quotes"]
    if target_key == "expert_comment":
        return ["expert_comment"]
    if target_key == "linkedin_post":
        return ["linkedin_post"]
    return []


def _target_prompt_namespaces(target_key: str) -> List[str]:
    if target_key == "report_identity":
        return []
    if target_key == "topics":
        return []
    if target_key == "summary":
        return ["report_vs/artifacts/regenerate/summary"]
    if target_key == "insights_bundle":
        return [
            "report_vs/artifacts/regenerate/insights_candidates",
            "report_vs/artifacts/regenerate/insights_final",
        ]
    if target_key == "key_figures":
        return []
    if target_key == "quotes":
        return ["report_vs/artifacts/regenerate/quotes"]
    if target_key == "expert_comment":
        return ["report_vs/artifacts/regenerate/expert_comment"]
    if target_key == "linkedin_post":
        return ["report_vs/artifacts/regenerate/linkedin_post"]
    return []


def _lookup_quote_grounding(
    quote_id: str,
    artifacts: Dict[str, Any],
) -> tuple[List[str], List[int]]:
    if not quote_id:
        return [], []
    quotes = artifacts.get("quotes_final") or []
    matches: List[Dict[str, Any]] = []
    for idx, entry in enumerate(quotes):
        if not isinstance(entry, dict):
            continue
        candidate_ids = {
            str(entry.get("id") or "").strip(),
            str(entry.get("evidence_id") or "").strip(),
            str(idx + 1),
        }
        if quote_id not in candidate_ids:
            continue
        matches.append(entry)
    if not matches:
        return [], []
    binding_keys = {
        tuple(sorted(value.casefold() for value in _evidence_ids_for_item(entry)))
        for entry in matches
    }
    if len(binding_keys) > 1:
        return [], []
    evidence_ids = _evidence_ids_for_item(matches[0])
    return evidence_ids, _pages_for_evidence_ids(evidence_ids, artifacts)


def _allowed_paths(
    target_key: str,
    issues: List[RegenerationIssue],
    artifacts: Dict[str, Any],
    repair_action: str,
) -> List[str]:
    """Resolve issue targets to exact retained leaves before any model call."""

    family_roots = {
        "topics": ["toc_entries", "toc_topics", "toc_topics_expanded"],
        "summary": ["summary"],
        "insights_bundle": ["insights_candidates", "insights_final"],
        "key_figures": ["key_figures"],
        "quotes": ["quotes_final"],
        "expert_comment": ["expert_comment"],
        "linkedin_post": ["linkedin_post"],
        "report_identity": [],
    }.get(target_key, [])
    if target_key == "topics":
        return sorted(set(family_roots))

    if repair_action in {"REMOVE_CLAIM", "ABSTAIN"}:
        # Safe removal only needs the exact retained leaf identified by a
        # blocking issue.  A companion warning (for example, the generic
        # artifact-quality warning emitted for the same soft-copy sentence)
        # often has no claim identity of its own and must not make an
        # otherwise deterministic removal target appear unresolved.
        path_issues = [
            issue
            for issue in issues
            if str(issue.severity or "").strip().lower() == "error"
        ] or issues
    else:
        blocking_issues = [
            issue
            for issue in issues
            if str(issue.severity or "").strip().lower() == "error"
        ]
        if target_key == "insights_bundle" and blocking_issues:
            blocking_identities = {
                identity
                for issue in blocking_issues
                if (identity := _issue_insight_identity(issue, artifacts))
            }
            grounding_context = [
                issue
                for issue in issues
                if str(issue.severity or "").strip().lower() == "warning"
                and str(issue.rule_id or "").strip().lower() == "grounding"
                and _issue_insight_identity(issue, artifacts) in blocking_identities
            ]
            if any(
                issue.rule_id
                == "public_editorial_quality.semantic_collective_editorial_repair"
                for issue in blocking_issues
            ):
                # Keep warnings as diagnostic context, not writable scope.
                grounding_context = []
            path_issues = [*blocking_issues, *grounding_context]
        else:
            path_issues = blocking_issues or issues
    resolved = [
        path
        for issue in path_issues
        for path in (
            _issue_insight_allowed_paths(issue, artifacts)
            if target_key == "insights_bundle"
            else _issue_allowed_paths(target_key, issue, artifacts)
        )
    ]
    if (
        target_key == "summary"
        and repair_action in {"REMOVE_CLAIM", "ABSTAIN"}
        and all(
            not re.match(
                r"^summary\.claim_evidence_map(?:[:\[])",
                str(issue.affected_section or "").strip(),
            )
            for issue in path_issues
        )
    ):
        resolved = [
            path
            for path in resolved
            if not path.startswith("summary.claim_evidence_map[")
        ]
    if target_key == "insights_bundle" and any(
        not _issue_insight_allowed_paths(issue, artifacts) for issue in path_issues
    ):
        return []
    if target_key in {
        "summary",
        "key_figures",
        "quotes",
        "expert_comment",
        "linkedin_post",
    } and any(
        not _issue_allowed_paths(target_key, issue, artifacts) for issue in path_issues
    ):
        return []
    if target_key == "insights_bundle" and any(not path for path in resolved):
        return []
    paths: set[str] = set()
    for path in resolved:
        if not path:
            continue
        if path in {
            "summary.tldr",
            "summary.card_tldr_compact",
            "summary.executive_summary",
            "expert_comment",
            "linkedin_post",
        }:
            text = (
                artifacts.get("summary", {}).get(path.split(".", 1)[1])
                if path.startswith("summary.")
                and isinstance(artifacts.get("summary"), dict)
                else artifacts.get(path)
            )
            sentences = (
                soft_copy_material_sentences(text) if isinstance(text, str) else []
            )
            paths.update(
                f"{path}[claim_index={index}]" for index in range(len(sentences))
            )
            if not sentences and isinstance(text, str):
                paths.add(path)
            continue
        if repair_action == "REMOVE_CLAIM" and target_key == "insights_bundle":
            implication_only_removal = bool(path_issues) and all(
                str(issue.rule_id or "").strip().lower() == "grounding"
                and _insight_issue_fields(issue)
                and set(_insight_issue_fields(issue)) <= {"so_what", "now_what"}
                for issue in path_issues
            )
            if implication_only_removal:
                paths.add(path)
                continue
            item_match = re.match(
                r"^(insights_(?:final|candidates))\[item=([^\]]+)\]\.", path
            )
            if item_match:
                root, insight_id = item_match.groups()
                selector = f"[item={insight_id}]"
                paths.add(f"{root}{selector}")
                sibling_root = (
                    "insights_candidates"
                    if root == "insights_final"
                    else "insights_final"
                )
                if isinstance(
                    _item_at_identity_path(artifacts.get(sibling_root) or [], selector),
                    dict,
                ):
                    paths.add(f"{sibling_root}{selector}")
            else:
                paths.add(path)
            continue
        if repair_action == "REMOVE_CLAIM" and target_key == "summary":
            item_match = re.match(
                r"^(summary\.claim_evidence_map\[(?:item=)?[^\]]+\])\.claim$",
                path,
            )
            if item_match:
                paths.add(item_match.group(1))
                continue
        paths.add(path)
    if target_key == "insights_bundle" and repair_action == "REBIND_EVIDENCE":
        for path in tuple(paths):
            match = re.match(r"^(insights_final\[item=[^\]]+\])\.", path)
            if not match:
                continue
            item_path = match.group(1)
            identity_match = re.search(r"\[item=([^\]]+)\]$", item_path)
            if not identity_match:
                continue
            items = artifacts.get("insights_final") or []
            item = _item_at_identity_path(items, f"[item={identity_match.group(1)}]")
            if not isinstance(item, dict):
                continue
            paths.update(
                f"{item_path}.{field}"
                for field in ("evidence_id",)
                if _has_scalar_leaf(item, field)
            )
            if isinstance(item.get("evidence_ids"), list):
                paths.add(f"{item_path}.evidence_ids")
    return sorted(paths)


def _issue_allowed_path(
    target_key: str, issue: RegenerationIssue, artifacts: Dict[str, Any]
) -> str:
    affected = str(issue.affected_section or "").strip()
    entity_id = str(issue.entity_id or "").strip()
    if target_key == "report_identity":
        return ""
    if target_key == "summary":
        summary_claim_entry = _summary_claim_entry(affected, artifacts)
        if summary_claim_entry is not None:
            index, entry = summary_claim_entry
            stable_id = str(entry.get("id") or entry.get("claim_id") or "").strip()
            item_identity = f"item={stable_id}" if stable_id else str(index)
            return f"summary.claim_evidence_map[{item_identity}].claim"
        if re.match(r"^summary\.claim_evidence_map(?::|\[)", affected, re.IGNORECASE):
            return ""
        soft_copy_paths = _soft_copy_claim_paths(
            family="summary", entity_id=entity_id, artifacts=artifacts
        )
        if len(soft_copy_paths) == 1:
            return soft_copy_paths[0]
        if entity_id.startswith("soft_copy:"):
            return ""
        match = re.match(
            r"^(?:summary\.)?(tldr|card_tldr_compact|executive_summary)(?:\.|$)",
            affected,
        )
        if match:
            return f"summary.{match.group(1)}"
        return ""

    if target_key == "insights_bundle":
        insight_paths = _issue_insight_allowed_paths(issue, artifacts)
        return insight_paths[0] if len(insight_paths) == 1 else ""
    if target_key == "quotes":
        identity = _public_item_identity(entity_id, "quote") or _section_identity(
            affected, "quotes"
        )
        if identity:
            items = artifacts.get("quotes_final") or []
            root, item_path = _identified_item_path("quotes_final", items, identity)
            item = _item_at_identity_path(items, item_path)
            if (
                root
                and isinstance(item, dict)
                and not isinstance(item.get("text"), (dict, list))
            ):
                return f"{root}{item_path}.text"
        return ""
    if target_key == "key_figures":
        identity = _public_item_identity(entity_id, "key_figure") or _section_identity(
            affected, "key_figures"
        )
        field = _key_figure_issue_field(entity_id, affected)
        if identity:
            root, item_path = _identified_item_path(
                "key_figures", artifacts.get("key_figures") or [], identity
            )
            items = artifacts.get("key_figures") or []
            item = _item_at_identity_path(items, item_path)
            if (
                root
                and field
                and isinstance(item, dict)
                and _has_scalar_leaf(item, field)
            ):
                return f"{root}{item_path}.{field}"
        return ""
    if target_key in {"expert_comment", "linkedin_post"}:
        claim_path = _soft_copy_claim_path(
            family=target_key, entity_id=entity_id, artifacts=artifacts
        )
        if claim_path:
            return claim_path
        if entity_id.startswith("soft_copy:"):
            return ""
        issue_evidence_ids = {
            str(value).strip().casefold()
            for value in issue.evidence_ids
            if str(value).strip()
        }
        if issue_evidence_ids:
            try:
                claims = soft_copy_claim_provenance_from_payload(
                    artifacts.get("soft_copy_claim_provenance")
                )
            except AppError:
                claims = []
            paths = {
                path
                for claim in claims
                if claim.artifact_family == target_key
                and issue_evidence_ids.intersection(
                    value.casefold() for value in claim.evidence_ids
                )
                if (
                    path := _soft_copy_claim_path(
                        family=target_key,
                        entity_id=claim.claim_id,
                        artifacts=artifacts,
                    )
                )
            }
            if len(paths) == 1:
                return next(iter(paths))
        return ""
    return target_key


def _issue_allowed_paths(
    target_key: str, issue: RegenerationIssue, artifacts: Dict[str, Any]
) -> List[str]:
    """Resolve a validation issue to every exact retained leaf it identifies."""

    if target_key == "summary":
        summary_entry = _summary_claim_entry(issue.affected_section, artifacts)
        if summary_entry is not None:
            _index, entry = summary_entry
            claim_text = " ".join(str(entry.get("claim") or "").split())
            evidence_ids = set(_evidence_ids_for_item(entry))
            try:
                retained = soft_copy_claim_provenance_from_payload(
                    artifacts.get("soft_copy_claim_provenance")
                )
            except AppError:
                retained = []
            claim_hash = hashlib.sha256(claim_text.encode("utf-8")).hexdigest()
            matches = [
                claim
                for claim in retained
                if claim.artifact_family == "summary" and claim.text_hash == claim_hash
            ]
            if claim_text and matches:
                summary = artifacts.get("summary")
                rows = (
                    summary.get("claim_evidence_map")
                    if isinstance(summary, dict)
                    else []
                )
                same_text_rows = (
                    [
                        row
                        for row in rows
                        if isinstance(row, dict)
                        and " ".join(str(row.get("claim") or "").split()) == claim_text
                    ]
                    if isinstance(rows, list)
                    else []
                )
                # An incomplete row may be corrected alongside its uniquely
                # identified public sentence; no evidence is added to the row.
                if (
                    len(matches) != 1
                    or len(same_text_rows) != 1
                    or not evidence_ids
                    or not evidence_ids.issubset(set(matches[0].evidence_ids))
                ):
                    return []
                public_paths = _soft_copy_claim_paths(
                    family="summary", entity_id=matches[0].claim_id, artifacts=artifacts
                )
                if public_paths:
                    return [
                        _issue_allowed_path(target_key, issue, artifacts),
                        *public_paths,
                    ]
                return []
    if target_key == "summary" and not re.match(
        r"^summary\.claim_evidence_map(?:[:\[])",
        str(issue.affected_section or "").strip(),
    ):
        paths = _soft_copy_claim_paths(
            family="summary",
            entity_id=str(issue.entity_id or "").strip(),
            artifacts=artifacts,
        )
        if paths:
            try:
                retained = soft_copy_claim_provenance_from_payload(
                    artifacts.get("soft_copy_claim_provenance")
                )
            except AppError:
                retained = []
            matching_claims = [
                claim
                for claim in retained
                if claim.artifact_family == "summary"
                and claim.claim_id == str(issue.entity_id or "").strip()
            ]
            summary = artifacts.get("summary")
            rows = (
                summary.get("claim_evidence_map") if isinstance(summary, dict) else []
            )
            if len(matching_claims) == 1 and isinstance(rows, list):
                claim = matching_claims[0]
                map_matches = [
                    (index, row)
                    for index, row in enumerate(rows)
                    if isinstance(row, dict)
                    and hashlib.sha256(
                        " ".join(str(row.get("claim") or "").split()).encode("utf-8")
                    ).hexdigest()
                    == claim.text_hash
                ]
                if (
                    len(map_matches) == 1
                    and claim.evidence_ids
                    and bool(_evidence_ids_for_item(map_matches[0][1]))
                    and set(_evidence_ids_for_item(map_matches[0][1])).issubset(
                        set(claim.evidence_ids)
                    )
                ):
                    index, row = map_matches[0]
                    stable_id = str(row.get("id") or row.get("claim_id") or "").strip()
                    selector = f"item={stable_id}" if stable_id else str(index)
                    paths = [*paths, f"summary.claim_evidence_map[{selector}].claim"]
            return paths
    path = _issue_allowed_path(target_key, issue, artifacts)
    return [path] if path else []


def _issue_insight_allowed_paths(
    issue: RegenerationIssue, artifacts: Dict[str, Any]
) -> List[str]:
    affected = str(issue.affected_section or "").strip()
    entity_id = str(issue.entity_id or "").strip()
    if affected.startswith("key_figures") or entity_id.startswith("key_figure:"):
        source = _key_figure_source_insight(affected, entity_id, artifacts)
        if source is None:
            return []
        root, item_path, item = source
        return [
            f"{root}{item_path}.{field}"
            for field in _key_figure_source_fields(issue)
            if _has_scalar_leaf(item, field)
        ]
    indexed_match = re.match(
        r"^(insights_final|insights_candidates)\[(\d+)\]\.(.+)$", affected
    )
    if indexed_match:
        root, raw_index, _ = indexed_match.groups()
        items = artifacts.get(root)
        index = int(raw_index)
        if not isinstance(items, list) or index >= len(items):
            return []
        item = items[index]
        if not isinstance(item, dict):
            return []
        identity = insight_entity_id(item)
        item_path = f"[item={identity}]" if identity else f"[{index}]"
        fields = _insight_issue_fields(issue)
        return [
            f"{root}{item_path}.{field}"
            for field in fields
            if _has_scalar_leaf(item, field)
        ]

    insight_id = insight_entity_id_from_public_item_id(entity_id)
    if not insight_id:
        insight_id = failed_insight_id(entity_id, affected)
    if not insight_id:
        return []
    final = artifacts.get("insights_final") or []
    candidates = artifacts.get("insights_candidates") or []
    root, item_path = _identified_item_path("insights_final", final, insight_id)
    items = final
    if not root:
        root, item_path = _identified_item_path(
            "insights_candidates", candidates, insight_id
        )
        items = candidates
    if not root:
        return []
    resolved_item = _item_at_identity_path(items, item_path)
    if not isinstance(resolved_item, dict):
        return []
    return [
        f"{root}{item_path}.{field}"
        for field in _insight_issue_fields(issue)
        if _has_scalar_leaf(resolved_item, field)
    ]


def _public_item_identity(entity_id: str, expected_kind: str) -> str:
    kind, separator, remainder = entity_id.partition(":")
    if kind != expected_kind or not separator:
        return ""
    return remainder.split(":", 1)[0].split(".", 1)[0].strip()


def _section_identity(affected: str, expected_root: str) -> str:
    prefix, separator, remainder = affected.partition(":")
    if prefix.casefold() != expected_root.casefold() or not separator:
        return ""
    return remainder.split(".", 1)[0].strip()


def _identified_item_path(root: str, items: object, identity: str) -> tuple[str, str]:
    if not isinstance(items, list):
        return "", ""
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        if root == "key_figures" and identity in {
            str(item.get(field) or "").strip()
            for field in ("id", "figure_id", "insight_id", "key_figure_id")
        }:
            return root, f"[item={identity}]"
        stable_id = str(
            item.get("id")
            or item.get("insight_id")
            or item.get("figure_id")
            or item.get("key_figure_id")
            or item.get("claim_id")
            or ""
        ).strip()
        if stable_id and stable_id == identity:
            return root, f"[item={stable_id}]"
        if not stable_id and str(index + 1) == identity:
            return root, f"[{index}]"
        if (
            root == "quotes_final"
            and not stable_id
            and str(item.get("evidence_id") or "").strip() == identity
        ):
            return root, f"[{index}]"
    return "", ""


def _insight_issue_field(entity_id: str, affected: str) -> str:
    parts = entity_id.split(":")
    if len(parts) >= 3 and parts[0] == "insight":
        return ":".join(parts[2:]).strip()
    match = re.match(r"^insights:[^.:]+\.(.+)$", affected)
    if match:
        return match.group(1).strip()
    match = re.match(r"^insights_(?:final|candidates)\[\d+\]\.(.+)$", affected)
    return match.group(1).strip() if match else ""


_INSIGHT_METRIC_FAILURE_FIELDS = {
    "metrics": ("metric.value", "metric.unit"),
    "numbers": ("metric.value",),
    "retained_claim.number_value_unit_match": ("metric.value", "metric.unit"),
    "retained_claim.protected_fact_value_consistency": ("metric.value",),
    "retained_claim.protected_fact_unit_currency_consistency": ("metric.unit",),
    "retained_claim.protected_fact_magnitude_consistency": ("metric.value",),
    "retained_claim.protected_fact_direction_consistency": ("metric.trend",),
    "retained_claim.protected_fact_timeframe_consistency": ("metric.timeframe",),
    "retained_claim.protected_fact_geography_consistency": ("metric.geography",),
    "retained_claim.protected_fact_population_consistency": (
        "metric.subject",
        "metric.cohort",
        "metric.denominator",
    ),
    "retained_claim.protected_fact_comparison_consistency": ("metric.label",),
    "retained_claim.protected_fact_observation_status_consistency": (
        "metric.observation_status",
    ),
    "public_editorial_quality.metric_label_relationship": (
        "metric.label",
        "metric.value",
    ),
}


def _insight_issue_fields(issue: RegenerationIssue) -> List[str]:
    """Resolve an insight failure to exact scalar leaves, never a metric object."""

    if str(issue.affected_section or "").strip().startswith("key_figures") or str(
        issue.entity_id or ""
    ).startswith("key_figure:"):
        return _key_figure_source_fields(issue)
    field = _insight_issue_field(issue.entity_id, issue.affected_section)
    rule_id = str(issue.rule_id or "").strip().lower()
    if field == "metric_public_copy":
        # The public copy leaf is an editorial repair target.  Do not let a
        # related metric-label rule widen it into protected value fields.
        return [field]
    mapped_metric_fields = _INSIGHT_METRIC_FAILURE_FIELDS.get(rule_id)
    if mapped_metric_fields and field.startswith("metric"):
        return list(mapped_metric_fields)
    if field == "metric":
        return []
    if field.startswith("metric."):
        return [field]
    return (
        [field]
        if field
        in {
            "text",
            "so_what",
            "now_what",
            "metric_public_copy",
        }
        else []
    )


def _issue_insight_identity(issue: RegenerationIssue, artifacts: Dict[str, Any]) -> str:
    if str(issue.affected_section or "").strip().startswith("key_figures") or str(
        issue.entity_id or ""
    ).startswith("key_figure:"):
        source = _key_figure_source_insight(
            str(issue.affected_section or "").strip(),
            str(issue.entity_id or "").strip(),
            artifacts,
        )
        return (
            str(source[2].get("id") or source[2].get("insight_id") or "").strip()
            if source
            else ""
        )
    identity = failed_insight_id(issue.entity_id, issue.affected_section)
    if identity:
        return identity
    match = re.match(
        r"^(insights_final|insights_candidates)\[(\d+)\]",
        issue.affected_section,
    )
    if not match:
        return ""
    items = artifacts.get(match.group(1))
    index = int(match.group(2))
    if not isinstance(items, list) or index >= len(items):
        return ""
    item = items[index]
    return (
        str(item.get("id") or item.get("insight_id") or "").strip()
        if isinstance(item, dict)
        else ""
    )


def _key_figure_issue_field(entity_id: str, affected: str) -> str:
    match = re.match(r"^key_figure:[^:]+:(.+)$", entity_id)
    if match:
        return match.group(1).strip()
    match = re.match(r"^key_figures:[^.:]+\.(.+)$", affected)
    return match.group(1).strip() if match else ""


def _key_figure_source_insight(
    affected: str, entity_id: str, artifacts: Dict[str, Any]
) -> tuple[str, str, Dict[str, Any]] | None:
    """Resolve one derived figure to the final source insight that feeds it."""

    figures = artifacts.get("key_figures")
    if not isinstance(figures, list):
        return None
    identity = _public_item_identity(entity_id, "key_figure") or _section_identity(
        affected, "key_figures"
    )
    figure = None
    if identity:
        matches = [
            item
            for item in figures
            if isinstance(item, dict)
            and identity
            in {
                str(item.get(field) or "").strip()
                for field in ("figure_id", "insight_id", "key_figure_id", "id")
            }
        ]
        if len(matches) == 1:
            figure = matches[0]
        elif identity.isdigit():
            index = int(identity) - 1
            if 0 <= index < len(figures) and isinstance(figures[index], dict):
                figure = figures[index]
    if figure is None:
        return None

    source_id = str(
        figure.get("insight_id")
        or figure.get("metric_id")
        or figure.get("figure_id")
        or figure.get("key_figure_id")
        or figure.get("id")
        or ""
    ).strip()
    if not source_id:
        return None
    for root in ("insights_final", "insights_candidates"):
        items = artifacts.get(root)
        if not isinstance(items, list):
            continue
        matches = [
            item
            for item in items
            if isinstance(item, dict)
            and str(item.get("id") or item.get("insight_id") or "").strip() == source_id
        ]
        if len(matches) == 1:
            return root, f"[item={source_id}]", matches[0]
    return None


def _key_figure_source_fields(issue: object) -> List[str]:
    """Map a failed projection field to its planner-owned source leaf."""

    field = _key_figure_issue_field(
        str(getattr(issue, "entity_id", "") or ""),
        str(getattr(issue, "affected_section", "") or ""),
    )
    if not field:
        match = re.match(
            r"^insights:[^.:]+\.(.+)$",
            str(getattr(issue, "affected_section", "") or "").strip(),
        )
        if match:
            field = match.group(1).strip()
    violation = str(getattr(issue, "violation_type", "") or "").strip().lower()
    rule_id = str(getattr(issue, "rule_id", "") or "").strip().lower()
    message = str(getattr(issue, "message", "") or "").strip().lower()
    if (
        violation == "evidence_retrieval_failure"
        or "evidence_retrieval_failure" in message
    ):
        return ["evidence_id"]
    if field == "metric_public_copy":
        # Route an exact public-copy defect to its source insight leaf before
        # applying any protected metric relationship mapping.
        return [field]
    if rule_id == "public_editorial_quality.metric_label_relationship":
        return ["metric.label", "metric.value"]
    if field in {"figure", "value"}:
        return ["metric.value"]
    if field == "label":
        return ["metric.label"]
    if field == "metric_public_copy":
        return ["metric_public_copy"]
    if field == "why_it_matters":
        return ["text"]
    return []


def _item_at_identity_path(items: object, item_path: str) -> Dict[str, Any] | None:
    if not isinstance(items, list):
        return None
    index_match = re.fullmatch(r"\[(\d+)\]", item_path)
    if index_match:
        index = int(index_match.group(1))
        item = items[index] if index < len(items) else None
        return item if isinstance(item, dict) else None
    identity_match = re.fullmatch(r"\[item=(.+)\]", item_path)
    if not identity_match:
        return None
    identity = identity_match.group(1)
    matches = [
        item
        for item in items
        if isinstance(item, dict)
        and identity
        in {
            str(item.get(field) or "").strip()
            for field in (
                "id",
                "insight_id",
                "key_figure_id",
                "figure_id",
                "claim_id",
            )
        }
    ]
    return matches[0] if len(matches) == 1 else None


def _has_scalar_leaf(value: Dict[str, Any], field_path: str) -> bool:
    current: Any = value
    for segment in field_path.split("."):
        if not isinstance(current, dict) or segment not in current:
            return False
        current = current[segment]
    return not isinstance(current, (dict, list))


def _soft_copy_claim_paths(
    *, family: str, entity_id: str, artifacts: Dict[str, Any]
) -> List[str]:
    if not entity_id:
        return []
    try:
        claims = soft_copy_claim_provenance_from_payload(
            artifacts.get("soft_copy_claim_provenance")
        )
    except AppError:
        return []
    family_claims = [value for value in claims if value.artifact_family == family]
    matched_claims = [value for value in family_claims if value.claim_id == entity_id]
    if len(matched_claims) != 1:
        return []
    claim = matched_claims[0]
    text_fields = (
        (
            ("summary", "tldr"),
            ("summary", "card_tldr_compact"),
            ("summary", "executive_summary"),
        )
        if family == "summary"
        else ((family, ""),)
    )
    matches: list[str] = []
    for artifact_root, field in text_fields:
        text = (
            artifacts.get(artifact_root, {}).get(field, "")
            if field
            else artifacts.get(artifact_root, "")
        )
        if not isinstance(text, str) or not text.strip():
            continue
        try:
            sentences = resolve_soft_copy_public_text_partition(
                text=text, retained_claims=family_claims
            )
        except AppError:
            continue
        for index, sentence in enumerate(sentences):
            text_hash = hashlib.sha256(
                " ".join(sentence.split()).encode("utf-8")
            ).hexdigest()
            if text_hash == claim.text_hash:
                base = f"summary.{field}" if field else family
                matches.append(f"{base}[claim_index={index}]")
    return sorted(matches) if family == "summary" or len(matches) == 1 else []


def _soft_copy_claim_path(
    *, family: str, entity_id: str, artifacts: Dict[str, Any]
) -> str:
    """Resolve the existing single-surface soft-copy lookup contract."""

    paths = _soft_copy_claim_paths(
        family=family, entity_id=entity_id, artifacts=artifacts
    )
    return paths[0] if len(paths) == 1 else ""


# Ordered, materially distinct repair strategies per target.  The planner
# picks the first strategy whose fingerprint was not already rejected, so a
# retry can never repeat an equivalent failed strategy under another label.
_ALTERNATIVE_EVIDENCE_TARGETS = frozenset(
    {"summary", "insights_bundle", "quotes", "expert_comment", "linkedin_post"}
)


def _strategy_options(
    target_key: str, ordered_issues: List[RegenerationIssue]
) -> List[tuple[str, str]]:
    """Return the ordered (repair_action, repair_strategy) ladder for a target."""

    options: List[tuple[str, str]] = []
    hard_issues = [
        issue for issue in ordered_issues if str(issue.severity).lower() == "error"
    ]
    collective_rule = "public_editorial_quality.semantic_collective_editorial_repair"
    if target_key == "insights_bundle" and (
        any(issue.rule_id == collective_rule for issue in hard_issues)
        or (
            bool(hard_issues)
            and all(
                issue.violation_type == "editorial_only"
                and issue.classification
                in {"analyst_interpretation", "prescriptive_recommendation"}
                and issue.affected_section.endswith((".so_what", ".now_what"))
                for issue in hard_issues
            )
        )
    ):
        # An editorial-only finding authorizes its wording leaf, not rebinding
        # its source or removing the underlying verified insight.
        options.append(("REGENERATE_ITEM", "current_evidence"))
    elif target_key == "report_identity":
        # Report identity has exactly one source-provable correction and one
        # safe terminal.  A generic model rewrite of an identity failure is
        # never a distinct strategy.
        options.append(("COPY_CANONICAL_SOURCE_VALUE", "canonical_identity"))
        options.append(("ABSTAIN", "safe_abstain"))
    elif target_key == "quotes" and _issues_support_quote_restore(ordered_issues):
        options.append(("COPY_CANONICAL_SOURCE_VALUE", "canonical_quote_restore"))
        options.append(("REGENERATE_ITEM", "current_evidence"))
        if target_key in _ALTERNATIVE_EVIDENCE_TARGETS:
            options.append(("REBIND_EVIDENCE", "alternative_evidence"))
        options.append(("REMOVE_CLAIM", "safe_removal"))
    elif target_key == "insights_bundle" and _issues_support_metric_copy(
        ordered_issues
    ):
        options.append(("CORRECT_PROTECTED_FACT", "canonical_metric_copy"))
        options.append(("REGENERATE_ITEM", "current_evidence"))
        if target_key in _ALTERNATIVE_EVIDENCE_TARGETS:
            options.append(("REBIND_EVIDENCE", "alternative_evidence"))
        if _has_single_failed_insight_id(ordered_issues):
            options.append(("REMOVE_CLAIM", "safe_removal"))
    elif target_key == "key_figures":
        # Key Figures are rebuilt deterministically from retained metrics and
        # bound evidence. The numeric-fidelity selector omits every invalid
        # projection, so a removal-labeled rebuild would be equivalent.
        options.append(("REGENERATE_ITEM", "current_evidence"))
    else:
        options.append(("REGENERATE_ITEM", "current_evidence"))
        has_summary_claim_map_issue = target_key == "summary" and any(
            str(issue.affected_section or "")
            .strip()
            .startswith("summary.claim_evidence_map")
            for issue in ordered_issues
        )
        if (
            target_key in _ALTERNATIVE_EVIDENCE_TARGETS
            and not has_summary_claim_map_issue
        ):
            options.append(("REBIND_EVIDENCE", "alternative_evidence"))
        if target_key != "insights_bundle" or _has_single_failed_insight_id(
            ordered_issues
        ):
            options.append(("REMOVE_CLAIM", "safe_removal"))
    return options


def _has_single_failed_insight_id(issues: List[RegenerationIssue]) -> bool:
    failed_ids = {
        failed_insight_id(issue.entity_id, issue.affected_section) for issue in issues
    }
    failed_ids.discard("")
    return len(failed_ids) == 1


def _issues_support_quote_restore(ordered_issues: List[RegenerationIssue]) -> bool:
    """A failed quote can be restored verbatim only from a retained source quote."""

    return all(
        str(issue.rule_id or "").strip().lower()
        in {
            "grounding",
            "semantic",
            "retained_claim.quote_match",
            "retained_claim.evidence_reference_completeness",
        }
        and str(issue.severity or "").lower() == "error"
        for issue in ordered_issues
    )


def _issues_support_metric_copy(ordered_issues: List[RegenerationIssue]) -> bool:
    """A failed insight metric can be copied only from retained bound evidence."""

    return any(
        str(issue.severity or "").lower() == "error"
        and bool(_insight_issue_fields(issue))
        and any(field.startswith("metric.") for field in _insight_issue_fields(issue))
        and str(issue.rule_id or "").strip().lower()
        in {
            "grounding",
            "numbers",
            "metrics",
            "retained_claim.number_value_unit_match",
            "retained_claim.evidence_reference_completeness",
            *_INSIGHT_METRIC_FAILURE_FIELDS,
        }
        for issue in ordered_issues
    )


def _build_target(
    target_key: str,
    issues: List[RegenerationIssue],
    rejected_strategy_keys: set[str] | None = None,
    artifacts: Dict[str, Any] | None = None,
) -> RegenerationTarget | None:
    ordered_issues = sorted(
        issues,
        key=lambda issue: (
            REGENERATION_SEVERITY_ORDER.get(str(issue.severity).lower(), 99),
            issue.rule_id,
            issue.affected_section,
        ),
    )
    failure_fingerprints = [issue.failure_fingerprint for issue in ordered_issues]
    evidence_ids = sorted(
        {evidence_id for issue in ordered_issues for evidence_id in issue.evidence_ids}
    )
    rejected = rejected_strategy_keys or set()
    repair_action = ""
    repair_strategy = ""
    selected_evidence_ids: List[str] = []
    allowed_paths: List[str] = []
    for action, strategy in _strategy_options(target_key, ordered_issues):
        strategy_evidence_ids = (
            [] if action in {"REMOVE_CLAIM", "ABSTAIN"} else evidence_ids
        )
        candidate_key = repair_strategy_fingerprint(
            failure_fingerprints, strategy, strategy_evidence_ids
        )
        if candidate_key in rejected:
            continue
        candidate_paths = _allowed_paths(
            target_key, ordered_issues, artifacts or {}, action
        )
        if (
            target_key
            in {
                "summary",
                "insights_bundle",
                "key_figures",
                "quotes",
                "expert_comment",
                "linkedin_post",
            }
            and action != "ABSTAIN"
            and not candidate_paths
        ):
            continue
        if (
            _stable_target_strategy_fingerprint(
                target_key,
                strategy,
                strategy_evidence_ids,
                candidate_paths,
            )
            in rejected
        ):
            continue
        if action == "CORRECT_PROTECTED_FACT" and not _canonical_metric_copy_changes(
            candidate_paths, artifacts or {}
        ):
            # A source copy that would reproduce the current metric is not a
            # repair action. Continue down the existing bounded strategy ladder.
            continue
        repair_action = action
        repair_strategy = strategy
        selected_evidence_ids = strategy_evidence_ids
        allowed_paths = candidate_paths
        break
    if not repair_strategy:
        # Every materially distinct strategy for this failure was already
        # rejected. Repeating any of them under another label is prohibited;
        # the failure stays terminal instead of burning bounded attempts.
        return None
    return RegenerationTarget(
        target_section=target_key,
        regenerate_steps=_target_steps(target_key),
        prompt_namespaces=_target_prompt_namespaces(target_key),
        issues=ordered_issues,
        repair_action=repair_action,
        repair_strategy=repair_strategy,
        allowed_paths=allowed_paths,
        selected_evidence_ids=selected_evidence_ids,
        quarantined_evidence_ids=sorted(
            {value for issue in ordered_issues for value in issue.excluded_evidence_ids}
        ),
    )


def _stable_target_strategy_fingerprint(
    target_key: str,
    strategy: str,
    evidence_ids: Sequence[str],
    allowed_paths: Sequence[str],
) -> str:
    """Identify a strategy without volatile validation-message fingerprints."""

    identity = [
        f"target:{str(target_key or '').strip()}",
        f"paths:{'|'.join(sorted(str(path).strip() for path in allowed_paths))}",
    ]
    return repair_strategy_fingerprint(identity, strategy, list(evidence_ids))


def _summary_issue_groups(
    issues: List[RegenerationIssue], artifacts: Dict[str, Any]
) -> List[List[RegenerationIssue]]:
    """Keep unrelated summary leaves in separate model-repair targets."""

    paths = [
        (issue, _issue_allowed_paths("summary", issue, artifacts)) for issue in issues
    ]
    if any(not issue_paths for _issue, issue_paths in paths):
        return [issues]
    grouped: Dict[tuple[str, ...], List[RegenerationIssue]] = {}
    for issue, issue_paths in paths:
        path_roots = tuple(
            sorted({path.split("[claim_index=", 1)[0] for path in issue_paths})
        )
        if all(
            re.fullmatch(
                r"summary\.(?:tldr|card_tldr_compact|executive_summary)"
                r"\[claim_index=\d+\]",
                path,
            )
            for path in issue_paths
        ):
            group_key = path_roots
        elif len(issue_paths) > 1:
            group_key = tuple(sorted(issue_paths))
        else:
            group_key = (issue_paths[0],)
        grouped.setdefault(group_key, []).append(issue)
    return [grouped[key] for key in sorted(grouped)]


def _insight_issue_groups(
    issues: List[RegenerationIssue], artifacts: Dict[str, Any]
) -> List[List[RegenerationIssue]]:
    """Keep each insight's repair atomic without bundling unrelated failures."""
    identities = [_issue_insight_identity(issue, artifacts) for issue in issues]
    if any(not identity for identity in identities):
        # An unresolved identity keeps the family atomic; splitting it could
        # let a repair silently omit a failure or remove the wrong insight.
        return [issues]

    grouped: Dict[str, List[RegenerationIssue]] = {}
    for issue, identity in zip(issues, identities, strict=True):
        grouped.setdefault(identity, []).append(issue)
    return [grouped[identity] for identity in sorted(grouped)]


def _canonical_metric_copy_changes(paths: List[str], artifacts: Dict[str, Any]) -> bool:
    """Return whether a canonical candidate changes one declared metric leaf."""

    for path in paths:
        match = re.fullmatch(
            r"insights_final\[item=([^\]]+)\]\.metric\.([A-Za-z0-9_]+)", path
        )
        if not match:
            continue
        insight_id, field = match.groups()
        final_matches = [
            item
            for item in artifacts.get("insights_final", [])
            if isinstance(item, dict)
            and str(item.get("id") or "").strip() == insight_id
        ]
        candidate_matches = [
            item
            for item in artifacts.get("insights_candidates", [])
            if isinstance(item, dict)
            and str(item.get("id") or "").strip() == insight_id
        ]
        if len(final_matches) != 1 or len(candidate_matches) != 1:
            continue
        current_metric = final_matches[0].get("metric")
        candidate_metric = candidate_matches[0].get("metric")
        if not isinstance(current_metric, dict) or not isinstance(
            candidate_metric, dict
        ):
            continue
        if (
            field in candidate_metric
            and current_metric.get(field) != candidate_metric[field]
        ):
            return True
    return False


def _build_regeneration_plan(
    *,
    issues: List[ValidationIssue],
    artifacts: Dict[str, Any],
    broad_retry_available: bool,
    rejected_strategy_keys: set[str] | None = None,
    repair_memory: Sequence[RepairDelta] = (),
    verified_mode: bool | None = None,
) -> RegenerationPlan:
    trusted_verified_mode = (
        verified_mode
        if verified_mode is not None
        else verified_facts_mode(artifacts, "")
    )
    planning_issues = list(issues)
    latest_resolved: set[str] = set()
    if repair_memory:
        # Only the most recent candidate describes which baseline failures are
        # still active. Older deltas remain useful prompt memory but must not
        # resurrect a root failure already resolved by a later candidate.
        latest_persisting = repair_memory[-1].persisting
        latest_resolved = {item.key for item in repair_memory[-1].resolved}
        latest_severity = {
            change.failure_fingerprint: str(change.after or "").strip().lower()
            for change in repair_memory[-1].severity_changes
        }
        planning_issues = [
            replace(issue, severity="error")
            if latest_severity.get(
                _normalize_regeneration_issue(issue, artifacts).failure_fingerprint
            )
            == "error"
            and str(issue.severity or "").strip().lower() != "error"
            else issue
            for issue in planning_issues
        ]
        known = {
            _normalize_regeneration_issue(issue, artifacts).failure_fingerprint
            for issue in planning_issues
        }
        for fingerprint in latest_persisting:
            if fingerprint.key in known:
                continue
            # RepairDelta stores fingerprints without severity. Only a delta
            # that explicitly records an error transition may safely recreate
            # an issue that is absent from the promoted baseline report.
            if latest_severity.get(fingerprint.key) != "error":
                continue
            planning_issues.append(
                ValidationIssue(
                    schema_version="1.0",
                    message=(
                        "A hard validation fingerprint persisted in the prior "
                        "candidate."
                    ),
                    severity="error",
                    affected_section=fingerprint.affected_section,
                    rule_id=fingerprint.rule_id,
                    entity_id=fingerprint.entity_id,
                    evidence_ids=list(fingerprint.evidence_ids),
                )
            )
            known.add(fingerprint.key)
        for fingerprint in repair_memory[-1].introduced_hard_failures:
            if fingerprint.key in known:
                continue
            planning_issues.append(
                ValidationIssue(
                    schema_version="1.0",
                    message=(
                        "A blocking validation fingerprint was introduced by the "
                        "prior candidate."
                    ),
                    severity="error",
                    affected_section=fingerprint.affected_section,
                    rule_id=fingerprint.rule_id,
                    entity_id=fingerprint.entity_id,
                    evidence_ids=list(fingerprint.evidence_ids),
                )
            )
            known.add(fingerprint.key)
    grouped: Dict[str, List[RegenerationIssue]] = {}
    unmappable: List[RegenerationIssue] = []
    public_editorial_abstention = False
    for validation_issue in planning_issues:
        if (
            str(validation_issue.severity or "").strip().lower()
            not in REGENERATION_SEVERITY_ORDER
        ):
            continue
        normalized = _normalize_regeneration_issue(validation_issue, artifacts)
        if (
            normalized.rule_id.startswith("public_editorial_quality.")
            and not str(normalized.repair_target).strip()
        ):
            # A deterministic blocker without retained grounding must remain
            # blocked; it must never trigger broad regeneration or invented copy.
            unmappable.append(normalized)
            public_editorial_abstention = True
            continue
        target_keys = _target_keys_for_issue(
            normalized,
            verified_mode=trusted_verified_mode,
        )
        if target_keys:
            for target_key in target_keys:
                grouped.setdefault(target_key, []).append(normalized)
        else:
            unmappable.append(normalized)
            if normalized.rule_id.startswith("public_editorial_quality."):
                # Public derived artifacts are not regeneration roots.  An
                # unmappable issue must remain a terminal blocker, rather
                # than falling through to a broad rewrite of unrelated copy.
                public_editorial_abstention = True
    authoritative_metric_issues = [
        insight_issue
        for insight_issue in grouped.get("insights_bundle", [])
        if _is_authoritative_insight_metric_failure(insight_issue)
    ]
    if authoritative_metric_issues:
        source_fingerprints = {
            issue.failure_fingerprint
            for issue in authoritative_metric_issues
            if issue.failure_fingerprint
        }
        source_repaired_in_latest_candidate = bool(source_fingerprints) and (
            source_fingerprints <= latest_resolved
        )
        root_evidence_ids = {
            value.casefold()
            for insight_issue in authoritative_metric_issues
            for value in insight_issue.evidence_ids
            if value
        }
        for target_key in ("expert_comment", "linkedin_post"):
            retained: list[RegenerationIssue] = []
            for downstream_issue in grouped.get(target_key, []):
                is_metric_relationship = (
                    downstream_issue.rule_id
                    == "public_editorial_quality.metric_label_relationship"
                    or downstream_issue.rule_id.startswith(
                        "retained_claim.protected_fact_"
                    )
                    or downstream_issue.rule_id
                    == "retained_claim.number_value_unit_match"
                )
                issue_evidence_ids = {
                    value.casefold() for value in downstream_issue.evidence_ids
                }
                if (
                    is_metric_relationship
                    and not source_repaired_in_latest_candidate
                    and root_evidence_ids.intersection(issue_evidence_ids)
                ):
                    continue
                retained.append(downstream_issue)
            if retained:
                grouped[target_key] = retained
            else:
                grouped.pop(target_key, None)
    hard_target_keys = {
        target_key
        for target_key, target_issues in grouped.items()
        if any(str(issue.severity).lower() == "error" for issue in target_issues)
    }
    if hard_target_keys:
        soft_copy_targets = {"summary", "expert_comment", "linkedin_post"}
        repair_target_keys = set(hard_target_keys)
        if hard_target_keys & soft_copy_targets:
            # Final soft-copy normalization can update declarations and public
            # wording across these families together. Keep their factual
            # grounding warnings in the same bounded candidate so a repair to
            # one family cannot turn an untouched warning in another into a
            # new blocking claim.
            repair_target_keys.update(
                target_key
                for target_key, target_issues in grouped.items()
                if target_key in soft_copy_targets
                and any(
                    str(issue.severity or "").strip().lower() == "warning"
                    and str(issue.rule_id or "").strip().lower() == "grounding"
                    for issue in target_issues
                )
            )
        # A blocking, targetable failure must not fan out into unrelated
        # warning-only families. Retain warnings on the same target so its
        # repair still sees all local context, plus grounding warnings on the
        # public soft-copy families that share final source-display correction.
        grouped = {
            target_key: (
                _keep_atomic_insight_context(target_key, target_issues, artifacts)
                if target_key == "insights_bundle"
                else (
                    _keep_atomic_summary_context(target_issues)
                    if target_key == "summary"
                    else target_issues
                )
            )
            for target_key, target_issues in grouped.items()
            if target_key in repair_target_keys
        }
        unmappable = [
            issue for issue in unmappable if str(issue.severity).lower() == "error"
        ]
    if grouped:
        targets = []
        exhausted_collective_insights: List[RegenerationIssue] = []
        for target_key in TARGET_ORDER:
            if target_key not in grouped:
                continue
            issue_groups = (
                _summary_issue_groups(grouped[target_key], artifacts)
                if target_key == "summary"
                else (
                    _insight_issue_groups(grouped[target_key], artifacts)
                    if target_key == "insights_bundle"
                    else [grouped[target_key]]
                )
            )
            for issue_group in issue_groups:
                built_target = _build_target(
                    target_key,
                    issue_group,
                    rejected_strategy_keys,
                    artifacts,
                )
                if built_target is not None:
                    targets.append(built_target)
                elif target_key == "insights_bundle" and any(
                    issue.rule_id
                    == "public_editorial_quality.semantic_collective_editorial_repair"
                    and str(issue.severity).lower() == "error"
                    for issue in issue_group
                ):
                    exhausted_collective_insights.extend(issue_group)
        if exhausted_collective_insights:
            # Other families cannot repair these specific insight leaves. A
            # partial candidate would retain their blocking failures after
            # rollback while consuming another provider-backed attempt.
            return RegenerationPlan(
                mode="skip",
                targets=[],
                unmappable_issues=[*unmappable, *exhausted_collective_insights],
                broad_retry_allowed=False,
            )
        if not targets:
            # Every targetable failure exhausted its distinct strategies; the
            # remaining issues stay terminal instead of repeating a rejection.
            return RegenerationPlan(
                mode="skip",
                targets=[],
                unmappable_issues=[
                    issue
                    for target_issues in grouped.values()
                    for issue in target_issues
                ],
                broad_retry_allowed=False,
            )
        return RegenerationPlan(
            mode="targeted",
            targets=targets,
            unmappable_issues=unmappable,
            broad_retry_allowed=broad_retry_available,
        )
    if public_editorial_abstention:
        return RegenerationPlan(
            mode="skip",
            targets=[],
            unmappable_issues=unmappable,
            broad_retry_allowed=False,
        )
    if unmappable and broad_retry_available:
        broad_targets = [
            built_target
            for built_target in (
                _build_target(
                    target_key,
                    list(unmappable),
                    rejected_strategy_keys,
                    artifacts,
                )
                for target_key in BROAD_TARGETS
            )
            if built_target is not None
        ]
        if not broad_targets:
            return RegenerationPlan(
                mode="skip",
                targets=[],
                unmappable_issues=unmappable,
                broad_retry_allowed=False,
            )
        return RegenerationPlan(
            mode="broad",
            targets=broad_targets,
            unmappable_issues=unmappable,
            broad_retry_allowed=False,
        )
    return RegenerationPlan(
        mode="skip",
        targets=[],
        unmappable_issues=unmappable,
        broad_retry_allowed=False,
    )


def _is_authoritative_insight_metric_failure(issue: RegenerationIssue) -> bool:
    rule_id = str(issue.rule_id or "").strip().lower()
    return (
        str(issue.severity or "").strip().lower() == "error"
        and (
            rule_id.startswith("retained_claim.")
            or rule_id in {"metrics", "numbers", "grounding"}
        )
        and any(field.startswith("metric.") for field in _insight_issue_fields(issue))
    )


def _keep_atomic_insight_context(
    target_key: str,
    issues: List[RegenerationIssue],
    artifacts: Dict[str, Any],
) -> List[RegenerationIssue]:
    if target_key != "insights_bundle":
        return issues
    hard_ids = {
        identity
        for issue in issues
        if str(issue.severity or "").lower() == "error"
        if (identity := _issue_insight_identity(issue, artifacts))
    }
    if not hard_ids:
        return issues
    return [
        issue
        for issue in issues
        if str(issue.severity or "").lower() == "error"
        or _issue_insight_identity(issue, artifacts) in hard_ids
    ]


def _keep_atomic_summary_context(
    issues: List[RegenerationIssue],
) -> List[RegenerationIssue]:
    """Keep grounding context for the same retained summary claim only."""

    blocking_claim_ids = {
        str(issue.entity_id or "").strip()
        for issue in issues
        if str(issue.severity or "").strip().lower() == "error"
        and str(issue.rule_id or "").strip().lower() == "grounding"
        and str(issue.entity_id or "").strip().startswith("soft_copy:summary:")
    }
    if not blocking_claim_ids:
        return issues
    return [
        issue
        for issue in issues
        if str(issue.severity or "").strip().lower() == "error"
        or (
            str(issue.severity or "").strip().lower() == "warning"
            and str(issue.rule_id or "").strip().lower() == "grounding"
            and str(issue.entity_id or "").strip() in blocking_claim_ids
        )
    ]


def _target_keys_for_issue(
    issue: RegenerationIssue, *, verified_mode: bool = False
) -> List[str]:
    rule_id = str(issue.rule_id or "").strip().lower()
    violation_type = str(issue.violation_type or "").strip().lower()
    if verified_mode and rule_id == "grounding":
        if violation_type in _VERIFIED_GROUNDING_CONTRACT_CODES:
            return []
        structured_target = _target_section(issue.affected_section)
        return [structured_target] if structured_target else []
    explicit_target = str(issue.repair_target or "").strip()
    if explicit_target == "key_figures":
        if (
            str(issue.rule_id or "")
            .strip()
            .lower()
            .startswith("public_editorial_quality.")
        ):
            derived_target = _target_section(issue.affected_section)
            return [derived_target] if derived_target else []
        return ["key_figures"]
    if explicit_target:
        if explicit_target == "artifact_copy":
            # Public-editorial quality deliberately reports the semantic copy
            # category rather than a generator implementation detail.  Map it
            # deterministically from the retained affected section; never let
            # a valid live quality finding dead-letter the full report solely
            # because it used that public contract label.
            derived_target = _target_section(issue.affected_section)
            if derived_target:
                return [derived_target]
            affected = str(issue.affected_section or "").strip().lower()
            if affected.startswith("key_figures"):
                return ["key_figures"]
            if affected.startswith("chart_insight_cards"):
                return ["insights_bundle"]
            if affected.startswith("topics_covered"):
                return ["topics"]
            return []
        if explicit_target not in SUPPORTED_TARGETS:
            if (
                str(issue.rule_id or "")
                .strip()
                .lower()
                .startswith("public_editorial_quality.")
            ):
                return []
            raise AppError(
                code="regeneration_repair_target_unsupported",
                message=(
                    "Validation issue requested an unsupported regeneration "
                    "repair target"
                ),
                retryable=False,
                severity="error",
                context={
                    "repair_target": explicit_target,
                    "rule_id": issue.rule_id,
                    "affected_section": issue.affected_section,
                },
            )
        return [explicit_target]
    section_target = _target_section(issue.affected_section)
    if section_target:
        return [section_target]
    return _rule_targets_for_issue(issue)


def _rule_targets_for_issue(issue: RegenerationIssue) -> List[str]:
    rule_id = str(issue.rule_id or "").strip().lower()
    if rule_id == "numbers":
        return list(NUMBER_RULE_TARGETS)
    if rule_id == "grounding":
        return _grounding_rule_targets(issue)
    return list(RULE_TARGETS.get(rule_id, []))


def _grounding_rule_targets(issue: RegenerationIssue) -> List[str]:
    message = str(issue.message or "").lower()
    if "quote" in message:
        return ["quotes"]
    if "metric" in message or "insight" in message:
        return ["insights_bundle"]
    if "linkedin" in message:
        return ["linkedin_post"]
    if "expert" in message:
        return ["expert_comment"]
    if "summary" in message or "tldr" in message:
        return ["summary"]
    if "unsupported_number" in message:
        return list(NUMBER_RULE_TARGETS)
    return []
