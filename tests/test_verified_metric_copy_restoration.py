from src.contracts.validation import ValidationIssue
from src.generators.artifact_normalization import (
    normalize_artifact_insights,
    restore_artifact_insight_factual_fields,
)
from src.orchestrators._report_analysis_orchestrator.regeneration_plan import (
    _build_regeneration_plan,
)


def test_restored_verified_metric_keeps_empty_copy_leaf_repairable():
    final = normalize_artifact_insights(
        [
            {
                "id": "candidate-1",
                "text": "A retained source finding.",
                "evidence_id": "verified-fact:candidate-1",
                "metric": {},
                "metric_public_copy": "",
            }
        ],
        prefix="insight",
        verified_mode=True,
    )[0]
    candidate = {
        "id": "candidate-1",
        "evidence_id": "verified-fact:candidate-1",
        "metric": {"label": "Category profile", "value": "Listed groupings"},
        "verified_fact": {"fact_id": "candidate-1"},
    }

    restored = restore_artifact_insight_factual_fields(
        final, [candidate], preserve_unknown_metric_fields=True
    )

    assert restored["metric"]["value"] == "Listed groupings"
    assert restored["metric_public_copy"] == ""
    issue = ValidationIssue(
        rule_id="public_editorial_quality.material_claim_evidence_missing",
        affected_section="insights:candidate-1.metric_public_copy",
        entity_id="key_figures:key_figures:1:metric_public_copy",
        message="The verified metric lacks public copy.",
        severity="error",
        repair_target="insights_bundle",
        violation_type="unsupported_factual_claim",
        evidence_ids=["verified-fact:candidate-1"],
    )
    plan = _build_regeneration_plan(
        issues=[issue],
        artifacts={"insights_final": [restored]},
        broad_retry_available=False,
        verified_mode=True,
    )
    assert plan.targets[0].allowed_paths == [
        "insights_final[item=candidate-1].metric_public_copy"
    ]


def test_restoring_empty_or_legacy_metric_does_not_invent_public_copy():
    final = {"id": "candidate-1", "text": "A finding."}
    candidate = {"id": "candidate-1", "evidence_id": "f1", "metric": {}}
    assert "metric_public_copy" not in restore_artifact_insight_factual_fields(
        final, [candidate], preserve_unknown_metric_fields=True
    )
    candidate["metric"] = {"label": "Sales", "value": "12"}
    assert "metric_public_copy" not in restore_artifact_insight_factual_fields(
        final, [candidate]
    )


def test_verified_candidate_eligibility_preserves_composite_without_embedded_fact():
    from src.generators.artifact_normalization import eligible_final_insight_candidates

    metric = {
        "label": "Reasons for switching",
        "value": "74%; 71%",
        "report_specific": {"survey_note": "directional"},
        "observations": [
            {"label": "Lower price", "value": "74%", "unit": "%"},
            {"label": "Undisclosed change", "value": "71%", "unit": "%"},
        ],
    }
    candidate = {
        "id": "switching",
        "text": "74% cite lower price and 71% cite undisclosed change.",
        "evidence_id": "verified-fact:switching",
        "metric": metric,
    }
    eligible = eligible_final_insight_candidates([candidate], verified_mode=True)
    assert len(eligible) == 1
    assert eligible[0]["metric"] == metric
    assert eligible[0]["evidence_id"] == candidate["evidence_id"]


def test_verified_candidate_merge_restores_regenerated_candidate_binding():
    from copy import deepcopy

    from src.generators.report_regeneration_generator import (
        _build_regeneration_state,
        _merge_regenerated_insights_by_stable_id,
    )
    from tests.test_verified_editorial_obligation_contract import _valid_artifact_pair
    from tests.test_verified_facts_validation_authority import _authority_artifacts

    artifacts = _authority_artifacts()
    artifacts["editorial_plan"] = _valid_artifact_pair()[0]["editorial_plan"]
    state = _build_regeneration_state(
        safe_artifacts=artifacts, fallback_toc_bundle={}, source_status={}
    )
    source = state.visual_authority_candidates[0]
    altered = deepcopy(source)
    altered.pop("verified_fact", None)
    altered["text"] = "An editorial rewrite."
    altered["metric"]["value"] = "999"
    altered["evidence"] = "Untrusted generated evidence."
    untouched = {"id": "untouched", "text": "Keep this record unchanged."}
    merged = _merge_regenerated_insights_by_stable_id(
        current_insights=[source, untouched],
        regenerated_insights=[altered],
        preserve_factual_fields=True,
    )
    restored_metric = merged[0]["metric"]
    assert {key: restored_metric[key] for key in source["metric"]} == source["metric"]
    assert all(
        value in ("", [])
        for key, value in restored_metric.items()
        if key not in source["metric"]
    )
    assert merged[0]["evidence"] == source["evidence"]
    assert merged[0]["text"] == "An editorial rewrite."
    assert merged[1] == untouched
