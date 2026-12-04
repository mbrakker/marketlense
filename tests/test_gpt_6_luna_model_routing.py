from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
LUNA_MODEL = "gpt-6-luna"
OPENROUTER_LUNA_MODEL = "openai/gpt-6-luna"
EMBEDDING_MODEL = "text-embedding-3-large"


def _model_values(value: object, *, path: str = "") -> Iterator[tuple[str, str]]:
    if not isinstance(value, dict):
        return
    for key, child in value.items():
        child_path = f"{path}.{key}" if path else str(key)
        if key in {"model", "openai_model", "openrouter_model"} and isinstance(
            child, str
        ):
            yield child_path, child
        yield from _model_values(child, path=child_path)


def test_canonical_configuration_uses_only_approved_model_routes() -> None:
    config = yaml.safe_load(
        (REPO_ROOT / "src" / "config" / "app.yaml").read_text(encoding="utf-8")
    )
    pricing = yaml.safe_load(
        (REPO_ROOT / "src" / "config" / "llm-costs.yaml").read_text(encoding="utf-8")
    )["pricing"]

    configured_models = dict(_model_values(config))
    assert configured_models["ingest.openai_model"] == LUNA_MODEL
    assert (
        configured_models["browser_download.openrouter_model"] == OPENROUTER_LUNA_MODEL
    )
    assert (
        configured_models["llm_execution_policies.claim_embedding/generate.model"]
        == EMBEDDING_MODEL
    )
    assert (
        config["llm_execution_policies"]["claim_embedding/generate"]["dimensions"]
        == 1024
    )
    astra_routes = {
        "report_vs/artifacts/insight_analysis",
        "report_vs/validate/grounding/verified",
    }
    assert all(config["openai_models"][name] == "gpt-6-astra" for name in astra_routes)
    for model_path, model in configured_models.items():
        if model_path == "workflow_control.concurrency.model":
            continue
        if model_path in {
            f"llm_execution_policies.{route}.model" for route in astra_routes
        }:
            assert model == "gpt-6-astra"
        else:
            assert model in {LUNA_MODEL, OPENROUTER_LUNA_MODEL, EMBEDDING_MODEL}
    assert all(
        policy["model"] == ("gpt-6-astra" if name in astra_routes else LUNA_MODEL)
        and policy["pricing_key"]
        == ("gpt-6-astra" if name in astra_routes else LUNA_MODEL)
        for name, policy in config["llm_execution_policies"].items()
        if name != "claim_embedding/generate"
    )
    assert pricing[LUNA_MODEL].get("disposition", "priced") == "priced"
    assert pricing[OPENROUTER_LUNA_MODEL]["disposition"] == "enabled"
    assert pricing["gpt-6-astra"].get("disposition", "priced") == "priced"
    for key in (LUNA_MODEL, OPENROUTER_LUNA_MODEL):
        assert pricing[key]["input_tokens_per_1k_usd"] == 0.0001
        assert pricing[key]["cached_input_tokens_per_1k_usd"] == 0.00001
        assert pricing[key]["output_tokens_per_1k_usd"] == 0.0005


def test_example_configuration_does_not_reintroduce_a_non_luna_llm_route() -> None:
    config = yaml.safe_load(
        (REPO_ROOT / "src" / "config" / "app.example.yaml").read_text(encoding="utf-8")
    )

    configured_models = dict(_model_values(config))
    assert configured_models
    assert all(
        model in {LUNA_MODEL, OPENROUTER_LUNA_MODEL}
        for model_path, model in configured_models.items()
        if model_path != "workflow_control.concurrency.model"
    )


def test_visual_source_comparison_has_sufficient_output_budget() -> None:
    config = yaml.safe_load(
        (REPO_ROOT / "src" / "config" / "app.yaml").read_text(encoding="utf-8")
    )
    policy = config["llm_execution_policies"][
        "report_vs/validate/visual_source_comparison"
    ]
    assert policy["model"] == LUNA_MODEL
    assert policy["max_output_tokens"] == 8192
    assert policy["structured_output_mode"] == "json_object"


def test_summary_has_output_budget_for_complete_provenance() -> None:
    config = yaml.safe_load(
        (REPO_ROOT / "src" / "config" / "app.yaml").read_text(encoding="utf-8")
    )
    policy = config["llm_execution_policies"]["report_vs/artifacts/summary"]
    assert policy["model"] == LUNA_MODEL
    assert policy["max_output_tokens"] == 16384
    assert policy["structured_output_mode"] == "json_object"
