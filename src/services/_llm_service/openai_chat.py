# ruff: noqa: F403,F405,I001
from __future__ import annotations

from typing import Any, cast

from src.services._llm_service.audit import (
    audit_record_fields,
    build_model_call_audit_record,
)
from src.services._llm_service.context_compaction import (
    compact_prompt_request_if_needed,
)
from src.services._llm_service.openai_shared import *
from src.services._llm_service.openai_shared import enforce_daily_spend_guardrail
from src.services._llm_service.openai_client import *
from src.services._llm_service.provider_accounting import record_failed_provider_call
from src.services._llm_service.provider_timing import (
    ProviderCallTiming,
    provider_timing_from_exception,
    timed_provider_request,
)
from src.utils.model_resolver import effective_sampling_controls


@dataclass(frozen=True)
class _ChatCompletionRun:
    payload: str
    request_id: str | None
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    cached_input_tokens: int | None
    reasoning_tokens: int | None = None
    provider_timing: ProviderCallTiming | None = None
    finish_reason: str = ""
    refusal: str = ""
    provider_status: str = ""
    incomplete_reason: str = ""


class _LegacyClientCompatibilityError(TypeError):
    """Signal an explicit old-client compatibility path, not a provider error."""


def _response_value(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(key, default)
    return getattr(value, key, default)


def _is_client_compatibility_type_error(exc: TypeError) -> bool:
    message = str(exc).lower()
    return "unexpected keyword argument" in message and any(
        token in message for token in ("proxies", "max_retries", "timeout", "api_key")
    )


def _is_response_format_compatibility_type_error(exc: TypeError) -> bool:
    return "response_format" in str(exc).lower() and (
        "unexpected keyword argument" in str(exc).lower()
        or "unexpected keyword" in str(exc).lower()
    )


def _chat_completion_state(
    response: Any, choice: Any, message: Any
) -> tuple[str, str, str, str]:
    finish_reason = str(_response_value(choice, "finish_reason") or "").strip()
    refusal = str(_response_value(message, "refusal") or "").strip()
    normalized_finish = finish_reason.lower()
    if refusal:
        return finish_reason, refusal, "refused", "refusal"
    if normalized_finish in {"length", "content_filter"}:
        return finish_reason, refusal, "incomplete", normalized_finish
    raw_status = str(_response_value(response, "status") or "").strip().lower()
    if raw_status:
        return finish_reason, refusal, raw_status, ""
    if normalized_finish == "stop":
        return finish_reason, refusal, "completed", ""
    return finish_reason, refusal, "", ""


def _chat_completion_model_kwargs(
    *,
    model: str,
    temperature: float | None,
    seed: int | None,
    reasoning_effort: str = "",
) -> dict[str, float | int | str]:
    """Select provider controls from the model's resolved inference mode."""
    temperature, seed = effective_sampling_controls(
        model, reasoning_effort, temperature, seed
    )
    kwargs: dict[str, float | int | str] = {}
    if reasoning_effort:
        kwargs["reasoning_effort"] = reasoning_effort
    if temperature is not None:
        kwargs["temperature"] = temperature
    if seed is not None:
        kwargs["seed"] = seed
    return kwargs


def _legacy_chat_completion_call(
    *,
    api_key: str,
    timeout_seconds: float | None,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float | None,
    seed: int | None,
    reasoning_effort: str,
    max_output_tokens: int | None,
    response_format: dict[str, Any],
) -> _ChatCompletionRun:
    # Compatibility path for environments where OpenAI client instantiation
    # fails (e.g., unexpected kwargs like proxies in older dependencies).
    previous_timeout = getattr(openai_legacy, "timeout", None)
    had_timeout_attr = hasattr(openai_legacy, "timeout")
    previous_max_retries = getattr(openai_legacy, "max_retries", None)
    had_max_retries_attr = hasattr(openai_legacy, "max_retries")
    legacy_openai = cast(Any, openai_legacy)
    legacy_openai.api_key = api_key
    legacy_openai.max_retries = 0
    try:
        if timeout_seconds is not None:
            legacy_openai.timeout = timeout_seconds
        elif had_timeout_attr:
            delattr(legacy_openai, "timeout")
        payload_args: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        payload_args.update(
            _chat_completion_model_kwargs(
                model=model,
                temperature=temperature,
                seed=seed,
                reasoning_effort=reasoning_effort,
            )
        )
        if max_output_tokens is not None:
            payload_args["max_completion_tokens"] = max_output_tokens
        payload_args["response_format"] = response_format
        try:
            resp, provider_timing = timed_provider_request(
                operation="chat.completions.create",
                call=lambda: legacy_openai.ChatCompletion.create(**payload_args),
            )
        except TypeError as exc:
            if not _is_response_format_compatibility_type_error(exc):
                raise
            if response_format.get("type") == "json_schema":
                raise AppError(
                    code="openai_structured_output_unsupported",
                    message=(
                        "The configured OpenAI client cannot enforce the required "
                        "strict JSON schema response format"
                    ),
                    cause=exc,
                    retryable=False,
                    context={"response_format_type": "json_schema"},
                ) from exc
            payload_args.pop("response_format", None)
            resp, provider_timing = timed_provider_request(
                operation="chat.completions.create",
                call=lambda: legacy_openai.ChatCompletion.create(**payload_args),
            )
        choice = resp["choices"][0]
        message = choice["message"]
        payload = message.get("content") or ""
        finish_reason, refusal, provider_status, incomplete_reason = (
            _chat_completion_state(resp, choice, message)
        )
        usage = resp.get("usage") or {}
        prompt_tokens_details = usage.get("prompt_tokens_details") or {}
        completion_tokens_details = usage.get("completion_tokens_details") or {}
        return _ChatCompletionRun(
            payload=payload,
            request_id=resp.get("id"),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            total_tokens=usage.get("total_tokens"),
            cached_input_tokens=prompt_tokens_details.get("cached_tokens"),
            reasoning_tokens=completion_tokens_details.get("reasoning_tokens"),
            provider_timing=provider_timing,
            finish_reason=finish_reason,
            refusal=refusal,
            provider_status=provider_status,
            incomplete_reason=incomplete_reason,
        )
    finally:
        if had_timeout_attr:
            legacy_openai.timeout = previous_timeout
        else:
            try:
                delattr(legacy_openai, "timeout")
            except AttributeError:
                had_timeout_attr = False
        if had_max_retries_attr:
            legacy_openai.max_retries = previous_max_retries
        else:
            try:
                delattr(legacy_openai, "max_retries")
            except AttributeError:
                had_max_retries_attr = False


def _modern_chat_completion_call(
    *,
    api_key: str,
    timeout_seconds: float | None,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float | None,
    seed: int | None,
    reasoning_effort: str,
    max_output_tokens: int | None,
    response_format: dict[str, Any],
) -> _ChatCompletionRun:
    client_factory = _openai_client_factory()
    if client_factory is None:
        raise _LegacyClientCompatibilityError("OpenAI client not available")
    client_kwargs: dict = {"api_key": api_key, "max_retries": 0}
    if timeout_seconds is not None:
        client_kwargs["timeout"] = timeout_seconds
    try:
        client = client_factory(**client_kwargs)
    except TypeError as exc:
        if _is_client_compatibility_type_error(exc):
            raise _LegacyClientCompatibilityError(str(exc)) from exc
        raise
    payload_args: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": response_format,
    }
    payload_args.update(
        _chat_completion_model_kwargs(
            model=model,
            temperature=temperature,
            seed=seed,
            reasoning_effort=reasoning_effort,
        )
    )
    if max_output_tokens is not None:
        payload_args["max_completion_tokens"] = max_output_tokens
    try:
        resp, provider_timing = timed_provider_request(
            operation="chat.completions.create",
            call=lambda: client.chat.completions.create(**payload_args),
        )
    except TypeError as exc:
        if response_format.get("type") == "json_schema" and (
            _is_response_format_compatibility_type_error(exc)
        ):
            raise AppError(
                code="openai_structured_output_unsupported",
                message=(
                    "The configured OpenAI client cannot enforce the required "
                    "strict JSON schema response format"
                ),
                cause=exc,
                retryable=False,
                context={"response_format_type": "json_schema"},
            ) from exc
        if _is_response_format_compatibility_type_error(exc):
            raise _LegacyClientCompatibilityError(str(exc)) from exc
        raise
    usage = getattr(resp, "usage", None)
    prompt_tokens_details = (
        getattr(usage, "prompt_tokens_details", None) if usage is not None else None
    )
    completion_tokens_details = (
        getattr(usage, "completion_tokens_details", None) if usage is not None else None
    )
    choice = resp.choices[0]
    message = choice.message
    finish_reason, refusal, provider_status, incomplete_reason = _chat_completion_state(
        resp, choice, message
    )
    return _ChatCompletionRun(
        payload=_response_value(message, "content") or "",
        request_id=getattr(resp, "id", None),
        prompt_tokens=getattr(usage, "prompt_tokens", None)
        if usage is not None
        else None,
        completion_tokens=getattr(usage, "completion_tokens", None)
        if usage is not None
        else None,
        total_tokens=getattr(usage, "total_tokens", None)
        if usage is not None
        else None,
        cached_input_tokens=getattr(prompt_tokens_details, "cached_tokens", None),
        reasoning_tokens=getattr(completion_tokens_details, "reasoning_tokens", None),
        provider_timing=provider_timing,
        finish_reason=finish_reason,
        refusal=refusal,
        provider_status=provider_status,
        incomplete_reason=incomplete_reason,
    )


def _run_chat_completion(
    *,
    api_key: str,
    timeout_seconds: float | None,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float | None,
    seed: int | None,
    reasoning_effort: str,
    max_output_tokens: int | None,
    response_format: dict[str, Any],
) -> _ChatCompletionRun:
    try:
        return _modern_chat_completion_call(
            api_key=api_key,
            timeout_seconds=timeout_seconds,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            seed=seed,
            reasoning_effort=reasoning_effort,
            max_output_tokens=max_output_tokens,
            response_format=response_format,
        )
    except _LegacyClientCompatibilityError:
        return _legacy_chat_completion_call(
            api_key=api_key,
            timeout_seconds=timeout_seconds,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            seed=seed,
            reasoning_effort=reasoning_effort,
            max_output_tokens=max_output_tokens,
            response_format=response_format,
        )


def _response_format_for_request(request: OpenAIJSONPromptRequest) -> dict[str, Any]:
    schema = request.structured_output_schema
    identity = str(request.structured_output_schema_identity or "").strip()
    if isinstance(schema, dict) and schema and identity:
        return {
            "type": "json_schema",
            "json_schema": {"name": identity[:64], "strict": True, "schema": schema},
        }
    return {"type": "json_object"}


def analyze_report(
    request: OpenAIAnalyzeRequest, ctx: RunContext
) -> OpenAIAnalyzeResponse:
    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_analyze_start",
            module=logger.name,
            fields={
                "model": request.model,
                "temperature": request.temperature,
                "seed": request.seed,
                "timeout_seconds": request.timeout_seconds,
                "prompt_system_sha256": request.prompt_system_sha256,
                "prompt_user_sha256": request.prompt_user_sha256,
            },
        )
    )

    payload = None
    request_id = None
    prompt_tokens = None
    completion_tokens = None
    total_tokens = None
    tool_calls = request.tool_calls or 0
    cached_tokens = request.cached_input_tokens

    try:
        run = _run_chat_completion(
            api_key=request.api_key,
            timeout_seconds=request.timeout_seconds,
            model=request.model,
            system_prompt=request.system_prompt,
            user_prompt=request.user_prompt,
            temperature=request.temperature,
            seed=request.seed,
            reasoning_effort=request.reasoning_effort,
            max_output_tokens=request.max_output_tokens,
            response_format={"type": "json_object"},
        )
        payload = run.payload
        request_id = run.request_id
        prompt_tokens = run.prompt_tokens
        completion_tokens = run.completion_tokens
        total_tokens = run.total_tokens
    except OPENAI_REQUEST_EXCEPTIONS as exc:
        code, message, retryable = _classify_openai_request_error(
            exc,
            default_code="openai_request_failed",
            default_message="OpenAI request failed",
        )
        record_failed_provider_call(
            ctx=ctx,
            step_name="openai_analyze",
            model=request.model,
            source_request=request,
            provider_timing=provider_timing_from_exception(exc),
            error_code=code,
            retryable=retryable,
        )
        raise AppError(
            code=code,
            message=message,
            cause=exc,
            retryable=retryable,
            context={
                "model": request.model,
                "provider_error_type": type(exc).__name__,
            },
        ) from exc

    accounting = _record_usage_accounting(
        ctx=ctx,
        step_name="openai_analyze",
        model=request.model,
        input_tokens=prompt_tokens,
        output_tokens=completion_tokens,
        total_tokens=total_tokens,
        cached_input_tokens=int(cached_tokens) if cached_tokens is not None else None,
        reasoning_tokens=run.reasoning_tokens,
        tool_calls=tool_calls,
        cost_ledger_path=request.cost_ledger_path,
        cost_daily_path=request.cost_daily_path,
        model_pricing=request.model_pricing,
        request_id=request_id,
        source_request=request,
        provider_timing=run.provider_timing,
        parse_status="not_validated",
        schema_validation_status="not_validated",
    )
    payload_text = payload if isinstance(payload, str) else ""
    if not payload_text:
        _finalize_usage_accounting(
            accounting=accounting,
            ctx=ctx,
            parse_status="invalid",
            schema_validation_status="not_validated",
            error_stage="output_validation",
            error_code="openai_response_empty",
        )
        raise AppError(
            code="openai_response_empty",
            message="OpenAI response payload is empty",
            retryable=False,
            context={"model": request.model},
        )

    try:
        data = json.loads(payload_text)
        _validate_payload(data)
    except json.JSONDecodeError as exc:
        _finalize_usage_accounting(
            accounting=accounting,
            ctx=ctx,
            parse_status="invalid",
            schema_validation_status="not_validated",
            error_stage="output_validation",
            error_code="openai_response_invalid_json",
        )
        raise AppError(
            code="openai_response_invalid_json",
            message="OpenAI response JSON parsing failed",
            cause=exc,
            retryable=False,
            context={"model": request.model},
        ) from exc
    except ValueError as exc:
        _finalize_usage_accounting(
            accounting=accounting,
            ctx=ctx,
            parse_status="valid",
            schema_validation_status="invalid",
            error_stage="output_validation",
            error_code="openai_response_validation_failed",
        )
        raise AppError(
            code="openai_response_validation_failed",
            message=str(exc),
            cause=exc,
            retryable=False,
            context={"model": request.model},
        ) from exc

    _finalize_usage_accounting(
        accounting=accounting,
        ctx=ctx,
        parse_status="valid",
        schema_validation_status="valid",
    )

    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_analyze_complete",
            module=logger.name,
            fields={
                "request_id": request_id or "",
                "prompt_system_sha256": request.prompt_system_sha256,
                "prompt_user_sha256": request.prompt_user_sha256,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
            },
        )
    )

    quote = Quote(
        text=data.get("quote", {}).get("text", ""),
        author=data.get("quote", {}).get("author", "Unknown"),
    )
    figure = Figure(
        title=data.get("figure", {}).get("title", ""),
        evidence=data.get("figure", {}).get("evidence", ""),
    )
    title = (data.get("title") or "").strip()
    publisher = data.get("publisher", "") or ""
    region = data.get("region", "") or ""
    time_period = data.get("time_period", "") or ""
    raw_taxonomy = data.get("taxonomy") or []
    taxonomy = []
    if isinstance(raw_taxonomy, list):
        taxonomy = [str(item).strip() for item in raw_taxonomy if str(item).strip()]
    insights = data.get("insights", [])
    if len(insights) < 5:
        insights = insights + [""] * (5 - len(insights))
    insights = insights[:5]

    result = ReportPayload(
        tldr=data.get("tldr", ""),
        title=title,
        insights=insights,
        quote=quote,
        figure=figure,
        publisher=publisher,
        taxonomy=taxonomy,
        region=region,
        time_period=time_period,
        commentary=data.get("commentary", ""),
        source=data.get("source", ""),
    )

    return OpenAIAnalyzeResponse(
        schema_version="1.0",
        payload=result,
        prompt_system_sha256=request.prompt_system_sha256,
        prompt_user_sha256=request.prompt_user_sha256,
        model=request.model,
        temperature=request.temperature,
        raw_content=payload_text,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        request_id=str(request_id) if request_id else None,
    )


def openai_chat_json(
    request: OpenAIJSONPromptRequest, ctx: RunContext
) -> OpenAIResponseResult:
    request, _compaction_result = compact_prompt_request_if_needed(
        request=request,
        ctx=ctx,
        operation="openai_chat_json",
        logger=logger,
    )
    response_format = _response_format_for_request(request)
    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_chat_json_start",
            module=logger.name,
            fields={
                "model": request.model,
                "temperature": request.temperature,
                "seed": request.seed,
                "max_output_tokens": request.max_output_tokens,
                "timeout_seconds": request.timeout_seconds,
            },
        )
    )
    cache_spec = _semantic_response_cache_spec(
        request,
        operation="openai_chat_json",
        params={
            "model": request.model,
            "temperature": request.temperature,
            "seed": request.seed,
            "max_output_tokens": request.max_output_tokens,
            "response_format": str(response_format.get("type") or "json_object"),
            "structured_output_schema_identity": (
                request.structured_output_schema_identity
            ),
        },
    )
    if cache_spec is not None:
        cached_payload = _read_semantic_response_cache(cache_spec, ctx)
        if cached_payload is not None:
            return _openai_response_result_from_cache(cached_payload)
    enforce_daily_spend_guardrail(request, ctx, operation="openai_chat_json")
    metadata = _OpenAIResponseMetadata(
        text="",
        request_id=None,
        input_tokens=None,
        output_tokens=None,
        tool_calls=0,
        total_tokens=None,
        cached_input_tokens=None,
        parsed_json=None,
        parse_strategy="empty",
    )

    try:
        run = _run_chat_completion(
            api_key=request.api_key,
            timeout_seconds=request.timeout_seconds,
            model=request.model,
            system_prompt=request.system_prompt,
            user_prompt=request.user_prompt,
            temperature=request.temperature,
            seed=request.seed,
            reasoning_effort=request.reasoning_effort,
            max_output_tokens=request.max_output_tokens,
            response_format=response_format,
        )
        metadata = _adapt_chat_completion_metadata(run)
    except OPENAI_REQUEST_EXCEPTIONS as exc:
        code, message, retryable = _classify_openai_request_error(
            exc,
            default_code="openai_chat_failed",
            default_message="OpenAI chat request failed",
        )
        record_failed_provider_call(
            ctx=ctx,
            step_name="openai_chat_json",
            model=request.model,
            source_request=request,
            provider_timing=provider_timing_from_exception(exc),
            error_code=code,
            retryable=retryable,
        )
        raise AppError(
            code=code,
            message=message,
            cause=exc,
            retryable=retryable,
            context={
                "model": request.model,
                "provider_error_type": type(exc).__name__,
                "http_status": _openai_error_status_code(exc),
            },
        ) from exc

    accounting = _record_usage_accounting(
        ctx=ctx,
        step_name="openai_chat_json",
        model=request.model,
        input_tokens=metadata.input_tokens,
        output_tokens=metadata.output_tokens,
        total_tokens=metadata.total_tokens,
        cached_input_tokens=metadata.cached_input_tokens,
        reasoning_tokens=metadata.reasoning_tokens,
        tool_calls=metadata.tool_calls,
        cost_ledger_path=request.cost_ledger_path,
        cost_daily_path=request.cost_daily_path,
        model_pricing=request.model_pricing,
        request_id=metadata.request_id,
        source_request=request,
        provider_timing=getattr(run, "provider_timing", None),
        parse_status="valid" if metadata.parsed_json is not None else "invalid",
        schema_validation_status="not_applicable",
    )
    _finalize_usage_accounting(
        accounting=accounting,
        ctx=ctx,
        parse_status="valid" if metadata.parsed_json is not None else "invalid",
        schema_validation_status="not_applicable",
    )

    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_chat_json_complete",
            module=logger.name,
            fields={
                "model": request.model,
                "request_id": metadata.request_id or "",
                "prompt_tokens": metadata.input_tokens,
                "completion_tokens": metadata.output_tokens,
                "total_tokens": metadata.total_tokens,
                "parsed_json": metadata.parsed_json is not None,
                "finish_reason": metadata.finish_reason,
                "provider_status": metadata.provider_status,
                "incomplete_reason": metadata.incomplete_reason,
                "refusal_present": bool(metadata.refusal),
            },
        )
    )

    result = OpenAIResponseResult(
        schema_version="1.0",
        text=metadata.text,
        parsed_json=metadata.parsed_json,
        input_tokens=metadata.input_tokens,
        output_tokens=metadata.output_tokens,
        tool_calls=metadata.tool_calls,
        model=request.model,
        total_tokens=metadata.total_tokens,
        request_id=metadata.request_id,
        finish_reason=metadata.finish_reason,
        refusal=metadata.refusal,
        provider_status=metadata.provider_status,
        incomplete_reason=metadata.incomplete_reason,
    )
    try:
        audit_record = build_model_call_audit_record(
            operation="openai_chat_json",
            scope="direct-openai-chat-json",
            request=request,
            response=result,
        )
        logger.info(
            log_event(
                ctx,
                role="service",
                event="llm_model_call_audit",
                module=logger.name,
                fields=audit_record_fields(audit_record),
            )
        )
    except Exception as exc:
        logger.info(
            log_event(
                ctx,
                role="service",
                event="llm_model_call_audit_failed",
                module=logger.name,
                fields={
                    "operation": "openai_chat_json",
                    "scope": "direct-openai-chat-json",
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
            )
        )
    _write_semantic_response_cache(cache_spec, ctx, response_payload=asdict(result))
    return result


def openai_chat_json_with_images(
    request: OpenAIJSONImagePromptRequest, ctx: RunContext
) -> OpenAIResponseResult:
    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_chat_json_with_images_start",
            module=logger.name,
            fields={
                "model": request.model,
                "temperature": request.temperature,
                "seed": request.seed,
                "timeout_seconds": request.timeout_seconds,
                "image_count": len(request.image_paths or []),
                "pdf_context_present": bool(request.pdf_context_path),
            },
        )
    )
    if not request.image_paths:
        raise AppError(
            code="openai_images_missing",
            message="openai_chat_json_with_images requires at least one image path",
            retryable=False,
        )
    cache_spec = _semantic_response_cache_spec(
        request,
        operation="openai_chat_json_with_images",
        params={
            "model": request.model,
            "temperature": request.temperature,
            "seed": request.seed,
            "max_output_tokens": request.max_output_tokens,
            "response_format": "json_object",
        },
        context={
            "image_fingerprints": [
                _file_fingerprint(path, content_hash=True)
                for path in (request.image_paths or [])
            ],
            **(
                {
                    "pdf_fingerprint": _file_fingerprint(
                        request.pdf_context_path, content_hash=True
                    )
                }
                if request.pdf_context_path
                else {}
            ),
        },
    )
    if cache_spec is not None:
        cached_payload = _read_semantic_response_cache(cache_spec, ctx)
        if cached_payload is not None:
            return _openai_response_result_from_cache(cached_payload)
    enforce_daily_spend_guardrail(
        request, ctx, operation="openai_chat_json_with_images"
    )
    image_urls = [_image_path_to_data_url(path) for path in request.image_paths]
    try:
        client = _build_openai_client(
            api_key=request.api_key,
            timeout_seconds=request.timeout_seconds,
            operation="chat_json_with_images",
        )
        user_content = [{"type": "input_text", "text": request.user_prompt}]
        user_content.extend(
            {"type": "input_image", "image_url": image_url} for image_url in image_urls
        )
        if request.pdf_context_path:
            pdf_path = Path(request.pdf_context_path)
            try:
                pdf_bytes = pdf_path.read_bytes()
            except OSError as exc:
                raise AppError(
                    code="openai_pdf_context_read_failed",
                    message="Unable to read PDF context for visual request",
                    cause=exc,
                    retryable=False,
                ) from exc
            user_content.append(
                {
                    "type": "input_file",
                    "filename": pdf_path.name,
                    "file_data": _bytes_to_data_url(pdf_bytes, mime="application/pdf"),
                }
            )
        payload_args: dict[str, Any] = {
            "model": request.model,
            "input": [
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": request.system_prompt}],
                },
                {"role": "user", "content": user_content},
            ],
            "text": {"format": {"type": "json_object"}},
        }
        if request.reasoning_effort:
            payload_args["reasoning"] = {"effort": request.reasoning_effort}
        known_unsupported = _known_unsupported_responses_params(
            request.model, request.reasoning_effort
        )
        skipped_params: set[str] = set()
        if request.temperature is not None:
            if "temperature" in known_unsupported:
                skipped_params.add("temperature")
            else:
                payload_args["temperature"] = request.temperature
        if request.seed is not None:
            if "seed" in known_unsupported:
                skipped_params.add("seed")
            else:
                payload_args["seed"] = request.seed
        if request.max_output_tokens is not None:
            payload_args["max_output_tokens"] = request.max_output_tokens
        if skipped_params:
            logger.info(
                log_event(
                    ctx,
                    role="service",
                    event="openai_chat_json_with_images_skip_known_unsupported_params",
                    module=logger.name,
                    fields={
                        "model": request.model,
                        "skipped_params": sorted(skipped_params),
                    },
                )
            )
        resp, provider_timing = timed_provider_request(
            operation="responses.create",
            call=lambda: client.responses.create(**payload_args),
        )
    except AppError:
        raise
    except OPENAI_REQUEST_EXCEPTIONS as exc:
        code, message, retryable = _classify_openai_request_error(
            exc,
            default_code="openai_chat_images_failed",
            default_message="OpenAI JSON+images request failed",
        )
        record_failed_provider_call(
            ctx=ctx,
            step_name="openai_chat_json_with_images",
            model=request.model,
            source_request=request,
            provider_timing=provider_timing_from_exception(exc),
            error_code=code,
            retryable=retryable,
        )
        logger.info(
            log_event(
                ctx,
                role="service",
                event="openai_chat_json_with_images_error",
                module=logger.name,
                fields={
                    "model": request.model,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                },
            )
        )
        raise AppError(
            code=code,
            message=message,
            cause=exc,
            retryable=retryable,
            context={
                "model": request.model,
                "provider_error_type": type(exc).__name__,
            },
        ) from exc

    metadata = _adapt_responses_metadata(
        resp,
        recover_json_object=True,
        require_completed=True,
    )
    accounting = _record_usage_accounting(
        ctx=ctx,
        step_name="openai_chat_json_with_images",
        model=request.model,
        input_tokens=metadata.input_tokens,
        output_tokens=metadata.output_tokens,
        total_tokens=metadata.total_tokens,
        reasoning_tokens=metadata.reasoning_tokens,
        tool_calls=metadata.tool_calls,
        cost_ledger_path=request.cost_ledger_path,
        cost_daily_path=request.cost_daily_path,
        model_pricing=request.model_pricing,
        request_id=metadata.request_id,
        source_request=request,
        provider_timing=provider_timing,
        parse_status="valid" if metadata.parsed_json is not None else "invalid",
        schema_validation_status="not_applicable",
    )
    _finalize_usage_accounting(
        accounting=accounting,
        ctx=ctx,
        parse_status="valid" if metadata.parsed_json is not None else "invalid",
        schema_validation_status="not_applicable",
    )
    logger.info(
        log_event(
            ctx,
            role="service",
            event="openai_chat_json_with_images_complete",
            module=logger.name,
            fields={
                "model": request.model,
                "request_id": metadata.request_id or "",
                "image_count": len(request.image_paths or []),
                "input_tokens": metadata.input_tokens,
                "output_tokens": metadata.output_tokens,
                "tool_calls": metadata.tool_calls,
                "parsed_json": metadata.parsed_json is not None,
                "provider_status": metadata.provider_status,
                "incomplete_reason": metadata.incomplete_reason,
            },
        )
    )
    result = OpenAIResponseResult(
        schema_version="1.0",
        text=metadata.text,
        parsed_json=metadata.parsed_json,
        input_tokens=metadata.input_tokens,
        output_tokens=metadata.output_tokens,
        tool_calls=metadata.tool_calls,
        model=request.model,
        total_tokens=metadata.total_tokens,
        request_id=metadata.request_id,
        finish_reason=metadata.finish_reason,
        refusal=metadata.refusal,
        provider_status=metadata.provider_status,
        incomplete_reason=metadata.incomplete_reason,
    )
    _write_semantic_response_cache(
        cache_spec,
        ctx,
        response_payload=asdict(result),
    )
    return result


__all__ = [name for name in globals() if not name.startswith("__")]
