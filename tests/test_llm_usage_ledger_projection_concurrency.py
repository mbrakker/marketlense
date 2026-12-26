from __future__ import annotations

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from threading import Event

import pytest

from src.contracts.llm_usage import (
    LLMUsageExportRebuildRequest,
    LLMUsageLedgerAppendRequest,
    LLMUsageLedgerOutcomeUpdateRequest,
    LLMUsageLedgerReconciliationRequest,
    LLMUsageProjectionStatusRequest,
    LLMUsageSpendGuardrailRequest,
)
from src.contracts.openai import OpenAIUsageOutcomeUpdateRequest
from src.services import llm_usage_ledger_service as svc
from src.services import openai_accounting_service
from src.utils.errors import AppError
from tests.test_llm_usage_ledger_service import _ctx, _entry


def test_concurrent_projection_generations_preserve_one_consistent_checkpoint(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "usage.sqlite"
    ledger_path = tmp_path / "cost-ledger.jsonl"
    daily_path = tmp_path / "cost-daily.json"
    for ordinal in (0, 1):
        svc.append_usage(
            LLMUsageLedgerAppendRequest(
                schema_version="1.0",
                db_path=str(db_path),
                entry=replace(_entry(), call_ordinal=ordinal),
            ),
            _ctx(),
        )

    request = LLMUsageExportRebuildRequest(
        schema_version="1.0",
        db_path=str(db_path),
        ledger_path=str(ledger_path),
        daily_path=str(daily_path),
    )

    def rebuild_one() -> tuple[str, int]:
        try:
            response = svc.rebuild_usage_exports(request, _ctx())
            return ("ok", response.generation_id)
        except AppError as exc:
            return (exc.code, 0)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: rebuild_one(), range(2)))

    assert any(result[0] == "ok" for result in results)
    assert all(result[0] in {"ok", "llm_usage_projection_busy"} for result in results)
    reconciled = svc.reconcile_usage_export(
        LLMUsageLedgerReconciliationRequest(
            schema_version="1.0",
            db_path=str(db_path),
            ledger_path=str(ledger_path),
            daily_path=str(daily_path),
        ),
        _ctx(),
    )
    assert reconciled.matches is True


def test_daily_spend_guardrail_initializes_a_missing_database_parent(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "new" / "ledger" / "usage.sqlite"

    response = svc.evaluate_daily_spend_guardrail(
        LLMUsageSpendGuardrailRequest(
            schema_version="1.0", db_path=str(db_path), warn_usd=1.0
        ),
        _ctx(),
    )

    assert db_path.is_file()
    assert response.canonical_spend_usd == 0.0
    assert response.decision == "allow"


@pytest.mark.parametrize("existing_checkpoint", [False, True])
@pytest.mark.parametrize("via_accounting", [False, True])
def test_outcome_update_fences_inflight_projection_and_defers_rebuild(
    tmp_path: Path,
    external_boundary_mocks_only,
    existing_checkpoint: bool,
    via_accounting: bool,
) -> None:
    db_path = tmp_path / "usage.sqlite"
    ledger_path = tmp_path / "ledger.jsonl"
    daily_path = tmp_path / "daily.json"
    appended = svc.append_usage(
        LLMUsageLedgerAppendRequest(
            schema_version="1.0", db_path=str(db_path), entry=_entry()
        ),
        _ctx(),
    )
    rebuild = LLMUsageExportRebuildRequest(
        schema_version="1.0",
        db_path=str(db_path),
        ledger_path=str(ledger_path),
        daily_path=str(daily_path),
    )
    if existing_checkpoint:
        svc.rebuild_usage_exports(rebuild, _ctx())
        svc.append_usage(
            LLMUsageLedgerAppendRequest(
                schema_version="1.0",
                db_path=str(db_path),
                entry=replace(_entry(), call_ordinal=1),
            ),
            _ctx(),
        )

    started, release = Event(), Event()
    original_write = svc.file_service.write_bytes

    def blocked_write(request, ctx):
        if not started.is_set():
            started.set()
            assert release.wait(15)
        return original_write(request, ctx)

    external_boundary_mocks_only.setattr(svc.file_service, "write_bytes", blocked_write)
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(svc.rebuild_usage_exports, rebuild, _ctx())
        assert started.wait(15)
        try:
            fields = {
                "schema_version": "1.0",
                "event_key": appended.event_key,
                "parse_status": "invalid",
                "schema_validation_status": "not_validated",
                "error_stage": "output_validation",
                "error_code": "openai_response_invalid_json",
            }
            if via_accounting:
                assert openai_accounting_service.update_usage_outcome(
                    OpenAIUsageOutcomeUpdateRequest(
                        usage_db_path=str(db_path),
                        cost_ledger_path=str(ledger_path),
                        cost_daily_path=str(daily_path),
                        **fields,
                    ),
                    _ctx(),
                )
            else:
                result = svc.update_usage_outcome(
                    LLMUsageLedgerOutcomeUpdateRequest(db_path=str(db_path), **fields),
                    _ctx(),
                )
                assert result.updated is True
                assert result.export_refreshed is False
        finally:
            release.set()
        with pytest.raises(AppError) as error:
            future.result(timeout=15)
        assert error.value.code == "llm_usage_projection_lease_lost"

    status_request = LLMUsageProjectionStatusRequest(
        schema_version="1.0",
        db_path=str(db_path),
        ledger_path=str(ledger_path),
        daily_path=str(daily_path),
    )
    assert not svc.get_projection_status(status_request, _ctx()).files_valid
    assert svc.finalize_usage_projection(status_request, _ctx()).files_valid
    rows = [
        json.loads(line)
        for line in ledger_path.read_text(encoding="utf-8").splitlines()
    ]
    assert rows[0]["extra"]["event_outcome"]["parse_status"] == "invalid"
    assert svc.reconcile_usage_export(
        LLMUsageLedgerReconciliationRequest(
            schema_version="1.0",
            db_path=str(db_path),
            ledger_path=str(ledger_path),
            daily_path=str(daily_path),
        ),
        _ctx(),
    ).matches


def test_llm_usage_exports_rebuild_stably_and_reconciliation_repairs_tampering(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "usage.sqlite"
    ledger_path = tmp_path / "cost-ledger.jsonl"
    daily_path = tmp_path / "cost-daily.json"
    for ordinal in (0, 1):
        svc.append_usage(
            LLMUsageLedgerAppendRequest(
                schema_version="1.0",
                db_path=str(db_path),
                entry=replace(_entry(), call_ordinal=ordinal),
            ),
            _ctx(),
        )

    request = LLMUsageExportRebuildRequest(
        schema_version="1.0",
        db_path=str(db_path),
        ledger_path=str(ledger_path),
        daily_path=str(daily_path),
    )
    first = svc.rebuild_usage_exports(request, _ctx())
    first_bytes = (ledger_path.read_bytes(), daily_path.read_bytes())
    second = svc.rebuild_usage_exports(request, _ctx())

    assert first.source_sha256 == second.source_sha256
    assert second.projected_event_count == 0
    assert first_bytes == (ledger_path.read_bytes(), daily_path.read_bytes())
    svc.append_usage(
        LLMUsageLedgerAppendRequest(
            schema_version="1.0",
            db_path=str(db_path),
            entry=replace(_entry(), call_ordinal=2),
        ),
        _ctx(),
    )
    incremental = svc.rebuild_usage_exports(request, _ctx())
    assert incremental.projected_event_count == 1
    assert incremental.event_count == 3
    assert len(ledger_path.read_text(encoding="utf-8").splitlines()) == 3
    daily = json.loads(daily_path.read_text(encoding="utf-8"))
    assert daily["totals_by_stage"]["unknown"]["total_input_tokens"] == 30
    assert (
        daily["totals_by_semantic_task"]["openai_chat_json"]["total_input_tokens"] == 30
    )
    assert (
        svc.reconcile_usage_export(
            LLMUsageLedgerReconciliationRequest(
                schema_version="1.0",
                db_path=str(db_path),
                ledger_path=str(ledger_path),
                daily_path=str(daily_path),
            ),
            _ctx(),
        ).matches
        is True
    )
    segment_path = (
        ledger_path.parent / "cost-ledger.segments" / "00000000000000000002.jsonl"
    )
    assert segment_path.read_text(encoding="utf-8").count("\n") == 1
    ledger_path.write_text('{"altered":true}\n', encoding="utf-8")
    reconciled = svc.reconcile_usage_export(
        LLMUsageLedgerReconciliationRequest(
            schema_version="1.0",
            db_path=str(db_path),
            ledger_path=str(ledger_path),
            daily_path=str(daily_path),
            repair=True,
        ),
        _ctx(),
    )

    assert reconciled.matches is True
    assert reconciled.repaired is True
    assert len(ledger_path.read_text(encoding="utf-8").splitlines()) == 3
    with sqlite3.connect(db_path) as conn:
        checkpoint = conn.execute(
            "select event_count from llm_usage_export_checkpoints"
        ).fetchone()
    assert checkpoint == (3,)


def test_stale_incremental_daily_projection_is_rebuilt(tmp_path: Path) -> None:
    db_path = tmp_path / "usage.sqlite"
    ledger_path = tmp_path / "cost-ledger.jsonl"
    daily_path = tmp_path / "cost-daily.json"
    svc.append_usage(
        LLMUsageLedgerAppendRequest(
            schema_version="1.0", db_path=str(db_path), entry=_entry()
        ),
        _ctx(),
    )
    request = LLMUsageExportRebuildRequest(
        schema_version="1.0",
        db_path=str(db_path),
        ledger_path=str(ledger_path),
        daily_path=str(daily_path),
    )
    svc.rebuild_usage_exports(request, _ctx())
    # Reproduce the old incremental writer, including its matching checkpoint hash.
    daily = json.loads(daily_path.read_text(encoding="utf-8"))
    del daily["totals_by_stage"]
    del daily["totals_by_semantic_task"]
    stale_bytes = json.dumps(daily).encode("utf-8")
    daily_path.write_bytes(stale_bytes)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "update llm_usage_export_checkpoints set daily_sha256 = ?",
            (sha256(stale_bytes).hexdigest(),),
        )

    status = svc.get_projection_status(
        LLMUsageProjectionStatusRequest(
            schema_version="1.0",
            db_path=str(db_path),
            ledger_path=str(ledger_path),
            daily_path=str(daily_path),
        ),
        _ctx(),
    )
    assert status.files_valid is False
    svc.rebuild_usage_exports(request, _ctx())
    assert (
        svc.reconcile_usage_export(
            LLMUsageLedgerReconciliationRequest(
                schema_version="1.0",
                db_path=str(db_path),
                ledger_path=str(ledger_path),
                daily_path=str(daily_path),
            ),
            _ctx(),
        ).matches
        is True
    )
