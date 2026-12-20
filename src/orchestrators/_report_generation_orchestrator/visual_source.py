"""Coordinate provisional full-page source inventory and visual readings."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from src.contracts.report_generation import ReportSourceState
from src.contracts.verified_claims import (
    VisualSourceInventoryResponse,
    VisualSourceManifest,
    VisualSourceReadingRequest,
    VisualSourceReadingResponse,
    source_reading_matches_binding,
)
from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
    inventory_visual_source_pages,
    read_visual_source_pages,
)
from src.utils.errors import AppError
from src.utils.logging import child_context


def prepare_visual_source_manifest(
    source: ReportSourceState,
    *,
    source_identity: str,
    output_dir: str,
    dependencies: VerifiedClaimsVisualDependencies,
    inventory_fn: Callable = inventory_visual_source_pages,
    reading_fn: Callable = read_visual_source_pages,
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

    def request(pages: list[int]) -> VisualSourceReadingRequest:
        return VisualSourceReadingRequest(
            schema_version="1.0",
            source_identity=source_identity,
            report_name=runtime.report_name,
            pdf_path=runtime.local_pdf_path,
            output_dir=output_dir,
            physical_pages=pages,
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

    batches = [
        list(range(start, min(start + 12, count + 1)))
        for start in range(1, count + 1, 12)
    ]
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

    def read(page: int) -> VisualSourceReadingResponse:
        ctx = child_context(
            runtime.ctx, task_id=f"{runtime.ctx.task_id}:reading:{page}"
        )
        result = reading_fn(request([page]), runtime.settings, ctx, dependencies)
        if (
            not isinstance(result, VisualSourceReadingResponse)
            or result.schema_version != "1.0"
            or not source_reading_matches_binding(
                result.source_reading, source_identity, [page]
            )
            or not source_hashes.get(page)
            or result.image_sha256.get(str(page)) != source_hashes[page]
        ):
            raise AppError(
                code="visual_source_reading_binding_invalid",
                message="Visual source reading is incomplete or inventory-mismatched",
                retryable=False,
                context={"physical_page": page},
            )
        return result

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
    )
