import json
from dataclasses import replace

import pytest

from src.contracts.openai import OpenAIFileSearchResult, OpenAIResponseResult
from src.contracts.prompt_family_materialization import PromptFamilyReuseResponse
from src.generators.evidence_pack_generator import generate_evidence_packs
from src.generators.evidence_packs.methods_strategy import METHODS_STRATEGY
from src.generators.structured_output_execution import shared_retrieval_context_json
from src.utils.cache_utils import sha256_json
from tests._test_evidence_pack_generator._shared import (
    FakeAnalysisStore,
    FakePromptClient,
    _ctx,
    _settings,
    substantive_doc_map,
)


@pytest.mark.parametrize("workers", [1, 3])
def test_methods_retrieves_its_own_source_when_shared_excerpts_are_incomplete(
    tmp_path, workers
):
    class Provider:
        def __init__(self):
            self.vector_families = []
            self.chat_families = []

        def openai_respond_with_vector_store(self, req, ctx):
            self.vector_families.append(req.artifact_family)
            if req.artifact_family == "doc_map":
                payload = substantive_doc_map()
                results = [
                    OpenAIFileSearchResult(
                        schema_version="1.0",
                        queries=["Find report structure"],
                        file_id="file-report",
                        filename="report.pdf",
                        score=0.9,
                        text="The report discusses consumer value.",
                    )
                ]
            else:
                payload = {"methods": ["Interviews included more than ten experts."]}
                results = []
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=5,
                output_tokens=5,
                tool_calls=1,
                model=req.model,
                file_search_results=results,
            )

        def openai_chat_json(self, req, ctx):
            self.chat_families.append(req.artifact_family)
            payload = (
                {"scope": "Consumer value."}
                if req.artifact_family == "scope"
                else {"methods": ["The interview count is unspecified."]}
            )
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=5,
                output_tokens=5,
                tool_calls=0,
                model=req.model,
            )

    provider = Provider()
    shared = shared_retrieval_context_json(
        [
            OpenAIFileSearchResult(
                schema_version="1.0",
                queries=["Find report structure"],
                file_id="file-report",
                filename="report.pdf",
                score=0.9,
                text="The report discusses consumer value.",
            )
        ]
    )
    old_hash = sha256_json(
        {
            "report_id": "r1",
            "report_name": "report",
            "pack_name": "methods",
            "schema_name": "methods_pack",
            "vector_store_id": "vs_1",
            "vector_store_content_hash": "verified-content-v1",
            "prompt_user_variables": {},
            "shared_retrieval_context_json": shared,
        }
    )
    method_reuse_hashes = []

    def reuse_reader(request, ctx):
        if request.family_id == "report_vs/evidence_packs/methods":
            method_reuse_hashes.append(request.relevant_input_hash)
            if request.relevant_input_hash == old_hash:
                return PromptFamilyReuseResponse(
                    schema_version="1.0",
                    reusable=True,
                    reason="reused",
                    output_payload={"methods": ["The interview count is unspecified."]},
                )
        return PromptFamilyReuseResponse(
            schema_version="1.0", reusable=False, reason="not_found"
        )

    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        vector_store_content_hash="verified-content-v1",
        settings=replace(
            _settings(tmp_path, evidence_pack_registry=["doc_map", "methods", "scope"]),
            evidence_pack_parallel_workers=workers,
        ),
        ctx=replace(_ctx(), source_identity_id="source:canonical-report"),
        openai_client=provider,
        prompt_client=FakePromptClient(),
        analysis_store=FakeAnalysisStore(),
        prompt_family_reuse_reader=reuse_reader,
        prompt_family_materializer=lambda request, ctx: None,
    )

    assert provider.vector_families == ["doc_map", "methods"]
    assert "methods" not in provider.chat_families
    assert provider.chat_families == ["scope"]
    assert packs["methods"]["methods"] == ["Interviews included more than ten experts."]
    assert len(method_reuse_hashes) == 1
    assert method_reuse_hashes[0] != old_hash


def test_empty_method_objects_trigger_recovery_and_provider_requires_strings(tmp_path):
    class Provider:
        def __init__(self):
            self.methods_calls = 0
            self.method_schemas = []

        def openai_respond_with_vector_store(self, req, ctx):
            if req.artifact_family == "doc_map":
                payload = substantive_doc_map()
            else:
                self.methods_calls += 1
                self.method_schemas.append(req.structured_output_schema)
                payload = (
                    {"methods": [{}, {}]}
                    if self.methods_calls == 1
                    else {"methods": ["A source-backed method."]}
                )
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=1,
                output_tokens=1,
                tool_calls=0,
                model=req.model,
            )

    provider = Provider()
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=_settings(tmp_path, evidence_pack_registry=["doc_map", "methods"]),
        ctx=_ctx(),
        openai_client=provider,
        prompt_client=FakePromptClient(),
        analysis_store=FakeAnalysisStore(),
    )
    assert provider.methods_calls == 2
    assert packs["methods"]["methods"] == ["A source-backed method."]
    assert provider.method_schemas[0]["properties"]["methods"]["items"] == {
        "type": "string"
    }


def test_legacy_method_objects_survive_without_empty_entries():
    result = METHODS_STRATEGY.normalize_payload(
        {"methods": [{}, {"description": "Source-supported interviews."}]},
        "r1",
        "report",
    )
    assert result.payload["methods"] == [
        {"description": "Source-supported interviews."}
    ]
