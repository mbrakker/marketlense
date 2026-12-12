from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.contracts.regeneration import ArtifactRegenerationResponse
from src.contracts.validation import ValidationIssue, ValidationReport
from src.generators.claim_validation_generator import claim_validation_package_hash
from src.generators.report_render_generator import render_report_output
from src.utils.cache_utils import sha256_json
from tests._test_report_analysis_generator._shared import (
    VectorStoreIndexingState,
    _artifacts_without_retained_claims,
    _deps,
    _runtime,
    _selection,
    _source,
    run_report_analysis,
)
from tests._test_report_render_generator import (
    _split_support_cases_01_render_output_and_cards as render_support,
)


@pytest.mark.parametrize("repair_valid", [True, False])
def test_period_removal_is_forwarded_only_after_promotion(tmp_path, repair_valid):
    base_runtime = _runtime(tmp_path)
    runtime = replace(
        base_runtime,
        settings=replace(base_runtime.settings, validation_regeneration_max_attempts=1),
    )
    source = _source(runtime)
    selection = _selection(runtime, source)
    original = _artifacts_without_retained_claims()
    reviewed_periods = []
    package = {}

    def validate(request, settings, ctx, *, pack_name, report_name, md5):
        del settings, ctx, pack_name, report_name, md5
        reviewed_periods.append(request.report.time_period)
        package.update(
            {
                "schema_version": "1.4",
                "artifact_hash": sha256_json(request.artifacts),
                "package_hash": "",
                "results": [],
                "readiness_status": "awaiting_review",
                "unsupported_factual_count": 0,
                "unresolved_factual_count": 0,
                "deterministic_pass_count": 0,
                "semantic_validation_count": 0,
                "semantic_execution_identities": [],
                "validation_identity": None,
                "lineage": None,
            }
        )
        package["package_hash"] = claim_validation_package_hash(package)
        if len(reviewed_periods) == 1 or not repair_valid:
            return ValidationReport(
                schema_version="1.1",
                status="fail",
                severity="error",
                issues=[
                    ValidationIssue(
                        schema_version="1.0",
                        message="Unsupported data period.",
                        severity="error",
                        affected_section="metadata.time_period",
                        rule_id="grounding",
                    )
                ],
            )
        return ValidationReport(
            schema_version="1.1", status="pass", severity="pass", issues=[]
        )

    def regenerate(request):
        target = request.plan.targets[0]
        return ArtifactRegenerationResponse(
            updated_artifacts=deepcopy(request.current_artifacts),
            regenerated_sections=["report_identity"],
            prompt_namespaces=[],
            candidate_artifacts_path=str(tmp_path / "candidate.json"),
            repair_action=target.repair_action,
            repair_strategy=target.repair_strategy,
            payload_overrides={"time_period": ""},
        )

    deps = _deps(
        read_json=lambda _request, _ctx: SimpleNamespace(payload=package),
        generate_evidence_packs=lambda **_kwargs: {
            "doc_map": {"docMap": {"title": "Doc Title", "publisher": "Doc Publisher"}},
            "findings": {
                "findings": [
                    {"id": "f1", "evidence": "Retained evidence.", "pages": [1]},
                    {"id": "f2", "evidence": "Additional evidence.", "pages": [2]},
                ]
            },
        },
        generate_artifacts=lambda **_kwargs: original,
        run_validation=validate,
        regenerate_artifacts=regenerate,
    )
    result = run_report_analysis(
        runtime,
        source,
        selection,
        VectorStoreIndexingState(
            vector_store_id="vs_1",
            openai_file_id="file_1",
            vector_store_status="indexing",
            indexed_at_utc=None,
            last_error=None,
        ),
        deps,
    )

    assert reviewed_periods == ["2026", ""]
    if not repair_valid:
        assert result.validation_report.status == "fail"
        assert result.regeneration_attempts[0].promotion_outcome == "rolled_back"
        assert result.payload.time_period == "2026"
        assert result.normalized_payload.time_period == "2026"
        assert selection.payload.time_period == "2026"
        return

    assert result.validation_report.status == "pass"
    assert result.regeneration_attempts[0].promotion_outcome == "promoted"
    assert result.normalized_payload.time_period == ""
    assert result.payload.time_period == ""
    assert result.data_dict["time_period"] == ""
    assert selection.payload.time_period == "2026"

    rendered = []
    metadata = []
    html_path = tmp_path / "report.html"

    def render(request, _ctx):
        rendered.append(request.data)
        html_path.write_text("<html></html>", encoding="utf-8")
        return SimpleNamespace(schema_version="1.0", html_path=str(html_path))

    render_report_output(
        runtime,
        source,
        selection,
        result,
        render_support._deps(
            render_report=render,
            get_report_metadata=lambda _request, _ctx: None,
            upsert_report_metadata=lambda request, _ctx: metadata.append(request),
        ),
        preview_resp=SimpleNamespace(image_path="preview.png"),
    )
    assert rendered[0]["time_period"] == ""
    assert metadata[0].time_period is None


def test_verified_render_does_not_restore_stale_database_period(tmp_path):
    base_runtime = render_support._runtime(tmp_path, md5="md5")
    runtime = replace(
        base_runtime,
        ctx=replace(
            base_runtime.ctx, source_identity_id=render_support.SOURCE_IDENTITY
        ),
    )
    source = render_support._source(runtime)
    selection = render_support._selection(runtime, source)
    base = render_support._verified_analysis(runtime, source, selection)
    analysis = replace(
        base,
        payload=replace(base.payload, time_period=""),
        normalized_payload=replace(base.normalized_payload, time_period=""),
        data_dict={**base.data_dict, "time_period": ""},
    )
    rendered = []
    metadata = []
    html_path = tmp_path / "verified-report.html"

    def render(request, _ctx):
        rendered.append(request.data)
        html_path.write_text("<html></html>", encoding="utf-8")
        return SimpleNamespace(schema_version="1.0", html_path=str(html_path))

    render_report_output(
        runtime,
        source,
        selection,
        analysis,
        render_support._deps(
            render_report=render,
            upsert_report_metadata=lambda request, _ctx: metadata.append(request),
        ),
        preview_resp=SimpleNamespace(image_path="preview.png"),
    )
    assert rendered[0]["time_period"] == ""
    assert metadata[0].time_period is None
    assert selection.payload.time_period == "2026"
