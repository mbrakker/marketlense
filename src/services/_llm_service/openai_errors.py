"""Classify provider failures without exposing provider response contents."""


def _openai_error_status_code(exc: Exception) -> int | None:
    status = getattr(exc, "status_code", None)
    if status is None:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
    try:
        return int(status) if status is not None else None
    except (TypeError, ValueError):
        return None


def _openai_error_body_code(exc: Exception) -> str:
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code.strip():
        return code.strip().lower()
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        error_obj = body.get("error", body)
        if isinstance(error_obj, dict):
            for key in ("code", "type"):
                value = error_obj.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip().lower()
    return ""


def _classify_openai_request_error(
    exc: Exception,
    *,
    default_code: str,
    default_message: str,
) -> tuple[str, str, bool]:
    error_type = type(exc).__name__.lower()
    message = str(exc).lower()
    body_code = _openai_error_body_code(exc)
    if body_code in {"credit_balance_exhausted", "insufficient_quota"}:
        return (
            "provider_quota_exhausted",
            "OpenAI account credit or quota is exhausted",
            False,
        )
    combined = " ".join(part for part in (error_type, message, body_code) if part)
    if any(
        token in combined
        for token in (
            "content_filter",
            "content policy",
            "policy_violation",
            "refusal",
            "safety",
            "blocked",
        )
    ):
        return (
            "openai_refusal",
            "OpenAI request was refused or blocked by policy",
            False,
        )
    if "authentication" in error_type or "invalid_api_key" in combined:
        return ("openai_authentication_failed", "OpenAI authentication failed", False)
    if "unsupported parameter" in combined or "invalid_request_error" in combined:
        return ("openai_bad_request", "OpenAI request was rejected permanently", False)
    status_code = _openai_error_status_code(exc)
    if status_code in {400, 401, 403, 404} or "badrequest" in error_type:
        return ("openai_bad_request", "OpenAI request was rejected permanently", False)
    return (default_code, default_message, True)
