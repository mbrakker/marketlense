import json

import pytest

from src.contracts.openai import OpenAIFileSearchResult
from src.contracts.run_budget import RunBudget
from src.generators.structured_output_execution import (
    invoke_structured_output_model,
    shared_retrieval_context_json,
)
from src.utils.errors import AppError


def test_vector_retrieval_does_not_silently_drop_run_budget():
    budget = RunBudget(
        schema_version="1.0", run_id="r", publisher_name="p", max_calls=5
    )
    with pytest.raises(AppError) as caught:
        invoke_structured_output_model(
            openai_client=None,
            prompt_bundle=None,
            settings=None,
            ctx=None,
            vector_store_id="store",
            report_id="",
            artifact_family="",
            stage="",
            publisher_name="",
            report_name="",
            source_url="",
            output_schema={},
            output_schema_identity="schema",
            repair_attempt=0,
            run_budget=budget,
        )
    assert caught.value.code == "structured_output_vector_budget_unsupported"


def test_shared_retrieval_context_deduplicates_queries_across_results() -> None:
    queries = [
        f"search query {index} with report-specific detail" for index in range(6)
    ]
    results = [
        OpenAIFileSearchResult(
            schema_version="1.0",
            queries=queries,
            file_id="file_report",
            filename="report.pdf",
            score=0.9 - index / 100,
            text=(f"Excerpt {index}. " + ("Evidence detail. " * 90)),
        )
        for index in range(40)
    ]

    serialized = shared_retrieval_context_json(results)
    payload = json.loads(serialized)

    assert len(payload["searches"]) == 1
    assert payload["searches"][0]["queries"] == queries
    assert len(payload["searches"][0]["results"]) == 40
    assert all(
        result["filename"] == "report.pdf"
        for result in payload["searches"][0]["results"]
    )
    assert len(serialized) <= 72_000


def test_oversized_shared_retrieval_keeps_high_score_results_from_each_search() -> None:
    results = [
        OpenAIFileSearchResult(
            schema_version="1.0",
            queries=[f"search group {group}"],
            file_id=f"file_{group}",
            filename="report.pdf",
            score=1.0 - rank / 100,
            text=f"group {group} rank {rank}. " + ("Evidence detail. " * 65),
        )
        for group in range(4)
        for rank in range(20)
    ]

    serialized = shared_retrieval_context_json(results)
    payload = json.loads(serialized)

    assert len(serialized) <= 72_000
    assert len(payload["searches"]) == 4
    assert 0 < sum(len(search["results"]) for search in payload["searches"]) < 80
    for group, search in enumerate(payload["searches"]):
        assert search["queries"] == [f"search group {group}"]
        assert search["results"][0]["text"].startswith(f"group {group} rank 0.")
