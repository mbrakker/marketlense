from __future__ import annotations

from copy import deepcopy

import pytest

from src.generators._artifact_generator.generation import generate_artifacts
from src.utils.errors import AppError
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
from tests.test_verified_claims_visual_authority_canary import _verified_admission
from tests.test_verified_claims_visual_authority_snapshot_integrity import (
    _generation_responses,
)


def test_verified_summary_unbound_copy_enters_recovery_before_finalization(tmp_path):
    candidates = [_insight(f"f{i}", score=1 - i / 100) for i in range(1, 6)]
    responses = _generation_responses(candidates, plan_evidence_ids=["f1", "f2"])
    original = deepcopy(responses["summary"])
    original["summary"]["claim_evidence_map"][0]["evidence_id"] = (
        f"verified-fact:{candidates[0]['id']}"
    )
    invalid = deepcopy(original)
    invalid["claim_provenance"] = [
        {
            "claim": "A different claim.",
            "classification": "interpretive",
            "evidence_ids": [],
        }
    ]
    responses["summary"] = [invalid, original]
    client = FakeOpenAI(responses)
    payload = generate_artifacts(
        report_id="summary-binding-recovery",
        report_name="Summary Binding Recovery",
        doc_map=_doc_map(5),
        evidence_packs=_generation_evidence(5),
        settings=_settings(tmp_path),
        ctx=_ctx(),
        openai_client=client,
        prompt_client=CapturingPromptClient(),
        analysis_store=FakeAnalysisStore(),
        visual_authority_admitter=lambda shortlisted: _verified_admission(
            shortlisted, digest="e" * 64
        ),
    )
    assert (
        len([request for request in client.requests if request[-1] == "summary"]) == 2
    )
    assert payload["family_status"]["summary"]["status"] == "generated"
    assert payload["summary"]["card_tldr_compact"]


def test_verified_summary_exhausted_unbound_copy_fails_closed(tmp_path):
    candidates = [_insight(f"f{i}", score=1 - i / 100) for i in range(1, 6)]
    responses = _generation_responses(candidates, plan_evidence_ids=["f1", "f2"])
    invalid = deepcopy(responses["summary"])
    invalid["summary"]["claim_evidence_map"][0]["evidence_id"] = (
        f"verified-fact:{candidates[0]['id']}"
    )
    invalid["claim_provenance"] = [
        {
            "claim": "A different claim.",
            "classification": "interpretive",
            "evidence_ids": [],
        }
    ]
    responses["summary"] = [deepcopy(invalid) for _ in range(3)]
    client = FakeOpenAI(responses)
    with pytest.raises(AppError) as error:
        generate_artifacts(
            report_id="summary-binding-exhaustion",
            report_name="Summary Binding Exhaustion",
            doc_map=_doc_map(5),
            evidence_packs=_generation_evidence(5),
            settings=_settings(tmp_path),
            ctx=_ctx(),
            openai_client=client,
            prompt_client=CapturingPromptClient(),
            analysis_store=FakeAnalysisStore(),
            visual_authority_admitter=lambda shortlisted: _verified_admission(
                shortlisted, digest="e" * 64
            ),
        )
    assert error.value.code == "artifact_structured_output_invalid"
    assert (
        len([request for request in client.requests if request[-1] == "summary"]) == 3
    )
