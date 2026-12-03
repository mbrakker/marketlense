"""Shared, bounded recovery for report model JSON artifacts.

Raw provider responses are deliberately retained only in local variables while
the one model repair is prepared.  Audit events carry metadata and hashes via
the normal bounded logger, never report text or rendered prompts.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from hashlib import sha256
from typing import Any

from src.contracts.openai import OpenAIResponseResult
from src.contracts.run_context import RunContext
from src.contracts.structured_output import (
    StructuredOutputExecutionRequest,
    StructuredOutputExecutionResult,
)
from src.utils.costing import estimate_cost_usd
from src.utils.errors import SAFE_ERROR_CONTEXT_TOKEN_CHARS, AppError
from src.utils.json_recovery import parse_json_from_text, repair_json_once
from src.utils.logging import log_event
from src.utils.structured_output import StructuredOutputFailure

logger = logging.getLogger("market_lense.structured_output_service")

StructuredOutputCall = Callable[[str, str, str], OpenAIResponseResult]
PayloadNormalizer = Callable[[Any], Any]
PayloadValidator = Callable[[Any], object | None]
SubstantiveCheck = Callable[[Any], bool]
FormalAbstentionCheck = Callable[[Any], bool]

_NON_RECOVERABLE_PROVIDER_ERRORS = frozenset(
    {"provider_refusal", "provider_incomplete"}
)
_SKIP_DETERMINISTIC_REPAIR_ERRORS = frozenset(
    {"output_truncated", "provider_incomplete"}
)


def execute_structured_output(
    request: StructuredOutputExecutionRequest,
    ctx: RunContext,
    *,
    call_model: StructuredOutputCall,
    normalize_payload: PayloadNormalizer,
    validate_payload: PayloadValidator,
    is_substantive: SubstantiveCheck,
    model_pricing: dict[str, dict],
    is_formal_abstention: FormalAbstentionCheck | None = None,
) -> StructuredOutputExecutionResult:
    """Execute the single required recovery sequence for one JSON artifact."""

    if request.allow_abstention and is_formal_abstention is None:
        raise AppError(
            code="structured_output_abstention_contract_missing",
            message="An abstainable output needs an explicit downstream contract check",
            retryable=False,
            context={"artifact_family": request.artifact_family},
        )

    attempt_diagnostics: list[dict[str, Any]] = []
    primary = _call_model(
        request=request,
        ctx=ctx,
        call_model=call_model,
        mode="primary",
        original_response="",
        schema_errors="",
        attempt=0,
        model_pricing=model_pricing,
        repair_responses=(),
        recovery_started_at=None,
    )
    initial = _evaluate_response(
        response=primary,
        normalize_payload=normalize_payload,
        validate_payload=validate_payload,
        is_substantive=is_substantive,
        allow_abstention=request.allow_abstention,
        is_formal_abstention=is_formal_abstention,
    )
    attempt_diagnostics.append(
        _attempt_diagnostic(
            mode="primary",
            attempt=0,
            response=primary,
            evaluation=initial,
        )
    )
    if initial.payload is not None:
        disposition = initial.disposition or "generated"
        _record_attempt(
            request,
            ctx,
            response=primary,
            attempt=0,
            error_class="",
            disposition=disposition,
            model_pricing=model_pricing,
            diagnostics=initial.bounded_context,
        )
        result = _result(initial.payload, disposition, 1, response=primary)
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(),
            elapsed_repair_ms=0.0,
            model_pricing=model_pricing,
        )
        return result

    if initial.error_class in _NON_RECOVERABLE_PROVIDER_ERRORS:
        _record_attempt(
            request,
            ctx,
            response=primary,
            attempt=0,
            error_class=initial.error_class,
            disposition="terminal_failure",
            model_pricing=model_pricing,
            diagnostics=initial.bounded_context,
        )
        result = _result(
            None,
            "provider_error",
            1,
            initial.error_class,
            primary,
        )
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(),
            elapsed_repair_ms=0.0,
            terminal="failure",
            original_error_class=initial.error_class,
            model_pricing=model_pricing,
        )
        failure_context = dict(initial.bounded_context)
        failure_context["attempt_diagnostics"] = attempt_diagnostics[:3]
        raise StructuredOutputFailure(
            code=request.terminal_failure_code,
            failure_context=failure_context,
            message=(
                f"{request.artifact_family} received a non-recoverable provider "
                "completion state"
            ),
            artifact_family=request.artifact_family,
            response_text="",
            schema_errors=initial.error_detail,
            repair_attempt=0,
            error_class=initial.error_class,
        )

    recovery_started = time.perf_counter()
    _record_attempt(
        request,
        ctx,
        response=primary,
        attempt=0,
        error_class=initial.error_class,
        disposition="recovery_started",
        model_pricing=model_pricing,
        diagnostics=initial.bounded_context,
    )
    if initial.error_class in _SKIP_DETERMINISTIC_REPAIR_ERRORS:
        deterministic = _Evaluation(
            None,
            initial.error_class,
            "",
            context=initial.bounded_context,
        )
    else:
        deterministic = _evaluate_deterministic_repair(
            response=primary,
            normalize_payload=normalize_payload,
            validate_payload=validate_payload,
            is_substantive=is_substantive,
            allow_abstention=request.allow_abstention,
            is_formal_abstention=is_formal_abstention,
        )
    if deterministic.payload is not None:
        _record_attempt(
            request,
            ctx,
            response=primary,
            attempt=0,
            error_class=initial.error_class,
            disposition="deterministic_repair",
            model_pricing=model_pricing,
            diagnostics=deterministic.bounded_context,
        )
        result = _result(
            deterministic.payload,
            "deterministic_repair",
            1,
            initial.error_class,
            primary,
        )
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(),
            elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
            model_pricing=model_pricing,
        )
        return result
    _record_attempt(
        request,
        ctx,
        response=primary,
        attempt=0,
        error_class=deterministic.error_class,
        disposition=(
            "deterministic_repair_skipped"
            if initial.error_class in _SKIP_DETERMINISTIC_REPAIR_ERRORS
            else "deterministic_repair_failed"
        ),
        model_pricing=model_pricing,
        diagnostics=deterministic.bounded_context,
    )

    if not request.allow_model_recovery:
        final_error = deterministic.error_class or initial.error_class
        failure_context = _merge_bounded_app_error_contexts(
            initial.bounded_context,
            deterministic.bounded_context,
        )
        if initial.error_class and initial.error_class != final_error:
            failure_context["original_error_class"] = initial.error_class
        failure_context["attempt_diagnostics"] = attempt_diagnostics[:3]
        _record_outcome(
            request,
            ctx,
            result=_result(None, "recovery_disabled", 1, final_error, primary),
            repair_responses=(),
            elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
            terminal="failure",
            model_pricing=model_pricing,
        )
        raise StructuredOutputFailure(
            code=request.terminal_failure_code,
            failure_context=failure_context,
            message=(
                f"{request.artifact_family} did not produce a substantive "
                "schema-valid JSON artifact in its single provider call"
            ),
            artifact_family=request.artifact_family,
            response_text=str(primary.text or ""),
            schema_errors=_join_errors(
                initial.error_detail, deterministic.error_detail
            ),
            repair_attempt=0,
            error_class=final_error,
        )

    original_response = str(primary.text or "")
    exact_errors = _join_errors(initial.error_detail, deterministic.error_detail)
    repaired = _call_model(
        request=request,
        ctx=ctx,
        call_model=call_model,
        mode="model_repair",
        original_response=original_response,
        schema_errors=exact_errors,
        attempt=1,
        model_pricing=model_pricing,
        repair_responses=(),
        recovery_started_at=recovery_started,
    )
    repaired_evaluation = _evaluate_response(
        response=repaired,
        normalize_payload=normalize_payload,
        validate_payload=validate_payload,
        is_substantive=is_substantive,
        allow_abstention=request.allow_abstention,
        is_formal_abstention=is_formal_abstention,
    )
    attempt_diagnostics.append(
        _attempt_diagnostic(
            mode="model_repair",
            attempt=1,
            response=repaired,
            evaluation=repaired_evaluation,
        )
    )
    if repaired_evaluation.error_class in _NON_RECOVERABLE_PROVIDER_ERRORS:
        _record_attempt(
            request,
            ctx,
            response=repaired,
            attempt=1,
            error_class=repaired_evaluation.error_class,
            disposition="terminal_failure",
            model_pricing=model_pricing,
            diagnostics=repaired_evaluation.bounded_context,
        )
        result = _result(
            None,
            "provider_error",
            2,
            repaired_evaluation.error_class,
            repaired,
        )
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(repaired,),
            elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
            terminal="failure",
            original_error_class=initial.error_class,
            model_pricing=model_pricing,
        )
        failure_context = _merge_bounded_app_error_contexts(
            initial.bounded_context,
            repaired_evaluation.bounded_context,
        )
        failure_context["attempt_diagnostics"] = attempt_diagnostics[:3]
        raise StructuredOutputFailure(
            code=request.terminal_failure_code,
            failure_context=failure_context,
            message=(
                f"{request.artifact_family} received a non-recoverable provider "
                "completion state during recovery"
            ),
            artifact_family=request.artifact_family,
            response_text="",
            schema_errors=_join_errors(exact_errors, repaired_evaluation.error_detail),
            repair_attempt=1,
            error_class=repaired_evaluation.error_class,
        )
    if repaired_evaluation.payload is not None:
        disposition = repaired_evaluation.disposition or "model_repair"
        _record_attempt(
            request,
            ctx,
            response=repaired,
            attempt=1,
            error_class=initial.error_class,
            disposition=disposition,
            model_pricing=model_pricing,
            diagnostics=repaired_evaluation.bounded_context,
        )
        result = _result(
            repaired_evaluation.payload,
            disposition,
            2,
            initial.error_class,
            repaired,
        )
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(repaired,),
            elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
            model_pricing=model_pricing,
        )
        return result
    _record_attempt(
        request,
        ctx,
        response=repaired,
        attempt=1,
        error_class=repaired_evaluation.error_class,
        disposition="model_repair_failed",
        model_pricing=model_pricing,
        diagnostics=repaired_evaluation.bounded_context,
    )

    repair_text = str(repaired.text or "")
    reuse_primary = not repair_text.strip()
    regenerated = _call_model(
        request=request,
        ctx=ctx,
        call_model=call_model,
        mode="regeneration",
        original_response=original_response if reuse_primary else repair_text,
        schema_errors=(
            _join_errors(exact_errors, repaired_evaluation.error_detail)
            if reuse_primary
            or (
                request.artifact_family == "public_editorial_quality"
                and initial.error_class
                == "public_editorial_quality_obligation_review_support_mismatch"
            )
            else repaired_evaluation.error_detail
        ),
        attempt=2,
        model_pricing=model_pricing,
        repair_responses=(repaired,),
        recovery_started_at=recovery_started,
    )
    regenerated_evaluation = _evaluate_response(
        response=regenerated,
        normalize_payload=normalize_payload,
        validate_payload=validate_payload,
        is_substantive=is_substantive,
        allow_abstention=request.allow_abstention,
        is_formal_abstention=is_formal_abstention,
    )
    attempt_diagnostics.append(
        _attempt_diagnostic(
            mode="regeneration",
            attempt=2,
            response=regenerated,
            evaluation=regenerated_evaluation,
        )
    )
    if regenerated_evaluation.payload is not None:
        disposition = regenerated_evaluation.disposition or "regeneration"
        _record_attempt(
            request,
            ctx,
            response=regenerated,
            attempt=2,
            error_class=repaired_evaluation.error_class,
            disposition=disposition,
            model_pricing=model_pricing,
            diagnostics=regenerated_evaluation.bounded_context,
        )
        result = _result(
            regenerated_evaluation.payload,
            disposition,
            3,
            repaired_evaluation.error_class,
            regenerated,
        )
        _record_outcome(
            request,
            ctx,
            result=result,
            repair_responses=(repaired, regenerated),
            elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
            model_pricing=model_pricing,
        )
        return result
    final_error = regenerated_evaluation.error_class or repaired_evaluation.error_class
    _record_attempt(
        request,
        ctx,
        response=regenerated,
        attempt=2,
        error_class=final_error,
        disposition="recovery_exhausted",
        model_pricing=model_pricing,
        diagnostics=regenerated_evaluation.bounded_context,
    )
    _record_outcome(
        request,
        ctx,
        result=_result(
            None,
            "recovery_exhausted",
            3,
            final_error,
            regenerated,
        ),
        repair_responses=(repaired, regenerated),
        elapsed_repair_ms=(time.perf_counter() - recovery_started) * 1000,
        terminal="failure",
        original_error_class=initial.error_class,
        model_pricing=model_pricing,
    )
    failure_context = _merge_bounded_app_error_contexts(
        initial.bounded_context,
        repaired_evaluation.bounded_context,
        regenerated_evaluation.bounded_context,
    )
    if initial.error_class:
        failure_context["original_error_class"] = initial.error_class
    failure_context["attempt_diagnostics"] = attempt_diagnostics[:3]
    raise StructuredOutputFailure(
        code=request.terminal_failure_code,
        failure_context=failure_context,
        message=(
            f"{request.artifact_family} did not produce a substantive "
            "schema-valid JSON artifact"
        ),
        artifact_family=request.artifact_family,
        response_text=str(regenerated.text or original_response),
        schema_errors=_join_errors(exact_errors, regenerated_evaluation.error_detail),
        repair_attempt=2,
        error_class=final_error,
    )


class _Evaluation:
    def __init__(
        self,
        payload: Any | None,
        error_class: str = "",
        error_detail: str = "",
        disposition: str = "",
        context: dict[str, Any] | None = None,
        parse_status: str = "",
    ) -> None:
        self.payload = payload
        self.error_class = error_class
        self.bounded_context = context or {}
        self.error_detail = error_detail
        self.disposition = disposition
        self.parse_status = parse_status


def _evaluate_response(
    *,
    response: OpenAIResponseResult,
    normalize_payload: PayloadNormalizer,
    validate_payload: PayloadValidator,
    is_substantive: SubstantiveCheck,
    allow_abstention: bool,
    is_formal_abstention: FormalAbstentionCheck | None,
) -> _Evaluation:
    provider_status = str(response.provider_status or "").strip().lower()
    finish_reason = str(response.finish_reason or "").strip().lower()
    provider_context = _provider_response_context(response)
    if (
        response.refusal
        or provider_status == "refused"
        or finish_reason == "content_filter"
    ):
        return _Evaluation(
            None,
            "provider_refusal",
            "provider_refusal:provider refused or filtered the response",
            context=provider_context,
            parse_status="not_attempted",
        )
    if (
        provider_status == "incomplete"
        and str(response.incomplete_reason or "").strip().lower()
        in {"length", "max_output_tokens"}
    ) or finish_reason in {"length", "max_output_tokens"}:
        return _Evaluation(
            None,
            "output_truncated",
            "output_truncated:provider output reached its completion limit",
            context=provider_context,
            parse_status="not_attempted",
        )
    if provider_status not in {"", "completed"}:
        return _Evaluation(
            None,
            "provider_incomplete",
            f"provider_incomplete:provider status {provider_status}",
            context=provider_context,
            parse_status="not_attempted",
        )
    raw = str(response.text or "")
    parsed: Any = response.parsed_json
    parse_strategy = "provider_parsed"
    if parsed is None:
        parsed, parse_strategy = parse_json_from_text(raw, accepted_types=(dict, list))
    if parsed is None:
        error = "empty_response" if not raw.strip() else "invalid_json"
        return _Evaluation(
            None,
            error,
            f"{error}:{parse_strategy}",
            context=provider_context,
            parse_status="empty" if error == "empty_response" else "invalid",
        )
    evaluation = _normalize_validate(
        parsed,
        normalize_payload,
        validate_payload,
        is_substantive,
        allow_abstention,
        is_formal_abstention,
    )
    if provider_context:
        evaluation.bounded_context = {
            **provider_context,
            **evaluation.bounded_context,
        }
    evaluation.parse_status = "valid"
    return evaluation


def _evaluate_deterministic_repair(
    *,
    response: OpenAIResponseResult,
    normalize_payload: PayloadNormalizer,
    validate_payload: PayloadValidator,
    is_substantive: SubstantiveCheck,
    allow_abstention: bool,
    is_formal_abstention: FormalAbstentionCheck | None,
) -> _Evaluation:
    repaired_text, strategy = repair_json_once(str(response.text or ""))
    parsed, parse_strategy = parse_json_from_text(
        repaired_text, accepted_types=(dict, list)
    )
    if parsed is None:
        return _Evaluation(
            None,
            "deterministic_repair_invalid",
            f"{strategy}:{parse_strategy}",
            parse_status="invalid",
        )
    evaluation = _normalize_validate(
        parsed,
        normalize_payload,
        validate_payload,
        is_substantive,
        allow_abstention,
        is_formal_abstention,
    )
    evaluation.parse_status = "valid"
    return evaluation


def _normalize_validate(
    payload: Any,
    normalize_payload: PayloadNormalizer,
    validate_payload: PayloadValidator,
    is_substantive: SubstantiveCheck,
    allow_abstention: bool,
    is_formal_abstention: FormalAbstentionCheck | None,
) -> _Evaluation:
    normalized: Any = payload
    try:
        normalized = normalize_payload(payload)
        validate_payload(normalized)
    except AppError as exc:
        context = _bounded_app_error_context(exc)
        if exc.code == "artifact_final_insight_coverage_invalid":
            context["failure_message_sha256"] = sha256(
                exc.message.encode("utf-8")
            ).hexdigest()
        structure = _bounded_payload_structure(normalized)
        if structure:
            context["artifact_response_structure"] = structure
        return _Evaluation(
            None,
            exc.code,
            _app_error_feedback(exc),
            context=context,
        )
    except (TypeError, ValueError, KeyError) as exc:
        return _Evaluation(
            None, "schema_normalization_failed", f"schema_normalization_failed:{exc}"
        )
    if allow_abstention and is_formal_abstention is not None:
        try:
            if is_formal_abstention(normalized):
                return _Evaluation(
                    normalized,
                    disposition="abstained",
                    context=_payload_context(normalized),
                )
        except (TypeError, ValueError, KeyError) as exc:
            return _Evaluation(
                None,
                "abstention_normalization_failed",
                f"abstention_normalization_failed:{exc}",
            )
    if not is_substantive(normalized):
        return _Evaluation(
            None,
            "structured_output_empty",
            "structured_output_empty:normalized output is empty",
            context=_payload_context(normalized),
        )
    return _Evaluation(normalized, context=_payload_context(normalized))


def _call_model(
    *,
    request: StructuredOutputExecutionRequest,
    ctx: RunContext,
    call_model: StructuredOutputCall,
    mode: str,
    original_response: str,
    schema_errors: str,
    attempt: int,
    model_pricing: dict[str, dict],
    repair_responses: tuple[OpenAIResponseResult, ...] = (),
    recovery_started_at: float | None,
) -> OpenAIResponseResult:
    try:
        return call_model(mode, original_response, schema_errors)
    except AppError as exc:
        failed_response = OpenAIResponseResult(
            schema_version="1.0", text="", model=request.model
        )
        _record_attempt(
            request,
            ctx,
            response=failed_response,
            attempt=attempt,
            error_class=exc.code,
            disposition="provider_error",
            model_pricing=model_pricing,
        )
        _record_outcome(
            request,
            ctx,
            result=_result(
                None, "provider_error", attempt + 1, exc.code, failed_response
            ),
            repair_responses=repair_responses,
            elapsed_repair_ms=(
                (time.perf_counter() - recovery_started_at) * 1000
                if recovery_started_at is not None
                else 0.0
            ),
            terminal="failure",
            model_pricing=model_pricing,
        )
        raise


def _record_attempt(
    request: StructuredOutputExecutionRequest,
    ctx: RunContext,
    *,
    response: OpenAIResponseResult,
    attempt: int,
    error_class: str,
    disposition: str,
    model_pricing: dict[str, dict],
    diagnostics: dict[str, Any] | None = None,
) -> None:
    model = str(response.model or "")
    input_tokens = int(response.input_tokens or 0)
    output_tokens = int(response.output_tokens or 0)
    tool_calls = int(response.tool_calls or 0)
    total_tokens = int(response.total_tokens or input_tokens + output_tokens)
    cost_usd = estimate_cost_usd(
        model, input_tokens, output_tokens, tool_calls, model_pricing
    )
    structure = _bounded_structure_value(
        diagnostics.get("artifact_response_structure")
        if isinstance(diagnostics, dict)
        else None
    )
    diagnostic_fields = {
        **_provider_response_context(response),
        **(structure or {}),
    }
    logger.info(
        log_event(
            ctx,
            role="service",
            event="structured_output_attempt",
            module=logger.name,
            fields={
                "report_id": request.report_id,
                "artifact_family": request.artifact_family,
                "attempt": attempt,
                "error_class": error_class,
                "provider": request.provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "tokens": total_tokens,
                "total_tokens": total_tokens,
                "cost": cost_usd,
                "cost_usd": cost_usd,
                "final_disposition": disposition,
                "request_id": str(response.request_id or ""),
                **diagnostic_fields,
            },
        )
    )


def _record_outcome(
    request: StructuredOutputExecutionRequest,
    ctx: RunContext,
    *,
    result: StructuredOutputExecutionResult,
    repair_responses: tuple[OpenAIResponseResult, ...],
    elapsed_repair_ms: float,
    model_pricing: dict[str, dict],
    terminal: str = "success",
    original_error_class: str = "",
) -> None:
    """Retain one bounded, output-level outcome beside attempt-level telemetry."""

    repair_input_tokens = sum(
        int(response.input_tokens or 0) for response in repair_responses
    )
    repair_output_tokens = sum(
        int(response.output_tokens or 0) for response in repair_responses
    )
    repair_cost_usd = sum(
        estimate_cost_usd(
            str(response.model or ""),
            int(response.input_tokens or 0),
            int(response.output_tokens or 0),
            int(response.tool_calls or 0),
            model_pricing,
        )
        for response in repair_responses
    )
    repair_strategy = {
        "generated": "first_pass",
        "abstained": "first_pass",
        "deterministic_repair": "deterministic_repair",
        "model_repair": "model_repair",
        "regeneration": "regeneration",
        "recovery_exhausted": "retry_exhaustion",
    }.get(result.disposition, result.disposition)
    first_pass_valid = repair_strategy == "first_pass"
    deterministic_repair_attempted = repair_strategy != "first_pass" and (
        repair_strategy != "provider_error" or result.attempts > 1
    )
    deterministic_repair_succeeded = repair_strategy == "deterministic_repair"
    model_repair_attempted = result.attempts > 1
    model_repair_succeeded = repair_strategy == "model_repair"
    retry_exhausted = repair_strategy == "retry_exhaustion"
    model = str(result.model or request.model)
    fields = {
        "outcome_schema_version": "1.0",
        "outcome_id": _outcome_id(request, ctx),
        "workflow": request.workflow,
        "artifact_family": request.artifact_family,
        "prompt_namespace": request.prompt_family or request.artifact_family,
        "schema_name": request.schema_name,
        "schema_root_key": request.schema_root_key,
        "provider": request.provider,
        "model": model,
        "provider_model": f"{request.provider}:{model}",
        "failure_reason": result.error_class,
        "repair_strategy": repair_strategy,
        "first_pass_valid": first_pass_valid,
        "deterministic_repair_attempted": deterministic_repair_attempted,
        "deterministic_repair_succeeded": deterministic_repair_succeeded,
        "model_repair_attempted": model_repair_attempted,
        "model_repair_succeeded": model_repair_succeeded,
        "retry_exhausted": retry_exhausted,
        "terminal_failure": terminal == "failure",
        "retry_attempt": max(0, result.attempts - 1),
        "provider_attempts": result.attempts,
        "repair_model_calls": len(repair_responses),
        "repair_input_tokens": repair_input_tokens,
        "repair_output_tokens": repair_output_tokens,
        "repair_cost_usd": repair_cost_usd,
        "elapsed_repair_ms": round(max(0.0, elapsed_repair_ms), 3),
        "terminal": terminal,
    }
    if original_error_class:
        fields["original_error_class"] = original_error_class
    logger.info(
        log_event(
            ctx,
            role="service",
            event="structured_output_recovery_outcome",
            module=logger.name,
            fields=fields,
        )
    )


def _outcome_id(request: StructuredOutputExecutionRequest, ctx: RunContext) -> str:
    return ":".join(
        (
            str(ctx.run_id),
            str(ctx.task_id),
            str(ctx.span_id),
            request.report_id,
            request.artifact_family,
            request.schema_name,
        )
    )


def _join_errors(*errors: str) -> str:
    return " | ".join(str(error).strip() for error in errors if str(error).strip())


_ACTIONABLE_CONTEXT_LIST_KEYS = (
    "missing_references",
    "missing_reference_ids",
    "missing_evidence_ids",
    "bound_evidence_ids",
    "supporting_insight_ids",
    "missing_claim_ids",
    "missing_or_ambiguous_public_item_ids",
    "item_ids",
    "invalid_insight_ids",
    "duplicate_insight_ids",
    "mismatched_primary_evidence_ids",
    "unauthorized_evidence_ids",
    "unauthorized_evidence_insight_ids",
    "expected_claim_ids",
    "expected_public_item_ids",
    "returned_check_ids",
    "returned_unsupported_item_ids",
    "duplicate_item_ids",
    "text_mismatch_ids",
    "classification_mismatch_ids",
    "incomplete_verdict_ids",
    "unknown_item_ids",
    "missing_item_ids",
    "unexpected_item_ids",
    "invalid_item_ids",
    "missing_fields",
    "missing_or_invalid_fields",
    "protected_dimensions",
    "unknown_candidate_ids",
    "unknown_evidence_ids",
    "missing_obligation_ids",
    "duplicate_obligation_ids",
    "invalid_obligation_ids",
    "duplicate_evidence_ids",
    "unbound_evidence_ids",
)
_ACTIONABLE_CONTEXT_SCALAR_KEYS = (
    "item_id",
    "dimension",
    "rule_id",
    "field",
    "category_id",
    "expected_item_count",
    "actual_item_count",
    "expected_dimension_count",
    "actual_dimension_count",
    "expected_claim_count",
    "returned_check_count",
    "expected_public_item_count",
    "returned_unsupported_count",
    "batch_index",
    "phase",
    "schema_identity",
    "prompt_content_hash",
    "execution_identity",
    "relevant_input_hash",
    "batch_input_fingerprint",
    "theme",
    "status",
    "expected_obligation_count",
    "actual_obligation_count",
)
_ARTIFACT_STRUCTURE_FIELDS = (
    "expected_root_present",
    "root_value_type",
    "raw_candidate_count",
    "normalized_candidate_count",
    "location_only_candidates_removed",
    "invalid_evidence_reference_candidates_rejected",
)


def _bounded_structure_value(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    bounded: dict[str, Any] = {}
    expected_root_present = value.get("expected_root_present")
    if isinstance(expected_root_present, bool) or expected_root_present is None:
        bounded["expected_root_present"] = expected_root_present
    root_value_type = value.get("root_value_type")
    if isinstance(root_value_type, str) and len(root_value_type) <= 64:
        bounded["root_value_type"] = root_value_type
    for field_name in _ARTIFACT_STRUCTURE_FIELDS[2:]:
        count = value.get(field_name)
        if isinstance(count, int) and not isinstance(count, bool) and count >= 0:
            bounded[field_name] = min(count, 999999)
    return bounded


def _bounded_payload_structure(payload: object) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    return _bounded_structure_value(payload.get("_artifact_response_structure"))


def _payload_context(payload: object) -> dict[str, Any]:
    structure = _bounded_payload_structure(payload)
    return {"artifact_response_structure": structure} if structure else {}


def _attempt_diagnostic(
    *,
    mode: str,
    attempt: int,
    response: OpenAIResponseResult,
    evaluation: _Evaluation,
) -> dict[str, Any]:
    diagnostic: dict[str, Any] = {
        "attempt": attempt,
        "mode": mode,
        "response_chars": min(len(str(response.text or "")), 999999),
        "error_class": evaluation.error_class,
        "parse_status": evaluation.parse_status or "not_attempted",
        "disposition": evaluation.disposition or "invalid",
    }
    diagnostic.update(_provider_response_context(response))
    failure_hash = evaluation.bounded_context.get("failure_message_sha256")
    if isinstance(failure_hash, str):
        diagnostic["failure_message_sha256"] = failure_hash
    category = evaluation.bounded_context.get("coverage_failure_category")
    if category in ("unauthorized_supporting_insights", "missing_planned_themes"):
        diagnostic["coverage_failure_category"] = category
    # Keep coverage diagnostics associated with the response that produced
    # them; the terminal context also merges phases for backward compatibility.
    for key in ("item_id", "expected_item_count", "actual_item_count"):
        value = _bounded_context_scalar(evaluation.bounded_context.get(key))
        if value is not None:
            diagnostic[key] = value
    for key in (
        "missing_item_ids",
        "unexpected_item_ids",
        "duplicate_item_ids",
        "invalid_insight_ids",
    ):
        tokens = _bounded_context_tokens(evaluation.bounded_context.get(key))
        if tokens:
            diagnostic[key] = tokens
    structure = _bounded_structure_value(
        evaluation.bounded_context.get("artifact_response_structure")
        if isinstance(evaluation.bounded_context, dict)
        else None
    )
    diagnostic.update(structure)
    if structure:
        diagnostic["artifact_response_structure"] = structure
    return diagnostic


def _provider_response_context(response: OpenAIResponseResult) -> dict[str, Any]:
    context: dict[str, Any] = {}
    for field_name in ("provider_status", "finish_reason", "incomplete_reason"):
        value = str(getattr(response, field_name, "") or "").strip()
        if value and len(value) <= 64:
            context[field_name] = value
    if str(getattr(response, "refusal", "") or "").strip():
        context["refusal_present"] = True
    return context


def _app_error_feedback(error: AppError) -> str:
    """Build the bounded schema-error string the one model repair sees."""

    detail = f"{error.code}:{error.message}"
    context = error.context if isinstance(error.context, dict) else {}
    category = context.get("coverage_failure_category")
    if (
        isinstance(category, str)
        and category
        and len(category) <= 128
        and set(category) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
    ):
        detail = f"{detail}; coverage failure category: {category}"
    if category == "entailed_protected_fact_conflict":
        for key in ("incomplete_verdict_ids", "protected_dimensions"):
            tokens = _bounded_context_tokens(context.get(key))[:6]
            if tokens:
                detail = f"{detail}; {key.replace('_', ' ')}: {', '.join(tokens)}"
    for key in _ACTIONABLE_CONTEXT_SCALAR_KEYS:
        value = _bounded_context_scalar(context.get(key))
        if value is not None:
            detail = f"{detail}; {key.replace('_', ' ')}: {value}"
    for key in _ACTIONABLE_CONTEXT_LIST_KEYS:
        value = context.get(key)
        if not isinstance(value, list):
            continue
        tokens = [
            token
            for token in (str(item or "").strip() for item in value)
            if token
            and len(token) <= 128
            and set(token) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
        ][:6]
        if tokens:
            detail = f"{detail}; {key.replace('_', ' ')}: {', '.join(tokens)}"
    return detail[:600]


def _bounded_app_error_context(error: AppError) -> dict[str, Any]:
    """Keep identifier-only inner-cause context for terminal retention."""

    context = error.context if isinstance(error.context, dict) else {}
    retained: dict[str, Any] = {}
    if error.code.startswith("schema_"):
        for source, target in (
            ("schema_path", "schema_path"),
            ("validator", "schema_validator"),
        ):
            value = _bounded_context_scalar(context.get(source))
            if isinstance(value, str):
                retained[target] = value
    assessment_category = context.get("assessment_failure_category")
    if assessment_category in (
        "unauthorized_supporting_insights",
        "missing_planned_themes",
    ):
        retained["coverage_failure_category"] = assessment_category
    for key in _ACTIONABLE_CONTEXT_SCALAR_KEYS:
        value = _bounded_context_scalar(context.get(key))
        if value is not None:
            retained[key] = value
    for key in _ACTIONABLE_CONTEXT_LIST_KEYS:
        tokens = _bounded_context_tokens(context.get(key))
        if tokens:
            retained[key] = tokens
    category = context.get("coverage_failure_category")
    if (
        isinstance(category, str)
        and category
        and len(category) <= 128
        and set(category) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
    ):
        retained["coverage_failure_category"] = category
    count = context.get("missing_claim_count")
    if isinstance(count, int) and not isinstance(count, bool) and count > 0:
        retained["missing_claim_count"] = min(count, 999)
    public_item_count = context.get("missing_or_ambiguous_public_item_count")
    if (
        isinstance(public_item_count, int)
        and not isinstance(public_item_count, bool)
        and public_item_count >= 0
    ):
        retained["missing_or_ambiguous_public_item_count"] = min(public_item_count, 999)
    structure = context.get("artifact_response_structure")
    if not isinstance(structure, dict) and "expected_root_present" in context:
        structure = context
    bounded_structure = _bounded_structure_value(structure)
    if bounded_structure:
        retained["artifact_response_structure"] = bounded_structure
    return retained


def _bounded_context_scalar(value: object) -> str | int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return min(value, 999999)
    if not isinstance(value, str):
        return None
    token = value.strip()
    if (
        not token
        or len(token) > 128
        or not set(token) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
    ):
        return None
    return token


def _bounded_context_tokens(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    tokens: list[str] = []
    for item in value:
        token = str(item or "").strip()
        if (
            not token
            or len(token) > 128
            or not set(token) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
            or token in tokens
        ):
            continue
        tokens.append(token)
        if len(tokens) >= 3:
            break
    return tokens


def _merge_bounded_app_error_contexts(
    *contexts: dict[str, Any],
) -> dict[str, Any]:
    """Merge bounded phase diagnostics while preserving the original cause."""

    merged: dict[str, Any] = {}
    for context in contexts:
        if not isinstance(context, dict):
            continue
        for key in ("schema_path", "schema_validator"):
            value = _bounded_context_scalar(context.get(key))
            if key not in merged and isinstance(value, str):
                merged[key] = value
        category = context.get("coverage_failure_category")
        if (
            "coverage_failure_category" not in merged
            and isinstance(category, str)
            and category
            and len(category) <= 128
            and set(category) <= SAFE_ERROR_CONTEXT_TOKEN_CHARS
        ):
            merged["coverage_failure_category"] = category
        for key in _ACTIONABLE_CONTEXT_LIST_KEYS:
            tokens = _bounded_context_tokens(context.get(key))
            if not tokens:
                continue
            existing = merged.setdefault(key, [])
            if not isinstance(existing, list):
                continue
            for token in tokens:
                if token in existing or len(existing) >= 3:
                    continue
                existing.append(token)
        for key in _ACTIONABLE_CONTEXT_SCALAR_KEYS:
            if key in merged:
                continue
            value = _bounded_context_scalar(context.get(key))
            if value is not None:
                merged[key] = value
        for key in (
            "missing_claim_count",
            "missing_or_ambiguous_public_item_count",
        ):
            value = context.get(key)
            if key in merged or not isinstance(value, int) or isinstance(value, bool):
                continue
            if (
                key == "missing_claim_count"
                and value > 0
                or key == "missing_or_ambiguous_public_item_count"
                and value >= 0
            ):
                merged[key] = min(value, 999)
        structure = _bounded_structure_value(context.get("artifact_response_structure"))
        if structure:
            merged["artifact_response_structure"] = structure
    return merged


def _result(
    payload: Any,
    disposition: str,
    attempts: int,
    error_class: str = "",
    response: OpenAIResponseResult | None = None,
) -> StructuredOutputExecutionResult:
    return StructuredOutputExecutionResult(
        schema_version="1.0",
        payload=payload,
        disposition=disposition,
        attempts=attempts,
        error_class=error_class,
        model=str(getattr(response, "model", "") or ""),
        request_id=str(getattr(response, "request_id", "") or ""),
    )
