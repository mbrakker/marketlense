from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

from src.contracts.regeneration import ArtifactRegenerationResponse
from src.contracts.validation import ValidationIssue, ValidationReport
from src.utils.cache_utils import sha256_json
from tests._test_report_analysis_generator.cases_01_split_long_module import (
    _artifacts_without_retained_claims,
    _deps,
    _payload,
    _runtime,
    _SemanticPassOpenAIClient,
)


def test_transactional_period_abstention_is_revalidated_and_promoted(tmp_path):
    from src.generators.claim_validation_generator import claim_validation_package_hash
    from src.orchestrators._report_analysis_orchestrator.validation import (
        _run_validation_regeneration_loop,
    )

    runtime = replace(
        _runtime(tmp_path),
        settings=replace(
            _runtime(tmp_path).settings, validation_regeneration_max_attempts=1
        ),
    )
    original = _artifacts_without_retained_claims()
    issue = ValidationIssue(
        schema_version="1.0",
        message="Unsupported data period.",
        severity="error",
        affected_section="metadata.time_period",
        rule_id="grounding",
    )
    candidate_package = {}
    reviewed_periods = []

    def run_validation(req, settings, ctx, *, pack_name, report_name, md5):
        del settings, ctx, pack_name, report_name, md5
        reviewed_periods.append(req.report.time_period)
        candidate_package.update(
            {
                "schema_version": "1.4",
                "artifact_hash": sha256_json(req.artifacts),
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
        candidate_package["package_hash"] = claim_validation_package_hash(
            candidate_package
        )
        return ValidationReport(
            schema_version="1.1", status="pass", issues=[], severity="pass"
        )

    def regenerate(request):
        target = request.plan.targets[0]
        return ArtifactRegenerationResponse(
            updated_artifacts=deepcopy(request.current_artifacts),
            regenerated_sections=["report_identity"],
            prompt_namespaces=[],
            candidate_artifacts_path=str(tmp_path / "out" / "period-candidate.json"),
            repair_action=target.repair_action,
            repair_strategy=target.repair_strategy,
            payload_overrides={"time_period": ""},
        )

    deps = _deps(
        read_json=lambda _request, _ctx: SimpleNamespace(payload=candidate_package),
        run_validation=run_validation,
        regenerate_artifacts=regenerate,
    )
    base = replace(_payload(), time_period="2026")
    result = _run_validation_regeneration_loop(
        runtime=runtime,
        mode_ctx=runtime.ctx,
        base_payload=base,
        current_artifacts=original,
        current_validation_report=ValidationReport(
            schema_version="1.1", status="fail", severity="error", issues=[issue]
        ),
        evidence_packs={
            "doc_map": {"sections": []},
            "findings": {
                "findings": [
                    {"id": "f1", "evidence": "Retained evidence.", "pages": [1]},
                    {"id": "f2", "evidence": "Additional evidence.", "pages": [2]},
                ]
            },
        },
        source_status=original["source_status"],
        category_labels=["Category"],
        vector_store_id=None,
        dependencies=deps,
        validation_openai_client=_SemanticPassOpenAIClient(),
    )
    assert reviewed_periods == [""], result[2]
    assert result[1].status == "pass"
    assert result[2][0].promotion_outcome == "promoted"
    assert result[5] == {"time_period": ""}
