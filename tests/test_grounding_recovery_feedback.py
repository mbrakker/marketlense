"""Grounding recovery must carry actionable feedback and original authority."""

from copy import deepcopy
from types import SimpleNamespace

from src.contracts.validation import ValidationRequest
from src.generators.validation.grounding import grounding_payload, run_grounding_check
from tests._test_validation_generator._shared import (
    FakeOpenAI,
    FakePromptClient,
    _ctx,
    _settings,
)
from tests.test_grounding_recovery_diagnostics import _raw_grounding_check
from tests.test_verified_facts_validation_authority import (
    SOURCE_IDENTITY,
    _fact,
    _packs,
    _report,
    _verified_artifacts,
)


def test_grounding_recovery_identifies_conflicting_item_and_dimension(tmp_path):
    fact = _fact()
    artifacts = _verified_artifacts(fact=fact)
    request = ValidationRequest(
        schema_version="1.0",
        report_id="verified-recovery-conflict",
        report=_report(),
        artifacts=artifacts,
        evidence_packs=_packs(fact),
        source_id=SOURCE_IDENTITY,
        validation_mode="verified_facts",
    )
    payload = grounding_payload(request, artifacts)
    entries = payload["retained_claims_to_ground"] + payload["public_factual_items"]
    item = payload["public_factual_items"][-1]
    checks = [
        _raw_grounding_check(
            entry["item_id"],
            entry["text"],
            "entailed",
            classification=entry.get("declared_classification", "factual_claim"),
        )
        for entry in entries
    ]
    invalid = deepcopy(checks)
    target = next(check for check in invalid if check["item_id"] == item["item_id"])
    target["protected_facts"]["geography"] = {
        "claim_value": "publisher's own products",
        "evidence_value": "United States",
        "status": "unknown",
    }

    class RecordingPromptClient(FakePromptClient):
        def __init__(self):
            self.rendered = []

        def render_prompt(self, prompt_request, ctx):
            self.rendered.append(
                (prompt_request.template.path, dict(prompt_request.variables))
            )
            return super().render_prompt(prompt_request, ctx)

    client = RecordingPromptClient()
    issues = run_grounding_check(
        request=request,
        settings=_settings(tmp_path),
        grounding_use_vector_store=False,
        evidence_texts=[],
        evidence_windows=[],
        prompt_client=client,
        openai_client=FakeOpenAI(
            {"checks": invalid}, {"checks": checks}, complete_grounding_contract=False
        ),
        ctx=_ctx(),
        source_id=SOURCE_IDENTITY,
        prompt_family_reuse_reader=lambda *_args: SimpleNamespace(
            reusable=False, output_payload=None, reason="test_recovery_diagnostics"
        ),
    )
    assert issues == []
    repair_variables = next(
        variables
        for path, variables in client.rendered
        if path == "report_vs/structured_output/repair/system"
    )
    assert item["item_id"] in repair_variables["schema_errors"]
    assert "geography" in repair_variables["schema_errors"]
    assert repair_variables["grounding_authority_instructions"] == "system"
