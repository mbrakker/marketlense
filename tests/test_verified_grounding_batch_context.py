from __future__ import annotations

import json
from copy import deepcopy

import pytest

from src.contracts.validation import ValidationRequest
from src.generators.claim_validation_generator import (
    retained_claim_semantic_inputs,
    validate_retained_claims,
)
from src.generators.validation.grounding import (
    _grounding_batch_prompt_variables,
    _grounding_batches,
    _split_grounding_batch,
    grounding_payload,
)
from src.utils.cache_utils import sha256_json
from src.utils.errors import AppError
from src.utils.verified_facts import canonical_evidence_map
from tests.test_verified_facts_validation_authority import (
    SOURCE_IDENTITY,
    _fact,
    _fact_variant,
    _insight,
    _metric,
    _packs_for_facts,
    _report,
    _verified_artifacts,
)


def test_grounding_mode_is_available_to_shared_prompt_without_changing_legacy():
    batch = [({"public_factual_items": [], "retained_claims_to_ground": []}, [])]
    verified = _grounding_batch_prompt_variables(
        batch, evidence_texts=[], authority_policy="verified", verified_mode=True
    )[0]
    legacy = _grounding_batch_prompt_variables(
        batch, evidence_texts=[], authority_policy="legacy", verified_mode=False
    )[0]
    assert verified["verified_mode"] == "true"
    assert legacy["verified_mode"] == ""


def test_verified_prompt_deduplicates_only_identical_evidence_with_all_pages():
    shared = {
        "evidence_id": "verified-fact:fact-1",
        "text_hash": "hash-a",
        "source_pack": "verified_facts",
        "text": "The complete source-backed fact.",
    }
    refs = [
        {**shared, "page": None},
        {**shared, "page": 2},
        {**shared, "page": 4},
        {**shared, "page": 5, "text": "A distinct source excerpt."},
        {**shared, "page": 6, "evidence_id": "verified-fact:fact-2"},
        {**shared, "page": 7, "text_hash": ""},
        {**shared, "page": 8, "source_identity": "different-source"},
    ]
    original = {
        "public_factual_items": [],
        "retained_claims_to_ground": [
            {"item_id": "claim-1", "retained_evidence": refs}
        ],
        "canonical_verified_facts": {
            "fact-1": {"statement": "Complete fact."},
            "fact-2": {"statement": "Another complete fact."},
        },
    }
    before = deepcopy(original)
    variables = _grounding_batch_prompt_variables(
        [(original, [])],
        evidence_texts=[],
        authority_policy="verified",
        verified_mode=True,
    )[0]
    rendered = json.loads(variables["report_json"])
    evidence = rendered["retained_claims_to_ground"][0]["retained_evidence"]
    assert evidence == [
        {**shared, "pages": [None, 2, 4]},
        {**shared, "page": 5, "text": "A distinct source excerpt."},
        {**shared, "page": 6, "evidence_id": "verified-fact:fact-2"},
        {**shared, "page": 7, "text_hash": ""},
        {**shared, "page": 8, "source_identity": "different-source"},
    ]
    assert rendered["canonical_verified_facts"] == original["canonical_verified_facts"]
    assert original == before
    legacy = _grounding_batch_prompt_variables(
        [(original, [])],
        evidence_texts=[],
        authority_policy="legacy",
        verified_mode=False,
    )[0]
    assert json.loads(legacy["report_json"]) == original


def test_verified_batch_keeps_insight_copy_context_without_changing_authority():
    fact = _fact()
    insight = _insight(metric=fact["metric"])
    insight.update(
        so_what="This finding changes the planning context.",
        now_what="Use the estimate only for the relevant buyer population.",
    )
    artifacts = _verified_artifacts(insight=insight, fact=fact)
    request = ValidationRequest(
        schema_version="1.0",
        report_id="verified-authority",
        report=_report(),
        artifacts=artifacts,
        evidence_packs=_packs_for_facts([fact]),
        source_id=SOURCE_IDENTITY,
        validation_mode="verified_facts",
    )
    payload = grounding_payload(request, artifacts, retained_claim_inputs=[])
    split = _split_grounding_batch((payload, []))
    items = [item for batch, _ in split for item in batch["public_factual_items"]]
    recommendation = next(
        item for item in items if item["item_id"].endswith(":now_what")
    )
    assert recommendation["public_copy_context"] == {
        "text": insight["text"],
        "so_what": insight["so_what"],
        "now_what": insight["now_what"],
    }
    assert recommendation["evidence_ids"] == ["verified-fact:fact-1"]
    assert all(
        batch["canonical_verified_facts"] == {"fact-1": fact}
        for batch, _ in split
        if recommendation in batch["public_factual_items"]
    )
    variables = _grounding_batch_prompt_variables(
        split,
        evidence_texts=[],
        authority_policy="verified_facts",
        verified_mode=True,
    )
    rendered_items = [
        item
        for variable_set in variables
        for item in json.loads(variable_set["report_json"])["public_factual_items"]
    ]
    assert recommendation in rendered_items


def test_verified_grounding_receives_digest_bound_visual_reading():
    fact = _fact()
    reading = {
        "schema_version": "1.0",
        "source_identity": SOURCE_IDENTITY,
        "pages": [
            {
                "physical_page": 4,
                "observations": ["Full source context."],
                "uncertainties": [],
            }
        ],
    }
    fact["provenance"]["source_reading"] = reading
    fact["provenance"]["source_reading_digest"] = sha256_json(reading)
    artifacts = _verified_artifacts(insight=_insight(metric=fact["metric"]), fact=fact)
    request = ValidationRequest(
        schema_version="1.0",
        report_id="verified-authority",
        report=_report(),
        artifacts=artifacts,
        evidence_packs=_packs_for_facts([fact]),
        source_id=SOURCE_IDENTITY,
        validation_mode="verified_facts",
    )
    payload = grounding_payload(request, artifacts, retained_claim_inputs=[])
    split = _grounding_batches(payload, [], verified_mode=True)
    variables = _grounding_batch_prompt_variables(
        split, evidence_texts=[], authority_policy="verified_facts", verified_mode=True
    )
    facts = [
        json.loads(v["report_json"])["canonical_verified_facts"] for v in variables
    ]
    assert any(
        f.get("fact-1", {}).get("provenance", {}).get("source_reading") == reading
        for f in facts
    )


def test_verified_grounding_batches_preserve_referenced_multi_fact_qualifiers():
    first = _fact()
    second = _fact_variant(
        fact_id="fact-2",
        page=7,
        statement="Views reached 18m among all respondents in 2026 H2.",
        metric=_metric(
            observations=[
                {
                    "label": "Views",
                    "value": "18m",
                    "unit": "views",
                    "timeframe": "2026 H2",
                    "population": "all respondents",
                    "methodology": {"weighting": "raw"},
                }
            ]
        ),
    )
    unrelated = _fact_variant(
        fact_id="fact-3",
        page=9,
        statement="Retention reached 61% among returning users in 2026.",
        metric=_metric(),
    )
    multi_fact_insight = _insight(metric=first["metric"])
    multi_fact_insight.update(
        {
            "id": "multi-fact",
            "text": (
                "Adoption reached 42% among buyers and views reached 18m "
                "among all respondents in 2026."
            ),
            "evidence_id": "verified-fact:fact-1",
            "evidence_ids": ["verified-fact:fact-1", "verified-fact:fact-2"],
            "pages": [4, 7],
            "evidence_spans": [
                {
                    "evidence_id": "verified-fact:fact-1",
                    "source_pack": "verified_facts",
                    "page": 4,
                    "text": first["statement"],
                    "source_identity": SOURCE_IDENTITY,
                },
                {
                    "evidence_id": "verified-fact:fact-2",
                    "source_pack": "verified_facts",
                    "page": 7,
                    "text": second["statement"],
                    "source_identity": SOURCE_IDENTITY,
                },
            ],
        }
    )
    artifacts = _verified_artifacts(fact=first)
    artifacts["verified_facts"] = [first, second, unrelated]
    artifacts["insights_final"] = [multi_fact_insight]
    facts = [first, second, unrelated]
    evidence_packs = _packs_for_facts(facts)
    request = ValidationRequest(
        schema_version="1.0",
        report_id="verified-authority",
        report=_report(),
        artifacts=artifacts,
        evidence_packs=evidence_packs,
        source_id=SOURCE_IDENTITY,
        validation_mode="verified_facts",
    )
    package = validate_retained_claims(
        artifacts,
        evidence_packs,
        source_identity=SOURCE_IDENTITY,
        verified_facts_only=True,
    )
    semantic_inputs = retained_claim_semantic_inputs(
        package,
        evidence_packs,
        source_identity=SOURCE_IDENTITY,
    )
    payload = grounding_payload(
        request,
        artifacts,
        retained_claim_inputs=semantic_inputs,
    )
    batches = _grounding_batches(payload, semantic_inputs)
    assert len(batches) == 1
    batch_payload, batch_inputs = batches[0]
    assert batch_inputs == semantic_inputs
    assert batch_payload["canonical_verified_facts"] == {
        "fact-1": first,
        "fact-2": second,
    }
    assert "fact-3" not in batch_payload["canonical_verified_facts"]
    assert any(
        entry["evidence_ids"] == ["verified-fact:fact-1", "verified-fact:fact-2"]
        for entry in batch_payload["public_factual_items"]
    )

    variables = _grounding_batch_prompt_variables(
        batches,
        evidence_texts=tuple(
            canonical_evidence_map({fact["fact_id"]: fact for fact in facts}).values()
        ),
        authority_policy="verified_facts",
        verified_mode=True,
    )[0]
    rendered_batch = json.loads(variables["report_json"])

    assert variables["evidence_json"] == "[]"
    assert rendered_batch["canonical_verified_facts"] == {
        "fact-1": first,
        "fact-2": second,
    }
    assert (
        rendered_batch["canonical_verified_facts"]["fact-2"]["metric"]
        == second["metric"]
    )
    assert (
        rendered_batch["canonical_verified_facts"]["fact-2"]["provenance"][
            "source_truth_notes_by_page"
        ]["7"]
        in variables["report_json"]
    )
    assert unrelated["statement"] not in variables["report_json"]

    invalid_artifacts = deepcopy(artifacts)
    invalid_artifacts["insights_final"][0]["evidence_ids"] = [
        "verified-fact:fact-1",
        "verified-fact:missing",
    ]
    with pytest.raises(AppError) as exc_info:
        grounding_payload(
            request,
            invalid_artifacts,
            retained_claim_inputs=semantic_inputs,
        )
    assert exc_info.value.code == "verified_fact_snapshot_invalid"
