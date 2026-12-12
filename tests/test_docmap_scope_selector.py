import json
import re
from types import SimpleNamespace

import pytest

from src.contracts.docpacks import DocMapSection
from src.contracts.openai import OpenAIResponseResult
from src.contracts.run_budget import RunBudget
from src.contracts.run_context import RunContext
from src.generators.docmap_scope_selector import select_scope_sections
from src.utils.errors import AppError


class Provider:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def openai_chat_json(self, request, ctx):
        self.requests.append(request)
        return self.response


def settings():
    return SimpleNamespace(
        openai_model="gpt-5-mini",
        temperature=1.0,
        openai_seed=None,
        openai_timeout_seconds=30,
        openai_api_key="",
        openai_models={},
        llm_routing={},
        llm_execution_policies={
            "report_vs": {
                "provider": "openai",
                "model": "gpt-5-mini",
                "timeout_seconds": 30,
            }
        },
        cost_ledger_path="",
        cost_daily_path="",
        usage_db_path="",
        model_pricing={},
        cache_dir="",
    )


def response(payload, **kwargs):
    return OpenAIResponseResult(
        schema_version="1.0", text=json.dumps(payload), parsed_json=payload, **kwargs
    )


def run(provider):
    sections = [
        DocMapSection(id="intro", title="Overview", summary="private", pages=[1]),
        DocMapSection(id="method", title="Methodology", summary="private", pages=[8]),
    ]
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    return select_scope_sections(sections, settings(), ctx, openai_client=provider)


@pytest.mark.parametrize("ids", [["method"], [], ["intro", "method"]])
def test_returns_only_selected_navigation_ids(ids):
    provider = Provider(response({"section_ids": ids}))
    result = run(provider)
    assert result.section_ids == tuple(ids)
    request = provider.requests[0]
    assert request.prompt_namespace == "report_vs/doc_map/scope_selector"
    assert request.structured_output_schema
    assert '"id": "method"' in request.user_prompt
    assert "private" not in request.user_prompt


def test_provider_schema_name_obeys_transport_contract():
    provider = Provider(response({"section_ids": []}))
    run(provider)
    assert re.fullmatch(
        r"[A-Za-z0-9_-]+", provider.requests[0].structured_output_schema_identity
    )


def test_selector_forwards_run_budget_to_provider():
    provider = Provider(response({"section_ids": []}))
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    budget = RunBudget(
        schema_version="1.0", run_id="r", publisher_name="p", max_calls=5
    )
    sections = [DocMapSection(id="method", title="Methodology", summary="", pages=[8])]
    select_scope_sections(
        sections, settings(), ctx, openai_client=provider, run_budget=budget
    )
    assert provider.requests[0].run_budget == budget


@pytest.mark.parametrize(
    "payload",
    [
        {"section_ids": ["invented"]},
        {"section_ids": ["method", "method"]},
        {"section_ids": ["intro", "method", "intro"]},
        {},
        {"section_ids": "method"},
        {"section_ids": [3]},
        {"section_ids": [], "pages": [8]},
    ],
)
def test_rejects_invalid_or_ungrounded_output(payload):
    with pytest.raises(AppError):
        run(Provider(response(payload)))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"provider_status": "incomplete"},
        {"finish_reason": "length"},
        {"refusal": "refused"},
        {"provider_status": "failed"},
    ],
)
def test_rejects_incomplete_provider_result_even_when_json_is_valid(kwargs):
    with pytest.raises(AppError):
        run(Provider(response({"section_ids": []}, **kwargs)))


def test_provider_typed_error_propagates():
    error = AppError(code="provider_failed", message="failed", retryable=True)

    class FailingProvider:
        def openai_chat_json(self, request, ctx):
            raise error

    with pytest.raises(AppError) as caught:
        run(FailingProvider())
    assert caught.value is error


@pytest.mark.parametrize(
    "text",
    [
        '{"section_ids":',
        '{"section_ids": ["invented"], "section_ids": []}',
    ],
)
def test_rejects_malformed_or_ambiguous_raw_json(text):
    result = OpenAIResponseResult(
        schema_version="1.0", text=text, parsed_json={"section_ids": []}
    )
    with pytest.raises(AppError):
        run(Provider(result))


def test_selector_binds_candidate_navigation_to_existing_ids():
    sections = [
        DocMapSection(id="method", title="Methodology", summary="", pages=[8]),
        DocMapSection(id="ai", title="AI and consumer trust", summary="", pages=[3, 7]),
    ]
    provider = Provider(
        response(
            {
                "section_ids": ["method"],
                "candidate_sections": [{"candidate_id": "c1", "section_ids": ["ai"]}],
            }
        )
    )
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    result = select_scope_sections(
        sections,
        settings(),
        ctx,
        openai_client=provider,
        candidate_claims=[{"id": "c1", "text": "Consumers' trust in AI"}],
    )
    assert result.section_ids == ("method",)
    assert result.candidate_sections == {"c1": ("ai",)}
    assert '"id": "c1"' in provider.requests[0].user_prompt


def test_selector_rejects_candidate_navigation_with_unknown_identity():
    sections = [DocMapSection(id="ai", title="AI", summary="", pages=[3])]
    provider = Provider(
        response(
            {
                "section_ids": [],
                "candidate_sections": [
                    {"candidate_id": "invented", "section_ids": ["ai"]}
                ],
            }
        )
    )
    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    with pytest.raises(AppError):
        select_scope_sections(
            sections,
            settings(),
            ctx,
            openai_client=provider,
            candidate_claims=[{"id": "c1", "text": "Consumer trust"}],
        )
