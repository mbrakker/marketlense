import hashlib

import fitz

from src.contracts.run_context import RunContext
from src.generators.verified_claims_recovery import (
    build_verified_claims_shadow_request,
    context_pages_for_sections,
)


def test_model_selected_navigation_maps_printed_page_without_promoting_text():
    context = {
        "available": True,
        "source_identity": "source:report|pdf-sha256:" + "a" * 64,
        "doc_map": {
            "sections": [
                {"id": "method", "title": "Research method", "pages": [2, 3]},
                {"id": "body", "title": "Findings", "pages": [1]},
            ]
        },
        "pages": [
            {"page_number": 1, "text": "Cover"},
            {"page_number": 2, "text": "1\nFindings"},
            {"page_number": 3, "text": "2\nResearch method\nSurvey context"},
            {"page_number": 4, "text": "3\nAdditional details"},
        ],
    }
    pages = context_pages_for_sections(context=context, section_ids=["method"])
    assert pages == [
        {
            "physical_page": 3,
            "source_identity": context["source_identity"],
            "kind": "context",
            "reason": "model_selected_navigation",
        }
    ]


def test_unknown_or_ambiguous_printed_page_is_not_guessed():
    context = {
        "available": True,
        "source_identity": "source:report|pdf-sha256:" + "a" * 64,
        "doc_map": {"sections": [{"id": "method", "pages": [2]}]},
        "pages": [
            {"page_number": 2, "text": "2\nFirst physical page"},
            {"page_number": 3, "text": "2\nSecond physical page"},
        ],
    }
    pages = context_pages_for_sections(context=context, section_ids=["method"])
    assert [page["physical_page"] for page in pages] == [2, 3]
    assert all(page["kind"] == "context" for page in pages)
    assert context_pages_for_sections(context=context, section_ids=["missing"]) == []
    context["pages"].append({"page_number": 4, "text": "2\nThird match"})
    assert context_pages_for_sections(context=context, section_ids=["method"]) == []
    context["pages"] = [{"page_number": 2, "text": "No printed page label"}]
    assert context_pages_for_sections(context=context, section_ids=["method"]) == []


def test_shadow_request_binds_selected_context_from_hash_checked_pdf(tmp_path):
    pdf_path = tmp_path / "source.pdf"
    document = fitz.open()
    document.new_page().insert_text((72, 72), "1\nOriginal chart")
    document.new_page().insert_text((72, 72), "2\nResearch methodology")
    document.save(pdf_path)
    document.close()
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    doc_map = {"sections": [{"id": "method", "pages": [2]}]}
    claim = {
        "id": "c",
        "text": "Finding",
        "evidence_id": "f",
        "pages": [1],
        "_visual_replacement_policy": "strict_original_direction",
    }
    request, _ = build_verified_claims_shadow_request(
        source_identity=f"source:report|pdf-sha256:{digest}",
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"doc_map": doc_map, "findings": {"findings": []}},
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        context_section_ids=["method"],
    )
    assert request.recovery_enabled is True
    assert [row["physical_page"] for row in request.recovery_candidates["c"]] == [2]
    assert request.recovery_candidates["c"][0]["kind"] == "context"
    assert request.claims == [claim]
    wrong_source, _ = build_verified_claims_shadow_request(
        source_identity="source:report|pdf-sha256:" + "b" * 64,
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"doc_map": doc_map, "findings": {"findings": []}},
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        context_section_ids=["method"],
    )
    assert wrong_source.recovery_candidates == {}
