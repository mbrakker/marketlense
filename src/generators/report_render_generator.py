from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from src.contracts.cover_images import CoverImageGenerationRequest, CoverImageReport
from src.contracts.files import (
    FileBundleHashRequest,
    FileExistsRequest,
    FileStatRequest,
    ReadJsonRequest,
    ReadTextRequest,
)
from src.contracts.ingest import IngestOutcome
from src.contracts.report_analysis import (
    AnalysisGenerationByIdReadRequest,
    AnalysisGenerationReadRequest,
    AnalysisPackPathRequest,
    AnalysisStorePackRequest,
)
from src.contracts.report_assets import PreviewRequest, PreviewResponse, RenderRequest
from src.contracts.report_cards import (
    CardCoverAssetSet,
    CoverFingerprint,
    CoverFingerprintProjectionRequest,
    ReportCardManifest,
    ReportCardManifestRequest,
    ReportCardManifestWriteRequest,
)
from src.contracts.report_generation import (
    ReportAnalysisState,
    ReportRuntimeState,
    ReportSelectionState,
    ReportSourceState,
)
from src.contracts.report_store import (
    ReportMetadataGetRequest,
    ReportMetadataUpsertRequest,
)
from src.contracts.run_context import RunContext
from src.contracts.semantic_ids import ReportId
from src.generators.claim_validation_generator import (
    materialize_retained_claim_package,
)
from src.generators.evidence_packs.common import derive_publisher_from_document_text
from src.generators.publish_readiness_generator import (
    evaluate_publish_readiness,
    publish_readiness_payload,
)
from src.generators.report_card_projection import (
    build_cover_fingerprint,
    build_report_card_manifest,
)
from src.generators.report_generation_dependencies import ReportRenderDependencies
from src.generators.report_generation_shared import (
    html_cache_key,
    logger,
    read_cache_json,
    write_cache_json,
)
from src.generators.report_title_resolution_generator import is_generic_report_title
from src.services import report_analysis_store_service
from src.utils.analysis_family import family_is_abstained
from src.utils.cache_utils import sha256_json
from src.utils.clock import utc_now_iso
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event
from src.utils.slugify import slugify
from src.utils.time_period import normalize_time_period
from src.utils.verified_facts import (
    build_verified_authority_context,
    verified_facts_mode,
    verified_source_identity_matches_runtime,
)

_GENERATED_REPORT_TITLE = re.compile(
    r"^[0-9a-f]{32,64}(?:[-_.](?:pdf|report))?$", re.IGNORECASE
)
_SOURCE_ID_TITLE = re.compile(r"^source[-_:][A-Za-z0-9_-]{20,}$", re.IGNORECASE)
_GENERIC_PUBLIC_TITLES = {
    "document",
    "microsoft powerpoint",
    "microsoft word",
    "pdf",
    "presentation",
    "powerpoint presentation",
    "report",
    "slide deck",
    "untitled",
}
_HTML_RENDER_CONTRACT_VERSION = "2.2"


def _render_build_provenance(
    runtime: ReportRuntimeState,
    analysis: ReportAnalysisState,
) -> dict[str, str]:
    """Expose existing run and lineage identities in the rendered review artifact."""
    authority = analysis.verified_authority_context
    factual_evidence_packs = (
        authority.evidence_packs if authority is not None else analysis.evidence_packs
    )
    artifact_hash = sha256_json(
        {
            "artifacts": analysis.artifacts_payload or {},
            "evidence_packs": factual_evidence_packs or {},
            "validation": (
                analysis.validation_report.to_dict()
                if analysis.validation_report is not None
                else {}
            ),
        }
    )
    return {
        "git_sha": str(runtime.ctx.producer_commit_sha or "unknown"),
        "generation_run_id": str(runtime.ctx.run_id or "unknown"),
        "validation_run_id": str(runtime.ctx.validation_run_id or "unknown"),
        "source_id": (
            authority.source_identity
            if authority is not None
            else str(runtime.ctx.source_identity_id or "").strip() or "unknown"
        ),
        "source_md5": str(runtime.md5 or "unknown"),
        "artifact_hash": artifact_hash or "unknown",
        "generation_profile": str(
            runtime.execution_plan_intent or runtime.ctx.configuration_hash or "unknown"
        ),
        "generated_at_utc": utc_now_iso(),
    }


def _publication_date(runtime: ReportRuntimeState) -> str:
    """Return only publisher-provenanced dates for report-card rendering."""
    metadata = runtime.source_publication_metadata
    status = str(getattr(metadata, "evidence_status", "unknown") or "unknown")
    publication_date = str(getattr(metadata, "publication_date", "") or "").strip()
    if status == "verified" and publication_date:
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="report_card_publication_date_sourced",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "source_record_id": int(
                        getattr(metadata, "source_record_id", 0) or 0
                    ),
                    "precision": str(
                        getattr(metadata, "publication_date_precision", "") or ""
                    ),
                    "evidence_kind": str(getattr(metadata, "evidence_kind", "") or ""),
                    "evidence_locator": str(
                        getattr(metadata, "evidence_locator", "") or ""
                    ),
                    "evidence_value_hash": str(
                        getattr(metadata, "evidence_value_hash", "") or ""
                    ),
                },
            )
        )
        return publication_date
    if status in {"conflicting", "invalid"}:
        raise AppError(
            code="source_publication_metadata_not_renderable",
            message="Publisher publication metadata is invalid or contradictory",
            retryable=False,
            context={
                "evidence_status": status,
                "source_record_id": int(getattr(metadata, "source_record_id", 0) or 0),
            },
        )
    logger.info(
        log_event(
            runtime.ctx,
            role="generator",
            event="report_card_publication_date_absent",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "display_state": "omitted",
                "reason": f"source_metadata_{status}",
            },
        )
    )
    return ""


def _public_source_note(runtime: ReportRuntimeState) -> str:
    """Build concise public attribution without exposing confidence mechanics."""
    identity = runtime.source_identity
    title = unquote(str(getattr(identity, "canonical_title", "") or "")).strip()
    publisher = str(getattr(identity, "publisher_name", "") or "").strip()
    if publisher and title:
        note = f"Source: {publisher} — {title}"
    elif title:
        note = f"Source: {title}"
    else:
        return ""
    roles = getattr(identity, "provenance_roles", None)
    authors = tuple(getattr(roles, "author_names", ()) or ())
    providers = tuple(getattr(roles, "data_provider_names", ()) or ())
    if authors:
        note = f"{note}; by {authors[0]}"
    if providers:
        note = f"{note}. Underlying data: {', '.join(providers)}"
    if str(
        getattr(identity, "identity_status", "") or ""
    ).casefold() == "resolved" and not _verified_public_source_url(runtime):
        return f"{note} — Source URL: Not available"
    return note


def _safe_public_source_url(value: object) -> str:
    url = str(value or "").strip()
    parsed = urlsplit(url)
    return (
        url
        if parsed.scheme in {"http", "https"}
        and parsed.netloc
        and parsed.hostname
        and parsed.hostname.casefold()
        not in {"drive.google.com", "localhost", "127.0.0.1", "::1"}
        else ""
    )


def _relative_cover_assets(
    assets: CardCoverAssetSet,
    report_output_dir: Path,
    content_sha256_by_size: dict[str, str],
) -> CardCoverAssetSet:
    root = report_output_dir.resolve()
    payload = asdict(assets)
    for size in ("small", "medium", "large"):
        output_path = Path(str(payload[size]["output_path"]))
        if output_path.is_absolute():
            try:
                relative = output_path.resolve().relative_to(root)
            except ValueError as exc:
                raise AppError(
                    code="cover_asset_set_incomplete",
                    message=(
                        "Cover assets must be stored inside the report output directory"
                    ),
                    retryable=False,
                    context={"size": size, "output_path": str(output_path)},
                ) from exc
        else:
            relative = output_path
        if relative.is_absolute() or ".." in relative.parts:
            raise AppError(
                code="cover_asset_set_incomplete",
                message="Cover asset paths must be report-relative",
                retryable=False,
                context={"size": size, "output_path": str(output_path)},
            )
        payload[size]["output_path"] = relative.as_posix()
        payload[size]["content_sha256"] = content_sha256_by_size[size]
    return CardCoverAssetSet.from_dict(payload)


def _cover_asset_checksums(
    assets: CardCoverAssetSet,
    report_output_dir: Path,
    dependencies: ReportRenderDependencies,
    ctx: RunContext,
) -> dict[str, str]:
    root = report_output_dir.resolve()
    paths_by_size: dict[str, str] = {}
    for size in ("small", "medium", "large"):
        asset_path = Path(getattr(assets, size).output_path)
        resolved_path = (
            asset_path.resolve()
            if asset_path.is_absolute()
            else (root / asset_path).resolve()
        )
        try:
            resolved_path.relative_to(root)
        except ValueError as exc:
            raise AppError(
                code="cover_asset_set_incomplete",
                message=(
                    "Cover assets must be stored inside the report output directory"
                ),
                retryable=False,
                context={"size": size},
            ) from exc
        paths_by_size[size] = str(resolved_path)
    hashes = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=list(paths_by_size.values())),
        ctx,
    ).file_sha256
    checksums = {size: hashes.get(path, "") for size, path in paths_by_size.items()}
    if any(
        len(checksum) != 64
        or any(character not in "0123456789abcdef" for character in checksum)
        for checksum in checksums.values()
    ):
        raise AppError(
            code="cover_asset_checksum_missing",
            message="Checksums for all generated cover assets are required",
            retryable=False,
        )
    return checksums


def _artifact_insights(artifacts: dict) -> tuple[dict[str, object], ...]:
    value = artifacts.get("insights_final")
    if isinstance(value, dict):
        value = value.get("insights_final")
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, dict))


def _report_card_manifest_request(
    *,
    runtime: ReportRuntimeState,
    analysis: ReportAnalysisState,
    title: str,
    publisher: str,
    published_date: str,
    region: str,
    covered_period: str | None,
    fingerprint: CoverFingerprint,
    covers: CardCoverAssetSet,
    cover_style_hash: str,
) -> ReportCardManifestRequest:
    artifacts_payload = analysis.artifacts_payload or {}
    summary = artifacts_payload.get("summary")
    if not isinstance(summary, dict):
        summary = {}
    source_identity = runtime.source_identity
    return ReportCardManifestRequest(
        schema_version="1.0",
        title=title,
        publisher=publisher,
        published_date=published_date,
        region=region,
        covered_period=covered_period or "",
        tldr_compact=str(summary.get("card_tldr_compact") or ""),
        tldr_standard=str(summary.get("tldr") or ""),
        insights_final=_artifact_insights(artifacts_payload),
        summary_abstained=family_is_abstained(artifacts_payload, "summary"),
        fingerprint=fingerprint,
        covers=covers,
        source_title=str(getattr(source_identity, "canonical_title", "") or "").strip(),
        source_url=_safe_public_source_url(
            getattr(
                source_identity,
                "canonical_landing_page_url",
                runtime.source_url,
            )
            or runtime.source_url
        ),
        source_note=_public_source_note(runtime),
        source_metadata_hash=str(
            getattr(source_identity, "source_metadata_hash", "") or ""
        ).strip(),
        source_identity_status=str(
            getattr(source_identity, "identity_status", "unknown") or "unknown"
        ).strip(),
        source_publication_date_status=str(
            getattr(source_identity, "publication_date_status", "unknown") or "unknown"
        ).strip(),
        cover_style_hash=cover_style_hash,
    )


def _report_card_assets_exist(
    manifest: ReportCardManifest,
    report_output_dir: Path,
    dependencies: ReportRenderDependencies,
    ctx: RunContext,
) -> bool:
    root = report_output_dir.resolve()
    asset_paths: list[str] = []
    for asset in (manifest.covers.small, manifest.covers.medium, manifest.covers.large):
        if not asset.content_sha256:
            return False
        asset_path = Path(asset.output_path)
        if asset_path.is_absolute() or ".." in asset_path.parts:
            return False
        resolved_path = (root / asset_path).resolve()
        try:
            resolved_path.relative_to(root)
        except ValueError:
            return False
        stat = dependencies.file_stat(
            FileStatRequest(schema_version="1.0", path=str(resolved_path)), ctx
        )
        if not stat.exists or not stat.is_file:
            return False
        asset_paths.append(str(resolved_path))
    checksums = dependencies.hash_file_bundle(
        FileBundleHashRequest(schema_version="1.0", paths=asset_paths), ctx
    ).file_sha256
    return all(
        checksums.get(path) == asset.content_sha256
        for path, asset in zip(
            asset_paths,
            (manifest.covers.small, manifest.covers.medium, manifest.covers.large),
            strict=True,
        )
    )


def _render_only_reuse_outcome(
    *,
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
    dependencies: ReportRenderDependencies,
    html_path: str,
    manifest_path: str,
    build_provenance: dict[str, str],
) -> IngestOutcome:
    (
        readiness_path,
        readiness_status,
        retained_claim_path,
        materialization_failure_code,
    ) = _persist_publish_readiness(
        runtime=runtime,
        source=source,
        analysis=analysis,
        dependencies=dependencies,
        final_html_path=html_path,
        report_card_manifest_path=manifest_path,
        build_provenance=build_provenance,
    )
    logger.info(
        log_event(
            runtime.ctx,
            role="generator",
            event="report_card_assets_reused_for_render_only",
            module=logger.name,
            fields={"file_id": runtime.file.file_id, "manifest_available": True},
        )
    )
    return IngestOutcome(
        schema_version="1.1",
        file_id=runtime.file.file_id,
        name=runtime.file_name,
        md5=runtime.md5,
        html_path=html_path,
        status=(
            "error"
            if materialization_failure_code or readiness_status != "pass"
            else "processed"
        ),
        error=materialization_failure_code
        or ("publish_readiness_failed" if readiness_status != "pass" else None),
        publish_readiness_status=readiness_status,
        vector_store_id=analysis.vector_store_id,
        vector_store_status=analysis.vector_store_status,
        indexed_at_utc=analysis.indexed_at_utc,
        openai_file_id=analysis.openai_file_id,
        evidence_packs={
            **analysis.evidence_paths,
            **(
                {"retained_claim_validation": retained_claim_path}
                if retained_claim_path
                else {}
            ),
            "publish_readiness": readiness_path,
        },
        vector_store_last_error=analysis.last_error,
        text_validation_status=source.text_validation_status,
        text_validation_reason=source.text_validation_reason,
        text_validation_pages=source.text_validation_pages,
        ocr_fallback_used=source.ocr_fallback_used,
        ocr_pdf_path=source.ocr_pdf_path or None,
        report_card_manifest_path=manifest_path,
    )


def _is_card_contract_error(exc: AppError) -> bool:
    return exc.code.startswith("card_") or exc.code in {
        "cover_fingerprint_invalid",
        "cover_asset_set_incomplete",
        "public_metadata_governance_blocked",
    }


def _is_generated_report_title(value: object) -> bool:
    title = str(value or "").strip()
    return bool(
        _GENERATED_REPORT_TITLE.fullmatch(title) or _SOURCE_ID_TITLE.fullmatch(title)
    )


def _is_runtime_generated_title(runtime: ReportRuntimeState, value: object) -> bool:
    title = str(value or "").strip()
    if _is_generated_report_title(title):
        return True
    file_id = str(runtime.file.file_id or "").strip()
    if not title or not file_id:
        return False
    aliases = {file_id.casefold(), slugify(file_id).casefold()}
    for runtime_name in (runtime.file_name, runtime.report_name):
        raw_name = str(runtime_name or "").strip().casefold()
        if raw_name:
            aliases.add(raw_name.removesuffix(".pdf"))
            aliases.add(slugify(raw_name).casefold())
    normalized = title.casefold().removesuffix(".pdf")
    return normalized in aliases or any(
        normalized == f"{alias}-pdf" for alias in aliases
    )


def _resolved_identity_title(runtime: ReportRuntimeState) -> str:
    identity = runtime.source_identity
    if str(getattr(identity, "identity_status", "") or "").casefold() != "resolved":
        return ""
    title = unquote(str(getattr(identity, "canonical_title", "") or "")).strip()
    return "" if _is_unusable_public_title(runtime, title) else title


def _is_unusable_public_title(runtime: ReportRuntimeState, value: object) -> bool:
    title = unquote(str(value or "")).strip()
    return (
        not title
        or _is_runtime_generated_title(runtime, title)
        or is_generic_report_title(title)
        or (title.casefold() in _GENERIC_PUBLIC_TITLES)
    )


def _humanized_source_title(value: object) -> str:
    """Turn an acquired source filename into a readable, publisher-neutral title."""
    raw = unquote(str(value or "")).strip().replace("\\", "/").rsplit("/", 1)[-1]
    raw = re.sub(r"\.pdf$", "", raw, flags=re.IGNORECASE)
    if not raw or _is_generated_report_title(raw):
        return ""
    title = re.sub(r"[._-]+", " ", raw)
    title = " ".join(title.split())
    return "" if title.casefold() in _GENERIC_PUBLIC_TITLES else title


def _source_title_fallback(runtime: ReportRuntimeState) -> str:
    identity = runtime.source_identity
    for value in (
        getattr(identity, "canonical_title", ""),
        runtime.report_title,
        runtime.file_name,
        getattr(runtime.file, "name", ""),
    ):
        title = _humanized_source_title(value)
        if title:
            return title
    return ""


def _resolved_identity_publisher(runtime: ReportRuntimeState) -> str:
    identity = runtime.source_identity
    if str(getattr(identity, "identity_status", "") or "").casefold() != "resolved":
        return ""
    return str(getattr(identity, "publisher_name", "") or "").strip()


def _resolved_identity_author(runtime: ReportRuntimeState) -> tuple[str, str]:
    identity = runtime.source_identity
    if str(getattr(identity, "identity_status", "") or "").casefold() != "resolved":
        return "", "unknown"
    roles = getattr(identity, "provenance_roles", None)
    names = tuple(getattr(roles, "author_names", ()) or ())
    return (
        str(names[0]).strip() if names else "",
        str(getattr(roles, "author_kind", "unknown") or "unknown"),
    )


def _source_derived_publisher(analysis: ReportAnalysisState) -> str:
    doc_map = analysis.evidence_packs.get("doc_map") or {}
    if not isinstance(doc_map, dict):
        return ""
    publisher = str(doc_map.get("publisher") or "").strip()
    if publisher:
        return publisher
    return derive_publisher_from_document_text(
        " ".join(
            part
            for part in (
                str(doc_map.get("title") or "").strip(),
                str(doc_map.get("summary") or "").strip(),
            )
            if part
        )
    )


def _resolved_render_title(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    candidate: object,
) -> str:
    title = str(candidate or runtime.report_title).strip()
    if not _is_unusable_public_title(runtime, title):
        return title
    identity_title = _resolved_identity_title(runtime)
    if identity_title:
        return identity_title
    metadata_title = unquote(
        str(source.info_response.metadata.get("Title") or "")
    ).strip()
    if not _is_unusable_public_title(runtime, metadata_title):
        return metadata_title
    return ""


def _resolved_report_title(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
    candidate: object | None = None,
) -> str:
    source_resolution = source.title_resolution
    source_title = str(getattr(source_resolution, "title", "") or "").strip()
    if _has_usable_explicit_source_title(source_resolution):
        return source_title
    citation_title = (
        _source_grounded_citation_title(analysis, source_title)
        if str(getattr(source_resolution, "candidate_source", "") or "") == "filename"
        else ""
    )
    if citation_title:
        return citation_title
    if source_title or source_resolution.candidates or source_resolution.issues:
        if not _is_unusable_public_title(runtime, source_title):
            return source_title
        if not source_title and source_resolution.issues == ("generic_title_missing",):
            doc_map = analysis.evidence_packs.get("doc_map") or {}
            doc_map_title = unquote(str(doc_map.get("title") or "")).strip()
            cover_text = next(
                (
                    page.text
                    for page in source.text_response.pages
                    if page.page_number == 1
                ),
                "",
            )
            if not _is_unusable_public_title(runtime, doc_map_title) and " ".join(
                doc_map_title.casefold().split()
            ) in " ".join(cover_text.casefold().split()):
                return doc_map_title
        return ""
    resolved = _resolved_render_title(
        runtime,
        source,
        candidate
        if candidate is not None
        else (analysis.payload.title or runtime.report_title),
    )
    if resolved:
        return resolved
    doc_map = analysis.evidence_packs.get("doc_map") or {}
    doc_map_title = unquote(str(doc_map.get("title") or "")).strip()
    if not _is_unusable_public_title(runtime, doc_map_title):
        return doc_map_title
    return _source_title_fallback(runtime)


def _resolved_public_publisher(
    runtime: ReportRuntimeState, analysis: ReportAnalysisState
) -> str:
    """Prefer matching source-grounded casing over an identity casing variant."""
    identity_publisher = _resolved_identity_publisher(runtime)
    document_publisher = _source_derived_publisher(analysis)
    if identity_publisher and document_publisher:
        identity_key = re.sub(r"[^a-z0-9]", "", identity_publisher.casefold())
        document_key = re.sub(r"[^a-z0-9]", "", document_publisher.casefold())
        if identity_key == document_key:
            return document_publisher
    return identity_publisher or document_publisher


def _source_grounded_citation_title(
    analysis: ReportAnalysisState, source_title: str
) -> str:
    """Recover a report title only from citations that match its weak identity."""
    source_key = re.sub(r"\.pdf$", "", source_title, flags=re.IGNORECASE)
    source_key = re.sub(r"[^a-z0-9]", "", source_key.casefold())
    source_key = re.sub(
        r"(?:january|february|march|april|may|june|july|august|september|october|november|december)\d{1,4}$",
        "",
        source_key,
    )
    if len(source_key) < 12:
        return ""
    ledger = (analysis.artifacts_payload or {}).get("claim_ledger") or []
    if not isinstance(ledger, list):
        return ""
    for item in ledger:
        citation = str(item.get("citation") or "") if isinstance(item, dict) else ""
        title = citation.rsplit(",", 1)[0].strip()
        title_key = re.sub(r"[^a-z0-9]", "", title.casefold())
        if len(title) >= 12 and (
            title_key.startswith(source_key) or source_key.startswith(title_key)
        ):
            return title
    return ""


def _title_identity_error(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
) -> str:
    source_resolution = source.title_resolution
    explicit = str(
        getattr(source_resolution, "explicit_source_title", "") or ""
    ).strip()
    if _has_usable_explicit_source_title(source_resolution):
        return ""
    title = _resolved_report_title(runtime, source, analysis)
    if _is_unusable_public_title(runtime, title):
        return "report_title_generic_or_missing"
    if explicit and _normalized_title(explicit) != _normalized_title(title):
        return "report_title_conflicts_explicit_source"
    return ""


def _has_usable_explicit_source_title(source_resolution: object) -> bool:
    source_title = str(getattr(source_resolution, "title", "") or "").strip()
    explicit_title = str(
        getattr(source_resolution, "explicit_source_title", "") or ""
    ).strip()
    return bool(
        source_title
        and explicit_title
        and _normalized_title(source_title) == _normalized_title(explicit_title)
        and not _is_generated_report_title(source_title)
        and not is_generic_report_title(source_title)
    )


def _normalized_title(value: str) -> str:
    return " ".join(value.casefold().split())


def _build_metadata_upsert_request(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
    html_path_value: str | None,
) -> ReportMetadataUpsertRequest:
    payload = analysis.payload
    return ReportMetadataUpsertRequest(
        schema_version="1.1",
        db_path=runtime.settings.reports_db,
        file_id=runtime.file.file_id,
        title=_resolved_report_title(runtime, source, analysis),
        file_name=runtime.file_name,
        publisher=(
            _resolved_public_publisher(runtime, analysis) or payload.publisher or None
        ),
        taxonomy=payload.taxonomy,
        categories=payload.categories,
        region=payload.region or None,
        time_period=payload.time_period or None,
        source_url=payload.source,
        html_path=html_path_value,
        md5=runtime.md5,
        page_count=source.info_response.page_count,
        pdf_metadata=source.info_response.metadata,
        contents_page_number=source.contents_page_number,
        analysis_mode=runtime.analysis_mode,
        vector_store_id=analysis.vector_store_id,
        evidence_pack_paths=analysis.evidence_paths,
        source_identity_id=str(runtime.ctx.source_identity_id or "").strip(),
        source_metadata_hash=str(
            getattr(runtime.source_identity, "source_metadata_hash", "") or ""
        ).strip(),
        source_identity_status=str(
            getattr(runtime.source_identity, "identity_status", "unknown") or "unknown"
        ).strip(),
        source_publication_date_status=str(
            getattr(runtime.source_identity, "publication_date_status", "unknown")
            or "unknown"
        ).strip(),
    )


def _report_template_bundle_sha(
    runtime: ReportRuntimeState, dependencies
) -> str | None:
    template_dir = Path(__file__).resolve().parents[2] / "templates"
    paths = [
        str(template_dir / template_name)
        for template_name in (
            "report.html.j2",
            "report.css.j2",
            "_report_macros.j2",
        )
    ]
    try:
        return dependencies.hash_file_bundle(
            FileBundleHashRequest(schema_version="1.0", paths=paths),
            runtime.ctx,
        ).sha256
    except AppError as exc:
        if exc.retryable:
            raise
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="template_hash_failed",
                module=logger.name,
                fields={"paths": paths, "error": exc.message},
            )
        )
        return None


def _file_exists_via_service(
    runtime: ReportRuntimeState,
    dependencies: ReportRenderDependencies,
    path: str,
    task_suffix: str,
) -> bool:
    stat = dependencies.file_stat(
        FileStatRequest(schema_version="1.0", path=path),
        child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:{task_suffix}"),
    )
    return bool(stat.exists)


def _verified_render_authority(
    runtime: ReportRuntimeState,
    analysis: ReportAnalysisState,
):
    """Reconcile the trusted verified snapshot before any render side effect."""

    artifacts = analysis.artifacts_payload or {}
    authority = analysis.verified_authority_context
    trusted_verified_intent = authority is not None or verified_facts_mode(
        artifacts, runtime.analysis_mode
    )
    if not trusted_verified_intent:
        return None

    runtime_source_identity = str(runtime.ctx.source_identity_id or "").strip()
    if authority is None or not runtime_source_identity:
        raise AppError(
            code="verified_authority_context_missing",
            message=(
                "Verified-facts rendering requires a trusted authority context "
                "and admitted source identity"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )
    if not verified_source_identity_matches_runtime(
        runtime_source_identity, authority.source_identity
    ):
        raise AppError(
            code="verified_source_identity_mismatch",
            message=(
                "The runtime source identity is not the exact qualified verified "
                "authority identity"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )

    try:
        canonical = build_verified_authority_context(
            artifacts,
            expected_source_identity=authority.source_identity,
        )
    except AppError as exc:
        raise AppError(
            code="verified_authority_context_invalid",
            message="Verified-facts rendering authority is invalid",
            retryable=False,
            context={
                "file_id": runtime.file.file_id,
                "validation_code": exc.code,
            },
            cause=exc,
        ) from exc

    if authority != canonical:
        raise AppError(
            code="verified_authority_context_mismatch",
            message=(
                "The render authority context does not match the canonical "
                "verified-fact snapshot"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )

    retained_packs = analysis.authoritative_evidence_packs
    if retained_packs != canonical.evidence_packs:
        raise AppError(
            code="verified_authority_projection_mismatch",
            message=(
                "Retained authoritative evidence packs do not match the verified "
                "authority context"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )

    data_projection = analysis.data_dict.get("authoritative_evidence_packs")
    if data_projection != canonical.evidence_packs:
        raise AppError(
            code="verified_authority_projection_mismatch",
            message=(
                "The serialized authoritative evidence projection does not match "
                "the verified authority context"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )
    data_artifacts = analysis.data_dict.get("artifacts")
    if data_artifacts is not None and data_artifacts != artifacts:
        raise AppError(
            code="verified_artifact_projection_mismatch",
            message=(
                "The serialized artifacts projection does not match the verified "
                "authority snapshot"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )
    data_context = analysis.data_dict.get("verified_authority_context")
    if data_context is not None and data_context != asdict(canonical):
        raise AppError(
            code="verified_authority_context_mismatch",
            message=(
                "The serialized verified authority context does not match the "
                "canonical snapshot"
            ),
            retryable=False,
            context={"file_id": runtime.file.file_id},
        )
    return canonical


def render_preview_asset(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    dependencies: ReportRenderDependencies,
):
    if source.contents_page_number == 1 and source.contents_image:
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="preview_asset_reused_from_contents",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "image_path": source.contents_image,
                    "contents_page_number": source.contents_page_number,
                },
            )
        )
        return PreviewResponse(
            schema_version="1.1",
            image_path=source.contents_image,
            page_number=0,
        )
    preview_ctx = child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:preview")
    return dependencies.render_preview(
        PreviewRequest(
            schema_version="1.1",
            pdf_path=runtime.local_pdf_path,
            out_dir=runtime.settings.output_dir,
            report_name=runtime.report_name,
            pdf_context=source.pdf_context,
        ),
        preview_ctx,
    )


def _require_pinned_analysis_generation(
    runtime: ReportRuntimeState, analysis: ReportAnalysisState
) -> None:
    request = AnalysisGenerationReadRequest(
        schema_version="1.0",
        output_dir=runtime.settings.output_dir,
        report_id=ReportId(runtime.file.file_id),
        report_slug=runtime.report_name,
    )
    try:
        report_analysis_store_service.read_generation(request, runtime.ctx)
    except AppError as exc:
        if exc.code == "analysis_generation_missing":
            artifact = Path(str(analysis.evidence_paths.get("artifacts") or ""))
            if artifact.parent.parent.name != ".generations":
                return
        raise
    artifact_path = Path(str(analysis.evidence_paths.get("artifacts") or ""))
    if artifact_path.parent.parent.name != ".generations":
        raise AppError(
            code="analysis_generation_render_mismatch",
            message="Rendering requires the committed analysis generation paths",
            retryable=False,
        )
    pinned = report_analysis_store_service.read_generation_by_id(
        AnalysisGenerationByIdReadRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            report_slug=runtime.report_name,
            generation=artifact_path.parent.name,
        ),
        runtime.ctx,
    )
    for name in (
        "artifacts",
        "validation",
        "validation_retained_claim_validation_candidate",
    ):
        expected = pinned.pack_paths.get(name)
        supplied = analysis.evidence_paths.get(name)
        if (expected is None and supplied) or (
            expected is not None
            and (not supplied or Path(supplied).resolve() != Path(expected).resolve())
        ):
            raise AppError(
                code="analysis_generation_render_mismatch",
                message="Render inputs do not belong to the pinned analysis generation",
                retryable=False,
            )
    if pinned.packs.get("artifacts") != (analysis.artifacts_payload or {}):
        raise AppError(
            code="analysis_generation_render_mismatch",
            message="Render artifacts do not match the pinned analysis generation",
            retryable=False,
        )
    if "authoritative_evidence" in pinned.packs:
        evidence = (
            analysis.authoritative_evidence_packs
            if analysis.verified_authority_context is not None
            else analysis.evidence_packs
        )
        if pinned.packs["authoritative_evidence"] != evidence:
            raise AppError(
                code="analysis_generation_render_mismatch",
                message="Render evidence does not match the pinned analysis generation",
                retryable=False,
            )
    if (
        analysis.validation_report is None
        or pinned.packs.get("validation") != analysis.validation_report.to_dict()
    ):
        raise AppError(
            code="analysis_generation_render_mismatch",
            message="Render validation does not match the pinned analysis generation",
            retryable=False,
        )


def render_report_output(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    selection: ReportSelectionState,
    analysis: ReportAnalysisState,
    dependencies: ReportRenderDependencies,
    *,
    preview_resp,
    reuse_report_card_assets: bool = False,
) -> IngestOutcome:
    _require_pinned_analysis_generation(runtime, analysis)
    validation_status = str(
        getattr(analysis.validation_report, "status", "") or ""
    ).strip()
    if validation_status != "pass":
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="render_blocked_by_canonical_validation",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "validation_status": validation_status or "missing",
                    "validation_path": str(
                        getattr(analysis.validation_report, "source_path", "") or ""
                    ),
                },
            )
        )
        return IngestOutcome(
            schema_version="1.1",
            file_id=runtime.file.file_id,
            name=runtime.file_name,
            md5=runtime.md5,
            html_path="",
            status="error",
            error="validation_failed",
            vector_store_id=analysis.vector_store_id,
            vector_store_status=analysis.vector_store_status,
            indexed_at_utc=analysis.indexed_at_utc,
            openai_file_id=analysis.openai_file_id,
            evidence_packs=dict(analysis.evidence_paths),
            vector_store_last_error=analysis.last_error,
            text_validation_status=source.text_validation_status,
            text_validation_reason=source.text_validation_reason,
            text_validation_pages=source.text_validation_pages,
            ocr_fallback_used=source.ocr_fallback_used,
            ocr_pdf_path=source.ocr_pdf_path or None,
        )
    verified_authority = _verified_render_authority(runtime, analysis)
    title_identity_error = _title_identity_error(runtime, source, analysis)
    if title_identity_error:
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="render_blocked_by_report_title_identity",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "reason": title_identity_error,
                    "candidate_source": str(
                        getattr(source.title_resolution, "candidate_source", "") or ""
                    ),
                },
            )
        )
        return IngestOutcome(
            schema_version="1.1",
            file_id=runtime.file.file_id,
            name=runtime.file_name,
            md5=runtime.md5,
            html_path="",
            status="error",
            error=title_identity_error,
            vector_store_id=analysis.vector_store_id,
            vector_store_status=analysis.vector_store_status,
            indexed_at_utc=analysis.indexed_at_utc,
            openai_file_id=analysis.openai_file_id,
            evidence_packs=dict(analysis.evidence_paths),
            vector_store_last_error=analysis.last_error,
            text_validation_status=source.text_validation_status,
            text_validation_reason=source.text_validation_reason,
            text_validation_pages=source.text_validation_pages,
            ocr_fallback_used=source.ocr_fallback_used,
            ocr_pdf_path=source.ocr_pdf_path or None,
        )
    dependencies.upsert_report_metadata(
        _build_metadata_upsert_request(runtime, source, analysis, html_path_value=None),
        runtime.ctx,
    )
    render_meta = dependencies.get_report_metadata(
        ReportMetadataGetRequest(
            schema_version="1.1",
            db_path=runtime.settings.reports_db,
            file_id=runtime.file.file_id,
        ),
        child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:render_metadata"),
    )
    render_data_dict = deepcopy(analysis.data_dict)
    artifact_ref = Path(str(analysis.evidence_paths.get("artifacts") or ""))
    if (
        verified_authority is not None
        or artifact_ref.parent.parent.name == ".generations"
    ):
        # Render the checked snapshot, not an independently serialized projection.
        render_data_dict["artifacts"] = deepcopy(analysis.artifacts_payload or {})
        render_data_dict["evidence_packs"] = deepcopy(analysis.evidence_packs)
        if verified_authority is not None:
            render_data_dict["authoritative_evidence_packs"] = deepcopy(
                analysis.authoritative_evidence_packs
            )
        if artifact_ref.parent.parent.name == ".generations":
            summary = (analysis.artifacts_payload or {}).get("summary")
            summary = summary if isinstance(summary, dict) else {}
            render_data_dict["tldr"] = str(summary.get("tldr") or "")
            render_data_dict["commentary"] = str(summary.get("executive_summary") or "")
            render_data_dict["insights"] = []
            render_data_dict["quote"] = {}
    build_provenance = _render_build_provenance(runtime, analysis)
    public_publication_date = _publication_date(runtime)
    existing_title = str(render_data_dict.get("title") or "").strip()
    existing_publisher = str(render_data_dict.get("publisher") or "").strip()
    identity_author, identity_author_kind = _resolved_identity_author(runtime)
    existing_time_period = str(
        (
            analysis.payload.time_period
            if verified_authority is not None
            else render_data_dict.get("time_period")
        )
        or ""
    ).strip()
    if render_meta is None:
        render_data_dict["title"] = _resolved_report_title(
            runtime, source, analysis, existing_title
        )
        render_data_dict["publisher"] = (
            _resolved_public_publisher(runtime, analysis)
            or existing_publisher
            or _source_derived_publisher(analysis)
        )
        render_data_dict["time_period"] = existing_time_period
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="render_metadata_missing",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "title": existing_title,
                    "publisher": existing_publisher,
                    "time_period": existing_time_period,
                    "source": "analysis_payload",
                },
            )
        )
    else:
        render_data_dict["title"] = _resolved_report_title(
            runtime, source, analysis, render_meta.title or existing_title
        )
        render_data_dict["publisher"] = (
            _resolved_public_publisher(runtime, analysis)
            or str(render_meta.publisher or existing_publisher).strip()
            or _source_derived_publisher(analysis)
        )
        render_data_dict["time_period"] = (
            existing_time_period
            if verified_authority is not None
            else str(render_meta.time_period or existing_time_period).strip()
        )
        # A source document is attribution, never the canonical URL of the
        # MarketLense article. WordPress supplies its own article URL after
        # the final publication route and metadata are known.
        render_data_dict["canonical_url"] = ""
        logger.info(
            log_event(
                runtime.ctx,
                role="generator",
                event="render_metadata_sourced_from_db",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "title": render_data_dict["title"],
                    "publisher": render_data_dict["publisher"],
                    "time_period": render_data_dict["time_period"],
                    "source": "reports_db",
                },
            )
        )
    # Only a resolved publisher URL is eligible for public original-source
    # attribution. Acquisition and archive locations remain retained-only.
    render_data_dict["source"] = _verified_public_source_url(runtime)
    render_data_dict["source_publication_date"] = public_publication_date
    if identity_author:
        render_data_dict["report_identity_author"] = identity_author
        render_data_dict["report_identity_author_kind"] = identity_author_kind
    render_data_dict.pop("_source_download_href", None)

    doc_name = runtime.file_name
    out_html = ""
    html_cache_hit = False
    template_sha = None
    html_cache_meta = None
    html_key = ""
    expected_html_path = (
        Path(runtime.settings.output_dir) / f"{runtime.report_name}.html"
    )
    if runtime.md5:
        template_sha = _report_template_bundle_sha(runtime, dependencies)
        if template_sha:
            data_sha = sha256_json(render_data_dict)
            html_cache_meta = {
                "schema_version": "1.0",
                "md5": runtime.md5,
                "template_sha256": template_sha,
                "data_sha256": data_sha,
                "render_contract_version": _HTML_RENDER_CONTRACT_VERSION,
                "preview_png": preview_resp.image_path or "",
                "doc_name": doc_name,
            }
            html_key = html_cache_key(
                runtime.md5,
                template_sha,
                data_sha,
                preview_resp.image_path or "",
                doc_name,
                render_contract_version=_HTML_RENDER_CONTRACT_VERSION,
            )
            html_cache_path = Path(f"{expected_html_path}.cache.json")
            cached = read_cache_json(html_cache_path, runtime.ctx, dependencies)
            if cached and cached.get("key") == html_key:
                html_stat = dependencies.file_stat(
                    FileStatRequest(schema_version="1.0", path=str(expected_html_path)),
                    runtime.ctx,
                )
                if html_stat.exists:
                    out_html = str(expected_html_path)
                    html_cache_hit = True
                    logger.info(
                        log_event(
                            runtime.ctx,
                            role="generator",
                            event="render_html_cache_hit",
                            module=logger.name,
                            fields={
                                "file_id": runtime.file.file_id,
                                "html_path": out_html,
                            },
                        )
                    )
                else:
                    logger.info(
                        log_event(
                            runtime.ctx,
                            role="generator",
                            event="render_html_cache_stale",
                            module=logger.name,
                            fields={
                                "file_id": runtime.file.file_id,
                                "html_path": str(expected_html_path),
                            },
                        )
                    )
            else:
                logger.info(
                    log_event(
                        runtime.ctx,
                        role="generator",
                        event="render_html_cache_miss",
                        module=logger.name,
                        fields={
                            "file_id": runtime.file.file_id,
                            "cache_path": str(html_cache_path),
                        },
                    )
                )
    if not html_cache_hit:
        render_resp = dependencies.render_report(
            RenderRequest(
                schema_version="1.0",
                data=render_data_dict,
                doc_name=doc_name,
                file_id=runtime.file.file_id,
                out_dir=runtime.settings.output_dir,
                preview_png=preview_resp.image_path,
                tag_acronyms=runtime.settings.html_tag_acronyms,
                build_provenance=build_provenance,
                final_crop_dpi=max(
                    72,
                    int(getattr(runtime.settings, "final_crop_dpi", 216) or 216),
                ),
            ),
            runtime.ctx,
        )
        out_html = render_resp.html_path
        if runtime.md5 and template_sha and html_cache_meta and html_key:
            cache_path = Path(f"{out_html}.cache.json")
            write_cache_json(
                cache_path,
                {**html_cache_meta, "key": html_key, "html_path": out_html},
                runtime.ctx,
                dependencies,
            )
            logger.info(
                log_event(
                    runtime.ctx,
                    role="generator",
                    event="render_html_cache_written",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "cache_path": str(cache_path),
                    },
                )
            )

    dependencies.upsert_report_metadata(
        _build_metadata_upsert_request(
            runtime, source, analysis, html_path_value=out_html
        ),
        runtime.ctx,
    )

    cover_meta = dependencies.get_report_metadata(
        ReportMetadataGetRequest(
            schema_version="1.0",
            db_path=runtime.settings.reports_db,
            file_id=runtime.file.file_id,
        ),
        child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:cover_metadata"),
    )
    cover_title = _resolved_report_title(
        runtime,
        source,
        analysis,
        cover_meta.title if cover_meta else render_data_dict["title"],
    )
    cover_publisher = (
        _resolved_public_publisher(runtime, analysis)
        or ((cover_meta.publisher or "").strip() if cover_meta else "")
        or analysis.payload.publisher
        or _source_derived_publisher(analysis)
    )
    cover_time_period = normalize_time_period(
        (str(render_data_dict["time_period"] or "") or None)
        if verified_authority is not None
        else (
            cover_meta.time_period
            if cover_meta
            else (analysis.payload.time_period or None)
        )
    )
    cover_region = (
        cover_meta.region if cover_meta else (analysis.payload.region or None)
    )

    cover_ctx = child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:cover_image")
    report_card_manifest_path = None
    report_card_error = None
    try:
        artifacts_payload = analysis.artifacts_payload or {}
        cover_semantics = artifacts_payload.get("cover_semantics")
        if not isinstance(cover_semantics, dict):
            raise AppError(
                code="cover_fingerprint_invalid",
                message="Grounded cover semantics are required for report cards",
                retryable=False,
            )
        cover_artifacts = {
            key: value for key, value in artifacts_payload.items() if key != "_cache"
        }
        fingerprint = build_cover_fingerprint(
            CoverFingerprintProjectionRequest(
                schema_version="1.0",
                file_id=runtime.file.file_id,
                artifact_hash=sha256_json(cover_artifacts),
                region=cover_region or "",
                cover_semantics=cover_semantics,
            )
        )
        style_hash_response = dependencies.hash_file_bundle(
            FileBundleHashRequest(
                schema_version="1.0",
                paths=[runtime.settings.cover_style_path],
            ),
            cover_ctx,
        )
        cover_style_hash = style_hash_response.file_sha256.get(
            runtime.settings.cover_style_path
        )
        if not cover_style_hash:
            raise AppError(
                code="cover_style_identity_missing",
                message="Cover style configuration identity is unavailable",
                retryable=False,
            )
        report_output_dir = Path(runtime.settings.output_dir) / runtime.report_name
        manifest_path = report_output_dir / "report-card-manifest.json"
        if reuse_report_card_assets:
            manifest_available = dependencies.file_exists(
                FileExistsRequest(schema_version="1.0", path=str(manifest_path)),
                cover_ctx,
            ).exists
            reuse_reason = "manifest_missing"
            if manifest_available:
                try:
                    payload = dependencies.read_json(
                        ReadJsonRequest(schema_version="1.0", path=str(manifest_path)),
                        cover_ctx,
                    ).payload
                    if not isinstance(payload, dict):
                        raise AppError(
                            code="report_card_manifest_invalid",
                            message="Report-card manifest must be a JSON object",
                            retryable=False,
                        )
                    cached_manifest = ReportCardManifest.from_dict(payload)
                    expected_manifest = build_report_card_manifest(
                        _report_card_manifest_request(
                            runtime=runtime,
                            analysis=analysis,
                            title=cover_title,
                            publisher=cover_publisher,
                            published_date=public_publication_date,
                            region=cover_region or "",
                            covered_period=cover_time_period,
                            fingerprint=fingerprint,
                            covers=cached_manifest.covers,
                            cover_style_hash=cover_style_hash,
                        )
                    )
                    assets_present = _report_card_assets_exist(
                        cached_manifest,
                        report_output_dir,
                        dependencies,
                        cover_ctx,
                    )
                    if expected_manifest == cached_manifest and assets_present:
                        return _render_only_reuse_outcome(
                            runtime=runtime,
                            source=source,
                            analysis=analysis,
                            dependencies=dependencies,
                            html_path=out_html,
                            manifest_path=str(manifest_path),
                            build_provenance=build_provenance,
                        )
                    reuse_reason = (
                        "cover_asset_missing"
                        if not assets_present
                        else "manifest_identity_changed"
                    )
                except AppError as exc:
                    if exc.retryable:
                        raise
                    reuse_reason = exc.code
            logger.info(
                log_event(
                    cover_ctx,
                    role="generator",
                    event="report_card_assets_reuse_invalidated",
                    module=logger.name,
                    fields={"file_id": runtime.file.file_id, "reason": reuse_reason},
                )
            )
        cover_outcomes = dependencies.generate_cover_images(
            CoverImageGenerationRequest(
                schema_version="2.0",
                output_dir=runtime.settings.output_dir,
                style_config_path=runtime.settings.cover_style_path,
                reports=[
                    CoverImageReport(
                        schema_version="2.0",
                        file_id=runtime.file.file_id,
                        title=cover_title,
                        publisher=cover_publisher,
                        report_slug=runtime.report_name,
                        categories=list(analysis.payload.categories),
                        time_period=cover_time_period,
                        region=cover_region,
                        fingerprint=fingerprint,
                    )
                ],
            ),
            cover_ctx,
        )
        cover_outcome = cover_outcomes[0] if cover_outcomes else None
        cover_assets = getattr(cover_outcome, "assets", None)
        logger.info(
            log_event(
                cover_ctx,
                role="generator",
                event="cover_image_generation_complete",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "status": cover_outcome.status if cover_outcome else "skipped",
                    "small_output_path": (
                        cover_assets.small.output_path if cover_assets else ""
                    ),
                    "medium_output_path": (
                        cover_assets.medium.output_path if cover_assets else ""
                    ),
                    "large_output_path": (
                        cover_assets.large.output_path if cover_assets else ""
                    ),
                    "error": cover_outcome.error if cover_outcome else "",
                },
            )
        )
        if (
            cover_outcome is not None
            and cover_outcome.status == "generated"
            and cover_assets is not None
        ):
            manifest = build_report_card_manifest(
                _report_card_manifest_request(
                    runtime=runtime,
                    analysis=analysis,
                    title=cover_title,
                    publisher=cover_publisher,
                    published_date=public_publication_date,
                    region=cover_region or "",
                    covered_period=cover_time_period,
                    fingerprint=fingerprint,
                    covers=_relative_cover_assets(
                        cover_assets,
                        report_output_dir,
                        _cover_asset_checksums(
                            cover_assets,
                            report_output_dir,
                            dependencies,
                            cover_ctx,
                        ),
                    ),
                    cover_style_hash=cover_style_hash,
                )
            )
            manifest_response = dependencies.write_report_card_manifest(
                ReportCardManifestWriteRequest(
                    schema_version="1.0",
                    output_dir=str(report_output_dir),
                    manifest=manifest,
                ),
                child_context(
                    runtime.ctx,
                    task_id=f"{runtime.ctx.task_id}:report_card_manifest",
                ),
            )
            report_card_manifest_path = manifest_response.manifest_path
        else:
            cover_error = str(
                getattr(cover_outcome, "error", None)
                or "All three canonical report-card covers are required"
            )
            report_card_error = f"cover_asset_set_incomplete: {cover_error}"
            logger.info(
                log_event(
                    cover_ctx,
                    role="generator",
                    event="report_card_cover_asset_set_incomplete",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "error": cover_error,
                    },
                )
            )
    except AppError as exc:
        if exc.retryable or exc.code == "source_publication_metadata_not_renderable":
            logger.info(
                log_event(
                    cover_ctx,
                    role="generator",
                    event=(
                        "cover_image_retryable_error_propagated"
                        if exc.retryable
                        else "source_publication_metadata_error_propagated"
                    ),
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "code": exc.code,
                    },
                )
            )
            raise
        if _is_card_contract_error(exc):
            report_card_error = f"{exc.code}: {exc.message}"
            event = "report_card_manifest_validation_failed"
        elif exc.code == "report_card_manifest_write_failed":
            report_card_error = f"{exc.code}: {exc.message}"
            event = "report_card_manifest_write_failed"
        else:
            event = "cover_image_generation_failed"
        logger.info(
            log_event(
                cover_ctx,
                role="generator",
                event=event,
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "code": exc.code,
                    "error": exc.message,
                },
            )
        )

    logger.info(
        log_event(
            runtime.ctx,
            role="generator",
            event="token_usage_summary",
            module=logger.name,
            fields={
                "report_generation": None,
                "rank_candidates": selection.rank_usage
                if selection.candidate_count
                else None,
            },
        )
    )
    logger.info(
        log_event(
            runtime.ctx,
            role="generator",
            event="report_generate_complete",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "html_path": out_html,
                "modes": runtime.analysis_modes,
            },
        )
    )

    (
        readiness_path,
        readiness_status,
        retained_claim_path,
        materialization_failure_code,
    ) = _persist_publish_readiness(
        runtime=runtime,
        source=source,
        analysis=analysis,
        dependencies=dependencies,
        final_html_path=out_html,
        report_card_manifest_path=report_card_manifest_path,
        build_provenance=build_provenance,
    )

    return IngestOutcome(
        schema_version="1.1",
        file_id=runtime.file.file_id,
        name=runtime.file_name,
        md5=runtime.md5,
        html_path=out_html,
        status=(
            "error"
            if report_card_error
            or materialization_failure_code
            or readiness_status != "pass"
            else "processed"
        ),
        error=(
            report_card_error
            or materialization_failure_code
            or ("publish_readiness_failed" if readiness_status != "pass" else None)
        ),
        publish_readiness_status=readiness_status,
        vector_store_id=analysis.vector_store_id,
        vector_store_status=analysis.vector_store_status,
        indexed_at_utc=analysis.indexed_at_utc,
        openai_file_id=analysis.openai_file_id,
        evidence_packs={
            **analysis.evidence_paths,
            **(
                {"retained_claim_validation": retained_claim_path}
                if retained_claim_path
                else {}
            ),
            "publish_readiness": readiness_path,
        },
        vector_store_last_error=analysis.last_error,
        text_validation_status=source.text_validation_status,
        text_validation_reason=source.text_validation_reason,
        text_validation_pages=source.text_validation_pages,
        ocr_fallback_used=source.ocr_fallback_used,
        ocr_pdf_path=source.ocr_pdf_path or None,
        report_card_manifest_path=report_card_manifest_path,
    )


def _persist_publish_readiness(
    *,
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
    dependencies: ReportRenderDependencies,
    final_html_path: str,
    report_card_manifest_path: str | None,
    build_provenance: dict[str, str],
) -> tuple[str, str, str, str]:
    """Persist the single readiness decision after the final render is complete."""
    _verified_render_authority(runtime, analysis)
    final_html = dependencies.read_text(
        ReadTextRequest(schema_version="1.0", path=final_html_path),
        child_context(
            runtime.ctx, task_id=f"{runtime.ctx.task_id}:publish_readiness_html"
        ),
    ).content
    artifacts = analysis.artifacts_payload or {}
    authority = analysis.verified_authority_context
    factual_evidence_packs = (
        analysis.authoritative_evidence_packs
        if authority is not None
        else analysis.evidence_packs
    )
    source_id = (
        authority.source_identity
        if authority is not None
        else str(runtime.ctx.source_identity_id or "").strip()
    )
    source_md5 = str(runtime.md5 or "").strip()
    readiness_source_pages = [] if authority is not None else source.text_response.pages
    candidate_path = str(
        analysis.evidence_paths.get("validation_retained_claim_validation_candidate")
        or ""
    ).strip()
    artifact_ref = Path(str(analysis.evidence_paths.get("artifacts") or ""))
    if not candidate_path and artifact_ref.parent.parent.name != ".generations":
        candidate_path = dependencies.analysis_pack_path(
            AnalysisPackPathRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name="validation_retained_claim_validation_candidate",
                report_slug=runtime.report_name,
            ),
            child_context(
                runtime.ctx,
                task_id=f"{runtime.ctx.task_id}:retained_claim_candidate_path",
            ),
        ).output_path
    candidate_claim_payload = None
    retained_claim_path = ""
    if (
        candidate_path
        and dependencies.file_exists(
            FileExistsRequest(schema_version="1.0", path=candidate_path),
            child_context(
                runtime.ctx,
                task_id=f"{runtime.ctx.task_id}:retained_claim_candidate_exists",
            ),
        ).exists
    ):
        try:
            candidate_response = dependencies.read_json(
                ReadJsonRequest(schema_version="1.0", path=candidate_path),
                child_context(
                    runtime.ctx,
                    task_id=f"{runtime.ctx.task_id}:retained_claim_candidate_read",
                ),
            )
        except AppError as exc:
            if exc.code not in {"file_not_found", "file_json_invalid"}:
                raise
            logger.info(
                log_event(
                    runtime.ctx,
                    role="generator",
                    event="retained_claim_candidate_unreadable",
                    module=logger.name,
                    fields={"file_id": runtime.file.file_id, "code": exc.code},
                )
            )
        else:
            if isinstance(candidate_response.payload, dict):
                candidate_claim_payload = candidate_response.payload
    retained_claim_payload, materialization_failure_code = (
        materialize_retained_claim_package(
            candidate_claim_payload,
            report_id=str(runtime.file.file_id),
            artifacts=artifacts,
            evidence_packs=factual_evidence_packs,
            final_html=final_html,
            source_id=source_id,
            source_pages=readiness_source_pages,
            source_md5=source_md5,
            configuration_hash=runtime.ctx.configuration_hash,
            policy_hash=runtime.ctx.policy_hash,
            verified_facts_only=authority is not None,
        )
    )
    if retained_claim_payload is not None:
        retained_claim_path = dependencies.analysis_store_pack(
            AnalysisStorePackRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name="retained_claim_validation",
                payload=retained_claim_payload,
                report_slug=runtime.report_name,
            ),
            child_context(
                runtime.ctx,
                task_id=f"{runtime.ctx.task_id}:retained_claim_final",
            ),
        ).output_path
    else:
        logger.error(
            log_event(
                runtime.ctx,
                role="generator",
                event="retained_claim_final_materialization_failed",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "reason": materialization_failure_code,
                },
            )
        )
    artifact_hashes = {
        "artifacts": sha256_json(artifacts),
        "validation": sha256_json(
            analysis.validation_report.to_dict() if analysis.validation_report else {}
        ),
        **{
            f"evidence:{name}": sha256_json(payload)
            for name, payload in sorted(factual_evidence_packs.items())
            if isinstance(payload, dict)
        },
    }
    if report_card_manifest_path:
        artifact_hashes["report_card_manifest_path"] = sha256_json(
            {"path": report_card_manifest_path}
        )
    readiness = evaluate_publish_readiness(
        report_id=runtime.file.file_id,
        artifacts=artifacts,
        evidence_packs=factual_evidence_packs,
        context_evidence_packs=analysis.evidence_packs,
        validation_report=analysis.validation_report,
        final_html=final_html,
        final_html_path=final_html_path,
        category_ids=analysis.payload.categories,
        regeneration_attempts=analysis.regeneration_attempts,
        artifact_hashes=artifact_hashes,
        configuration_hash=runtime.ctx.configuration_hash,
        policy_hash=runtime.ctx.policy_hash,
        producer_revision=runtime.ctx.producer_commit_sha,
        provenance={
            **_source_provenance(runtime),
            **{
                f"build_{field_name}": value
                for field_name, value in build_provenance.items()
            },
        },
        metadata_evidence=_source_fidelity_metadata(runtime, source, analysis),
        retained_claim_package=retained_claim_payload,
        retained_claim_required=True,
        source_pages=readiness_source_pages,
        report_card_manifest_path=report_card_manifest_path or "",
        source_id=source_id,
        source_md5=source_md5,
    )
    response = dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name="publish_readiness",
            payload=publish_readiness_payload(readiness),
            report_slug=runtime.report_name,
        ),
        child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:publish_readiness"),
    )
    logger.info(
        log_event(
            runtime.ctx,
            role="generator",
            event="publish_readiness_persisted",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "status": readiness.status,
                "rule_count": len(readiness.rule_results),
                "path": response.output_path,
                "retained_claim_validation_path": retained_claim_path,
                "final_html_hash": readiness.final_html_hash,
                "publication_projection_hash": readiness.publication_projection_hash,
            },
        )
    )
    return (
        response.output_path,
        readiness.status,
        retained_claim_path,
        materialization_failure_code,
    )


def _source_fidelity_metadata(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    analysis: ReportAnalysisState,
) -> dict[str, str]:
    """Retained source identity expected on public report metadata surfaces."""
    title = _resolved_report_title(runtime, source, analysis)
    publisher = (
        _resolved_public_publisher(runtime, analysis)
        or str(analysis.payload.publisher or "").strip()
    )
    metadata = {"title": title, "publisher": publisher}
    author, _author_kind = _resolved_identity_author(runtime)
    if author:
        metadata["author"] = author
    published = _publication_date(runtime)
    if published:
        metadata["publication_date"] = published
    return {key: value for key, value in metadata.items() if value}


def _verified_public_source_url(runtime: ReportRuntimeState) -> str:
    identity = runtime.source_identity
    if str(getattr(identity, "identity_status", "") or "").casefold() != "resolved":
        return ""
    for value in (
        getattr(identity, "canonical_landing_page_url", ""),
        getattr(identity, "source_page_url", ""),
    ):
        safe = _safe_public_source_url(value)
        if safe:
            return safe
    return ""


def _source_provenance(runtime: ReportRuntimeState) -> dict[str, str]:
    identity = runtime.source_identity
    public_url = _verified_public_source_url(runtime)
    canonical = _safe_public_source_url(
        getattr(identity, "canonical_landing_page_url", "")
    )
    source_page = _safe_public_source_url(getattr(identity, "source_page_url", ""))
    return {
        "internal_acquisition_path_hash": sha256_json(
            {"path": runtime.local_pdf_path or ""}
        ),
        "internal_archive_url_hash": sha256_json(
            {"url": getattr(identity, "acquired_artifact_url", "") or ""}
        ),
        "publisher_landing_page_url": canonical if public_url else "",
        "original_report_url": source_page if public_url else "",
        "marketlense_article_url": "",
    }
