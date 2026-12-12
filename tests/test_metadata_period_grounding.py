import json

import pytest

from src.contracts.validation import ValidationRequest
from tests._test_validation_generator._shared import _ctx, _report, _settings
from tests.test_verified_facts_validation_authority import (
    SOURCE_IDENTITY,
    _authority_artifacts,
    _packs,
)


@pytest.mark.parametrize("outcome", ["contradicted", "not_established"])
def test_unsupported_public_data_period_becomes_a_grounding_error(tmp_path, outcome):
    from dataclasses import replace

    from src.contracts.openai import OpenAIResponseResult
    from src.generators.validation.grounding import run_grounding_check
    from tests._test_validation_generator._shared import (
        FakePromptClient,
        _grounding_contract_payload,
    )

    artifacts = _authority_artifacts()
    request = ValidationRequest(
        schema_version="1.0",
        report_id="period-test",
        report=replace(_report(), time_period="2025"),
        artifacts=artifacts,
        evidence_packs=_packs(),
        source_id=SOURCE_IDENTITY,
        validation_mode="verified_facts",
    )

    class PeriodClient:
        def openai_chat_json(self, req, ctx):
            del ctx
            unsupported = []
            if "metadata:time_period" in req.user_prompt:
                unsupported = [
                    {
                        "item_id": "metadata:time_period",
                        "section": "metadata.time_period",
                        "text": "Data period: 2025",
                        "classification": "factual_claim",
                        "entailment_outcome": outcome,
                        "violation_type": outcome,
                        "reason": "The verified research was conducted in 2026.",
                    }
                ]
            payload = _grounding_contract_payload(
                req, {"checks": [], "unsupported": unsupported}
            )
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                input_tokens=0,
                output_tokens=0,
                tool_calls=0,
                model=req.model,
            )

    issues = run_grounding_check(
        request=request,
        settings=_settings(tmp_path),
        grounding_use_vector_store=False,
        evidence_texts=[],
        evidence_windows=[],
        prompt_client=FakePromptClient(),
        openai_client=PeriodClient(),
        ctx=_ctx(),
    )
    assert any(
        issue.affected_section == "metadata.time_period" and issue.severity == "error"
        for issue in issues
    ), [str(issue.message) for issue in issues]
