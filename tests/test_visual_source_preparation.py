from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.contracts.run_context import RunContext
from src.contracts.verified_claims import (
    VisualSourceInventoryResponse,
    VisualSourceReadingResponse,
)
from src.orchestrators._report_generation_orchestrator.visual_source import (
    prepare_visual_source_manifest,
)
from src.utils.errors import AppError


def _source(tmp_path):
    return SimpleNamespace(
        info_response=SimpleNamespace(page_count=13),
        runtime=SimpleNamespace(
            local_pdf_path="source.pdf",
            report_name="report",
            report_worker_limit=1,
            settings=SimpleNamespace(
                output_dir=str(tmp_path), usage_db_path=str(tmp_path / "usage.sqlite")
            ),
            ctx=RunContext("1.0", "run", "source", "span"),
        ),
    )


def _inventory(request, _settings, _ctx, _dependencies):
    outcomes = {
        str(page): (
            "chart_or_table"
            if page == 2
            else "unresolved"
            if page == 13
            else "no_chart_or_table"
        )
        for page in request.physical_pages
    }
    return VisualSourceInventoryResponse(
        schema_version="1.0",
        source_identity=request.source_identity,
        outcomes=outcomes,
        request_id="inventory",
        model="gpt-6-luna",
        prompt_content_hash="a" * 64,
        execution_identity="b" * 64,
        image_paths={str(page): f"page-{page}.png" for page in request.physical_pages},
        image_sha256={str(page): "c" * 64 for page in request.physical_pages},
    )


def _reading(request, _settings, _ctx, _dependencies):
    page = request.physical_pages[0]
    return VisualSourceReadingResponse(
        schema_version="1.0",
        source_reading={
            "schema_version": "1.0",
            "source_identity": request.source_identity,
            "request_id": "read",
            "model": "gpt-6-luna",
            "pages": [
                {
                    "physical_page": page,
                    "observations": ["Visible text."],
                    "uncertainties": [],
                }
            ],
        },
        prompt_content_hash="d" * 64,
        execution_identity="e" * 64,
        image_paths={str(page): f"page-{page}.png"},
        image_sha256={str(page): "c" * 64},
    )


def test_visual_preparation_reads_charts_and_uncertain_pages(tmp_path):
    source = _source(tmp_path)
    manifest = prepare_visual_source_manifest(
        source,
        source_identity="pdf-sha256:" + "a" * 64,
        output_dir=str(tmp_path),
        dependencies=SimpleNamespace(),
        inventory_fn=_inventory,
        reading_fn=_reading,
    )
    assert manifest.page_count == 13
    assert len(manifest.inventories) == 2
    assert [
        r.source_reading["pages"][0]["physical_page"] for r in manifest.readings
    ] == [2, 13]


def test_visual_preparation_rejects_missing_reading(tmp_path):
    def unresolved(request, settings, ctx, dependencies):
        result = _reading(request, settings, ctx, dependencies)
        return VisualSourceReadingResponse(
            schema_version=result.schema_version,
            source_reading={},
            prompt_content_hash=result.prompt_content_hash,
            execution_identity=result.execution_identity,
            image_paths=result.image_paths,
            image_sha256=result.image_sha256,
        )

    with pytest.raises(AppError, match="reading"):
        prepare_visual_source_manifest(
            _source(tmp_path),
            source_identity="pdf-sha256:" + "a" * 64,
            output_dir=str(tmp_path),
            dependencies=SimpleNamespace(),
            inventory_fn=_inventory,
            reading_fn=unresolved,
        )


def test_visual_preparation_stops_after_inventory_failure(tmp_path):
    calls = []

    def fail(request, _settings, _ctx, _dependencies):
        calls.append(request.physical_pages)
        raise AppError(
            code="provider_rejected", message="provider rejected", retryable=False
        )

    with pytest.raises(AppError, match="provider rejected"):
        prepare_visual_source_manifest(
            _source(tmp_path),
            source_identity="pdf-sha256:" + "a" * 64,
            output_dir=str(tmp_path),
            dependencies=SimpleNamespace(),
            inventory_fn=fail,
            reading_fn=_reading,
        )
    assert calls == [list(range(1, 13))]


def test_visual_preparation_rejects_inventory_reading_image_mismatch(tmp_path):
    def mismatched(request, settings, ctx, dependencies):
        result = _reading(request, settings, ctx, dependencies)
        return VisualSourceReadingResponse(
            schema_version=result.schema_version,
            source_reading=result.source_reading,
            prompt_content_hash=result.prompt_content_hash,
            execution_identity=result.execution_identity,
            image_paths=result.image_paths,
            image_sha256={str(request.physical_pages[0]): "f" * 64},
        )

    with pytest.raises(AppError, match="inventory-mismatched"):
        prepare_visual_source_manifest(
            _source(tmp_path),
            source_identity="pdf-sha256:" + "a" * 64,
            output_dir=str(tmp_path),
            dependencies=SimpleNamespace(),
            inventory_fn=_inventory,
            reading_fn=mismatched,
        )
