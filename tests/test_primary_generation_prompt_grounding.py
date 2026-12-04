from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from src.contracts.prompts import PromptLoadRequest, PromptRenderRequest
from src.contracts.run_context import RunContext
from src.services.prompt_service import load_prompt_set, render_prompt

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = (
    ROOT / "tests/fixtures/prompt_grounding_policy/primary_generation_cases.json"
)
PRIMARY_NAMESPACES = (
    "report_vs/artifacts/summary",
    "report_vs/artifacts/expert_comment",
    "report_vs/artifacts/linkedin_post",
)
MANDATORY_PRESSURE_PATTERNS = (
    ("executive implication", r"\bstate (?:the )?executive implication\b"),
    (
        "observation-to-action",
        r"\bmove from observation to implication to (?:an? )?executive action\b",
    ),
    (
        "decision implication",
        r"\badd one distinct (?:source-supported )?"
        r"(?:interpretation or )?decision implication\b",
    ),
    ("why this matters", r"\bexplain why (?:the selected angle|this) matters\b"),
)
IAS_UNSUPPORTED_CLAIM_GUARDS = {
    "descriptive comparisons": (
        "a descriptive comparison, change, or forecast does not establish "
        "a value ranking"
    ),
    "source certainty": (
        "keep source frequency, likelihood, modality, and certainty qualifiers"
    ),
    "recommendation attribution": (
        "recommendations may be conditional marketlense advice tied to linked evidence"
    ),
    "unsupported facts": "never invent facts, metrics, risks, or timelines",
}
IAS_LINKEDIN_CLAIM_GUARDS = (
    "do not invent predictions",
    "budget movement",
    "performance effects",
    "operational benefits",
    "mandatory actions",
)


def _ctx() -> RunContext:
    return RunContext(
        schema_version="1.0",
        run_id="prompt-grounding",
        task_id="primary-generation",
        span_id="fixture",
    )


def _cases() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _normalise_whitespace(value: str) -> str:
    return " ".join(value.casefold().split())


def _render_primary_prompt(namespace: str, variables: dict[str, str]) -> str:
    prompt_set = load_prompt_set(
        PromptLoadRequest(schema_version="1.0", namespace=namespace, force_reload=True),
        _ctx(),
    )
    return render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=prompt_set.user,
            variables=variables,
        ),
        _ctx(),
    ).text


def _scenario_render_variables(case: dict) -> dict[str, dict[str, str]]:
    evidence = [
        {"id": f"evidence-{index}", "text": text}
        for index, text in enumerate(case["source_evidence"], start=1)
    ]
    doc_map = json.dumps(
        {"title": case["title"], "scope": case["scope"], "findings": evidence},
        ensure_ascii=False,
    )
    editorial_plan = json.dumps(
        {
            "report_thesis": case["report_thesis"],
            "themes": [
                {
                    "theme": case["title"],
                    "evidence_ids": [item["id"] for item in evidence],
                }
            ],
        },
        ensure_ascii=False,
    )
    evidence_json = json.dumps({"findings": evidence}, ensure_ascii=False)
    expert_context = json.dumps(
        {
            "themes": [{"theme": case["title"], "evidence": evidence}],
            "insight_implications": case["candidate_implications"],
            "limitations": case["limitations"],
            "counter_signals": [],
        },
        ensure_ascii=False,
    )
    insights = json.dumps(
        [
            {"id": item["id"], "text": item["text"], "evidence_id": item["id"]}
            for item in evidence
        ],
        ensure_ascii=False,
    )
    return {
        "report_vs/artifacts/summary": {
            "doc_map_json": doc_map,
            "evidence_json": evidence_json,
            "editorial_plan_json": editorial_plan,
            "selected_lead_insight_json": json.dumps(evidence[0], ensure_ascii=False),
        },
        "report_vs/artifacts/expert_comment": {
            "editorial_plan_json": editorial_plan,
            "expert_synthesis_context_json": expert_context,
            "metric_spine_json": "[]",
        },
        "report_vs/artifacts/linkedin_post": {
            "editorial_plan_json": editorial_plan,
            "doc_map_json": doc_map,
            "insights_final_json": insights,
            "metric_spine_json": "[]",
        },
    }


def _mandatory_pressure_conflicts(prompt: str) -> tuple[str, ...]:
    normalised = _normalise_whitespace(prompt)
    conflicts: list[str] = []
    for name, pattern in MANDATORY_PRESSURE_PATTERNS:
        for match in re.finditer(pattern, normalised):
            window = normalised[max(0, match.start() - 96) : match.end() + 96]
            conditional = re.search(
                r"\b(?:when|only when|if|unless)\b.{0,80}"
                r"\b(?:support|evidence|source|ground)",
                window,
            )
            if conditional is None:
                conflicts.append(name)
    return tuple(conflicts)


@pytest.mark.parametrize(
    "policy_case", _cases()["policy_cases"], ids=lambda case: case["name"]
)
def test_policy_case_supplies_renderable_evidence_context(policy_case: dict) -> None:
    assert policy_case["source_evidence"]
    assert policy_case["candidate_implications"] is not None
    assert policy_case["limitations"] is not None
    assert policy_case["expected_policy"]


@pytest.mark.parametrize("namespace", PRIMARY_NAMESPACES)
@pytest.mark.parametrize(
    "policy_case", _cases()["policy_cases"], ids=lambda case: case["name"]
)
def test_primary_generation_prompt_renders_each_policy_scenario(
    namespace: str, policy_case: dict
) -> None:
    rendered = _render_primary_prompt(
        namespace, _scenario_render_variables(policy_case)[namespace]
    )
    normalised = _normalise_whitespace(rendered)

    for evidence in policy_case["source_evidence"]:
        assert _normalise_whitespace(evidence) in normalised
    for expectation in policy_case["expected_policy"]:
        assert _normalise_whitespace(expectation) in normalised
    for expectation in policy_case["namespace_expectations"][namespace]:
        assert _normalise_whitespace(expectation) in normalised


@pytest.mark.parametrize("namespace", PRIMARY_NAMESPACES)
def test_primary_generation_prompt_has_no_unconditional_mandatory_pressure(
    namespace: str,
) -> None:
    rendered = _render_primary_prompt(
        namespace, _scenario_render_variables(_cases()["policy_cases"][0])[namespace]
    )

    assert _mandatory_pressure_conflicts(rendered) == ()


def test_primary_generation_prompts_do_not_turn_missing_context_into_a_claim() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])

    for namespace in PRIMARY_NAMESPACES:
        rendered = _render_primary_prompt(namespace, variables[namespace])
        normalised = _normalise_whitespace(rendered)
        assert (
            "do not claim that a detail, period, comparison, population, or source "
            "qualification is absent unless the linked evidence"
        ) in normalised
        assert "explicitly states that absence" in normalised


def test_interpretation_is_distinct_from_source_assertion() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    for namespace in PRIMARY_NAMESPACES:
        normalised = _normalise_whitespace(
            _render_primary_prompt(namespace, variables[namespace])
        )
        assert (
            "an analyst may explain a source finding's commercial relevance without "
            "claiming the source stated that interpretation"
        ) in normalised
        assert (
            "add no unsupported factual premise, causal mechanism, "
            "or guaranteed outcome"
        ) in normalised
        assert "implication; state one only with linked evidence" not in normalised


def test_summary_compact_tldr_must_match_a_direct_source_backed_claim() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    rendered = _render_primary_prompt(
        "report_vs/artifacts/summary",
        variables["report_vs/artifacts/summary"],
    )
    normalised = _normalise_whitespace(rendered)

    assert (
        "the compact tldr must be a complete direct source-backed claim of 18 words "
        "or fewer and must also appear as a claim_evidence_map claim"
    ) in normalised
    assert (
        "if the source does not support a short complete claim, do not shorten or "
        "invent one; allow deterministic summary abstention"
    ) in normalised


def test_summary_numeric_claims_need_one_complete_direct_evidence_binding() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    rendered = _render_primary_prompt(
        "report_vs/artifacts/summary",
        variables["report_vs/artifacts/summary"],
    )
    normalised = _normalise_whitespace(rendered)

    assert (
        "a numeric claim must preserve each exact source value, metric/category, "
        "subject, denominator, direction, and period as one linked relationship"
    ) in normalised
    assert ("split claims from separate ids") in normalised


def test_verified_summary_distinguishes_overall_and_item_sample_bases() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    variables["report_vs/artifacts/summary"]["verified_mode"] = True
    variables["report_vs/artifacts/summary"]["selected_final_insights_json"] = "[]"
    normalised = _normalise_whitespace(
        _render_primary_prompt(
            "report_vs/artifacts/summary", variables["report_vs/artifacts/summary"]
        )
    )
    assert "do not imply the overall sample is each result's denominator" in normalised
    assert "item-level bases are unstated" in normalised


def test_findings_and_insights_preserve_source_qualification_and_value_tuples() -> None:
    insights_prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/artifacts/insights_final",
            force_reload=True,
        ),
        _ctx(),
    )
    findings_prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/evidence_packs/findings",
            force_reload=True,
        ),
        _ctx(),
    )

    insight_policy = _normalise_whitespace(insights_prompt.system.text)
    findings_policy = _normalise_whitespace(findings_prompt.system.text)
    assert (
        "remain bound to its exact source metric/category, subject, cohort, "
        "denominator, and period"
    ) in insight_policy
    assert (
        "do not turn an inferred motive into a respondent-stated reason"
    ) in findings_policy


def test_expert_comment_cannot_use_docmap_context_as_factual_evidence() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    rendered = _render_primary_prompt(
        "report_vs/artifacts/expert_comment",
        variables["report_vs/artifacts/expert_comment"],
    )
    normalised = _normalise_whitespace(rendered)

    assert (
        "support facts with selected source spans; plan themes and docmap are "
        "context, not evidence"
    ) in normalised


def test_linkedin_prompt_names_each_metric_instead_of_using_ordinal_references() -> (
    None
):
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    rendered = _render_primary_prompt(
        "report_vs/artifacts/linkedin_post",
        variables["report_vs/artifacts/linkedin_post"],
    )
    normalised = _normalise_whitespace(rendered)

    assert (
        "name each metric and its subject or observation status in the same clause"
        in normalised
    )
    assert "do not call values the first or second figure" in normalised
    assert "preserve the complete boundary of every source comparison" in normalised


def test_survey_copy_preserves_measured_construct_and_respondent_scope() -> None:
    variables = _scenario_render_variables(_cases()["policy_cases"][0])
    for family in ("expert_comment", "linkedin_post"):
        rendered = _render_primary_prompt(
            f"report_vs/artifacts/{family}",
            variables[f"report_vs/artifacts/{family}"],
        )
        normalised = _normalise_whitespace(rendered)

        assert (
            "preserve what the survey question actually measures; do not recast "
            "perceived importance as an intention or plan"
        ) in normalised
        assert (
            "describe respondents only as specifically as the linked source "
            "evidence does"
        ) in normalised


def test_linkedin_prompt_does_not_turn_document_context_into_source_attribution() -> (
    None
):
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/artifacts/linkedin_post",
            force_reload=True,
        ),
        _ctx(),
    )
    normalised = _normalise_whitespace(prompt_set.system.text)

    assert "use report context for scope, not attribution" in normalised
    assert (
        "name publisher or source only when linked evidence explicitly states it"
        in normalised
    )
    assert "attribute the publisher/source naturally when it is available" not in (
        normalised
    )


def test_insight_candidates_bind_to_source_findings_not_docmap_sections() -> None:
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/artifacts/insights_candidates",
            force_reload=True,
        ),
        _ctx(),
    )
    rendered = render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=prompt_set.user,
            variables={
                "doc_map_json": "{}",
                "evidence_json": "{}",
                "editorial_plan_json": "{}",
                "candidate_allowed_evidence_ids_json": "[]",
            },
        ),
        _ctx(),
    ).text
    normalised = _normalise_whitespace(rendered)

    assert (
        "docmap guides sections and qualitative coverage; it does not prove claims"
        in normalised
    )
    assert "`evidence_id` must be one allowed factual evidence id" in normalised
    assert "never cite a docmap id as evidence" in normalised
    assert (
        "keep source-derived text and advice within the selected evidence id"
        in normalised
    )
    assert "full value-subject-period relationship" in normalised
    assert "preserve every source qualifier" in normalised
    assert "do not broaden a scoped statement" in normalised


def test_final_insight_prompt_cannot_add_unbound_scope_or_period() -> None:
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/artifacts/insights_final",
            force_reload=True,
        ),
        _ctx(),
    )
    normalised = _normalise_whitespace(prompt_set.user.text).lower()

    assert "do not add a timeframe, population, geography, or qualifier" in (normalised)
    assert (
        "preserve that direction and both sides in the editorial interpretation"
        in normalised
    )


def test_doc_map_prompt_keeps_multi_measure_values_with_explicit_labels() -> None:
    prompt_set = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/doc_map",
            force_reload=True,
        ),
        _ctx(),
    )
    rendered = render_prompt(
        PromptRenderRequest(
            schema_version="1.0",
            template=prompt_set.user,
            variables={},
        ),
        _ctx(),
    ).text
    normalised = _normalise_whitespace(rendered)

    assert (
        "bind every value to its displayed period, category/row, and measure/column"
        in normalised
    )
    assert "never infer labels from adjacent values" in normalised
    assert "omit any numeric pair not established by the source layout" in normalised


def test_mandatory_pressure_conflict_detector_rejects_historical_contradiction() -> (
    None
):
    conflicting_prompt = (
        "Do not invent unsupported implications. "
        "You must state the executive implication."
    )

    assert _mandatory_pressure_conflicts(conflicting_prompt) == (
        "executive implication",
    )


def test_mandatory_pressure_conflict_detector_allows_supported_condition() -> None:
    conditional_prompt = (
        "State the executive implication only when supported by supplied evidence."
    )

    assert _mandatory_pressure_conflicts(conditional_prompt) == ()


def _ias_render_variables(case: dict) -> dict[str, dict[str, str]]:
    doc_map = json.loads((ROOT / case["doc_map_path"]).read_text(encoding="utf-8"))
    findings = json.loads((ROOT / case["findings_path"]).read_text(encoding="utf-8"))
    artifacts = json.loads((ROOT / case["artifacts_path"]).read_text(encoding="utf-8"))
    findings_json = json.dumps(findings, ensure_ascii=False)
    doc_map_json = json.dumps(doc_map, ensure_ascii=False)
    editorial_plan_json = json.dumps(artifacts["editorial_plan"], ensure_ascii=False)
    insights_final_json = json.dumps(artifacts["insights_final"], ensure_ascii=False)
    metric_spine_json = json.dumps(
        [item["metric"] for item in artifacts["insights_final"] if item.get("metric")],
        ensure_ascii=False,
    )
    expert_context_json = json.dumps(
        {
            "themes": artifacts["editorial_plan"]["themes"],
            "evidence": findings["findings"],
            "insight_implications": [],
            "limitations": [],
            "counter_signals": [],
        },
        ensure_ascii=False,
    )
    selected_lead_insight = next(
        (item for item in artifacts["insights_final"] if item.get("text")), {}
    )
    return {
        "report_vs/artifacts/summary": {
            "doc_map_json": doc_map_json,
            "evidence_json": findings_json,
            "editorial_plan_json": editorial_plan_json,
            "selected_lead_insight_json": json.dumps(
                {
                    key: selected_lead_insight[key]
                    for key in ("id", "text", "evidence_id")
                    if key in selected_lead_insight
                },
                ensure_ascii=False,
            ),
        },
        "report_vs/artifacts/expert_comment": {
            "editorial_plan_json": editorial_plan_json,
            "expert_synthesis_context_json": expert_context_json,
            "metric_spine_json": metric_spine_json,
        },
        "report_vs/artifacts/linkedin_post": {
            "editorial_plan_json": editorial_plan_json,
            "doc_map_json": doc_map_json,
            "insights_final_json": insights_final_json,
            "metric_spine_json": metric_spine_json,
        },
    }


@pytest.mark.parametrize(
    "case", _cases()["retained_regression_cases"], ids=lambda case: case["name"]
)
@pytest.mark.parametrize("namespace", PRIMARY_NAMESPACES)
def test_retained_ias_case_materializes_each_primary_generation_prompt(
    namespace: str, case: dict
) -> None:
    variables = _ias_render_variables(case)[namespace]
    rendered = _render_primary_prompt(namespace, variables)

    for value in variables.values():
        assert value in rendered
    normalised = _normalise_whitespace(rendered)
    for guard in IAS_UNSUPPORTED_CLAIM_GUARDS.values():
        assert guard in normalised
    if namespace == "report_vs/artifacts/linkedin_post":
        for guard in IAS_LINKEDIN_CLAIM_GUARDS:
            assert guard in normalised
    assert _mandatory_pressure_conflicts(rendered) == ()
