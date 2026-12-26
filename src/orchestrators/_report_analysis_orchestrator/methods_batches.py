from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any


def execute_methods_batches(
    batches: Sequence[Any],
    run_batch: Callable[[Any], tuple[dict, int]],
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
    return (
        {
            "schema_version": "1.0",
            "methods": methods,
            "not_found_reason": "" if methods else "methods_not_found",
        },
        attempts,
    )
