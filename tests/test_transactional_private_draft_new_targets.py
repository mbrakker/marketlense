"""Scoped, evidence-bound targets discovered during private refinement."""

import pytest

from tests.test_transactional_private_draft_refinement import _run_draft_scenario


def test_editorial_only_refinement_remains_private_across_attempts(tmp_path):
    _run_draft_scenario(tmp_path, "repeated_draft")


def test_later_passing_refinement_promotes_atomically(tmp_path):
    _run_draft_scenario(tmp_path, "repeated_draft", resolve_on_third=True)


def test_private_draft_refines_newly_nominated_sibling_insight(tmp_path):
    _run_draft_scenario(tmp_path, "sibling")


def test_report_acceptance_nomination_allows_sibling_refinement(tmp_path):
    _run_draft_scenario(tmp_path, "sibling_acceptance")


def test_private_draft_does_not_refine_sibling_without_collective_nomination(tmp_path):
    _run_draft_scenario(tmp_path, "sibling_missing")


def test_private_draft_refines_analytical_depth_failure(tmp_path):
    _run_draft_scenario(tmp_path, "analytical_depth")


def test_private_draft_accepts_explicit_editorial_only_with_arbitrary_rule(tmp_path):
    _run_draft_scenario(tmp_path, "typed_editorial")


def test_claim_scoped_summary_reconstruction_can_refine_private_draft(tmp_path):
    _run_draft_scenario(tmp_path, "summary_claim_draft")


def test_private_draft_refines_newly_reviewed_linkedin_sentence(tmp_path):
    _run_draft_scenario(tmp_path, "linkedin_nomination")


@pytest.mark.parametrize(
    "case",
    [
        "factual",
        "source_integrity",
        "empty_evidence",
        "unknown_evidence",
        "unknown_identity",
    ],
)
def test_private_draft_rejects_unsafe_linkedin_review(tmp_path, case):
    _run_draft_scenario(tmp_path, f"linkedin_negative_{case}")
