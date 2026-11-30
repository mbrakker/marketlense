from __future__ import annotations

import hashlib
import json
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from src.orchestrators._publish_orchestrator import routing
from src.orchestrators._publish_orchestrator.routing import (
    report_publish_package_checksum,
    resolve_report_publication_package,
)
from src.utils.errors import AppError
from tests.test_frozen_report_publication_assets import _create_package
from tests.test_frozen_report_publication_assets import (
    report_package_inputs as _fixture,
)
from tests.test_workflow_queue_registry import _ctx

report_package_inputs = _fixture


def test_verified_package_exposes_immutable_asset_hashes(report_package_inputs):
    package = _create_package(report_package_inputs)
    verified = routing.verify_report_publication_package(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        checksum=package.checksum,
        ctx=_ctx(),
    )
    assert verified.readiness_path == package.readiness_path
    assert verified.schema_version == "3.0"
    assert (
        dict(verified.asset_hashes)["report/assets/preview.png"]
        == hashlib.sha256(b"preview original").hexdigest()
    )
    with pytest.raises(TypeError):
        verified.asset_hashes[0] = ("wrong", "wrong")


def test_verified_package_retains_approved_html_and_readiness_bytes(
    report_package_inputs,
):
    package = _create_package(report_package_inputs)
    verified = routing.verify_report_publication_package(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        checksum=package.checksum,
        ctx=_ctx(),
    )
    original_html = Path(package.html_path).read_bytes()
    original_readiness = Path(package.readiness_path).read_bytes()
    Path(package.html_path).write_bytes(b"changed html")
    Path(package.readiness_path).write_bytes(b"changed readiness")
    assert verified.html_bytes == original_html
    assert verified.readiness_bytes == original_readiness


def test_candidate_resolution_uses_verified_html_snapshot(report_package_inputs):
    package = _create_package(report_package_inputs)
    verified = routing.verify_report_publication_package(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        checksum=package.checksum,
        ctx=_ctx(),
    )
    Path(package.html_path).write_text("<html>unapproved</html>", encoding="utf-8")
    candidates = routing._resolve_publish_candidates(
        html_paths=[package.html_path],
        html_file_id_map={package.html_path: report_package_inputs.report_id},
        ctx=_ctx(),
        verified_html={package.html_path: verified.html_bytes.decode("utf-8")},
    )
    assert candidates[0].html_snapshot.html_text == verified.html_bytes.decode("utf-8")


def test_large_image_prepared_upload_is_frozen_and_checksum_bound(
    report_package_inputs,
):
    image = Image.effect_noise((2200, 1900), 80).convert("RGB")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    preview = report_package_inputs.html.with_suffix("") / "assets/preview.png"
    preview.write_bytes(buffer.getvalue())
    package = _create_package(report_package_inputs)
    manifest = json.loads(Path(package.manifest_path).read_text(encoding="utf-8"))
    prepared = manifest["prepared_assets"]["report/assets/preview.png"]
    frozen = Path(package.html_path).parent / prepared["path"]
    payload = frozen.read_bytes()
    assert prepared["sha256"] == hashlib.sha256(payload).hexdigest()
    assert prepared["mime_type"] == "image/jpeg"
    assert Image.open(BytesIO(payload)).size == (1800, 1555)
    assert (
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=package.checksum,
            ctx=_ctx(),
        )
        == package.readiness_path
    )
    frozen.write_bytes(b"tampered prepared image")
    with pytest.raises(AppError):
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=package.checksum,
            ctx=_ctx(),
        )


def test_prepared_image_cannot_be_swapped_between_sources(report_package_inputs):
    package = _create_package(report_package_inputs)
    manifest_path = Path(package.manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["prepared_assets"]["report/assets/preview.png"] = manifest[
        "prepared_assets"
    ]["report/assets/report-card-large.png"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    checksum = report_publish_package_checksum(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        package_version="3.0",
        analysis_generation=package.generation,
        ctx=_ctx(),
    )
    with pytest.raises(AppError):
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=checksum,
            ctx=_ctx(),
        )


def test_prepared_media_accepts_long_but_valid_source_filename(report_package_inputs):
    inputs = report_package_inputs
    name = "p" * 115 + ".png"
    html = inputs.html.read_text(encoding="utf-8").replace("preview.png", name)
    inputs.html.write_text(html, encoding="utf-8")
    (inputs.html.with_suffix("") / "assets" / name).write_bytes(b"valid source bytes")
    readiness = json.loads(inputs.readiness.read_text(encoding="utf-8"))
    readiness["final_html_hash"] = hashlib.sha256(html.encode()).hexdigest()
    inputs.readiness.write_text(json.dumps(readiness), encoding="utf-8")
    package = _create_package(inputs)
    verified = routing.verify_report_publication_package(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        checksum=package.checksum,
        ctx=_ctx(),
    )
    assert f"report/assets/{name}" in dict(
        (source, path) for source, path, _, _ in verified.prepared_assets
    )


def test_unprojectable_picture_source_is_not_publishable(report_package_inputs):
    inputs = report_package_inputs
    html = inputs.html.read_text(encoding="utf-8").replace(
        '<img src="report/assets/preview.png">',
        '<picture><source srcset="report/assets/alt.webp 1x">'
        '<img src="report/assets/preview.png"></picture>',
    )
    inputs.html.write_text(html, encoding="utf-8")
    (inputs.html.with_suffix("") / "assets/alt.webp").write_bytes(b"valid source")
    readiness = json.loads(inputs.readiness.read_text(encoding="utf-8"))
    readiness["final_html_hash"] = hashlib.sha256(html.encode()).hexdigest()
    inputs.readiness.write_text(json.dumps(readiness), encoding="utf-8")
    with pytest.raises(AppError, match="missing or invalid assets"):
        _create_package(inputs)


@pytest.mark.parametrize(
    "asset",
    ["assets/preview.png", "report-card-manifest.json", "assets/report-card-small.png"],
)
def test_publishable_package_rejects_missing_required_asset(
    report_package_inputs, asset
):
    (report_package_inputs.html.with_suffix("") / asset).unlink()
    with pytest.raises(AppError):
        _create_package(report_package_inputs)


def test_publishable_package_rejects_mismatched_declared_card_hash(
    report_package_inputs,
):
    path = report_package_inputs.html.with_suffix("") / "report-card-manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["covers"]["large"]["content_sha256"] = "0" * 64
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(AppError):
        _create_package(report_package_inputs)


def test_failed_readiness_with_missing_assets_requires_diagnostic_route(
    report_package_inputs,
):
    path = report_package_inputs.readiness
    readiness = json.loads(path.read_text(encoding="utf-8"))
    readiness["status"] = "fail"
    path.write_text(json.dumps(readiness), encoding="utf-8")
    (report_package_inputs.html.with_suffix("") / "report-card-manifest.json").unlink()
    with pytest.raises(AppError, match="missing or invalid assets"):
        _create_package(report_package_inputs)


@pytest.mark.parametrize(
    "asset",
    [
        "report/assets/preview.png",
        "report/report-card-manifest.json",
        "report/assets/report-card-large.png",
    ],
)
def test_resolution_rejects_modified_frozen_assets(report_package_inputs, asset):
    package = _create_package(report_package_inputs)
    (Path(package.html_path).parent / asset).write_bytes(b"tampered")
    with pytest.raises(AppError, match="immutable references"):
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=package.checksum,
            ctx=_ctx(),
        )


@pytest.mark.parametrize(
    "path",
    [
        "../outside",
        "report/assets/../../outside",
        "report\\assets\\outside",
        "C:/outside",
    ],
)
def test_resolution_rejects_unsafe_manifest_asset_paths(report_package_inputs, path):
    package = _create_package(report_package_inputs)
    manifest = Path(package.manifest_path)
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["assets"][path] = "a" * 64
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    checksum = report_publish_package_checksum(
        html_path=package.html_path,
        readiness_reference=package.manifest_path,
        package_version="3.0",
        analysis_generation=package.generation,
        ctx=_ctx(),
    )
    with pytest.raises(AppError, match="immutable references"):
        resolve_report_publication_package(
            html_path=package.html_path,
            readiness_reference=package.manifest_path,
            checksum=checksum,
            ctx=_ctx(),
        )
