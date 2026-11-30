from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.quality.ias_live_canary_runner import (
    _canary_analysis_pack_path,
    _read_readiness_payload,
    _read_retained_claim_counts,
    report_validation_passed,
)
from src.contracts.report_analysis import (
    AnalysisGenerationCommitRequest,
    AnalysisPackPathRequest,
)
from src.orchestrators._publish_orchestrator.routing import (
    create_report_publication_package,
)
from src.services import report_analysis_store_service as store
from src.services.config_service import new_runtime_context
from src.utils.cache_utils import sha256_json
from src.utils.slugify import slugify
from tests.support.publish_fixtures import write_report_card_fixture


def _claim_package(identity: dict | None, unsupported: int) -> dict:
    return {
        "schema_version": "1.4",
        "artifact_hash": "a" * 64,
        "package_hash": "b" * 64,
        "results": [],
        "readiness_status": "awaiting_review",
        "unsupported_factual_count": unsupported,
        "unresolved_factual_count": 0,
        "deterministic_pass_count": 0,
        "semantic_validation_count": 0,
        "semantic_execution_identities": [],
        "validation_identity": identity,
        "lineage": None,
    }


def test_canary_uses_promoted_generation_not_stale_legacy_packs(tmp_path: Path) -> None:
    source = tmp_path / "report.pdf"
    source.write_bytes(b"frozen source")
    output = tmp_path / "out"
    ctx = new_runtime_context(task_id="canary-generation-test")
    report_id = "report-1"
    slug = slugify(source.name)
    identity = {
        "schema_version": "1.1",
        "report_id": report_id,
        "source_id": "source:test",
        "source_md5": hashlib.md5(
            source.read_bytes(), usedforsecurity=False
        ).hexdigest(),
        "claim_validation_validator_version": "test",
        "grounding_validator_version": "test",
        "configuration_hash": "",
        "policy_hash": "",
    }
    for name, payload in {
        "validation": {"status": "fail"},
        "validation_retained_claim_validation_candidate": {
            "validation_identity": identity,
            "unsupported_factual_count": 1,
            "unresolved_factual_count": 0,
        },
    }.items():
        path = Path(
            store.pack_path(
                AnalysisPackPathRequest(
                    schema_version="1.0",
                    output_dir=str(output),
                    report_id=report_id,
                    report_slug=slug,
                    pack_name=name,
                ),
                ctx,
            ).output_path
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
    first = store.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version="1.0",
            output_dir=str(output),
            report_id=report_id,
            report_slug=slug,
            packs={
                "validation": {"status": "pass", "issues": [], "severity": "pass"},
                "validation_retained_claim_validation_candidate": _claim_package(
                    identity, 0
                ),
            },
        ),
        ctx,
    )

    assert report_validation_passed(output, source, report_id=report_id, ctx=ctx)
    assert _read_retained_claim_counts(
        output_dir=output, source_path=source, report_id=report_id, ctx=ctx
    ) == (0, 0)
    assert (
        json.loads(
            _canary_analysis_pack_path(
                output_dir=output,
                source_path=source,
                report_id=report_id,
                pack_name="validation",
                ctx=ctx,
            ).read_text(encoding="utf-8")
        )["status"]
        == "pass"
    )
    store.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version="1.0",
            output_dir=str(output),
            report_id=report_id,
            report_slug=slug,
            expected_generation=first.generation,
            packs={
                "validation": {"status": "fail", "issues": [], "severity": "error"},
                "validation_retained_claim_validation_candidate": _claim_package(
                    identity, 1
                ),
            },
        ),
        ctx,
    )
    assert not report_validation_passed(output, source, report_id=report_id, ctx=ctx)
    assert report_validation_passed(
        output, source, report_id=report_id, ctx=ctx, generation_id=first.generation
    )
    assert _read_retained_claim_counts(
        output_dir=output,
        source_path=source,
        report_id=report_id,
        ctx=ctx,
        generation_id=first.generation,
    ) == (0, 0)
    manifest = (
        Path(first.pack_paths["validation"]).parent.parent.parent
        / ".generation-manifest.json"
    )
    manifest.write_text("{corrupt", encoding="utf-8")
    assert not report_validation_passed(output, source, report_id=report_id, ctx=ctx)
    assert (
        _read_retained_claim_counts(
            output_dir=output, source_path=source, report_id=report_id, ctx=ctx
        )
        is None
    )


def test_canary_resolves_and_verifies_generation_bound_readiness(
    tmp_path: Path,
) -> None:
    ctx = new_runtime_context(task_id="canary-package-test")
    output = tmp_path / "out"
    output.mkdir()
    fixture = Path(
        "tests/fixtures/docpacks/golden/"
        "allegro-2026-trends-macrotrends-es-acig-pdf/report_analysis/artifacts.json"
    )
    packs = {
        "artifacts": json.loads(fixture.read_text(encoding="utf-8")),
        "validation": {"status": "pass", "issues": [], "severity": "pass"},
        "validation_retained_claim_validation_candidate": _claim_package(None, 0),
        "authoritative_evidence": {"findings": {"findings": []}},
    }
    generation = store.commit_generation(
        AnalysisGenerationCommitRequest(
            schema_version="1.0",
            output_dir=str(output),
            report_id="report-1",
            report_slug="report",
            packs=packs,
        ),
        ctx,
    )
    html = output / "report.html"
    html.write_text("<html><body>Report</body></html>", encoding="utf-8")
    write_report_card_fixture(SimpleNamespace(output_dir=str(output)), html)
    readiness = output / "readiness.json"
    readiness.write_text(
        json.dumps(
            {
                "report_id": "report-1",
                "status": "pass",
                "final_html_hash": hashlib.sha256(html.read_bytes()).hexdigest(),
                "artifact_hashes": {
                    "artifacts": sha256_json(generation.packs["artifacts"]),
                    "validation": sha256_json(generation.packs["validation"]),
                    "evidence:findings": sha256_json(
                        packs["authoritative_evidence"]["findings"]
                    ),
                },
            }
        ),
        encoding="utf-8",
    )
    package = create_report_publication_package(
        html_path=str(html),
        readiness_reference=str(readiness),
        output_dir=str(output),
        report_id="report-1",
        report_slug="report",
        pack_paths=generation.pack_paths,
        ctx=ctx,
    )
    payload = json.dumps(
        {
            "validation_reference": package.manifest_path,
            "entity_package_reference": package.html_path,
            "package_checksum": package.checksum,
        }
    )
    row = ("succeeded", "", payload)

    decision = _read_readiness_payload(row, ctx=ctx, report_id="report-1")
    assert decision["status"] == "pass"
    assert decision["_canary_generation"] == generation.generation
    Path(package.readiness_path).write_text('{"status":"pass"}', encoding="utf-8")
    assert not _read_readiness_payload(row, ctx=ctx, report_id="report-1")


def test_canary_rejects_non_object_queue_payload() -> None:
    ctx = new_runtime_context(task_id="canary-package-test")
    assert not _read_readiness_payload(("succeeded", "", "[]"), ctx=ctx, report_id="r")
