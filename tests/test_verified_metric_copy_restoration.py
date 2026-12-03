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
