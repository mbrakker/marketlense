from __future__ import annotations

from dataclasses import replace

from src.generators._artifact_generator.generation import generate_artifacts
from tests._test_artifact_generator._shared import (
    CapturingPromptClient,
    FakeAnalysisStore,
    FakeOpenAI,
    _ctx,
    _settings,
)
from tests._test_artifact_generator.cases_05_docmap_insight_selection import (
    _doc_map,
    _generation_evidence,
    _insight,
)
from tests._test_artifact_generator.cases_05_docmap_insight_selection import (
    _verified_generation_responses as _generation_responses,
)
from tests.test_verified_claims_visual_authority_canary import _verified_admission


def test_verified_expert_copy_recovers_mismatched_provenance_before_assembly(tmp_path):
    candidates = [_insight(f"f{i}", score=1 - i / 100) for i in range(1, 6)]
    responses = _generation_responses(candidates, plan_evidence_ids=["f1", "f2"])
    responses["summary"]["summary"]["claim_evidence_map"][0]["evidence_id"] = (
        f"verified-fact:{candidates[0]['id']}"
    )
    text = "Evidence supports a focused planning response."
    responses["expert_comment"] = [
        {
            "expert_comment": text,
            "claim_provenance": [
                {
                    "claim": "A paraphrase of the finding.",
                    "classification": "interpretive",
                    "evidence_ids": [],
                }
            ],
        },
        {
            "expert_comment": text,
            "claim_provenance": [
                {"claim": text, "classification": "interpretive", "evidence_ids": []}
            ],
        },
    ]

    class Client(FakeOpenAI):
        def openai_chat_json(self, request, ctx):
            response = super().openai_chat_json(request, ctx)
            if self._step(ctx) == "expert_comment":
                import json

                return replace(response, text=json.dumps(response.parsed_json))
            return response

    client = Client(responses)
    result = generate_artifacts(
        report_id="verified-expert-recovery",
        report_name="Verified expert recovery",
        doc_map=_doc_map(5),
        evidence_packs=_generation_evidence(5),
        settings=_settings(tmp_path),
        ctx=_ctx(),
        openai_client=client,
        prompt_client=CapturingPromptClient(),
        analysis_store=FakeAnalysisStore(),
        visual_authority_admitter=lambda shortlisted: _verified_admission(
            shortlisted, digest="z" * 64
        ),
    )
    assert result["expert_comment"] == text
    assert any(
        claim["artifact_family"] == "expert_comment"
        for claim in result["soft_copy_claim_provenance"]["claims"]
    )
    assert sum(request[2] == "expert_comment" for request in client.requests) == 2
