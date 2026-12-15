from copy import deepcopy
from types import SimpleNamespace

from src.generators.validation.regeneration_candidate import (
    validate_regeneration_candidate,
)
from src.orchestrators._report_analysis_orchestrator.validation import (
    _scope_validation_report,
    _verified_dependent_paths,
)
from tests._test_regeneration_candidate._shared import (
    _baseline_retained_claim_warnings,
    _claim_for_family,
    _complete_repair_selection,
    _ctx,
    _soft_copy_artifacts,
    _soft_copy_claim,
)


def _candidate():
    current, candidate, evidence = _soft_copy_artifacts()
    original = _claim_for_family(current, "linkedin_post")
    candidate["linkedin_post"] = "Generation Q developed in digital spaces."
    repaired = _soft_copy_claim(
        family="linkedin_post", text=candidate["linkedin_post"], regeneration_attempt=1
    )
    repaired["repaired_from_claim_id"] = original["claim_id"]
    candidate["soft_copy_claim_provenance"]["claims"] = [
        claim
        for claim in candidate["soft_copy_claim_provenance"]["claims"]
        if claim["artifact_family"] != "linkedin_post"
    ] + [repaired]
    candidate["_repair_evidence_selection"] = {
        f"linkedin_post:{original['claim_id']}": _complete_repair_selection(
            original_claim_id=str(original["claim_id"]),
            repaired_claim_id=str(repaired["claim_id"]),
        )
    }
    return current, candidate, evidence


def _evaluate(current, candidate, evidence):
    result = validate_regeneration_candidate(
        current_artifacts=current,
        candidate_artifacts=candidate,
        evidence_packs=evidence,
        ctx=_ctx(),
        baseline_retained_claim_severities=_baseline_retained_claim_warnings(
            current, evidence
        ),
    )
    plan = SimpleNamespace(
        targets=[SimpleNamespace(allowed_paths=["linkedin_post[claim_index=0]"])]
    )
    scope = _scope_validation_report(
        before=current,
        after=candidate,
        plan=plan,
        verified_derived_roots=result.verified_derived_roots,
    )
    audited = _verified_dependent_paths(
        before=current,
        after=candidate,
        plan=plan,
        verified_derived_roots=result.verified_derived_roots,
    )
    return result, scope, audited


def test_invalid_sibling_provenance_does_not_authorize_scoped_rows():
    current, candidate, evidence = _candidate()
    expert = _claim_for_family(candidate, "expert_comment")
    candidate["_repair_evidence_selection"][f"expert_comment:{expert['claim_id']}"] = {
        "quarantined_evidence_ids": ["qc_001"]
    }
    result, scope, audited = _evaluate(current, candidate, evidence)
    assert not result.passed
    assert any("quarantined" in issue.message for issue in result.issues)
    assert any(
        issue.affected_section.startswith("soft_copy_claim_provenance")
        for issue in scope.issues
    )
    assert (
        len([path for path in audited if path.startswith("soft_copy_claim_provenance")])
        == 0
    )


def test_scoped_map_removal_and_earlier_edit_preserve_surviving_rows():
    before = {
        "summary": {
            "claim_evidence_map": [
                {"claim": "first", "evidence_id": "f1"},
                {"claim": "removed", "evidence_id": "f2"},
                {"claim": "retained", "evidence_id": "f3"},
            ]
        }
    }
    after = deepcopy(before)
    after["summary"]["claim_evidence_map"][0]["claim"] = "first repaired"
    after["summary"]["claim_evidence_map"].pop(1)
    plan = SimpleNamespace(
        targets=[
            SimpleNamespace(
                allowed_paths=[
                    "summary.claim_evidence_map[0].claim",
                    "summary.claim_evidence_map[1]",
                ]
            )
        ]
    )
    scope = _scope_validation_report(before=before, after=after, plan=plan)
    assert scope.status == "pass"

    tampered = deepcopy(after)
    tampered["summary"]["claim_evidence_map"][1]["evidence_id"] = "other"
    rejected = _scope_validation_report(before=before, after=tampered, plan=plan)
    assert rejected.status == "fail"
    assert any("evidence_id" in issue.affected_section for issue in rejected.issues)


def test_unscoped_or_ambiguous_map_removal_remains_rejected():
    before = {
        "summary": {
            "claim_evidence_map": [
                {"claim": "first", "evidence_id": "f1"},
                {"claim": "second", "evidence_id": "f2"},
                {"claim": "third", "evidence_id": "f3"},
            ]
        }
    }
    after = deepcopy(before)
    after["summary"]["claim_evidence_map"].pop(1)
    plan = SimpleNamespace(
        targets=[
            SimpleNamespace(
                allowed_paths=[
                    "summary.claim_evidence_map[0].claim",
                ]
            )
        ]
    )
    result = _scope_validation_report(before=before, after=after, plan=plan)
    assert result.status == "fail"

    duplicate = deepcopy(before)
    duplicate["summary"]["claim_evidence_map"][2] = deepcopy(
        duplicate["summary"]["claim_evidence_map"][1]
    )
    shortened = deepcopy(duplicate)
    shortened["summary"]["claim_evidence_map"].pop(1)
    shortened["summary"]["claim_evidence_map"][0]["claim"] = "changed"
    ambiguous_plan = SimpleNamespace(
        targets=[
            SimpleNamespace(
                allowed_paths=[
                    "summary.claim_evidence_map[0].claim",
                    "summary.claim_evidence_map[1]",
                ]
            )
        ]
    )
    assert (
        _scope_validation_report(
            before=duplicate, after=shortened, plan=ambiguous_plan
        ).status
        == "fail"
    )


def test_scoped_repair_rejects_unscoped_sibling_binding_in_scope_and_audit():
    current, candidate, evidence = _candidate()
    sibling = _soft_copy_claim(family="summary", text="A summary sentence.")
    current["soft_copy_claim_provenance"]["claims"].append(sibling)
    candidate["soft_copy_claim_provenance"]["claims"].append(deepcopy(sibling))
    changed = _claim_for_family(candidate, "summary")
    changed["evidence_ids"] = ["qc_002"]
    changed["source_spans"][0]["evidence_id"] = "qc_002"
    result, scope, audited = _evaluate(current, candidate, evidence)
    assert result.passed
    prefix = f"soft_copy_claim_provenance.claims[item={sibling['claim_id']}]"
    assert any(issue.affected_section.startswith(prefix) for issue in scope.issues)
    assert not any(path.startswith(prefix) for path in audited)


def test_explicit_family_repair_accepts_verified_changed_claim_rows():
    current, candidate, evidence = _candidate()
    result, _, _ = _evaluate(current, candidate, evidence)
    assert result.passed
    scope = _scope_validation_report(
        before=current,
        after=candidate,
        plan=SimpleNamespace(
            targets=[SimpleNamespace(allowed_paths=["linkedin_post"])]
        ),
        verified_derived_roots=result.verified_derived_roots,
        declared_family_roots=frozenset({"linkedin_post"}),
    )
    assert scope.status == "pass"


def test_scoped_claim_split_preserves_unchanged_siblings_and_provenance():
    first = "The first finding remains unchanged."
    target = "The original combined finding needs correction."
    sibling = "The final finding remains unchanged."
    replacements = ["The corrected finding is specific.", "Its condition is retained."]
    before = {
        "summary": {"executive_summary": " ".join([first, target, sibling])},
        "soft_copy_claim_provenance": {
            "claims": [
                _soft_copy_claim(family="summary", text=text)
                for text in (first, target, sibling)
            ]
        },
    }
    after = deepcopy(before)
    after["summary"]["executive_summary"] = " ".join([first, *replacements, sibling])
    after["soft_copy_claim_provenance"]["claims"] = [
        _soft_copy_claim(family="summary", text=text)
        for text in (first, *replacements, sibling)
    ]
    plan = SimpleNamespace(
        targets=[
            SimpleNamespace(allowed_paths=["summary.executive_summary[claim_index=1]"])
        ]
    )
    scope = _scope_validation_report(
        before=before,
        after=after,
        plan=plan,
        verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
    )
    assert scope.status == "pass"

    tampered = deepcopy(after)
    tampered["summary"]["executive_summary"] = " ".join(
        [first, *replacements, "A changed sibling."]
    )
    tampered["soft_copy_claim_provenance"]["claims"][-1] = _soft_copy_claim(
        family="summary", text="A changed sibling."
    )
    assert (
        _scope_validation_report(
            before=before,
            after=tampered,
            plan=plan,
            verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
        ).status
        == "fail"
    )

    inserted = deepcopy(before)
    inserted["summary"]["executive_summary"] = " ".join(
        [first, "An unapproved insertion.", target, sibling]
    )
    inserted["soft_copy_claim_provenance"]["claims"].insert(
        1, _soft_copy_claim(family="summary", text="An unapproved insertion.")
    )
    assert (
        _scope_validation_report(
            before=before,
            after=inserted,
            plan=plan,
            verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
        ).status
        == "fail"
    )

    ambiguous = deepcopy(before)
    ambiguous["summary"]["executive_summary"] = " ".join([first, target, first])
    ambiguous["soft_copy_claim_provenance"]["claims"][-1] = _soft_copy_claim(
        family="summary", text=first
    )
    ambiguous_after = deepcopy(ambiguous)
    ambiguous_after["summary"]["executive_summary"] = " ".join(
        [first, *replacements, first]
    )
    ambiguous_after["soft_copy_claim_provenance"]["claims"] = [
        _soft_copy_claim(family="summary", text=text)
        for text in (first, *replacements, first)
    ]
    assert (
        _scope_validation_report(
            before=ambiguous,
            after=ambiguous_after,
            plan=plan,
            verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
        ).status
        == "fail"
    )


def test_summary_scope_uses_combined_canonical_sentence_grid():
    before = {
        "summary": {
            "tldr": "Before",
            "card_tldr_compact": "Stable card",
            "executive_summary": "Stable summary.",
        },
        "soft_copy_claim_provenance": {
            "claims": [
                _soft_copy_claim(
                    family="summary", text="Before Stable card Stable summary."
                )
            ]
        },
    }
    after = deepcopy(before)
    after["summary"]["tldr"] = "After"
    after["soft_copy_claim_provenance"]["claims"] = [
        _soft_copy_claim(family="summary", text="After Stable card Stable summary.")
    ]
    plan = SimpleNamespace(targets=[SimpleNamespace(allowed_paths=["summary.tldr"])])
    scope = _scope_validation_report(
        before=before,
        after=after,
        plan=plan,
        verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
    )
    assert not any(
        issue.affected_section.startswith("soft_copy_claim_provenance")
        for issue in scope.issues
    )
    after["summary"]["card_tldr_compact"] = "Unauthorized card"
    after["soft_copy_claim_provenance"]["claims"] = [
        _soft_copy_claim(
            family="summary", text="After Unauthorized card Stable summary."
        )
    ]
    scope = _scope_validation_report(
        before=before,
        after=after,
        plan=plan,
        verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
    )
    assert any(
        issue.affected_section.startswith("soft_copy_claim_provenance")
        for issue in scope.issues
    )


def test_claim_scope_preserves_model_declared_initialism_boundary():
    first = "For 2018E, U.S. Pay TV revenue was estimated at $98.1 billion."
    second = "A separate sentence remains unchanged."
    replacement = "The 2018E Pay TV estimate was $98.1 billion in the U.S."
    before = {
        "linkedin_post": f"{first} {second}",
        "soft_copy_claim_provenance": {
            "claims": [
                _soft_copy_claim(family="linkedin_post", text=first),
                _soft_copy_claim(family="linkedin_post", text=second),
            ]
        },
    }
    after = deepcopy(before)
    after["linkedin_post"] = f"{replacement} {second}"
    after["soft_copy_claim_provenance"]["claims"][0] = _soft_copy_claim(
        family="linkedin_post", text=replacement
    )
    plan = SimpleNamespace(
        targets=[SimpleNamespace(allowed_paths=["linkedin_post[claim_index=0]"])]
    )

    scope = _scope_validation_report(
        before=before,
        after=after,
        plan=plan,
        verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
    )

    assert scope.status == "pass"


def test_unresolved_summary_field_cannot_authorize_guessed_claim_index():
    before = {
        "summary": {"tldr": "U.S.", "executive_summary": "Pay TV declined."},
        "soft_copy_claim_provenance": {
            "claims": [_soft_copy_claim(family="summary", text="U.S. Pay TV declined.")]
        },
    }
    after = deepcopy(before)
    after["summary"]["tldr"] = "U.K."
    after["soft_copy_claim_provenance"]["claims"] = [
        _soft_copy_claim(family="summary", text="U.K. Pay TV declined.")
    ]
    plan = SimpleNamespace(
        targets=[SimpleNamespace(allowed_paths=["summary.tldr[claim_index=0]"])]
    )
    scope = _scope_validation_report(
        before=before,
        after=after,
        plan=plan,
        verified_derived_roots=frozenset({"soft_copy_claim_provenance"}),
    )
    assert scope.status == "fail"


def test_duplicate_claim_identity_fails_closed():
    current, candidate, evidence = _candidate()
    candidate["soft_copy_claim_provenance"]["claims"].append(
        deepcopy(_claim_for_family(candidate, "linkedin_post"))
    )
    _, scope, audited = _evaluate(current, candidate, evidence)
    assert any(
        issue.affected_section.startswith("soft_copy_claim_provenance")
        for issue in scope.issues
    )
    assert not any(path.startswith("soft_copy_claim_provenance") for path in audited)


def test_unscoped_sibling_in_same_family_is_not_authorized():
    current, candidate, evidence = _candidate()
    sibling_text = "A separate sentence remains unchanged."
    sibling = _soft_copy_claim(family="linkedin_post", text=sibling_text)
    current["linkedin_post"] += " " + sibling_text
    candidate["linkedin_post"] += " " + sibling_text
    current["soft_copy_claim_provenance"]["claims"].append(sibling)
    candidate["soft_copy_claim_provenance"]["claims"].append(deepcopy(sibling))
    changed = candidate["soft_copy_claim_provenance"]["claims"][-1]
    changed["evidence_ids"] = ["qc_002"]
    changed["source_spans"][0]["evidence_id"] = "qc_002"

    _, scope, audited = _evaluate(current, candidate, evidence)
    prefix = f"soft_copy_claim_provenance.claims[item={sibling['claim_id']}]"
    assert any(issue.affected_section.startswith(prefix) for issue in scope.issues)
    assert not any(path.startswith(prefix) for path in audited)
