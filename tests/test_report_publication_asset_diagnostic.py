from __future__ import annotations

from pathlib import Path
import json

import pytest

from src.contracts.workflow_queue import (
    ReportRenderPayload,
    WordPressPublishPayload,
    WorkflowJobSubmission,
)
from src.orchestrators._workflow_queue_handlers.report_pipeline import (
    _report_publication_readiness_submission,
)
from src.orchestrators import workflow_queue_orchestrator
from src.orchestrators._publish_orchestrator.routing import (
    resolve_report_publication_package,
    verify_report_publication_asset_diagnostic,
)
from src.services.workflow_queue_service import approve_publication_package
from src.utils.errors import AppError
from tests.test_frozen_report_publication_assets import (
    report_package_inputs as _fixture,
)
from tests.test_workflow_queue_registry import _ctx, _workflow_job

report_package_inputs = _fixture


@pytest.mark.parametrize("readiness_status", ["pass", "fail"])
@pytest.mark.parametrize(
    "fault", ["missing_manifest", "missing_preview", "invalid_cover_hash"]
)
def test_asset_failure_records_unapprovable_diagnostic(
    report_package_inputs, fault, readiness_status
):
    inputs = report_package_inputs
    readiness = json.loads(inputs.readiness.read_text(encoding="utf-8"))
    readiness["status"] = readiness_status
    inputs.readiness.write_text(json.dumps(readiness), encoding="utf-8")
    report_dir = inputs.html.with_suffix("")
    if fault == "invalid_cover_hash":
        manifest = report_dir / "report-card-manifest.json"
        content = json.loads(manifest.read_text(encoding="utf-8"))
        content["covers"]["large"]["content_sha256"] = "0" * 64
        manifest.write_text(json.dumps(content), encoding="utf-8")
    else:
        asset = (
            "report-card-manifest.json"
            if fault == "missing_manifest"
            else "assets/preview.png"
        )
        (report_dir / asset).unlink()
    job = _workflow_job(queue_name="report_render", job_type="report_render.v1")
    payload = ReportRenderPayload(
        report_id=inputs.report_id,
        input_reference="retained:source",
        attributes={"config_path": str(inputs.config)},
    )
    submission = _report_publication_readiness_submission(
        job=job,
        payload=payload,
        html_path=str(inputs.html),
        readiness_reference=str(inputs.readiness),
        output_dir=str(inputs.html.parent),
        pack_paths=inputs.generation.pack_paths,
        ctx=_ctx(),
    )
    diagnostic = json.loads(
        Path(submission.payload.validation_reference).read_text(encoding="utf-8")
    )
    expected = {
        "missing_manifest": (
            "report_card_manifest_missing",
            "report/report-card-manifest.json",
        ),
        "missing_preview": ("local_image_missing", "report/assets/preview.png"),
        "invalid_cover_hash": (
            "report_card_cover_hash_mismatch",
            "report/assets/report-card-large.png",
        ),
    }
    assert (diagnostic["asset_issue"], diagnostic["asset_path"]) == expected[fault]
    with pytest.raises(AppError):
        resolve_report_publication_package(
            html_path=submission.payload.entity_package_reference,
            readiness_reference=submission.payload.validation_reference,
            checksum=submission.payload.package_checksum,
            expected_report_id=inputs.report_id,
            ctx=_ctx(),
        )
    result = workflow_queue_orchestrator._publication_readiness_handler(
        _workflow_job(
            queue_name="publication_readiness", job_type="publication_readiness.v1"
        ),
        submission.payload,
        _ctx(),
    )
    assert result.result.summary["readiness_status"] == "not_publishable"
    publish = WordPressPublishPayload(
        entity_type="report",
        entity_package_reference=submission.payload.entity_package_reference,
        package_checksum=submission.payload.package_checksum,
        readiness_reference=submission.payload.validation_reference,
        dry_run=True,
    )
    with pytest.raises(AppError, match="awaiting-review"):
        approve_publication_package(
            str(Path(inputs.root) / "state.sqlite"),
            package_checksum=publish.package_checksum,
            actor_id="reviewer",
            note="test",
            publish_submission=WorkflowJobSubmission(
                schema_version="1.0",
                queue_name="wordpress_publish",
                job_type="wordpress_publish.v1",
                payload=publish,
                idempotency_key="diagnostic",
                deduplication_scope="test",
            ),
            ctx=_ctx(),
        )
    Path(submission.payload.entity_package_reference).write_text(
        "tampered diagnostic html", encoding="utf-8"
    )
    with pytest.raises(AppError):
        verify_report_publication_asset_diagnostic(
            html_path=submission.payload.entity_package_reference,
            diagnostic_reference=submission.payload.validation_reference,
            checksum=submission.payload.package_checksum,
            expected_report_id=inputs.report_id,
            ctx=_ctx(),
        )
