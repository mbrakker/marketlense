from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from src.utils.errors import AppError


def execute_methods_batches(
    batches: Sequence[Any],
    run_batch: Callable[[Any], tuple[dict, int]],
    reconcile: Callable[[dict], tuple[dict, int]],
) -> tuple[dict, int]:
    """Run all source batches before returning one canonical methods payload."""
    methods: list[Any] = []
    attempts = 0
    for batch in batches:
        payload, batch_attempts = run_batch(batch)
        attempts += batch_attempts
        for method in payload["methods"]:
            if method not in methods:
                methods.append(method)
    aggregate = {
        "schema_version": "1.0",
        "methods": methods,
        "not_found_reason": "" if methods else "methods_not_found",
    }
    if not methods:
        return aggregate, attempts
    result, reconciliation_attempts = reconcile(aggregate)
    if not isinstance(result, dict) or not result.get("methods"):
        raise AppError(
            code="methods_reconciliation_empty",
            message="Methods reconciliation discarded all extracted methods",
            retryable=False,
        )
    return result, attempts + reconciliation_attempts
