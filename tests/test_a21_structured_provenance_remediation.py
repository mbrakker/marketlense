from __future__ import annotations

import json

import pytest

from src.contracts.openai import OpenAIResponseResult
from src.generators._artifact_generator.rendering import render_artifact_json_model
from src.generators.evidence_pack_generator import generate_evidence_packs
from tests._test_artifact_generator._shared import (
    CapturingPromptClient as ArtifactCapturingPromptClient,
)
from tests._test_artifact_generator._shared import (
    FakePromptClient as ArtifactPromptClient,
)
from tests._test_artifact_generator._shared import _ctx as artifact_ctx
from tests._test_artifact_generator._shared import _settings as artifact_settings
from tests._test_evidence_pack_generator._shared import (
    FakeAnalysisStore,
    RoutedOpenAIClient,
    substantive_doc_map,
)
from tests._test_evidence_pack_generator._shared import (
    FakePromptClient as EvidencePromptClient,
)
from tests._test_evidence_pack_generator._shared import (
    _ctx as evidence_ctx,
)
from tests._test_evidence_pack_generator._shared import (
    _settings as evidence_settings,
)


def test_soft_copy_binding_coverage_is_deferred_to_canonical_finalization(
    tmp_path,
) -> None:
    """An unbound sentence is retained for the finalization coverage gate."""

    class BainEquivalentRecoveryClient:
        def __init__(self, prompt_client) -> None:
            self.prompt_client = prompt_client
            self.requests = []

        def openai_chat_json(self, request, ctx):
            del ctx
            self.requests.append(request)
            first_claim = "Born-tech companies created 52% of reported growth."
            second_claim = "Tech-led companies contributed another 20%."
            recovery_variables = self.prompt_client.variables_for_namespace(
                "report_vs/structured_output/regenerate"
            )
            complete = len(self.requests) == 3 and second_claim in str(
                recovery_variables.get("original_response") or ""
            )
            payload = {
                "linkedin_post": f"{first_claim} {second_claim}",
                "claim_provenance": [
                    {
                        "claim": first_claim,
                        "classification": "factual",
                        "evidence_ids": ["finding-1"],
                    },
                    *(
                        [
                            {
                                "claim": second_claim,
                                "classification": "factual",
                                "evidence_ids": ["finding-2"],
                            }
                        ]
                        if complete
                        else []
                    ),
                ],
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=0,
                output_tokens=0,
                tool_calls=0,
                model=request.model,
            )

    prompt_client = ArtifactCapturingPromptClient()
    client = BainEquivalentRecoveryClient(prompt_client)
    result = render_artifact_json_model(
        namespace="report_vs/artifacts/linkedin_post",
        variables={"doc_map_json": "{}"},
        settings=artifact_settings(tmp_path),
        ctx=artifact_ctx(),
        openai_client=client,
        prompt_client=prompt_client,
        allow_vector_store=False,
        vector_store_id=None,
    )

    assert [request.prompt_namespace for request in client.requests] == [
        "report_vs/artifacts/linkedin_post"
    ]
    assert result["linkedin_post"] == (
        "Born-tech companies created 52% of reported growth. "
        "Tech-led companies contributed another 20%."
    )
    assert [binding["claim"] for binding in result["_soft_copy_claim_bindings"]] == [
        "Born-tech companies created 52% of reported growth."
    ]


def test_soft_copy_binding_alignment_is_deferred_until_finalization(tmp_path) -> None:
    """A source-display delta reaches the canonical finalization boundary."""

    class SourceDisplayDeltaClient:
        def __init__(self) -> None:
            self.requests = []

        def openai_chat_json(self, request, ctx):
            del ctx
            self.requests.append(request)
            payload = {
                "linkedin_post": "Growth reaches 7.3% in January.",
                "claim_provenance": [
                    {
                        "claim": "Growth reaches 7.30% in January.",
                        "classification": "factual",
                        "evidence_ids": ["finding-1"],
                    }
                ],
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=0,
                output_tokens=0,
                tool_calls=0,
                model=request.model,
            )

    client = SourceDisplayDeltaClient()
    result = render_artifact_json_model(
        namespace="report_vs/artifacts/linkedin_post",
        variables={"doc_map_json": "{}"},
        settings=artifact_settings(tmp_path),
        ctx=artifact_ctx(),
        openai_client=client,
        prompt_client=ArtifactPromptClient(),
        allow_vector_store=False,
        vector_store_id=None,
    )

    assert len(client.requests) == 1
    assert result["_soft_copy_claim_bindings"] == [
        {
            "claim": "Growth reaches 7.30% in January.",
            "classification": "factual",
            "evidence_ids": ["finding-1"],
        }
    ]


def test_empty_limitations_is_canonical_optional_pack_abstention(tmp_path) -> None:
    """An evidence-free optional limitations result is formal abstention."""
    packs = generate_evidence_packs(
        report_id="r1",
        report_name="report",
        vector_store_id="vs_1",
        settings=evidence_settings(
            tmp_path, evidence_pack_registry=["doc_map", "limitations"]
        ),
        ctx=evidence_ctx(),
        openai_client=RoutedOpenAIClient(
            {"doc_map": substantive_doc_map(), "limitations": {"limitations": []}}
        ),
        prompt_client=EvidencePromptClient(),
        analysis_store=FakeAnalysisStore(),
    )

    assert packs["limitations"]["limitations"] == []
    assert packs["limitations"]["not_found_reason"] == "limitations_not_found"
    assert packs["limitations"]["family_status"]["status"] == "abstained"


@pytest.mark.parametrize("eventually_fixed", [True, False])
def test_verified_optional_copy_recovery_rejects_paraphrased_bindings(
    tmp_path, eventually_fixed
):
    from src.generators._artifact_generator.generation import (
        _validate_verified_optional_soft_copy,
    )

    class Client:
        def __init__(self):
            self.requests = []

        def openai_chat_json(self, request, ctx):
            del ctx
            self.requests.append(request)
            if len(self.requests) == 1:
                return OpenAIResponseResult(
                    schema_version="1.0",
                    text='{"expert_comment":',
                    parsed_json=None,
                    model=request.model,
                    finish_reason="length",
                    incomplete_reason="length",
                )
            text = "The survey shows 50% expect growth."
            binding = (
                text
                if eventually_fixed and len(self.requests) > 2
                else "Half of respondents expect growth."
            )
            payload = {
                "expert_comment": text,
                "claim_provenance": [
                    {
                        "claim": binding,
                        "classification": "factual",
                        "evidence_ids": ["finding-1"],
                    }
                ],
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=0,
                output_tokens=0,
                tool_calls=0,
                model=request.model,
            )

    client = Client()

    def render():
        return render_artifact_json_model(
            namespace="report_vs/artifacts/expert_comment",
            variables={"doc_map_json": "{}"},
            settings=artifact_settings(tmp_path),
            ctx=artifact_ctx(),
            openai_client=client,
            prompt_client=ArtifactPromptClient(),
            allow_vector_store=False,
            vector_store_id=None,
            payload_validator=lambda payload: _validate_verified_optional_soft_copy(
                payload, "expert_comment"
            ),
        )

    if not eventually_fixed:
        from src.utils.errors import AppError

        with pytest.raises(AppError):
            render()
        assert len(client.requests) == 3
        return
    result = render()
    assert len(client.requests) == 3
    assert result["expert_comment"] == "The survey shows 50% expect growth."
    assert result["_soft_copy_claim_bindings"][0]["claim"] == result["expert_comment"]


def test_verified_optional_copy_rejects_missing_bindings():
    from src.generators._artifact_generator.generation import (
        _validate_verified_optional_soft_copy,
    )
    from src.utils.errors import AppError

    with pytest.raises(AppError) as error:
        _validate_verified_optional_soft_copy(
            {"expert_comment": "A factual sentence.", "claim_provenance": []},
            "expert_comment",
        )
    assert error.value.code == "soft_copy_claim_provenance_coverage_invalid"
