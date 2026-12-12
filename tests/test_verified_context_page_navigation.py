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


def test_adjacent_chart_with_only_shared_numbers_is_not_context(tmp_path):
    pdf_path = tmp_path / "unrelated.pdf"
    document = fitz.open()
    document.new_page().insert_text(
        (72, 72), "Consumers buy smaller quantities (49%) and cheaper brands (48%)."
    )
    document.new_page().insert_text(
        (72, 72), "Figure 2: rainfall 49%, temperatures 48%, weather history."
    )
    document.save(pdf_path)
    document.close()
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    claim = {
        "id": "c",
        "text": "Consumers buy smaller quantities (49%) and cheaper brands (48%).",
        "evidence_id": "f",
        "pages": [1],
        "_visual_replacement_policy": "strict_original_direction",
    }
    request, _ = build_verified_claims_shadow_request(
        source_identity=f"source:report|pdf-sha256:{digest}",
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"doc_map": {"sections": []}, "findings": {"findings": []}},
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        recovery_enabled=True,
    )
    assert request.recovery_candidates == {}


def test_related_adjacent_chart_is_provisional_even_when_source_page_is_relevant(
    tmp_path,
):
    pdf_path = tmp_path / "report.pdf"
    document = fitz.open()
    document.new_page().insert_textbox(
        fitz.Rect(72, 72, 520, 200),
        "Consumers buy smaller quantities (49%) and cheaper alternatives (48%).",
    )
    document.new_page().insert_textbox(
        fitz.Rect(72, 72, 520, 200),
        "Figure 7: consumer shopping behavior: smaller quantities 49%, "
        "cheaper alternatives 48%; source N = 6000.",
    )
    document.new_page().insert_text(
        (72, 72), "Figure 8: unrelated fruit production 49% and imports 48%."
    )
    document.save(pdf_path)
    document.close()
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    claim = {
        "id": "c",
        "text": "Consumers buy smaller quantities (49%) "
        "and cheaper alternatives (48%).",
        "evidence_id": "f",
        "pages": [1],
        "_visual_replacement_policy": "strict_original_direction",
    }
    request, _ = build_verified_claims_shadow_request(
        source_identity=f"source:report|pdf-sha256:{digest}",
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"doc_map": {"sections": []}, "findings": {"findings": []}},
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        recovery_enabled=True,
    )
    assert request.claims == [claim]
    assert [row["physical_page"] for row in request.recovery_candidates["c"]] == [2]
    assert request.recovery_candidates["c"][0]["kind"] == "context"

    for field in ("evidence", "metric_public_copy"):
        discovery_claim = {
            **claim,
            "text": "Consumers are trading down and changing shopping behavior.",
            field: "Consumers buy smaller quantities (49%) "
            "and cheaper alternatives (48%).",
        }
        discovery_request, _ = build_verified_claims_shadow_request(
            source_identity=f"source:report|pdf-sha256:{digest}",
            pdf_path=str(pdf_path),
            output_dir=str(tmp_path),
            report_name="report",
            evidence_packs={"doc_map": {"sections": []}, "findings": {"findings": []}},
            shortlisted_insights=[discovery_claim],
            ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
            recovery_enabled=True,
        )
        assert discovery_request.claims == [discovery_claim]
        assert [
            row["physical_page"] for row in discovery_request.recovery_candidates["c"]
        ] == [2]


def test_related_nonadjacent_page_is_provisional_even_when_bound_page_is_relevant(
    tmp_path,
):
    pdf_path = tmp_path / "report.pdf"
    document = fitz.open()
    document.new_page().insert_textbox(
        fitz.Rect(72, 72, 520, 200),
        "The survey says consumers reported 71% concern about data use and "
        "52% trust in synthetic influencers in a study of consumer attitudes.",
    )
    document.new_page().insert_text((72, 72), "Unrelated navigation page.")
    document.new_page().insert_textbox(
        fitz.Rect(72, 72, 520, 280),
        "The detailed survey of consumer attitudes reports 71% concern about "
        "data use and 52% distrust of synthetic influencers. This detailed "
        "finding discusses consumer responses and related advertising decisions "
        "across the survey and identifies the relevant respondent groups and "
        "methodology so readers can understand the reported results.",
    )
    document.save(pdf_path)
    document.close()
    digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    claim = {
        "id": "c",
        "text": (
            "Consumers reported 71% concern about data use and 52% trust "
            "in synthetic influencers."
        ),
        "evidence_id": "f",
        "pages": [1],
        "_visual_replacement_policy": "strict_original_direction",
    }
    request, _ = build_verified_claims_shadow_request(
        source_identity=f"source:report|pdf-sha256:{digest}",
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={
            "doc_map": {"sections": [{"id": "body", "pages": [2, 3]}]},
            "findings": {"findings": []},
        },
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        recovery_enabled=True,
        related_section_ids_by_candidate={"c": ["body"]},
    )
    assert request.claims == [claim]
    assert [row["physical_page"] for row in request.recovery_candidates["c"]] == [3]
    assert request.recovery_candidates["c"][0]["kind"] == "context"
    assert (
        request.recovery_candidates["c"][0]["source_identity"]
        == request.source_identity
    )
    without_navigation, _ = build_verified_claims_shadow_request(
        source_identity=request.source_identity,
        pdf_path=str(pdf_path),
        output_dir=str(tmp_path),
        report_name="report",
        evidence_packs={"doc_map": {"sections": []}, "findings": {"findings": []}},
        shortlisted_insights=[claim],
        ctx=RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s"),
        recovery_enabled=True,
    )
    assert without_navigation.recovery_candidates == {}


def test_related_section_range_does_not_expand_from_unrelated_printed_label():
    from src.generators.verified_claims_recovery import recovery_candidates_for_claim

    subject = (
        "Consumers report 71% concern about data use and 52% trust in influencers. "
    )
    context = {
        "available": True,
        "source_identity": "source:report|pdf-sha256:" + "a" * 64,
        "doc_map": {"sections": [{"id": "body", "pages": [2, 4]}]},
        "findings": {"findings": []},
        "pages": [
            {"page_number": 1, "text": "2\n" + subject * 8},
            {"page_number": 2, "text": "2\nSection opening."},
            {"page_number": 3, "text": "3\n" + subject * 5},
            {"page_number": 4, "text": "4\nSection ending."},
            {"page_number": 5, "text": "5\n" + subject * 5},
        ],
    }
    claim = {"id": "c", "text": subject, "evidence_id": "f", "pages": [5]}
    related = recovery_candidates_for_claim(
        context=context,
        claim=claim,
        limit=1,
        related_context=True,
        related_section_id="body",
    )
    assert [row["physical_page"] for row in related] == [3]
    assert related[0]["kind"] == "context"
