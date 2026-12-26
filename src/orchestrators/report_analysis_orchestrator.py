from __future__ import annotations

import inspect
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace
from pathlib import Path
from threading import Event
from typing import Any, List, Optional

from src.contracts.categories import CategoryAssignment
from src.contracts.context_category_fit import ContextCategoryFitResponse
from src.contracts.files import FileExistsRequest, ReadJsonRequest
from src.contracts.regeneration import (
    RegenerationAttemptResult,
    RegenerationLoopState,
)
from src.contracts.report_analysis import (
    AnalysisGenerationCommitRequest,
    AnalysisGenerationReadRequest,
    AnalysisPackPathRequest,
    AnalysisStorePackRequest,
)
from src.contracts.report_generation import (
    ReportAnalysisState,
    ReportRuntimeState,
    ReportSelectionState,
    ReportSourceState,
    VerifiedAuthorityContext,
)
from src.contracts.run_context import RunContext
from src.contracts.semantic_ids import ReportId
from src.contracts.validation import ValidationRequest
from src.contracts.vector_store import (
    VectorStoreMetadata,
    VectorStoreUpdateMetadataRequest,
)
from src.generators.figure_caption_generator import generate_figure_captions
from src.generators.normalize_generator import normalize_report
from src.generators.pdf_chart_panel_identity_generator import (
    transcribe_chart_panel_identity,
)
from src.generators.report_analysis_generator import (
    VectorStoreIndexingState,
    _resolve_categories_from_report_context,
    _resolve_taxonomy,
)
from src.generators.report_generation_dependencies import (
    ReportAnalysisDependencies,
    ReportSourceDependencies,
)
from src.generators.report_generation_shared import (
    merge_artifacts_into_payload,
    pack_paths,
    record_state_progress,
    resolve_doc_map_metadata,
    resolve_doc_map_primary_contributor,
)
from src.generators.report_title_resolution_generator import source_backed_title
from src.generators.verified_claims_canary import (
    VisualAuthorityCanaryConfig,
    build_visual_authority_admitter,
)
from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
)
from src.orchestrators._report_analysis_orchestrator.artifact_batches import (
    ArtifactStepTaskScheduler,
    ArtifactTaskRenderer,
    _artifact_batch_workers,
    _execute_artifact_step_batch,
)
from src.orchestrators._report_analysis_orchestrator.coverage_challenge import (
    challenge_editorial_coverage,
)
from src.orchestrators._report_analysis_orchestrator.manifest import (
    record_validation_analysis_stage,
)
from src.orchestrators._report_analysis_orchestrator.methods_batches import (
    execute_methods_batches,
)
from src.orchestrators._report_analysis_orchestrator.payload import (
    REPORT_PAYLOAD_SENTINELS,
    _attach_payload_analysis_metadata,
    _ensure_report_payload_complete,
    _serialize_context_category_fit_payload,
)
from src.orchestrators._report_analysis_orchestrator.regeneration_plan import (
    BROAD_TARGETS,
    RULE_ID_RE,
    TARGET_ORDER,
    _build_regeneration_plan,
    _build_target,
    _extract_rule_id,
    _issue_grounding,
    _lookup_insight_grounding,
    _lookup_quote_grounding,
    _lookup_topic_grounding,
    _normalize_regeneration_issue,
    _target_prompt_namespaces,
    _target_section,
    _target_steps,
)
from src.orchestrators._report_analysis_orchestrator.shared import logger
from src.orchestrators._report_analysis_orchestrator.source_evidence import (
    build_findings_source_spans,
)
from src.orchestrators._report_analysis_orchestrator.validation import (
    _evaluate_and_store_public_editorial_quality,
    _merge_public_editorial_quality,
    _PublicEditorialReviewReuse,
    _run_validation_regeneration_loop,
    _run_validation_with_fallback,
    _store_validation_snapshot,
)
from src.orchestrators._report_analysis_orchestrator.vector_store import (
    VECTOR_STORE_FAILED_STATUSES,
    VECTOR_STORE_POLL_INTERVAL_SECONDS,
    VECTOR_STORE_POLL_SCHEDULE_SECONDS,
    VECTOR_STORE_READY_STATUSES,
    _await_vector_store_indexing,
    _is_vector_store_ready,
)
from src.orchestrators._report_generation_orchestrator.visual_source import (
    visual_source_manifest_is_reusable,
)
from src.services import file_service, report_analysis_store_service
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from src.utils.logging import child_context, log_event
from src.utils.report_identity import (
    canonical_publisher_id,
    canonical_source_identity_id,
    require_admitted_report_identity,
)
from src.utils.run_budget import report_runtime_run_budget
from src.utils.structured_output import StructuredOutputFailure
from src.utils.verified_facts import (
    build_verified_authority_context,
)

__all__ = [
    "run_report_analysis",
    "ArtifactTaskRenderer",
    "BROAD_TARGETS",
    "REPORT_PAYLOAD_SENTINELS",
    "RULE_ID_RE",
    "TARGET_ORDER",
    "VECTOR_STORE_FAILED_STATUSES",
    "VECTOR_STORE_POLL_INTERVAL_SECONDS",
    "VECTOR_STORE_POLL_SCHEDULE_SECONDS",
    "VECTOR_STORE_READY_STATUSES",
    "_artifact_batch_workers",
    "_attach_payload_analysis_metadata",
    "_await_vector_store_indexing",
    "_build_regeneration_plan",
    "_build_target",
    "_ensure_report_payload_complete",
    "_execute_artifact_step_batch",
    "_evaluate_and_store_public_editorial_quality",
    "_extract_rule_id",
    "_is_vector_store_ready",
    "_issue_grounding",
    "_lookup_insight_grounding",
    "_lookup_quote_grounding",
    "_lookup_topic_grounding",
    "_merge_public_editorial_quality",
    "_normalize_regeneration_issue",
    "_run_validation_regeneration_loop",
    "_run_validation_with_fallback",
    "_serialize_context_category_fit_payload",
    "_store_validation_snapshot",
    "_target_prompt_namespaces",
    "_target_section",
    "_target_steps",
]


def _validation_repair_disposition(
    validation_outcome: str, regeneration_attempt_count: int
) -> str:
    """Classify whether validation needed repair or had no safe repair target."""

    if regeneration_attempt_count > 0:
        return "targeted_repair"
    if validation_outcome == "failed":
        return "no_actionable_repair"
    return "not_required"


def _analysis_source_identity_id(ctx: Any) -> str:
    """Return only the immutable source identity admitted by the ingest cohort."""
    return canonical_source_identity_id(ctx)


def _serialize_source_provenance_roles(roles: Any) -> dict[str, Any]:
    """Convert immutable source roles into JSON-schema-compatible payload data."""

    return json.loads(json.dumps(asdict(roles)))


def _artifact_family_statuses(artifacts_payload: Any) -> dict[str, str]:
    """Return only durable artifact-family state, never generated artifact content."""

    if not isinstance(artifacts_payload, dict):
        return {}
    statuses: dict[str, str] = {}
    for family, artifact in sorted(
        artifacts_payload.items(), key=lambda item: str(item[0])
    ):
        if isinstance(artifact, dict):
            status = (
                artifact.get("status")
                or artifact.get("validation_status")
                or artifact.get("state")
                or "present"
            )
        else:
            status = "present"
        statuses[str(family)] = str(status)
    return statuses


def _category_fit_ambiguity_ids(category_state: Any) -> list[str]:
    """Return every unresolved category candidate for the one targeted repair."""
    fit_response = getattr(category_state, "fit_response", None)
    return [
        str(fit.category_id)
        for fit in (getattr(fit_response, "fits", ()) or ())
        if str(getattr(fit, "remediation_signal", "")) == "topic_semantics_ambiguous"
    ]


def _category_fit_reclassification_candidates(category_state: Any) -> list[str]:
    """Retain supported IDs while rerunning the unresolved candidate set."""

    fit_response = getattr(category_state, "fit_response", None)
    return list(
        dict.fromkeys(
            str(fit.category_id)
            for fit in (getattr(fit_response, "fits", ()) or ())
            if fit.decision in {"primary", "secondary"}
            or fit.remediation_signal == "topic_semantics_ambiguous"
        )
    )


def _category_fit_repair_code(category_state: Any) -> str:
    """Return the one bounded repair reason for an unresolved category fit."""

    fits = tuple(
        getattr(getattr(category_state, "fit_response", None), "fits", ()) or ()
    )
    if not fits:
        return "category_fit_empty"
    if getattr(getattr(category_state, "category_assignment", None), "categories", ()):
        return ""
    if _category_fit_ambiguity_ids(category_state):
        return "category_fit_contradiction"
    if any(
        fit.decision != "reject"
        or fit.semantic_rule_status != "rejected"
        or not str(fit.why_not_fit or "").strip()
        for fit in fits
    ):
        return "category_fit_incomplete"
    return ""


def _abstain_unresolved_category_fits(
    fit_response: ContextCategoryFitResponse,
) -> ContextCategoryFitResponse:
    """Make a persistently unsupported category fit an explicit abstention.

    The model is advisory. After its bounded targeted repair still leaves a
    candidate ambiguous and no category has deterministic support, retaining
    that ambiguity must not block an otherwise valid report or manufacture a
    portal category. The rejected fit remains in the audit payload.
    """

    fits = [
        replace(
            fit,
            decision="reject",
            semantic_rule_status="rejected",
            remediation_signal="topic_semantics_unresolved_abstained",
            why_not_fit=(
                fit.why_not_fit
                or "No configured central evidence supported this category after "
                "the bounded category-fit repair."
            ),
        )
        if fit.remediation_signal == "topic_semantics_ambiguous"
        else fit
        for fit in fit_response.fits
    ]
    return replace(fit_response, categories=[], category_labels=[], fits=fits)


def _mark_all_rejected_category_fits_as_abstention(
    fit_response: ContextCategoryFitResponse,
) -> ContextCategoryFitResponse:
    """Retain a complete, explained no-category decision for readiness."""

    if fit_response.categories or not fit_response.fits:
        return fit_response
    if not all(
        fit.decision == "reject"
        and fit.semantic_rule_status == "rejected"
        and str(fit.why_not_fit or "").strip()
        for fit in fit_response.fits
    ):
        return fit_response
    return replace(
        fit_response,
        fits=[
            replace(
                fit,
                remediation_signal="topic_semantics_all_rejected_abstained",
            )
            for fit in fit_response.fits
        ],
    )


def _resolve_taxonomy_with_repair(
    runtime: ReportRuntimeState,
    mode_ctx: Any,
    vector_store_id: str | None,
    vector_store_content_hash: str | None,
    dependencies: ReportAnalysisDependencies,
    *,
    openai_client=None,
    retrieval_context=None,
):
    """Run taxonomy once, then use its one prompt-specific output repair if needed."""

    try:
        return (
            _resolve_taxonomy(
                runtime,
                mode_ctx,
                vector_store_id,
                vector_store_content_hash,
                dependencies,
                openai_client=openai_client,
                retrieval_context=retrieval_context,
            ),
            False,
        )
    except AppError as exc:
        if exc.code not in {"taxonomy_invalid_json", "taxonomy_schema_invalid"}:
            raise

        # The failed provider text is private, in-memory repair context only.  It
        # must not enter ordinary log events or any persisted failure record.
        repair_response = (
            exc.response_text if isinstance(exc, StructuredOutputFailure) else ""
        )
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="taxonomy_targeted_repair_started",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "error_code": exc.code,
                    "repair_attempt": 1,
                    "prior_response_chars": len(repair_response),
                },
            )
        )
        return (
            _resolve_taxonomy(
                runtime,
                mode_ctx,
                vector_store_id,
                vector_store_content_hash,
                dependencies,
                openai_client=openai_client,
                repair_attempt=1,
                repair_error=exc.code,
                repair_response=repair_response,
                retrieval_context=retrieval_context,
            ),
            True,
        )


def _sync_vector_store_metadata(
    *,
    runtime: ReportRuntimeState,
    mode_ctx: RunContext,
    vector_store_id: str,
    taxonomy: list[str],
    categories: list[str],
    region: str,
    time_period: str,
    dependencies: ReportAnalysisDependencies,
) -> None:
    """Synchronize retained classification metadata without blocking analysis.

    The vector store is already indexed at this point. A retryable provider
    failure to mirror locally retained classification metadata must remain
    observable, but cannot invalidate source extraction or public validation.
    Non-retryable contract/configuration failures still stop the workflow.
    """

    try:
        dependencies.vector_store_update_metadata(
            VectorStoreUpdateMetadataRequest(
                schema_version="1.0",
                vector_store_id=vector_store_id,
                metadata=VectorStoreMetadata(
                    schema_version="1.0",
                    report_id=ReportId(runtime.file.file_id),
                    report_name=runtime.report_title,
                    taxonomy=taxonomy,
                    categories=categories,
                    region=region,
                    time_period=time_period,
                ),
                run_budget=report_runtime_run_budget(runtime),
            ),
            child_context(mode_ctx, task_id=f"{mode_ctx.task_id}:metadata"),
        )
    except AppError as exc:
        if not exc.retryable:
            raise
        logger.warning(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="vector_store_metadata_update_deferred",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "vector_store_id": vector_store_id,
                    "error_code": exc.code,
                    "retryable": True,
                    "next_action": "continue_with_locally_retained_classification",
                },
            )
        )


def _commit_final_validation_generation(runtime, ctx, report, evidence_paths):
    """Commit the reviewed validation against the exact promoted generation."""
    parent = Path(report.source_path).parent
    expected = parent.name if parent.parent.name == ".generations" else ""
    if not expected:
        raise AppError(
            code="analysis_generation_invalid",
            message="Promoted validation does not identify its generation",
            retryable=False,
        )
    request = AnalysisGenerationReadRequest(
        schema_version="1.0",
        output_dir=runtime.settings.output_dir,
        report_id=ReportId(runtime.file.file_id),
        report_slug=runtime.report_name,
    )
    current = report_analysis_store_service.read_generation(request, ctx)
    if (
        current.generation != expected
        or current.pack_paths.get("validation") != report.source_path
    ):
        raise AppError(
            code="analysis_generation_conflict",
            message="Analysis generation changed before final editorial validation",
            retryable=False,
        )
    committed = report_analysis_store_service.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version=request.schema_version,
            output_dir=request.output_dir,
            report_id=request.report_id,
            report_slug=request.report_slug,
            expected_generation=expected,
            packs={**current.packs, "validation": report.to_dict()},
        ),
        ctx,
    )
    replacements = {
        old_path: committed.pack_paths[name]
        for name, old_path in current.pack_paths.items()
    }
    paths = {
        name: replacements.get(path, path) for name, path in evidence_paths.items()
    }
    return (
        replace(report, source_path=committed.pack_paths["validation"]),
        paths,
        replacements,
    )


def run_report_analysis(
    runtime: ReportRuntimeState,
    source: ReportSourceState,
    selection: ReportSelectionState,
    indexing_state: VectorStoreIndexingState,
    dependencies: ReportAnalysisDependencies,
    *,
    taxonomy_openai_client=None,
    category_fit_openai_client=None,
    evidence_pack_openai_client=None,
    artifact_openai_client=None,
    validation_openai_client=None,
    regeneration_openai_client=None,
    figure_caption_openai_client=None,
    source_openai_client=None,
    source_dependencies: ReportSourceDependencies | None = None,
    visual_authority_canary: VisualAuthorityCanaryConfig | None = None,
) -> ReportAnalysisState:
    generation_request = AnalysisGenerationReadRequest(
        schema_version="1.0",
        output_dir=runtime.settings.output_dir,
        report_id=ReportId(runtime.file.file_id),
        report_slug=runtime.report_name,
    )
    try:
        parent_generation = report_analysis_store_service.read_generation(
            generation_request, runtime.ctx
        ).generation
    except AppError as exc:
        if exc.code != "analysis_generation_missing":
            raise
        parent_generation = ""
    if str(runtime.ctx.admission_decision_hash or "").strip():
        # Admission is the report workflow boundary.  Reject incomplete
        # attribution before vector-store or model work can begin.
        require_admitted_report_identity(
            runtime.ctx,
            legacy_source_values=(runtime.md5, runtime.file.file_id),
        )
    if runtime.execution_plan_hash:
        logger.info(
            log_event(
                runtime.ctx,
                role="orchestrator",
                event="minimal_execution_plan_consumed",
                module=logger.name,
                fields={
                    "plan_hash": runtime.execution_plan_hash,
                    "intent": runtime.execution_plan_intent,
                    "required_stages": runtime.planned_stages,
                    "consumer_stage": "analysis_complete",
                    "file_id": runtime.file.file_id,
                },
            )
        )
    mode_ctx = replace(
        child_context(runtime.ctx, task_id=f"{runtime.ctx.task_id}:vector_store"),
        report_id=runtime.file.file_id,
        source_identity_id=_analysis_source_identity_id(runtime.ctx),
        publisher_id=canonical_publisher_id(runtime.ctx),
        workflow="report_analysis",
        stage="vector_store",
        artifact_family="report",
    )
    vector_state = _await_vector_store_indexing(
        indexing_state,
        runtime,
        mode_ctx,
        dependencies,
    )
    record_state_progress(
        settings=runtime.settings,
        file_id=runtime.file.file_id,
        md5=runtime.md5,
        ctx=mode_ctx,
        dependencies=dependencies,
        stage="vector_store_ready",
        vector_store_id=vector_state.vector_store_id,
        vector_store_status=vector_state.vector_store_status,
        indexed_at_utc=vector_state.indexed_at_utc,
        openai_file_id=vector_state.openai_file_id,
        last_error=vector_state.last_error,
    )
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="source_validation",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=(runtime.file.file_id, runtime.md5 or ""),
        output_artifact_ids=(vector_state.vector_store_id or "",),
    )

    data = selection.payload
    evidence_ctx = child_context(mode_ctx, task_id=f"{mode_ctx.task_id}:evidence")
    packs: dict[str, dict] = {}
    evidence_error: Optional[Exception] = None
    evidence_kwargs: dict[str, Any] = {}
    artifact_kwargs: dict[str, Any] = {}
    if evidence_pack_openai_client is not None:
        evidence_kwargs["openai_client"] = evidence_pack_openai_client
    # Provider IDs and timestamps do not prove the bytes or current membership
    # of a vector store. Leave provenance unverified until that proof exists.
    vector_store_content_hash = None
    evidence_kwargs["vector_store_content_hash"] = vector_store_content_hash
    if visual_authority_canary is not None:
        evidence_kwargs["visual_ambiguity_source_identity"] = (
            visual_authority_canary.source_identity
        )
        try:
            if (
                "methods_batch_executor"
                in inspect.signature(dependencies.generate_evidence_packs).parameters
            ):
                evidence_kwargs["methods_batch_executor"] = execute_methods_batches
        except (TypeError, ValueError):
            pass
    chart_identity_enricher = None
    if source_openai_client is not None and source_dependencies is not None:
        source_pdf_path = source.analysis_pdf_path or runtime.local_pdf_path

        def chart_identity_enricher(page):
            return transcribe_chart_panel_identity(
                runtime,
                page,
                pdf_path=source_pdf_path,
                pdf_context=source.pdf_context or source.pdf_context_for_tasks,
                dependencies=source_dependencies,
                llm_client=source_openai_client,
            )

    if visual_authority_canary is not None:
        manifest = source.visual_manifest
        if manifest is None:
            raise AppError(
                code="visual_source_manifest_missing",
                message="Verified discovery requires prepared visual source context",
                retryable=False,
            )
        if not visual_source_manifest_is_reusable(
            manifest,
            source=source,
            source_identity=visual_authority_canary.source_identity,
            dependencies=(
                visual_authority_canary.dependencies
                or VerifiedClaimsVisualDependencies.default()
            ),
        ):
            raise AppError(
                code="visual_source_manifest_stale",
                message="Verified discovery requires current visual source context",
                retryable=False,
            )
    source_spans = build_findings_source_spans(
        source,
        extract_pdf_text=dependencies.extract_pdf_text,
        ctx=mode_ctx,
        chart_identity_enricher=chart_identity_enricher,
        visual_manifest=(
            source.visual_manifest if visual_authority_canary is not None else None
        ),
        visual_source_identity=(
            visual_authority_canary.source_identity
            if visual_authority_canary is not None
            else ""
        ),
    )
    # Page text from an OCR replacement is not automatically bound to the
    # original PDF's physical pages. Use source-page navigation only when the
    # extracted pages come directly from the original source.
    if (
        runtime.local_pdf_path
        and runtime.md5
        and (
            not source.analysis_pdf_path
            or source.analysis_pdf_path == runtime.local_pdf_path
        )
    ):
        evidence_kwargs["source_pdf_path"] = runtime.local_pdf_path
    if artifact_openai_client is not None:
        artifact_kwargs["openai_client"] = artifact_openai_client

    if runtime.parallel_within_file:
        try:
            retrieval_observer_supported = (
                "retrieval_results_observer"
                in inspect.signature(dependencies.generate_evidence_packs).parameters
            )
        except (TypeError, ValueError):
            retrieval_observer_supported = False
        retrieval_ready = Event()
        shared_retrieval_results: list = []

        def observe_shared_retrieval(results) -> None:
            shared_retrieval_results[:] = list(results or [])
            retrieval_ready.set()

        if retrieval_observer_supported:
            evidence_kwargs["retrieval_results_observer"] = observe_shared_retrieval

        def resolve_taxonomy_after_doc_map():
            if retrieval_observer_supported:
                retrieval_ready.wait()
            return _resolve_taxonomy_with_repair(
                runtime,
                mode_ctx,
                vector_state.vector_store_id,
                vector_store_content_hash,
                dependencies,
                openai_client=taxonomy_openai_client,
                retrieval_context=(
                    list(shared_retrieval_results)
                    if retrieval_observer_supported
                    else None
                ),
            )

        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="post_vector_store_parallel_start",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "tasks": ["taxonomy_categories", "evidence_packs"],
                    "max_workers": min(runtime.report_worker_limit, 2),
                },
            )
        )
        with ThreadPoolExecutor(
            max_workers=min(runtime.report_worker_limit, 2)
        ) as executor:
            taxonomy_future = executor.submit(
                resolve_taxonomy_after_doc_map,
            )
            evidence_future = executor.submit(
                dependencies.generate_evidence_packs,
                report_id=runtime.file.file_id,
                report_name=runtime.report_name,
                vector_store_id=vector_state.vector_store_id,
                settings=runtime.settings,
                ctx=evidence_ctx,
                md5=runtime.md5,
                publisher_name=runtime.publisher_name,
                source_url=runtime.source_url,
                source_text=source.text_response.text,
                source_spans=source_spans,
                **evidence_kwargs,
            )
            taxonomy_state, taxonomy_repaired = taxonomy_future.result()
            try:
                packs = evidence_future.result()
            except Exception as exc:
                evidence_error = exc
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="post_vector_store_parallel_complete",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "tasks": ["taxonomy_categories", "evidence_packs"],
                    "evidence_failed": evidence_error is not None,
                },
            )
        )
    else:
        taxonomy_state, taxonomy_repaired = _resolve_taxonomy_with_repair(
            runtime,
            mode_ctx,
            vector_state.vector_store_id,
            vector_store_content_hash,
            dependencies,
            openai_client=taxonomy_openai_client,
        )

    data.taxonomy = taxonomy_state.taxonomy
    data.region = taxonomy_state.region
    data.time_period = taxonomy_state.time_period
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="taxonomy",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=(vector_state.vector_store_id or "",),
        output_artifact_ids=tuple(taxonomy_state.taxonomy),
        repair_disposition=("targeted_repair" if taxonomy_repaired else "not_required"),
    )
    if taxonomy_repaired:
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage="taxonomy_structured_output_repair",
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=(vector_state.vector_store_id or "",),
            output_artifact_ids=tuple(taxonomy_state.taxonomy),
            repair_disposition="targeted_repair",
        )

    try:
        if not runtime.parallel_within_file:
            packs = dependencies.generate_evidence_packs(
                report_id=runtime.file.file_id,
                report_name=runtime.report_name,
                vector_store_id=vector_state.vector_store_id,
                settings=runtime.settings,
                ctx=evidence_ctx,
                md5=runtime.md5,
                publisher_name=runtime.publisher_name,
                source_url=runtime.source_url,
                source_text=source.text_response.text,
                source_spans=source_spans,
                **evidence_kwargs,
            )
        elif evidence_error is not None:
            raise evidence_error
    except AppError as exc:
        if exc.code == "doc_map_empty":
            doc_map_summary = exc.context if isinstance(exc.context, dict) else None
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="doc_map_validation_halt",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "code": exc.code,
                        "message": exc.message,
                        "has_content": doc_map_summary.get("has_content")
                        if doc_map_summary
                        else None,
                        "sections_count": doc_map_summary.get("sections_count")
                        if doc_map_summary
                        else None,
                        "title_present": doc_map_summary.get("title_present")
                        if doc_map_summary
                        else None,
                        "doc_id_present": doc_map_summary.get("doc_id_present")
                        if doc_map_summary
                        else None,
                        "summary_present": doc_map_summary.get("summary_present")
                        if doc_map_summary
                        else None,
                        "not_found_reason": doc_map_summary.get("not_found_reason")
                        if doc_map_summary
                        else "",
                    },
                )
            )
        raise

    packs.pop("_visual_ambiguity_quarantine", None)
    provisional_evidence = packs.pop("_provisional_findings", None)
    if visual_authority_canary is not None and not isinstance(
        provisional_evidence, dict
    ):
        raise AppError(
            code="provisional_evidence_handover_missing",
            message="Verified analysis requires its provisional evidence handover",
            retryable=False,
            context={"report_id": runtime.file.file_id},
        )
    mode_evidence_paths = pack_paths(
        runtime.settings.output_dir,
        runtime.file.file_id,
        runtime.report_name,
        [
            name
            for name in packs
            if not (provisional_evidence is not None and name == "findings")
        ],
        mode_ctx,
        dependencies,
    )
    logger.info(
        log_event(
            mode_ctx,
            role="orchestrator",
            event="evidence_packs_ready",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "vector_store_id": vector_state.vector_store_id,
                "pack_count": len(mode_evidence_paths),
            },
        )
    )
    record_state_progress(
        settings=runtime.settings,
        file_id=runtime.file.file_id,
        md5=runtime.md5,
        ctx=mode_ctx,
        dependencies=dependencies,
        stage="evidence_packs",
        vector_store_id=vector_state.vector_store_id,
        vector_store_status=vector_state.vector_store_status,
        indexed_at_utc=vector_state.indexed_at_utc,
        openai_file_id=vector_state.openai_file_id,
        last_error=vector_state.last_error,
    )
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="evidence_generation",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=(vector_state.vector_store_id or "",),
        output_artifact_ids=tuple(mode_evidence_paths.values()),
    )

    category_repaired = False
    category_reclassification_candidates: list[str] = []
    category_repair_response = ""
    try:
        context_category_state = _resolve_categories_from_report_context(
            runtime,
            title=data.title,
            publisher=data.publisher,
            taxonomy_state=taxonomy_state,
            evidence_pack_paths=mode_evidence_paths,
            mode_ctx=mode_ctx,
            dependencies=dependencies,
            openai_client=category_fit_openai_client,
        )
        category_repair_code = _category_fit_repair_code(context_category_state)
        if category_repair_code:
            if category_repair_code in {
                "category_fit_contradiction",
                "category_fit_incomplete",
            }:
                if category_repair_code == "category_fit_contradiction":
                    category_reclassification_candidates = (
                        _category_fit_reclassification_candidates(
                            context_category_state
                        )
                    )
                category_repair_response = json.dumps(
                    _serialize_context_category_fit_payload(
                        context_category_state.fit_response
                    ),
                    ensure_ascii=True,
                    separators=(",", ":"),
                )
            raise AppError(
                code=category_repair_code,
                message="Category fit did not resolve its category decision",
                retryable=False,
                context={
                    "category_ids": _category_fit_ambiguity_ids(context_category_state)
                },
            )
    except AppError as exc:
        if exc.code not in {
            "category_fit_empty",
            "category_fit_contradiction",
            "category_fit_incomplete",
        }:
            raise
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="context_category_fit_targeted_repair_started",
                module=logger.name,
                fields={
                    "file_id": runtime.file.file_id,
                    "error_code": exc.code,
                    "repair_attempt": 1,
                },
            )
        )
        context_category_state = _resolve_categories_from_report_context(
            runtime,
            title=data.title,
            publisher=data.publisher,
            taxonomy_state=taxonomy_state,
            evidence_pack_paths=mode_evidence_paths,
            mode_ctx=mode_ctx,
            dependencies=dependencies,
            openai_client=category_fit_openai_client,
            repair_attempt=1,
            repair_error=exc.code,
            repair_response=category_repair_response,
            candidate_category_ids=category_reclassification_candidates,
        )
        category_repaired = True
        category_repair_code = _category_fit_repair_code(context_category_state)
        if category_repair_code == "category_fit_contradiction":
            abstained_fit_response = _abstain_unresolved_category_fits(
                context_category_state.fit_response
            )
            context_category_state = replace(
                context_category_state,
                category_assignment=CategoryAssignment(
                    schema_version="1.1",
                    categories=[],
                    category_labels=[],
                    unmapped_tags=[],
                ),
                fit_response=abstained_fit_response,
            )
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="context_category_fit_abstained_after_repair",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "candidate_ids": _category_fit_ambiguity_ids(
                            context_category_state
                        ),
                        "repair_attempt": 1,
                    },
                )
            )
            category_repair_code = ""
        if category_repair_code:
            raise AppError(
                code=category_repair_code,
                message=(
                    "Targeted category repair did not resolve its category decision"
                ),
                retryable=False,
                context={
                    "category_ids": _category_fit_ambiguity_ids(context_category_state),
                    "repair_attempt": 1,
                },
            ) from exc
    category_assignment = context_category_state.category_assignment
    if not category_assignment.categories:
        abstained_fit_response = _mark_all_rejected_category_fits_as_abstention(
            context_category_state.fit_response
        )
        if abstained_fit_response != context_category_state.fit_response:
            context_category_state = replace(
                context_category_state,
                fit_response=abstained_fit_response,
            )
    data.categories = category_assignment.categories
    for pack_name, payload in (
        ("report_context", asdict(context_category_state.report_context)),
        (
            "context_category_fit",
            _serialize_context_category_fit_payload(
                context_category_state.fit_response
            ),
        ),
    ):
        packs[pack_name] = payload
        stored_pack = dependencies.analysis_store_pack(
            AnalysisStorePackRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name=pack_name,
                payload=payload,
                report_slug=runtime.report_name,
            ),
            child_context(mode_ctx, task_id=f"{mode_ctx.task_id}:{pack_name}"),
        )
        mode_evidence_paths[pack_name] = stored_pack.output_path
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="category_fit",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=tuple(mode_evidence_paths.values()),
        output_artifact_ids=tuple(category_assignment.categories),
        repair_disposition=("targeted_repair" if category_repaired else "not_required"),
    )
    if category_repaired:
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage="category_fit_structured_output_repair",
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=("category_fit",),
            output_artifact_ids=tuple(category_assignment.categories),
            repair_disposition="targeted_repair",
        )
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="structured_output_repair",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=(vector_state.vector_store_id or "",),
        output_artifact_ids=tuple(
            value
            for value in (
                *taxonomy_state.taxonomy,
                *category_assignment.categories,
            )
            if value
        ),
        terminal_outcome=(
            "succeeded" if taxonomy_repaired or category_repaired else "skipped"
        ),
        repair_disposition=(
            "targeted_repair"
            if taxonomy_repaired or category_repaired
            else "not_required"
        ),
    )
    if vector_state.vector_store_id:
        _sync_vector_store_metadata(
            runtime=runtime,
            mode_ctx=mode_ctx,
            vector_store_id=vector_state.vector_store_id,
            taxonomy=taxonomy_state.taxonomy,
            categories=category_assignment.categories,
            region=taxonomy_state.region,
            time_period=taxonomy_state.time_period,
            dependencies=dependencies,
        )
    logger.info(
        log_event(
            mode_ctx,
            role="orchestrator",
            event="context_first_categories_resolved",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "categories": category_assignment.categories,
                "category_labels": category_assignment.category_labels,
            },
        )
    )

    doc_map_pack = packs.get("doc_map", {})
    provenance_roles = getattr(runtime.source_identity, "provenance_roles", None)
    source_publisher = str(
        getattr(provenance_roles, "publisher_name", "") or ""
    ).strip()
    artifact_doc_map = dict(doc_map_pack) if isinstance(doc_map_pack, dict) else {}
    if source_publisher:
        artifact_doc_map["publisher"] = source_publisher
    if provenance_roles is not None:
        artifact_doc_map["provenance_roles"] = _serialize_source_provenance_roles(
            provenance_roles
        )
    if artifact_doc_map != doc_map_pack:
        packs["doc_map"] = artifact_doc_map
        doc_map_path = dependencies.analysis_store_pack(
            AnalysisStorePackRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                pack_name="doc_map",
                payload=artifact_doc_map,
                report_slug=runtime.report_name,
            ),
            mode_ctx,
        ).output_path
        mode_evidence_paths["doc_map"] = doc_map_path
    if isinstance(doc_map_pack, dict):
        doc_map_title, resolved_publisher, title_source, publisher_source = (
            resolve_doc_map_metadata(doc_map_pack)
        )
        source_title = str(getattr(source.title_resolution, "title", "") or "").strip()
        approved_source_title = source_backed_title(source.title_resolution)
        if approved_source_title:
            data.title = approved_source_title
        elif doc_map_title and not source_title:
            data.title = doc_map_title
        if source_publisher:
            data.publisher = source_publisher
        elif resolved_publisher:
            data.publisher = resolved_publisher
        if doc_map_title or resolved_publisher:
            logger.info(
                log_event(
                    mode_ctx,
                    role="orchestrator",
                    event="doc_map_resolved_metadata",
                    module=logger.name,
                    fields={
                        "file_id": runtime.file.file_id,
                        "title": data.title,
                        "publisher": data.publisher,
                        "title_source": title_source or "ingest_payload",
                        "publisher_source": publisher_source or "unset",
                    },
                )
            )

    base_payload = normalize_report(data, runtime.ctx)
    artifacts_payload: dict | None = None
    verified_authority_context: VerifiedAuthorityContext | None = None
    try:
        artifact_ctx = child_context(mode_ctx, task_id=f"{mode_ctx.task_id}:artifacts")
        if visual_authority_canary is not None:
            artifact_kwargs["visual_authority_admitter"] = (
                build_visual_authority_admitter(
                    config=visual_authority_canary,
                    pdf_path=source.analysis_pdf_path or runtime.local_pdf_path,
                    default_output_dir=runtime.settings.output_dir,
                    report_name=runtime.report_name,
                    evidence_packs=packs,
                    ctx=artifact_ctx,
                    settings=runtime.settings,
                    doc_map=artifact_doc_map,
                    provisional_evidence=provisional_evidence,
                    source_spans=source_spans,
                    run_budget=report_runtime_run_budget(runtime),
                )
            )
            artifact_kwargs["provisional_evidence"] = provisional_evidence
            artifact_kwargs["coverage_gap_challenger"] = lambda request: (
                challenge_editorial_coverage(
                    request,
                    settings=runtime.settings,
                    openai_client=artifact_openai_client,
                    report_id=runtime.file.file_id,
                    report_name=runtime.report_name,
                )
            )
        with ArtifactStepTaskScheduler(runtime.settings) as artifact_executor:
            artifact_kwargs["artifact_step_executor"] = artifact_executor
            artifacts_payload = dependencies.generate_artifacts(
                report_id=runtime.file.file_id,
                report_name=runtime.report_name,
                doc_map=artifact_doc_map,
                evidence_packs=packs,
                settings=runtime.settings,
                vector_store_id=vector_state.vector_store_id,
                vector_store_content_hash=vector_store_content_hash,
                source_status=source.text_status,
                categories=category_assignment.category_labels,
                category_ids=category_assignment.categories,
                ctx=artifact_ctx,
                md5=runtime.md5,
                publisher_name=runtime.publisher_name,
                source_url=runtime.source_url,
                **artifact_kwargs,
            )
        if visual_authority_canary is not None:
            cache = (
                artifacts_payload.get("_cache")
                if isinstance(artifacts_payload, dict)
                else None
            )
            canary = (
                cache.get("visual_authority_canary")
                if isinstance(cache, dict)
                else None
            )
            if not isinstance(canary, dict) or canary.get("enabled") is not True:
                raise AppError(
                    code="verified_facts_canary_artifacts_missing",
                    message=(
                        "Verified-facts canary generation returned a legacy "
                        "artifact without its authority snapshot"
                    ),
                    retryable=False,
                    context={"report_id": runtime.file.file_id},
                )
            verified_authority_context = build_verified_authority_context(
                artifacts_payload,
                expected_source_identity=visual_authority_canary.source_identity,
            )
        mode_evidence_paths["artifacts"] = pack_paths(
            runtime.settings.output_dir,
            runtime.file.file_id,
            runtime.report_name,
            ["artifacts"],
            mode_ctx,
            dependencies,
        )["artifacts"]
        record_state_progress(
            settings=runtime.settings,
            file_id=runtime.file.file_id,
            md5=runtime.md5,
            ctx=mode_ctx,
            dependencies=dependencies,
            stage="artifacts_ready",
            vector_store_id=vector_state.vector_store_id,
            vector_store_status=vector_state.vector_store_status,
            indexed_at_utc=vector_state.indexed_at_utc,
            openai_file_id=vector_state.openai_file_id,
            last_error=vector_state.last_error,
        )
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage="artifact_generation",
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=tuple(mode_evidence_paths.values()),
            output_artifact_ids=(mode_evidence_paths["artifacts"],),
        )
    except AppError as exc:
        logger.info(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="artifacts_generation_failed",
                module=logger.name,
                fields={"file_id": runtime.file.file_id, "error": str(exc)},
            )
        )
        raise
    except Exception as exc:
        logger.exception(
            log_event(
                mode_ctx,
                role="orchestrator",
                event="artifacts_generation_failed",
                module=logger.name,
                fields={"file_id": runtime.file.file_id, "error": str(exc)},
            )
        )
        raise AppError(
            code="artifacts_generation_failed",
            message="Artifact generation failed before report validation",
            cause=exc,
            retryable=False,
            context={"file_id": runtime.file.file_id},
        ) from exc

    normalized_payload = _attach_payload_analysis_metadata(
        merge_artifacts_into_payload(deepcopy(base_payload), artifacts_payload or {}),
        vector_store_id=vector_state.vector_store_id,
        evidence_paths=mode_evidence_paths,
    )
    authoritative_evidence_packs = (
        verified_authority_context.evidence_packs
        if verified_authority_context is not None
        else {}
    )
    factual_evidence_packs = authoritative_evidence_packs or packs
    factual_source_identity = (
        verified_authority_context.source_identity
        if verified_authority_context is not None
        else _analysis_source_identity_id(mode_ctx)
    )
    caption_packs = factual_evidence_packs
    caption_result = generate_figure_captions(
        runtime=runtime,
        selection=selection,
        payload=normalized_payload,
        doc_map=(
            {}
            if verified_authority_context is not None
            else (
                packs.get("doc_map", {})
                if isinstance(packs.get("doc_map"), dict)
                else {}
            )
        ),
        findings_pack=caption_packs.get("findings", {})
        if isinstance(caption_packs.get("findings"), dict)
        else {},
        artifacts_payload=artifacts_payload or {},
        dependencies=dependencies.figure_caption,
        llm_client=figure_caption_openai_client,
    )
    if caption_result.pack_path:
        mode_evidence_paths["figure_captions"] = caption_result.pack_path
        base_payload = normalize_report(caption_result.payload, runtime.ctx)
        normalized_payload = _attach_payload_analysis_metadata(
            merge_artifacts_into_payload(
                deepcopy(base_payload), artifacts_payload or {}
            ),
            vector_store_id=vector_state.vector_store_id,
            evidence_paths=mode_evidence_paths,
        )
    _ensure_report_payload_complete(
        normalized_payload,
        artifacts=artifacts_payload or {},
        ctx=mode_ctx,
        file_id=runtime.file.file_id,
        stage="pre_validation",
    )
    validation_report = _run_validation_with_fallback(
        runtime=runtime,
        mode_ctx=mode_ctx,
        dependencies=dependencies,
        validation_req=ValidationRequest(
            schema_version="1.0",
            report_id=ReportId(runtime.file.file_id),
            report=normalized_payload,
            artifacts=artifacts_payload or {},
            evidence_packs=factual_evidence_packs,
            vector_store_id=vector_state.vector_store_id,
            vector_store_content_hash=vector_store_content_hash or "",
            source_id=factual_source_identity,
            validation_mode=(
                "verified_facts" if verified_authority_context is not None else "full"
            ),
            publisher_name=runtime.publisher_name,
            report_name=runtime.source_report_name or runtime.report_title,
            source_url=runtime.source_url,
            source_text=source.text_response.text,
            source_pages=source.text_response.pages,
            source_title_resolution=source.title_resolution,
        ),
        pack_name="validation",
        openai_client=validation_openai_client,
    )
    semantic_review_capture: list[_PublicEditorialReviewReuse] = []
    editorial_validation, editorial_before_path = (
        _evaluate_and_store_public_editorial_quality(
            runtime=runtime,
            dependencies=dependencies,
            artifacts=artifacts_payload or {},
            pack_name="public_editorial_quality_before",
            ctx=mode_ctx,
            openai_client=validation_openai_client,
            verified_source_identity=(
                factual_source_identity
                if verified_authority_context is not None
                else ""
            ),
            verified_fact_digest=(
                verified_authority_context.verified_fact_digest
                if verified_authority_context is not None
                else ""
            ),
            evidence_packs=factual_evidence_packs,
            semantic_review_capture=semantic_review_capture,
        )
    )
    validation_report = _merge_public_editorial_quality(
        validation_report, editorial_validation
    )
    _store_validation_snapshot(
        runtime=runtime,
        dependencies=dependencies,
        report=validation_report,
        pack_name="validation",
        ctx=mode_ctx,
    )
    if editorial_before_path:
        mode_evidence_paths["public_editorial_quality_before"] = editorial_before_path
    if validation_report.source_path:
        mode_evidence_paths["validation"] = validation_report.source_path
    record_state_progress(
        settings=runtime.settings,
        file_id=runtime.file.file_id,
        md5=runtime.md5,
        ctx=mode_ctx,
        dependencies=dependencies,
        stage="validation_complete",
        vector_store_id=vector_state.vector_store_id,
        vector_store_status=vector_state.vector_store_status,
        indexed_at_utc=vector_state.indexed_at_utc,
        openai_file_id=vector_state.openai_file_id,
        last_error=vector_state.last_error,
    )

    regeneration_attempts: List[RegenerationAttemptResult] = []
    regeneration_loop_state = RegenerationLoopState(
        attempt_count=0,
        max_attempts=int(runtime.settings.validation_regeneration_max_attempts),
        final_status="pass" if validation_report.status == "pass" else "fail",
        max_reached=False,
    )
    if validation_report.status != "pass" and isinstance(artifacts_payload, dict):
        if parent_generation:
            raise AppError(
                code="analysis_generation_conflict",
                message=(
                    "Regeneration cannot safely adopt an existing analysis generation"
                ),
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        (
            artifacts_payload,
            validation_report,
            regeneration_attempts,
            regeneration_loop_state,
            regeneration_paths,
            payload_identity_overrides,
        ) = _run_validation_regeneration_loop(
            runtime=runtime,
            mode_ctx=mode_ctx,
            base_payload=base_payload,
            current_artifacts=artifacts_payload,
            current_validation_report=validation_report,
            evidence_packs=factual_evidence_packs,
            discovery_evidence_packs=packs,
            source_identity=factual_source_identity,
            source_status=source.text_status,
            source_text=source.text_response.text,
            source_pages=source.text_response.pages,
            source_title_resolution=source.title_resolution,
            category_labels=category_assignment.category_labels,
            vector_store_id=vector_state.vector_store_id,
            dependencies=dependencies,
            validation_openai_client=validation_openai_client,
            regeneration_openai_client=regeneration_openai_client,
            verified_source_identity=(
                factual_source_identity
                if verified_authority_context is not None
                else ""
            ),
            verified_fact_digest=(
                verified_authority_context.verified_fact_digest
                if verified_authority_context is not None
                else ""
            ),
            verified_authority_context=verified_authority_context,
            expected_generation=parent_generation,
        )
        if payload_identity_overrides:
            # Do not mutate the completed selection snapshot, but propagate
            # promoted identity corrections to every downstream consumer.
            data = deepcopy(data)
        for field_name, value in payload_identity_overrides.items():
            setattr(base_payload, field_name, str(value))
            setattr(data, field_name, str(value))
        mode_evidence_paths.update(regeneration_paths)
        if validation_report.source_path:
            mode_evidence_paths["validation"] = validation_report.source_path
        if regeneration_attempts and "artifacts" not in regeneration_paths:
            mode_evidence_paths["artifacts"] = regeneration_attempts[-1].artifacts_path

    validation_outcome = "succeeded" if validation_report.status == "pass" else "failed"
    validation_failure = (
        "" if validation_outcome == "succeeded" else "validation_failed"
    )
    validation_repair_disposition = _validation_repair_disposition(
        validation_outcome, len(regeneration_attempts)
    )
    for stage in ("grounding_validation", "semantic_validation"):
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage=stage,
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=(mode_evidence_paths.get("artifacts", ""),),
            output_artifact_ids=(mode_evidence_paths.get("validation", ""),),
            terminal_outcome=validation_outcome,
            failure_code=validation_failure,
            repair_disposition=validation_repair_disposition,
        )
    if regeneration_attempts:
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage="regeneration",
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=(mode_evidence_paths.get("artifacts", ""),),
            output_artifact_ids=tuple(
                attempt.artifacts_path for attempt in regeneration_attempts
            ),
            terminal_outcome=validation_outcome,
            failure_code=validation_failure,
            repair_disposition="targeted_repair",
        )
    else:
        record_validation_analysis_stage(
            settings=runtime.settings,
            ctx=mode_ctx,
            stage="regeneration",
            source_identity_id=_analysis_source_identity_id(mode_ctx),
            input_artifact_ids=(mode_evidence_paths.get("artifacts", ""),),
            output_artifact_ids=(mode_evidence_paths.get("validation", ""),),
            terminal_outcome="skipped",
            repair_disposition=validation_repair_disposition,
        )

    promoted_regeneration = any(
        attempt.promotion_outcome == "promoted" for attempt in regeneration_attempts
    )
    editorial_after_validation, editorial_after_path = (
        _evaluate_and_store_public_editorial_quality(
            runtime=runtime,
            dependencies=dependencies,
            artifacts=artifacts_payload or {},
            pack_name="public_editorial_quality_after",
            ctx=mode_ctx,
            openai_client=validation_openai_client,
            verified_source_identity=(
                factual_source_identity
                if verified_authority_context is not None
                else ""
            ),
            verified_fact_digest=(
                verified_authority_context.verified_fact_digest
                if verified_authority_context is not None
                else ""
            ),
            evidence_packs=factual_evidence_packs,
            semantic_review_reuse=(
                semantic_review_capture[0] if semantic_review_capture else None
            ),
        )
    )
    validation_report = _merge_public_editorial_quality(
        validation_report,
        editorial_after_validation,
        # Only a candidate that actually crossed the atomic promotion boundary
        # may replace the prior editorial findings. Rejected, rolled-back and
        # skipped attempts must not turn an unchanged artifact into a false
        # PASS merely because the after-review model returned pass.
        replace_existing=promoted_regeneration,
    )
    if promoted_regeneration:
        validation_report, mode_evidence_paths, replacements = (
            _commit_final_validation_generation(
                runtime, mode_ctx, validation_report, mode_evidence_paths
            )
        )
    else:
        if not isinstance(artifacts_payload, dict):
            raise AppError(
                code="analysis_generation_invalid",
                message="Cannot commit final validation without analysis artifacts",
                retryable=False,
                context={"report_id": runtime.file.file_id},
            )
        candidate_name = "validation_retained_claim_validation_candidate"
        candidate_path = dependencies.analysis_pack_path(
            AnalysisPackPathRequest(
                schema_version="1.0",
                output_dir=runtime.settings.output_dir,
                report_id=ReportId(runtime.file.file_id),
                report_slug=runtime.report_name,
                pack_name=candidate_name,
            ),
            mode_ctx,
        ).output_path
        generation_packs = {
            "artifacts": artifacts_payload,
            "validation": validation_report.to_dict(),
            "authoritative_evidence": factual_evidence_packs,
        }
        if file_service.file_exists(
            FileExistsRequest(schema_version="1.0", path=candidate_path), mode_ctx
        ).exists:
            candidate = dependencies.read_json(
                ReadJsonRequest(schema_version="1.0", path=candidate_path), mode_ctx
            ).payload
            if not isinstance(candidate, dict) or candidate.get(
                "artifact_hash"
            ) != sha256_json(artifacts_payload):
                raise AppError(
                    code="retained_claim_candidate_artifact_mismatch",
                    message=(
                        "Retained claim candidate does not match analysis artifacts"
                    ),
                    retryable=False,
                    context={"report_id": runtime.file.file_id},
                )
            generation_packs[candidate_name] = candidate
        committed = report_analysis_store_service.commit_generation(
            AnalysisGenerationCommitRequest(
                schema_version=generation_request.schema_version,
                output_dir=generation_request.output_dir,
                report_id=generation_request.report_id,
                report_slug=generation_request.report_slug,
                expected_generation=parent_generation,
                packs=generation_packs,
            ),
            mode_ctx,
        )
        replacements = {
            old: committed.pack_paths[name]
            for name in ("artifacts", "validation")
            if (old := mode_evidence_paths.get(name))
        }
        mode_evidence_paths = {
            name: replacements.get(path, path)
            for name, path in mode_evidence_paths.items()
        }
        validation_report = replace(
            validation_report, source_path=committed.pack_paths["validation"]
        )
        mode_evidence_paths["artifacts"] = committed.pack_paths["artifacts"]
        if candidate_name in committed.pack_paths:
            mode_evidence_paths[candidate_name] = committed.pack_paths[candidate_name]
    regeneration_attempts = [
        replace(
            attempt,
            artifacts_path=replacements.get(
                attempt.artifacts_path, attempt.artifacts_path
            ),
            validation_path=replacements.get(
                attempt.validation_path, attempt.validation_path
            ),
            candidate_audit_path=replacements.get(
                attempt.candidate_audit_path, attempt.candidate_audit_path
            ),
        )
        for attempt in regeneration_attempts
    ]
    if editorial_after_path:
        mode_evidence_paths["public_editorial_quality_after"] = editorial_after_path
    if validation_report.source_path:
        mode_evidence_paths["validation"] = validation_report.source_path

    validation_outcome = "succeeded" if validation_report.status == "pass" else "failed"
    validation_failure = (
        "" if validation_outcome == "succeeded" else "validation_failed"
    )

    normalized_payload = _attach_payload_analysis_metadata(
        merge_artifacts_into_payload(deepcopy(base_payload), artifacts_payload or {}),
        vector_store_id=vector_state.vector_store_id,
        evidence_paths=mode_evidence_paths,
    )
    data_dict = normalized_payload.to_dict()
    if artifacts_payload:
        data_dict["artifacts"] = artifacts_payload
    data_dict["evidence_packs"] = packs
    data_dict["authoritative_evidence_packs"] = authoritative_evidence_packs
    if verified_authority_context is not None:
        data_dict["verified_authority_context"] = asdict(verified_authority_context)
    if validation_report:
        data_dict["validation_report"] = validation_report.to_dict()
    source_authors = tuple(getattr(provenance_roles, "author_names", ()) or ())
    data_dict["report_identity_author"] = (
        str(source_authors[0]).strip()
        if source_authors
        else resolve_doc_map_primary_contributor(
            packs.get("doc_map", {}) if isinstance(packs.get("doc_map"), dict) else {}
        )
    )
    data_dict["report_identity_author_kind"] = str(
        getattr(provenance_roles, "author_kind", "unknown") or "unknown"
    )
    if provenance_roles is not None:
        data_dict["source_provenance_roles"] = _serialize_source_provenance_roles(
            provenance_roles
        )
    data_dict["categories_display"] = category_assignment.category_labels
    data_dict["analysis_mode"] = runtime.analysis_mode
    data_dict["regeneration_loop_state"] = asdict(regeneration_loop_state)
    data_dict["regeneration_attempts"] = [
        asdict(item) for item in regeneration_attempts
    ]
    snapshot_name = f"analysis_{runtime.analysis_mode}"
    snapshot_path = dependencies.analysis_store_pack(
        AnalysisStorePackRequest(
            schema_version="1.0",
            output_dir=runtime.settings.output_dir,
            report_id=ReportId(runtime.file.file_id),
            pack_name=snapshot_name,
            payload=data_dict,
            report_slug=runtime.report_name,
        ),
        mode_ctx,
    ).output_path
    mode_evidence_paths[snapshot_name] = snapshot_path
    record_validation_analysis_stage(
        settings=runtime.settings,
        ctx=mode_ctx,
        stage="analysis_complete",
        source_identity_id=_analysis_source_identity_id(mode_ctx),
        input_artifact_ids=tuple(mode_evidence_paths.values()),
        output_artifact_ids=(snapshot_path,),
        terminal_outcome=validation_outcome,
        failure_code=validation_failure,
    )
    logger.info(
        log_event(
            mode_ctx,
            role="orchestrator",
            event="report_payload_ready",
            module=logger.name,
            fields={
                "file_id": runtime.file.file_id,
                "output_schema_version": normalized_payload.schema_version,
                "artifact_family_statuses": _artifact_family_statuses(
                    artifacts_payload
                ),
                "evidence_pack_names": sorted(str(name) for name in packs),
                "evidence_pack_count": len(packs),
                "validation_status": validation_report.status
                if validation_report
                else "not_run",
                "validation_issue_count": len(validation_report.issues)
                if validation_report
                else 0,
                "category_count": len(category_assignment.categories),
                "retained_snapshot_path": str(snapshot_path),
            },
        )
    )

    return ReportAnalysisState(
        schema_version="1.0",
        runtime=runtime,
        source=source,
        selection=selection,
        payload=data,
        normalized_payload=normalized_payload,
        data_dict=data_dict,
        evidence_paths=dict(mode_evidence_paths),
        evidence_packs=packs,
        authoritative_evidence_packs=authoritative_evidence_packs,
        verified_authority_context=verified_authority_context,
        artifacts_payload=artifacts_payload,
        validation_report=validation_report,
        category_labels=list(category_assignment.category_labels),
        vector_store_id=vector_state.vector_store_id,
        vector_store_status=vector_state.vector_store_status,
        indexed_at_utc=vector_state.indexed_at_utc,
        openai_file_id=vector_state.openai_file_id,
        last_error=vector_state.last_error,
        regeneration_loop_state=regeneration_loop_state,
        regeneration_attempts=list(regeneration_attempts),
    )
