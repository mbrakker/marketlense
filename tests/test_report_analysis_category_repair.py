from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.contracts.context_category_fit import (
    CategoryFitCandidate,
    ContextCategoryFitResponse,
)
from src.contracts.semantic_ids import ReportId
from src.contracts.validation import ValidationReport
from src.orchestrators.report_analysis_orchestrator import (
    _abstain_unresolved_category_fits,
    _category_fit_ambiguity_ids,
    _category_fit_reclassification_candidates,
    _category_fit_repair_code,
    _mark_all_rejected_category_fits_as_abstention,
)
from src.utils.errors import AppError
from tests._test_report_analysis_generator._shared import (
    VectorStoreIndexingState,
    _artifacts,
    _deps,
    _fit_response,
    _runtime,
    _selection,
    _source,
    run_report_analysis,
)


def test_category_fit_ambiguity_does_not_replace_a_supported_assignment() -> None:
    """Ambiguity cannot discard an already supported assignment during repair."""
    state = SimpleNamespace(
        fit_response=SimpleNamespace(
            fits=[
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="technology",
                    label="Technology & Innovation",
                    fit_score=0.95,
                    decision="primary",
                    why_fit="Technology is the report's dominant subject.",
                    why_not_fit="",
                    evidence_sections=["Overview"],
                    semantic_rule_status="ambiguous",
                    remediation_signal="topic_semantics_ambiguous",
                ),
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="consumer_behavior",
                    label="Consumer Behavior & Insights",
                    fit_score=0.4,
                    decision="reject",
                    why_fit="",
                    why_not_fit="Consumer evidence is supporting only.",
                    evidence_sections=["Overview"],
                    semantic_rule_status="rejected",
                ),
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="ai_automation",
                    label="AI & Automation",
                    fit_score=0.7,
                    decision="secondary",
                    why_fit="AI is independently central.",
                    why_not_fit="",
                    evidence_sections=["Overview"],
                    semantic_rule_status="supported",
                ),
            ]
        )
    )

    state.category_assignment = SimpleNamespace(categories=["technology"])

    assert _category_fit_ambiguity_ids(state) == ["technology"]
    assert _category_fit_reclassification_candidates(state) == [
        "technology",
        "ai_automation",
    ]
    assert _category_fit_repair_code(state) == ""


def test_high_fit_rejected_ambiguity_is_repaired_before_fail_closed() -> None:
    state = SimpleNamespace(
        fit_response=SimpleNamespace(
            fits=[
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="technology",
                    label="Technology & Innovation",
                    fit_score=0.96,
                    decision="reject",
                    why_fit="The category may be central.",
                    why_not_fit="Deterministic context evidence is incomplete.",
                    evidence_sections=["overview"],
                    semantic_rule_status="ambiguous",
                    remediation_signal="topic_semantics_ambiguous",
                )
            ]
        )
    )

    assert _category_fit_ambiguity_ids(state) == ["technology"]
    assert _category_fit_reclassification_candidates(state) == ["technology"]
    assert _category_fit_repair_code(state) == "category_fit_contradiction"


def test_empty_category_fit_requires_one_targeted_repair() -> None:
    state = SimpleNamespace(
        category_assignment=SimpleNamespace(categories=[]),
        fit_response=SimpleNamespace(fits=[]),
    )

    assert _category_fit_repair_code(state) == "category_fit_empty"


def test_all_rejected_category_fit_is_an_explicit_uncategorized_outcome() -> None:
    state = SimpleNamespace(
        category_assignment=SimpleNamespace(categories=[]),
        fit_response=SimpleNamespace(
            fits=[
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="technology",
                    label="Technology & Innovation",
                    fit_score=0.2,
                    decision="reject",
                    why_fit="",
                    why_not_fit="The report does not cover technology as a topic.",
                    evidence_sections=["Overview"],
                    semantic_rule_status="rejected",
                )
            ]
        ),
    )

    assert _category_fit_repair_code(state) == ""


def test_unevaluated_rejections_require_category_fit_repair() -> None:
    state = SimpleNamespace(
        category_assignment=SimpleNamespace(categories=[]),
        fit_response=SimpleNamespace(
            fits=[
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="business_performance",
                    label="Business Performance & Growth",
                    fit_score=0.24,
                    decision="reject",
                    why_fit="",
                    why_not_fit="The primary subject is dealmaking.",
                    evidence_sections=["overview"],
                    semantic_rule_status="not_evaluated",
                )
            ]
        ),
    )

    assert _category_fit_repair_code(state) == "category_fit_incomplete"


@pytest.mark.parametrize("repair_outcome", ["selected", "abstained", "incomplete"])
def test_incomplete_category_decision_uses_one_bounded_repair(tmp_path, repair_outcome):
    runtime = _runtime(tmp_path)
    source = _source(runtime)
    selection = _selection(runtime, source)
    requests = []

    def fit_categories(request, _ctx):
        requests.append(request)
        if request.repair_attempt and repair_outcome == "selected":
            return _fit_response(report_id=request.context.report_id)
        status = (
            "rejected"
            if request.repair_attempt and repair_outcome == "abstained"
            else "not_evaluated"
        )
        return ContextCategoryFitResponse(
            schema_version="1.0",
            report_id=ReportId(request.context.report_id),
            categories=[],
            category_labels=[],
            fits=[
                CategoryFitCandidate(
                    schema_version="1.0",
                    category_id="business_performance",
                    label="Business Performance & Growth",
                    fit_score=0.24,
                    decision="reject",
                    why_fit="",
                    why_not_fit="The primary subject is dealmaking.",
                    evidence_sections=["overview"],
                    semantic_rule_status=status,
                )
            ],
        )

    deps = _deps(
        fit_report_categories_from_context=fit_categories,
        generate_evidence_packs=lambda **_kwargs: {
            "doc_map": {"title": "Doc Title", "sections": []}
        },
        generate_artifacts=lambda **_kwargs: _artifacts(),
        run_validation=lambda *_args, **_kwargs: ValidationReport(
            schema_version="1.1", status="pass", severity="pass", issues=[]
        ),
    )
    vector = VectorStoreIndexingState(
        vector_store_id="vs_1",
        openai_file_id="file_1",
        vector_store_status="completed",
        indexed_at_utc=None,
        last_error=None,
    )
    if repair_outcome == "incomplete":
        with pytest.raises(AppError) as raised:
            run_report_analysis(runtime, source, selection, vector, deps)
        assert raised.value.code == "category_fit_incomplete"
    else:
        state = run_report_analysis(runtime, source, selection, vector, deps)
        if repair_outcome == "selected":
            assert state.payload.categories == ["cat"]
        else:
            fit = state.evidence_packs["context_category_fit"]["category_fits"][0]
            assert fit["semantic_rule_status"] == "rejected"
            assert fit["remediation_signal"] == "topic_semantics_all_rejected_abstained"
            assert state.payload.categories == []

    assert len(requests) == 2
    assert requests[1].repair_attempt == 1
    assert requests[1].repair_error == "category_fit_incomplete"
    assert '"semantic_rule_status":"not_evaluated"' in requests[1].repair_response


def test_all_rejected_category_fit_gets_auditable_abstention_marker() -> None:
    response = ContextCategoryFitResponse(
        schema_version="1.0",
        report_id=ReportId("report-1"),
        categories=[],
        category_labels=[],
        fits=[
            CategoryFitCandidate(
                schema_version="1.0",
                category_id="payments",
                label="Payments",
                fit_score=0.1,
                decision="reject",
                why_fit="",
                why_not_fit="The report does not cover payments.",
                evidence_sections=["Overview"],
                semantic_rule_status="rejected",
            )
        ],
    )

    resolved = _mark_all_rejected_category_fits_as_abstention(response)

    assert resolved.categories == []
    assert resolved.fits[0].decision == "reject"
    assert resolved.fits[0].semantic_rule_status == "rejected"
    assert (
        resolved.fits[0].remediation_signal == "topic_semantics_all_rejected_abstained"
    )


def test_all_rejected_category_fit_without_rejection_reason_is_not_audited() -> None:
    response = ContextCategoryFitResponse(
        schema_version="1.0",
        report_id=ReportId("report-1"),
        categories=[],
        category_labels=[],
        fits=[
            CategoryFitCandidate(
                schema_version="1.0",
                category_id="payments",
                label="Payments",
                fit_score=0.1,
                decision="reject",
                why_fit="",
                why_not_fit="",
                evidence_sections=["Overview"],
                semantic_rule_status="rejected",
            )
        ],
    )

    resolved = _mark_all_rejected_category_fits_as_abstention(response)

    assert resolved.fits[0].remediation_signal == ""
    state = SimpleNamespace(
        category_assignment=SimpleNamespace(categories=[]), fit_response=response
    )
    assert _category_fit_repair_code(state) == "category_fit_incomplete"


def test_unresolved_category_repair_abstains_without_inventing_a_category() -> None:
    response = ContextCategoryFitResponse(
        schema_version="1.0",
        report_id=ReportId("report-1"),
        categories=[],
        category_labels=[],
        fits=[
            CategoryFitCandidate(
                schema_version="1.0",
                category_id="technology",
                label="Technology & Innovation",
                fit_score=0.96,
                decision="reject",
                why_fit="The report may be about technology.",
                why_not_fit="",
                evidence_sections=["Overview"],
                semantic_rule_status="ambiguous",
                remediation_signal="topic_semantics_ambiguous",
            )
        ],
    )

    resolved = _abstain_unresolved_category_fits(response)

    assert resolved.categories == []
    assert resolved.category_labels == []
    fit = resolved.fits[0]
    assert fit.decision == "reject"
    assert fit.semantic_rule_status == "rejected"
    assert fit.remediation_signal == "topic_semantics_unresolved_abstained"
    assert fit.why_not_fit
