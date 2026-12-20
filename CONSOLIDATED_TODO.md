# Consolidated TODO — canonical MarketLense backlog

**Current acceptance sequence:** [Seven staged process boundaries and acceptance scorecard](docs/backlog/A-autonomy.md#staged-process-acceptance-scorecard). SG1 is the active boundary; downstream work and final integration remain unaccepted until their required stages pass.

**Last structural consolidation:** 2026-10-11. **Status baseline:** 2026-10-08, as recorded in the archived register; D13 was added as a deferred P2 follow-up on 2026-10-11 (neither date implies a new source, deployment, test, or cohort audit). **Consolidation source HEAD:** `b0f1249f014c270dfd85fa6d7fad9cf71035cb90`. **E17 scope added:** 2026-10-11 based on code inspection and the retained 2026-10-06 provider profile; no new report execution is implied. **E18 scope added:** 2026-10-11 as an unverified four-stage stability proposal; no new model run or quality result is implied. **R8 scope added:** 2026-10-11 from a targeted static Windows path audit, without native reproduction at proposal time. PATH-01 was implemented and verified on the source branch through mailbox artifact-identity, race-safety, and ZIP rollback-safety producers `f2a87e6e`, `66d0aab1`, and `c19773b3`; it was separately reverified on an isolated integration branch based on main SHA `a12dbee50eca5e184eb28a9768f9fb1bb5865f9f`. PATH-02..06 remain open. **D14 scope added:** 2026-10-11 after shared-LLM-boundary inspection and current official subscription-usage documentation; neither OAuth eligibility nor model parity has been live-tested. **R9 scope added:** 2026-10-11 from successful GitHub Actions run timing evidence; R9.1/R9.2 and focused R9.3a/R9.3b are verified, while broader R9.3–R9.4 and the fivefold goal remain open.

This is the **single authoritative status and outcome register**. The five [workstream specifications](docs/backlog/) contain full implementation and Luna guidance, and the [technical proposal index](docs/backlog/proposal-index.md) maps all proposals to one existing owner. Full unchanged backups: [original backlog](docs/backlog/archive/CONSOLIDATED_TODO-20261011-preconsolidation.md) and [original 100-improvement catalogue](docs/backlog/archive/10improvements-20261011-preconsolidation.md). The root [10improvements.md](10improvements.md) is now a compatibility pointer, not a competing backlog.

## Operating rules

- Every canonical ID appears **once** below; only this register determines `Active`, `Closed`, `Deferred`, or `Excluded`. Current status must never be inferred from a technical proposal.
- Every Active ID has exactly one owner specification and its own **Luna prompt**, baseline, implementation sequence and outcome-level acceptance. Implement one verified slice at a time; the linked technical prompts are not permission to reopen closed outcomes or broaden scope.
- Before changes, inspect current HEAD, source boundaries, contracts, relevant `AGENTS.md`, and retained evidence; historical hypotheses and dates must not be presented as fresh verification.
- Evidence for closure belongs in existing `docs/quality/`, `docs/CTO_evidence/` or git history and must name the exact producer SHA/cohort. Do not mark an outcome Closed because one technical slice landed.
- Prefer root-cause fixes and reuse over extra abstractions or validators. Preserve quality, provenance, bounds, safety and publication approval. Follow global `AGENTS.md` for all implementations.

## Execution focus

The register's five workstreams remain the prioritisation lanes, **not** a newly audited ranking. Initial decisions should be evidence-driven: A21 first-attempt reliability, A18/A19 discovery and verified acquisition, E15 semantic crop acceptance, P6 human editorial acceptance, E16 methodology/applicability, and P16/P17 decision-grade composition. Confirm the actual blocker and applicable prerequisites on current HEAD before selecting a slice. No technical proposal is automatically authorised or considered incomplete merely by appearing in the index. E17 is a separately prioritised P1 token/cache-economics outcome: implement its measurement slice first, while preserving the higher-priority correctness and autonomous-MVP gates. E18 is a P1 first-pass analytical-stability outcome: diagnose repeated-run and fixed-input validator variation before authorising its subsequent behavioral stages; reuse A21/E13/E16/P17 evidence and owners. R8 is a P1 Windows-path reliability outcome with five P1 producer/consumer slices followed by one P2 residual audit; do not rewrite already-protected paths. R9 is a P1 CI wall-clock optimisation outcome; preserve full test, mutation, coverage and release-evidence gates while measuring achievable speedup.

| Workstream | Owning specification |
| --- | --- |
| Autonomy / reliability | [A outcomes](docs/backlog/A-autonomy.md) |
| Publishing / editorial | [P outcomes](docs/backlog/P-publication.md) |
| Evidence / analytics | [E outcomes](docs/backlog/E-evidence.md) |
| Engineering / release | [R outcomes](docs/backlog/R-engineering.md) |
| Simplification | [S outcomes](docs/backlog/S-simplification.md) |

## Unified Work Register

| Status | ID | Work item | Current outcome / merge target |
| --- | --- | --- | --- |
| Closed | A1 | Single autonomous supervisor, read-only `PipelinePlan`, and mandatory workflow-control authority | Plan authorization is enforced by CLI/UI control payloads; retained plan run and regression evidence passed. |
| Closed | A2 | Configured run profiles | Seven typed profiles resolve identically through plan, CLI, and UI. |
| Closed | A3 | Workflow-wide remediation-ledger rollout | The 31-workflow coverage matrix, bounded fail-closed reaper, read-only soak, and strict retained evidence passed. |
| Closed | A4 | Quarantine irreparably malformed Drive PDFs | `pdf-integrity-v1`, durable quarantine, and retained-file revalidation are implemented. |
| Closed | A5 | Terminal blocker and avoided-browser-spend route policy | Proven terminal blockers stop unnecessary browser escalation and retain avoided-work evidence. |
| Closed | A6 | Budget-manager closeout and operational proof | Live governed Drive/vector/LLM calls recorded actual use and subsequent calls were stopped before provider I/O at budget limits. |
| Closed | A7 | Budget-aware model routing, compaction, and failure-class fallback | Explicit route policy, anchor-preserving compaction, same-provider fallback, and retained-corpus gates are implemented. |
| Active | A8 | [Compare retained model-call replay bundles](docs/backlog/A-autonomy.md#a8-compare-retained-model-call-replay-bundles) | Comparator/CLI slice and missing-expectation classification fix implemented in `20ac0f406ab14bd5c6cb78ace2a64f7fab3e132e`; evidence below. Keep the outcome Active pending real retained-bundle verification; mapped ARCH-I remains unchanged. |
| Closed | A9 | Canonical report-source identity and publication provenance | Immutable source observations, deterministic resolution, safe projection, and render-only invalidation are implemented. |
| Closed | A10 | Budget-deferred-work recovery and operator requeue | Three proof-bound recovery adapters are enabled; unsupported work remains held. |
| Closed | A11 | Ledger-driven recurring-failure prevention and operator prioritization | Deterministic remediation-opportunity grouping exists and unregistered execution remains held. |
| Closed | A12 | Complete configured model-pricing coverage for spend budgets | Versioned approved pricing, cached-input billing, attribution, and hold-before-I/O behavior are implemented. |
| Closed | A13 | Former recovery/backlog source item | Historical recovery ownership was merged into A10; backlog-source integrity is enforced separately by CI tests. |
| Closed | A14 | Build retained route-economics calibration and proposal tooling | Read-only compatible-cohort route economics and thresholded operator proposals/abstentions are implemented; A19 owns mechanism-level telemetry improvements. |
| Active | A15 | [Complete explicit model-policy coverage and policy-effectiveness evidence](docs/backlog/A-autonomy.md#a15-complete-explicit-model-policy-coverage-and-policy-effectiveness-evidence) | Prove fallback reachability, remove live compatibility-default calls and extend existing effectiveness evidence. |
| Closed | A16 | Durable corpus rehabilitation campaign execution | Review-gated retained-evidence campaigns enqueue idempotent repair work without public writes. |
| Active | A17 | [Calibrate deterministic admission thresholds from retained preflight funnels](docs/backlog/A-autonomy.md#a17-calibrate-deterministic-admission-thresholds-from-retained-preflight-funnels) | Produce read-only compatible-cohort threshold proposals without automatic admission changes. |
| Active | A18 | [Harden discovery recall and authoritative acquisition handoff](docs/backlog/A-autonomy.md#a18-harden-discovery-recall-and-authoritative-acquisition-handoff) | Establish ground-truth recall, reversible candidate state, executable recovery, and a lossless authoritative qualification handoff. |
| Active | A19 | [Harden acquisition routes, terminal semantics, and artifact verification](docs/backlog/A-autonomy.md#a19-harden-acquisition-routes-terminal-semantics-and-artifact-verification) | ZIP limits and read-only UID-based IMAP identity have scoped fixes; cross-route verified-artifact semantics, truthful form/mail state and economics still require proof. |
| Active | A20 | [Prove clean-room capability readiness before first external work](docs/backlog/A-autonomy.md#a20-prove-clean-room-capability-readiness-before-first-external-work) | Turn profile intent into a complete, redacted capability/dependency proof with exact remediation before any costly or mutating operation. |
| Active | A21 | [Establish a representative first-attempt end-to-end reliability SLO](docs/backlog/A-autonomy.md#a21-establish-a-representative-first-attempt-end-to-end-reliability-slo) | Recent validation, cache, queue/outbox and Signal integrity fixes require one current-HEAD first-attempt cohort and sandbox replay; opt-in auto-approval also requires release-safety reconciliation. |
| Closed | P0 | Public editorial remediation and sandbox end-to-end baseline | The baseline remediation/publish path was proven on a bounded sandbox cohort; successor public outcomes are owned by P2-P10/P12-P15. |
| Closed | P1 | Publish snapshot naming and synchronous idempotent publishing | Public/UI terminology uses Publish Readiness; synchronous review-gated idempotent publishing is preserved. |
| Active | P2 | [Harden bounded WordPress public-observability events](docs/backlog/P-publication.md#p2-harden-bounded-wordpress-public-observability-events) | Define and enforce a bounded/redacted PHP event contract for intake and public-render boundaries; R6 owns aggregate reduction telemetry. |
| Deferred | P3 | Production HTTPS and canonical transport | Activate with production-host migration. Current sandbox HTTP is intentional; do not spend MVP effort retrofitting temporary hosting. |
| Active | P4 | [Close public briefing, correction, and submission intake](docs/backlog/P-publication.md#p4-close-public-briefing-correction-and-submission-intake) | WordPress-native intake exists; close with P2-compliant events and current hosted smoke of validation, persistence, and confirmation. |
| Active | P5 | [Validate and close responsive search and navigation](docs/backlog/P-publication.md#p5-validate-and-close-responsive-search-and-navigation) | Mobile navigation/search/filter implementation exists; remaining work is hosted visual/accessibility verification and regression evidence. |
| Active | P6 | [Complete blind human editorial acceptance](docs/backlog/P-publication.md#p6-complete-blind-human-editorial-acceptance) | Automated readiness is implemented; close against the retained multi-batch human-review protocol rather than a superseded 30×3 rubric. |
| Active | P7 | [Fix public performance measurement and reach hosted targets](docs/backlog/P-publication.md#p7-fix-public-performance-measurement-and-reach-hosted-targets) | Correct the measurement contract first, then optimize against explicit targets without metadata/content regression. |
| Active | P8 | [Complete concise public evidence, methodology, and related-content surfaces](docs/backlog/P-publication.md#p8-complete-concise-public-evidence-methodology-and-related-content-surfaces) | Public evidence/discovery outcome. |
| Closed | P9 | Retained public-advisory benchmark | Saved baseline comparison and grounded repair proposal/abstention output are implemented. |
| Active | P10 | [Operate correlated public-render failure telemetry](docs/backlog/P-publication.md#p10-operate-correlated-public-render-failure-telemetry) | Hosted aggregation/alerting outcome; safe render boundary itself is implemented. |
| Closed | P11 | Establish verified acquisition-to-ingest file/identity handoff | Canonical retained-file, MD5, source-identity, and idempotent ingest handoff were proven; A19 owns stronger cross-route structural artifact acceptance. |
| Closed | P12 | Release-locked sandbox publish canary | Historical isolated three-report canary at release SHA `6999c85f69fdf9ac23780b1abff0b06adf1c4979` retained authenticated readback and zero-write replay; not proof for later HEADs. |
| Closed | P13 | Make WordPress file-ID lookup independently authoritative | Authenticated immutable file-ID lookup reuses matching posts, fails closed on ambiguity, and preserves no-write reuse. |
| Closed | P14 | Retain isolated live proof of strict cohort-manifest publication binding | The recorded isolated release cohort bound only admitted members and replayed without WordPress writes; later releases require separate proof. |
| Closed | P15 | Operate canonical publish-readiness telemetry and refresh planning | Typed deterministic refresh plans route only proven minimum recovery work. |
| Active | P16 | [Build a decision-grade consulting synthesis artifact](docs/backlog/P-publication.md#p16-build-a-decision-grade-consulting-synthesis-artifact) | Create one evidence-bound decision model that makes implications, options, trade-offs, risks, unknowns, and conditional actions coherent across public surfaces. |
| Active | P17 | [Compose adaptive, non-repetitive visual report stories](docs/backlog/P-publication.md#p17-compose-adaptive-non-repetitive-visual-report-stories) | Replace one fixed content sequence with a bounded composition plan that gives each source a clear narrative and uses only E15-approved visuals. |
| Closed | E1 | Claim-embedding freshness, retention, and cost controls | Due-work selection, leases, budgets/retries, health telemetry, and live bounded embedding proof are implemented. |
| Closed | E2 | Retained-artifact benchmark | Briefing/Signal prompt-token deltas, overlap/source coverage, and no-vector fallback are measured. |
| Closed | E3 | Lineage-driven minimum regeneration | Deterministic minimum regeneration authority and render-only enforcement are implemented. |
| Closed | E4 | Executable retained PDF benchmark corpus in CI | Hash-pinned deterministic regression corpus is CI-gated; E15 owns independent human semantic crop acceptance. |
| Closed | E5 | Crop-QA scorecards and selection telemetry | Retained crop-QA sidecars support operator-only quality/clipping/storage scorecards. |
| Active | E6 | [Retain a hash-pinned claim-embedding benchmark export](docs/backlog/E-evidence.md#e6-retain-a-hash-pinned-claim-embedding-benchmark-export) | Persist approved vectors for reproducible zero-provider semantic benchmarking. |
| Closed | E7 | Planner-enforced artifact-family reuse | Retained render/crop/checkpoint/publication reuse is planner-enforced with plan/actual reconciliation; report-card replay checks content/source/region/style identity and all three assets before reuse. |
| Closed | E8 | Use canonical source identity to suppress duplicate research work | Exact identity/content-hash package reuse is implemented with retained evidence. |
| Closed | E9 | Materialize prompt-family outputs and route only required model calls | Registered-family pre-call reuse includes editorial-plan identity repair; complete small quote-candidate pools materialize deterministically without a model call, incomplete pools are held, and ambiguous or larger pools retain semantic selection. A21 owns broader interruption/first-attempt proof and E12 category-only checkpoints. |
| Active | E10 | [Attest active model-pricing rates before they become stale](docs/backlog/E-evidence.md#e10-attest-active-model-pricing-rates-before-they-become-stale) | Keep cost attribution and spend enforcement trustworthy as provider pricing changes. |
| Closed | E11 | Measure and optimize structured-output recovery effectiveness | Historical isolated three-report cohort retained 100% first-pass structured validity, zero repair cost/tokens and active downstream gates; not universal current semantic/editorial success. |
| Active | E12 | [Persist pre-category editorial context checkpoints](docs/backlog/E-evidence.md#e12-persist-pre-category-editorial-context-checkpoints) | Extend typed recovery to genuinely category-only retries. |
| Active | E13 | [Measure candidate-regeneration promotion effectiveness](docs/backlog/E-evidence.md#e13-measure-candidate-regeneration-promotion-effectiveness) | Atomic/adaptive foundations exist; prove strict frozen-corpus effectiveness, scope/evidence safety and complete compatible attribution. |
| Active | E14 | [Calibrate category-fit coverage from retained outcomes](docs/backlog/E-evidence.md#e14-calibrate-category-fit-coverage-from-retained-outcomes) | Turn retained category-fit decisions into grounded mapping/prompt proposals. |
| Active | E15 | [Make publication crops visually complete and repairable](docs/backlog/E-evidence.md#e15-make-publication-crops-visually-complete-and-repairable) | Affine coordinate and invalid-bbox guards have scoped fixes; semantic completeness, directional repair, publication-DPI consistency and human-labelled production acceptance remain unproved. |
| Active | E16 | [Make methodology, applicability, and uncertainty decision-grade](docs/backlog/E-evidence.md#e16-make-methodology-applicability-and-uncertainty-decision-grade) | Convert loose methods/limitations text into source-linked evidence-strength facts that constrain claims and support executive interpretation. |
| Active | E17 | [Reduce LLM input, output, and cache cost without quality regression](docs/backlog/E-evidence.md#e17-reduce-llm-input-output-and-cache-cost-without-quality-regression) | Stage measurement, grounding response efficiency, source-preserving prompt projections, provider-cache policy and evidence-gated consolidation; prove lower total cost without quality/reliability regression on frozen five reports. |
| Active | E18 | [Stabilize LLM report analysis and first-pass validation](docs/backlog/E-evidence.md#e18-stabilize-llm-report-analysis-and-first-pass-validation) | Four sequential stages: pin repeated-generation and fixed-input validator baseline; address proven factual drift; stabilize insight selection; fix proven semantic-verdict/repair instability and verify frozen-five quality, first-pass readiness, speed and cost. A bounded Activate physical p. 53 evidence-binding slice, the 2026-10-20 CI evidence-contract/comparator correction, the provider-free 2026-11-01 qualified-authority/report-review correction pass, the cross-report authority/eligibility/publication-safety contract slice at `4128db48`, the 2026-11-02 final publication freshness/structured metric-authority correction, the 2026-11-03 provider-free LLM-owned `metric_public_copy` public-render/repair correction, and the one post-CI isolated Adjust run at `53971638` are recorded; the prompt baseline increase is documented, but that run failed before HTML at `regeneration_target_item_unchanged` and exposed unresolved implication, qualification, and coverage errors. Adaptive verified editorial planning is implemented at `002ee814`, with 170 focused tests, a regenerated prompt baseline, a current Capgemini live fail-closed coverage result, and an Activate pre-selection stall; current-SHA frozen-five effectiveness is therefore not established. E18 remains Active/PARTIAL; Step 2 remains PARTIAL/NO-GO; Step 3 is unstarted/not ready. |
| Active | R1 | [Publish release-evidence reviews where reviewers work](docs/backlog/R-engineering.md#r1-publish-release-evidence-reviews-where-reviewers-work) | Renderer/workflow commit `974ee328505af12bda78222e0c85326cada5957d`; backlog/status follow-up `7b56f0e8403008a7dfb64de511ab39bf8b430715`. Full R1 run `38176147143` passed at SHA `b3464bc5bbdb3d03149d9285506af69d8555d4e6` (7,205 pytest cases). Full current-code run `38179966176` passed at SHA `f5d5dd370abb44f7726196c4b7f954477a3e51a8` (7,229 pytest cases; all required gates passed; optional WordPress staging REST gate skipped). Artifact `11718610500` has all 17/17 required paths (392,779 bytes; expires 2026-10-25). Re-rendering its review/queue JSON produced a 1,224-byte summary with exact SHA, passed canonical validation, zero unwaived/waived issues, historical-unmatched runtime and representative-scope caveat, successful upload and complete bundle. Keep Active because the actual private GitHub rendered-summary page could not be inspected in the signed-out browser. |
| Active | R2 | [Enforce role boundaries, direct-I/O discipline, and controlled module growth](docs/backlog/R-engineering.md#r2-enforce-role-boundaries-direct-io-discipline-and-controlled-module-growth) | Close targeted boundary-coverage and expiring-waiver gaps without generic governance noise. |
| Active | R3 | [Restore generator quality coverage above the retained baseline](docs/backlog/R-engineering.md#r3-restore-generator-quality-coverage-above-the-retained-baseline) | Add behavior-focused generator/service coverage and refresh the baseline only from a passing exact-commit run. |
| Closed | R4 | Publication usage/projection reconciliation guard | Missing/invalid/materially lagged usage/projection evidence stops public writes without rebuilding. |
| Closed | R5 | Hash-verified dependency lock artifacts | Native Ubuntu CPython 3.12 wheelhouse and offline hash-locked install are verified. |
| Closed | R6 | [Review bounded-log reduction telemetry and remediate recurring callers](docs/backlog/R-engineering.md#r6-review-bounded-log-reduction-telemetry-and-remediate-recurring-callers) | CTO scorecard and executive totals implemented; 162 focused tests pass with 100% contract coverage. Exact-HEAD fixture flags a recurring owner-mapped group; inspected retained log sample has 0 reductions in 20,444 events. Actual caller fixes remain review-driven if a corpus flags them. |
| Active | R7 | [Prove recoverable backups and full-state disaster restoration](docs/backlog/R-engineering.md#r7-prove-recoverable-backups-and-full-state-disaster-restoration) | Back up the mutually dependent stores/artifacts consistently and prove isolated restoration, integrity, lineage, and safe resume against explicit recovery objectives. |
| Active | R8 | [Harden Windows artifact path construction and reuse](docs/backlog/R-engineering.md#r8-harden-windows-artifact-path-construction-and-reuse) | PATH-01 source-branch verification covers producers `f2a87e6e` / `66d0aab1` / `c19773b3` and 2,420 focused Windows tests, including two-process ZIP reuse/failure. Integration from current main base `a12dbee5` independently passed 2,407 focused tests after consolidating overlapping regressions to meet the 1,000-line mailbox test-file gate; the standalone native Windows cross-process test also passed. Direct and ZIP PDFs preserve exact bytes and deterministic references; committed ZIP outputs remain after later-member failure and only staging files are cleaned. Full-path/staging budget tests and acquisition-to-ingest readback pass. Formatting, Ruff, forbidden-patching, test-file ownership, 778-file mypy (0 tracked errors), architecture import, role-I/O, service-boundary, and contract-snapshot gates passed on the integration branch. POSIX hard-link behavior and multi-file crash atomicity are not claimed. PATH-02..05 and P2 PATH-06 remain open; R8 stays Active. |
| Active | R9 | [Accelerate CI validation fivefold without weakening release gates](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates) | R9.1/R9.2 and focused R9.3a/R9.3b/R9.3c are verified. R9.1's dependency follow-up removed 19 orphaned GPU pins; three exact-SHA full-CI reruns passed with unchanged gates. Clean Linux hash-locked install fell 362.923s→86.526s; hosted install medians fell 88–103s per job. Candidate median workflow was 11:49 vs 13:08 baseline (79s lower), while candidate pytest telemetry was 7:01 vs 5:38; only setup savings are attributed to package removal. Active runner median was 23.10 vs 30.10 minutes, with zero billed milliseconds for this public workflow. A later R9.1 cross-platform repair adds verified Linux/Windows wheel hashes without changing prior pins/hashes; native fresh installs and pip checks pass on Ubuntu CPython 3.12.3 and Windows CPython 3.12.10. Full lock, setup timing, and hosted-CI evidence is in R9 below. R9.3c replaces the synthetic fairness simulation with durable queue/outbox execution while preserving the source-before-analysis assertion and queue limits. Three exact-SHA full-CI attempts on `ebd3bed3` passed with all 7,447 node IDs, 86.36% coverage, 17/68/67 mutations and complete 11/11 release evidence. Median wall/pytest/active runner time was 13:08 / 5:38 / 30.10 minutes versus R9.3b's 13:52 / 6:52 / 29.45; the cross-SHA wall gain is not attributed to this test-fidelity fix, and runner use rose 0.65 minutes. Checkout follow-up localized the 6:40 outlier to one full-ref fetch on a `chilecentral` runner; same-run peers and 12 later checkout steps took 10–14 seconds. R9.4 attempt 1 later had a separate 211-second tests checkout; attempts 2–4 took 11–16 seconds. Those triggers were unknown at the time; R9.5 later measured a separate release-job full-ref fetch outlier and changed only that checkout depth. R9.4 correctness fixes passed full Linux CI on `9937b6c2767b26e2480ac9f777e1624dbecfe7ef` (run 38377991421): all 7,457 prior unique pytest IDs retained, 38 new IDs, 86.36% coverage, 17/68/67 mutations, and exact-SHA 11/11 release evidence with every hash/byte count matched. The completed job-timestamp wall was 9:54; the tests prerequisite took 8:04, release assembly 1:40, and billed runner time was zero. Test A was re-profiled on the exact IAS fixture in five local passes (median 44.63s, range 44.19–45.45); report-selection/supervisor work dominates and no provenance-preserving test shortcut was retained. In run 383779, tests took 8:04 versus 7:34 for the longest mutation partition, so tests remained on the critical path. R9.4 release-evidence optimization is verified on code SHA `be8f56d0`: comparable same-SHA full-CI attempts 2–4 reduced median wall by 14 seconds and release-job time by 11 seconds, with no median runner-minute increase; each exact-attempt bundle passed 11/11 hash checks. R9.4 is complete. R9.3 remains open for further pytest and mutation reduction plus comparable PR-failure timing; R9.5 records a bounded mutation profile with only about ten seconds of median rebalance headroom. The bounded final assessment measured 15:48 original median to 10:16 latest candidate (1.54x, 35.0% shorter), leaving 7:06 to the 5x target; R9.4 itself saved 14 seconds. As of 2026-10-13, no further change was supported; the 2026-10-14 R9.5 follow-up below supersedes that snapshot. The job graph, pytest selection, mutation targets/floors, and release artifact requirements are preserved. R9.5 verified the failed-prerequisite preflight (test-end-to-final-failure time fell from 82 to 11 seconds) and release-only shallow checkout. Three exact-SHA four-worker shallow runs passed with a 9:10 wall median and six-second release checkout versus 20 seconds across four full-depth controls; the observed full-ref outlier fell from 154 seconds to six. The directly measured typical checkout saving is 14-19 seconds; the larger cohort wall difference includes runner variance. The single six-worker pilot took 10:48 versus the 9:10 four-worker cohort median; the post-revert same-tree four-worker run took 11:07, and the later four-worker run took 8:33. The six-worker experiment is inconclusive because it has one n6 measurement and substantial hosted-runner variance; retain four workers. Do not attribute the full cohort wall-time difference to worker count or shallow checkout. The directly measured release-checkout saving remains 14-19 seconds typically. Original 15:48 to the three-run shallow median of 9:10 is 1.72x, 42% shorter, still six minutes above the 3:10 fivefold target. Active runner median is 22.2 minutes versus the original 15.75 minutes (+6.45 minutes, about 41%) with zero billed. `main` now requires the `release_evidence` status check with strict and administrator enforcement; keep R9 Active for the unmet 5x target and remaining pytest/setup/PR-feedback evidence. Full evidence is in the R9.5 section below. |
| Closed | S1 | Canonical service-boundary audit | CI-enforced service-boundary audit preserves approved external-effect ownership. |
| Closed | S2 | Publish/ingest facade audit | CI-enforced facade/decomposition coverage preserves routing, retries, state, and external-effect contracts. |
| Active | S3 | [Simplify the PDF visual-heuristics boundary](docs/backlog/S-simplification.md#s3-simplify-the-pdf-visual-heuristics-boundary) | **PDF page reconciliation Phase 1 slice complete — v7 PASS**. The standalone evidence, exact implementation SHA, and hosted CI result are recorded in [the canonical evaluation](docs/quality/page-reconciliation-pilot.md#phase-1-final-verification-and-closure). S3 remains Active because its broader ownership, coupling, equivalence, and benchmarking criteria are not closed; downstream Phase 2 adoption and duplicated-logic removal remain separate and require measured approval. |
| Active | S4 | [Give WordPress shortcodes semantic ownership](docs/backlog/S-simplification.md#s4-give-wordpress-shortcodes-semantic-ownership) | Split the catch-all shortcode owner into coherent feature families without output/hook changes. |
| Deferred | D1 | Full report-generation DAG scheduler | Revisit only if profiling shows material idle dependency time beyond simple parallelism. |
| Deferred | D2 | Streaming Drive prefetch queue and worker-safe PDF context pooling | Revisit if batches materially wait on Drive while workers are idle. |
| Deferred | D3 | Adaptive concurrency and route-specific worker buffers | Revisit on sustained throttling, SQLite contention, or browser saturation. |
| Deferred | D4 | Multi-provider failover | Revisit when outage volume or an SLA justifies the complexity. |
| Deferred | D5 | Same-publisher warm workers/session reuse | Revisit when same-publisher volume justifies session-isolation risk. |
| Deferred | D6 | Arbitrary generic DAG or due-work scheduler | Typed durable workflow queues own current work; keep a user-configurable generic scheduler deferred. |
| Closed | D7 | Complete queue-backed publication coverage and live recovery proof | Critical publication queues have canonical handlers and retained controlled live evidence. |
| Deferred | D8 | LinkedIn persona variants and comparative positioning | Revisit when an active distribution workflow measures their value. |
| Deferred | D9 | Golden-output prompt evaluation and broader prompt-family scoring | Revisit only when current fixtures fail to detect a measured quality regression. |
| Deferred | D10 | Browser executor/static-DOM/prompt-payload/route-playbook tuning | Revisit only from a measured acquisition gap; A18/A19 own current correctness work. |
| Deferred | D11 | Root pre-commit, declarative quality-gate manifest, stricter mypy/Ruff, and hygiene scorecards | Revisit when current CI evidence proves a specific enforcement gap. |
| Deferred | D12 | Governed staging WordPress publish/projection canary | Revisit when a non-public staging site and named human approver are available. |
| Deferred | D13 | [Evaluate direct OpenAI Responses migration](docs/backlog/R-engineering.md#deferred-initiative-d13-evaluate-direct-openai-responses-migration) | P2: selectively A/B direct OpenAI text/JSON generation against current Chat Completions on the frozen five-report cohort; migrate only with non-regressing quality/reliability and demonstrated overall benefit. Keep OpenRouter; test reasoning-context reuse separately. |
| Deferred | D14 | [Evaluate ChatGPT-plan debugging inference adapter](docs/backlog/R-engineering.md#deferred-initiative-d14-evaluate-chatgpt-plan-debugging-inference-adapter) | P2: evaluate an opt-in locally authenticated subscription-backed inference adapter at the existing LLM boundary. Validate eligibility/model parity first; unsupported API calls require explicit billed-API permission or fail. Preserve production default, quality and provenance. |
| Closed | C1 | Cached-provider accounting reconciliation corpus | Real provider-hit and tamper-rejection fixtures are in the CI accounting path. |
| Closed | C2 | Bounded multimodal crop-QA escalation | Typed escalation generator and deterministic no-model default are implemented/tested. |
| Closed | C3 | Lazy model construction, ranking/crop shortcuts, prefetch, and route prompt improvements | Landed behind existing boundaries with retained regression evidence. |
| Closed | C4 | Capability maps and autonomous release/remediation summaries | Generated capability maps and autonomous smoke evidence exist. |
| Closed | C5 | Prompt partials/schema snippets and prompt fixture regression | Dry-run and corpus validation are implemented. |
| Closed | C6 | Establish baseline discovery/mailbox/signal/embedding persistence paths | Durable baseline paths exist; A18/A19 own discovery/acquisition correctness hardening rather than reopening this capability milestone. |
| Closed | C7 | Logging content-exposure controls | Python structured logging is bounded/redacted; P2 owns WordPress public-boundary events and R6 owns reduction telemetry. |
| Closed | C8 | CTO evidence-collector integrity | Snapshot, exact-HEAD, provenance, consistency, and inventory validation are implemented; R1 owns reviewer-surface/runtime-corpus expansion. |
| Excluded | X1 | Draft HTML published before enrichment | Public progressive enrichment is not permitted. |
| Excluded | X2 | Automatic lower private-API promotion thresholds | Conservative thresholds remain mandatory. |
| Excluded | X3 | Invented acquisition-form identity facts or public pipeline diagnostics | Map only verified identity facts; diagnostics remain operator-only. |

**Register counts (recounted from rows):** 33 Active, 45 Closed, 14 Deferred, 3 Excluded (95 total). The archived 2026-10-08 baseline contained 89 items; D13, E17, E18, R8, D14 and R9 were added as proposals on 2026-10-11, and R6 was reconciled to Closed. R9.1 has a three-run exact-SHA baseline, cold/warm setup evidence, and a verified GPU-stack removal: local clean install improved by 276.397 seconds and three candidate full-CI runs on `5bee0790` passed with a 79-second lower wall median than the R9.3c baseline; this wall difference is not wholly attributed to dependencies. R9.2 has three successful exact-SHA full runs, 13:51 median wall time and one failed attempt among four. R9.3a has an exact-node-set, three-run candidate cohort and a measured local 37.7% Test B selection-stage reduction, but no attributable full-CI speedup. The fivefold goal remains unverified; R9 remains Active for the rest of R9.3 and R9.4.


## Active Backlog

E18 remains **Active/PARTIAL**: the `3a5bde16` two-report run produced one
automated readiness pass, but independent PDF review identified an unsupported
Activate news-segmentation assertion; a later Capgemini run failed before
readiness after provider rate-limit errors, with credit exhaustion confirmed by
a subsequent probe. Source review also found that one Capgemini verified fact
broadened `over age 18` to `18+`; a targeted prompt change passed limited
retained-input controls and a later run's eight facts retained the boundary,
but that run failed closed when provider quota was exhausted during grounding
and editorial review. Integrated publication readiness remains unproven. See
the [E18 owning outcome](docs/backlog/E-evidence.md#e18-stabilize-llm-report-analysis-and-first-pass-validation)
for measured scope and remaining work.

Navigation-only sections for compatibility with existing backlog-source checks. Full implementation and acceptance criteria live in linked workstream specifications. Status authority remains the Unified Work Register.

#### A8. Compare retained model-call replay bundles

[Full A8 specification](docs/backlog/A-autonomy.md#a8-compare-retained-model-call-replay-bundles).

#### A15. Complete explicit model-policy coverage and policy-effectiveness evidence

[Full A15 specification](docs/backlog/A-autonomy.md#a15-complete-explicit-model-policy-coverage-and-policy-effectiveness-evidence).

#### A17. Calibrate deterministic admission thresholds from retained preflight funnels

[Full A17 specification](docs/backlog/A-autonomy.md#a17-calibrate-deterministic-admission-thresholds-from-retained-preflight-funnels).

#### A18. Harden discovery recall and authoritative acquisition handoff

[Full A18 specification](docs/backlog/A-autonomy.md#a18-harden-discovery-recall-and-authoritative-acquisition-handoff).

#### A19. Harden acquisition routes, terminal semantics, and artifact verification

[Full A19 specification](docs/backlog/A-autonomy.md#a19-harden-acquisition-routes-terminal-semantics-and-artifact-verification).

#### A20. Prove clean-room capability readiness before first external work

[Full A20 specification](docs/backlog/A-autonomy.md#a20-prove-clean-room-capability-readiness-before-first-external-work).

#### A21. Establish a representative first-attempt end-to-end reliability SLO

[Full A21 specification](docs/backlog/A-autonomy.md#a21-establish-a-representative-first-attempt-end-to-end-reliability-slo).

#### P2. Harden bounded WordPress public-observability events

[Full P2 specification](docs/backlog/P-publication.md#p2-harden-bounded-wordpress-public-observability-events).

#### P4. Close public briefing, correction, and submission intake

[Full P4 specification](docs/backlog/P-publication.md#p4-close-public-briefing-correction-and-submission-intake).

#### P5. Validate and close responsive search and navigation

[Full P5 specification](docs/backlog/P-publication.md#p5-validate-and-close-responsive-search-and-navigation).

#### P6. Complete blind human editorial acceptance

[Full P6 specification](docs/backlog/P-publication.md#p6-complete-blind-human-editorial-acceptance).

#### P7. Fix public performance measurement and reach hosted targets

[Full P7 specification](docs/backlog/P-publication.md#p7-fix-public-performance-measurement-and-reach-hosted-targets).

#### P8. Complete concise public evidence, methodology, and related-content surfaces

[Full P8 specification](docs/backlog/P-publication.md#p8-complete-concise-public-evidence-methodology-and-related-content-surfaces).

#### P10. Operate correlated public-render failure telemetry

[Full P10 specification](docs/backlog/P-publication.md#p10-operate-correlated-public-render-failure-telemetry).

#### P16. Build a decision-grade consulting synthesis artifact

[Full P16 specification](docs/backlog/P-publication.md#p16-build-a-decision-grade-consulting-synthesis-artifact).

#### P17. Compose adaptive, non-repetitive visual report stories

[Full P17 specification](docs/backlog/P-publication.md#p17-compose-adaptive-non-repetitive-visual-report-stories).

#### E6. Retain a hash-pinned claim-embedding benchmark export

[Full E6 specification](docs/backlog/E-evidence.md#e6-retain-a-hash-pinned-claim-embedding-benchmark-export).

#### E10. Attest active model-pricing rates before they become stale

[Full E10 specification](docs/backlog/E-evidence.md#e10-attest-active-model-pricing-rates-before-they-become-stale).

#### E12. Persist pre-category editorial context checkpoints

[Full E12 specification](docs/backlog/E-evidence.md#e12-persist-pre-category-editorial-context-checkpoints).

#### E13. Measure candidate-regeneration promotion effectiveness

[Full E13 specification](docs/backlog/E-evidence.md#e13-measure-candidate-regeneration-promotion-effectiveness).

#### E14. Calibrate category-fit coverage from retained outcomes

[Full E14 specification](docs/backlog/E-evidence.md#e14-calibrate-category-fit-coverage-from-retained-outcomes).

#### E15. Make publication crops visually complete and repairable

[Full E15 specification](docs/backlog/E-evidence.md#e15-make-publication-crops-visually-complete-and-repairable).

#### E16. Make methodology, applicability, and uncertainty decision-grade

[Full E16 specification](docs/backlog/E-evidence.md#e16-make-methodology-applicability-and-uncertainty-decision-grade).

#### E17. Reduce LLM input, output, and cache cost without quality regression

[Full E17 specification](docs/backlog/E-evidence.md#e17-reduce-llm-input-output-and-cache-cost-without-quality-regression).

#### E18. Stabilize LLM report analysis and first-pass validation

[Full E18 specification](docs/backlog/E-evidence.md#e18-stabilize-llm-report-analysis-and-first-pass-validation).

**Current follow-up:** Verified grounding now carries non-authoritative local
public-copy context, and the existing writing/review prompts request specific
analysis and localizable repair nominations. The retained Activate disagreement
cannot be fully reconstructed because the original provider requests were not
retained. E18 remains Active pending fresh Activate and Capgemini first-pass or
first-repair evidence; see the [Step 2 evidence](docs/quality/verified-claims-step2-visual-shadow-20261018.md#activate-grounding-context-and-editorial-handoff-follow-up).

**Evidence update — 2026-10-13:** Activate's frozen physical PDF page 53 now has
separate geometry-derived cohort/metric evidence and provenance-bound visual
transcription of the two panel labels. The correct YouTube/Facebook relationships
pass deterministic evidence-fidelity validation; platform/metric swaps, missing
cohort labels, expanded population claims, and missing visual identity fail
closed. The focused nonpublishing replay and limitations are recorded in
`docs/quality/frozen-five-autonomous-mvp-comparison-20261009.md`. This does not
complete E18's repeatability baseline or verify downstream editorial/readiness;
E18 remains Active.

**Evidence update — 2026-10-18 (Verified Claims Step 0 complete):** The exact frozen-five source manifest and all five PDF hashes were reverified. The retained current result records 5/5 validation and publication-readiness passes with publication disabled. A page-checked reference set records 15 source cases and 39 deterministic candidates: 15 supported, 23 unsupported and 1 unresolved. Source-reference IDs are separated from persisted findings/doc-map IDs and editorial IDs; canonical factual bindings contain persisted findings IDs only, while DocMap references are contextual. Current bindings are 4 exact, 8 partial and 3 explicitly unresolved. **Verified Claims Step 0: Complete — factual reference baseline established and approved for Step 1.** This closes only the Step 0 preparation task; E18 remains Active, repeated-generation/validator stability and human editorial evaluation remain open, and Steps 2–7 have not started. The current retained-claim records show zero unsupported and zero unresolved factual claims; 63 candidate-level unsupported propositions were excluded fail-closed and are not published-error counts. Findings/doc-map/artifact dependencies are local-only but hash-pinned; raw artifacts are not committed. Full evidence and artifact hashes are in docs/quality/verified-claims-step0-baseline-20261018.md and docs/quality/verified-claims-step0-reference-cases-20261018.json.

**Evidence update — 2026-10-18 (Verified Claims Step 1 shortlisting):** Implementation commits `cb5c7396`, `4596d6dd`, and P1 correction `a7fc47cd` improve the existing evidence-backed selector and finding fallback, preserving final editorial wording and protected candidate bindings, preventing evidence-excerpt-only deduplication, prioritizing uncovered themes, and retaining explicit selection-cache invalidation. The P1 factual-integrity correction additionally fails closed on same-ID evidence or protected-metric conflicts and restores complete candidate metric bindings, including empty fields; cache identity is now `evidence_backed_shortlisting:2`. Provider-free replay over the exact frozen five-report retained artifacts preserved the same 29 selected IDs, final wording, evidence IDs/pages/spans, and all 29 editorial-plan theme slots. Only Capgemini changed lead order because one unsupported final-only metric binding was cleared; the other four reports retained baseline order. Unsupported or unapproved findings were not promoted, and the existing five-slot report-payload gate still rejects incomplete two-insight reports. The detailed ledger and limitations are in [docs/quality/verified-claims-step1-shortlisting-20261018.md](docs/quality/verified-claims-step1-shortlisting-20261018.md). Step 1 is **PARTIAL** pending raw pre-selector/repeated-run evidence; E18 remains Active and Step 2 is unstarted.

**Evidence update — 2026-10-18 (Verified Claims Step 1 P2 provenance/numeric correction):** Commit `25e479d7` adds fail-closed physical page, excerpt, and span compatibility checks for same stable-ID candidates while preserving identical excerpts, overlapping spans, and legitimate multi-page representations. Selection cache identity is now `evidence_backed_shortlisting:3`. Provider-free replay against the exact frozen Capgemini, Activate, KPMG, Reuters Institute, and Adjust artifacts compared with `a7fc47cd` preserved **29/29** selected IDs and final wordings, **29/29** physical bindings, **29/29** theme slots, and fallback availability; no duplicate stable-ID groups occurred in the retained roster. Capgemini’s corrected replay continues to omit the 62% metric spine/key figure because no structured candidate metric binding exists; a focused regression confirms supported candidate numeric content is retained and final-only context is removed. The detailed ledger is in [docs/quality/verified-claims-step1-shortlisting-20261018.md](docs/quality/verified-claims-step1-shortlisting-20261018.md). Step 1 remains **PARTIAL** because retained post-selection replay cannot establish live candidate recall, collision prevalence, or repeated-run stability; E18 remains Active and Step 2 is unstarted.

**Evidence update — 2026-10-18 (Verified Claims Step 1 final provenance-consistency correction):** Commit `2ce49d69` prevents concrete physical spans from being bypassed by shared top-level evidence text and advances selection cache identity to `evidence_backed_shortlisting:4`. Exact provider-free replay against the frozen Capgemini, Activate, KPMG, Reuters Institute, and Adjust artifacts compared with `953555f` preserved **29/29** selected identities and wordings, evidence IDs/pages/spans, protected metrics, theme coverage, metric-spine/key-figure counts, and fallback availability. Focused regressions cover disjoint pages, disjoint same-page spans, conflicting source identities, overlapping spans, legitimate multi-page representations, final wording/binding preservation, and cache invalidation. No live-generation effectiveness claim is made; Step 1 remains **PARTIAL**, E18 remains Active, and Step 2 is unstarted.

**Evidence update — 2026-10-19 (Verified Claims Step 1 P1 factual/editorial-integrity correction):** Findings can no longer use generated finding text as direct evidence; independent excerpts, quote aliases, source quotations, and independently bound PDF page text remain supported. The existing selector now preserves stable-ID factual bindings and final wording where valid, replaces duplicate final prose only with a distinct same-binding source-backed formulation, and fails closed for final- or candidate-only duplicate public prose with conflicting protected metric signatures. Selection cache identity advanced to `evidence_backed_shortlisting:5`. Provider-free replay of the exact retained five-report pack preserved **29/29** IDs, **29/29** theme slots, wording, evidence IDs/pages/spans, protected fields, and zero duplicate texts/evidence IDs. Focused claim-validation, selection, regeneration, editorial-quality, Step 2, and contract/schema/prompt suites passed; no provider, canonical, publication, or WordPress writes occurred. The retained cohort contains no live collision, so this is a measured safeguard/regression result, not a fresh live-selection effectiveness claim. Step 1 remains **PARTIAL**, E18 remains Active, and Step 2 is unstarted.

**Evidence update — 2026-10-18 (Verified Claims Step 2 visual correction and verification shadow mode):** The branch adds typed shadow results, complete physical-page rendering, separate GPT-6 Luna High correction and independent verification prompts, existing image-response caching, immutable source bindings, and bounded two-attempt retry behavior. Provider-free replay of the exact frozen-five artifacts verified **15 cases / 39 variants**, **5/5** PDF hashes and page availability, **29 retained insights**, and **29/29** theme slots without provider or publication writes. The dotenv-backed configuration was then used for a bounded live GPT-6 Luna High shadow replay: **38/39** variants verified, **1** wrong-page case unresolved, **0** false rejects, and **1** unsupported-metric false accept; 78 provider calls cost an estimated **$0.076812**. No model result was promoted or persisted. The detailed ledger is [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md). Step 2 remains **PARTIAL** because of the false accept and lack of human editorial review; Step 3 is unstarted and E18 remains Active.

**Correction evidence — 2026-10-18 (provenance-bound Step 2 replay):** The corrected dotenv-backed GPT-6 Luna High replay evaluated all **15 cases / 39 reference variants** and represented all **29 real retained shortlist insights** using the exact hash-matched frozen-five PDFs. Reference outcomes were **39/39 matched** with zero false accepts and zero false rejects; `ADJ-001-unsupported-metric` was accepted only after a source-grounded install/session correction, while `ACT-004-wrong-page` remained unresolved. The mutually exclusive real terminal outcomes were **2 verified, 0 unresolved, 0 failed, and 27 skipped** because their retained bindings were DocMap-only or lacked a fidelity-approved direct finding; the prior “27 verified / 8 unresolved” count was incorrect because it treated navigation pages as factual evidence and double-counted retries. The run used 82 provider calls, 668,010 input tokens, 38,874 output tokens, `$0.086243` estimated cost, 19 page renders and 569.721 seconds; there were no publication or canonical-claim writes. The detailed per-claim ledger and eight-binding root-cause table are in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md). Step 2 remains **PARTIAL**: provenance safeguards and benchmark correctness are verified, but most retained claims lack canonical direct source bindings and no fresh selection evidence exists, so Step 3 cannot safely begin; E18 remains Active.

**Correction evidence — 2026-10-18 (provisional-page visual replay and substantive qualitative guard):** The follow-up correction removed Step 2-time DocMap-to-finding rebinding from artifact normalization and replay, while allowing complete retained DocMap pages to be inspected provisionally without canonical promotion. The final-code exact frozen-five GPT-6 Luna High replay evaluated **29/29 real shortlisted claims** and **39/39 reference variants**. Real terminal outcomes were mutually exclusive: **16 verified first pass, 6 verified after retry, 22 verified total, 6 unresolved, 1 failed, 0 skipped**; references were **38 verified, 1 unresolved, 0 false accepts/rejects**. The run used 294 provider calls, 4,431,510 input tokens, 172,910 output tokens, $0.529617 estimated cost, 90 full-page renders and 1,217.198 seconds; all 5 PDF hashes matched and no canonical/publication write occurred. The heading-only KPMG correction failed verification, the Capgemini human-support correction remained unresolved, and the Adjust finance correction was accepted only after it stated the source-supported LATAM +57% versus APAC +50% comparison. The Capgemini online-deal supported 62%/64% content remained intact without speculative metric enrichment. Focused tests and provider-free replay pass; the complete ledger, eight-row root-cause review, and limitations are in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md). Step 2 remains **PARTIAL** and Step 3 is not started; live selection effectiveness and canonical source-binding completeness remain unproven.

**Correction evidence — 2026-10-18 (autonomous source-page recovery and shadow replacement):** Against the reviewed `1a65158db2caf38a05bf05da713cd68a0c0efe70` implementation and `953555f` Step 1 retained baseline, the final v2 exact frozen-five GPT-6 Luna High replay evaluated **29/29 real shortlisted claims** and **39/39 reference variants** using the hash-matched local PDFs. Real terminal outcomes were mutually exclusive: **27 verified first pass, 2 verified after retry, 29 verified total, 0 unresolved, 0 failed, 0 skipped**; references were **36 first pass, 2 after retry, 38 verified, 1 unresolved**, with **39/39 outcome matches, 0 false accepts and 0 false rejects**. The seven targeted source-page failures all received bounded recovery attempts and verified source-grounded final claims; recovery remained provisional and original evidence IDs/pages/spans were immutable. The run used **139 provider calls**, **2,307,350 input tokens**, **80,029 output tokens**, **$0.270749 estimated cost**, **107 full-page renders**, and **1,310.451 seconds**. The shadow selector retained seven nonduplicate report-level replacements (Capgemini 3, KPMG 1, Reuters 3), with no retained-artifact, canonical-claim, readiness, or publication writes. The Contents-page resolver regression was fixed and rechecked; provider-free replay still reports 15 cases, 39 variants, 5/5 PDF hashes, 29 retained claims, and 29/29 theme slots without fabricated fixtures. Step 2 remains **PARTIAL**: shadow recovery and evaluation pass, but canonical source-binding completeness, fresh Step 1 generation effectiveness, independent editorial sign-off, and Step 3 visual factualisation remain out of scope.

**Correction evidence — 2026-10-18 (final physical-support provenance guard):** The final-code GPT-6 Luna High replay reran the exact frozen five and evaluated **29/29 real retained claims** plus **39/39 reference variants**. Real terminal outcomes were **28 verified first pass, 0 after retry, 28 verified, 1 unresolved, 0 failed, 0 skipped**; reference outcomes were **37 first pass, 1 after retry, 38 verified, 0 unresolved, 1 failed, 0 skipped**, with **39/39 expected matches, 0 false accepts and 0 false rejects**. The aggregate is **65 first pass + 1 retry = 66 verified** plus one failed and one unresolved terminal row. `ACT-004-wrong-page` failed closed after the strict-direction check; `ADJ-001-unsupported-metric` was verified only after replacing unsupported churn/conversion labels with the source-supported page-19 install/session metrics. The run used **139 provider calls**, **2,262,219 input tokens**, **83,192 output tokens**, **$0.267819 estimated cost**, **107 rendered pages**, and **1,200.603 seconds**; no canonical, readiness, publication or WordPress writes occurred. The seven-case rerun verified **7/7 first pass** and confirmed physical support on pages 35, 45, 6, 21/6, 12, 17 and 38 respectively. A new fail-closed guard rejects a recovered replacement that cites only its retained, already-insufficient locator; recovered IDs remain provisional and selected rows are not canonical-approved. Final shadow selection retained five replacement IDs (Capgemini 3, KPMG 1, Reuters 1) and explicitly abstained three Reuters numeric rows under the existing public-quality validator. Step 2 remains **PARTIAL**: the retained-artifact replay does not prove fresh Step 1 selection effectiveness, one real claim remains unresolved, and canonical source binding, independent editorial sign-off and Step 3 visual factualisation remain open.

**Correction evidence — 2026-10-19 (final editorial-input and reliability correction):** The v5 exact frozen-five GPT-6 Luna High replay evaluated **29/29 real retained claims** and **39/39 reference variants** with **144 provider calls**, **2,431,356 input tokens**, **90,879 output tokens**, **$0.288577 estimated cost**, **107 rendered pages**, and **1,275.670 seconds**. Real terminal outcomes were **27 verified first pass, 1 after retry, 28 verified, 0 unresolved, 1 failed, 0 skipped**; references were **36 first pass, 2 after retry, 38 verified, 1 unresolved, 0 failed, 0 skipped**, with **39/39 expected matches and zero false accepts/rejects**. The final-correction policy now has a 4,096-token structured-output budget while preserving two correction and two verification attempts. Fresh shadow quality inputs no longer inherit obsolete retained metric/evidence fields or use verifier explanations as PDF evidence; exact final propositions deduplicate before metric compatibility, while visual chart facts with extraction gaps remain explicitly pending. Shadow selection changed from v4’s Capgemini 3/KPMG 1/Reuters 1 to Capgemini 3/KPMG 1/Reuters 4; all recovered rows remain provisional and not canonical-approved. Activate’s previously unresolved real claim verified after retry with a relevant page-96 replacement. One KPMG claim failed closed after the corrected response combined contradictory APAC/Americas chart totals; no unsupported combined claim was promoted. Independent full-page review confirmed the flagged chart values, but found one remaining physical-page mismatch in the Activate super-user row (reported support page 14, chart physically on page 15), so Step 2 remains **PARTIAL** and Step 3 must not begin. Evidence and limitations are in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md); this replay does not establish fresh Step 1 live-selection effectiveness.

**Correction evidence — 2026-10-19 (page attribution, replacement deduplication, and chart-boundary correction):** Against the same exact five-report manifest and retained artifacts, the v6 GPT-6 Luna High replay evaluated **29/29 real retained claims** and **39/39 reference variants** with **140 provider calls**, **2,277,696 input tokens**, **78,729 output tokens**, **2,356,425 total tokens**, **$0.267140 estimated cost**, **107 rendered pages**, and **1,244.423 seconds**; all five source hashes matched and no canonical/publication write occurred. Real terminal outcomes were **29 verified first pass, 0 after retry, 29 verified, 0 unresolved, 0 failed, 0 skipped**. Reference outcomes remained **36 first pass, 2 after retry, 38 verified, 1 unresolved, 0 failed, 0 skipped**, with **39/39 outcome matches, 0 false accepts and 0 false rejects**. The exact image-to-physical-page map is now carried through correction and verification; the Activate super-user row changed from the v5 visual support page 14 to pages **15–16**, and a deliberately wrong support-page regression fails closed. Replacement selection no longer rejects same-ID provenance repair as a self-duplicate and no longer requires identical provisional evidence IDs for cross-ID public-editorial duplicates; metric conflicts still preserve distinct propositions. The KPMG chart’s contradictory APAC/Americas aggregate/component totals are not combined; `strategic-focus-capability-building` verifies as the narrower page-11 narrative. Focused suites passed (69 Step 2, 32 Step 1, 183 downstream, 78 prompt tests), schema/backlog/hygiene gates passed, and the provider-free replay preserved the 29 IDs, 29 theme slots, 39 variants, five hashes, and real-report artifacts without fabricated fixtures. Step 2 remains **PARTIAL**: this is a retained-artifact shadow replay, not fresh Step 1 selection evidence or independent editorial sign-off; Step 3 remains unstarted.

**Correction evidence — 2026-10-19 (P2 source-attribution and semantic-deduplication hardening):** The page guard now compares all material values against the union of cited pages and fails closed when the omitted values occur together on another inspected page; the Activate pages 14–16 partial-overlap regression and valid multi-page split-value regression pass. The selector now removes only provable final duplicates, preserves same-ID repairs and authoritative metric/period/forecast distinctions, and retains unstructured near-duplicates with an explicit `ambiguous_duplicate_pairs` review ledger. A fresh exact frozen-five GPT-6 Luna High replay evaluated **29 real claims / 39 reference variants**: real outcomes were **26 first pass, 2 after retry, 28 verified, 1 unresolved, 0 failed, 0 skipped**; references were **38 first pass, 0 after retry, 38 verified, 1 unresolved, 0 failed, 0 skipped**, with **39/39 matches, 0 false accepts and 0 false rejects**. The unresolved real row, `activate-outlook-revenue-models`, cited pages 4–5 for a claim that also used segment values present together on physical page 6; the PDF confirms the new fail-closed outcome. The run used **142 provider calls**, **2,454,944 input tokens**, **87,489 output tokens**, **2,542,433 total tokens**, **$0.289241 estimated cost**, **107 rendered pages**, and **1,491.478 seconds**; no canonical, readiness, or publication writes occurred. Provider-free replay preserved **29/29 IDs and theme slots**, all 39 variants, and all five PDF hashes. Shadow selection retained the same eight IDs as v6, with no duplicate or ambiguous pairs; one selected Reuters row remained `pending_visual_source_text` and not canonical-approved. Step 2 remains **PARTIAL** and Step 3 is not started; live results remain run-dependent and do not establish fresh Step 1 selection effectiveness. See [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Acceptance evidence — 2026-10-19 (additional frozen-20 reports):** The next five manifest members after the excluded frozen-five were replayed from fresh isolated state at implementation SHA `d9823f5a69cd8934df90c663f94714d98c22f377`: DoubleVerify, Merchant Risk Council, Algolia, Bain & Company, and Bigcommerce. All five PDF MD5/SHA-256 identities matched. The normal production runner made 235 provider calls, used 1,633,445 input and 434,959 output tokens, cost `$0.415767`, and completed in 3,574.251 seconds with no publication writes. DoubleVerify and Merchant Risk Council reached validation/readiness pass; Algolia failed before shortlist materialization with `report_pipeline_artifact_missing`, Bain failed key-figure grounding, and Bigcommerce failed cover rendering. The available artifacts contained 20 shortlist slots; 19 were evaluable by the existing Step 2 shadow evaluator: 17 verified first pass, 1 after retry, 1 failed closed, 0 unresolved, and 0 skipped. The failed Bigcommerce wallet claim is source-supported on physical page 4 but was rejected after recovery substituted unsupported page 2, documenting a recovery false negative. The provider-free gate confirmed 15 reference cases / 39 variants and five frozen reference PDF hashes. Focused tests passed 266 cases; formatting and Ruff passed; the repository type gate remains red with 11 pre-existing errors in `verified_claims_visual_generator.py`, untouched by this acceptance task. The full ledger and GO/NO-GO recommendation are in [docs/quality/verified-claims-premerge-additional-five-20261019.md](docs/quality/verified-claims-premerge-additional-five-20261019.md). Step 1 and Step 2 remain **PARTIAL**, E18 remains Active, and Step 3 must not begin.

**Correction evidence — 2026-10-19 (pre-merge reliability root fixes):** Commits `fedc08fe` and `259cbaf1` fix the demonstrated Algolia crop-refine/atomic-manifest path failures, preserve Bain's authoritative metric-spine denominator/cohort through Key Figure derivation, preserve Bigcommerce page-4 wallet support against irrelevant recovery page 2, retain typed filesystem diagnostics, and clear the full repository type gate without changing its baseline. The exact additional five were rerun at `259cbaf1`: DoubleVerify, Merchant Risk Council, Algolia, and Bigcommerce reached validation/readiness pass; Bain failed independently at `metadata.title` grounding after three bounded targeted repairs, with its 52% denominator/cohort retained and zero unsupported retained factual claims. The run made 179 provider calls, used 1,830,495 input and 369,148 output tokens, cost `$0.425595`, and took 2,601.524 seconds; no publication writes occurred. Algolia materialized six final insights, all three report-card covers, and a manifest; Bigcommerce materialized all three cover sizes with manifest-matching hashes. Provider-free replay again confirmed 15 cases / 39 variants, five PDF hashes, and 29 retained frozen-five insights without fabricated fixtures. Focused regression tests, formatting, Ruff, and the full type gate pass. The aggregate local quality command remains non-green at 7,717 passed, 1 skipped, 37 failed, and 31 deselected because of the CPython 3.14 wheelhouse guard and untouched grounding/retained-claim, report-analysis, and long-test-file suites. Step 1 and Step 2 remain **PARTIAL**; the latest verdict is **NOT READY TO MERGE** due the independent Bain terminal failure and aggregate-suite limitations, E18 remains Active, and Step 3 must not begin. Full per-report identities, metrics, and remaining limitation are recorded in [docs/quality/verified-claims-premerge-additional-five-20261019.md](docs/quality/verified-claims-premerge-additional-five-20261019.md).

**Correction evidence — 2026-10-19 (Bain source-title grounding):** Commit `410f186b` integrates `main`'s PDF page reconciliation at `727cef03` and fixes the demonstrated Bain `metadata.title` failure at the source-identity boundary. The actual PDF cover title (`Technology isn't just an industry anymore. It's everything`) now outranks the filename/PDF metadata shorthand (`tech tonic shifts`) only when the bounded cover-title resolver establishes source-backed provenance; the same typed resolution is propagated through normalization, grounding, regeneration, and public metadata. The live Bain replay passed validation and publication readiness with zero unsupported or unresolved retained factual claims, while preserving its five selected stable IDs and final title in HTML/manifest. The additional-five replay at `410f186b` made 160 provider calls, used 1,461,124 input and 334,884 output tokens, cost `$0.370203`, and took 2,510.07 seconds: Merchant Risk Council, Algolia, Bain, and Bigcommerce passed validation/readiness; DoubleVerify failed an unrelated `public_editorial_quality.metric_label_relationship` check. The aggregate local gate was **7,782 passed, 37 failed, 1 skipped, 31 deselected**; focused title/validation, formatting, Ruff, type, architecture, schema, documentation, and backlog gates passed. Provider-free replay preserved 15 cases / 39 variants, five PDF hashes, and 29 retained insights without fabricated fixtures. Step 1 and Step 2 remain **PARTIAL**, E18 remains Active, the Bain correction is **PASS**, but the branch is **NOT READY TO MERGE** and Step 3 must not begin; fresh selection effectiveness and the current Bain run's metric-spine/key-figure variance remain limitations. Full evidence is in [docs/quality/verified-claims-premerge-additional-five-20261019.md](docs/quality/verified-claims-premerge-additional-five-20261019.md).

**Correction evidence — 2026-10-20 (Step 2 recovery boundary and explicit retained replay):** Commit `964f1d037c4091e1b8ec8617ca75fc58174f6050` removes the recovery-only supporting-page restriction from the visual prompts, generator, and replay selector while retaining inspected-page, substantive-note, numeric-attribution, hash, and provisional-binding safeguards. The Bigcommerce wallet claim now verifies with source support on physical pages 2 and 4; page 2 remains methodology context and page 4 remains the retained factual finding. The new explicit cohort/artifact replay mode enumerates all 25 selected insights from the exact `frozen-reliability-28p518bm` snapshot, hash-checks all five PDFs, and evaluated 24 eligible claims: 22 first pass and 2 after retry, with 0 failed, unresolved, or skipped and one Merchant Risk Council section-level claim unavailable because it has no safe physical page. The live run used 52 provider calls, 829,972 input tokens, 33,255 output tokens, 863,227 total tokens, `$0.099628` estimated cost, 15 renders, and 464.414 seconds; exact Algolia quote pages 12/26 and the one-page Bain quote page 1 were bounded provisional inspections. The unchanged 39-variant reference gate remained 39/39 matched with zero false accepts/rejects and `ACT-004-wrong-page` unresolved. Focused Step 2/prompt tests (112), affected evidence/selection/regeneration tests (232), artifact/LLM/report-quality tests (273), schema/backlog/hygiene, Ruff, compile, and full mypy passed. No canonical, readiness, publication, or WordPress writes occurred. Step 2 remains **PARTIAL**, Step 3 is unstarted, and this retained-artifact replay does not establish fresh Step 1 selection effectiveness or canonical source-binding completeness. Full evidence is in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md) and [docs/quality/verified-claims-premerge-additional-five-20261019.md](docs/quality/verified-claims-premerge-additional-five-20261019.md).

**Correction evidence — 2026-10-20 (provisional-page provenance and adversarial quality close-out):** The explicit replay now preserves retained physical pages/evidence spans and keeps exact-text page matches as inspection-only recovery context; final `source_binding_status` is derived from pages that actually support the corrected claim. Conflicting or out-of-range explicit page/span references fail closed, and the Merchant section-context row remains explicitly unavailable because no safe physical page or stronger eligible retained alternative exists. The exact additional frozen-five replay preserved **25 selected identities, 24 eligible/evaluated, 24 first-pass verified, 1 unavailable, 0 failed/unresolved/skipped**, with all five PDF hashes matched; it used **48 provider calls**, **983,544 total tokens**, `$0.109730`, and 634.004 seconds. The actual-PDF adversarial corpus evaluated 9 mutations: **8 verified first pass and 1 strict wrong-page failure**, with zero independently confirmed unsupported verified claims. The separate 39-variant gate remained **39/39 matched, 38 verified first pass, 1 unresolved (`ACT-004-wrong-page`), 0 false accepts/rejects**. Clean-CI replay fixtures are now programmatic, the oversized Step 2/shortlisting tests are split below the 1,000-line threshold, and the focused suite passes 115 tests; the earlier 35 legacy grounding/report-analysis failures remain outside this slice. No canonical, readiness, publication, or WordPress writes occurred. Step 2 remains **PARTIAL**: retained replay quality and provenance defects are addressed, but fresh Step 1 selection effectiveness and independent editorial approval remain unproven; E18 remains Active and Step 3 is unstarted. Evidence is in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md) and [docs/quality/verified-claims-premerge-additional-five-20261019.md](docs/quality/verified-claims-premerge-additional-five-20261019.md).

**Correction evidence — 2026-10-20 (CI grounding fixtures and adversarial acceptance gate):** The 35 reported branch failures were reproduced and classified against `d3ec52a0`; the same 139-test group passed in an isolated `origin/main` worktree at `bf736b47695605a9a00a1a8355c0d27ab0b0ab88`. All 18 retained-claim, 15 frozen-cohort, and 2 report-analysis failures were stale positive fixtures that supplied generated `findings[].text` without an independent source excerpt; positive fixtures now use the existing `evidence` contract, while generated-text-only negative cases remain blocked. The adversarial runner now enforces nine expected candidate identities/outcomes, supporting-page/hash/note provenance, explicit mismatch diagnostics, raw-result persistence, and nonzero exit on mismatch; provider-free synthetic coverage passed 9/9 and rejected a corrupted strict-negative result. The final focused suite passed 151 tests with 1 expected integration skip and 1 deselected test. The aggregate quality run remains **PARTIAL** because the current host is CPython 3.14 while the unchanged native wheelhouse test requires CPython 3.12; that same failure reproduces on `origin/main`. No provider, canonical, publication, or WordPress writes occurred. Step 2 remains **PARTIAL**, E18 remains Active, and Step 3 is unstarted. See [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Correction evidence — 2026-10-20 (final acceptance-integrity comparator):** The comparator now requires contract-shaped correction and verification attempts, not only terminal outcomes. Positive rows must bind the final claim to the successful correction attempt and match its supporting pages and substantive page-specific notes. Negative rows must end in a substantive source-grounded verification rejection; provider, malformed-response, missing-input, skipped, and correction-only failures fail closed. SHA-256 expected/actual values must be valid, equal, and embedded identically in `source_identity`; `BIG-ADV-002` must retain page 8 and cannot be rescued by page 4. Provider-free result-shaped coverage passed all 9 corpus identities and rejected a deliberate page-4 corruption. The retained prior live replay is correctly red under the new gate because `BIG-ADV-002` was recorded as `verified`; no new provider calls or production verifier changes were made. Hosted baseline [run 39407483027](https://github.com/mbrakker/marketlense/actions/runs/39407483027) passed at `225d603e` on Python 3.12 with 7,845 pytest passes, 1 skip, both mutation jobs, and release evidence; the local merge-base is `bf736b47695605a9a00a1a8355c0d27ab0b0ab88`. The local Python 3.14 wheelhouse limitation is separate from hosted CI. E18 remains Active and Step 2 remains **PARTIAL** pending fresh Step 1 selection effectiveness, canonical integration, and independent editorial approval.

**Correction evidence — 2026-10-20 (BigCommerce strict-page reconciliation):** Immutable v1 (`00b00a1d...`) accepted the stale page-8 wallet span after report-level recovery to page 4; immutable v4 (`6164b405...`) used the current strict no-recovery path and failed the same wrong-page row closed. Both bind the same PDF hash `29ffb53b9818460066c86e8d954bdd904bd0e11d2360d90dac040a5d33b9e7c3`; neither snapshot was overwritten. The visual boundary now omits unverified retained span text from correction/verification prompts, rejects a sufficiently specific strict span that uniquely matches another native PDF page, and clears model-supplied support-page metadata from non-verified attempts while preserving full internal/result spans. Three isolated actual-PDF BigCommerce runs verified the valid page-4 wallet case and failed the strict page-8 case closed (5–6 calls, $0.005763–$0.006871 each); no writes occurred. The stored v4 terminal counts are 8 verified/1 failed, while its pre-fix rejected-attempt metadata remains comparator-red; an in-memory normalized equivalent passes 9/9. Step 2 remains **PARTIAL**, E18 remains Active, and Step 3 is unstarted. See [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-10-20 (Phase 2 semantic authority):** The visual verifier no longer applies lexical/native-text semantic vetoes to final Luna corrections; semantic truth remains with the independent correction/verification calls, while contracts, PDF hashes, source identity, physical pages/spans, typed failures, bounded retries, and exact metric conflicts remain deterministic safeguards. The exact canonical frozen-five replay evaluated **39/39 reference variants** and **29/29 retained insights**: 38 reference variants verified and one expected wrong-page case unresolved; all 29 retained insights verified first pass, with zero false accepts/rejects. It used 136 provider calls, 2,332,480 total tokens, `$0.266580`, 107 renders, and 1,242.403 seconds. Provider-free replay confirmed 15 cases, five matching PDF hashes, all 29 IDs, and no fabricated fixtures; no canonical, publication, readiness, or WordPress writes occurred. Step 2 remains **PARTIAL** because fresh Step 1 selection effectiveness, complete retained source binding, replacement-path coverage, live repeatability, and independent editorial approval remain unproven; E18 remains Active and Step 3 is unstarted. Details: [Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-10-20 (final Phase 2 corrections, baseline 30b6070a):** The hosted CI line-count defect was corrected by splitting the 1,072-line visual regression module into 507/572-line modules without changing the 21-test inventory. Adversarial negative outcomes now report independently verified rejections separately from bounded correction-stage abstentions; strict BigCommerce page-8/page-4 binding checks run before early exits, and provider/malformed correction failures cannot be classified as semantic abstentions. The replay shadow selector no longer treats retained metric fields as factual authority; visually verified native-source conflicts remain pending/advisory while unverified rows and structural/mechanical blockers remain held. Prompt examples were generalized without changing prompt baselines or thresholds. Provider-free replay preserved 29/29 retained identities, 29/29 theme slots, 39 variants, five source hashes, and no fabricated fixtures. The nine-case result-shaped adversarial gate passed 9/9 with one independently verified rejection and zero safe-abstention cases in that corpus; focused affected tests passed 229 with one expected skip and one deselection, ownership passed 2/2, and the prompt fixture gate passed within its existing allowlist. Hosted CI [run 39483813670](https://github.com/mbrakker/marketlense/actions/runs/39483813670) for implementation commit `c8082e3a764b07f78d9dc21ead26ae8baa2e59ce` passed the Python 3.12 tests/coverage job, both mutation partitions, and release-evidence bundle; the optional WordPress staging REST check was skipped by configuration. No live provider, canonical, publication, readiness, or WordPress writes occurred; no live quality improvement is claimed. Step 2 remains **PARTIAL**, E18 remains Active, and Step 3 remains unstarted pending fresh Step 1 effectiveness and independent editorial approval. See [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Correction evidence — 2026-10-20 (strict supporting-page validation and targeted live regression):** Commit `27b09ed2` makes `_valid_supporting_pages()` reject an entire malformed page list instead of filtering invalid entries, reusing the existing strict physical-page validator; the adversarial comparator inherits the same fail-closed behavior. Regressions cover malformed elements, booleans, zero/duplicate pages, uninspected pages, valid multi-page bindings, and malformed result/verification attempts. The focused visual/replay/adversarial/provenance suite passed 123 tests with one expected integration skip and one deselection; formatting, Ruff, compile, backlog, documentation, hygiene, forbidden-patching, and full-repository mypy checks passed. A fresh actual-PDF GPT-6 Luna High five-case run used 10 calls, 108,428 total tokens, `$0.012639`, 89.771 seconds, seven full-page renders, zero cache reuse, and four matching PDF hashes. Outcomes were mutually exclusive: 3 verified first pass and 2 unresolved (BigCommerce strict page 8 and Activate wrong page), with 0 retry successes, failed, or skipped; the labeled comparator matched 5/5. BigCommerce page-4 wallet, KPMG same-subject replacement, and Adjust install/session correction were source-grounded. This targeted run does not claim improved full-cohort or Step 1 selection quality; KPMG wording varied from the prior qualitative baseline while remaining source-supported. No canonical/readiness/publication/WordPress writes occurred. Step 2 remains **PARTIAL**, E18 remains Active, and Step 3 remains unstarted. See [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Review evidence — 2026-10-20 (KPMG strict semantic continuity):** The earlier five-case KPMG result used `report_level_replacement_allowed`, so its factually supported 56%/71% current-portfolio-approach chart was not a strict-direction test; it is a different proposition from the KPM-002 qualitative portfolio-reconfiguration/value-creation thesis. A fresh strict-policy GPT-6 Luna High replay against the hash-matched KPMG PDF produced a same-subject qualitative correction, and independent verification explicitly distinguished the corporate chart’s 20% “Holding due to strategic focus” category from the unsupported 20% realized value-creation outcome. The strict row was 1/1 verified first pass using 2 calls, 26,908 total tokens, `$0.003630`, 31.097 seconds, and zero cache reuse; page 12 supported the final claim and page 13 was inspected context. The source identity/hash passed, but KPM-002 has no canonical evidence ID: `KPMG-2` is a source-reference ID, `strategic-focus-in-a-fragmented-world` is contextual DocMap metadata, and `portfolio-separation-qualitative-thesis` is only a retained isolated-replay label and was not promoted. Focused visual/replay/adversarial/provenance tests remained 123 passed, 1 skipped, 1 deselected. Factual accuracy, strict analytical continuity, and provenance pass within the shadow replay; no production correction is justified. Editorial wording remains shadow-only and not canonical-approved. Step 2 remains **PARTIAL**, E18 remains Active, and Step 3 remains unstarted. See [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Acceptance review — 2026-10-20:** The complete Step 2 review records explicit PASS/BLOCKED statuses in the [Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md). Automated source identity, physical-page safety, 39-variant reference matching, 29/29 retained terminal verification, bounded correction/verification, negative-safety, replacement-policy, regression, and shadow operational-safety gates pass. The latest frozen-five v5 run used 136 calls, 2,332,480 total tokens, `$0.266580`, and 107 full-page renders; the additional-five v3 run was 24/24 eligible verified with one unavailable; the current adversarial comparator recheck matched 9/9 against the unchanged raw result. Full acceptance remains **PARTIAL/BLOCKED** because canonical direct bindings, raw pre-selector evidence, three-run repeatability, and independent P6 review are unavailable. The immutable adversarial raw result's stale embedded acceptance flag was not overwritten. No production, canonical, publication, readiness, or WordPress writes occurred. Step 1 remains **PARTIAL**, E18 and P6 remain **Active**, and Step 3 is **unstarted**.

**Evidence update — 2026-10-21 (independent Step 2 LLM editorial acceptance):** A separate GPT-6 Luna High review evaluated all 29 frozen-five final claims and all 24 eligible additional-five final claims against complete hash-matched source PDF pages, without verifier verdict/rationale input. The immutable v2 manifest recorded 53 calls, 1,367,078 total tokens, `$0.159650`, 804.018 seconds, 119 rendered pages, and 52 approved / 1 revision-required / 1 unresolved across the 54-record denominator (the one unavailable MRC identity remains unresolved). All 29 frozen claims were approved; additional eligible claims were 23 approved and one Bain material-scope flag. Direct page-1 inspection shows the Bain final wording matches the source headline and no production correction was made. The manifest and separate immutable adversarial acceptance artifact are hash-bound in the Step 2 evidence report; the adversarial comparator remains 9/9 and no canonical/publication writes occurred. This closes the missing retained-artifact editorial evidence slice but does not close P6 human acceptance, E18 repeatability, fresh Step 1 selection evidence, or canonical source-binding completeness. Step 2 remains **PARTIAL/BLOCKED**, Step 3 is **NO-GO/unstarted**, E18 and P6 remain Active. See [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Correction evidence — 2026-10-21 (editorial acceptance integrity):** The acceptance validator now fails closed on malformed/contradictory reviews, requires substantive source-grounded notes, counts material defects once per claim, validates exact 29 + 25 identity coverage, records the 39 reference variants separately, and keeps execution/coverage/editorial acceptance statuses distinct. A fresh 53-call Luna High review of the exact retained rows produced **49 approved, 4 revision-required, 1 unavailable/unresolved**; manual PDF audit held two reviewer page bindings (Reuters page 10 versus physical page 12; Adjust finance page 34 omitted from cited support) and preserved both Bain scope warnings in a separate hash-bound adjudication. Stable IDs, claims, evidence IDs, protected fields, hashes, and schemas were unchanged; no canonical or publication writes occurred. The prompt fixture gate passed with the measured +121 editorial-review tokens and the historical visual baseline provenance is documented in the Step 2 evidence report. Step 2 remains **PARTIAL**, P6/E18 remain Active, and Step 3 remains **NO-GO/unstarted**.

**Live single-report acceptance evidence — 2026-11-02 (current HEAD `f68d8e75`):** One fresh isolated provider-backed Adjust run used the exact frozen PDF SHA-256 `ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3`; preflight admitted the source and the run admitted **7/7 verified facts with 0 quarantined** while preserving source identity, physical pages, evidence IDs, and protected fields. The generated artifact contained 7 candidates and 7 final insights; independent source-page inspection found no unsupported retained material claim, while evidence fidelity correctly rejected two non-retained source-finding candidates. The run used **153 provider calls**, **1,296,653 input / 198,143 output tokens**, **179,835 cached input tokens**, **82,295 reasoning tokens**, `$0.230052`, and **1,527.079 seconds**, with two bounded structured-output recovery cycles, zero automatic workflow repairs, and no publication writes. It failed closed at `public_editorial_quality.semantic_review_unresolved` because both independent public-quality responses were invalid JSON after bounded recovery; final validation/readiness were FAIL/FAIL and `rendered_html` was empty, so this is a single-report **FAIL** and frozen-five/Step 3 **NO-GO**, not a quality improvement claim. The full source audit, baseline comparison, artifact paths, and correction priorities are in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md). E18 remains **Active/PARTIAL**; no code, prompt, threshold, canonical, or WordPress changes were made.

**Evidence update — 2026-11-06 (handover and scoped-regeneration correction at `a731f007`):** The shared validated-candidate promotion path now covers normal and prompt-family repairs with execution-identity checks and rollback; verified render/review uses exact source-backed limitations, complete multi-fact authority, and declared regeneration roots. The focused suite passed 384 tests, scoped Ruff and `git diff --check` passed, and the type gate reported zero tracked errors. The full local suite passed 8,502 tests with 2 skips and 48 deselected, with one unchanged CPython-3.12 wheelhouse failure on the available 3.14.2 host. A fresh provider-backed frozen-five attempt reached Capgemini and Activate but both failed closed at `artifact_final_insight_coverage_invalid` after `semantic_theme_repair_exhausted` (90/$0.136031 and 470/$0.258425 provider calls/cost respectively); the runner was stopped during post-terminal draining before KPMG, Reuters Institute, or Adjust, so no complete cohort result or HTML was produced. The provider-free retained replay still confirms 5/5 hashes, 29/29 selected IDs, and 29/29 theme slots. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full details are in [docs/quality/verified-claims-step2-visual-shadow-20261018.md](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Hosted CI completion — 2026-11-06:** Run [42302456690](https://github.com/mbrakker/marketlense/actions/runs/42302456690) for `d0fa4ac6` passed `ci_start`, tests/coverage, both mutation partitions, and `release_evidence`; the optional WordPress staging REST gate was skipped by configuration. The release bundle is [retained here](https://github.com/mbrakker/marketlense/actions/runs/42302456690/artifacts/13545151927). This verifies the repository gates only; E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** because the fresh provider-backed frozen-five run was incomplete.

**Final documentation-tip CI — 2026-11-06:** The follow-up ledger commit `111bdfac` passed hosted run [42303832188](https://github.com/mbrakker/marketlense/actions/runs/42303832188), including tests/coverage, both mutation partitions, and `release_evidence`; the optional WordPress staging REST gate was skipped by configuration. The release bundle is [retained here](https://github.com/mbrakker/marketlense/actions/runs/42303832188/artifacts/13545018973). This does not change the incomplete provider-backed frozen-five result or E18's **Active/PARTIAL** status.

**Evidence update — 2026-11-08 (verified editorial lifecycle and Adjust checkpoint handoff):** Current commit `bef48fab` (handoff fix `e621e6bb`) fixes the demonstrated analytics-projection re-entry defect where render-checkpoint `source`/`selection` siblings were read from the nested `analysis` object. The focused checkpoint/queue/projection regression set passed 51; a provider-free replay of the retained dead-letter succeeded after requeue in an isolated queue-state copy and projected the existing Adjust report. The corrected provider-backed Adjust run at `eb8a923a` passed validation/readiness and produced inspected HTML, with 10/10 verified facts, 0 quarantined, 0 unsupported/unresolved retained claims, and no publication write; the original run's dead-letter/remediation row was intentionally not rewritten. The provider-free frozen-five pack remains 29/29 IDs and theme slots, while the live visual shadow ledger is 28/29 verified and 1 fail-closed. No fresh current-SHA full provider run has exercised the final handoff correction, so E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full evidence is in [the Step 2 report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-10 (P0/P1 grounding and verified promotion integrity):** Commit `b6f6b76d` makes verified grounding contract failures blocking regardless of deterministic prerequisite state, preserves bounded phase/batch/count/field/dimension/execution diagnostics through the existing error boundary, prevents verified contract failures from becoming prose-repair targets, and rematerializes candidate retained-claim packages against current artifact/evidence/source/execution identity before promotion. Missing, unreadable, stale, incomplete, unresolved, unsupported, and grounding-contract-failed validation artifacts fail closed before writes. Focused regressions passed 67; the broader affected suite passed 455 with 7 deselected; Ruff, compile, and the prompt-fixture gate passed. A fresh current-SHA Activate attempt used the exact hash-matched PDF but ended before terminal export during a long successful figure-ranking phase (377 provider events, no provider error code, no grounding/readiness result). Two subsequent clean runner retries reached source ingestion and report-selection start but terminated before their first provider event; they produced zero calls/cost and no terminal result. Therefore no fresh Adjust/frozen-five run or live quality-improvement claim is recorded. The prior retained Activate run remains the comparison evidence (validation pass, readiness fail, 42 unresolved/0 unsupported). E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details and limitations are in [the Step 2 report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-11 (grounding batch contracts and verified editorial handovers):** Commits `fcba011d` and `1cece184` add same-batch retained unsupported-pair enforcement, actual per-claim successful execution identities for grounding reuse, canonical issue attribution, final-editorial review rosters and bounded evidence/obligation diagnostics, and explicit trusted verified-mode regeneration/promotion context. The focused cross-module suite passed 238; changed-file Ruff/formatting, full mypy, prompt-fixture, contract-schema, architecture, role-I/O, service-boundary, backlog, documentation, and hygiene gates passed. A clean isolated Activate run passed validation/readiness with 10/10 admitted verified facts, 0 unsupported/unresolved retained claims, 522 provider calls, `$0.546897`, and an inspected 62,373-byte HTML artifact with no internal evidence IDs. Two fresh Adjust attempts failed closed for final semantic coverage and then malformed grounding verdicts (44 unresolved/0 unsupported; missing `violation_type`), so Adjust remains unstable. The subsequent frozen-five run produced terminal Capgemini schema-enum failure, KPMG material-coverage failure, and Activate schema-enum failure (95/130/460 calls); Reuters Institute and Adjust were not started after the Activate regeneration exceeded the intended run duration and was stopped to bound provider spend. No complete current-SHA cohort or live editorial-quality improvement claim is established. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full evidence and artifact paths are in [the Step 2 report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-12 (scoped editorial repair and Capgemini correction):** Commit `9b895cda` adds bounded theme/candidate/evidence-authorized semantic repair; `97849c8f` corrects the demonstrated provider `null` optional-array response without changing schemas, validators, retries, or quality gates. Focused regressions passed 159 and the prompt-fixture gate remained green at 118,634 tokens / `$0.025519` total and 12,810 / `$0.002194` validation versus 118,469 / `$0.025502` and 12,864 / `$0.002199`. A fresh isolated Capgemini replay at the exact PDF SHA first moved past the prior `evidence_ids: null` contract failure, then failed closed after one bounded scoped rewrite at `artifact_final_insight_coverage_invalid` for material gap `verified-fact:insight-04` (94 calls, 770,906 input / 109,563 output tokens, `$0.146749`, 1,190.781 seconds). The 36-row evidence-fidelity artifact was source-supported and semantically entailed, but no final roster/readiness/HTML was accepted; no five-report rerun or live quality improvement claim is made. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Detailed paths and the prior null-contract comparison are in [the Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

#### R1. Publish release-evidence reviews where reviewers work

[Full R1 specification](docs/backlog/R-engineering.md#r1-publish-release-evidence-reviews-where-reviewers-work).

**Follow-up implementation verification — 2026-10-11:** Renderer/workflow
commit `974ee328505af12bda78222e0c85326cada5957d` separates canonical
exact-SHA review/queue validation from runtime and upload status. Backlog and
evidence-documentation follow-up commit `7b56f0e8403008a7dfb64de511ab39bf8b430715`
aligns tests and retained R6 status. Focused validation passed: 50 pytest
cases across backlog organization, workflow-queue, release-evidence workflow,
and release-review suites; formatting, Ruff, repository mypy baseline,
repository hygiene, backlog-source, documentation, and risk-policy gates.
Generated Markdown was inspected for valid review/queue evidence with a
partial bundle and historical runtime SHA, a contradictory successful review
with a failed required artifact, and missing review/queue inputs.

The push run
[`38174895618`](https://github.com/mbrakker/marketlense/actions/runs/38174895618)
tested exact SHA `7b56f0e8403008a7dfb64de511ab39bf8b430715` and completed
successfully in 15m45s: all repository, backlog/documentation, 7,205 pytest,
coverage, mutation, quality, queue, release-review, upload, and summary steps
passed. Optional WordPress staging REST verification was skipped by
configuration. Uploaded artifact
[`release-evidence-bundle`](https://github.com/mbrakker/marketlense/actions/runs/38174895618/artifacts/11715692798)
was 389,685 bytes, expires `2026-10-25T21:20:58Z`, and its downloaded file
inventory contains all 17 configured required paths. The uploaded canonical
review and queue JSON were passed back through the renderer: it reported
canonical validation `passed`, exact tested SHA/build, zero unwaived issues,
runtime `historical_unmatched`/`representative` with the declaration caveat,
and bundle `complete`. This is a local re-render of live artifact JSON, not a
readback of GitHub's rendered job-summary body. The Playwright run page
redirected to sign-in for this private repository, so direct live presentation
inspection remains unavailable; R1 remains Active until that reviewer-surface
acceptance is demonstrated.

#### R2. Enforce role boundaries, direct-I/O discipline, and controlled module growth

[Full R2 specification](docs/backlog/R-engineering.md#r2-enforce-role-boundaries-direct-io-discipline-and-controlled-module-growth).

#### R3. Restore generator quality coverage above the retained baseline

[Full R3 specification](docs/backlog/R-engineering.md#r3-restore-generator-quality-coverage-above-the-retained-baseline).

#### R7. Prove recoverable backups and full-state disaster restoration

[Full R7 specification](docs/backlog/R-engineering.md#r7-prove-recoverable-backups-and-full-state-disaster-restoration).

#### R8. Harden Windows artifact path construction and reuse

[Full R8 specification](docs/backlog/R-engineering.md#r8-harden-windows-artifact-path-construction-and-reuse).

#### R9. Accelerate CI validation fivefold without weakening release gates

[Full R9 specification](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.1 verification — 2026-10-12:** Three comparable baseline runs ([38174895618](https://github.com/mbrakker/marketlense/actions/runs/38174895618), [38176147143](https://github.com/mbrakker/marketlense/actions/runs/38176147143), [38176419426](https://github.com/mbrakker/marketlense/actions/runs/38176419426)) had a 15:48 median workflow time and 54.00 active runner-minutes total. Three full attempts on exact SHA `878063ca62f5ee6adbdf43977171040dbd1cf9d2` ([cold](https://github.com/mbrakker/marketlense/actions/runs/38177811842/attempts/1), [warm](https://github.com/mbrakker/marketlense/actions/runs/38177811842/attempts/2), [warm](https://github.com/mbrakker/marketlense/actions/runs/38177811842/attempts/3)) all passed; each release review validated 11/11 required entries with zero issues and uploaded all 17 bundle files. Setup-through-install median was 2:24 across all three (8s below baseline) and 2:19.5 warm-only; no end-to-end speedup was measured (23:56 median workflow time). All baseline pytest node IDs remain, coverage stayed at 86.21%, and all 17 mutation targets retained identical 67/68 results. Post-change jobs used 72.27 active runner-minutes; the GitHub API reported zero billable milliseconds for these public-repository jobs. Full timing table and limitations are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.1 GPU dependency removal — 2026-10-13:** A complete source/manifest audit found no runtime or transitive requirement for PyTorch, Triton, CUDA, or NVIDIA packages; 19 orphaned lock pins were removed without changing unrelated versions or hashes. Fresh Linux Python 3.12 installs with `--require-hashes` and pip cache disabled measured 362.923s before vs 86.526s after, with `pip check` passing both times; installed distributions fell 178→159 and `site-packages` fell by 7,179,073,485 bytes. Across three full runs on candidate SHA `5bee0790cce3c921c829a08f31cff5cf2d3ef200` ([1](https://github.com/mbrakker/marketlense/actions/runs/38317018992/attempts/1), [2](https://github.com/mbrakker/marketlense/actions/runs/38317018992/attempts/2), [3](https://github.com/mbrakker/marketlense/actions/runs/38317018992/attempts/3)), all four job installs succeeded; install medians fell 88–103 seconds per job. Median workflow wall was 11:49 vs 13:08 for the exact-SHA R9.3c baseline, but pytest median rose from 5:38 to 7:01, so only the install-step savings are attributed to package removal. Coverage stayed at 86.36%, mutation at 17/68/67, and each release gate passed; attempt 3's 17-file bundle independently passed 11/11 checks with all 11 hashes and byte counts verified. The original Windows hash mismatch was resolved in the R9.1 cross-platform follow-up below without weakening hash verification or changing existing dependency pins. R9 remains Active for R9.3/R9.4. Full per-job timings and the limitation are recorded in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.1 cross-platform lock repair — 2026-10-13:** The R5 builder and canonical consistency check now evaluate Linux and Windows targets. All original 159 pins and hashes were preserved; the 163-entry lock has 39 added verified hashes and four pinned editable-build packages. Native wheel audits passed for 162 Linux-active and 163 Windows-active entries. Fresh offline hash-locked installs, editable browser-use setup, `pip check`, dependency consistency, CLI startup, and the 2-test browser runtime contract passed on Ubuntu 24.04 / CPython 3.12.3 and native Windows x64 / CPython 3.12.10. Install time was 66.33s Linux and 274.03s Windows from local audited wheel inventories; Linux wheel acquisition took 19.09s. These samples do not establish a setup speedup; the Linux inventory grew by 147,867 bytes (0.061%). First hosted run [38356564999](https://github.com/mbrakker/marketlense/actions/runs/38356564999) on SHA `12671b97e0448cf216d6e3edde8df80cae146f4a` passed both mutation partitions and all dependency installs, then failed one pytest fixture that had requested a non-native Windows audit on Linux (7,456 passed, 1 failed); release evidence correctly failed closed with no bundle. The test now checks the native platform against an opposite-platform artifact. Pytest artifact comparison also found that the first edit had renamed the existing `test_target_marker_filters_windows_only_pin` node; its ID is restored, and the assertion checks marker selection for both platforms. The failed node and all 18 focused tests pass on both Windows and Linux. Full hosted-CI rerun remains required. Full commands and limitations are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.2 verification — 2026-10-12:** Exact SHA `1d78865d0c4b3c9e43a5a03dc4dfe267a78d62d4` passed full CI on attempts [1](https://github.com/mbrakker/marketlense/actions/runs/38213012092/attempts/1), [2](https://github.com/mbrakker/marketlense/actions/runs/38213012092/attempts/2), and [4](https://github.com/mbrakker/marketlense/actions/runs/38213012092/attempts/4); median workflow wall was 13:51 versus 23:56 for the hash-cached sequential cohort, while active runner usage increased from 24.09 to 30.63 minutes/run (public billed time remained zero). Attempt 3 failed one scheduler-fairness test and produced no approved release bundle; its fixture root cause was investigated in R9.3c below. Attempt 4's 17-file release bundle passed all 11 required checks, its hashes matched, and the review had zero issues. R9 stays Active for broader pytest profiling and release-timing telemetry; complete stage timings, failure details and commands are recorded in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.3a verification — 2026-10-12:** The final candidate SHA `e968a3f0e96e7278020f66557feb9004d97c300f` passed complete CI on all three exact-SHA attempts ([1](https://github.com/mbrakker/marketlense/actions/runs/38264311659/attempts/1), [2](https://github.com/mbrakker/marketlense/actions/runs/38264311659/attempts/2), [3](https://github.com/mbrakker/marketlense/actions/runs/38264311659/attempts/3)); final release bundles were 17 files with 11/11 required entries hash-verified and zero review issues. Its baseline SHA `03e7f26370c835b0f3fd22793d051a2c9e9e9254` has three successful full runs ([1](https://github.com/mbrakker/marketlense/actions/runs/38247162732/attempts/1), [2](https://github.com/mbrakker/marketlense/actions/runs/38247162732/attempts/2), [4](https://github.com/mbrakker/marketlense/actions/runs/38247162732/attempts/4)); attempt 3's existing PDF runtime-warning release failure is recorded and excluded. Median wall was 15:03 baseline vs 15:08 candidate; no attributable full-CI speedup is claimed. The same 7,447 unique node IDs, 17 targets/68 mutants/67 killed, and existing quality gates were retained. Detailed stage measurements, cost, variance, failure context, and verification commands are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates). R9 remains Active for the residual Test A tail and checkout investigation, then R9.4 telemetry; the supervisor-fairness fixture correction is recorded below.

**R9.3c verification — 2026-10-12:** The recurring failure occurred on exact SHA `1d78865d0c4b3c9e43a5a03dc4dfe267a78d62d4` in [run 38213012092 attempt 3](https://github.com/mbrakker/marketlense/actions/runs/38213012092/attempts/3) and sampler SHA `895a001ad239be77976d40c5a6cff683eea1d098` in [run 38284060835](https://github.com/mbrakker/marketlense/actions/runs/38284060835), both at `source_progress_overtaken`. The old synthetic fixture's independent counters did not model durable claims, queue capacity, downstream payloads or outbox materialization. The replacement retains the source-before-analysis assertion over five durable source jobs, the production queue worker/outbox materializer and source-ingest → selection → analysis handlers. It checks 15 successful single-attempt jobs, lineage, idempotency replay and three-per-queue capacity. A local event trace showed source starts 4 and 5 before analysis start 3. The test passed 20 direct repetitions, three focused `-n 4 --dist=worksteal` runs and the 117-test supervisor/queue suite. Three complete exact-SHA runs on implementation SHA `ebd3bed3739e981594e6338bda675b338d80f069` passed: [attempt 1](https://github.com/mbrakker/marketlense/actions/runs/38301470970/attempts/1), [attempt 2](https://github.com/mbrakker/marketlense/actions/runs/38301470970/attempts/2), and [attempt 3](https://github.com/mbrakker/marketlense/actions/runs/38301470970/attempts/3). Each retained 7,447 unique node IDs, 86.36% coverage, 17 targets / 68 mutants / 67 killed, and a 17-file exact-SHA release bundle with all 11 required entries passing and manifest hashes/byte counts verified. Median wall / pytest / active runner time was 13:08 / 5:38 / 30.10 minutes versus the R9.3b four-worker median 13:52 / 6:52 / 29.45; this cross-SHA difference is not attributed to the test correction. See R9 for setup timings and run-to-run variance. No production scheduler, queue limits, CI topology, mutation or quality gate changed; R9 remains Active for broader R9.3 and R9.4.

**R9.1 cross-platform final hosted verification — 2026-10-13:** The rerun required after the fixture corrections passed on exact code SHA `77e28124971962aa8e6a17f21ce09d4d79559fcd` in [full CI run 38359509277](https://github.com/mbrakker/marketlense/actions/runs/38359509277). It retained all 7,449 previously observed pytest node IDs and added eight dependency tests (7,457 unique IDs); coverage passed at 84,757/98,151 lines (86.35%). All 17 mutation targets passed their configured floors (68 mutants, 67 killed). The exact-SHA release manifest/review passed all 11 required artifacts with zero issues/waivers, and independent SHA-256/byte-count checks matched all 11 files. Workflow wall was 9:44 and summed active runner time 21.95 minutes; the GitHub timing API reported zero billable milliseconds. Four hash-locked dependency installs passed. These single-run setup timings do not establish an improvement. R9 remains Active; R9.3/R9.4 remain open. Detailed stages and limits are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.4 telemetry correctness — 2026-10-13:** The benchmark now requires valid pytest exit/test telemetry and the ten quality stages actually emitted by CI, including merged mutation telemetry; missing, duplicate, malformed, contradictory, or failed records make it red while preserving a diagnostic artifact. Schema 1.0 remains, with profile `ci:pytest-and-quality-gates:v2`, `total_run_duration_ms` retained as a pytest-duration alias, explicit pytest/quality/aggregate durations, and completed workflow/critical-path values left unavailable until measured from GitHub Actions timestamps after completion. Release summary and review reject incomplete/v1 false-green benchmarks while retaining exact SHA/run and all 11 manifest checks. Linux and Windows marker environments now explicitly set `os_name=posix`/`nt`; no lock was regenerated. On retained local artifacts, a complete ten-stage run passed with zero errors; a failed pytest/partial-stage run failed closed, missing command telemetry failed closed, and the historical empty-stage `passed: true` benchmark was rejected. Focused verification: 140 tests passed; type gate passed for 777 source files with zero tracked errors; documentation, contract snapshot, dependency consistency, backlog source, Ruff format, and Ruff lint checks passed. First full run [38375945364](https://github.com/mbrakker/marketlense/actions/runs/38375945364) passed its CI jobs and 11/11 review, but the independent test-set audit found three prior IDs missing (two renamed and one removed). Restored the two names and explicit nonzero-pytest regression; the 35-test benchmark module and full focused suite now pass.

**Corrected full-CI verification — 2026-10-13:** Commit `9937b6c2767b26e2480ac9f777e1624dbecfe7ef` passed [run 38377991421](https://github.com/mbrakker/marketlense/actions/runs/38377991421). The previous green run's 7,457 unique pytest node IDs are all present, with 38 new unique IDs and zero omissions; pytest recorded 7,519 passing reports. The existing telemetry contains 24 extra passing records across four repeated node IDs in both runs, with identical duplicate counts; this change introduced no additional repeated IDs. Coverage was 84,760/98,151 lines (86.36%). All 17 mutation targets passed (68 mutants, 67 killed) with every target floor met. The exact-SHA/run release manifest and review passed all 11 required entries with zero issues/waivers; all 11 artifact hashes and byte counts independently matched in the downloaded 17-file bundle. The executive summary passed. The benchmark used schema 1.0/profile v2, passed all ten required quality stages with zero validation errors, reported pytest 354,268 ms, quality-stage sum 419,414 ms, and aggregate command duration 773,682 ms; workflow elapsed/critical-path and cost remained null in the bound artifact. From GitHub job timestamps, earliest start to latest completion was 9:54; the last prerequisite branch was tests (8:04) then release assembly (1:40), with mutation partition 1 at 7:34 completing before tests. GitHub reported zero billable milliseconds. The conditional WordPress staging REST gate was skipped on this push. Commands: `gh run view 38377991421 --json ...`, `gh api repos/mbrakker/marketlense/actions/runs/38377991421/jobs`, `gh api repos/mbrakker/marketlense/actions/runs/38377991421/timing`, and `gh run download 38377991421 -D out/r9_ci_38377991421`; local checks verified manifest hashes/byte counts, provenance, test-node inclusion, coverage, mutation floors, and benchmark semantics.

**R9.4 release-evidence critical-path optimization — verified:** On code SHA `be8f56d095d7c057c4b9d8d4835dc3880f4734e4`, comparable candidate attempts 2–4 ([attempt 2](https://github.com/mbrakker/marketlense/actions/runs/38406785470/attempts/2), [attempt 3](https://github.com/mbrakker/marketlense/actions/runs/38406785470/attempts/3), [attempt 4](https://github.com/mbrakker/marketlense/actions/runs/38406785470/attempts/4)) passed. Median workflow wall fell 14 seconds (10:30 → 10:16), release job 11 seconds (1:40 → 1:29), and active runner use remained flat/slightly lower (23.28 → 22.90 minutes). Attempt 1 also passed but is excluded from the timing cohort because the tests checkout took 3:31 versus 11–16 seconds in the comparable candidates and 12–13 seconds in the baselines. The PDF candidate gate now runs once on mutation partition 0; its output and telemetry use the existing run/attempt-scoped artifact. Tests remained the last prerequisite in every comparable candidate run. All 11 required release artifact hashes matched on attempts 1–4; manifest provenance and 11/11 reviews passed with zero issues. Coverage remained 86.36%, all ten quality stages passed, mutation remained 17 targets / 68 mutants / 67 killed with unchanged per-target floors, and no baseline pytest node/outcome pair was lost. No job, install, test-selection change, or release artifact requirement was added. This is a modest measured improvement; R9 overall remains active for R9.3 mutation/checkout profiling and remaining PR-feedback work. Detailed timings and limitations are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9 final bounded performance assessment — no further implementation justified (2026-10-13):** The original full-CI median was 15:48; the latest comparable R9.4 candidate median was 10:16, a 5:32 reduction (35.0%, 1.54×). These are different workflow/dependency cohorts, so the cumulative reduction is not attributed to one change. R9.4 itself reduced its immediate-baseline median by 14 seconds. The 5× target implies 3:10, leaving a 7:06 gap. Tests remain the critical median prerequisite (8:35 job / 6:36 pytest) versus 7:04 for the longest mutation partition; rebalancing cannot improve the current median wall. The earlier 6:40 fetch was followed by 15 checkouts at 10–14 seconds, but a separate R9.4 attempt 1 tests checkout later took 211 seconds; attempts 2–4 took 11–16 seconds. Neither anomaly has a known cause, and no normal checkout-time saving is established. Current `pull_request` runs expose the tests job separately; a recent pre-R9.4 successful [PR run 38245808822](https://github.com/mbrakker/marketlense/actions/runs/38245808822) completed that job in 7:30, but no comparable failing-PR timing cohort is available. The exact-HEAD full run [38416366076](https://github.com/mbrakker/marketlense/actions/runs/38416366076) passed exact-SHA/run review 11/11 with all 11 artifact hashes/byte counts matched, all ten quality stages, 86.36% coverage, and 17/68/67 mutations; its 11:30 duration is one sample, not the candidate median. No low-complexity change now offers a supported material gain. Keep R9 Active and stop speculative topology work; resume only when a safe candidate has measured wall-time potential. The ranked opportunity assessment, runner/risk limits and remaining gaps are recorded in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.5 corrective audit — 2026-10-14:** The release manifest had treated every PDF candidate warning as failure even when the benchmark comparison explicitly passed with no failures. The `pdf_candidate` classification now accepts only a passed comparison with no failures or skipped inputs, consistent result rows, and recognized runtime advisory warnings; it emits the existing `warned` status with `passed: true`, preserving review visibility without adding a schema. Unknown or malformed warnings, contradictory results, deterministic candidate/signature/hash/degraded-page changes, missing inputs, strict runtime failures, and all unrelated artifact warnings remain blocking. The benchmark-comparison → manifest → review regression produces the 25.1% advisory and confirms approved review output; failure-path workflow tests retain upstream artifacts and skip release assembly and mutation merging. Full hosted run [38634262753](https://github.com/mbrakker/marketlense/actions/runs/38634262753) on code SHA `cb9283224be67b2f67586cc76a3021ccc05e6220` passed with exact-SHA/run manifest and review, 11/11 required artifact hashes matched, ten quality stages, 86.34% coverage, and 17/68/67 mutation results at unchanged floors; no PDF warning recurred. Its 11:19 job-timestamp wall and 25:52 active runner time are one high-variance sample, driven by longer pytest and mutation prerequisite branches; release assembly was 1:12. The existing 9:10 shallow cohort median remains the performance comparison, 42% below the 15:48 original baseline and six minutes above the 3:10 fivefold target. The intermediate run's artifact audit caught two existing test IDs changed by temporary renames; both original names were restored on the final branch. GitHub branch protection now requires `release_evidence` on `main` with strict up-to-date and admin enforcement; no rulesets, PR review requirement, or direct-push restriction are configured. The separate R9 assessment and remaining gaps are in [R9](docs/backlog/R-engineering.md#r9-accelerate-ci-validation-fivefold-without-weakening-release-gates).

**R9.5 final validation hardening — complete (2026-10-15):** The first corrected-logic hosted attempt [38641838535](https://github.com/mbrakker/marketlense/actions/runs/38641838535) correctly withheld release approval but exposed a producer/validator rounding mismatch: the producer rounds raw-sample durations and their median independently, which can differ by one microsecond. It also exposed that a runner-specific absolute baseline path must resolve through the checked-in canonical baseline. The final validator now accepts only the canonical in-repository baseline and allows that one-microsecond serialization boundary while recomputing and exactly matching the producer comparison; malformed, incomplete, contradictory, duplicate, deterministic-mismatch, strict-failure and unrelated-warning evidence remains blocking. Full CI [38643758583](https://github.com/mbrakker/marketlense/actions/runs/38643758583) passed on code SHA `9497c021a36f1418f1379f1a6b1edd3664aedf09`, release ID `38643758583-1`. I inspected the 17-file bundle: the manifest and review bind to that SHA/run, all 11 required artifacts pass and each recorded SHA-256 and byte count matches, with zero issues. The run reports 7,592/7,592 tests passed, 86.34% coverage, all ten quality stages passed, and 17 mutation targets / 68 mutants / 67 killed with all existing floors met. All 7,547 unique node IDs in the preceding green run remain; 21 new unique IDs were added. The 24 additional telemetry rows are the same `unittest.subTest` parent-node records and multiplicities as the prior artifact. Job-timestamp wall was 11:39 (GitHub run duration 11:46): the tests prerequisite took 9:58, mutation jobs 5:54 and 5:11, and release assembly 1:36, so pytest was critical. This single run is 2:29 slower than the retained 9:10 three-run median and does not replace it. Summed active runner time was 22:41 versus the retained 22.2-minute median (+29 seconds / about 2%); GitHub reports zero billed milliseconds. The three-run R9 median therefore remains 15:48 → 9:10 (1.72×, 42% shorter), with the 5× target of about 3:10 still six minutes unmet. The prereq preflight still shortens the test-end-to-final-release-failure tail from 82 to 11 seconds and preserves upstream diagnostics, but no faster first PR red signal has been demonstrated; no separate fast lane is justified. `main` protection reads back required `release_evidence`, strict and admin enforcement enabled, force-push and deletion disabled; no review-count or push restriction, and no repository ruleset. No PR was opened or merged. R9.5 is complete; R9 remains Active and speculative performance work remains stopped pending a measured safe candidate.

#### S3. Simplify the PDF visual-heuristics boundary

[Full S3 specification](docs/backlog/S-simplification.md#s3-simplify-the-pdf-visual-heuristics-boundary).

#### S4. Give WordPress shortcodes semantic ownership

[Full S4 specification](docs/backlog/S-simplification.md#s4-give-wordpress-shortcodes-semantic-ownership).

## Deferred and excluded work

The authoritative statuses and short reasons remain above; the [original register](docs/backlog/archive/CONSOLIDATED_TODO-20261011-preconsolidation.md) preserves the full historical context. Do not activate intentionally deferred DAG scheduling, temporary-sandbox HTTPS migration, speculative provider failover or generic infrastructure work without a measured MVP need. [D13](docs/backlog/R-engineering.md#deferred-initiative-d13-evaluate-direct-openai-responses-migration) is a P2 evidence-gated endpoint comparison, not authorization to change the production default or to build stateful reasoning chains. [D14](docs/backlog/R-engineering.md#deferred-initiative-d14-evaluate-chatgpt-plan-debugging-inference-adapter) is a distinct P2 subscription-backed local debug experiment, not a universal API proxy or permission to change production routing, silently bill API operations or weaken grounding. Exclusions remain prohibited behavior, not queued tasks.

## Autonomous-MVP completion and publication safeguards

- A21 must show representative, fixed-cohort first-attempt readiness and controlled sandbox readback/replay on one exact HEAD. Follow P6 human editorial acceptance and E15 independent semantic-crop acceptance.
- Continue to distinguish an immutable `awaiting_review` package from release permission. Default is manual approval. The explicit `autonomous_mvp` approval overlay is **not** evidence that unattended public publication is safe.
- A18 and A19 must prove discoverable eligible report coverage, trustworthy report/request identity, verified acquired artifacts, finite failures, and recoverability. R7 is the separate full-state disaster-recovery outcome.
- Preserve source-grounded claims, method/period/cohort qualification, cost and retry budgets, idempotent public writes, and the intentional sandbox HTTP policy until production-host migration.

## Retained guardrails and dated evidence

- Never normalize cross-publisher metrics with incompatible definitions, geography, methodology, or time period.
- Never publish incomplete public pages for later enrichment; preview/draft is allowed only outside the public release surface.
- Never invent identity attributes for acquisition forms; map only configured, verified values.
- Never lower private-API promotion thresholds automatically.
- Never publish OCR, model, crop, vector, validation, filesystem, stack-trace, or other operator diagnostics as public product content.
- WordPress remains a rendering/publication boundary for intelligence; do not move report intelligence generation into the theme/plugin.

### A8 comparison implementation evidence — 2026-10-12

- Comparator source commit: `20ac0f406ab14bd5c6cb78ace2a64f7fab3e132e` (`fix: classify missing replay expectations as incomplete`; includes `8c70e4cef9612ae9452f4392e597dc747bf82685`, `feat: support replay comparison expectations`, and `9d8e98c4d8b25496954a48802adb23e64fc3041b`, `feat: compare retained model-call replay bundles`). The versioned comparator and JSON CLI are read-only and do not construct a provider client; complete compatible identity comparisons require retained prompt, model, policy, schema, selected-evidence, output, and artifact identities. The request supports optional safe-field compatibility expectations without returning expected or retained identity values. A missing expected candidate identity is added to `missing_fields`, leaves `expectation_mismatch_fields` empty, and classifies as `incomplete`; a present mismatch classifies as `incompatible`. A regression requires a compatible complete cohort, changed output identity, and baseline validation pass to candidate validation fail.
- Exact-HEAD verification: `python -m pytest -q tests/test_model_call_replay_comparison.py tests/test_llm_service.py tests/test_llm_service_boundary.py` — 45 passed. `python -m ruff check src/services/llm_service.py src/contracts/workflow_control.py src/contracts/model_call_replay_comparison.py src/services/_llm_service/audit.py scripts/quality/compare_model_call_replay_bundles.py tests/test_model_call_replay_comparison.py` — passed. `python -m ruff format --check src/services/llm_service.py src/contracts/workflow_control.py src/contracts/model_call_replay_comparison.py src/services/_llm_service/audit.py scripts/quality/compare_model_call_replay_bundles.py tests/test_model_call_replay_comparison.py` — passed. `python -m mypy src/contracts/model_call_replay_comparison.py src/contracts/workflow_control.py src/services/_llm_service/audit.py src/services/llm_service.py scripts/quality/compare_model_call_replay_bundles.py` — no issues in 5 source files.
- CI checks passed: `python scripts/ci/check_role_io_boundaries.py`, `python scripts/ci/check_service_boundary_map.py`, `python scripts/ci/check_contract_schemas.py`, `python scripts/ci/check_documentation.py`, and `python scripts/ci/check_repository_hygiene.py`. Backlog checks passed: `python -m pytest -q tests/test_backlog_organization.py` — 7 passed; `python scripts/ci/check_backlog_source.py` — 33 active rows/sections, zero duplicate IDs, missing/orphan sections, or title mismatches. CLI `--help` was inspected. Tests exercise exact equivalence/repeatability, compatible output changes, incompatible cohorts, incomplete and malformed legacy bundles, comparable validation regression, deterministic field ordering, expectation mismatch without value disclosure, zero provider calls, no external writes, and private-content non-disclosure.
- Inspected deterministic synthetic CLI JSON: matching complete bundles returned `equivalent`; changed output/artifact identity returned `compatible_but_changed`; changed output identity with validation pass-to-fail returned `materially_regressed`; legacy inputs returned `incomplete`. For `--expect schema_sha256=...`, both-sides-missing and candidate-missing cases returned `incomplete`, included `schema_sha256` in `missing_fields`, left mismatch fields empty, and set `expectations_met=false`. A present model mismatch returned `incompatible` with only `model` in `expectation_mismatch_fields`; mixed missing schema and mismatched model returned `incomplete` with `IDENTITY_INCOMPLETE`, `COHORT_INCOMPATIBLE`, and `EXPECTATION_MISMATCH`. Repeated JSON was byte-identical, and expected values were absent from output.
- Retained-artifact limitation: no complete serialized model-call replay bundles or eligible real pair were available in the checked-in evidence corpus. Existing audit rows lack per-call policy, selected-evidence, output, and artifact identities; report lineage has no stable per-call join. Full comparison behavior is therefore demonstrated with synthetic fixture bundles only, and retained identity hashes are shape-checked but their producer derivation is not independently authenticated. A8 remains Active pending real retained-bundle verification; mapped ARCH-I was not changed by this fix.

### Non-negotiable publishing guardrail

**Implemented behaviour versus release permission:** Base configuration requires manual approval. The explicitly selected `autonomous_mvp` overlay enables checksum-bound, policy-gated approval of clean report/briefing packages through the existing ledger, outbox, WordPress idempotency and readback (`87add22f`); the current Signal candidate path is manually held by its override marker. This implementation is **not** evidence that P6 editorial acceptance, E15 visual acceptance or A21 full-graph first-attempt/readback proof are complete. Unattended public production writes remain a release hold until source safety, no internal-ID leakage, crop completeness, editorial quality, duplicate suppression, recovery/rollback and reliable WordPress readback have been independently demonstrated and explicitly approved. Sandbox-only canaries are not blanket production authorization.

### Current-state evidence (as of the source register's 2026-10-08 reconciliation)

- Canonical workflow-control, budgets, recovery, model-policy routing, source identity, artifact lineage, publish readiness, and idempotent WordPress publication boundaries are implemented with retained evidence. Manual approval remains the base default; the explicit `autonomous_mvp` overlay adds gated automatic approval, not a waiver of unresolved public release-quality gates.
- WordPress has baseline public render safety, private inbox persistence, responsive navigation/search/filter implementation, and authenticated draft/readback support. P2 still requires a bounded/redacted PHP event contract; P4/P5/P10 retain specific implementation/interaction and hosted operational proof gaps rather than requiring these baseline capabilities to be rebuilt.
- `sync-wordpress-intelligence` has retained evidence for **64 public content entities** — 47 reports, 5 briefings, and 12 signals — **plus 29 publishers**. Do not describe that as 64 total entities.
- HTTPS on the temporary sandbox is intentionally deferred to production-host migration under P3; it is not counted as an autonomous-MVP implementation blocker.
- P6 is an editorial human-acceptance outcome, not an automated-gate implementation gap.
- P7 is not closeable until its measurement semantics distinguish HTTP probe timing from real browser DOM/load timing and report baseline regression separately from target attainment.
- CI covers formatting, typing, architecture/import checks, forbidden patching, hygiene, coverage, mutation, prompt regression, release-evidence archival, PDF candidate/crop/trend gates, public report-quality gates, and WordPress staging verification when configured.
- Current preflight, browser-doctor, synthetic smoke, queue recovery, exact-HEAD canaries, and editorial cohorts provide valuable partial proofs, but no single profile-derived doctor or representative first-attempt SLO yet proves that a clean installation can complete the selected workflow without operator repair.
- Existing reports have strong evidence, summary, insight, counter-signal, and expert-commentary capabilities, but decision logic, methodology applicability, narrative composition, and visual selection are not yet governed by one typed consultancy-grade story model.
- Durable process recovery does not yet amount to disaster recovery: the mutually dependent databases, artifact trees, lineage, queues, and idempotency records lack a retained consistent backup/restore drill.

### Final Step 2 acceptance-integrity correction — 2026-10-21

- The editorial acceptance boundary now preserves Step 2 supporting pages/notes separately, compares reviewer page sets against the retained binding, and requires an immutable source-PDF/review-response-hash-bound adjudication for approved page differences. The frozen-five roster is independently loaded from the committed Step 0 reference metadata and hash-verified retained artifacts; the substitution regression is blocked and the exact roster remains 29/29. Provider-free reconciliation of the retained v3 manifest produced 49 approved, 4 revision-required, and 1 unavailable/unresolved, with three page differences adjudicated and Activate Outlook held for a factual segment-binding error. Focused acceptance tests passed 44/44; affected Step 2/evidence/regeneration tests passed 210 with one expected skip and one deselection. Targeted actual-PDF checks remain shadow-only; no canonical or publication mutation occurred. Step 2 remains **PARTIAL/NO-GO** for Step 3 pending the held editorial rows, fresh full-cohort selection evidence, and P6 human acceptance. See `docs/quality/verified-claims-step2-visual-shadow-20261018.md` and `docs/quality/verified-claims-step2-page-adjudication-20261021.json`.

### Review-manifest acceptance-integrity gap closure — 2026-10-21

- Acceptance now validates the actual review manifest against the existing exact 29 frozen-five plus 25 additional-five roster, including the explicit unavailable identity; malformed, missing, duplicate, substituted, wrong-report, wrong-cohort, and availability-mismatched records fail coverage. Accepted page adjudications are bound to both recorded original page sets and current Step 2/reviewer page sets, with order-insensitive valid multi-page support. Reconciliation compares final claim, report/candidate identity, source identity and hashes, inspected pages, and retained evidence context before reusing historical decisions; conflicting source rows fail closed. Provider-free v4 reconciliation preserved all 54 identities, 49 approved / 4 revision-required / 1 unresolved decisions, the three valid Reuters/Adjust adjudications, and 39 separately accounted reference variants. Focused acceptance tests passed 53/53; no provider, canonical, readiness, publication, or WordPress writes occurred. Step 2 remains **PARTIAL/NO-GO** and Step 3 remains unstarted because semantic/editorial holds, fresh Step 1 effectiveness evidence, the unavailable binding, and P6 human acceptance remain open. See `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### Final factual/editorial quality closure — 2026-10-21

- `_acceptance_summary()` now requires every eligible review record to carry both exact `approved` and `accepted` states; malformed, unknown, pending, blocked, and contradictory states fail closed, while the explicit unavailable identity remains outside the eligible gate. The historical v8/v9 reviewer bound `supporting_image_indices` and image-keyed source notes to retained Step 2 support pages; the superseding full-context correction below preserves that provenance separately and attaches all bounded inspected pages. Focused editorial acceptance tests passed 65/65. The exact provider-free frozen-five replay preserved 15 cases, 39 variants, five PDF hashes, 29 selected IDs, and 29 theme slots. Fresh final targeted GPT-6 Luna High review of the seven affected claims used 7 calls, 132,330 tokens, $0.018526, and 135.585 seconds summed: Reuters pages 12/41 were correctly retained; Activate Outlook remained held for the source-confirmed chart reversal; eCommerce, Bigcommerce guest checkout, and both Bain claims remained revision-required for source qualifiers. Step 2 remains **PARTIAL/NO-GO** for Step 3; no canonical, readiness, publication, or WordPress write occurred. Details and the incidental aborted two-call CLI invocation are recorded in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### Independent full-context review and corrected-claim cycle — 2026-10-21

- Superseding the historical retained-pages-first wording above: independent editorial review now attaches the complete validated `inspected_physical_pages` set in deterministic order. Step 2 support pages remain separate historical provenance and cannot suppress alternative inspected pages. The exact seven-claim full-context comparison used 7 calls, 214,536 tokens, estimated cost $0.026795, and 144.259 seconds; it preserved factual fail-closed behavior but Reuters search selected physical page 10 instead of page 12 and was blocked by existing reconciliation. Reuters browsers remained supported on page 41. A retained-pages-first experiment was not adopted. No unsupported claim was accepted.
- The five held IDs then ran through isolated existing correction/verification and a fresh independent editorial review: 17 calls, 479,584 input tokens, 17,865 output tokens, 497,449 total tokens, estimated cost $0.056891, 257.526 seconds. Three fresh outcomes were accepted (`activate-ecommerce-capability-stack`, `guest-checkout-abandonment`, `market-growth-share-breakdown`); Activate Outlook was source-supported but blocked by a [4,5] versus [5,6] page reconciliation difference; `cloud-platform-catalysts` remained revision-required because the correction retained “across sectors” rather than the required per-sector qualifier. The exact frozen provider-free replay remains 15 cases/39 variants, five matching hashes, 29 IDs, and 29 theme slots. Step 2 remains **PARTIAL/NO-GO**; Step 1/E18, P6, and Step 3 readiness remain open. No canonical, readiness, publication, or WordPress write occurred. See `docs/quality/verified-claims-step2-visual-shadow-20261018.md` for the per-claim ledger and source hashes.

### Targeted factual acceptance and replay-integrity correction — 2026-10-21

- Targeted replay accounting now validates requested stable IDs before provider dispatch, reports full-roster counts separately from subset counts, marks filtered runs `subset_only`, and returns actionable no-dispatch results for unknown, ambiguous, or unavailable-only IDs. Focused replay coverage passed 48 tests with 1 expected skip; provider-free replay preserved 15 reference cases / 39 variants, 29 retained IDs, 29/29 theme slots, and five matching source hashes. The first retained Activate targeted run was deliberately not accepted because it produced an aggregate-only claim with an incorrect page citation; this is not a live selection-improvement claim.
- A fresh corrected Activate replay against physical pages 5–6 verified the exact `$128B / 5.7%` Internet-access, `$108B / 4.7%` advertising, and `$66B / 2.3%` paid-content relationships, and independent review accepted the same page set. A fresh corrected Bain replay against physical page 1 restored “top 20 gainers per sector” and December 31, 2015–2020 while preserving the distinct cloud/platform strategy conclusion; independent review accepted it without duplicating the accepted market-growth insight. The new immutable source-grounded record is `docs/quality/verified-claims-step2-page-adjudication-20261022.json`; the historical rejected Activate adjudication was not reused.
- The two corrected targeted cycles used 6 provider calls, 166,435 total tokens, and $0.019111 estimated cost. No canonical, readiness, publication, or WordPress writes occurred. Focused targeted factual acceptance is **PASS**, but overall Step 2 remains **PARTIAL/NO-GO** because these are post-selection replays and fresh Step 1 selection effectiveness, repeated-run stability, P6 human acceptance, and canonical source-binding completeness remain open. Step 3 remains unstarted. See `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### Ten-report Step 1/E18 acceptance evidence — 2026-10-21

- The exact frozen ten-report cohort was run in isolated fresh state and all ten source SHA-256 values matched. The first live run retained 59 Step 1 candidates and the explicit Step 2 shadow replay evaluated all 59 claims (58 verified first pass, 1 failed verification, no unresolved/skipped claims). A fresh independent claim-level LLM review recorded 57 approved, 1 revision-required and 1 unresolved. This evidence is recorded in `docs/quality/verified-claims-ten-report-acceptance-202610/`.
- The shared-batch repeatability attempt failed systemically (8 canary timeouts, 2 validation failures) and reused one run directory; it is not accepted as a clean second selection evaluation. The clean supplemental isolated rerun covered the five missing reports with 168 calls, 1,896,381 input tokens, 352,004 output tokens, $0.431351 estimated cost, and 2,929.71 seconds; the other five reports still lack a clean second evaluation. No deterministic selector defect was reproduced, so no ranking/fallback production change was justified. Step 1/E18 remains **Active/PARTIAL**; P6 and Step 3 remain open. Do not close this item from post-selection replay or claim live selection improvement without two clean independent evaluations and a source-recall review.

**Independent source-grounded audit — 2026-10-22:** The exact ten-report PDFs and retained artifacts were reviewed at physical-page level for all 59 final-editorial rows. The audit recorded 33 HIGH, 22 MEDIUM, 4 LOW, and 0 INVALID source-grounded rows, with no independently confirmed unsupported material claim marked verified. It identified bounded omissions within covered themes (Reuters AI-browser impact, KPMG execution tooling, Criteo campaign-cost increase, Deloitte discovery-speed, Emplifi positive-resolution repeat buying, and StackAdapt first-party/contextual data), one Emplifi final-stage roster substitution, one Algolia shadow binding-continuity limitation, and three provisional page recoveries. The Step2 replay helper now documents that it evaluates `insights_final`, not the raw candidate pool. No selector, fallback, minimum-count, cache, canonical, publication, or WordPress change is justified from this post-selection audit. E18/Step1 remains **Active/PARTIAL**; P6 and Step3 remain open. Full matrix and before/after ledger: `docs/quality/verified-claims-ten-report-acceptance-202610/source-grounded-editorial-audit.md`.

**Correction evidence — 2026-10-22 (ten-report integrity follow-up):** The confirmed audit defects now have fail-closed guards: materially changed visual corrections no longer inherit original evidence/metric bindings; unmatched final-stage IDs cannot displace eligible candidate lineage; fidelity-backed quote pages are restored only when one physical PDF page is authoritative; malformed verification responses are distinguished from substantive rejection and remain bounded to two correction/two verification attempts; and `--provider-free --live` is rejected before dispatch. Focused tests passed 66, 147 (1 expected skip), 395, and 202 (1 expected skip, 1 deselection); changed-file Ruff passed except the regeneration module's seven pre-existing findings. Provider-free replay preserved the exact frozen-five 29 IDs, 29 theme slots, 39 variants, five matching hashes, and zero calls; it provides no fresh live selection or correction-quality evidence. Step 1/E18 remains **Active/PARTIAL** and Step 2 remains **PARTIAL/NO-GO**; canonical/publication/WordPress writes remain absent, and Step 3 remains unstarted. Details and limitations are recorded in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Integrity checkpoint — 2026-10-22:** The generated verified-claims v1.1 contract snapshot was updated and the no-update schema gate passed. Final stable-ID lineage is now validated before generated, cached, and targeted-regeneration final insight output can return; invalid, duplicate, empty, or conflict-excluded identities fail closed with bounded diagnostics, while valid same-ID editorial wording and protected evidence bindings remain intact. The exact frozen-five provider-free replay remains 29/29 IDs and theme slots across 15/39 cases/variants with five matching source hashes and zero calls. A targeted Criteo replay verified the corrected expectation-vs-measured-ROI wording first pass (2 calls, 15,123 tokens, `$0.001947`, 20.344s); it is not full-cohort selection evidence. The focused checkpoint suite passed 253 tests with 1 deselected. Step 1/E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains unstarted; no canonical, readiness, publication, or WordPress write occurred.

**Regeneration lineage checkpoint — 2026-10-22:** `_handle_insights_bundle_regeneration()` now uses one conflict-checked, source-bound eligible candidate pool for final validation, factual restoration, selection, and prior-roster recovery; stale prior IDs and conflicting source bindings cannot be restored from final text or an evidence ID alone, while valid same-ID editorial repairs retain their wording. The artifacts schema already rejects malformed/missing final identities and permits empty intermediate state, so no duplicate lineage validation was added. Retained KPMG quote-4/page 35, Algolia quote-001/page 26, Bain quote-4/page 1, Emplifi page-4 final-stage replacement, and Criteo 61%/page 5 continuity were verified without editing historical artifacts. Provider-free frozen-five replay remains 15/39 cases/variants, 29 IDs, 29/29 themes, 5/5 hashes, and zero calls; focused verification passed 541 tests with 1 skip and 1 deselection. The shared ten-report batch remains invalid (8 semantic-validation canary timeouts, 2 validation failures, reused run directory) and its cause is not established; no selector/reliability policy change is justified. Step 1/E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains unstarted. No canonical/publication/WordPress write occurred.

**Live repeatability and release-integrity evidence — 2026-10-22:** The exact five previously missing reports (DoubleVerify, Adjust, Bain, Emplifi, StackAdapt) completed a fresh isolated replay at `6f09874c` with 181 provider calls, 1,729,700 input tokens, 373,333 output tokens, `$0.421650`, and 2,649.459 seconds. Bain, Emplifi, and StackAdapt passed validation/readiness; DoubleVerify failed on a confirmed noisy-chart metric-label false positive and Adjust failed public identifier readiness. The precise-span validator correction at `08be09bf` made DoubleVerify pass a corrected 85-call two-report follow-up using 1,003,936 input tokens, 163,685 output tokens, `$0.209432`, and 1,559.072 seconds; Adjust failed closed on a separate unsupported 2024–2025 timeframe/incomplete numeric result after three bounded repairs. The composite citation-ID sanitizer correction at `9e32ac36` was confirmed by a provider-free re-render of the retained valid Adjust artifact with zero internal-ID matches. Exact evidence-ID overlap against the initial live roster was DoubleVerify 1/5, Adjust 0/6, Bain 3/5, Emplifi 0/5, and StackAdapt 0/5; this is repeatability evidence, not a selector-quality improvement. One clean isolated repeat now exists for each ten-report member, but no report has two clean independent repeats. Source-recall remains strict 0/6, no unsupported claim was promoted, and no canonical/publication/WordPress write occurred. Step 1/E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, P6 remains open, and Step 3 remains unstarted. Evidence: `docs/quality/verified-claims-ten-report-acceptance-202610/repeatability-analysis.json` and `source-grounded-editorial-audit.md`.

**Step 3 verified-fact canary evidence — 2026-10-22:** The opt-in, shadow-only downstream authority boundary is implemented in the current worktree: visual terminal facts are source-hash/page bound, discovery evidence is non-authoritative, final insights/summary/metric spine/key figures/expert-social inputs and regeneration consume the admitted fact projection, quotes are omitted, and incomplete cache metadata fails closed. Focused GPT-6 Luna High runs against Criteo, Adjust, and DoubleVerify produced 5/5, 5/5, and 5/5 admitted fact snapshots respectively; their full-page PDF checks found no material factual mismatch. Algolia evaluated six candidates but one remained unresolved after its bounded correction path, so admission correctly produced no final artifact. The four isolated ledgers recorded 17/19/17/17 calls, 219,909/339,254/217,365/419,150 total tokens, `$0.035493`/`$0.050020`/`$0.037759`/`$0.057017`, and 339.882/389.581/379.156/375.670 seconds for Criteo/Adjust/DoubleVerify/Algolia. The focused regression suite passed 498 tests; compileall, contract schema, and diff checks passed. This does not establish full-ten downstream quality or fresh retained-cohort provider-free fact snapshots, so Step 3 remains **PARTIAL/not ready to close**, Step 2 remains **PARTIAL/NO-GO**, and no canonical, readiness, publication, or WordPress write occurred. Details: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Step 3 stabilization evidence — 2026-10-22:** Commits `9f716f56`, `aad0ac0a`, `651e59b5`, `665d029f`, and `5b8fbb3f` restore the hosted formatting gate, admit individually valid verified facts when sibling candidates are explicitly unresolved or failed, fail closed on incomplete/duplicate/unexpected/malformed result accounting, prevent modulo assignment of unsupported editorial themes, mark synthetic verified-fact spans as non-quote analytical provenance, reuse the existing minimum insight threshold, and keep the regression modules below the repository long-file limit. The retained Algolia verification cache replay now accounts for **6/6** results and admits **5 facts / 1 unresolved** through the current boundary; no provider call or artifact mutation occurred. A current-head rebind replay preserved Criteo/Adjust/DoubleVerify metric-spine and key-figure counts at **4/2, 2/2, and 1/0** respectively. The affected suite passed **530 tests with 1 skip in 20.96 seconds**; formatting, compilation, public-report quality, and diff checks passed. The ten-report retained Step 2 records still admit **0/59** because they have no authoritative verified-fact snapshots, so no full-ten Step 3 run is claimed. Step 3 remains **PARTIAL/not ready to close**, Step 2 remains **PARTIAL/NO-GO**, and no canonical, readiness, publication, or WordPress write occurred. Details: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

Prior hosted CI run `39815198918` passed **8,008 tests with 1 skip** and both mutation partitions, but the release-evidence prompt-fixture gate failed on the pre-existing Step 2 validation-family token/cost drift (**9,597 vs 8,004 tokens; +19.90%; $0.001720 vs $0.001560; +10.26%**), reproduced by a full rerun. Final-SHA run `39818845777` passed the tests and both mutation partitions and reproduced the same release-evidence failure. No Step 3 prompt/config change caused it and the gate was not weakened; the aggregate status therefore remains **PARTIAL**.

Local aggregate-gate limitation: the supported-runtime-independent pytest pass was 7,968 passed, 2 skipped, and 32 deselected before the pre-existing CPython-3.14/native-CPython-3.12 wheelhouse test failure stopped coverage and mutation locally; hosted CI is required for the supported full gate.

**Verified-facts authority boundary — 2026-10-23:** Commit `b312b377` makes the
opt-in verified-facts snapshot the sole source-fact authority for preparation,
evidence, metrics, quantities, claim support, grounding, public editorial
quality, and scoped regeneration. It preserves source identity/SHA-256,
physical-page and inspected-page checks, unique IDs, exact references,
protected metric bindings, cache/regeneration lineage, editorial coverage, and
publication-readiness fail-closed behavior; normal mode remains unchanged.
Structured composite observations are retained without speculative numeric
enrichment. The affected clean-worktree suite passed **726 tests**; selected
file Ruff, compileall, and diff checks passed. Provider-free retained replay
still covers 15 cases/39 variants with five matching hashes and zero calls, but
the retained records contain no authoritative verified-fact snapshots. Four
fresh GPT-6 Luna High frozen-member runs (Criteo, Adjust, DoubleVerify,
Algolia) completed in unchanged normal mode with validation/readiness pass and
no publication writes: 150 calls, 1,454,059 input tokens, 306,787 output
tokens, `$0.345472`, and 2,605.674 seconds. Because the standard runner did
not inject verified-fact snapshots, this is normal-mode regression evidence,
not proof of verified-mode editorial quality. The subsequent exact ten-report
normal-mode run completed terminal accounting for 10/10 members: 6
validation/readiness passes and 4 fail-closed outcomes
(`summary_safe_removal_target_unresolved`, `validation_failed` x2, and
`publish_readiness_failed`), using 372 calls, 3,843,807 input tokens, 744,894
output tokens, `$0.880189`, and 5,240.420 seconds. All remained unpublished
with no WordPress writes. The four-report run had Adjust and Algolia pass, so
the ten-run failures are recorded as live normal-mode reliability limits, not
attributed to the verified-facts boundary without a controlled causal
comparison. The standard runner produced no authoritative verified-fact
snapshots; fresh live verified-mode editorial generation and independent PDF
review remain open. Step 2 remains **PARTIAL/NO-GO** and Step 3 remains
unstarted; no status is closed from this checkpoint alone. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Fresh live Adjust acceptance after public-repair correction — 2026-11-03:**
Hosted CI was green on `4515f36b` (`41602367146`); exactly one new isolated
provider-backed run used the frozen PDF SHA
`ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3` with no
WordPress target. Visual admission passed 7/7 with 0 quarantined, verified
facts were 7, final insights were 7, and unsupported/unresolved retained
factual claims were 0/0. The prior unsupported `executive_advisory` target
did not recur. The run instead failed closed with
`regeneration_target_item_unchanged` after one bounded regeneration call: the
public reviewer rejected a weak gaming implication, a malformed derived
31%-metric display, and an unscoped report-level coverage/distinctness gap.
Measured totals were 152 provider calls, 1,033,800 input tokens, 185,087
output tokens, `$0.209313`, 6 file-search calls, and 1,669.032 seconds; there
were 0 structured recoveries, 0 automatic repairs, 0 retries, and 0 operator
interventions. No HTML or publication write was produced. This is
**PARTIAL/NO-GO** evidence; the exact artifacts and PDF source audit are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Per the single-run acceptance rule, no stochastic
rerun was started.

**Evidence update — 2026-11-03 (public repair/render contract correction):**
The retained Adjust public-review failure is now reproduced provider-free at
the correct boundary. Derived claim-ledger, metric-spine, key-figure, summary,
quote, and uniquely sourceable advisory findings route only to existing
supported producer paths; an explicit unmappable `executive_advisory` issue
returns a fail-closed skip instead of crashing or broadening repair. Verified
semantic review now consumes the renderer's bounded, evidence-eligible public
rows as complete metric/figure cards, while full retained-claim validation
remains separate. Metric-ledger context and optional forecast status are
preserved when authoritative data supplies them, and deterministic advisory
confidence boilerplate is removed. The focused metric-copy/pre-E2E suite passed
60 tests, the broader affected regression set passed 337 tests, contract
schemas and changed-file Ruff/mypy passed, and hosted CI passed on `53971638`.
The one post-CI isolated Adjust run then exercised the corrected provider path
but failed before HTML at `regeneration_target_item_unchanged`, with three
remaining editorial-quality errors and no publication write. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Details are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-10-31 semantic authority migration (implementation
based on `e7f4fd1a`):** Active semantic gates now use existing LLM stages for
material grounding, public-editorial quality, report qualification, category
fit, visual significance, and cross-report agreement; deterministic code keeps
technical source/schema/identity and publication authority. Grounding and
public-editorial identities were advanced, the valid checks-plus-unsupported
rejection pair is now accepted only when identity-consistent, and the prompt
fixture baseline was regenerated through tooling (113,206 tokens, `$0.024974`,
51 fixtures; gate passed). Focused semantic/contract tests (83), canonical
verified-grounding tests (16), changed Ruff, compilation, and full mypy (0
tracked errors across 786 files) passed. The provider-free replay covered all
15/39 Step 0 reference cases but had no current-worktree retained artifacts or
source PDFs, so it supplies no live quality result. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full details and artifact path are in the Step 2
quality report.

Ruff, compileall, and diff checks passed. Provider-free retained replay still
covers 15 cases/39 variants with five matching hashes and zero calls, but the
retained records contain no authoritative verified-fact snapshots. Four fresh
GPT-6 Luna High frozen-member runs (Criteo, Adjust, DoubleVerify, Algolia)
completed in unchanged normal mode with validation/readiness pass and no
publication writes: 150 calls, 1,454,059 input tokens, 306,787 output tokens,
`$0.345472`, and 2,605.674 seconds. Because the standard runner did not inject
verified-fact snapshots, this is normal-mode regression evidence, not proof of
verified-mode editorial quality. The subsequent exact ten-report normal-mode
run completed terminal accounting for 10/10 members: 6 validation/readiness
passes and 4 fail-closed outcomes (`summary_safe_removal_target_unresolved`,
`validation_failed` x2, and `publish_readiness_failed`), using 372 calls,
3,843,807 input tokens, 744,894 output tokens, `$0.880189`, and 5,240.420
seconds. All remained unpublished with no WordPress writes. The four-report
run had Adjust and Algolia pass, so the ten-run failures are recorded as live
normal-mode reliability limits, not attributed to the verified-facts boundary
without a controlled causal comparison. The standard runner produced no
authoritative verified-fact snapshots; fresh live verified-mode editorial
generation and independent PDF review remain open. Step 2 remains
**PARTIAL/NO-GO** and Step 3 remains unstarted; no status is closed from this
checkpoint alone. Details: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts validation-authority correction — 2026-10-23:** The current
cleanup keeps normal full/inline/deferred validation unchanged while verified
facts defer legacy semantic/numbers prose heuristics to the authoritative
grounding path. Verified public grounding now fails closed on missing or
unknown evidence IDs, missing public verdicts, malformed classifications,
empty explanations, and contradictory outcomes; the existing structural,
source/hash/page, metric-binding, regeneration, and publication safeguards
remain active. Focused/expanded/current repository runs passed **100 / 790 /
8,035** tests (the last with **2 skipped** and the CPython-3.14-incompatible
wheelhouse test excluded). Provider-free retained replay passed after an
in-memory use of the existing canonical verified-evidence projection for
Criteo, Adjust, and DoubleVerify; no provider or publication calls occurred,
and no authoritative Algolia or ten-report snapshots are available. The
release-evidence prompt fixture still reports intentional validation-family
drift (**9,835 vs 8,004 tokens; +22.88%**), so it was not weakened. E18 remains
**Active/PARTIAL**, Step 3 remains **unstarted/not ready**, and the evidence
report records the complete limitations.

**Hosted CI follow-up — 2026-10-23 (`4a89aca0`, run `39910854380`):** The full
tests/coverage job, both mutation partitions, architecture import gate, type,
policy, schema, documentation, hygiene, and WordPress subproject checks
passed. The earlier architecture-import failure was corrected by moving the
verified-facts implementation to the utility layer while preserving the
existing compatibility import facade. Release evidence remains **PARTIAL**
because its prompt-fixture gate measured **108,624 vs 106,658 total tokens
(+1.84%)**, including **9,835 vs 8,004 validation tokens (+22.88%)**, and
**$0.001744 vs $0.001560 validation cost (+11.79%)**. The gate was not
weakened. This run provides no fresh verified-mode generation or ten-report
authoritative snapshot, so E18 stays **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**; no canonical or
WordPress write occurred.

**Verified-facts authority-mode follow-up — 2026-10-23 (`8bc5d67c`):** Explicit
verified validation modes now share one validated canonical snapshot boundary;
legacy evidence cannot enter preparation, grounding, summary evidence, or
verified-mode cache reuse. The exact frozen-five provider-free replay remains
15/39 cases/variants, 29 retained IDs, 29 themes, five matching PDF hashes,
and zero calls. Clean verification passed 166 focused and 8,047 repository
tests (2 skips); the required prompt-fixture gate remains red at 108,348 vs
106,658 total tokens and 9,559 vs 8,004 validation tokens. A retained Adjust
shadow claim passed with 2 GPT-6 Luna calls, while an isolated verified-mode
validation attempt correctly failed closed on retained legacy span labels and
incomplete projection context. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. No canonical,
publication, or WordPress write occurred; details are in the Step 2 evidence
report.

**Verified semantic-input authority and prompt cleanup — 2026-10-23
(`8fce73a1`):** Lower-level verified grounding now rejects stale, conflicting,
duplicate, incomplete, or omitted precomputed semantic inputs before prompt
rendering or cache reuse, while valid canonical inputs remain accepted. The
grounding authority policy is system-only; legacy visual/OCR corroboration is
preserved there and verified mode remains canonical-fact-only. The exact
provider-free frozen-five replay remains 15/39 reference cases/variants, 29
retained IDs, 29 theme slots, five matching PDF hashes, and zero provider
calls. Hosted run `39934588808` passed tests/coverage, both mutation
partitions, static/policy/schema/documentation/hygiene gates, and WordPress
subproject checks; only the unchanged prompt-fixture gate failed at 108,275 vs
106,658 total tokens and 9,486 vs 8,004 validation tokens. The retained
DoubleVerify/Adjust verified-mode validation probes failed closed on
non-substantive grounding output and made no canonical or publication writes.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Details are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Prompt fixture baseline acceptance — 2026-10-23 (accepted):** The canonical
three-iteration baseline builder regenerated
`docs/quality/prompt_fixture_corpus_baseline_2026-04-26.json` after the
verified-grounding prompt changes. The unchanged fixture gate passes at
108,275 total tokens / `$0.024049` versus the prior 106,658 / `$0.023887`
(+1,617 tokens, +$0.000162); validation is 9,486 / `$0.001709` versus 8,004 /
`$0.001560` (+1,482, +$0.000149). The increase is accepted as the measured
cost of canonical evidence authority, protected metric coverage, complete
verdict requirements, and editorial factual review. Thresholds, pricing,
fixtures, and factual safeguards were unchanged. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending hosted CI and real-report verified-mode
editorial evidence. Details: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Post-CI prompt baseline and real-report editorial evaluation — 2026-10-23
(latest evidence):** The regenerated prompt baseline is accepted and hosted
run `39949908828` is green across tests/coverage, both mutation partitions,
release evidence, static/type/policy/schema/documentation/hygiene gates, and
WordPress subproject checks. The exact provider-free frozen-five replay still
covers 15 cases/39 variants, 29 retained identities, 29 theme slots, and five
matching PDF hashes with zero calls. Fresh GPT-6 Luna High Step 2 replay of
the retained Adjust/Criteo/DoubleVerify set produced 7 first-pass verified, 3
verified-after-retry, and 5 failed-closed outcomes; Algolia produced 4
first-pass verified, 1 verified-after-retry, and 1 failed-closed outcome.
Independent editorial review approved all 10 verified claims in the first set;
Algolia was PARTIAL with 4 approved, 1 revision-required population qualifier,
and 1 unresolved/source-page reconciliation issue. No canonical or WordPress
write occurred. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** because retained
public evidence still uses the legacy findings pack and the Algolia lineage
issues require downstream regeneration. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts JSON/provenance correction and fresh retained-PDF replay —
2026-10-23 (latest evidence):** Image-backed Responses now request provider
JSON-object output and reject explicitly incomplete Responses results; the
existing first-object recovery remains a fallback. Visual verification has an
explicit GPT-6 Luna High policy with a 16,384-token ceiling while correction
remains 4,096, and bounded retry counts are unchanged. Verified regeneration
now reuses the canonical evidence-span index and clears evidence text, pages,
and spans when a `verified-fact:` ID cannot resolve, preventing stale discovery
text from masquerading as canonical evidence. Focused coverage passed 281
tests. The exact frozen-five provider-free replay remains 15/39 cases/variants,
29 identities, 29 theme slots, five matching hashes, and zero calls.

The retained malformed audit has 12 `Extra data` and four `Unterminated
string` classifications, but no raw payloads were retained for exact replay;
synthetic recovery/incomplete-status regressions are covered. A fresh
shadow-only GPT-6 Luna High replay of the retained Criteo, Adjust, DoubleVerify,
and Algolia PDFs evaluated 21/21 claims: 20 first-pass, one after retry, zero
unresolved/failed/skipped; 44 calls; 678,301 input / 47,738 output tokens;
726,039 total tokens; `$0.091701`; 596.144 seconds; all provider statuses
completed and parse-valid. Physical-page inspection found no independently
confirmed unsupported material claim. Algolia's 53%/51% wording retains the
Total 2025/2024 or total-sample qualifier. The agentic-search result inspected
pages 26/9/27 and uses page 9 as the visual supporting page because the PDF
contains the same 17%/61% Total n=1,100 chart on pages 9 and 26; exact
page-26 reconciliation remains documented as a limitation.

This is fresh Step 2 visual-shadow evidence, not a causal live-selection
improvement claim and not a fresh downstream canonical/public artifact run.
The user-owned dirty `artifact_normalization.py` plus an untracked duplicate
file still make local full type/regeneration checks non-representative; the
targeted Ruff run has only the two pre-existing storage findings. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. No canonical, publication, or WordPress write
occurred. Full evidence and limitations:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

Hosted verification for this latest correction passed on exact SHA
`1abff7409c5c68d49f35740aed6d808616996a49` in run `40002252041`: the tests,
both mutation partitions, and `release_evidence` all passed, including the
accepted prompt-fixture baseline. The actual shared worktree still contains
user-owned dirty `artifact_normalization.py` changes and an untracked duplicate
file; they were excluded from the commits and remain a local limitation only.

**Downstream verified-fact E2E checkpoint — 2026-10-23:** The existing
verified-fact admission → editorial generation → metric-spine/key-figure →
grounding → public-quality path was replayed from the retained hash-matched
Step 2 PDFs/results for Criteo, Adjust, DoubleVerify, and Algolia without
visual calls, canonical mutation, readiness mutation, publication, or
WordPress writes. Criteo, Adjust, and DoubleVerify each admitted 5/5 facts and
produced 5 final insights with zero protected-field mismatches; Adjust passed
downstream validation with warnings, while Criteo and DoubleVerify failed
substantive grounding checks and were not treated as publication-ready.
Algolia correctly failed closed: its six-fact result did not fit the retained
five-theme editorial/evidence-pack snapshot, so no final artifact was claimed.
The completed artifacts passed the public-report quality gate and direct PDF
page inspection. The replay used 42 downstream ledger rows, 381,058 input +
198,163 output tokens, 41,901 cached input tokens, `$0.133416`, and
995.829 seconds for the three completed reports; Algolia's 19 diagnostic rows
are excluded from the quality comparison. This is post-selection integration
evidence, not fresh live-selection evidence. Step 2 remains **PARTIAL/NO-GO**,
Step 3 remains **unstarted/not ready**, and E18 remains **Active/PARTIAL**.
Details and exact per-report failures are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

The final formatting follow-up is pushed as `3e85cca9acd317d32a32f40b195792ca76c28914`.
Hosted CI run `40021563321` passed `tests`, both mutation partitions, and
`release_evidence`; this does not change the downstream PARTIAL/NO-GO or
Step 3 not-ready status.

**Verified grounding complete-fact context correction — 2026-10-24:** The
verified grounding path no longer projects authoritative metrics through a
fixed field list. It forwards the complete validated metric and batch-scoped
canonical fact object, keeps normal mode unchanged, and advances the grounding
validator identity to `grounding_validation_output:1.8` so prior family results
cannot be reused. Focused regressions pass, the unchanged prompt-fixture gate
passes at **108,429 tokens / $0.024065** (+154 / +$0.000016 from the accepted
baseline), and provider-free Criteo/DoubleVerify replays preserve their prior
fail-closed grounding verdicts. Direct PDF review confirms the remaining
failures are unsupported population/attribution or metric-qualifier wording,
not a reason to weaken grounding. No provider, canonical, publication, or
WordPress write occurred. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Root-cause investigation — Criteo, DoubleVerify, and Algolia — 2026-10-24:**
The provider-free frozen-five replay covered 15 cases / 39 variants, matched
all five source hashes, retained 29 insights, and made zero provider calls.
Direct PDF review confirms the Criteo and two DoubleVerify metric failures are
old grounding-authority-context failures; DoubleVerify's APAC-versus-North
America comparison is a separate missing-evidence-scope defect. Algolia has a
proven five-candidate versus six-result admission mismatch and a corrected
53%/39% replacement that inherited the 58% revenue candidate/evidence identity;
admission correctly failed closed with no final artifact. The exact upstream
snapshot/cache mixing point is not retained, and no fresh post-correction
grounding result exists, so no live improvement is claimed. No production code,
canonical artifact, publication, or WordPress write changed in this
investigation. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**,
and Step 3 remains **unstarted/not ready**. Required next tests and evidence
are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-03 (remaining editorial E2E/public-output gaps):**
The retained no-op repair terminal is now rejected at the existing atomic
repair boundary; verified review and rendering share the same visible topic
and metric projections; exact verified metric-copy duplicates are suppressed;
complete admitted verified facts reach theme coverage; and the verified claim
map selects a bound secondary evidence ID when the legacy primary is stale.
Provider-free retained Adjust replay passed the deterministic quality path and
focused cross-stage regressions (796 affected tests, 299 grounding/prompt
tests, 111 final projection tests, Ruff, and mypy). The prompt fixture delta
is +249 tokens / +$0.000025 and remains within unchanged gates. The retained
run still has no source-bound topic cards, composite metric display remains
fail-closed, and live HTML/publication readiness is not yet demonstrated. E18
remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending the required single post-CI isolated Adjust
run. No new backlog item was created.

**Verified-fact snapshot and selection separation — 2026-10-24:** The current
branch now preserves the full eligible verified-mode candidate roster through
visual evaluation, binds request/results to a deterministic roster digest, and
derives downstream artifact candidates from the validated accepted
`verified_facts` snapshot. Editorial selection remains independent, so a
six-fact snapshot can produce five final insights under the existing plan and
minimum-count rules. Same-ID stale claim, metric, evidence-span, and roster
mismatches fail closed; complete unknown nested candidate metric fields survive
verified restoration without accepting final-only fields. The exact frozen-five
provider-free replay remains 15/39 cases/variants and 29 selected identities
with five matching source hashes and zero calls. A fresh retained Criteo/DV
visual shadow evaluated 10/10 claims first pass; the fresh complete-fact
grounding replay remains fail-closed on retained Criteo evidence-scope mixing
and the DV APAC/North America comparison without both bindings. No canonical,
publication, or WordPress write occurred. E18 remains Active/PARTIAL, Step 2
remains PARTIAL/NO-GO, and Step 3 remains unstarted/not ready. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-mode downstream multi-fact binding correction — 2026-10-24:** The
downstream artifact path now carries exact primary-first `evidence_ids` for
legitimate multi-fact insights through normalization, span binding,
metric-spine/key-figure projection, grounding inventory, claim ledgers, and
verified binding validation. Unknown or unbound additional IDs still fail
closed, and the shortlisting cache identity advanced to `:9`. Focused and
affected tests passed 344/1 skip. A fresh isolated GPT-6 Luna downstream replay
with retained hash-matched PDFs produced zero grounding issues for Criteo (7
artifact + 8 grounding calls), DoubleVerify (7 + 7), and Adjust (7 + 7), with
measured total 541,136 tokens, $0.133832, and 944.964 seconds. The frozen-five
provider-free selection replay remains 15/39 and 29 identities with zero calls;
it does not prove live selection improvement. The old retained Criteo/DV
artifacts remain unchanged and fail closed as before. Algolia's separate
admission/lineage blocker remains fail-closed; E18 is Active/PARTIAL, Step 2 is
PARTIAL/NO-GO, and Step 3 is not ready. Evidence:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Algolia admission and downstream correction — 2026-10-24:** The current
visual boundary now rejects material corrected claims that carry stale retained
or partial discovery bindings, while accepting complete independently verified
replacement facts. A coherent retained Algolia replay matched six requested
and six evaluated results (`d650bb1de09357ef09d18651ac986193a37be50edb6506bc69657e93a6778564`),
admitted six facts with zero quarantine, and preserved the page-5 investment
replacement separately from the page-4 58% revenue discovery proposition. The
exact six-fact downstream replay produced five final insights, passed public
editorial quality, and grounding returned zero unsupported or unresolved
factual claims; two non-factual recommendation sentences remain awaiting
review under the existing workflow. A ten-candidate fallback replay exhausted
the existing structured-output bound and failed closed, so this is not a claim
of production fallback success. Provider-free frozen-five coverage remained
15/39 cases/variants, 29 identities, five matching hashes, and zero calls.
E18 remains Active/PARTIAL, Step 2 remains PARTIAL/NO-GO, and Step 3 remains
unstarted/not ready. Full metrics and the per-page ledger are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Algolia full-roster recovery and retained-binding hardening — 2026-10-24:**
The fresh isolated production-like run exercised all 10 generated candidate
IDs and completed the existing bounded final-insight recovery path after the
primary response hit the output cap. Nine facts were admitted and one
(`revenue-incentive-58`) remained unresolved and was correctly omitted; no
unsupported fact was promoted. The final artifact contained five source-bound
insights with five metric-spine rows and four key figures. The verified final
prompt no longer duplicates each complete internal fact because the same full
facts remain authoritative in the verified evidence pack; selection cache
identity advanced to `:10`. Retained authoritative metric/page conflicts now
fail closed, including focused valid multi-page coverage. Live measurements
were 28 provider calls, 616,264 input tokens, 68,772 output tokens, `$0.096015`,
and 598.482 seconds. E18 remains Active/PARTIAL and Step 2 remains
PARTIAL/NO-GO because one fact was unresolved and this run did not establish a
new downstream grounding result; Step 3 remains unstarted/not ready. Evidence:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Ten-report verified-architecture output-cap benchmark — 2026-10-24:** The
`report_vs/artifacts/insights_final` cap is now **19,661** (from 16,384),
provider propagation and cache-identity regressions are covered, and the
three-iteration fixture baseline was regenerated without changing thresholds
or pricing. The accepted baseline moved from 108,275 to 108,751 total tokens
(+$0.000049 estimated cost); validation moved from 2,163 to 2,317 tokens
(+$0.000016). The exact frozen ten-report manifest was run fresh with the
explicit verified-facts architecture and hash-matched PDFs: **360 calls,
3,910,328 input tokens, 823,403 output tokens, $0.932674, 5,665.627 seconds**,
8/10 readiness passes, and 2 typed fail-closed reports (DoubleVerify
`validation_failed`, Emplifi `regeneration_repair_decision_invalid`). The
separate Algolia stress replay is not substituted for the cohort result. It
completed separately with 30 calls, 364,830 input tokens, 68,780 output
tokens, $0.085104, and 669.490 seconds; its primary final-family call used
19,661 tokens and completed with validation/readiness pass. The benchmark does not meet
the 10/10 definition of success; Step 2 remains **PARTIAL/NO-GO**, E18 remains
Active/PARTIAL, and Step 3 remains unstarted/not ready. Full ledger, PDF review,
limitations, and the path-budget rerun evidence are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Hosted CI completion for ten-report output-cap benchmark — 2026-10-24:**
The final correction commit `62fe58ad7987307838bbda48684e286894c5a438` passed
hosted CI run `40092248838`: tests (`8,089 passed, 1 skipped`), mutation
partitions `0` and `1`, and `release_evidence` all passed. The test-file-length
failure in the preceding run was resolved by moving the provider-cap regression
to a dedicated module; thresholds and factual gates were unchanged. This
confirms repository/CI readiness only. The exact ten-report verified-facts
benchmark remains **PARTIAL / NO-GO** because two reports failed closed and
Algolia retains a physical-page reconciliation issue; E18 remains Active/PARTIAL
and Step 3 remains unstarted/not ready. Evidence:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts architecture admission validation — 2026-10-24 (stopped):**
The exact frozen ten-report replay on `6784a8f2` was stopped after Criteo as
requested: seven reports completed, Deloitte made one ranking call before
interruption, and Emplifi/StackAdapt did not start. The completed-ledger
totals were 431 provider calls, 4,946,180 input tokens, 565,552 output
tokens, and `$0.884213`. All seven completed reports passed independent
hash-bound verified-fact architecture proof, but all ended with
`summary_safe_removal_target_unresolved`; all also retain the existing
`verified_fact_snapshot_invalid` downstream validation issue. Bain has a
duplicate-insight quality failure, Adjust quarantined one conflicting fact,
and Algolia quarantined one unresolved fact plus a physical-page
reconciliation limitation. The dedicated Adjust admission run passed 17/17
fact coverage but had the same safe-removal terminal failure. This is
**PARTIAL / NO-GO** evidence; E18 remains Active/PARTIAL and Step 3 remains
unstarted/not ready. No publication writes occurred. Full ledger and failure
reasons: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts-first authority flow — 2026-10-24 (`fe77330b`):** The typed
authority context is implemented and locally covered by 233 focused pipeline,
checkpoint, evidence, selection, and readiness tests; the full local suite
passed 8,098 with two pre-existing failures. One isolated retained Adjust run
completed 17/17 visual verifications but failed before final artifact
persistence on `artifact_final_insight_lineage_invalid` after the bounded two
recovery calls; the architecture readback consequently found no persisted
verified-fact snapshot. It used 66 provider calls, 738,548 input tokens,
96,937 output tokens, `$0.139822`, and 1,066.351 seconds, with no publication
write. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and
Step 3 remains unstarted/not ready. The ten-report cohort was not started.
Detailed causes and limitations are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts architecture integration — 2026-10-24 (`b5d32e2f`):** The
final verified-ID roster/target reconciliation, canonical readiness evidence
identity, verified fail-closed regeneration policy, and contract snapshot are
implemented and covered by 383 focused tests; Ruff, the prompt-fixture gate,
contract gate, and committed-source mypy gate pass. Provider-free frozen-five
coverage remains 15/39 reference cases/variants and 29 retained identities
with matching source hashes and zero calls. One fresh Adjust-only verified
run admitted 22/25 facts and preserved the source hash, but failed closed at
the independent `expert_comment` grounding check after 88 calls, 1,073,888
input tokens, 143,586 output tokens, `$0.193209`, and 1,200.874 seconds; no
HTML/readiness artifact or publication was produced. Step 2 remains
**PARTIAL/NO-GO**, E18 remains **Active/PARTIAL**, and Step 3 remains
**unstarted/not ready**. Exact failure reasons and the source-page review are
in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Exact frozen-five verified-facts editorial audit after admitted-alternative
recovery — 2026-10-29 (`287d6904`):** The current deterministic correction preserves
final editorial wording and authoritative spans for matching stable IDs and permits
the existing bounded semantic-recovery path to use an admitted source-bound
alternative when the selected fact cannot satisfy a supported central theme. The
affected suite passed 234 tests, and the exact Adjust/KPMG/Emplifi/Reuters/Algolia
provider run matched all five source SHA-256 values, with 295 calls, 3,341,130 input
tokens, 828,380 output tokens, `$0.830416`, and 5,153.028 seconds. Adjust, Emplifi,
and Algolia passed validation/readiness; KPMG and Reuters failed closed on grounded
editorial issues rather than promoting unsupported interpretations. No publication,
WordPress, canonical-claim, or ten-report operation occurred. This is a genuine
partial result, not a promotion signal: E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full per-report
outcomes, independent PDF review, artifact paths, limitations, and the baseline
comparison are in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Final hosted-CI fixture correction — 2026-10-29 (`52b853b9`):** The first
hosted run for the central-theme evidence update exposed one stale test
fixture: a verified full-roster regression did not provide the newly required
`editorial_theme_coverage` response. The fixture was corrected without changing
production logic or weakening any gate. The affected local suite passed 113
tests, and hosted CI `40867896202` passed `tests` (8,243 passed, 1 skipped),
both mutation partitions and `release_evidence`. The exact frozen-five
provider audit remains PARTIAL/NO-GO because it failed closed before final
verified-facts and HTML artifacts; no ten-report cohort or publication write
occurred. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**,
and Step 3 remains **unstarted/not ready**. Full evidence is in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**CI ownership and Adjust editorial repair correction — 2026-10-25
(`b926137d`):** The oversized frozen-cohort test module was split without
changing the ownership gate; all original test names remain collected and the
ownership checks pass. Verified Adjust repair now preserves composite
forecast/observation boundaries in expert context and prevents canonical
summary evidence rebinding from mutating an unrelated repair root. The fresh
isolated Adjust run at `eb2495c9` admitted 22/24 facts and preserved the
hash-bound source identity, but still failed closed at
`regeneration_evidence_rebind_unresolved` after 93 provider calls,
1,222,346 input tokens, 154,928 output tokens, `$0.216223`, and 1,374.874
seconds; its candidate audit exposed five summary evidence paths, now covered
by the targeted finalizer fix. Local tests and static gates pass, with only the
known CPython-3.14 wheelhouse environment failure (the same test passes on
CPython 3.12). This closes the confirmed CI ownership and producer-side scope
defects but does not establish a final Adjust readiness pass. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Detailed evidence is in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Final verified-mode Adjust integration — 2026-10-25 (`9b6ce50c`):** The
canonical verified-fact text now preserves validated page-bound source-truth
notes for grounding, and verified regeneration authorizes nested summary
claim-map rebinding only for the repaired item(s). Provider-free checks showed
that expert-only repair leaves the summary map unchanged and that a direct
summary repair restores canonical page-29 Adjust CPI evidence. A fresh clean
isolated Adjust run completed with 19 admitted verified facts, five final
insights, grounding and publication-readiness pass, zero unresolved retained
factual claims, and no publication writes (`81` calls, `$0.197232`). Direct
PDF review covered pages 6, 9, 13, 19, 27, 29, and 35; the result is a
verified-mode Adjust integration **PASS**, while broader Step 2 effectiveness
remains **PARTIAL/NO-GO** and Step 3 remains **unstarted/not ready**. Full
evidence is recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**E17 P1.1 scoped verified-grounding input — 2026-10-25 (`ee5ea175`):** The
minimal verified-mode batch projection now sends `evidence_json="[]"` while
retaining complete canonical facts and linked source evidence in `report_json`;
normal mode, recovery context, validation gates, and schemas remain unchanged,
and the verified cache identity includes the `linked_batch_v1` scope marker.
The accepted Adjust baseline at `9b6ce50c` was not rerun. One fresh isolated
optimized run on the same PDF reduced grounding input **138,905 → 76,560
tokens (-44.88%)** and grounding cost **$0.033034 → $0.029490 (-10.73%)**;
the observed whole-run cost was **$0.197232 → $0.168355** and duration
**1,144.0 → 1,063.0 seconds**, with attribution limited by stochastic
non-grounding call mix. Five final insights, five metric-spine rows, grounding,
publication readiness, and public editorial quality passed with zero unsupported
or unresolved retained factual claims; three structured-output recoveries
succeeded, with zero automatic repairs and no publication write. E17 remains
Active, broader Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
unstarted/not ready. Detailed evidence:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**E17 P1.1 completion verification — 2026-10-25:** Added provider-free
integration coverage for real verified multi-fact grounding batches and actual
structured-output recovery context. The retained Adjust audit reconciles the
seven-call grounding comparison at 138,905 → 76,560 input tokens and
$0.033034 → $0.029490 primary grounding cost ($0.003544 / 10.73% saved);
recovery costs are included once in whole-run accounting, and batch-06's
historical trigger is explicitly unknown because no failure diagnostic was
persisted. The focused suite passed 236 tests. **E17 P1.1 is complete.** E17
remains Active; E17.2, broader Step 2, and Step 3 remain unstarted or not
ready as documented in the Step 2 evidence report.

**E17 P1 visual-claim parallelism experiment — 2026-10-25 (reverted):** One
fresh isolated Adjust run with two opt-in visual workers reduced the measured
visual provider-request envelope by 39.51% and showed actual two-call overlap,
but end-to-end duration improved only **9.38%**, below the 10% acceptance
target. Calls/tokens/cost increased from **74 / 831,132 / 142,426 /
`$0.168355`** to **78 / 942,509 / 164,256 / `$0.192903`**. The run ended
`validation_failed` with a non-substantive grounding artifact, failed
publication readiness, and 16 admitted facts against the retained scorecard's
19; five final texts were source-supported on direct PDF review, but the
quality gate was not preserved. The implementation was reverted in
`d064e39d` and the experiment-only test removed in `a594cea7`; E17 remains
Active, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not
ready**. See the detailed Step 2 evidence report.
**Verified-grounding recovery diagnostics — 2026-10-25 (`1d496ece`):** The
existing validator's public-item diagnostics now reach structured-output model
repair and bounded terminal retention under the repository's safe identifier
policy. Seven focused regressions and the affected 250-test cohort passed;
grounding rules, protected facts, prompts, schemas, retries and fail-closed
publication safeguards were unchanged. Retained Adjust batch 04 remains
historically unresolved: the primary response parsed but failed grounding
acceptance, the exact offending IDs were not persisted, and both bounded
recoveries were invalid at the 8,192-token output cap. No live improvement or
provider-backed cost result is claimed. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**P1 grounding recovery output budget and feedback correction — 2026-10-25:**
The shared structured-output recovery policies and explicit repair/regeneration
policies now use the governed 16,384-token cap already used by primary
grounding, with medium recovery reasoning, unchanged model/provider/schema,
timeout, retry and fallback controls. Empty model repair no longer discards
the primary validation feedback before regeneration, and exhausted recovery
retains bounded original and terminal error classes separately. Focused and
affected provider-free tests passed **576**; no provider, retained Adjust
replay, publication write or E17.2 optimization was performed. The accepted
Adjust baseline remains the reference and live recovery efficacy is unproven.
E17 remains **Active**, E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**P1/P2 recovery correction and fresh Adjust verification — 2026-10-25
(`654a5cf1`):** Repair reasoning is restored to low at the governed 16,384
token cap, and terminal structured-output failures retain bounded sanitized
primary and terminal diagnostics. Focused checks passed 6/6; the affected
provider-free cohort passed 579 tests; hosted CI run 40199401059 passed all
listed release gates. One fresh isolated Adjust verified-facts run completed
with 75 calls, 707,174 input tokens, 115,340 output tokens, `$0.147414`, and
1,001.563 seconds; it admitted 17 facts, produced five final insights, and
passed grounding, editorial quality and readiness without publication. The
accepted 19-fact baseline was not rerun; the roster difference is recorded as
stochastic, not as a deterministic recovery gain. No recovery occurred in the
fresh run, so live recovery efficacy and the historical batch-04 cause remain
open. E17 remains Active, E18 remains Active/PARTIAL, Step 2 remains
PARTIAL/NO-GO, and Step 3 remains unstarted/not ready. See the detailed Step 2
evidence report for the source hash, full ledger and PDF review.

**P1 editorial-selection quality and fresh Adjust funnel — 2026-10-25
(`83870a1c`):** The empty retained candidate checkpoint is now explained as
an accepted model abstention followed by the evidence-backed fallback; the
audit records model, fallback and selection counts. Deterministic replay and
focused tests cover direct-versus-section plan references, admitted-fact
remapping, concentration-aware fallback coverage and preservation of verified
alternatives. The one fresh Adjust run admitted 24 facts and produced five
final insights but failed grounding on an unsupported “acquisition”
interpretation of supported installs. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. See the
Step 2 evidence report for measured results and artifact paths.

**P1 autonomous candidate recovery and fresh Adjust verification — 2026-10-25
(`5182502d`):** The retained empty candidate checkpoint was traced to an
accepted parse-valid primary result with no recovery, followed by unconditional
findings fallback. Empty/missing roots now use the existing bounded recovery
path when eligible evidence is sufficient; fallback is conditional on minimum
and editorial-plan coverage; and interpretation-only grounding failures keep
canonical evidence available for targeted wording repair. Cache version 13
invalidates prior candidate selections. The fresh Adjust run returned 8 model
candidates, used no fallback or recovery, admitted 7 facts and quarantined 1,
and produced five final insights with validation/readiness pass (53 calls,
566,731 input tokens, `$0.135151`, 831.0 seconds). Direct PDF review found no
material defect in the final five. The P1 candidate-generation/recovery slice
is complete; E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md` and
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Candidate evidence-ID and verified-fact rebind correction — 2026-10-26
(`c45dbfed` / `1c7164f2`):** Candidate generation now receives and enforces
the full eligible factual evidence-ID vocabulary for primary and secondary
references; DocMap and location-only IDs cannot enter the shortlist. The
existing verified multi-fact path preserves linked canonical facts and fails
closed for missing secondary facts. The fresh Adjust run explained the
candidate outcome (7 model candidates, 1 fallback supplement, 6 selected), but
failed closed later because targeted regeneration excluded physical-page
spans represented by the authoritative `verified_facts` source pack. The
minimal rebind correction and focused regression passed; the provider run was
not repeated, so live post-fix editorial quality remains unproven. E18 stays
**Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, and Step 3 **unstarted/not
ready**. Full evidence is in
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Candidate recovery diagnostics and fallback coverage — 2026-10-25
(`492b85a9` / `163ecfe2`):** The Adjust empty candidate checkpoint is
explained: each of the primary, model-repair, and regeneration responses had
a present list root, but normalized only to unsafe location-only page IDs, so
the existing bounded recovery exhausted and the evidence-backed fallback was
used. Selection identity is `evidence_backed_shortlisting:17`; canonical
fallback ID membership restores four eligible theme opportunities, while the
candidate pool bound applies consistently to model and fallback paths. The
fresh isolated replay evaluated/admitted 6/6, produced six final insights,
passed validation and publication readiness, and made no publication or
canonical writes (48 calls, `$0.138615`, 807.477 seconds). This is a
deterministic recovery/coverage correction, not proof of stable live model
shortlisting. E18 remains **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, and
Step 3 **unstarted/not ready**. Full evidence:
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Final insight-coverage correction — 2026-10-25 (`3eb0eadc`):** Theme
coverage now uses original-finding relationships rather than fallback-filled
source order; short rosters use a bounded six-to-eight opportunity pool; and
the shared final validator rejects omission of supported central themes while
allowing optional omissions. Cache identity is
`evidence_backed_shortlisting:15`. The fresh isolated Adjust run explained
the retained empty candidate checkpoint: three structured-output attempts
exhausted recovery, then the existing fallback supplied and retained seven
fidelity-approved candidates. It admitted five, quarantined two, and selected
five final claims; grounding/validation and publication readiness passed with
no publication or canonical write. Two of seven post-admission themes were
supported, five optional themes were lost, and no central theme was lost or
omitted at final selection. The run used 51 calls, 645,698 input tokens,
103,218 output tokens, `$0.135208`, and 782.212 seconds, versus the latest
corrected baseline's 56 calls, 545,144 input, 113,908 output, `$0.125492`,
and 924.187 seconds. These stochastic differences are not attributed to the
selector. The deterministic slice is complete, but E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. See the Step 2 report and candidate-recovery
supplement for the full claim ledger and artifact paths.

**Selection-coverage and documentation-CI correction — 2026-10-25:** The
`e0e7cb22` correction now uses a bounded six-to-eight opportunity pool when a
short model roster omits strong fidelity-approved findings, while preserving
the existing two-item minimum and the successful eight-candidate/no-fallback
path. It records planned/supported/lost themes after admission and respects
explicit verified final-model selection rather than padding. The fresh run
returned 8 model candidates, admitted 7, quarantined 1, lost 1 optional
theme (0 central), retained 7 alternatives, and selected 5 final insights.
It used 56 provider calls, 545,144 input tokens, 113,908 output tokens,
`$0.125492`, and 924.187 seconds; validation passed. Readiness exposed a
pre-existing renderer leak for the new `verified-fact:` IDs; `8bd2b15f`
corrects the public label and provider-free rerender reports zero leaks and
zero editorial blockers. The original provider-backed readiness record was
preserved and no second provider or publication run was made. This is a
deterministic coverage/renderer correction, not proof of stable live selection
quality. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and
Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md` and
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**P0-P2 root-cause verification and c8 replay — 2026-10-26 (`c8a09eaf`):**
The demonstrated regeneration package defect is fixed: valid evidence is no
longer removed merely because a non-quarantined wording issue names it, while
quarantined alternative rebinding remains unchanged. The focused regression
and hosted CI passed. The one fresh isolated Adjust replay verified the source
hash and evaluated 6 candidates, admitting 4 and quarantining 2; the page-11
platform-satisfaction result failed corrected-binding consistency and the
page-20 gaming-CPI result correctly remained unresolved because the page shows
session metrics, not CPI. The workflow therefore ended before grounding and
readiness with `report_payload_incomplete` (44 calls, 348,173 input tokens,
60,562 output tokens, `$0.090001`, 726.949 seconds), with no publication or
WordPress write. This closes the demonstrated deterministic P1 slice but does
not provide a successful post-fix editorial E2E or fresh live-selection
effectiveness evidence. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-p1-candidate-recovery-20261025.md`.

**Root-cause remediation and independently reviewed Adjust acceptance —
2026-10-26 (`8fe13300`):** The visual-admission boundary now binds candidates
through authoritative direct finding spans before PDF rendering; the existing
payload threshold was preserved. This corrected the c8 page-11 sparse-metric
admission and page-20/page-21 gaming source-location defects while retaining
fail-closed material conflicts. Multi-fact artifact validation now requires a
validated span for every cited fact instead of trusting a page union. Focused
tests passed 86; the expanded verified-claims/artifact-binding/normalization
set passed 317, with Ruff and targeted mypy clean. One fresh isolated Adjust
run admitted 6/6 verified facts, produced 5 final insights, passed validation
and publication readiness, and made no publication or WordPress writes (52
calls, 512,814 input tokens, 116,754 output tokens, `$0.123682`, 946.248s).
Full-page review found zero unsupported material factual claims. A supported
finance fact was omitted as a non-central final editorial opportunity; no
central theme was lost. This closes the demonstrated deterministic P0/P1
slice and provides one successful independently reviewed Adjust E2E, but does
not establish ten-report live-selection stability. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.
Details: `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts data-flow integrity and semantic-authority correction —
2026-10-26 (`8da464f9`):** The verified visual result now carries the complete
canonical metric object, including report-specific nested fields, and the
retained-fact path no longer applies a competing deterministic semantic metric
comparison. Source identity, physical-page/evidence lineage, retained-binding
and publication gates remain deterministic and fail closed. Focused/expanded
verification passed (370 tests, Ruff, formatting and full-repository mypy).
One fresh isolated Adjust run using the exact frozen PDF admitted 6/6 visual
facts, selected six supported planned themes, passed retained validation and
publication readiness with zero unsupported or unresolved material claims, and
produced HTML without internal identifiers (52 calls, 537,915 input tokens,
113,884 output tokens, `$0.127099`, 894.838s). The final roster differed from
the prior run through normal editorial stochasticity; no universal live
selection improvement is claimed. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO** for broad live effectiveness, and Step 3 remains
**unstarted/not ready**. See the latest Step 2 evidence section for the
producer/consumer audit, independent PDF review and artifact links.

**Frozen ten-report integrity verification — 2026-10-26 (`db1bfe0c`):** The
exact frozen ten-report provider run completed with 491 calls, 5,304,357 input
tokens, 1,233,714 output tokens, 338,208 cached-input tokens, 469,877
reasoning tokens, `$1.264371`, and 8,328.688 seconds. Five of ten reports
passed validation and publication readiness with independently reviewed HTML;
the other five failed closed (three reproducible/variable grounding contract
failures, one unresolved qualitative grounding claim, and one unmapped central
editorial theme before canonical verified-facts materialization). Reuters and
Criteo passed a diagnostics-only rerun; Deloitte reproduced
`grounding_claim_check_coverage_invalid`. The diagnostic patch preserves the
inner contract cause without weakening validation or adding a model stage.
No publication or WordPress writes occurred. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.
The detailed ledger, source hashes, per-report outcomes and artifact paths are
in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**P0/P1 affected-five correction — 2026-10-27 (`51f45fcc`):** The bounded
findings fallback now preserves missing key-point and qualitative coverage,
regeneration no longer reintroduces a safely removed visual insight, and the
public OCR check no longer rejects legitimate mixed-case metric names. A
multi-page verified-fact admission now canonicalizes provenance before hashing
the authority snapshot. The exact affected-five replay produced four complete
passes; the corrected isolated Algolia rerun passed 6/6 admission, validation,
and publication readiness with zero unsupported/unresolved retained material
claims. This is evidence for the demonstrated root causes, not a new
ten-report acceptance or universal live-selection result. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full evidence is recorded in the Step 2 quality report.

**Targeted P1 reliability hardening — 2026-10-27 (`c5439d19`):** Existing
bounded grounding diagnostics, exact retained-claim reuse, fail-closed sibling
handling, and theme-aware findings fallback were verified with new injected
provider regressions; no new validator, raw batch cache, or nested executor
was needed. The focused suite passed 204 tests, with Ruff, contract schemas,
architecture imports, forbidden patching, and the full mypy baseline clean.
The fresh isolated Deloitte/Algolia/Emplifi run admitted 18/18 visual facts,
selected five final insights per report, passed validation/readiness for all
three, and recorded 174 provider calls, 1,905,564 input tokens, 489,009
output tokens, `$0.448760`, and 3,190.688 seconds. Deloitte and Emplifi
exercised bounded repairs; no unsupported or unresolved retained material
claim, operator intervention, WordPress write, or unsafe evidence promotion
was observed. The ten-report cohort was intentionally not run. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. See the Step 2 quality report for the per-report
ledger and artifact paths.

**Full frozen ten-report E2E acceptance — 2026-10-27 (`872cc67e` producer):**
The exact frozen ten-report cohort completed once with 10/10 terminal records,
478 provider calls, 5,174,726 input tokens, 1,122,734 output tokens, 164,009
cached-input tokens, 457,419 reasoning tokens, `$1.209086`, and 8,320.406
seconds. Nine reports produced passing verified-facts architecture evidence
and 56/56 visual facts were admitted with zero quarantines; Emplifi failed
before its verified-facts artifact was readable. Six reports passed validation
and publication readiness, two rendered HTML but failed the report-card
readiness contract, KPMG failed summary/grounding recovery, and Emplifi failed
verified-fact editorial coverage. Independent PDF/HTML review found one
remaining Adjust integrity defect: the public deal-discovery CPI sentence is
supported by page 29, but its retained protected metric is the different
aggregate e-commerce CPI. No unsupported claim was promoted, but the metric
binding conflict blocks acceptance. No WordPress write, operator intervention,
selective rerun, or canonical publication mutation occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. The complete ledger, source hashes, failure causes,
independent review, baseline comparison, and artifact paths are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Affected-five P0/P1 remediation — 2026-10-28 (`651609e8` producer):** The
semantic-verdict coverage defect now enters the existing bounded recovery path,
and the public renderer no longer exposes factual prose from `toc_only` DocMap
navigation sections. Focused regressions and the full affected grounding/
selection suite passed (205 tests); Ruff and full-repository mypy remained
green. The fresh affected-five live replay completed 5/5 terminal records and
171 provider calls at `$0.449937`, but only 3/5 reached readiness: KPMG failed
the existing five-insight payload contract and Reuters failed source fidelity.
Isolated reruns of both reports passed at the same producer SHA; a retained
artifact re-render then removed the independently confirmed Reuters
“previous three years” public sentence while preserving the correct
two-and-a-half-year source text. No unsupported or unresolved retained claim
was promoted in passing runs, and no publication or WordPress write occurred.
This closes the demonstrated deterministic defects but does not prove a single
5/5 live cohort or universal provider stability. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.
Full per-report evidence and artifact paths are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Hosted-CI gate remediation — 2026-10-28:** Run `40648283236` passed the
policy, formatting, lint, typing, architecture, contract, mutation, and
repository-hygiene gates but exposed two test-maintenance failures: a stale
shortlisting cache-version assertion and a newly enlarged split validation
module. The assertion now matches the intentional `:20` selection version and
the semantic-recovery regression is in a separate module below the enforced
test-file limit; the production contract is unchanged. The focused correction
set passed 132 tests locally, and a follow-up hosted run was pushed for the
corrected tree. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**End-to-end stage alignment and evidence-lineage correction — 2026-10-28
(`04a050a4`):** The final-selection factual index now preserves the
authoritative `verified_fact` marker, allowing complete protected composite
metrics to survive final editorial restoration without changing final wording.
Focused artifact tests (59), the affected grounding/selection/evidence/render
suite (293), formatting, Ruff, full-repository mypy, architecture, contract,
role-boundary and service-boundary checks passed. The fresh exact original-PDF
Adjust/KPMG/Emplifi/Reuters/Algolia Luna High cohort completed 5/5 terminal
readiness passes, 264 calls, 2,858,614 input tokens, 660,626 output tokens,
`$0.702302`, and 4,738.245 seconds; no unsupported or unresolved retained
material claim, operator intervention, publication or WordPress write occurred.
KPMG and Algolia each have an explicitly documented lower-priority editorial
omission, and Emplifi quarantined one failed candidate; these are not silently
promoted facts. Hosted CI `40716016044` passed. This closes the demonstrated
affected-five stage-alignment slice, but broad Step 2 effectiveness remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO** for promotion, and Step 3
remains **unstarted/not ready**. Full lineage and artifact paths are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts theme-fallback correction — 2026-10-29 (`2654424d`):** The
verified final-selection boundary now supplements a model roster that omits a
supported planned theme from the already admitted source-bound candidate pool;
stable-ID final wording and authoritative metric/evidence bindings remain
unchanged, and normal mode is unchanged. The focused affected suite passed 102
tests and local format, Ruff, mypy, architecture, forbidden-patching, and
prompt-fixture gates passed. A fresh affected-five run reached terminal records
for all five, but only Adjust completed verified editorial generation; the
other four were blocked by a provider `RateLimitError` followed by the typed
`llm_circuit_open`, and an isolated four-report retry reproduced that external
condition. The deterministic correction is PASS; fresh five-report verified
acceptance is PARTIAL/NO-GO. E18 remains Active/PARTIAL, Step 2 remains
PARTIAL/NO-GO, and Step 3 remains unstarted/not ready. Full metrics and paths
are in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Verified-facts central-theme fallback and CI correction — 2026-10-29
(`01d2d61e`):** The final-selection boundary now preserves final editorial
wording and authoritative bindings, and supplements only omitted central
planned themes from admitted source-bound candidates; optional omissions remain
allowed. The new editorial-theme-coverage checkpoint is persisted for replay.
The affected suite passed 123 tests and hosted CI `40792156557` passed tests,
both mutation partitions, and `release_evidence`; the preceding
`40790458154` failure was stale snapshot/ownership/checkpoint expectations and
was corrected without weakening production gates. The fresh affected-five
provider run still completed only Adjust; four reports remained blocked by the
external rate-limit/circuit-open condition, so fresh current-HEAD selection
quality is unproven for them. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. No ten-report
cohort or publication write occurred.

**Verified-facts final central-theme correction and clean frozen-five audit —
2026-10-29 (`a8a7787c`):** The implementation now assesses every supported
editorial-plan theme, performs one bounded final-insight repair through the
existing mechanism, and may perform one source-bound candidate fallback before
failing closed. Prompt identity/checkpoint lineage is covered and an
unproven prompt experiment was reverted. The focused implementation suite
passed 102 tests and full-repository mypy passed with 0 tracked errors.

The exact clean provider-backed Adjust/KPMG/Emplifi/Reuters/Algolia cohort
matched all five required PDF SHA-256 values and produced complete terminal
records, but failed closed before final verified-facts/HTML materialization:
three reports failed semantic central-theme coverage after bounded repair and
two lost an unambiguous central binding during verified-fact editorial-plan
remapping. Measurements were 200 calls, 2,274,603 input tokens, 341,448
output tokens, `$0.495184`, and 3,736.475 seconds; no publication, canonical
claim, or WordPress write occurred. The lower cost and duration versus the
successful `04a050a4` baseline are not improvements because the current run
was incomplete. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. No ten-report
cohort was started. Full per-report metrics, source hashes and limitations are
in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### P1 root-cause remediation and exact-five audit — 2026-10-30 (`750979af`, renderer follow-up `62c848b6`)

The exact requested Adjust/KPMG/Emplifi/Reuters Institute/Algolia slice of the
committed ten-report manifest completed with matching source hashes, 5/5 typed
terminal records, 5/5 validation/readiness passes, 29 final insights, 259
provider calls, 3,319,653 input tokens, 593,660 output tokens, `$0.714479`, and
4,399.016 seconds. One Algolia candidate with no fidelity-approved evidence span
was quarantined as `outcome_unresolved`; it did not enter the five-theme final
roster. The targeted regeneration/evidence-projection corrections preserved
source-bound facts and final editorial wording, but the live run did not exercise
automatic repair. A provider-free rerender then confirmed the deterministic
renderer correction for Reuters `Q5/Q10/Q19` and zero internal evidence tokens
across all five corrected HTML artifacts. The local affected suite passed 522,
Ruff and mypy passed, and no publication write occurred. This closes the
demonstrated root causes but does not establish a fresh provider run at the
renderer-fix SHA, repeated selection effectiveness, or independent human sign-off.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Full evidence and artifact paths are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

### Transactional claim repair verification — 2026-10-30 (`e486a84a`)

The atomic regeneration boundary now accepts only deterministic, evidence-admitted
claim proposals; target paths, protected fields, provenance and promotion remain
code-owned. A fresh exact-five run at the preceding implementation SHA exposed a
valid Algolia soft-copy leaf-removal compatibility defect; the targeted correction
was replayed successfully for Algolia with validation/readiness pass and no
unsupported or unresolved retained claim. The initial five-report run was only
3/5 ready because KPMG failed the existing visual-authority coverage gate and
Algolia failed before repair. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. The full evidence,
artifact paths, exact metrics, and limitations are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`. No publication,
WordPress write, or ten-report cohort was performed.

**Evidence update — 2026-10-30 (transactional claim-repair root causes):** The
post-`c32e66de` correction closes the confirmed inherited-classification factual
gate bypass, explicit `replace`/`remove`/`abstain` and no-op semantics, actual
execution audit labels, ambiguous summary targeting, and partial-promotion
reuse hazards. Exact artifact-hash reuse and rollback fault injection cover
candidate persistence, canonical artifacts, promoted claim validation, and
canonical validation. Focused affected suites passed 365 tests, the contract
suite passed 2,364 tests, Ruff/formatting/role-boundary/forbidden-patching and
schema gates passed, and the full mypy baseline remained at zero tracked
errors. A retained Reuters Q11 repair at producer `3342d676` is a genuine
source-bound, grounded, validated and promoted correction, but predates this
final correction; it therefore does not prove current-SHA live behavior. No
fresh provider run or publication write occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full root-cause evidence and limitations are recorded
in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-10-30 (post-hosted-CI transactional corrections):**
Hosted run `41111279717` identified an audit-schema action-contract mismatch,
an incorrectly abstaining removal fixture, missing retained visual expert
bindings, and a test-file ownership overflow; mutation partitions passed and
the release-evidence failure was a test prerequisite failure. The corrective
tree now validates empty abstentions and explicit removals according to their
actual action, resolves uniquely mapped verified-fact aliases, and partitions
mixed claim-scoped repairs using the canonical evidence builder so supported
siblings are repaired before explicit safe removal. Local targeted and
affected suites passed 222 tests, the schema/Ruff/format/architecture gates
passed, and mypy remained at zero tracked errors across 786 source files. The
retained Reuters repair remains pre-correction evidence; no current-SHA
provider replay or publication write occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending the new hosted run and live repair evidence.

**Evidence update — 2026-10-30 (corrective hosted CI):** Commit
`5bf15d69471eb6a6592a4f046b9381b0a8001a8d` passed hosted run `41115544716`
end-to-end: `ci_start`, tests, both mutation partitions, and `release_evidence`
were green. This closes the prior hosted-CI failures; no fresh provider-backed
real-report replay was available, so E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Current-SHA Reuters transactional-repair replay — 2026-10-30
(`b579f8e0`):** The final targeted correction is committed in
`34643c4f`/`b579f8e0`. It closes the inherited editorial-classification factual
gate bypass, applies the same material source-derived premise checks during
candidate lineage validation, and makes executed repair decisions authoritative
for audit evidence attribution. Focused regressions cover material qualitative
premises, invalid repair lineage, explicit abstain/remove audit semantics,
multi-decision evidence attribution, and exact-hash restart re-entry. The
affected suite passed 239 tests; changed-file Ruff and formatting passed, and
full-repository mypy remained at zero tracked errors across 786 source files.

One isolated provider-backed Reuters run used the frozen PDF SHA-256
`f746133b3d66479b716e61cbaf3771b45b035fdf7801251511cc7ba510413a52` at
producer SHA `b579f8e0`. It evaluated/admitted 7/7 visual facts, produced 7
source-bound final insights, passed validation/readiness, and recorded 51
provider calls, 8 file-search calls, 699,972 input tokens, 147,182 output
tokens, `$0.162183`, and 913.574 seconds. It had one structured-output repair,
zero automatic transactional repairs, zero workflow retries, zero unsupported
or unresolved retained factual claims, and zero publication/WordPress writes.
The seven insight rows and physical pages 12, 20, 17, 24, 33, 32, and 38 were
checked against the original PDF; the final HTML contained no internal
evidence identifiers. The exact terminal interpretation is **LIVE WORKFLOW
PASS — TRANSACTIONAL REPAIR NOT EXERCISED**. This is current-SHA workflow and
source-fidelity evidence, not live repair-success evidence. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full metrics, insight ledger, paths, and limitations
are recorded in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

Hosted CI run `41321929178` for the pushed implementation SHA
`38b0e6d7b6b3f4274cd273eaa0b8651d076c8837` passed `tests`, mutation
partitions 0/1, and `release_evidence` with zero unwaived issues. The existing
WordPress staging REST step was skipped by its guard; no provider-backed report
run or publication write occurred. The release bundle is retained at
<https://github.com/mbrakker/marketlense/actions/runs/41321929178/artifacts/13089054717>.
This does not change E18 **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, or Step
3 **unstarted/not ready**.

**Authority and cross-report contract correction — 2026-11-01 (working tree
based on `8ba0663a`):** The current slice adds the missing P0/P1 enforcement
without a new validator, LLM stage, service, or publication path. Public
editorial status/severity contradictions are rejected and failed persisted
reviews cannot merge to a warning-only PASS. Verified analytics use the
canonical retained authority context and complete metric objects; cross-report
selection requires exact source identity/PDF SHA/fact-digest lineage and keeps
stale or legacy rows diagnostic-only. Checkpoint reentry validates serialized
authority and current source identity, and the reports schema advances
additively to v32. The focused authority regressions passed **47 tests**; the
CPython 3.12 full suite passed **8,360 tests, 2 skipped, and 24 subtests** in
583.52 seconds. Coverage floors, configured static/schema/documentation gates,
mutation (**67/68**, with the retained taxonomy survivor at its existing 75%
threshold), and the retained quality comparator passed. No provider, PDF,
canonical artifact, publication, or WordPress write is allowed or claimed.
E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** until fresh
source-report editorial evidence exists. Detailed evidence belongs in the
Step 2 quality report; this backlog remains the status authority.

**Hosted regression correction — 2026-10-30 (`0d97c913`):** The first hosted
run after the replay documentation exposed four existing-suite compatibility
failures: unchanged interpretive siblings with legacy evidence IDs but no
persisted spans, plus the long-test-file ownership threshold. The narrow fix
keeps semantic/evidence validation for material content, requires source spans
for factual/new/repaired claims, and preserves the prior valid unchanged
interpretive representation; the three identity regressions moved to a new
split facade module. The exact focused suite passed 379 tests. Hosted run
`41126623405` then passed **8,286 tests with 1 skip**, both mutation partitions,
and `release_evidence`. No provider or publication work was performed by this
correction. The live Reuters result remains **LIVE WORKFLOW PASS —
TRANSACTIONAL REPAIR NOT EXERCISED**; E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. See the
Step 2 quality report for the exact failure, fix, and limits.

**Final transactional-repair hardening — 2026-10-31 (`24c889ad`):** The
existing repair boundary now records known invalid provider proposals as
typed `ABSTAIN` decisions that advance the bounded strategy ladder, restricts
model removal to planner-authorized `REMOVE_CLAIM`, preserves executed
action/strategy/evidence metadata in audits and deltas, and requires meaningful
source locations for new material factual claims while retaining valid legacy
interpretive spans. Focused repair/regeneration/queue tests passed **467**;
targeted mypy, Ruff, and formatting passed. The final local full-suite run had
8,291 passes and two skips; the long-file ownership failure was corrected in
the final tree, while the remaining CPython 3.14 wheelhouse failure requires
CPython 3.12. The exact frozen E13 A21, Mobile, and DoubleVerify manifests were
hash-verified from retained inputs but all stopped before provider construction
on the existing legacy `ReportFigureAsset` field-completeness check, so no
current-SHA repair effectiveness or scorecard denominator is claimed. The
prior Reuters run remains **LIVE WORKFLOW PASS — TRANSACTIONAL REPAIR NOT
EXERCISED**. E13/E18 remain **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**; no canonical,
publication, or WordPress write occurred.

**Semantic-authority five-root-cause reconciliation — 2026-10-31
(`2e503304`):** The active semantic boundary now fails closed on internally
contradictory entailed grounding results, applies the final independent
editorial verdict to the authoritative readiness validation, preserves
source-bound metrics without numeric-text vetoes, sends technically valid
visual overflow through existing bounded LLM batches with explicit unassessed
coverage, and preserves cross-report source diversity under the existing
evidence budget. The grounding validator identity is `2.1`; the existing
semantic, readiness, key-figure, candidate-selection, fallback, and
cross-report suites passed **428 tests with 7 deselected**. Changed-file Ruff,
formatting, full mypy (0 tracked errors), and prompt-fixture regression passed.
The prompt corpus remains unchanged at 113,206 tokens / `$0.024974`.
The retained 15-case/39-variant replay is provider-free because current-SHA
frozen-five PDFs/artifacts are unavailable; it is not live quality acceptance.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. No publication or WordPress write occurred.
See the Step 2 quality report for the five-row root-cause matrix and exact
limitation. The canonical full local gate reached its unit stage but stopped at
the pre-existing semantic-migration regression set (7,838 passed, 2 skipped,
471 failed, 39 deselected); the focused slice and all changed-file/static
gates pass. This remains a release limitation and is not treated as a green
full-suite result.

Hosted run `41216218560` confirmed the static/policy gates and mutation
partition 1, but the default suite ended with **7,841 passed, 469 failed, and
1 skipped**; mutation partition 0 stopped because the unmutated artifact-
generation target suite failed, and `release_evidence` correctly blocked on
those prerequisites. The hosted result is recorded in the Step 2 quality
report; E18 remains **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**, and Step 3
**unstarted/not ready**.

**Semantic-authority migration and local CI reconciliation — 2026-11-01
(worktree based on `ec3629d5`):** The current slice removes deterministic
semantic ownership from active taxonomy, claim, evidence, publisher, grounding,
readiness, and visual-candidate decision paths while retaining deterministic
source identity, physical-page/evidence-ID integrity, schema/coverage,
immutable verified facts, exact arithmetic, cache identity, retry, and
publication safeguards. LLM outputs remain untrusted until the existing
structured-output, provenance, and fail-closed boundaries accept them. PDF
ambiguity is retained for multimodal review; only the demonstrated oversized
wrapper geometry case is rejected deterministically. Report qualification and
download signals are telemetry; semantic qualification remains model-owned.

The exact local CPython 3.12 default suite passed **8,311 tests, 2 skipped,
39 deselected, and 24 subtests**. Full coverage passed at **85.1591% global**,
with generators **85.1995%**, orchestrators **86.2372%**, services **84.6411%**,
contracts **97.97%**, and control-plane **90.60%**; all configured floors pass.
The mutation gate killed **65/65 mutants** across all 16 configured targets.
Formatting, changed-file Ruff, full mypy (zero tracked errors across 786 source
files), architecture/policy, schema, documentation, ledger, runbook, backlog,
WordPress-subproject, and prompt-fixture checks passed. The prompt snapshot was
regenerated from **113,206 / $0.024974** to **113,387 / $0.024992**; the
**+181-token / +$0.000018** change is limited to validation/public-editorial
authority instructions and is accepted without threshold or pricing changes.

The retained quality comparator remains red for one historical metric:
`src/generators` coverage **85.1995%** is below the retained
`87.1763%` baseline. No baseline, floor, allowlist, or test threshold was
lowered. This keeps R3 active and prevents a green release claim despite the
green full unit/coverage-floor/mutation result. No current-SHA provider-backed
report run was possible because the retained frozen-five PDFs/artifacts are not
available at the required live paths; no provider, canonical, publication, or
WordPress write occurred. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full details are
in the Step 2 quality report.

The hosted mutation partition exposed an expected PDF candidate-benchmark
roster change from the visual-recall correction. The repository benchmark tool
refreshed the exact fixture baseline with unchanged PDF hashes: Capgemini
**12→28**, IAS **13→86**, Julius Baer **13→20**, and Global Food & Drink
**0→3** candidates. A clean local recheck passed all four rows with matching
signatures, zero degraded pages, and no runtime failure. This records the
candidate-recall contract needed for multimodal review; it is not a semantic or
live editorial-quality promotion. The retained generator coverage comparator
and current-SHA report-quality limitations remain open.

Hosted CI terminal evidence for `10906a99` / run `41282490348`: tests passed
**8,312 with 1 skipped in 461.98s**, mutation partitions 0 and 1 passed, and
the refreshed PDF candidate benchmark passed. `release_evidence` stopped at
the retained quality comparator because `src/generators` coverage was
**85.1995%** versus **87.1763%**; global, orchestrator, service, mutation,
docpack, and candidate-extraction comparisons passed. No baseline or gate was
lowered. R3 remains active; E18/Step 2 remain **Active/PARTIAL** and Step 3
remains **unstarted/not ready**. No current-SHA provider or publication work
was performed.

**Pre-E2E P0/P1 correction and release-gate evidence — 2026-11-01 (working
tree based on reviewed HEAD `81bd56fb`):** The verified render/readiness trust
boundary now requires and reconciles the canonical `VerifiedAuthorityContext`
before render or publication side effects; normal mode remains unchanged.
Explicit empty editorial evidence IDs remain empty and non-repairable, report-
level public-editorial acceptance is validated through the existing review
call, and the complete canonical fact scope is supplied once with identity and
digest. Structural quarantine/transactional repair protections were retained.
The duplicate unreachable verified-metric heuristic was removed only after
caller/compatibility inspection; meaningful public-surface, metadata,
relationship-binding, authority-boundary, and fail-closed tests were added.

Fresh CPython 3.12 verification passed **8,339 tests, 2 skipped, 39
deselected, and 24 subtests in 24:21**. Coverage is **85.6226% global,
87.2055% generators, 86.1626% orchestrators, and 84.6387% services**; the
unchanged generator comparator now passes its retained **87.1763%** baseline.
The two local mutation partitions passed (**32/33** and **35/35** killed; the
single taxonomy survivor remains at its retained 75% baseline), and the
quality/docpack/candidate comparator passed. Ruff, full mypy (0 tracked errors
across 786 source files), prompt-fixture regression, contract-schema snapshot,
and documentation-reference generation passed. The prompt baseline now records
the already-approved current configuration at **113,935 tokens / `$0.025046`**
versus **113,387 / `$0.024992`** previously; validation is **11,650 / `$0.002077`**
versus **11,102 / `$0.002023`**, with no threshold or quality reduction.

No real report, frozen cohort, live provider, browser acquisition, canonical
artifact mutation, publication, or WordPress write was performed. Hosted CI is
still required on the pushed commit. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details
are recorded in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Cross-report publication authority and evidence-integrity correction —
2026-11-01 (provider-free working tree based on `242a957d`):** Direct/legacy
Signal fallback is now reviewable but blocked; only an approved frozen
candidate group with an exact manifest checksum, current eligible sources, and
unchanged evidence can authorize a Signal projection. Briefing publication
requires a passed final validation regardless of the legacy compatibility flag;
failed artifacts remain diagnostic-only. Idempotency material version 2.2 now
binds release policy, cached live outcomes recheck live enablement, and final
publisher diversity uses bounded evidence contributors. Unknown authority modes,
malformed qualified identities, and verified analyst page bindings outside
canonical finding pages fail closed with diagnostic reasons. Focused
provider-free tests passed; no live provider/PDF run or publication occurred.
This is deterministic authority evidence only: E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Final publication freshness and semantic authority correction — 2026-11-02
(`57c32e99`):** The queued publication preflight and structured cross-report
metric authority changes passed the full hosted CI matrix in [run
41409138503](https://github.com/mbrakker/marketlense/actions/runs/41409138503):
tests, both mutation partitions, and `release_evidence` were green. The
release bundle is [artifact
13124703789](https://github.com/mbrakker/marketlense/actions/runs/41409138503/artifacts/13124703789).
This is repository-gate evidence only; no provider, acquisition, canonical
publication, or WordPress write occurred. E18 remains **Active/PARTIAL**, Step
2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** pending
fresh source-report quality evidence and the missing Signal semantic-review
transition.

**Evidence update — 2026-11-02 (Adjust public-editorial review reliability):**
The retained Adjust run at `frozen-reliability-6oe2ci36` admitted 7/7 visual
candidates and produced 7 verified facts and 7 final insights, but both
independent public-editorial primaries ended at the 8,192-token cap with
parse-invalid output. Retained metadata omits finish reasons/raw content, so
capacity exhaustion is strongly indicated but not asserted as proven. The
minimal correction preserves provider completion/refusal state, forbids strict
schema fallback, raises only the public-editorial review budget to 16,384,
classifies truncation/refusal separately, rejects unusable semantic cache
entries, and removes only duplicated public item text from the review scope.
Provider-free focused tests and the prompt fixture gate passed; the fixture
change is +15 tokens / +$0.000002 overall. No post-fix provider run or HTML
acceptance was performed. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Details:
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-02 (final pre-E2E editorial reliability
corrections):** The before/after public-editorial semantic review now reuses a
complete terminal result, including fail-closed failures, only when the full
public/evidence/source/fact/editorial-plan/review-policy identity is unchanged;
both quality packs are still materialized and changed inputs rerun. Semantic
cache reads and writes now require a usable parsed JSON object and reject
incomplete, refused, length-limited, or otherwise unusable responses. Focused
regressions (20), the affected suite (183), and the full suite (8,419 passed,
2 skipped, 48 deselected, 24 subtests) passed. Coverage floors, mutation
(67/68; retained taxonomy baseline 75%), quality non-regression, prompt fixture,
Ruff, mypy, schema, architecture, and repository gates passed. The prompt
fixture delta is only +15 tokens / +$0.000002 overall. No post-fix provider
run, HTML, or publication write occurred, so live editorial quality and
latency/cost impact remain unmeasured. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full
evidence is recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

Hosted CI confirmation: run
[41481984102](https://github.com/mbrakker/marketlense/actions/runs/41481984102)
for commit `ddfbde822e5979cb293b893f263470888b5f303e` passed `tests`, both
mutation partitions, and `release_evidence`; the WordPress staging REST step
was skipped by its credential guard. The release bundle is artifact
[13161665350](https://github.com/mbrakker/marketlense/actions/runs/41481984102/artifacts/13161665350).
This confirms repository gates only; it does not close E18, Step 2, or Step 3.

**Live single-report Adjust acceptance — 2026-11-02:** A fresh isolated
provider-backed run used the exact retained PDF SHA-256
`ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3` and one
report only. The review-specific public-editorial output budget was raised from
16,384 to 32,768 after the 16,384 run still failed and its primary response
used 14,893 output tokens; the 32,768 change is `bc1f0374` and hosted CI run
[41504085301](https://github.com/mbrakker/marketlense/actions/runs/41504085301)
passed. The first 32,768 attempt failed closed on a contradictory context-rule
classification; an isolated retry passed that boundary, admitted 6/6 visual
candidates, verified 6/6 facts, and preserved 6 final source-grounded insights
on pages 9, 11, 19, 22, 27, and 37. The retry still failed the existing
public-editorial semantic gate after a completed 13,775-token primary response
and bounded recovery; no HTML was produced. Measured retry totals were 147
provider calls, 1,025,625 input tokens, 179,010 output tokens, `$0.205462`,
and 1,478.954 seconds, with one structured recovery and no automatic repair or
publication. The PDF/page audit found no unsupported material factual claim,
but HTML/publication readiness remains unproven. Do not increase the budget to
65,536 without new output-exhaustion evidence; do not expand to the frozen
five-report cohort. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full run paths,
source audit, and baseline comparison are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-02 (public-editorial contract and recovery
diagnostics):** The review producer now supplies each item's existing permitted
repair target under an explicit model-input field, matching the validator's
exact-target contract; the review validator identity advanced to v20. Existing
bounded repair/regeneration prompts now state exact item coverage, evidence-ID
scope, report-dimension coverage, and target rules. Bounded terminal diagnostics
retain safe item/list/count/error/parse/provider context. Context-category
prompts now separate configured include IDs from configured exclude IDs. The
focused suite passed 180 tests, formatting/Ruff/mypy passed, and the prompt
fixture gate passed with +409 tokens / +$0.000041 overall; no baseline or gate
was weakened. The retained Adjust run has no raw public-review response, so
the exact original inner validator error remains unavailable and no live
post-fix HTML acceptance was claimed. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. See
`docs/quality/verified-claims-step2-visual-shadow-20261018.md` for the
diagnostic limits and minimum next action.

**Live Adjust public-editorial replay / E2E acceptance — 2026-11-02:** One
fresh isolated provider-backed Adjust run at commit
`85b5b5cdc2ad72a5286d16a7d00c33cd78595198` used the exact retained PDF SHA
`ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3` and the
canonical verified-facts workflow. Source admission passed (7/7 visual
candidates, 7/7 verified facts, 0 quarantined), but the production
public-editorial semantic review failed closed after the primary, model-repair,
and regeneration attempts all returned parsed/completed output rejected by
`public_editorial_quality_review_status_conflict` for one summary item. The
run produced no HTML and no publication write. Measured totals: 154 provider
calls, 1,088,825 input tokens, 201,469 output tokens, `$0.228010`, 8
file-search calls, 1,568.163 seconds, 2 structured-output recovery calls, 0
automatic repairs, 0 retries, and 0 operator intervention. The seven final
insights and their full-PDF source pages were independently checked with 0
unsupported and 0 unresolved retained factual claims, but publication
readiness and rendered editorial quality remain unproven. This is
**PARTIAL/NO-GO** evidence; E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, Step 3 remains **unstarted/not ready**, and the frozen-five
decision remains **NO-GO**. Full paths, per-insight audit, baseline comparison,
and the exact diagnostic limitation are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-03 (cross-stage contracts and public-output
coverage):** The public-editorial status contract is now explicit in the
existing validator/recovery prompts with cache identity `v21`; category-fit
semantic and selected/decision checks run at the structured-output boundary
and invalidate reuse through validator identity `2.1`; verified public review
and rendering share material-surface eligibility and no longer fall back to
legacy public fields. Provider-free verification passed the focused contract
suite, the supported CPython 3.12 full suite (8,440 passed, 2 skipped, 48
deselected, 24 subtests), coverage floors, 67/68 mutation gate, quality
regression comparator, and prompt fixture gate. The prompt corpus delta is
804 tokens / `$0.000080` and remains within existing thresholds. One fresh
isolated provider-backed Adjust acceptance is still required; no live or
publication result is claimed from this checkpoint. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

**Live single-report Adjust acceptance — 2026-11-03:** Hosted CI passed on
`def2c1de105cd06e75dac810e90df125a4ab5b81`; one fresh isolated provider-backed
run then used the exact frozen PDF SHA
`ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3` with no
WordPress target. Visual admission passed 6/6, verified-fact admission passed
6/6, and six final insights retained canonical evidence IDs, physical pages,
and protected metric fields. Unsupported and unresolved retained factual claims
were both 0. The run nevertheless terminated with
`regeneration_repair_target_unsupported` during public-editorial semantic
review: the public projection assigned `executive_advisory` to a repair issue,
but the existing regeneration planner does not support that target. The
public-quality evidence contained 12 fail-closed issues concerning incomplete
metric context, a generic confidence note, and one repeated summary surface;
no HTML or publication write occurred. Measured totals were 148 provider
calls, 996,045 input tokens, 185,296 output tokens, `$0.208144`, 7 file-search
calls, 1,312.148 seconds, 0 structured recoveries, 0 automatic repairs, 0
retries, and 0 operator interventions. This is **PARTIAL/NO-GO** evidence;
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Full run paths, source audit, and comparison
are recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Live single-report Adjust acceptance — 2026-11-03 (commit
`2f72700948f0ceb105b83eb82e5ef96c4fc5c90d`):** Hosted CI workflow
`41679969027` passed, then one isolated provider-backed run used the exact
frozen PDF SHA
`ffbaadb6a91b99aec5cfacdbf8b1059046b0fcdeff49fac1eb3a3edfe9f0c7d3` with
WordPress disabled. Visual admission was 7/7 with 0 quarantined, verified
facts/final insights were 7/7, unsupported/unresolved retained factual claims
were 0/0, and validation, public editorial quality and publication readiness
all passed. The run produced HTML and ended in queue state `awaiting_review`,
with 153 provider calls, 1,132,247 input tokens, 189,734 output tokens,
19,716 cached input tokens, `$0.221315`, 6 file-search calls, 1,551.242
seconds, 1 structured recovery, 0 automatic repairs, 0 retries and 0
operator intervention. The original PDF pages 6, 11, 19, 21, 29, 34 and 35
were independently checked; no unsupported material claim was found. The
run still omitted optional signal cards and quotes, and did not select the
page-21 gaming-CPI finding, so broader editorial coverage remains a measured
limitation. E18 is **Active/PARTIAL**; the isolated acceptance is **PASS**,
overall Step 2 remains **PARTIAL**, and Step 3 remains **unstarted/not ready**.
Full artifact paths, before/after resource comparison and the source audit are
recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-03 (editorial coverage and repair reliability):**
The retained Adjust page-21 gaming-CPI omission was traced to missing
authoritative finding extraction, not a shortlist-cap failure: the retained
findings pack has no gaming-CPI finding, while evidence fidelity correctly
rejects the unsupported CPI proposal. No pool widening or keyword relevance
scoring was added. Technical validation status is now fail-closed through
final editorial reconciliation, failed candidate status is preserved without
diagnostics, empty final-insight rewrites produce typed `ABSTAIN` and skip
unneeded candidate revalidation, unchanged ABSTAINs cannot become final PASS,
and duplicate public review IDs with distinct visible text fail closed.
Focused affected tests (300), changed-file Ruff, full-repository mypy, and the
provider-free 15-case/39-variant replay passed or completed with its documented
missing-local-artifact limitation; no provider or publication write occurred.
The latest live Adjust baseline remains unchanged evidence rather than a live
improvement claim. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-04 (verified projection and coverage replay):**
The exact Adjust replay confirmed page-21 gaming CPI is present in the PDF but
absent from the retained findings pack, so the omission is upstream finding
extraction and remains fail-closed. A deterministic multi-fact projection bug
that dropped per-fact spans from verified key figures and chart cards was fixed
and covered by regression tests. The corrected replay passed the verified-fact
snapshot but failed closed at editorial validation on an unsupported broad
“all-app CPI” phrase and omitted admitted findings (e-commerce retention,
hyper-casual gaming and LATAM finance). No unsupported evidence was promoted;
no HTML or WordPress write occurred. Hosted CI `41739013186` passed all jobs.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Full measurements and artifact paths are in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-04 (editorial coverage correction replay):** The
source-context correction was exercised in the one fresh isolated Adjust run
at commit `8efbb03a0409058d989523ab5b2c4912b2dae4b9`: the exact frozen PDF
now yields 45 authoritative findings including `gaming-global-cpi` bound to
`source:page:21`, and evidence fidelity reports 0 unsupported / 0 unresolved
findings. Provider-free verification passed 282 focused tests, Ruff, mypy,
formatting, and the prompt fixture gate; hosted CI `41785780616` passed all
release gates. The live run made 144 provider calls and reached final-insight
semantic coverage, but failed closed with
`artifact_final_insight_coverage_invalid` because planned-theme coverage was
still omitted after the bounded selection/repair/fallback path. It produced no
final artifact, HTML, or WordPress write; no live public-copy improvement is
claimed. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and
Step 3 remains **unstarted/not ready**. Full measurements and retained paths
are recorded in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-05 (verified editorial selection/recovery):**
Commit `db1d317b` implements the bounded authored-roster, authoritative-plan
target recomputation, evidence-linked theme coverage and fail-closed recovery
diagnostics. Provider-free focused tests and hosted workflow `41936819813`
passed. The one required isolated Adjust run admitted 10/10 verified facts and
10/10 candidates with 0 quarantined, but failed closed at
`regeneration_target_item_unchanged`: the public-quality review found a
broadened small-group qualifier in `insight-01` and material omissions for
`conclusion-vertical-trends` and `gaming-download-ranking`. It produced no
HTML or WordPress write. Measured live totals were 163 provider calls,
1,300,462 input tokens, 214,310 output tokens, 17,864 ledger cached input
tokens, `$0.250594`, 1,705.877 seconds, 6 file-search calls, 2 structured
recoveries, 0 automatic repairs, and 0 retries. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**;
do not expand to the frozen-five cohort until an accepted Adjust HTML exists.
Full evidence is recorded in
`docs/quality/verified-claims-step2-visual-shadow-20261018.md`.

**Evidence update — 2026-11-05 (editorial regeneration handover correction):**
The follow-up isolated Adjust run at final commit `b346f123` used the exact
frozen PDF SHA and passed the full hosted CI workflow. It admitted 10/10
verified facts, selected seven material themes with zero omissions, produced
seven final insights, and completed validation, public editorial quality, and
publication readiness with zero unsupported or unresolved retained factual
claims. The previously failing planned-theme coverage path was exercised and
the bounded semantic coverage repair succeeded without changing stable final
IDs; the GenAI small-group qualifier remained source-consistent. Measured
totals were 169 provider calls, 1,221,126 input tokens, 224,368 output tokens,
21,568 cached input tokens, `$0.249857`, 1,812.369 seconds, 7 file-search
calls, 3 structured-output recoveries, 0 automatic repairs, and 0 workflow
retries. HTML was generated, no WordPress write occurred, and the independent
PDF review found no material factual error. This closes the targeted Adjust
regeneration blocker, but broader Step 2 remains **PARTIAL/NO-GO** pending the
frozen-five/live-effectiveness scope; E18 remains **Active/PARTIAL** and Step 3
remains **unstarted/not ready**. Full evidence and artifact paths are recorded
in `docs/quality/verified-claims-step2-visual-shadow-20261018.md`.


**Evidence update — 2026-11-05 (frozen five-report E2E acceptance):** The
authoritative frozen cohort was executed once at producer SHA
95379a8decc5d4f1ca814170619e832c8bacf95f with no production changes, retries
or publication writes. All five reports were admitted, but all five terminated
before readiness: Capgemini, Activate, KPMG and Reuters failed
artifact_final_insight_coverage_invalid; Adjust failed the existing public
editorial distinctness/limitations gate after verified-fact admission. The run
made 914 provider calls, used 4,168,035 input and 840,654 output tokens,
cost $0.937278, and took 9,202.773 seconds. It produced no final HTML and is
FAIL/NO-GO evidence, not a selection-quality improvement claim. All safe
artifacts, exclusions and source identities are retained under
docs/quality/reliability-cohort-20261001-next-five/verified-facts-20261105-95379.
E18 remains Active/PARTIAL, Step 2 remains PARTIAL/NO-GO, and Step 3 remains
unstarted/not ready. The next work is bounded diagnosis of final-insight
coverage and Adjust public distinctness; do not close this outcome.

**Evidence update — 2026-11-05 (frozen five-report E2E acceptance at
`d02897a9`):** The exact Capgemini, Activate, KPMG, Reuters Institute and
Adjust frozen cohort completed once with 5/5 admission, 10/10 verified-fact
admission evaluations, 0 quarantine, 1 `awaiting_review` result and 4
validation failures. The run used 1,002 provider calls, 7,846,389 input and
1,275,698 output tokens, cost `$1.517342`, and took 11,224.594 seconds; no
workflow retry, operator intervention or publication write occurred. Reuters
produced one final HTML artifact and passed validation/readiness; the other
four failed closed before final HTML. The independent source/page review,
exporter projections, exclusion inventory and source hashes are retained at
`docs/quality/reliability-cohort-20261001-next-five/verified-facts-20261105-d02897a9`.
This is **FAIL/NO-GO** evidence, not a live selection-effectiveness claim.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Do not close this outcome or begin Step 3 from
this run.

**Evidence update — 2026-11-06 (transactional handover and multi-fact
provenance):** Commits `893baf1d` and `fb38ee04` add scoped transactional
regeneration, complete verified qualifier/evidence handover, verified render
authority, and per-evidence page validation for multi-fact claims. The
affected suite passed 450 tests plus 75 candidate-lineage tests; Ruff, changed
module mypy and the prompt-fixture gate passed. A fresh Activate replay
admitted 10/10 verified facts and reached zero unsupported/unresolved retained
claims, with the prior multi-fact source-page errors absent, but failed final
public-editorial quality after two rolled-back provider candidates and one
rolled-back safe-removal candidate (497 calls, `$0.433481`, 4,118.580 s).
The exact frozen-five replay was started but stopped during partial Capgemini
processing after resource growth; it is not acceptance evidence. No HTML or
publication write was made. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Do not close
this outcome or begin Step 3.

**Evidence update — 2026-11-06 (hosted CI for transactional handover):** The
first CI run after relocating the multi-fact lineage regression failed only
the repository formatter on that test module. Commit `9d110738` applied the
required formatting correction without production changes. Hosted run
`42222882729` then passed `ci_start`, 8,495 tests with 1 skip and all coverage
gates, both mutation partitions, and `release_evidence` with zero manifest
issues. This restores green CI but does not change the failed Activate
public-quality replay or the incomplete frozen-five replay. E18 remains
Active/PARTIAL, Step 2 remains PARTIAL/NO-GO, and Step 3 remains
unstarted/not ready.

**Evidence update — 2026-11-06 (verified-mode handover correction):** The
verified render path now consumes the exact validated artifact snapshot,
rejects divergent serialized projections, and prevents discovery methodology
from entering verified fieldwork output. Exact per-advisory evidence bindings,
all chart evidence IDs, mixed-case page lookup, and complete source-backed
limitations are regression-covered; the selection cache identity advanced to
`evidence_backed_shortlisting:30`. The affected suite passed 76 tests with 7
deselected, the type gate reported 0 tracked errors, and the local default
suite passed 8,496 tests with 2 skips and 48 deselected. One unrelated local
wheelhouse test requires CPython 3.12 and cannot run on the available CPython
3.14.2 interpreter. Provider-free replay against retained local artifacts
confirmed 5/5 source hashes, 29/29 selected insights, 29/29 theme slots, and
15/39 Step 0 cases/variants with zero calls; it is not fresh live selection or
editorial-quality evidence. Retained Capgemini evidence supports a semantic
theme-coverage terminal failure, not a resource-stall diagnosis. E18 remains
Active/PARTIAL, Step 2 remains PARTIAL/NO-GO, and Step 3 remains
unstarted/not ready. No canonical, publication, or WordPress write occurred.

Hosted CI run `42267015274` for correction commit `47c0613e` passed
`ci_start`, the 8,498-test job (1 skip, 85.50% global coverage), both mutation
partitions, and `release_evidence`; the release bundle is retained at
https://github.com/mbrakker/marketlense/actions/runs/42267015274/artifacts/13527946780.
**Evidence update — 2026-11-07 (final adaptive editorial and regeneration
correction):** Verified semantic recovery now has an explicit fail-closed /
quarantine / one-rewrite / one-replan classifier; verified editorial plans
require admitted executable bindings and exact material-limit selections; a
replan preserves every original essential evidence obligation and requires a
post-replan assessment; verified payloads preserve the exact adaptive roster;
and legacy five-insight behavior remains unchanged. Limitation projections
preserve explicit absent/empty/non-empty semantics. Cache identities advanced
to `evidence_backed_shortlisting:32` and `normalize_editorial_plan:4.1`.
Focused verified, grounding, regeneration, and publication-readiness tests
passed 783 with 1 skip and 8 deselections; changed-file Ruff, formatting,
changed-source mypy, schema, and diff gates passed. The existing prompt-fixture
gate passed without threshold changes at 117,298 tokens / `$0.025383` versus
117,108 / `$0.025364` baseline (+190 tokens / `$0.000019`), with validation
unchanged at 12,330 tokens / `$0.002146`. The corrected full default pytest
run passed 8,529 tests with 2 skips, 48 deselections, and 24 subtests; its only
failure was the unrelated CPython-3.12-only wheelhouse audit on CPython 3.14.2.

Retained Capgemini evidence at producer SHA `002ee814` is an earlier live
failure at semantic theme coverage (92 calls, 634,653 input / 99,467 output,
`$0.133074`); it is not post-correction evidence. Retained Activate stopped
before editorial generation while `report_selection.v1` remained running with
no heartbeat; its 376 ranking/crop-refinement events (285,305 input / 148,997
output, `$0.103033`) do not establish a verified editorial result and did not
justify a selector change. No fresh provider-backed run was claimed, no
publication write occurred, and the current worktree lacks the retained PDFs
for a new provider-free source-hash replay. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-07 (final local adaptive-correction gates):** The
final adaptive/replan contract suite passed 62 tests and the affected
cross-stage suite passed 364 tests. The repository coverage run passed 8,565
tests with 2 skips and 49 deselections using the documented CPython-3.12-only
wheelhouse exclusion; global coverage was 85.52% and `src/generators` was
87.19%, above the unchanged 87.1763% quality baseline. Coverage, quality
regression, mutation, Ruff, formatting, and full-repository mypy gates passed;
the taxonomy mutation partition remained at its pre-existing 75% baseline.
No fresh provider run, source-hash replay, canonical promotion, readiness
approval, or publication write was performed. The retained Capgemini semantic
coverage failure and Activate pre-editorial stall remain unresolved live
evidence. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and
Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-07 (factual/editorial handover correction):** The
grounding classification and violation type now survive retained validation,
checkpoint reuse, regeneration, and readiness through one shared disposition
policy. Unbound pure editorial sentences receive independent semantic review;
unbound factual assertions remain evidence-required. Canonical atomic
sentence identity is shared across review and regeneration, verified grounding
fails closed instead of pooling unrelated evidence, exact editorial repairs
remain bounded, completeness-only failures can enter targeted rewrite, and
replanning preserves the complete original essential fact union. The affected
cross-stage suite passed 305 tests; Ruff, formatting, mypy, schemas and the
prompt-fixture gate passed. The full local pytest run passed 8,579 tests with
2 skips, 48 deselections and 24 subtests; unrelated host/environment failures
remain in the CPython-3.12-only wheelhouse audit and an existing PDF chart
geometry assertion (the browser runtime check passed in isolation). No fresh
provider run, retained-PDF replay, canonical promotion, readiness approval,
publication, or WordPress write was performed. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

**Evidence update — 2026-11-07 (hosted CI final verification):** Hosted run
`42405248919` passed tests and both mutation partitions but exposed the actual
quality-gate regression: `src/generators` coverage was 87.1719% versus the
unchanged 87.1763% baseline. The targeted verified-provenance regression was
then added and pushed in `5ce486aa`. Hosted run `42408146131` for that SHA
passed `ci_start`, 8,608 tests (pytest exit 0), both mutation partitions, and
`release_evidence`; `src/generators` coverage rose to 87.1875% and the other
coverage slices also passed. The release bundle is retained at
https://github.com/mbrakker/marketlense/actions/runs/42408146131/artifacts/13588298901.
No provider-backed report run, retained-PDF replay, canonical promotion,
readiness approval, publication, or WordPress write was performed. E18
remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**.

**Evidence update — 2026-11-07 (verified-grounding and atomic editorial-repair
contract correction):** The shared classification normalizer now maps retained
`factual`/`interpretive`/`recommendation` labels to canonical semantic classes
and rejects unknown labels. Verified grounding accepts an unbound semantic
input only when the current retained candidate carries the deterministic
editorial authorization; a stale precomputed no-evidence input fails closed.
Classification, violation type, identity, allowed path, and evidence metadata
now survive public review → validation → regeneration → candidate validation →
readiness. The existing shared protected-fact disposition is applied across
retained, direct, reused, and readiness paths. Atomic editorial-only repair is
available only for a unique, hash-matched interpretive/recommendation wording
issue with an exact path; it preserves empty evidence and cannot authorize
factual or provenance changes. Factual repairs retain their existing evidence
requirements. Validator identities advanced to `retained_claim_validation:v12`,
`grounding_validation_output:2.3`, and public-review `v18`/`v26`.

Focused cross-stage tests passed **335**. The full local pytest run passed
**8,591 tests, 2 skipped, 48 deselected, and 24 subtests**; the only failure
was the existing CPython-3.12-only native wheelhouse audit on CPython 3.14.2.
Ruff-F, formatting, mypy, architecture/I-O, service-boundary, patching,
logging, and contract-schema gates passed. The prompt baseline was regenerated
through repository tooling for the intentional prompt contract: publishing
changed **48,000 → 48,827 tokens** (`+$0.000085`), validation changed
**12,330 → 12,655** (`+$0.000032`), and total changed **117,108 → 118,260**
tokens (`+$0.000117`); comparator thresholds and allowlist limits were not
changed. No fresh provider-backed run or retained-PDF replay was available,
so no live editorial-quality improvement is claimed. Existing Capgemini and
Activate live limitations remain; no canonical, readiness, publication, or
WordPress write occurred. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-07 (final hosted verification):** Commit
`58ba253ef17394748f23820cecd89d8d52f8f9f5` passed hosted run
`42420228773`: `ci_start`, the full tests job, both mutation partitions, and
`release_evidence` were successful. The existing WordPress staging REST step
and the inapplicable mutation-partition PDF candidate benchmark step were
skipped; no release gate or threshold was weakened. This verifies the
cross-stage contract correction and release-gate compatibility only. No fresh
provider-backed report, retained-PDF replay, canonical promotion, readiness
approval, publication, or WordPress write was performed. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

**Evidence update — 2026-11-08 (final review-to-regeneration contract correction):**
The public-editorial validator now admits only independently classified,
evidence-free pure editorial-quality failures for unbound interpretive or
prescriptive items; factual, provenance, metric, and evidence failures remain
strict. Report-level analytical-depth/distinctness failures may remain
source-unbound, while material coverage and limitations remain evidence-strict;
localized report issues carry the validated item classification into the
existing targeted repair path. Source-only protected values no longer block an
otherwise defensible qualitative interpretation, while claim-side unknown values
remain unresolved. The review cache identity advanced to `v27` and the shared
review prompts were aligned. Focused cross-stage tests passed **448**; the full
local suite passed **8,596** tests with 2 skips, 48 deselections and 24
subtests, with only the known CPython-3.12-only wheelhouse failure on CPython
3.14.2. The prompt fixture gate passed after repository-tool regeneration:
validation changed **12,655 → 12,864 tokens** (`+$0.000021`) and total changed
**118,260 → 118,469 tokens** (`+$0.000021`); thresholds were unchanged. No
fresh provider-backed report, retained-PDF replay, canonical promotion,
readiness approval, publication, or WordPress write occurred. Existing retained
Capgemini and Activate live limitations remain. E18 remains **Active/PARTIAL**,
Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Hosted verification — 2026-11-08:** Hosted run
`42426506979` for `fbf884292256b86898a8f424bca672d178249951` passed `ci_start`,
the full tests/coverage job, both mutation partitions, and `release_evidence`.
The WordPress staging REST and inapplicable PDF candidate benchmark steps were
skipped by existing policy. The release bundle is retained at
https://github.com/mbrakker/marketlense/actions/runs/42426506979/artifacts/13596032353.
This verifies engineering/release gates only; no provider-backed report,
retained-PDF replay, canonical promotion, readiness approval, publication, or
WordPress write occurred. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Final local verification — 2026-11-08:** The affected lifecycle/checkpoint/
grounding/regeneration set passed **172 tests**. Mypy passed for 786 source
files; Ruff lint/format, coverage thresholds, mutation, quality regression,
prompt-fixture regression, backlog, documentation, and hygiene gates passed.
The last complete full-suite run recorded 8,606 passed, 2 skipped, 48
deselected, and one unchanged CPython-3.12-only wheelhouse failure on the
CPython 3.14.2 host; the final focused obligation tests passed afterward. The
retained provider-backed Adjust run and provider-free frozen-five replay are
unchanged evidence, not a fresh current-SHA provider run. No canonical
promotion, publication, or WordPress write occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

**Current hosted verification — 2026-11-08:** Run
[42479560293](https://github.com/mbrakker/marketlense/actions/runs/42479560293)
for `a5a762c2f22ba00d3d01346e5b9b112f7add51aa` passed `ci_start`, tests,
coverage, both mutation partitions, and `release_evidence`; the configured
WordPress staging REST check was skipped by policy. This validates the
committed engineering/release gates only. It does not provide a fresh
provider-backed current-SHA report run or change E18's **Active/PARTIAL**,
Step 2's **PARTIAL/NO-GO**, or Step 3's **unstarted/not ready** status.

**Evidence update — 2026-11-08 (cross-stage handoff and transactional repair):**
The confirmed multi-fact grounding handoff, exact candidate persistence,
complete promotion rollback, final-audit atomicity, trusted editorial
admission, and rejected/no-op public-review false-PASS defects are corrected
with focused regressions. The affected suite passed 536 tests; the supported
Python 3.12 full suite passed 8,621 tests with 2 skips, 48 deselections, and
24 subtests. Ruff, formatting, mypy, architecture/policy/schema/documentation
gates, and isolated mutation partitions passed (partition 0 retained the
existing taxonomy 75% baseline; partition 1 was 100%). The provider-free
reference replay found 15 cases/39 variants but no source PDF bytes in the
active worktree, so it is not live editorial evidence. No current-SHA report
run, canonical promotion, readiness approval, or publication was performed.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. Keep this outcome open pending current-SHA
real-report acceptance.

**Hosted verification — 2026-11-08:** Run
[42494045204](https://github.com/mbrakker/marketlense/actions/runs/42494045204)
for `849c3e15994a3801c9a7d37d748cd1fca8f5e5b6` passed tests/coverage, both
mutation partitions, and `release_evidence`; the release bundle is retained at
https://github.com/mbrakker/marketlense/actions/runs/42494045204/artifacts/13622673956.
This confirms the engineering and release gates only. Historical frozen-five
diagnostics remain unchanged: Reuters was the retained passing report, while
Capgemini, Activate, KPMG, and Adjust stopped on report-specific semantic or
grounding validation failures. No current-SHA provider-backed report run or
publication write was performed. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-08 (multi-fact grounding and semantic-acceptance
correction):** Exact composite evidence IDs now retain fact-specific physical
pages; ambiguous duplicate item bindings abstain; regeneration packages no
longer truncate explicitly requested evidence; multi-fact `REBIND_EVIDENCE`
uses the existing authorized evidence-list path and canonical span binder; and
the independent verified public review checks every immutable original
essential obligation, including semantic merges, before allowing report PASS.
The focused affected suite passed **185 tests**, full-repository mypy passed
786 files with zero tracked errors, Ruff/format/schema checks passed, and the
prompt-fixture gate passed against the unchanged baseline with the measured
intentional validation delta of **+390 tokens / +$0.000039**. A full local run
reported 8,627 passes and four change-related failures, all passing in isolated
reruns after correction; the remaining failure is the existing CPython-3.12
wheelhouse audit on the CPython-3.14 host. Provider-free replay covers 15/39
reference cases but has no exact source PDFs, so no live semantic improvement
is claimed. The historical KPMG limitation omission was traced to an abstained
limitations pack plus an old plan/public-review handoff; current verified-fact
qualifier fallback and public-scope checks are already present. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending current-source/provider-backed acceptance.

**Evidence update — 2026-11-09 (final grounding/regeneration integrity and
two-report E2E):** Required preflight, per-page verified-fact spans, final
insight obligation support, and multi-fact A+B → A+C rebind/finalization
contracts are corrected and covered by focused regressions. The final local
suite passed 8,646 tests with 2 skips, 48 deselections and 24 subtests; mypy,
schema, prompt-fixture and direct changed-file Ruff checks passed. The exact
provider-backed Activate + Adjust run admitted both sources but ended with
Activate `editorial_plan_invalid` after bounded recovery and Adjust one false
unresolved grounding result; no HTML, promotion, readiness approval or
publication occurred. The minimal `Not specified` absence-marker correction
is covered by regression tests, but its fresh Adjust rerun stopped earlier at
the same provider/editorial-plan contract. Safe run projections and manifests
are retained under
`docs/quality/reliability-cohort-20261001-next-five/verified-facts-20261108-1b3dd9cc`
and `verified-facts-20261109-6e61264a`. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

Hosted CI for the final retained evidence commit passed in run
[`42544581267`](https://github.com/mbrakker/marketlense/actions/runs/42544581267)
for tests/coverage, both mutation partitions and `release_evidence`; the
configured WordPress staging REST check was skipped by policy. The release
bundle is retained as
[`release-evidence-bundle`](https://github.com/mbrakker/marketlense/actions/runs/42544581267/artifacts/13642988366).

**Evidence update — 2026-11-09 (verified editorial-plan handoff correction):**
Commit `8c3eb9fe` derives verified-plan candidate bindings from the admitted
candidate/evidence map, persists the normalized plan through initial and replan
boundaries, carries identifier-only recovery diagnostics, and records failed
validation with no safe repair as `no_actionable_repair`. The exact isolated
provider-backed Activate + Adjust run admitted **20/20** verified facts and
reached the corrected editorial-plan handoff for both reports; each produced
seven themes and seven final insight items in its isolated artifact projection.
The run then failed closed at grounding public-item coverage for one item in
each report (`soft_copy:expert_comment:8f99ed4197a3ac39` and
`insight:insight-09:now_what`), with no unsupported retained factual claim
marked verified, no HTML, no readiness approval, and no publication. The
cohort used **650 provider calls**, **3,480,985 input / 658,356 output
tokens**, **$0.704460**, and **5,237.735 seconds**. The fresh full Python
3.12 suite passed **8,653 tests, 2 skips, 48 deselections and 24 subtests**;
the safe run package is
`docs/quality/reliability-cohort-20261001-next-five/verified-facts-20261109-8c3eb9fe`.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready** pending grounding/public-editorial quality and
genuine readiness acceptance.

Hosted CI for implementation/evidence commit
[`6fa3dc62`](https://github.com/mbrakker/marketlense/commit/6fa3dc62dd274b89ab79b7f35ed497743dced487)
passed in run
[`42594930022`](https://github.com/mbrakker/marketlense/actions/runs/42594930022):
tests/coverage, both mutation partitions, and `release_evidence` passed; the
configured WordPress staging REST check was skipped by policy. The release
bundle is
[`release-evidence-bundle`](https://github.com/mbrakker/marketlense/actions/runs/42594930022/artifacts/13663822068).

**Evidence update — 2026-11-09 (grounding contract and candidate-identity
correction):** Commit `878a989c` adds exact retained-item identity and typed
grounding coverage diagnostics, requires `item_id` in the grounding schema,
keeps candidate validation read-only, and canonicalizes only valid revised
plans before persistence. Focused regressions, the full 8,662-test suite,
coverage, mutation, Ruff, mypy and repository release gates passed. In the
fresh isolated retry, Adjust admitted 10/10 facts, reached initial and
post-regeneration grounding, passed validation/readiness, retained five
source-backed final insights, and produced HTML with 0 unsupported and 0
unresolved retained factual claims. Activate again failed before grounding at
`artifact_final_insight_coverage_invalid` after selecting 3/10 eligible
candidates. The retry used 622 calls, 2,447,546 input / 517,983 output
tokens, $0.521839 and 4,949.126 seconds; no publication or WordPress write
occurred. Safe projections are retained under
`docs/quality/reliability-cohort-20261001-next-five/verified-facts-20261109-878a989c-retry`.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. The exact historical Activate/Adjust target
IDs were not re-emitted by the retry’s remapped artifacts, so no direct live
re-evaluation of those IDs is claimed; their contract regressions remain
covered by focused tests.

**Evidence update — 2026-11-09 (essential-theme selection and terminal evidence
hardening):** The current implementation treats the adaptive verified insight
target as a minimum, reuses final-insight editorial coverage validation at DAG
and non-DAG response boundaries, and requires coherent semantic theme-control
fields with bounded recovery diagnostics. Isolated reliability runs now return
failure status for failed/incomplete/readiness-failing terminal outcomes while
preserving evidence. Frozen-member exports use authoritative typed cohort
outcomes, retain local stage details, project existing candidate-promotion
audit hashes/lineage, and write a non-self-referential artifact manifest.
Focused selection, authority, regeneration, grounding, readiness and exporter
tests passed (**117 + 264 + 352 + 23** in the reported groups); the prompt
fixture gate passed against the unchanged baseline with a measured intentional
delta of **+810 total tokens / +$0.000081**. No new provider-backed acceptance
run has been claimed yet. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready** pending the
required clean Activate replay followed by the two-member acceptance.

**Evidence update — 2026-11-10 (fresh Activate replay):** Commit `0a51164d`
was replayed against the frozen Activate PDF in isolated state. The run
admitted **10/10** visual facts, retained **10/10** eligible candidates and
recorded all **10** selected IDs at the terminal diagnostic, correcting the
previous `3/10` initial-selection stop. It also did not reproduce the prior
regeneration-scope type error. The run nevertheless failed closed after one
bounded targeted rewrite at semantic theme coverage with
`report_completeness=incomplete`, `material_report_completeness`, and
`semantic_theme_repair_exhausted`; no HTML, readiness approval, canonical
promotion, publication, or WordPress write occurred. Measured usage was **462
provider calls**, **1,172,604 input / 267,793 output tokens**, **$0.278535**,
**2,854.5 seconds**, 11 file-search calls, four structured-output recovery
calls, and zero automatic repairs or operator interventions. The authoritative
ledger is under
`C:\ml-essential-theme-e2e-20261110-0a51164d\frozen-reliability-oro16lls`.
Because Activate failed, the planned Activate+Adjust follow-up was not run.
The safe exporter could not produce a verified-facts package after the early
artifact-generation failure, and raw final model responses were not retained;
the exact omitted semantic relationship therefore remains unresolved rather
than being inferred. This is current-SHA evidence for the selection and
terminal-diagnostic fixes only, not a live editorial-quality improvement.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**.

**Evidence update — 2026-11-10 (semantic completeness handoff correction):**
Implementation commits `7832c025` and `60b1fcb8` add the bounded verified
`material_gaps` contract, coherent completeness/recovery controls, safe
semantic diagnostics, and fail-closed verified candidate persistence. The fresh
isolated Activate producer replay admitted 10/10 facts and retained 10
candidate rows; its persisted semantic assessment is complete with
`diagnosis=redundant_optional_theme`, `recovery_action=none`, and an empty
material-gap list. One bounded targeted rewrite was promoted and public
editorial-quality validation passed. The same run then failed closed at
grounding public-item coverage: 42 retained claims unresolved, 0 unsupported,
validation passed but publication readiness failed, and generated HTML was not
accepted or published. The exact missing public item is unavailable because
raw grounding responses were not retained; no speculative fix was made. The
fresh run used 510 provider calls, 2,539,606 input / 483,535 output tokens,
`$0.514447`, and 4,360.594 seconds. Hosted CI run
`42779297187` passed all required jobs. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

**Evidence update — 2026-11-10 (supervised terminal Activate acceptance):**
The current-SHA supervised replay at `7906cc70` completed to a typed terminal
outcome against the exact frozen Activate PDF (SHA-256
`5f960886c6d6ee8cf355b4d469a6c1bc12080cd85351b4cb457c8565ae9dd4f2`). It
admitted **10/10** verified facts, produced **8** non-empty model candidates
plus **2** existing fidelity-approved fallback candidates, retained **10**
candidate rows, selected **9** final insights, and covered all seven planned
themes. The candidate checkpoint was therefore explained rather than silently
empty. Independent page inspection found no unsupported material assertion in
the structured final insights, but grounding failed closed on an
`unsupported_pair_mismatch` (one non-entailed retained check had no paired
unsupported entry), and public semantic review exhausted its bounded attempts.
The retained ledger has **41 unresolved / 0 unsupported** claims; readiness
failed and no HTML artifact was emitted. Usage was **483 calls**, **1,874,661
input / 383,848 output tokens**, **20,302 cached input tokens**, **$0.400066**,
**3,832.551 seconds**, 9 file-search calls, 5 structured repairs plus 4
regeneration events, 0 transactional automatic repairs, and 0 workflow retries.
No application-level validation reuse, canonical promotion, publication, or
WordPress write occurred. Because Activate did not reach readiness PASS, Adjust
and the remaining frozen-five acceptance members were not started. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**.

### 2026-11-12 semantic contract simplification replay

The verified semantic-contract implementation is regression-complete at
`5c88111c` with the focused raw-provider-contract regression recorded in the
Step 2 quality report. Current-SHA provider-backed attempts across Capgemini,
Activate, KPMG, Reuters Institute, and Adjust remained fail-closed and did not
form an accepted five-report cohort: each attempted member stopped at semantic
coverage, grounding, or structured-contract validation. No unsupported factual
claim was promoted and no publication write occurred. E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready** pending an accepted fresh cohort.

**Evidence update — 2026-11-12 (hosted contract-regression confirmation):**
Regression commit `c8189f10` adds focused raw-provider-contract and
grounding-batch-scope tests; the affected slice passed 160 tests. Hosted CI
run [43156874113](https://github.com/mbrakker/marketlense/actions/runs/43156874113)
passed on CPython 3.12.16, including full tests/coverage, both mutation
partitions, quality non-regression, prompt fixtures, and all release-evidence
gates. No threshold or baseline was changed. This closes the deterministic
implementation/CI acceptance for this slice, but does not change the
provider-backed live verdict: the current-SHA attempts remain
**PARTIAL/NO-GO**, E18 remains **Active/PARTIAL**, and Step 3 remains
**unstarted/not ready** because no accepted fresh five-report cohort exists.

**Evidence update — 2026-11-12 (first-pass editorial completeness and scoped
repair):** Commit `b91b9c1b0ead812b278650c0c469c01c9403aa0a` adds executable
obligations from accepted editorial-plan bindings, admitted candidates, and
canonical verified facts, plus bounded patch-only semantic repair. Focused
regressions passed 12; the combined prompt/editorial slice passed 188 and the
affected artifact/evidence/regeneration slice passed 309. Type, Ruff,
formatting, architecture, documentation, contract-schema, and repository
hygiene gates passed. The prompt fixture gate remained green without a
baseline or threshold change (118,497 total tokens / `$0.025505`; validation
12,810 / `$0.002194`).

A fresh isolated Capgemini member of the frozen manifest at this SHA completed
selection with 79 candidates but failed closed at `insights_final` repair
exhaustion: 99 provider calls, 924,764 input / 104,336 output tokens,
`$0.164519`, three structured recovery calls, zero automatic repairs, no
HTML, and no publication write. The run did not produce an accepted final
roster, so it is not evidence of improved live editorial quality and the other
four frozen members were not started. E18 remains **Active/PARTIAL**, Step 2
remains **PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full
details and the retained artifact path are in the [Step 2 evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-13 (exact frozen-five replay):** The required
provider-backed replay at `80ae8aef` completed all five reports from isolated
fresh state: 990 calls, 6,472,871 input / 1,029,411 output tokens,
`$1.260247`, and 9,138.651 seconds. Verified-fact admission was 50/50 with
0 quarantined, but final readiness was 0/5. Capgemini failed grounding on a
mixed supported/unsupported executive-summary proposition; Activate and KPMG
failed the existing material-report completeness gate after bounded repair;
Reuters and Adjust failed grounding response validation. No WordPress or
canonical publication writes occurred. A separate Capgemini replay passed,
but the exact cohort did not, so no live editorial improvement is claimed.
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready**. See the Step 2 evidence report for terminal
paths, per-report counts, and the retained final artifacts.

**Evidence update — 2026-11-13 (hosted CI correction):** Hosted run
[43361052716](https://github.com/mbrakker/marketlense/actions/runs/43361052716)
passed its non-test policy and both mutation gates but the default pytest job
reported two failures: an existing recovery fixture lacked the explicit
source-bound material-gap binding now required for fail-closed verified repair,
and the new regression file exceeded the unchanged 1,000-line limit. The
test-only correction supplies that binding and splits the tests into 999- and
548-line modules. Local focused tests (33), long-file ownership (2), Ruff,
mypy, and diff-check pass. The hosted rerun is pending; no production quality
gate or threshold was relaxed. E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**.

The first test-only follow-up then stopped at the unchanged formatter gate for
the new diagnostics module. Applying the repository formatter produced no
semantic change; local verification now passes 35 tests, format, Ruff, mypy,
and diff-check. A final hosted rerun is required before CI is green.

**Evidence update — 2026-11-12 (scoped-repair authorization correction):**
Commit `9ea73416c7d83184f541d17b3cdf6e3119e9af72` corrected the localized
repair scope so an uncovered essential obligation with no semantic supporting
IDs can authorize revision of a feasible selected entry or addition of a
feasible admitted candidate. The existing patch validator, exact evidence
bindings, protected-fact checks, merge preservation rules, and post-merge
full validation remain authoritative. Focused checks passed 15 direct
regressions, 192 combined editorial/prompt tests, 309 affected
artifact/evidence/regeneration tests, and 2 ownership tests. Hosted CI
[43192923454](https://github.com/mbrakker/marketlense/actions/runs/43192923454)
passed tests/coverage, both mutation partitions, release evidence, prompt
fixtures, and downstream quality gates. The prompt baseline and thresholds
were unchanged. The only full-local failure was the existing Python 3.14
wheelhouse test requiring CPython 3.12. The provider-backed Capgemini run in
the evidence report predates this small follow-up correction and failed before
an accepted roster; therefore the live editorial verdict remains
**PARTIAL/NO-GO**, E18 **Active/PARTIAL**, and Step 3 **unstarted/not ready**.

**Evidence update — 2026-11-13 (first-pass editorial completeness and scoped
repair):** Commit `80ae8aef` adds authoritative verified editorial obligations
to the full `insights_final` prompt and compact source-bound focal facts to the
existing bounded semantic repair. Focused and affected regression suites passed;
the prompt fixture gate remained green at 118,635 tokens / `$0.025519` versus
118,469 / `$0.025502` without threshold or baseline changes. A fresh Capgemini
run admitted 10/10 facts, produced 10 candidates and a 9-insight final roster
with the two category-classification facts represented together; validation,
readiness, HTML, and source-page inspection passed with 0 unsupported and 0
unresolved retained factual claims. The subsequent isolated Activate, Reuters,
and Adjust replay completed with typed terminal outcomes: Activate passed
readiness after three targeted repairs; Reuters failed the existing summary
family-confidence gate; Adjust failed closed after three grounding repairs
because the model repeatedly returned incomplete `now_what` verdict coverage.
No publication writes occurred. The authoritative detail is in the [Step 2
evidence report](docs/quality/verified-claims-step2-visual-shadow-20261018.md);
E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3
remains **unstarted/not ready** pending the exact frozen-five result.

**Evidence update — 2026-11-13 (current-SHA first-pass recovery replay):**
Commit `f848dba9` implements the specified verified-mode first-pass obligation
context, selected-final-insight summary boundary, smaller verified grounding
batches, complete grounding recovery rosters, and mixed planned/unplanned
material-gap authorization. Focused affected tests (354), Ruff, mypy,
formatting, diff-check, and the prompt-fixture gate passed; the fixture gate
remained within its existing thresholds at 118,715 tokens / `$0.025527` versus
118,469 / `$0.025502`. The fresh exact frozen-five replay
(`frozen-reliability-iwdh_qgp`) completed 1,091 provider calls,
7,803,313 / 1,210,274 tokens, `$1.455302`, and 10,340.760 seconds, but
readiness remained 0/5. Capgemini retained a source-checked HTML artifact but
failed the report-card-manifest gate; Activate stopped on protected-metric
repair; KPMG stopped on public semantic review; Reuters exhausted semantic
theme repair; Adjust stopped safely with 47 unresolved claims, including a
rejected cross-insight contamination. No publication writes occurred. This is
implementation **PASS**, live acceptance **PARTIAL/NO-GO**; E18 remains
**Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and Step 3 remains
**unstarted/not ready**. Full per-report evidence and artifact paths are in
the [Step 2 quality report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-13 (first-pass handover correction):** The
first-pass follow-up at `44acf2d3` preserves exact direct summary bindings,
fails closed when a regeneration leaves required summary fields incomplete,
keeps scoped repairs candidate-local, and preserves abstention through the
atomic regeneration merge. The affected local suites passed 318 broader
artifact/regeneration tests and 107 focused/ownership tests; Ruff, mypy,
formatting, and the unchanged prompt-fixture gate passed. A fresh isolated
two-report provider replay admitted 10/10 Capgemini and 10/10 Activate facts:
Capgemini passed validation/readiness with 0 unsupported and 0 unresolved
claims; Activate failed closed in grounding after bounded repair with 48
unresolved claims and 0 unsupported claims. The replay stopped before
Reuters, KPMG, and Adjust, so no current-SHA frozen-five improvement is
claimed. E18 remains **Active/PARTIAL**, Step 2 remains **PARTIAL/NO-GO**, and
Step 3 remains **unstarted/not ready**. Full metrics and artifact paths are in
the [Step 2 quality report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-13 (non-destructive repair correction):** Commit
`bff8b75a` preserves omitted editorial fields during scoped insight repair,
removes full-roster instructions from localized regeneration, and fails closed
on inconsistent atomic summary status/content/provenance. Focused affected
tests (182), the larger artifact/regeneration suite (357), prompt tests (80),
formatting, Ruff, targeted mypy, and the unchanged prompt-fixture gate passed;
the fixture result was 118,841 tokens / `$0.025539` versus 118,469 /
`$0.025502`. A fresh isolated Activate run at this SHA admitted 10/10 facts
and retained 10 provider-generated candidates, but its first-pass semantic
coverage failed on `s03`; the localized text repair produced the correct
source-bound comparison and was then rejected by existing derived/scope
validation. The report subsequently dead-lettered on an assembled-artifact
`evidence_ids: null` schema mismatch; the retained records do not establish
whether the provider or a later transformation introduced the null. Seven
structured-output recovery calls were recorded overall, without an established
attribution to this mismatch. No final readiness or HTML pass is claimed. The prior 48-claim
diagnostic breakdown is unavailable because raw provider responses were not
retained; no categories are inferred. The wider replay stopped as required,
so Capgemini was not rerun. Implementation is **PASS**, live acceptance is
**PARTIAL/NO-GO**, E18 remains **Active/PARTIAL**, Step 2 remains
**PARTIAL/NO-GO**, and Step 3 remains **unstarted/not ready**. Full metrics and
artifact paths are in the [Step 2 quality report](docs/quality/verified-claims-step2-visual-shadow-20261018.md).

**Evidence update — 2026-11-13 (scoped projection correction):** Commit
`f66e68ad` prevents unrelated transient abstention statuses from overwriting
the canonical atomic repair projection. Focused regressions and 291 affected
tests passed; hosted CI, coverage, mutation partitions and release evidence
passed. A fresh isolated Activate run admitted 10/10 verified facts. Its
first-pass review failed on an omitted population distinction; a source-checked
text-only repair passed projection, scope and grounding but was rolled back
after independent review found weak analysis in other unchanged insights.
Two further candidates were rolled back for an incomplete grounding verdict
and an essential-coverage violation. The run ended `validation_failed` after
568 calls, `$0.546875`, and 4,292.331 seconds, with no readiness or publication.
Commit `90410c20` exposes the existing grounding violation vocabulary to the
primary and recovery calls; whether it improves live recovery remains to be
measured. E18 remains **Active/PARTIAL**, Step 2 **PARTIAL/NO-GO**.

The isolated Capgemini non-regression replay at `f66e68ad` admitted all 10
facts but failed after two rolled-back candidates and a safe-removal attempt
without an eligible replacement. The first candidate had grounding and
editorial-response contract failures; the second still had an unresolved
editorial obligation-support response. It used 248 calls, `$0.576648`, and
2,837.701 seconds versus the earlier accepted run's 136 calls, `$0.258157`,
and 1,484.984 seconds. This is an observed regression, not an attribution to a
specific code change. The run records 49 unresolved retained factual claims;
it also exposes an obligation requiring a verified-fact ID absent from the
reviewable insight. Similar text alone does not justify rebinding it. Hosted CI
at `2401088f` passed; the subsequent grounding
schema/prompt clarification needs fresh live evidence. The five-report gate
remains blocked by the failed targeted cases.

The fresh Activate replay at `90410c20` admitted 8/10 evaluated facts and
quarantined two as unresolved. It produced five draft insights but failed
independent editorial review on an unbound `verified-fact:01c` required by an
essential obligation; no repair or readiness pass followed. It used 503 calls,
`$0.369917`, and 3,583.882 seconds. The five draft insight texts were checked
against their cited PDF pages, but no accepted HTML was available for a full
public-output review. This run does not prove the grounding clarification
improves live recovery. Details and limitations are in the Step 2 report.
