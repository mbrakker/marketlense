from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.contracts.llm import LLMRoutingPolicy
from src.utils.errors import AppError
from src.utils.model_resolver import (
    execution_policies_from_config,
    registered_production_llm_namespaces,
    registered_report_generation_namespaces,
    resolve_execution_policy,
    resolve_routing_policy,
    routing_policies_from_config,
)


def test_routing_policy_uses_longest_namespace_prefix() -> None:
    policy = LLMRoutingPolicy(
        schema_version="1.0",
        model="gpt-5-mini",
        tier="routine",
        max_input_tokens=12_000,
        compaction_enabled=True,
        quality_threshold=0.8,
        same_provider_fallback=True,
    )

    decision = resolve_routing_policy(
        "report_vs/artifacts/summary",
        {"report_vs": policy, "report_vs/artifacts": policy},
        default_model="gpt-5",
    )

    assert decision.policy_source == "report_vs/artifacts"
    assert decision.model == "gpt-5-mini"
    assert decision.same_provider_fallback is True


def test_routing_policy_defaults_without_cross_provider_fallback() -> None:
    decision = resolve_routing_policy(
        "unknown",
        {},
        default_model="gpt-5",
    )

    assert decision.policy_source == "default"
    assert decision.model == "gpt-5"
    assert decision.same_provider_fallback is True


def test_verified_grounding_policy_does_not_require_a_duplicate_prompt_asset() -> None:
    variant = "report_vs/validate/grounding/verified"
    assert variant in registered_production_llm_namespaces()
    assert variant not in registered_report_generation_namespaces()


def test_yaml_policy_owns_the_selected_model_without_a_legacy_override() -> None:
    policies = routing_policies_from_config(
        {
            "report_vs/evidence_packs": {
                "model": "gpt-5-mini",
                "tier": "evidence_sensitive",
                "max_input_tokens": 64_000,
                "compaction_enabled": True,
                "quality_threshold": 0.9,
                "same_provider_fallback": True,
            }
        },
        model_overrides={},
    )

    decision = resolve_routing_policy(
        "report_vs/evidence_packs/findings",
        policies,
        default_model="gpt-5",
    )

    assert decision.model == "gpt-5-mini"
    assert decision.tier == "evidence_sensitive"
    assert decision.max_input_tokens == 64_000


def test_specific_model_override_inherits_nearest_policy_quality_controls() -> None:
    policies = routing_policies_from_config(
        {
            "report_vs/artifacts": {
                "tier": "routine",
                "max_input_tokens": 48_000,
                "compaction_enabled": True,
                "quality_threshold": 0.8,
                "same_provider_fallback": True,
            }
        },
        model_overrides={"report_vs/artifacts/summary": "gpt-5-mini"},
    )

    decision = resolve_routing_policy(
        "report_vs/artifacts/summary", policies, default_model="gpt-5"
    )

    assert decision.model == "gpt-5-mini"
    assert decision.tier == "routine"
    assert decision.compaction_enabled is True
    assert decision.quality_threshold == 0.8


@pytest.mark.parametrize(
    "namespace",
    ["report_vs/artifacts/insights_final", "report_vs/artifacts/cover_semantics"],
)
def test_artifact_prompt_keeps_complete_evidence_and_instructions(
    namespace: str,
) -> None:
    import logging

    from src.contracts.llm import LLMContextCompactionPolicy
    from src.contracts.openai import OpenAIJSONPromptRequest
    from src.contracts.run_context import RunContext
    from src.services._llm_service.context_compaction import (
        compact_prompt_request_if_needed,
    )

    config = yaml.safe_load(Path("src/config/app.yaml").read_text(encoding="utf-8"))
    policies = routing_policies_from_config(
        config["llm_routing"], model_overrides=config["openai_models"]
    )
    route = resolve_routing_policy(namespace, policies, default_model="gpt-6-luna")
    prompt = (
        "Start of complete instruction.\n"
        + "source evidence " * 20_000
        + "\nFinal essential instruction."
    )
    request = OpenAIJSONPromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt=prompt,
        model=route.model,
        temperature=None,
        api_key="fixture",
        context_compaction_policy=LLMContextCompactionPolicy(
            schema_version="1.0",
            enabled=route.compaction_enabled,
            max_input_tokens=route.max_input_tokens,
        ),
    )
    ctx = RunContext(
        schema_version="1.0", run_id="fixture", task_id="fixture", span_id="fixture"
    )
    sent, _ = compact_prompt_request_if_needed(
        request=request,
        ctx=ctx,
        operation="fixture",
        logger=logging.getLogger(__name__),
    )
    assert sent.user_prompt == prompt


def test_methods_route_keeps_bounded_page_context_without_compaction() -> None:
    import logging

    from src.contracts.llm import LLMContextCompactionPolicy
    from src.contracts.openai import OpenAIJSONPromptRequest
    from src.contracts.run_context import RunContext
    from src.services._llm_service.context_compaction import (
        compact_prompt_request_if_needed,
    )

    config = yaml.safe_load(Path("src/config/app.yaml").read_text(encoding="utf-8"))
    policies = routing_policies_from_config(
        config["llm_routing"], model_overrides=config["openai_models"]
    )
    route = resolve_routing_policy(
        "report_vs/evidence_packs/methods", policies, default_model="gpt-6-luna"
    )
    prompt = "first source page\n" + "source text " * 24_000 + "\nlast source page"
    request = OpenAIJSONPromptRequest(
        schema_version="1.0",
        system_prompt="system",
        user_prompt=prompt,
        model=route.model,
        temperature=None,
        api_key="fixture",
        context_compaction_policy=LLMContextCompactionPolicy(
            schema_version="1.0",
            enabled=route.compaction_enabled,
            max_input_tokens=route.max_input_tokens,
        ),
    )
    sent, _ = compact_prompt_request_if_needed(
        request=request,
        ctx=RunContext("1.0", "fixture", "fixture", "fixture"),
        operation="fixture",
        logger=logging.getLogger(__name__),
    )
    assert sent.user_prompt == prompt


def test_execution_policy_uses_longest_prefix_and_changes_identity() -> None:
    policies = execution_policies_from_config(
        {
            "report_vs": {
                "model": "gpt-6-luna",
                "reasoning_effort": "medium",
                "timeout_seconds": 60,
            },
            "report_vs/validate": {
                "model": "gpt-6-luna",
                "reasoning_effort": "high",
                "timeout_seconds": 60,
                "structured_output_schema_identity": "validation.v1",
            },
        },
        model_overrides={},
        legacy_routing={},
        default_model="gpt-6-luna",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    validation = resolve_execution_policy(
        "report_vs/validate/grounding",
        policies,
        default_model="gpt-6-luna",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )
    artifact = resolve_execution_policy(
        "report_vs/artifacts/summary",
        policies,
        default_model="gpt-6-luna",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    assert validation.policy_source == "report_vs/validate"
    assert validation.policy.reasoning_effort == "high"
    assert artifact.policy.reasoning_effort == "medium"
    assert validation.policy.temperature is None
    assert validation.policy_hash != artifact.policy_hash


def test_production_execution_policies_use_explicit_reasoning_effort() -> None:
    config_path = Path(__file__).resolve().parents[1] / "src" / "config" / "app.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    ingest = config["ingest"]
    policies = execution_policies_from_config(
        config["llm_execution_policies"],
        model_overrides=config["openai_models"],
        legacy_routing=config["llm_routing"],
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
    )

    expected_artifacts = {
        "report_vs/doc_map": "high",
        "report_vs/evidence_packs": "medium",
        "report_vs/evidence_packs/methods": "high",
        "report_vs/artifacts/summary": "medium",
        "report_vs/artifacts/insights_final": "high",
        "report_vs/artifacts/editorial_plan": "medium",
        "report_vs/artifacts/insights_candidates": "high",
        "report_vs/artifacts/expert_comment": "high",
        "report_vs/artifacts/linkedin_post": "medium",
        "report_vs/artifacts/regenerate/linkedin_post": "medium",
    }
    for namespace, expected_effort in expected_artifacts.items():
        decision = resolve_execution_policy(
            namespace,
            policies,
            default_model=ingest["openai_model"],
            default_temperature=ingest["temperature"],
            default_seed=ingest["seed"],
            default_timeout_seconds=ingest["timeout_seconds"],
        )
        assert decision.policy_source == namespace
        assert decision.policy.reasoning_effort == expected_effort
        assert decision.policy.temperature is None
        if namespace in {
            "report_vs/doc_map",
            "report_vs/artifacts/insights_candidates",
        }:
            assert decision.policy.max_output_tokens == 16_384
        if namespace == "report_vs/artifacts/insights_final":
            assert decision.policy.max_output_tokens == 19_661


def test_visual_claim_correction_has_budget_for_complete_structured_json() -> None:
    config_path = Path(__file__).resolve().parents[1] / "src" / "config" / "app.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    ingest = config["ingest"]
    policies = execution_policies_from_config(
        config["llm_execution_policies"],
        model_overrides=config["openai_models"],
        legacy_routing=config["llm_routing"],
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
    )

    decision = resolve_execution_policy(
        "report_vs/validate/visual_claim_correction",
        policies,
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
        require_registered_namespace=False,
    )

    assert decision.policy_source == "report_vs/validate/visual_claim_correction"
    assert decision.policy.model == "gpt-6-luna"
    assert decision.policy.reasoning_effort == "high"
    assert decision.policy.max_output_tokens == 8192

    verification = resolve_execution_policy(
        "report_vs/validate/visual_claim_verification",
        policies,
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
        require_registered_namespace=False,
    )
    assert verification.policy_source == "report_vs/validate/visual_claim_verification"
    assert verification.policy.model == "gpt-6-luna"
    assert verification.policy.reasoning_effort == "high"
    assert verification.policy.max_output_tokens == 16_384

    comparison = resolve_execution_policy(
        "report_vs/validate/visual_source_comparison",
        policies,
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
        require_registered_namespace=False,
    )
    assert comparison.policy_source == "report_vs/validate/visual_source_comparison"
    assert comparison.policy.model == "gpt-6-luna"
    assert comparison.policy.max_output_tokens == 8192

    preserved_namespaces = {
        "report_vs/taxonomy": "low",
        "report_vs/figure_caption": "low",
        "browser_report_download/browser_route": "low",
    }
    for namespace, expected_effort in preserved_namespaces.items():
        decision = resolve_execution_policy(
            namespace,
            policies,
            default_model=ingest["openai_model"],
            default_temperature=ingest["temperature"],
            default_seed=ingest["seed"],
            default_timeout_seconds=ingest["timeout_seconds"],
        )
        assert decision.policy_source == namespace
        assert decision.policy.reasoning_effort == expected_effort
    for namespace in registered_production_llm_namespaces():
        if namespace == "claim_embedding/generate":
            continue
        decision = resolve_execution_policy(
            namespace,
            policies,
            default_model=ingest["openai_model"],
            default_temperature=ingest["temperature"],
            default_seed=ingest["seed"],
            default_timeout_seconds=ingest["timeout_seconds"],
            require_registered_namespace=True,
        )
        assert decision.policy.reasoning_effort in {"low", "medium", "high"}
        assert decision.policy.model == "gpt-6-luna"
        assert decision.policy.pricing_key == "gpt-6-luna"
        assert decision.policy.temperature is None


def test_public_editorial_quality_has_review_specific_output_capacity() -> None:
    config_path = Path(__file__).resolve().parents[1] / "src" / "config" / "app.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    ingest = config["ingest"]
    policies = execution_policies_from_config(
        config["llm_execution_policies"],
        model_overrides=config["openai_models"],
        legacy_routing=config["llm_routing"],
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
    )

    decision = resolve_execution_policy(
        "report_vs/validate/public_editorial_quality",
        policies,
        default_model=ingest["openai_model"],
        default_temperature=ingest["temperature"],
        default_seed=ingest["seed"],
        default_timeout_seconds=ingest["timeout_seconds"],
        require_registered_namespace=False,
    )

    assert decision.policy.max_output_tokens == 32_768


@pytest.mark.parametrize(
    ("model", "effort", "code"),
    [
        ("gpt-6-luna", "", "llm_execution_policy_reasoning_effort_missing"),
        ("openai/gpt-6-luna", "", "llm_execution_policy_reasoning_effort_missing"),
        ("gpt-6-luna", "ultra", "llm_execution_policy_reasoning_effort_invalid"),
    ],
)
def test_gpt6_policy_requires_valid_reasoning_effort(
    model: str, effort: str, code: str
) -> None:
    with pytest.raises(AppError) as error:
        execution_policies_from_config(
            {"report_vs": {"model": model, "reasoning_effort": effort}},
            model_overrides={},
            legacy_routing={},
            default_model=model,
            default_temperature=1.0,
            default_seed=None,
            default_timeout_seconds=600,
        )
    assert error.value.code == code


def test_legacy_exact_model_override_retains_inherited_execution_controls() -> None:
    policies = execution_policies_from_config(
        {
            "report_vs": {
                "model": "gpt-5-mini",
                "temperature": 1.0,
                "max_output_tokens": 4096,
                "timeout_seconds": 600,
            }
        },
        model_overrides={"report_vs/artifacts/summary": "gpt-5-mini"},
        legacy_routing={},
        default_model="gpt-5-mini",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    decision = resolve_execution_policy(
        "report_vs/artifacts/summary",
        policies,
        default_model="gpt-5-mini",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    assert decision.policy_source == "report_vs/artifacts/summary"
    assert decision.policy.max_output_tokens == 4096
    assert decision.policy.timeout_seconds == 600


def test_execution_policy_rejects_normalized_duplicate_and_provider_retries() -> None:
    common = {
        "model_overrides": {},
        "legacy_routing": {},
        "default_model": "gpt-5-mini",
        "default_temperature": 1.0,
        "default_seed": None,
        "default_timeout_seconds": 600,
    }
    with pytest.raises(AppError) as duplicate:
        execution_policies_from_config(
            {
                "report.vs": {"model": "gpt-5-mini"},
                "report/vs": {"model": "gpt-5-mini"},
            },
            **common,
        )
    assert duplicate.value.code == "llm_execution_policy_ambiguous"

    with pytest.raises(AppError) as retries:
        execution_policies_from_config(
            {"report_vs": {"model": "gpt-5-mini", "provider_retry_count": 1}},
            **common,
        )
    assert retries.value.code == "llm_execution_policy_provider_retries_forbidden"


def test_registered_report_namespaces_are_preflight_inventory() -> None:
    namespaces = registered_report_generation_namespaces()
    assert "report_vs/artifacts/summary" in namespaces
    assert "report_vs/validate/semantic" in namespaces


def test_form_value_derivation_is_a_registered_production_namespace() -> None:
    assert (
        "browser_report_download/form_value_derivation"
        in registered_production_llm_namespaces()
    )


def test_registered_production_namespace_uses_approved_longest_prefix() -> None:
    policies = execution_policies_from_config(
        {
            "browser_report_download/browser_route": {
                "model": "gpt-5-mini",
                "temperature": 0.0,
                "timeout_seconds": 180,
            }
        },
        model_overrides={},
        legacy_routing={},
        default_model="gpt-5-mini",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    decision = resolve_execution_policy(
        "browser_report_download/browser_route/browser_pdf_click",
        policies,
        default_model="gpt-5-mini",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
        require_registered_namespace=True,
    )

    assert decision.policy_source == "browser_report_download/browser_route"
    assert decision.compatibility_mode is False


def test_unknown_production_namespace_is_rejected_without_compatibility_policy() -> (
    None
):
    with pytest.raises(AppError) as err:
        resolve_execution_policy(
            "unregistered/production_call",
            {},
            default_model="gpt-5-mini",
            default_temperature=1.0,
            default_seed=None,
            default_timeout_seconds=600,
            require_registered_namespace=True,
        )

    assert err.value.code == "llm_execution_policy_unknown_namespace"
    assert "pdf_text/ocr_fallback" in registered_production_llm_namespaces()


def test_policy_preflight_rejects_missing_registered_namespace_before_io() -> None:
    from src.utils.model_resolver import preflight_execution_policy_coverage

    policies = execution_policies_from_config(
        {
            "report_vs": {
                "model": "gpt-5-mini",
                "temperature": 0.0,
                "timeout_seconds": 60,
            }
        },
        model_overrides={},
        legacy_routing={},
        default_model="gpt-5-mini",
        default_temperature=1.0,
        default_seed=None,
        default_timeout_seconds=600,
    )

    with pytest.raises(AppError) as error:
        preflight_execution_policy_coverage(
            policies,
            default_model="gpt-5-mini",
            default_temperature=1.0,
            default_seed=None,
            default_timeout_seconds=600,
        )

    assert error.value.code == "llm_execution_policy_unknown_namespace"
