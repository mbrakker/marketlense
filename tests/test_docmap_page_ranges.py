from dataclasses import replace

from src.contracts.prompt_family_materialization import PromptFamilyReuseResponse
from src.generators.evidence_pack_generator import generate_evidence_packs
from tests._test_evidence_pack_generator._shared import (
    FakeAnalysisStore,
    FakeOpenAIClient,
    FakePromptClient,
    _ctx,
    _settings,
)


def test_docmap_preserves_explicit_printed_page_ranges_and_rejects_bad_ranges(tmp_path):
    payload = {
        "title": "Consumer research",
        "summary": "Consumer research and methodology.",
        "sections": [
            {
                "title": "Research methodology",
                "summary": "Explains the consumer survey and its methodology.",
                "pages": ["64–66", "68", "70-69", "1-1000000000", True],
            }
        ],
    }
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=_ctx(),
        openai_client=FakeOpenAIClient(payload),
        prompt_client=FakePromptClient(),
        analysis_store=FakeAnalysisStore(),
    )

    assert packs["doc_map"]["sections"][0]["pages"] == [64, 65, 66, 68]


def test_docmap_range_normalization_invalidates_old_materialization(tmp_path):
    versions = []

    def reuse_reader(request, ctx):
        versions.append(request.processing_version)
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="not_found"
        )

    payload = {
        "title": "Consumer research",
        "summary": "Consumer research and methodology.",
        "sections": [
            {"title": "Methods", "summary": "Survey methodology.", "pages": "64-66"}
        ],
    }
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        vector_store_content_hash="source-content-v1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map"]),
        ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
        openai_client=FakeOpenAIClient(payload),
        prompt_client=FakePromptClient(),
        analysis_store=FakeAnalysisStore(),
        prompt_family_reuse_reader=reuse_reader,
        prompt_family_materializer=lambda request, ctx: None,
    )

    assert versions == ["report_generation_checkpoint_v3"]
    assert packs["doc_map"]["sections"][0]["pages"] == [64, 65, 66]
