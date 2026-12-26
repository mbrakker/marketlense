"""Versioned contracts for shadow-mode verified-claims evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Sequence

VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION = "1.1"
VERIFIED_FACT_SCHEMA_VERSION = "1.0"
VISUAL_ADMISSION_POLICY_VERSION = "blind-visual-source-comparison-v17"


@dataclass(frozen=True)
class VisualSourceReadingRequest:
    """Original full-page images for a source-bound, provisional visual reading."""

    schema_version: str = field(metadata={"doc": "Reading request schema version."})
    source_identity: str = field(metadata={"doc": "Original PDF SHA-256 identity."})
    report_name: str = field(
        metadata={"doc": "Report identifier for usage attribution."}
    )
    pdf_path: str = field(metadata={"doc": "Original PDF to verify and render."})
    output_dir: str = field(metadata={"doc": "Output root for rendered full pages."})
    physical_pages: List[int] = field(metadata={"doc": "One-based original PDF pages."})
    dpi: int = field(default=180, metadata={"doc": "Full-page render resolution."})
    native_page_text: Dict[str, str] = field(
        default_factory=dict,
        metadata={
            "doc": "Untrusted native extraction hints keyed by requested physical page."
        },
    )
    page_pdf_path: str = field(
        default="", metadata={"doc": "Optional source-derived full-page PDF path."}
    )
    page_pdf_sha256: str = field(
        default="", metadata={"doc": "Expected SHA-256 of the full-page PDF."}
    )


@dataclass(frozen=True)
class VisualSourceReadingResponse:
    """Reading and prompt identity; the reading is not a verified fact."""

    schema_version: str = field(metadata={"doc": "Reading response schema version."})
    source_reading: Dict[str, Any] = field(
        metadata={"doc": "Bound provisional observations, or empty when unresolved."}
    )
    prompt_content_hash: str = field(metadata={"doc": "Canonical prompt content hash."})
    execution_identity: str = field(
        metadata={"doc": "Model and policy execution identity."}
    )
    image_paths: Dict[str, str] = field(
        metadata={"doc": "Rendered full-page paths keyed by physical page."}
    )
    image_sha256: Dict[str, str] = field(
        metadata={"doc": "Rendered image SHA-256 digests keyed by physical page."}
    )
    native_page_text_sha256: Dict[str, str] = field(
        default_factory=dict,
        metadata={"doc": "SHA-256 of each page's untrusted native text hint."},
    )
    page_pdf_path: str = field(
        default="", metadata={"doc": "Source-derived full-page PDF path."}
    )
    page_pdf_sha256: str = field(
        default="", metadata={"doc": "SHA-256 of the source-derived full-page PDF."}
    )


@dataclass(frozen=True)
class VisualSourceInventoryResponse:
    """Provisional per-page visual inventory bound to rendered original pages."""

    schema_version: str = field(metadata={"doc": "Inventory response schema version."})
    source_identity: str = field(metadata={"doc": "Original PDF SHA-256 identity."})
    outcomes: Dict[str, str] = field(metadata={"doc": "Inventory outcome by page."})
    request_id: str = field(
        metadata={"doc": "Provider request identity, when returned."}
    )
    model: str = field(metadata={"doc": "Model used for the inventory."})
    prompt_content_hash: str = field(metadata={"doc": "Prompt content hash."})
    execution_identity: str = field(metadata={"doc": "Model and policy identity."})
    image_paths: Dict[str, str] = field(metadata={"doc": "Rendered path by page."})
    image_sha256: Dict[str, str] = field(
        metadata={"doc": "Rendered image hash by page."}
    )


@dataclass(frozen=True)
class VisualSourceManifest:
    """Complete provisional visual preparation for an original PDF."""

    schema_version: str = field(metadata={"doc": "Visual source manifest version."})
    source_identity: str = field(metadata={"doc": "Original PDF SHA-256 identity."})
    page_count: int = field(metadata={"doc": "Original physical PDF page count."})
    inventories: List[VisualSourceInventoryResponse] = field(
        metadata={"doc": "Complete, source-bound page inventory batches."}
    )
    readings: List[VisualSourceReadingResponse] = field(
        metadata={"doc": "Provisional readings for selected or uncertain pages."}
    )
    render_dpi: int = field(
        default=0,
        metadata={"doc": "Full-page DPI; zero identifies legacy manifests."},
    )


def source_reading_matches_binding(
    reading: Mapping[str, Any], source_identity: str, inspected_pages: Sequence[int]
) -> bool:
    """Check the source and complete physical-page binding of a visual reading."""
    pages = reading.get("pages")
    if (
        reading.get("schema_version") != "1.0"
        or reading.get("source_identity") != source_identity
        or not isinstance(pages, list)
        or len(pages) != len(inspected_pages)
        or not pages
    ):
        return False
    seen: set[int] = set()
    for page in pages:
        if not isinstance(page, Mapping):
            return False
        number = page.get("physical_page")
        observations = page.get("observations")
        uncertainties = page.get("uncertainties")
        if (
            type(number) is not int
            or number not in inspected_pages
            or number in seen
            or not isinstance(observations, list)
            or not observations
            or any(
                not isinstance(item, str) or not item.strip() for item in observations
            )
            or not isinstance(uncertainties, list)
            or any(
                not isinstance(item, str) or not item.strip() for item in uncertainties
            )
        ):
            return False
        seen.add(number)
    return seen == set(inspected_pages)


def source_assessment_matches_binding(
    assessment: Mapping[str, Any],
    supporting_pages: Sequence[int],
    reading_digest: str,
    *,
    inspected_pages: Sequence[int] | None = None,
) -> bool:
    """Bind support to the reading, allowing inspected corroboration when requested."""
    pages = assessment.get("supporting_physical_pages")
    explanation = assessment.get("explanation")
    return bool(
        assessment.get("outcome") == "supported"
        and assessment.get("source_reading_digest") == reading_digest
        and isinstance(explanation, str)
        and explanation.strip()
        and isinstance(pages, list)
        and pages
        and all(type(page) is int for page in pages)
        and len(set(pages)) == len(pages)
        and (
            set(pages) == set(supporting_pages)
            if inspected_pages is None
            else set(supporting_pages).issubset(inspected_pages)
            and set(pages).issubset(inspected_pages)
            and (
                set(supporting_pages).issubset(pages)
                or set(pages).issubset(supporting_pages)
            )
        )
    )


def source_comparison_consistency_is_clear(comparison: Mapping[str, Any]) -> bool:
    """Require the independent comparison to resolve material source conflicts."""
    consistency = comparison.get("source_consistency")
    if not isinstance(consistency, Mapping):
        return False
    explanation = consistency.get("explanation")
    return bool(
        consistency.get("outcome") == "clear"
        and isinstance(explanation, str)
        and explanation.strip()
    )


def visual_fact_comparison_content(fact: Mapping[str, Any]) -> Dict[str, Any]:
    """Return all factual fields that the independent comparison must cover."""
    return {
        "statement": fact.get("statement", ""),
        "metric": fact.get("metric", {}),
        "qualifiers": fact.get("qualifiers", []),
    }


@dataclass(frozen=True)
class VisualClaimEvaluationRequest:
    schema_version: str = field(
        metadata={"doc": "Visual verified-claim evaluation request schema version."}
    )
    pdf_path: str = field(metadata={"doc": "Original source PDF path."})
    output_dir: str = field(metadata={"doc": "Output root for full-page renders."})
    report_name: str = field(metadata={"doc": "Safe report name for render paths."})
    source_identity: str = field(
        metadata={"doc": "Canonical source/PDF identity used for evaluation."}
    )
    claims: List[Dict[str, Any]] = field(
        metadata={"doc": "Shortlisted claims with retained source bindings."}
    )
    candidate_roster_digest: str = field(
        default="",
        metadata={
            "doc": (
                "Digest of the exact candidate roster evaluated; empty only for "
                "legacy direct callers."
            )
        },
    )
    shadow_mode: bool = field(
        default=True,
        metadata={"doc": "Evaluation must not mutate authoritative report artifacts."},
    )
    dpi: int = field(
        default=180,
        metadata={"doc": "Full-page render DPI for visual assessment."},
    )
    recovery_enabled: bool = field(
        default=False,
        metadata={
            "doc": (
                "Whether bounded deterministic recovery candidates may be inspected; "
                "disabled for reference/adversarial fixtures."
            )
        },
    )
    recovery_candidates: Dict[str, List[Dict[str, Any]]] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Provisional page candidates keyed by stable candidate ID; these "
                "never replace the retained evidence binding."
            )
        },
    )
    source_page_text_by_physical_page: Dict[int, str] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Optional deterministic native text keyed by one-based physical "
                "page for source-page attribution checks."
            )
        },
    )


@dataclass(frozen=True)
class VisualClaimCorrectionAttempt:
    schema_version: str = field(
        metadata={"doc": "Correction-attempt record schema version."}
    )
    attempt: int = field(metadata={"doc": "One-based correction attempt number."})
    claim: str = field(metadata={"doc": "Model-produced corrected analytical claim."})
    status: str = field(
        metadata={"doc": "Model status: corrected, unresolved, or failed."}
    )
    issues: List[str] = field(
        default_factory=list,
        metadata={"doc": "Deterministic or model-reported correction issues."},
    )
    request_id: str = field(default="", metadata={"doc": "Provider request ID."})
    model: str = field(default="", metadata={"doc": "Resolved provider model."})


@dataclass(frozen=True)
class VisualClaimVerificationAttempt:
    schema_version: str = field(
        metadata={"doc": "Verification-attempt record schema version."}
    )
    attempt: int = field(metadata={"doc": "One-based verification attempt number."})
    outcome: str = field(
        metadata={"doc": "Verification outcome: verified or rejected."}
    )
    diagnostics: List[str] = field(
        default_factory=list,
        metadata={"doc": "Source-based verification diagnostics."},
    )
    source_truth_notes: str = field(
        default="", metadata={"doc": "Verifier explanation tied to the source page."}
    )
    supporting_physical_pages: List[int] = field(
        default_factory=list,
        metadata={
            "doc": (
                "One-based physical pages independently identified as supporting "
                "the final corrected claim."
            )
        },
    )
    source_truth_notes_by_page: Dict[str, str] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Page-keyed source-grounded explanations for supporting physical pages."
            )
        },
    )
    verified_fact: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Source-established factual statement and structured metric; "
                "empty unless the verification response supplied a valid fact."
            )
        },
    )
    request_id: str = field(default="", metadata={"doc": "Provider request ID."})
    model: str = field(default="", metadata={"doc": "Resolved provider model."})
    source_reading_assessment: Dict[str, Any] = field(
        default_factory=dict,
        metadata={"doc": "Verifier's assessment of the independent source reading."},
    )


@dataclass(frozen=True)
class VisualClaimEvaluationResult:
    schema_version: str = field(
        metadata={"doc": "Per-claim visual evaluation result schema version."}
    )
    candidate_id: str = field(metadata={"doc": "Stable shortlisted candidate ID."})
    original_claim: str = field(
        metadata={"doc": "Original claim supplied for direction."}
    )
    source_identity: str = field(metadata={"doc": "Authoritative source identity."})
    physical_page: int = field(
        metadata={"doc": "One-based physical PDF page used for visual assessment."}
    )
    outcome: str = field(
        metadata={
            "doc": (
                "Terminal outcome: verified, verified_after_retry, "
                "failed_verification, unresolved, or skipped."
            )
        }
    )
    physical_pages: List[int] = field(
        default_factory=list,
        metadata={"doc": "All one-based physical PDF pages supplied to the model."},
    )
    evidence_ids: List[str] = field(
        default_factory=list,
        metadata={"doc": "Copied canonical evidence IDs from the shortlisted claim."},
    )
    evidence_spans: List[Dict[str, Any]] = field(
        default_factory=list,
        metadata={
            "doc": "Copied authoritative evidence spans from the shortlisted claim."
        },
    )
    original_metric_binding: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": "Complete protected metric binding retained from the original claim."
        },
    )
    corrected_evidence_ids: List[str] = field(
        default_factory=list,
        metadata={
            "doc": (
                "Evidence IDs independently bound to the final claim; empty when "
                "the corrected proposition differs from the retained claim."
            )
        },
    )
    corrected_evidence_spans: List[Dict[str, Any]] = field(
        default_factory=list,
        metadata={"doc": "Evidence spans bound to the final corrected proposition."},
    )
    corrected_metric_binding: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": "Protected metric binding for the final claim, when authoritative."
        },
    )
    corrected_source_binding_status: str = field(
        default="unbound",
        metadata={
            "doc": (
                "Final-claim binding state: retained only for an unchanged claim; "
                "otherwise unbound until independently sourced."
            )
        },
    )
    correction_attempts: List[VisualClaimCorrectionAttempt] = field(
        default_factory=list,
        metadata={"doc": "All bounded correction attempts."},
    )
    verification_attempts: List[VisualClaimVerificationAttempt] = field(
        default_factory=list,
        metadata={"doc": "All independent verification attempts."},
    )
    final_claim: str = field(
        default="",
        metadata={"doc": "Verified corrected claim, never unverified output."},
    )
    failure_reason: str = field(
        default="", metadata={"doc": "Terminal reason when the claim is not verified."}
    )
    original_physical_pages: List[int] = field(
        default_factory=list,
        metadata={"doc": "Original retained physical pages and immutable binding."},
    )
    inspected_physical_pages: List[int] = field(
        default_factory=list,
        metadata={"doc": "All physical pages supplied to correction and verification."},
    )
    recovered_physical_pages: List[int] = field(
        default_factory=list,
        metadata={"doc": "Additional provisional pages inspected during recovery."},
    )
    recovery_reason: str = field(
        default="",
        metadata={"doc": "Deterministic reason provisional recovery was attempted."},
    )
    source_binding_status: str = field(
        default="retained",
        metadata={
            "doc": (
                "Binding state: retained, or provisional_recovered; never canonical."
            )
        },
    )
    supporting_physical_pages: List[int] = field(
        default_factory=list,
        metadata={
            "doc": (
                "One-based physical pages independently identified as supporting "
                "the final corrected claim."
            )
        },
    )
    source_truth_notes_by_page: Dict[str, str] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Page-keyed source-grounded explanations for supporting physical pages."
            )
        },
    )
    canonical_approval_status: str = field(
        default="not_approved",
        metadata={
            "doc": (
                "Canonical promotion state; shadow verification never approves a claim."
            )
        },
    )
    verified_fact: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Authoritative visual fact; original candidate fields remain "
                "diagnostic lineage only."
            )
        },
    )
    source_reading: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Claim-blind reading bound to the inspected PDF pages. For multiple "
                "pages, page_requests records the request and model for each page; "
                "the top-level request_id and model refer to the first page."
            )
        },
    )
    source_reading_assessment: Dict[str, Any] = field(
        default_factory=dict,
        metadata={"doc": "Source-reading assessment from the successful verifier."},
    )
    source_reading_comparison: Dict[str, Any] = field(
        default_factory=dict,
        metadata={
            "doc": (
                "Independent semantic comparison bound to the reading and final claim."
            )
        },
    )


@dataclass(frozen=True)
class VisualClaimEvaluationResponse:
    schema_version: str = field(
        metadata={"doc": "Batch visual evaluation response schema version."}
    )
    shadow_mode: bool = field(
        metadata={"doc": "Whether authoritative artifacts were isolated from results."}
    )
    claims: List[VisualClaimEvaluationResult] = field(
        default_factory=list, metadata={"doc": "Per-claim evaluation results."}
    )
    candidate_roster_digest: str = field(
        default="",
        metadata={"doc": "Digest of the exact candidate roster evaluated."},
    )
    rendered_pages: Dict[int, str] = field(
        default_factory=dict,
        metadata={"doc": "Cached full-page render paths keyed by physical page."},
    )


__all__ = [
    "VERIFIED_CLAIMS_VISUAL_SCHEMA_VERSION",
    "VERIFIED_FACT_SCHEMA_VERSION",
    "VisualClaimCorrectionAttempt",
    "VisualClaimEvaluationRequest",
    "VisualClaimEvaluationResponse",
    "VisualClaimEvaluationResult",
    "VisualClaimVerificationAttempt",
]
