import hashlib
from dataclasses import replace

import pytest

from src.contracts.openai import OpenAIResponseResult
from src.contracts.regeneration import ArtifactRegenerationRequest
from src.contracts.soft_copy_claim_provenance import (
    SoftCopyClaimProvenance,
    soft_copy_claim_provenance_to_payload,
)
from src.contracts.validation import ValidationIssue
from src.generators.artifact_normalization import artifact_evidence_span_index
from src.generators.report_regeneration_generator import regenerate_artifacts
from src.generators.soft_copy_claim_provenance import build_soft_copy_claim_provenance
from src.generators.validation.regeneration_candidate import (
    validate_regeneration_candidate,
)
from src.orchestrators._report_analysis_orchestrator.regeneration_plan import (
    _build_regeneration_plan,
)
from src.orchestrators._report_analysis_orchestrator.validation import (
    _scope_validation_report,
)


def test_summary_map_issue_authorizes_its_exact_public_claim():
    text = "The leading cohort had 4.5+ daily attention."
    digest = hashlib.sha256(text.encode()).hexdigest()
    claim = SoftCopyClaimProvenance(
        schema_version="1.0",
        artifact_family="summary",
        claim_id=f"soft_copy:summary:{digest[:16]}",
        text_hash=digest,
        classification="factual",
        evidence_ids=("fact-1",),
        source_spans=(),
        producing_prompt_identity={"namespace": "report_vs/artifacts/summary"},
        generation_attempt=1,
        regeneration_attempt=0,
    )
    artifacts = {
        "summary": {
            "tldr": "Another retained finding.",
            "card_tldr_compact": text,
            "executive_summary": "Another retained finding.",
            "claim_evidence_map": [{"claim": text, "evidence_id": "fact-1"}],
        },
        "soft_copy_claim_provenance": soft_copy_claim_provenance_to_payload([claim]),
    }
    issue = ValidationIssue(
        rule_id="public_editorial_quality.semantic_material_dimension_omitted",
        affected_section="summary.claim_evidence_map:1.claim",
        entity_id="summary:summary:claim_evidence_map:1:claim",
        message="The cohort's unit is missing.",
        severity="error",
        repair_target="summary",
        violation_type="source_integrity",
        classification="factual_claim",
        evidence_ids=["fact-1"],
    )

    plan = _build_regeneration_plan(
        issues=[
            issue,
            replace(issue, entity_id="claim_ledgers:claim:1"),
        ],
        artifacts=artifacts,
        broad_retry_available=False,
        verified_mode=True,
    )

    assert set(plan.targets[0].allowed_paths) == {
        "summary.card_tldr_compact[claim_index=0]",
        "summary.claim_evidence_map[0].claim",
    }

    artifacts["summary"]["claim_evidence_map"][0]["evidence_id"] = "other-fact"
    conflicted = _build_regeneration_plan(
        issues=[issue],
        artifacts=artifacts,
        broad_retry_available=False,
        verified_mode=True,
    )
    assert not conflicted.targets
    assert conflicted.unmappable_issues

    artifacts["summary"]["claim_evidence_map"][0]["evidence_id"] = "fact-1"
    artifacts["summary"]["claim_evidence_map"].append(
        {"claim": text, "evidence_id": "fact-1"}
    )
    duplicate = _build_regeneration_plan(
        issues=[issue],
        artifacts=artifacts,
        broad_retry_available=False,
        verified_mode=True,
    )
    assert not duplicate.targets
    assert duplicate.unmappable_issues


def test_summary_map_subset_binding_can_be_corrected_without_promoting_evidence():
    text = "Prices led switching while assistant users were willing to pay."
    claim = SoftCopyClaimProvenance(
        schema_version="1.0",
        artifact_family="summary",
        claim_id="soft_copy:summary:combined",
        text_hash=hashlib.sha256(text.encode()).hexdigest(),
        classification="factual",
        evidence_ids=("fact-1", "fact-2"),
        source_spans=(),
        producing_prompt_identity={},
        generation_attempt=1,
        regeneration_attempt=0,
    )
    artifacts = {
        "summary": {
            "tldr": text,
            "executive_summary": text,
            "claim_evidence_map": [{"claim": text, "evidence_id": "fact-1"}],
        },
        "soft_copy_claim_provenance": soft_copy_claim_provenance_to_payload([claim]),
    }
    issue = ValidationIssue(
        rule_id="public_editorial_quality.semantic_review",
        affected_section="summary.claim_evidence_map:1.claim",
        entity_id="summary:summary:claim_evidence_map:1:claim",
        message="The combined claim is not supported by this one binding.",
        severity="error",
        repair_target="summary",
        evidence_ids=["fact-1"],
    )
    plan = _build_regeneration_plan(
        issues=[
            issue,
            replace(issue, entity_id="claim_ledgers:claim:1"),
            ValidationIssue(
                rule_id="grounding",
                affected_section="tldr",
                entity_id=claim.claim_id,
                message="The combined claim changes the population.",
                severity="error",
                evidence_ids=["fact-1", "fact-2"],
            ),
        ],
        artifacts=artifacts,
        broad_retry_available=False,
        verified_mode=True,
    )
    assert set(plan.targets[0].allowed_paths) == {
        "summary.tldr[claim_index=0]",
        "summary.executive_summary[claim_index=0]",
        "summary.claim_evidence_map[0].claim",
    }
    assert artifacts["summary"]["claim_evidence_map"][0]["evidence_id"] == "fact-1"


@pytest.mark.parametrize("overlong_first", [False, True])
@pytest.mark.parametrize("duplicate_copy", [False, True])
@pytest.mark.parametrize("partial_map", [False, True])
def test_summary_map_repair_updates_matching_public_copy_and_provenance(
    tmp_path, overlong_first, duplicate_copy, partial_map
):
    import json

    from tests._test_report_regeneration_generator._split_support_test_report_regeneration_generator import (  # noqa: E501
        _ctx,
        _current_artifacts,
        _evidence_packs,
        _FakeOpenAIClient,
        _FakePromptClient,
        _settings,
    )

    class Client(_FakeOpenAIClient):
        def openai_chat_json(self, req, ctx):
            del ctx
            self.calls.append(req)
            payload = {
                "claim_repair_proposal": {
                    "schema_version": "1.0",
                    "action": "replace",
                    "replacement_text": (
                        "The leading cohort had 4.5 hours of daily attention "
                        "while the other consumers accounted for the rest of the "
                        "total observed figure."
                        if overlong_first and len(self.calls) == 1
                        else "The leading cohort had 4.5 hours daily."
                    ),
                    "evidence_ids_used": ["f1", "f2"] if partial_map else ["f1"],
                }
            }
            return OpenAIResponseResult(
                schema_version="1.0", text=json.dumps(payload), parsed_json=payload
            )

    artifacts = _current_artifacts()
    evidence = _evidence_packs()
    old_text = "The leading cohort had 4.5 daily."
    artifacts["summary"] = {
        "tldr": old_text if duplicate_copy else "Another retained finding.",
        "card_tldr_compact": old_text,
        "executive_summary": "Another retained finding.",
        "claim_evidence_map": [
            {
                "claim": old_text,
                "evidence_id": "f1",
                "evidence": "Evidence text",
                "pages": [1],
            }
        ],
    }
    claims = build_soft_copy_claim_provenance(
        artifact_family="summary",
        text=artifacts["summary"]["tldr"]
        + " "
        + old_text
        + " Another retained finding.",
        declared_claims=[
            {
                "claim": text,
                "classification": "factual",
                "evidence_ids": ["f1", "f2"]
                if partial_map and text == old_text
                else ["f1"],
            }
            for text in ("Another retained finding.", old_text)
        ],
        evidence_span_index=artifact_evidence_span_index(
            doc_map=evidence["doc_map"], evidence_packs=evidence
        ),
        producing_prompt_identity={"namespace": "report_vs/artifacts/summary"},
        generation_attempt=1,
        regeneration_attempt=0,
    )
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        claims
    )
    issue = ValidationIssue(
        rule_id="public_editorial_quality.semantic_material_dimension_omitted",
        affected_section="summary.claim_evidence_map:1.claim",
        entity_id="summary:summary:claim_evidence_map:1:claim",
        message="The cohort's unit is missing.",
        severity="error",
        repair_target="summary",
        violation_type="source_integrity",
        classification="factual_claim",
        evidence_ids=["f1"],
    )
    plan = _build_regeneration_plan(
        issues=[issue, replace(issue, entity_id="claim_ledgers:claim:1")],
        artifacts=artifacts,
        broad_retry_available=False,
        verified_mode=True,
    )
    client = Client()
    result = regenerate_artifacts(
        ArtifactRegenerationRequest(
            report_id="report-1",
            report_name="report-1",
            attempt_index=1,
            plan=plan,
            current_artifacts=artifacts,
            doc_map=evidence["doc_map"],
            evidence_packs=evidence,
            settings=_settings(tmp_path),
            ctx=_ctx(),
            source_status=artifacts["source_status"],
            categories=["Category"],
        ),
        openai_client=client,
        prompt_client=_FakePromptClient(),
    )
    summary = result.updated_artifacts["summary"]
    assert summary["card_tldr_compact"] == "The leading cohort had 4.5 hours daily."
    assert summary["claim_evidence_map"][0]["claim"] == summary["card_tldr_compact"]
    assert summary["claim_evidence_map"][0]["evidence_id"] == "f1"
    assert summary["tldr"] == (
        "The leading cohort had 4.5 hours daily."
        if duplicate_copy
        else "Another retained finding."
    )
    assert len(client.calls) == (2 if overlong_first else 1)
    new_hash = hashlib.sha256(summary["card_tldr_compact"].encode()).hexdigest()
    retained = result.updated_artifacts["soft_copy_claim_provenance"]["claims"]
    assert any(
        claim["text_hash"] == new_hash
        and claim["evidence_ids"] == (["f1", "f2"] if partial_map else ["f1"])
        for claim in retained
    )
    assert all(
        claim["text_hash"] != hashlib.sha256(old_text.encode()).hexdigest()
        for claim in retained
    )
    integrity = validate_regeneration_candidate(
        current_artifacts=artifacts,
        candidate_artifacts=result.updated_artifacts,
        evidence_packs=evidence,
        ctx=_ctx(),
        planned_prompt_namespaces=("report_vs/artifacts/regenerate/summary",),
        actual_prompt_namespaces=tuple(result.prompt_namespaces),
    )
    scope = _scope_validation_report(
        before=artifacts,
        after=result.updated_artifacts,
        plan=plan,
        verified_derived_roots=integrity.verified_derived_roots,
    )
    assert scope.status == "pass", [issue.affected_section for issue in scope.issues]
    if duplicate_copy:
        narrowed_target = replace(
            plan.targets[0],
            allowed_paths=[
                path
                for path in plan.targets[0].allowed_paths
                if not path.startswith("summary.tldr[")
            ],
        )
        narrowed = _scope_validation_report(
            before=artifacts,
            after=result.updated_artifacts,
            plan=replace(plan, targets=[narrowed_target]),
            verified_derived_roots=integrity.verified_derived_roots,
        )
        assert narrowed.status == "fail"
