from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from types import SimpleNamespace
from typing import Any

import pytest

from src.contracts.openai import OpenAIResponseResult
from src.contracts.regeneration import repair_strategy_fingerprint
from src.contracts.report_analysis import AnalysisPackPathResponse
from src.contracts.soft_copy_claim_provenance import (
    SoftCopyClaimProvenance,
    soft_copy_claim_provenance_to_payload,
)
from src.contracts.validation import ValidationIssue, ValidationReport
from src.generators.public_editorial_quality_generator import (
    public_editorial_report_review_scope,
    public_editorial_semantic_review_items,
)
from src.orchestrators._report_analysis_orchestrator.regeneration_plan import (
    _build_regeneration_plan,
)
from src.orchestrators._report_analysis_orchestrator.validation import (
    _evaluate_and_store_public_editorial_quality,
    _merge_public_editorial_quality,
    _public_editorial_review_input_identity,
    _public_editorial_semantic_review,
    _scope_validation_report,
    _validate_public_editorial_review_payload,
)
from src.utils.errors import AppError
from tests._test_report_analysis_generator._shared import (
    _artifacts,
    _deps,
    _runtime,
)


class _SemanticPassClient:
    def __init__(self, items: list[dict]) -> None:
        self.items = items
        self.calls = 0
        self.requests = []

    def openai_chat_json(self, request, _ctx):
        self.calls += 1
        self.requests.append(request)
        verdicts = [
            {
                "item_id": str(item["public_item_id"]),
                "status": "pass",
                "classification": (
                    "factual_claim"
                    if item.get("evidence_ids") or item.get("verified_facts")
                    else "prescriptive_recommendation"
                ),
                "severity": "info",
                "rule_id": "",
                "hard_fail_class": "",
                "reason": "The item remains supported by the retained evidence.",
                "evidence_ids": list(item.get("evidence_ids") or []),
                "repair_target": "",
            }
            for item in self.items
        ]
        evidence_ids = list(
            dict.fromkeys(
                evidence_id
                for verdict in verdicts
                for evidence_id in verdict["evidence_ids"]
            )
        )
        payload = {
            "verdicts": verdicts,
            "report_verdict": {
                "status": "pass",
                "severity": "info",
                "rule_id": "",
                "hard_fail_class": "",
                "reason": "The report remains coherent and source-grounded.",
                "evidence_ids": evidence_ids,
                "repair_target": "",
                "affected_item_id": "",
                "dimensions": {
                    dimension: {
                        "status": "pass",
                        "reason": "The report satisfies this dimension.",
                    }
                    for dimension in (
                        "material_coverage",
                        "analytical_depth",
                        "distinctness",
                        "limitations",
                    )
                },
            },
        }
        return OpenAIResponseResult(
            schema_version="1.0",
            text=json.dumps(payload),
            parsed_json=payload,
            model=request.model,
        )


def test_public_editorial_review_declares_allowed_repair_targets_to_model(
    tmp_path,
) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    items = public_editorial_semantic_review_items(artifacts)
    client = _SemanticPassClient(items)
    dependencies = _deps(
        analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )
    )

    _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
    )

    assert client.requests
    prompt = client.requests[0].user_prompt
    marker = '"public_items"'
    marker_index = prompt.find(marker)
    assert marker_index >= 0
    object_start = prompt.rfind("{", 0, marker_index)
    review_input, _ = json.JSONDecoder().raw_decode(prompt[object_start:])
    sent_items = review_input["public_items"]
    sent_by_id = {str(item["item_id"]): item for item in sent_items}
    for item in items:
        sent = sent_by_id[str(item["public_item_id"])]
        assert sent["allowed_repair_target"] == str(item.get("repair_target") or "")


def test_review_receives_surrounding_copy_without_borrowing_its_evidence(tmp_path):
    from tests.test_verified_facts_validation_authority import _authority_artifacts

    artifacts = deepcopy(_authority_artifacts())
    first = "In 2026, 42% of surveyed buyers used the service."
    second = "The share was 42%."
    artifacts["expert_comment"] = f"{first} {second}"
    claims = []
    for index, sentence in enumerate((first, second), 1):
        digest = hashlib.sha256(sentence.encode("utf-8")).hexdigest()
        claims.append(
            SoftCopyClaimProvenance(
                schema_version="1.0",
                artifact_family="expert_comment",
                claim_id=f"soft_copy:expert_comment:context-{index}",
                text_hash=digest,
                classification="factual",
                evidence_ids=("verified-fact:fact-1",),
                source_spans=(),
                producing_prompt_identity={"namespace": "test/expert"},
                generation_attempt=1,
                regeneration_attempt=0,
            )
        )
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        claims
    )
    items = public_editorial_semantic_review_items(artifacts)
    client = _SemanticPassClient(items)
    runtime = _runtime(tmp_path)
    _public_editorial_semantic_review(
        runtime=runtime,
        artifacts=artifacts,
        ctx=runtime.ctx,
        openai_client=client,
    )
    prompt = client.requests[0].user_prompt
    marker = prompt.find('"public_items"')
    review_input, _ = json.JSONDecoder().raw_decode(
        prompt[prompt.rfind("{", 0, marker) :]
    )
    sent = next(
        x for x in review_input["public_items"] if x["item_id"] == claims[1].claim_id
    )
    assert sent["text"] == second
    assert sent["public_copy_context"] == artifacts["expert_comment"]
    assert sent["evidence_ids"] == ["verified-fact:fact-1"]


def test_review_recovery_retains_original_editorial_authority(tmp_path):
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    items = public_editorial_semantic_review_items(artifacts)

    class _ContractAwareClient(_SemanticPassClient):
        def openai_chat_json(self, request, ctx):
            response = super().openai_chat_json(request, ctx)
            payload = deepcopy(response.parsed_json)
            if self.calls == 1 or (
                "original_essential_obligation_assessments" not in request.system_prompt
                or "nominate those so_what or now_what" not in request.system_prompt
            ):
                payload["verdicts"][0]["item_id"] = "foreign-item"
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    client = _ContractAwareClient(items)
    issues = _public_editorial_semantic_review(
        runtime=runtime,
        artifacts=artifacts,
        ctx=runtime.ctx,
        openai_client=client,
    )
    assert not issues
    assert client.calls == 2


def test_collective_editorial_failure_keeps_model_selected_repairs_scoped(tmp_path):
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    for insight in artifacts["insights_final"]:
        insight["so_what"] = "The commercial implication requires more analysis."
    items = public_editorial_semantic_review_items(artifacts)
    selected = [
        item
        for item in items
        if item.get("artifact") == "insights_final"
        and str(item.get("field") or "").endswith(".so_what")
        and item.get("evidence_ids")
    ][:2]
    assert len(selected) == 2

    class CollectiveReviewClient(_SemanticPassClient):
        def openai_chat_json(self, request, ctx):
            response = super().openai_chat_json(request, ctx)
            payload = response.parsed_json
            selected_ids = {item["public_item_id"] for item in selected}
            for verdict in payload["verdicts"]:
                if verdict["item_id"] in selected_ids:
                    verdict["classification"] = "analyst_interpretation"
            report = payload["report_verdict"]
            report.update(
                status="fail",
                severity="error",
                rule_id="public_editorial_quality.semantic_analytical_depth",
                hard_fail_class="editorial_quality",
                reason="The primary insights collectively lack distinct analysis.",
                repair_items=[
                    {
                        "item_id": item["public_item_id"],
                        "reason": "Develop the decision implication of this finding.",
                        "evidence_ids": list(item["evidence_ids"]),
                        "repair_target": item["repair_target"],
                    }
                    for item in selected
                ],
            )
            report["dimensions"]["analytical_depth"] = {
                "status": "fail",
                "reason": "The primary insights repeat facts.",
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    quality, _ = _run_quality_review(
        runtime=runtime,
        dependencies=_deps(
            analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
                schema_version="1.0", output_path=request.pack_name
            )
        ),
        artifacts=artifacts,
        client=CollectiveReviewClient(items),
        pack_name="public_editorial_quality_before",
    )
    assert quality.status == "fail"
    targeted = [issue for issue in quality.issues if issue.repair_target]
    assert {issue.entity_id for issue in targeted} == {
        item["public_item_id"] for item in selected
    }
    assert all(issue.repair_target == "insights_bundle" for issue in targeted)
    assert any(not issue.repair_target for issue in quality.issues)
    plan = _build_regeneration_plan(
        issues=quality.issues, artifacts=artifacts, broad_retry_available=False
    )
    assert plan.mode == "targeted"
    paths = {path for target in plan.targets for path in target.allowed_paths}
    assert paths == {
        "insights_final[item=insight-1].so_what",
        "insights_final[item=insight-2].so_what",
    }
    assert {e for target in plan.targets for e in target.selected_evidence_ids} == {
        "f1",
        "f2",
    }
    assert not any(target.quarantined_evidence_ids for target in plan.targets)
    assert plan.unmappable_issues
    changed_evidence = deepcopy(artifacts)
    changed_evidence["insights_final"][0]["evidence_id"] = "f3"
    evidence_scope = _scope_validation_report(
        before=artifacts, after=changed_evidence, plan=plan
    )
    assert evidence_scope.status == "fail"
    assert any(
        i.rule_id == "regeneration_scope_violation" for i in evidence_scope.issues
    )
    removed_insight = deepcopy(artifacts)
    removed_insight["insights_final"] = removed_insight["insights_final"][1:]
    removal_scope = _scope_validation_report(
        before=artifacts, after=removed_insight, plan=plan
    )
    assert removal_scope.status == "fail"
    assert any(
        i.rule_id == "regeneration_scope_violation" for i in removal_scope.issues
    )
    rejected = {
        repair_strategy_fingerprint(
            [issue.failure_fingerprint for issue in target.issues],
            target.repair_strategy,
            target.selected_evidence_ids,
        )
        for target in plan.targets
    }
    exhausted = _build_regeneration_plan(
        issues=quality.issues,
        artifacts=artifacts,
        broad_retry_available=False,
        rejected_strategy_keys=rejected,
    )
    assert exhausted.mode == "skip"
    assert exhausted.targets == []
    artifacts["linkedin_post"] = "Original LinkedIn claim."
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        [
            SoftCopyClaimProvenance(
                schema_version="1.0",
                artifact_family="linkedin_post",
                claim_id="soft_copy:linkedin_post:claim-1",
                text_hash=hashlib.sha256(b"Original LinkedIn claim.").hexdigest(),
                classification="interpretive",
                evidence_ids=("f1",),
                source_spans=(),
                producing_prompt_identity={"namespace": "test/linkedin"},
                generation_attempt=1,
                regeneration_attempt=0,
            )
        ]
    )
    linkedin_issue = ValidationIssue(
        schema_version="1.0",
        message="The public post omits a material population boundary.",
        severity="error",
        affected_section="linkedin_post",
        rule_id="public_editorial_quality.semantic_review",
        violation_type="semantic_review_unresolved",
        entity_id="soft_copy:linkedin_post:claim-1",
        repair_target="linkedin_post",
        evidence_ids=["f1"],
    )
    viable_plan = _build_regeneration_plan(
        issues=[*quality.issues, linkedin_issue],
        artifacts=artifacts,
        broad_retry_available=False,
    )
    assert viable_plan.mode == "targeted"
    assert {target.target_section for target in viable_plan.targets} == {
        "insights_bundle",
        "linkedin_post",
    }
    mixed_plan = _build_regeneration_plan(
        issues=[*quality.issues, linkedin_issue],
        artifacts=artifacts,
        broad_retry_available=False,
        rejected_strategy_keys=rejected,
    )
    assert mixed_plan.mode == "skip"
    assert mixed_plan.targets == []
    assert any(
        issue.rule_id == "public_editorial_quality.semantic_collective_editorial_repair"
        for issue in mixed_plan.unmappable_issues
    )
    grounding_warning = ValidationIssue(
        schema_version="1.0",
        message="Retained grounding context for the same insight.",
        severity="warning",
        affected_section="insights:insight-1",
        rule_id="grounding",
        entity_id="insight:insight-1:text",
        evidence_ids=["f1"],
    )
    with_warning = _build_regeneration_plan(
        issues=[*quality.issues, grounding_warning],
        artifacts=artifacts,
        broad_retry_available=False,
    )
    assert {
        path for target in with_warning.targets for path in target.allowed_paths
    } == paths
    rejected_with_warning = {
        repair_strategy_fingerprint(
            [issue.failure_fingerprint for issue in target.issues],
            target.repair_strategy,
            target.selected_evidence_ids,
        )
        for target in with_warning.targets
    }
    exhausted_with_warning = _build_regeneration_plan(
        issues=[*quality.issues, grounding_warning],
        artifacts=artifacts,
        broad_retry_available=False,
        rejected_strategy_keys=rejected_with_warning,
    )
    assert exhausted_with_warning.mode == "skip"
    assert not exhausted_with_warning.targets
    independent_editorial_issue = ValidationIssue(
        schema_version="1.0",
        message="This implication also lacks specific analysis.",
        severity="error",
        affected_section="insights:insight-1.so_what",
        rule_id="public_editorial_quality.semantic_generic_copy",
        violation_type="editorial_quality",
        entity_id="insight:insight-1:so_what",
        repair_target="insights_bundle",
        evidence_ids=["f1"],
    )
    mixed_issues = [*quality.issues, independent_editorial_issue]
    mixed = _build_regeneration_plan(
        issues=mixed_issues, artifacts=artifacts, broad_retry_available=False
    )
    rejected_mixed = {
        repair_strategy_fingerprint(
            [issue.failure_fingerprint for issue in target.issues],
            target.repair_strategy,
            target.selected_evidence_ids,
        )
        for target in mixed.targets
    }
    exhausted_mixed = _build_regeneration_plan(
        issues=mixed_issues,
        artifacts=artifacts,
        broad_retry_available=False,
        rejected_strategy_keys=rejected_mixed,
    )
    assert exhausted_mixed.mode == "skip"
    assert not exhausted_mixed.targets
    deterministic_issue = ValidationIssue(
        schema_version="1.0",
        message="The same implication contains a placeholder.",
        severity="error",
        affected_section="insights:insight-1.so_what",
        rule_id="public_editorial_quality.placeholder",
        entity_id="insight:insight-1:so_what",
        repair_target="insights_bundle",
        evidence_ids=["f1"],
    )
    mixed_issues = [*quality.issues, deterministic_issue]
    mixed = _build_regeneration_plan(
        issues=mixed_issues, artifacts=artifacts, broad_retry_available=False
    )
    rejected_mixed = {
        repair_strategy_fingerprint(
            [issue.failure_fingerprint for issue in target.issues],
            target.repair_strategy,
            target.selected_evidence_ids,
        )
        for target in mixed.targets
    }
    exhausted_mixed = _build_regeneration_plan(
        issues=mixed_issues,
        artifacts=artifacts,
        broad_retry_available=False,
        rejected_strategy_keys=rejected_mixed,
    )
    assert exhausted_mixed.mode == "skip"
    assert not exhausted_mixed.targets


def test_localized_report_failure_carries_independent_item_classification(tmp_path):
    runtime = _runtime(tmp_path)
    artifacts = _artifacts(
        summary={"tldr": "", "executive_summary": "", "claim_evidence_map": []},
        insights_candidates=[],
        insights_final=[],
        quotes_final=[],
    )
    items = public_editorial_semantic_review_items(artifacts)
    target = next(item for item in items if item["artifact"] == "expert_comment")

    class _LocalizedFailureClient:
        def openai_chat_json(self, request, _ctx):
            verdicts = []
            for item in items:
                item_id = str(item["public_item_id"])
                evidence_ids = list(item.get("evidence_ids") or [])
                if item_id == target["public_item_id"]:
                    verdicts.append(
                        {
                            "item_id": item_id,
                            "status": "fail",
                            "classification": "analyst_interpretation",
                            "severity": "error",
                            "rule_id": "public_editorial_quality.semantic_generic_copy",
                            "hard_fail_class": "editorial_quality",
                            "reason": (
                                "The Expert View repeats the finding without a "
                                "specific commercial implication."
                            ),
                            "evidence_ids": [],
                            "repair_target": "expert_comment",
                        }
                    )
                else:
                    verdicts.append(
                        {
                            "item_id": item_id,
                            "status": "pass",
                            "classification": (
                                "factual_claim"
                                if evidence_ids
                                else "prescriptive_recommendation"
                            ),
                            "severity": "info",
                            "rule_id": "",
                            "hard_fail_class": "",
                            "reason": (
                                "The item remains valid within its retained scope."
                            ),
                            "evidence_ids": evidence_ids,
                            "repair_target": "",
                        }
                    )
            payload = {
                "verdicts": verdicts,
                "report_verdict": {
                    "status": "fail",
                    "severity": "error",
                    "rule_id": "public_editorial_quality.report_acceptance",
                    "hard_fail_class": "report_editorial_acceptance",
                    "reason": "The report needs more analytical depth.",
                    "evidence_ids": [],
                    "repair_target": "expert_comment",
                    "affected_item_id": target["public_item_id"],
                    "dimensions": {
                        "material_coverage": {
                            "status": "pass",
                            "reason": "Material findings remain represented.",
                        },
                        "analytical_depth": {
                            "status": "fail",
                            "reason": (
                                "The report repeats the finding without analysis."
                            ),
                        },
                        "distinctness": {
                            "status": "pass",
                            "reason": "The selected items remain distinct.",
                        },
                        "limitations": {
                            "status": "pass",
                            "reason": "The report retains its limitations.",
                        },
                    },
                },
            }
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(payload),
                parsed_json=payload,
                model=request.model,
            )

    issues = _public_editorial_semantic_review(
        runtime=runtime,
        artifacts=artifacts,
        ctx=runtime.ctx,
        openai_client=_LocalizedFailureClient(),
    )

    item_issue = next(
        issue for issue in issues if issue.public_item_id == target["public_item_id"]
    )
    report_issue = next(
        issue
        for issue in issues
        if issue.rule_id == "public_editorial_quality.report_acceptance"
    )
    assert item_issue.classification == "analyst_interpretation"
    assert report_issue.classification == "analyst_interpretation"
    assert report_issue.repair_eligible is True
    assert report_issue.repair_target == "expert_comment"


def test_report_level_repair_cannot_target_a_passing_item(tmp_path):
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    items = public_editorial_semantic_review_items(artifacts)
    payload = (
        _SemanticPassClient(items)
        .openai_chat_json(SimpleNamespace(model="test"), runtime.ctx)
        .parsed_json
    )
    target = next(item for item in items if item["artifact"] == "expert_comment")
    payload["report_verdict"].update(
        {
            "status": "fail",
            "severity": "error",
            "rule_id": "public_editorial_quality.report_acceptance",
            "hard_fail_class": "report_editorial_acceptance",
            "reason": "The report requires a targeted analytical correction.",
            "repair_target": "expert_comment",
            "affected_item_id": target["public_item_id"],
            "dimensions": {
                "material_coverage": {
                    "status": "pass",
                    "reason": "Material findings remain represented.",
                },
                "analytical_depth": {
                    "status": "fail",
                    "reason": "The report lacks a targeted implication.",
                },
                "distinctness": {
                    "status": "pass",
                    "reason": "The selected items remain distinct.",
                },
                "limitations": {
                    "status": "pass",
                    "reason": "The report retains its limitations.",
                },
            },
        }
    )

    with pytest.raises(AppError, match="failing or unresolved item verdict"):
        _validate_public_editorial_review_payload(
            payload,
            items,
            runtime.ctx,
            public_editorial_report_review_scope(artifacts, items),
        )


class _SemanticInvalidClient:
    def __init__(self) -> None:
        self.calls = 0

    def openai_chat_json(self, request, _ctx):
        self.calls += 1
        return OpenAIResponseResult(
            schema_version="1.0",
            text="{}",
            parsed_json={},
            model=request.model,
        )


class _SemanticRetryableClient:
    def openai_chat_json(self, _request, _ctx):
        raise AppError(
            code="provider_unavailable",
            message="Temporary provider outage",
            retryable=True,
        )


def test_retryable_public_editorial_provider_failure_propagates(tmp_path) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()

    with pytest.raises(AppError) as exc_info:
        _public_editorial_semantic_review(
            runtime=runtime,
            artifacts=artifacts,
            ctx=runtime.ctx,
            openai_client=_SemanticRetryableClient(),
        )

    assert exc_info.value.code == "provider_unavailable"
    assert exc_info.value.retryable is True


def _run_quality_review(
    *,
    runtime,
    dependencies,
    artifacts: dict,
    client,
    pack_name: str,
    capture=None,
    reuse=None,
):
    return _evaluate_and_store_public_editorial_quality(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=artifacts,
        pack_name=pack_name,
        ctx=runtime.ctx,
        openai_client=client,
        semantic_review_capture=capture,
        semantic_review_reuse=reuse,
    )


def test_public_editorial_review_reuses_terminal_pass_and_materializes_both_packs(
    tmp_path,
) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    client = _SemanticPassClient(public_editorial_semantic_review_items(artifacts))
    stored = []

    def store(request, _ctx):
        stored.append(request)
        return AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )

    dependencies = _deps(analysis_store_pack=store)
    capture: list[Any] = []

    first, first_path = _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
        capture=capture,
    )
    second, second_path = _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_after",
        reuse=capture[0],
    )

    assert first is not None and second is not None
    assert first.status == second.status
    assert first.issues == second.issues
    assert first_path == "public_editorial_quality_before"
    assert second_path == "public_editorial_quality_after"
    assert client.calls == 1
    assert [request.pack_name for request in stored] == [
        "public_editorial_quality_before",
        "public_editorial_quality_after",
    ]


def test_public_editorial_review_reuses_terminal_failure_without_reopening_it(
    tmp_path,
) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    client = _SemanticInvalidClient()
    dependencies = _deps(
        analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )
    )
    capture: list[Any] = []

    first, _ = _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
        capture=capture,
    )
    calls_after_first = client.calls
    second, _ = _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_after",
        reuse=capture[0],
    )

    assert first is not None and second is not None
    assert first.status == "fail"
    assert second.status == "fail"
    assert first.issues == second.issues
    semantic_issue = next(
        issue
        for issue in first.issues
        if issue.rule_id == "public_editorial_quality.semantic_review_unresolved"
    )
    assert "terminal=public_editorial_quality_review_invalid_json" in (
        semantic_issue.message
    )
    assert "inner=public_editorial_quality_report_review_incomplete" in (
        semantic_issue.message
    )
    assert client.calls >= 1
    assert client.calls == calls_after_first


def test_failed_public_review_retains_attempt_specific_coverage_diagnostics(tmp_path):
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    items = public_editorial_semantic_review_items(artifacts)

    class MissingItemClient(_SemanticPassClient):
        def openai_chat_json(self, request, ctx):
            response = super().openai_chat_json(request, ctx)
            response.parsed_json["verdicts"].pop()
            return OpenAIResponseResult(
                schema_version="1.0",
                text=json.dumps(response.parsed_json),
                parsed_json=response.parsed_json,
                model=request.model,
            )

    client = MissingItemClient(items)
    dependencies = _deps(
        analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )
    )
    review, _ = _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
    )

    assert review is not None and review.status == "fail"
    issue = next(
        item
        for item in review.issues
        if item.rule_id == "public_editorial_quality.semantic_review_unresolved"
    )
    assert f"missing_item_ids={items[-1]['public_item_id']}" in issue.message
    assert "primary:" in issue.message


def test_public_editorial_review_reuse_is_invalidated_by_content_changes(
    tmp_path,
) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    client = _SemanticPassClient(public_editorial_semantic_review_items(artifacts))
    dependencies = _deps(
        analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )
    )
    capture: list[Any] = []
    _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
        capture=capture,
    )
    changed = deepcopy(artifacts)
    changed["insights_final"][0]["text"] = "A materially different editorial claim."
    _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=changed,
        client=client,
        pack_name="public_editorial_quality_after",
        reuse=capture[0],
    )

    assert client.calls == 2


@pytest.mark.parametrize("change", ["evidence", "editorial_plan"])
def test_public_editorial_review_reuse_is_invalidated_by_evidence_context_changes(
    tmp_path, change
) -> None:
    runtime = _runtime(tmp_path)
    artifacts = _artifacts()
    client = _SemanticPassClient(public_editorial_semantic_review_items(artifacts))
    dependencies = _deps(
        analysis_store_pack=lambda request, _ctx: AnalysisPackPathResponse(
            schema_version="1.0", output_path=request.pack_name
        )
    )
    capture: list[Any] = []
    _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=deepcopy(artifacts),
        client=client,
        pack_name="public_editorial_quality_before",
        capture=capture,
    )
    changed = deepcopy(artifacts)
    if change == "evidence":
        changed["insights_final"][0]["evidence"] = "A different retained excerpt."
    else:
        changed["editorial_plan"]["themes"].append(
            {"theme": "New theme", "priority": 3, "evidence_ids": ["f3"]}
        )
    _run_quality_review(
        runtime=runtime,
        dependencies=dependencies,
        artifacts=changed,
        client=client,
        pack_name="public_editorial_quality_after",
        reuse=capture[0],
    )

    assert client.calls == 2


def test_after_review_cannot_replace_rejected_noop_editorial_failure() -> None:
    rejected = ValidationReport(
        schema_version="1.1",
        status="fail",
        severity="error",
        issues=[
            ValidationIssue(
                schema_version="1.0",
                message="The rejected candidate did not repair analytical depth.",
                severity="error",
                affected_section="insights_bundle",
                rule_id="public_editorial_quality.semantic_generic_copy",
            )
        ],
    )
    after_review = ValidationReport(
        schema_version="1.1", status="pass", severity="pass", issues=[]
    )

    merged = _merge_public_editorial_quality(
        rejected,
        after_review,
        replace_existing=False,
    )

    assert merged.status == "fail"
    assert any(
        issue.rule_id == "public_editorial_quality.semantic_generic_copy"
        for issue in merged.issues
    )


def test_reused_failed_review_does_not_duplicate_final_diagnostics() -> None:
    issue = ValidationIssue(
        schema_version="1.0",
        message="The insight repeats its finding.",
        severity="error",
        affected_section="insights_bundle",
        rule_id="public_editorial_quality.semantic_distinctness",
    )
    failed = ValidationReport(
        schema_version="1.1", status="fail", severity="error", issues=[issue]
    )

    merged = _merge_public_editorial_quality(failed, failed, replace_existing=False)

    assert merged.status == "fail"
    assert merged.severity == "error"
    assert merged.issues == [issue]


def test_unpromoted_after_review_keeps_distinct_editorial_failures() -> None:
    first = ValidationIssue(
        message="First insight repeats its finding.",
        severity="error",
        affected_section="insights_bundle",
        rule_id="public_editorial_quality.semantic_distinctness",
    )
    second = ValidationIssue(
        message="Second insight repeats its finding.",
        severity="error",
        affected_section="insights_bundle",
        rule_id="public_editorial_quality.semantic_distinctness",
    )
    initial = ValidationReport(
        schema_version="1.1", status="fail", severity="error", issues=[first]
    )
    after = ValidationReport(
        schema_version="1.1", status="fail", severity="error", issues=[second]
    )

    merged = _merge_public_editorial_quality(initial, after, replace_existing=False)

    assert merged.status == "fail"
    assert merged.issues == [first, second]


def test_public_editorial_review_identity_includes_source_fact_and_review_policy() -> (
    None
):
    base = {
        "source_identity": "source-a",
        "verified_fact_digest": "facts-a",
        "relevant_input_hash": "inputs-a",
        "configuration_policy_hash": "policy-a",
        "prompt_content_hash": "prompt-a",
        "execution_identity": "execution-a",
    }
    identity = _public_editorial_review_input_identity(**base)
    for field, value in (
        ("source_identity", "source-b"),
        ("verified_fact_digest", "facts-b"),
        ("relevant_input_hash", "inputs-b"),
        ("configuration_policy_hash", "policy-b"),
        ("prompt_content_hash", "prompt-b"),
        ("execution_identity", "execution-b"),
    ):
        changed = dict(base)
        changed[field] = value
        assert _public_editorial_review_input_identity(**changed) != identity
