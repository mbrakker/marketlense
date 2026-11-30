"""Code-reviewed typed handler registry for the durable workflow queue.

The registry is deliberately not a DAG authoring system.  It defines the fixed
MarketLense graph, payload/result contracts, and the only downstream queue types
that a handler may request.  Domain adapters can be replaced incrementally while
the queue lifecycle remains unchanged.
"""

# ruff: noqa: E501, F401

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Callable

from src.contracts.acquisition_handoff import VerifiedAcquisitionIngestHandoffRequest
from src.contracts.analytics_projection import (
    PROJECTION_SCHEMA_VERSION,
    ClaimEmbeddingWorkflowRequest,
)
from src.contracts.browser_download import (
    ReportDownloadDriveUpload,
    ReportDownloadOrchestratorRequest,
)
from src.contracts.config import (
    AppSettings,
    ConfigLoadRequest,
    IngestSettingsBuildRequest,
)
from src.contracts.cover_images import CoverImageGenerationRequest, CoverImageReport
from src.contracts.cross_report_analysis import (
    CROSS_REPORT_ANALYSIS_SCHEMA_VERSION,
    CrossReportAnalysisOrchestratorRequest,
    CrossReportAnalysisRequest,
    CrossReportProjectedDataReadRequest,
    CrossReportPublishPackage,
    CrossReportValidationResult,
    validate_cross_report_contract,
)
from src.contracts.drive import DriveFile
from src.contracts.files import ReadBytesRequest, WriteBytesRequest
from src.contracts.mailbox_acquisition import MailReportAcquisitionRequest
from src.contracts.publish import PublishSettings
from src.contracts.publisher_inventory import PublisherInventoryDiscoveryRequest
from src.contracts.report_cards import CoverFingerprint
from src.contracts.run_budget import BudgetOverrideContext
from src.contracts.run_context import RunContext
from src.contracts.signal_candidates import (
    SIGNAL_CANDIDATE_SCHEMA_VERSION,
    SignalCandidateExtractionRequest,
    SignalCandidateReadRequest,
)
from src.contracts.wordpress_entities import (
    WORDPRESS_ENTITY_SCHEMA_VERSION,
    SignalPostGenerationRequest,
    SignalPostWorkflowRequest,
    SignalPublishProjection,
)
from src.contracts.wordpress_intelligence_projection import (
    WORDPRESS_INTELLIGENCE_SCHEMA_VERSION,
    WordPressIntelligenceSourceReadRequest,
    WordPressIntelligenceSyncRequest,
)
from src.contracts.workflow_control import (
    AutonomousPublicationPolicy,
    WorkflowControlSettings,
)
from src.contracts.workflow_queue import (
    AnalyticsProjectionPayload,
    AnalyticsProjectionResult,
    BriefingGenerationPayload,
    BriefingGenerationResult,
    BriefingOpportunityPayload,
    BriefingOpportunityResult,
    ClaimEmbeddingPayload,
    ClaimEmbeddingResult,
    CoverGenerationPayload,
    CoverGenerationResult,
    MailboxDeliveryPayload,
    MailboxDeliveryResult,
    MaintenancePayload,
    PublicationReadinessPayload,
    PublicationReadinessRecord,
    PublicationReadinessResult,
    PublisherDiscoveryPayload,
    PublisherDiscoveryResult,
    QueuePayload,
    ReportAcquisitionPayload,
    ReportAcquisitionResult,
    ReportAnalysisPayload,
    ReportAnalysisResult,
    ReportRenderPayload,
    ReportRenderResult,
    ReportSelectionPayload,
    ReportSelectionResult,
    SignalCandidatePayload,
    SignalCandidateResult,
    SignalGenerationPayload,
    SignalGenerationResult,
    SourceIngestPayload,
    SourceIngestResult,
    WordPressProjectionPayload,
    WordPressProjectionResult,
    WordPressPublishPayload,
    WordPressPublishResult,
    WorkflowJob,
    WorkflowJobSubmission,
    WorkflowStageResult,
)
from src.generators.cover_image_generator import generate_cover_images
from src.generators.publish_readiness_generator import verify_publish_readiness
from src.generators.signal_post_generator import build_signal_publish_projection
from src.orchestrators._publish_orchestrator.cross_report import (
    _signal_validation_sha256,
)
from src.orchestrators._report_analysis_orchestrator.manifest import (
    record_validation_manifest_stage,
)
from src.orchestrators._workflow_queue_handlers.report_pipeline import (
    _report_queue_validation_context,
)
from src.orchestrators.acquisition_ingest_handoff_orchestrator import (
    build_source_ingest_submission_from_verified_acquisition,
)
from src.orchestrators.admission_preflight_orchestrator import (
    admission_configuration_hash,
    admission_policy_hash,
)
from src.orchestrators.claim_embedding_orchestrator import (
    run_claim_embedding_workflow,
)
from src.orchestrators.cross_report_analysis_orchestrator import (
    run_cross_report_analysis,
)
from src.orchestrators.mail_report_acquisition_orchestrator import (
    run_mail_report_acquisition,
)
from src.orchestrators.publish_orchestrator import (
    _cross_report_publish_authorization_error,
    publish_cross_report_package,
    run_publish,
)
from src.orchestrators.publisher_inventory_orchestrator import (
    run_publisher_inventory_discovery,
)
from src.orchestrators.report_download_orchestrator import run_report_download
from src.orchestrators.report_pipeline_orchestrator import run_report_pipeline
from src.orchestrators.signal_candidate_orchestrator import (
    run_signal_candidate_extraction,
)
from src.orchestrators.signal_post_orchestrator import (
    generate_signal_post_projection,
)
from src.orchestrators.wordpress_intelligence_projection_orchestrator import (
    sync_wordpress_intelligence_projection,
)
from src.services import analytics_store_service
from src.services.config_service import (
    build_ingest_settings,
    load_browser_download_settings,
    load_mailbox_acquisition_settings,
    load_publish_settings,
    load_publisher_inventory_settings,
    load_settings,
    load_workflow_control_settings,
)
from src.services.file_service import read_bytes, write_bytes
from src.services.workflow_queue_service import (
    approve_publication_package,
    freeze_briefing_opportunity,
    publication_approval_is_valid,
    record_publication_readiness,
    upsert_briefing_opportunity,
)
from src.utils.clock import utc_now_iso
from src.utils.errors import AppError
from src.utils.logging import log_event
from src.utils.wp_auth import build_auth_header

from .shared import WorkflowQueueHandlerResult, _boolean_attribute, _digest

logger = logging.getLogger("market_lense.workflow_queue_publishing")


def _publication_override_requested(payload: PublicationReadinessPayload) -> bool:
    for raw_key, value in payload.attributes.items():
        key = str(raw_key).casefold()
        if "override" in key or key.startswith("force_publish"):
            if isinstance(value, list):
                if value:
                    return True
            elif value not in (False, None, "", 0):
                return True
    return False


def _contract_payload_sha256(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _signal_manifest_replay_reason(
    package: CrossReportPublishPackage,
    app_settings: AppSettings,
    ctx: RunContext,
) -> str:
    """Revalidate a Signal package against its immutable candidate manifest."""

    metadata = package.machine_metadata
    candidate_group_id = str(metadata.get("candidate_group_id") or "").strip()
    manifest_sha256 = str(metadata.get("candidate_manifest_sha256") or "").strip()
    if not candidate_group_id or not manifest_sha256:
        return "signal_manifest_reference_missing"
    candidate_ids_value = metadata.get("candidate_ids")
    if (
        isinstance(candidate_ids_value, list)
        and candidate_ids_value
        and all(
            isinstance(value, str) and value.strip() for value in candidate_ids_value
        )
    ):
        candidate_ids = list(candidate_ids_value)
    else:
        return "signal_manifest_candidate_ids_invalid"

    signal_store_db = str(app_settings.signal_store_db or app_settings.reports_db)
    try:
        candidate_data = analytics_store_service.read_signal_candidates(
            SignalCandidateReadRequest(
                schema_version=SIGNAL_CANDIDATE_SCHEMA_VERSION,
                db_path=signal_store_db,
                manifest_sha256=manifest_sha256,
                candidate_ids=candidate_ids,
                group_ids=[candidate_group_id],
                source_report_ids=list(package.selected_report_ids),
                evidence_ids=list(package.evidence_reference_ids),
                validation_statuses=["approved"],
                limit=max(1, len(candidate_ids)),
            ),
            ctx,
        )
        if (
            candidate_data.manifest_sha256 != manifest_sha256
            or len(candidate_data.groups) != 1
        ):
            return "signal_manifest_snapshot_invalid"
        group = candidate_data.groups[0]
        if (
            group.group_id != candidate_group_id
            or group.source_report_ids != list(package.selected_report_ids)
            or group.evidence_ids != list(package.evidence_reference_ids)
            or group.candidate_ids != candidate_ids
        ):
            return "signal_manifest_package_mismatch"
        current_candidate_data = analytics_store_service.read_signal_candidates(
            SignalCandidateReadRequest(
                schema_version=SIGNAL_CANDIDATE_SCHEMA_VERSION,
                db_path=signal_store_db,
                candidate_ids=candidate_ids,
                group_ids=[candidate_group_id],
                source_report_ids=list(package.selected_report_ids),
                evidence_ids=list(package.evidence_reference_ids),
                limit=max(1, len(candidate_ids)),
            ),
            ctx,
        )
        if len(current_candidate_data.groups) != 1:
            return "signal_manifest_current_group_missing"
        current_group = current_candidate_data.groups[0]
        current_candidate_ids = [
            candidate.candidate_id for candidate in current_candidate_data.candidates
        ]
        if (
            current_group.group_id != candidate_group_id
            or current_group.candidate_ids != candidate_ids
            or current_group.source_report_ids != list(package.selected_report_ids)
            or current_group.evidence_ids != list(package.evidence_reference_ids)
            or current_group.validation_status != "approved"
            or current_group.publication_status != "eligible"
            or set(current_candidate_ids) != set(candidate_ids)
            or len(current_candidate_ids) != len(candidate_ids)
            or any(
                candidate.validation_status != "approved"
                for candidate in current_candidate_data.candidates
            )
        ):
            return "signal_manifest_current_group_not_eligible"
        projected_data = analytics_store_service.read_cross_report_projected_data(
            CrossReportProjectedDataReadRequest(
                schema_version=CROSS_REPORT_ANALYSIS_SCHEMA_VERSION,
                db_path=app_settings.reports_db,
                source_report_ids=list(group.source_report_ids),
                evidence_ids=list(group.evidence_ids),
                content_classes=["claim", "finding", "quote", "metric"],
                minimum_projection_status="projected",
            ),
            ctx,
        )
        projection = build_signal_publish_projection(
            SignalPostGenerationRequest(
                schema_version=WORDPRESS_ENTITY_SCHEMA_VERSION,
                request_id=f"publication-preflight:{candidate_group_id}:{manifest_sha256}",
                topic=group.topic,
                max_source_reports=max(2, len(group.source_report_ids)),
                max_evidence_items=max(2, len(group.evidence_ids)),
                minimum_source_reports=2,
                minimum_evidence_items=2,
                target_route=package.target_route,
                candidate_group_id=group.group_id,
                candidate_manifest_sha256=manifest_sha256,
                extraction_request_id=group.extraction_request_id,
                candidate_ids=list(group.candidate_ids),
                source_report_ids=list(group.source_report_ids),
                evidence_ids=list(group.evidence_ids),
                topic_ids=list(group.topic_ids),
                source_category_ids={
                    report_id: list(category_ids)
                    for report_id, category_ids in group.source_category_ids.items()
                },
            ),
            projected_data,
            ctx,
            candidate_data=candidate_data,
        )
    except AppError as exc:
        if exc.retryable:
            raise
        return exc.code or "signal_manifest_validation_failed"

    if (
        projection.validation_status != "approved"
        or projection.candidate_group_id != candidate_group_id
        or projection.candidate_manifest_sha256 != manifest_sha256
        or projection.source_report_ids != list(package.selected_report_ids)
        or projection.evidence_ids != list(package.evidence_reference_ids)
    ):
        return "signal_manifest_projection_mismatch"
    return ""


def _briefing_source_replay_reason(
    package: CrossReportPublishPackage,
    app_settings: AppSettings,
    ctx: RunContext,
) -> str:
    """Revalidate Briefing source authority immediately before publication."""

    metadata = package.machine_metadata
    publishability = metadata.get("publishability")
    source_authority = (
        publishability.get("source_authority")
        if isinstance(publishability, dict)
        else None
    )
    selected_report_ids = list(package.selected_report_ids)
    if (
        not isinstance(source_authority, dict)
        or not selected_report_ids
        or set(source_authority) != set(selected_report_ids)
    ):
        return "cross_report_source_authority_snapshot_missing"
    package_sources = {
        str(source.get("report_id") or ""): source
        for source in package.source_metadata
        if isinstance(source, dict)
    }
    if set(package_sources) != set(selected_report_ids):
        return "cross_report_source_authority_snapshot_missing"
    try:
        current_data = analytics_store_service.read_cross_report_projected_data(
            CrossReportProjectedDataReadRequest(
                schema_version=CROSS_REPORT_ANALYSIS_SCHEMA_VERSION,
                db_path=app_settings.reports_db,
                source_report_ids=selected_report_ids,
                content_classes=["claim", "finding", "quote", "metric"],
                minimum_projection_status="projected",
            ),
            ctx,
        )
    except AppError as exc:
        if exc.retryable:
            raise
        return exc.code or "cross_report_source_replay_failed"
    current_sources = {
        source.report_id: source for source in current_data.source_candidates
    }
    if set(current_sources) != set(selected_report_ids):
        return "cross_report_source_projection_missing"
    for report_id in selected_report_ids:
        current = current_sources[report_id]
        expected = source_authority.get(report_id)
        packaged = package_sources.get(report_id)
        if not isinstance(expected, dict) or not isinstance(packaged, dict):
            return "cross_report_source_authority_snapshot_missing"
        if current.projection_status != "projected":
            return "cross_report_source_projection_not_ready"
        if current.source_validation_eligible is not True:
            return "cross_report_source_not_eligible"
        for field_name in (
            "authority_mode",
            "source_validation_eligible",
            "verified_source_identity",
            "verified_source_pdf_sha256",
            "verified_fact_digest",
            "content_hash",
        ):
            current_value = getattr(current, field_name)
            if expected.get(field_name, "") != packaged.get(
                field_name, ""
            ) or current_value != expected.get(field_name, ""):
                return "cross_report_source_authority_stale"
    return ""


def _automatic_publication_evidence(
    job: WorkflowJob,
    payload: PublicationReadinessPayload,
    readiness: PublicationReadinessRecord,
    app_settings: AppSettings,
    publish_settings: PublishSettings,
    ctx: RunContext,
) -> tuple[bool, str, str, str, str]:
    """Return a fail-closed decision from current immutable validation artifacts."""
    if readiness.readiness_status != "awaiting_review":
        return False, "readiness_not_awaiting_review", "", "", ""
    if readiness.required_asset_status != "ready":
        return False, "required_assets_not_ready", "", "", ""
    if readiness.entity_type != payload.entity_type:
        return False, "readiness_entity_type_mismatch", "", "", ""
    if readiness.package_reference != payload.entity_package_reference:
        return False, "readiness_package_reference_mismatch", "", "", ""
    if readiness.validation_reference != payload.validation_reference:
        return False, "readiness_validation_reference_mismatch", "", "", ""
    if readiness.lineage_reference != payload.lineage_reference:
        return False, "readiness_lineage_reference_mismatch", "", "", ""
    if payload.package_checksum != readiness.package_checksum:
        return False, "readiness_checksum_mismatch", "", "", ""
    if (
        payload.entity_type in {"briefing", "signal"}
        and "override_publishability" not in payload.attributes
    ):
        return False, "override_provenance_missing", "", "", ""
    if _publication_override_requested(payload):
        return False, "operator_override_path", "", "", ""

    if (
        str(getattr(publish_settings, "validation_policy", "")).strip().casefold()
        != "block"
    ):
        return False, "publish_validation_warning_policy", "", "", ""

    source_configuration_hash = ""
    source_policy_hash = ""
    try:
        if payload.entity_type == "report":
            from src.generators.publish_readiness_generator import (
                parse_publish_readiness_payload,
            )
            from src.orchestrators._publish_orchestrator.routing import (
                verify_report_publication_package,
            )

            report_package = verify_report_publication_package(
                html_path=payload.entity_package_reference,
                readiness_reference=payload.validation_reference,
                checksum=payload.package_checksum,
                expected_report_id=job.report_id,
                ctx=ctx,
            )
            html_bytes = (
                report_package.html_bytes
                if report_package.schema_version == "3.0"
                else read_bytes(
                    ReadBytesRequest(
                        schema_version="1.0", path=payload.entity_package_reference
                    ),
                    ctx,
                ).content
            )
            validation_bytes = (
                report_package.readiness_bytes
                if report_package.schema_version == "3.0"
                else read_bytes(
                    ReadBytesRequest(
                        schema_version="1.0", path=report_package.readiness_path
                    ),
                    ctx,
                ).content
            )
            raw_readiness = json.loads(validation_bytes.decode("utf-8"))
            report_readiness = parse_publish_readiness_payload(raw_readiness)
            if (
                report_readiness.status != "pass"
                or not report_readiness.rule_results
                or any(item.status != "pass" for item in report_readiness.rule_results)
            ):
                return False, "report_readiness_not_fully_passed", "", "", ""
            claim_rule = next(
                (
                    item
                    for item in report_readiness.rule_results
                    if item.rule_id == "publish_readiness.retained_claim_grounding"
                ),
                None,
            )
            claim_counts = {
                key: value.strip()
                for item in (claim_rule.detail.split(";") if claim_rule else [])
                if "=" in item
                for key, value in [item.strip().split("=", 1)]
            }
            if (
                claim_rule is None
                or claim_counts.get("unsupported_factual_count") != "0"
                or claim_counts.get("unresolved_factual_count") != "0"
            ):
                return False, "claim_grounding_not_proven_zero", "", "", ""
            ingest_settings = build_ingest_settings(
                IngestSettingsBuildRequest(
                    schema_version="1.0", app_settings=app_settings
                ),
                ctx,
            )
            verification = verify_publish_readiness(
                artifact=report_readiness,
                report_id=job.report_id or report_readiness.report_id,
                final_html=html_bytes.decode("utf-8"),
                configuration_hash=ctx.configuration_hash
                or admission_configuration_hash(ingest_settings),
                policy_hash=ctx.policy_hash or admission_policy_hash(ingest_settings),
                producer_revision=ctx.producer_commit_sha,
            )
            if verification.status != "pass":
                return False, "report_readiness_stale_or_invalid", "", "", ""
            source_configuration_hash = report_readiness.configuration_hash
            source_policy_hash = report_readiness.policy_hash
            return (
                True,
                "fully_ready_report",
                source_configuration_hash,
                source_policy_hash,
                hashlib.sha256(validation_bytes).hexdigest(),
            )

        package = _cross_report_package_from_artifact(
            payload.entity_package_reference, ctx
        )
        if (
            package.target_route != f"wordpress:ml_{payload.entity_type}"
            or package.artifact_sha256 != payload.package_checksum
            or _package_checksum(package) != payload.package_checksum
        ):
            return False, "cross_report_package_checksum_or_route_invalid", "", "", ""
        authorization_error = _cross_report_publish_authorization_error(package)
        if authorization_error is not None:
            return False, authorization_error.code, "", "", ""
        validation_response = read_bytes(
            ReadBytesRequest(schema_version="1.0", path=payload.validation_reference),
            ctx,
        )
        if payload.entity_type == "briefing":
            artifact = json.loads(validation_response.content.decode("utf-8"))
            raw_validation = (
                artifact.get("validation_result")
                if isinstance(artifact, dict)
                else None
            )
            if not isinstance(raw_validation, dict):
                return False, "briefing_validation_missing", "", "", ""
            validation = CrossReportValidationResult(**raw_validation)
            validate_cross_report_contract(validation)
            if (
                validation.status != "pass"
                or not validation.passed
                or validation.issues
                or validation.missing_evidence_ids
                or package.validation_sha256
                != _contract_payload_sha256(asdict(validation))
                or package.machine_metadata.get("validation_status") != "pass"
            ):
                return False, "briefing_validation_not_fully_passed", "", "", ""
            source_configuration_hash = str(artifact.get("config_fingerprint") or "")
            source_policy_hash = str(artifact.get("policy_hash") or "")
        elif payload.entity_type == "signal":
            source_package = _cross_report_package_from_artifact(
                payload.validation_reference, ctx
            )
            if bool(package.machine_metadata.get("override_publishability")) or bool(
                source_package.machine_metadata.get("override_publishability")
            ):
                return False, "operator_override_path", "", "", ""
            validation_status = str(
                source_package.machine_metadata.get("signal_validation_status") or ""
            )
            if (
                source_package.target_route != "wordpress:ml_signal"
                or source_package.artifact_sha256 != _package_checksum(source_package)
                or validation_status != "approved"
                or source_package.validation_sha256
                != _signal_validation_sha256(validation_status)
                or package.validation_sha256
                != _signal_validation_sha256(validation_status)
            ):
                return False, "signal_validation_not_approved", "", "", ""
            publishability = source_package.machine_metadata.get("publishability")
            public_entity_metadata = source_package.machine_metadata.get(
                "public_entity_metadata"
            )
            if not isinstance(publishability, dict) or not publishability.get(
                "publishable"
            ):
                return False, "signal_publication_not_authorized", "", "", ""
            if not isinstance(public_entity_metadata, dict) or (
                public_entity_metadata.get("publish_eligible") is not True
            ):
                return False, "signal_publication_metadata_not_authorized", "", "", ""
            manifest_reason = _signal_manifest_replay_reason(
                source_package, app_settings, ctx
            )
            if manifest_reason:
                return False, manifest_reason, "", "", ""
            for field_name in (
                "candidate_group_id",
                "candidate_manifest_sha256",
                "candidate_ids",
            ):
                if package.machine_metadata.get(
                    field_name
                ) != source_package.machine_metadata.get(field_name):
                    return False, "signal_package_manifest_mismatch", "", "", ""
            if (
                package.selected_report_ids != source_package.selected_report_ids
                or package.evidence_reference_ids
                != source_package.evidence_reference_ids
            ):
                return False, "signal_package_provenance_mismatch", "", "", ""
            source_configuration_hash = str(
                source_package.machine_metadata.get("configuration_hash") or ""
            )
            source_policy_hash = str(
                source_package.machine_metadata.get("policy_hash") or ""
            )
        else:
            return False, "unsupported_publication_entity", "", "", ""
        return (
            True,
            "fully_ready_cross_report_package",
            source_configuration_hash,
            source_policy_hash,
            hashlib.sha256(validation_response.content).hexdigest(),
        )
    except AppError as exc:
        if exc.retryable:
            raise
        return False, "retained_validation_invalid", "", "", ""
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        return False, "retained_validation_invalid", "", "", ""


def _automatic_publication_identity(
    policy: AutonomousPublicationPolicy,
    app: AppSettings,
    publish_settings: PublishSettings,
    control_settings: WorkflowControlSettings,
) -> tuple[str, str]:
    policy_hash = admission_configuration_hash(policy)
    config_hash = _contract_payload_sha256(
        {
            "app": admission_configuration_hash(app),
            "publish": admission_configuration_hash(publish_settings),
            "workflow_control": admission_configuration_hash(control_settings),
        }
    )
    return policy_hash, config_hash


def _publication_readiness_handler(
    job: WorkflowJob, payload: QueuePayload, ctx: RunContext
) -> WorkflowQueueHandlerResult:
    assert isinstance(payload, PublicationReadinessPayload)
    if (
        not payload.entity_type
        or not payload.entity_package_reference
        or not payload.package_checksum
        or not payload.validation_reference
        or not payload.lineage_reference
    ):
        raise AppError(
            code="workflow_queue_publication_readiness_incomplete",
            message="Publication readiness requires an immutable package, validation, and lineage",
            retryable=False,
        )
    required_assets = str(payload.required_asset_status or "optional").strip().lower()
    config_path = str(payload.attributes.get("config_path", ""))
    app = load_settings(ConfigLoadRequest(schema_version="1.0", path=config_path), ctx)
    if payload.entity_type == "report" and required_assets == "assets_blocked":
        from src.orchestrators._publish_orchestrator.routing import (
            verify_report_publication_asset_diagnostic,
        )

        verify_report_publication_asset_diagnostic(
            html_path=payload.entity_package_reference,
            diagnostic_reference=payload.validation_reference,
            checksum=payload.package_checksum,
            expected_report_id=job.report_id,
            ctx=ctx,
        )
    elif payload.entity_type == "report":
        from src.generators.publish_readiness_generator import (
            parse_publish_readiness_payload,
            verify_publish_readiness,
        )
        from src.orchestrators._publish_orchestrator.routing import (
            verify_report_publication_package,
        )
        from src.utils.verified_facts import verified_source_identity_matches_runtime

        package_stale = False
        try:
            package = verify_report_publication_package(
                html_path=payload.entity_package_reference,
                readiness_reference=payload.validation_reference,
                checksum=payload.package_checksum,
                expected_report_id=job.report_id,
                ctx=ctx,
            )
            readiness_bytes = (
                package.readiness_bytes
                if package.schema_version == "3.0"
                else read_bytes(
                    ReadBytesRequest(schema_version="1.0", path=package.readiness_path),
                    ctx,
                ).content
            )
            readiness_payload = json.loads(readiness_bytes.decode("utf-8"))
            report_readiness = parse_publish_readiness_payload(readiness_payload)
            html = (
                package.html_bytes
                if package.schema_version == "3.0"
                else read_bytes(
                    ReadBytesRequest(
                        schema_version="1.0", path=payload.entity_package_reference
                    ),
                    ctx,
                ).content
            ).decode("utf-8")
            ingest_settings = build_ingest_settings(
                IngestSettingsBuildRequest(schema_version="1.0", app_settings=app),
                ctx,
            )
            verification = verify_publish_readiness(
                artifact=report_readiness,
                report_id=job.report_id,
                final_html=html,
                configuration_hash=admission_configuration_hash(ingest_settings),
                policy_hash=admission_policy_hash(ingest_settings),
                producer_revision=ctx.producer_commit_sha,
            )
        except AppError as exc:
            if exc.code != "workflow_queue_report_publish_package_checksum_mismatch":
                raise
            package_stale = True
        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
        ) as exc:
            logger.info(
                log_event(
                    ctx,
                    role="orchestrator",
                    event="report_publication_readiness_rejected",
                    module=logger.name,
                    fields={
                        "reason": "unreadable_or_invalid",
                        "report_id": job.report_id,
                    },
                )
            )
            raise AppError(
                code="workflow_queue_report_publish_readiness_invalid",
                message="Report publication requires a readable immutable readiness decision",
                cause=exc,
                retryable=False,
            ) from exc
        source_id = str(job.source_identity_id or "").strip()
        retained_source_id = (
            report_readiness.provenance.get("build_source_id", "")
            if not package_stale
            else ""
        )
        source_matches = bool(source_id) and (
            source_id == retained_source_id
            or verified_source_identity_matches_runtime(source_id, retained_source_id)
        )
        if (
            package_stale
            or not job.report_id
            or verification.status != "pass"
            or not source_matches
            or not report_readiness.rule_results
            or any(item.status != "pass" for item in report_readiness.rule_results)
        ):
            logger.info(
                log_event(
                    ctx,
                    role="orchestrator",
                    event="report_publication_readiness_rejected",
                    module=logger.name,
                    fields={
                        "reason": "readiness_verification_failed",
                        "report_id": job.report_id,
                        "readiness_status": report_readiness.status
                        if not package_stale
                        else "stale",
                    },
                )
            )
            required_assets = "readiness_blocked"
        else:
            logger.info(
                log_event(
                    ctx,
                    role="orchestrator",
                    event="report_publication_readiness_accepted",
                    module=logger.name,
                    fields={
                        "report_id": job.report_id,
                        "readiness_status": report_readiness.status,
                    },
                )
            )
    if _boolean_attribute(payload, "claim_validation_required", False):
        response = read_bytes(
            ReadBytesRequest(schema_version="1.0", path=payload.validation_reference),
            ctx,
        )
        try:
            claim_validation = json.loads(response.content.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AppError(
                code="claim_validation_package_invalid",
                message="Publication readiness requires a readable claim-validation package",
                cause=exc,
                retryable=False,
            ) from exc
        if (
            not isinstance(claim_validation, dict)
            or claim_validation.get("readiness_status") != "awaiting_review"
            or int(claim_validation.get("unsupported_factual_count") or 0) > 0
            or int(claim_validation.get("unresolved_factual_count") or 0) > 0
        ):
            required_assets = "claim_validation_blocked"
    status = (
        "awaiting_review"
        if required_assets in {"ready", "optional"}
        else "not_publishable"
    )
    validation_ctx = _report_queue_validation_context(
        job=job,
        payload=payload,
        report_id=job.report_id,
        ctx=ctx,
    )
    if validation_ctx is not ctx:
        if not job.publisher_id or not job.source_identity_id:
            raise AppError(
                code="workflow_queue_validation_lineage_incomplete",
                message="Frozen validation publication readiness requires canonical report provenance",
                retryable=False,
                context={"job_id": job.job_id, "queue_name": job.queue_name},
            )
        settings = build_ingest_settings(
            IngestSettingsBuildRequest(schema_version="1.0", app_settings=app),
            validation_ctx,
        )
        validation_ctx = replace(
            validation_ctx,
            publisher_id=job.publisher_id,
            source_identity_id=job.source_identity_id,
            workflow="report_generation",
            stage="publication_preflight",
            configuration_hash=admission_configuration_hash(settings),
            policy_hash=admission_policy_hash(settings),
        )
    readiness_record = record_publication_readiness(
        app.state_db,
        package_checksum=payload.package_checksum,
        entity_type=payload.entity_type,
        package_reference=payload.entity_package_reference,
        validation_reference=payload.validation_reference,
        lineage_reference=payload.lineage_reference,
        required_asset_status=required_assets,
        readiness_status=status,
        reason="queue_readiness_deterministic_check",
        ctx=ctx,
    )
    if validation_ctx is not ctx:
        record_validation_manifest_stage(
            settings=settings,
            ctx=validation_ctx,
            stage="publication_preflight",
            source_identity_id=job.source_identity_id,
            input_artifact_ids=(
                payload.entity_package_reference,
                payload.validation_reference,
            ),
            output_artifact_ids=(readiness_record.package_checksum,),
            terminal_outcome=(
                "succeeded"
                if readiness_record.readiness_status == "awaiting_review"
                else "failed"
            ),
            failure_code=(
                ""
                if readiness_record.readiness_status == "awaiting_review"
                else "publication_readiness_not_publishable"
            ),
            retryable=False,
            repair_disposition="not_required",
            duplicate_disposition="none",
            idempotency_state="new",
            attempt_number=payload.validation_attempt_number,
            parent_attempt_number=payload.validation_parent_attempt_number,
            entity_terminal=False,
        )
    result_readiness_status = readiness_record.readiness_status
    control_settings = load_workflow_control_settings(
        ConfigLoadRequest(schema_version="1.0", path=config_path), ctx
    )
    auto_policy = control_settings.autonomous_publication_policy
    if auto_policy.enabled and readiness_record.readiness_status == "awaiting_review":
        publish_settings = load_publish_settings(
            ConfigLoadRequest(schema_version="1.0", path=config_path), ctx
        )
        (
            eligible,
            reason,
            source_configuration_hash,
            source_policy_hash,
            source_validation_hash,
        ) = _automatic_publication_evidence(
            job,
            payload,
            readiness_record,
            app,
            publish_settings,
            ctx,
        )
        policy_hash = ""
        configuration_hash = ""
        if eligible:
            policy_hash, configuration_hash = _automatic_publication_identity(
                auto_policy,
                app,
                publish_settings,
                control_settings,
            )
            target_site_value = payload.attributes.get("target_site", "default")
            target_site = (
                target_site_value.strip()
                if isinstance(target_site_value, str)
                else "default"
            ) or "default"
            publish_payload = WordPressPublishPayload(
                schema_version=payload.schema_version,
                input_reference=(
                    payload.input_reference or payload.entity_package_reference
                ),
                input_content_hash=payload.input_content_hash
                or payload.package_checksum,
                required_artifact_references=payload.required_artifact_references,
                processing_version=payload.processing_version,
                prompt_policy_version=payload.prompt_policy_version,
                validation_run_id=payload.validation_run_id,
                cohort_id=payload.cohort_id,
                validation_attempt_number=payload.validation_attempt_number,
                validation_parent_attempt_number=payload.validation_parent_attempt_number,
                attributes=dict(payload.attributes),
                entity_type=payload.entity_type,
                entity_package_reference=payload.entity_package_reference,
                package_checksum=payload.package_checksum,
                readiness_reference=payload.validation_reference,
                target_site=target_site,
            )
            root_workflow_id = job.root_workflow_id or (
                f"publication:{payload.package_checksum[:20]}"
            )
            publish_submission = WorkflowJobSubmission(
                schema_version="1.0",
                queue_name="wordpress_publish",
                job_type="wordpress_publish.v1",
                payload=publish_payload,
                idempotency_key=(
                    f"{target_site}:{payload.entity_type}:{payload.package_checksum}"
                ),
                deduplication_scope="wordpress-publish-package",
                root_workflow_id=root_workflow_id,
                parent_job_id=job.job_id,
                trigger_event_id=job.trigger_event_id or job.job_id,
                correlation_id=job.correlation_id or root_workflow_id,
                entity_type=payload.entity_type,
                entity_id=job.entity_id or payload.package_checksum,
                publisher_id=job.publisher_id,
                source_identity_id=job.source_identity_id,
                report_id=job.report_id,
                priority=job.priority,
                budget_profile=job.budget_profile or "publishing",
                execution_plan_hash=job.execution_plan_hash,
            )
            actor_id = f"{auto_policy.policy_id}:{policy_hash}:{configuration_hash}"
            note = (
                f"policy_sha256={policy_hash}; config_sha256={configuration_hash}; "
                f"source_config_sha256={source_configuration_hash}; "
                f"source_policy_sha256={source_policy_hash}; "
                f"source_validation_sha256={source_validation_hash}; "
                f"package_sha256={payload.package_checksum}"
            )
            approve_publication_package(
                app.state_db,
                package_checksum=payload.package_checksum,
                actor_id=actor_id,
                note=note,
                publish_submission=publish_submission,
                ctx=ctx,
            )
            result_readiness_status = "approved"
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="workflow_queue_publication_auto_approval_decision",
                module=logger.name,
                fields={
                    "decision": "approved" if eligible else "manual_review",
                    "reason": reason,
                    "policy_id": auto_policy.policy_id,
                    "policy_hash": policy_hash,
                    "configuration_hash": configuration_hash,
                    "package_checksum": payload.package_checksum,
                },
            )
        )
    return WorkflowQueueHandlerResult(
        result=WorkflowStageResult(
            output_reference=readiness_record.package_reference,
            output_content_hash=readiness_record.package_checksum,
            execution_plan_hash=job.execution_plan_hash,
            output_verified=result_readiness_status in {"awaiting_review", "approved"},
            summary={"readiness_status": result_readiness_status},
        )
    )


def _cross_report_package_from_artifact(
    package_reference: str, ctx: RunContext
) -> CrossReportPublishPackage:
    """Load a retained Briefing or Signal package without queueing its HTML."""

    response = read_bytes(
        ReadBytesRequest(schema_version="1.0", path=package_reference), ctx
    )
    try:
        artifact = json.loads(response.content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise AppError(
            code="workflow_queue_publish_package_invalid",
            message="Publication queue package is not valid JSON",
            cause=exc,
            retryable=False,
        ) from exc
    package = (
        artifact.get("publish_package", artifact)
        if isinstance(artifact, dict)
        else None
    )
    if not isinstance(package, dict):
        raise AppError(
            code="workflow_queue_publish_package_invalid",
            message="Publication queue package is not a valid retained entity artifact",
            retryable=False,
        )
    try:
        return CrossReportPublishPackage(**package)
    except TypeError as exc:
        raise AppError(
            code="workflow_queue_publish_package_invalid",
            message="Publication queue package is incompatible with the current contract",
            cause=exc,
            retryable=False,
        ) from exc


def _package_checksum(package: CrossReportPublishPackage) -> str:
    """Hash the complete approval package while avoiding a self-referential field."""

    return _digest(
        json.dumps(
            asdict(replace(package, artifact_sha256="")),
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
    )


def _with_package_checksum(
    package: CrossReportPublishPackage,
) -> CrossReportPublishPackage:
    return replace(package, artifact_sha256=_package_checksum(package))


def _persist_queue_publish_package(
    package: CrossReportPublishPackage,
    path: str,
    ctx: RunContext,
) -> CrossReportPublishPackage:
    """Persist and read back one deterministic publish package before handoff."""

    checked = _with_package_checksum(replace(package, canonical_artifact_path=path))
    content = (
        json.dumps(
            asdict(checked),
            ensure_ascii=True,
            sort_keys=True,
            indent=2,
            default=str,
        )
        + "\n"
    ).encode("utf-8")
    write_bytes(
        WriteBytesRequest(
            schema_version="1.0", path=path, content=content, make_parents=True
        ),
        ctx,
    )
    readback = read_bytes(ReadBytesRequest(schema_version="1.0", path=path), ctx)
    if readback.content != content:
        raise AppError(
            code="workflow_queue_publish_package_readback_failed",
            message="Retained publish package did not match its verified write",
            retryable=True,
            context={"path": path},
        )
    return checked


def _wordpress_publish_handler(
    job: WorkflowJob, payload: QueuePayload, ctx: RunContext
) -> WorkflowQueueHandlerResult:
    """Perform an approval-gated, idempotent WordPress entity publication."""

    assert isinstance(payload, WordPressPublishPayload)
    if payload.entity_type not in {"briefing", "signal", "report"}:
        raise AppError(
            code="workflow_queue_publish_entity_unsupported",
            message="WordPress queue supports retained Report, Briefing, and Signal packages only",
            retryable=False,
            context={"entity_type": payload.entity_type},
        )
    try:
        uuid.UUID(payload.approval_id)
    except (AttributeError, TypeError, ValueError) as exc:
        raise AppError(
            code="stale_approval",
            message="WordPress publication requires a current approval for this package",
            cause=exc,
            retryable=False,
        ) from exc
    config_path = str(payload.attributes.get("config_path", ""))
    app = load_settings(ConfigLoadRequest(schema_version="1.0", path=config_path), ctx)
    if not payload.approval_id or not publication_approval_is_valid(
        app.state_db,
        package_checksum=payload.package_checksum,
        approval_id=payload.approval_id,
        ctx=ctx,
    ):
        raise AppError(
            code="stale_approval",
            message="WordPress publication requires a current approval for this package",
            retryable=False,
        )
    logger.info(
        log_event(
            ctx,
            role="orchestrator",
            event="workflow_queue_publication_approval_validated",
            module=logger.name,
            fields={
                "entity_type": payload.entity_type,
                "package_checksum": payload.package_checksum,
            },
        )
    )
    if payload.entity_type == "report":
        from src.orchestrators._publish_orchestrator.routing import (
            resolve_report_publication_package,
        )

        readiness_reference = str(payload.readiness_reference or "").strip()
        if not readiness_reference:
            raise AppError(
                code="workflow_queue_report_publish_readiness_missing",
                message="Approved Report publication requires its immutable readiness reference",
                retryable=False,
            )
        resolved_readiness = resolve_report_publication_package(
            html_path=payload.entity_package_reference,
            readiness_reference=readiness_reference,
            checksum=payload.package_checksum,
            expected_report_id=job.report_id,
            ctx=ctx,
        )
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="report_publication_package_resolved",
                module=logger.name,
                fields={"report_id": job.report_id, "candidate_count": 1},
            )
        )
        if payload.dry_run:
            return WorkflowQueueHandlerResult(
                result=WorkflowStageResult(
                    output_reference=payload.entity_package_reference,
                    output_content_hash=payload.package_checksum,
                    execution_plan_hash=job.execution_plan_hash,
                    output_verified=True,
                    summary={
                        "publication_status": "dry_run",
                        "wordpress_id": 0,
                        "requested_writes": 0,
                        "actual_writes": 0,
                    },
                )
            )
        outcomes = run_publish(
            load_publish_settings(
                ConfigLoadRequest(schema_version="1.0", path=config_path), ctx
            ),
            html_paths=[payload.entity_package_reference],
            ctx=ctx,
            report_readiness_references={
                payload.entity_package_reference: resolved_readiness
            },
            report_generation_packages=(
                {
                    payload.entity_package_reference: (
                        job.report_id,
                        readiness_reference,
                        payload.package_checksum,
                    )
                }
                if resolved_readiness != readiness_reference
                else None
            ),
        )
        if len(outcomes) != 1 or outcomes[0].status == "error":
            outcome = outcomes[0] if outcomes else None
            raise AppError(
                code=(
                    outcome.error
                    if outcome and outcome.error
                    else "workflow_queue_wordpress_publish_failed"
                ),
                message="Canonical Report publication did not complete",
                retryable=False,
            )
        outcome = outcomes[0]
        logger.info(
            log_event(
                ctx,
                role="orchestrator",
                event="report_publication_wordpress_observed",
                module=logger.name,
                fields={
                    "requested_writes": outcome.requested_write_count,
                    "actual_writes": outcome.actual_write_count,
                    "idempotent": outcome.actual_write_count == 0,
                    "authenticated_readback_verified": outcome.authenticated_readback_verified,
                },
            )
        )
        return WorkflowQueueHandlerResult(
            result=WorkflowStageResult(
                output_reference=outcome.post_url or payload.entity_package_reference,
                output_content_hash=payload.package_checksum,
                execution_plan_hash=job.execution_plan_hash,
                output_verified=payload.dry_run
                or outcome.authenticated_readback_verified,
                summary={
                    "publication_status": outcome.status,
                    "wordpress_id": outcome.post_id or 0,
                    "requested_writes": outcome.requested_write_count,
                    "actual_writes": outcome.actual_write_count,
                },
            ),
            external_effects=[] if payload.dry_run else ["wordpress"],
        )
    package = _cross_report_package_from_artifact(payload.entity_package_reference, ctx)
    expected_route = f"wordpress:ml_{payload.entity_type}"
    if package.target_route != expected_route:
        raise AppError(
            code="workflow_queue_publish_entity_mismatch",
            message="Approved queue entity type does not match its retained package route",
            retryable=False,
            context={
                "entity_type": payload.entity_type,
                "target_route": package.target_route,
            },
        )
    if (
        package.artifact_sha256 != payload.package_checksum
        or _package_checksum(package) != payload.package_checksum
    ):
        raise AppError(
            code="workflow_queue_publish_package_checksum_mismatch",
            message="Approved package checksum does not match the retained entity package",
            retryable=False,
        )
    authorization_error = _cross_report_publish_authorization_error(package)
    if authorization_error is not None:
        raise authorization_error
    if payload.entity_type == "signal":
        manifest_reason = _signal_manifest_replay_reason(package, app, ctx)
        if manifest_reason:
            raise AppError(
                code=manifest_reason,
                message="Approved Signal package no longer matches its current candidate authority",
                retryable=False,
                severity="error",
            )
    else:
        source_reason = _briefing_source_replay_reason(package, app, ctx)
        if source_reason:
            raise AppError(
                code=source_reason,
                message="Approved Briefing package no longer matches current projected source authority",
                retryable=False,
                severity="error",
            )
    if not payload.dry_run and not bool(
        getattr(app, "cross_report_analysis_publish_enabled", False)
    ):
        raise AppError(
            code="cross_report_publish_live_disabled",
            message="Live Briefing publication remains disabled by configuration",
            retryable=False,
        )
    result = publish_cross_report_package(
        package,
        load_publish_settings(
            ConfigLoadRequest(schema_version="1.0", path=config_path), ctx
        ),
        ctx,
        dry_run=payload.dry_run,
    )
    if result.status == "error":
        raise AppError(
            code=result.error_code or "workflow_queue_wordpress_publish_failed",
            message=result.error_message or "WordPress publish returned an error",
            retryable=False,
        )
    downstream: list[WorkflowJobSubmission] = []
    if result.post_id is not None:
        downstream.append(
            WorkflowJobSubmission(
                schema_version="1.0",
                queue_name="wordpress_projection",
                job_type="wordpress_projection.v1",
                payload=WordPressProjectionPayload(
                    published_entity_reference=payload.entity_package_reference,
                    wordpress_id=str(result.post_id),
                    entity_type=payload.entity_type,
                    input_reference=payload.entity_package_reference,
                    input_content_hash=payload.package_checksum,
                    processing_version=payload.processing_version,
                ),
                idempotency_key=_digest(
                    "wordpress-projection",
                    payload.package_checksum,
                    str(result.post_id),
                ),
                deduplication_scope="wordpress-published-package",
                root_workflow_id=job.root_workflow_id or job.job_id,
                parent_job_id=job.job_id,
                trigger_event_id=job.trigger_event_id or job.job_id,
                correlation_id=job.correlation_id or job.root_workflow_id or job.job_id,
                entity_type=payload.entity_type,
                entity_id=str(result.post_id),
                budget_profile="wordpress_projection",
            )
        )
    return WorkflowQueueHandlerResult(
        result=WorkflowStageResult(
            output_reference=result.post_url or payload.entity_package_reference,
            output_content_hash=payload.package_checksum,
            execution_plan_hash=job.execution_plan_hash,
            output_verified=payload.dry_run or result.post_id is not None,
            summary={
                "publication_status": result.status,
                "wordpress_id": result.post_id or 0,
            },
        ),
        downstream=downstream,
        external_effects=[] if payload.dry_run else ["wordpress"],
    )


def _wordpress_projection_handler(
    job: WorkflowJob, payload: QueuePayload, ctx: RunContext
) -> WorkflowQueueHandlerResult:
    """Refresh retained WordPress intelligence after a verified publication.

    The projection service remains the sole WordPress read/write boundary.  This
    adapter only performs durable queue validation and constructs its typed
    request after live-publication policy has allowed the operation.
    """

    assert isinstance(payload, WordPressProjectionPayload)
    if (
        not payload.wordpress_id.strip()
        or not payload.published_entity_reference.strip()
        or not payload.input_content_hash.strip()
    ):
        raise AppError(
            code="workflow_queue_wordpress_projection_input_incomplete",
            message="WordPress projection requires a verified published entity and package checksum",
            retryable=False,
        )
    config_path = str(payload.attributes.get("config_path", ""))
    app = load_settings(ConfigLoadRequest(schema_version="1.0", path=config_path), ctx)
    if not bool(getattr(app, "cross_report_analysis_publish_enabled", False)):
        raise AppError(
            code="cross_report_publish_live_disabled",
            message="WordPress projection remains disabled while live publication is disabled",
            retryable=False,
        )
    settings = load_publish_settings(
        ConfigLoadRequest(schema_version="1.0", path=""), ctx
    )
    response = sync_wordpress_intelligence_projection(
        WordPressIntelligenceSyncRequest(
            schema_version=WORDPRESS_INTELLIGENCE_SCHEMA_VERSION,
            source_request=WordPressIntelligenceSourceReadRequest(
                schema_version=WORDPRESS_INTELLIGENCE_SCHEMA_VERSION,
                base_url=settings.wp.site_url,
                auth_header=build_auth_header(
                    username=settings.wp.username,
                    app_password=settings.wp.app_password,
                    bearer_token=settings.wp.bearer_token,
                ),
                ssl_verify=settings.wp.ssl_verify,
                ca_bundle_path=settings.wp.ca_bundle_path,
            ),
            generated_at_utc=utc_now_iso(),
            state_db=app.state_db,
        ),
        ctx,
    )
    return WorkflowQueueHandlerResult(
        result=WorkflowStageResult(
            output_reference=(
                f"wordpress-intelligence:{response.write_response.projection_version}:"
                f"{response.write_response.generated_at_utc}"
            ),
            output_content_hash=_digest(
                response.write_response.projection_version,
                response.write_response.generated_at_utc,
                payload.input_content_hash,
            ),
            execution_plan_hash=job.execution_plan_hash,
            output_verified=response.write_response.status == "stored",
            summary={
                "entity_count": response.entity_count,
                "projection_version": response.write_response.projection_version,
                "wordpress_id": payload.wordpress_id,
            },
        ),
        external_effects=["wordpress"],
    )


def _cover_generation_handler(
    job: WorkflowJob, payload: QueuePayload, ctx: RunContext
) -> WorkflowQueueHandlerResult:
    """Render one entity's card assets and freeze the approved publish package."""

    assert isinstance(payload, CoverGenerationPayload)
    if (
        payload.entity_type not in {"briefing", "signal"}
        or not payload.entity_package_reference
    ):
        raise AppError(
            code="workflow_queue_cover_generation_input_incomplete",
            message="Cover generation requires a retained Briefing or Signal package",
            retryable=False,
        )
    package = _cross_report_package_from_artifact(payload.entity_package_reference, ctx)
    expected_route = f"wordpress:ml_{payload.entity_type}"
    if package.target_route != expected_route:
        raise AppError(
            code="workflow_queue_cover_entity_mismatch",
            message="Cover queue entity type does not match the retained package route",
            retryable=False,
        )
    if (
        payload.input_content_hash
        and package.artifact_sha256 != payload.input_content_hash
    ):
        raise AppError(
            code="workflow_queue_cover_package_checksum_mismatch",
            message="Cover generation package no longer matches its queued checksum",
            retryable=False,
        )
    config_path = str(payload.attributes.get("config_path", ""))
    app = load_settings(ConfigLoadRequest(schema_version="1.0", path=config_path), ctx)
    if payload.entity_type == "signal":
        fingerprint_payload = package.machine_metadata.get("signal_cover_fingerprint")
        if not isinstance(fingerprint_payload, dict):
            raise AppError(
                code="workflow_queue_signal_cover_fingerprint_missing",
                message="Signal package does not retain its grounded cover fingerprint",
                retryable=False,
            )
        fingerprint = CoverFingerprint.from_dict(fingerprint_payload)
        card = dict(package.signal_card)
        publisher = "Market Lens Signal"
    else:
        fingerprint = CoverFingerprint(
            schema_version="1.0",
            geometry_family="system_matrix",
            evidence_shape="system",
            direction="neutral",
            geography_scope="unknown",
            evidence_density="balanced",
            domain_layer="forecast",
            seed=int(
                hashlib.sha256(package.package_id.encode("utf-8")).hexdigest()[:8], 16
            ),
            selection_reason="Cross-report briefing synthesizes multiple linked report systems.",
        )
        card = dict(package.briefing_card)
        card.setdefault("schema_version", "1.0")
        card.setdefault("summary_compact", package.excerpt)
        card.setdefault("summary_standard", package.excerpt)
        card.setdefault("decision_focus", package.title)
        card.setdefault("takeaways", [])
        card.setdefault("source_count", len(package.selected_report_ids))
        card.setdefault("evidence_count", len(package.evidence_reference_ids))
        publisher = "Market Lens Briefing"
    outcomes = generate_cover_images(
        CoverImageGenerationRequest(
            schema_version="2.0",
            output_dir=app.output_dir,
            style_config_path=app.cover_style_path,
            reports=[
                CoverImageReport(
                    schema_version="2.0",
                    file_id=package.file_id,
                    title=package.title,
                    publisher=publisher,
                    report_slug=package.slug,
                    categories=list(package.category_labels),
                    time_period=None,
                    region=None,
                    fingerprint=fingerprint,
                    cover_profile=payload.entity_type,
                )
            ],
        ),
        ctx,
    )
    outcome = outcomes[0] if outcomes else None
    if outcome is None or outcome.status != "generated" or outcome.assets is None:
        raise AppError(
            code="cover_asset_set_incomplete",
            message="Cover generation did not produce a complete card asset set",
            retryable=False,
        )
    card["covers"] = {
        size: getattr(outcome.assets, size).output_path
        for size in ("small", "medium", "large")
    }
    final_package = (
        replace(package, signal_card=card)
        if payload.entity_type == "signal"
        else replace(package, briefing_card=card)
    )
    final_path = str(
        Path(payload.entity_package_reference).with_name(
            "approved_publish_package.json"
        )
    )
    final_package = _persist_queue_publish_package(final_package, final_path, ctx)
    readiness_attributes: dict[str, str | int | bool | list[str]] = {
        "config_path": config_path
    }
    if "override_publishability" in payload.attributes:
        readiness_attributes["override_publishability"] = _boolean_attribute(
            payload, "override_publishability", False
        )
    readiness_submission = WorkflowJobSubmission(
        schema_version="1.0",
        queue_name="publication_readiness",
        job_type="publication_readiness.v1",
        payload=PublicationReadinessPayload(
            entity_type=payload.entity_type,
            entity_package_reference=final_path,
            package_checksum=final_package.artifact_sha256,
            validation_reference=package.canonical_artifact_path,
            lineage_reference=payload.entity_package_reference,
            required_asset_status="ready",
            input_reference=final_path,
            input_content_hash=final_package.artifact_sha256,
            processing_version=payload.processing_version,
            attributes=readiness_attributes,
        ),
        idempotency_key=_digest(
            "publication-readiness", payload.entity_type, final_package.artifact_sha256
        ),
        deduplication_scope="validated-publication-package",
        root_workflow_id=job.root_workflow_id or job.job_id,
        parent_job_id=job.job_id,
        trigger_event_id=job.trigger_event_id or job.job_id,
        correlation_id=job.correlation_id or job.root_workflow_id or job.job_id,
        entity_type=payload.entity_type,
        entity_id=package.package_id,
        budget_profile="publishing",
    )
    return WorkflowQueueHandlerResult(
        result=WorkflowStageResult(
            output_reference=final_path,
            output_content_hash=final_package.artifact_sha256,
            execution_plan_hash=job.execution_plan_hash,
            output_verified=True,
            summary={"entity_type": payload.entity_type, "asset_count": 3},
        ),
        downstream=[readiness_submission],
    )
