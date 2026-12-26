from __future__ import annotations

import pytest

from src.orchestrators._report_analysis_orchestrator.methods_batches import (
    execute_methods_batches,
)


def test_batches_preserve_distinct_methods_and_remove_only_exact_repetitions():
    batches = [[1, 2], [2, 3], [3, 4]]
    answers = {
        (1, 2): ({"methods": ["base 100", "period 2024"]}, 1),
        (2, 3): ({"methods": ["period 2024", "base 200"]}, 2),
        (3, 4): ({"methods": [], "not_found_reason": "methods_not_found"}, 1),
    }
    observed = []

    def run(batch):
        observed.append(batch)
        return answers[tuple(batch)]

    payload, attempts = execute_methods_batches(batches, run)
    assert observed == batches
    assert payload == {
        "schema_version": "1.0",
        "methods": ["base 100", "period 2024", "base 200"],
        "not_found_reason": "",
    }
    assert attempts == 4


def test_failed_batch_never_returns_a_partial_aggregate():
    def run(batch):
        if batch == [2]:
            raise RuntimeError("batch failed")
        return {"methods": ["supported"]}, 1

    with pytest.raises(RuntimeError, match="batch failed"):
        execute_methods_batches([[1], [2]], run)


def test_complete_abstention_remains_an_explicit_empty_pack():
    payload, attempts = execute_methods_batches(
        [[1], [2]], lambda _: ({"methods": [], "not_found_reason": "none"}, 1)
    )
    assert payload["methods"] == []
    assert payload["not_found_reason"] == "methods_not_found"
    assert attempts == 2
