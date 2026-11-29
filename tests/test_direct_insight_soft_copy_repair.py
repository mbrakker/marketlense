from __future__ import annotations

from src.generators._artifact_generator.family_policy import (
    apply_artifact_family_policy,
)
from src.generators.soft_copy_claim_provenance import (
    assert_retained_soft_copy_claims_match_public_copy,
)
from tests.test_soft_copy_claim_provenance import _assemble_soft_copy


def test_directly_grounded_expert_repair_survives_abstained_summary() -> None:
    evidence = "Retail sales rose 20% in the surveyed market."
    old_text = "The measured retail market grew by 20%."
    repaired_text = "The measured market growth can inform retail planning."
    insights = [{"id": "c01", "text": evidence, "evidence_id": "f01"}]
    packs = {
        "findings": {"findings": [{"id": "f01", "evidence": evidence, "pages": [1]}]}
    }
    old_binding = {
        "claim": old_text,
        "classification": "factual",
        "evidence_ids": ["f01"],
    }
    prior = _assemble_soft_copy(
        expert_comment=old_text,
        evidence_packs=packs,
        insights_final=insights,
        soft_copy_claim_bindings={"expert_comment": [old_binding]},
    )
    old_id = prior["soft_copy_claim_provenance"]["claims"][0]["claim_id"]

    summary, _, retained_insights, _, expert, _, status = apply_artifact_family_policy(
        summary={},
        insights_candidates=insights,
        insights_final=insights,
        quotes_final=[],
        expert_comment=repaired_text,
        linkedin_post="",
    )
    assert status["expert_comment"]["status"] == "generated"
    assert expert == repaired_text

    candidate = _assemble_soft_copy(
        summary=summary,
        expert_comment=expert,
        insights_final=retained_insights,
        evidence_packs=packs,
        existing_soft_copy_claim_provenance=prior["soft_copy_claim_provenance"],
        replaced_soft_copy_claim_ids={"expert_comment": [old_id]},
        soft_copy_repair_texts={"expert_comment": [repaired_text]},
        soft_copy_claim_bindings={
            "expert_comment": [
                {
                    "claim": repaired_text,
                    "classification": "interpretive",
                    "evidence_ids": ["f01"],
                }
            ]
        },
        regeneration_attempt=1,
    )
    assert candidate["expert_comment"] == repaired_text
    assert_retained_soft_copy_claims_match_public_copy(candidate)


def test_expert_without_summary_or_grounded_insights_still_abstains() -> None:
    _, _, _, _, expert, _, status = apply_artifact_family_policy(
        summary={},
        insights_candidates=[],
        insights_final=[{"id": "c01", "text": "An unbound observation."}],
        quotes_final=[],
        expert_comment="Editorial content is not independently grounded.",
        linkedin_post="",
    )
    assert status["expert_comment"]["status"] == "abstained"
    assert expert == ""


def test_unbound_evidence_text_cannot_replace_a_missing_summary() -> None:
    _, _, _, _, expert, _, status = apply_artifact_family_policy(
        summary={},
        insights_candidates=[],
        insights_final=[
            {
                "id": "c01",
                "text": "A proposed observation.",
                "evidence": "Unbound source-like text.",
            }
        ],
        quotes_final=[],
        expert_comment="Editorial content needs a retained evidence identity.",
        linkedin_post="",
    )
    assert status["expert_comment"]["status"] == "abstained"
    assert expert == ""
