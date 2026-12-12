# Evidence, grounding, analytics, and validation

Canonical owner IDs: E6, E10, E12, E13, E14, E15, E16, E17, E18. This document contains **Active outcome specifications and their retained technical proposal slices**. Status belongs to [CONSOLIDATED_TODO.md](../../CONSOLIDATED_TODO.md), not to individual proposal sections. The complete source texts are preserved unchanged in the [historical backlog](archive/CONSOLIDATED_TODO-20261011-preconsolidation.md) and [historical proposal catalogue](archive/10improvements-20261011-preconsolidation.md).

Before implementing a slice, verify its historic diagnosis at current HEAD; use its **Luna implementation prompt** together with the full evidence and criteria immediately above it. Proposed thresholds are acceptance targets, not current results. Closed parent milestones are not reopened by a proposal's historical wording.

---
 
## E6. Retain a hash-pinned claim-embedding benchmark export

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ANA-04`, `ANA-05`, `ANA-06`.

- **Baseline:** Claim embeddings and bounded live A/B tooling exist; the A/B output intentionally omits vectors. `semantic_evidence_preselection_benchmark.py` accepts supplied vector JSON offline but lacks governed model/dimension/corpus/content-hash validation and uses vector-norm ordering rather than production semantic selection. Approved retained export and zero-provider production-equivalent comparison remain open, not another embedding service/provider benchmark.
- **Target behaviour:** A bounded, retention-governed, hash-pinned benchmark export contains only approved vector identifiers/content hashes/vectors and enough model/dimension provenance to reproduce semantic ranking and compare against lexical fallback entirely offline.
- **What to implement, in order:**
  1. Define a versioned benchmark-export schema containing opaque claim/vector identity, content hash, embedding model/dimensions/version, vector, corpus identity and generation/hash provenance—no claim/source text.
  2. Add a controlled export path from the retained benchmark corpus that validates vector count/dimensions and writes an immutable manifest/hash.
  3. Load and validate the governed export in existing offline tooling before provider routing; reject/abstain on model/dimension/corpus/content-hash/version mismatch.
  4. Use the canonical production preselection/ranking boundary for zero-provider semantic-versus-lexical coverage, preserving corpus/export/model/dimension identity. Supplied-vector norm ordering or fake vectors cannot establish semantic retrieval closure.
  5. Document retention/update policy so a model/dimension/corpus change creates a new export rather than silently mutating the baseline.
- **Acceptance criteria:**
  - Export is hash-pinned, versioned, reproducible and contains no claim/report text or credentials.
  - CI can execute semantic ranking/coverage on the fixed corpus with **zero provider calls** and detect hash/dimension/model incompatibility.
  - Semantic versus lexical fallback metrics are retained with exact corpus/export identity and deterministic results.
  - A changed corpus/model/dimension cannot reuse an incompatible export silently.

### Luna implementation prompt — E6

```text
Work on E6 — Retain a hash-pinned claim-embedding benchmark export at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
### Linked technical implementation slices

Technical IDs below are **subtasks or investigations**, not additional canonical Active outcomes. Status notes are historical catalogue/reconciliation claims and require current-HEAD verification.
 
<a id="ana-04"></a>
#### ANA-04 — Retrieve evidence for the request, not the average retained claim

**Primary canonical owner:** [E6](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M–L, three slices; ANA-05 and ANA-06; coordinate ANA-09 budget allocation. **Owner/backlog:** semantic preselection generator/orchestration; extends the existing embedding foundation without reopening closed E1 or adding a vector-search product.

**Evidence and impact:** `src/generators/_cross_report_analysis_input/evidence_signals.py:202–313` computes one centroid of all fresh candidate claims and ranks proximity to that centroid; `_semantic_preselected_evidence()` receives neither topic nor selected-theme focus. Once any fresh embeddings exist, claims without fresh vectors disappear from the candidate set (`290–294`), whereas zero fresh embeddings retain deterministic fallback (`234–245`). **Confirmed behavior; hypothesis:** majority-topic claims crowd out relevant minority/counter-evidence, and partially embedded reports lose useful coverage. Measure this before selecting a new ranking policy.

**Luna implementation:** (1) Thread a bounded canonical request/theme focus into preselection; baseline deterministic topic/entity filters before considering a model call. (2) Compare existing-vector topical anchors or a reusable, hash-keyed query embedding through canonical LLM/budget boundaries; never call a provider from the pure generator. (3) Blend relevance with source/concept diversity and reserve bounded deterministic slots for eligible unembedded evidence and counter-signals. Return reasons and fallback coverage, not unsupported semantic-certainty labels. Keep retrieval decisions in idempotency material.

**Success criteria:** On ANA-06's fixed task corpus, labelled relevant-evidence recall@48 improves by at least 10 percentage points over centroid selection, with no precision regression greater than 2 points and no decrease in labelled counter-evidence coverage. Warm identical requests make zero new query-embedding calls; missing embeddings never silently remove a report's only relevant item. Insufficient quality evidence means retain the current policy.

**Validation:** `python -m pytest -q tests/test_cross_report_analysis_input_generator.py tests/test_cross_report_analysis_orchestrator.py tests/test_signal_candidate_orchestrator.py`. Fixtures include a dominant unrelated theme, a minority contradiction, only partial embeddings and query-cache invalidation. Run the same bounded canonical cross-report replay before/after with approved retained vectors and unchanged evidence budgets.

**Luna implementation prompt — ANA-04 (copy/paste)**

```text
Implement ANA-04 — Retrieve evidence for the request, not the average retained claim.
Objective: Deliver the verified behavior specified immediately above under canonical E6.
Source: docs/backlog/E-evidence.md, technical slice ANA-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E6 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ana-05"></a>
#### ANA-05 — Reject incompatible or numerically invalid retrieval vectors

**Primary canonical owner:** [E6](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P0; M, three slices; none. **Owner/backlog:** analytics embedding read/persist boundaries plus semantic preselection; corrective extension to closed E1, preserving its leases, retries and cost controls.

**Evidence and impact:** `_validate_embedding_record()` in `src/services/_analytics_store/claim_embeddings.py:244–273` checks length and required 1024 dimensions but not finite components or positive norm. `read_claim_embeddings():540–601` filters dimensions/status but not provider/model/version. `_embedding_by_entity()` and freshness selection (`evidence_signals.py:163–171,224–232`) choose records by entity and content hash without checking embedding-space identity; `_centroid()` checks only equal vector length (`151–160`). **Confirmed validation/compatibility gap:** equal-dimensional vectors from different spaces or NaN/Infinity can reach similarity ranking. Corrupt/mixed records in live data were not demonstrated.

**Luna implementation:** (1) Validate finite numeric non-boolean vector elements and positive finite norm at public persistence/read boundaries, with typed quarantine/failure. (2) Extend the read request with the active provider/model/dimensions/version identity resolved by existing configuration, and apply those filters before limits. (3) Make the generator require a homogeneous compatible embedding set and deterministic fallback for excluded records, recording counts/reasons. Existing content-hash freshness remains mandatory; do not reinterpret version mismatch as current just because lengths match.

**Success criteria:** Zero NaN/Infinity/zero-norm/mixed-space vectors participate in ranking on exhaustive invalid fixtures. Compatible valid records give unchanged similarities within 1e-12 and stable ordering. A current compatible vector wins over a newer incompatible attempt; fallback is explicit and performs zero regeneration/provider calls. Existing failed-record taxonomy and budgets are unchanged.

**Validation:** `python -m pytest -q tests/test_claim_embedding_persistence.py tests/test_claim_embedding_queue_remediation.py tests/test_cross_report_analysis_input_generator.py`. Add temporary-store readbacks containing two 1024-dimensional models, stale versions, NaN, Infinity, booleans, zero vectors and valid small-magnitude vectors; replay the canonical cross-report orchestrator with a boundary fake rather than patching private helpers.

**Luna implementation prompt — ANA-05 (copy/paste)**

```text
Implement ANA-05 — Reject incompatible or numerically invalid retrieval vectors.
Objective: Deliver the verified behavior specified immediately above under canonical E6.
Source: docs/backlog/E-evidence.md, technical slice ANA-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E6 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ana-06"></a>
#### ANA-06 — Close E6 with task-relevant offline semantic evaluation

**Primary canonical owner:** [E6](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P0; M–L, three slices; none; enables ANA-04/07/08/09 quality experiments. **Owner/backlog:** implement active E6, with a narrowly bounded task-quality extension; do not create a parallel benchmark ledger or silently alter approved models.

**Evidence and impact:** `CONSOLIDATED_TODO.md:426–440` explicitly retains E6's missing hash-pinned offline vector export. `scripts/quality/claim_embedding_ab_benchmark.py:1–5` deliberately retains neither text nor vectors. Its query text is exactly an indexed claim (`105–108`), and recall/MRR count recovery of that same UID (`130–144`). **Confirmed measurement limitation:** self-retrieval can verify vector identity and batching, but cannot establish usefulness for report questions, paraphrases, contradictions or Briefing selection. It is not proof the current embedding model is bad.

**Luna implementation:** (1) Implement E6's approved immutable vector export/manifest, retaining opaque IDs, hashes and model/dimension/version identity without claim/source text. (2) Add an explicitly governed task fixture with 30 independent analyst-labelled questions, relevant/supporting/counter-evidence IDs and distractors across at least ten retained reports; reuse separately approved corpus text rather than placing it in export/logs. (3) Evaluate canonical source/evidence selection against lexical fallback and centroid baseline with identical budgets; retain recall, precision, rank, source/counter-evidence coverage, prompt size and zero-call proof. Keep self-retrieval as a separately labelled transport diagnostic.

**Success criteria:** Three offline runs return identical metrics with zero provider calls; missing/hash-invalid/model-incompatible exports fail or explicitly abstain, never call live services. All 30 questions are distinct from the indexed claims. A candidate policy must meet each task's declared non-regression margin before promotion; an average win cannot conceal lost contradiction coverage.

**Validation:** `python -m pytest -q tests/test_claim_embedding_ab_benchmark.py tests/test_cross_report_analysis_input_generator.py tests/test_prompt_fixture_corpus_regression.py`. Add manifest-tampering, model-change, missing-vector and permission/retention fixtures; execute the canonical retrieval lane with provider boundaries that raise on any call. No live export creation is authorized by this documentation task.

**Luna implementation prompt — ANA-06 (copy/paste)**

```text
Implement ANA-06 — Close E6 with task-relevant offline semantic evaluation.
Objective: Deliver the verified behavior specified immediately above under canonical E6.
Source: docs/backlog/E-evidence.md, technical slice ANA-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E6 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## E10. Attest active model-pricing rates before they become stale

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** none; outcome specification stands alone.

- **Baseline:** Enabled pricing governance blocks missing/invalid, explicitly held and explicitly expired configured rates before provider I/O, with cached-input/key/version attribution. Source/version/effective metadata exists, but proactive review/expiration attestation and reviewed cost-transition evidence remain absent. Approval, effective-date and mandatory review-age semantics are not enforced by the resolver; date labels do not prove rates stale or incorrect.
- **Target behaviour:** Operators get a bounded read-only freshness/coverage report for every active production-priced route and an explicit reviewed rate-card transition with before/after cost impact. No scraped/unreviewed rate becomes active automatically.
- **What to implement, in order:**
  1. Enumerate effective production model/provider pricing keys from the same reachable policy inventory used by A15. Reuse reachable model-policy inventory and expose exact aliases/pricing keys; missing approval/review/expiry metadata is unavailable, not inferred.
  2. Add a read-only attestation command reporting active, expiring, stale, held, missing, source/version/effective/review dates and coverage status without network scraping by default.
  3. Add deterministic before/after cost recomputation for recent canonical usage when an operator proposes a reviewed rate change; retain the old/new version/source and impact summary.
  4. Keep activation as an explicit reviewed configuration/rate-card change and preserve fail-before-provider behavior when the attestation is not valid. Preserve existing fail-before-provider behavior and add reviewed transition/activation semantics; do not auto-activate scraped rates or infer expiry from effective-date labels.
  5. Add tests for missing, expired, held, changed, cached-input and unknown-route pricing states.
- **Acceptance criteria:**
  - Every reachable priced production route appears in the attestation as active/expiring/stale/held/missing with source/version metadata.
  - Unknown, expired, held, or missing rates cannot silently execute as zero-cost or bypass spend authority.
  - A reviewed rate transition retains before/after estimates on recent canonical usage and an explicit operator acknowledgement; no command activates rates automatically.
  - Tests cover effective-date/freshness boundaries and cached-input pricing where applicable.

### Luna implementation prompt — E10

```text
Work on E10 — Attest active model-pricing rates before they become stale at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
---
 
## E12. Persist pre-category editorial context checkpoints

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ING-08`.

- **Baseline:** Source/selection/vector checkpoints and prompt-family materialization already reuse compatible taxonomy/evidence/category outputs; E9's August 27 case proves narrower call avoidance. Recovery still starts before combined analysis rather than from a versioned pre-category checkpoint. Explicit context/planner proof that category-only recovery runs only category work and deterministic dependents remains open.
- **Target behaviour:** A versioned, lineage-validated checkpoint immediately before category fitting makes a genuine category-only recovery reuse all valid upstream taxonomy/evidence context and execute only the category model family plus its deterministic dependents.
- **What to implement, in order:**
  1. Define the pre-category checkpoint contract from approved taxonomy/evidence references, source/selection/vector identities, prompt/policy/schema/config hashes, and required compatibility metadata—no raw prompt duplication. Reference existing compatible family materializations/hashes rather than duplicate their payloads or introduce another reuse store.
  2. Persist the checkpoint atomically after all prerequisites validate and before category fitting starts.
  3. Extend minimum-execution/recovery planning so category-fit failures select this checkpoint only when every retained dependency remains compatible; otherwise fall back to the earliest proven safe checkpoint.
  4. Make actual execution audit planned versus reused/regenerated families and record avoided calls/tokens/cost.
  5. Add focused stale/incomplete/tampered checkpoint tests and one retained-report live recovery.
- **Acceptance criteria:**
  - Valid category-only recovery makes no source, extraction, vector, taxonomy or evidence provider call.
  - Stale/incomplete/incompatible checkpoint proof fails closed and selects the correct earlier recovery boundary instead of partial unsafe reuse.
  - Plan/actual audit names the exact reused/regenerated families and measured avoided calls/tokens/cost.
  - One retained live recovery proves the category-only path and all downstream semantic/grounding/publication gates remain active.

### Luna implementation prompt — E12

```text
Work on E12 — Persist pre-category editorial context checkpoints at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
### Linked technical implementation slices

Technical IDs below are **subtasks or investigations**, not additional canonical Active outcomes. Status notes are historical catalogue/reconciliation claims and require current-HEAD verification.
 
<a id="ing-08"></a>
#### ING-08 — Resume category fitting from a validated pre-category checkpoint

**Primary canonical owner:** [E12](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M–L, three slices; none. **Owner/backlog:** implement active E12 exactly; do not reopen closed E3/E7 or introduce an independent planner.

**Evidence and impact:** `CONSOLIDATED_TODO.md:458–472` explicitly records missing pre-category context checkpoint. `src/orchestrators/report_analysis_orchestrator.py:437–577` materializes vector-ready/taxonomy/evidence context inside analysis, before later category fitting; existing report-generation checkpoint stages are source/selection/analysis/render (`src/orchestrators/_report_generation_orchestrator/workflow.py:80–83`). **Confirmed backlog gap:** category recovery can replay upstream context rather than expressing a proven category-only plan. Existing prompt-family caches may prevent some provider calls, so wasted-call magnitude must be measured rather than assumed.

**Luna implementation:** (1) Add a versioned typed checkpoint referencing validated taxonomy/evidence, source/selection/vector identities and prompt/policy/schema/validator/config hashes, without copying prompts. Persist atomically after prerequisites pass and before category fit starts. (2) Add the checkpoint to existing lineage/minimum-execution/recovery rules with complete compatibility validation. (3) Restore typed context and run only category fitting and declared deterministic dependents; audit planned versus actual reused/regenerated families and avoided work.

**Success criteria:** Valid category-only replay makes zero source, selection, vector, taxonomy or evidence provider calls; stale/tampered/incomplete proof chooses the earliest safe prior checkpoint or fails closed. Downstream grounding/readiness outcomes remain unchanged, and rejected category output never becomes canonical context.

**Validation:** `python -m pytest -q tests/test_report_analysis_category_repair.py tests/test_context_category_fit_regressions.py tests/test_minimal_execution_planner.py tests/test_minimal_execution_enforcement.py`; replay a retained valid pre-category context with a first category failure, record each public service/model boundary call, then assert only the category family runs. Test source/prompt/taxonomy/version changes individually and interrupted checkpoint persistence.

**Luna implementation prompt — ING-08 (copy/paste)**

```text
Implement ING-08 — Resume category fitting from a validated pre-category checkpoint.
Objective: Deliver the verified behavior specified immediately above under canonical E12.
Source: docs/backlog/E-evidence.md, technical slice ING-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E12 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## E13. Measure candidate-regeneration promotion effectiveness

The hybrid visual-discovery work does not by itself demonstrate transactional
repair effectiveness; the frozen repair acceptance criteria below remain open.

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `VER-08`, `ARCH-D`.

- **Baseline:** Exact writable paths/minimal patches, retained-claim diagnostics, deterministic corrections, typed alternative evidence, one-call private decisions, retry deltas/strategy memory and repeated-candidate rejection are implemented. The frozen benchmark and scorecard exist; the remaining deficit is demonstrated safety/effectiveness, complete compatible denominators and repair-attributed usage, not absence of these foundations.
- **Target behaviour:** Existing atomic/adaptive regeneration must demonstrate reliable legal repairs while preserving the existing fail-closed promotion boundary. Every repair starts from the last promoted artifact, diagnoses the exact failing item/field and protected facts, chooses the cheapest safe repair action, changes only explicitly allowed paths, validates deterministic factual compatibility before the full gates, and records a machine-readable before/after failure delta. A rolled-back candidate never becomes the next baseline, but its strategy, evidence choices, resolved/persisting/introduced failures, and mutation scope inform the next attempt so retries deliberately use a different safe strategy rather than repeating the same failure. Deterministic corrections run without a model; model regeneration is reserved for source-grounded semantic/prose repair; unsupported items are removed/abstained rather than repeatedly paraphrased. Success is measured on a hash-pinned corpus of real historical repair failures.
- **What to implement, in order:**
  1. Preserve the atomic/protected-field, deterministic-first, promoted-baseline isolation, typed RepairDelta and strategy/candidate repetition safeguards in contracts, planner, generator and validation loop. Triage current frozen-scope/evidence/provenance failures through canonical production boundaries; do not expand legal scope or weaken validators to manufacture success.
  2. Retain every original frozen case, distinguishing currently reproducible, no-longer-reproducible, attempted, abstained, failed and strictly successful. Complete candidate/case/attempt identities and repair-attributed calls/tokens/cost/latency; whole-workflow usage and unavailable attribution are separate.
  3. Obtain an unchanged, version-compatible before/after measurement on one promoted revision; fix reproduced scope/evidence introductions and assert expected protected/derived leaf behavior. A final-validation pass, promoted candidate, removed unsupported item or no-longer-reproducible case is not automatically strict repair success.
  4. Confirm previously failing cases first, then rerun the required immutable failure corpus and affected downstream workflow canary with publication disabled. Preserve independent scorecard labels, exact identities, safety thresholds and unavailable comparisons; close only when every criterion below has proof.

**Latest retained measurement:** The October 1 replay at producer `eae746de7a6595b6dbddfcc69d7ad9ca8b26d2b6` retains seven unchanged frozen cases: four currently reproducible and three no longer reproducing. Strict success@1/@3 is 0/4, with nine candidate attempts, eight rollbacks and one promotion. The frozen scorecard records six out-of-scope attempts, seven unsupported-evidence introduction attempts, 18 new hard failures across eight attempts and one provenance/lineage introduction attempt. DoubleVerify's validation pass/promotion exceeded the frozen scope and is not strict success. Historical comparisons are identity-incompatible; no paired gain or residual-odds reduction is proven. Whole-replay usage is 165 calls and estimated $0.415041; complete repair attribution remains unavailable for Mobile. The separate IAS first-attempt canary passed readiness with 46 calls, publication disabled, and did not prove repair effectiveness. See the [result](../../docs/quality/e13-repair-benchmark/results/2026-10-01-eae746de.json), SHA-256 `08ba6900f921d839f6e34d509c0e41b4ec3091db70c329da486b97685b09efd6`, and [owning benchmark evidence](../../docs/quality/e13-repair-benchmark/README.md) for prior September measurements, exact commands and identities. E13 remains Active.

**Correction evidence — 2026-10-31 (`24c889ad`):** The existing
transactional-repair boundary now fail-closed-abstains on known invalid
provider proposals, preserves executed decision metadata, prevents model
removal under non-removal planner actions, and advances split targets through
the existing bounded strategy planner. Focused repair/regeneration/queue
verification passed 467 tests; no validator, retry limit, publication path, or
scorecard rule was weakened. The unchanged A21, Mobile, and DoubleVerify
manifests were copied from retained local artifacts and all 90 input hashes
matched, but each stopped in current replay preflight because its legacy
figure-asset payload lacks fields required by the current `ReportFigureAsset`
contract. Provider calls and repair attempts were therefore zero/unavailable,
and no E13 success denominator or live repair improvement is claimed. E13
remains Active/PARTIAL; the prior Reuters workflow remains **LIVE WORKFLOW
PASS — TRANSACTIONAL REPAIR NOT EXERCISED**.

- **Acceptance criteria:**
  - Canonical rollback/promotion safety is unchanged: every attempt begins from the last promoted artifact, no rejected candidate can become canonical input, and full existing schema, evidence-lineage, grounding, semantic, public-editorial, readiness, and publication guards remain active.
  - Atomic targeted repair produces **zero out-of-scope mutation** on the retained real-failure corpus. A fixture that changes an unrelated family/field is rejected before promotion with a stable scope-violation reason, while explicitly declared deterministic dependents remain auditable.
  - A rolled-back attempt contributes a typed `RepairDelta` and strategy/evidence fingerprint to the next plan. Tests prove attempt 2 can start from the unchanged promoted baseline while avoiding an identical failed strategy/evidence combination and explicitly accounting for failures introduced by attempt 1.
  - `validate_retained_claims()` is reused in the central candidate path for supported factual material; numeric, quote, protected-fact and evidence-reference mismatches become structured repair diagnostics without weakening or bypassing the existing authoritative validators.
  - Every uniquely provable deterministic repair path performs **zero model calls** and preserves exact source-supported value/unit/label/timeframe/forecast/quote/evidence-page semantics. Ambiguous corrections abstain or escalate rather than guessing.
  - Alternative evidence selection never returns a quarantined ID, and retained fixtures with same-number/wrong-geography, wrong-period, wrong-cohort/denominator, forecast-vs-observed, or conflicting metric relationships rank the compatible source above lexical near-matches or abstain when none exists.
  - Retry strategies are materially distinct and bounded. The system never repeats an identical rejected candidate hash or identical failure-fingerprint+strategy+evidence combination without a material input/validator change; exhausting safe strategies ends in typed removal/abstention/failure rather than unbounded regeneration.
  - The hash-pinned real-failure benchmark reports complete denominators and version-compatible cohorts. The promoted implementation demonstrates at least **90% valid repair success@3** and a **10× reduction in residual repair-failure odds versus the exact retained baseline where baseline mathematics permits it**; if baseline success is already too high for a literal 10× odds reduction, it must reach at least **95% valid success@3** and document the ceiling calculation. Abstention/removal, invalid promotion, or suppressed failures cannot be counted as successful repair.
  - New hard-failure introduction is below **2% of attempts**, unsupported/hallucinated evidence introduction is **0%**, and improvement does not come from weaker validators, broader mutation scope, publisher/report-specific exceptions, higher retry limits, or materially higher average repair cost. Compatible before/after evidence retains calls, tokens, cost, latency, success@1/@3, and failure-class distributions.
  - The read-only E13 scorecard remains evidence-safe: it exposes bounded IDs/hashes/counts/usage/strategy/failure classes only, never raw source text, prompts, candidate/model responses, or unpublished repair diagnostics; no scorecard command automatically mutates prompt, routing, evidence, or validation policy.

### Luna implementation prompt — E13

```text
Work on E13 — Measure candidate-regeneration promotion effectiveness at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
### Linked technical implementation slices

Technical IDs below are **subtasks or investigations**, not additional canonical Active outcomes. Status notes are historical catalogue/reconciliation claims and require current-HEAD verification.
 
<a id="ver-08"></a>
#### VER-08 — Retain rejected repair memory and remaining budgets across restart

**Primary canonical owner:** [E13](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / existing E13 foundations; coordinate SYS crash-convergence but do not duplicate queue completion work.
- **Evidence / diagnosis:** Within one invocation the repair loop already enforces isolated candidates, monotonic deltas and strategy/candidate repetition guards (`_report_analysis_orchestrator/validation.py:1918–1999,2103–2118,2178–2193`); these must not be rebuilt. Residual restart risk: `_run_validation_regeneration_loop():1497–1503` starts attempts, rejected strategy/candidate sets and repair memory empty each time. Rich compatible audit records already exist at `1077–1174`, but this function does not hydrate them before planning. A restarted/manual repeat against unchanged inputs may therefore spend the same rejected strategies again; exact production restart behavior needs an integration reproduction before labelling an observed defect.
- **Luna implementation:** Reuse the existing candidate audit/loop state as the durable recovery input. Load only records matching canonical promoted artifact/evidence hash, prompt/schema/validator/configuration identities and the repair campaign identity. Reconstruct prior rejection keys, typed deltas, used broad fallback and consumed attempt/cost allowance before the next plan. Never load rejected candidate prose as baseline/evidence. Distinguish resumption from an explicitly authorized new campaign after material identity change. Use existing store/orchestrator boundaries and deterministic corruption failures; avoid a parallel repair ledger or unlimited history scan.
- **Success criteria:** Crash/reentry with unchanged inputs does not repeat a rejected strategy/evidence combination or replenish attempts. Recovery starts from the last promoted artifact and respects existing budgets; materially changed evidence/validator identity can begin a new attributed campaign. Corrupt/incompatible audit state fails or starts an explicitly recorded safe new campaign under policy, never silently claims continuation.
- **Validation:** Add controlled store-boundary failure/restart fixtures to `tests/test_atomic_regeneration_contract.py` and `tests/test_report_regeneration_identity_and_failures.py`; preserve no private-helper monkeypatching. Run these plus `tests/test_replay_validation_repair_benchmark.py tests/test_validation_repair_scorecard.py`. Replay the unchanged frozen E13 corpus with a simulated restart after rejection, verifying total calls and canonical hashes across both processes.

**Luna implementation prompt — VER-08 (copy/paste)**

```text
Implement VER-08 — Retain rejected repair memory and remaining budgets across restart.
Objective: Deliver the verified behavior specified immediately above under canonical E13.
Source: docs/backlog/E-evidence.md, technical slice VER-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E13 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="arch-d"></a>
#### ARCH-D — Refresh all materially dependent editorial families after atomic repairs

**Primary canonical owner:** [E13](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / `E3`, `E9`, `E13`; coordinate with follow-up C and `P16`. Preserve candidate isolation and rollback.
- **Evidence / diagnosis:** `ARTIFACT_ROOT_DEPENDENCIES` in `_artifact_generator/storage.py` rebuilds deterministic outputs such as metric spine, figures, cards, advisory and claim ledgers after an atomic source patch. The generation DAG also derives `expert_comment`, `linkedin_post` and `cover_semantics` from insight/summary inputs, but those LLM families are not declared as deterministic rebuild roots. Repair can therefore leave text or cover decisions semantically stale even when their literal claims still pass.
- **Luna implementation:** Extend the existing dependency/materialization plan to distinguish deterministic rebuilds from LLM family invalidation. On a material approved-source change, compare the affected canonical input identities; reuse unaffected prompt-family outputs and selectively regenerate stale families from the newly promoted approved facts. Keep every candidate private until its source patch, dependent outputs, evidence bindings and final validation pass together; otherwise rollback all candidate changes. Do not regenerate every family for formatting-only or unrelated patches, or weaken the atomic allowed-path contract.
- **Success criteria:** A repaired/removed insight or summary claim cannot leave an Expert View, LinkedIn assertion, cover premise or derived figure inconsistent with canonical facts. Unrelated families remain byte-identical/reused; rejected candidates never contaminate the promoted baseline, source lineage or later retries.
- **Validation:** Add a report-level controlled repair that removes or changes an insight used by all three editorial dependents, plus unchanged-family, failed-regeneration and restart fixtures. Assert exact dependency invalidation, candidate-only scope, zero stale factual carry-over, bounded calls and publish-readiness consistency on an E13 frozen failure.

**Luna implementation prompt — ARCH-D (copy/paste)**

```text
Implement ARCH-D — Refresh all materially dependent editorial families after atomic repairs.
Objective: Deliver the verified behavior specified immediately above under canonical E13.
Source: docs/backlog/E-evidence.md, technical slice ARCH-D.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E13 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## E14. Calibrate category-fit coverage from retained outcomes

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** none; outcome specification stands alone.

- **Baseline:** Model fitting, deterministic inclusion/exclusion/centrality, supported rescue and repair/abstention records exist, with field-preserving fixtures and stage/outcome/failure `category_outcomes.csv` exports. Compatible-cohort scoring of valid exclusions versus unresolved gaps, selection/rescue distributions, attributable usage and recurring concepts—and review-only proposals—remains absent.
- **Target behaviour:** A bounded read-only category-fit scorecard identifies where deterministic mappings or prompts can improve grounded coverage and reduce unnecessary repair without forcing legitimate out-of-taxonomy reports into a category.
- **What to implement, in order:**
  1. Define compatibility cohorts from taxonomy/mapping version, prompt/model/policy, schema/validator and relevant configuration identities.
  2. Aggregate nonempty selection, explicit-uncategorized, selected-count distribution, deterministic rescue, repair rate, validation outcome, latency, tokens and cost by compatible identity. Extend current category-stage/usage exports; do not create a parallel outcome ledger or count regression fixtures as compatible-cohort calibration.
  3. Retain explicit exclusions/out-of-taxonomy outcomes separately from unresolved mapping gaps so the scorecard does not optimize against valid abstention.
  4. Rank recurring uncovered semantic concepts and excess-repair causes using bounded concept/rule IDs and produce reviewable mapping/prompt proposals only above sample/confidence gates.
  5. Validate a proposed mapping/prompt change through retained and bounded live compatible cohorts using the existing gates; do not mutate taxonomy automatically.
- **Acceptance criteria:**
  - Scorecard reports complete denominators and separates selected, explicit-uncategorized, explicit-exclusion, rescue and repair outcomes.
  - Incompatible taxonomy/mapping/prompt/model/policy cohorts are never merged.
  - Proposals are bounded to mapping/prompt review and include sample/confidence evidence; no automatic taxonomy/policy change occurs.
  - Retained/bounded live evidence demonstrates a measured increase in **grounded** nonempty selection or a reduction in unnecessary category-repair calls with no increase in invalid/forced assignments, or records a justified no-change result.

### Luna implementation prompt — E14

```text
Work on E14 — Calibrate category-fit coverage from retained outcomes at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
---
 
## E15. Make publication crops visually complete and repairable

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `CROP-01`, `CROP-02`, `CROP-03`, `CROP-04`, `CROP-05`, `CROP-06`, `CROP-07`, `CROP-08`, `CROP-09`, `CROP-10`, `ARCH-G`.

- **Baseline (updated 2026-10-08):** Detection/ranking/refinement, raster QA/sidecars and escalation exist. The October 8 crop patch (`207d6213`) adds finite/ordered bbox validation, displayed-page affine transforms back to canonical PDF coordinates and guards against near-page expansion, with focused transform/invalid-bbox tests. These geometry tests do not discharge historical semantic clipping, incomplete QA or destructive inward-refinement risks. A human-labelled `publication_strict` corpus, completeness/coverage measurement, final publication-DPI proof and verified directional repair remain open; no fresh human visual audit was performed.
- **Current scoped evidence:** Final figure promotion now requires an accepted `publication_strict` crop at configured final DPI with QA-sidecar and image-checksum proof; candidate previews are re-rendered before promotion, and cache reuse checks both rendered image and QA sidecar hashes. This closes an artifact-provenance gap only; human semantic completeness and the retained production-strict corpus remain open.
- **Target behaviour:** Every accepted publication crop contains the complete semantic visual—chart/table title when attached, full plot/table body, axes, labels, legend, annotations, headers, rows/columns, units, and attached note/source where applicable. Modest safe whitespace is preferable to missing content. Final geometry is localized once, protected by deterministic PDF-aware guardrails, rendered consistently, validated by type-specific completeness checks, and repaired by changing the bbox in the correct direction rather than cosmetically trimming an already-rendered PNG.
- **What to implement, in order:**
  1. Establish a retained human-labelled production crop corpus of roughly **50–100 visuals across 15–20 materially different publishers/report layouts**, with target visual identity, expected/acceptable bbox, required semantic components, defect edge/type, publication-ready decision, and exact source/producer hashes. Stratify ordinary charts/tables plus dashboards/multi-panel figures, external/shared legends, dense labels, rotated content, raster/vector mixtures, dark/coloured backgrounds, full-bleed slides, footnotes/sources, multi-column tables, and continued/multi-page tables. Measure candidate recall separately from bbox completeness so discovery misses are not confused with crop failures.
  2. For the small set of final ranked publication candidates, make visual crop localization mandatory until retained evidence proves a boundary-confidence skip is equivalent. Feed the model both an annotated full-page image with the candidate box visibly marked and a higher-resolution local context image around the candidate (roughly **180–220 DPI**); map the returned geometry deterministically back to PDF coordinates.
  3. Make the crop-refine objective explicit and ordered: **semantic completeness → exclusion of unrelated neighbours → safe margin → tightness**. Define required components separately for charts and tables and prefer a small margin over uncertain exclusion of an attached title, label, legend, note, or source. Label whether a panel is independently meaningful or requires a shared title/legend; treat a continued/multi-page table as ineligible for a single crop unless the complete reading order and repeated-header relationship are proven.
  4. Simplify post-model geometry to safety guardrails rather than repeated re-cropping: normalize page rotation/crop-box/media-box transforms, intersect with the physical page, fall back to the original candidate bbox on invalid/empty model output, expand for meaningfully intersected text/table rules/attached components, add a small safety margin, and prohibit heuristic inward shrink unless the removed region is provably whitespace/unrelated. Never convert an invalid model bbox into a whole-page crop.
  5. Standardize every crop that can become public to the configured final publication resolution (**216 DPI** under the current profile). Treat candidate-pack/preview crops as previews; do not reuse a lower-DPI cached crop as the final public asset unless its sidecar proves the required publication DPI/profile.
  6. Reduce raster trimming to conservative, provable background removal with a small per-edge cap and retained safety padding. Remove clipped-content defects from inward trim repair; a crop that is missing content cannot be repaired by deleting more pixels.
  7. Implement directional bbox repair with at most one bounded rerender by default: neighbour contamination shrinks only the offending edge; clipping or a missing semantic component expands only the relevant edge. Retain before/after bbox, defect edge/type, repair action, render profile and QA result in the sidecar.
  8. Make final QA type-aware and rejecting: table validation checks outer-rule/text crossings plus complete headers/rows/columns where detectable; chart validation checks all four edges and protects title/legend/axes/labels/annotations/source. Reject a whole-page or near-whole-page result when the labelled target is a smaller semantic visual, and reject unsupported panel separation or incomplete continued tables. Normalize defect labels so deterministic QA, escalation and release gates use the same canonical taxonomy.
  9. Run the retained corpus through the actual `publication_strict` path before and after the change, including the model-localization path where applicable. Use the human labels—not the cropper's own score—as the primary correctness outcome; only after the target is met should adaptive skipping or heuristic deletion be reconsidered for cost/speed.
- **Acceptance criteria:**
  - On the retained representative corpus, **100% of accepted publication crops** receive a human `publication_ready` decision with no blocking semantic clipping, wrong-panel selection, unrelated-neighbour contamination, incomplete continued table, or missing required title/axis/label/legend/header/row/column/note/source. At least **95% of human-labelled eligible visuals** produce an accepted publication-ready crop; the rest are explicit typed rejections/escalations, so precision cannot be achieved by rejecting everything.
  - The before/after corpus shows a material reduction in clipping and neighbour-contamination defects versus the exact retained baseline with no material regression in candidate recall or selected-visual usefulness.
  - Invalid/out-of-page/empty model geometry never becomes a whole-page crop; it deterministically falls back to the original candidate geometry or a typed rejection.
  - `edge_clipped_content`/missing-component failures can only trigger bbox expansion/rerender or rejection, never an inward PNG-only trim; neighbour contamination can only shrink the implicated edge.
  - Table completeness rejects a demonstrably cut boundary/header/row/column and any incomplete continued/multi-page table represented as complete; chart completeness evaluates all four edges. Multi-panel/shared-legend fixtures keep exactly the human-labelled semantic unit and required shared components, while near-whole-page false fallbacks are rejected.
  - Rotated pages and non-default PDF crop/media boxes map annotated/local model geometry back to the same intended PDF region within the retained tolerance; no transform error can silently select another panel or clip a required edge.
  - Every final public crop sidecar proves the configured publication DPI/profile, and lower-DPI preview/fallback artifacts cannot silently enter the public asset set.
  - Focused tests cover annotated/local vision inputs, invalid-bbox fallback, directional repair, four-edge chart validation, table-boundary rejection, conservative trim, DPI reuse, and sidecar taxonomy; the retained production-strict golden/human corpus passes on the exact implementation SHA.
  - The final selected-visual path remains bounded: no more than the configured localization call plus one repair/rerender per candidate by default, and no new model/library is introduced unless the retained corpus proves the existing stack cannot reach the target.

### Luna implementation prompt — E15

```text
Work on E15 — Make publication crops visually complete and repairable at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
### Linked technical implementation slices

Technical IDs below are **subtasks or investigations**, not additional canonical Active outcomes. Status notes are historical catalogue/reconciliation claims and require current-HEAD verification.
 
<a id="crop-01"></a>
#### CROP-01 — Add human semantic labels to the executable crop benchmark

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / M plus human review / none. Start the evaluation harness first; corpus completion can proceed alongside fixes.
- **Evidence and impact:** `scripts/quality/pdf_crop_refine_benchmark.py:20–69,104–163` records artifact/decision signatures, counts and estimated calls. `scripts/quality/crop_qa_scorecard.py:13–108` measures the cropper's own scores/defects. The golden README covers three report families. These are useful reproducibility checks, but cannot establish semantic completeness or best-value selection independently. Current E15 explicitly remains Active.
- **Luna implementation:** Extend the existing benchmark with a versioned label manifest: exact PDF/artifact hash, report/page/candidate identity, eligible target bbox/tolerance, required component boxes, editorial usefulness grade, acceptable shared-panel unit, reviewer attribution and publication-ready decision. Retain original source PDFs or approved immutable references; never infer labels from existing QA scores. Add separate denominators for target detection, shortlist retention, useful selection, crop coverage, accepted-crop precision, explicit rejection and missing labels. Bootstrap with existing IAS/Julius Baer/Worldpanel and `candidate_extraction/golden/crop_quality_v1`; expand toward E15's 50–100 visuals across 15–20 publishers/layouts. Missing source/labels must be `unmeasured`, never a pass. Do not have Luna impersonate the human reviewer.
- **Success criteria:** Every evaluated target has compatible source/producer identity; every failure remains in its denominator. Release objective: 100% human-ready precision among accepted crops and ≥95% coverage of labelled eligible targets; missing required component, wrong panel or unsupported continuation is blocking. Report candidate recall separately, with no material regression against the unchanged baseline.
- **Validation:** Add labelled complete/clipped/wrong-panel/abstained/missing-source cases to `tests/test_pdf_crop_refine_benchmark_gate.py` and `tests/test_crop_qa_scorecard.py`. Run `python -m pytest -q tests/test_pdf_crop_refine_benchmark_gate.py tests/test_crop_qa_scorecard.py`; preserve `python scripts/ci/check_pdf_crop_refine_benchmark.py`. Extend that existing gate to run the canonical `publication_strict` crop path using retained model decisions, with a separate bounded opt-in actual-model lane. Inspect generated crops against independent labels before refreshing any goldens.
- **Backlog overlap:** Implementation-sized measurement work for E15 steps 1/9; extends Closed E4/E5, does not reopen them or claim existing stability is semantic quality.

**Luna implementation prompt — CROP-01 (copy/paste)**

```text
Implement CROP-01 — Add human semantic labels to the executable crop benchmark.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-02"></a>
#### CROP-02 — Preserve small but valuable visuals through shortlist filtering

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P1 / M / CROP-01 labels for promotion.
- **Evidence and impact:** `src/generators/_report_selection_generator/ranking.py:150–246` hard-rejects charts under 3.5% page area and weakly structured tables; priority rewards large area, row/column count and numeric density. `:308–365` truncates before semantic ranking. A compact high-value metric or qualitative comparison can therefore disappear before the model ever assesses it. This is a plausible recall risk from code, not a measured current false-negative rate.
- **Luna implementation:** Distinguish indisputable junk from uncertain candidates. Keep hard rejects for invalid geometry/known decorative evidence; turn uncertain size/data heuristics into priority penalties with bounded reserved shortlist slots. Select the normal deterministic shortlist plus a small stable reserve of plausible small/qualitative/text-dense visuals, under the existing total `rank_max_candidates` cap. Preserve reason codes and candidate IDs. Use available caption/context and typed features; no full-report model scan or publisher exceptions. Handle tiny standalone KPI cards as eligible only when units/context are present, not every number as a chart.
- **Success criteria:** On the fixed labels, ≥95% of eligible valuable visuals survive detection-to-shortlist; no regression in normal-chart/table recall; ranking candidate count and calls remain bounded by configured caps. All hard rejections have an auditable reason. False-positive shortlist volume must not rise above the frozen cap.
- **Validation:** Extend `tests/test_candidate_refine_selection.py` through its public test facade with a small valuable chart, two-row meaningful comparison, repeated decorative logo, prose block and cap-overflow cohort. Run `python -m pytest -q tests/test_candidate_refine_selection.py tests/test_pdf_candidate_benchmark_gate.py`; `python scripts/ci/check_pdf_candidate_benchmark.py`. Compare target recall and rank usage on the same retained cohort, not merely candidate counts.
- **Backlog overlap:** Supports E15 candidate-recall protection; extends existing Closed C3 shortcuts with measured safeguards, rather than deleting all deterministic filters.

**Luna implementation prompt — CROP-02 (copy/paste)**

```text
Implement CROP-02 — Preserve small but valuable visuals through shortlist filtering.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-03"></a>
#### CROP-03 — Rank visuals by incremental evidence value and remove redundant selections

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P1 / M / CROP-01; CROP-02 recommended.
- **Evidence and impact:** `src/prompts/rank_candidates/user.yaml:1–36` emphasizes data density/metrics/insightfulness; `ranking.py:369–435` passes compact candidate rows without the report's analytical narrative. `figure_selection.py:35–78` ranks separate chunks of four; `_crop_refine/workflow.py:60–73,95–96,635–670` sorts by model score with per-kind quotas. There is no selection-level evidence-coverage objective here, so repeated versions of the same metric can consume slots and independently scored chunks may be weakly comparable.
- **Luna implementation:** Add a bounded, grounded editorial context to ranking: report title/topic, available source-page text and candidate-associated captions with page/evidence references, not regenerated prose. Selection currently precedes report analysis (`src/orchestrators/_report_generation_orchestrator/workflow.py:700,723`); do not depend on downstream analytical claims or reorder that pipeline. Link to bounded source evidence units already available at selection time. Require candidate-specific evidence-value reasons and supported source-evidence links in a versioned rank response. After individual scoring, use a deterministic small-set selector: disallow overlapping duplicates on the same page, penalize near-identical supported metric/context, prefer complementary source evidence/geographies/timeframes, and allow unused type slots when no worthwhile table/chart exists. Keep an overall cap and stable tie-breaks. Do not fill quotas with weak visuals or introduce an extra model call until measured need exists.
- **Success criteria:** Labelled top-k usefulness/NDCG improves ≥10% relative to the frozen baseline where room exists; duplicate-equivalent selected visuals ≤5%; all selected source-evidence links resolve to retained source spans; zero fabricated metric/period/unit. Same input yields same deterministic selection given retained rank outputs. Calls stay within existing ranking bounds.
- **Validation:** Add fixture cohorts with duplicate panels, repeated metric on two pages, distinct complementary source evidence, a strong all-chart report, and incomparable model scores from two chunks. Run `python -m pytest -q tests/test_candidate_refine_selection.py tests/test_key_figure_selection.py tests/test_figure_caption_generator.py`; replay selection through the existing report-selection workflow on the fixed labelled corpus. Track precision@k/usefulness and call/token deltas alongside crop completeness.
- **Backlog overlap:** Supports Active P17 adaptive visual stories and E15 selected-visual usefulness. This selects evidence; P17 owns the subsequent public narrative/layout.

**Luna implementation prompt — CROP-03 (copy/paste)**

```text
Implement CROP-03 — Rank visuals by incremental evidence value and remove redundant selections.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-04"></a>
#### CROP-04 — Localize selected visuals using an annotated overview and readable local context

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / M / CROP-01; CROP-05 transform contract before promotion.
- **Evidence and impact:** `_crop_refine/workflow.py:186–216,232–240,354–384` skips vision for `obvious_pass` and supplies one full-page image; `ranking.py:268–279` defines pass from structure/area/caption, not boundary certainty. Current `src/config/app.yaml:741–743` uses adaptive refinement, 110-DPI localization and 216-DPI final crops. Dense labels/shared legends cannot be assumed readable or correctly localized from these signals.
- **Luna implementation:** For the bounded final shortlist, replace the feature-based boundary bypass with mandatory localization until CROP-01 proves an equivalent safe skip. Render an overview with candidate ID and bbox visibly marked plus a local context crop at approximately 180–220 DPI; include neighbouring title/legend/note context. Extend the typed refine request/image service contract and prompt under `src/prompts`, including coordinate-frame metadata. Keep one localization decision per candidate/page batch plus at most one repair; consolidate existing coarse/finalize phases where the two inputs remove the need. Cache identities must include image hashes, render DPI, coordinate transform/version and localization-policy hash; the current `_crop_refine/cache.py:48–120` keys do not include render DPI.
- **Success criteria:** No publication candidate skips localization solely because it has many rows/area/caption. Dense/shared-legend targets meet CROP-01 completeness/coverage goals. Recorded input proves both views and mapping; changing DPI/transform invalidates refinement reuse. Calls remain explicitly bounded, with cancellation of unnecessary work.
- **Validation:** Extend `tests/test_candidate_refine_selection.py` with a fake canonical model service that records real generated overview/local images and returns retained decisions. Test dense labels, same-page neighbouring panels, shared legend and changed-DPI cache miss. Run `python -m pytest -q tests/test_candidate_refine_selection.py tests/test_pdf_crop_service.py`; run the existing crop benchmark plus labelled replay. Actual-model improvement requires an opt-in bounded cohort; offline replay alone cannot prove model localization accuracy.
- **Backlog overlap:** E15 steps 2/3/9/10; supersedes unsafe aspects of Closed C3 shortcuts without claiming vision/refinement is absent today.

**Luna implementation prompt — CROP-04 (copy/paste)**

```text
Implement CROP-04 — Localize selected visuals using an annotated overview and readable local context.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-05"></a>
#### CROP-05 — Reject invalid model geometry and normalize all page-coordinate transforms

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Priority / effort / dependency:** P0 / M / none; use CROP-01 for corpus acceptance.
- **Evidence and impact:** `src/services/_pdf/_crop/refine.py:215–221` intersects a proposed bbox with `page.rect` and substitutes the whole page when empty. `:98–101,140–151` exposes scale factors from rendered dimensions but no explicit rotation/crop-box transform in the response. A bad bbox can therefore become a plausible full-page asset, while rotated/non-default PDF boxes need explicit proof of coordinate mapping.
- **Luna implementation:** Validate finite, ordered, non-degenerate coordinates at the typed contract boundary. Carry the original candidate bbox and an explicit versioned affine transform from page/local-image coordinates to canonical PDF coordinates. Apply exactly one normalization for rotation/crop/media boxes. An invalid/outside proposal must fall back to a validated original candidate bbox with a degraded reason, or produce a typed rejection; never a whole-page fallback. Reject implausible jumps to near-whole-page unless the source-labelled target genuinely is full-page. Preserve canonical candidate identity and page reference.
- **Success criteria:** NaN/infinite/reversed/empty/out-of-page proposals never yield a whole-page accepted crop. Rotations 0/90/180/270 and shifted crop boxes map the intended visual within 1 PDF point on deterministic fixtures. Valid full-bleed infographics remain eligible. Failures are explicit and nonretryable when geometric evidence is invalid.
- **Validation:** Extend `tests/test_pdf_crop_service.py` and `tests/test_candidate_refine_selection.py` using locally built PDFs with asymmetric corner labels, rotation and non-default media/crop boxes; assert emitted crop pixels/components through public PDF operations. Run `python -m pytest -q tests/test_pdf_crop_service.py tests/test_pdf_crop_decomposition.py tests/test_candidate_refine_selection.py`; preserve both PDF benchmark gates. Compare before/after bounded-region outputs on retained PDFs.
- **Backlog overlap:** E15 step 4 and transform/invalid-output acceptance criteria.

**Luna implementation prompt — CROP-05 (copy/paste)**

```text
Implement CROP-05 — Reject invalid model geometry and normalize all page-coordinate transforms.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-06"></a>
#### CROP-06 — Protect the complete semantic bbox through one final geometry pass

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / M / CROP-05; CROP-04 for authoritative localization.
- **Evidence and impact:** `src/services/_pdf/_crop/geometry.py:450–552` expands intersected text then trims small intersections. `regions.py:218–238` subsequently calls chart/table tightening and another strict tightening. `regions.py:450–527` also trims the raster. These consecutive inward operations can remove meaning after a valid localization decision.
- **Luna implementation:** Introduce one service-owned final geometry result containing protected semantic components, safe bbox and explicit permitted background-removal bounds. For publication mode, preserve the localized semantic region; expand to include attached text/rules/components, intersect the physical page, add a small safety margin. Inward deletion is permitted only for verified background/unrelated content, with no overlap with protected components. Remove redundant publication-mode tightening passes rather than adding another heuristic. Keep legacy preview geometry behaviour where not required by this fix. Update artifact producer versions/cache keys for changed geometry.
- **Success criteria:** 100% of required title/axis/legend/label/table/header/note/source component boxes remain inside the emitted crop; modest whitespace is accepted. No removed region overlaps a protected component. Neighbour contamination does not increase against fixed labels; all geometry changes have recorded reasons and are deterministic.
- **Validation:** Add close title, outside legend, long bottom note, dark background, dense edge labels and adjacent-panel fixtures to `tests/test_pdf_crop_service.py`; verify final emitted images rather than private helpers alone. Run `python -m pytest -q tests/test_pdf_crop_service.py tests/test_pdf_crop_decomposition.py`; both candidate and crop benchmark gates; CROP-01 canonical strict-path replay. Golden changes require reviewed visual evidence, not automatic replacement.
- **Backlog overlap:** E15 steps 3/4/6; addresses observed shrink bias through the existing PDF service facade, not a module-count refactor.

**Luna implementation prompt — CROP-06 (copy/paste)**

```text
Implement CROP-06 — Protect the complete semantic bbox through one final geometry pass.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-07"></a>
#### CROP-07 — Repair clipped content by expanding and rerendering the source bbox

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / M / CROP-05/06; CROP-08 defect evidence recommended.
- **Evidence and impact:** `regions.py:569–612` classifies `edge_clipped_content` and `neighbor_contamination` as repairable, then runs the same inward `_content_aware_trim` up to twice and promotes a higher scalar score. Deleting pixels cannot recover missing labels or rows; a score improvement alone does not establish repair.
- **Luna implementation:** Produce typed defect direction/component evidence. Route clipping to bounded outward bbox expansion and rerender from the original PDF; route contamination to conservative removal only when the removed area is proven unrelated. Contradictory/missing direction must reject/escalate, never guess. Let the orchestrator own one repair budget and retry policy; the PDF service owns deterministic rerendering. Re-evaluate every hard completeness defect after repair. Persist old/new bbox, changed edges, attempt count and outcome; do not repair a PNG in isolation when source content is missing.
- **Success criteria:** Each labelled single-edge clipping fixture either restores the required component or ends in explicit rejection within one repair. A crop with any unresolved blocking defect cannot be promoted because its aggregate score rises. No repeated identical bbox repair, hidden model retry, extra publication side effect or unbounded spend.
- **Validation:** Add cut top title/right legend/bottom footnote/left axis plus contamination and contradictory-edge cases. Run `python -m pytest -q tests/test_pdf_crop_service.py tests/test_crop_qa_escalation_generator.py tests/test_candidate_refine_selection.py`; replay canonical report selection through strict QA and escalation with isolated state and retained responses. Compare restored-component rate, rejection reasons and per-candidate call/latency caps on fixed labels.
- **Backlog overlap:** E15 steps 6/7/10; extends Closed C2 escalation by wiring effective repair instead of treating an escalation's `repair` decision as successful output.

**Luna implementation prompt — CROP-07 (copy/paste)**

```text
Implement CROP-07 — Repair clipped content by expanding and rerendering the source bbox.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-08"></a>
#### CROP-08 — Make chart/table completeness a rejecting semantic gate

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / M / CROP-01; CROP-06 protected components.
- **Evidence and impact:** `boundary_detectors.py:207–214` always returns `accepted=True` for table boundaries; `:217–234` checks chart left/bottom edges only; `:71–91` never turns table-boundary failure into a defect. `image_ops.py:225–296` derives completeness mostly from pixel density and catches generic clipping only when all edge densities exceed a threshold. Missing top titles/right legends/table rows can evade these proxies.
- **Luna implementation:** Combine source-aware component coverage/text/rule crossings with conservative raster evidence. Charts validate four edges, axes/labels/legend/title/units/annotations/attached note; tables validate headers, visible row/column extent and outer rules/text crossings. A legitimate full-bleed coloured panel must not be rejected solely for edge colour. Where deterministic evidence cannot establish a required component, use the existing bounded semantic escalation or reject explicitly. Define one canonical defect taxonomy shared by deterministic QA, escalation and release reporting. Semantic hard failures override aggregate readability/score. Do not claim edge-density thresholds alone prove meaning.
- **Success criteria:** Every labelled omitted required component is rejected before asset promotion, with the correct reason and edge/component; zero false acceptance in blocking clipping fixtures. Valid full-bleed/dark-background visuals retain ≥95% eligible coverage on the corpus. Missing/unknown semantic evidence is not silently treated as complete.
- **Validation:** Build matched complete/clipped pairs for all four edges, borderless tables, coloured full-bleed panels, legends outside plot and notes below tables. Run `python -m pytest -q tests/test_pdf_crop_service.py tests/test_crop_qa_scorecard.py tests/test_crop_qa_escalation_generator.py`; existing crop benchmark and independent-label replay. Report precision/coverage by visual type and layout, not only mean QA score.
- **Backlog overlap:** E15 step 8; adds rejecting completeness to existing detectors rather than proposing detectors/QA from scratch.

**Luna implementation prompt — CROP-08 (copy/paste)**

```text
Implement CROP-08 — Make chart/table completeness a rejecting semantic gate.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-09"></a>
#### CROP-09 — Apply one final-publication profile to every reuse and fallback path

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P0 / S–M / none; CROP-08 for semantic proof.
- **Evidence and impact:** `figure_selection.py:825–847` passes `final_crop_dpi` for selected slices, but `:893–928` loads candidate crop paths without validating strict sidecars/profile; `:960–974` fallback CropRequest omits DPI. `_figures/best_figure.py:177–273` can return an extracted embedded image without the strict crop path, and `figure_selection.py:606–626` constructs a legacy asset with no QA proof. Normal-path final-DPI tests already exist; fallback quality/DPI remains the gap.
- **Luna implementation:** Require a compatible publication artifact descriptor before any path is promoted to `ReportFigureAsset`: source/candidate hash, accepted strict QA, producer/policy version, final DPI/profile and image hash. A candidate preview can be reused as evidence but must rerender at the configured final DPI when its descriptor is incompatible or missing. Explicitly pass `final_crop_dpi` to fallback crops. Route the legacy best-image path through the same final validation/render boundary or omit it with a typed no-usable-visual reason. Reject/miss stale/tampered sidecars. Do not merely upscale low-resolution bitmap evidence and claim it becomes readable.
- **Success criteria:** Every public figure asset has accepted compatible `publication_strict` proof and the configured 216-DPI profile under the present configuration; preview-only/lower-DPI/missing-proof assets never silently publish. Warm compatible reuse renders nothing; incompatible reuse rerenders once. Readability failure in low-resolution source images is explicit.
- **Validation:** Extend existing fallback tests in `tests/test_candidate_refine_selection.py`: 110-DPI preview, absent/rejected/tampered sidecar, valid 216-DPI reuse, newly cropped fallback and legacy embedded bitmap. Run `python -m pytest -q tests/test_candidate_refine_selection.py tests/test_pdf_crop_service.py tests/test_render_service_figure_linkage.py`; replay a rank failure and all-crop rejection through selection/render/readiness in isolated output directories. Inspect asset-sidecar links and final DPI.
- **Backlog overlap:** E15 step 5; safeguards existing Closed E7 artifact reuse rather than removing it. Existing reuse tests that expect unconditional path reuse should be updated to assert the public invariant.

**Luna implementation prompt — CROP-09 (copy/paste)**

```text
Implement CROP-09 — Apply one final-publication profile to every reuse and fallback path.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="crop-10"></a>
#### CROP-10 — Treat continued tables and shared-panel visuals as explicit semantic units

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependency:** P1 / M / CROP-01/05/08; CROP-06 recommended.
- **Evidence and impact:** `table_continuation.py:231–326` already recognizes some adjacent wide tables and appends/prepends title/note strips using header-token matches. `regions.py:529–559` stacks those strips around each base image. That does not demonstrate that all continuation body rows were included or that two unrelated similar-header tables belong together. `_write_crop_diagnostics` in `regions.py:714–759` records one base page/bbox, not every composed region. E15 explicitly includes continued tables and shared legends.
- **Luna implementation:** Add a versioned semantic-unit descriptor: component candidate IDs, ordered source pages/bboxes, repeated-header relationship, required shared title/legend/note and complete-versus-fragment status. Detect continuation before final selection so selecting one fragment cannot falsely imply completeness. Default to explicit ineligibility for a single complete-table asset unless all parts are available and reading order/header compatibility is proven. If composing, include the full relevant body regions once, preserve column widths/units and retain per-region transforms/provenance; do not stitch just title/note strips into a falsely complete table. Use the same descriptor to prevent separating dashboard panels that require a shared legend/title. Bound composition size; no speculative arbitrary-document reconstruction.
- **Success criteria:** Every published continued table has all labelled rows/columns/header/units and correct order, or is explicitly rejected as incomplete. Unrelated adjacent tables with matching generic headers never merge. Shared-legend panels retain required shared components and correct identity. Every composed pixel region resolves to an immutable source page/bbox/hash.
- **Validation:** Extend existing `build_stream_country_table_split` fixtures with a two-page complete table, selected-only-second fragment, three-page continuation, unrelated matching-header tables and incompatible column-width case; add independent/shared-legend panel pairs. Run `python -m pytest -q tests/test_pdf_crop_service.py tests/test_pdf_figures_service/test_table_heuristics.py tests/test_candidate_refine_selection.py tests/test_render_service_figure_linkage.py`; labelled strict-path replay with source-coordinate/provenance checks. Verify no missing/duplicated rows, misleading complete labels or new unsupported metric claims downstream.
- **Backlog overlap:** E15 steps 3/8 and provenance requirements; strengthens existing continuation augmentation, does not claim continuation support is absent.

Suggested sequence: begin CROP-01 labels/harness; deliver CROP-05 and CROP-09 first for bounded safety corrections; then CROP-04/06/08/07 for complete cropping; then CROP-02/03/10 for recall, evidence value and complex semantic units. Do not claim E15 closure from these code changes alone: it requires the frozen human-grounded production-path outcome on the exact implementation SHA.

**Luna implementation prompt — CROP-10 (copy/paste)**

```text
Implement CROP-10 — Treat continued tables and shared-panel visuals as explicit semantic units.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice CROP-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="arch-g"></a>
#### ARCH-G — Generate and fact-check figure captions from canonical approved context

**Primary canonical owner:** [E15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / follow-ups C/D, `E15`, `P17`; extends existing `figure_caption_generator.py` and current grounding, not a new multimodal validator service.
- **Evidence / diagnosis:** `report_analysis_orchestrator.py` invokes `generate_figure_captions()` after artifact generation but before the initial comprehensive report-validation pass. Captions use figure context plus generated summary/findings, with image-model output and an optional fail-open detected/legacy caption fallback. The retained-claim inventory primarily targets structured editorial/public prose; the reviewed path does not establish equivalent semantic source-grounding for materially factual new figure captions.
- **Luna implementation:** Generate captions once from the validated promoted factual snapshot, preferably during render preparation or an equivalent post-validation stage; regenerate only when the exact figure/factual context changes. Reuse direct, source-derived captions when descriptive and correct. Bind material generated caption claims to the approved figure/source evidence and run existing protected-fact, quantity and semantic checks as applicable. A caption without established support must fall back to safe source wording or omit the material assertion; an optional caption failure must not bypass E15 image completeness or corrupt provenance.
- **Success criteria:** Invalid or rolled-back insight statements do not feed published captions; wrong quantified/causal/geographical caption claims cannot reach public HTML; optional caption failure does not block an otherwise publishable source-caption fallback, and no unavailable/unsafe visual becomes eligible.
- **Validation:** Test caption claim changes after an atomic repair, cached caption invalidation, source-detected fallback, visually complete but semantically false captions and publication-projection hashes. Use real accepted chart/table assets and one historical failure; measure extra calls, avoided calls and render latency.

**Luna implementation prompt — ARCH-G (copy/paste)**

```text
Implement ARCH-G — Generate and fact-check figure captions from canonical approved context.
Objective: Deliver the verified behavior specified immediately above under canonical E15.
Source: docs/backlog/E-evidence.md, technical slice ARCH-G.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## E16. Make methodology, applicability, and uncertainty decision-grade

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ANA-01`, `ANA-10`, `GRD-05`, `GRD-06`, `GRD-07`, `GRD-10`.

- **Baseline:** Explicit methods/limitations prompts, extraction strategies, family status, validation and free-text presentation exist. `src/schemas/methods_pack.schema.json` and `normalize_methods` still admit arbitrary objects; limitations normalization collapses structures to strings. Typed fact-level page/span identities, finite incomplete/conflict states and claim/action applicability links are absent. Retained PDF goldens include legacy tool-call-shaped methods and non-current limitation shapes; they are compatibility fixtures, not independently labelled methodology-quality evidence. E16 owns the underlying facts/constraints; P8 owns presentation and P16 decision logic.
- **Target behaviour:** Material methodology, scope, limitation, and uncertainty facts are versioned, source-linked, and machine-checkable. Missing disclosure remains an explicit unknown rather than an inferred weakness or invented fact. Claims and decision guidance are qualified or withheld when the evidence's population, geography, period, definition, method, or uncertainty does not support the proposed interpretation.
- **What to implement, in order:**
  1. Build a retained, human-labelled corpus spanning surveys/panels, market sizing, financial/administrative data, modelled forecasts, experiments, interviews/thought leadership, mixed-method reports, and reports with no usable method section. Label explicit sample/base, population, geography, fieldwork/data period, collection mode, weighting, coverage, metric definition, model/forecast basis, source-stated uncertainty, limitation, conflict, and applicability facts with exact evidence locations.
  2. Replace loose methods/limitations with a versioned typed contract and legacy adapter. Use finite `reported`, `not_reported`, `not_applicable`, `conflicting` and extraction-incomplete/unknown states. `not_reported` requires sufficient source coverage; legacy strings cannot acquire fabricated authoritative page/span roots.
  3. Extend existing methods/limitations prompt/extraction/reuse boundaries without another model step. Reject tool-call/operator/scaffold objects before accepting domain facts. Parse dates, samples, geographies, bases, units and definitions deterministically where adequate; validate probabilistic output against approved source roots and preserve abstention.
  4. Derive finite, explainable applicability/evidence-strength outcomes for the claims and decisions that depend on these facts. Record reason codes and the relevant scope mismatch or unknown; do not manufacture statistical confidence intervals, methodological quality scores, or causal strength when the source does not provide the inputs.
  5. Make claim validation, P16 decision synthesis, summaries/expert commentary, and cross-report comparison consume the same applicability constraints. P8 projects a concise safe subset publicly; internal provenance, diagnostics, and unsupported inferred judgments remain non-public.
  6. Add contract round-trip/schema snapshots, legacy-artifact migration tests, labelled-corpus extraction/grounding tests, contradiction/scope-mismatch fixtures, thin-source abstention fixtures, and retained expert-review evidence on the exact implementation SHA.
- **Acceptance criteria:**
  - Every accepted reported methodology/limitation fact has exact approved-source evidence identity and page/span provenance; no accepted fact invents sample size, fieldwork, weighting, geography, definition, uncertainty, model basis, or limitation.
  - On the retained labelled corpus, explicitly stated material facts achieve at least **95% recall**, while **100% of facts admitted to public or decision synthesis are human-verified correct and source-supported**; misses/rejections are reported separately so precision cannot be raised by suppressing the corpus.
  - Missing or ambiguous disclosure produces a typed unknown/conflict with an actionable reason, never a fabricated value, unqualified quality score, or silent assumption.
  - Independent source labels establish methodology accuracy; legacy PDF goldens remain compatibility tests. Tool/operator objects are never facts, and failed/incomplete extraction cannot be counted as source silence. Report extraction, completeness, applicability and compatibility denominators separately.
  - Every material claim or action whose applicability is limited by population, geography, period, definition, method, or uncertainty is explicitly qualified or withheld; incompatible scopes are never merged into one comparable trend.
  - Two independent methodology reviewers reach at least **90% agreement** with the system's supported/limited/unknown decisions on the retained cohort, with disagreements retained by reason code for remediation.
  - The change adds no provider call beyond the existing evidence/methods generation path, preserves legacy artifact readability through the declared transition, and passes schema, grounding, claim-validation, P6/P8/P16, readiness, and publication-projection tests.

### Luna implementation prompt — E16

```text
Work on E16 — Make methodology, applicability, and uncertainty decision-grade at the current MarketLense HEAD.
Owner specification: docs/backlog/E-evidence.md; canonical status: CONSOLIDATED_TODO.md.
First inspect the current implementation and the unmet acceptance criteria in this outcome.
Select one coherent, highest-impact unverified slice; consult its technical specification below.
Follow AGENTS.md, reuse canonical modules/contracts/tests, and avoid speculative architecture.
Preserve all factual, provenance, reliability, budget and publication guards.
Verify affected success/failure paths, downstream behavior and actual outputs where relevant.
Record exact commands/results, skipped checks, SHA, cohort, evidence, residual gaps and rollback.
Only close the canonical outcome after all its acceptance criteria have evidence.
Commit and push the scoped change, including the necessary backlog evidence update.
```
 
### Linked technical implementation slices

Technical IDs below are **subtasks or investigations**, not additional canonical Active outcomes. Status notes are historical catalogue/reconciliation claims and require current-HEAD verification.
 
<a id="ana-01"></a>
#### ANA-01 — Preserve supported metric context through projection and readback

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P0; M, three slices; GRD-07 for newly validated atomic observations. Existing metrics with already-approved context can be migrated independently. **Owner/backlog:** analytics projection contracts/store/readback; bounded extension to E16 methodology/applicability and P8 evidence transparency, not a second grounding validator.

**Evidence and impact:** `src/schemas/artifacts.schema.json:84–122` already carries `source_display_value`, numeric metadata, timeframe, geography, segment, comparator, subject, cohort, denominator and observation status. `_build_metrics()` in `src/generators/_analytics_projection/builders.py:117–159` discards them; `ReportMetricProjection` in `src/contracts/analytics_projection.py:155–170` lacks corresponding fields. `src/services/_analytics_store/cross_report_read.py:334–353` then provides only `context="pages=..."`. **Confirmed information loss:** downstream analysis cannot reliably distinguish a forecast from an observation or two differently defined percentages. The incidence of resulting bad Briefings is not measured.

**Luna implementation:** (1) Add a versioned context/quantity projection using approved artifact fields without deriving missing subjects, converting currencies or normalizing denominators. Preserve raw/source-display values alongside validated numeric metadata. (2) Add the smallest reports migration and lossless round-trip adapters; legacy rows carry explicit unknown fields, not invented defaults. (3) Pass retained context into raw-metric references and canonical embedding metadata where useful, invalidating only genuinely changed embedding identities. Comparison consumers must require supported compatibility, using GRD-07 rather than rechecking source numbers here.

**Success criteria:** All supported fields round-trip exactly on 30 labelled metric cases; incompatible cohort/geography/forecast pairs never become equivalent observations. Valid legacy rows remain readable with unknown context and zero provider calls; migration is idempotent.

**Validation:** `python -m pytest -q tests/test_analytics_projection_foundation.py tests/integration/test_analytics_store_cross_report_reads.py tests/test_cross_report_analysis_contracts.py`. Add fixtures for percent versus percentage points, millions versus billions, denominator changes and forecasts; replay canonical projection→read→Briefing inputs with temporary SQLite and recorded external boundaries.

**Luna implementation prompt — ANA-01 (copy/paste)**

```text
Implement ANA-01 — Preserve supported metric context through projection and readback.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice ANA-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ana-10"></a>
#### ANA-10 — Separate publication date, observation period and projection timestamp

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P0; M, three slices; none; ANA-01 supplies metric-level observation periods. **Owner/backlog:** analytics temporal projection/filtering; reuse existing publication-metadata resolution and E16 applicability, not another publication-date resolver.

**Evidence and impact:** `_report_date()` in `src/services/_analytics_store/cross_report_read.py:124–133` uses report `time_period`, otherwise the projection date. `_report_passes_filters():182–190` compares raw period strings lexically to ISO dates. Source selection subsequently parses `report_date` as a day (`src/generators/_cross_report_analysis_input/shared.py:109–126`) and scores recency. **Confirmed semantic conflation:** an undated old report reprojected today appears recent, while valid year/quarter/range periods become unparseable or inconsistently filtered. Existing source publication tables already have date/status/precision (`src/services/_sqlite_migration/_reports/schema.py:591–592,619–621`), so the required source of truth exists.

**Luna implementation:** (1) Extend analytics contracts/store/readback with supported publication date plus precision/status, observation-period bounds where explicitly known, and separate projection timestamp. Use existing resolved metadata; do not infer publication from upload/processing time. (2) Define each request date filter's semantic target explicitly and use validated interval comparison for partial dates; unknown dates abstain or receive a named exclusion reason. (3) Calculate recency only from the selected authoritative date semantics and retain unknown status; version/adapt legacy rows without fabricating exact January 1 dates.

**Success criteria:** Reprojecting unchanged content cannot alter publication recency. All 24 temporal fixtures filter correctly: exact dates, years, quarters, ranges, unknowns and malformed values; projection dates never substitute for publication. Equivalent interval forms yield identical membership, and conflicting/unsupported dates remain unknown. Migration is repeatable and provider-free.

**Validation:** `python -m pytest -q tests/integration/test_analytics_store_cross_report_reads.py tests/test_analytics_projection_foundation.py tests/test_cross_report_analysis_input_generator.py tests/test_source_identity_provenance.py`. Replay one old report before/after reprojection with a controlled clock and canonical source selection; assert stable membership, recency and source provenance, then run the affected Briefing theme-selection fixtures.

**Luna implementation prompt — ANA-10 (copy/paste)**

```text
Implement ANA-10 — Separate publication date, observation period and projection timestamp.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice ANA-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-05"></a>
#### GRD-05 — Preserve support grade and distinguish source extracts from model rationale

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P0 / S–M, two slices / GRD-01/02 / findings normalization and support metadata. **Backlog:** E16 underlying evidence-strength facts and A21; public presentation remains P8, synthesis remains P16.

**Evidence and impact:** `src/generators/evidence_packs/findings_strategy.py:43–46` accepts `rationale` as fallback `evidence`; its normalized payload at lines 53–70 omits `quality_grade`, `support_grade` and `evidence_quality_grade`. `src/generators/validation/claim_support.py:190–238` consumes these grades but defaults findings to `explicit_finding`. **Confirmed and locally reproduced:** `weak_paraphrase` is dropped by `normalize_findings()`. A model explanation can therefore become evidence-shaped text and missing explicit weakness can become a stronger default. Separate source-fidelity checks still exist, so this is not evidence of a whole-pipeline gate bypass.

**Luna implementation:** (1) Define finite evidence-kind/support-grade semantics, preserving allowed grades across normalization, schema and retained packs. Keep source excerpts, model rationale and navigation summaries in separate fields. A missing grade is unknown/unassessed, not automatically direct proof. (2) Derive promotion to source-backed only from successful canonical source-root fidelity; do not trust a model's `direct_quote` label alone. Maintain a declared legacy adapter and update relevant prompts through prompt_service. Strong-claim policy consumes the canonical support grade rather than a parallel heuristic.

**Success criteria:** Weak grades survive all round trips; rationale-only findings cannot masquerade as literal source extracts. Grade promotion has retained source-fidelity evidence. Strong quantitative/absolute claims with unresolved support are qualified/withheld; valid direct facts retain current inexpensive deterministic paths.

**Validation:** Run `python -m pytest -q tests/test_evidence_pack_common.py tests/test_evidence_pack_generator.py tests/test_primary_generation_prompt_grounding.py tests/test_claim_validation_generator.py`. Add weak-grade, rationale-only, direct-extract, unknown-grade and forged-direct-grade fixtures; canonical normalization→source-fidelity→summary-support replay must preserve grade/root identity and show zero additional provider calls on unchanged valid deterministic evidence.

**Luna implementation prompt — GRD-05 (copy/paste)**

```text
Implement GRD-05 — Preserve support grade and distinguish source extracts from model rationale.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice GRD-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-06"></a>
#### GRD-06 — Retain all evidence fragments instead of discarding everything after the first

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P1 / M, three slices / GRD-01/03/05 / evidence-pack adaptation. **Backlog:** A21 provenance and E16 applicability facts; CROP-10 handles visual/table continuation rather than textual evidence adaptation.

**Evidence and impact:** `src/generators/evidence_packs/common.py:156–182`, `extract_evidence_text()`, returns the first usable item in an evidence list. `normalize_findings()` at findings-strategy lines 43–46 uses that scalar extraction. **Confirmed and locally reproduced:** a value fragment followed by a geography/time/sample fragment is reduced to the first string, although plural pages remain. This loses qualifications that quantitative support needs and can cause either rejected valid claims or accepted overbroad interpretations; full-pipeline rates are unmeasured. Naively concatenating all fragments would also erase which qualifier belongs to which observation.

**Luna implementation:** (1) Introduce a bounded versioned fragment list with fragment identity, source text hash, page/span root, role and grouping relationship. Preserve scalar legacy evidence as a single explicitly adapted fragment. (2) Normalize every valid fragment, retaining deterministic order and deduplicating only identical source identity/hash. Cap fragment counts/characters using existing payload limits; overflow must be explicit, not silently dropped. (3) Feed claim-specific fragment groups to existing support/semantic inputs, preserving quote boundaries and qualifiers; retain a display string only as a derived compatibility field, never the authoritative lineage.

**Success criteria:** Value, denominator, period, geography and note fragments survive normalization/persistence without unrelated groups merging. Unsupported/unrooted fragments cannot become authoritative by adjacency. Same fragment group produces stable evidence hashes; changed qualifiers invalidate affected support. Provider input growth stays bounded.

**Validation:** Run `python -m pytest -q tests/test_evidence_pack_common.py tests/test_evidence_pack_generator.py tests/test_claim_validation_source_pages.py tests/test_retained_claim_grounding.py`. Add scalar/list/dict, multi-page qualifier, duplicated fragment, unrelated observation, empty fragment and overflow fixtures. Replay canonical source preparation→pack→claim package and assert complete fragment/root preservation, bounded serialized size and unchanged no-extra-call behavior for scalar legacy valid cases.

**Luna implementation prompt — GRD-06 (copy/paste)**

```text
Implement GRD-06 — Retain all evidence fragments instead of discarding everything after the first.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice GRD-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-07"></a>
#### GRD-07 — Bind numeric values to atomic source observations, not an unordered number bag

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P0 / L, three bounded slices / GRD-02/03/06 / source quantitative support. **Backlog:** E16/A21 correctness foundation; ANA-01 owns lossless downstream metric projection/storage and ANA comparison work consumes these supported observations.

**Evidence and impact:** `src/generators/claim_validation_generator.py:550–577,1637–1667` flattens cited text into quantities and accepts each claim quantity when any matching evidence quantity exists. `src/contracts/protected_facts.py:213–240` compares sets of explicit values/units, while `metric_claim_text()` at claim-validation lines 456–475 assembles available context fields. **Confirmed and locally reproduced:** the fidelity validator locally supports “France 20%, Germany 40%” against “France 40%, Germany 20%”. Existing protected dimensions catch many mismatches, but unordered value/geography sets do not establish the relationship between them. This reproduction does not prove later full validation/publication acceptance.

**Luna implementation:** (1) Retain bounded atomic observations from approved source fragments: value/comparator/unit, subject, geography, period, population/denominator, observation status and span/cell root. Preserve raw displays and explicit unknowns. (2) Match claim observations directionally to one source observation or an explicitly documented source-linked derivation; matching different pieces from unrelated rows is forbidden. Simple supported extraction stays deterministic; ambiguous layout relations use existing bounded semantic evaluation or abstain. (3) Adapt retained metric claims to observation IDs and keep existing protected-fact diagnostics, hashes and gates authoritative. Do not normalize prices/periods/denominators or invent causal support.

**Success criteria:** Country/value, period/value and denominator/value permutation fixtures are never deterministically supported. Exact supported observations remain zero-provider; ambiguous relationships stay unresolved. Every accepted numeric relation traces to one approved observation/derivation and all displayed qualifiers.

**Validation:** Run `python -m pytest -q tests/test_claim_validation_generator.py tests/test_grounding_protected_facts.py tests/contracts/test_protected_facts.py tests/test_artifact_normalization_source_fidelity.py`. Add swapped countries, swapped forecast years, duplicate percentage/different denominators, signed directions, bounds and valid two-row fixtures; source→pack→metric→retained-claim replay plus labelled source observation review is required before claiming factual-error reduction.

**Luna implementation prompt — GRD-07 (copy/paste)**

```text
Implement GRD-07 — Bind numeric values to atomic source observations, not an unordered number bag.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice GRD-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-10"></a>
#### GRD-10 — Carry approved source-root lineage through cross-report evidence joins

**Primary canonical owner:** [E16](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P1 / M–L, three slices / GRD-01/03/07; coordinate ANA-01 / cross-report evidence reference contract. **Backlog:** P8 inspectable support, E16 applicability and A21 provenance. Existing frozen source hashes, report-scoped IDs and fresh-embedding checks remain intact; this is not another SYS output-hash/cache bug proposal.

**Evidence and impact:** `src/contracts/_cross_report_analysis/selection.py:222–240`, `CrossReportEvidenceReference`, has scoped evidence/report/entity IDs and open `source_metadata`, but no typed approved span/root/support disposition. `src/services/_analytics_store/cross_report_read.py:268–331` emits claim/finding evidence/pages and quote speaker/citation without canonical claim-package/span-root bindings. `src/generators/cross_report_analysis_generator.py:219–255`, `_validate_references()`, verifies selected-ID membership. **Confirmed metadata seam:** reference existence is established, but accepted original-source support is not encoded there. Hash-pinning and selected-ID validation already exist; fabricated synthesis acceptance is not proved.

**Luna implementation:** (1) Version cross-report references with approved report-artifact/source identity, claim-package/support-root identity, rooted spans and applicable observation IDs; project only bounded non-sensitive lineage. (2) Resolve joins within the existing read snapshot and reject/hold missing, mismatched or unapproved roots; legacy rows may remain diagnostic-only with explicit unavailable status until canonical projection refresh. (3) Carry immutable roots through synthesis evidence maps and retained output so approved citations can show page/source support without internal IDs. Preserve existing frozen-cohort and embedding freshness logic; no direct PDF/provider reread per citation.

**Success criteria:** Every accepted factual synthesis reference resolves to an approved original support record in the pinned source set. Orphaned, superseded and cross-report-colliding roots never silently become public support. Same source snapshot replays with zero extra provider calls; diagnostic unknown lineage is not claimed verified.

**Validation:** Run `python -m pytest -q tests/test_cross_report_analysis_contracts.py tests/integration/test_analytics_store_cross_report_reads.py tests/test_cross_report_analysis_input_generator.py tests/test_cross_report_analysis_generator.py`. Add temporary SQLite fixtures for valid joins, orphaned roots, refreshed source artifacts, report-scoped collisions and legacy missing lineage. Replay read→assemble→synthesize→render with recorded boundary results and reconcile every retained public reference to its approved source/span identity.

**Luna implementation prompt — GRD-10 (copy/paste)**

```text
Implement GRD-10 — Carry approved source-root lineage through cross-report evidence joins.
Objective: Deliver the verified behavior specified immediately above under canonical E16.
Source: docs/backlog/E-evidence.md, technical slice GRD-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update E16 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
---

## E17. Reduce LLM input, output, and cache cost without quality regression

**Canonical status:** Active; added 2026-10-11 as a new optimisation outcome, not as a completed code change or a refreshed run. **Mapped technical slices:** none from the archived proposal index; the five ordered implementation stages below are E17-local slices under this one canonical owner. **Priority:** P1; execute after current critical correctness/reliability blockers, unless measurement can proceed independently.

- **Baseline:** The retained 2026-10-06 single-report critical-path profile (47 calls) records 423,109 input tokens, 107,087 output tokens (35,614 reasoning tokens), and 53,889 cached-input tokens; grounding consumed 132,676 input and 72,460 output tokens. These are observed values for **one historical run**, not five-report averages, expected savings, or proof of current production economics. On inspected 2026-10-11 HEAD, `src/generators/validation/grounding.py` repeats `evidence_json` across bounded batches; `src/schemas/grounding_validation_output.schema.json` requires 12 protected dimensions with claim/evidence/status triples and repeated text; `artifact_base_variables` serializes whole DocMap/evidence packs for artifact prompts; and `src/services/_llm_service/openai_shared.py` does not populate cached-input telemetry in its Responses metadata adapter. Existing usage/pricing contracts record cached reads but not separately attributable provider cache-write tokens. Scope/methods/limitations can reuse the same shared retrieved source context. Do not extrapolate hypothetical savings from one report.
- **Target behaviour:** The existing LLM service sends the smallest **semantically sufficient** inputs and receives the smallest **complete, verifiable** structured outputs; provider caching reduces actual billed cost only where worthwhile. Source coverage, protected factual distinctions, exact evidence/provenance identities, editorial depth, successful autonomous completion, retries, and end-to-end elapsed time remain at least as good as the accepted baseline. Do not add another cache, token service, or generic context-rewriting layer.

- **What to implement, in order (one independently verified slice per commit):**
  1. **E17.1 — Attribute costs and establish baseline (P1).** Reuse the canonical provider usage adapter, usage ledger, costing/rate-card and existing quality/provider profiles. Measure per namespace/attempt: raw input/output, reasoning, cached-input reads, provider cache-write tokens **only where explicitly exposed**, known cache policy, charged/estimated cost, requests, repairs and wall-clock time; include relevant prompt-component sizes (instructions, schema, shared context, task-specific evidence and duplication) without logging sensitive prompt/report text. Reconcile Chat Completions and Responses adapters; unsupported write telemetry must be `unknown`, never silently zero. Respect A12/C1 accounting, A14 route economics and E10 reviewed price ownership; change the minimum contracts/migrations needed without duplicating those outcomes. Pin the existing frozen five-report cohort and accepted quality baseline before optimisation.
  2. **E17.2 — Compact grounding *output* contract (P1).** Investigate the actual share of reasoning versus JSON serialization before modification. Use a versioned, smaller provider-facing result with exact item IDs, verdicts, proposition status, necessary protected-dimension decisions and source/claim literal values where material. Omit echoed claim text and fully unknown dimension triples only where a deterministic, unambiguous adapter reconstructs the existing complete canonical contract. Preserve all 12 protected dimensions, incompatible facts, explicit unknowns, violation type/reasons, every public/retained item, fail-closed incomplete-coverage checks and substantive model judgment. Keep downstream validators, caches, claim package, recovery and publication contracts authoritative; version identities/invalidate incompatible reuse. Benchmark false accepts/rejects and structured recovery; do **not** initially lower reasoning effort or `max_output_tokens` to force shorter responses.
  3. **E17.3 — Remove redundant *input* context at generation boundaries (P1).** Measure overlap and eliminate only proved duplication: repeated grounding `evidence_json` versus claim-attached evidence; source-relevant corroboration without losing visual/source rechecks; and irrelevant full DocMap/evidence-pack fields in editorial plan, summary, insights, quotes, cover semantics and other artifacts. Use explicit task-specific projections built from existing canonical data, preserving original exact IDs, chart/table tuples, pages, source spans, period/population/caveats, counter-evidence, breadth and editorial-plan dependencies. Never strip source text by generic line-based truncation or replace the high-coverage DocMap with an unverified summary. Keep the internal canonical representations unchanged. Low-risk semantic-validation/ranking output shaping can be trialled only after the dominant measured opportunities.
  4. **E17.4 — Calibrate provider prompt-cache policy (P1).** Verify provider-specific supported controls and pinned SDK before using explicit cache hints or attempting to disable writes. Preserve beneficial stable-prefix reuse, especially grounding; avoid deliberately writing one-off report-specific bodies, images or OCR payloads without a demonstrated benefit. Keep local semantic response caching and E9 prompt-family materialisation separate from provider prefix caching. Compare cold/warm scenarios and cache-read/write economics, token charges, retries and latency; do not mistake cached tokens for physically avoided input tokens. If the provider does not expose cache-write quantity/control, state that limitation and optimise only measurable policy aspects.
  5. **E17.5 — Evaluate conditional secondary savings (P2).** Test combining scope, methods and limitations extraction into one schema-valid response from their shared source context, using existing pack normalizers/validators/status/provenance and preserving independent abstention/repair semantics; adopt only if complete coverage, parallel wall-clock time and reliability do not regress. Optionally trial smaller, equivalent semantic-verdict, figure-ranking, editorial-planning and cover-semantics responses. Do not shorten material DocMap, analytical insights, summary or expert reasoning simply to reduce output; if a candidate provides no credible net benefit, record **no change needed**.

- **Acceptance criteria:**
  - Exact-HEAD, frozen five-report **baseline and candidate** runs have compatible source/PDF hashes, task policies, prompt/schema identities, quality disposition and a per-namespace/attempt input/output/reasoning/cache/cost/latency/repair table. Historic single-run numbers are context only. Record any unmeasurable provider write usage, not manufactured estimates.
  - Output compaction retains one exact matching verdict per requested item and full canonical protected-fact semantics; no unknown/unsupported/contradicted dimension is fabricated or silently promoted to supported. Include adversarial numeric subject/cohort/period/denominator swaps, source ambiguity, unsupported editorial premises, incomplete JSON, cache-invalidation and repair/replay fixtures.
  - Input changes retain material report-theme breadth, relevant contrary evidence, exact source spans/IDs, methodology/limitations, chart/table relationships and all source-sensitive gates; no new factual false accepts, missed material source evidence or editorial flattening. Real report outputs, not only schemas/fixtures, are inspected.
  - Compared with accepted five-report results, no previously publishable report becomes invalid, and there is no material regression in grounded factual correctness, failure/repair rate, first-attempt success, publishing readiness, P6 editorial acceptance criteria, A21 reliability or publication projection. Re-run stochastic comparisons where one attempt cannot distinguish variance.
  - Each accepted change shows a **measured** improvement in total billed provider cost per successfully ready/publishable report, with wall-clock time non-regressing; report raw token changes separately from billed cache savings, retries, and any quality-recovery overhead. Savings targets are not assumed or achieved by narrowing the evidence corpus.
  - E9/A15/E10/R1/A21 and existing immutable provenance, privacy, budget, review/approval and sandbox publication safeguards remain authoritative. Before marking E17 Closed, retain results and producer SHAs in the existing `docs/quality/` or `docs/CTO_evidence/` evidence structure. If the cohort cannot substantiate a change, record `no change needed` and leave it unimplemented.

**Evidence update — 2026-10-25 (E17 P1.1 scoped verified-grounding input):**
The minimal `ee5ea175` slice removes only the repeated report-wide
`evidence_json` from verified grounding batches; complete canonical facts and
linked evidence remain in the existing batch payload, normal mode is
unchanged, recovery uses the same scoped variables, and the verified cache
identity advances with a `linked_batch_v1` scope marker. The accepted Adjust
baseline at `9b6ce50c` was not rerun. One fresh isolated optimized run on the
same hash-matched PDF reduced grounding input from **138,905 to 76,560
tokens (-44.88%)** and grounding cost from **$0.033034 to $0.029490
(-10.73%)**. The whole run observed **81 to 74 calls**, **1,017,364 to
831,132 input tokens**, **$0.197232 to $0.168355 (-$0.028877)**, and **1,144.0
to 1,063.0 seconds**; the whole-run deltas are not fully attributed because
the fresh model run selected a different non-grounding call mix. Three
structured-output recovery calls succeeded, with zero automatic repairs and
no workflow retry. Five final insights, five metric-spine rows, validation,
public editorial quality, and publication readiness passed; unsupported and
unresolved retained factual counts were zero. Direct PDF review confirmed
pages 9, 19, 29, and 35. The change is **KEPT** for the measured grounding
saving; E17 remains Active pending broader staged economics evidence. Full
metrics, repair ledger, and limitations are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Current-head implementation evidence — 2026-10-31:** The semantic-authority
slice routes active material semantic judgments through the existing LLM
grounding, qualification, category-fit, visual-ranking, cross-report, and
independent public-editorial stages. Technical source identity, page/span and
schema checks remain deterministic and fail closed. The regenerated prompt
baseline is 113,206 tokens / `$0.024974` over 51 fixtures, and the unchanged
fixture gate passes. Focused contract/static verification passed, but the
provider-free frozen-five replay could not locate retained artifacts or source
PDFs in the active worktree; no live quality claim is made. E18 therefore
remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 is
**unstarted/not ready** pending a valid current-SHA real-report replay.

**Completion evidence — E17 P1.1 — 2026-10-25:** Provider-free integration
tests now exercise real verified multi-fact batch construction and the actual
structured-output recovery path. They prove exact linked-fact retention,
exclusion of unrelated report facts, existing rejection of unknown evidence
IDs, verified recovery with `evidence_json="[]"`, and unchanged legacy recovery
serialization. The retained Adjust audit reconciles seven primary grounding
calls in each run: 138,905 → 76,560 input tokens and $0.033034 → $0.029490
primary grounding cost, a measured $0.003544 (10.73%) saving. The optimized
run's three successful structured-output recoveries are accounted for once in
the whole-run total; batch 06's trigger remains unknown because its retained
primary and recovery usage events contain no failure code or validation
diagnostic. The 59.482-second summed grounding-provider increase is retained
as an observation, distinct from the 1,144.0 → 1,063.0-second report
wall-clock decrease. The focused provider-free suite passed 236 tests; no
production behavior, prompt, schema, repair policy, publication state, or
live benchmark changed. **E17 P1.1 is complete; E17 remains Active.** E17.2
and later E17 slices remain unstarted. See the completion subsection in the
[Step 2 evidence report](../quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-10-25 (E17 P1 visual-claim parallelism; reverted):**
One isolated two-worker Adjust experiment at `b27dd1c0` reduced the visual
provider-request envelope from 362.039s to 218.996s with observed two-call
overlap, but whole-run duration improved only 9.38% (1,063.000s to 963.246s).
Calls, input tokens, output tokens, and estimated cost increased from 74 /
831,132 / 142,426 / `$0.168355` to 78 / 942,509 / 164,256 / `$0.192903`.
The run ended `validation_failed`, with 16 admitted facts versus the retained
scorecard's 19, non-substantive grounding, and failed publication readiness.
The production change was reverted in `d064e39d` and its experiment-only test
removed in `a594cea7`; sequential behavior remains the only enabled mode.
This is **no change needed** evidence for E17's parallelism slice, not a claim
that concurrency caused the stochastic grounding failure. Full measurements
and source review are in the Step 2 evidence report.

### Luna implementation prompt — E17

```text
Work on E17 — Reduce LLM input, output, and cache cost without quality regression at the current MarketLense HEAD.
Canonical status: CONSOLIDATED_TODO.md. Owner specification: docs/backlog/E-evidence.md.
Read AGENTS.md and the E17 baseline, staged work and acceptance criteria; inspect current code,
retained provider profiles, existing services/contracts and the accepted frozen five-report cohort.
Implement only the next unverified E17 stage, starting with E17.1 measurement. Do not combine
the five stages or relax factual/semantic, editorial, reuse, budget or publication safeguards.
Reuse existing usage, cost, schema, prompt, recovery and benchmark infrastructure.
Prove the objective with focused/adversarial tests and five-report before/after quality,
total billed cost, retries and wall-clock evidence; inspect actual outputs. Never assume savings.
Document exact HEAD/cohort, commands, measured results, skipped checks and remaining risks.
Update the canonical backlog evidence accurately; close E17 only when all criteria pass.
Commit and push the smallest verified slice.
```



---

## E18. Stabilize LLM report analysis and first-pass validation

**Luna-only Capgemini diagnostic (2026-12-04):** fresh isolated run
`C:\v63\fr-0r6qhv87` at `7c85e53b` failed publication readiness after
325 Luna calls, $0.892542 estimated provider cost and 3,198.047 seconds; it
made no WordPress write. Eight candidates were evaluated, seven admitted and
one quarantined. Two report-level retries followed truncated visual source
comparisons at the inherited 2,048-token limit. The final attempt reached
editorial validation and a transactional repair, which rolled back. Initial
grounding identified unsupported summary additions and a willingness-to-pay
claim overstated as certain payment. Post-repair grounding rejected a key
figure for a universal-expectations assertion that appears in the source
reading but not in the actual retained claim: a false rejection, not proof
that the repaired report passed. The separate retained Activate negative
control also showed Luna falsely accepting an unsupported segment relationship.

The source-comparison policy now explicitly allows 8,192 output tokens, as
already configured for visual correction; incomplete output remains a typed,
retryable failure. This targets the observed limit only: the exact truncated
provider request was unavailable for replay, and real-report success at the
new budget and reliable semantic grounding remain unproven. No Astra or Sol
calls were made. E18 remains active; do not promote on these results.

**Next Luna-only Capgemini run:** fresh run `C:\v64\fr-38luisry` at
`bb2c35da` passed visual source comparison without the previous report-level
truncation retries, then failed before validation when summary output hit its
8,192-token limit and two model recovery attempts failed exact soft-copy
provenance coverage. It used 151 provider calls, $0.309315 and 1,785.390
seconds; no report or WordPress publication resulted. The summary output
allowance is increased to 16,384 while keeping provenance validation and
bounded recovery intact. The failed recovery payloads were not retained, so
the reason for their provenance mismatch and live reliability with the larger
allowance remain unverified. The known semantic-grounding issues above also
remain open.

**Luna-only retest at `2949fc87`:** isolated run `C:\v65\fr-ap8x_fqy`
completed visual verification and summary generation without either preceding
output-limit failure or report-level retry. It evaluated eight candidates,
admitted six and quarantined two. Initial validation flagged two generic
insight implications and a hedged LinkedIn interpretation. One automatic
repair was rolled back because revalidation of an unchanged summary found the
overall survey sample could be mistaken for an unstated item-level base. This
is a material ambiguity and was not overridden. The run failed readiness after
244 Luna calls, $0.598620 and 2,431.563 seconds; no WordPress write occurred.
It does not demonstrate first-pass/first-repair acceptance or resolve the
previous recovery-payload and semantic-validation limitations.

The verified-summary prompt now distinguishes the overall study sample from
unspecified item bases and confines any caveat to the affected results. In a
bounded Luna component replay using the retained facts and selected insights,
the first draft used an overbroad item-base caveat. After narrowing the
instruction, one further replay explicitly limited it to the three affected
percentages and retained a separately stated per-wave sample; it omitted rather
than misstated another known item base. This is not a full workflow or an
independent factual acceptance, and the previous semantic false acceptance and
provenance-recovery mismatch remain unresolved.

**Luna-only retest at `1a49e03a`:** `C:\v66\fr-sdrytxnc` admitted six of
eight candidates and reached factual and editorial review, but failed during
summary regeneration before candidate promotion with
`soft_copy_claim_provenance_coverage_invalid`. It used 190 Luna calls,
$0.471802 and 2,342.891 seconds; no WordPress write occurred. A separate
provider-free reproduction showed that repairing one of two identical public
sentences could retire their shared provenance and cause an exact-partition
failure. A trial preserving the old binding passed focused tests but was
reverted: a replaced claim can also have been removed for factual or evidence
reasons, so preserving it without an action-specific contract could undermine
safe removal. The live repair response was not retained, so this reproduction
is not proof of that run's exact root cause.
First-pass/first-repair readiness and the semantic false acceptance remain
unresolved.

A provider-free production-boundary regression subsequently reproduced a
distinct sequential-summary handover defect: a second targeted repair checked
the original rather than the current working provenance and could incorrectly
rebind the first repaired sentence to the second target's evidence. The atomic
binding projection now uses the current working provenance when present; its
baseline remains the fallback before any repair. Two separate target repairs
retain their respective evidence bindings in the regression. This simulation
does not establish the unretained live model response or prove end-to-end
acceptance; explicit claim removal and independent validation remain in force.

Direct provider completion retrieval later recovered the three real repair
responses from the `1a49e03a` failure. A production-boundary replay of those
responses reproduced the failure without new model calls: the third response
patched three claim indices in one paragraph, but the second write attempted
to partition already-modified text against the old provenance. Repair
validation and application now resolve all such offsets on the same original
text and apply non-overlapping edits together. Continuing that exact replay
exposed a superseded earlier binding and an evidence-map row removed despite
its evidence remaining in a multi-fact binding; both handovers are now
covered by focused regressions. With the three recorded responses and one new
bounded Luna continuation, the retained candidate passed scope and structural
integrity checks. It is not independently factually or editorially accepted:
the 49% observation was weakened in the executive summary and other claims
still require review. The live continuation used 18,617 input and 739 output
tokens at an estimated $0.002231; a separate earlier continuation was used to
diagnose the evidence-map failure. No publication occurred.

A subsequent independent validation of that retained candidate rejected the
unchanged claim-map copy of the corrected TLDR as overbroad. Summary repair
planning now includes a corresponding map row only when exact public text,
canonical evidence identity and unique row identity agree; the repair updates
that row only when the replacement retains the same evidence binding.
Ambiguous rows remain untouched and must pass normal validation. A retained
Capgemini-input replay with five new Luna calls produced matching TLDR and map
wording and passed scope and structural integrity; it used 115,371 input and
2,254 output tokens at an estimated $0.012664. This is not an end-to-end pass:
the 49% finding was weakened in the executive summary and the candidate still
requires independent factual and editorial review. No publication occurred.

Production validation of this replay failed: independent review identified an
unqualified 49% map claim and possible conflation of survey-wide and item-level
bases in two summary claims. Grounding also rejected a 66% claim solely because
its item-level denominator was unstated; whether that is an over-strict verdict
requires source review. The separate validation used 45 Luna calls, 1,246,087
input and 142,306 output tokens, estimated $0.188386, and made no publication
writes. These unresolved results are not a report acceptance.

Source inspection further narrows the upstream issue. In the SHA-256-matched
Capgemini PDF, physical page 21's prose says 49% are buying smaller quantities,
whereas the associated Figure 7 on physical page 22 asks about shopping behavior
and labels the 49% response as looking to buy smaller quantities. The figure's
2025 source line states N = 6,000, while physical page 64 gives the overall study
sample of 12,000. The retained composite fact inspected pages 21 and 64 but not
22, omits the distinct chart-wave sample and the prose/chart wording difference.
The chart's wave sample is not necessarily its item-level valid-response base.
This is a material source-evidence completeness and reconciliation
gap, not evidence that the full survey sample is the chart's denominator. The
66% prose on physical page 14 does not itself specify an item-level base; the
grounding rejection's treatment of an unstated base remains to be investigated.
No canonical fact was manually changed based on this inspection.

A hash-checked retrieval change now supplies at most one neighboring chart page
as provisional context when the retained claim and page share both substantive
terms and multiple quantities. It does not bind or promote the page: the existing
visual and independent comparison stages retain semantic authority. Using the
retained Capgemini fact text and original source produced page 22 as a context
candidate; a provider-backed visual replay inspecting pages 21, 64 and 22
identified the figure wording and its separate 6,000-person wave sample, but
ended unresolved after two independent comparison rejections. It used 11 Luna
calls, 90,483 input and 30,486 output tokens, estimated $0.024293. A subsequent
four single-call comparison replays using the retained readings and second
corrected fact returned two supported and two contradicted. The disagreement
was whether the overall October 2025 methodology necessarily establishes the
age and geography of the figure's 6,000-person wave; the source does not
explicitly explain that relationship. This demonstrates disagreement rather
than reliable acceptance. Those four Luna calls used 15,856 input and 10,449
output tokens, estimated $0.005384.
The first comparison responses were not retained, so their detailed reasoning
is unavailable. This is component evidence only, not a fresh report or proof of
improved coverage. A retrieval-only check over six retained Capgemini facts
suggested five additional pages; the live cost and quality effect across a fresh
report remains unmeasured. No publication occurred.

A controlled comparison experiment kept the same retained page readings and
corrected claim while changing only the proposed fact's scope qualifiers to say
what Figure 7 does not separately state, rather than what the whole study does
not establish. Three Luna comparisons supported that version; a fourth rejected
an otherwise identical claim with 99% substituted for 49%. The four calls used
15,856 input and 6,536 output tokens, estimated $0.004140. This is diagnostic
evidence, not a production fact or an assurance of repeatability.

The visual verifier's prompt now directs source-local qualification where a
figure and wider methodology provide different samples without explaining their
relationship. In one retained-input, full-page visual replay the first proposal
was rejected for calling 6,000 an item base; the second was independently
verified, preserving the 49% looking-to-buy wording, the distinct wave and
report-wide samples, unspecified item base and non-causal interpretation.
It used 10 Luna calls, 86,139 input and 26,583 output tokens, estimated
$0.021905. The result used a diagnostic candidate derived from a retained fact,
not the original production candidate; this is neither end-to-end acceptance
nor evidence that all source ambiguities are resolved. No publication occurred.
An Activate physical-page-53 cross-report canary with the same prompt verified
its retained creator-share finding on the first attempt. Visual inspection of
the original page confirmed all eight platform/category/value associations,
the over-10M creator boundary, global Q2 2017 frame and unspecified precise
base. It used five Luna calls, 43,491 input and 13,069 output tokens, estimated
$0.010884. This covers one chart, not Activate report readiness.

Fresh isolated Luna-only pair on `8757bda17e73bb9f746d7169b8d1506723949bc4`
(`C:/v67/fr-pockkam0`) did not meet two-report acceptance. Activate failed
during summary generation with `artifact_structured_output_invalid` after
495 calls, $0.354028 and 3,264.250 seconds. Its initial standard TLDR was 46
words against a 45-word limit. The first model recovery omitted exact public
claim bindings; the second supplied a 22-word compact TLDR, but deterministic
summary normalization substituted an unrelated short claim-map entry before
the provenance coverage check, so the declared compact binding no longer
matched. Recovery exhausted with `soft_copy_claim_provenance_coverage_invalid`.
The provider responses were inspected; this is a confirmed ordering/handover
defect in addition to the model's incomplete recovery, not a successful repair.
Verified-mode summary validation now checks a nonempty model-proposed compact
card before a claim-map fallback can substitute it, so structured-output
recovery receives `card_tldr_compact_invalid` for that condition instead of an
indirect provenance error. A targeted regression reproduces the previous
misdiagnosis. This is diagnostic alignment only: it does not demonstrate that
the first model repair succeeds or that the 46-word first draft is fixed.
The generic structured-output recovery prompts also lacked the original
summary's length and exact-provenance instructions. A summary-specific recovery
contract now preserves those requirements. A one-call Luna replay of the exact
retained first-repair input produced complete cards and exact provenance
partitioning; the executive summary remained byte-identical while the TLDR was
shortened and omitted numbers still present in that summary. The replay used
67,566 input and 3,900 output tokens, estimated $0.008707. It is a structural
component result, not independent factual/editorial approval or a rerun of the
report workflow; its material wording and evidence remain subject to the normal
validators.

Capgemini reached automated `awaiting_review` and readiness PASS after two
regeneration attempts (230 calls, $0.560282, 2,224.437 seconds), but remains
independently unaudited and does not meet the first-repair target. The original
PDF's physical page 10 describes a 71% switching reason as reductions without
clear communication rationalizing the change; the associated chart on physical
page 11 says reductions without clear notice. The admitted fact used page 10
and did not inspect page 11, and the HTML's explanatory wording follows the
narrative. This source discrepancy requires review; automated readiness is not
an independently confirmed factual pass. Both runs had publication disabled,
and the user's unrelated ZIP was restored with its original SHA-256.

For the switching claim, the retained original candidate's editorial `text`
contained no numbers even though its `metric_public_copy` and evidence carried
74% and 71%. Related-chart retrieval had inspected only `text`, so it missed
physical page 11 despite the relevant chart. Retrieval now also uses those
existing candidate fields as untrusted discovery cues; no source is promoted
without the existing visual checks. A provider-free replay of the exact
retained candidate and SHA-256-matched PDF now proposes page 11. In a separate
full-page Luna visual replay of pages 10, 11 and 64, the claim verified after a
retry using the chart's narrower "without clear notice" wording, rather than
the previously admitted "without clearly communicating the reason" wording.
That replay used 11 calls, 87,288 input and 17,837 output tokens, estimated
$0.017648. It does not repair or approve the already generated HTML; a fresh
workflow and independent full-report audit remain required.
An additional end-to-end claim-level replay started with the exact original
provider candidate and the production retrieval builder, which supplied page 11
without manually injecting it. Visual correction and independent comparison
verified the original candidate on the first attempt using the chart's
"without clear notice" wording; pages 10, 3, 11 and 64 were inspected. The
eight Luna calls used 84,224 input and 13,094 output tokens, estimated $0.014970.
This verifies the retrieval-to-visual handover for this candidate only, not the
previous HTML or full-report readiness.

On `fd43996e0ffa6ba5cdaf4400ac0b43f12b116298`, an isolated Luna-only
Activate analysis-stage replay resumed the retained source and selection
checkpoints from the `8757bda` run, with the original PDF SHA-256 verified.
It reached `analysis_complete` in 1,217.219 seconds. The summary was generated
in one provider call, and the saved factual validation and public editorial
review both report pass (with a missing-quotes warning). The ledger recorded
124 Luna calls, 1,676,528 input tokens, 276,008 output tokens and estimated
$0.314950; seven tool calls were reported separately. The replay used existing
selection state, stopped before HTML, and did not publish. It is not a fresh
end-to-end result, independent source audit, or proof of first-pass consistency.
Hosted CI for this implementation passed in run 47445035929. Fresh Activate
and Capgemini runs and independent source/HTML review remain necessary.

Fresh isolated Luna-only Activate and Capgemini executions on `b7a5adc7`
(`C:/v69/fr-gus2qyzn`) both failed validation without publication. Activate
admitted 7/8 visual candidates and failed grounding without editorial repair:
three responses judged a qualified interpretation entailed, but the protected
fact parser turned the model's compatible certainty comparison into unknown
because its source-side value was null. The original physical page 54 supports
the underlying platform comparison; the interpretation is conditional. This
is a confirmed contract mismatch, not a fully audited report. Activate used
540 calls, $0.509808 and 3,676.687 seconds. Capgemini admitted 8/8, used 279
calls, $0.660854 and 4,044.484 seconds, and rolled back three repairs. Its
first candidate passed editorial review but failed grounding on a 74%/71%
comparison with an unspecified percentage base; physical page 11 confirms the
chart labels and survey sample, but not the item-level denominator. Later
candidates failed scope or removed-insight integrity checks. Physical page 22
supports the 49% and 48% shopping behaviors but does not quantify the claimed
outlay reduction. These source spot checks are not complete HTML audits.
The original modified ZIP was restored and hash verified; no publication was
performed. The pair took 7,721.171 seconds, 819 model calls and $1.170662.

The visual source-comparison policy previously declared every broadened
population boundary materially contradictory. It now asks the model to judge
materiality in context while continuing to reject meaningful cohort changes,
unsupported generalizations and unsupported metric bindings. Admission policy
v9 invalidates old analysis checkpoints; it does not change existing approval
identities. On the exact retained Capgemini source reading and proposed fact,
the actual revised prompt supported the faithful and 18+/over-18 variants and
rejected an invented under-12 cohort and a fabricated 84% value. Two retained
Activate checks preserved an unresolved unsupported denominator and a
supported adult multitasking finding. These six Luna calls cost $0.006011,
excluding the earlier diagnostic
trial; they are bounded semantic comparisons, not end-to-end acceptance.
The separate protected-fact certainty handoff and Capgemini repair-scope and
removal failures remain open; the two-report controls do not establish
generalization or repeatability.

Capgemini's third repair exposed a handoff mismatch: its `REMOVE_CLAIM` plan
targeted one implication, and the generator cleared that leaf while retaining
the insight, but candidate validation inferred from the plan that the whole
insight had been removed. The regeneration response now records the stable IDs
actually removed, and the orchestrator passes those IDs to the existing
reintroduction guard. A provider-free replay of the retained third candidate
eliminates the two false reintroduction issues; two grounding issues and one
editorial-obligation issue remain. No candidate was promoted by that replay.
Whole-insight removals still record their IDs and remain subject to the same
reintroduction, scope, grounding and publication checks. This is a handover
correction, not evidence that the repair or report succeeds end to end.

For grounding, the dimension contract now allows the independent model to
mark literal editorial wording as `not_applicable` to a factual dimension,
separately from `unknown`; factual-claim verdicts with an unresolved or
non-applicable asserted value remain unresolved, and incompatible dimensions
remain blocking. The existing model call and completeness checks are retained.
The dimension contract is versioned 1.1 and the grounding schema/execution
identity advances to v7; the 1.4 package and existing readiness validator
identities remain unchanged so historical approvals are not reworked. Changed
prompt and execution identities prevent incompatible semantic reuse.

In three Luna retained-input diagnostic calls using the revised prompt and
schema, the original Activate interpretation was supported with its literal
`may warrant` wording retained, a fabricated 50% sales outcome was unsupported,
and a previously supported Capgemini factual paraphrase remained supported.
Those calls used 37,345 input and 8,610 output tokens and cost $0.007670.
This is bounded component evidence, not a complete source audit or a fresh
report acceptance result. The failed `c3accf45` hosted CI run was caused by
the stale generated contract-schema snapshot after the removal-handover field;
the snapshot has been regenerated using the repository's existing tool.

The second retained Capgemini repair separately exposed a scope-diff defect:
an authorized claim-evidence-map row removal combined with an earlier scoped
edit caused subsequent unchanged rows to be compared at shifted indices. The
scope check now aligns one explicitly scoped, unambiguous row removal before
checking every surviving row against its original index. Duplicate or ambiguous
rows retain the existing fail-closed behavior, and unscoped binding changes
remain violations. On the exact retained candidate and allowed paths, the 54
spurious claim-map scope violations fall to zero. This replay does not validate
or promote the candidate; other factual and editorial issues remain, including
review of the removed summary content. The focused repair/scope suite passed
139 tests, including unauthorized removal and evidence-tampering controls.

Fresh Luna-only Activate and Capgemini were started on `a8017f6e` under
`C:/v70/fr-efrg3jmy`. Activate reached `awaiting_review` with first-pass
validation/readiness passing, six final insights, no repair, 541 provider calls,
estimated cost $0.519839 and 3,560 seconds. Against the previous `b7a5adc7`
Activate attempt (failed, 540 calls, $0.509808, 3,676.687 seconds), this is an
automated outcome improvement, not proof of attribution or repeatability.
Independent review of physical pages 5, 7, 9, 11, 14, 15, 17, 54, 89 and 101
matched the article's core figures and categories. Page 54's caption names
views from top creators, however the article describes the base as unspecified;
the precise normalization relative to the footnote remains genuinely unclear.
The article should distinguish that narrower ambiguity from the named measure.
It also has no extracted quotes or report signals and displays a pending quality
score. These quality issues mean the automated pass is not full independent
acceptance. No publication occurred.

Capgemini's process was interrupted when the execution host terminated, not by
a recorded workflow verdict. Its retained ledger has 29 Luna events and
$0.008763 estimated cost; the active job state is stale and cannot establish a
pass or fail. The user's unrelated ZIP was restored from a verified backup and
its SHA-256 matched the original. Hosted CI on test-only follow-up `9820ad6d`
passed tests, both mutation partitions and release evidence.

The page-54 source reading recorded the title but described the denominator too
broadly as unspecified. The reader prompt now preserves explicitly named
measures and populations while isolating genuinely unresolved normalization;
new-run visual-admission checkpoint identity advances to v10. In two bounded
Luna replays, the original Activate page retained the named measure and
normalization ambiguity, while the Capgemini page 11 control still identified
its unspecified item denominator. An independent comparison still accepted
the retained Activate wording, both before and after a comparator-prompt trial;
the trial was discarded. A swapped-value control was contradicted in both
comparisons. Seven diagnostic calls totalled 16,824 input and 4,942 output
tokens, estimated at $0.004154. These are component observations, not proof
that downstream editorial output is corrected. Fresh Capgemini and broader
source-audited acceptance remain open.

Fresh Luna-only Capgemini on `30d75b73`, `C:/v71/fr-aahx50pn`, failed
publication readiness after one automatic repair: 6/8 visual candidates were
admitted, five insights survived, 231 provider calls cost an estimated
$0.656774, and elapsed time was 2,911 seconds. No publication occurred.
Physical-page checks (5, 11, 14, 15, 24, 33, 45 and 64) matched the core
initial insight figures; this does not establish full source coverage. The
first review found genuine weak implications and a missing comparability
qualification. Its repair improved those, but the second validation rejected an
unchanged recommendation that the first validation had accepted. Review also
reported missing scope on sentences whose immediately preceding public prose
provided it. Sentence-level review had not received that surrounding prose.

Verified-mode review now receives reader-visible surrounding prose as context,
without adding evidence bindings or replacing the item's canonical facts. A
retained Capgemini sentence failed the prior isolated Luna review and passed
with its original context; deliberately changed percentage, geography and
misleading surrounding geography controls failed. These five component calls
plus one malformed-request attempt are diagnostic, not integrated repair
acceptance. A separate six-call grounding-prompt trial did not improve the
unchanged recommendation verdict and was discarded. Focused affected tests
passed (232 tests), and focused mypy and Ruff passed. The local prompt-fixture
gate failed on runtime in unrelated families; repeating with the prior prompt
also failed the same checks (207 ms versus 201 ms with the new prompt). The
new prompt adds 96 fixture tokens and approximately $0.000010; no threshold or
baseline was changed. Hosted CI and a fresh integrated repair/full report are
still required. The previously passing Activate report and this Capgemini run
use different revisions, so neither the two-report goal nor repeatability is
established.

Fresh isolated Luna-only Capgemini at `e3f83605`, `C:/v72/fr-4yg_iyfo`,
failed readiness after one automatic repair (226 provider calls, 3,603,082
input and 510,754 output tokens, seven file searches, estimated $0.567542,
2,687.672 seconds); no publication occurred. The visual stage admitted 7/8
candidates. Automated diagnostics counted four unsupported retained claims.
The original PDF's physical page 5 reports usage and willingness to pay but
does not establish a separate assistant-user denominator. The TL;DR asserted
that narrower subgroup, and the same sentence appeared in the advisory and a
claim-map row. Independent grounding and editorial review blocked it.

The TL;DR had two authoritative fact IDs while its exact duplicate map row
had only the first. The repair planner treated the incomplete row as a
binding conflict and omitted the entire summary target; the advisory also
lacked a repair target despite being built from the exact TL;DR. Consequently
the repair changed other families and left the unsupported claim unchanged.
The scoped planner and regeneration handler now allow an incomplete but
nonempty strict-subset binding only when the text, retained sentence identity
and map row are unique. This authorizes correction of the exact existing
leaves; it does not add evidence to the row or bypass factual revalidation.
Disjoint or ambiguous bindings still fail closed. Exact advisory-to-TL;DR
identity maps that derived review item to its source. Retained planning replay
now selects the summary leaves, and production-handler regressions cover the
subset, exact and conflicting cases. Full provider-backed repair acceptance is
not yet demonstrated.

The repair revalidation also rejected two unchanged metrics because the
source left their item-level denominators unspecified. A bounded six-call
Luna comparison of the exact retained metric inputs tested a prompt
clarification and fabricated-denominator controls. One original metric passed
both versions; the other changed from rejection for an ambiguous broad
category/value pairing to acceptance. Both invented-denominator controls were
rejected. This does not establish a safe improvement: the canonical 65% root
metric has a chart-wide label while the source assigns that value to loyalty
benefits, and the clarification trial was discarded. This possible metric
projection ambiguity and stochastic revalidation remain open. Hosted CI on
`e3f83605` passed both mutation partitions but failed tests because the added
regression exceeded the test-file ownership limit (9,557 passed, 29 skipped,
one failed); release evidence failed its prerequisite. The test was moved
without changing its assertions. No release gate was relaxed.

A retained-source comparison exposed a separate metric-integrity defect: the
existing comparator accepted the Capgemini fact with its broad root label and
65% value, and also accepted a deliberately incorrect root label assigning
65% to lower prices, although its child observations correctly say 74%.
A focused Luna comparator instruction checks each top-level value-to-label
relationship independently of child observations. On the same source reading,
it rejected the broad pairing and wrong 65% price label, and accepted the
source-supported 65% loyalty-benefit label. Two independent Activate controls
with valid multi-value/composite parent metrics remained supported under both
old and trial instructions. Ten comparison calls cost $0.007632 estimated;
the six grounding-clarification calls cost $0.014049. These are bounded
component comparisons, not a full visual retry or five-report acceptance.
The comparator instruction is now included in the existing LLM check and
visual admission policy advances to v11, invalidating v10 admissions. The
existing correction/verification retry remains responsible for recovery. A
fresh full-page single-candidate replay of the retained Capgemini finding on
physical pages 11 and 64 then verified on the first attempt: the root metric
value was empty, with all seven labeled observations preserved (74, 71, 65,
62 and three 61s). It used six Luna calls and an estimated $0.008214. This
replay used the previously admitted candidate as its input, not a fresh
report-discovery run. Full-report acceptance and coverage remain unproved.

A provider-backed replay of the retained Capgemini summary repair used one
Luna call ($0.002684) and changed the TL;DR, matching claim-map row and derived
advisory to the same 74% lower-price finding. Candidate evidence-integrity and
scope checks passed. Four independent editorial item verdicts accepted that
wording; the report-level verdict failed because this deliberately scoped
review omitted the rest of the report. An isolated grounding call rejected the
claim as asserting an unsupported item-level denominator, although its source
chart names surveyed consumers and the overall sample without specifying an
item base. That initial diagnostic accidentally omitted `verified_mode` from
the system-template variables and is not a valid production-mode replay.

A subsequent controlled comparison used the actual verified-mode grounding
variables and exact retained candidate. The existing instruction rejected
the 74% survey-population wording as implying the entire sample; a targeted
materiality clarification accepted it without asserting an item-level sample.
Both versions rejected a fabricated all-12,000 item base, an AI-user subgroup
and a swapped 74% loyalty-benefit category. On retained Activate data, both
versions accepted a valid two-cohort claim and rejected the swapped 74%/91%
cohort. These 12 Luna calls cost $0.020778. The verified grounding prompt now
makes that distinction while requiring rejection of unsupported bases,
subgroups, values, categories and relationships; normal-mode wording remains
unchanged. Prompt hashes continue to bind reuse. These isolated checks do not
prove full repair promotion, report-level editorial acceptance or repeatable
end-to-end success. Hosted CI run 48585416616 passed tests, both mutation
partitions and release evidence for `6b3d9b2d`; the later verified-grounding
clarification passed 283 focused tests and the unchanged local prompt-fixture
gate.

Fresh isolated Luna-only Capgemini at `945e3602`, `C:/v73/fr-9z6bcwa_`,
failed readiness after three rolled-back repairs. It used 324 provider calls,
5,890,534 input and 797,878 output tokens, six file searches, three structured
output repair calls, an estimated $0.819783 and 3,138.860 seconds. No
publication occurred; the original user ZIP was restored and hash-checked.
The visual stage admitted 6/8 candidates. The initial validation flagged a
material broadening of a LinkedIn claim from reductions to unspecified changes,
and repeatedly treated `over age 18` versus `18+` as an unreconciled factual
conflict. After repairs 2 and 3, the remaining candidate failures were the
same population-boundary conflict on an insight and its metric. The canonical
fact says `18+`; its source-reading context and physical PDF page 64 say
`over the age of 18`. This is a one-year boundary difference in a general
consumer survey, not an independently established material change.

The planner also omitted the unrepairable blocking insight group from its
reported unmappable issues while scheduling unrelated LinkedIn and summary
repairs. Exact retained-input replay reproduced that omission. The planner now
records such blocking insight groups and skips a partial attempt when none of
its authorized strategies can repair that insight; existing immutable-fact and
publication checks remain intact. This is a fail-closed planning change, not a
successful report repair. The social-commerce candidate's second verifier
response omitted the required source-reading assessment; the JSON example in
the prompt omitted that field despite the prose requiring it. The example now
includes the field only for source-reading assessment, while blind verification
keeps its existing example. On fresh original PDF pages 37 and 64, baseline
and revised examples both verified the source-supported 24%, 32%, 35% series
with assessment; both rejected an altered 53% value. Six Luna calls cost
$0.009214. This supports contract consistency, not a measured improvement in
omission frequency.

The other quarantined candidate concerned the source-supported private-label
65% to 44% series. Its original comparator explanation was not retained, so
the precise cause of that rejection remains unknown. Using the cached
corrected claim and a separately retained earlier source reading, one baseline
comparison rejected `18+` versus `over 18`; subsequent repeats were variable.
A contextual-materiality instruction retained valid Capgemini and Activate
claims and rejected deliberately changed values and cohorts. In one Activate
control, the previous comparator accepted a child-cohort substitution while
the trial rejected it. These comparator diagnostics used 19 Luna calls,
$0.019460, and do not reproduce the original missing explanation. The
comparator now explicitly judges boundary materiality and rejects substantive
cohort changes; visual admission advances to v12.

On the exact retained Capgemini insight text, a verified-grounding trial
accepted the source-supported one-year boundary difference and marked the
literal population dimensions compatible; consistent wrong-cohort and
wrong-value controls were rejected, as was an altered Activate value. The
retained metric passed in both baseline and trial replays. An earlier
adversarial probe changed the target value but left an older target copy in
`public_copy_context`; the trial incorrectly quoted the older value and
accepted that inconsistent input. That is a context-borrowing risk, although
the altered target/context mismatch was introduced by the probe rather than
observed in the production handoff. No new literal-value guard was shipped on
that evidence. These 16 grounding calls cost $0.029658. Independent editorial
materiality tests on Capgemini and Activate accepted the original items and
rejected changed values or cohorts in both prompt variants (10 calls,
$0.080600); they do not prove report-level acceptance. Verified-mode grounding
and editorial instructions now ask the LLM to assess materiality while still
blocking substantive factual changes; legacy-mode instructions remain in place.
All results are component or failed-run evidence, not proof of first-pass
readiness, safe promotion, complete coverage or repeatability.

Fresh isolated Capgemini at `93af28b2`, `C:/v74/fr-u2hr3e9p`, reached
automated readiness on the first attempt without repair or publication: 186
Luna provider calls, 3,037,629 input and 374,927 output tokens, five file
searches, $0.495034 estimated cost and 2,078.547 seconds. It admitted six of
eight candidates. Source-page review confirmed the published value-seeking,
switching and in-store loyalty chart relationships, the survey's October 2025
population and the distinct Figure 1 sample note; the report also retains the
attributed quick-commerce interview and assistant-control recommendation. The
article has no extracted report signals or quotes, and its quality score is
pending. Automated readiness is not proof of editorial excellence or complete
source coverage.

The excluded `category-specific-quality-drivers` candidate exposed an actual
page-contract defect. The source-reading verifier first identified a conflict
between Figure 5 and the report prose about functional performance; the second
correction omitted that disputed measure. Its blind verifier supported pages
17 and 64, while the independent source-reading verifier supported those same
pages plus corroborating page 16. The pipeline rejected the result because the
page lists differed. Original PDF page 17 confirms the corrected quality values
74%, 73%, 72% and 73% across its four labeled categories. The evaluation and
admission boundaries now allow an independently assessed superset of inspected
corroborating pages while preserving the blind verifier's exact authoritative
support pages, claim and fact; source comparison remains independently bound to
those authoritative pages. Uninspected pages and assessments omitting a blind
support page remain rejected. Visual-admission policy v13 invalidates earlier
checkpoints. Focused replay tests demonstrate the contract correction, not a
fresh provider-backed admission or a report-level coverage improvement.

The private-label candidate remained unresolved on both comparison attempts.
Its evaluation inspected page 21 but not page 22, where the underlying chart
and conflicting sample note appear. Its source-comparator explanation was not
retained, so the exact reason for rejection is unknown; missing chart coverage
is an observed limitation, not an established cause. The earlier Activate HTML
also incorrectly described the chart measure on its physical page 54 as
unspecified, although the caption names share of views from top creators;
its footnote normalization remains unclear. Neither issue is resolved by the
page-contract correction. Full cross-report and repeatability acceptance remain
open.

Fresh isolated Capgemini at `fd89c3b5`, `C:/v75/fr-83zw4dw9`, reached
automated readiness on its first attempt without artifact repair or publication:
182 Luna provider calls, 2,974,640 input and 365,504 output tokens, eight file
searches, two structured-output repair calls, $0.491392 and 2,015.391 seconds.
Seven of eight visual candidates were admitted, including a private-label fact
that reads the underlying chart on page 22 and distinguishes buying cheaper
private-label **or low-cost** brands from general preference; the differing
survey sample notes remain explicit. This is a different generated candidate
set, so the change in admission count is not attributable to v13 alone.

The excluded `price-and-undisclosed-change-switching-risk` candidate exposed
the reverse page-set mismatch: on the second attempt the blind verifier
supported pages 10, 11 and 64, while the source-reading verifier supported the
complete claim on pages 11 and 64. Both responses were verified, but v13
required the latter to be a superset and stopped before independent comparison.
Page 10 narrates the same 74%/71% findings; page 11 supplies the chart, and
page 64 supplies methodology. The binding now accepts nested page sets in
either direction, provided all pages were inspected, and retains the blind
support pages and the separate assessment unchanged. Partially overlapping,
disjoint and uninspected sets still fail closed; the independent comparison
remains exactly bound to the blind support. Visual admission advances to v14.
This is a demonstrated contract repair, not a provider-backed rerun on v14.

A separate six-call Luna replay used the retained corrected quality claim and
blind fact from v74 with fresh source readings on pages 16, 3, 17 and 64. The
independent comparator supported the original and rejected a 74%-to-14%
control; it cost $0.004644. The fresh source reading is not the discarded
original and does not establish a v14 end-to-end admission outcome.

The v75 article's `Data period: 2026` header conflicts with its October 2025
survey methodology. The value came through the taxonomy/report-context handoff
and was absent from retained factual and editorial review inventories. Two
four-call Luna probes using different retained Capgemini and Activate contexts
did not reproduce the wrong period: both the existing and a clarified prompt
returned October 2025 for Capgemini and 2017–2021 for Activate. Costs were
$0.002182 and $0.001550 respectively. The original taxonomy request was not
retained, so neither the missing-input hypothesis nor a prompt change is
established. The header discrepancy remains a factual blocker for independent
acceptance. The original ZIP was restored and hash-checked after both runs.
Both articles repeated an identical core-signal sentence immediately as a
heading and paragraph. Rendering now omits only an exactly identical body;
distinct supporting body text and the complete source-backed heading remain.

Verified-mode grounding now includes a nonempty public data period as a
factual item linked to the canonical verified facts, so the existing independent
LLM review must adjudicate it. An unsupported period is routed to the existing
scoped safe-removal path: only that optional metadata value is cleared; no date
is inferred, and retained source facts keep their own periods. Verified rendering
and cover generation use the checked analysis value instead of restoring a
different database value. Grounding input hashes include the added item. This
applies to future processing; historical approvals are not rewritten.

In eight Luna calls over retained Capgemini and Activate verified facts, the
existing grounding model rejected Capgemini `2026` and accepted `October 2025`;
it also rejected an Activate range omitting 2016 observations and accepted a
2016–2021 range that includes the forecast horizon. A fabricated 2050–2055 range
was rejected. The probes cost $0.037467 (333,077 input / 11,107 output tokens).
They are isolated semantic comparisons, not proof of fresh-report readiness.
Provider-free tests exercise metadata inventory, issue routing, safe removal,
transactional candidate revalidation and promotion in verified mode, and
resistance to stale render metadata. A fresh production run and independent
publication-readiness audit remain required.

On `3a5bde16`, fresh isolated Capgemini and Activate runs produced one
automated readiness pass in two reports. Capgemini admitted 8/8 visually
verified facts but failed independent editorial review after one repair;
Activate admitted 7/8 and reached `awaiting_review` without semantic repair.
No WordPress write occurred. An independent source audit found that Activate's
public news-segmentation finding makes an unsupported assertion that the
headline's 27% comparator is distinct from the 27% super-user segment, and
incorrectly characterizes all the figures as not observed subscriptions;
physical PDF page 106 does not establish that asserted distinction. Thus its
automated pass is not independent factual acceptance. The audit also found
missing multitasking context and omitted material streaming-price information.
Capgemini's run used 194 model calls, $0.537367, and 2,170.890 seconds;
Activate used 517 calls, $0.502616, and 3,647.303 seconds. These are isolated
report totals, not a five-report or repeatability result. Retained artifacts are
under `C:/v58/fr-xw3zmbyz/`; both reports remain subject to source-quality
review, and E18 remains **Active/PARTIAL**.

Both initial editorial-plan responses contained empty optional `merge_group`
strings rejected before the existing normalizer could omit them. The scoped
response normalization now removes only blank strings before schema checking;
nonempty group identifiers, invalid types, and fact-partition checks remain
unchanged. A provider-free replay of Capgemini's retained response and focused
regressions demonstrate the structural correction, not a fresh report pass.

A fixed-input Capgemini comparison generated all seven insight implications
and actions with `gpt-6-astra`; the unchanged independent editorial reviewer
accepted the resulting report-level review and scoped grounding returned
21/21 entailed. A human source audit found more specific analysis but also
experimental-design and coverage tradeoffs, so the model change is not yet a
general first-pass or quality guarantee. The six additional writer calls cost
$0.439360, excluding the reused first call and independent reviews. A separate
single-claim Activate grounding comparison using the stronger model still
accepted the questionable news wording; the root factual-quality gap remains
open and must not be hidden by that model choice.

The subsequent fixed-input investigation found that model choice alone did not
resolve the Activate scope error: the same retained claim was accepted by the
stronger model without a more explicit relationship/negation instruction. With
that instruction, three independent Astra evaluations rejected the unsupported
claim while accepting a source-faithful control; a separate Capgemini probe
accepted the supported composite and rejected three deliberately altered
relationships. These are small, source-bound probes, not a report-wide quality
or repeatability result. The candidate routes verified grounding and insight
analysis to Astra high, keeps normal grounding on its prior policy, and scopes
verified grounding to smaller batches. It retains complete canonical facts and
deduplicates only identical repeated evidence text while retaining every page.
Provider-free estimates for the retained Capgemini and Activate grounding inputs
fell from 722,714 to 476,505 and from 580,825 to 440,300 tokens respectively;
these estimates are not measured live savings. The per-run spend limit is raised
from $6 to $20 because the selected model and batch count can exceed the old
limit; this is a global bounded default, not an assurance of final report cost.
The structured-output provider handoff previously ignored that configured run
limit and retained the request's $6 fallback, including on recovery. It now
passes the configured limit to that fallback; an explicitly supplied run budget
remains authoritative, and zero remains a valid stopping limit. This does not
establish that every other provider route uses the same limit.

The regenerated prompt-fixture baseline changes from 131,683 to 131,684 tokens
and from $0.028847 to $0.066041 estimated cost; the $0.037194 increase is in
the insight-analysis fixture. Its grounding fixture exercises the legacy policy,
so these fixture costs do not measure verified-mode Astra grounding. Thresholds,
fixtures and pricing were not changed. Until fresh production-path and
end-to-end evidence is reviewed, the stronger policy is a candidate rather than
proof of publication readiness or improved overall quality.

A provider-backed replay of the retained Activate grounding inventory through
the candidate production batch/prompt/validator path returned three
`not_established` issue records covering two unique public items: the news
insight text (reported for both retained and public grounding) and the related
key-figure explanation. Both reproduce the independently audited unsupported
comparison and blanket subscription-status assertion. The replay used 48
grounding calls and two structured-output repairs, 514,345 input / 108,355
output tokens (309,898 cached input), an estimated $7.772118 and 685.54 seconds.
It supplied an explicit isolated run budget and did not regenerate editorial
content or publish. It does not independently establish that all other accepted
claims are source-correct or that automatic repair or a fresh report succeeds.
An earlier interrupted replay incurred $4.57765 across 24 calls and wrote
budget-reservation metadata to the default local usage database because its
experimental harness used the wrong budget path; the corrected replay isolated
that path. The historical records were not removed.

The CPython 3.12 non-integration suite with a short Windows temp root reported
9,518 passed and two failures in tests that assume a long root to trigger path
compaction. The test helper now pads short roots; both cases pass with short and
normal temp roots, and 86 related tests pass. This is not a claim that the
post-correction full suite or hosted CI has passed.

Hosted CI [47124452220](https://github.com/mbrakker/marketlense/actions/runs/47124452220)
passed on `a4afad2c`. A fresh isolated Capgemini run on that SHA admitted seven
of eight visual candidates but failed closed before readiness after 2,100.391
seconds, 168 provider calls, and an estimated $4.260045; no WordPress write
occurred. The terminal `openai_response_failed` affected evidence-pack and
taxonomy calls after the workflow exhausted its attempts. A subsequent single
bounded provider probe identified HTTP 429 `credit_balance_exhausted`; the
retained failure log itself recorded only `RateLimitError`, so the probe is not
proof of the exact body of every earlier response. The run did not produce an
accepted HTML report, and the admitted-candidate change from 8/8 to 7/8 requires
source review. Artifacts are under `C:/v61/fr-cevy_46e/`. The isolated ZIP
backup was restored and hash verified; two preceding wrapper launches failed
before processing because of local PowerShell stderr and interpreter-path
handling.

The provider error adapter treated all 429 responses as retryable. It now
recognizes the provider's `credit_balance_exhausted` and `insufficient_quota`
codes as non-retryable `provider_quota_exhausted`, preserving bounded retry for
ordinary rate throttling. Focused provider-boundary and orchestrator tests cover
both chat and vector requests. This prevents needless retries; it does not
restore credits or prove that the report's editorial and factual gates pass.

Independent inspection of the retained Capgemini page images found an upstream
population-boundary defect in the provisional first insight: physical page 64
says respondents were **over** age 18, but the verified fact and generated
insight say `18+`. The retained page-level source reading correctly recorded
`over age 18`; the proposed fact broadened it, and both the independent reading
assessment and source-comparison verdict still returned supported. Thus the
loss occurred after visual reading and was missed at source comparison; neither
downstream grounding nor the successful hosted CI establishes source fidelity
for this fact. A subsequent read-only retrieval of the comparator's retained
provider message confirmed that its exact input included both the correctly
bounded reading and the broadened proposed fact, and that the reading digest
matched the retained artifact. Thus this was not a missing-input handoff. An
earlier Figure 3 experiment documented below identified the same boundary
conflict correctly, so the evidence also shows inconsistent semantic outcomes,
not a deterministic inability to recognize this distinction. Neither case
establishes how often a changed prompt or model would succeed. The same spot
check matched the reported 54/74 and 40/66 loyalty
chart values and periods on physical page 45, and several other numerical
claims against their displayed source pages. This is not a full claim-by-claim
or HTML audit. Correcting and independently evaluating the semantic source
comparison on the retained reading/fact pair remained open at that point. The
quarantined candidate was `impulse_restraint_and_promotion_choice`, recorded
as `source_comparison_unresolved`; its underlying source case also remains to
be reviewed.

A read-only retrieval of the quarantined candidate's two retained comparison
responses confirms both were `unresolved` with supporting pages 21, 25 and 64.
Each supplied reading and corrected claim included the 54%, 71% and 75%
figures, so the quarantine cannot be attributed simply to absence of those
numbers from the comparison input. This check does not establish that the
proposed relationships or qualifications were source-supported, nor whether
the comparator's unresolved verdict was appropriate. The candidate remains
quarantined pending source-level semantic review; no model generation or
promotion was performed in this check.

After provider credits were restored, a controlled replay compared the exact
retained reading and proposed fact with a source-faithful age-boundary control.
With the existing prompt, both Luna High and Astra High marked the broadened
population supported in 2/2 trials each; both accepted the faithful control in
2/2 trials. A focused instruction to explicitly compare inclusion and exclusion
of population boundaries produced 2/2 contradicted verdicts for the broadened
fact and 2/2 supported verdicts for the faithful control for each model. The
16 calls cost $0.338489 estimated; retained summaries are under
`C:\vd868c\capgemini-age-controlled-iivifyw6` and
`C:\vd868c\capgemini-age-controlled-2w_ox8kt`. A two-case retained Activate
cross-check ($0.003139, four calls) preserved one unresolved denominator verdict
and one supported U.S. adults 18+ verdict. This is limited component evidence,
not an independently audited full report or evidence of a general success rate.
The source-comparison prompt now requests this explicit boundary comparison;
admission policy v7 invalidates older processing checkpoints, without changing
existing approval identities. Fresh integrated verification and the unresolved
quarantined candidate's source-level review remain necessary.

Fresh isolated Capgemini execution on `4634d1d3` admitted 8/8 visual facts and
each retained fact included `over age 18` rather than `18+`. The original PDF
spot-check also matched the assistant-use and social-commerce figures, promotion
ranking, and separate personalization/privacy/consent percentages; it was not a
complete claim-by-claim audit. Grounding batch 45 received HTTP 429 classified
as non-retryable `provider_quota_exhausted`; the subsequent independent editorial
review call received the same error. Grounding failed closed, the aggregated
result records 33 unresolved retained claims, and no HTML or publication was
produced. The isolated run (`C:\v62\fr-nayyz5is\cohort_result.json`) took
2,101.390 seconds, recorded 196 calls, 1,900,997 input and 309,810 output
tokens, eight file-search calls, $8.327953 estimated cost, and one structured
output recovery call. There was no automatic editorial repair. These outcomes
do not establish publication readiness or prove all 33 claims factually wrong.
Provider account credit or quota must be restored before further live work;
inspect spend limits as well as balance. The user ZIP was restored and its
original SHA-256 verified. Hosted CI run 47197990537 passed all jobs.

Source review of the earlier quarantined candidate's retained inputs confirms
that pages 21 and 25 contain its 54%/71% and 75% figures, respectively, but
both proposed rewrites broadened the page-64 `over age 18` population to `18+`.
Quarantine therefore avoided promotion of the actual unsupported wording; this
does not establish why its comparator returned unresolved or imply that the
underlying figures were unsupported.

With credits restored, the user excluded Astra and Sol from testing. Bounded
Luna High replays of the retained Activate failure found that the existing
grounding prompt accepted the unsupported segment relationship in 3/3 trials
even with an additional atomic-review instruction. A compact proposition-first
comparison rejected that relationship 3/3 and accepted a control 3/3, but missed
the distinct overstatement about observed subscriptions when given only the
canonical fact. The independent visual reading had retained the relevant
segment characteristics; those were omitted from the admitted fact's summary.
With that reading, a compact check identified the blanket-status problem in
3/3 trials and accepted a source-faithful wording 3/3. These are isolated,
fixed-input observations, not publication validation.

Consequently, new admissions now retain the complete digest-bound visual reading
in fact provenance; optional retained readings are checked against the source,
inspected pages and digest before reuse. Existing snapshots without the field
remain readable and the admission policy advances to v8. The grounding prompt
identifies that reading as fallible source context. A replay of the actual
grounding prompt with this additional reading nevertheless accepted the bad
Activate wording in 3/3 Luna trials, so provenance preservation alone does not
solve semantic fidelity. No weaker grounding route is being presented as ready.

The proposition-first source-comparison alternative withheld an unsupported
Activate composite, but also left a nominal control unresolved in two of three
trials because its structured baseline denominator remained ambiguous. A compact
variant falsely supported the incorrect Capgemini age boundary in one of two
trials and failed to identify it in the other. Neither prompt was promoted.
An opt-in `--luna-only` isolated cohort mode replaces excluded model routes in
its sandbox configuration and prohibits WordPress staging; it does not change
production model policy or imply the Luna-only configuration is ready. A fresh
independent end-to-end report and original-PDF audit remain required.

The hybrid-discovery implementation routes source-bound provisional findings
through model selection to the existing visual correction and independent
verification boundary, without treating flattened-text verdicts as factual
authority in verified mode. Focused provider-free checks cover source identity,
physical pages, rejected bindings, retained alternatives and ordinary-mode
behavior. Live source-grounded recall, editorial quality, first-pass and repair
effectiveness remain unverified until the required Activate and Capgemini runs
and their original-PDF/HTML review are complete. E18 and Step 2 remain partial.
The canonical fixture builder added the verified-discovery prompt variants to the
regression corpus: its total is 124,106 versus 120,430 tokens and estimated
$0.026784 versus $0.025696. This fixture corpus counts both legacy and verified
variants; it is not a measurement of calls or cost for an individual report.

On `ca25e9f0`, the focused provider-backed Activate page-6 probe retained the
correct $128B/5.7% internet-access forecast contribution and corrected a
deliberately swapped advertising claim to $108B/4.7%, with independent visual
verification. This is not a report-wide recall or quality result. The fresh
Activate run retained eight verified facts and reached editorial review, but
the initial output and all three repair candidates failed that review. The
initial nine issues included thin business implications and a missing forecast
period; seven implication/action fields newly flagged after the first repair
were unchanged from the initial output. The run then failed closed with
`analysis_generation_path_too_long` on Windows: the isolated cohort's deep
output root exceeded the existing atomic-generation path budget. The ledger
records $0.595265 estimated cost, 3,445,219 input tokens, 552,782 output tokens
and eight tool calls for that interrupted member. Capgemini was stopped after
the Activate failure and has no acceptance result. Retained artifacts are under
`C:/vd868c/hybrid-live-ca25e9f0/frozen-reliability-bjs8o8my/`. Hosted CI run
`45964576351` passed tests, both mutation partitions and release evidence for
`ca25e9f0`. The path failure and unstable/incomplete editorial repair review
remain open; no final HTML or full-report factual review supports acceptance.
No WordPress write occurred. E18 and Step 2 remain **Active/PARTIAL**.
Verified orchestration now also fails closed before artifact generation if the
provisional-evidence handover is absent, instead of falling through to the
legacy candidate route. This protects the handover but does not resolve the
recorded editorial-review or Windows output-path failures.
Independent inspection of Activate physical pages 5, 7, 9, 11, 17, 38, 72,
84, 98 and 118 found the eight retained fact statements' reported chart values,
categories and forecast framing consistent with those pages. This is not a
complete review of every generated assertion or a successful HTML review. The
page-6 internet-access growth contribution was not among the eight retained
facts; whether its omission materially reduces report coverage remains open.
For new Windows benchmark runs, compact temporary cohort and canary directory
names reduce path depth while leaving report IDs, historical locations and
atomic-generation safeguards unchanged. A native Windows regression exercises
a real generation commit; an excessively long operator-supplied root can still
exceed the budget, so use a short root for live runs.
The subsequent Activate run on `88036789` used that layout and reached a
committed generation without the previous path error. It admitted 7 of 7
visually assessed candidates, but independent inspection found a material
false verification: on physical page 6, correction and verification reversed
the color-bound internet-access and paid-content values. The source shows
internet access $128B at 5.7% CAGR and paid content $66B at 2.3%; the admitted
fact states the reverse. Both calls received the full rendered page; their
prompts explicitly require tracing color to label and value. The cause of the
model's incorrect interpretation has not yet been established. The incorrect
fact is present in the isolated run's committed generation; publication
readiness failed for separate editorial reasons. This is a factual-integrity
blocker, not a passed visual-authority result. The run also
failed readiness after a repair: the initial
review reported 15 editorial failures, while its first candidate had three
newly reported factual/timeframe failures. The run cost $0.486321 over
3,350.618 seconds, with 498 provider calls and seven file-search calls; no
WordPress write occurred. The two newly flagged distribution claims were
unchanged, with identical claim hashes, verified facts, evidence IDs and source
bindings in the original and candidate. Their LLM editorial-review findings
were not carried forward because the existing feedback handover accepted only
grounding-rule findings. That handover now also routes factual semantic-review
findings through the same exact-identity and provenance checks. A provider-free
replay of the retained input produces two targeted LinkedIn claim paths rather
than dropping both findings; this does not prove successful model repair or
end-to-end acceptance. Capgemini and a live retest remain outstanding.
An isolated three-page replay reproduced the false verification; the same
pages with the correct mapping were accepted. A temporary source-first prompt
trial corrected two of three wrong-claim runs, but still verified one reversed
mapping; a correct-claim control passed. The trial cost $0.051612 in total and
was reverted because it did not meet factual-integrity acceptance. This points
to possible claim anchoring but does not prove its cause or establish model
reliability. The exact model's automatic image-detail behavior was not resolved
by the official image sizing documentation; no transport change was assumed.
A separate temporary images-before-text trial corrected one wrong-claim run but
still verified a reversed mapping in the other; the correct control passed.
Its measured cost was $0.033538. That transport experiment was also reverted.
On 2026-11-27, after authorization to evaluate additional LLM assessment, a
bounded exploratory call used the existing image service and the retained
full-page Activate renders, but withheld both the original and corrected
claims from the model's source reading. Three independent single-page and
three independent three-page readings all reported the correct page-6
category/value/CAGR mapping; two later source readings used in comparison
experiments also did so. Given those readings and the same original pages,
the existing verification prompt rejected the retained reversed claim twice.
One initial corrected control was rightly rejected because its manually
reordered wording still attached the Internet-access footnote to paid
content; after correcting that qualifier, one verification accepted it. This
is a direct service-level diagnostic, not a production admission or E2E
result, and neither repeatability nor broader report coverage is established.
Across the diagnostic, 13 provider calls cost an estimated $0.044253, with
271,577 input, 34,190 output and 22,008 reasoning tokens and 242.074 seconds
of summed provider latency; the first call's response could not be printed due
to the local console encoding, but its usage is included. No publication or
production artifact mutation occurred. The experiment suggests that a
claim-blind, page-bound source reading followed by independent comparison is
worth implementing and testing, but it does not establish a guarantee against
model error or authorize unreviewed promotion. Any implementation must bind
the new assessment to source/page and cache identity, fail closed on material
disagreement or malformed output, preserve legitimate source-supported
claims, and prevent older results from bypassing the new requirement.
The subsequent uncommitted implementation was exercised through the actual
visual admission boundary on the retained Activate pages. The previously
reversed claim was corrected and admitted after one verification retry; an
independently corrected control was admitted on the first attempt. Inspection
of both admitted statements confirmed the page-6 category/value/CAGR mapping,
forecast framing, source pages and Internet-access footnote. These are two
isolated cases, not a report-level or final-commit success rate. The reversed
case used five calls ($0.018726, 137,799 input and 9,892 output tokens); the
control used three ($0.011595, 81,420 input and 6,907 output tokens). The
first replay started before subsequent local cache/audit changes, so neither
is a final-commit comparison. No publication write occurred.

The new fixture namespace and verification instruction increased the fixture
corpus from 124,106 to 126,240 tokens and estimated cost from $0.026784 to
$0.027302; the validation family rose from 14,273 to 16,407 tokens and from
$0.002340 to $0.002858. The existing baseline builder regenerated the fixture
baseline after the authorized addition, without changing thresholds. These
fixture numbers do not measure a report's actual additional provider cost.
Source readings now bypass the provider response cache so an unresolved or
malformed response cannot poison later attempts. The recorded fact contains a
reading digest, request ID and model, but the full reading is not retained as
an access-controlled replay artifact; exact reconstruction remains a gap.
Old admission-policy checkpoints fail closed during new re-entry; automatic
isolated regeneration without affecting historical approvals is not yet
implemented. E18 remains **Active/PARTIAL** pending safe recovery, full
regression gates and same-commit Activate/Capgemini end-to-end acceptance.
An additional isolated live pair after introducing a required structured
source-reading comparison produced a **false admission**: the wrong Activate
page-6 category/value/CAGR mapping was admitted on the first attempt, and the
verifier's explicit comparison incorrectly said it was supported. The correct
control was also admitted. The two cases used six calls, $0.024639 estimated
cost, 163,244 input tokens, 16,627 output tokens and 9,000 reasoning tokens.
The source-reading response was not retained locally by that run. Subsequent
read-only retrieval using its provider response ID recovered the original
reading, and its reconstructed digest matched the admitted fact's reading
digest. A diagnostic extraction found the correct page-6 value/category
pairs: $128B Internet access, $108B ad revenue and $66B paid content. The
verifier nevertheless endorsed the inverse claim and asserted that it agreed
with that reading. Thus at least these material category bindings failed at
the comparison stage; this does not establish correctness of every other
reading field. Provider retrieval is not a durable local replay artifact. This
result contradicts the proposed improvement and blocks promotion and end-to-end
acceptance. No production publication occurred. Retained case results are in
`C:/vd868c/activate-source-first-hybrid-coverage-20261127-wrong/` and the
corresponding `-correct/` directory.
One further isolated traced run corrected and admitted the wrong input in three
calls ($0.011821; 81,660 input and 7,310 output tokens). Its in-memory
co-occurrence summary was ambiguous because multiple labels and values appeared
in the same source-reading observation; that attempt does not establish
reliability.
Another isolated trace used three calls ($0.012868; 81,569 input and 9,420
output tokens). A bounded diagnostic of the in-memory page-6 reading found
the correct nearby category/value pairs, and the final admitted fact was also
correct. This is a separate stochastic attempt and does not negate the false
admission above.
A separate text-only comparison experiment supplied that recovered reading
and the actual admitted statements without PDF images. Two independent
comparisons marked the reversed claim contradicted; two marked the corrected
control supported. The four calls cost $0.001024 (5,152 input, 1,480 output,
910 reasoning tokens). This is component-level evidence for investigating a
separate semantic comparison, not an implemented gate, a guarantee, or a
substitute for testing additional sources and the complete report workflow.
The subsequent uncommitted implementation added an independent text-only
comparison bound to the exact reading, corrected claim, proposed verified-fact
content and supporting pages. Two isolated integrated Activate replays used
eight calls ($0.024777, 170,221 input and 15,509 output tokens); both admitted
facts had the correct page-6 value/category mapping. In the wrong-input case
correction fixed the claim before the comparator ran, so this pair does not
demonstrate that the integrated comparator rejects a visually misverified
claim. Its ability to reject the retained false claim is supported only by the
separate component experiment above. Both cases remain component probes, not
full-report acceptance or a claim of repeatable zero-error performance.
The exact retained real source-reading, correction and false visual-verifier
responses were then replayed through the production admission boundary with a
fresh text-comparison call. Four wrong-claim replays admitted no fact; the
last three explicitly returned `contradicted` and retained that typed reason
in quarantine. Two replays of retained source-consistent responses admitted the
correct control. The six fresh comparison calls cost $0.002597 estimated, with
21,754 input and 3,488 output tokens; image-stage responses were reused, not
regenerated. This is a targeted retained-response regression, not a fresh
full-report result or a guarantee against other false verifications.
An independent review also found that visual model requests were falling back
to the provider's default budget instead of receiving the report runtime's
scoped limits. The report analysis boundary now supplies its existing budget to
all four visual stages; a focused provider-boundary regression observes the
same budget on each request. This verifies propagation, not an end-to-end
budget-exhaustion scenario. Durable source-reading replay still requires an
approved access-controlled store with explicit retention and redaction; hashes
and provider request IDs alone do not reconstruct the call.
The Python 3.12 default suite completed with 9,287 passed, 19 skipped,
49 deselected and two failures: its unusually short temporary root prevented
the long-path compaction that those two tests assert. Both affected tests
passed when rerun with a longer isolated root. This is not a clean full-suite
pass. The focused visual/admission/checkpoint selection passed 107 tests;
mypy, architecture-import and contract-snapshot checks passed. The prompt
fixture gate passed when rerun without concurrent suite load; an earlier
concurrent run failed its runtime threshold with identical token and cost
totals. These local results do not replace hosted CI or report acceptance.

The fresh isolated Activate run at `f402503e` failed after 3,022.469 seconds,
512 provider calls, eight file-search calls and $0.491538 estimated cost. Six
of seven visual candidates were admitted and one quarantined; this is not an
independent factual accuracy score. The first validation found an unsupported
numeric claim and editorial-depth issues; its first repair was rolled back
with material coverage and semantic-review failures. The missing-quotes
finding was only a warning. The terminal failure was
`analysis_generation_path_too_long`: the selected Windows output root made the
atomic generation path exceed the existing safety budget. The safety check was
not relaxed. Run artifacts: `C:/visual-e2e-f402-activate/fr-r34awxg1/`.

On physical PDF page 54, the source visibly shows YouTube 83%/17% and Facebook
52%/48% for the specified Q2 2017 top-creator cohort. The visual verifier's
page notes retained these values, but the authoritative `insight-04` fact held
only a qualitative comparison. Grounding therefore rejected a later numeric
editorial claim; the first repair removed the figures and editorial review
then identified the resulting material coverage gap. The visual verification
prompt now asks for clearly supported, material numeric context in the fact,
not merely the notes, while preserving the separate source comparison. A
fresh four-call isolated replay of the same retained finding and page admitted
all four correct platform/category shares with their context; it cost $0.006506
(31,517 input and 6,709 output tokens). This is one targeted model-backed
replay, not proof of repeatability or report readiness. The shorter-root
end-to-end rerun and independent review remain outstanding.

The shorter-root Activate rerun at `b9d88ab8` avoided the path error but failed
after 3,268.953 seconds, 479 provider calls, nine file-search calls and
$0.451367 estimated cost. All eight shortlisted visual candidates were
admitted; independent inspection of their fact statements against the cited
pages found their material reported values and relationships consistent with
those pages. This is not a review of every downstream assertion. The initial
validation reported no grounding-rule failure but did report eight blocking
editorial-depth, distinctness and generic-filler findings. A first repair did
not complete: its final provider response failed the repair-decision schema at
`changed_paths` with `minLength`. The resulting terminal code was
`artifact_structured_output_invalid`; no publication occurred. The ledger
reported zero completed automatic repairs despite provider calls for repair.
Artifacts are retained at `C:/v42/fr-gc82e9on/`.

The failure exposed a contract mismatch: downstream repair validation already
derives the duplicate `changed_paths` summary from the actual patch, but the
earlier response schema rejected an invalid summary before that derivation.
The response boundary now derives the summary from well-formed patch paths;
actual operations still undergo schema, exact writable-path, evidence and
protected-field validation. A provider-boundary regression covers the empty
summary and rejects malformed operations. A read-only generation-path
preflight now checks fresh full-report paths before source processing using the
same budget as the commit-time check; existing generation paths and resume-only
routes are unchanged. These are focused fixes, not evidence that first repair
or a complete report now succeeds. A fresh end-to-end rerun remains required.

The fresh Activate run at `6dfb3f71` (`C:/v43/fr-pxafzp8a/`) failed after
3,217.875 seconds, 450 provider calls, eight file-search calls and $0.253167
estimated cost. Its initial semantic coverage review alleged a missing
video-revenue category qualification; the targeted rewrite addressed that
insight, but the subsequent independent review identified an additional SVOD
context omission and the bounded repair failed closed with
`semantic_theme_repair_exhausted`. The retained source page supports the
separate $14.80 willingness-to-pay observation and its 2016 population scope;
whether its omission is material is an editorial judgment. The SVOD insight
was not the target of the intervening rewrite. No final HTML or publication
was produced; this is not first-repair acceptance.

Two fresh diagnostic calls reused the exact retained first-review user input
and original system prompt, not a full production report replay. One produced
a schema-valid review identifying both the SVOD and video gaps; the other
identified both and an additional sample-size omission but was schema-invalid.
The assessments differed, and neither observation proves that every
nominated detail is materially necessary. Subsequent inspection of the exact
first-review input also found that its video omission allegation was false, as
corrected below. A trial instruction requesting all
gaps instead produced a schema-invalid complete verdict and was reverted.
These controls do not justify weakening the gate, automatically merging
verdicts or claiming a reliable repair fix. The trial cost $0.004870; the two
original-prompt controls cost $0.003796 and $0.005482. See the isolated diagnostic
ledgers `C:/vcoverage2/` and `C:/vcoverage3/` for measured usage. Activate
and Capgemini acceptance on the same final implementation remains outstanding;
E18 remains Active/PARTIAL.

**Correction to the first-review diagnosis:** The retained first-review
provider input shows that the video insight already stated that ad-supported
video includes digital TV Everywhere and that paid downloads were updated to
include rentals. The initial reviewer incorrectly alleged the former was
missing; this was a false-positive review, not a missing text handoff. The
later SVOD insight does not contain the separate $14.80 figure, although
whether its omission is material remains an editorial judgment. Three
independent scoped diagnostic calls using the retained review input, its
canonical fact and the alleged video gap all refuted that gap; three using
the retained second-review input and the SVOD gap all confirmed the figures
were absent. Together these six calls cost $0.001041. They establish a useful
diagnostic distinction, not a production-safe adjudication policy or proof of
first-pass reliability.

A subsequent two-call diagnostic used the same retained first-review input
with an experimental instruction to consider each canonical fact separately
and return only the obligation-assessment schema fields. Both outputs were
schema-valid, but one declared the report complete and the other nominated
only a gaming sample-size omission; neither nominated the SVOD omission
raised by an earlier review. The calls cost $0.004711 and $0.002560
(30,254 input tokens each; 3,371 and 4,514 output tokens respectively).
Materiality remains a semantic judgment, but these results do not establish
improved review completeness. The experimental instruction was not added to
production. A controlled two-scoped-rewrite prototype passed six local
scenarios but duplicated recovery orchestration inside the generator and would
not prove first-repair success; it was removed rather than shipped against the
repository's orchestration ownership rule. The source-reading input remains
without an approved durable, access-controlled replay artifact. No live report
was rerun as a result of either experiment.

A second two-call diagnostic required an explicit assessment for every
verified fact. One correctly treated the existing video qualification as
covered and returned complete; the other incorrectly repeated the video
omission allegation. Their costs were $0.005028 and $0.002507. Requiring a
per-fact response alone therefore did not establish reliable semantic review;
the experimental response shape was not added to production.

A later three-call diagnostic removed repeated fact objects from the retained
review input while keeping the canonical fact roster and identity mappings.
It reduced the rendered input from 110,904 to 73,654 characters, but only one
output passed the existing schema and the judgments differed. The calls cost
$0.002961, $0.003458 and $0.004233. This does not establish a safe context
change, so production input was not changed. Three further scoped-challenge
calls used an adversarial version of the retained video insight in which
"includes" was replaced with "excludes"; all three identified the
contradiction rather than accepting the shared phrase. They cost $0.000268,
$0.000069 and $0.000065. These bounded calls support further design work, not
an end-to-end factual or editorial acceptance claim.

The production challenge boundary was also exercised with the retained Activate
review, plan, final insights and canonical fact roster. It refuted the alleged
missing TV Everywhere qualification and cited the complete sentence already in
the insight; the existing coverage validator then accepted the resulting
assessment. This component replay used reviewer-formatted insights in place of
the original candidate objects, so it is not an ingestion-to-HTML replay or
proof of complete report quality. The first production call used 30,304 input
and 238 output tokens and cost an estimated $0.003149. A separate production
probe replaced the insight's “includes” with “excludes”; the challenger
confirmed the gap and left the assessment incomplete. That call used 30,319
input and 491 output tokens, costing an estimated $0.003277. The implementation and
its repair-path integration remain under verification; Activate and Capgemini
end-to-end acceptance remains open.

After requiring the cited insight to share the gap's authoritative evidence,
the same retained-input production replay again refuted the false omission and
passed the coverage contract. This additional call used 30,319 input and 242
output tokens, costing an estimated $0.003153. A focused regression separately
rejects a named insight with unrelated evidence; this is not a full report run.

The prompt-fixture baseline was regenerated with the repository builder after
the new challenge namespace and its factual context were added. Total fixture
tokens changed from 126,240 to 127,657 (+1,417); estimated fixture cost changed
from $0.027302 to $0.027723 (+$0.000421). Publishing accounts for +1,283
tokens and +$0.000408, and the previously changed visual-claim-verification
prompt accounts for +134 tokens and +$0.000013. Regression thresholds and
fixtures were not relaxed; the unchanged comparator passes against the new
measured baseline. These fixture estimates are not per-report runtime cost.

The challenge audit records producing prompt and execution identities, provider
request IDs, verdict labels, supporting insight IDs and hashes. It does not
retain the full challenge response or earlier assessment after a subsequent
coverage review replaces the family output. Provider-side retrieval is not a
durable access-controlled audit guarantee. Full reconstruction of that history
remains open and must not be claimed from these hashes alone.

**Activate provider-backed E2E at `b8231d66` — FAIL.** The isolated original-PDF
run is `C:/v44/fr-9cfaqnww/`; its source SHA-256 was
`5f960886c6d6ee8cf355b4d469a6c1bc12080cd85351b4cb457c8565ae9dd4f2`.
All eight visual candidates were admitted, but first-pass validation failed and
the repair candidate was rolled back after independent review found four
remaining generic or repetitive `so_what` leaves. No HTML was accepted and no
WordPress write occurred. The cohort ledger records zero unsupported and zero
unresolved retained factual claims; this is an automated diagnostic, not an
independent factual audit. The run used 524 provider calls, eight structured
output repair calls, $0.537331 estimated cost, and 3,484.203 seconds. The
unrelated ZIP was restored with its original SHA-256. Hosted CI on the run SHA
passed tests, mutation partitions and release evidence; the concurrent local
full suite had two vector-wiring failures among 9,322 passes, while that file
passed both standalone and standalone with coverage (15 tests each). Their
full-suite interaction remains unproven.

The failed repair audit reports `changed_path_outside_allowed_paths` for four
proposals. Retained provider messages show validator-style paths rather than
the canonical writable paths. In the examined request, compaction removed the
repair context and task instructions: the model did not receive the allowed
path. The item-specific prompt also contained a duplicate whole-roster
`current_section` of 145,099 characters within its grounding package, while
the exact item and the complete relevant verified fact were supplied separately.
This identifies a source of context pressure, not proof that removing it alone
will produce a valid repair. The new coverage challenger did not execute in
this run. Activate and same-SHA Capgemini acceptance remain open.

Independent visual inspection of physical PDF page 129 confirms that the
podcast chart identifies reported factors respondents said would lead to
listening or increased consumption, with both sample sizes shown. It does not
state that those responses were not intentions or plans. The initial grounding
objection to that added characterization was justified; the repair candidate's
factual grounding no longer contained that error. This inspection does not
independently verify the rest of the report.

The targeted correction removes only the redundant whole-section snapshot from
item-level insight-repair grounding; the separately supplied target insight and
all selected evidence, IDs, windows and qualifiers remain. A provider-boundary
regression with a 150,000-character sibling shows the repair context, exact
allowed path, task and complete linked fact survive compaction. The test failed
before the correction and passed afterward. Atomic path and evidence checks
are unchanged. This controlled regression does not prove that arbitrary larger
inputs fit, nor does it establish live first-repair success.

**Activate E2E at `e0f5a44b` — FAIL.** The fresh original-PDF run at
`C:/v45/fr-01wn3k9w/` finished `validation_failed` after one automatic
regeneration attempt; no WordPress write occurred. Its terminal ledger records
503 provider calls, seven structured-output recovery calls, $0.436534 estimated
cost and 3,253.281 seconds. The ledger's zero unsupported and unresolved
retained factual claims is an automated diagnostic, not independent review of
the complete report. The unrelated ZIP was restored and its SHA-256 verified.

The actual provider inputs for three observed item-repair calls contained both
the previously missing repair context and task; their returned patch paths used
the canonical `insights_final[item=...].field` form. All seven retained repair
decisions used `current_evidence`, with no prior
`changed_path_outside_allowed_paths` rejection. This is live evidence for the
specific handoff correction, not first-repair acceptance. The candidate still
failed revalidation: one analyst interpretation was classified as an
unsupported causal outcome, a retail exclusion was missing from expert copy,
and several implications/actions were judged generic or repetitive. These
are separate unresolved factual/editorial review and repair problems.

Hosted CI on `e0f5a44b` passed both mutation partitions but failed the tests job
because the new regression increased an existing test module to 1,130 lines,
above the unchanged 1,000-line ownership gate. The remaining 9,325 hosted tests
passed, with 19 skipped; release evidence failed its test prerequisite. The
regression is relocated rather than weakening that gate. The live run is on
the earlier SHA and cannot establish same-SHA acceptance for a later commit.

In the repaired `insight-03` grounding batch, the primary and several recovery
responses judged a conditional planning-risk interpretation entailed but also
marked its literal causality/certainty values unknown. The existing protected-
fact contract therefore rejected the inconsistent response; later recovery
classified the interpretation as an unsupported causal outcome. The contract
was not weakened. An initial schema-constrained formulation preserved the
literal conditional values but left their evidence values null, so the existing
contract still returned unresolved ($0.006636). A revised bounded diagnostic
preserved the literal values and supplied the factual basis for the model's
compatible interpretation; a deliberately fabricated realized 30% causal
outcome remained unsupported. The positive response passed the JSON schema and
the existing claim contract returned supported; the negative response retained
the unsupported causal-outcome verdict. These two calls cost $0.006836 in total.
That formulation was not adopted: independent review found that presenting a
general factual basis as the evidence value of a causal dimension could
misrepresent what the source establishes. The production prompt and protected-
fact contract remain unchanged, and the disagreement remains unresolved.
Earlier unconstrained diagnostics produced malformed schema responses ($0.008851);
another constrained formulation that omitted literal values ($0.007518) was
not adopted. A separate pair-repair prompt trial produced nonconforming
envelopes and was not adopted ($0.004416). These are component diagnostics, not
proof of stable full-pipeline performance or of the remaining editorial-review
outcomes.

An additional attempt to run that pair-repair experiment with the existing
repair-decision schema as a strict provider schema was rejected by the provider
because `uniqueItems` is unsupported in that mode. This diagnostic did not
change the production schema or its existing output mode. The discarded
grounding clarification would have added 149 fixture tokens and an estimated
$0.000015 in corpus cost; it is not part of the production prompt.

The review also flagged an unchanged expert comment's missing retail exclusion
and an unchanged generic implication only after regeneration, although both
were present in the initial review request and the canonical facts were
unchanged. Both complete requests were approximately 133k input tokens; exact
repeated evidence is present, but the cause of the model's inconsistent coverage
has not been established. Do not drop or merge evidence merely to reduce length.

Two further bounded replays used the exact initial full-review inputs: both
flagged the unchanged generic insight; one flagged the expert comment's missing
retail exclusion, while the other passed it. The former failed the existing
item-status contract and would require recovery; the latter passed the
validator. The two calls used 133,468 input tokens each and cost $0.039788 in
total. Physical PDF page 113 confirms the forecast excludes travel and event
tickets. Two reduced-item diagnostic calls, retaining the expert item's evidence
and the original report scope, both flagged that exclusion (51,097 input tokens
each; $0.011821 total). They did not review the full item batch and do not
establish a safe production batching or aggregation contract. Review instability
remains open; none of these diagnostics promoted an artifact.
Independent inspection of all physical pages cited by an earlier run's seven
verified facts found the other six facts' reported values and attached source
qualifiers consistent with the pages; the page-6 reversal remains one confirmed
incorrect admitted fact. This is not a complete review of every downstream
assertion, and no final HTML was produced.

**Activate grouped-theme coverage follow-up — 2026-11-28:** The fresh isolated
run at `1c910500` (`C:/v47/fr-6znuhlsr/cohort_result.json`) admitted 8/8
visual candidates, then failed closed with `artifact_final_insight_coverage_invalid`
after one targeted rewrite. It made 457 provider calls, used 1,070,386 input
and 274,621 output tokens, cost an estimated $0.264225, and ran 2,884.765
seconds. No final HTML, completed grounding, readiness approval or WordPress
write resulted. The user's modified ZIP was restored and its SHA-256 verified.

The retained provider requests and responses show that both alleged missing
facts were actually developed in separate, correctly bound final insights in
both coverage requests. The model nevertheless cited only the first insight
for the grouped essential theme. The previous targeted rewrite changed the
insights but the reviewer repeated the false omission. This is a concrete
coverage-assessment failure, not evidence that the final report was sound.

The coverage input now retains the full canonical fact roster once and the
exact fact IDs on every insight, rather than embedding each complete fact a
second time inside its insight. The reviewer is explicitly instructed to
assess collective support across all final insights. A provider-boundary
integration regression checks the complete shared roster and bindings. Six
bounded provider replays of the retained assessment input cost $0.031850 in
total across 193,088 input and 25,083 output tokens; one earlier probe was
rejected before inference due to an invalid schema name. With the final prompt
and production projection, the complete roster was judged covered with all
three supporting IDs; the existing coverage validator accepted that response.
The deliberately omitted two-insight control was judged partial and identified
both missing facts. Its isolated validator replay failed closed, but because
the reconstructed candidate inputs lacked the full production candidate
structure, that rejection is not proof of the normal semantic-negative path.
The separately varied prompt-only and deduplicated-context-only complete-roster
probes also returned covered. These are bounded component replays, not live
end-to-end acceptance or a claim that all factual or editorial review is stable.

The unchanged prompt-fixture gate passed: corpus 127,657 to 127,748 tokens and
estimated $0.027723 to $0.027732. Hosted CI passed for the prior `1c910500`
tree; the changed tree still requires its own CI and fresh report acceptance.
The conditional-interpretation grounding conflict, broader reviewer stability,
independent PDF/HTML inspection and same-SHA Activate and Capgemini runs remain
open. E18 and Step 2 remain **PARTIAL/NO-GO**.

The subsequent fresh Activate run at `73b517b6`
(`C:/v48/fr-ap04b6t7/cohort_result.json`) admitted 6 of 8 visual candidates
and failed publication readiness after one evaluated transactional candidate;
no WordPress write or final HTML occurred. It used 521 provider calls,
3,234,989 input and 461,886 output tokens, an estimated $0.546966 and
3,498.672 seconds. The candidate passed factual and scope validation, but
editorial re-review found four issues, including a previously unflagged
repetitive insight pair and generic LinkedIn sentence. The private candidate
was rolled back; the next planning pass skipped. The cohort's reported repair
count of three is not evidence of three evaluated transactional candidates.

Two provider-free retained-input regressions now exercise claim-scoped summary
reconstruction and a newly reviewed, evidence-bound LinkedIn sentence during
private refinement. Cumulative scope, sibling preservation, factual checks and
atomic promotion remain required. These tests do not prove live first-repair
success. A separate page-6 probe accepted a deliberately swapped mapping despite
a correct independent source reading; it did not exercise the complete current
visual admission chain. Robust visual comparison, independent final-output
inspection and same-SHA Activate and Capgemini acceptance remain open.

A subsequent controlled production-boundary diagnostic used the same manually
checked page-6 reading for correct and swapped mappings. An initially broader
claim was unresolved because it omitted the source's sector and metric scope;
the swapped claim was contradicted. With those scopes restored, the correct
claim was supported and the swapped claim contradicted. Four calls used 2,848
input and 1,974 output tokens at an estimated $0.001272. This concise,
manually transcribed input is not a visual-reader test or a full retained-fact
replay, and does not resolve the earlier comparator false-acceptance probe.

The next fresh Activate run at `d21716cd`
(`C:/v49/fr-xh8nv_cd/cohort_result.json`) failed before visual admission after
provider `InternalServerError` responses opened the evidence and taxonomy LLM
circuits. The later pipeline attempt exhausted its retries while the circuits
still had approximately 10 and 12 seconds of cooldown remaining. No report
was published. The run recorded 408 provider calls, 366,636 input and 160,471
output tokens, an estimated $0.116893 and 1,957.006 seconds. These results do
not establish live editorial-repair effectiveness. The orchestrator retry
decision now uses a valid finite reported circuit cooldown as a minimum retry
delay, without changing retry counts or the circuit's half-open authority.
Circuit-wait reservations forecast and record elapsed wait time, including
interrupted waits, so configured runtime budgets can stop excessive or
cumulative waits. Integer-second accounting rounds each wait up; a reused
reservation identity or a wait that cannot fit the configured reservation
window fails closed. A long process pause can still outlive the reservation.
This does not guarantee recovery from provider errors or eliminate the need
for fresh end-to-end acceptance.

The fresh Activate run at `8bc6fe40` (`C:/v50/fr-q171mpko/cohort_result.json`)
passed the previous provider failure, evaluated seven visual candidates and
admitted six, but failed publication readiness after targeted repair; no
WordPress write occurred. It recorded 501 provider calls, 2,001,027 input and
394,309 output tokens, $0.382361 estimated cost, and 2,907.352 seconds. A
retained LinkedIn post's three claim bindings exactly cover its original text,
but the public-prose sanitizer removed the ordinary phrase `implication:` from
the middle of a sentence before the provenance check. This both broke the
sentence and caused a false missing-identity failure. Restricting scaffold
removal to standalone labels preserves the original wording and exact evidence
bindings; a provider-free replay of the retained artifact now resolves all
three claims without that deterministic error. This is not a semantic-review
or publication-readiness pass. The independent reviewer also identified
generic or insufficiently distinct implications and actions for two insights;
the attempted insight repair introduced other quality issues and was rolled
back. The visual chart's correctness has not been independently established by
this run's admission counts. Fresh current-revision validation and the
remaining Activate and Capgemini acceptance checks are still required.

At `04ec2a20`, two targeted provider-backed replays used the original and the
previously rejected candidate artifacts with the same hash-qualified verified
authority and production semantic-review boundary. The original no longer
received the LinkedIn binding error; the reviewer still flagged insight 07's
implication and action, but did not repeat its earlier insight 01 objections.
The candidate replay flagged unchanged insights 02, 03 and 06 for depth and
did not repeat the previous unsupported-inference verdict on insight 07. This
demonstrates variation across whole-report reviews, not that the disputed
inference is safe or that the candidate is publishable. The calls used 236,694
input and 25,121 output tokens for an estimated $0.035770. These are focused
review replays, not complete validation, repair, or end-to-end runs.

The fresh Activate run at `3c8d12be` (`C:/v51/fr-n4nce3hk/cohort_result.json`)
failed publication readiness after three targeted repairs. It recorded 529
provider calls, 3,533,991 input and 510,337 output tokens, an estimated
$0.555025, and 3,706.464 seconds; no WordPress write occurred. The existing
audit reported seven admitted facts and zero unsupported retained claims, but
independent inspection of original physical page 6 found a material error in
admitted `insight-01-revenue-growth`: it swaps paid content ($66B, 2.3% CAGR)
and advertising ($108B, 4.7% CAGR). The canonical statement, structured
observations, and verifier's page note all repeat that error. The retained
source-reading response also made the same swap with no uncertainty; the
visual verifier received that reading, and the text-only comparison subsequently
reported support. Therefore this run demonstrates a correlated visual-reading
and verification failure, not successful factual acceptance; report-level
unsupported-claim counters did not detect it. The editorial repair reviews also
introduced new findings on unchanged items across attempts. Both factual
authority and editorial-repair reliability remain open; do not promote these
results or claim the hybrid architecture accepted on this evidence.

A bounded page-isolated canary using the unchanged production source-reading
prompt and the same original page 6 returned the correct three segment/value/
CAGR relationships. It used 4,058 input and 1,158 output tokens, at an
estimated $0.000985. The failed run's three-page reading returned the swapped
mapping. This single contrast is a hypothesis-generating observation, not a
validated fix: page isolation may still produce errors, and the existing visual
verifier sees the first reading before assessing it. A production change must
establish genuinely independent visual assessment and fail closed on material
disagreement, while preserving page identities, multi-page facts, and source
coverage; representative and end-to-end acceptance remain outstanding.

A subsequent uncommitted blind-verifier experiment hid the initial source
reading from a first visual verdict and retained the separate page-level reading
assessment and comparison. In a bounded replay of the retained full Activate
claim on physical pages 5–7, it accepted the swapped mapping and rejected a
corrected mapping. The two calls used 54,892 input and 4,347 output tokens,
estimated at $0.007663; results are retained in
`C:/Users/Михаил/AppData/Local/Temp/ml-blind-visual-replay-3_kv7418/result.json`.
The blind boundary therefore does not establish reliable visual authority.
A page-6-only probe rejected the swapped mapping, but also rejected its correct
counterpart for omitting the chart's “cost of” qualifier; these were component
probes, not end-to-end acceptance. A further page-6-only probe that included
the qualifier accepted both the swapped and correct mappings: 21,224 input and
7,969 output tokens, estimated $0.006107, results at
`C:/Users/Михаил/AppData/Local/Temp/ml-blind-visual-replay-m9dw04f2/result.json`.
Thus isolating the page did not reliably prevent the factual error either. The
implementation remains experimental and must not be treated as resolving the
material factual defect.

Three additional independent, claim-blind readings of page 6 using the existing
source-reading prompt all transcribed the three chart relationships correctly.
They used 12,174 input and 3,483 output tokens, estimated $0.002959; retained
results are at
`C:/Users/Михаил/AppData/Local/Temp/ml-page6-reading-replicates-ozaw1sts/result.json`.
This is a limited diagnostic, not proof of reliable visual reading or evidence
that page-wise processing preserves genuinely multi-page relationships.

A subsequent uncommitted production-boundary replay processed the retained
three-page Activate claim with separate claim-blind reads per selected page,
followed by blind visual verification, visual reading assessment, and the
existing bound semantic comparison. The source-correct candidate was verified
with the full segment and revenue-model breakdown. The retained swapped
candidate was corrected, but its first visual reading omitted the explicit
category-to-color links; the resulting retry removed the breakdown and passed
only the aggregate finding. Thus the swapped mapping was not promoted, but
first-attempt evidence retention failed. The replay used 17 provider calls,
223,712 input and 31,933 output tokens, estimated $0.038338, and 278.957 seconds;
results are at
`C:/Users/Михаил/AppData/Local/Temp/ml-pagewise-admission-yor8195j/result.json`.
This component comparison does not establish end-to-end acceptance or a
general factual-error rate. A follow-up clarifies that the reader must trace
an explicit color legend rather than infer labels from color without one.
Rerunning the previously deficient candidate with that clarification produced
a first-attempt verified claim retaining both source-supported breakdowns. The
original page 6 shows access $128B/5.7%, advertising $108B/4.7% and paid
content $66B/2.3%; page 7 shows subscription $165B/4.3%, advertising
$108B/4.7% and single transactions $29B/2.1%, matching the final claim. The
structured observations retain these same category/value/rate relationships,
forecast status, global period and the Internet-access footnote. The
single-candidate replay used seven calls, 82,339 input and 12,975 output tokens,
estimated $0.014722, and 103.253 seconds; results are at
`C:/Users/Михаил/AppData/Local/Temp/ml-pagewise-admission-dm779mfn/result.json`.
This is one stochastic component replay, not proof of report-level readiness.

The fresh Activate run at `8a8d6883`
(`C:/v52/fr-xhp2c251/cohort_result.json`) ended `validation_failed` after
three automatic repairs, without a WordPress write. It evaluated eight visual
candidates and admitted seven; the retained page-6 fact correctly binds
access $128B/5.7%, advertising $108B/4.7%, and paid content $66B/2.3%.
The run made 538 provider calls, used 3,208,832 input and 561,744 output tokens,
cost an estimated $0.561369 and took 3,680.471 seconds. Its initial grounding
rejected a LinkedIn paraphrase because it changed the source's “will evolve”
to “may evolve”; original physical page 14 confirms the source and the
paraphrase retains its qualitative, attributed meaning without an added
quantified effect. Later independent editorial reviews correctly identified
several initial insight implications as restatements. A scoped LinkedIn repair
exposed those existing issues; the next repair rewrote implications but left
several paired actions repetitive, so subsequent validation rolled it back.
No final HTML was accepted and this is not an end-to-end pass.

Targeted, provider-backed replays of the retained inputs then tested two
prompt clarifications. The grounding replay accepted the original cautious
paraphrase and rejected an adversarial guaranteed 100% revenue-growth claim;
two calls used 8,540 input and 1,505 output tokens at an estimated $0.001451
(`C:/Users/Михаил/AppData/Local/Temp/ml-activate-grounding-certainty-ohh9vrsh/result.json`).
The existing editorial reviewer, replayed on the retained initial artifacts,
identified ten weak insight leaves including independently deficient actions;
one call used 126,367 input and 11,798 output tokens at an estimated $0.018536
(`C:/Users/Михаил/AppData/Local/Temp/ml-activate-editorial-rubric-eealaa52/result.json`).
These targeted results do not establish first-repair success, final HTML
quality, or full-report reliability; those remain to be verified.

A production-loop replay of the exact retained Activate authority at `c2eb25dd`,
limited to one regeneration attempt, did not pass. The updated initial review
identified the weak implications and several independently generic actions; the
grounding baseline no longer reported the original LinkedIn certainty issue.
The first candidate was rolled back: three rewritten implications remained
descriptive and three other rewritten implications duplicated unchanged action
siblings. It used 47 provider calls, 1,101,969 input and 165,106 output tokens,
estimated $0.163933, including five structured-output repairs and three
structured-output regenerations; retained results and candidate audits are in
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-first-repair-5ks4gpui/`.
The scoped repair prompt receives the sibling but did not explicitly require
checking the proposed leaf against it. A follow-up directs the existing repair
model to make that comparison and produce a distinct, defensible implication
or action without inventing facts. First-repair success remains unproven until
the exact retained snapshot is replayed again and independently assessed.

The same one-attempt production-loop replay at `9e7359a6` still failed and
rolled back. It used 54 provider calls, 1,221,583 input and 173,926 output
tokens, estimated $0.157168, including seven structured-output repairs and
four structured-output regenerations. The candidate review identified a weak
implication and two actions that repeated newly written implications; the
grounding model also rejected a source-linked, analyst-authored action because
the source did not prescribe its procedure. A follow-up component replay
accepted that exact action both alone and in its reconstructed grounding batch,
while rejecting an adversarial guaranteed 100% return. Thus the grounding
failure is not reproducible in those two replays, and a batch-context cause is
not established. The isolated two-call replay used 8,706 input and 1,764
output tokens at an estimated $0.001441; the reconstructed-batch call used
18,276 input and 4,180 output tokens at an estimated $0.002273. The current
prompt already permits analyst-authored advice;
do not suppress unsupported factual premises or call this a validated fix.
Retained evidence:
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-first-repair-cy1mlol6/`,
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-grounding-certainty-vnk9es76/result.json`
and
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-grounding-certainty-suzoo9to/result.json`.
First-repair and full-report acceptance remain open.
The scoped repair prompt has subsequently been clarified to keep the
implication explanatory and the action prescriptive; this change has not yet
been shown to resolve the retained failure.

The same retained-authority, one-attempt production replay at `f1403f99`
also failed and rolled back. It made 60 provider calls, consumed 1,260,337
input and 182,775 output tokens, and cost an estimated $0.164836, including
eight structured-output repairs and five regenerations. Independent review
found a weak `insight-01` implication and action and repetitive or generic
actions for `insight-02` and `insight-07`. Grounding rejected the conditional
commercial interpretation for `insight-07`; a subsequent reconstructed-batch
grounding call accepted that same wording. The original PDF's physical page
106 supports the distinction between current subscribers and potential
converts, but does not establish realized conversion or revenue. This is
observed disagreement, not proof that either a permissive verdict or a
specific batch composition is reliably correct. Retained artifacts:
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-first-repair-47kuzx1x/` and
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-grounding-certainty-hdoqdpbx/result.json`.
Hosted run `46173652491` passed its tests, mutation partitions and release
evidence gates. These results do not establish first-repair success, final
HTML quality, or current-SHA Activate and Capgemini acceptance.

Inspection also found conflicting shared primary-generation instructions:
the editorial constitution requires an implication to be established by
linked evidence, while the final-insight prompt permits defensible conditional
analyst interpretation. The shared constitution is not used by the scoped
insight-repair prompt, so it cannot by itself explain that repair's failures.
Resolving this conflict requires regression evidence that unsupported
assertions remain rejected and source-grounded analysis remains useful; it is
not yet established that changing the primary prompt fixes the live replay.
The shared primary-generation policy now distinguishes source-stated factual
relationships from analyst-authored commercial interpretation, while still
prohibiting unsupported factual premises, causal mechanisms and guaranteed
outcomes. Prompt-rendering regressions check both sides of that contract; the
unchanged prompt-fixture gate passes. This is instruction alignment, not a
semantic outcome test: neither improved first-pass analysis nor the separate
scoped-repair failure has yet been demonstrated by this change.

The fresh Activate run at `f63df2ee` (`C:/v52/fr-7p8z8zwg/cohort_result.json`)
ended `validation_failed` after three repairs; no WordPress write occurred.
It used 548 provider calls, 3,418,414 input and 546,191 output tokens, an
estimated $0.606598 and 4,179.619 seconds. Six of eight visually evaluated
candidates were admitted, versus seven of eight in the preceding `8a8d6883`
run; cost rose by $0.045229 (8.1%) and elapsed time by 499.148 seconds
(13.6%). The model-generated candidate rosters differ, so these figures do
not isolate the prompt change's effect. The first and second repair candidates failed
editorial review; after the second was rolled back for a broadcast-action
defect, the third resumed from the original artifact and lost the revised
digital-assistant analysis, which again failed editorial review. The new
private-draft continuation keeps only factuality-passing, scope-checked,
editorial-only candidates within the existing attempt limit; every cumulative
change is rechecked against the promoted authority before atomic promotion.
Retained-report tests exercise exhaustion without canonical mutation and a
later passing promotion. This does not establish first-repair or fresh E2E
success.

The same run quarantined `global_media_growth_mix` after two verifier
rejections. The retained first correction had the page-6 category/value mapping
right but omitted the page-5 advertising scope; its verifier identified that
omission and explicitly described the correct page-6 and page-7 mappings.
The second correction restored the scope but reversed the page-6 mapping; its
independent verifier correctly rejected it. The correction retry had received
the short diagnostic but not the first corrected claim or the verifier's
source notes. The retry now receives both as explicitly unverified context and
must still be checked against original pages by the independent verifier.
Admission policy version 3 invalidates stale canary reuse. This addresses a
demonstrated information handoff; it does not prove a live correction will
converge or authorize an unsupported fact.

One isolated provider-backed replay used the retained *first corrected claim*
as its input, not the original discovery candidate. The model corrected it and
passed independent verification on its first attempt, so the new retry
handoff was not exercised. Manual review of original PDF physical pages 5–7
confirmed the scope qualifier and the $128B/5.7%, $108B/4.7%, $66B/2.3%
segment bindings and $165B/4.3%, $108B/4.7%, $29B/2.1% revenue-model
bindings in that result. The isolated replay used seven provider calls,
82,858 input and 12,214 output tokens, estimated $0.014392 and 92.473 seconds;
its retained result is
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-retry-context-bhlcsldp/result.json`.
This single stochastic first-pass result is not proof of retry convergence,
live selection recall, or end-to-end readiness.

An isolated provider-backed repair replay at `e26a09bd` used the exact retained
`f63df2ee` Activate artifact and canonical authority. Its baseline failed
independent editorial review. The first candidate passed factual validation but
remained a private draft after review found a non-distinct broadcast action;
the second used that draft as its parent, passed validation and review, and
was atomically promoted. The run used 49 provider calls, 1,557,402 input and
165,669 output tokens and an estimated $0.210348. Its retained audit is at
`C:/Users/Михаил/AppData/Local/Temp/ml-activate-first-repair-_haba7im/result.json`.
This is one stochastic, isolated repair replay: first-repair success was not
achieved and neither fresh ingestion-to-HTML acceptance nor evidence recall
is established.

The fresh Activate run at `6cb1d10a` (`C:/v52/fr-2liv162n/cohort_result.json`)
admitted eight of eight visually evaluated candidates but failed publication
readiness. Its sole generated repair candidate was rolled back after a
grounding finding and an unresolved independent editorial review; the review's
primary, repair, and regeneration responses failed different consistency
checks. The runner reports three repair dispositions, but the retained
`regeneration_attempts` list records one generated attempt; those dispositions
are stage records, not attempt counts. The run used 542 provider calls,
3,339,027 input and 520,916 output tokens, an estimated $0.592803, and
3,754.951 seconds; it made no WordPress write. These are model-reported
admissions, not an independent audit of all eight facts. Hosted CI for
`6cb1d10a` passed tests, both mutation partitions, and `release_evidence`.
The canary now reads the persisted regeneration-attempt list and validates its
loop count; absent or inconsistent records yield an unavailable count instead
of counting stage dispositions. Applying the reader to the retained
`6cb1d10a` and `676d45ba` Activate artifacts returns one and two attempts,
respectively. Stage disposition counts remain separate diagnostic data.

The fresh `60901fb4` Activate run (`C:/v52/fr-cusde7n4/cohort_result.json`)
failed closed with `insight_safe_removal_no_replacement`: two candidate audits
were retained, but the third planning pass attempted to remove verified insight
`c02` after editorial-only implication/action failures and found no replacement.
Because the analysis did not reach its final persisted attempt list, the revised
count is correctly unavailable, not a fabricated zero. The planner's ordinary
item-level editorial failures had a broader strategy ladder than collective
editorial nominations. It now confines explicitly classified editorial-only
insight leaves to evidence-preserving wording repair; exhausted repairs still
fail closed, and factual failures retain their existing removal mechanisms.
This is a targeted planning correction, not evidence of end-to-end success.
The run evaluated eight candidates, admitted seven and quarantined one; it used
593 provider calls, 4,816,412 input and 668,458 output tokens, an estimated
$0.773809 and 3,940.856 seconds, with no WordPress write. Source-independent
review of every retained fact and the missing output HTML remains outstanding.
The retained `60901fb4` artifacts also expose a separate factual projection
defect: the canonical `c06` fact says Galaxy S8, as does Activate physical
page 43, but the public-prose sanitizer removed `S8` before editorial review
and rendering. Public prose now preserves ambiguous alphanumeric terms;
the existing editorial-quality and publication-readiness checks reject exact
retained identifiers instead of silently deleting similar-looking text. A
retained Sensor Tower fixture exposed provider identifiers rendered as source
badges; their citation-label handling now suppresses those IDs while retaining
the report and physical page. This check is deliberately case-sensitive and
fails closed if a retained ID is also legitimate public text; that ambiguity
may require editorial review. These are regression and retained-fixture
results, not evidence of fresh end-to-end success.

The fresh `f60c6516` Activate run (`C:/v52/fr-nkvocj02/cohort_result.json`)
evaluated eight visual candidates, admitting five and quarantining three
(one failed verification, two unresolved source comparisons). It did not
produce a publication-ready report: two editorial repair candidates failed
their subsequent checks, and the third stopped before persistence with
`soft_copy_claim_provenance_coverage_invalid`. The diagnostic identifies a
new declaration checked against empty public text; the retained target sequence
and family-policy scoring strongly implicate the targeted expert-comment
repair, although the unpersisted candidate cannot be inspected directly.
With an abstained summary, no quotes, and grounded insights, the policy scored
the expert family at 0.75 against a 0.76 threshold, clearing the text while
retaining its repair declaration. Earlier candidate snapshots also paired an
abstained expert status with preserved expert text. Family policy now credits
directly grounded insights as supporting context when summary text is absent;
claim provenance and independent semantic validation remain mandatory. The
same retained input now preserves the expert text with generated status, and a
targeted regression covers repair assembly and ungrounded abstention. These
checks do not prove first-repair or end-to-end acceptance. The run made 535
provider calls and eight file-search calls, used 3,263,773 input and 497,894
output tokens, cost an estimated $0.560822, and lasted 3,508.177 seconds; it
made no WordPress write. The failed run retains two candidate audits; its final
automatic-repair count is unavailable because the third candidate was not
persisted. Independent source review of all admitted and quarantined claims
and a fresh same-revision Activate/Capgemini acceptance run remain outstanding.
The initial summary response had invalid structured output and the persisted
summary was abstained; the retained records do not establish precisely which
summary binding or recovery decision caused that abstention. Across the
initial review and two repair reviews, new editorial weaknesses were nominated
on insight leaves whose text had not changed. The reasons are substantive,
but the evidence does not establish whether changing report context or reviewer
variability explains the different nominations; no review gate was bypassed.

The fresh `99a1162c` Activate run (`C:/v52/fr-h0i92zmu/cohort_result.json`)
did not achieve publication readiness. Eight visual candidates were evaluated,
six admitted and two quarantined; the terminal record reports no unsupported or
unresolved retained factual claims. The first editorial review identified
insufficient analytical depth in the implication and action fields of all six
insights. Those caveat-heavy fields are already present in the retained final
generation checkpoint, so they were not introduced by the repair or rendering.
The first repair candidate made more substantive edits but was rolled back:
review identified a redundant sports action, and grounding rejected an
internally inconsistent verdict for the news-video action
(`entailed_protected_fact_conflict`). The run used 547 model calls, eight
file searches, 3,380,193 input and 508,172 output tokens, an estimated $0.576573,
and 4,071.186 seconds; it made no WordPress write. No full source audit or fresh
Capgemini acceptance is implied by these figures. Investigate with exact-input
replays before another full run; do not lower independent quality gates.
Targeted visual inspection of the original PDF's physical pages 84 and 111
supports the reported sports cohort shares and the news page's juxtaposition
of format preference, traffic and potential CPM. The repaired sports action
still repeats its accompanying implication's suggested comparison; the news
action is a conditional decision test, not a finding of realized publisher
performance. This targeted inspection alone did not resolve why its grounding
verdict was inconsistent or constitute an audit of the full output.
Read-only retrieval of the original failed grounding responses showed that the
model marked the news recommendation entailed while assigning unknown
protected dimensions to its intended publisher context, and sometimes used
explanatory prose instead of null for an absent timeframe. The recovery prompt
contained only a generic conflict and truncated before the affected item and
dimensions; moreover, it omitted the primary grounding system's policy
allowing source-grounded analyst-authored recommendations. Recovery now carries
that already-rendered policy and prioritized bounded conflict identifiers and
dimensions. It does not change the independent semantic verdict or fail-closed
enforcement. A one-call retained-input replay with diagnostic details alone
classified the recommendation as not established ($0.003424); a second replay
including the original grounding policy classified it as supported ($0.002735).
A separate altered-claim control rejected a fabricated publisher revenue
increase ($0.003107). These stochastic component replays are not a production
repair-loop or end-to-end pass; the original failed response and source evidence
remain authoritative for the diagnosis.
The run's usage ledger attributes one initial insights-final call and six
separate insights-final calls to the single repair attempt; the two independent
editorial reviews together consumed 358,981 input tokens. These observations
identify concentration and sequencing worth testing, not proof that either
caused the editorial failure or that fewer calls would maintain quality.
Provider retrieval and the run's compaction event establish a separate
first-pass input-integrity failure: the insights-final request was reduced from
257,276 to 89,844 user-prompt characters by selecting and reordering lines.
The provider-received prompt omitted the executable verified-editorial
obligations, candidate allowlist, main task, and explicit distinct-action
instruction; several surviving source-fidelity instructions were fragments.
Candidate and editorial-plan sections did survive. The same run compacted the
cover-semantics request from 212,974 to 131,892 user-prompt characters. The
artifact routing policy now disables this lossy line-based compaction rather
than silently dropping authority and instructions; a routing-to-service
regression checks intact inputs for both affected namespaces. This increases
input usage and can expose provider context-window limits on larger reports;
it is not evidence that unconstrained context improves output quality. A
reconstructed writer-stage experiment using retained facts, candidates and
plan produced six insights with compaction disabled (58,176 input and 14,941
output tokens; $0.013288). A separate editorial review of that draft in the
retained report context failed six fields (193,051 input and 20,760 output
tokens; $0.029685): five for descriptive or generic analysis and one for
potentially miscasting two views of one forecast as separate scenarios. The
prior review flagged twelve insight fields, but the requests and stochastic
outputs differ, so the change cannot be credited with that difference. This
reconstructed component experiment is not an end-to-end run or a complete
independent factual audit; first-pass editorial quality remains unresolved.
On the same reconstructed retained inputs and prompt, a `gpt-6-sol` high
writer call produced six insights and passed the structural lineage and plan
coverage checks, but independent editorial review failed four implications
as descriptive or vague. The earlier `gpt-6-luna` high draft failed six
fields; one sample per model does not establish a reliable quality difference.
The Sol writer used 58,176 input and 7,963 output tokens ($0.195982), versus
Luna's $0.013288; its separate review used 192,947 input and 13,152 output
tokens ($0.025633). Neither result is a factual audit or end-to-end pass, and
the production model is unchanged. An attempted Luna `max`-reasoning variant
was rejected with a non-retryable HTTP 400 and produced no comparison result.
Another reconstructed Luna writer experiment removed only the six finding
evidence strings after verifying that each parsed string exactly equalled its
still-present canonical verified fact; all candidate spans and metrics were
retained. It returned four insights, omitting the two plan-optional creator and
news findings. Structural lineage and essential-theme coverage passed. Its
single direct independent-review response failed the existing report-dimension
contract, so no editorial verdict was accepted; this direct invocation did not
exercise production's structured-output recovery. The writer used 46,533 input
and 6,727 output tokens ($0.008017); the review used 178,306 input and 14,678
output tokens ($0.024932). This one stochastic experiment neither establishes
an editorial improvement nor justifies removing evidence from production.
Hosted CI for `2364b9fa` passed, including tests, both mutation partitions and
release evidence; it does not establish report acceptance.

A later isolated discovery-planning experiment at `6559b28c` compared retained
old and expanded source finding sets, using the existing plan and candidate
prompts but reconstructed candidate ID lists rather than the complete production
orchestrator. Capgemini's old five findings yielded five candidates; its expanded
nine yielded eight, including the newly surfaced physical-page-42 privacy
finding while omitting the indulgence finding. Activate's old seven findings
yielded seven candidates after the diagnostic was amended to apply production
plan normalization and ID validation during structured-output recovery; its
expanded eleven yielded eight primary candidate IDs, with subscription growth
retained as a secondary binding; multitasking and the e-commerce matrix were
absent from both primary and secondary bindings. This single comparison uses different
finding sets and does not establish causality, source support, or final coverage.
The earlier old-Activate diagnostic failed plan normalization without the
production recovery validator; it is not evidence of a production failure.
The four initial replays cost $0.006744, $0.009879, $0.003505 and $0.008430
respectively; the corrected old-Activate replay used three calls and $0.006266.
No candidates were visually admitted or published in these component tests.
The results warrant investigating LLM-owned coverage selection and source
verification, not automatically increasing candidate counts or treating
provisional findings as facts. Full report and cohort acceptance remain open.
Two additional independent Activate replays on the same expanded findings
returned eight and seven candidates; both again bound subscription growth as
secondary evidence but omitted multitasking from every candidate binding. In
one retained plan, multitasking was explicitly a required member of an
essential theme, while the subsequent candidate covered only the separate
video concentration finding. These are component-model results, not a
production-orchestrator or visual-verification outcome. The two calls sets
cost $0.007383 and $0.007368 (three calls each). A second Capgemini replay
selected the previously omitted indulgence finding and retained the switching
finding as secondary evidence, with all nine input finding IDs represented;
its three calls cost $0.008012. Small samples and different model plans do
not establish statistical reliability or justify automatic promotion.
A fixed-input candidate-prompt experiment then held the expanded Activate
findings and one retained discovery plan constant. The unmodified control
returned eight candidates and again omitted multitasking. Two isolated trials
added an instruction to consider distinct essential-plan propositions without
padding or treating discovery as factual authority; both returned ten candidates
and included multitasking. The control cost $0.002749; the trials cost
$0.003122 and $0.004748, one call each. The experimental instruction changed
only an in-memory rendered bundle: the separately retained rendered-content
hash identifies it; its logged base prompt hash is not the modified content
identity. The production prompt and cache were not changed. One nominated
multitasking candidate was sent to the existing isolated visual admission
against the original physical page 9 and was admitted (five calls, $0.009115),
with the verifier distinguishing the multitasking framing from a literal day.
This verifies neither the candidate's editorial implications nor the remaining
candidate set, independent editorial quality, full orchestration, or final
report readiness. In particular, one trial implication about single-channel
estimates needs separate grounding. The wider candidate pool could introduce
weak or redundant coverage; do not ship this prompt solely on these samples.
The same fixed-input experiment on Capgemini returned eight control candidates
covering all nine finding IDs via one multi-evidence candidate; the experimental
instruction returned nine candidates, each with a separate primary finding.
Both include privacy and indulgence, but the treatment separates the related
fairness/shrinkflation and switching-trigger findings; whether this improves
or duplicates final editorial analysis is not established. The control and
treatment calls cost $0.003301 and $0.004955 respectively. A separate targeted
grounding-model call on the experimental Activate multitasking implication
and action returned entailed for both ($0.001440). The implication claims
overlapping activity could cause separate-channel estimates to understate
exposure; this single verdict does not resolve whether that directional
inference is defensible for the actual measurement and intended use. No full
editorial review, source audit of the full pool, or final-report comparison
was performed. Candidate nomination remains provisional and the trial is not
an accepted production change.
Two further direct grounding repetitions on the same Activate implication and
authority gave one entailed result ($0.001050) and one fail-closed
`entailed_protected_fact_conflict` coverage error ($0.001078). This diagnostic
did not retain the failing response or invoke production grounding recovery,
so the exact conflicting dimension and production outcome remain unknown. The
result is not evidence that the full report would pass or fail. Together with
the possible Capgemini candidate redundancy, it reinforces the need for a
fixed-input production-boundary replay and independent editorial/source review
before changing the prompt.
Three more direct calls retained their normalized responses: one accepted the
implication and two failed closed. In one failing response the model called the
implication entailed while recording its stated direction, certainty, and
causality as unknown; in the other, direction and comparison were unknown.
The structural consistency check rejected nonempty protected claim dimensions
with unknown status, rather than silently accepting a contradictory verdict.
These three calls cost $0.000816, $0.000803 and $0.001025 respectively.
A controlled replay injected the first retained inconsistent response as the
primary output into the existing structured-output execution and grounding
validation callbacks, with the original canonical evidence and authority
instructions. After two provider calls ($0.003500), regeneration returned a
contract-valid `not_established` verdict for the implication and `entailed`
for the cautious action. This is a deliberately injected component replay,
not an autonomous end-to-end report. It demonstrates that a coherent negative
outcome is possible and that the previous isolated positive verdicts are not
conclusive; it does not establish semantic verdict stability or justify
weakening the fail-closed consistency check.
An isolated Activate visual-admission replay then submitted all ten candidates
from the experimental obligation-aware pool against the hash-matched original
PDF with reconstructed physical-page references. It evaluated ten, admitted
six and quarantined four (three unresolved, one failed verification), using
52 provider calls, 483,560 input and 93,828 output tokens, estimated $0.095272.
The admitted page-9 multitasking candidate retained the verified source
framing. On original physical page 15, visual verification corrected the
provisional reversed chart mapping: the top 25% of video users account for
61% of time and 34% of consumer spend; the other users account for 39% and
66%. The original PDF page was independently inspected. Quarantines included
an unstated percentage denominator in a two-page growth candidate, a failed
creator-view check, an unsupported assertion that a fan result was not a
forecast, and a grocery category placement not established by the reading.
These are component outcomes, not an audit of every accepted claim or final
article. The independent source comparison currently returns immediately on
contradicted/unresolved output even if a second correction attempt remains,
and its failure return drops the comparison explanation. This is a plausible
recovery gap, but any change must preserve the two-attempt bound, fail closed
on malformed or permanent errors, maintain independent page verification,
and respect workflow retry ownership; no recovery change is yet implemented.
The existing bounded two-correction loop now uses its remaining attempt when
an independent source comparison explicitly returns `unresolved` with an
explanation. The explanation is supplied only as unverified retry feedback;
the new correction must again pass blind visual verification, source-reading
assessment and independent comparison. Contradictions, malformed comparison
responses and permanent provider errors retain their existing fail-closed
paths. A second unresolved comparison remains quarantined. No attempt limit
was increased; the pre-existing generator-owned loop remains an architectural
debt, not a new retry framework. The admission policy is v5, preventing old
processing checkpoints from bypassing the changed decision; historical
approvals are not changed.

A fresh isolated two-candidate replay of the previously unresolved growth and
fan candidates admitted both on their first comparison (11 calls, $0.022509),
so it did not exercise the change and is not a controlled improvement. A
separate controlled replay injected the earlier observed unresolved
forecast-status explanation for the real fan candidate once, then used the
normal live correction and independent verification calls. It admitted the
revised claim as `verified_after_retry` (eight provider calls, $0.015495); the
original physical page 84 was inspected and supports the reported fan and
hours shares and segment descriptions. The injected response is a controlled
reconstruction of the observed explanation, not a second live primary verdict.
The case is component evidence only, not a complete report or cohort result.
Focused visual, artifact, authority and checkpoint regressions passed 326 tests
with one retained-artifact skip; Ruff and mypy passed.
A subsequent component replay projected the six admitted Activate facts,
generated a verified editorial plan with five themes and produced six draft
insights (three calls, $0.020652). It retained all six candidate identities,
but it cannot restore the four quarantined findings and is not a full report.
The original PDF page 64 confirms the video-revenue values; the draft's
implication and action merely repeat category and rounding details rather than
developing the traditional/digital contrast.

An initial insight-only editorial review exhausted its output budget (32,768
reasoning tokens, $0.022087) without a verdict. A subsequent three-call
recovery replay ($0.019638) failed because the diagnostic harness omitted
required immutable original-plan metadata; this was a harness error, not a
demonstrated production defect. After reconstructing that metadata from the
actual generated plan, an independent review completed on its primary call
($0.010089) and **failed** four leaves: the video-revenue implication and
action, the publisher-platform implication and the smart-speaker implication.
Its report verdict identifies descriptive restatement and lack of a distinct
commercial follow-up. This reviews only the six insights and their admitted
authority, not other report sections, source completeness or publication
readiness. The experimental candidate-selection prompt remains unshipped;
these results identify first-pass editorial depth as an open blocker.
On the updated admission policy, an isolated Capgemini replay of nine
experimental candidates admitted eight (seven first pass, one after retry)
and quarantined one unresolved private-label candidate. It used 50 calls,
278,096 input and 75,919 output tokens, estimated $0.065771. The original
physical page 14 was visually inspected: the 80% and 70% very-fair ratings
and the separate 66% shrinkflation preference are correctly distinguished in
the corresponding admitted fact. Other admitted facts have not been
independently audited; this is not full-report acceptance.

Separately, original Activate physical page 47 shows three clearly bounded,
vertically aligned sector panels. The existing independent reader's blanket
prohibition on category association from position produced an unresolved
comparison for this page in one live pool replay. An isolated in-memory
reader instruction permitting clearly bounded labeled rows or columns, while
continuing to reject ambiguous proximity and unlegended color, admitted the
correct association (five calls, $0.006790). A deliberately swapped-value input
was corrected to the actual oil/gas $5–7B and healthcare $7–9B mapping before
admission (five calls, $0.006521). A separate page-53 denominator case was
admitted after retry while explicitly retaining the unspecified percentage
base (nine calls, $0.018914); the original page was visually inspected.
These are small, isolated samples, not proof of broad visual safety or final
report quality. The changed reader instruction exists only in the experiment;
its real rendered hash was recorded separately, and no production prompt or
publication artifact was changed.
The seven-fact Activate snapshot was then passed through an isolated verified
plan and writer replay: seven themes, seven final candidate IDs, three calls
and $0.023389. An independent insight-only review failed six `so_what` leaves
because they restated facts or caveats without a useful commercial implication
(one call, $0.012019). This confirms that retaining more verified candidates
alone did not solve first-pass analytical depth in this sample. The comparison
uses different fact snapshots and is not a controlled quality improvement
estimate; neither complete report coverage nor publication readiness was
assessed. The result supports investigating the writer/analysis handoff rather
than lowering the independent editorial standard.
An isolated scoped regeneration experiment targeted only the failed video
revenue implication using the actual independent review feedback and seven
verified facts. Two initial diagnostic attempts failed during assembly or
storage because the reduced insight-only harness lacked full report fields;
they do not establish production failures and each consumed one provider call.
A third component attempt used the existing regeneration generator with an
in-memory diagnostic store and produced a distinct implication, retaining the
other text and candidate identity (one call, $0.000697). A new independent
insight-only review accepted that implication but failed the overall report on
nine other leaves, including a previously passing sibling (one call, $0.010846).
A separate direct factual grounding call failed closed: the model labeled the
implication entailed and its causality dimension compatible, but supplied no
evidence value for that dimension, which normalization correctly treats as
unknown. That direct call cost $0.001122 and did not exercise the production
grounding-recovery path. No repair was promoted. This narrow experiment shows
a possible editorial improvement but not factual acceptance, full repair
convergence, first-pass improvement, or end-to-end readiness.
A controlled grounding recovery replay injected that exact retained
inconsistent c07 verdict into the existing structured-output execution and
grounding coverage callbacks with the same canonical fact. The first model
repair returned a contract-valid entailed verdict with the 2018E estimate
context and comparison retained (one provider call, $0.001088). This is a
controlled one-leaf component result, not a full grounding pass or a claim
that the overall failed editorial repair has converged.
A further fixed-input diagnostic tested whether the writer's instruction to
avoid repeating ranked-group labels suppresses specific analysis. It used the
same seven admitted Activate facts and verified plan as the earlier seven-fact
sample, changing only that instruction in an in-memory prompt; no production
prompt was changed. The writer returned seven insights (one call, 58,839 input
and 13,923 output tokens, $0.012845), but several implications remained
qualifier reminders. Independent insight-only review failed seven leaves
(one call, 68,787 input and 9,052 output tokens, $0.011163), including both
video-revenue implication and action; the earlier sample failed six leaves.
Results are retained in `C:\vd868c\activate-admitted-plan-writer-xioquzxr`
and `C:\vd868c\activate-intact-review-c6ne163b`. These single stochastic
samples do not establish causality or a reliability difference. The ablation
does not justify a production change; first-pass analysis and complete
grounding remain unresolved.
A separate component experiment sequentially used the existing scoped
regeneration boundary on the six implications rejected by the earlier
seven-fact review, retaining the existing fact IDs and unchanged factual
propositions. It consumed six calls, 78,173 input and 4,764 output tokens,
estimated $0.009048. The combined insight-only independent editorial review
passed all 21 leaves (one call, $0.009988); a separate grounding batch for the
six changed implications returned six entailed and zero unsupported (one call,
$0.004838). The same insight-only baseline review had failed six leaves.
The scoped generator also restored evidence and evidence spans for each edited
entry; the six resulting span lists match their canonical candidate
projections, while the unrepaired seventh retained its writer representation.
This component used an in-memory diagnostic store and actual review feedback:
it is neither first-pass generation nor transactional promotion, complete
grounding, independent original-PDF audit of all claims, full report review,
or proof of generalization. The combined output, reviewer and grounding
verdicts are retained under `C:\vd868c\activate-batch-analysis-y5wcpxn0`,
`C:\vd868c\activate-intact-review-biq0p8wm`, and
`C:\vd868c\activate-batch-grounding-p43xj8cg`. Investigate a source-bound
analysis-writing stage without depending on prior validation feedback, and
compare on another report before proposing production architecture.
A subsequent feedback-free component comparison supplied the same generic
analysis instruction for each of the seven existing insights, without the
reviewer's item-specific reasons. Seven scoped calls cost $0.011690 (89,270
input and 5,527 output tokens). Independent insight-only review passed all
seven rewritten implications but failed the unchanged video-revenue action
(one call, $0.009953); a separate grounding batch reported all seven
implications entailed and zero unsupported (one call, $0.004584). Artifacts:
`C:\vd868c\activate-batch-analysis-xra0dano`,
`C:\vd868c\activate-intact-review-sa_cxymm`, and
`C:\vd868c\activate-batch-grounding-uwri8fab`. This is a single retained-input
sample using the repair generator as a component, not a complete first-pass
workflow or proof that the original source supports every final claim. Its
unchanged action failure indicates that jointly authoring implication and
action deserves investigation; cross-report and full-pipeline evidence are
still required before a production change.
On 2026-12-02, a feedback-free retained-input comparison explicitly regenerated
both `so_what` and `now_what` separately for each existing insight, using the
same canonical facts and existing scoped generation boundary. Activate used
14 generation calls (179,514 input / 10,992 output tokens, $0.023447): an
independent insight review passed all items and independent grounding marked
all 21 fields entailed (three calls, $0.033463). Capgemini used 16 generation
calls (126,680 input / 12,534 output tokens, $0.018938); grounding marked all
24 insight fields entailed (one call, $0.009158). Its full-artifact reviewer
initially exhausted three attempts ($0.049044) because collective nominations
had no report failure class, although the prompt allowed a rule ID alone.
The system prompt now explicitly requires a permitted failure class for
collective nominations without discarding failed dimensions or changing the
validator. A repeat on the same Capgemini artifact returned a contract-valid
failing review on its first call ($0.018798): it identified an indulgences
implication as overstating the source by implying purchases were not merely
optional. Grounding had accepted that same implication, so the review is a
material independent disagreement, not a publication pass. The two reviews
are stochastic samples and do not establish that the prompt change alone
caused the different outcomes. Original source page 5 supports the reported
stress-management benefit but not the stronger necessity conclusion.
Artifacts: `C:\vd868c\activate-batch-analysis-x8cezspw`,
`C:\vd868c\activate-intact-review-axluunrb`,
`C:\vd868c\activate-scoped-grounding-bhwvt99s`,
`C:\vd868c\activate-batch-analysis-eeaki1vo`,
`C:\vd868c\capgemini-scoped-grounding-v7w4djzk`, and
`C:\vd868c\capgemini-concise-review-rl4evljl` / `-z2dus1_c`.
These are component replays, not autonomous first-pass, complete factual
audits, publication, or end-to-end acceptance. The per-leaf approach is too
expensive to adopt unmodified and does not meet the two-report quality gate.
Cross-report implementation and integrated acceptance remain open.
An additional, materially different non-promoting probe jointly drafted both
analytical leaves for each complete canonical fact in one compact batch per
report, without using previous editorial feedback. It preserved the same
insight identities and factual text. Activate used one generation call
($0.002922, 12,284 input / 3,388 output tokens); its independent insight-only
review passed and its 21 fields were entailed after two grounding calls
($0.021671). Capgemini used one generation call ($0.001608, 8,681 input /
1,479 output tokens). Its full-artifact editorial review returned a valid fail
($0.018402), including five newly authored implications judged descriptive,
two primary-insight geography/coverage concerns, and three concerns in
unchanged distribution/expert surfaces. Separately, Capgemini grounding
exhausted three attempts ($0.029062): semantically entailed responses
conflicted with protected-dimension statuses, so no complete grounding verdict
was accepted. No raw failed response was retained, so the cause of those
dimension conflicts is unproved. Artifacts are under
`C:\vd868c\batch-analysis-probe-c3enfjnv` / `-qnwr04dj`,
`C:\vd868c\activate-intact-review-p9_7lgp3`,
`C:\vd868c\activate-scoped-grounding-yg151ufb`,
`C:\vd868c\capgemini-concise-review-q1xeoj16`, and
`C:\vd868c\capgemini-scoped-grounding-vkf47d8t`. A single batch is cheaper
than the per-leaf prototype but fails the specified cross-report quality and
reliability comparison; do not promote it as a production solution. Review
variability and unchanged-surface findings prevent attributing every failure
to the new authoring method. No complete source audit or end-to-end report
was performed by this probe.
Follow-up diagnostics of the same Capgemini grounding input retained only
structural metadata, not raw responses. Two attempts marked eight proposed
actions entailed while also returning unknown protected dimensions with
nonempty claim values; the third attempt produced 24 accepted verdicts
($0.027575 for three calls). A single-action replay reproduced a nonliteral
unknown comparison on its first two attempts and passed on its third
($0.005214), so the defect was not solely batch size. A targeted grounding
prompt clarification now distinguishes proposed tests from asserted factual
results while retaining explicit evaluation of actual factual premises. One
single-action replay passed first attempt ($0.001591); a separate injected
unsupported 50% revenue assertion was rejected ($0.001683). The full batch
still produced five contradictory recommendation comparisons on its first
attempt and passed on its second ($0.019641). Artifacts:
`C:\vd868c\capgemini-scoped-grounding-z72a2als`, `-ginipuiq`, `-kx9xcivg`,
`-3jmt0hub`, and `-7_tn4yfp`. These limited stochastic samples show a
remaining first-pass contract problem, not a proven reliability rate or a
complete factual audit. The existing fail-closed gate was not relaxed.
A further fixed-input architectural comparison used the same batch-authoring
instruction and complete bound facts but grouped each finding separately,
jointly producing its implication and action in one call per insight. Activate
used seven calls ($0.003198, 13,334 input / 3,730 output tokens); its
insight-only independent editorial review passed and all 21 insight fields
were entailed after two grounding calls. Capgemini used eight calls ($0.002948,
9,906 input / 3,914 output tokens); its full-artifact editorial review passed
all four report dimensions and all item verdicts, and all 24 insight fields
were entailed after two grounding calls. Artifacts:
`C:\vd868c\batch-analysis-probe-fa53j0du` / `-iniis2at`,
`C:\vd868c\activate-intact-review-9ews8cvd`,
`C:\vd868c\activate-scoped-grounding-utswvdj6`,
`C:\vd868c\capgemini-concise-review-jjerrrkh`, and
`C:\vd868c\capgemini-scoped-grounding-oe2vr5xw`. These single stochastic
component samples support testing a focused authoring integration; they are
not proof of full-source fidelity, autonomous generation, publication, or
cross-report repeatability. Source-methodology binding and independent reviewer
variability remain open; validate the real production path and original PDFs.
The focused authoring integration adds a verified-only per-insight structured
prompt after initial factual roster selection and before coverage repair. It supplies the complete exact bound
facts, retains IDs and every factual/provenance field, and updates only the two
editorial leaves. Unknown or duplicate fact bindings and invalid identity or
empty output fail closed; existing independent grounding and editorial gates
remain authoritative. Whole-artifact cache and execution compatibility include
the new prompt; the insight-selection version was advanced. A subsequent live
component replay used the production prompt, schema and high-reasoning model
policy: Activate used seven writer calls ($0.002965) and passed insight-only
editorial review and 21-field grounding (three grounding calls); Capgemini used
eight writer calls ($0.003393), passed full-artifact editorial review, and had
24 insight fields entailed after two grounding calls. Results:
`C:\vd868c\production-focused-probe-tpva6bxv` / `-p2umw2mc`,
`C:\vd868c\activate-intact-review-6o2u3pj9`,
`C:\vd868c\activate-scoped-grounding-g0i2fkcn`,
`C:\vd868c\capgemini-concise-review-s4shmepo`, and
`C:\vd868c\capgemini-scoped-grounding-hf8s09sz`. This is not a complete
production orchestration, source audit, HTML, first-pass or publication result.
The fixture baseline was regenerated by repository tooling to incorporate the
new namespace and the two earlier prompt clarifications: corpus tokens changed
from 128,801 to 130,082 and estimated cost from $0.027837 to $0.028247;
existing regression thresholds remain unchanged.
An attempted fresh two-report run on `3d743182` was interrupted during
Activate extraction when the concurrently running full test suite revealed
that the new transient prompt had incorrectly been listed among persistable
artifact families. It incurred one recorded provider call ($0.000504; 4,574
input and 93 output tokens); no report or publication outcome was produced.
The temporary ZIP backup was manually restored and hash-verified after the
interrupt bypassed the wrapper's cleanup. The transient namespace is now
resolved separately from the persisted-family inventory. Hosted CI also found
that authoring after coverage repair could overwrite a field preserved by a
scoped patch. Authoring now precedes coverage repair, preserving its changes.
The affected materialization, scoped-repair and generation tests passed.
The subsequent fresh, isolated Activate and Capgemini run at `8779b104`
produced no publication-ready report: 711 provider calls, 6,218,056 input
and 922,096 output tokens, estimated $0.988850 and 4,680.101 seconds in
aggregate. Activate failed after 564 calls ($0.651467; 3,236.472 seconds):
its first summary repair exposed grounding issues on two unchanged insights,
but their feedback was not passed to the next repair. Capgemini failed after
147 calls ($0.337383; 1,443.629 seconds): its first editorial repair passed
candidate validation, but atomic promotion rejected an overlong Windows path.
The retained results are under `C:\vd868c\focused-acceptance\fr-g0vc_epl`;
no WordPress writes were made. These are failed end-to-end outcomes, not
evidence of a successful report or improved first-pass rate.

The targeted corrections retain grounding errors from a rolled-back candidate
only for an unchanged, uniquely identified insight with unchanged canonical
facts and matching evidence bindings; independent validation and atomic
promotion still apply to the next candidate. Resume paths now preflight the
existing generation-path constraint before expensive analysis, rather than
discovering it during promotion. A shorter isolated output root is still
required for the Windows acceptance run. The Activate source's physical PDF
page 23 supports the assistant-layer and hardware-commoditisation context;
the merits of individual editorial interpretations remain subject to the
independent semantic validator. Current-SHA end-to-end acceptance remains
unproven until both reports are rerun and their final outputs reviewed.

Fresh isolated execution on `9d8f0002` (`C:\v53\fr-3n9wlit9`) produced one
first-pass-ready Activate report and one failed Capgemini report; no WordPress
writes occurred. Activate: 510 provider calls, 2,107,952 input and 411,662
output tokens, estimated $0.428274, 3,084.683 seconds, six of eight visual
candidates admitted, zero retained unsupported or unresolved claims according
to validation, and no automatic editorial repair. Its final HTML is retained at
`C:\v53\fr-3n9wlit9\members\r1\ia-9z5zzxuc\output\d8ca0bf6efb9c703343867f6df0f26a2553aa78f-pdf.html`.
Independent inspection of physical source pages 9, 11, 23, 26, 47, 53, 69
and 114 found that the six final insights preserve the principal displayed
values, categories, time periods and qualifications, including the seven-day
note on both pages 9 and 11. The creator-view denominator is appropriately
qualified as unclear. This is a focused review of the cited insight pages,
not an exhaustive independent audit of every public surface. The HTML has
substantial repetition and reports no extracted signals or verbatim quotes;
source-quality scoring is pending. Consequently, the readiness gate's pass
does not independently establish premium editorial excellence or complete
report-theme coverage.

Capgemini: 123 calls, 837,005 input and 159,924 output tokens, estimated
$0.185898, 1,156.666 seconds; no final HTML. Three provider-completed,
JSON-parseable theme-coverage responses were rejected as
`artifact_final_insight_coverage_invalid`, exhausting structured recovery.
Retained audit records do not preserve the specific violated assessment
condition or model response, so the exact cause is unconfirmed. This failure
occurred before promotion and did not verify the Windows path correction.
Subsequent read-only provider retrieval recovered the three original responses
and their inputs. The primary and final responses used discovery-evidence IDs
from each verified fact's provenance where the contract requires canonical
`verified-fact:` IDs. Replaying those responses with unique, explicitly
declared provenance bindings converted to canonical IDs preserves four
material gaps and routes them as a semantic negative; an independent existing
coverage challenger confirmed all four (one call, $0.003107). The other repair
response still fails the identity contract and is not accepted. A separate
three-call prompt-only probe produced two complete assessments and one schema
failure ($0.007474); because those complete assessments disagree with the
independent gap review, they are not evidence of improved editorial quality
and that prompt change was not adopted.

The targeted implementation resolves a discovery ID only when it has a unique
binding in retained verified-fact provenance, the corresponding fact is
explicitly declared in the gap, and its canonical evidence ID is present in
the retained candidate. Ambiguous, unrelated and unknown IDs remain rejected;
the existing semantic assessment, independent challenge and repair gates
remain authoritative. A bounded failure-message fingerprint is retained per
recovery attempt without retaining source or response text, so future contract
failures can be distinguished safely. Cache identities were advanced. This
is a retained-input component replay, not an end-to-end repair or readiness
result; Capgemini still needs affected-stage and full-pipeline verification.
The subsequent fresh Capgemini run at `18038b87` (`C:\v54\fr-7r4bqxju`)
passed factual validation but failed report-card creation with
`card_tldr_compact_invalid`: 136 provider calls, 1,503,509 input and 238,826
output tokens, estimated $0.279840, and 1,323.763 seconds. Its summary's
primary response was truncated at 8,192 output tokens; structured recovery
then reported success although its private sentence bindings did not cover
the public summary. Finalization correctly abstained rather than publishing
unbound copy, but no retained insight met the compact-card contract. No
WordPress write occurred. A single fixed-input, 16,384-token-budget probe
completed with valid, bound copy (7,564 output tokens; $0.004187), so it does
not establish that a larger budget was the cause of success and no budget
change is justified from that sample.

Verified summary generation now checks the existing public-sentence
provenance contract before structured recovery declares success, reusing the
existing exact direct-claim reconciliation. Unbound output enters the bounded
model recovery path; exhaustion fails closed. This matches the private
binding to the generated public sentence and does not require that sentence
to reproduce the source verbatim or bypass independent factual review. The
artifact cache identity was advanced. Local regressions demonstrate both
recovery and exhaustion; a fresh production replay remains necessary to
establish whether the report succeeds.

A fresh Capgemini run at `41e764fc` (`C:\v55\fr-xheuwvgp`) passed the
automated validation and readiness gates on its first workflow attempt: seven
of eight candidates were admitted, one was quarantined, with 147 provider
calls, 1,530,626 input and 239,850 output tokens, $0.284 and 1,295.241 seconds.
No publication write occurred. Independent review does **not** accept this as
a factual-quality pass: the Figure 3 finding says its measurement period was
not stated, although its source line and the methodology page establish the
October 2025 survey. The independent visual verifier introduced that qualifier
and the downstream comparator lacked the methodology page. The quarantined
digital-assistant finding also encountered incomplete date and item-base
context. Retained-input comparisons with a visually read methodology page
identified the contradictory date qualifiers; these are component findings,
not evidence of an end-to-end correction or a license to transfer survey bases.
The article also repeats its lead and has no verified quotes; the latter is an
explicit fail-closed verified-mode abstention.

A fresh Activate run at `c7f09a8b` (`C:\v57\fr-97f8nz4l`) failed with
`soft_copy_claim_provenance_coverage_invalid` after 656 provider calls,
4,683,987 input and 810,178 output tokens, $0.865105 and 5,075.784 seconds.
Seven of eight visual candidates were admitted. The first automatic repair
changed an evidence-map claim but left its matching public card unchanged;
validation rejected the candidate and the next repair failed the exact
public-copy/provenance contract. No publication write occurred. This is a
repair handoff failure, not a reason to relax factual or provenance checks.
The report remains unaccepted and the two-report goal remains open.

For that exact retained Activate failure, repair planning now links a summary
evidence-map issue to the uniquely matching public claim only when text hash
and evidence identity agree. The existing claim repair updates the authorized
public occurrences and the map row together; ambiguous or conflicting links
remain unmappable. Multiple validator diagnostics on the same retained span
are combined into one repair, retaining their feedback. Existing scope
validation accepts one provenance identity
for repeated public text only when all changed occurrences are authorized.
An overlong compact-card proposal enters the existing bounded structured-output
recovery before summary finalization, without relaxing the 18-word limit.
With the same retained artifacts and issue, an isolated provider-backed replay
produced a matching 18-word card and map row; canonical candidate integrity and
scope checks passed. The original PDF chart and a separate grounding call
confirmed the reported 61%, U.S. scope, 2017 period, and 4.5-plus daily
video-hour cohort. The repair required three model calls, including two
structured-output recoveries, at $0.010728; the separate grounding call cost
$0.002301. An earlier single-call replay produced an overlong card and failed
closed ($0.001477). A provider-free replay of both original map diagnostics
using the retained successful proposal also passed candidate-integrity and
scope checks. This is one repaired claim, not a complete repair or a
publication-ready report: the original run also had unresolved insight and
editorial-quality failures, and the full pipeline has not been rerun.

The same Activate artifacts exposed a second repair handoff: the final insight
omitted `metric_public_copy` before its canonical metric was restored, so the
planner could not address the missing public metric copy. Verified selection now
retains an empty, repairable field after restoring a displayable authoritative
metric; it does not supply public wording or alter legacy selection. A replay
with the exact retained input made the missing leaf targetable and produced a
scope-valid candidate, but its verbose generated copy has not passed independent
editorial review. The review receives actual copy when it appears in the public
projection; for this retained candidate, composite metric values were filtered
out and none of its metric-copy sentences appeared in the review items. For
candidate-08, removing the copy left both the projected review items and
rendered HTML unchanged: the composite card is filtered and earlier claims
fill the claim-support limit, while the actual insight remains public. The
missing-copy check now probes the existing public projection before demanding
repair, and still blocks if a copy could appear on any selected surface;
ambiguous source identity remains fail-closed. This component replay is not a
report acceptance. Hosted CI for `963fb88e`
failed one existing summary-repair test because its fixture assigned empty
interpretive provenance to an evidence-backed map claim; the fixture now uses
consistent factual provenance without relaxing the conflict check. Release
evidence also failed as a consequence of that test failure.
The follow-up `9189f546` passed hosted CI run `47076625673`, including tests,
both mutation partitions, and release evidence.

A separate Capgemini Figure 3 experiment supplied physical pages 13 and 64
to the existing visual pipeline using the retained fact and the original PDF.
One run was quarantined when the independent comparison contradicted the
proposed fact (six calls, $0.008205); another independently produced the October
2025 survey context and passed first-attempt visual admission (six calls,
$0.008991). The inputs were manually bound for this experiment, not discovered
by production, and stochastic outcomes do not prove reliability. The first
comparison identified two real discrepancies: the corrected claim said 18+
while the methodology says over age 18, and an interview-related distinction
was not established by the source reading. It also exposed that an explained
contradiction immediately ended correction,
unlike an unresolved comparison. The existing bounded second correction now
receives either explanation and must pass both independent checks again;
repeated contradiction still fails closed. A subsequent controlled replay used
the exact six retained first-attempt responses, including the real contradicted
comparison, followed by four live calls for the second correction and its
independent checks. It admitted the corrected category mapping with the
source's over-age-18 population and October 2025 survey context; inspection of
the two original pages supports those statements. The live retry cost $0.005858
(36,451 input and 4,427 output tokens). This is one targeted replay, not an
end-to-end acceptance.

A bounded model-owned DocMap selector now identifies possible report-wide
methodology sections as navigation only. Printed labels are resolved against
the hash-checked PDF; ambiguous matches remain provisional and are inspected
as separate full pages, not promoted as evidence. In Capgemini the selector
chose `research-methodology`; printed label 64 matched both the contents page
and physical page 64, so both were inspected. An initial automatic replay
admitted a fact that omitted material survey scope despite inspecting page 64.
After explicitly requiring cross-page applicability checks without transferring
unrelated populations or item-level denominators, a second automatic replay
retained the October 2025 survey, consumers over age 18, and 12-country scope;
its supporting pages were 13 and 64, not the contents page. Original-page
inspection confirmed the reported category mapping and scope. This replay
cost $0.011388 (65,824 input and 9,611 output tokens). A separate Activate
navigation and visual replay selected no report-wide methodology section and
verified the original page-9 multitasking finding, including the 2016 U.S.
18+ cohort and seven-day averaging; it cost $0.008889. These are individual
provider-backed component experiments, not report-level or generalization
acceptance. A controlled same-PDF negative test additionally supplied an
unrelated e-commerce page alongside Activate's media-use chart. The verified
fact cited only physical page 9, retained its U.S. 2016, age-18+ and seven-day
scope, and did not transfer the unrelated study's 2017 context or sample; this
test cost $0.014488 (78,377 input and 13,303 output tokens). The printed-label
resolver abstains if labels are absent or there
are more ambiguous physical matches than the inspection limit; image-only and
unconventional methodology locations remain a coverage limitation.

Adding the navigation prompt and cross-page instructions increased the dry-run
fixture corpus from 130,082 to 131,683 tokens and estimated $0.028247 to
$0.028847. The repository generator refreshed the
baseline for the new prompt namespace and intentional source-scope checks;
regression thresholds, fixtures for existing namespaces and pricing are
unchanged. A live locator attempt also revealed an invalid provider schema
name; its corrected name and budget forwarding are covered by regressions.

Separately, a retained-input comparator experiment hit a provider `length`
finish at 2,048 output tokens; the visual source-reading and comparison
boundaries previously recognized only `max_output_tokens`. They now preserve
the existing retryable output-incomplete error for both forms. This may invoke
the configured report-level retry rather than a claim-local retry; it is not
evidence of a cheaper or successful end-to-end recovery.
Combined: 633 calls, 2,944,957 input and 571,586 output tokens, $0.614172,
4,241.349 seconds and one of two reports readiness-pass. Hosted CI run
`47012658136` passed tests, both mutation partitions and release evidence.
These observations do not meet the two-report acceptance or 15-run consistency
goal; both outcomes and the missing diagnostic remain open.
The cross-report Capgemini component replay used eight retained insights and
their canonical verified facts, allowing both implication and action to change
without reviewer-specific feedback. In practice only the eight implications
changed; existing actions were retained. Eight generation calls cost $0.009628
(63,420 input, 6,572 output tokens). A separate insight grounding replay
returned all 24 text, implication and action items entailed and zero
unsupported after two calls ($0.018695). The broader independent full-artifact
editorial review failed closed after three structured-output attempts
($0.046492), each reporting `public_editorial_quality_report_review_target_mismatch`:
collective repair nominations did not satisfy the report-level target contract.
The precise mismatching response fields were not retained, so their cause is
not established. The review did not yield an editorial verdict. Artifacts:
`C:\vd868c\activate-batch-analysis-uxum00uh`,
`C:\vd868c\capgemini-scoped-grounding-74uz3vz6`, and
`C:\vd868c\capgemini-concise-review-kw_qkioj`. This is not a joint-pair
generation test, full factual audit, or publication-ready result. Investigate
the review contract and capture safe diagnostics before changing it.
A diagnostic replay of that same retained artifact captured only structural
response metadata. All three attempts returned `status=fail`,
`hard_fail_class=coverage_gap`, two collective nominations, empty single-target
fields, and failures in all four report dimensions. The current reviewer
instruction requests nominations for collective analytical weaknesses without
explicitly limiting the report's hard-fail class; the validator permits them
only for three editorial classes. Thus this independently reproduced mismatch
is a prompt/contract representational conflict for mixed coverage and editorial
failures, not evidence that the underlying report passed review. The replay
cost $0.037115 (three calls, 302,939 input and 32,296 output tokens). Existing
handoff safeguards deliberately prevent treating a report with a source
limitation failure as editorial-only. Any correction must preserve the
coverage and limitation failures while separately routing safe editorial
nominations; simply reclassifying the entire report would weaken that safety
boundary. No production change was made.
The review validator now accepts evidence-bound collective editorial
nominations alongside `coverage_gap` only when material coverage itself fails,
while retaining the coverage-gap classification on both the blocking report
issue and nominations. It does not upgrade the failure to editorial-only, and
the review cache validator identity changed from v30 to v31. A targeted
handoff regression failed on the previous code and passes with the change;
53 focused review and recovery tests passed. A fresh retained Capgemini review
returned a valid `editorial_only` failure with one failed action on its first
call ($0.006685, 97,905 input and 11,412 output tokens). It did not reproduce
the mixed branch, so it is not live proof of that correction or publication
readiness. Actual mixed-failure regeneration and end-to-end report acceptance
remain to be established.
The production regeneration planner was then exercised with the mixed review
handoff and its actual retained insight field. It produced one targeted
`REGENERATE_ITEM` plan for the nominated implication and retained the report
coverage failure in `unmappable_issues`; the report remained failed. A focused
integration regression covers that boundary (38 relevant tests passed). This
does not demonstrate that a mixed candidate passes transactional validation or
that the unresolved coverage failure can be repaired automatically.
Inspection of the production transaction boundary confirms that only a
fully passing candidate is promoted. The private-draft exception requires all
remaining blockers to be editorial-only, so a candidate with a persisting
coverage gap is rolled back rather than promoted or retained as a private
draft. Consequently, a leaf-only plan is not evidence that the coverage gap can
be resolved and may not advance this mixed-failure case. The verified reviewer
validates original essential-obligation assessments, but the inspected issue
handoff does not independently emit actionable repair issues for individual
partial or uncovered assessments. The latest valid Capgemini replay assessed
all six obligations as covered; the earlier mixed response's individual
assessments were not retained, so the nature of its coverage gap remains
unknown. Do not infer a missing finding or fabricate a target from this trace.
A further bounded review of the same Capgemini artifact returned an
`editorial_only` failure with three failing leaves and all six original
obligations covered (one call, $0.011251). The earlier valid review of the
same artifact failed only one of those leaves. An isolated sequence repaired
the three exact nominated leaves, leaving the other insight fields unchanged
(three calls, $0.003147); a separate full-artifact editorial review passed
(one call, $0.016275). However, independent insight grounding reported two
`not_established` implications after three calls ($0.030011): a newly
repaired comparison with practical utility and an unchanged claim about data
handling and personalization. The latter had been marked entailed in the
earlier grounding replay, demonstrating outcome variability, not factual
acceptance. Artifacts are retained under
`C:\vd868c\capgemini-concise-review-2swb3qja`,
`C:\vd868c\activate-batch-analysis-eibvga2a`,
`C:\vd868c\capgemini-concise-review-7b6lz_06`, and
`C:\vd868c\capgemini-scoped-grounding-8vzuc6e7`. This was a non-promoted
component experiment, not full transactional repair or report acceptance;
neither unsupported outcome may be silently promoted. Hosted CI run
`46977709436` for implementation commit `8e6784ee` passed tests, both mutation
partitions, and release evidence.
An independent visual inspection of the original Capgemini PDF confirmed its
SHA-256 as `612f362e1bff3c307e4db4aed38414f7b3ac85dd5cba4742ef78625cd225ef3e`.
Physical page 5 discusses small indulgences and emotional satisfaction beside
rational savings; it does not state the repaired assertion's comparison with
product practical utility. Physical page 42 reports privacy concerns and
switching willingness and also says consumers appreciate personalization
when respectful, secure and optional. That qualitative context is absent from
the retained `privacy-concerns-and-switching-willingness` canonical fact used
in grounding. It was separately visually verified in the prior isolated
`C:\vd868c\capgemini-context-visual-8nv2djnn` experiment, but is not bound to
this report's canonical fact set and cannot be silently imported. The source
context does not alone establish the disputed causal claim about acceptance.
This identifies a factual-context selection/handoff gap and a separate
utility comparison that grounding could not establish; the correct general
remedy remains unproven.
Hosted CI `46978349244` for `191d766f` passed all jobs.
A focused page-42 discovery diagnostic using the existing provisional
discovery prompt returned one finding whose evidence excerpt included the
qualitative personalization condition, although its claim emphasized the
chart (one call, $0.000717). The existing full-page visual admission then
accepted that exact finding after retry (nine calls, $0.011143), but the
resulting verified proposition and source-truth notes again omitted the
qualitative condition and retained the chart measures instead. Thus the
condition was available in the provisional excerpt and physical image but
did not survive this candidate's visual correction into the fact; a separate
candidate had previously verified it. This is one focused component sample,
not evidence that page-specific discovery is a safe general solution or that
the resulting fact can be promoted to the retained report. Artifacts:
`C:\vd868c\capgemini-findings-page42-fzc7qfaa` and
`C:\vd868c\capgemini-context-visual-xhnx728o`. No production behavior was
changed; any general remedy needs independent factual and coverage testing.
A subsequent diagnostic of that same focused finding observed the independent
full-page reader explicitly retaining the personalization conditions. Visual
admission verified the candidate on the first attempt (five calls, $0.006458).
Its canonical statement and qualifiers still focused on the chart, but its
page-42 `source_truth_notes_by_page` did include the adjacent condition;
`canonical_fact_text` serializes the complete fact and verified grounding
includes the canonical fact map. This differs from the preceding sample,
where even the source notes omitted that context, and shows stochastic
retention rather than a deterministic deletion at this boundary. The reader
observation alone is not independently authoritative and the isolated fact
must not be attached to a different retained report. Artifact:
`C:\vd868c\capgemini-context-visual-jzwhkr8u`. No production change or
generalized quality claim follows from this single comparison.
An in-memory diagnostic then supplied the independently read page observations
to the existing correction call as an explicitly untrusted hint, leaving the
original image and subsequent independent verification unchanged. The reader
captured all three personalization conditions, but the admitted fact omitted
them from both proposition and source notes (five calls, $0.006037). The
admitted wording also suggested privacy concerns may influence retailer
choice, whereas the source chart reports separate agreement measures; that
interpretation requires further independent scrutiny. The altered correction
prompt was experimental only, with response caching disabled and rendered
SHA-256 `74b3cddcc37b656d176c234dc9019567a913a3a9cba4e141fe1c8eef99ed1a00`;
its ordinary bundle identity does not describe the experimental prompt.
Artifact: `C:\vd868c\capgemini-context-visual-0ykchpv9`. One sample does
not establish comparative reliability, and this result does not justify a
production handoff or a claim that causal wording is source-verified.
A separate downstream component experiment combined eight independently
admitted Capgemini facts with the separately visually verified page-42
personalization proposition, checking common source identity and canonical
fact validation before planning. The combined set was manually assembled for
the experiment, not promoted or generated by the production discovery path.
The verified editorial plan required both privacy fact IDs and the writer
bound both to one insight, preserving the conditions and stating that the
survey responses do not establish causation (three plan/writer calls,
$0.026884). Separate grounding marked all 24 insight fields entailed (one
call, $0.010755), but independent insight-only editorial review failed eight
fields, predominantly weak implications (one call, $0.012228). Artifacts:
`C:\vd868c\capgemini-multifact-plan-writer-d_e62ybg`,
`C:\vd868c\capgemini-multifact-grounding-ug_3ynv3`, and
`C:\vd868c\activate-intact-review-rc4gpr8z`. This shows that the existing
downstream structures can carry both facts in one component sample, not that
automatic discovery finds them, editorial quality is acceptable, or a full
report passes. The synthetic authority snapshot was used only for the isolated
review and grounding; no canonical artifact or publication was modified.
A focused provisional-discovery experiment asked for separately meaningful
prose and figure propositions from original physical page 42. The altered
in-memory prompt returned six findings but did not nominate the missing
personalization condition (one call, $0.001123; rendered prompt SHA-256
`a0e8c93260c000df1d2fe6ef4afda2665846c5bf9733f4683e5ff420b04e1bcd`).
Existing full-page independent visual admission verified all six (four first
attempt, two after retry; 38 calls, $0.036525); none retained the condition in
its verified fact. One admitted statement called October 2025 the survey date,
while another explicitly said the source citation did not establish fieldwork
timing. The inspected page's source line supplies October 2025 but does not
itself identify survey fieldwork dates, so the former wording is not
established by that page alone. A subsequent visual inspection of physical
page 64 confirmed that the report's methodology says the 12,000-consumer
survey was conducted in October 2025 across 12 countries. That supports the
date at report level, but page 64 was not among the first candidate's inspected
or bound pages; the admission therefore lacked that source lineage. Do not
automatically attach a methodology page without source-identity and semantic
binding checks.
Artifacts: `C:\vd868c\capgemini-findings-split-mlv3slwl` and
`C:\vd868c\capgemini-context-visual-mekq6i8f`. This one-page component
experiment increased calls without recovering the missing proposition, and
revealed an incomplete temporal-evidence binding. Do not ship the experimental
prompt, promote these facts, or treat admission as independent source audit.
A follow-up supplied the same provisional 65% finding together with physical
pages 42 and 64 as manually selected candidate locators. The existing
full-page visual path admitted it on the first attempt, binding both pages and
separate source notes: page 42 for the chart, page 64 for survey timing,
population and geography (six calls, $0.007577). The resulting fact is retained
at `C:\vd868c\capgemini-context-visual-1ba0dhdm`; it was not promoted. This
demonstrates that the existing visual contract can represent this multi-page
binding, not that production automatically selects the methodology page or
that every source reference is relevant. Independent source inspection and
the verified-page limitation still apply.
Tracing the production recovery path with the retained page-42 candidate and
the hash-qualified PDF showed that `recovery_candidates_for_claim` returned
no pages: it stops when the original page appears sufficiently relevant, so
it does not propose a second page needed only for a methodological qualifier.
Recovery is additionally opt-in and gated by the report-level replacement
policy. In one two-page control, offering the methodology page with a related
omnichannel survey finding resulted in both pages being bound after retry
(`C:\vd868c\capgemini-context-visual-gsl1710w`, eight calls, $0.011936);
because the report frames that finding as survey-related, this was not a clean
irrelevance test. A second control offered the same finding with a contents
page: the verifier inspected pages 2 and 42 but bound only page 42, first pass
(`C:\vd868c\capgemini-context-visual-mbbgkt4u`, six calls, $0.006197).
Together with the positive methodology case this supports investigating a
bounded supplemental-locator path, but these few manual component cases do
not establish automatic selection, generalization, or safe production use.
Replaying the same ten Activate candidates under the v5 comparison-recovery
policy returned seven verified facts and three quarantines (four verified on
the first attempt, three after retry; two unresolved and one failed visual
verification). It used 71 provider calls, 680,688 input and 143,543 output
tokens, estimated $0.139837, versus 52 calls and $0.095272 in the earlier
six-admission sample. This is not a clean improvement: growth, sports-fan and
e-commerce candidates were newly admitted, while the video-audience and AR
panel candidates previously admitted were quarantined. During the run the
growth candidate's first comparison was unresolved on a percentage base, and
the second comparison supported a narrower statement that expressly retained
the unspecified denominator. The original physical page 119 was independently
inspected and supports the admitted grocery position and first-hand-experience
qualification. The earlier admitted page-15 mapping and the clearly bounded
page-47 AR mapping remain source-supported examples of model-dependent loss;
do not equate admission count with factual coverage or attribute every change
to the retry implementation. This is a fixed-candidate component replay, not
fresh ingestion, complete editorial generation or publication readiness.
A fixed-input follow-up used the same six facts and exact verified plan but
added an in-memory instruction requesting a specific decision tradeoff and a
distinct follow-up without unsupported premises. The writer retained all six
candidate identities (one call, $0.009565). An independent insight-only review
failed five leaves (one call, $0.010245): the video-audience implication,
smart-speaker implication and action, AR implication, and publisher-platform
implication. The baseline review failed four different leaves. These are one
stochastic sample each, not a causal reliability estimate, but they do not
justify shipping the additional instruction. Its actual rendered-content hash
was retained separately because the isolated modified bundle's ordinary audit
identity still recorded the base prompt. The experiment makes no final-report
or grounding claim and the production prompt is unchanged.
An isolated production validation-and-repair replay at `143ee37f`, using the
original `99a1162c` Activate artifact hash
`9c2aa459a57ffb26694fe9e0ab14368623b605f53e9b472f9ad72886da6120af`
and the same canonical source authority, failed its one explicitly allowed
repair attempt. Fresh baseline validation reported 28 issues. The candidate
fixed the summary's omitted 10+ hours Super Fan definition and its retained
claim package reported zero unsupported or unresolved factual claims, but
independent editorial review rejected both multitasking insight leaves as an
overextended cross-format implication and generic action. The candidate was
rolled back; final validation remains failed. The relevant original physical
page 9 shows a combined activity measure and multitasking framing, but does
not itself establish a cross-format planning requirement. This replay used 52
provider calls, 1,568,897 input and 146,810 output tokens, and an estimated
$0.198740; it did not perform ingestion, rendering or a publication write.
The result supports neither first-repair nor end-to-end acceptance.
A separate single reviewer call on that same candidate and authority again
failed the same two multitasking leaves for the same substantive reasons.
It used the same prompt-content hash and 179,631 input tokens as the original
candidate review; this is a limited consistency check, not proof of stable
review across a cohort. The repeat used 12,361 output tokens and cost an
estimated $0.024144; no candidate was promoted by the check.
An additional isolated experiment gave the existing scoped repair generator
the two rejected multitasking leaves and the actual reviewer feedback. It
produced a pair distinguishing the aggregate from a format-level demand
estimate and recommending format-specific evidence for an investment review.
One independent editorial review passed the experimental candidate, and a
separate targeted canonical-fact grounding call entailed both changed leaves.
The verified facts, target factual text, metric, evidence IDs, source identity,
pages and spans, and all other insights were unchanged; dependent projections
were rebuilt. The repair, review and targeted grounding calls cost $0.001780,
$0.023151 and $0.001496 respectively. This was a manually scoped second
experiment on an unpromoted candidate, not an autonomous first-repair success,
full grounding, publication-readiness decision, or end-to-end report. It shows
that a source-grounded editorial rewrite is possible but does not yet explain
why first-pass or first-repair generation misses it.

A reconstructed writer-only Activate experiment tested clarifying the shared
editorial constitution to distinguish source assertions from defensible analyst
interpretation. Against the retained authority and plan, the changed prompt
produced four insights, omitting two plan-optional findings, versus six in the
earlier intact-context sample. Its writer call used 58,199 input and 8,422
output tokens and cost an estimated $0.010031. A separate independent review
failed closed on unknown or duplicate item IDs; that review used 178,376 input
and 16,807 output tokens and cost an estimated $0.026003. This component test
did not exercise production review recovery, so it establishes neither a final
review verdict nor an end-to-end outcome. The single stochastic comparison
does not establish causality or a safe quality improvement; the experimental
prompt edit was reverted. First-pass coverage and autonomous first-repair
acceptance remain open.

A subsequent retained-input component replay exercised the existing bounded
public-review recovery service. Before correction, one run exhausted three
provider calls ($0.053152); an instrumented repeat also exhausted three calls
($0.052305). The latter's primary response mixed collective and single-target
repair fields; recovery then produced incompatible report-dimension
classifications. The recovery prompts had independently forbidden collective
repairs and omitted the original obligation-review contract, despite the
primary reviewer permitting collective nominations. Both recovery modes now
receive the original independent reviewer instructions, and the primary
prompt clarifies report-level editorial-only classification. Validators and
evidence checks are unchanged. On the same retained candidate, a fresh review
was contract-valid on its primary call ($0.024269) but failed editorial
quality for three insight fields. To exercise recovery rather than rely on
that stochastic primary response, a controlled replay injected the observed
mixed-target error into that real review: one provider repair ($0.021336)
returned a contract-valid review while retaining the editorial failure. This
is component evidence only, not a production first-repair or report pass;
the initial generated candidate still needs better analysis.
Another isolated writer experiment supplied the same retained Activate source
evidence but scoped the writer's selection to the multitasking candidate and
its one feasible planned theme. It returned one candidate at an estimated
$0.004862. In a separate independent review of the complete six-insight
context with that candidate substituted, the source claim and action passed,
but its implication failed as a descriptive restatement; the report also
failed overall. That review cost an estimated $0.025999. This single sample
does not establish that per-insight generation improves first-pass quality,
and neither the experimental output nor a changed writer architecture was
promoted. It did not perform the full publication or grounding workflow.
A second one-candidate experiment temporarily replaced the writer's
decision-relevance sentence with an instruction to explain a defensible
decision tradeoff or constrained inference. The candidate cost $0.005043;
the full-context independent review cost $0.024719. Its multitasking leaves
passed individually, but the report failed analytical depth and nominated the
multitasking implication and six other leaves for improvement. The prompt
experiment was reverted: a single item-level pass does not establish a
report-quality improvement or justify changing the production prompt.
An isolated concise-writer prototype was then compared on retained canonical
Activate and Capgemini inputs without changing production. It used the same
Luna policy and candidate/evidence authority, but a shorter experimental
prompt (hash `7976e544c45f998ec39f78ab6e4ef65f981d21eea42df1803dad1289bcd48e00`).
On Activate it selected six insights twice: independent editorial review failed
one leaf in the first sample and passed the second; the earlier current-prompt
sample failed six leaves. The second sample's 18 insight checks initially
all passed canonical grounding ($0.010684), but a repeat after candidate and
span restoration found one not-established creator-view denominator claim
($0.017635, including structured-output recovery). The exact insight batch and
canonical fact-map hashes were identical across those two grounding calls;
the difference cannot be attributed to restoration. The retained physical
page 53 image labels views as percent of total without explicitly specifying
the narrower denominator asserted by the disputed wording.

On Capgemini both current and prototype samples selected seven insights; the
prototype combined three explicitly bound facts in the AI-assistant insight.
Independent review assessed all six essential obligations covered in both,
but failed eight current-sample leaves versus two prototype-sample leaves;
both reports failed overall. After the normal candidate restoration and
canonical span binder, focused insight grounding returned zero unsupported
items of 21 for the current sample ($0.008613), versus one not-established
item of 21 for the prototype ($0.018677, including recovery): the latter
introduced a possible personalization-value premise not established by its
bound fact. The corresponding editorial reviewer had passed that leaf.
Independent inspection of the hash-matched original PDF's physical page 42
also found a qualitative statement that consumers appreciate personalization
when it is respectful, secure and optional. That contextual statement is not
in the bound canonical fact; it does not by itself establish what the trial's
unqualified "value" means. The finding is a potential evidence-coverage gap,
not proof that the original page lacks any positive personalization context.
The retained discovery findings also include a separate broader-technology
shopping-stress measure on the same page, but it was not among the ten admitted
verified facts. Neither that measure nor the page narrative was silently
promoted to support the trial's personalization claim. The exact upstream
selection reason and whether either merits separate visual admission remain
unresolved. The retained candidate-generation output shows the selected
privacy candidate combined only `hyperpersonalization-privacy-worry` and
`switch-better-data-protection`; its evidence did not include the positive
page narrative. The discovery findings separately contained
`chapter-04-shopping-stress-privacy`, covering 65% on shopping technology
generally alongside 69% on privacy, but that finding was not selected as an
admitted candidate. This identifies the observed handoff without proving that
the omitted material was required or that a different selection would pass.
Reconstructing the current provisional findings-context selection from the
retained DocMaps and hash-matched PDFs exposed an early-page allocation bias:
the 12-page budget was exhausted by physical pages 2–13 for Capgemini and
3–14 for Activate before later sections were supplied as page excerpts. This
does not establish what file search retrieved during the original runs. A
bounded change preserves the original 12-page/32,000-character selection and
extends the overall limit to 24 pages and 64,000 characters, interleaved by
section and using the existing text-matching rank only for retrieval ordering.
Unmatched page hints
remain eligible; all selected text is provisional, not factual authority.

In isolated existing-prompt replays without file search, the retained old page
contexts produced five provisional findings for Capgemini and seven for
Activate; the expanded contexts produced nine and eleven respectively, with
page-42 and page-53 findings. The source-page inputs retained their original
first twelve pages, but the model did not reproduce every earlier finding.
These single samples do not establish improved final coverage or safe fact
admission. Respective old/new provider costs were $0.002213/$0.002851 for
Capgemini and $0.001828/$0.002609 for Activate. Further full-pipeline and
independent visual/factual verification remain necessary.
The expanded Activate replay's page-53 provisional claim exposed a separate
visual-authority risk: one initial evaluation admitted a fact explicitly
placing the view-share denominator inside the top-creator cohort, although
the page labels views as "% total" without defining that narrower base. A
repeat produced a differently worded fact, and the diagnostic independent
source reading did not explicitly record denominator uncertainty. A trial
source-reader instruction asks the LLM to distinguish a counted subgroup from
an unspecified percentage base; it does not add a deterministic factual
judgment. On the same provisional claim, one of three fresh trials admitted a
fact explicitly noting that the view base was unspecified; another admitted a
fact referring to "charted views" without an explicit base qualification and
with potentially ambiguous cohort framing; the third quarantined an
over-specific result as unresolved. A Capgemini qualitative control remained
admitted, while a separate known wrong-chart-mapping control was quarantined.
These are limited stochastic canaries, not proof of zero false admissions or
full five-report acceptance. The initial two Activate evaluations cost
$0.008857 and $0.010317; the three trial evaluations cost $0.011426,
$0.009571 and $0.010095. The Capgemini and wrong-chart controls cost
$0.006659 and $0.019753 respectively. Visual admission policy advances from
`blind-visual-source-comparison-v3` to `blind-visual-source-comparison-v4` so
new processing does not reuse older-policy checkpoints; existing approvals
and historical packages are not rewritten.
The verifier instruction was subsequently clarified as well: a nested-cohort
split is accepted only when the base for that measure is source-established;
one measure's cohort must not be used to infer another measure's base. Three
additional evaluations of the same Activate candidate yielded two admitted
facts and one unresolved quarantine. One admitted fact explicitly recorded the
unspecified view denominator; the other described charted views and stated
that the page did not establish them as all platform views. A further Capgemini
qualitative control was admitted. These four evaluations cost $0.009779,
$0.010411, $0.009474 and $0.007630 respectively. They are narrow model
samples, not a guarantee of visual factuality or generalization.
An isolated visual-authority experiment used the hash-matched Capgemini PDF
and a manually supplied page-42 candidate for the conditional appreciation
statement. Across four fresh evaluations of the same candidate, three were
admitted and one was quarantined as source-comparison unresolved; each used
five provider calls, costing $0.006615, $0.005965, $0.006888 and $0.005749.
In two instrumented runs, the independent reader retained the relevant
conditions and the comparator supported the corrected fact. This demonstrates
that the existing route can verify the context, not that admission is reliable
or that production automatically discovers it. Nothing was added to the report.

Inspection of findings recovery also exposed an unrelated source-independent
instruction to write a fixed M&A deal-count value in the normal-mode targeted
fallback. It was removed, and the findings processing version advanced from
`report_generation_checkpoint_v4` to `report_generation_checkpoint_v5` so
new processing cannot reuse an older findings family produced under that
instruction. Existing approval identities and historical artifacts are not
changed. A real fallback-boundary regression failed before the change and
passes afterward; the verified visual-discovery branch used a different
fallback instruction. There is no evidence this instruction caused the
Capgemini or Activate failures above.
These are small stochastic component samples, not causal proof or full
pipeline, PDF-wide, readiness, or publication results. The prototype was
removed rather than promoted; independently grounded factual fidelity and
reliable report-level editorial quality remain required.
Prototype writer calls cost $0.009944 and $0.004448 for the two Activate
samples and $0.007950 for Capgemini; their independent reviews cost
$0.025331, $0.024840 and $0.016330 respectively. The same-input Capgemini
current-prompt writer cost $0.009754 and its review cost $0.034396 across
primary and recovery calls. These estimates include reported provider-side
cached tokens and exclude any unmeasured overhead.

The fresh `9a103ed6` Activate run (`C:/v52/fr-y1hban87/cohort_result.json`)
completed ingestion, visual authority, analysis, rendering and the production
readiness job without a WordPress write. Seven of eight candidates were
admitted; one was quarantined. Its first repair candidate failed editorial
review; the second passed validation and was promoted into immutable generation
`fb018c576e395969168e0a15ede3eca7e7a989981732451525d410f8c8932391`.
The generation-bound readiness decision passes and its retained-claim package
has zero unsupported and zero unresolved factual claims. The original cohort
summary incorrectly reports validation/readiness failure and one unsupported
claim: its reader fetched the pre-repair legacy packs and treated the immutable
publication manifest as the readiness decision. The canary now verifies the
publication package and reads its bound generation, failing closed on a
corrupt or missing referenced generation; the corrected readers reproduce the
passing outcome on these retained artifacts. This does not meet the requested
first-repair success criterion. The run used 557 provider calls, eight file
searches, 3,934,982 input and 583,488 output tokens, an estimated $0.648527,
and 3,737.690 seconds; it recorded two repair attempts and 11 structured-output
repair calls. Independent final-HTML/source inspection and Capgemini validation
remain required, and the stale cohort result itself is not rewritten. Source
inspection also found the public title was the cover date, not the report
title: date-shaped cover text had been given explicit-title authority and
bypassed the existing visual identity resolver. Leading date-only cover lines now
trigger that resolver and cannot be authoritative titles; regression tests
exercise the handoff, but a fresh provider-backed report is still needed to
verify the generated title. Public abstention notices no longer expose internal
reason codes or assert an unsupported cause for missing sections.
The same retained run exposes a separate publication handoff defect: its
frozen HTML is named by content hash, while the publisher derives the card
manifest location from that filename; the expected manifest is absent and the
actual one remains beside the mutable source HTML. Focused local regressions
also reproduce that the v2 checksum does not bind the preview, card manifest,
or cover bytes. This is not a WordPress publication test and no write was
attempted. A version 3 package binds assets to new approvals and
passes the verified hashes to the publication generator, which snapshots the
approved bytes before upload. Focused fake-WordPress checks cover the
production orchestrator and reject asset tampering; historical v2 approval
identities remain unchanged. Broader release and live-run verification remain
outstanding. Independent review identified that missing assets could stop
package creation before durable readiness diagnostics, and media preparation
could re-encode an image after approval. The correction creates a
checksum-bound, explicitly non-publishable diagnostic for asset failures and
freezes the media-prepared upload bytes before approval. Focused fake-boundary
tests cover missing assets and an oversized image; broader verification and
the fresh report runs remain outstanding. Diagnosed missing images, missing
card manifests and cover-hash mismatches retain a bounded issue code and
bundle-relative asset path; malformed asset metadata retains a generic code.
The focused package, queue, canary, publication and HTML suite passed 149
tests locally. This is not a live publication or report-quality acceptance run.
Hosted CI for `490ea2cd` found that treating a later conference date as an
ambiguous cover also suppressed an otherwise explicit source title. The
condition is now limited to a leading date, and the previously failing
grounding identity test and the Activate date regression both pass locally.
The release-evidence job failed because the test job failed; neither gate was
relaxed. Fresh hosted CI is still required for this correction.
Inspection of the first repair shows that its evidence-bound rewrites for two
implications remained generic. The initial reviewer did not nominate a third,
unchanged action that the subsequent reviewer found generic; the first repair's
scope correctly excluded that action. The exact rendered repair request was
not found in retained artifacts, so a missing-instruction or handoff root cause
is not established. The later repair passed after receiving more specific
feedback and wider scope, but model variability prevents attributing that
success to the feedback alone.
The review user prompt separately said all report-level repairs require a
single affected item, while its collective-repair contract requires that field
to be empty. The user prompt now scopes the single-item instruction to
single-target repairs, matching the existing system prompt and validator; the
retained diagnostics do not establish that this wording caused the particular
failed model response. Provider-backed reliability remains unverified.
An isolated replay of the older retained case did not reproduce its historical
failure and performed no repair, so it does not establish repair improvement.

The verified first-pass prompt contained conflicting guidance: `now_what` was
called an implication in the obligations paragraph, but a specific decision
or follow-up elsewhere. The obligations wording now matches the latter; a
rendered-prompt regression covers the conflict. This is a contract correction,
not proof of a live editorial improvement. E18 remains **Active/PARTIAL** and
the Activate and Capgemini end-to-end acceptance criteria remain unmet.

The current Activate follow-up corrects a verified grounding batch context
handoff and refines existing editorial instructions; it does not establish live
first-pass or first-repair success. The retained baseline and limits are in the
[Step 2 evidence](../quality/verified-claims-step2-visual-shadow-20261018.md#activate-grounding-context-and-editorial-handoff-follow-up).

The retained Activate attempt also exposed duplicate final diagnostics: after
rollback, the same reused editorial review was appended to itself. Exact
duplicate issues are now retained once without clearing the failure or merging
distinct findings. This corrects reporting only; the first repair still failed
independent editorial review, and the original request was not retained well
enough to establish why its reviewer omitted two later-nominated creator fields.

On 2026-11-17, a bounded production-path review of the retained Activate
artifacts rebuilt and checked the checkpoint's canonical source identity,
verified-fact digest and evidence packs. Both creator-view item IDs were in
the reconstructed request; no compaction was applied to that call. The review
nominated both creator leaves as well as the other shallow interpretations:
one call, 120,195 input and 11,726 output tokens, $0.017666 and 83.52 seconds.
The original rendered request was not retained, so this is a current stage
replay, not proof of the original omission's cause. An earlier exploratory
review used discovery rather than canonical limitation packs (three calls,
361,171 input and 25,885 output tokens, $0.049060, 192.52 seconds) and is not
an exact comparison. Neither call repaired or published the report. The frozen
repair benchmark now reconstructs and checks verified authority from the pinned
source identity, preserves canonical and discovery packs separately, and
passes that authority through validation and regeneration. It also accepts
bounded stable-item paths in scorecard manifests. Provider-free preflight on the
retained Activate checkpoint matched all 10 canonical facts and both packs;
this does not establish a successful live repair or editorial acceptance.

A 2026-11-17 retained-stage replay at `e09190de` used those canonical packs and
the original failed validation, with one repair attempt and isolated output.
The model saw the three checked unchanged sibling recommendations in each of
the four repair calls; no compaction was applied to those requests. Candidate
editorial review passed and candidate validation reported pass with warnings,
but promotion failed closed with `retained_claim_candidate_package_not_ready`:
one evidence-bound MarketLense recommendation was `not_established` by
grounding, recorded as informational in the validation report, and unresolved
in the retained-claim package. The candidate was rolled back; no publication
or end-to-end acceptance occurred. The replay recorded 28 calls, 859,941 input
tokens, 92,219 output tokens, 61,491 cached input tokens, $0.126572 and 569.7
seconds. A preceding isolated harness attempt made one additional provider call
but failed accounting because its publisher attribution was missing; its
tokens and cost were not retained and are not included in those totals.

The next correction aligns verified-mode grounding issue severity with the
existing retained-claim disposition for identity-bound factual candidates.
An LLM verdict that leaves a retained claim unresolved or unsupported now
reaches the existing scoped repair planner as an error; an explicitly
non-fatal editorial interpretation remains informational. A targeted test
reproduced the prior mismatch and verifies expert-comment repair routing;
grounding, retained-claim and regeneration regression suites passed 498 tests.
That provider-free boundary result did not establish a successful Activate
repair or end-to-end acceptance; E18 remained Active/PARTIAL and publication
remained blocked.

The 2026-11-17 isolated retained Activate replay at `103f7dad` reconstructed
the checkpoint's 10-fact authority and ran fresh baseline validation followed
by one repair attempt. Baseline review failed with eight editorial errors;
the repaired candidate's factual validation passed with 0 unsupported and 0
unresolved retained claims, but independent editorial review failed closed and
the candidate was rolled back. Its terminal diagnostic was
`public_editorial_quality_review_invalid_json`: the primary and regeneration
responses cited an obligation alternative (`verified-fact:f03`) not bound to
their named supporting items; the intermediate model-repair response failed a
different report-target contract. The plan lists `f03` and
`high-attention-video-users-share` as alternatives, while the retained insight
binds the latter. The existing reviewer prompt already requires citing only
facts bound to named insights. The prior disputed recommendation was judged
entailed in this run, so it did not exercise the earlier unresolved-verdict
path live. This stage-only replay used no PDF page inputs, did not generate
or publish final HTML, and cannot establish end-to-end or editorial acceptance.
It recorded 45 provider events, 1,391,838 input tokens (154,860 cached) and
160,589 output tokens, estimated $0.205545, and 738.97 seconds (including
baseline validation).
A separate stopped attempt used the report slug as report ID and incurred five
grounding events, 85,443 input and 19,258 output tokens, estimated $0.017592;
its results are excluded. No raw model response was retained to establish why
the model repeated the unbound citation. E18 remains Active/PARTIAL.

Follow-up diagnosis found two recovery-handoff gaps in that failure sequence:
the validator reported the unbound alternative but omitted the evidence IDs
actually bound to the named supporting insights, and regeneration discarded the
original binding error after the model-repair response failed on a different
report-target contract. Recovery now receives those bounded identifiers and,
for this editorial-review mismatch, both the original and latest errors. The
reviewer still makes the semantic decision and every recovered response must
pass the unchanged source-binding and repair-target checks. Focused synthetic
regressions reproduced both handoff gaps; they do not prove these gaps caused
the live model's responses or establish successful live editorial acceptance.

An isolated review-stage replay of the same retained candidate at `bcce0e86`
reconstructed the same 10-fact authority. The independent editorial review
returned no issues after one structured-output repair, using two provider calls,
243,845 input tokens (120,281 cached), 19,206 output tokens, estimated
$0.023163, and 132.13 seconds. The initial raw review response and its precise
validation failure were not retained, so this does not prove the prior `f03`
mismatch recurred or that either handoff correction caused recovery. This was
not a new transactional repair, PDF-page inspection, HTML generation or
publication-readiness run; the earlier candidate rollback remains unchanged.
E18 remains Active/PARTIAL.

At `525a20e6`, a fresh retained-authority Activate replay again ran the
baseline and one transactional repair. Baseline review flagged four repetitive
implications; factual candidate validation found zero unsupported and zero
unresolved claims, but independent review then flagged two unchanged YouTube
implication/action fields that the baseline had not identified. The first
candidate was rolled back, so first-repair acceptance failed. Both fields and
their two evidence bindings were present in a reconstructed baseline semantic
review projection; the original rendered request was not retained, and the
changed surrounding report prevents an identical-input verdict comparison.
The replay used 43 provider events, 1,422,234 input tokens (136,970 cached),
160,258 output tokens, an estimated $0.210024, and 834.59 seconds. It did not
produce HTML or publish. The separately observed public-item inventory omitted
secondary insight evidence IDs even though semantic review received them; the
inventory now reuses the existing complete binding projection. This reporting
fix is not evidence that the review omission or first-repair failure is fixed.

The separate fresh Capgemini run at `525a20e6` promoted candidate 1 and
recorded validation/readiness pass without a WordPress write. The runner's
three automatic repair actions are not three candidate attempts. It recorded
202 provider calls, 2,364,610 input and 381,268 output tokens, nine file-search
calls, an estimated $0.440776 and 2,256.14 seconds. An independent review of
the ten principal findings found their cited PDF-page figures consistent, but
found a malformed cover-derived title, repetitive expert copy, and misleading
period/region summaries; automated readiness is not an editorial acceptance.
The source's 2024 personalization month is itself inconsistent between the
chart legend and source note and must not be silently resolved. Initial
grounding also rejected a MarketLense-authored recommendation on authorship
grounds despite identifying it as a compatible recommendation. The retained
claim batch omitted public-copy classification/context hints available to the
separate public-item batch. A proposed exact-ID/text/evidence-matched handoff
was not retained: per-claim result reuse does not compare the current rendered
context, so later context changes could reuse an incompatible verdict. The
rendered prompt was not retained, and the omission is not established as the
cause of the model verdict. Mixed-precision period formatting no
longer discards the month from the observed metadata, but this does not infer
or establish the survey period. The title and editorial-quality issues remain
open pending fresh acceptance. A narrow suspected-interleaving cover pattern
now routes through the existing visual identity resolver instead of promoting
the suspect extracted cover text as authoritative; a provider-backed replay
is still needed to establish the result on the actual cover.

The fresh Activate run at the same `525a20e6` admitted ten verified facts but
failed validation after three rolled-back candidates; no HTML or WordPress
write was produced. It recorded 616 provider calls, 3,926,124 input and
675,219 output tokens, nine file-search calls, $0.723244 estimated cost and
5,278.437 seconds. Its first candidate passed mutation scope and evidence
lineage checks but failed grounding and independent editorial review. The
initial audio claim attributed the chart solely to the research study; the
original physical PDF page 17 credits both Activate analysis and the study,
so that attribution is not established by the cited page. The initial review
also identified broad repetition of findings as implications; subsequent
review continued to identify generic and repetitive leaves after repair.
The retained evidence does not establish a deterministic cause for those
semantic judgments. The previously described context/cache gap remains open;
neither new validator nor extra retry was added. First-pass and first-repair
acceptance remain unmet, and the post-fix two-report acceptance remains open.

In a fresh isolated Capgemini run on `f5bab376`, the existing visual identity
resolver read the original cover and selected “What matters to today’s consumer
2026: How AI is transforming value perception”; the suspect interleaved
extraction was not promoted as explicit source title. This establishes the
title-stage result, not overall report acceptance. Initial validation found one
unresolved recommendation and editorial weaknesses. Candidate 1 rolled back
after grounding flagged an item-level denominator in the unchanged summary
and TLDR; the same text was present before repair, and the original rendered
baseline batch was not retained. Candidate 2 rolled back with the same
grounding failures and a limitation omission; candidate 3 rolled back on
editorial depth and redundancy. The run terminated `validation_failed` with
no final HTML or WordPress write: 181 provider calls, 2,511,833 input and
388,928 output tokens, $0.444131 and 2,424.125 seconds. Both first-repair and
end-to-end acceptance remain unmet. No conclusion about the factual support
of the denominator is inferred from the fact that the earlier pass missed it.

Follow-up source inspection of physical PDF page 15 confirms the 80%, 70%,
and 64% chart labels and the overall October 2025 sample of 12,000. The
canonical fact explicitly states that item-level denominators are not
separately stated, however, so a claim that makes 12,000 each item's exact
denominator remains more specific than that authority. The repair-time
rejection is defensible; the different earlier verdict is not evidence that
the more specific claim should be accepted. The semantic-context cache gap
and the cause of the differing verdicts remain separate questions.

In the retained Capgemini candidate, a newly detected denominator failure
applied to unchanged promoted summary copy, but the next repair plan was
built only from the promoted validation report; rejected-candidate memory
retained fingerprints without the diagnostic. The verified-mode repair loop
now passes such findings to its existing planner only after candidate and
scope checks succeed and exact claim, source-fact and evidence provenance
remain unchanged. It does not promote a rejected candidate. A provider-free
check against the retained artifacts routes both affected summary paths into
one target while retaining the validator explanations. This addresses the
subsequent-repair handoff, not the initial inconsistent verdict or the
first-repair acceptance gate; live improvement remains unproven.

The companion fresh Activate run on `f5bab376` terminated before final
editorial artifacts with `artifact_structured_output_invalid` in
`theme_coverage`; the retained inner error class was
`artifact_final_insight_coverage_invalid` after structured recovery attempt 2.
The exact rejected response and specific coverage-contract condition were not
retained, so a more specific cause is not established. It made 461 provider
calls with 1,563,558 input and 298,102 output tokens, cost an estimated
$0.322663 and ran for 3,422.078 seconds. No final HTML or WordPress write was
produced, and no first automatic editorial repair was reached. Both fresh
same-producer runs therefore failed acceptance. The implementation remains
PARTIAL despite the passing hosted tests and confirmed visual title resolution.

The follow-up diagnostic correction retains bounded per-attempt metadata and
distinguishes unauthorized supporting insight IDs from missing planned themes
in durable remediation records. Other coverage-contract failures remain
unclassified, and no raw model response or source text is retained by this
change. This makes those two future failure modes diagnosable; it does not
identify or correct the missing cause of the earlier Activate failure.

On code commit `97947d66`, the exact retained-authority Activate first-repair
replay failed: factual validation retained zero unsupported and zero
unresolved claims, and mutation scope and evidence lineage passed, but the
independent editorial review rejected five repetitive insight leaves that
were unchanged and not nominated by its baseline review. One repair was
attempted and rolled back. The replay used 53 recorded provider events,
1,298,812 input and 177,898 output tokens, and an estimated $0.205922; its
baseline and repair stages took 227.93 and 651.99 seconds respectively.
This does not demonstrate first-repair acceptance or establish the exact
reason the earlier review omitted those weaknesses.
All five affected item IDs appeared once in both retained 48-item review
inventories, and their individual insight leaves were unchanged. Other
report context changed, and the exact rendered review requests were not
retained, so this does not isolate model variability from context effects.

A fresh isolated Activate run on the same code commit inadvertently omitted
the verified-facts architecture flag and therefore used the legacy path. It
is not a verified-mode acceptance run. It admitted the frozen PDF but failed
closed in report analysis with
`soft_copy_claim_provenance_coverage_invalid` (declared claim did not exactly
match public text). It recorded two unsupported and one unresolved retained
factual claims, 472 provider calls, 1,539,239 input and 327,614 output tokens,
an estimated $0.338292 and 3,408.8 seconds. It produced no publication-ready
HTML or WordPress write. These counts are validation outcomes, not an
independent judgment that every rejected claim is factually wrong. Retained
run: `C:/ml-acceptance-97947d66-results/activate/frozen-reliability-wbsp35y3`.
The new failures require investigation; Capgemini has not yet been rerun on
this code, and E18 acceptance remains **PARTIAL**.

Independent inspection of the original Activate PDF, physical page 82,
confirmed that its sports-viewer definition includes viewing in a given week;
the legacy run's unresolved weekly-cohort claim is source-supported even
though its bound combined finding omitted that footnote. Two other negative
verdicts rejected current MarketLense-authored recommendations because the
source did not document MarketLense issuing them; their stated rationale
conflicts with the existing editorial-attribution policy. These findings do
not justify automatically accepting the claims or bypassing grounding, and
other editorial and factual issues remain. The exact provenance-mismatch
caller and claim were not captured. A separate verified-mode run is required.

The subsequent correctly configured verified-mode Activate run on
`97947d66` admitted the frozen source but failed during `insights_final`
structured-output recovery: all three responses parsed, and the terminal
inner class was `artifact_final_insight_coverage_invalid`. A bounded merged
diagnostic also recorded invalid insight ID
`news-audience-trust-and-subscription-signals`; it does not establish that
this ID caused the final attempt's coverage error. The admitted candidate
roster, final-insight request, and rejected responses were not retained, so
the record cannot establish whether that ID was invented or lost during a
handoff. Discovery findings alone cannot establish admission. The run used
465 provider calls, 1,221,122 input and 262,624 output tokens, an estimated $0.275806 and
3,237.282 seconds. No final HTML or WordPress write was produced. Retained
run: `C:/ml-acceptance-97947d66-results/activate-verified/frozen-reliability-2w9bbsg4`.
The requested first-repair and verified end-to-end gates remain **FAIL**.
The remediation projection now retains allowlisted error classes and bounded
invalid insight IDs per structured-output attempt. It does not retain raw
responses or retroactively recover the missing attempt identities from this run.

The final-insight coverage validator now supplies the existing bounded
`missing_planned_themes` category to each structured-output attempt. A
provider-free regression exercises the actual coverage validator through
remediation persistence and checks that source theme text is not retained.
This improves the next failure's diagnosis; it does not identify the missing
theme or establish the cause of the historical Activate failure. A separate
controlled legacy-grounding reproduction also showed that final materialization
can retain a supported verdict after surrounding evidence changes. Binding
the successful grounding context across reuse and finalization remains open;
no historical approvals were changed. First-repair and end-to-end acceptance
remain unproven.

Follow-up containment for verified-mode incremental reuse and finalization
rejects semantic results when the current artifact hash differs from the
validated candidate package. Isolated regressions change surrounding editorial
context without changing a claim or its evidence and verify that the old verdict
is no longer retained; an unchanged snapshot remains eligible. This is
deliberately conservative and can require revalidation after unrelated artifact
changes. It does not establish successful-call context identity for other
grounding inputs, recovery or split calls, and does not change existing
approvals. Full verified end-to-end and first-repair acceptance remain unproven.

A provider-free integration regression now exercises verified grounding,
transactional first-repair promotion and final claim materialization together:
after an artifact edit, an unchanged claim is grounded again and the validated
candidate is promoted. Its source facts, repair and model responses are test
fixtures, so it does not establish live-report quality or provider reliability.

An isolated Activate attempt on `933d4bde` stopped during report selection
without a terminal result or captured process-exit reason. Its model-usage
ledger contains no events, but its budget ledger records vector-store creation,
file upload and attachment; remote cleanup is unverified. The run did not
reach verified grounding or HTML and is not acceptance evidence. Its retained
state is under `C:/ml-verified-e2e-20261119-results/frozen-reliability-xdti1wbh`.
An isolated retry on `8977cd99` also exited with code 1 during report
selection without a traceback or terminal result; the cause is not established.
Its retained state is under
`C:/ml-verified-e2e-8977-results/frozen-reliability-1xz0ngup`.

PDF candidate extraction had used PyMuPDF concurrently from threads, which its
upstream documentation does not support. Candidate extraction now runs within
one thread per invocation; requested multi-worker ordering and image-only table
limits have focused regressions. An opt-in Activate source comparison checks
candidate identities across requested worker counts. This does not establish
process-wide PDF serialization or prove that threading caused either silent
live exit. The report pipeline and live repair acceptance remain unverified.
The pinned-PyMuPDF golden candidate gate passed all four signatures and
counts (28, 86, 20 and 3); three runtime warnings ranged from 25.3% to 32.3%
against its stored baseline while another extraction was running. These are
not an isolated before/after latency measurement.

The next isolated Activate verified-mode run at `25646a18` completed with a
typed `validation_failed` outcome, not publication readiness. It admitted 9
of 10 visual candidates, quarantined one, and made 575 recorded model calls
for an estimated $0.66889 over 4,296.351 seconds; there were no WordPress
writes. The original PDF's physical page 82 confirms the source's 18+ U.S.
sports-viewer boundary. The first summary candidate restored this boundary
but was rolled back after revalidation classified an unchanged MarketLense
recommendation as an unresolved factual claim. The retained verdict called it
non-fatal editorial advice but supplied prose such as "No timeframe asserted"
as an unknown protected claim value. A second candidate was rolled back on an
independent expert-comment distinctness verdict: its replacement repeated the
same audio and sports figures and synthesis already present in the comment.
The final report retained the
initial summary error; no final HTML or first-repair success was established.
The run and its two candidate audits are retained under
`C:/ml-verified-e2e-25646-results/frozen-reliability-_ogjyman`.

The grounding prompt now explicitly requests null for an unasserted dimension
and distinguishes current MarketLense-authored advice from a claim about the
source's recommendations. Actual unknown asserted dimensions, contradictions
and unsupported factual premises remain blocking. A prompt-contract regression
and semantic-disposition tests verify the handover and safeguards; a fresh
provider-backed replay is still required to establish whether this reduces
the observed false block or resolves the separate distinctness failure.

The expert-comment claim-repair handover now includes the current public
comment as editorial context in the existing scope payload, including earlier
accepted replacements in the same attempt. The prompt explicitly forbids using
this context as evidence. It does not add sibling text to the selected source
evidence or alter scope, provenance or promotion checks.
Targeted boundary tests cover unchanged sibling preservation and successive
repairs; they do not establish model behavior or live acceptance. The retained
Activate case passes reconstruction preflight against the correct target
checkout and hash-qualified source identity; its first provider-backed replay
is described below.

An isolated retained-case replay at `cc706f00` passed hash and authority
preflight, but the original age-boundary failure did not reproduce during
fresh baseline validation, so the benchmark performed no repair attempts.
Grounding passed; independent editorial review failed on repetitive audio and
AR implication/action pairs. Its report-level verdict did not nominate any
individual repair items, so the failure remained unlocalized and fail-closed.
The replay made 29 recorded model calls at an estimated $0.11659; its
configuration identity differs from the original run, and the result does
not prove first-repair success or establish a comparable success rate.

The public-review prompt previously said that only a single affected item
could request a report repair while separately instructing collective repair
nominations with that field empty. It now distinguishes those two existing
contracts; model-owned item selection and all nomination validation remain
unchanged. This removes a conflicting instruction, but a fresh replay is
required to establish whether the model localizes the observed failure.

A second isolated replay at `c7afc72c` revalidated the same retained
artifacts and passed without a repair because the collective distinctness
failure did not reproduce. It made 28 recorded model calls at an estimated
$0.07121. The original audio and AR implication/action pairs remained
unchanged, so this is an inconsistent editorial judgment, not evidence of a
successful repair. The review prompt now explicitly asks the model to assess
each implication/action pair for substantive repetition. No deterministic
semantic rule or additional validator was introduced; current tests establish
the prompt contract and preserved gates, not live review consistency.

With the pairwise instruction at `ac62ff62`, a third retained-case validation
identified three repetitive insight action leaves and returned evidence-bound
item-level repair nominations. The benchmark did not run repair because the
new localized fingerprints differed from the earlier collective fingerprint;
its exact-match policy was not weakened. The run made 27 model calls at an
estimated $0.06702. These results support the handover correction but do not
establish first-repair success or stable reviewer behavior.

A separate isolated production-loop continuation from that exact localized
verdict generated one scoped candidate: all three repeated-action failures
resolved and scope and evidence-lineage checks passed. It was rolled back
because the independent review newly required an uncertainty qualification
on an unchanged news-discovery finding. The review described the absence of
confidence intervals as source-stated, but physical PDF page 98 displays the
40% and 38% values without such a statement; the finding itself is descriptive
and does not claim statistical significance. The continuation made 29 model
calls at an estimated $0.11552. No first-candidate promotion occurred.
The review prompt now distinguishes descriptive source-reported differences
from statistical significance and prohibits attributing an omitted uncertainty
measure to the source; it still requires material uncertainty and assessment
of any stronger inference. Fresh model-backed validation remains necessary.

An isolated revalidation of that rolled-back candidate at `a0409521` did not
establish promotion: independent review flagged the original summary's missing
18+ boundary and a video metric's standalone public copy missing its seven-day
averaging qualification, confirmed on physical PDF page 10. The candidate was
not promoted or published. Its retained diagnostic is under
`C:/ml-activate-candidate-a040/tmp/candidate-validation-20261120/`;
its configuration identity differed from the original run. The generation
and scoped-repair instructions now explicitly preserve material methodology,
including averaging, in standalone metric copy. Focused tests cover the prompt
contract, not model compliance or a successful transactional repair. The
prompt fixture measured publishing-family 49,573 versus 48,827 tokens. The
user approved increasing the existing bounded allowance from 745 to 746 tokens;
the baseline and general gate thresholds remain unchanged. Fresh first-repair
and full-report acceptance remain open; no current-SHA Activate or Capgemini
readiness is claimed.

Fresh isolated Activate verification at `dcd480bc` ended `validation_failed`
after 4,010.01 seconds, 548 provider calls, eight file-search calls and an
estimated $0.595207; no WordPress write occurred. All ten visual candidates
were admitted. Initial independent review flagged insufficient analytical
depth and repetitive implications/actions across the generated insights, plus
a LinkedIn cohort definition missing the source's 4.5-hour boundary. The
first scoped candidate added the boundary and passed mutation-scope and evidence
lineage checks, but independent review found two newly repetitive insight
action/implication pairs; the transaction rolled back. Its grounding observation
on the news insight was informational, not a blocking error. A second candidate
targeted the LinkedIn claim with an alternative-evidence strategy but did not
resolve the original insight errors and also rolled back. No final HTML or
publication readiness was established. Retained workflow and candidate audits:
`C:/ml-activate-e2e-dcd480bc-results/frozen-reliability-nem1t7kf`. This is
current-SHA failure evidence, not a demonstrated improvement or an acceptance
pass. The earlier `25646a18` run cost $0.66889 over 4,296.351 seconds and had
575 provider calls, but the changed producer and model variability prevent
attributing the difference solely to code changes.

The rollback exposed a planner defect: after the only permitted strategy for
a collective insight wording failure was rejected, that hard target was omitted
while another family could still consume retries, although it could not repair
the unchanged insight leaf. The planner now stops and retains those exhausted
insight issues rather than executing that incomplete plan. It still permits a
multi-family repair when each blocking insight target has a viable strategy;
it does not promote partial candidates or loosen evidence and validation gates.
Focused regression tests reproduce the mixed exhausted/viable plan and cover
the viable multi-family case. A provider-free replay of the retained Activate
baseline and rejected-strategy keys matched its baseline hash and first-plan
paths: before the change it selected LinkedIn-only alternative evidence;
afterward it skips with 23 unmappable issues, including the exhausted insight
issues. This is a planner replay, not a new full workflow. The change avoids
futile later attempts; it does not
fix first-pass analytical quality or establish first-repair success. Those
remain open and require a fresh provider-backed validation.

Further inspection distinguishes two unresolved mechanisms. The initial
insight-generation prompt already requests non-repetitive commercial analysis;
the retained initial model output nevertheless contained generic implications,
so a deterministic missing-input cause has not been established. Atomic
insight repair serializes the full current insight, but its prompt does not
explicitly require the replacement to be distinct from the unchanged sibling,
whereas the independent reviewer assesses the pair. The exact rendered
historical request was not retained, so delivery of every contextual byte is
unproven. The retained hidden analysis checkpoint matches the audited baseline
artifact hash and first repair scope, but was written after the repair loop;
it does not prove an identical historical request.

An isolated component experiment used that checkpoint, matching configuration
and policy hashes and the original verified authority, to repair the retained
video-superuser implication with an explicit paired-distinctness instruction.
The generated candidate passed existing source-lineage and mutation-scope
checks, but the existing independent LLM editorial reviewer still identified
the unchanged action as repeating the new implication. This one sample does
not establish a general success rate; the experimental instruction was removed
because it did not fix the observed case. The generation and review made one
provider operation each, with 40,037/840 and 120,141/15,144 input/output tokens,
respectively, costing an estimated $0.024010 combined. No candidate was
promoted and no publication write occurred. Retained candidate and review:
`C:/ml-activate-replay-scratch/run-2_v4p25q` and
`C:/ml-activate-replay-scratch/review-3w65g828`. This was a component experiment,
not an end-to-end or first-repair acceptance run; current full-report readiness
and the cause of the generic first-pass output remain unresolved.

The regeneration loop now permits one private continuation of an evaluated,
verified-authority candidate whose only blocking failures are editorial. It
does not reuse the promoted claim-validation package for that draft; the final
candidate must pass both per-attempt checks and lineage/scope checks against
the original authority and the combined original and newly reviewed plans.
New insight leaves require explicit evidence-bound collective nominations from
the draft review; other newly targeted paths remain ineligible.
Removal, rebinding, identity overrides,
and unverified candidate snapshots are not admitted to this continuation.
The existing reviewer now supplies an explicit editorial_only failure class;
free-form diagnostic rule IDs no longer authorize the draft. Legacy or
contradictory review dispositions fail closed, and reviewer cache identities
are versioned forward. For grouped insight-leaf nominations, the existing
repair-decision validator now rejects evidence not authorized for every changed
nominated leaf. Because the provider decision has only one shared evidence
list, otherwise-valid paired edits with disjoint bindings must abstain until
the contract can represent per-leaf attribution. The provider-free transaction
cases require retained local inputs and skip in the default suite.
An opt-in provider-free replay of retained Activate inputs covers successful
refinement, rejection of a factual-review failure, and rollback after a second
editorial failure. The provider responses are test doubles: this establishes
the handover behavior, not live model quality, first-repair acceptance, or
end-to-end publication readiness. A fresh provider-backed evaluation remains
open.

A provider-backed replay of the frozen Activate repair manifest at committed
producer `e9f2b5c237444382a76db2352337cb22464e9f67` completed in an isolated
checkout and output directory (`C:/ml-activate-e9f2b5c2-repair-results`), with
no publication write. The current baseline failed with six blocking finding
fingerprints, none matching the three historical fingerprints. The benchmark's
existing reproducibility guard therefore recorded `no_longer_reproducible` and
ran **zero repair attempts**; first-repair success remains unmeasured. Current
findings comprise a grounding verdict that the sports-viewer claim omitted an
age-18+ qualification and five editorial-review findings, including four
evidence-bound collective nominations. Whether the grounding verdict is a
semantic false positive requires source and claim review; it is not evidence
that the repair implementation succeeded or failed. Configuration identities
also differ from the historical baseline, so the scorecard labels the comparison
incompatible. The isolated usage ledger records 27 entries, 543,202 input,
94,296 output and 38,571 cached input tokens, and an estimated $0.097995; its
first and last entries span 243 seconds, not total end-to-end runtime. This was
a retained-input validation replay, not fresh ingestion, final HTML inspection,
or publication-readiness acceptance. E13/E18 remain active.

Independent source review used the original Activate PDF with SHA-256
`5f960886c6d6ee8cf355b4d469a6c1bc12080cd85351b4cb457c8565ae9dd4f2`.
Physical page 82 (printed 81) states U.S. adults age 18+ in 2017, defines
the sports-viewer cohort, and labels 90% as Sports Fans. The retained claim
states U.S. adults and the same viewer definition; the validator's assertion
that this necessarily broadens the population appears overly literal, although
one model verdict cannot establish repeatability. Physical pages 17 and 47
confirm the retained audio time/spend comparison and AR sector forecasts.
The reviewed audio and AR implication/action pairs repeat their central point,
so the editorial feedback is substantive. The source facts were available and
no evidence of a missing binding was found. Existing prompts already request
semantic paraphrase and distinct analytical actions; the available artifacts
do not establish why this particular model response failed to follow them.
No prompt, validator, or canonical claim was changed on this evidence alone.
The frozen benchmark's historical-fingerprint guard explains the zero-attempt
outcome; evaluating repair of the new findings requires a separately identified
current-failure run, not alteration of the frozen comparison.

A separate provider-backed diagnostic reconstructed the six retained current
failure fingerprints and invoked the production repair loop without changing
the frozen benchmark. It made three provider usage entries (87,469 input and
1,989 output tokens, estimated $0.009741), but no candidate was persisted:
summary finalization raised `regeneration_deterministic_projection_failed`
because an abstained summary would otherwise retain public copy or provenance.
The guard prevented an inconsistent candidate from being promoted. The model
response was not retained, so the exact trigger for abstention is unknown;
the candidate could not be audited because it was never persisted. The repair
orchestrator now emits a structured pre-candidate failure event with the input
hash and attempt identity, then propagates the original non-retryable error. It
does not fabricate a candidate, promote copy, suppress the failure, or add
retries. A retained-input regression using an overlong compact replacement
failed before the change because the event was absent; afterward it passes and
the canonical artifact stays byte-identical. Event retention depends on the
configured log sink; this is not a durable candidate audit or an automatic
recovery, and the unknown cause of the earlier live response remains open.
Independently, the summary-repair prompt omitted the compact card's enforced
18-word maximum even though the initial summary prompt includes it. The
repair prompt now communicates that existing limit while retaining source
qualifiers and the independent-TLDR instruction. This resolves a demonstrated
prompt/validation contract mismatch, but does not establish that length caused
this diagnostic failure or that a new provider-backed repair succeeds.

A second separately identified current-failure diagnostic used the same retained
six-fingerprint baseline, production repair loop, and authority snapshot with
the revised summary-repair prompt (base commit `e9f2b5c2`, modified prompt
SHA-256 `6df98af8a20c39c01a7ce1a1750ae55fb40e6426dbb5ba46a9d71253535bea27`).
Its first candidate persisted, passed factual validation (44 semantic claims;
zero unsupported or unresolved factual claims), passed independent editorial
review, and passed scope and evidence-lineage checks before isolated atomic
promotion. The compact sentence explicitly retained age 18+; the audio and AR
implication/action pairs were rewritten. The attempt took 508.810 seconds;
the isolated ledger records 45 usage entries, 1,022,927 input, 134,335 output,
334,511 cached input tokens, eight structured-output-repair entries, and an
estimated $0.139353. A quote-family warning and two informational grounding
observations remained. The earlier diagnostic's raw provider response was not
retained, and model outputs vary, so the difference cannot be attributed solely
to the prompt. This is a retained-input repair result, not a frozen benchmark
comparison, new ingestion, HTML review, or end-to-end readiness pass.
The initially tested prompt put the fixture gate one publishing-family token
over tolerance. A wording-only consolidation retained the compact limit,
independent authoring and non-clipping requirements; the unchanged fixture
gate then passed at 120,232 total tokens, estimated $0.025677. No threshold or
baseline was changed. The live diagnostic used the preceding prompt wording,
not this final wording, so it is not a byte-identical live verification.

Subsequent first-repair review found that the summary-repair prompt requested
the source's exact cohort while also saying not to add a qualifier to the
reported base. That wording could discourage restoring a source-supported
qualification such as the retained Activate age boundary. The prompt now
forbids only unsupported added qualifiers while preserving source cohort,
denominator and period. A rendered-prompt regression failed before the change
and passes afterward; the unchanged fixture gate passes at 120,229 total tokens
and an estimated $0.025676. The historical model response does not prove this
wording caused its particular failure, and no new live success is implied.

A fresh isolated Activate ingestion-to-HTML attempt at commit `2d93bba1`
failed before HTML or final validation with
`artifact_final_insight_coverage_invalid`. Seven insights were selected,
including `global-revenue-outlook`; independent coverage reported that fact
as a material gap after one targeted rewrite and a subsequent assessment.
The recorded operations include a structured-output recovery during the
rewrite. The run used 468 provider calls, 1,328,928 input and 277,402 output
tokens, an estimated $0.303959 and 3,162.86 seconds; it made no publication
write. The workflow-level automatic repair count is zero and does not include
the in-generation rewrite. Correction: visual inspection of the original
PDF's physical page 6 shows that the retained visual correction and verification
both reversed two segment bindings. Internet access is $128B / 5.7%, and paid
content is $66B / 2.3%; advertising is $108B / 4.7%. The verified fact
incorrectly swapped the first and third pairs. The same reversal already
appears in the retained `growth_segment_revenue` finding and report context;
visual correction failed to correct it and visual verification falsely
accepted it. The first upstream source of the erroneous mapping is not known.
The coverage explanations and rewritten text were not retained, so the cause
of the later coverage failure cannot be established from this run. The missing
final verified-facts artifact is a downstream
consequence of the failed generation, not evidence that visual verification
did not occur. The result is not a first-pass, first-repair, or readiness pass;
no semantic gate was relaxed and E18 remains active.

The visual prompts previously warned against assigning chart values by color
without distinguishing unsupported color guesses from an explicit chart
legend. Correction and verification prompts now direct the model to trace a
labeled color through the associated chart step, value and rate, and to
abstain when the relationship is ambiguous. This addresses an observed prompt
ambiguity; it does not prove the prompt caused the model's mistake or that
the changed prompts eliminate it. Fresh source-grounded provider evaluation
is required before claiming the false verification is fixed.

A bounded source-grounded probe at `ec7d72f9` reconstructed a candidate from
the retained `growth_segment_revenue` finding and used the hash-matched original
PDF, physical page 6. This is not the missing historical request. The current
shadow correction and verification path produced a verified fact with the
correct category/value/CAGR relationships and the forecast and access-footnote
qualifiers. Its first correction response was invalid; the second was accepted
and one independent verification succeeded. A separate call to the existing
verifier, given the original swapped finding as the claim to check, rejected
it and identified the internet-access/paid-content reversal. Advertising was
correct in the retained finding. The probes used four provider calls, 40,276
input and 9,716 output tokens and an estimated $0.008885; the latter verifier
probe directly exercised the verification component rather than the full
workflow. Results are retained under the isolated temporary directories
`marketlense-activate-page6-rd9_bi97` and
`marketlense-activate-verifier-7up56lxl`. This is a single-case observation,
not evidence of general visual accuracy, historical causality, coverage repair,
or end-to-end readiness. No canonical artifact or publication was changed.

The first correction in that probe used the full 4,096-token output cap,
including 3,964 reasoning tokens, and its response did not parse. The
visual-correction cap is now 8,192; model, reasoning effort and retry limits
are unchanged. A fresh isolated replay of the same reconstructed candidate
produced the correct source-bound fact with one correction and one independent
verification. Its two calls used 20,189 input and 4,313 output tokens at an
estimated $0.004175, with 39.259 seconds of recorded provider time. The result
is retained at `marketlense-activate-page6-y7iqsac1` in the temporary output
directory. A single stochastic replay cannot establish a causal improvement
or a general success rate; this is not a full-report acceptance run.
Subsequent source-to-admission inspection identified the earliest retained
inversion in the generated `growth_segment_revenue` finding from the
`2d93bba1` run; its evidence-fidelity result also marked the inverted mapping
supported, before a later visual result repeated it. The upstream model
response that first introduced the inversion was not retained. An in-memory
replay of the saved corrected shadow result through the current admission
boundary failed closed with `evaluation_candidate_snapshot_mismatch`: the
saved result lacks the candidate's required original metric snapshot. The
result is explicitly `not_approved`; neither this replay nor the earlier
probe demonstrates canonical admission of the corrected source fact. A fresh
production-path evaluation with the actual complete candidate snapshot is
still required.

A fresh single-candidate component probe at `843e6f45` passed the retained
finding through the existing fidelity-eligible finding fallback, visual
correction and independent verification, and production admission callback.
It used the SHA-256-matched original PDF, physical page 6, and retained its
isolated result at
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-admission-843e6f45-ef0izydr/admission.json`.
Admission recorded one verified fact, one evaluated candidate, complete
candidate coverage, and no quarantine. Independent comparison with the page
confirmed the forecast period and the correct access/ad/paid-content CAGR
relationships of 5.7% / 4.7% / 2.3%. However, the admitted proposition and
metric omitted the chart's corresponding $128B / $108B / $66B growth
contributions. The finding-to-fact component therefore did not retain the
complete material chart relationships requested by the acceptance brief; an
admission pass is not a complete chart-fidelity pass. This single reconstructed
candidate is not an actual full-roster or end-to-end report. The probe used
two provider calls, 20,268 input and 5,376 output tokens, an estimated $0.004714,
and 55.554 seconds of wall time; no publication occurred.
Inspection of the two retained structured responses shows the monetary
contributions were already absent from the correction response, and remained
absent from the independent verification response. The correction prompt
already instructs preservation of material values and relationships. This
one response establishes the stage of information loss, not why the model
omitted those values or that a specific prompt change would correct it.
The existing correction prompt now explicitly asks the model to correct,
rather than discard, a clearly source-supported material relationship when
the original category binding is wrong. The existing independent verifier is
also instructed to identify a necessary, clearly supported material measure
omitted from the same analytical direction. Both instructions preserve
abstention on ambiguous data and allow justified replacement; the original
claim is not factual authority. This is a targeted contract correction, not
proof of improved provider behavior. The unchanged prompt fixture gate passed
with 120,615 total tokens versus 120,430 baseline and estimated $0.025715
versus $0.025696; 86 visual and authority tests passed.

The same reconstructed finding was then replayed at `93e87038` using the
same original PDF and production fallback, visual and admission boundaries.
One candidate was evaluated and admitted without quarantine. Its admitted
fact retained the correct access/ad/paid-content contributions and CAGR
pairs ($128B/5.7%, $108B/4.7%, $66B/2.3%), the 2017E–2021E forecast status,
source identity, physical page and footnote qualifications. The isolated
result is
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-admission-93e87038-y5po_7cp/admission.json`.
Two calls used 20,405 input and 3,696 output tokens, an estimated $0.003889,
and 34.441 seconds wall time. A separate current-prompt verifier probe against
the same original page rejected the retained swapped claim; it used one call,
10,447 input and 788 output tokens, estimated $0.001439, with the result at
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-verifier-knuray16/result.json`.
These are bounded stochastic component observations, not proof the prompt
change caused the difference, an actual full-roster admission, or end-to-end
editorial acceptance. No publication was performed.

Follow-up review found that the `93e87038` fact's overall metric and each
observation incorrectly used the revenue subject as a denominator. The
original page does not establish that denominator. The earlier assessment of
the numeric pairs was correct but incomplete: this structured field was not
source-supported. The historical result remains unchanged and must not be
treated as an entirely source-supported canonical fact. The existing visual
verifier prompt now distinguishes a source-established base from a subject or
cohort and requests an empty denominator when the base is not established.
One isolated replay of the same reconstructed finding with that prompt
retained the three correct value/CAGR pairs and left all denominator fields
empty. Its retained result is
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-denominator-review-xlfi_fv9/admission.json`.
The two calls used 20,454 input and 4,777 output tokens, estimated $0.004434,
and 44.880 seconds wall time. This is one stochastic component observation,
not an independent semantic validator or an end-to-end acceptance result.

The earlier swapped-claim verifier response correctly rejected the mismatched
values, but its empty supporting-pages list also triggered the misleading
`verification_supporting_pages_invalid` diagnostic. Supporting pages are
mandatory for verified results, not for rejected claims. The verifier now
avoids that diagnostic for an otherwise well-formed rejected result while
retaining the existing page checks for verified outcomes.

The upstream fidelity semantic fallback was also inspected: it submits a
finding's full text as `insight_text` with empty metric fields, but its prompt
asks primarily about the metric value. A trial prompt requested assessment of
the complete proposition and evidence for each material relationship. In a
bounded replay using newly extracted text from the original
PDF's physical page 6 (text SHA-256
`dd543855681ec8430638b682610fda4177d346ed035a854a30013f6e72b39d4c`), the
model rejected both the retained swapped claim and the source-correct chart
claim because flattened text did not establish the color-to-value mapping;
it accepted the directly stated access-growth heading. This is an appropriate
fail-closed result for that text, but it demonstrates a material coverage
limitation: the correct chart finding may be excluded before the later visual
stage. With the existing prompt on the same reconstructed text, one separate
call rejected the swapped claim and accepted both the correct mapping and the
heading; the text alone does not establish the chart's color mapping, so this
does not demonstrate that its correct judgment was grounded. The trial prompt
was not retained because the current binary fidelity decision cannot route
visual ambiguity to the existing visual stage without risking coverage. This
reconstructed extraction is not the missing original fidelity
request, and the replay does not prove prior causation or full-report recall.
The follow-up adds an explicit model-classified visual
ambiguity route to the existing visual admission stage, with source-identity,
physical-page and source-text-hash checks. Provider-free tests exercise the
handoff and reject contradictions, missing bindings and mismatched sources;
they do not establish that either live report is publication-ready. In a
bounded page-6 replay, an initial prompt incorrectly claimed the flattened
text established both chart mappings. After explicitly identifying the input
as flattened text and prohibiting inferred chart-label associations, one
subsequent GPT-6 Luna High call classified both the swapped and the correct
mapping as `visual_ambiguity` and the directly stated heading as supported.
The second call used 1,109 input and 403 output tokens, cost an estimated
$0.000312, and took 5.564 seconds; its result is retained at
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-visual-ambiguity-5bxbn2ju/result.json`.
The initial call used 1,046 input and 917 output tokens, cost $0.000563,
and took 10.170 seconds. A subsequent component replay sent both quarantined
candidates through existing visual admission on physical page 6: both terminal
outcomes were verified after the swapped claim was corrected. Manual inspection
of that page confirmed the access $128B/5.7%, advertising $108B/4.7%, paid
content $66B/2.3% and 2017E-2021E forecast relationships. The replay made four
provider calls (40,748 input, 8,812 output, including 5,769 reasoning tokens),
cost an estimated $0.008481 and took 70.574 seconds. Its result is retained at
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-visual-quarantine-h34d_r9t/result.json`.
The harness exited nonzero when printing a non-ASCII character after saving
the result; it did not retry or repeat the calls. Both resulting facts describe
overlapping source content, so full-report selection still needs inspection.
These single component observations do not prove stable model classification
or end-to-end readiness. The quarantine is in-memory and findings reuse and
materialization are bypassed in this mode. A verified-vector regression confirms
that its filtered findings cannot be written under ordinary-mode reuse identity.
The retained result is
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-fidelity-review-3nl2gt8v/result.json`;
the trial replay used one call, 1,066 input and 968 output tokens,
estimated $0.000495 and 9.891 seconds. The existing-prompt comparison used
one call, 993 input and 591 output tokens, estimated $0.000395 and 7.517 seconds;
its result is at
`C:/Users/Михаил/AppData/Local/Temp/marketlense-activate-fidelity-review-4fcxmkip/result.json`.
An earlier attempt made two calls
(2,155 input, 2,370 output tokens, estimated $0.001401) but its result-capture
script failed after the model returned; no verdict is claimed for it. The
normal verified-facts validation registry does not run this legacy semantic
rule: its relevant production use here is the evidence-fidelity fallback.

A provider-free reproduction exposed a separate multi-fact repair-context
defect: candidates were matched against the union of all gap evidence IDs,
so candidate order could associate a fact's statement with another fact's
evidence. The focal context now matches the individual fact's exact canonical
evidence binding, including an explicitly linked secondary fact. Regressions
cover both candidate orders and secondary bindings. This defect is not shown
to have caused the single-fact Activate gap above. The scoped repair prompt
also no longer asks for full candidate-shaped entries after requesting a
minimal patch. The scoped repair provider projection now represents unchanged
optional editorial fields as null transport sentinels, which are removed before
canonical validation and merge; intentional empty strings remain edits. The
projection excludes protected factual fields. The missing live responses mean
the original schema mismatch's contribution to the Activate outcome is unknown.
These changes do not establish live first-repair or end-to-end success.

A separate provider-free regression found that initial verified editorial
obligations included only one fact per candidate even when that candidate
explicitly bound multiple canonical verified-fact IDs. Initial obligations
now include each bound canonical fact, its metric and qualifiers; additional
admitted facts retain their matching evidence IDs. Unknown IDs do not create
facts. The changed prompt variables participate in the existing family-input
hash, and verified mode bypasses composite artifact-cache reuse. This fixes a
demonstrated multi-fact context omission, but the historical Activate gap was
single-fact and its missing reviewer text prevents attributing that failure to
this defect. No fresh full-report acceptance follows from the regression.

Follow-up regression tests found that an explicitly named fact could be paired
with a different primary evidence ID in the additional-fact projection. It now
uses each canonical fact's own evidence ID and fails closed if an explicit fact
ID conflicts with the candidate's canonical bindings. Failure records also
retain a bounded per-theme decision projection without source or reviewer
prose. This helps diagnose future failures but cannot reconstruct the missing
historical explanation or independently establish the model's raw response.

Verified-authority validation now rejects malformed snapshot entries, missing
retained verified-fact packs and duplicate packed fact identities instead of
silently filtering or reconstructing them. Visual admission also fails closed
when a submitted candidate lacks an identity. These are provider-free boundary
regressions, not evidence that a historical false claim passed those boundaries.
The later evidence-ID audit found that duplicate finding IDs could resolve to
different source records, missing fidelity could enter verified-mode candidate
selection, and visual evaluation and admission ordered IDs differently.
Finding selection and span indexing now exclude conflicting duplicate bindings;
verified-mode discovery requires recorded fidelity approval; visual evaluation
uses primary-first declared IDs and rejects undeclared span identities. The
selection cache identity is `evidence_backed_shortlisting:36`. Malformed
artifact and soft-copy evidence IDs now raise the existing typed snapshot error.
These are local regression results; no fresh provider-backed or end-to-end
report establishes current live factual or editorial performance.
An isolated single-report Activate run at `908662cb` stopped before HTML
with `artifact_final_insight_coverage_invalid` after one targeted in-generation
rewrite. Its bounded failure record identifies material gaps associated with
`podcasting_business_value_and_uses` and
`web_video_concentration_and_platform_mix`; it does not retain the final prose
or reviewer explanations. It used 471 provider calls, 1,232,488 input tokens,
287,847 output tokens, an estimated $0.282052 and 3,604.982 seconds; no
publication occurred. The result is retained under
`C:/ml-activate-one-908662cb-results/frozen-reliability-u0x898y9`.

The failure record's per-theme projection was incomplete. Review found two
independent diagnostic contract defects: the producer normalized evidence IDs
as prose before recording fact identities, and the bounded projection required
`resolution` and `importance` fields absent from the coverage-response schema.
The diagnostic now uses exact admitted fact IDs and accepts the schema's
`redundant_optional` status without inventing absent fields. Regression tests
exercise generation through bounded failure projection. These changes do not
change the coverage verdict, establish why the rewrite failed, or prove a live
readiness improvement; the original model prose and explanation remain
unavailable. E18 remains active.

Follow-up provider-free repair-scope regression identified a separate
multi-fact handover defect: a material gap on an explicitly bound secondary
fact could not target the existing insight because the gap mapper required the
gap evidence to be the candidate's primary ID. Repair now recognizes explicitly
bound secondary IDs, retains the candidate's original primary-first evidence,
and offers any eligible alternative without forcing a duplicate. The same
boundary now passes exact theme evidence IDs instead of prose-normalized IDs,
and no longer treats a gap's insight ID as authorization without its evidence
binding. Focused tests cover valid secondary-fact repair, preserved bindings and
rejection of unrelated evidence. The Activate run did not retain enough
information to show that this defect caused its coverage failure; no live
first-pass or repair improvement is claimed.

An independent review also confirmed that promotion rolls back caught write
errors but cannot roll back an abrupt process termination between its separate
canonical writes. The restart reuse loader checks the artifact hash but does
not establish that the entire promotion completed. Claim reuse still passes
through the existing validation workflow; this observation alone does not
establish a publication bypass. Crash-consistent promotion remains open and
requires a durable transaction/recovery design, not an in-memory rollback.
Catchable interruptions during promotion now use the existing snapshot
rollback before propagating, with tests after each canonical write. This does
not cover process termination, concurrent readers, or a second interruption
during rollback; those guarantees remain unimplemented.
At `843e6f45`, the local, non-gating process-termination diagnostic
`python -m pytest -q -p no:cacheprovider tmp/test_promotion_process_recovery.py`
reported 6 failed and 1 passed. After termination at each of the four writes,
the diagnostic's independent read did not restore the previous artifact;
its concurrent-reader and corrupt-journal expectations also failed. The
diagnostic expects automatic rollback, whereas this outcome also permits a
correct fail-closed quarantine. Neither alternative has been demonstrated.
These results do not establish that every observed new artifact is itself
inconsistent, or that a publication bypass occurred. Durable recovery,
concurrent access and restart safety remain open prerequisites to the requested
two-report acceptance.
Follow-up process-kill tests cover an exclusive pending marker and fail-closed
retained-claim reuse after each canonical write. This is partial hardening,
not a durable transaction: the check does not coordinate every reader or
publication and has a read-to-use race. An interrupted promotion still needs
operator recovery of a consistent file set; E13 remains open.
The versioned immutable-generation store is now wired into the regeneration
promotion, selected production readers, and new generation-bound publication
packages. Local process-termination, compare-and-swap and corruption tests pass;
the repair loop also pins the parent generation observed at analysis start,
and rejects a concurrent replacement. An absent retained-claim pack cannot fall
back to a legacy file. These are partial integration results, not an end-to-end
crash-safety or publication guarantee: reader coverage and concurrent access
through the full production workflow still require verification, and the
Activate and Capgemini acceptance runs remain open. Existing approval package
identities are not migrated.
Further local regressions exposed mismatched evidence at render and package
boundaries, a stale checkpoint artifact projection, and adoption of a historical
generation without report identity. New generation commits retain factual
evidence, rendering compares it with the committed mapping and uses pinned
artifacts, and new publication packages require matching evidence hashes.
Historical identity-unbound generations remain readable but cannot be advanced.
These checks have not yet been validated by the two requested live reports;
the verified prompt-family route still requires a production-route regression.
When rollback itself fails, both promotion callers now propagate the existing
`regeneration_promotion_inconsistent` error without writing a misleading
`rolled_back` audit. A focused store-boundary regression exercises the normal
regeneration route; this audit correction does not recover the files or resolve
the crash-consistency gap. The prompt-family resume route has the same guard
but has not been independently fault-injected.

The report-analysis workflow no longer labels a hash of provider store/file
identifiers and timestamps as verified vector content. Its existing missing-
provenance cache gates now bypass vector-backed reuse until actual corpus
identity can be established. The local workflow regression exercises this
handoff through evidence-cache selection without provider calls. This does not
prove remote store membership or fix grounding-context materialization; it may
increase regeneration cost and latency. Existing approvals are unchanged.

The latest bounded transactional-removal reproduction and its remaining live
acceptance limitations are recorded in the existing [verified-claims quality
evidence](../quality/verified-claims-step2-visual-shadow-20261018.md). This
mechanical correction does not establish first-pass stability; E18 remains active.

**Canonical status:** Active; proposed 2026-10-11 from repository inspection and historical retained cohorts, **not** a verified current-HEAD stability regression or implementation. **Priority:** P1 (factual quality / autonomous first-pass reliability). **Mapped technical slices:** E18.1–E18.4 below, four sequentially verified stages under this single canonical owner; no new historical proposal-index IDs.

- **Observed baseline, not causation:** The existing insights-candidate prompt asks for 6–8 items while editorial plans allow 2–7 themes; candidates include LLM-authored relevance/novelty/metric scores, and final-insight and downstream prose stages still perform semantic editorial work. The current `effective_sampling_controls()` suppresses temperature/seed for configured GPT-6 reasoning calls; changing global temperature alone cannot stabilize those calls. Retained E11 three-report evidence establishes structured-output first-pass success only, not semantic/editorial repeatability. The historical October 2–3 A21 frozen 20-report run reached 16/20 readiness, with 8/20 bounded repairs; the later four-report rerun used a different producer SHA. Neither result proves that LLM output variability caused a failure, nor does it establish current-HEAD repeatability.
- **Target behaviour:** Identical approved report evidence produces materially consistent factual claims, protected metric/source bindings, selected themes and valid citations across independent model runs. Human-quality editorial wording and defensible analyst interpretation may vary; unsupported facts and bad source scope may not. First-pass validation and publish readiness improve without suppressing genuine violations, excessive model calls, lost report coverage or editorial flattening.
- **Ownership / no duplication:** A21 owns end-to-end first-attempt SLO and broad live cohort/readback; E18 owns **diagnosing and reducing within-report LLM analytical variability**. E16/GRD-07 owns any new atomic source-observation or methodology contract; E18 consumes existing source-bound evidence rather than rebuilding it. P17/ARCH-B owns a shared cross-surface evidence slate; E18 stabilizes use of the **current** editorial plan and insight-selection path, not a second ranking system. E13 owns candidate-repair promotion effectiveness; E18 changes only demonstrated unstable generation/validation behavior through existing scoped repairs. E17 owns token/cache economics; P6 owns independent human editorial acceptance; E11's closed structured-output milestone stays closed.

**Implementation evidence — 2026-10-13 (bounded E18.2 source-binding slice):** The Activate frozen-PDF page-53 defect was reproduced at the source-span boundary. Native text retained detached chart percentages but no platform-to-panel identity; page geometry did establish panel/cohort/metric rows, while platform identity was present only in the rendered logo labels. The implementation retains those as separately typed layout-derived and model-derived visual evidence, then checks the resulting platform/cohort/metric/population tuple in the existing factual validator. The exact frozen PDF replay supports the correct claim and rejects swapped platform values, swapped metrics, missing 50M+ cohort labels, population expansion, and removal of the visual identity span. The one targeted label transcription cost $0.000113 (967 input / 32 output tokens); an exploratory wider-crop call during diagnosis cost $0.000420, for $0.000533 total development usage. No OCR or publication was used. This is a narrow source-binding correction, not an E18 repeatability baseline or verification of final editorial quality/readiness; E18 remains Active.

**Implementation evidence — 2026-10-18 (Verified Claims Step 0 complete):** The exact frozen-five manifest was independently rehashed to 744de32ef0d200ced0904b4f44868084b29e4d923f75e78ca106c3c3549d22a7; all five original PDFs matched the manifest MD5 and computed SHA-256. The retained current result at producer 469c13c15d0d654f60c04a84bb97bf7ee44d1de0 records 5/5 admission, validation and publication-readiness pass, zero operator interventions and no publication. Page-level inspection produced 15 independently confirmed source-reference cases, and the committed fixture record contains 39 candidate variants: 15 supported, 23 unsupported and 1 unresolved, with explicit forecast, cohort, denominator, comparative, geography, sign, reason-versus-observation, wrong-page and referral-period guardrails. Source-reference IDs are kept separate from persisted findings/doc-map IDs and editorial IDs; canonical factual bindings contain persisted findings IDs only, while DocMap references remain contextual. Current binding resolution is 4 exact, 8 partial and 3 explicitly unresolved. **Verified Claims Step 0: Complete — factual reference baseline established and approved for Step 1.** This closes only the Step 0 preparation task; E18 remains Active, repeated-run LLM stability and human editorial evaluation remain open, and Steps 2–7 have not started. The retained final-claim records have zero unsupported and zero unresolved factual claims, while 63 candidate-level unsupported propositions were correctly excluded by fail-closed evidence fidelity. The retained findings/doc-map/artifact dependencies are local-only and hash-pinned; their raw files are not committed. Report-level usage/repair attribution and repeated current-HEAD generation/validator baselines remain unavailable. The report and structured cases are docs/quality/verified-claims-step0-baseline-20261018.md and docs/quality/verified-claims-step0-reference-cases-20261018.json.

**Implementation evidence — 2026-10-18 (Verified Claims Step 1 shortlisting):** Implementation commits `cb5c7396`, `4596d6dd`, and P1 correction `a7fc47cd` update the existing selector/fallback boundary only. Final-stage wording now survives matching stable-ID selection while candidate metric/evidence/page/span fields remain authoritative; shared evidence IDs or excerpts no longer imply semantic equivalence; exact public duplicates still collapse only with compatible protected bindings; and fallback selection covers uncovered editorial themes before filling from eligible alternatives already filtered by fidelity and covered source IDs. The P1 factual-integrity correction groups same-ID candidates by compatible source identity and protected metric bindings before editorial ranking, fails closed on conflicting evidence or material metric fields, and restores complete candidate metric bindings including empty fields. Cache identity is now `evidence_backed_shortlisting:2`. Provider-free replay over the exact retained Capgemini, Activate, KPMG, Reuters Institute and Adjust artifacts preserved the same 29 selected IDs, 29/29 theme slots, final wording, evidence IDs, pages and spans; one Capgemini final-only metric binding was cleared and its lead order changed, while the other four reports retained their baseline order. Two-insight artifact-family results remain generated without padding, while the existing five-slot report-payload gate still rejects incomplete reports. The evidence ledger is [verified-claims-step1-shortlisting-20261018.md](../quality/verified-claims-step1-shortlisting-20261018.md). This is a **PARTIAL** Step 1 gate because the retained inputs are post-selection rosters and do not establish live pre-selector recall or repeated-run stability; E18 remains Active and Step 2 is unstarted.

**Implementation evidence — 2026-10-18 (Verified Claims Step 1 P2 provenance/numeric correction):** Commit `25e479d7` extends the same selector boundary with fail-closed physical provenance compatibility for same stable-ID candidates. Identical excerpts, overlapping spans, and source-consistent multi-page representations remain eligible; contradictory page, excerpt, or span bindings cannot be resolved by editorial score. The existing cache identity was advanced to `evidence_backed_shortlisting:3`, and focused regressions cover provenance ambiguity, alternative spans, numeric restoration, and invalidation of both prior selection versions. Provider-free replay against the exact frozen five-report retained artifacts compared with `a7fc47cd` preserved 29/29 selected IDs and wordings, 29/29 physical page/span bindings, 29/29 theme slots, and fallback availability. The real Capgemini candidate still has no structured metric binding, so its corrected replay intentionally omits the 62% metric spine/key figure rather than trusting final-only enrichment; a synthetic supported candidate value remains preserved downstream. No new live-quality claim, provider call, or publication write is made. Step 1 remains **PARTIAL**, E18 remains Active, and Step 2 is unstarted.

**Implementation evidence — 2026-10-18 (Verified Claims Step 1 final provenance-consistency correction):** Commit `2ce49d69` fixes the remaining shared-text shortcut at the existing selector boundary. When both candidates have concrete spans, span page/source/section/offset/excerpt compatibility is evaluated before top-level evidence text; conflicting source identities or non-overlapping physical excerpts fail closed, while overlapping spans and legitimate identical multi-page excerpts remain eligible. Cache identity is now `evidence_backed_shortlisting:4`. Provider-free replay against the exact frozen-five retained artifacts compared with `953555f` preserved 29/29 selected identities and wordings, all 29/29 theme slots, evidence IDs/pages/spans, protected metrics, metric-spine/key-figure counts, and fallback availability. No duplicate stable-ID group occurred in the retained roster, so the defect is covered by focused regressions rather than a live-frozen collision. No provider or publication writes were made. Step 1 remains **PARTIAL** only for the existing live-selection/repeated-run evidence limitation; no further Step 1 corrective work is indicated and Step 2 is unstarted.

**Correction evidence — 2026-10-19 (P1 source-evidence and duplicate-public-prose integrity):** Findings no longer self-support through their generated `text`; retained findings require an independent excerpt or an independently bound PDF source span, while quote-candidate source `text` and `quote_text` aliases remain valid. The selector now fails closed rather than score-resolving identical public prose with different protected metric signatures; matching stable IDs may use a distinct same-binding candidate formulation, and exact propositions with compatible bindings still deduplicate. Selection cache identity advanced to `evidence_backed_shortlisting:5`. Provider-free replay of the exact retained Capgemini, Activate, KPMG, Reuters Institute, and Adjust pack preserved **29/29** selected identities, **29/29** theme slots, wording, evidence IDs/pages/spans, protected fields, and zero duplicate public texts/evidence IDs. Focused suites passed: 93 claim-validation, 85 artifact-selection/normalization, 218 regeneration/contract, 75 public-quality, 58 Step 2, and 2,423 contract/schema/prompt tests. No provider, canonical, publication, or WordPress writes occurred. The cohort has no live collision, so the new behavior is supported by adversarial regressions rather than a fresh live-selection claim; Step 1 remains **PARTIAL** and Step 2 remains unstarted.

**Implementation evidence — 2026-10-18 (Verified Claims Step 2 visual correction and verification shadow mode):** The branch now contains versioned shadow-only contracts, separate correction and independent-verification prompt namespaces, complete physical-page rendering through the existing PDF service, GPT-6 Luna High policy enforcement, bounded two-attempt correction/verification, response-cache wiring, and immutable retained evidence bindings. Provider-free replay used the exact hash-matched frozen-five PDFs and retained artifacts: 15 source cases / 39 candidate variants, 29 retained selected insights, 29/29 theme slots, and zero source or publication writes. All 15 complete-page inputs were available, but no provider call was dispatched; therefore no corrected claim, verification rate, retry rate, false-accept/false-reject result, cost, or analytical-quality improvement is claimed. Focused and affected regression suites pass; the evidence ledger is [docs/quality/verified-claims-step2-visual-shadow-20261018.md](../quality/verified-claims-step2-visual-shadow-20261018.md). Step 2 is **PARTIAL** pending actual GPT-6 Luna High evaluation against the independent Step 0 reference cases; Step 3 remains unstarted and E18 remains Active.

**Correction evidence — 2026-10-18 (live Step 2 replay):** The dotenv-backed
configuration dispatched the bounded GPT-6 Luna High shadow replay over the
same 15 cases / 39 variants: 38 verified, 1 wrong-page case unresolved, 0
false rejects, and 1 unsupported-metric false accept. The run used 78 provider
calls and an estimated `$0.076812`; no corrected result was promoted,
persisted canonically, or published. The detailed ledger is
[verified-claims-step2-visual-shadow-20261018.md](../quality/verified-claims-step2-visual-shadow-20261018.md).
The earlier provider-free-only note above is superseded for provider
availability, but the overall Step 2 status remains **PARTIAL** because of the
false accept and outstanding human editorial review. Step 3 remains unstarted.

**Correction evidence — 2026-10-19 (verification reconciliation):** The final focused batches supersede the earlier counts in the preceding P1 correction note: 108 claim-validation, 88 artifact-selection/normalization, 218 regeneration/contract, 133 combined public-quality/Step 2, and 2,423 contract/schema/prompt tests passed. The repository type gate reports only 11 pre-existing unbaselined errors in `verified_claims_visual_generator.py`; the changed production modules add none. This correction made no provider or publication writes.

**Correction evidence — 2026-10-20 (CI grounding-contract and adversarial-gate closure):** The reviewed branch reproduced all 35 reported retained-grounding/cohort/report-analysis failures, while the same 139-test group passed in an isolated `origin/main` worktree. The failures were stale positive fixtures that supplied generated `findings[].text` without independent source excerpts; the fixtures now use the existing source-evidence contract, and generated-text-only negative cases remain fail-closed. The Step 2 adversarial runner now enforces exact nine-case identity/outcome matching, positive final text and source-page/hash/note provenance, with diagnostics, raw-result persistence and nonzero failure status; provider-free synthetic coverage passed 9/9 and rejected a corrupted strict-negative row. The focused final suite passed 151 tests with one expected integration skip and one deselected test. E18 remains Active: this closes the CI/test-contract and acceptance-gate defect, but does not establish the repeated-run stability, fresh selection-effectiveness, or independent editorial gates required by E18.1–E18.4. The aggregate local gate remains environment-blocked by the unchanged CPython 3.14 versus CPython 3.12 native-wheelhouse guard.
**Correction evidence — 2026-10-20 (final acceptance-integrity comparator):** The adversarial comparator now requires a matching successful verification attempt for positive outcomes and a substantive terminal source rejection for negative outcomes; missing-input, skipped, provider-error, malformed-response, and correction-only rows fail closed. It validates equal 64-character SHA-256 expected/actual values and the hash embedded in `source_identity`, and preserves the strict `BIG-ADV-002` page-8 binding against page-4 rescue. Provider-free result-shaped coverage passed 9/9 corpus identities and rejected a deliberate page-4 corruption. Hosted baseline run [39407483027](https://github.com/mbrakker/marketlense/actions/runs/39407483027) passed at `225d603e` on Python 3.12 with 7,845 pytest passes, 1 skip, both mutation jobs, and release evidence. The actual local merge-base is `bf736b47695605a9a00a1a8355c0d27ab0b0ab88`; the local Python 3.14 wheelhouse limitation is not a hosted failure. E18 remains Active and Step 2 remains **PARTIAL** pending fresh Step 1 selection effectiveness, canonical integration, and independent editorial approval.

**Correction evidence — 2026-10-20 (BigCommerce strict-page reconciliation):** Immutable v1 (`00b00a1d...`) accepted a stale page-8 wallet span after report-level recovery to page 4; immutable v4 (`6164b405...`) used the current strict no-recovery path and failed the same wrong-page row closed. Both bind the same PDF hash `29ffb53b9818460066c86e8d954bdd904bd0e11d2360d90dac040a5d33b9e7c3`; neither snapshot was overwritten. The visual boundary now omits unverified retained span text from correction/verification prompts, rejects a sufficiently specific strict span that uniquely matches another native PDF page, and clears model-supplied support-page metadata from non-verified attempts while preserving full internal/result spans. Three isolated actual-PDF BigCommerce runs verified the valid page-4 wallet case and failed the strict page-8 case closed (5–6 calls, $0.005763–$0.006871 each); no writes occurred. The stored v4 terminal counts are 8 verified/1 failed, while its pre-fix rejected-attempt metadata remains comparator-red; an in-memory normalized equivalent passes 9/9. E18 remains Active and Step 2 remains **PARTIAL**; Step 3 is unstarted. See [the Step 2 evidence report](../quality/verified-claims-step2-visual-shadow-20261018.md).

**Correction evidence — 2026-11-01 (cross-report queue authority and retained-package integrity):** Implementation commit `4128db48` makes the existing Signal projection package adapter the common direct/queued builder, carries the approved candidate group and immutable manifest through the queue, binds HTML/package eligibility to one decision, and preserves queue paths, cover metadata, checksums, and idempotency fields. Publication readiness now replays the retained Signal manifest against the existing candidate store and current projected source/evidence; missing, changed, held, overridden, or mismatched state remains manual. Briefing source-report, publisher, and evidence minima are hard publication requirements; metric-normalization telemetry remains an explicit missing-semantic-authority hold rather than an automatic approval. Contradictory embedded public-entity metadata is rejected before external publication I/O.

Provider-free boundary coverage passed `120 passed, 9 deselected` across Signal, Briefing, analytics-store, package, readiness, queue, idempotency, and publication-preflight suites; the focused authority/readiness group passed `42 passed`. Formatting, Ruff `E9/F/I`, full-repository mypy (`786` source files, zero tracked errors), contract-schema, architecture-import, and risk-policy gates passed. The local default suite completed `8,381 passed, 2 skipped, 48 deselected` with the expected native-wheelhouse failure under local CPython `3.14.2` (`test_existing_wheelhouse_reports_missing_active_artifact` requires CPython `3.12`). Hosted run [41360189272](https://github.com/mbrakker/marketlense/actions/runs/41360189272) passed at exact head `06fcfe6a`: `8,407 passed, 1 skipped`, `85.43%` line coverage, both mutation partitions passed across 17 targets (minimum target score `75`), and release evidence had zero issues. No live provider calls, report acquisition, PDF execution, WordPress lookup/write, or production publication occurred. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 is **unstarted/not ready**; this slice proves queue/publication contract behavior only and makes no source-backed semantic/editorial quality claim.

### Four stages — run in order, verify and commit separately

1. **E18.1 — Diagnose and pin a repeatability baseline (P1; prerequisite).** Inspect current prompts, evidence/doc-map retrieval, candidate generation, editorial-plan selection, model policies, validation, caches and repair telemetry. Reuse existing frozen-five source cohort and accepted artifacts. Start with provider-free comparison of retained outputs/audit metadata. Where insufficient, run a *budgeted* repeated experiment: at least three independent generation runs per report from identical frozen source/evidence inputs, with generated-analysis reuse disabled or isolated so a cache hit cannot masquerade as model stability; record a separate retrieval-stage experiment only if needed to explain different evidence sets. Independently run semantic validation at least three times on exactly the same pinned claim/evidence pairs. Compare hashes and substantive claim/selection identities, not prose byte equality. Attribute observed failures by stage, validator rule, evidence identity, real versus false-positive support failure, provider/model/policy/attempt, first-pass versus repaired success, wall time, tokens and cost. Use existing A21/E13/E9 and quality profiling infrastructure; no redundant telemetry service or production behavior changes. **Gate:** reproducible, source/commit-bound baseline with a ranked, evidence-backed failure/variability Pareto; if the source of instability is not established, abstain from code changes.
2. **E18.2 — Prevent factual drift at generation (P1; only if E18.1 identifies it).** Reuse canonical findings, evidence IDs, source spans, number/label/category/denominator/period/status relationships, source-display normalization and protected-field checks. Fix the earliest proven data-binding or prompt/normalization defect; keep canonical source truth authoritative and do not introduce a parallel facts store. Remove *forced* 6–8 candidate padding on sparse reports only if it demonstrably creates weak/duplicate/unsupported items, adapting the smallest necessary producer/consumer constraints while retaining broad-report coverage and accepted schemas. Prefer semantic reasoning where rule-based extraction or scoring would be disproportionately complex. **Gate:** focused numeric/table/forecast/scope adversarial tests and previously failing real-report fixtures show fewer genuine grounding failures without dropping important evidence, weakening controls, or increasing duplicate insights.
3. **E18.3 — Stabilize analytical selection (P1; only if E18.1 identifies it).** Reuse the existing editorial plan, stable evidence IDs, insight candidate pool and already-implemented theme-coverage/deduplication logic; resolve inconsistent downstream selection or rewording at its existing boundary. Avoid repeatedly choosing a different theme set or changing protected facts; apply deterministic eligibility/tie-breaking *only* for objectively equivalent candidates, leaving commercial relevance, synthesis and nuance to the LLM. Coordinate any shared cross-surface slate changes under P17/ARCH-B, not as an E18 duplicate. **Gate:** compared with E18.1, materially more stable supported selected findings and important theme/counter-signal coverage, with no loss in diversity, analyst significance, P6-quality criteria or first-pass factual fidelity.
4. **E18.4 — Stabilize semantic verdicts, scoped repair, and integrated regression (P1).** On frozen identical claim/evidence pairs, isolate genuinely inconsistent semantic judgments from legitimate unsupported-claim failures. Fix confirmed prompt/context/completeness/validator interpretation defects in the existing service; use deterministic checks for exact IDs/values and simple proven relationships, LLM for entailment. Never majority-vote away a genuine factual blocker, auto-approve uncertain claims, add a new validation framework, or relax the readiness gate. Reuse E13's bounded claim-scoped repair/promotion instead of regenerating whole families unnecessarily. Benchmark after changes against the pinned frozen-five repeated baseline (including at least three independent analysis runs per report when live evaluation is justified); inspect the actual final editorial outputs. **Gate:** documented decrease in genuine first-pass failures and/or false-positive repairs, no new false accepts, unchanged source/provenance/publication safeguards, and no unjustified total time/cost regression.

### Outcome-level acceptance

- Every implemented modification maps to a **measured** root cause and passes its own stage gate. If a suspected mechanism is already correct or tests show no benefit, record `no change needed` rather than adding code.
- For comparable frozen-five runs, retain per-report and aggregate first-pass validation/readiness, issue fingerprints, evidence/metric identity stability, theme coverage, repair frequency and promotions, human-reviewed substantive editorial quality, provider calls/tokens/cost and wall-clock latency. Same inputs/model/policies/producer SHA and explicit cache/replay semantics are mandatory for within-version variability measurements; version changes are labelled, not conflated with stochastic variation.
- Unsupported claims still fail closed; all pre-existing correctly publishable reports remain publishable. No regressions in numerical fidelity, attribution, methodological scope/forecast qualifiers, materially important findings, original-source support, P6 editorial standards, A21 reliability or approval/readback invariants. Publication is **disabled** during stability benchmarking.
- Reuse existing schema, retrieval, prompt, normalization, validator, regeneration, audit and benchmark infrastructure; no new services, default model change, global reasoning/sampling switch, or token optimisation without measured justification. Respect explicit provider budgets and existing protected caching/checkpoint identities.
- Close E18 only on exact-commit retained evidence from real reports proving improved stability/first-pass outcomes without quality regression. A21, E13, E16, E17, P6 and P17 statuses remain independently governed.

### Luna implementation prompts — E18 (one stage per Codex invocation)

**E18.1 — Diagnose and baseline**

```text
At current MarketLense HEAD, execute E18.1 only (docs/backlog/E-evidence.md).
Read AGENTS.md and inspect existing prompts, model policies, evidence/analysis/validation
code, retained five-report corpus and E9/E13/A21 telemetry. Pin a comparable,
budgeted multi-run generation and fixed-input semantic-validation baseline;
distinguish retrieval variation, generation variation, validator variation and
true unsupported claims. Do not mistake cache reuse for stability; do not change
production behavior. Retain root-cause evidence, hashes, costs and Pareto.
Use existing benchmark infrastructure; report limitations and next justified slice.
Verify, commit and push the measurement-only change.
```

**E18.2 — Factual stability**

```text
Implement E18.2 only if E18.1 proves relevant factual-generation instability.
Read AGENTS.md and the full E18 specification. Fix root causes at the earliest
existing evidence/normalization/prompt boundary; preserve exact numeric/source
tuples. Remove forced sparse-report candidate padding only if justified, with
downstream contract and broad-report coverage tests. Reuse E16's fact contracts
and all grounding/readiness safeguards. Inspect affected real-report output
and baseline deltas. If unproven, make no production change.
Record verification and commit/push the smallest proven change.
```

**E18.3 — Analytical selection**

```text
Implement E18.3 only if repeatability evidence supports a selection defect.
Read AGENTS.md and E18. Reuse the existing editorial plan, candidate set,
source identities and selectors; fix only observed drift or inconsistent
downstream re-selection. Avoid duplicate P17/ARCH-B selection architecture and
complex deterministic rankings where semantic judgment is better.
Compare same-evidence repeated runs for stability, coverage, factual fidelity,
editorial depth, cost and latency; inspect final prose. Revert ineffective fixes.
Commit and push the verified change and its retained evidence.
```

**E18.4 — Validation and full verification**

```text
Implement E18.4 after the preceding stage gates. Read AGENTS.md and E18.
Recheck fixed claim/evidence pairs for validator inconsistency; fix only proven
false-positive root causes using existing deterministic checks and semantic
validators. Keep fail-closed true factual violations, E13 scoped promotion and
all readiness safeguards. Run the frozen-five independent before/after evaluation
with existing tools, inspect outputs and record first-pass/repair/readiness,
quality, cost, speed, source identities and exact commits. No WordPress writes.
Do not claim stable or improved quality without comparative evidence.
Commit and push the verified changes; update E18 status only if all gates pass.
```
**P1 verified-grounding recovery diagnostics — 2026-10-25 (`1d496ece`):** The
existing grounding validator already produced actionable public-item IDs, but
the shared structured-output recovery allowlist dropped
`missing_or_ambiguous_public_item_ids`, `unknown_item_ids`, and `item_ids`.
The correction retains those bounded safe identifiers and the missing-public
item count without changing grounding rules, prompts, schemas, or the bounded
retry sequence. Provider-free regressions prove a missing public verdict can
be repaired on the existing single model-repair attempt and that terminal
exhaustion remains fail-closed. The retained Adjust batch-04 run remains
historically indeterminate: its primary response was parse-valid but failed
persisted grounding acceptance, while both later responses were invalid at the
8,192-token output cap; the original coverage IDs were not retained. No live
effectiveness or cost improvement is claimed. E18 remains **Active/PARTIAL**.

**P1 grounding recovery output budget and feedback correction — 2026-10-25:**
The governed primary grounding cap remains 16,384, and the shared structured
recovery family plus its explicit model-repair and regeneration policies now
resolve to the same 16,384 cap. The existing explicit repair effort is aligned
to medium; no prompt, schema, validator, retry-budget or publication behavior
changed. Provider-free contract tests prove that the prepared bundle's cap,
policy hash and execution identity reach `OpenAIJSONPromptRequest` and the
provider's `max_completion_tokens`, while a smaller call-site value cannot
override the governed policy. The cap is part of the existing execution/cache
identity.

The empty-repair path now carries the original primary response and exact
validation errors into regeneration, joined with the bounded repair failure;
non-empty repair behavior is unchanged. Terminal recovery retains the original
primary and final error classes through existing bounded diagnostics. Focused
and affected tests passed **576**; Ruff and formatting passed. The full mypy
gate remains locally blocked by the protected untracked duplicate source file
and CPython 3.14 assertion. The accepted Adjust baseline was not rerun and no
live provider or publication call was made, so no live recovery improvement or
cost result is claimed. This is a reliability correction, not E17.2 output
compaction; E17 remains Active and broader Step 2 remains **PARTIAL/NO-GO**.

**P1/P2 recovery correction and fresh Adjust verification — 2026-10-25
(`654a5cf1`):** The explicit structured-output repair policy was restored to
low reasoning with the corrected 16,384-token cap. Terminal recovery now keeps
bounded, sanitized primary and final diagnostic context, including safe
actionable identifiers and separate error classes, without retaining raw model
content. Focused checks passed 6/6 and the affected provider-free cohort
passed 579 tests; hosted CI run 40199401059 passed tests, type, lint, schema,
mutation and release-evidence gates.

One fresh isolated Adjust Mobile App Trends 2026 verified-facts run from the
producer SHA completed with 75 calls, 707,174 input tokens, 115,340 output
tokens, 49,725 reasoning tokens, `$0.147414`, and 1,001.563 seconds. It
admitted 17 verified facts, produced five final insights, and passed grounding,
editorial quality and publication readiness without publication or canonical
mutation. Compared with the accepted, not-rerun baseline (74 calls,
831,132/142,426 input/output tokens, `$0.168355`, 1,063 seconds, 19 facts),
cost fell 12.44% and duration 5.78%; the two-fact roster difference is
recorded as stochastic and not attributed to the recovery correction. No
structured-output recovery occurred, so live recovery effectiveness and the
historical batch-04 trigger remain unproven. Direct PDF review found no
unsupported material claim in the final artifact; three unsupported
intermediate findings were correctly rejected. E17 remains Active, E18
remains Active/PARTIAL, Step 2 remains PARTIAL/NO-GO, and Step 3 remains
unstarted/not ready. Full measurements and artifact paths are in the Step 2
evidence report.

**P1 editorial-selection quality and fresh Adjust funnel — 2026-10-25
(`83870a1c`):** The retained empty Adjust candidate checkpoint is now
explained as an accepted, parse-valid model abstention followed by the
evidence-backed fallback; the new audit records model, fallback and selection
counts. Exact provider-free replay of the retained findings improved bounded
fallback coverage across admitted sections, and verified plan remapping now
accepts section references only through original findings that map to admitted
canonical facts. One fresh isolated Adjust run admitted 24/24 visual facts and
produced five final insights, but failed the existing grounding gate because
one qualitative rewrite called supported installs “acquisition”. It used 84
calls, 983,264 input tokens, 134,403 output tokens, `$0.182050`, and 1,098.765
seconds; no publication or canonical write occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full ledger and artifact paths are in the Step 2
evidence report.

**P1 autonomous candidate recovery and fresh Adjust verification — 2026-10-25
(`5182502d`):** The empty/missing candidate root is now recoverable through
the existing bounded model-repair/regeneration path when eligible evidence is
sufficient; findings fallback remains conditional and fail-closed. The
interpretation-only regeneration boundary keeps canonical evidence available
for targeted wording repair, while factual/metric failures still quarantine.
The selection cache version advanced to 13. One fresh isolated Adjust run
returned 8 model candidates, invoked no fallback or recovery, admitted 7 facts
and quarantined 1 conflicting fact, then produced five final insights. It
completed with 53 calls, 566,731 input tokens, 118,909 output tokens,
`$0.135151`, and 831.0 seconds; grounding, validation, public editorial
quality, and publication readiness passed with no publication or WordPress
write. Direct full-PDF review found no material factual or editorial defect in
the five final insights. This closes the P1 candidate-generation/recovery
correctness slice, but does not prove repeated live selection stability; E18
remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full evidence is in the Step 2 report and its
candidate-recovery supplement.

**Selection-coverage correction evidence — 2026-10-25:** The follow-up
`e0e7cb22` change separates the two-insight minimum from the five-insight
editorial target, bounds short-roster supplementation at six-to-eight
opportunities using existing fidelity-approved findings, resolves section-ID
theme coverage through original findings, and preserves explicit verified
final-model selection without padding. Post-admission diagnostics recorded
five planned themes, four supported themes, one lost optional theme, no lost
central theme, and seven admitted alternatives. The one fresh corrected Adjust
run returned eight model candidates, used no fallback, admitted seven facts,
quarantined one conflicting cross-platform fact, and selected five final
facts. It used 56 calls, 545,144 input tokens, 113,908 output tokens,
`$0.125492`, and 924.187 seconds; validation passed. Readiness recorded an
internal `verified-fact:` public-identifier leak, fixed deterministically in
`8bd2b15f`; provider-free rerender then reported zero leaks and zero editorial
blockers. The provider-backed readiness record was not overwritten and no
second live run was made. This supports the deterministic correction but does
not establish repeated live selection effectiveness; E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

**Final insight-coverage correction evidence — 2026-10-25
(`3eb0eadc`):** The selector now resolves editorial themes through original
findings and supported canonical evidence IDs, bounds supplementation to the
strongest six-to-eight eligible opportunities, and applies one shared
verified final-selection coverage check to serial/DAG/cache paths. Selection
identity advanced to `evidence_backed_shortlisting:15`. Focused affected
coverage/regeneration/quality tests passed 348; formatting, Ruff, mypy,
architecture imports, and generated-documentation checks passed.

One fresh isolated frozen Adjust run used 51 calls, 645,698 input tokens,
103,218 output tokens, `$0.135208`, and 782.212 seconds. The model candidate
roster was empty after three structured-output attempts and exhausted recovery;
the existing evidence-backed fallback supplied and retained seven candidates,
which is now explicitly distinguished from model success. Five were admitted,
two quarantined, and five final claims passed validation and publication
readiness. Two of seven post-admission themes were supported, five optional
themes were lost, and no central theme was lost or omitted at final selection.
Full-page review confirmed the final pages, metrics, periods, qualifiers, and
provenance. Compared with the latest corrected 56-call baseline, this run had
five fewer calls, 100,554 more input tokens, 10,690 fewer output tokens,
`$0.009716` higher estimated cost, and 141.975 fewer seconds; the differences
are stochastic and do not establish live selection improvement. Cached-token
breakout was not retained in the compact result. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. This evidence does not close the repeated-run/live
selection gap or authorize Step 2/3 promotion.

**Candidate recovery diagnostics and corrected fallback — 2026-10-25
(`492b85a9` / `163ecfe2`):** The empty Adjust candidate checkpoint is now
explained by bounded diagnostics: the provider returned a present list root,
but all 11 primary, 6 repair, and 6 regeneration candidates normalized to
location-only `source:page:*` references and failed the existing evidence
contract. The existing three-attempt recovery remained bounded and the
fidelity-approved fallback supplied six safe candidates. Selection identity is
`evidence_backed_shortlisting:17`; the candidate pool bound now covers model
and fallback paths, and canonical `evidence:findings:` ID handling restores
four eligible fallback theme opportunities without fuzzy merging or quota
padding. One fresh isolated Adjust replay used 48 calls, 626,134 input tokens,
124,280 output tokens, `$0.138615`, and 807.477 seconds; it evaluated/admitted
6/6, produced six final insights, passed validation and all 16 readiness rules,
and made no canonical or WordPress writes. Full-page review found no material
factual or editorial defect. The provider still failed to produce usable model
candidates in this one stochastic run, so live selection effectiveness remains
unproven; E18 stays **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, and Step 3
**unstarted/not ready**. See
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Candidate evidence-ID authority and multi-fact fidelity — 2026-10-26
(`c45dbfed` / `1c7164f2`):** Insight candidates now receive the complete
eligible factual evidence-ID vocabulary, including secondary `evidence_ids`,
and candidate validation rejects DocMap, page-label, unsupported, unknown, or
ambiguous references before shortlisting. Existing verified grounding tests
confirm that linked multi-fact claims preserve complete metrics and
provenance, while missing secondary facts fail closed. The one fresh isolated
Adjust run used 53 calls, 619,294 input tokens, 138,957 output tokens,
`$0.147772`, and 879.368 seconds; it produced seven model candidates plus one
fallback supplement and selected six candidates, but failed later at
`regeneration_evidence_rebind_unresolved` because authoritative
`verified_facts` spans were not admitted by the targeted rebind boundary.
`1c7164f2` fixes that boundary and adds integration regressions for verified
fact pages while preserving DocMap rejection. The provider run was not
repeated after the correction; no live post-fix quality claim is made. The
focused affected suite passed 613 tests, with changed-file Ruff F/format and
targeted mypy passing. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full evidence
and artifact paths are in
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Targeted P1 reliability hardening — 2026-10-27 (`c5439d19`):** Current
grounding recovery already preserves bounded actionable coverage diagnostics,
uses exact retained semantic reuse, discards sibling results on failed
subdivision, and keeps findings fallback bounded and fidelity-approved. New
injected-provider regressions cover successful subdivision, persistent split
failure, and invalid retained classification; the affected suite passed 204
tests and Ruff, contract schemas, architecture imports, forbidden patching,
and full-repository mypy passed. A fresh isolated verified-mode run over
Deloitte, Algolia, and Emplifi admitted 18/18 visual facts, produced five
final insights per report, passed validation/readiness 3/3, used 174 provider
calls and `$0.448760`, and recorded no unsupported/unresolved retained claims,
publication writes, or operator intervention. Deloitte and Emplifi exercised
bounded repairs; Algolia did not require recovery. The ten-report cohort was
not run, so E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Detailed
source-page review, recovery audits, and artifact paths are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### Semantic-authority five-root-cause reconciliation — 2026-10-31

The current slice closes the five demonstrated semantic-authority defects at
their existing boundaries: contradictory entailed/protected-fact grounding
responses fail closed (`grounding_validation_output:2.1`); final independent
editorial review is merged into the validation snapshot consumed by readiness;
source-bound metrics are no longer rejected by numeric-text matching; valid
visual overflow is assessed through existing bounded batches or recorded as
unassessed; and cross-report evidence uses stable round-robin source diversity
with explicit incomplete coverage. The focused affected command passed
**428 tests, 7 deselected**; changed-file Ruff/formatting, full mypy with zero
tracked errors, and the prompt-fixture gate passed. The prompt corpus remains
at 113,206 tokens and `$0.024974`.

The retained 15-case/39-variant replay remains provider-free and has no
current-SHA frozen-five PDFs or artifacts available for independent inspection,
so no live editorial-quality or real-report improvement is claimed. E18 stays
**Active/PARTIAL**, Step 2 stays **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. No publication or WordPress write occurred. Full
root-cause evidence and the exact limitation are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

Hosted run `41216218560` on `2e503304` passed the static/policy gates and
mutation partition 1, but the default suite ended with **7,841 passed, 469
failed, and 1 skipped**. Mutation partition 0 failed its unmutated
`_artifact_generator/generation.py` target suite, so `release_evidence`
correctly blocked. No coverage/release bundle, publication, or WordPress write
was produced; this keeps E18 **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, and
Step 3 **unstarted/not ready**. See the Step 2 quality report for the hosted
failure families and clean-baseline comparison.

### Current semantic-authority migration and local verification — 2026-11-01

This slice completes the active migration at the existing boundaries. Material
factuality, entailment, interpretation, recommendation quality, public-editorial
quality, report qualification, category fit, visual significance, and
cross-report semantic agreement remain LLM-owned. Deterministic code retains
only source identity, physical-page/evidence-ID integrity, schema and coverage
contracts, immutable verified facts, exact arithmetic, cache/retry identity,
orchestration, and publication transactions. The targeted PDF correction rejects
only an oversized wrapper geometry case; ambiguous candidates remain available
for multimodal review. Publisher and download classification paths now preserve
model decisions and expose technical screening telemetry instead of making
semantic pre-admission decisions.

Evidence from the exact CPython 3.12 local run:

- Default pytest: **8,311 passed, 2 skipped, 39 deselected, 24 subtests**.
- Coverage: **85.1591% global**, **85.1995% generators**, **86.2372%
  orchestrators**, **84.6411% services**; contracts, control-plane, and all
  configured floors passed.
- Mutation: **65/65 killed** across 16 targets; the taxonomy target remained
  at its existing 75% threshold with no surviving new mutation.
- Full mypy: zero tracked errors across 786 source files. Formatting, Ruff,
  architecture, role/I/O, policy, schema, docs, ledger, runbook, backlog,
  repository-hygiene, and WordPress-subproject checks passed.
- Prompt baseline: regenerated with the existing tool from **113,206 tokens /
  $0.024974** to **113,387 / $0.024992**. The complete delta is validation
  input (**+181 tokens, +$0.000018**), attributable to the semantic-authority
  and missing-evidence instructions. The prompt comparator passes with the
  existing thresholds and pricing.

The retained quality comparator is the remaining local release blocker:
generator coverage is **85.1995%**, below the historical **87.1763%** baseline.
The baseline was deliberately not lowered or regenerated to hide the result;
R3 remains active. No current-SHA provider-backed retained-report run was
available because the frozen-five source PDFs/artifacts are absent at the
required paths. Accordingly there are no live calls, token/cost/latency
measurements, current-SHA editorial outcomes, or publication writes to claim.

**Verdict: PARTIAL.** The semantic-authority implementation and focused/full
unit/static/mutation/floor checks are green, but the retained generator
non-regression gate and live report-quality evidence remain open. Step 2 stays
**PARTIAL/NO-GO** and Step 3 remains **unstarted/not ready**.

The hosted mutation partition also identified an intentional PDF benchmark
roster change from the visual-recall correction. The repository benchmark tool
refreshed the four exact fixture rows without changing their PDF hashes:
Capgemini **12→28**, IAS **13→86**, Julius Baer **13→20**, and Global Food &
Drink **0→3** candidates. The follow-up local benchmark passed all four rows
with matching signatures, zero degraded pages, and no runtime failure. This
baseline update records deterministic candidate recall for multimodal review;
it does not relax semantic validation or prove live editorial quality.

Hosted CI run `41282490348` on `10906a99` subsequently passed the full hosted
test job (**8,312 passed, 1 skipped in 461.98s**), both mutation partitions, and
the refreshed PDF benchmark. The release-evidence job stopped only at the
retained quality comparator: global, orchestrator, and service coverage passed,
but `src/generators` remained **85.1995%** against the retained **87.1763%**
baseline. The baseline was not lowered. The release result remains
**PARTIAL/NO-GO**, R3 remains active, and no current-SHA provider-backed report
run or publication write occurred. Hosted evidence is recorded in the Step 2
quality report.

### Verified authority and cross-report contract closure — 2026-11-01

This provider-free slice closes the demonstrated P0/P1 authority gaps at the
existing producer/contract/consumer boundaries. Public editorial item verdicts
now reject pass/fail severity and repair-field contradictions, failed or
nonpublishable persisted review reports become blocking validation issues, and
malformed review payloads remain fail-closed. Verified analytics are projected
from the canonical `VerifiedAuthorityContext` and complete metric objects, not
discovery findings or legacy quote candidates. Cross-report selection requires
explicit verified source lineage (identity, PDF SHA-256, fact digest, authority
mode, and eligibility); stale or legacy rows remain diagnostic-only. Checkpoint
reentry validates the retained snapshot before render, and source identity
matching is exact except for SHA hex case.

The reports database contract is advanced additively to schema v32. Focused
authority, analytics, cross-report, checkpoint, public-editorial, schema, and
regression tests passed; the full local and hosted results are recorded in the
Step 2 quality report for the final commit. No provider call, PDF acquisition,
canonical artifact mutation, publication, or WordPress write was performed.
This evidence supports the deterministic correction slice only: E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending current-SHA source-report editorial evidence.

Hosted CI run `41321929178` for commit `38b0e6d7` subsequently passed the
tests, both mutation partitions, and `release_evidence` with zero unwaived
issues. Its release-evidence bundle is retained at
<https://github.com/mbrakker/marketlense/actions/runs/41321929178/artifacts/13089054717>.
The staging REST step was skipped by its existing guard; no provider-backed
report run or publication write occurred.

### Cross-report authority, eligibility, and publication safety — 2026-11-01

The final deterministic correction slice adds the missing authorization and
lineage checks at the existing projection, read, orchestration, package, and
publisher boundaries. A cross-report package is publishable only when its
machine publishability result is explicitly bound to the exact selected
reports, theme, source-authority snapshots, and final bounded evidence count.
Diagnostic mode, missing authorization, stale/ineligible sources, and failed
validation remain non-authorizing; the publisher rejects these packages before
settings, WordPress lookup, media, checksum/idempotency, or write work. Dry-run
is therefore a blocked diagnostic outcome rather than a publication bypass.

Normal and verified source projections now require an actual passing validation
status and non-blocking severity. Verified reads preserve unbound claims and
quotes for diagnostics but exclude them from canonical evidence/vector classes;
findings and metrics require canonical fact/evidence IDs, complete metric
context, consistent source identity/PDF/digest, and valid physical page/span
metadata. Briefing source freezing uses the same eligibility flag, so an
ineligible projected report cannot satisfy a frozen multi-source opportunity.

Focused provider-free regressions cover these boundaries in the projection,
cross-report read, package/publisher, and workflow-queue tests, including
valid multi-page rows, malformed metric context, conflicting report/source
lineage, authorization mismatch, diagnostic/override behavior, signal
compatibility, and briefing freezing. This is deterministic contract evidence only: no
provider call, PDF acquisition, canonical artifact mutation, publication, or
WordPress write occurred. E18 remains **Active/PARTIAL** and Step 2 remains
**PARTIAL/NO-GO**; current-SHA real-report quality and broader stability gates
remain open.

**Follow-up authority correction — 2026-11-01 (provider-free slice based on
`242a957d`):** The remaining P0/P1/P2 cross-report boundary defects are
corrected without adding a validator, model stage, service, or publication
path. Direct/legacy Signal fallback is now reviewable but blocked; frozen
Signal generation requires an approved candidate group, exact manifest
SHA-256, current projected source rows, eligible sources, and unchanged
evidence. The additive Signal projection contract carries the manifest
checksum so the publisher can reconcile the same immutable authority.

Briefing publishability and the publisher both require a passed final
validation result, even when the legacy compatibility flag is false. Failed
artifacts remain available for generate-only/diagnostic workflows. The
cross-report idempotency material version is 2.2 and includes release-policy
fields; cached live outcomes recheck the current live-publication setting.
Final source diversity is measured from bounded evidence contributors rather
than selected inventory. Unknown authority modes, malformed qualified source
identities, and verified analyst quote/claim pages outside their canonical
finding binding are rejected or retained as diagnostics with explicit reasons.

Focused provider-free regressions passed for the new unit and integration
boundaries, together with the affected Signal, cross-report, analytics-store,
generator, and publisher suites. No live LLM, browser, PDF cohort,
canonical-artifact mutation, publication, or WordPress write was performed.
This proves the deterministic authority correction only; it does not claim
current-SHA real-report semantic/editorial acceptance. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

### Final publication freshness and semantic authority corrections — 2026-11-02

The queued publication boundary now replays current Signal candidate/evidence
projections and exact Briefing source reports after approval and package
checksum validation, before any WordPress lookup or write. Source eligibility,
content hashes, authority mode, qualified identity, PDF SHA, and verified-fact
digest must still match the approved package. Manual approval cannot bypass the
same hard preflight used by automatic approval. Signal extraction remains
blocked/held with `signal_semantic_review_pending`; no reviewer transition was
fabricated, so this slice does not satisfy the Step 3 autonomy prerequisite.

The existing cross-report synthesis response now persists model-owned
`metric_comparison_assessment` authority with exact metric/evidence IDs,
rationale, uncertainty, and explicit comparison status. Missing, malformed, or
unresolved assessments fail closed; lexical normalization phrases are audit
telemetry only. Cross-report idempotency material version `2.3` invalidates
older cached candidates. The crop-refine executor waits for running workers at
shutdown, correcting the reproduced closed-stream logging race without reducing
parallelism.

Provider-free verification on the final local tree: focused authority tests
`186 passed`, crop-refine selection `31 passed`, full CPython 3.12 suite
`8,396 passed, 2 skipped`, coverage and quality non-regression passed, both
mutation partitions passed across 17 targets, and the prompt-fixture gate
passed. The approved prompt baseline is `114,247` tokens / `$0.025078` versus
`113,900` / `$0.025043` before the structured authority field: `+347` tokens
(`+0.30%`) and `$0.000035` (`+0.14%`) overall; the only changed family is
`cross_report_analysis`, `2,468 → 2,815` tokens and `$0.000607 → $0.000642`.
No provider, PDF, acquisition, canonical, publication, or WordPress write was
performed. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** pending current-
SHA source-report quality evidence and the missing Signal semantic review.

Hosted verification for the committed tree passed in [run 41409138503](https://github.com/mbrakker/marketlense/actions/runs/41409138503)
at `57c32e99`: tests, both mutation partitions, and `release_evidence` were
green; the retained release bundle is [artifact 13124703789](https://github.com/mbrakker/marketlense/actions/runs/41409138503/artifacts/13124703789).
This confirms repository gates only. It does not add provider-backed report
quality evidence, change the Step 2 **PARTIAL/NO-GO** verdict, or satisfy the
missing Signal semantic-review transition.

**Current verified-report evidence — Capgemini v76 (`a4203213`):** A fresh,
Luna-only isolated execution completed automated first-pass readiness with 7 of
8 visual candidates admitted, seven insights, no artifact repairs, two
structured-output recoveries, 185 provider calls, 2,818,361 input and 387,809
output tokens, estimated $0.481844 and 2,162.438 seconds. No publication write
occurred. The generated date was grounded; the earlier incorrect `2026` data
period was not displayed. This different generation does not establish that the
previous error was corrected on identical input. Source inspection found the
reviewed figures broadly supported, but the rendered core signal leads with a
methodology sentence and the assistant adoption candidate was quarantined.
Independent editorial acceptance and current-SHA cohort repeatability remain
open; automated readiness is not the final acceptance verdict.

Hosted CI run 48631764273 for `a4203213` exposed a legacy direct caller missing
the new optional time-period argument and three test modules over the existing
1,000-line ownership limit. The follow-up preserves the caller default and moves
the new regressions to dedicated test files without changing the assertions;
248 relevant tests passed locally. Full hosted gates must be rerun on the
follow-up commit. Existing approval identities are unchanged.

The retained v76 lead insight contained the substantive 74%/71% finding after
standalone methodology sentences; rendering uses its first sentence for the
core signal. The existing final-insights writer is now instructed to lead with
the substantive finding while retaining material scope and qualifications.
This changes no selection or factual validator. Its effectiveness and editorial
quality require a fresh integrated run; the retained v76 output cannot prove it.
The quarantined assistant-use candidate passed both initial visual assessments,
then the independent comparison requested a revision; its response was not
retained. The second correction inaccurately said the 54% satisfaction base
was unspecified and was rejected. The precise first-comparison rationale is
unavailable, so the first rejection cannot be classified as erroneous.

**Current verified-report evidence — Capgemini v77 (`6b617707`):** A fresh
Luna-only run (`C:/v77/fr-t52hkyaf`) failed readiness after initial grounding
found four issues and the first repair terminated with
`artifact_final_insight_observation_binding_ambiguous`. It admitted six of eight
visual candidates, generated six insights, made 196 provider calls, consumed
2,933,466 input and 395,519 output tokens, cost an estimated $0.493318, and took
2,022.641 seconds. There were no publication writes. The initial lead insight
began with its specific 74%/71% finding and retained the study scope later;
no final HTML was produced, so this is not end-to-end editorial acceptance.

The original PDF's Figure 6 maps 7%, 14%, and 12% to 2023, 2024, and 2025.
The admitted verified fact's statement incorrectly said 12% was down from both
14% and 7%, while its structured trend correctly said 12% was above 7%.
Grounding rejected this internal contradiction. A two-control retained-input
Luna comparison under the prior prompt accepted that contradiction and returned
unresolved for a corrected statement; under the revised prompt the contradiction
was rejected and the corrected statement supported. These four calls consumed
13,932 input and 6,081 output tokens at an estimated $0.004433. This is a
component result; independent full-pipeline acceptance is still required.

A visual assessment also rejected an `18+` paraphrase of `over age 18`, and a
second candidate was rejected for not explicitly disclaiming an unstated
item-level base. The updated verifier asks the model to judge whether a boundary
or omission changes meaning, while still rejecting unsupported bases and
material population changes. A three-call Luna probe accepted both source and
18+ wording and rejected an invented France-only population; it cost $0.005649.
A separate six-call probe using freshly read original pages accepted the retained
selective-spending correction and marked an invented item-level base unresolved;
it cost $0.009818. These are reconstructed component checks, not exact replays
of every original verifier input.

The repair failure occurred because regenerated candidate data lost its embedded
verified-fact marker, causing legacy composite-observation matching. The verified
repair path now restores factual fields on regenerated candidates from their
previous source-bound candidate, keeps untouched candidates unchanged, and passes
verified-mode authority into eligibility. A replay of the retained failing
candidate confirmed that a forged value and evidence were restored while an
untouched candidate was identical. Visual admission cache policy advances to v15.
Existing historical approvals are unchanged. The issue fixes have focused tests
and provider-backed controls, but fresh integrated acceptance and same-SHA
Activate/Capgemini runs remain open; the objective remains **PARTIAL**.

**Same-revision Luna cross-report run — `fe47da4b`:** Fresh isolated Activate
and Capgemini executions are retained under `C:/v79/fr-ds8s6449`. Activate
failed readiness after one repair (593 calls, 3,390,944 input / 647,610 output
tokens, $0.628765, 3,535.593 seconds). Initial issues included an incomplete
report-wide period, an insufficiently supported cross-forecast relationship,
and two weak or unsupported implications. The repair candidate fixed targeted
items but was rolled back after revalidation newly flagged an unchanged summary
sentence and an unchanged implication; other article context had changed, so
those differences require investigation rather than automatic attribution to
model variability. No Activate HTML was produced.

Capgemini reached automated readiness after one repair (244 calls, 4,081,608
input / 537,451 output tokens, $0.623724, 1,951.704 seconds); HTML is retained
at `C:/v79/fr-ds8s6449/members/r1/ia-8m7109rq/output/final-web-version-report-consumer-trends-2026-pdf.html`.
The first grounding pass correctly caught a stronger `unannounced` formulation
and an omitted synthetic-influencer subject. An independent source check found a
material unresolved conflict: physical page 5 says trust in synthetic influencers
`remains low at 52%`, while physical page 36 says 52% do not trust them. The
admitted fact cited pages 5 and 64, and the HTML repeats page 5's ambiguous
statement without the conflicting detailed-page qualification. Automated
readiness therefore does not establish independent factual acceptance. The HTML
also repeats the lead finding on several surfaces; assess editorial quality and
all remaining claims after resolving the source conflict. The prior 12%/7%
delivery comparison was not present in the visible candidate roster, so this
run does not exercise that exact fix. No WordPress publication occurred.

Hosted CI for this commit passed both mutation partitions but failed three
stale test expectations requiring Astra; release evidence consequently failed.
The production configuration intentionally routes the two affected tasks and
their recovery to Luna at high reasoning. Tests must assert the new route
without dropping recovery, reasoning or pricing checks. Overall cross-report
acceptance remains **PARTIAL**.

**Related-source retrieval and comparison follow-up:** The previous independent
review's description of pages 5 and 36 as a definite contradiction was too
strong: page 5's wording does not explicitly identify whether the 52% is trust
or distrust, while page 36 explicitly says distrust. The detailed page can be
read as clarifying the summary, but the ambiguity still requires disclosure or
an independently defensible interpretation; automated readiness alone is not
an independent acceptance. A retained-input investigation found that page 36
was not supplied to the original visual admission because page 5 already looked
sufficient. Candidate-specific DocMap navigation now proposes one related page
for visual inspection, without treating navigation or text matching as factual
authority. A structured consistency field also prevents a comparison labelled
supported from accepting its own explicit unresolved material conflict.

Real Luna-only probes selected page 36. Two integrated replays respectively
verified the detailed 52% direction and returned unresolved; a fixed-source
comparison likewise varied on that direction. A scoped 66% awareness control
was supported. This demonstrates retrieval and fail-closed contract behavior,
not consistent semantic resolution or improved end-to-end acceptance. The
latest diagnostic, reading and fixed-comparison ledgers together recorded 19
calls costing $0.028544; the navigation integration ledger contains 14 calls
costing $0.022558 across its executions. Further independently reviewed cohort
outputs are required, including evaluation of whether the additional context
causes avoidable coverage loss. Existing approvals are unchanged.

**Broader frozen-cohort investigation — `b470b103`:** Three fresh isolated
executions are retained at `C:/v80/fr-fm283cw3`. KPMG failed before HTML when
an independently challenged coverage assessment returned an invalid binding:
132 Luna calls, estimated $0.208089, 1,032.859 seconds. The exact rejected
response was not retained. Reuters and Adjust passed automated readiness after
one repair each, but independent cover inspection found wrong public titles:
Reuters displayed `JANUARY 2026` and Adjust displayed `2026 edition REPORT`.
Their four and eight insight headings respectively contained 762–1,330 and
362–737 characters. Thus neither automated pass establishes independent
publication-quality acceptance. Reuters' reviewed source charts and the
repaired Adjust CPI implication were source-consistent in the portions checked;
the complete HTML remains incompletely audited. No WordPress write occurred.
The earlier Capgemini HTML also retained `unannounced` in distribution copy
where its source says `without clear notice`: grounding rejected that stronger
wording in the summary but a separate semantic verdict accepted it in the
distribution sentence. This is a confirmed inconsistency between semantic
assessments, and remains open for retained-input investigation with controls.
An existing source comparator accepted the unsupported sentence twice and a
source-faithful control twice. A focused page-only comparison with an explicit
counterexample instruction rejected the unsupported sentence twice and
accepted the control twice; with the full retained fact and reading, the same
instruction accepted it once and returned unresolved once, while both controls
passed. Sixteen Luna calls across these probes cost an estimated $0.008419.
The focused result is insufficient to change production validation or claim
that the factual defect is resolved.

**KPMG focused rerun — `1efffd5b`:** The fresh run in
`C:/v81/fr-l7oqsazs` failed before HTML after 125 Luna calls, estimated
$0.198664 and 992.921 seconds. Its optional coverage challenge produced a
different inner error, `artifact_final_insight_coverage_invalid`, rather than
the previously observed invalid-binding error. The provider response was not
retained, so the exact invalid condition is unknown. The existing resolver
test demonstrates one possible cause: a refutation cannot clear another
uncovered theme. The challenge fallback now retains the original incomplete
assessment for either observed validation class; it never accepts the
refutation or suppresses provider and budget errors. Focused integration and
test-ownership checks pass. The long-heading and Capgemini semantic issues
remain open, and no independent cohort acceptance is claimed.

The source-title resolver now excludes a standalone month-and-year as a title
and routes an ambiguous sentence-case cover fragment followed by an edition and
generic label to the existing visual identity resolver. On retained PDFs,
Reuters resolves deterministically to its actual cover title; one Luna visual
replay resolved Adjust correctly (one Luna call, estimated $0.000568). These
focused results do not replace fresh
end-to-end runs. The optional KPMG coverage challenge now preserves its
original incomplete assessment when that specific structured binding fails;
the existing repair and validation paths still decide the outcome. Visual
admission rechecks the comparison's source-consistency field and invalidates
the prior admission cache version.

Reuters' isolated usage database recorded 217 Luna calls and estimated
$0.617110; a separately attributed embedding call cost $0.000050. Its exported
JSONL was overwritten with unrelated records because claim embedding forwarded
the isolated export paths but defaulted to a different usage database. The
workflow now propagates the configured usage-database path alongside both
export paths. Existing historical approvals and unrelated state were not
rewritten. The `b470b103` hosted run failed its stale schema snapshot gate;
the snapshot is regenerated with the contract changes. This work remains
**PARTIAL** until focused regression, fresh cohort runs, independent source
review and full hosted CI establish the required behavior.

**KPMG focused rerun — `843092e8`:** The fresh run in
`C:/v82/fr-grxfcs7d` failed closed before HTML after a targeted semantic
coverage repair: the assessment still reported a material gap in the M&A
pipeline finding, although all planned themes were projected as covered.
The recorded diagnostics do not retain the exact disputed wording, so they do
not establish whether the gap was genuine or an inconsistent semantic verdict.
The run used 135 Luna calls, estimated $0.244523 and 1,192.219 seconds. No
publication write occurred. Hosted CI for this revision passed all jobs.

Separately, the original KPMG cover demonstrated that a month-and-year line
followed by a split year-led title was incorrectly accepted as `2026 Global`.
That structurally ambiguous layout now reaches the existing visual title
resolver. A focused original-PDF replay resolved `2026 Global M&A Outlook`
using one Luna call, estimated $0.000440; this is not an end-to-end result.
The material coverage failure and the independent editorial and factual
acceptance gaps above remain open.

**Validated metadata handover:** In the retained Reuters run, grounding rejected
`Data period: 2026` and the promoted analysis snapshot correctly removed it,
but the final HTML still displayed it. The analysis orchestrator applied the
promoted override only to its normalized payload while downstream rendering,
metadata persistence and restart consumers could read the older selection
payload. The handover now copies successfully promoted identity overrides into
the downstream payload without mutating the completed selection; rejected
repairs remain unchanged. Focused orchestration and render tests cover both
promotion and rollback, including a stale database period. Fresh provider-backed
verification remains necessary; existing approvals were not rewritten.

The retained Adjust candidate audit also recorded ten available opportunities
and a target of ten, while verified discovery requested six to eight and its
provisional path did not supplement the eight returned candidates. A source
theme concerning AI maturity remained unresolved. Verified discovery now
receives the existing candidate-pool target and may propose up to that many
distinct evidence-bound opportunities without padding. A larger pool is not
proof of better selection; provider-backed coverage and quality remain to be
measured. An exploratory Activate/Capgemini run on `fcd39588` was stopped after
276 Luna calls (estimated $0.076817) when the metadata handover defect was
confirmed. It produced no acceptance result or WordPress write; the user's ZIP
was restored and verified byte-for-byte.

**KPMG production extraction — `c2c8b6e7`:** The fresh run in
`C:/v84/fr-iswy40p8` exposed a limit in the earlier cover fix: the production
extractor joined the publisher line and month, so the cover was still resolved
as `2026 Global`. Its ten model candidates led to seven visual admissions and
three quarantines, compared with eight admissions from eight candidates in the
previous run. The first attempt progressed past the earlier theme-coverage
point, but then a provider connection error in cover generation caused an
analysis retry. A separate visual request timed out after its configured 600
seconds. Because the title was already known to be wrong, the diagnostic retry
was stopped; no HTML acceptance result or WordPress write was produced. The
isolated usage ledger recorded 165 Luna calls and estimated $0.319475; any
provider charge for timed-out requests is unavailable. The unrelated ZIP was
restored and verified.

The exact retained production cover text now triggers the existing visual title
resolver for a year-led fragment followed by a title-bearing continuation. A
focused replay using that text and the original PDF resolved
`2026 Global M&A Outlook` in one Luna call, estimated $0.000433. Complete and
split title controls pass. This is a focused source-boundary result, not a new
end-to-end acceptance or evidence that the larger discovery pool improves
editorial quality.

**KPMG fresh execution — `9f48c874`:** `C:/v85/fr-m9mgdfo4` produced HTML
and passed factual/editorial validation, but failed publication readiness
because no canonical category or accepted explicit abstention was retained.
It used 161 Luna calls, estimated $0.336506, 1,210.703 seconds and no automatic
repair. The production source checkpoint resolved the complete cover title.
Five of six provisional candidates were visually admitted and one was
quarantined. The five finding headings are 579–895 characters long, the core
signal is repeated, and the article remains short of independent premium
editorial acceptance. A partial source check confirmed the report-wide survey
scope on physical page 4 and the 2025 momentum and 2026 expectations on pages
5 and 7. Visual inspection also confirmed the corporate/PE mean-deal mapping
on page 15 and the qualitative manufacturing and AI claims on pages 35 and
39. The article omits the page 8 finding that 56% expected a higher 2026
pipeline, limiting its quantitative depth; a complete material-claim audit
remains outstanding. No WordPress write occurred.

The category model rejected its five proposed categories with explanations but
left every rule status `not_evaluated`. The orchestrator treated that as a
completed empty selection; readiness correctly required a supported category
or an explicitly evaluated abstention. Incomplete no-category decisions now
enter the existing one-attempt category repair, whose prompt requests the same
semantic rule fields as the initial fit. A still-incomplete result fails closed;
an evaluated all-rejected result uses the existing audited abstention. A
retained-context Luna replay made one call (12,393 input and 965 output tokens,
estimated $0.001722) and returned five explained, evaluated rejections. This
focused replay does not establish end-to-end readiness or editorial quality.
