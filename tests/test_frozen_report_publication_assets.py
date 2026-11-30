from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from src.contracts.report_analysis import (
    AnalysisGenerationCommitRequest,
    AnalysisGenerationReadRequest,
)
from src.contracts.report_store import ReportMetadataUpsertRequest
from src.contracts.state import StateRecordRequest
from src.contracts.workflow_queue import (
    PublicationReadinessPayload,
    WordPressPublishPayload,
    WorkflowJobSubmission,
)
from src.generators.publish_generator import publish_html
from src.generators.publish_readiness_generator import (
    parse_publish_readiness_payload,
    publish_readiness_payload,
)
from src.orchestrators import workflow_queue_orchestrator
from src.orchestrators.publish_orchestrator import run_publish
from src.orchestrators._publish_orchestrator.routing import (
    create_report_publication_package,
    report_publish_package_checksum,
    resolve_report_publication_package,
)
from src.services import report_analysis_store_service
from src.services.report_store_service import upsert_metadata
from src.services.state_service import record
from src.services.workflow_queue_service import (
    approve_publication_package,
    publication_approval_is_valid,
)
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from tests._test_publish_generator._shared import PublishRequest
from tests._test_report_analysis_generator._shared import _runtime
from tests.support.publish_fixtures import (
    add_card_media_responses,
    write_report_card_fixture,
)
from tests.support.fakes import FakeHttpResponse
from tests.test_autonomous_publication_approval import (
    _artifact_signature,
    _ready_report,
)
from tests.test_promotion_process_recovery import _promotion_worker
from tests.test_workflow_queue_registry import _ctx, _isolated_app_config, _workflow_job


@pytest.fixture
def report_package_inputs(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("fpa")
    config = _isolated_app_config(tmp_path)
    old = _ready_report(tmp_path, config)
    html_path = Path(old.entity_package_reference)
    html = '<html><body><img src="report/assets/preview.png"></body></html>'
    html_path.write_text(html, encoding="utf-8")
    write_report_card_fixture(
        SimpleNamespace(output_dir=str(html_path.parent)), html_path
    )
    (html_path.parent / "report/assets/preview.png").write_bytes(b"preview original")

    _promotion_worker(tmp_path / "source", "never", include_evidence=True)
    runtime = _runtime(tmp_path / "source")
    source = report_analysis_store_service.read_generation(
        AnalysisGenerationReadRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=runtime.file.file_id,
            report_slug=runtime.report_name,
        ),
        runtime.ctx,
    )
    generation = report_analysis_store_service.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version="1.0",
            output_dir=str(html_path.parent),
            report_id="report-1",
            report_slug="report",
            packs=source.packs,
        ),
        _ctx(),
    )
    # Use the real committed generation and its identity throughout packaging.
    readiness_path = Path(old.validation_reference)
    artifact = parse_publish_readiness_payload(json.loads(readiness_path.read_text()))
    from src.utils.publication_projection import publication_projection_hash

    artifact = replace(
        artifact,
        report_id="report-1",
        final_html_hash=hashlib.sha256(html.encode()).hexdigest(),
        publication_projection_hash=publication_projection_hash(html),
        artifact_hashes={
            name: sha256_json(generation.packs[name])
            for name in ("artifacts", "validation")
        }
        | {"evidence:findings": sha256_json({"findings": []})},
        artifact_hash="",
    )
    artifact = replace(artifact, artifact_hash=_artifact_signature(artifact))
    readiness_path.write_text(
        json.dumps(publish_readiness_payload(artifact)), encoding="utf-8"
    )
    return SimpleNamespace(
        config=config,
        html=html_path,
        readiness=readiness_path,
        runtime=runtime,
        generation=generation,
        root=tmp_path,
        report_id="report-1",
    )


def _create_package(inputs):
    return create_report_publication_package(
        html_path=str(inputs.html),
        readiness_reference=str(inputs.readiness),
        output_dir=str(inputs.html.parent),
        report_id=inputs.report_id,
        report_slug="report",
        pack_paths=inputs.generation.pack_paths,
        ctx=inputs.runtime.ctx,
    )


def test_frozen_html_preview_resolves_without_original_output(report_package_inputs):
    package = _create_package(report_package_inputs)
    (report_package_inputs.html.parent / "report/assets/preview.png").write_bytes(
        b"unapproved mutable preview"
    )
    frozen_preview = Path(package.html_path).parent / "report/assets/preview.png"
    assert frozen_preview.is_file(), "frozen HTML relative preview must be retained"
    assert frozen_preview.read_bytes() == b"preview original"


def test_frozen_package_retains_report_card_manifest_and_covers(report_package_inputs):
    package = _create_package(report_package_inputs)
    manifest = Path(package.html_path).with_suffix("") / "report-card-manifest.json"
    assert manifest.is_file(), "publisher must find the frozen report-card manifest"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    for size in ("small", "medium", "large"):
        cover = manifest.parent / payload["covers"][size]["output_path"]
        assert cover.read_bytes() == f"image:report-card-{size}.png".encode()


@pytest.mark.parametrize("large_image", [False, True])
def test_frozen_package_reaches_publisher_with_fake_wordpress(
    report_package_inputs,
    publish_settings_factory,
    run_context,
    wordpress_http,
    large_image,
):
    if large_image:
        image = Image.effect_noise((2200, 1900), 80).convert("RGB")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        (report_package_inputs.html.parent / "report/assets/preview.png").write_bytes(
            buffer.getvalue()
        )
    package = _create_package(report_package_inputs)
    manifest = json.loads(Path(package.manifest_path).read_text(encoding="utf-8"))
    prepared = manifest["prepared_assets"]["report/assets/preview.png"]
    expected_upload = (Path(package.html_path).parent / prepared["path"]).read_bytes()
    (report_package_inputs.html.parent / "report/assets/preview.png").write_bytes(
        b"unapproved mutable preview"
    )
    settings = replace(
        publish_settings_factory(validation_policy="warn"),
        output_dir=str(report_package_inputs.html.parent),
    )
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/media",
        status_code=201,
        payload={"id": 300, "source_url": "https://example.com/uploads/preview.png"},
    )
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/media/300",
        status_code=200,
        payload={"id": 300},
    )
    add_card_media_responses(wordpress_http)
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/ml_report",
        status_code=201,
        payload={"id": 42, "link": "https://example.com/post/42", "status": "publish"},
    )
    outcome = publish_html(
        PublishRequest(
            schema_version="1.0",
            html_path=package.html_path,
            auth_header="Bearer token",
            file_id="file123",
            report_package_asset_hashes=manifest["assets"],
            report_package_prepared_assets={
                key: (item["path"], item["filename"], item["mime_type"])
                for key, item in manifest["prepared_assets"].items()
            },
        ),
        settings,
        run_context,
    )
    assert outcome.status == "published"
    uploads = wordpress_http.calls_for(
        "POST", "https://example.com/wp-json/wp/v2/media"
    )
    preview = next(
        call for call in uploads if call.files["file"][0] == prepared["filename"]
    )
    assert preview.files["file"][1] == expected_upload
    assert preview.files["file"][2] == prepared["mime_type"]
    post = wordpress_http.calls_for(
        "POST", "https://example.com/wp-json/wp/v2/ml_report"
    )[0]
    assert 'src="/?ml_media=300"' in post.json_data["content"]


def test_publisher_rejects_asset_changed_after_package_verification(
    report_package_inputs, publish_settings_factory, run_context, wordpress_http
):
    inputs = report_package_inputs
    expected = hashlib.sha256(b"preview original").hexdigest()
    (inputs.html.parent / "report/assets/preview.png").write_bytes(b"tampered")
    settings = replace(
        publish_settings_factory(validation_policy="warn"),
        output_dir=str(inputs.html.parent),
    )
    with pytest.raises(AppError):
        publish_html(
            PublishRequest(
                schema_version="1.0",
                html_path=str(inputs.html),
                auth_header="Bearer token",
                file_id="file123",
                report_package_asset_hashes={"report/assets/preview.png": expected},
            ),
            settings,
            run_context,
        )
    assert wordpress_http.calls == []


def test_report_orchestrator_uses_approved_asset_bytes(
    report_package_inputs, publish_settings_factory, wordpress_http
):
    inputs = report_package_inputs
    package = _create_package(inputs)
    (inputs.html.parent / "report/assets/preview.png").write_bytes(b"unapproved")
    settings = replace(
        publish_settings_factory(validation_policy="warn"),
        output_dir=str(inputs.html.parent),
    )
    ctx = _ctx()
    record(
        StateRecordRequest(
            schema_version="1.0",
            state_db=settings.state_db,
            file_id="report-1",
            md5="m",
        ),
        ctx,
    )
    upsert_metadata(
        ReportMetadataUpsertRequest(
            schema_version="1.0",
            db_path=settings.reports_db,
            file_id="report-1",
            title="Report",
            file_name="report.pdf",
            publisher="",
            categories=[],
            region="Global",
            time_period="2026",
            html_path=str(inputs.html),
        ),
        ctx,
    )

    def change_surfaces_after_package_verification(_call):
        Path(package.html_path).write_text("unapproved html", encoding="utf-8")
        Path(package.readiness_path).write_text("{}", encoding="utf-8")
        (Path(package.html_path).parent / "report/assets/preview.png").write_bytes(
            b"unapproved frozen preview"
        )
        prepared = json.loads(Path(package.manifest_path).read_text(encoding="utf-8"))[
            "prepared_assets"
        ]["report/assets/preview.png"]
        (Path(package.html_path).parent / prepared["path"]).write_bytes(
            b"unapproved prepared preview"
        )
        return FakeHttpResponse.from_payload(
            status_code=200, payload={"rest_base": "ml_report"}
        )

    wordpress_http.add(
        "GET",
        "https://example.com/wp-json/wp/v2/types/ml_report",
        change_surfaces_after_package_verification,
    )
    wordpress_http.add_json(
        "OPTIONS",
        "https://example.com/wp-json/wp/v2/ml_report",
        status_code=200,
        payload={
            "schema": {
                "properties": {
                    "meta": {
                        "properties": {
                            key: {"type": "string"}
                            for key in (
                                "ml_file_id",
                                "ml_content_sha256",
                                "ml_source_title",
                                "ml_source_url",
                                "ml_source_note",
                                "ml_source_publication_date",
                            )
                        }
                    }
                }
            }
        },
    )
    wordpress_http.add_json(
        "GET",
        "https://example.com/wp-json/wp/v2/ml_report",
        status_code=200,
        payload=[],
    )
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/media",
        status_code=201,
        payload={"id": 300, "source_url": "https://example.com/uploads/preview.png"},
    )
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/media/300",
        status_code=200,
        payload={"id": 300},
    )
    add_card_media_responses(wordpress_http)
    wordpress_http.add_json(
        "POST",
        "https://example.com/wp-json/wp/v2/ml_report",
        status_code=201,
        payload={"id": 42, "link": "https://example.com/post/42", "status": "publish"},
    )

    def readback(_call):
        posted = wordpress_http.calls_for(
            "POST", "https://example.com/wp-json/wp/v2/ml_report"
        )[0].json_data
        return FakeHttpResponse.from_payload(
            status_code=200,
            payload={
                "id": 42,
                "type": "ml_report",
                "status": posted["status"],
                "link": "https://example.com/post/42",
                "featured_media": posted.get("featured_media", 0),
                "categories": posted.get("categories", []),
                "tags": posted.get("tags", []),
                "content": {"raw": posted["content"], "rendered": posted["content"]},
                "meta": posted["meta"],
            },
        )

    wordpress_http.add(
        "GET", "https://example.com/wp-json/wp/v2/ml_report/42", readback
    )
    outcomes = run_publish(
        settings,
        html_paths=[package.html_path],
        ctx=ctx,
        report_readiness_references={package.html_path: package.readiness_path},
        report_generation_packages={
            package.html_path: ("report-1", package.manifest_path, package.checksum)
        },
    )
    assert outcomes[0].status == "published", (
        outcomes[0].error,
        outcomes[0].validation_issues,
    )
    uploads = wordpress_http.calls_for(
        "POST", "https://example.com/wp-json/wp/v2/media"
    )
    preview = next(call for call in uploads if call.files["file"][0] == "preview.png")
    assert preview.files["file"][1] == b"preview original"
    post = wordpress_http.calls_for(
        "POST", "https://example.com/wp-json/wp/v2/ml_report"
    )[0]
    assert "unapproved html" not in post.json_data["content"]
    assert 'src="/?ml_media=300"' in post.json_data["content"]


@pytest.mark.parametrize(
    "asset",
    ["assets/preview.png", "report-card-manifest.json", "assets/report-card-large.png"],
)
def test_new_package_checksum_binds_each_publication_asset(
    report_package_inputs, asset
):
    first = _create_package(report_package_inputs)
    path = report_package_inputs.html.with_suffix("") / asset
    if path.suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["publisher"] = "Different publisher"
        path.write_text(json.dumps(payload), encoding="utf-8")
    else:
        path.write_bytes(b"different asset bytes")
    second = _create_package(report_package_inputs)
    assert second.checksum != first.checksum, f"approval must bind {asset}"


@pytest.mark.parametrize(
    "asset",
    [
        "report/assets/preview.png",
        "report/report-card-manifest.json",
        "report/assets/report-card-large.png",
    ],
)
def test_tampered_retained_asset_cannot_resolve_approved_package(
    report_package_inputs, asset
):
    package = _create_package(report_package_inputs)
    (Path(package.html_path).parent / asset).write_bytes(b"tampered")
    with pytest.raises(AppError):
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=package.checksum,
            expected_report_id=report_package_inputs.report_id,
            ctx=report_package_inputs.runtime.ctx,
        )


def test_historical_v2_approval_remains_valid_and_cannot_approve_changed_package(
    report_package_inputs,
):
    inputs = report_package_inputs
    tmp_path = inputs.root
    # Construct the historical manifest with the v2 checksum format.
    html_bytes = inputs.html.read_bytes()
    readiness_bytes = inputs.readiness.read_bytes()
    legacy_dir = tmp_path / "legacy"
    legacy_dir.mkdir()
    html = legacy_dir / "old.html"
    readiness = legacy_dir / "ready.json"
    html.write_bytes(html_bytes)
    readiness.write_bytes(readiness_bytes)
    manifest = legacy_dir / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": "2.0",
                "type": "report_publication_package",
                "html_path": str(html),
                "html_sha256": hashlib.sha256(html_bytes).hexdigest(),
                "readiness_path": str(readiness),
                "readiness_sha256": hashlib.sha256(readiness_bytes).hexdigest(),
                "generation": inputs.generation.generation,
                "output_dir": str(inputs.html.parent),
                "report_id": inputs.report_id,
                "report_slug": "report",
                "pack_paths": {
                    name: inputs.generation.pack_paths[name]
                    for name in (
                        "artifacts",
                        "validation",
                        "validation_retained_claim_validation_candidate",
                    )
                },
            },
            sort_keys=True,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    checksum = report_publish_package_checksum(
        html_path=str(html),
        readiness_reference=str(manifest),
        package_version="2.0",
        analysis_generation=inputs.generation.generation,
        ctx=_ctx(),
    )
    assert resolve_report_publication_package(
        html_path=str(html),
        readiness_reference=str(manifest),
        checksum=checksum,
        expected_report_id=inputs.report_id,
        ctx=_ctx(),
    ) == str(readiness)
    payload = PublicationReadinessPayload(
        entity_type="report",
        entity_package_reference=str(html),
        package_checksum=checksum,
        validation_reference=str(manifest),
        lineage_reference="retained:source",
        required_asset_status="ready",
        attributes={"config_path": str(inputs.config)},
    )
    readiness_job = replace(
        _workflow_job(
            queue_name="publication_readiness", job_type="publication_readiness.v1"
        ),
        report_id=inputs.report_id,
    )
    result = workflow_queue_orchestrator._publication_readiness_handler(
        readiness_job, payload, _ctx()
    )
    assert result.result.summary["readiness_status"] == "awaiting_review"
    publish = WordPressPublishPayload(
        entity_type="report",
        entity_package_reference=str(html),
        package_checksum=checksum,
        readiness_reference=str(manifest),
        attributes={"config_path": str(inputs.config)},
        dry_run=True,
    )
    approval = approve_publication_package(
        str(tmp_path / "state.sqlite"),
        package_checksum=checksum,
        actor_id="reviewer",
        note="legacy",
        publish_submission=WorkflowJobSubmission(
            schema_version="1.0",
            queue_name="wordpress_publish",
            job_type="wordpress_publish.v1",
            payload=publish,
            idempotency_key="legacy-v2-approval",
            deduplication_scope="validated-publication-package",
        ),
        ctx=_ctx(),
    )
    publish_job = replace(
        _workflow_job(queue_name="wordpress_publish", job_type="wordpress_publish.v1"),
        report_id=inputs.report_id,
    )
    result = workflow_queue_orchestrator._wordpress_publish_handler(
        publish_job, replace(publish, approval_id=approval.approval_id), _ctx()
    )
    assert result.result.summary["publication_status"] == "dry_run"
    new_package = _create_package(inputs)
    assert new_package.checksum != checksum
    assert not publication_approval_is_valid(
        str(tmp_path / "state.sqlite"),
        package_checksum=new_package.checksum,
        approval_id=approval.approval_id,
        ctx=_ctx(),
    )
