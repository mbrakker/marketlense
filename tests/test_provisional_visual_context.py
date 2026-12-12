from __future__ import annotations

import hashlib
import json
from dataclasses import replace

import fitz

from src.contracts.openai import OpenAIResponseResult
from src.generators.verified_claims_canary import (
    VisualAuthorityCanaryConfig,
    build_visual_authority_admitter,
)
from src.utils.cache_utils import sha256_json
from tests._test_evidence_pack_generator._shared import _ctx
from tests._test_verified_claims_visual_generator.cases_01_visual import (
    _dependencies,
    _settings,
)


def test_canary_supplies_bound_page_text_without_recovery(tmp_path):
    pdf = tmp_path / "source.pdf"
    pdf.write_bytes(b"source-pdf")
    identity = "report|pdf-sha256:" + hashlib.sha256(pdf.read_bytes()).hexdigest()
    text = "Selected source page with a forecast caveat."
    finding = {"id": "f1", "text": "Provisional claim", "evidence": text, "pages": [4]}
    requests = []
    admit = build_visual_authority_admitter(
        config=VisualAuthorityCanaryConfig(
            source_identity=identity,
            dependencies=_dependencies(
                iter([{"claim": "", "status": "unresolved", "issues": []}]),
                [],
                requests,
            ),
        ),
        pdf_path=str(pdf),
        default_output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"findings": {"findings": []}},
        ctx=_ctx(),
        settings=_settings(tmp_path),
        doc_map={},
        visual_quarantine={
            "schema_version": "1.0",
            "source_identity": identity,
            "findings": [
                {
                    "finding": finding,
                    "source_references": [
                        {"evidence_id": "p4", "page": 4, "text_hash": sha256_json(text)}
                    ],
                }
            ],
        },
        source_spans=[
            {"id": "p4", "page": 4, "text": text},
            {"id": "p5", "page": 5, "text": "Unselected page text"},
        ],
    )
    assert not admit([]).verified_facts
    assert text in requests[1].user_prompt
    assert "Unselected page text" not in requests[1].user_prompt
    assert requests[1].image_paths


def test_canary_visually_inspects_model_selected_methodology_page(tmp_path):
    pdf = tmp_path / "source.pdf"
    document = fitz.open()
    document.new_page().insert_text((72, 72), "1\nOriginal chart finding")
    document.new_page().insert_text((72, 72), "2\nResearch methodology")
    document.save(pdf)
    document.close()
    identity = "report|pdf-sha256:" + hashlib.sha256(pdf.read_bytes()).hexdigest()
    source_text = "Original chart finding"
    finding = {
        "id": "f1",
        "text": "Provisional claim",
        "evidence": source_text,
        "pages": [1],
    }
    requests, renders, locator_calls = [], [], []
    dependencies = _dependencies(
        iter([{"claim": "", "status": "unresolved", "issues": []}] * 4),
        renders,
        requests,
    )
    original_text_client = dependencies.openai_chat_json

    def text_client(request, ctx):
        if request.prompt_namespace == "report_vs/doc_map/scope_selector":
            locator_calls.append(request)
            payload = {"section_ids": ["method"], "candidate_sections": []}
            return OpenAIResponseResult(
                schema_version="1.0", text=json.dumps(payload), parsed_json=payload
            )
        return original_text_client(request, ctx)

    dependencies = replace(dependencies, openai_chat_json=text_client)
    settings = _settings(tmp_path)
    settings.llm_execution_policies["report_vs/doc_map"] = (
        settings.llm_execution_policies["report_vs/validate"]
    )
    admit = build_visual_authority_admitter(
        config=VisualAuthorityCanaryConfig(
            source_identity=identity, dependencies=dependencies
        ),
        pdf_path=str(pdf),
        default_output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"findings": {"findings": []}},
        ctx=_ctx(),
        settings=settings,
        doc_map={
            "sections": [
                {"id": "method", "title": "Private locator sentinel", "pages": [2]}
            ]
        },
        visual_quarantine={
            "schema_version": "1.0",
            "source_identity": identity,
            "findings": [
                {
                    "finding": finding,
                    "source_references": [
                        {
                            "evidence_id": "p1",
                            "page": 1,
                            "text_hash": sha256_json(source_text),
                        }
                    ],
                }
            ],
        },
        source_spans=[{"id": "p1", "page": 1, "text": source_text}],
    )
    admit([])
    admit([])
    assert len(locator_calls) == 1
    assert [row.page for row in renders] == [0, 1, 0, 1]
    assert all(
        "Private locator sentinel" not in request.user_prompt for request in requests
    )
