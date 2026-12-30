from __future__ import annotations

import hashlib
import re
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.contracts.pdf_ocr import PdfOcrChunk, PdfOcrSplitResponse
from src.contracts.pdf_text import PdfTextExtractResponse, PdfTextPage
from src.contracts.run_context import RunContext
from src.contracts.verified_claims import (
    VisualSourceInventoryResponse,
    VisualSourceReadingResponse,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.orchestrators._report_analysis_orchestrator.source_evidence import (
    build_findings_source_spans,
)
from src.orchestrators._report_generation_orchestrator.visual_source import (
    prepare_visual_source_manifest,
    visual_source_manifest_is_reusable,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from src.utils.errors import AppError
from tests._test_verified_claims_visual_generator.cases_01_visual import _settings


def _source(tmp_path):
    return SimpleNamespace(
        info_response=SimpleNamespace(page_count=13),
        runtime=SimpleNamespace(
            local_pdf_path="source.pdf",
            report_name="report",
            report_worker_limit=1,
            settings=_settings(tmp_path),
            ctx=RunContext("1.0", "run", "source", "span"),
        ),
    )


def _deps(**kwargs):
    def split(request, _ctx):
        return PdfOcrSplitResponse(
            schema_version="1.0",
            chunks=[
                PdfOcrChunk(
                    chunk_index=page,
                    source_pdf_path=request.source_pdf_path,
                    chunk_pdf_path=f"page-{page}.pdf",
                    start_page_number=page,
                    end_page_number=page,
                    page_count=1,
                )
                for page in range(1, 14)
            ],
        )

    values = {
        "load_prompt_set": load_prompt_set,
        "render_prompt": render_prompt,
        "run_budget": None,
        "openai_chat_json_with_images": lambda request, _ctx: SimpleNamespace(
            parsed_json={
                "physical_page": int(
                    re.search(r"physical PDF page (\d+)", request.user_prompt).group(1)
                ),
                "outcome": "unchanged",
                "changes": [],
            },
            request_id="review",
            model=request.model,
        ),
        "split_pdf_for_ocr": split,
        "hash_file_bundle": lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "c") * 64
                for path in request.paths
            }
        ),
    }
    values.update(kwargs)
    return SimpleNamespace(**values)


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
                    "uncertainties": ["The legend is unclear."] if page == 2 else [],
                }
            ],
        },
        prompt_content_hash="d" * 64,
        execution_identity="e" * 64,
        image_paths={str(page): f"page-{page}.png"},
        image_sha256={str(page): "c" * 64},
        native_page_text_sha256={
            str(page): hashlib.sha256(
                request.native_page_text.get(str(page), "").encode("utf-8")
            ).hexdigest()
        },
        page_pdf_path=request.page_pdf_path,
        page_pdf_sha256=request.page_pdf_sha256,
    )


def test_visual_preparation_reads_charts_and_uncertain_pages(tmp_path):
    source = _source(tmp_path)
    manifest = prepare_visual_source_manifest(
        source,
        source_identity="pdf-sha256:" + "a" * 64,
        output_dir=str(tmp_path),
        dependencies=_deps(),
        inventory_fn=_inventory,
        reading_fn=_reading,
    )
    assert manifest.page_count == 13
    assert len(manifest.inventories) == 13
    assert [
        r.source_reading["pages"][0]["physical_page"] for r in manifest.readings
    ] == [2, 13]
    assert [r.page_pdf_path for r in manifest.readings] == ["page-2.pdf", "page-13.pdf"]
    assert all(r.page_pdf_sha256 == "c" * 64 for r in manifest.readings)


def test_visual_preparation_rejects_mismatched_page_pdf_mapping(tmp_path):
    dependencies = _deps()
    split = dependencies.split_pdf_for_ocr

    def wrong_mapping(request, ctx):
        result = split(request, ctx)
        chunks = list(result.chunks)
        chunks[1] = replace(chunks[1], start_page_number=3, end_page_number=3)
        return replace(result, chunks=chunks)

    dependencies.split_pdf_for_ocr = wrong_mapping
    with pytest.raises(AppError) as error:
        prepare_visual_source_manifest(
            _source(tmp_path),
            source_identity="pdf-sha256:" + "a" * 64,
            output_dir=str(tmp_path),
            dependencies=dependencies,
            inventory_fn=_inventory,
            reading_fn=_reading,
        )
    assert error.value.code == "visual_source_page_pdf_mapping_invalid"


def test_visual_preparation_passes_only_the_matching_native_page(tmp_path):
    source = _source(tmp_path)
    source.text_response = SimpleNamespace(
        pages=[
            PdfTextPage(page_number=2, text="Page two"),
            PdfTextPage(page_number=13, text="Page thirteen"),
        ]
    )
    observed = []

    def record(request, settings, ctx, dependencies):
        observed.append(request.native_page_text)
        return _reading(request, settings, ctx, dependencies)

    prepare_visual_source_manifest(
        source,
        source_identity="pdf-sha256:" + "a" * 64,
        output_dir=str(tmp_path),
        dependencies=_deps(),
        inventory_fn=_inventory,
        reading_fn=record,
    )
    assert observed == [{"2": "Page two"}, {"13": "Page thirteen"}]


def test_visual_preparation_expands_sampled_text_from_the_original_pdf(tmp_path):
    source = _source(tmp_path)
    source.text_response = SimpleNamespace(
        pages=[PdfTextPage(page_number=1, text="Sample")]
    )
    requests = []
    observed = []

    def extract(request, ctx):
        requests.append(request)
        return PdfTextExtractResponse(
            schema_version="1.0",
            text="",
            pages_extracted=13,
            char_count=0,
            pages=[
                PdfTextPage(page_number=2, text="Expanded two"),
                PdfTextPage(page_number=13, text="Expanded thirteen"),
            ],
        )

    def record(request, settings, ctx, dependencies):
        observed.append(request.native_page_text)
        return _reading(request, settings, ctx, dependencies)

    prepare_visual_source_manifest(
        source,
        source_identity="pdf-sha256:" + "a" * 64,
        output_dir=str(tmp_path),
        dependencies=_deps(extract_pdf_text=extract),
        inventory_fn=_inventory,
        reading_fn=record,
    )
    assert len(requests) == 1
    assert requests[0].path == "source.pdf"
    assert requests[0].max_pages == 13
    assert observed == [{"2": "Expanded two"}, {"13": "Expanded thirteen"}]


def test_visual_preparation_inventories_each_page_independently(tmp_path):
    calls = []

    def record(request, settings, ctx, dependencies):
        calls.append(request.physical_pages)
        return _inventory(request, settings, ctx, dependencies)

    prepare_visual_source_manifest(
        _source(tmp_path),
        source_identity="pdf-sha256:" + "a" * 64,
        output_dir=str(tmp_path),
        dependencies=_deps(),
        inventory_fn=record,
        reading_fn=_reading,
    )
    assert calls == [[page] for page in range(1, 14)]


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
            dependencies=_deps(),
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
            dependencies=_deps(),
            inventory_fn=fail,
            reading_fn=_reading,
        )
    assert calls == [[1]]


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
            dependencies=_deps(),
            inventory_fn=_inventory,
            reading_fn=mismatched,
        )


def test_visual_manifest_reuse_checks_current_prompt_and_source_images(tmp_path):
    source = _source(tmp_path)
    source.text_response = SimpleNamespace(
        pages=[
            PdfTextPage(page_number=2, text="Page two"),
            PdfTextPage(page_number=13, text="Page thirteen"),
        ]
    )
    source.runtime.settings = _settings(tmp_path)
    source_identity = "pdf-sha256:" + "a" * 64
    dependencies = _deps(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        hash_file_bundle=lambda request, _ctx: SimpleNamespace(
            file_sha256={
                path: ("a" if path == "source.pdf" else "c") * 64
                for path in request.paths
            }
        ),
    )
    manifest = prepare_visual_source_manifest(
        source,
        source_identity=source_identity,
        output_dir=str(tmp_path),
        dependencies=dependencies,
        inventory_fn=_inventory,
        reading_fn=_reading,
    )

    def bundle(namespace):
        return prepare_prompt_bundle(
            namespace=namespace,
            settings=source.runtime.settings,
            ctx=source.runtime.ctx,
            prompt_client=dependencies,
            user_variables={"image_page_map": "image 1 = physical PDF page 1"},
        )

    inventory = bundle("report_vs/validate/visual_source_inventory")
    reading = bundle("report_vs/validate/visual_source_reading")
    manifest = replace(
        manifest,
        inventories=[
            replace(
                x,
                prompt_content_hash=inventory.prompt_content_hash,
                execution_identity=inventory.execution_identity.execution_identity,
            )
            for x in manifest.inventories
        ],
        readings=[
            replace(
                x,
                prompt_content_hash=reading.prompt_content_hash,
                execution_identity=reading.execution_identity.execution_identity,
            )
            for x in manifest.readings
        ],
    )
    assert visual_source_manifest_is_reusable(
        manifest,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    unreviewed = replace(
        manifest,
        readings=[
            replace(
                manifest.readings[0],
                source_reading={
                    key: value
                    for key, value in manifest.readings[0].source_reading.items()
                    if key != "review"
                },
            ),
            *manifest.readings[1:],
        ],
    )
    assert not visual_source_manifest_is_reusable(
        unreviewed,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    stale_review = dict(manifest.readings[0].source_reading)
    stale_review["review"] = {
        **stale_review["review"],
        "prompt_content_hash": "f" * 64,
    }
    assert not visual_source_manifest_is_reusable(
        replace(
            manifest,
            readings=[
                replace(manifest.readings[0], source_reading=stale_review),
                *manifest.readings[1:],
            ],
        ),
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    changed_reading = dict(manifest.readings[0].source_reading)
    changed_reading["pages"] = [
        {**changed_reading["pages"][0], "observations": ["Changed after review."]}
    ]
    assert not visual_source_manifest_is_reusable(
        replace(
            manifest,
            readings=[
                replace(manifest.readings[0], source_reading=changed_reading),
                *manifest.readings[1:],
            ],
        ),
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    assert manifest.render_dpi == 360
    assert not visual_source_manifest_is_reusable(
        replace(manifest, render_dpi=180),
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    source.text_response.pages[0] = PdfTextPage(page_number=2, text="Changed page two")
    assert not visual_source_manifest_is_reusable(
        manifest,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    source.text_response.pages[0] = PdfTextPage(page_number=2, text="Page two")
    missing_hint_hash = replace(
        manifest,
        readings=[
            replace(manifest.readings[0], native_page_text_sha256={}),
            *manifest.readings[1:],
        ],
    )
    assert not visual_source_manifest_is_reusable(
        missing_hint_hash,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    stale_page_pdf = replace(
        manifest,
        readings=[
            replace(manifest.readings[0], page_pdf_sha256="f" * 64),
            *manifest.readings[1:],
        ],
    )
    assert not visual_source_manifest_is_reusable(
        stale_page_pdf,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    legacy_page_pdf = replace(
        manifest,
        readings=[
            replace(manifest.readings[0], page_pdf_path="", page_pdf_sha256=""),
            *manifest.readings[1:],
        ],
    )
    assert not visual_source_manifest_is_reusable(
        legacy_page_pdf,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    first, second = manifest.inventories[:2]
    legacy_batch = replace(
        first,
        outcomes={**first.outcomes, **second.outcomes},
        image_paths={**first.image_paths, **second.image_paths},
        image_sha256={**first.image_sha256, **second.image_sha256},
    )
    legacy_manifest = replace(
        manifest, inventories=[legacy_batch, *manifest.inventories[2:]]
    )
    assert not visual_source_manifest_is_reusable(
        legacy_manifest,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    stale = replace(
        manifest,
        readings=[
            replace(manifest.readings[0], prompt_content_hash="f" * 64),
            *manifest.readings[1:],
        ],
    )
    assert not visual_source_manifest_is_reusable(
        stale, source=source, source_identity=source_identity, dependencies=dependencies
    )
    dependencies.hash_file_bundle = lambda request, _ctx: SimpleNamespace(
        file_sha256={
            path: ("a" if path == "source.pdf" else "f") * 64 for path in request.paths
        }
    )
    assert not visual_source_manifest_is_reusable(
        manifest,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    )
    dependencies.hash_file_bundle = lambda request, _ctx: SimpleNamespace(
        file_sha256=dict.fromkeys(request.paths, "f" * 64)
    )
    with pytest.raises(AppError, match="Source PDF hash"):
        visual_source_manifest_is_reusable(
            manifest,
            source=source,
            source_identity=source_identity,
            dependencies=dependencies,
        )


def test_source_evidence_keeps_visual_readings_provisional_and_page_bound(tmp_path):
    source = _source(tmp_path)
    source.runtime.md5 = "source-md5"
    pages = [PdfTextPage(page_number=i, text=f"Native page {i}") for i in range(1, 14)]
    text = " ".join(page.text for page in pages)
    source.text_response = PdfTextExtractResponse(
        schema_version="1.0",
        text=text,
        pages_extracted=13,
        char_count=len(text),
        text_density=len(text) / 13,
        pages=pages,
    )
    source.analysis_pdf_path = "source.pdf"
    source.pdf_context_for_tasks = None
    source_identity = "pdf-sha256:" + "a" * 64
    manifest = prepare_visual_source_manifest(
        source,
        source_identity=source_identity,
        output_dir=str(tmp_path),
        dependencies=_deps(),
        inventory_fn=_inventory,
        reading_fn=_reading,
    )
    spans = build_findings_source_spans(
        source,
        extract_pdf_text=lambda *_: pytest.fail("unexpected extraction"),
        ctx=source.runtime.ctx,
        visual_manifest=manifest,
        visual_source_identity=source_identity,
    )
    visual = [span for span in spans if span.get("visual_kind") == "full_page_reading"]
    assert [span["page"] for span in visual] == [2, 13]
    assert all(span["source_pack"] == "source_pdf_visual" for span in visual)
    assert all(span["verbatim"] is False for span in visual)
    assert all(span["evidence_kind"] == "visual_model_transcription" for span in visual)
    assert all(span["source_identity"] == source_identity for span in visual)
    assert all("Visible text." in span["text"] for span in visual)
    assert "Source uncertainty: The legend is unclear." in visual[0]["text"]
