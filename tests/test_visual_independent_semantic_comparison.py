from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from src.contracts.run_budget import RunBudget
from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
    evaluate_shortlisted_claims,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from tests._test_verified_claims_visual_generator.cases_01_visual import (
    _claim,
    _ctx,
    _request,
    _settings,
)


@dataclass(frozen=True)
class ComparisonDependencies(VerifiedClaimsVisualDependencies):
    # The future evaluator must inject the canonical text-only service here.
    openai_chat_json: Callable[..., Any] | None = None


SOURCE_TEXT = "Among surveyed firms, 62% increased investment and 38% decreased it."
REVERSED_CLAIM = "Most surveyed firms decreased investment."
INTERPRETATION = (
    "Investment expansion was more common than retrenchment among surveyed firms."
)
ORIGINAL = "ORIGINAL CANDIDATE PRIVATE SENTINEL"


def _run(
    tmp_path,
    claim_text,
    verdict,
    *,
    run_budget=None,
    blind_reject=False,
    pages=None,
    invalid_page=False,
    corrected_claims=None,
    comparison_outcomes=None,
    assessment_pages=None,
    blind_pages=None,
    consistency=None,
):
    candidate = _claim("candidate", ORIGINAL)
    if pages is not None:
        candidate["pages"] = pages
    request = _request(tmp_path, [candidate])
    reading = {
        "schema_version": "1.0",
        "source_identity": request.source_identity,
        "request_id": "reading-id",
        "model": "gpt-6-luna",
        "pages": [
            {
                "physical_page": page,
                "observations": [SOURCE_TEXT if page == 5 else "Second page context."],
                "uncertainties": [],
            }
            for page in (pages or [5])
        ],
    }
    if len(pages or []) > 1:
        reading["request_id"] = f"reading-id-{pages[0]}"
        reading["page_requests"] = [
            {
                "physical_page": page,
                "request_id": f"reading-id-{page}",
                "model": "gpt-6-luna",
            }
            for page in pages
        ]
    calls = []
    current_claim = claim_text

    def render_page(render_request, _ctx):
        return SimpleNamespace(image_path=f"report/page-{render_request.page}.png")

    def image_model(model_request, _ctx):
        nonlocal current_claim
        calls.append(("image", model_request))
        namespace = model_request.prompt_namespace
        if namespace.endswith("visual_source_reading"):
            inspected = {
                int(path.rsplit("page-", 1)[1].split(".", 1)[0]) + 1
                for path in model_request.image_paths
            }
            payload = {
                "status": "read",
                "pages": [
                    page
                    for page in reading["pages"]
                    if page["physical_page"] in inspected
                ],
            }
            if invalid_page and inspected == {6}:
                payload["pages"] = [reading["pages"][0]]
            request_id = (
                f"reading-id-{next(iter(inspected))}"
                if len(pages or []) > 1 and len(inspected) == 1
                else "reading-id"
            )
        elif namespace.endswith("visual_claim_correction"):
            correction_index = (
                sum(
                    1
                    for kind, call in calls
                    if kind == "image"
                    and call.prompt_namespace.endswith("visual_claim_correction")
                )
                - 1
            )
            current_claim = (
                corrected_claims[min(correction_index, len(corrected_claims) - 1)]
                if corrected_claims
                else claim_text
            )
            payload = {"status": "corrected", "claim": current_claim, "issues": []}
            request_id = "correction-id"
        elif namespace.endswith("visual_claim_verification"):
            support_pages = (
                assessment_pages
                if assessment_pages is not None
                and "independent_source_reading" in model_request.user_prompt
                else (blind_pages or [5])
            )
            payload = {
                "outcome": "verified",
                "diagnostics": [],
                "source_truth_notes": (
                    "The complete source page supports the corrected claim for the "
                    "surveyed firms and the stated investment direction."
                ),
                "supporting_physical_pages": support_pages,
                "source_truth_notes_by_page": {
                    str(page): (
                        "The complete source page supports the corrected claim for "
                        "the surveyed firms and the stated investment direction."
                    )
                    for page in support_pages
                },
                "verified_fact": {
                    "statement": current_claim,
                    "metric": {"methodology": {"scope": "FACT METHOD SENTINEL"}},
                    "qualifiers": ["FACT QUALIFIER SENTINEL"],
                },
                "source_reading_assessment": {
                    "outcome": "supported",
                    "supporting_physical_pages": support_pages,
                    "explanation": "The visual verifier accepted it.",
                },
            }
            request_id = "verifier-id"
            if (
                blind_reject
                and "independent_source_reading" not in model_request.user_prompt
            ):
                payload = {
                    "outcome": "rejected",
                    "diagnostics": ["source chart contradicts the claim"],
                    "source_truth_notes": "The chart contradicts the proposed mapping.",
                    "supporting_physical_pages": [],
                    "source_truth_notes_by_page": {},
                }
        else:
            pytest.fail(f"Unexpected image model call: {namespace}")
        return SimpleNamespace(
            parsed_json=payload, request_id=request_id, model=model_request.model
        )

    def text_model(model_request, _ctx):
        calls.append(("text", model_request))
        if comparison_outcomes is not None:
            index = sum(1 for kind, _ in calls if kind == "text") - 1
            outcome = comparison_outcomes[min(index, len(comparison_outcomes) - 1)]
            payload = _verdict(outcome, pages=blind_pages, digest=sha256_json(reading))
            if consistency is not None:
                payload["source_consistency"] = consistency
            return SimpleNamespace(
                parsed_json=payload,
                request_id="comparison-id",
                model=model_request.model,
            )
        if isinstance(verdict, AppError):
            raise verdict
        return SimpleNamespace(
            parsed_json=verdict, request_id="comparison-id", model=model_request.model
        )

    dependencies = ComparisonDependencies(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        render_page_for_crop_refine=render_page,
        openai_chat_json_with_images=image_model,
        openai_chat_json=text_model,
    )
    try:
        result = evaluate_shortlisted_claims(
            request=request,
            settings=_settings(tmp_path),
            ctx=_ctx(),
            dependencies=dependencies,
            run_budget=run_budget,
        )
    except AppError as error:
        result = error
    return result, calls, sha256_json(reading)


def test_source_assessment_may_cite_additional_inspected_corroborating_page(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        pages=[5, 6],
        assessment_pages=[5, 6],
        comparison_outcomes=["supported"],
    )
    assert result.claims[0].outcome == "verified"
    assert result.claims[0].supporting_physical_pages == [5]
    assert result.claims[0].source_reading_assessment["supporting_physical_pages"] == [
        5,
        6,
    ]
    assert sum(kind == "text" for kind, _ in calls) == 1


def test_source_assessment_may_use_a_subset_of_blind_support_pages(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        pages=[5, 6],
        blind_pages=[5, 6],
        assessment_pages=[5],
        comparison_outcomes=["supported"],
    )
    assert result.claims[0].outcome == "verified"
    assert result.claims[0].supporting_physical_pages == [5, 6]
    assert result.claims[0].source_reading_assessment["supporting_physical_pages"] == [
        5
    ]
    assert sum(kind == "text" for kind, _ in calls) == 1


@pytest.mark.parametrize("assessment_pages", [[6], [5, 7]])
def test_source_assessment_cannot_replace_or_add_uninspected_support(
    tmp_path, assessment_pages
):
    result, calls, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        pages=[5, 6],
        assessment_pages=assessment_pages,
        comparison_outcomes=["supported"],
    )
    assert result.claims[0].outcome != "verified"
    assert not any(kind == "text" for kind, _ in calls)


def test_partially_overlapping_support_sets_remain_unresolved(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        pages=[5, 6, 7],
        blind_pages=[5, 6],
        assessment_pages=[6, 7],
        comparison_outcomes=["supported"],
    )
    assert result.claims[0].outcome != "verified"
    assert not any(kind == "text" for kind, _ in calls)


def test_unresolved_source_comparison_can_recover_supported_core(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        REVERSED_CLAIM,
        None,
        corrected_claims=[REVERSED_CLAIM, INTERPRETATION],
        comparison_outcomes=["unresolved", "supported"],
    )
    assert not isinstance(result, AppError)
    assert result.claims[0].outcome == "verified_after_retry"
    assert result.claims[0].final_claim == INTERPRETATION
    corrections = [
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_correction")
    ]
    assert len(corrections) == 2
    assert "independent text comparison assessed" in corrections[1].user_prompt
    verifications = [
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_verification")
    ]
    assert len(verifications) == 4
    assert len([request for kind, request in calls if kind == "text"]) == 2


def test_repeated_unresolved_comparison_stays_quarantined(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        REVERSED_CLAIM,
        None,
        corrected_claims=[REVERSED_CLAIM, INTERPRETATION],
        comparison_outcomes=["unresolved", "unresolved"],
    )
    assert not isinstance(result, AppError)
    assert result.claims[0].outcome == "unresolved"
    assert result.claims[0].failure_reason == "source_comparison_unresolved"
    assert len([request for kind, request in calls if kind == "text"]) == 2


def test_contradicted_source_comparison_can_correct_then_verify(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        REVERSED_CLAIM,
        None,
        corrected_claims=[REVERSED_CLAIM, INTERPRETATION],
        comparison_outcomes=["contradicted", "supported"],
    )
    assert not isinstance(result, AppError)
    assert result.claims[0].outcome == "verified_after_retry"
    assert result.claims[0].final_claim == INTERPRETATION
    corrections = [
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_correction")
    ]
    assert len(corrections) == 2
    assert "independent text comparison assessed" in corrections[1].user_prompt
    assert len([request for kind, request in calls if kind == "text"]) == 2


def test_repeated_contradicted_comparison_stays_quarantined(tmp_path):
    result, calls, _ = _run(
        tmp_path,
        REVERSED_CLAIM,
        None,
        corrected_claims=[REVERSED_CLAIM, INTERPRETATION],
        comparison_outcomes=["contradicted", "contradicted"],
    )
    assert not isinstance(result, AppError)
    assert result.claims[0].outcome == "unresolved"
    assert result.claims[0].failure_reason == "source_comparison_contradicted"
    assert len([request for kind, request in calls if kind == "text"]) == 2


@pytest.mark.parametrize(
    "verdict",
    [
        {"outcome": "supported", "supporting_physical_pages": "5"},
        AppError(code="provider_configuration", message="invalid", retryable=False),
    ],
)
def test_invalid_or_permanent_comparison_failure_does_not_retry(tmp_path, verdict):
    result, calls, _ = _run(tmp_path, REVERSED_CLAIM, verdict)
    _assert_not_verified(result)
    assert len([request for kind, request in calls if kind == "text"]) == 1
    corrections = [
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_correction")
    ]
    assert len(corrections) == 1


def test_every_visual_provider_call_receives_scoped_run_budget(tmp_path):
    budget = RunBudget(
        schema_version="1.0",
        run_id="budget-test",
        publisher_name="publisher",
        max_calls=9,
    )
    _result, calls, _digest = _run(
        tmp_path, INTERPRETATION, _verdict("contradicted"), run_budget=budget
    )
    assert len(calls) == 9
    assert all(request.run_budget == budget for _kind, request in calls)


def _verdict(outcome, *, pages=None, digest=None):
    return {
        "outcome": outcome,
        "supporting_physical_pages": [5] if pages is None else pages,
        "source_reading_digest": digest,
        "explanation": "The independent text comparison assessed the relationship.",
        "source_consistency": {
            "outcome": "clear",
            "explanation": "The relevant source pages agree on this claim.",
        },
    }


def _assert_not_verified(result):
    assert isinstance(result, AppError) or result.claims[0].outcome not in {
        "verified",
        "verified_after_retry",
    }


def test_supported_comparison_cannot_ignore_material_source_conflict(tmp_path):
    result, _, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        comparison_outcomes=["supported"],
        consistency={
            "outcome": "conflict",
            "explanation": "Pages disagree on the reported direction.",
        },
    )
    _assert_not_verified(result)


@pytest.mark.parametrize(
    "consistency",
    [
        {},
        {"outcome": "clear", "explanation": "  "},
        {"outcome": "uncertain", "explanation": "The pages cannot be reconciled."},
    ],
)
def test_supported_comparison_requires_complete_clear_consistency(
    tmp_path, consistency
):
    result, _, _ = _run(
        tmp_path,
        INTERPRETATION,
        None,
        comparison_outcomes=["supported"],
        consistency=consistency,
    )
    _assert_not_verified(result)


def test_comparison_is_separate_text_only_and_receives_exact_verified_inputs(tmp_path):
    result, calls, _ = _run(tmp_path, REVERSED_CLAIM, _verdict("contradicted"))
    text_calls = [request for kind, request in calls if kind == "text"]
    assert len(text_calls) == 2, (
        "a separate text-only comparison must follow visual verification"
    )
    assert calls.index(("text", text_calls[0])) > next(
        index
        for index, (kind, request) in enumerate(calls)
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_verification")
    )
    comparison = text_calls[0]
    prompt = comparison.system_prompt + "\n" + comparison.user_prompt
    assert SOURCE_TEXT in prompt
    assert REVERSED_CLAIM in prompt
    assert "FACT METHOD SENTINEL" in prompt
    assert "FACT QUALIFIER SENTINEL" in prompt
    assert ORIGINAL not in prompt
    assert not getattr(comparison, "image_paths", None)
    _assert_not_verified(result)


def test_visual_verifier_is_not_anchored_by_prior_source_reading(tmp_path):
    _, calls, _ = _run(tmp_path, REVERSED_CLAIM, _verdict("contradicted"))
    verifier = next(
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_claim_verification")
    )
    assert SOURCE_TEXT not in verifier.user_prompt
    assert "independent_source_reading" not in verifier.user_prompt
    assert REVERSED_CLAIM in verifier.user_prompt


def test_source_readings_isolate_pages_and_retain_cross_page_context(tmp_path):
    result, calls, _ = _run(
        tmp_path, INTERPRETATION, _verdict("contradicted"), pages=[5, 6]
    )
    readings = [
        request
        for kind, request in calls
        if kind == "image"
        and request.prompt_namespace.endswith("visual_source_reading")
    ]
    assert len(readings) == 2
    assert [len(request.image_paths) for request in readings] == [1, 1]
    comparison = next(request for kind, request in calls if kind == "text")
    assert SOURCE_TEXT in comparison.user_prompt
    assert "Second page context." in comparison.user_prompt
    assert "reading-id-5" in comparison.user_prompt
    assert "reading-id-6" in comparison.user_prompt
    _assert_not_verified(result)


def test_source_comparison_prompt_requires_explicit_population_boundaries(tmp_path):
    _, calls, _ = _run(tmp_path, INTERPRETATION, _verdict("contradicted"))
    comparison = next(request for kind, request in calls if kind == "text")
    prompt = " ".join(comparison.system_prompt.split())
    assert "whether boundary values are included or excluded" in prompt
    assert "State both population boundaries" in prompt


def test_source_reading_with_wrong_page_fails_before_candidate_correction(tmp_path):
    result, calls, _ = _run(
        tmp_path, INTERPRETATION, _verdict("supported"), pages=[5, 6], invalid_page=True
    )
    _assert_not_verified(result)
    assert not any(
        request.prompt_namespace.endswith("visual_claim_correction")
        for _kind, request in calls
    )


def test_blind_visual_rejection_cannot_be_overridden_by_later_support(tmp_path):
    request = _request(tmp_path, [_claim("candidate", ORIGINAL)])
    reading = {
        "schema_version": "1.0",
        "source_identity": request.source_identity,
        "request_id": "reading-id",
        "model": "gpt-6-luna",
        "pages": [
            {"physical_page": 5, "observations": [SOURCE_TEXT], "uncertainties": []}
        ],
    }
    result, _, _ = _run(
        tmp_path,
        REVERSED_CLAIM,
        _verdict("supported", digest=sha256_json(reading)),
        blind_reject=True,
    )
    _assert_not_verified(result)


@pytest.mark.parametrize(
    "case",
    [
        "contradicted",
        "unresolved",
        "malformed",
        "wrong-page",
        "wrong-digest",
        "provider-error",
    ],
)
def test_visual_acceptance_requires_bound_supported_independent_verdict(tmp_path, case):
    # Compute the expected digest from the identical request and source reading.
    probe_request = _request(tmp_path, [_claim("candidate", ORIGINAL)])
    reading = {
        "schema_version": "1.0",
        "source_identity": probe_request.source_identity,
        "request_id": "reading-id",
        "model": "gpt-6-luna",
        "pages": [
            {"physical_page": 5, "observations": [SOURCE_TEXT], "uncertainties": []}
        ],
    }
    digest = sha256_json(reading)
    verdicts = {
        "contradicted": _verdict("contradicted", digest=digest),
        "unresolved": _verdict("unresolved", digest=digest),
        "malformed": {
            "outcome": "supported",
            "supporting_physical_pages": "5",
            "source_reading_digest": digest,
        },
        "wrong-page": _verdict("supported", pages=[6], digest=digest),
        "wrong-digest": _verdict("supported", digest="wrong"),
        "provider-error": AppError(
            code="comparison_error", message="provider error", retryable=False
        ),
    }
    result, calls, _ = _run(tmp_path, REVERSED_CLAIM, verdicts[case])
    assert any(kind == "text" for kind, _ in calls), (
        "independent comparison was bypassed"
    )
    _assert_not_verified(result)


def test_supported_interpretation_is_accepted_with_matching_page_and_digest(tmp_path):
    probe_request = _request(tmp_path, [_claim("candidate", ORIGINAL)])
    reading = {
        "schema_version": "1.0",
        "source_identity": probe_request.source_identity,
        "request_id": "reading-id",
        "model": "gpt-6-luna",
        "pages": [
            {"physical_page": 5, "observations": [SOURCE_TEXT], "uncertainties": []}
        ],
    }
    result, calls, digest = _run(
        tmp_path, INTERPRETATION, _verdict("supported", digest=sha256_json(reading))
    )
    assert any(kind == "text" for kind, _ in calls), (
        "independent comparison was bypassed"
    )
    assert not isinstance(result, AppError)
    assert result.claims[0].outcome in {"verified", "verified_after_retry"}
    assert result.claims[0].final_claim == INTERPRETATION
    assert result.claims[0].source_reading_assessment["source_reading_digest"] == digest


@pytest.mark.parametrize("outcome", ["contradicted", "unresolved"])
def test_non_supported_comparison_preserves_terminal_reason(tmp_path, outcome):
    result, _, _ = _run(tmp_path, REVERSED_CLAIM, _verdict(outcome))
    assert not isinstance(result, AppError)
    assert result.claims[0].failure_reason == f"source_comparison_{outcome}"


def test_comparison_outcome_is_logged_without_source_or_claim_text(tmp_path, caplog):
    with caplog.at_level(
        "INFO", logger="market_lense.verified_claims_visual_generator"
    ):
        _run(tmp_path, REVERSED_CLAIM, _verdict("contradicted"))
    records = [record.getMessage() for record in caplog.records]
    assert any(
        "source_comparison_result" in record and "contradicted" in record
        for record in records
    )
    assert all(
        SOURCE_TEXT not in record and REVERSED_CLAIM not in record for record in records
    )


def test_source_comparator_checks_every_comparison_endpoint(tmp_path):
    _, calls, _ = _run(tmp_path, INTERPRETATION, _verdict("contradicted"))
    comparison = next(request for kind, request in calls if kind == "text")
    prompt = " ".join(comparison.system_prompt.split())
    assert "check the direction against each stated comparison endpoint" in prompt
    assert "statement and structured observations" in prompt
