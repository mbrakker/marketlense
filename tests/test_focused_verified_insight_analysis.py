import json
from copy import deepcopy

import pytest

from src.contracts.config import ConfigLoadRequest
from src.generators._artifact_generator import generation
from src.services.config_service import load_settings
from src.utils.errors import AppError
from src.utils.model_resolver import (
    execution_policies_from_config,
    resolve_execution_policy,
)
from tests._test_artifact_generator._shared import (
    CapturingPromptClient,
    FakeAnalysisStore,
    FakeOpenAI,
    _ctx,
    _settings,
)
from tests._test_artifact_generator.cases_05_docmap_insight_selection import (
    _doc_map,
    _generation_evidence,
    _insight,
)
from tests.test_verified_claims_visual_authority_canary import _verified_admission
from tests.test_verified_claims_visual_authority_snapshot_integrity import (
    _generation_responses,
    _theme_coverage_response,
)


def _inputs():
    insights = [
        {
            "id": "i1",
            "text": "A supported finding.",
            "evidence_id": "verified-fact:f1",
            "evidence_ids": ["verified-fact:f1", "verified-fact:f2"],
            "pages": [3, 5],
            "metric": {"value": 4},
            "so_what": "Old implication",
            "now_what": "Old action",
        }
    ]
    facts = [
        {"fact_id": "f1", "statement": "First fact", "qualifiers": ["qualified"]},
        {
            "fact_id": "f2",
            "statement": "Second fact",
            "metric": {"nested": {"cohort": "adults"}},
        },
    ]
    return insights, facts


def test_focused_analysis_uses_the_evaluated_high_reasoning_policy():
    settings = load_settings(
        ConfigLoadRequest(schema_version="1.0", path="src/config/app.yaml"), _ctx()
    )
    policies = execution_policies_from_config(
        settings.llm_execution_policies,
        model_overrides=settings.openai_models,
        legacy_routing=settings.llm_routing,
        default_model=settings.openai_model,
        default_temperature=settings.temperature,
        default_seed=settings.openai_seed,
        default_timeout_seconds=settings.openai_timeout_seconds,
    )
    decision = resolve_execution_policy(
        "report_vs/artifacts/insight_analysis",
        policies,
        default_model=settings.openai_model,
        default_temperature=settings.temperature,
        default_seed=settings.openai_seed,
        default_timeout_seconds=settings.openai_timeout_seconds,
        require_registered_namespace=True,
    )
    assert decision.policy.model == "gpt-6-astra"
    assert decision.policy.reasoning_effort == "high"
    assert decision.policy.max_output_tokens == 12000


def test_focused_analysis_keeps_authority_and_only_replaces_editorial_leaves():
    refine = getattr(generation, "_author_verified_insight_analysis", None)
    assert callable(refine), (
        "verified generation must author focused commercial analysis"
    )
    insights, facts = _inputs()
    original = deepcopy(insights)
    observed = []

    def render(payload):
        observed.append(deepcopy(payload))
        return {
            "id": "i1",
            "so_what": "A specific implication.",
            "now_what": "Test a bounded action.",
        }

    result = refine(insights, facts, render)
    assert observed == [{"id": "i1", "finding": "A supported finding.", "facts": facts}]
    assert insights == original
    assert result == [
        {
            **original[0],
            "so_what": "A specific implication.",
            "now_what": "Test a bounded action.",
        }
    ]


@pytest.mark.parametrize(
    "response",
    [
        {"id": "wrong", "so_what": "a", "now_what": "b"},
        {"id": "i1", "so_what": "", "now_what": "b"},
    ],
)
def test_focused_analysis_rejects_mismatched_or_empty_model_output(response):
    refine = getattr(generation, "_author_verified_insight_analysis", None)
    assert callable(refine), (
        "verified generation must author focused commercial analysis"
    )
    insights, facts = _inputs()
    with pytest.raises(AppError):
        refine(insights, facts, lambda _payload: response)


def test_focused_analysis_rejects_unbound_fact_without_invoking_model():
    refine = getattr(generation, "_author_verified_insight_analysis", None)
    assert callable(refine), (
        "verified generation must author focused commercial analysis"
    )
    insights, facts = _inputs()
    insights[0]["evidence_ids"].append("verified-fact:missing")
    with pytest.raises(AppError):
        refine(
            insights, facts, lambda _payload: pytest.fail("model must not be called")
        )


def test_verified_generation_authors_each_selected_insight_before_downstream(tmp_path):
    candidates = [_insight(f"f{i}", score=1.0 - i / 100) for i in range(1, 6)]
    evidence_ids = [f"f{i}" for i in range(1, 6)]
    responses = _generation_responses(candidates, plan_evidence_ids=evidence_ids)
    responses["insights_final"] = {
        "insights_final": [
            {
                **deepcopy(candidate),
                "evidence_id": f"verified-fact:{candidate['id']}",
                "evidence_spans": [],
            }
            for candidate in candidates
        ]
    }
    responses["summary"]["summary"]["claim_evidence_map"][0]["evidence_id"] = (
        "verified-fact:insight-f1-0.99"
    )
    responses["editorial_theme_coverage"] = _theme_coverage_response(
        candidates, evidence_ids, covered_evidence_ids=set(evidence_ids)
    )
    responses["focused_insight_analysis"] = [
        {
            "insight_analysis": {
                "id": candidate["id"],
                "so_what": "Distinct commercial implication.",
                "now_what": "Test a specific decision.",
            }
        }
        for candidate in candidates
    ]
    prompt_client = CapturingPromptClient()
    payload = generation.generate_artifacts(
        report_id="focused-analysis-integration",
        report_name="Focused analysis integration",
        doc_map=_doc_map(5),
        evidence_packs=_generation_evidence(5),
        settings=_settings(tmp_path),
        ctx=_ctx(),
        openai_client=FakeOpenAI(responses),
        prompt_client=prompt_client,
        analysis_store=FakeAnalysisStore(),
        visual_authority_admitter=lambda shortlisted: _verified_admission(
            shortlisted, digest="e" * 64
        ),
    )
    assert len(payload["insights_final"]) == 5
    assert all(
        item["so_what"] == "Distinct commercial implication."
        and item["now_what"] == "Test a specific decision."
        for item in payload["insights_final"]
    )
    calls = [
        call
        for call in prompt_client.render_calls
        if call["path"] == "report_vs/artifacts/insight_analysis/system"
    ]
    assert len(calls) == 5
    for call in calls:
        supplied = json.loads(call["variables"]["insight_analysis_input_json"])
        assert [fact["fact_id"] for fact in supplied["facts"]] == [supplied["id"]]
        assert "so_what" not in supplied and "now_what" not in supplied


def test_focused_analysis_ignores_model_attempts_to_override_provenance():
    insights, facts = _inputs()
    result = generation._author_verified_insight_analysis(
        insights,
        facts,
        lambda _request: {
            "id": "i1",
            "so_what": "Implication",
            "now_what": "Action",
            "metric": {"value": 99},
            "pages": [99],
            "evidence_id": "invented",
        },
    )
    assert result[0]["metric"] == {"value": 4}
    assert result[0]["pages"] == [3, 5]
    assert result[0]["evidence_id"] == "verified-fact:f1"
