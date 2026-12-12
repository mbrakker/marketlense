from dataclasses import asdict, replace

import pytest

from src.generators.report_render_generator import render_report_output
from src.utils.verified_facts import build_verified_authority_context
from tests._test_report_render_generator._split_support_cases_01_render_output_and_cards import (
    _analysis,
    _deps,
    _runtime,
    _selection,
    _source,
)
from tests.test_verified_facts_validation_authority import _authority_artifacts


@pytest.mark.parametrize("validated_period", ["October 2025", ""])
def test_verified_render_does_not_restore_stale_database_period(
    tmp_path, validated_period
) -> None:
    from pathlib import Path
    from types import SimpleNamespace

    runtime = _runtime(tmp_path, md5="source-md5")
    source_identity = "frozen-report|pdf-sha256:" + "a" * 64
    runtime = replace(
        runtime, ctx=replace(runtime.ctx, source_identity_id=source_identity)
    )
    source = _source(runtime)
    selection = _selection(runtime, source)
    artifacts = _authority_artifacts()
    authority = build_verified_authority_context(
        artifacts, expected_source_identity=source_identity
    )
    base = _analysis(runtime, source, selection)
    analysis = replace(
        base,
        payload=replace(base.payload, time_period=validated_period),
        artifacts_payload=artifacts,
        authoritative_evidence_packs=authority.evidence_packs,
        verified_authority_context=authority,
        data_dict={
            **base.data_dict,
            "time_period": "stale analysis projection",
            "authoritative_evidence_packs": authority.evidence_packs,
            "verified_authority_context": asdict(authority),
        },
    )
    captured = {}
    html = Path(tmp_path) / "report.html"

    def render(request, ctx):
        captured["time_period"] = request.data["time_period"]
        html.write_text("<html></html>", encoding="utf-8")
        return SimpleNamespace(schema_version="1.0", html_path=str(html))

    def upsert(request, ctx):
        captured["stored_period"] = request.time_period

    deps = _deps(render_report=render, upsert_report_metadata=upsert)
    render_report_output(
        runtime,
        source,
        selection,
        analysis,
        deps,
        preview_resp=SimpleNamespace(image_path="", page_number=0),
    )
    assert captured["time_period"] == validated_period
    assert captured["stored_period"] == (validated_period or None)
