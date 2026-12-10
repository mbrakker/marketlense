from __future__ import annotations

import hashlib

import pytest

from src.contracts.protected_facts import PROTECTED_FACT_DIMENSIONS
from src.contracts.soft_copy_claim_provenance import (
    SoftCopyClaimProvenance,
    soft_copy_claim_provenance_to_payload,
)
from src.contracts.validation import ValidationRequest
from src.generators.validation.grounding import (
    grounding_issue_severity,
    grounding_payload,
    run_grounding_check,
)
from src.generators.validation.shared import section_policy
from tests._test_validation_generator._shared import (
    FakeOpenAI,
    FakePromptClient,
    _ctx,
    _report,
    _settings,
)


def _artifacts_for(section: str, text: str) -> dict:
    artifacts = {
        "insights_final": [
            {
                "id": "insight-1",
                "text": "Wallet adoption rose among surveyed consumers.",
                "evidence_id": "evidence-1",
                "evidence": "Wallet adoption rose among surveyed consumers.",
                "so_what": (
                    "This makes wallet coverage a more important journey consideration."
                ),
                "now_what": (
                    "Brands should reconsider treating wallet coverage as experimental."
                ),
            }
        ],
        "expert_comment": (
            "The shift makes wallet coverage a more important journey consideration."
        ),
        "linkedin_post": (
            "Brands should reconsider treating wallet coverage as experimental."
        ),
    }
    if section == "expert_comment":
        artifacts["expert_comment"] = text
    elif section == "linkedin_post":
        artifacts["linkedin_post"] = text
    elif section.endswith(".so_what"):
        artifacts["insights_final"][0]["so_what"] = text
    elif section.endswith(".now_what"):
        artifacts["insights_final"][0]["now_what"] = text
    return artifacts


def _issues(tmp_path, *, section: str, entry: dict | None = None):
    text = (
        entry["text"]
        if entry is not None
        else ("Brands should reconsider treating wallet coverage as experimental.")
    )
    artifacts = _artifacts_for(section, text)
    request = ValidationRequest(
        schema_version="1.0",
        report_id="editorial-grounding",
        report=_report(),
        artifacts=artifacts,
        evidence_packs={},
        vector_store_id=None,
    )
    payload = grounding_payload(request, artifacts)
    section_aliases = {
        "insights_final[0].so_what": "insights:insight-1.so_what",
        "insights_final[0].now_what": "insights:insight-1.now_what",
    }
    target_section = section_aliases.get(section, section)
    checks = []
    unsupported = []
    for item in payload["public_factual_items"]:
        item_id = str(item["item_id"])
        item_section = str(item["section"])
        is_target = item_section == target_section
        item_entry = entry if is_target else None
        outcome = (
            str(item_entry.get("entailment_outcome") or "")
            if item_entry is not None
            else "entailed"
        )
        classification = (
            str(item_entry.get("classification") or "")
            if item_entry is not None
            else str(item.get("declared_classification") or "factual_claim")
        )
        reason = str(
            item_entry.get("reason")
            if item_entry is not None
            else "The linked source evidence supports this item."
        )
        check = {
            "item_id": item_id,
            "classification": classification,
            "entailment_outcome": outcome,
            "violation_type": (
                str(item_entry.get("violation_type") or "")
                if item_entry is not None
                else "none"
            ),
            "proposition_status": (
                "compatible" if outcome == "entailed" else "unknown"
            ),
            "protected_facts": {
                dimension: {
                    "claim_value": None,
                    "evidence_value": None,
                    "status": "unknown",
                }
                for dimension in PROTECTED_FACT_DIMENSIONS
            },
            "reason": reason,
        }
        if not check["violation_type"]:
            check["violation_type"] = (
                "none" if outcome == "entailed" else "not_established"
            )
        checks.append(check)
        if is_target and entry is not None and outcome != "entailed":
            unsupported.append({"item_id": item_id})
    # The provider owns one raw verdict per item.  Section/text and the
    # derived unsupported projection are attached only by production code.
    unsupported.clear()
    return run_grounding_check(
        request=request,
        settings=_settings(tmp_path),
        grounding_use_vector_store=False,
        evidence_texts=["Wallet adoption rose among surveyed consumers."],
        evidence_windows=[],
        prompt_client=FakePromptClient(),
        openai_client=FakeOpenAI(
            grounding_payload={"checks": checks},
            complete_grounding_contract=False,
        ),
        ctx=_ctx(),
    )


def test_grounding_payload_retains_final_insight_implications() -> None:
    payload = grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="editorial-grounding",
            report=_report(),
            artifacts=_artifacts_for("expert_comment", "Expert comment."),
            evidence_packs={},
            vector_store_id=None,
        ),
        _artifacts_for("expert_comment", "Expert comment."),
    )

    assert payload["insights_final"][0]["so_what"]
    assert payload["insights_final"][0]["now_what"]
    audited_ids = {item["item_id"] for item in payload["public_factual_items"]}
    assert {
        "insight:insight-1:text",
        "insight:insight-1:so_what",
        "insight:insight-1:now_what",
        "expert_comment",
        "linkedin_post",
        "metadata:title",
    } <= audited_ids
    public_items = {
        item["section"]: item
        for item in payload["public_factual_items"]
        if item["section"].startswith("insights:")
    }
    assert public_items["insights:insight-1.so_what"]["declared_classification"] == (
        "analyst_interpretation"
    )
    assert public_items["insights:insight-1.now_what"]["declared_classification"] == (
        "prescriptive_recommendation"
    )


def test_grounding_payload_keeps_all_verified_fact_ids_for_a_comparison():
    from copy import deepcopy
    from dataclasses import replace

    from src.generators.validation.grounding import grounding_payload

    primary = deepcopy(_artifacts_for("expert_comment", "Expert comment."))
    primary["verified_facts"] = [
        {
            "schema_version": "1.0",
            "fact_id": "north-america",
            "statement": "North America lists In-App at 128.",
            "metric": {
                "label": "North America In-App",
                "value": "128",
                "unit": "index",
            },
            "qualifiers": [],
            "source_identity": "frozen-report|pdf-sha256:" + "a" * 64,
            "source_pdf_sha256": "a" * 64,
            "supporting_physical_pages": [8],
            "verification_outcome": "verified",
            "provenance": {
                "inspected_physical_pages": [8],
                "source_truth_notes_by_page": {
                    "8": "North America lists In-App at 128."
                },
            },
        },
        {
            "schema_version": "1.0",
            "fact_id": "apac",
            "statement": "APAC lists In-App at 131.",
            "metric": {"label": "APAC In-App", "value": "131", "unit": "index"},
            "qualifiers": [],
            "source_identity": "frozen-report|pdf-sha256:" + "a" * 64,
            "source_pdf_sha256": "a" * 64,
            "supporting_physical_pages": [9],
            "verification_outcome": "verified",
            "provenance": {
                "inspected_physical_pages": [9],
                "source_truth_notes_by_page": {"9": "APAC lists In-App at 131."},
            },
        },
    ]
    primary["insights_final"] = [
        {
            "id": "north-america",
            "text": "North America has the same top environment as APAC.",
            "evidence_id": "verified-fact:north-america",
            "evidence_ids": ["verified-fact:north-america", "verified-fact:apac"],
            "metric": {
                "label": "North America In-App",
                "value": "128",
                "unit": "index",
            },
            "evidence_spans": [
                {
                    "evidence_id": "verified-fact:north-america",
                    "source_pack": "verified_facts",
                    "page": 8,
                    "text": "North America lists In-App at 128.",
                    "source_identity": "frozen-report|pdf-sha256:" + "a" * 64,
                },
                {
                    "evidence_id": "verified-fact:apac",
                    "source_pack": "verified_facts",
                    "page": 9,
                    "text": "APAC lists In-App at 131.",
                    "source_identity": "frozen-report|pdf-sha256:" + "a" * 64,
                },
            ],
            "pages": [8, 9],
        }
    ]
    # The fixture helper's normal-mode evidence packs are intentionally not
    # reused here; verified grounding receives its canonical pack through the
    # request and must expose both fact identities in the public inventory.
    from src.utils.verified_facts import canonical_verified_evidence_packs

    fact_one = primary["verified_facts"][0]
    facts_by_id = {fact["fact_id"]: fact for fact in primary["verified_facts"]}
    packs = canonical_verified_evidence_packs(facts_by_id)

    request = ValidationRequest(
        schema_version="1.0",
        report_id="multi-fact-grounding",
        report=replace(_report(), time_period="2026"),
        artifacts=primary,
        evidence_packs=packs,
        source_id=fact_one["source_identity"],
        validation_mode="verified_facts",
    )
    payload = grounding_payload(request, primary)
    item = next(
        item
        for item in payload["public_factual_items"]
        if item["item_id"] == "insight:north-america:text"
    )

    assert item["evidence_ids"] == [
        "verified-fact:north-america",
        "verified-fact:apac",
    ]
    period = next(
        item
        for item in payload["public_factual_items"]
        if item["item_id"] == "metadata:time_period"
    )
    assert period["text"] == "Data period: 2026"
    assert set(period["evidence_ids"]) == {
        "verified-fact:north-america",
        "verified-fact:apac",
    }


def test_grounding_payload_does_not_infer_a_secondary_fact_without_binding():
    from copy import deepcopy

    from src.generators.validation.grounding import grounding_payload
    from src.utils.verified_facts import canonical_verified_evidence_packs

    source_identity = "frozen-report|pdf-sha256:" + "b" * 64
    facts = {
        "north-america": {
            "schema_version": "1.0",
            "fact_id": "north-america",
            "statement": "North America lists In-App at 128.",
            "metric": {
                "label": "North America In-App",
                "value": "128",
                "unit": "index",
            },
            "qualifiers": [],
            "source_identity": source_identity,
            "source_pdf_sha256": "b" * 64,
            "supporting_physical_pages": [8],
            "verification_outcome": "verified",
            "provenance": {
                "inspected_physical_pages": [8],
                "source_truth_notes_by_page": {
                    "8": "North America lists In-App at 128."
                },
            },
        },
        "apac": {
            "schema_version": "1.0",
            "fact_id": "apac",
            "statement": "APAC lists In-App at 131.",
            "metric": {"label": "APAC In-App", "value": "131", "unit": "index"},
            "qualifiers": [],
            "source_identity": source_identity,
            "source_pdf_sha256": "b" * 64,
            "supporting_physical_pages": [9],
            "verification_outcome": "verified",
            "provenance": {
                "inspected_physical_pages": [9],
                "source_truth_notes_by_page": {"9": "APAC lists In-App at 131."},
            },
        },
    }
    artifacts = deepcopy(_artifacts_for("expert_comment", "Expert comment."))
    artifacts["verified_facts"] = list(facts.values())
    artifacts["insights_final"] = [
        {
            "id": "north-america",
            "text": "North America has a top listed video environment.",
            "evidence_id": "verified-fact:north-america",
            "metric": facts["north-america"]["metric"],
            "pages": [8],
        }
    ]
    request = ValidationRequest(
        schema_version="1.0",
        report_id="single-fact-grounding",
        report=_report(),
        artifacts=artifacts,
        evidence_packs=canonical_verified_evidence_packs(facts),
        source_id=source_identity,
        validation_mode="verified_facts",
    )

    payload = grounding_payload(request, artifacts)
    item = next(
        item
        for item in payload["public_factual_items"]
        if item["item_id"] == "insight:north-america:text"
    )

    assert item["evidence_ids"] == ["verified-fact:north-america"]
    assert "APAC lists In-App at 131." not in item["retained_evidence"]


def test_noncontradictory_insight_editorial_copy_is_not_a_grounding_blocker() -> None:
    section = "insights:insight-1.so_what"
    policy = section_policy(section)

    assert policy == "soft"
    assert (
        grounding_issue_severity(
            section_policy_value=policy,
            classification="analyst_interpretation",
            violation_type="not_established",
            text="This could change how teams frame wallet coverage.",
        )
        == "info"
    )
    assert (
        grounding_issue_severity(
            section_policy_value=policy,
            classification="analyst_interpretation",
            violation_type="contradicted",
            text="Wallet adoption declined.",
        )
        == "error"
    )


def test_grounding_payload_uses_retained_soft_claim_ids_for_exact_sentences() -> None:
    sentences = ["Supported sibling.", "Unsupported claim.", "Last sibling."]
    claims = [
        SoftCopyClaimProvenance(
            schema_version="1.0",
            artifact_family="expert_comment",
            claim_id=f"soft_copy:expert_comment:grounding:{index}",
            text_hash=hashlib.sha256(sentence.encode()).hexdigest(),
            classification="interpretive",
            evidence_ids=("evidence-1",),
            source_spans=(),
            producing_prompt_identity={
                "namespace": "report_vs/artifacts/expert_comment"
            },
            generation_attempt=1,
            regeneration_attempt=0,
        )
        for index, sentence in enumerate(sentences, start=1)
    ]
    artifacts = _artifacts_for("expert_comment", " ".join(sentences))
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        claims
    )
    payload = grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="editorial-grounding",
            report=_report(),
            artifacts=artifacts,
            evidence_packs={},
            vector_store_id=None,
        ),
        artifacts,
    )

    assert claims[1].claim_id in {
        item["item_id"] for item in payload["public_factual_items"]
    }


def test_grounding_inventory_preserves_initialism_claims_and_recommendation_type() -> (
    None
):
    sentences = [
        "U.S. revenue rose in the survey.",
        "MarketLense recommends comparing the cohorts separately.",
    ]
    claims = [
        SoftCopyClaimProvenance(
            schema_version="1.0",
            artifact_family="expert_comment",
            claim_id=f"soft_copy:expert_comment:grounding:{index}",
            text_hash=hashlib.sha256(sentence.encode()).hexdigest(),
            classification=classification,
            evidence_ids=("evidence-1",),
            source_spans=(),
            producing_prompt_identity={
                "namespace": "report_vs/artifacts/expert_comment"
            },
            generation_attempt=1,
            regeneration_attempt=0,
        )
        for index, (sentence, classification) in enumerate(
            zip(sentences, ("factual", "recommendation"), strict=True), start=1
        )
    ]
    artifacts = _artifacts_for("expert_comment", " ".join(sentences))
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        claims
    )
    payload = grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="editorial-grounding",
            report=_report(),
            artifacts=artifacts,
            evidence_packs={},
            vector_store_id=None,
        ),
        artifacts,
    )
    audited = [
        item
        for item in payload["public_factual_items"]
        if item["section"] == "expert_comment"
    ]

    assert [(item["item_id"], item["declared_classification"]) for item in audited] == [
        (claims[0].claim_id, "factual_claim"),
        (claims[1].claim_id, "prescriptive_recommendation"),
    ]


def test_grounding_preserves_declared_claim_with_capitalized_initialism() -> None:
    from src.generators.public_editorial_quality_generator import (
        public_editorial_semantic_review_items,
    )

    texts = [
        "For 2018E, U.S. Pay TV revenue was estimated at $98.1 billion.",
        "The report also describes advertising.",
    ]
    claims = [
        SoftCopyClaimProvenance(
            schema_version="1.0",
            artifact_family="expert_comment",
            claim_id=f"soft_copy:expert_comment:test:{index}",
            text_hash=hashlib.sha256(text.encode()).hexdigest(),
            classification="factual",
            evidence_ids=(f"evidence-{index}",),
            source_spans=(),
            producing_prompt_identity={},
            generation_attempt=1,
            regeneration_attempt=0,
        )
        for index, text in enumerate(texts, start=1)
    ]
    artifacts = _artifacts_for("expert_comment", " ".join(texts))
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        claims
    )
    payload = grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="editorial-grounding",
            report=_report(),
            artifacts=artifacts,
            evidence_packs={},
            vector_store_id=None,
        ),
        artifacts,
    )
    audited = [
        (item["item_id"], item["text"], item["evidence_ids"])
        for item in payload["public_factual_items"]
        if item["section"] == "expert_comment"
    ]
    assert audited == [
        (claims[0].claim_id, texts[0], ["evidence-1"]),
        (claims[1].claim_id, texts[1], ["evidence-2"]),
    ]
    reviewed = [
        (item["public_item_id"], item["text"], item["evidence_ids"])
        for item in public_editorial_semantic_review_items(artifacts)
        if item["artifact"] == "expert_comment"
    ]
    assert reviewed == audited


def test_grounding_does_not_merge_uncovered_copy_into_retained_claim() -> None:
    claim = "Sales rose."
    artifacts = _artifacts_for("expert_comment", f"{claim} Costs rose.")
    artifacts["soft_copy_claim_provenance"] = soft_copy_claim_provenance_to_payload(
        [
            SoftCopyClaimProvenance(
                schema_version="1.0",
                artifact_family="expert_comment",
                claim_id="soft_copy:expert_comment:one",
                text_hash=hashlib.sha256(claim.encode()).hexdigest(),
                classification="factual",
                evidence_ids=("evidence-1",),
                source_spans=(),
                producing_prompt_identity={},
                generation_attempt=1,
                regeneration_attempt=0,
            )
        ]
    )
    payload = grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="editorial-grounding",
            report=_report(),
            artifacts=artifacts,
            evidence_packs={},
            vector_store_id=None,
        ),
        artifacts,
    )
    items = [
        item
        for item in payload["public_factual_items"]
        if item["section"] == "expert_comment"
    ]
    assert len(items) == 1
    assert items[0]["provenance_error"] == "grounding_public_claim_provenance_invalid"
    assert items[0]["evidence_ids"] == []


def test_grounding_failure_retains_atomic_public_item_id(tmp_path) -> None:
    text = "Wallet coverage will certainly determine conversion."

    issues = _issues(
        tmp_path,
        section="insights_final[0].so_what",
        entry={
            "section": "insights_final[0].so_what",
            "text": text,
            "classification": "analyst_interpretation",
            "entailment_outcome": "not_established",
            "violation_type": "unsupported_certainty",
            "reason": "The sentence adds unsupported certainty.",
        },
    )

    assert len(issues) == 1
    assert issues[0].entity_id == "insight:insight-1:so_what"


def test_grounding_check_fails_closed_when_a_check_omits_classification(
    tmp_path,
) -> None:
    issues = _issues(
        tmp_path,
        section="expert_comment",
        entry={
            "section": "expert_comment",
            "text": "Brands should reconsider wallet coverage.",
            "classification": "",
            "entailment_outcome": "entailed",
            "reason": "The wording is supported.",
        },
    )

    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert issues[0].violation_type == "validation_grounding_invalid_json"
    assert "schema_enum_mismatch" in issues[0].message


@pytest.mark.parametrize(
    "section",
    (
        "expert_comment",
        "linkedin_post",
        "insights_final[0].so_what",
        "insights_final[0].now_what",
    ),
)
def test_grounding_accepts_evidence_traceable_editorial_interpretation(
    tmp_path, section: str
) -> None:
    assert _issues(tmp_path, section=section) == []


@pytest.mark.parametrize(
    ("section", "classification", "violation_type", "text", "expected_severity"),
    (
        (
            "expert_comment",
            "analyst_interpretation",
            "unsupported_causal_outcome",
            "Wallet coverage will cause conversion to rise.",
            "error",
        ),
        (
            "linkedin_post",
            "prescriptive_recommendation",
            "unsupported_operational_or_financial_benefit",
            "Prioritising wallets will reduce CAC by 20%.",
            "error",
        ),
        (
            "insights_final[0].so_what",
            "analyst_interpretation",
            "unsupported_certainty",
            "Wallet coverage will certainly determine conversion.",
            "info",
        ),
        (
            "insights_final[0].now_what",
            "prescriptive_recommendation",
            "report_directive_misattribution",
            "The report recommends prioritising wallet coverage.",
            "error",
        ),
    ),
)
def test_grounding_advises_on_noncontradictory_editorial_outcomes(
    tmp_path,
    section: str,
    classification: str,
    violation_type: str,
    text: str,
    expected_severity: str,
) -> None:
    issues = _issues(
        tmp_path,
        section=section,
        entry={
            "section": section,
            "text": text,
            "classification": classification,
            "entailment_outcome": "not_established",
            "violation_type": violation_type,
            "reason": "The sentence adds an unsupported material outcome.",
        },
    )

    assert len(issues) == 1
    assert issues[0].severity == expected_severity
    assert f"[{classification}|{violation_type}]" in issues[0].message


def test_grounding_keeps_factual_sentence_in_creative_paragraph_strict(
    tmp_path,
) -> None:
    issues = _issues(
        tmp_path,
        section="linkedin_post",
        entry={
            "section": "linkedin_post",
            "text": "The market grew by 40% last year.",
            "classification": "factual_claim",
            "entailment_outcome": "not_established",
            "reason": "The retained evidence does not establish this growth rate.",
        },
    )

    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "[factual_claim|not_established]" in issues[0].message


@pytest.mark.parametrize(
    "entry",
    (
        {
            "section": "expert_comment",
            "text": "The market grew by 40% last year.",
            "reason": "The retained evidence does not support this sentence.",
        },
        {
            "section": "linkedin_post",
            "text": "This will certainly reduce acquisition costs.",
            "classification": "analyst_interpretation",
            "reason": "The retained evidence does not support this sentence.",
        },
    ),
)
def test_grounding_fails_closed_for_underspecified_editorial_rejections(
    tmp_path, entry: dict
) -> None:
    issues = _issues(tmp_path, section=entry["section"], entry=entry)

    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "schema_" in issues[0].message


def _identity_grounding_payload(title: str, publisher: str = "", doc_map=None):
    from dataclasses import replace

    report = replace(_report(), title=title, publisher=publisher)
    artifacts = _artifacts_for("expert_comment", "Expert comment.")
    return grounding_payload(
        ValidationRequest(
            schema_version="1.0",
            report_id="identity-grounding",
            report=report,
            artifacts=artifacts,
            evidence_packs={
                "doc_map": (
                    doc_map
                    if doc_map is not None
                    else {
                        "title": "Quarterly Benchmarks Q1 2026",
                        "publisher": "Canonical Publisher Inc.",
                    }
                )
            },
        ),
        artifacts,
    )


def test_canonical_report_identity_is_not_sent_for_probabilistic_grounding() -> None:
    payload = _identity_grounding_payload(
        "QuarterlyBenchmarksQ1 2026", "Canonical Publisher Inc."
    )

    assert "title" not in payload
    assert "publisher" not in payload
    assert not {"metadata:title", "metadata:publisher"} & {
        item["item_id"] for item in payload["public_factual_items"]
    }


def test_canonical_identity_matching_accepts_policy_normalized_forms() -> None:
    payload = _identity_grounding_payload(
        " quarterly-benchmarks q1 2026 ", "CANONICAL-PUBLISHER, INC."
    )

    assert not {"metadata:title", "metadata:publisher"} & {
        item["item_id"] for item in payload["public_factual_items"]
    }


@pytest.mark.parametrize(
    ("title", "publisher", "doc_map", "expected"),
    [
        (
            "Different Report Q1 2026",
            "Canonical Publisher Inc.",
            None,
            {"metadata:title"},
        ),
        ("Quarterly Report", "Canonical Publisher Inc.", None, {"metadata:title"}),
        (
            "Report",
            "Canonical Publisher Inc.",
            {"title": "Report", "publisher": "Canonical Publisher Inc."},
            {"metadata:title"},
        ),
        (
            "QuarterlyBenchmarksQ1 2026",
            "Wrong Publisher",
            None,
            {"metadata:publisher"},
        ),
        (
            "QuarterlyBenchmarksQ1 2026",
            "Canonical Publisher Inc.",
            {},
            {"metadata:title", "metadata:publisher"},
        ),
        (
            "QuarterlyBenchmarksQ1 2026",
            "Canonical Publisher Inc.",
            {
                "title": "Quarterly Benchmarks Q1 2026",
                "document_title": "Other Report Q1 2026",
                "publisher": "Canonical Publisher Inc.",
            },
            {"metadata:title"},
        ),
    ],
)
def test_unproven_or_mismatched_identity_remains_in_grounding_inventory(
    title, publisher, doc_map, expected
) -> None:
    payload = _identity_grounding_payload(title, publisher, doc_map)

    assert expected <= {item["item_id"] for item in payload["public_factual_items"]}


def test_unrelated_candidate_changes_cannot_reintroduce_identity_grounding() -> None:
    before = _identity_grounding_payload(
        "QuarterlyBenchmarksQ1 2026", "Canonical Publisher Inc."
    )
    candidate = _identity_grounding_payload(
        "QuarterlyBenchmarksQ1 2026", "Canonical Publisher Inc."
    )

    assert before == candidate
    assert not any(
        item["item_id"].startswith("metadata:")
        for item in candidate["public_factual_items"]
    )
