from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.contracts.openai import OpenAIJSONImagePromptRequest
from src.contracts.run_context import RunContext
from src.services import llm_service as svc
from src.utils.errors import AppError


def _ctx() -> RunContext:
    return RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")


def test_image_request_can_include_full_page_pdf_context(
    external_boundary_mocks_only, tmp_path
) -> None:
    image = tmp_path / "page.png"
    pdf = tmp_path / "page.pdf"
    image.write_bytes(b"image")
    pdf.write_bytes(b"%PDF-1.4 test")
    captured = {}

    class Responses:
        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                id="resp_pdf_context",
                output_text='{"ok":true}',
                usage=SimpleNamespace(input_tokens=3, output_tokens=2, total_tokens=5),
            )

    class Client:
        def __init__(self, **_kwargs):
            self.responses = Responses()

    external_boundary_mocks_only.setattr(svc.openai_legacy, "OpenAI", Client)
    request = OpenAIJSONImagePromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt="user",
        model="gpt-6-luna",
        temperature=None,
        api_key="key",
        image_paths=[str(image)],
        pdf_context_path=str(pdf),
        cost_ledger_path=str(tmp_path / "ledger.jsonl"),
        cost_daily_path=str(tmp_path / "daily.json"),
        usage_db_path=str(tmp_path / "usage.sqlite"),
    )
    assert svc.openai_chat_json_with_images(request, _ctx()).parsed_json == {"ok": True}
    content = captured["input"][1]["content"]
    assert [item["type"] for item in content] == [
        "input_text",
        "input_image",
        "input_file",
    ]
    assert content[-1]["file_data"].startswith("data:application/pdf;base64,")


def test_image_pdf_context_invalidates_cache_and_missing_file_fails_closed(
    external_boundary_mocks_only, tmp_path
) -> None:
    image = tmp_path / "page.png"
    pdf = tmp_path / "page.pdf"
    image.write_bytes(b"image")
    pdf.write_bytes(b"%PDF-1.4 first")
    calls = []

    class Responses:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                id=f"resp_{len(calls)}",
                output_text='{"ok":true}',
                usage=SimpleNamespace(input_tokens=3, output_tokens=2, total_tokens=5),
            )

    class Client:
        def __init__(self, **_kwargs):
            self.responses = Responses()

    external_boundary_mocks_only.setattr(svc.openai_legacy, "OpenAI", Client)
    request = OpenAIJSONImagePromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt="user",
        model="gpt-6-luna",
        temperature=None,
        api_key="key",
        image_paths=[str(image)],
        pdf_context_path=str(pdf),
        response_cache_enabled=True,
        response_cache_dir=str(tmp_path / "cache"),
        cost_ledger_path=str(tmp_path / "ledger.jsonl"),
        cost_daily_path=str(tmp_path / "daily.json"),
        usage_db_path=str(tmp_path / "usage.sqlite"),
    )
    svc.openai_chat_json_with_images(request, _ctx())
    svc.openai_chat_json_with_images(request, _ctx())
    assert len(calls) == 1
    pdf.write_bytes(b"%PDF-1.4 second")
    svc.openai_chat_json_with_images(request, _ctx())
    assert len(calls) == 2
    with pytest.raises(AppError) as error:
        svc.openai_chat_json_with_images(
            replace(request, pdf_context_path=str(tmp_path / "missing.pdf")), _ctx()
        )
    assert error.value.code == "openai_pdf_context_read_failed"
    assert len(calls) == 2


def test_openai_chat_json_with_images_recovers_first_json_object(
    external_boundary_mocks_only, tmp_path
) -> None:
    image_path = tmp_path / "page.png"
    image_path.write_bytes(b"page")

    captured_kwargs = {}

    class _Responses:
        def create(self, **kwargs):
            captured_kwargs.update(kwargs)
            return SimpleNamespace(
                id="resp_concatenated_json",
                output_text='{"outcome":"verified"}{"duplicate":true}',
                usage=SimpleNamespace(input_tokens=3, output_tokens=2, total_tokens=5),
            )

    class _Client:
        def __init__(self, **_kwargs):
            self.responses = _Responses()

    external_boundary_mocks_only.setattr(svc.openai_legacy, "OpenAI", _Client)
    request = OpenAIJSONImagePromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt="user",
        model="gpt-4.1-mini",
        temperature=0.1,
        api_key="key",
        image_paths=[str(image_path)],
        cost_ledger_path=str(tmp_path / "ledger.jsonl"),
        cost_daily_path=str(tmp_path / "daily.json"),
        usage_db_path=str(tmp_path / "usage.sqlite"),
    )

    result = svc.openai_chat_json_with_images(request, _ctx())

    assert result.parsed_json == {"outcome": "verified"}
    assert captured_kwargs["text"] == {"format": {"type": "json_object"}}


def test_openai_chat_json_with_images_rejects_provider_incomplete_response(
    external_boundary_mocks_only, tmp_path
) -> None:
    image_path = tmp_path / "page.png"
    image_path.write_bytes(b"page")

    class _Responses:
        def create(self, **_kwargs):
            return SimpleNamespace(
                id="resp_incomplete_json",
                status="incomplete",
                incomplete_details=SimpleNamespace(reason="max_output_tokens"),
                output_text='{"outcome":"verified"}',
                usage=SimpleNamespace(input_tokens=3, output_tokens=2, total_tokens=5),
            )

    class _Client:
        def __init__(self, **_kwargs):
            self.responses = _Responses()

    external_boundary_mocks_only.setattr(svc.openai_legacy, "OpenAI", _Client)
    request = OpenAIJSONImagePromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt="user",
        model="gpt-4.1-mini",
        temperature=0.1,
        api_key="key",
        image_paths=[str(image_path)],
        cost_ledger_path=str(tmp_path / "ledger.jsonl"),
        cost_daily_path=str(tmp_path / "daily.json"),
        usage_db_path=str(tmp_path / "usage.sqlite"),
    )

    result = svc.openai_chat_json_with_images(request, _ctx())

    assert result.parsed_json is None
