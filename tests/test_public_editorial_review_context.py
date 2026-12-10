from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from src.contracts.soft_copy_claim_provenance import (
    SoftCopyClaimProvenance,
    soft_copy_claim_provenance_to_payload,
)
from src.generators.public_editorial_quality_generator import (
    public_editorial_semantic_review_items,
)
from src.orchestrators._report_analysis_orchestrator.validation import (
    _public_editorial_semantic_review,
)
from tests._test_report_analysis_generator._shared import _runtime
from tests.test_public_editorial_review_reuse import _SemanticPassClient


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
    assert "a small boundary wording difference" in " ".join(
        client.requests[0].system_prompt.lower().split()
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


def test_derived_advisory_context_maps_to_its_exact_summary_source():
    from tests.test_verified_facts_validation_authority import _authority_artifacts

    artifacts = deepcopy(_authority_artifacts())
    text = "Consumers reported a change in behavior."
    artifacts["summary"] = {"tldr": text, "executive_summary": "A different summary."}
    artifacts["executive_advisory"] = {
        "decision_brief": {
            "status": "generated",
            "strategic_context": text,
            "evidence_links": ["verified-fact:fact-1"],
            "evidence_links_by_item": {
                "strategic_context": [
                    {"text": text, "evidence_ids": ["verified-fact:fact-1"]}
                ]
            },
        }
    }
    item = next(
        item
        for item in public_editorial_semantic_review_items(artifacts)
        if item["public_item_id"]
        == "executive_advisory:decision_brief:strategic_context"
    )
    assert item["repair_target"] == "summary"
    assert item["repair_field"] == "summary.tldr"

    artifacts["executive_advisory"]["decision_brief"]["strategic_context"] = (
        "A different unsupported advisory claim."
    )
    artifacts["executive_advisory"]["decision_brief"]["evidence_links_by_item"][
        "strategic_context"
    ][0]["text"] = "A different unsupported advisory claim."
    item = next(
        item
        for item in public_editorial_semantic_review_items(artifacts)
        if item["public_item_id"]
        == "executive_advisory:decision_brief:strategic_context"
    )
    assert item["repair_target"] == ""


def test_editorial_materiality_instruction_is_scoped_to_verified_mode():
    from src.contracts.prompts import PromptLoadRequest, PromptRenderRequest
    from src.contracts.run_context import RunContext
    from src.services.prompt_service import load_prompt_set, render_prompt

    ctx = RunContext(schema_version="1.0", run_id="r", task_id="t", span_id="s")
    prompt = load_prompt_set(
        PromptLoadRequest(
            schema_version="1.0",
            namespace="report_vs/validate/public_editorial_quality",
            force_reload=True,
        ),
        ctx,
    )
    rendered = []
    for enabled in (True, False):
        value = render_prompt(
            PromptRenderRequest(
                schema_version="1.0",
                template=prompt.system,
                variables={"verified_mode": enabled},
            ),
            ctx,
        ).text
        rendered.append(" ".join(value.lower().split()))
    assert "a small boundary wording difference" in rendered[0]
    assert "reject substantive cohort changes, unsupported values" in rendered[0]
    assert "a small boundary wording difference" not in rendered[1]
