from __future__ import annotations

import pytest

from src.generators.public_editorial_quality_generator import (
    evaluate_public_editorial_quality,
    public_editorial_semantic_review_items,
)
from tests.test_verified_facts_validation_authority import _authority_artifacts


def test_verified_review_preserves_product_model_in_public_insight() -> None:
    artifacts = _authority_artifacts()
    artifacts["insights_final"][0]["text"] = (
        "ARCore is enabled on Galaxy S8 and Pixel phones."
    )
    items = public_editorial_semantic_review_items(artifacts)
    assert any("Galaxy S8 and Pixel phones" in item["text"] for item in items)


def test_public_quality_rejects_retained_identifier_in_editorial_copy() -> None:
    artifacts = _authority_artifacts()
    artifacts["insights_final"][0]["id"] = "c02"
    artifacts["insights_final"][0]["text"] = (
        "Candidate c02 shows that adoption reached 42% among buyers in 2026."
    )
    report = evaluate_public_editorial_quality(report_id="report", artifacts=artifacts)
    assert any(
        issue.rule_id == "public_editorial_quality.internal_identifier"
        and issue.affected_artifact == "insights_final"
        for issue in report.issues
    )


@pytest.mark.parametrize(
    "html",
    [
        "<p>See fact-1 for the supporting analysis.</p>",
        '<img alt="Source fact-1">',
        '<meta name="description" content="See fact-1">',
        '<script type="application/ld+json">{"description":"fact-1"}</script>',
    ],
)
def test_public_quality_rejects_retained_identifier_in_rendered_html(html: str) -> None:
    artifacts = _authority_artifacts()
    report = evaluate_public_editorial_quality(
        report_id="report", artifacts=artifacts, html=html
    )
    assert any(
        issue.rule_id == "public_editorial_quality.internal_identifier"
        and issue.affected_artifact == "rendered_html"
        for issue in report.issues
    )


def test_public_quality_does_not_treat_unrelated_product_models_as_ids() -> None:
    artifacts = _authority_artifacts()
    artifacts["insights_final"][0]["text"] = (
        "ARCore is enabled on Galaxy S8 and Pixel phones."
    )
    report = evaluate_public_editorial_quality(report_id="report", artifacts=artifacts)
    assert not any(
        issue.rule_id == "public_editorial_quality.internal_identifier"
        for issue in report.issues
    )


def test_public_quality_fails_closed_when_model_name_matches_retained_id() -> None:
    artifacts = _authority_artifacts()
    artifacts["insights_final"][0]["id"] = "S8"
    artifacts["insights_final"][0]["text"] = "Galaxy S8 phones support ARCore."
    items = public_editorial_semantic_review_items(artifacts)
    report = evaluate_public_editorial_quality(report_id="report", artifacts=artifacts)
    assert any("Galaxy S8" in item["text"] for item in items)
    assert any(
        issue.rule_id == "public_editorial_quality.internal_identifier"
        for issue in report.issues
    )
