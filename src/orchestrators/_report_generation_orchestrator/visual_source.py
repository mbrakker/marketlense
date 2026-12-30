"""Coordinate provisional full-page source inventory and visual readings."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from typing import Callable

from src.contracts.files import FileBundleHashRequest
from src.contracts.pdf_ocr import PdfOcrSplitRequest
from src.contracts.pdf_text import PdfTextExtractRequest
from src.contracts.report_generation import ReportSourceState
from src.contracts.verified_claims import (
    VisualSourceInventoryResponse,
    VisualSourceManifest,
    VisualSourceReadingRequest,
    VisualSourceReadingResponse,
    source_reading_matches_binding,
)
from src.generators.prompt_preparation import prepare_prompt_bundle
from src.generators.verified_claims_canary import (
    VisualAuthorityCanaryConfig,
    default_visual_authority_output_dir,
)
from src.generators.verified_claims_recovery import source_pdf_sha256
from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
    inventory_visual_source_pages,
    read_visual_source_pages,
    review_visual_source_reading,
)
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from src.utils.logging import child_context
from src.utils.run_budget import report_runtime_run_budget

_MAX_NATIVE_HINT_PAGE_CHARS = 12000
_MAX_NATIVE_HINT_SOURCE_CHARS = 5_000_000
_VISUAL_SOURCE_RENDER_DPI = 360


def _native_page_hints(source: ReportSourceState, dependencies) -> dict[str, str]:
    """Read bounded, untrusted text hints from the original source PDF."""
    runtime = source.runtime
    extracted = getattr(source, "text_response", None)
    extractor = getattr(dependencies, "extract_pdf_text", None)
    if extractor is not None:
        extracted = extractor(
            PdfTextExtractRequest(
                schema_version="1.0",
                path=runtime.local_pdf_path,
                max_pages=source.info_response.page_count,
                max_chars=_MAX_NATIVE_HINT_SOURCE_CHARS,
            ),
            child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:native_hints"),
        )
    hints = {}
    for page in getattr(extracted, "pages", ()) or ():
        number = getattr(page, "page_number", 0)
        text = getattr(page, "text", "")
        if (
            type(number) is not int
            or not 1 <= number <= source.info_response.page_count
            or not isinstance(text, str)
        ):
            continue
        if len(text) > _MAX_NATIVE_HINT_PAGE_CHARS:
            text = (
                text[:7500] + "\n[... native extraction truncated ...]\n" + text[-4500:]
            )
        hints[str(number)] = text
    return hints


def visual_source_manifest_from_payload(
    payload: object, *, page_count: int
) -> VisualSourceManifest | None:
    """Restore only a structurally complete manifest; reuse needs further checks."""

    if not isinstance(payload, dict) or payload.get("schema_version") != "1.0":
        return None
    identity = payload.get("source_identity")
    if (
        not isinstance(identity, str)
        or not re.search(
            r"(?:^|[|,; ])pdf-sha256[:=][0-9a-f]{64}(?:$|[|,; ])", identity, re.I
        )
        or type(page_count) is not int
        or page_count <= 0
        or type(payload.get("page_count")) is not int
        or payload.get("page_count") != page_count
        or not isinstance(payload.get("inventories"), list)
        or not isinstance(payload.get("readings"), list)
    ):
        return None
    try:
        inventories = [
            VisualSourceInventoryResponse(**item) for item in payload["inventories"]
        ]
        readings = [VisualSourceReadingResponse(**item) for item in payload["readings"]]
    except (TypeError, ValueError):
        return None
    outcomes: dict[str, str] = {}
    image_hashes: dict[str, str] = {}
    for batch in inventories:
        if (
            batch.schema_version != "1.0"
            or batch.source_identity != identity
            or not isinstance(batch.outcomes, dict)
            or not batch.outcomes
            or not isinstance(batch.image_paths, dict)
            or not isinstance(batch.image_sha256, dict)
            or set(batch.outcomes) != set(batch.image_paths)
            or set(batch.outcomes) != set(batch.image_sha256)
            or set(batch.outcomes) & set(outcomes)
            or not isinstance(batch.prompt_content_hash, str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", batch.prompt_content_hash)
            or not isinstance(batch.execution_identity, str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", batch.execution_identity)
        ):
            return None
        for page, outcome in batch.outcomes.items():
            if (
                not isinstance(page, str)
                or not page.isascii()
                or not page.isdigit()
                or str(int(page)) != page
                or not 1 <= int(page) <= page_count
                or not isinstance(outcome, str)
                or outcome not in {"chart_or_table", "no_chart_or_table", "unresolved"}
                or not isinstance(batch.image_paths[page], str)
                or not batch.image_paths[page]
                or not isinstance(batch.image_sha256[page], str)
                or not re.fullmatch(r"[0-9a-fA-F]{64}", batch.image_sha256[page])
            ):
                return None
        outcomes.update(batch.outcomes)
        image_hashes.update(batch.image_sha256)
    if set(outcomes) != {str(page) for page in range(1, page_count + 1)}:
        return None
    selected = {
        page for page, outcome in outcomes.items() if outcome != "no_chart_or_table"
    }
    seen: set[str] = set()
    for reading in readings:
        if (
            reading.schema_version != "1.0"
            or not isinstance(reading.image_paths, dict)
            or len(reading.image_paths) != 1
            or not isinstance(reading.image_sha256, dict)
            or set(reading.image_paths) != set(reading.image_sha256)
            or not isinstance(reading.prompt_content_hash, str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", reading.prompt_content_hash)
            or not isinstance(reading.execution_identity, str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", reading.execution_identity)
        ):
            return None
        page = next(iter(reading.image_paths))
        if (
            page not in selected
            or page in seen
            or not isinstance(reading.image_paths[page], str)
            or not reading.image_paths[page]
            or reading.image_sha256[page] != image_hashes[page]
            or not isinstance(reading.source_reading, dict)
            or not source_reading_matches_binding(
                reading.source_reading, identity, [int(page)]
            )
        ):
            return None
        seen.add(page)
    if selected != seen:
        return None
    return VisualSourceManifest(
        schema_version="1.0",
        source_identity=identity,
        page_count=page_count,
        inventories=inventories,
        readings=readings,
        render_dpi=payload.get("render_dpi", 0),
    )


def visual_source_manifest_is_reusable(
    manifest: VisualSourceManifest,
    *,
    source: ReportSourceState,
    source_identity: str,
    dependencies: VerifiedClaimsVisualDependencies,
) -> bool:
    """Check complete retained data against source bytes and current model policy."""

    if (
        not isinstance(manifest, VisualSourceManifest)
        or manifest.source_identity != source_identity
        or manifest.render_dpi != _VISUAL_SOURCE_RENDER_DPI
        or visual_source_manifest_from_payload(
            asdict(manifest), page_count=source.info_response.page_count
        )
        is None
    ):
        return False
    expected_source = source_pdf_sha256(source_identity)
    if not expected_source:
        return False
    runtime = source.runtime
    bundles = {}
    for namespace in (
        "report_vs/validate/visual_source_inventory",
        "report_vs/validate/visual_source_reading",
        "report_vs/validate/visual_source_reading_review",
    ):
        bundle = prepare_prompt_bundle(
            namespace=namespace,
            settings=runtime.settings,
            ctx=runtime.ctx,
            prompt_client=dependencies,
            user_variables={
                "image_page_map": "image 1 = physical PDF page 1",
                "provisional_reading_json": "{}",
            },
        )
        if (
            not bundle.resolved_model.lower()
            .removeprefix("openai/")
            .startswith("gpt-6-luna")
            or bundle.effective_reasoning_effort.lower() != "high"
        ):
            return False
        bundles[namespace] = bundle
    inventory = bundles["report_vs/validate/visual_source_inventory"]
    reading = bundles["report_vs/validate/visual_source_reading"]
    review = bundles["report_vs/validate/visual_source_reading_review"]
    if any(
        len(item.outcomes) != 1
        or item.prompt_content_hash != inventory.prompt_content_hash
        or item.execution_identity != inventory.execution_identity.execution_identity
        for item in manifest.inventories
    ) or any(
        item.prompt_content_hash != reading.prompt_content_hash
        or item.execution_identity != reading.execution_identity.execution_identity
        for item in manifest.readings
    ):
        return False
    for reviewed_item in manifest.readings:
        review_metadata = reviewed_item.source_reading.get("review")
        if (
            not isinstance(review_metadata, dict)
            or review_metadata.get("prompt_content_hash") != review.prompt_content_hash
            or review_metadata.get("execution_identity")
            != review.execution_identity.execution_identity
            or not isinstance(review_metadata.get("request_id"), str)
            or not review_metadata["request_id"].strip()
            or not isinstance(review_metadata.get("input_page_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", review_metadata["input_page_sha256"])
            or type(review_metadata.get("change_count")) is not int
            or review_metadata["change_count"] < 0
            or review_metadata.get("reviewed_page_sha256")
            != sha256_json(reviewed_item.source_reading["pages"][0])
        ):
            return False
    source_hash = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=[runtime.local_pdf_path]),
        runtime.ctx,
    )
    if (
        getattr(source_hash, "file_sha256", {}).get(runtime.local_pdf_path, "").lower()
        != expected_source
    ):
        raise AppError(
            code="verified_claims_source_pdf_hash_mismatch",
            message="Source PDF hash does not match the expected source identity",
            retryable=False,
        )
    native_hints = _native_page_hints(source, dependencies)
    for reading_item in manifest.readings:
        page = next(iter(reading_item.image_paths))
        expected_hint = sha256(native_hints.get(page, "").encode("utf-8")).hexdigest()
        if (
            reading_item.native_page_text_sha256 != {page: expected_hint}
            or not isinstance(reading_item.page_pdf_path, str)
            or not reading_item.page_pdf_path
            or not isinstance(reading_item.page_pdf_sha256, str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", reading_item.page_pdf_sha256)
        ):
            return False
    expected_images: dict[str, str] = {}
    items: list[VisualSourceInventoryResponse | VisualSourceReadingResponse] = [
        *manifest.inventories,
        *manifest.readings,
    ]
    for item in items:
        for page, path in item.image_paths.items():
            digest = item.image_sha256[page].lower()
            if path in expected_images and expected_images[path] != digest:
                return False
            expected_images[path] = digest
    for item in manifest.readings:
        path = item.page_pdf_path
        digest = item.page_pdf_sha256.lower()
        if path in expected_images and expected_images[path] != digest:
            return False
        expected_images[path] = digest
    paths = list(expected_images)
    for offset in range(0, len(paths), 12):
        batch = paths[offset : offset + 12]
        try:
            hashes = dependencies.hash_file_bundle(
                FileBundleHashRequest(schema_version="1.0", paths=batch), runtime.ctx
            )
        except AppError as error:
            if error.code == "file_not_found":
                return False
            raise
        actual = getattr(hashes, "file_sha256", {})
        if not isinstance(actual, dict) or any(
            str(actual.get(path, "")).lower() != expected_images[path] for path in batch
        ):
            return False
    return True


def prepare_visual_source_manifest(
    source: ReportSourceState,
    *,
    source_identity: str,
    output_dir: str,
    dependencies: VerifiedClaimsVisualDependencies,
    inventory_fn: Callable = inventory_visual_source_pages,
    reading_fn: Callable = read_visual_source_pages,
    review_fn: Callable = review_visual_source_reading,
) -> VisualSourceManifest:
    """Inventory every original page and read each chart or uncertain page."""

    runtime = source.runtime
    count = source.info_response.page_count
    if type(count) is not int or count <= 0:
        raise AppError(
            code="visual_source_page_count_invalid",
            message="Visual source preparation requires a physical page count",
            retryable=False,
        )
    workers = max(1, min(4, runtime.report_worker_limit))
    native_hints = _native_page_hints(source, dependencies)

    def request(
        pages: list[int], *, page_pdf_path: str = "", page_pdf_sha256: str = ""
    ) -> VisualSourceReadingRequest:
        return VisualSourceReadingRequest(
            schema_version="1.0",
            source_identity=source_identity,
            report_name=runtime.report_name,
            pdf_path=runtime.local_pdf_path,
            output_dir=output_dir,
            physical_pages=pages,
            dpi=_VISUAL_SOURCE_RENDER_DPI,
            page_pdf_path=page_pdf_path,
            page_pdf_sha256=page_pdf_sha256,
            native_page_text={
                str(page): native_hints.get(str(page), "") for page in pages
            },
        )

    def inventory(pages: list[int]) -> VisualSourceInventoryResponse:
        ctx = child_context(
            runtime.ctx, task_id=f"{runtime.ctx.task_id}:inventory:{pages[0]}"
        )
        result = inventory_fn(request(pages), runtime.settings, ctx, dependencies)
        if (
            not isinstance(result, VisualSourceInventoryResponse)
            or result.schema_version != "1.0"
            or result.source_identity != source_identity
            or set(result.outcomes) != {str(page) for page in pages}
            or set(result.image_sha256) != {str(page) for page in pages}
            or set(result.image_paths) != {str(page) for page in pages}
            or any(
                not isinstance(outcome, str)
                or outcome not in {"chart_or_table", "no_chart_or_table", "unresolved"}
                for outcome in result.outcomes.values()
            )
        ):
            raise AppError(
                code="visual_source_inventory_binding_invalid",
                message="Visual source inventory is incomplete or source-mismatched",
                retryable=False,
            )
        return result

    batches = [[page] for page in range(1, count + 1)]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        inventories: list[VisualSourceInventoryResponse] = []
        for offset in range(0, len(batches), workers):
            inventories.extend(
                executor.map(inventory, batches[offset : offset + workers])
            )
    outcomes = {
        int(page): outcome
        for item in inventories
        for page, outcome in item.outcomes.items()
    }
    source_hashes = {
        int(page): digest
        for item in inventories
        for page, digest in item.image_sha256.items()
    }
    selected = [
        page for page in range(1, count + 1) if outcomes[page] != "no_chart_or_table"
    ]
    page_pdfs: dict[int, tuple[str, str]] = {}
    if selected:
        split_pdf = getattr(dependencies, "split_pdf_for_ocr", None)
        if split_pdf is None:
            raise AppError(
                code="visual_source_page_pdf_split_missing",
                message="Visual source preparation requires source-page PDF splitting",
                retryable=False,
            )
        split_result = split_pdf(
            PdfOcrSplitRequest(
                schema_version="1.0",
                source_pdf_path=runtime.local_pdf_path,
                output_dir=str(Path(output_dir) / "source-page-pdfs"),
                chunk_page_count=1,
            ),
            child_context(
                runtime.ctx, task_id=f"{runtime.ctx.task_id}:source-page-pdfs"
            ),
        )
        chunks = getattr(split_result, "chunks", None)
        if (
            not isinstance(chunks, list)
            or len(chunks) != count
            or any(
                getattr(chunk, "source_pdf_path", None) != runtime.local_pdf_path
                or getattr(chunk, "chunk_index", None) != index
                or getattr(chunk, "start_page_number", None) != index
                or getattr(chunk, "end_page_number", None) != index
                or getattr(chunk, "page_count", None) != 1
                or not isinstance(getattr(chunk, "chunk_pdf_path", None), str)
                or not chunk.chunk_pdf_path
                for index, chunk in enumerate(chunks or [], start=1)
            )
        ):
            raise AppError(
                code="visual_source_page_pdf_mapping_invalid",
                message="Source-page PDF chunks have an invalid physical-page mapping",
                retryable=False,
            )
        paths = [chunks[page - 1].chunk_pdf_path for page in selected]
        if len(set(paths)) != len(paths):
            raise AppError(
                code="visual_source_page_pdf_mapping_invalid",
                message="Source-page PDF chunks must have distinct paths",
                retryable=False,
            )
        digests: dict[str, str] = {}
        hash_paths = [runtime.local_pdf_path, *paths]
        for offset in range(0, len(hash_paths), 12):
            hashes = dependencies.hash_file_bundle(
                FileBundleHashRequest(
                    schema_version="1.0", paths=hash_paths[offset : offset + 12]
                ),
                runtime.ctx,
            )
            digests.update(getattr(hashes, "file_sha256", {}))
        if str(digests.get(runtime.local_pdf_path, "")).lower() != source_pdf_sha256(
            source_identity
        ):
            raise AppError(
                code="verified_claims_source_pdf_hash_mismatch",
                message="Source PDF hash does not match the expected source identity",
                retryable=False,
            )
        for page, path in zip(selected, paths, strict=True):
            digest = str(digests.get(path, "")).lower()
            if not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise AppError(
                    code="visual_source_page_pdf_hash_missing",
                    message="Source-page PDF digest is missing",
                    retryable=False,
                )
            page_pdfs[page] = (path, digest)

    def read(page: int) -> VisualSourceReadingResponse:
        ctx = child_context(
            runtime.ctx, task_id=f"{runtime.ctx.task_id}:reading:{page}"
        )
        pdf_path, pdf_digest = page_pdfs[page]
        page_request = request(
            [page], page_pdf_path=pdf_path, page_pdf_sha256=pdf_digest
        )
        result = reading_fn(
            page_request,
            runtime.settings,
            ctx,
            dependencies,
        )
        if (
            not isinstance(result, VisualSourceReadingResponse)
            or result.schema_version != "1.0"
            or not source_reading_matches_binding(
                result.source_reading, source_identity, [page]
            )
            or not source_hashes.get(page)
            or result.image_sha256.get(str(page)) != source_hashes[page]
            or result.page_pdf_path != pdf_path
            or result.page_pdf_sha256 != pdf_digest
            or result.native_page_text_sha256
            != {
                str(page): sha256(
                    native_hints.get(str(page), "").encode("utf-8")
                ).hexdigest()
            }
        ):
            raise AppError(
                code="visual_source_reading_binding_invalid",
                message="Visual source reading is incomplete or inventory-mismatched",
                retryable=False,
                context={"physical_page": page},
            )
        reviewed = review_fn(page_request, result, runtime.settings, ctx, dependencies)
        if (
            not isinstance(reviewed, VisualSourceReadingResponse)
            or replace(reviewed, source_reading=result.source_reading) != result
            or not source_reading_matches_binding(
                reviewed.source_reading, source_identity, [page]
            )
            or not isinstance(reviewed.source_reading.get("review"), dict)
        ):
            raise AppError(
                code="visual_source_review_binding_invalid",
                message="Source reading review changed the source binding",
                retryable=False,
                context={"physical_page": page},
            )
        return reviewed

    with ThreadPoolExecutor(max_workers=workers) as executor:
        readings: list[VisualSourceReadingResponse] = []
        for offset in range(0, len(selected), workers):
            readings.extend(executor.map(read, selected[offset : offset + workers]))
    return VisualSourceManifest(
        schema_version="1.0",
        source_identity=source_identity,
        page_count=count,
        inventories=inventories,
        readings=readings,
        render_dpi=_VISUAL_SOURCE_RENDER_DPI,
    )


def ensure_visual_source_manifest(
    source: ReportSourceState,
    *,
    source_identity: str,
    output_dir: str,
    dependencies: VerifiedClaimsVisualDependencies,
) -> ReportSourceState:
    """Reuse a compatible source manifest or rebuild it for this processing run."""

    manifest = source.visual_manifest
    if manifest is not None and visual_source_manifest_is_reusable(
        manifest,
        source=source,
        source_identity=source_identity,
        dependencies=dependencies,
    ):
        return source
    return replace(
        source,
        visual_manifest=prepare_visual_source_manifest(
            source,
            source_identity=source_identity,
            output_dir=output_dir,
            dependencies=dependencies,
        ),
    )


def ensure_canary_visual_source(
    source: ReportSourceState, config: VisualAuthorityCanaryConfig
) -> ReportSourceState:
    """Prepare or safely reuse visual context for a verified processing run."""

    runtime = source.runtime
    dependencies = config.dependencies or VerifiedClaimsVisualDependencies.default()
    dependencies = replace(dependencies, run_budget=report_runtime_run_budget(runtime))
    root = config.output_dir or default_visual_authority_output_dir(
        runtime.settings.output_dir
    )
    run_key = sha256_json(
        {
            "run_id": runtime.ctx.run_id,
            "task_id": runtime.ctx.task_id,
            "source_identity": config.source_identity,
        }
    )[:20]
    return ensure_visual_source_manifest(
        source,
        source_identity=config.source_identity,
        output_dir=str(Path(root) / run_key),
        dependencies=dependencies,
    )
