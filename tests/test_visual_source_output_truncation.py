from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.generators.verified_claims_visual_generator import (
    VerifiedClaimsVisualDependencies,
    evaluate_shortlisted_claims,
)
from src.services.prompt_service import load_prompt_set, render_prompt
from src.utils.errors import AppError
from tests._test_verified_claims_visual_generator.cases_01_visual import (
    _claim,
    _ctx,
    _dependencies,
    _request,
    _settings,
)


def test_source_reading_provider_length_is_retryable_output_exhaustion(tmp_path):
    def render_page(request, _ctx):
        return SimpleNamespace(image_path=f"report/page-{request.page}.png")

    def image_model(request, _ctx):
        assert request.prompt_namespace.endswith("visual_source_reading")
        return SimpleNamespace(
            parsed_json=None,
            finish_reason="length",
            provider_status="incomplete",
            incomplete_reason="length",
            request_id="truncated",
            model=request.model,
        )

    dependencies = VerifiedClaimsVisualDependencies(
        load_prompt_set=load_prompt_set,
        render_prompt=render_prompt,
        render_page_for_crop_refine=render_page,
        openai_chat_json_with_images=image_model,
    )
    with pytest.raises(AppError) as error:
        evaluate_shortlisted_claims(
            request=_request(tmp_path, [_claim("candidate", "Claim")]),
            settings=_settings(tmp_path),
            ctx=_ctx(),
            dependencies=dependencies,
        )
    assert error.value.code == "source_reading_output_incomplete"
    assert error.value.retryable
    assert error.value.context["incomplete_reason"] == "length"


def test_source_comparison_provider_length_is_retryable_output_exhaustion(tmp_path):
    responses = iter(
        [
            {"status": "corrected", "claim": "Corrected source claim", "issues": []},
            {
                "outcome": "verified",
                "diagnostics": [],
                "source_truth_notes": "The page supports the corrected source claim.",
            },
        ]
    )
    dependencies = _dependencies(responses, [], [])

    def text_model(request, _ctx):
        return SimpleNamespace(
            parsed_json=None,
            finish_reason="length",
            provider_status="incomplete",
            incomplete_reason="length",
            request_id="truncated",
            model=request.model,
        )

    dependencies = replace(dependencies, openai_chat_json=text_model)
    with pytest.raises(AppError) as error:
        evaluate_shortlisted_claims(
            request=_request(tmp_path, [_claim("candidate", "Claim")]),
            settings=_settings(tmp_path),
            ctx=_ctx(),
            dependencies=dependencies,
        )
    assert error.value.code == "source_comparison_output_incomplete"
    assert error.value.retryable
