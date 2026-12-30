"""Shadow-mode visual correction and independent verification for claims."""

from __future__ import annotations

import copy
import json
import logging
import re
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Any, Callable, Mapping

from src.contracts.files import FileBundleHashRequest
from src.contracts.llm import LLMContextCompactionPolicy
from src.contracts.openai import OpenAIJSONImagePromptRequest, OpenAIJSONPromptRequest
from src.contracts.pdf_ocr import PdfOcrSplitRequest, PdfOcrSplitResponse
from src.contracts.pdf_text import PdfTextExtractRequest, PdfTextExtractResponse
from src.contracts.prompts import PromptLoadRequest, PromptRenderRequest
from src.contracts.report_assets import CropRefinePageRenderRequest
from src.contracts.run_budget import RunBudget
from src.contracts.run_context import RunContext
from src.contracts.verified_claims import (
    VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
    VERIFIED_FACT_SCHEMA_VERSION,
    VisualClaimCorrectionAttempt,
    VisualClaimEvaluationRequest,
    VisualClaimEvaluationResponse,
    VisualClaimEvaluationResult,
    VisualClaimVerificationAttempt,
    VisualSourceInventoryResponse,
    VisualSourceReadingRequest,
    VisualSourceReadingResponse,
    source_assessment_matches_binding,
    source_comparison_consistency_is_clear,
    source_reading_matches_binding,
    visual_fact_comparison_content,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.verified_claims_recovery import candidate_roster_digest
from src.services import llm_service
from src.services.file_service import hash_file_bundle as service_hash_file_bundle
from src.services.pdf_service import (
    extract_pdf_text,
    render_page_for_crop_refine,
    split_pdf_for_ocr,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event

LOGGER = logging.getLogger("market_lense.verified_claims_visual_generator")

CORRECTION_NAMESPACE = "report_vs/validate/visual_claim_correction"
VERIFICATION_NAMESPACE = "report_vs/validate/visual_claim_verification"
SOURCE_READING_NAMESPACE = "report_vs/validate/visual_source_reading"
SOURCE_READING_REVIEW_NAMESPACE = "report_vs/validate/visual_source_reading_review"
SOURCE_INVENTORY_NAMESPACE = "report_vs/validate/visual_source_inventory"
SOURCE_COMPARISON_NAMESPACE = "report_vs/validate/visual_source_comparison"
_CORRECTION_STATUSES = frozenset({"corrected", "unresolved", "failed"})
_VERIFICATION_OUTCOMES = frozenset({"verified", "rejected", "unresolved"})
_MAX_RECOVERY_PAGES_PER_CLAIM = 3
_MAX_CONTEXT_PAGES_PER_CLAIM = 3
_PDF_SHA256_PATTERN = re.compile(
    r"(?:^|[|,; ])pdf-sha256[:=]([0-9a-f]{64})(?:$|[|,; ])", re.I
)
_PROTECTED_METRIC_FIELDS = (
    "label",
    "value",
    "unit",
    "trend",
    "timeframe",
    "geography",
    "segment",
    "sample_size",
    "confidence",
    "subject",
    "cohort",
    "denominator",
    "observation_status",
    "forecast_status",
    "observations",
)


@dataclass(frozen=True)
class VerifiedClaimsVisualDependencies:
    """Injected existing boundaries used by the shadow evaluator."""

    load_prompt_set: Callable[[PromptLoadRequest, RunContext], Any]
    render_prompt: Callable[[PromptRenderRequest, RunContext], Any]
    render_page_for_crop_refine: Callable[
        [CropRefinePageRenderRequest, RunContext], Any
    ]
    openai_chat_json_with_images: Callable[
        [OpenAIJSONImagePromptRequest, RunContext], Any
    ]
    hash_file_bundle: Callable[[FileBundleHashRequest, RunContext], Any] = (
        service_hash_file_bundle
    )
    openai_chat_json: Callable[[OpenAIJSONPromptRequest, RunContext], Any] | None = None
    run_budget: RunBudget | None = None
    extract_pdf_text: (
        Callable[[PdfTextExtractRequest, RunContext], PdfTextExtractResponse] | None
    ) = None
    split_pdf_for_ocr: (
        Callable[[PdfOcrSplitRequest, RunContext], PdfOcrSplitResponse] | None
    ) = None

    @classmethod
    def default(cls) -> "VerifiedClaimsVisualDependencies":
        return cls(
            load_prompt_set=load_prompt_set,
            render_prompt=render_prompt,
            render_page_for_crop_refine=render_page_for_crop_refine,
            openai_chat_json_with_images=llm_service.openai_chat_json_with_images,
            openai_chat_json=llm_service.openai_chat_json,
            hash_file_bundle=service_hash_file_bundle,
            extract_pdf_text=extract_pdf_text,
            split_pdf_for_ocr=split_pdf_for_ocr,
        )


def _text(value: Any) -> str:
    return str(value or "").strip()


def _complete_metric_binding(claim: Mapping[str, Any]) -> dict[str, Any]:
    raw_metric = claim.get("metric")
    if not isinstance(raw_metric, Mapping):
        return {}
    binding = {str(key): copy.deepcopy(value) for key, value in raw_metric.items()}
    for field_name in _PROTECTED_METRIC_FIELDS:
        binding.setdefault(field_name, "")
    return binding


def _claims_have_identical_proposition(left: str, right: str) -> bool:
    def normalize(value: str) -> str:
        return re.sub(r"\s+", " ", _text(value)).casefold()

    return bool(normalize(left)) and normalize(left) == normalize(right)


def _candidate_id(claim: Mapping[str, Any]) -> str:
    for key in ("stable_candidate_id", "candidate_id", "id"):
        value = _text(claim.get(key))
        if value:
            return value
    return ""


def _positive_int(value: Any) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _unique_positive_pages(values: list[int | None]) -> list[int]:
    pages: list[int] = []
    for page in values:
        if page is not None and page not in pages:
            pages.append(page)
    return pages


def _source_binding_status(
    original_physical_pages: list[int], supporting_physical_pages: list[int]
) -> str:
    """Classify only pages that independently support the final claim."""

    if any(page not in original_physical_pages for page in supporting_physical_pages):
        return "provisional_recovered"
    return "retained"


def _numeric_score(value: Any) -> float:
    return float(value) if isinstance(value, (int, float)) else 0.0


def _physical_pages(claim: Mapping[str, Any]) -> list[int]:
    explicit_pages: list[int] = []
    for key in ("physical_page", "physical_pdf_page"):
        page = _positive_int(claim.get(key))
        if page is not None:
            explicit_pages.append(page)
    pages = claim.get("pages")
    raw_page_values = (
        [_positive_int(value) for value in pages] if isinstance(pages, list) else []
    )
    page_values = _unique_positive_pages(raw_page_values)
    if page_values:
        return page_values
    if explicit_pages:
        return list(dict.fromkeys(explicit_pages))
    spans = claim.get("evidence_spans")
    raw_span_pages = (
        [_positive_int(span.get("page")) for span in spans if isinstance(span, dict)]
        if isinstance(spans, list)
        else []
    )
    return _unique_positive_pages(raw_span_pages)


def _physical_page(claim: Mapping[str, Any]) -> int | None:
    pages = _physical_pages(claim)
    return pages[0] if pages else None


def _image_page_map(inspected_physical_pages: list[int]) -> list[dict[str, int]]:
    return [
        {"image_index": index, "physical_page": page}
        for index, page in enumerate(inspected_physical_pages, start=1)
    ]


def _image_page_map_text(inspected_physical_pages: list[int]) -> str:
    return "\n".join(
        f"image {index} = physical PDF page {page} "
        "(authoritative; cite this page, not any printed page label)"
        for index, page in enumerate(inspected_physical_pages, start=1)
    )


def _prompt_evidence_spans(claim: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Project retained span provenance without supplying unverified source text."""

    provenance_keys = {
        "char_end",
        "char_start",
        "end",
        "evidence_id",
        "line_end",
        "line_start",
        "page",
        "section_id",
        "source_id",
        "source_identity",
        "source_pack",
        "span_id",
        "start",
    }
    spans = claim.get("evidence_spans")
    if not isinstance(spans, list):
        return []
    return [
        {
            key: copy.deepcopy(value)
            for key, value in span.items()
            if key in provenance_keys
        }
        for span in spans
        if isinstance(span, Mapping)
    ]


def _source_pdf_sha256(source_identity: str) -> str:
    matches = {
        match.group(1).lower()
        for match in _PDF_SHA256_PATTERN.finditer(_text(source_identity))
    }
    if len(matches) > 1:
        raise AppError(
            code="verified_claims_source_identity_ambiguous",
            message="Source identity contains conflicting PDF hashes",
            retryable=False,
        )
    return next(iter(matches), "")


def _verify_source_pdf_identity(
    *,
    request: VisualClaimEvaluationRequest | VisualSourceReadingRequest,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
) -> None:
    expected_sha256 = _source_pdf_sha256(request.source_identity)
    if not expected_sha256:
        raise AppError(
            code="verified_claims_source_pdf_hash_missing",
            message="Visual evaluation requires an expected source PDF hash",
            retryable=False,
        )
    response = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=[request.pdf_path]),
        ctx,
    )
    file_hashes = getattr(response, "file_sha256", None)
    if isinstance(response, dict):
        file_hashes = response.get("file_sha256")
    actual_sha256 = (
        _text(file_hashes.get(request.pdf_path))
        if isinstance(file_hashes, dict)
        else ""
    ).lower()
    if actual_sha256 != expected_sha256:
        raise AppError(
            code="verified_claims_source_pdf_hash_mismatch",
            message="Source PDF hash does not match the expected source identity",
            retryable=False,
            context={
                "expected_sha256": expected_sha256,
                "actual_sha256": actual_sha256,
            },
        )


def _binding_conflict_reason(claim: Mapping[str, Any], source_identity: str) -> str:
    claim_source_identity = _text(claim.get("source_identity"))
    if claim_source_identity and claim_source_identity != _text(source_identity):
        return "claim_source_identity_conflict"
    raw_pages = claim.get("pages")
    if raw_pages is not None and not isinstance(raw_pages, list):
        return "pages_not_a_list"
    if isinstance(raw_pages, list):
        parsed_pages = [_positive_int(value) for value in raw_pages]
        if any(value is None for value in parsed_pages):
            return "pages_invalid"
        declared_pages = set(parsed_pages)
    else:
        declared_pages = set()

    explicit_pages = [
        _positive_int(claim.get(key))
        for key in ("physical_page", "physical_pdf_page")
        if claim.get(key) is not None
    ]
    if any(page is None for page in explicit_pages):
        return "physical_page_invalid"
    if len(set(explicit_pages)) > 1:
        return "physical_page_conflict"
    if declared_pages and any(page not in declared_pages for page in explicit_pages):
        return "physical_page_not_in_pages"

    spans = claim.get("evidence_spans")
    if spans is not None and not isinstance(spans, list):
        return "evidence_spans_not_a_list"
    span_pages: set[int] = set()
    span_evidence_ids: set[str] = set()
    span_source_ids: set[str] = set()
    for span in spans or []:
        if not isinstance(span, dict):
            return "evidence_span_invalid"
        page = span.get("page")
        if page is not None:
            parsed_page = _positive_int(page)
            if parsed_page is None:
                return "evidence_span_page_invalid"
            span_pages.add(parsed_page)
        evidence_id = _text(span.get("evidence_id"))
        if evidence_id:
            span_evidence_ids.add(evidence_id)
        for key in ("source_identity", "source_id"):
            value = _text(span.get(key))
            if value:
                span_source_ids.add(value)

    if declared_pages and not span_pages.issubset(declared_pages):
        return "evidence_span_page_conflict"
    if (
        not declared_pages
        and explicit_pages
        and span_pages
        and (explicit_pages[0] not in span_pages)
    ):
        return "evidence_span_page_conflict"
    if span_source_ids and span_source_ids != {_text(source_identity)}:
        return "evidence_span_source_conflict"
    top_evidence_id = _text(claim.get("evidence_id"))
    if (
        top_evidence_id
        and span_evidence_ids
        and top_evidence_id not in span_evidence_ids
    ):
        return "evidence_id_conflict"
    if not span_evidence_ids.issubset(set(_evidence_ids(claim))):
        return "evidence_id_conflict"
    return ""


def _evidence_ids(claim: Mapping[str, Any]) -> list[str]:
    values: list[str] = []
    raw_plural = claim.get("evidence_ids")
    plural_values = raw_plural if isinstance(raw_plural, list) else []
    for value in [_text(claim.get("evidence_id")), *plural_values]:
        value = _text(value)
        if value and value not in values:
            values.append(value)
    return values


def _evidence_spans(claim: Mapping[str, Any]) -> list[dict[str, Any]]:
    spans = claim.get("evidence_spans")
    return (
        [copy.deepcopy(span) for span in spans if isinstance(span, dict)]
        if isinstance(spans, list)
        else []
    )


def _recovery_candidates(
    request: VisualClaimEvaluationRequest, claim: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """Return bounded, source-consistent provisional pages for one claim.

    Recovery candidates are supplied by the deterministic replay/orchestration
    boundary.  The visual generator only checks the source identity and page
    shape; it never promotes a candidate's evidence ID, text, or metric into the
    retained binding.
    """

    if getattr(request, "recovery_enabled", False) is not True:
        return []
    replacement_allowed = _text(claim.get("_visual_replacement_policy")) == (
        "report_level_replacement_allowed"
    )
    candidate_id = _candidate_id(claim)
    raw_by_id = getattr(request, "recovery_candidates", {})
    raw_candidates = (
        raw_by_id.get(candidate_id, []) if isinstance(raw_by_id, Mapping) else []
    )
    if not isinstance(raw_candidates, list):
        return []
    original_pages = set(_physical_pages(claim))
    accepted: list[dict[str, Any]] = []
    seen_pages: set[int] = set()
    for raw in raw_candidates:
        if not isinstance(raw, Mapping):
            continue
        is_context = raw.get("kind") == "context"
        if not replacement_allowed and not is_context:
            continue
        page = _positive_int(raw.get("physical_page") or raw.get("page"))
        if page is None or page in original_pages or page in seen_pages:
            continue
        candidate_identity = _text(raw.get("source_identity"))
        if is_context and candidate_identity != _text(request.source_identity):
            continue
        if candidate_identity and candidate_identity != _text(request.source_identity):
            continue
        seen_pages.add(page)
        accepted.append(dict(raw))
    accepted.sort(
        key=lambda item: (
            -_numeric_score(item.get("score")),
            _positive_int(item.get("physical_page") or item.get("page")) or 0,
        )
    )
    recovery = [item for item in accepted if item.get("kind") != "context"]
    context = [item for item in accepted if item.get("kind") == "context"]
    return [
        *recovery[:_MAX_RECOVERY_PAGES_PER_CLAIM],
        *context[:_MAX_CONTEXT_PAGES_PER_CLAIM],
    ]


def _recovery_prompt_sources(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Expose recovery provenance as context without changing authoritative fields."""

    output: list[dict[str, Any]] = []
    for candidate in candidates:
        page = _positive_int(candidate.get("physical_page") or candidate.get("page"))
        if page is None:
            continue
        excerpt = _text(candidate.get("page_text") or candidate.get("text"))
        output.append(
            {
                "physical_page": page,
                "reason": _text(candidate.get("reason")),
                "source_pack": _text(candidate.get("source_pack")),
                "evidence_id": _text(candidate.get("evidence_id")),
                "source_excerpt": excerpt[:4000],
            }
        )
    return output


def _claim_binding(
    *,
    claim: Mapping[str, Any],
    source_identity: str,
    physical_page: int,
    inspected_physical_pages: list[int] | None = None,
    recovery_candidates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    original_pages = _physical_pages(claim)
    inspected_pages = list(inspected_physical_pages or original_pages)
    recovered_pages = [page for page in inspected_pages if page not in original_pages]
    return {
        "candidate_id": _candidate_id(claim),
        "original_claim": _text(claim.get("text") or claim.get("claim")),
        "source_identity": source_identity,
        "physical_page": physical_page,
        "physical_pages": original_pages,
        "original_physical_pages": original_pages,
        "inspected_physical_pages": inspected_pages,
        "recovered_physical_pages": recovered_pages,
        "evidence_ids": _evidence_ids(claim),
        "evidence_spans": _prompt_evidence_spans(claim),
        "evidence_span_text_is_unverified": True,
        "replacement_policy": (
            _text(claim.get("_visual_replacement_policy"))
            or "strict_original_direction"
        ),
        "recovery_sources": _recovery_prompt_sources(recovery_candidates or []),
        "image_page_map": _image_page_map(inspected_pages),
    }


def _rendered_image_path(response: Any, output_dir: str) -> str:
    raw_path = (
        response.get("image_path")
        if isinstance(response, dict)
        else getattr(response, "image_path", "")
    )
    normalized_path = _text(raw_path)
    if not normalized_path:
        return ""
    path = Path(normalized_path)
    return str(path if path.is_absolute() else Path(output_dir) / path)


def _response_json(response: Any) -> dict[str, Any] | None:
    payload = (
        response.get("parsed_json")
        if isinstance(response, dict)
        else getattr(response, "parsed_json", None)
    )
    return payload if isinstance(payload, dict) else None


def _response_metadata(
    response: Any, request: OpenAIJSONImagePromptRequest | OpenAIJSONPromptRequest
) -> tuple[str, str]:
    request_id = (
        _text(response.get("request_id"))
        if isinstance(response, dict)
        else _text(getattr(response, "request_id", ""))
    )
    model = (
        _text(response.get("model"))
        if isinstance(response, dict)
        else _text(getattr(response, "model", ""))
    )
    return request_id, model or request.model


def _strict_string_list(payload: Mapping[str, Any], key: str) -> list[str] | None:
    value = payload.get(key)
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        return None
    return [item.strip() for item in value]


def _strict_physical_page_list(
    payload: Mapping[str, Any], key: str
) -> list[int] | None:
    value = payload.get(key)
    if not isinstance(value, list):
        return None
    pages: list[int] = []
    for item in value:
        if type(item) is not int or item <= 0 or item in pages:
            return None
        pages.append(item)
    return pages


def _supporting_page_notes(
    payload: Mapping[str, Any],
    inspected_physical_pages: list[int],
    *,
    require_support: bool,
) -> tuple[list[int], dict[str, str], list[str]]:
    supporting_pages = _strict_physical_page_list(payload, "supporting_physical_pages")
    raw_notes = payload.get("source_truth_notes_by_page")
    diagnostics: list[str] = []
    if (
        supporting_pages is None
        or (require_support and not supporting_pages)
        or any(page not in inspected_physical_pages for page in supporting_pages)
    ):
        diagnostics.append("verification_supporting_pages_invalid")
        supporting_pages = []

    notes: dict[str, str] = {}
    if not isinstance(raw_notes, dict):
        diagnostics.append("verification_source_truth_notes_by_page_invalid")
    else:
        for raw_page, raw_note in raw_notes.items():
            page = _positive_int(raw_page)
            if page is None or not isinstance(raw_note, str) or not raw_note.strip():
                diagnostics.append("verification_source_truth_notes_by_page_invalid")
                continue
            notes[str(page)] = raw_note.strip()
        expected_keys = {str(page) for page in supporting_pages}
        if set(notes) != expected_keys:
            diagnostics.append("verification_source_truth_notes_by_page_incomplete")
        if any(page not in inspected_physical_pages for page in map(int, notes)):
            diagnostics.append("verification_source_truth_notes_by_page_invalid")
    return supporting_pages, notes, list(dict.fromkeys(diagnostics))


def _normalise_verified_fact_payload(
    payload: Mapping[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    """Validate the factual fields returned by the existing verifier call."""

    raw_fact = payload.get("verified_fact")
    if raw_fact is None:
        return {}, []
    if not isinstance(raw_fact, Mapping):
        return {}, ["verification_verified_fact_invalid"]
    statement = _text(raw_fact.get("statement"))
    raw_metric = raw_fact.get("metric")
    if not statement or not isinstance(raw_metric, Mapping):
        return {}, ["verification_verified_fact_invalid"]
    # The verifier's metric object is the source-authoritative structured
    # result. Preserve report-specific fields and nested qualifiers instead of
    # projecting the result through a fixed metric vocabulary.
    metric = {
        str(field_name): copy.deepcopy(value)
        for field_name, value in raw_metric.items()
    }
    for field_name in _PROTECTED_METRIC_FIELDS:
        if field_name in {"forecast_status", "observations"}:
            continue
        metric.setdefault(field_name, "")
    if "forecast_status" in raw_metric:
        metric["forecast_status"] = copy.deepcopy(raw_metric["forecast_status"])
    if "observations" in raw_metric:
        if not isinstance(raw_metric["observations"], list) or any(
            not isinstance(observation, Mapping)
            for observation in raw_metric["observations"]
        ):
            return {}, ["verification_verified_fact_observations_invalid"]
        metric["observations"] = copy.deepcopy(raw_metric["observations"])
    for alias, field_name in (("direction", "trend"), ("population", "segment")):
        if not metric[field_name] and alias in raw_metric:
            metric[field_name] = copy.deepcopy(raw_metric.get(alias))
    if metric["value"] and (not _text(metric["label"]) or not _text(metric["unit"])):
        return {}, ["verification_verified_fact_metric_incomplete"]
    raw_qualifiers = raw_fact.get("qualifiers", [])
    if not isinstance(raw_qualifiers, list) or any(
        not isinstance(value, str) or not value.strip() for value in raw_qualifiers
    ):
        return {}, ["verification_verified_fact_qualifiers_invalid"]
    raw_pages = raw_fact.get("supporting_physical_pages")
    if (
        raw_pages is not None
        and _strict_physical_page_list(
            {"supporting_physical_pages": raw_pages}, "supporting_physical_pages"
        )
        is None
    ):
        return {}, ["verification_verified_fact_pages_invalid"]
    return {
        "statement": statement,
        "metric": metric,
        "qualifiers": [value.strip() for value in raw_qualifiers],
    }, []


def _authoritative_verified_fact(
    *,
    claim: Mapping[str, Any],
    request: VisualClaimEvaluationRequest,
    outcome: str,
    verified_fact: Mapping[str, Any] | None,
    supporting_physical_pages: list[int],
    inspected_physical_pages: list[int],
    source_truth_notes_by_page: Mapping[str, str],
) -> dict[str, Any]:
    if outcome not in {"verified", "verified_after_retry"} or not isinstance(
        verified_fact, Mapping
    ):
        return {}
    statement = _text(verified_fact.get("statement"))
    metric = verified_fact.get("metric")
    if not statement or not isinstance(metric, Mapping):
        return {}
    return {
        "schema_version": VERIFIED_FACT_SCHEMA_VERSION,
        "fact_id": _candidate_id(claim),
        "statement": statement,
        "metric": copy.deepcopy(dict(metric)),
        "qualifiers": copy.deepcopy(verified_fact.get("qualifiers") or []),
        "source_identity": request.source_identity,
        "source_pdf_sha256": _source_pdf_sha256(request.source_identity),
        "supporting_physical_pages": list(supporting_physical_pages),
        "verification_outcome": outcome,
        "provenance": {
            "inspected_physical_pages": list(inspected_physical_pages),
            "source_truth_notes_by_page": dict(source_truth_notes_by_page),
            "discovery_candidate_id": _candidate_id(claim),
            "discovery_evidence_ids": _evidence_ids(claim),
        },
    }


def _provider_error_details(prefix: str, error: Exception) -> list[str]:
    if isinstance(error, AppError):
        return [
            prefix,
            f"error_code:{error.code}",
            f"retryable:{str(error.retryable).lower()}",
            f"severity:{error.severity}",
        ]
    return [prefix, f"error_type:{type(error).__name__}", "retryable:unknown"]


def _attempt_is_non_retryable(details: list[str]) -> bool:
    return any(detail.strip().casefold() == "retryable:false" for detail in details)


def _source_truth_notes_present(notes: str) -> bool:
    """Require a bounded, source-specific explanation without judging prose."""

    if not isinstance(notes, str):
        return False
    normalized = re.sub(r"\s+", " ", notes).strip().casefold()
    normalized_without_terminal_punctuation = normalized.rstrip(".!?")
    if len(normalized) < 32:
        return False
    if normalized_without_terminal_punctuation in {
        "the claim is supported by the source",
        "the claim is supported by the source page",
        "the claim is plausible and supported by the source page",
    }:
        return False
    return bool(
        re.search(
            r"\b(?:page|chart|table|figure|section|report|survey|respondent|cohort|"
            r"population|metric|value|share|percent|shows?|reports?|observed|forecast)\b"
            r"|\d|%",
            normalized,
        )
    )


def _require_visual_policy(bundle: Any) -> None:
    model = _text(bundle.resolved_model).lower().removeprefix("openai/")
    effort = _text(bundle.effective_reasoning_effort).lower()
    if not model.startswith("gpt-6-luna") or effort != "high":
        raise AppError(
            code="verified_claims_visual_policy_invalid",
            message=(
                "Visual verified-claims evaluation requires GPT-6 Luna high reasoning"
            ),
            retryable=False,
            context={"model": model, "reasoning_effort": effort},
        )


def _bundle(
    *,
    namespace: str,
    variables: dict[str, Any],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    system_variables: dict[str, Any] | None = None,
):
    bundle = prepare_prompt_bundle(
        namespace=namespace,
        settings=settings,
        ctx=ctx,
        prompt_client=dependencies,
        system_variables=system_variables or {},
        user_variables=variables,
    )
    _require_visual_policy(bundle)
    return bundle


def _request(
    *,
    bundle: Any,
    settings: Any,
    image_paths: list[str],
    report_name: str,
    user_prompt: str,
    namespace: str,
    run_budget: RunBudget | None,
) -> OpenAIJSONImagePromptRequest:
    return OpenAIJSONImagePromptRequest(
        schema_version="1.0",
        system_prompt=bundle.system_prompt,
        user_prompt=user_prompt,
        model=bundle.resolved_model,
        temperature=bundle.effective_temperature,
        api_key=_text(getattr(settings, "openai_api_key", "")),
        image_paths=image_paths,
        reasoning_effort=bundle.effective_reasoning_effort,
        seed=bundle.effective_seed,
        timeout_seconds=bundle.effective_timeout_seconds,
        max_output_tokens=bundle.effective_max_output_tokens,
        cost_ledger_path=_text(
            getattr(settings, "cost_ledger_path", "./out/cost-ledger.jsonl")
        ),
        cost_daily_path=_text(
            getattr(settings, "cost_daily_path", "./out/cost-daily.json")
        ),
        model_pricing=getattr(settings, "model_pricing", {}) or {},
        response_cache_enabled=True,
        response_cache_dir=_text(getattr(settings, "cache_dir", "./cache")),
        response_cache_ttl_seconds=604800.0,
        publisher_name="",
        report_name=report_name,
        source_url="",
        prompt_namespace=namespace,
        prompt_hash=bundle.prompt_content_hash,
        run_budget=run_budget,
        usage_db_path=_text(
            getattr(settings, "usage_db_path", "./state/llm_usage.sqlite")
        ),
        context_compaction_policy=LLMContextCompactionPolicy(
            schema_version="1.0",
            enabled=bundle.routing_decision.compaction_enabled,
            max_input_tokens=bundle.routing_decision.max_input_tokens or None,
        ),
    )


def _record_result(
    *,
    claim: Mapping[str, Any],
    request: VisualClaimEvaluationRequest,
    physical_page: int,
    outcome: str,
    failure_reason: str = "",
    final_claim: str = "",
    correction_attempts: list[VisualClaimCorrectionAttempt] | None = None,
    verification_attempts: list[VisualClaimVerificationAttempt] | None = None,
    inspected_physical_pages: list[int] | None = None,
    recovered_physical_pages: list[int] | None = None,
    recovery_reason: str = "",
    source_binding_status: str = "retained",
    supporting_physical_pages: list[int] | None = None,
    source_truth_notes_by_page: Mapping[str, str] | None = None,
    verified_fact: Mapping[str, Any] | None = None,
    canonical_approval_status: str = "not_approved",
    source_reading: Mapping[str, Any] | None = None,
    source_reading_assessment: Mapping[str, Any] | None = None,
    source_reading_comparison: Mapping[str, Any] | None = None,
) -> VisualClaimEvaluationResult:
    original_physical_pages = _physical_pages(claim) if physical_page > 0 else []
    supporting_pages = list(supporting_physical_pages or [])
    original_claim = _text(claim.get("text") or claim.get("claim"))
    binding_status = _source_binding_status(original_physical_pages, supporting_pages)
    original_evidence_ids = _evidence_ids(claim)
    original_evidence_spans = _evidence_spans(claim)
    original_metric_binding = _complete_metric_binding(claim)
    authoritative_verified_fact = _authoritative_verified_fact(
        claim=claim,
        request=request,
        outcome=outcome,
        verified_fact=verified_fact,
        supporting_physical_pages=supporting_pages,
        inspected_physical_pages=list(
            original_physical_pages
            if inspected_physical_pages is None
            else inspected_physical_pages
        ),
        source_truth_notes_by_page=source_truth_notes_by_page or {},
    )
    final_binding_is_retained = (
        bool(final_claim)
        and binding_status == "retained"
        and bool(original_evidence_ids)
        and _claims_have_identical_proposition(original_claim, final_claim)
    )
    return VisualClaimEvaluationResult(
        schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
        candidate_id=_candidate_id(claim),
        original_claim=original_claim,
        source_identity=request.source_identity,
        physical_page=physical_page,
        physical_pages=_physical_pages(claim) if physical_page > 0 else [],
        outcome=outcome,
        source_reading=copy.deepcopy(dict(source_reading or {})),
        source_reading_assessment=copy.deepcopy(dict(source_reading_assessment or {})),
        source_reading_comparison=copy.deepcopy(dict(source_reading_comparison or {})),
        evidence_ids=original_evidence_ids,
        evidence_spans=original_evidence_spans,
        original_metric_binding=original_metric_binding,
        corrected_evidence_ids=(
            list(original_evidence_ids) if final_binding_is_retained else []
        ),
        corrected_evidence_spans=(
            copy.deepcopy(original_evidence_spans) if final_binding_is_retained else []
        ),
        corrected_metric_binding=(
            copy.deepcopy(original_metric_binding) if final_binding_is_retained else {}
        ),
        corrected_source_binding_status=(
            "retained" if final_binding_is_retained else "unbound"
        ),
        correction_attempts=list(correction_attempts or []),
        verification_attempts=list(verification_attempts or []),
        final_claim=final_claim,
        failure_reason=failure_reason,
        original_physical_pages=original_physical_pages,
        inspected_physical_pages=list(
            original_physical_pages
            if inspected_physical_pages is None
            else inspected_physical_pages
        ),
        recovered_physical_pages=list(recovered_physical_pages or []),
        recovery_reason=recovery_reason,
        source_binding_status=binding_status,
        supporting_physical_pages=supporting_pages,
        source_truth_notes_by_page=dict(source_truth_notes_by_page or {}),
        canonical_approval_status=canonical_approval_status,
        verified_fact=authoritative_verified_fact,
    )


def _source_reading_attempt(
    *,
    request: VisualClaimEvaluationRequest | VisualSourceReadingRequest,
    image_paths: list[str],
    inspected_physical_pages: list[int],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    bundle: Any,
) -> dict[str, Any]:
    if len(image_paths) != len(inspected_physical_pages) or not image_paths:
        return {}
    page_readings: list[dict[str, Any]] = []
    page_requests: list[dict[str, Any]] = []
    for page, image_path in zip(inspected_physical_pages, image_paths, strict=True):
        page_ctx = child_context(ctx, task_id=f"{ctx.task_id}:page:{page}")
        native_text = getattr(request, "native_page_text", {}).get(str(page), "")
        rendered = dependencies.render_prompt(
            PromptRenderRequest(
                schema_version="1.0",
                template=bundle.prompt_set.user,
                variables={
                    "image_page_map": _image_page_map_text([page]),
                    "native_page_text_json": json.dumps(
                        native_text, ensure_ascii=False
                    ),
                },
            ),
            page_ctx,
        )
        model_request = _request(
            bundle=bundle,
            settings=settings,
            image_paths=[image_path],
            report_name=request.report_name,
            user_prompt=rendered.text,
            namespace=SOURCE_READING_NAMESPACE,
            run_budget=dependencies.run_budget,
        )
        # Never cache readings before validating their status and binding.
        model_request = replace(
            model_request,
            response_cache_enabled=False,
            pdf_context_path=getattr(request, "page_pdf_path", ""),
        )
        response = dependencies.openai_chat_json_with_images(model_request, page_ctx)
        incomplete_reason = (
            response.get("incomplete_reason")
            if isinstance(response, Mapping)
            else getattr(response, "incomplete_reason", "")
        )
        if incomplete_reason in {"length", "max_output_tokens"}:
            raise AppError(
                code="source_reading_output_incomplete",
                message="Source reading exceeded its output limit",
                retryable=True,
                context={"incomplete_reason": incomplete_reason},
            )
        payload = _response_json(response)
        request_id, model = _response_metadata(response, model_request)
        if not isinstance(payload, dict) or payload.get("status") != "read":
            return {}
        page_reading: dict[str, Any] = {
            "schema_version": "1.0",
            "source_identity": request.source_identity,
            "request_id": request_id,
            "model": model,
            "pages": copy.deepcopy(payload.get("pages")),
        }
        if not source_reading_matches_binding(
            page_reading, request.source_identity, [page]
        ):
            return {}
        page_readings.extend(page_reading["pages"])
        page_requests.append(
            {"physical_page": page, "request_id": request_id, "model": model}
        )
    reading: dict[str, Any] = {
        "schema_version": "1.0",
        "source_identity": request.source_identity,
        "request_id": page_requests[0]["request_id"],
        "model": page_requests[0]["model"],
        "pages": page_readings,
    }
    if len(page_requests) > 1:
        reading["page_requests"] = page_requests
    if not source_reading_matches_binding(
        reading, request.source_identity, inspected_physical_pages
    ):
        return {}
    return reading


def _render_visual_source_pages(
    request: VisualSourceReadingRequest,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
) -> tuple[list[str], dict[str, str]]:

    pages = request.physical_pages
    if (
        request.schema_version != "1.0"
        or not _PDF_SHA256_PATTERN.search(request.source_identity)
        or not request.pdf_path.strip()
        or not request.output_dir.strip()
        or not pages
        or any(type(page) is not int or page <= 0 for page in pages)
        or len(set(pages)) != len(pages)
        or not isinstance(request.native_page_text, dict)
        or any(
            key not in {str(page) for page in pages} or not isinstance(value, str)
            for key, value in request.native_page_text.items()
        )
        or type(request.dpi) is not int
        or request.dpi <= 0
        or bool(request.page_pdf_path) != bool(request.page_pdf_sha256)
        or (bool(request.page_pdf_path) and len(pages) != 1)
        or (
            bool(request.page_pdf_sha256)
            and not re.fullmatch(r"[0-9a-fA-F]{64}", request.page_pdf_sha256)
        )
    ):
        raise AppError(
            code="visual_source_reading_request_invalid",
            message="Visual source reading requires a source identity and mapped pages",
            retryable=False,
        )
    _verify_source_pdf_identity(request=request, ctx=ctx, dependencies=dependencies)
    if request.page_pdf_path:
        page_hashes = dependencies.hash_file_bundle(
            FileBundleHashRequest(schema_version="1.0", paths=[request.page_pdf_path]),
            ctx,
        )
        if (
            str(
                getattr(page_hashes, "file_sha256", {}).get(request.page_pdf_path, "")
            ).lower()
            != request.page_pdf_sha256.lower()
        ):
            raise AppError(
                code="visual_source_page_pdf_hash_mismatch",
                message="Source-derived page PDF does not match its expected hash",
                retryable=False,
            )
    images: list[str] = []
    for page in pages:
        rendered = dependencies.render_page_for_crop_refine(
            CropRefinePageRenderRequest(
                schema_version="1.1",
                pdf_path=request.pdf_path,
                out_dir=request.output_dir,
                report_name=request.report_name,
                page=page - 1,
                dpi=request.dpi,
            ),
            child_context(ctx, task_id=f"{ctx.task_id}:render:{page}"),
        )
        path = _rendered_image_path(rendered, request.output_dir)
        if not path:
            raise AppError(
                code="visual_source_page_render_empty",
                message="Full source page rendering returned no image",
                retryable=False,
                context={"physical_page": page},
            )
        if path in images:
            raise AppError(
                code="visual_source_page_render_conflict",
                message="Different source pages resolved to the same rendered image",
                retryable=False,
                context={"physical_page": page},
            )
        images.append(path)
    hashes = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=images), ctx
    )
    file_hashes = getattr(hashes, "file_sha256", None)
    if isinstance(hashes, dict):
        file_hashes = hashes.get("file_sha256")
    if not isinstance(file_hashes, dict) or any(
        not re.fullmatch(r"[0-9a-fA-F]{64}", _text(file_hashes.get(path)))
        for path in images
    ):
        raise AppError(
            code="visual_source_image_hash_missing",
            message="Full source page image digests are incomplete",
            retryable=False,
        )
    if request.page_pdf_path:
        check_dir = str(Path(request.output_dir) / "page-pdf-check" / str(pages[0]))
        rendered = dependencies.render_page_for_crop_refine(
            CropRefinePageRenderRequest(
                schema_version="1.1",
                pdf_path=request.page_pdf_path,
                out_dir=check_dir,
                report_name=request.report_name,
                page=0,
                dpi=request.dpi,
            ),
            child_context(ctx, task_id=f"{ctx.task_id}:page-pdf-render-check"),
        )
        check_path = _rendered_image_path(rendered, check_dir)
        if not check_path:
            raise AppError(
                code="visual_source_page_pdf_render_empty",
                message="Source-page PDF rendering returned no image",
                retryable=False,
            )
        check_hash = dependencies.hash_file_bundle(
            FileBundleHashRequest(schema_version="1.0", paths=[check_path]), ctx
        )
        actual = getattr(check_hash, "file_sha256", {})
        if (
            str(actual.get(check_path, "")).lower()
            != str(file_hashes[images[0]]).lower()
        ):
            raise AppError(
                code="visual_source_page_pdf_image_mismatch",
                message="Source-page PDF does not render as the requested source page",
                retryable=False,
            )
    return images, {path: _text(file_hashes[path]).lower() for path in images}


def read_visual_source_pages(
    request: VisualSourceReadingRequest,
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
) -> VisualSourceReadingResponse:
    """Read full original pages as provisional discovery context, never facts."""

    pages = request.physical_pages
    images, file_hashes = _render_visual_source_pages(request, ctx, dependencies)
    bundle = _bundle(
        namespace=SOURCE_READING_NAMESPACE,
        variables={"image_page_map": _image_page_map_text(pages)},
        settings=settings,
        ctx=ctx,
        dependencies=dependencies,
    )
    reading = _source_reading_attempt(
        request=request,
        image_paths=images,
        inspected_physical_pages=pages,
        settings=settings,
        ctx=ctx,
        dependencies=dependencies,
        bundle=bundle,
    )
    return VisualSourceReadingResponse(
        schema_version="1.0",
        source_reading=reading,
        prompt_content_hash=bundle.prompt_content_hash,
        execution_identity=bundle.execution_identity.execution_identity,
        image_paths={str(page): path for page, path in zip(pages, images, strict=True)},
        image_sha256={
            str(page): _text(file_hashes[path]).lower()
            for page, path in zip(pages, images, strict=True)
        },
        native_page_text_sha256={
            str(page): sha256(
                request.native_page_text.get(str(page), "").encode("utf-8")
            ).hexdigest()
            for page in pages
        },
        page_pdf_path=request.page_pdf_path,
        page_pdf_sha256=request.page_pdf_sha256.lower(),
    )


def review_visual_source_reading(
    request: VisualSourceReadingRequest,
    reading: VisualSourceReadingResponse,
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
) -> VisualSourceReadingResponse:
    """Apply independently reviewed, source-bound edits to one provisional page."""
    pages = request.physical_pages
    if (
        len(pages) != 1
        or not source_reading_matches_binding(
            reading.source_reading, request.source_identity, pages
        )
        or set(reading.image_paths) != {str(pages[0])}
        or set(reading.image_sha256) != {str(pages[0])}
        or reading.page_pdf_path != request.page_pdf_path
        or reading.page_pdf_sha256 != request.page_pdf_sha256
    ):
        raise AppError(
            code="visual_source_review_binding_invalid",
            message="Source reading review binding is invalid",
            retryable=False,
        )
    page_number = pages[0]
    page = reading.source_reading["pages"][0]
    _verify_source_pdf_identity(request=request, ctx=ctx, dependencies=dependencies)
    image_path = reading.image_paths[str(page_number)]
    bound_paths = [image_path]
    if request.page_pdf_path:
        bound_paths.append(request.page_pdf_path)
    hashes = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=bound_paths), ctx
    )
    digests = getattr(hashes, "file_sha256", {})
    if (
        not isinstance(digests, dict)
        or str(digests.get(image_path, "")).lower()
        != reading.image_sha256[str(page_number)].lower()
        or (
            request.page_pdf_path
            and str(digests.get(request.page_pdf_path, "")).lower()
            != request.page_pdf_sha256.lower()
        )
    ):
        raise AppError(
            code="visual_source_review_binding_invalid",
            message="Source reading review files do not match their retained hashes",
            retryable=False,
        )
    bundle = _bundle(
        namespace=SOURCE_READING_REVIEW_NAMESPACE,
        variables={
            "image_page_map": _image_page_map_text(pages),
            "provisional_reading_json": json.dumps(page, ensure_ascii=False),
        },
        settings=settings,
        ctx=ctx,
        dependencies=dependencies,
    )
    model_request = replace(
        _request(
            bundle=bundle,
            settings=settings,
            image_paths=[image_path],
            report_name=request.report_name,
            user_prompt=bundle.user_prompt,
            namespace=SOURCE_READING_REVIEW_NAMESPACE,
            run_budget=dependencies.run_budget,
        ),
        response_cache_enabled=False,
        pdf_context_path=request.page_pdf_path,
    )
    response = dependencies.openai_chat_json_with_images(model_request, ctx)
    incomplete_reason = (
        response.get("incomplete_reason")
        if isinstance(response, Mapping)
        else getattr(response, "incomplete_reason", "")
    )
    if incomplete_reason:
        raise AppError(
            code="visual_source_review_incomplete",
            message="Source reading review is incomplete",
            retryable=incomplete_reason in {"length", "max_output_tokens"},
        )
    payload = _response_json(response)
    if (
        not isinstance(payload, dict)
        or type(payload.get("physical_page")) is not int
        or payload.get("physical_page") != page_number
    ):
        raise AppError(
            code="visual_source_review_invalid",
            message="Source reading review has an invalid page binding",
            retryable=False,
        )
    outcome, changes = payload.get("outcome"), payload.get("changes")
    if outcome == "unresolved":
        raise AppError(
            code="visual_source_review_unresolved",
            message="Source reading review could not resolve the page",
            retryable=False,
        )
    if (
        not isinstance(outcome, str)
        or outcome not in {"unchanged", "corrected"}
        or not isinstance(changes, list)
        or bool(changes) != (outcome == "corrected")
    ):
        raise AppError(
            code="visual_source_review_invalid",
            message="Source reading review has invalid changes",
            retryable=False,
        )
    updated = copy.deepcopy(reading.source_reading)
    updated_page = updated["pages"][0]
    seen: set[tuple[str, int]] = set()
    for change in changes:
        if not isinstance(change, dict):
            raise AppError(
                code="visual_source_review_invalid",
                message="Source reading review contains an invalid change",
                retryable=False,
            )
        collection, index = change.get("collection"), change.get("index")
        if (
            not isinstance(collection, str)
            or collection not in {"observations", "uncertainties"}
            or type(index) is not int
            or not 0 <= index < len(page[collection])
            or (collection, index) in seen
            or change.get("original") != page[collection][index]
            or not isinstance(change.get("replacement"), str)
            or not change["replacement"].strip()
            or not isinstance(change.get("reason"), str)
            or not change["reason"].strip()
        ):
            raise AppError(
                code="visual_source_review_invalid",
                message="Source reading review contains a stale or invalid change",
                retryable=False,
            )
        seen.add((collection, index))
        updated_page[collection][index] = change["replacement"]
    request_id, model = _response_metadata(response, model_request)
    if not request_id:
        raise AppError(
            code="visual_source_review_invalid",
            message="Source reading review has no provider request identity",
            retryable=False,
        )
    updated["review"] = {
        "request_id": request_id,
        "model": model,
        "prompt_content_hash": bundle.prompt_content_hash,
        "execution_identity": bundle.execution_identity.execution_identity,
        "input_page_sha256": sha256_json(page),
        "reviewed_page_sha256": sha256_json(updated_page),
        "change_count": len(changes),
    }
    return replace(reading, source_reading=updated)


def inventory_visual_source_pages(
    request: VisualSourceReadingRequest,
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
) -> VisualSourceInventoryResponse:
    """Classify a bounded set of full source pages for provisional reading."""

    pages = request.physical_pages
    if len(pages) > 12:
        raise AppError(
            code="visual_source_inventory_batch_too_large",
            message="Visual source inventory accepts at most 12 pages per batch",
            retryable=False,
        )
    images, file_hashes = _render_visual_source_pages(request, ctx, dependencies)
    bundle = _bundle(
        namespace=SOURCE_INVENTORY_NAMESPACE,
        variables={"image_page_map": _image_page_map_text(pages)},
        settings=settings,
        ctx=ctx,
        dependencies=dependencies,
    )
    model_request = replace(
        _request(
            bundle=bundle,
            settings=settings,
            image_paths=images,
            report_name=request.report_name,
            user_prompt=bundle.user_prompt,
            namespace=SOURCE_INVENTORY_NAMESPACE,
            run_budget=dependencies.run_budget,
        ),
        response_cache_enabled=False,
    )
    response = dependencies.openai_chat_json_with_images(model_request, ctx)
    incomplete_reason = (
        response.get("incomplete_reason")
        if isinstance(response, Mapping)
        else getattr(response, "incomplete_reason", "")
    )
    if incomplete_reason:
        raise AppError(
            code="visual_source_inventory_output_incomplete",
            message="Visual source inventory returned an incomplete response",
            retryable=incomplete_reason in {"length", "max_output_tokens"},
            context={"incomplete_reason": str(incomplete_reason)},
        )
    payload = _response_json(response)
    rows = payload.get("pages") if payload else None
    outcomes: dict[str, str] = {}
    valid_outcomes = {"chart_or_table", "no_chart_or_table", "unresolved"}
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict):
                break
            page = row.get("physical_page")
            outcome = row.get("outcome")
            if (
                type(page) is not int
                or page not in pages
                or str(page) in outcomes
                or not isinstance(outcome, str)
                or outcome not in valid_outcomes
            ):
                break
            outcomes[str(page)] = outcome
    if (
        len(outcomes) != len(pages)
        or not isinstance(rows, list)
        or len(rows) != len(pages)
    ):
        raise AppError(
            code="visual_source_inventory_invalid",
            message="Visual source inventory has incomplete or invalid page outcomes",
            retryable=False,
        )
    request_id, model = _response_metadata(response, model_request)
    return VisualSourceInventoryResponse(
        schema_version="1.0",
        source_identity=request.source_identity,
        outcomes=outcomes,
        request_id=request_id,
        model=model,
        prompt_content_hash=bundle.prompt_content_hash,
        execution_identity=bundle.execution_identity.execution_identity,
        image_paths={str(page): path for page, path in zip(pages, images, strict=True)},
        image_sha256={
            str(page): file_hashes[path]
            for page, path in zip(pages, images, strict=True)
        },
    )


def _correction_attempt(
    *,
    attempt: int,
    claim: Mapping[str, Any],
    request: VisualClaimEvaluationRequest,
    image_paths: list[str],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    bundle: Any,
    retry_feedback: list[str],
    inspected_physical_pages: list[int],
    recovery_candidates: list[dict[str, Any]],
) -> tuple[VisualClaimCorrectionAttempt, str]:
    binding = _claim_binding(
        claim=claim,
        source_identity=request.source_identity,
        physical_page=(
            _physical_page(claim)
            or (inspected_physical_pages[0] if inspected_physical_pages else 0)
        ),
        inspected_physical_pages=inspected_physical_pages,
        recovery_candidates=recovery_candidates,
    )
    page_text = getattr(request, "source_page_text_by_physical_page", {})
    if isinstance(page_text, Mapping):
        selected_page_text = {
            str(page): page_text[page]
            for page in inspected_physical_pages
            if isinstance(page_text.get(page), str) and page_text[page].strip()
        }
        if selected_page_text:
            binding["unverified_extracted_page_text"] = selected_page_text
    rendered = dependencies.render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=bundle.prompt_set.user,
            variables={
                "claim_json": json.dumps(binding, ensure_ascii=False, sort_keys=True),
                "attempt": attempt,
                "retry_feedback": json.dumps(retry_feedback, ensure_ascii=False),
                "image_page_map": _image_page_map_text(inspected_physical_pages),
            },
        ),
        ctx,
    )
    model_request = _request(
        bundle=bundle,
        settings=settings,
        image_paths=image_paths,
        report_name=request.report_name,
        user_prompt=rendered.text,
        namespace=CORRECTION_NAMESPACE,
        run_budget=dependencies.run_budget,
    )
    try:
        response = dependencies.openai_chat_json_with_images(model_request, ctx)
        payload = _response_json(response)
        request_id, model = _response_metadata(response, model_request)
    except Exception as error:
        return (
            VisualClaimCorrectionAttempt(
                schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
                attempt=attempt,
                claim="",
                status="failed",
                issues=_provider_error_details("correction_provider_error", error),
                model=model_request.model,
            ),
            "",
        )
    if payload is None:
        return (
            VisualClaimCorrectionAttempt(
                schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
                attempt=attempt,
                claim="",
                status="failed",
                issues=["correction_response_invalid"],
                request_id=request_id,
                model=model,
            ),
            "",
        )
    issues: list[str] | None
    if not isinstance(payload.get("claim"), str) or not isinstance(
        payload.get("status"), str
    ):
        status = "failed"
        corrected_claim = ""
        issues = ["correction_response_invalid"]
    else:
        corrected_claim = _text(payload.get("claim"))
        status = _text(payload.get("status")).lower()
        issues = _strict_string_list(payload, "issues")
    if issues is None:
        status = "failed"
        corrected_claim = ""
        issues = ["correction_response_invalid"]
    if (
        status not in _CORRECTION_STATUSES
        or (status == "corrected" and not corrected_claim)
        or (status != "corrected" and corrected_claim)
    ):
        status = "failed"
        issues = [*issues, "correction_response_invalid"]
        corrected_claim = ""
    return (
        VisualClaimCorrectionAttempt(
            schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
            attempt=attempt,
            claim=corrected_claim,
            status=status,
            issues=issues,
            request_id=request_id,
            model=model,
        ),
        corrected_claim if status == "corrected" else "",
    )


def _verification_attempt(
    *,
    attempt: int,
    corrected_claim: str,
    claim: Mapping[str, Any],
    request: VisualClaimEvaluationRequest,
    image_paths: list[str],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    bundle: Any,
    inspected_physical_pages: list[int],
    recovery_candidates: list[dict[str, Any]],
    source_reading: Mapping[str, Any] | None,
) -> VisualClaimVerificationAttempt:
    original_physical_pages = _physical_pages(claim)
    source_payload: dict[str, Any] = {
        "source_identity": request.source_identity,
        "physical_page": (
            _physical_page(claim)
            or (inspected_physical_pages[0] if inspected_physical_pages else None)
        ),
        "physical_pages": original_physical_pages,
        "original_physical_pages": original_physical_pages,
        "inspected_physical_pages": inspected_physical_pages,
        "recovered_physical_pages": [
            page
            for page in inspected_physical_pages
            if page not in original_physical_pages
        ],
        "evidence_ids": _evidence_ids(claim),
        "evidence_spans": _prompt_evidence_spans(claim),
        "evidence_span_text_is_unverified": True,
        "replacement_policy": (
            _text(claim.get("_visual_replacement_policy"))
            or "strict_original_direction"
        ),
        "recovery_sources": _recovery_prompt_sources(recovery_candidates),
        "image_page_map": _image_page_map(inspected_physical_pages),
    }
    if source_reading is not None:
        source_payload["independent_source_reading"] = source_reading
    rendered = dependencies.render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=bundle.prompt_set.user,
            variables={
                "source_json": json.dumps(
                    source_payload, ensure_ascii=False, sort_keys=True
                ),
                "original_claim": _text(claim.get("text") or claim.get("claim")),
                "corrected_claim": corrected_claim,
                "image_page_map": _image_page_map_text(inspected_physical_pages),
            },
        ),
        ctx,
    )
    model_request = _request(
        bundle=bundle,
        settings=settings,
        image_paths=image_paths,
        report_name=request.report_name,
        user_prompt=rendered.text,
        namespace=VERIFICATION_NAMESPACE,
        run_budget=dependencies.run_budget,
    )
    try:
        response = dependencies.openai_chat_json_with_images(model_request, ctx)
        payload = _response_json(response)
        request_id, model = _response_metadata(response, model_request)
    except Exception as error:
        return VisualClaimVerificationAttempt(
            schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
            attempt=attempt,
            outcome="rejected",
            diagnostics=_provider_error_details("verification_provider_error", error),
            model=model_request.model,
        )
    if payload is None:
        return VisualClaimVerificationAttempt(
            schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
            attempt=attempt,
            outcome="rejected",
            diagnostics=[
                "verification_response_invalid",
                "verification_response_malformed",
            ],
            request_id=request_id,
            model=model,
        )
    diagnostics: list[str] | None
    verified_fact: dict[str, Any] = {}
    verified_fact_issues: list[str] = []
    if not isinstance(payload.get("outcome"), str) or not isinstance(
        payload.get("source_truth_notes"), str
    ):
        outcome = "rejected"
        diagnostics = ["verification_response_invalid"]
        if not isinstance(payload.get("outcome"), str):
            diagnostics.append("verification_outcome_missing")
        if not isinstance(payload.get("source_truth_notes"), str):
            diagnostics.append("verification_source_truth_notes_missing")
        notes = ""
        supporting_pages: list[int] = []
        notes_by_page: dict[str, str] = {}
    else:
        outcome = _text(payload.get("outcome")).lower()
        diagnostics = _strict_string_list(payload, "diagnostics")
        notes = _text(payload.get("source_truth_notes"))
        supporting_pages, notes_by_page, support_diagnostics = _supporting_page_notes(
            payload, inspected_physical_pages, require_support=outcome == "verified"
        )
        diagnostics = (
            [*diagnostics, *support_diagnostics] if diagnostics is not None else None
        )
        verified_fact, verified_fact_issues = _normalise_verified_fact_payload(payload)
        if not verified_fact and not verified_fact_issues:
            # A terminal visual verification is only authoritative when it
            # carries the complete source-established fact that downstream
            # admission will project.  Page notes alone are not a factual
            # binding, even when the final claim is unchanged.
            verified_fact_issues.append("verification_verified_fact_missing")
        raw_fact_pages = (
            payload.get("verified_fact", {}).get("supporting_physical_pages")
            if isinstance(payload.get("verified_fact"), Mapping)
            else None
        )
        if (
            verified_fact
            and isinstance(raw_fact_pages, list)
            and raw_fact_pages != supporting_pages
        ):
            verified_fact_issues.append("verification_verified_fact_pages_conflict")
    if diagnostics is None:
        outcome = "rejected"
        diagnostics = [
            "verification_response_invalid",
            "verification_diagnostics_invalid",
        ]
    if outcome not in _VERIFICATION_OUTCOMES:
        outcome = "rejected"
        diagnostics = [*diagnostics, "verification_response_invalid"]
    elif outcome == "verified":
        quality_issues: list[str] = []
        assessment = payload.get("source_reading_assessment")
        reading_digest = sha256_json(source_reading)
        bound_assessment = (
            {**dict(assessment), "source_reading_digest": reading_digest}
            if isinstance(assessment, Mapping)
            else {}
        )
        if source_reading is not None and not source_assessment_matches_binding(
            bound_assessment, supporting_pages, reading_digest
        ):
            quality_issues.append("verification_source_reading_assessment_invalid")
        if not notes.strip():
            quality_issues.append("verification_explanation_missing")
        elif not _source_truth_notes_present(notes):
            quality_issues.append("verification_explanation_insubstantial")
        if not supporting_pages:
            quality_issues.append("verification_supporting_pages_invalid")
        if any(
            diagnostic
            in {
                "verification_source_truth_notes_by_page_invalid",
                "verification_source_truth_notes_by_page_incomplete",
            }
            for diagnostic in diagnostics
        ):
            quality_issues.append("verification_source_truth_notes_by_page_invalid")
        quality_issues.extend(verified_fact_issues)
        if quality_issues:
            outcome = "rejected"
            diagnostics = [*diagnostics, *quality_issues]
    elif outcome in {"rejected", "unresolved"} and not diagnostics:
        outcome = "rejected"
        diagnostics = ["verification_diagnostics_missing"]
    if outcome != "verified":
        supporting_pages = []
        notes_by_page = {}
        verified_fact = {}
    assessment_result = (
        {
            **dict(payload["source_reading_assessment"]),
            "source_reading_digest": sha256_json(source_reading),
        }
        if outcome == "verified" and source_reading is not None
        else {}
    )
    return VisualClaimVerificationAttempt(
        schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
        attempt=attempt,
        outcome=outcome,
        diagnostics=diagnostics,
        source_truth_notes=notes,
        supporting_physical_pages=supporting_pages,
        source_truth_notes_by_page=notes_by_page,
        verified_fact=verified_fact,
        request_id=request_id,
        model=model,
        source_reading_assessment=assessment_result,
    )


def _source_comparison_attempt(
    *,
    source_reading: Mapping[str, Any],
    corrected_claim: str,
    verified_fact: Mapping[str, Any],
    supporting_pages: list[int],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    bundle: Any,
    report_name: str,
) -> tuple[dict[str, Any], str]:
    if dependencies.openai_chat_json is None:
        raise AppError(
            code="source_comparison_client_missing",
            message="Independent source comparison client is unavailable",
            retryable=False,
        )
    reading_digest = sha256_json(source_reading)
    fact_content = visual_fact_comparison_content(verified_fact)
    comparison_input = {
        "source_reading": source_reading,
        "source_reading_digest": reading_digest,
        "supporting_physical_pages": supporting_pages,
    }
    rendered = dependencies.render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=bundle.prompt_set.user,
            variables={
                "source_reading_json": json.dumps(
                    comparison_input, ensure_ascii=False, sort_keys=True
                ),
                "corrected_claim": corrected_claim,
                "verified_fact_json": json.dumps(
                    fact_content, ensure_ascii=False, sort_keys=True
                ),
            },
        ),
        ctx,
    )
    model_request = OpenAIJSONPromptRequest(
        schema_version="1.0",
        system_prompt=bundle.system_prompt,
        user_prompt=rendered.text,
        model=bundle.resolved_model,
        temperature=bundle.effective_temperature,
        api_key=_text(getattr(settings, "openai_api_key", "")),
        reasoning_effort=bundle.effective_reasoning_effort,
        seed=bundle.effective_seed,
        timeout_seconds=bundle.effective_timeout_seconds,
        max_output_tokens=bundle.effective_max_output_tokens,
        cost_ledger_path=_text(
            getattr(settings, "cost_ledger_path", "./out/cost-ledger.jsonl")
        ),
        cost_daily_path=_text(
            getattr(settings, "cost_daily_path", "./out/cost-daily.json")
        ),
        model_pricing=getattr(settings, "model_pricing", {}) or {},
        response_cache_enabled=False,
        report_name=report_name,
        prompt_namespace=SOURCE_COMPARISON_NAMESPACE,
        prompt_hash=bundle.prompt_content_hash,
        run_budget=dependencies.run_budget,
        usage_db_path=_text(
            getattr(settings, "usage_db_path", "./state/llm_usage.sqlite")
        ),
        context_compaction_policy=LLMContextCompactionPolicy(
            schema_version="1.0", enabled=False
        ),
    )
    response = dependencies.openai_chat_json(model_request, ctx)
    incomplete_reason = (
        response.get("incomplete_reason")
        if isinstance(response, Mapping)
        else getattr(response, "incomplete_reason", "")
    )
    if incomplete_reason in {"length", "max_output_tokens"}:
        raise AppError(
            code="source_comparison_output_incomplete",
            message="Independent source comparison exceeded its output limit",
            retryable=True,
        )
    payload = _response_json(response)
    request_id, model = _response_metadata(response, model_request)
    outcome = payload.get("outcome") if isinstance(payload, Mapping) else None
    consistency = (
        payload.get("source_consistency") if isinstance(payload, Mapping) else None
    )
    consistency_outcome = (
        consistency.get("outcome") if isinstance(consistency, Mapping) else None
    )
    if isinstance(outcome, str) and outcome in {"contradicted", "unresolved"}:
        status = outcome
    elif outcome == "supported" and consistency_outcome in {"conflict", "uncertain"}:
        status = "unresolved"
    elif (
        isinstance(payload, Mapping)
        and source_assessment_matches_binding(payload, supporting_pages, reading_digest)
        and source_comparison_consistency_is_clear(payload)
    ):
        status = "supported"
    else:
        status = "invalid"
    LOGGER.info(
        log_event(
            ctx,
            role="generator",
            event="source_comparison_result",
            module=LOGGER.name,
            fields={"outcome": status, "request_id": request_id, "model": model},
        )
    )
    if status != "supported":
        return (
            dict(payload)
            if status in {"unresolved", "contradicted"} and payload
            else {}
        ), (
            f"source_comparison_{status}"
            if status != "invalid"
            else "source_comparison_response_invalid"
        )
    assert isinstance(payload, Mapping)
    return (
        {
            **dict(payload),
            "claim_digest": sha256_json(corrected_claim),
            "fact_content_digest": sha256_json(fact_content),
            "request_id": request_id,
            "model": model,
        },
        "",
    )


def _evaluate_claim(
    *,
    claim: Mapping[str, Any],
    request: VisualClaimEvaluationRequest,
    image_paths: list[str],
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies,
    correction_bundle: Any,
    verification_bundle: Any,
    blind_verification_bundle: Any,
    source_reading_bundle: Any,
    source_comparison_bundle: Any,
    inspected_physical_pages: list[int],
    recovery_candidates: list[dict[str, Any]],
) -> VisualClaimEvaluationResult:
    original_physical_page = _physical_page(claim)
    physical_page = original_physical_page or (
        inspected_physical_pages[0] if inspected_physical_pages else None
    )
    if not _candidate_id(claim):
        return _record_result(
            claim=claim,
            request=request,
            physical_page=physical_page or 0,
            outcome="skipped",
            failure_reason="candidate_id_missing",
            inspected_physical_pages=inspected_physical_pages,
            recovered_physical_pages=[
                page
                for page in inspected_physical_pages
                if page not in _physical_pages(claim)
            ],
            recovery_reason=_text(recovery_candidates[0].get("reason"))
            if recovery_candidates
            else "",
            source_binding_status=(
                "provisional_recovered" if recovery_candidates else "retained"
            ),
        )
    if physical_page is None:
        return _record_result(
            claim=claim,
            request=request,
            physical_page=0,
            outcome="skipped",
            failure_reason="physical_page_missing",
            inspected_physical_pages=inspected_physical_pages,
        )
    original_claim = _text(claim.get("text") or claim.get("claim"))
    if not original_claim:
        return _record_result(
            claim=claim,
            request=request,
            physical_page=physical_page,
            outcome="skipped",
            failure_reason="claim_text_missing",
            inspected_physical_pages=inspected_physical_pages,
        )
    try:
        source_reading = _source_reading_attempt(
            request=request,
            image_paths=image_paths,
            inspected_physical_pages=inspected_physical_pages,
            settings=settings,
            ctx=child_context(ctx, task_id=f"{ctx.task_id}:source_reading"),
            dependencies=dependencies,
            bundle=source_reading_bundle,
        )
    except AppError as error:
        if error.retryable:
            raise
        return _record_result(
            claim=claim,
            request=request,
            physical_page=physical_page,
            outcome="unresolved",
            failure_reason=f"source_reading_provider_error:{error.code}",
            inspected_physical_pages=inspected_physical_pages,
        )
    if not source_reading:
        return _record_result(
            claim=claim,
            request=request,
            physical_page=physical_page,
            outcome="unresolved",
            failure_reason="source_reading_unresolved",
            inspected_physical_pages=inspected_physical_pages,
        )
    correction_attempts: list[VisualClaimCorrectionAttempt] = []
    verification_attempts: list[VisualClaimVerificationAttempt] = []
    retry_feedback: list[str] = []
    for correction_number in (1, 2):
        correction_ctx = child_context(
            ctx,
            task_id=f"{ctx.task_id}:correction:{_candidate_id(claim)}:{correction_number}",
        )
        correction, corrected_claim = _correction_attempt(
            attempt=correction_number,
            claim=claim,
            request=request,
            image_paths=image_paths,
            settings=settings,
            ctx=correction_ctx,
            dependencies=dependencies,
            bundle=correction_bundle,
            retry_feedback=retry_feedback,
            inspected_physical_pages=inspected_physical_pages,
            recovery_candidates=recovery_candidates,
        )
        correction_attempts.append(correction)
        if not corrected_claim:
            if _attempt_is_non_retryable(correction.issues):
                return _record_result(
                    claim=claim,
                    request=request,
                    physical_page=physical_page,
                    outcome="unresolved",
                    failure_reason="correction_non_retryable",
                    correction_attempts=correction_attempts,
                    verification_attempts=verification_attempts,
                    inspected_physical_pages=inspected_physical_pages,
                    recovered_physical_pages=[
                        page
                        for page in inspected_physical_pages
                        if page not in _physical_pages(claim)
                    ],
                    recovery_reason=_text(recovery_candidates[0].get("reason"))
                    if recovery_candidates
                    else "",
                    source_binding_status=(
                        "provisional_recovered" if recovery_candidates else "retained"
                    ),
                )
            if correction_number == 1:
                retry_feedback = correction.issues
                continue
            return _record_result(
                claim=claim,
                request=request,
                physical_page=physical_page,
                outcome="unresolved",
                failure_reason="correction_unresolved",
                correction_attempts=correction_attempts,
                verification_attempts=verification_attempts,
                inspected_physical_pages=inspected_physical_pages,
                recovered_physical_pages=[
                    page
                    for page in inspected_physical_pages
                    if page not in _physical_pages(claim)
                ],
                recovery_reason=_text(recovery_candidates[0].get("reason"))
                if recovery_candidates
                else "",
                source_binding_status=(
                    "provisional_recovered" if recovery_candidates else "retained"
                ),
            )
        verification_ctx = child_context(
            ctx,
            task_id=f"{ctx.task_id}:verification:{_candidate_id(claim)}:{correction_number}",
        )
        verification = _verification_attempt(
            attempt=correction_number,
            corrected_claim=corrected_claim,
            claim=claim,
            request=request,
            image_paths=image_paths,
            settings=settings,
            ctx=verification_ctx,
            dependencies=dependencies,
            bundle=blind_verification_bundle,
            inspected_physical_pages=inspected_physical_pages,
            recovery_candidates=recovery_candidates,
            source_reading=None,
        )
        verification_attempts.append(verification)
        if verification.outcome == "verified":
            reading_assessment = _verification_attempt(
                attempt=correction_number,
                corrected_claim=corrected_claim,
                claim=claim,
                request=request,
                image_paths=image_paths,
                settings=settings,
                ctx=child_context(
                    verification_ctx,
                    task_id=f"{verification_ctx.task_id}:source_assessment",
                ),
                dependencies=dependencies,
                bundle=verification_bundle,
                inspected_physical_pages=inspected_physical_pages,
                recovery_candidates=recovery_candidates,
                source_reading=source_reading,
            )
            blind_pages = set(verification.supporting_physical_pages)
            assessment_pages = set(reading_assessment.supporting_physical_pages)
            if reading_assessment.outcome != "verified" or not (
                blind_pages.issubset(assessment_pages)
                or assessment_pages.issubset(blind_pages)
            ):
                verification = replace(
                    reading_assessment,
                    outcome="rejected",
                    diagnostics=[
                        *reading_assessment.diagnostics,
                        "source_reading_visual_assessment_failed",
                    ],
                )
                verification_attempts[-1] = verification
                if _attempt_is_non_retryable(verification.diagnostics):
                    return _record_result(
                        claim=claim,
                        request=request,
                        physical_page=physical_page,
                        outcome="unresolved",
                        failure_reason="verification_non_retryable",
                        correction_attempts=correction_attempts,
                        verification_attempts=verification_attempts,
                        inspected_physical_pages=inspected_physical_pages,
                    )
                retry_feedback = [
                    f"Previous corrected claim (unverified): {corrected_claim}",
                    *verification.diagnostics,
                    "Verifier source notes (unverified): "
                    f"{verification.source_truth_notes}",
                ]
                continue
            try:
                comparison, comparison_failure = _source_comparison_attempt(
                    source_reading=source_reading,
                    corrected_claim=corrected_claim,
                    verified_fact=verification.verified_fact,
                    supporting_pages=verification.supporting_physical_pages,
                    settings=settings,
                    ctx=child_context(ctx, task_id=f"{ctx.task_id}:source_comparison"),
                    dependencies=dependencies,
                    bundle=source_comparison_bundle,
                    report_name=request.report_name,
                )
            except AppError as error:
                if error.retryable:
                    raise
                return _record_result(
                    claim=claim,
                    request=request,
                    physical_page=physical_page,
                    outcome="unresolved",
                    failure_reason=f"source_comparison_provider_error:{error.code}",
                    correction_attempts=correction_attempts,
                    verification_attempts=verification_attempts,
                    inspected_physical_pages=inspected_physical_pages,
                )
            if comparison_failure:
                if (
                    correction_number == 1
                    and comparison_failure
                    in {
                        "source_comparison_unresolved",
                        "source_comparison_contradicted",
                    }
                    and _text(comparison.get("explanation"))
                ):
                    retry_feedback = [
                        f"Previous corrected claim (unverified): {corrected_claim}",
                        "Independent source comparison (unverified): "
                        f"{_text(comparison.get('explanation'))}",
                    ]
                    continue
                return _record_result(
                    claim=claim,
                    request=request,
                    physical_page=physical_page,
                    outcome="unresolved",
                    failure_reason=comparison_failure,
                    correction_attempts=correction_attempts,
                    verification_attempts=verification_attempts,
                    inspected_physical_pages=inspected_physical_pages,
                )
            return _record_result(
                claim=claim,
                request=request,
                physical_page=physical_page,
                outcome="verified"
                if correction_number == 1
                else "verified_after_retry",
                final_claim=corrected_claim,
                correction_attempts=correction_attempts,
                verification_attempts=verification_attempts,
                inspected_physical_pages=inspected_physical_pages,
                recovered_physical_pages=[
                    page
                    for page in inspected_physical_pages
                    if page not in _physical_pages(claim)
                ],
                supporting_physical_pages=verification.supporting_physical_pages,
                source_truth_notes_by_page=verification.source_truth_notes_by_page,
                verified_fact=verification.verified_fact,
                source_reading=source_reading,
                source_reading_assessment={
                    **reading_assessment.source_reading_assessment,
                    "request_id": reading_assessment.request_id,
                    "model": reading_assessment.model,
                },
                source_reading_comparison=comparison,
                recovery_reason=_text(recovery_candidates[0].get("reason"))
                if recovery_candidates
                else "",
                source_binding_status=(
                    "provisional_recovered" if recovery_candidates else "retained"
                ),
            )
        if _attempt_is_non_retryable(verification.diagnostics):
            return _record_result(
                claim=claim,
                request=request,
                physical_page=physical_page,
                outcome="unresolved",
                failure_reason="verification_non_retryable",
                correction_attempts=correction_attempts,
                verification_attempts=verification_attempts,
                inspected_physical_pages=inspected_physical_pages,
                recovered_physical_pages=[
                    page
                    for page in inspected_physical_pages
                    if page not in _physical_pages(claim)
                ],
                recovery_reason=_text(recovery_candidates[0].get("reason"))
                if recovery_candidates
                else "",
                source_binding_status=(
                    "provisional_recovered" if recovery_candidates else "retained"
                ),
            )
        retry_feedback = [
            f"Previous corrected claim (unverified): {corrected_claim}",
            *verification.diagnostics,
            f"Verifier source notes (unverified): {verification.source_truth_notes}",
        ]
    return _record_result(
        claim=claim,
        request=request,
        physical_page=physical_page,
        outcome="failed_verification",
        failure_reason="verification_failed_twice",
        correction_attempts=correction_attempts,
        verification_attempts=verification_attempts,
        inspected_physical_pages=inspected_physical_pages,
        recovered_physical_pages=[
            page
            for page in inspected_physical_pages
            if page not in _physical_pages(claim)
        ],
        recovery_reason=_text(recovery_candidates[0].get("reason"))
        if recovery_candidates
        else "",
        source_binding_status=(
            "provisional_recovered" if recovery_candidates else "retained"
        ),
    )


def evaluate_shortlisted_claims(
    *,
    request: VisualClaimEvaluationRequest,
    settings: Any,
    ctx: RunContext,
    dependencies: VerifiedClaimsVisualDependencies | None = None,
    run_budget: RunBudget | None = None,
) -> VisualClaimEvaluationResponse:
    """Evaluate shortlisted claims in shadow mode without mutating the source artifact.

    The returned assessment is intentionally separate from the retained artifact.
    """

    if request.shadow_mode is not True:
        raise AppError(
            code="verified_claims_shadow_mode_required",
            message="Visual verified-claims evaluation is shadow-mode only",
            retryable=False,
        )
    dependencies = dependencies or VerifiedClaimsVisualDependencies.default()
    dependencies = replace(dependencies, run_budget=run_budget)
    evaluation_ctx = child_context(ctx, task_id=f"{ctx.task_id}:verified_claims_visual")
    _verify_source_pdf_identity(
        request=request,
        ctx=evaluation_ctx,
        dependencies=dependencies,
    )
    correction_bundle = _bundle(
        namespace=CORRECTION_NAMESPACE,
        variables={
            "claim_json": "",
            "attempt": 1,
            "retry_feedback": "[]",
            "image_page_map": "",
        },
        settings=settings,
        ctx=evaluation_ctx,
        dependencies=dependencies,
    )
    source_reading_bundle = _bundle(
        namespace=SOURCE_READING_NAMESPACE,
        variables={"image_page_map": ""},
        settings=settings,
        ctx=evaluation_ctx,
        dependencies=dependencies,
    )
    source_comparison_bundle = _bundle(
        namespace=SOURCE_COMPARISON_NAMESPACE,
        variables={
            "source_reading_json": "{}",
            "corrected_claim": "",
            "verified_fact_json": "{}",
        },
        settings=settings,
        ctx=evaluation_ctx,
        dependencies=dependencies,
    )
    verification_bundle = _bundle(
        namespace=VERIFICATION_NAMESPACE,
        variables={
            "source_json": "{}",
            "corrected_claim": "",
            "image_page_map": "",
        },
        settings=settings,
        ctx=evaluation_ctx,
        dependencies=dependencies,
    )
    blind_verification_bundle = _bundle(
        namespace=VERIFICATION_NAMESPACE,
        variables={"source_json": "{}", "corrected_claim": "", "image_page_map": ""},
        settings=settings,
        ctx=evaluation_ctx,
        dependencies=dependencies,
        system_variables={"assess_source_reading": False},
    )
    rendered_pages: dict[int, str] = {}
    results: list[VisualClaimEvaluationResult] = []
    for index, raw_claim in enumerate(request.claims):
        claim = raw_claim if isinstance(raw_claim, Mapping) else {}
        physical_pages = _physical_pages(claim)
        recovery_candidates = _recovery_candidates(request, claim)
        raw_recovered_pages = [
            _positive_int(item.get("physical_page") or item.get("page"))
            for item in recovery_candidates
        ]
        recovered_pages = _unique_positive_pages(raw_recovered_pages)
        inspected_physical_pages = list(
            dict.fromkeys([*physical_pages, *recovered_pages])
        )
        physical_page = (
            inspected_physical_pages[0] if inspected_physical_pages else None
        )
        if not inspected_physical_pages:
            results.append(
                _record_result(
                    claim=claim,
                    request=request,
                    physical_page=0,
                    outcome="skipped",
                    failure_reason="physical_page_missing",
                )
            )
            continue
        binding_conflict = _binding_conflict_reason(claim, request.source_identity)
        if binding_conflict:
            results.append(
                _record_result(
                    claim=claim,
                    request=request,
                    physical_page=physical_page or 0,
                    outcome="skipped",
                    failure_reason="source_binding_conflict",
                )
            )
            continue
        missing_page = False
        render_failure_reason = "page_render_failed"
        for page in inspected_physical_pages:
            if page in rendered_pages:
                continue
            render_ctx = child_context(
                evaluation_ctx, task_id=f"{evaluation_ctx.task_id}:render:{page}"
            )
            try:
                render_response = dependencies.render_page_for_crop_refine(
                    CropRefinePageRenderRequest(
                        schema_version="1.1",
                        pdf_path=request.pdf_path,
                        out_dir=request.output_dir,
                        report_name=request.report_name,
                        page=page - 1,
                        dpi=request.dpi,
                    ),
                    render_ctx,
                )
                image_path = _rendered_image_path(render_response, request.output_dir)
            except AppError as error:
                if error.retryable:
                    raise
                render_failure_reason = f"page_render_failed:{error.code}"
                image_path = ""
            except Exception as error:
                render_failure_reason = f"page_render_failed:{type(error).__name__}"
                image_path = ""
            if not image_path:
                missing_page = True
                break
            rendered_pages[page] = image_path
        if missing_page:
            results.append(
                _record_result(
                    claim=claim,
                    request=request,
                    physical_page=physical_page or 0,
                    outcome="skipped",
                    failure_reason=render_failure_reason,
                    inspected_physical_pages=[],
                    recovered_physical_pages=[],
                    recovery_reason=_text(recovery_candidates[0].get("reason"))
                    if recovery_candidates
                    else "",
                    source_binding_status=(
                        "provisional_recovered" if recovery_candidates else "retained"
                    ),
                )
            )
            continue
        image_paths = [rendered_pages[page] for page in inspected_physical_pages]
        claim_ctx = child_context(
            evaluation_ctx, task_id=f"{evaluation_ctx.task_id}:claim:{index}"
        )
        results.append(
            _evaluate_claim(
                claim=claim,
                request=request,
                image_paths=image_paths,
                settings=settings,
                ctx=claim_ctx,
                dependencies=dependencies,
                correction_bundle=correction_bundle,
                verification_bundle=verification_bundle,
                blind_verification_bundle=blind_verification_bundle,
                source_reading_bundle=source_reading_bundle,
                source_comparison_bundle=source_comparison_bundle,
                inspected_physical_pages=inspected_physical_pages,
                recovery_candidates=recovery_candidates,
            )
        )
    LOGGER.info(
        log_event(
            evaluation_ctx,
            role="generator",
            event="verified_claims_visual_shadow_complete",
            module=LOGGER.name,
            fields={
                "claim_count": len(results),
                "rendered_page_count": len(rendered_pages),
                "verified_count": sum(
                    item.outcome in {"verified", "verified_after_retry"}
                    for item in results
                ),
                "failed_verification_count": sum(
                    item.outcome == "failed_verification" for item in results
                ),
                "shadow_mode": True,
            },
        )
    )
    return VisualClaimEvaluationResponse(
        schema_version=VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION,
        shadow_mode=True,
        claims=results,
        candidate_roster_digest=(
            str(getattr(request, "candidate_roster_digest", "") or "").strip()
            or candidate_roster_digest(request.claims)
        ),
        rendered_pages=rendered_pages,
    )


__all__ = [
    "CORRECTION_NAMESPACE",
    "VERIFICATION_NAMESPACE",
    "VerifiedClaimsVisualDependencies",
    "evaluate_shortlisted_claims",
]
