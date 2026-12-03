import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.contracts.drive import DriveFile
from src.contracts.run_context import RunContext
from src.orchestrators._report_generation_orchestrator.workflow import (
    _admission_context_identity,
    _manifest_source_identity_id,
    _resolve_runtime_source_identity,
    run_report_generation,
)
from src.orchestrators.report_analysis_orchestrator import _analysis_source_identity_id
from src.utils.errors import AppError
from src.utils.report_identity import require_admitted_report_identity


def test_render_manifest_identity_preserves_admitted_identity_over_pdf_checksum() -> (
    None
):
    """A frozen cohort must not create a second MD5-keyed manifest entity."""
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:admitted-report",
        publisher_id="Verified Publisher",
        admission_decision_hash="admission-hash",
        validation_run_id="validation:run",
        cohort_id="cohort",
    )

    assert _manifest_source_identity_id(ctx) == "source:admitted-report"


def test_analysis_context_identity_preserves_admitted_identity_over_pdf_checksum() -> (
    None
):
    """Analysis must not discard the immutable identity inherited from ingest."""
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:admitted-report",
    )

    assert _analysis_source_identity_id(ctx) == "source:admitted-report"


def test_canonical_identity_helpers_never_promote_checksum_file_or_display_values() -> (
    None
):
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:canonical",
        publisher_id="publisher:canonical",
    )

    assert _analysis_source_identity_id(ctx) == "source:canonical"
    assert _manifest_source_identity_id(ctx) == "source:canonical"
    assert require_admitted_report_identity(ctx) == (
        "source:canonical",
        "publisher:canonical",
    )


def test_admitted_identity_accepts_a_publisher_id_matching_display_metadata() -> None:
    """A source-backed canonical ID may itself be human-readable."""
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:canonical",
        publisher_id="Mintel",
        admission_decision_hash="admission-hash",
    )

    assert require_admitted_report_identity(
        ctx,
        legacy_publisher_values=("Mintel",),
    ) == ("source:canonical", "Mintel")


def test_admitted_identity_rejects_missing_values_instead_of_legacy_aliases() -> None:
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        admission_decision_hash="admission-hash",
    )

    with pytest.raises(AppError) as exc_info:
        require_admitted_report_identity(ctx)

    assert exc_info.value.code == "report_canonical_identity_missing"
    assert exc_info.value.retryable is False
    assert exc_info.value.context["missing_fields"] == [
        "source_identity_id",
        "publisher_id",
    ]


@pytest.mark.parametrize(
    ("source_identity_id", "publisher_id", "missing_field"),
    [
        ("", "publisher:canonical", "source_identity_id"),
        ("source:canonical", "", "publisher_id"),
    ],
)
def test_admitted_generation_fails_before_dependency_or_provider_work(
    source_identity_id: str, publisher_id: str, missing_field: str
) -> None:
    file = DriveFile(
        schema_version="1.0",
        file_id="file-identity",
        name="report.pdf",
        modified_time=None,
        md5_checksum="content-md5",
    )
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id=source_identity_id,
        publisher_id=publisher_id,
        admission_decision_hash="admission-hash",
    )

    with pytest.raises(AppError) as exc_info:
        run_report_generation(
            file,
            "unused.pdf",
            SimpleNamespace(),
            "content-md5",
            ctx,
        )

    assert exc_info.value.code == "report_canonical_identity_missing"
    assert exc_info.value.context["missing_fields"] == [missing_field]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows path budget")
def test_fresh_generation_rejects_unsafe_generation_path_before_source_work(
    tmp_path, ingest_settings
):
    output = tmp_path / ("x" * max(1, 150 - len(str(tmp_path.resolve())) - 1))
    file = DriveFile(
        schema_version="1.0",
        file_id="report",
        name="report.pdf",
        modified_time=None,
        md5_checksum="content-md5",
    )
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    with pytest.raises(AppError) as exc:
        run_report_generation(
            file,
            "missing-source.pdf",
            replace(ingest_settings, output_dir=str(output)),
            "content-md5",
            ctx,
        )
    assert exc.value.code == "analysis_generation_path_too_long"
    assert not output.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows path budget")
@pytest.mark.parametrize("resume_stage", ["source_prepared", "selection_complete"])
def test_resumed_analysis_rejects_unsafe_generation_path_before_checkpoint_work(
    tmp_path, ingest_settings, resume_stage
):
    output = tmp_path / ("x" * max(1, 150 - len(str(tmp_path.resolve())) - 1))
    file = DriveFile(
        schema_version="1.0",
        file_id="report",
        name="report.pdf",
        modified_time=None,
        md5_checksum="content-md5",
    )
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    with pytest.raises(AppError) as exc:
        run_report_generation(
            file,
            "missing-source.pdf",
            replace(ingest_settings, output_dir=str(output)),
            "content-md5",
            ctx,
            resume_from_stage=resume_stage,
        )
    assert exc.value.code == "analysis_generation_path_too_long"
    assert not output.exists()


def test_runtime_source_identity_uses_verified_admission_context_when_store_is_empty(
    ingest_settings,
) -> None:
    file = DriveFile(
        schema_version="1.0",
        file_id="drive-file",
        name="market-report.pdf",
        mime_type="application/pdf",
        md5_checksum="a" * 32,
        modified_time="2026-08-31T00:00:00Z",
    )
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:admitted-report",
        publisher_id="Verified Publisher",
        admission_decision_hash="admission-hash",
    )
    unresolved = SimpleNamespace(
        publisher_name="",
        report_name="",
        source_url="",
    )
    dependencies = SimpleNamespace(
        render=SimpleNamespace(
            resolve_report_source_identity=lambda request, context: unresolved,
            get_report_source_identity=lambda request, context: SimpleNamespace(
                resolution=SimpleNamespace(
                    publisher_name="",
                    canonical_title="",
                    canonical_landing_page_url="",
                    identity_status="unknown",
                    source_metadata_hash="",
                )
            ),
            get_report_publication_metadata=lambda request, context: SimpleNamespace(
                metadata=SimpleNamespace(evidence_status="unknown"),
                resolution_source="unresolved",
            ),
        )
    )

    publisher, source_report_name, source_url, _, identity = (
        _resolve_runtime_source_identity(
            file=file,
            settings=ingest_settings,
            md5=file.md5_checksum,
            ctx=ctx,
            deps=dependencies,
        )
    )

    assert publisher == "Verified Publisher"
    assert source_report_name == "market-report.pdf"
    assert source_url == ""
    assert identity.source_identity_id == "source:admitted-report"
    assert identity.publisher_name == "Verified Publisher"
    assert identity.identity_status == "resolved"


def test_admission_context_identity_does_not_accept_unattributed_publishers() -> None:
    identity = _admission_context_identity(
        RunContext(
            schema_version="1.0",
            run_id="run",
            task_id="task",
            span_id="span",
            source_identity_id="source:md5-only",
            publisher_id="drive_unattributed",
            admission_decision_hash="admission-hash",
        ),
        fallback_report_name="market-report.pdf",
    )

    assert identity is None


def test_runtime_source_identity_uses_admission_context_when_store_lookup_errors(
    ingest_settings,
) -> None:
    file = DriveFile(
        schema_version="1.0",
        file_id="drive-file",
        name="market-report.pdf",
        mime_type="application/pdf",
        md5_checksum="a" * 32,
        modified_time="2026-08-31T00:00:00Z",
    )
    ctx = RunContext(
        schema_version="1.0",
        run_id="run",
        task_id="task",
        span_id="span",
        source_identity_id="source:admitted-report",
        publisher_id="Verified Publisher",
        admission_decision_hash="admission-hash",
    )

    def _store_unavailable(request, context):
        del request, context
        raise AppError(
            code="report_store_unavailable",
            message="temporary store failure",
            retryable=True,
        )

    dependencies = SimpleNamespace(
        render=SimpleNamespace(
            resolve_report_source_identity=_store_unavailable,
            get_report_source_identity=_store_unavailable,
            get_report_publication_metadata=_store_unavailable,
        )
    )

    publisher, _, _, publication_metadata, identity = _resolve_runtime_source_identity(
        file=file,
        settings=ingest_settings,
        md5=file.md5_checksum,
        ctx=ctx,
        deps=dependencies,
    )

    assert publisher == "Verified Publisher"
    assert publication_metadata.evidence_status == "unknown"
    assert identity.source_identity_id == "source:admitted-report"
