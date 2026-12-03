"""Permanent provider quota errors must not be retried as transient 429s."""

import logging
from types import SimpleNamespace

import httpx
import openai
import pytest

from src.contracts.openai import OpenAIResponseRequest
from src.orchestrators.retry_orchestrator import RetryPolicy, run_with_retry
from src.services import llm_service
from src.utils.errors import AppError
from tests.test_openai_chat_service import _chat_request, _ctx


@pytest.mark.parametrize(
    ("provider_code", "expected_code", "retryable", "expected_calls"),
    [
        ("credit_balance_exhausted", "provider_quota_exhausted", False, 1),
        ("insufficient_quota", "provider_quota_exhausted", False, 1),
        ("rate_limit_exceeded", "openai_chat_failed", True, 3),
    ],
)
def test_provider_credit_and_transient_rate_limits_have_distinct_retry_behavior(
    tmp_path,
    external_boundary_mocks_only,
    provider_code,
    expected_code,
    retryable,
    expected_calls,
):
    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(1)
            response = httpx.Response(
                429, request=httpx.Request("POST", "https://example.test")
            )
            raise openai.RateLimitError(
                "Provider quota exhausted",
                response=response,
                body={"code": provider_code, "type": provider_code},
            )

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    external_boundary_mocks_only.setattr(
        llm_service.openai_legacy, "OpenAI", FakeClient
    )
    with pytest.raises(AppError) as caught:
        run_with_retry(
            step_name="report_pipeline",
            operation=lambda: llm_service.openai_chat_json(
                _chat_request(tmp_path), _ctx()
            ),
            ctx=_ctx(),
            logger=logging.getLogger(__name__),
            module_name=__name__,
            policy=RetryPolicy(retries=2),
            retry_event="retry",
            sleep_fn=lambda _: None,
        )
    assert caught.value.code == expected_code
    assert caught.value.retryable is retryable
    assert len(calls) == expected_calls


def test_vector_search_reports_exhausted_credit_without_retry(
    tmp_path, external_boundary_mocks_only
):
    calls = []

    class FakeResponses:
        def create(self, **kwargs):
            calls.append(1)
            response = httpx.Response(
                429, request=httpx.Request("POST", "https://example.test")
            )
            raise openai.RateLimitError(
                "Provider quota exhausted",
                response=response,
                body={"code": "credit_balance_exhausted"},
            )

    class FakeClient:
        def __init__(self, **kwargs):
            self.responses = FakeResponses()

    external_boundary_mocks_only.setattr(
        llm_service.openai_legacy, "OpenAI", FakeClient
    )
    request = OpenAIResponseRequest(
        schema_version="1.0",
        system_prompt="s",
        user_prompt="u",
        vector_store_id="vs_test",
        model="gpt-4.1-mini",
        temperature=0.1,
        api_key="key",
        usage_db_path=str(tmp_path / "usage.sqlite"),
        cost_ledger_path=str(tmp_path / "ledger.jsonl"),
        cost_daily_path=str(tmp_path / "daily.json"),
    )
    with pytest.raises(AppError) as caught:
        run_with_retry(
            step_name="report_pipeline",
            operation=lambda: llm_service.openai_respond_with_vector_store(
                request, _ctx()
            ),
            ctx=_ctx(),
            logger=logging.getLogger(__name__),
            module_name=__name__,
            policy=RetryPolicy(retries=2),
            retry_event="retry",
            sleep_fn=lambda _: None,
        )
    assert caught.value.code == "provider_quota_exhausted"
    assert caught.value.retryable is False
    assert len(calls) == 1
