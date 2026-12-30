# Autonomy, acquisition, processing, and reliability

Canonical owner IDs: A8, A15, A17, A18, A19, A20, A21. This document contains **Active outcome specifications and their retained technical proposal slices**. Status belongs to [CONSOLIDATED_TODO.md](../../CONSOLIDATED_TODO.md), not to individual proposal sections. The complete source texts are preserved unchanged in the [historical backlog](archive/CONSOLIDATED_TODO-20261011-preconsolidation.md) and [historical proposal catalogue](archive/10improvements-20261011-preconsolidation.md).

Before implementing a slice, verify its historic diagnosis at current HEAD; use its **Luna implementation prompt** together with the full evidence and criteria immediately above it. Proposed thresholds are acceptance targets, not current results. Closed parent milestones are not reopened by a proposal's historical wording.

## Staged process acceptance scorecard

This is the single scorecard for the active staged acceptance objective, not a second implementation backlog. A21 and the relevant evidence, editorial and publication owners remain the implementation authorities. The stages are Capgemini; Capgemini plus Activate; then the frozen five (Capgemini, Activate, KPMG, Reuters Institute and Adjust). Every applicable criterion requires an independent Luna High score of at least 9/10, zero material factual errors, no unresolved material deficiencies and passing deterministic checks. Do not average scores or treat an unexamined criterion as passing. Freeze the producer SHA, effective configuration, source hashes, artifacts and rubric per stage; revalidate affected accepted outputs when a change invalidates them. Two independent assessments and source adjudication of consequential disagreements are mandatory for five-report acceptance. Formal integration remains separate.

| Boundary | Inputs → outputs and essential criteria | Stage | Status | Evidence / next action |
| --- | --- | --- | --- | --- |
| SG1 Source preparation | Original PDF and source observation → source identity, title, physical-page text, navigation/DocMap, methodology and accessible page visuals. Assess identity/title, parsing completeness, physical mapping, structure/navigation, methodology accessibility and visual accessibility. | 5 | IN PROGRESS | The first five-report expansion exposed source-reading, text-extraction and methods/navigation defects; fixes and all affected reports require revalidation before two independent five-report assessments. |
| SG2 Evidence discovery | Accepted SG1 outputs → source-bound candidate findings. Assess material coverage, relevance, representativeness, specificity/traceability, distinctiveness and qualifications. | 1 | NOT STARTED | Await SG1 five-report acceptance. |
| SG3 Factual authority | Accepted SG1–SG2 outputs → independently visually verified facts and provenance. Assess numerical accuracy, metric/category and directional associations, context/methodology, traceability, recall and semantic materiality. | 1 | NOT STARTED | Await SG2 five-report acceptance. |
| SG4 Editorial generation | Frozen accepted verified facts → complete editorial artifacts. Assess fidelity, analytical depth, relevance, actionability, distinctiveness, clarity, coverage and premium quality. | 1 | NOT STARTED | Await SG3 five-report acceptance. |
| SG5 Validation and repair | Frozen valid and corrupted editorial artifacts with canonical facts → independent verdicts and bounded repairs. Assess detection, valid-content acceptance, materiality, consistency, repair, preservation and convergence. | 1 | NOT STARTED | Await SG4 five-report acceptance. |
| SG6 Rendering and publication | Accepted article packages → HTML and immutable publication package. Assess reader experience, visual presentation, hierarchy, metadata, surface consistency and publication safety. | 1 | NOT STARTED | Await SG5 five-report acceptance. |
| SG7 Integration and efficiency | Accepted adjacent boundaries → isolated end-to-end runs. Assess factual/editorial quality, consistency, generalization, autonomy, safety and sustainable cost/time. | 1 | NOT STARTED | Await SG6 five-report acceptance, then run the separately required 15-run benchmark. |

### SG1 frozen assessment rubric v1

**SG1 five-report expansion, further investigation:** On producer `3df325e0`,
independent Luna High full-source reviews of KPMG, Reuters and Adjust remained
below the frozen threshold in at least one criterion; none is accepted. Reuters
physical page 47 exposed a verified printed label derived from text subsequently
covered by an opaque back-cover fill. The v8 page-reconciliation correction
leaves that label unresolved while retaining 44 verified interior labels; 47
focused reconciliation tests passed. A KPMG physical-page-25 probe retained
the nine visible category/value mappings and disclosed that their printed
segments do not sum to 100% and the base is unspecified (request
`resp_0e89f4270472a641006b3037bf670887d2bf2a80fe8584b0a2`); it is not a
full-report acceptance. An Adjust retained-source methodology replay removed
an unsupported printed label. Subsequent original-page inspection confirmed that
the physical page 41 attribution for the time period was supported; some later
methods entries instead lack an explicit physical-page locator. The revised
reconciliation prompt needs a fresh source-compatible replay. Changing the visual-reading prompt invalidates
prior visual manifests by design, so fresh source-stage outputs and independent
assessments are required. No Astra or Sol calls were made.

**SG1 affected-report revalidation:** Producer `553d9ceb` generated new source
checkpoints for KPMG (42 pages), Reuters (47) and Adjust (41). Two independent
Luna High reviews of Reuters scored all six criteria 9 (requests
`resp_0d03eca40ce2b674006b3039ebf1ec87d2884c19de87c2278e` and
`resp_08c2d24f5c915325006b3039ebd07c87d28dbca6889f71b714`), but these are
not five-report acceptance. Both KPMG reviews scored visual accessibility 8:
its page-4 corporate-sector profile totals 117% without explaining overlap.
A targeted revised-reader probe recorded that unresolved total and preserved
the individual values (request `resp_0454e2459fb317ef006b303aabd18087d2b0b13f91bc2d31b5`);
the complete source stage and reviews must be repeated. Adjust reviewers scored
identity 8 because publisher fields are empty. They also disagreed about page 30:
inspection of the original physical page shows no visible page number, so its
inferred status and exclusion from verified printed labels are appropriate.
The About Adjust page does explicitly state the January 2024–January 2026 data
period. These source adjudications do not convert the independent scores to pass.
An isolated replay of the existing cover-image identity resolver with the
revised prompt returned the full title `Mobile app trends: 2026 edition`, its
separate edition, and publisher candidate `Adjust` in 5.387 seconds. This is
not verification that the publisher candidate is safe to promote into publisher
fields; the publisher-role handoff and source support still need investigation.

**SG1 source-contract adjudication:** With producer `94cf7ebd`, two KPMG
reviews both scored visual accessibility 9; methodology was scored 8 and 9.
An independent full-source adjudication (request
`resp_005c0426205c0fb5006b31af55989887d2aeb23973efe7f9b6`) distinguished
chart caveats already accessible in visual readings from the material absence
of a methodology-page survey-design limitation. A retained-source methods
experiment now explicitly scopes missing sampling, recruitment, survey mode,
weighting, response-rate, questionnaire and country-allocation details to
physical page 4; it does not assert those omissions across the whole report.
This experiment is not a pinned acceptance run. The two initial Adjust reviews
incorrectly treated `pages` as physical locators; the schema defines it as
printed labels and physical page 30 has no visible number. Two subsequent
independent assessments supplied with the actual schema scored all six
criteria 9 (requests `resp_0543bcb1ebacb052006b31af30dcdc87d2b8eb08b2bd803650`
and `resp_0018133ad97a28d7006b31af2fe61c87d2ad0a9e79f6ad6b39`). The initial
scores remain part of the record; wider five-report acceptance is still pending.

**SG1 source-reading reliability correction:** The `b8453df0` KPMG reviews
found that the provisional physical-page-25 reading misreported a visible 2%
as 3%, producing a 95% rather than 94% subtotal. A separate Luna High review of
the retained full page corrected both values while leaving the other items
unchanged (request `resp_01f24431c10a3c8d006b343ee0383887d2af735cee80d1c1e9`);
two correct controls on pages 4 and 20 were unchanged. The new bounded source
review uses the original page and source-bound files, applies only exact indexed
replacements, rejects malformed or unresolved results, and retains review
identity and content hashes. Prior unreviewed manifests are incompatible. The
three production-boundary probes used 59,653 input and 1,921 output tokens,
estimated $0.006926, and 14.23–15.467 seconds each; no Astra or Sol calls were
made. These probes are not a full-report acceptance. The prompt-fixture baseline
was regenerated using the repository builder for the new namespace: total
fixtures 59→60, total tokens 134,238→135,985, estimated cost $0.029255→$0.029582;
validation-family tokens 19,322→20,428 and estimated cost $0.003302→$0.003565.
Thresholds are unchanged. Broader source-stage replay and independent review
remain required before acceptance.

Use the original PDF as authority. An independent evaluator receives the actual source-preparation outputs and page images or source excerpts necessary to assess each claim; it must cite physical pages and artifact fields, list deficiencies and their materiality, and return a separate integer score and PASS/FAIL/UNRESOLVED for each criterion. Missing source or artifact evidence is UNRESOLVED, never a score-based pass. A 9 means production-quality with only immaterial imperfections; 10 means no meaningful improvement is needed; 8 or lower fails. Scores cannot override integrity or deterministic failures. Evaluate title text against the cover, not extraction order; preserve publisher, edition and source identity. Judge parsing across the complete source, including text-bearing and image-heavy pages, without requiring verbatim reading-order reproduction when meaning is unaffected. Verify that navigation and methodology resolve to the correct physical pages, distinguish printed from physical numbering, and preserve material study scope and limitations. Verify that full source pages and relevant figures are accessible for later visual inspection; do not infer factual support from navigation headings or page coincidence. A material misbinding, missing critical method, inaccessible source page or unqualified omission precludes 9 for its affected criterion.

Calibration precedes acceptance: use an independently checked positive example, a harmless paraphrase or equivalent labeling, and deliberately corrupted title, physical page and methodology controls, all tied to the same original source. The evaluator must reject material corruptions and accept the harmless variation; record outcomes before scoring the unchanged baseline. An assessor must not score its own generated output. Retain evaluation metadata, source/artifact hashes, criterion-level evidence, tokens/cost and duration using approved audit mechanisms; never put raw source or model responses in standard logs. No scores are assigned from historical automated pass results.

**SG1 Stage A baseline, not accepted:** Capgemini source SHA-256 `612f362e1bff3c307e4db4aed38414f7b3ac85dd5cba4742ef78625cd225ef3e`, 82 physical pages; retained producer `261b6e50061413f7001ba363ac3f0fa8e62241f6`, run `C:\v91\fr-f6y1rido\members\r0\ia-9tus1buh`, isolated run-config SHA-256 `20ba194f839e6858056bd8c2035d619ef77582e3241dc43fa8a6e6aa5170d7f9`. Source-prepared checkpoint SHA-256 `4219dd8a5c1f967a7b99e3a468c091ed14a72f3fd4625ed3511e8d637a573c24`; DocMap SHA-256 `cca3ab2df0552151fbca9bc45eb5d14ee8ad3d5d004b1a5d6f82cdfcdbb3ab97`; methodology artifact SHA-256 `377106dc42364b0bb11a3c237c725bf052b5f08af187438db5d5a4c064c3d1d4`. Initial source inspection found the methodology artifact says the number of interviews was unspecified although physical page 64 says more than ten; the DocMap also has an empty About section despite page 82. Determine materiality and other omissions independently; no criterion scores or acceptance are asserted yet. Next: calibrate Luna High using source-backed controls, evaluate all six criteria, and investigate confirmed root causes. Existing unrelated ZIP and repair-prompt changes are excluded from this boundary.

**SG1 Stage A assessment — 2026-12-20, FAIL:** Rubric frozen at `96071ab65eded51c879a38e5b7768a7a18cd22e0`. An independent Luna High calibration correctly classified seven source-backed controls: four valid/paraphrased statements and three corruptions of title, sample count or physical page. Calibration used 2,764 input / 570 output tokens, estimated $0.000561, 7.797 seconds. The production PDF service extracted 82/82 text-bearing pages in physical order; all 82 rendered in a mechanical accessibility check (4.005 seconds), and 50 PDF/source-identity tests passed. The first independent baseline response exhausted its 8,192-token output budget and yielded no score. A bounded recovery returned a complete six-criterion assessment: identity/title **8**, parsing **8**, physical mapping **8**, structure/navigation **8**, methodology **8**, visual accessibility **8**; all fail the 9/10 threshold. The two baseline calls used 154,024 input / 20,202 output tokens and estimated $0.025503; the valid assessment took 60.162 seconds. The assessor cited the incorrect cover candidate, multi-column text order, DocMap end-matter mapping, the missing interview-count and online-mode facts on physical page 64, and flattened chart relationships. Original-page inspection confirms the methodology omission, page-72 authors and page-82 About mapping; the page-4 text extraction also follows a different column order from the original visual. The assessor's treatment of page 6, which is an executive-summary recommendations continuation, and its demand for structured chart transcription under the accessibility criterion require source-based adjudication; these disagreements do not turn any failure into a pass. Seven page images were visually supplied, so visual completeness beyond those pages remains unproven.

**SG1 root-cause probe:** The retained methods request contained nonempty shared DocMap retrieval excerpts but did not contain the source's interview count. The current generator disables further retrieval for methods whenever those shared excerpts exist. The original source physical page 64 was already accessible through page-bound extraction. A one-call Luna Medium retained-input probe adding that actual page recovered both the online mode and more-than-ten interview description (11,900 input / 349 output tokens, estimated $0.001365, 5.514 seconds); this is a component experiment, not a production fix or acceptance. The existing DocMap scope selector can semantically select methodology navigation targets; page hints are not factual authority. Next: reuse source-bound page retrieval and the existing selector where justified, test absent/incorrect navigation and cache identity, and rerun the affected SG1 boundary. Preserve the unrelated repair-prompt work and ZIP.

**SG1 methodology correction in verification:** A dedicated-source-search probe recovered the interview count and online mode but omitted earlier survey-wave sample details that the prior methods output had retained. A second probe explicitly requested documented survey waves and preserved their dates and sizes as well (12,721 input / 489 output tokens, one file-search call, estimated $0.004017, 7.011 seconds). The existing methods generation call now uses its own source search instead of treating nonempty DocMap excerpts as complete; scope and limitations retain their existing shared-retrieval route. The methods prompt asks for explicitly stated comparison-wave dates and sample sizes without conflating populations. No extra model stage was added. Sequential and parallel boundary tests reproduce the original missing-context problem, verify the methods route and reject reuse of the prior shared-context cache identity. The affected suite passed 137 tests, Ruff and mypy passed, and the prompt-fixture gate passed with the unrelated pre-existing repair-prompt edit present. These tests and component probes do not establish SG1 acceptance: run the production methods boundary on the pinned source and independently reassess it, then address the remaining source-preparation failures before Stage B.

**SG1 production boundary and independent method review — FAIL:** On producer `bf2b18a95b10479f352e8b460147ff879992910a`, the real DocMap→methods boundary ran against the retained source-bound vector store, with the baseline configuration and isolated output, cache and ledger paths, selecting only the DocMap and methods families. It recovered the online 2025 survey, expert interview count and all four survey-wave dates and sample sizes; these facts were checked against original physical page 64. Two Luna calls used 62,285 input / 8,241 output tokens and seven file-search calls, estimated $0.027849, over 54.390 seconds. Independent Luna High review against original physical pages 64–69 scored the methods artifact **6/10, FAIL** (5,403 input / 2,896 output tokens, estimated $0.001988, 18.544 seconds; request `resp_06ab90ed4fe7b497006b279eb7501c87d2b7d56e8583090a6f`). It identified missing physical-page traceability, geographic regions, the interviewees' personal-view attribution caveat, and access to sample-profile detail. The geography and attribution caveat are visibly present on page 64. The generated DocMap's methodology range also incorrectly extends through pages 70–73, so its navigation hints cannot establish page-level factual support. This component review did not evaluate the whole stage or supersede the baseline's other five criterion scores. Confirm page attribution against original pages and correct the earliest responsible handoff without inventing citations; then rerun the affected boundary. No further stage is accepted.

**SG1 source-page handoff investigation:** A bounded Luna Medium experiment supplied actual page-labelled text from physical pages 64–69 and recovered the regional scope, interview attribution caveat, survey waves and profile categories with page references; it expressly declined to bind chart percentages from flattened text. It used 1,810 input / 1,398 output tokens, estimated $0.000880, and took 9.840 seconds. The pages were manually selected for this probe, so this is not evidence that production can locate them safely or that their generated citations are validated. Production already builds physical-page source spans, but currently passes them to findings rather than methods; existing semantic DocMap selection can suggest locations, while the incorrect 70–73 range demonstrates why hints cannot be treated as evidence. Next investigate a source-bound, cache-compatible handoff and validate citations and incomplete or wrong navigation through the real boundary before acceptance. A separate downstream inspection found that the render methodology adapter only reads object `description`/`name` and ignores string entries permitted by the methods contract; this SG6 issue remains unverified in a live render and must not be mistaken for an SG1 fix.

**SG1 broader navigation probe:** Supplying the actual overbroad DocMap range, physical pages 64–73, recovered the major methodology and caveat, but the model transcribed a page-66 income category as `$149,000+`; the original page says `$149,999+`. Thus page-labelled text alone does not ensure factual correctness and this output must not be promoted. This call used 4,454 input / 1,376 output tokens, estimated $0.001133, and took 10.224 seconds. A separate exploratory call requested chart-type and page references instead of transcribing chart categories; it returned the survey scope, expert caveat and page-specific profile-chart locations in existing `description` objects (4,486 input / 1,122 output tokens, estimated $0.001010, 10.476 seconds). These manually bounded probes do not validate production selection, physical-page citations, incomplete navigation or overall methodology coverage; the latter output has not undergone independent acceptance review. Preserve visual inspection for chart values, and do not ship the experimental prompts or claim the stage passed on their basis.

**SG1 exploratory review:** Independent Luna High review of the page-referenced experimental output gave **8/10** while returning a contradictory `PASS` label; the frozen minimum of 9 makes this a **FAIL** regardless of the label. It confirmed the core scope, caveats and chart-page references against pages 64–69 but called missing sample composition a meaningful limitation. It requested chart values, which cannot safely be recovered from flattened text alone, as the incorrect income bound above demonstrates. Review used 5,604 input / 3,066 output tokens, estimated $0.002093, and 18.338 seconds (request `resp_05d1ad4fae3bb884006b27a027cad487d2aa19ac9c99df269c`). Whether chart-page pointers satisfy the frozen methodology-accessibility criterion requires source-based adjudication; no rubric change or retrospective acceptance is authorized. This remains a manually bounded component experiment, not a production boundary run. Hosted CI for `bf2b18a95b10479f352e8b460147ff879992910a` passed tests, both mutation partitions and release evidence.

**SG1 selector probe:** The existing semantic selector, run on the newly generated DocMap, selected the `research-methodology` section and its overbroad 64–73 range (one Luna call, 720 input / 20 output tokens, estimated $0.000082, 2.158 seconds). This confirms a useful navigation hint for this input only. DocMap page values are printed-page references; they cannot generally be equated to physical PDF pages. Existing findings retrieval has a printed-to-physical reconciliation path, but its bounded, ranked page selection serves findings and does not establish complete methodology coverage. The next implementation must use source-bound physical reconciliation, preserve independent retrieval when hints are missing or wrong, and verify any resulting factual claims; directly copying these page numbers would be unsafe.

**SG1 methodology qualifier correction:** A retained-store file-search probe requesting explicit study scope and attribution caveats recovered the previously omitted information without transcribing chart values (30,456 input / 1,751 output tokens, three searches, estimated $0.011421, 17.912 seconds). The existing methods prompt now requests stated geography, material limitations and attribution qualifications, and identifies profile charts by printed page without inferring chart values or physical page numbers. In a fresh isolated real DocMap→methods component run against the same source-bound store and base configuration, the actual artifact retained the survey scope, country list, interview caveat, separate survey waves and profile-chart printed-page references. Two Luna calls used 56,668 input / 8,573 output tokens, six searches and estimated $0.024954, over 51.645 seconds. The production prompt file SHA-256 was `1242db78adb58b7b2f062ae47ddffacf288aabb7beab3c2de733b23bda7b71b2`; its base was `8e1ba4370727e31a948c99d5e5b3ba01aab0c579`. Separately, the existing PDF page-reconciliation service verified visible labels 64–69 against the corresponding physical pages for the original source in 1.715 seconds. An independent Luna High review supplied with that reconciliation and the original page images scored this component **10/10** with no material deficiencies (5,716 input / 1,897 output tokens, estimated $0.001520, 13.016 seconds; request `resp_03e3c5336f2697a1006b27a17dcc9087d2bf671e5ae6dee305`). This is not Stage A acceptance: reconciliation was performed separately, the full boundary remains to be rerun and scored on a pinned revision, and the other five baseline criteria remain unresolved. The focused evidence-pack, selector and prompt suite passed 191 tests; the unchanged prompt-fixture gate passed with the unrelated pre-existing repair-prompt edit present. The correction does not introduce another model stage.

**SG1 DocMap retrieval and range diagnosis:** A file-search diagnostic returned 100 excerpts and contained the exact strings `Research methodology`, `References` and `Meet the experts`, but not `About Capgemini` or `Why partner with Capgemini`; exact string presence alone does not establish a page binding. A separate bounded source-page context experiment produced 17 navigation sections, including methodology `64–69`, references `70–71`, authors `72–75`, and previously missing end matter, while leaving the unnumbered About page unresolved. Providing physical page locators without verified printed-label mappings produced the same ranges in a second experiment; neither experiment exercised the production DocMap prompt or established safe generalization. The diagnostic used 46,015 input / 12,626 output tokens, five searches, estimated $0.023415, 70.263 seconds. The two context experiments respectively used 34,894 / 12,687 tokens, one search, $0.012333, 61.511 seconds, and 33,840 / 11,983 tokens, one search, $0.011876, 55.985 seconds. All used Luna High. Importantly, these model outputs represented ranges as strings; the production DocMap normalizer previously discarded those ranges before schema validation. DocMap normalization now expands only explicit bounded numeric printed-page ranges, leaves invalid or oversized ranges out, does not alter findings or quote evidence bindings, and uses a new DocMap materialization version. Provider-free replay of the retained experiment now preserves the methodology, references and author ranges; the About label remains empty. The focused regression reproduced the original failure, and 166 evidence-pack, source-evidence and page-reconciliation tests plus Ruff and mypy passed. This normalization fix does not supply the experimental page context to production, verify section semantics or establish Stage A acceptance; the source-bound handoff still needs implementation and real-boundary evaluation.

**SG1 source-bound navigation handoff — component evidence:** The existing DocMap call now receives bounded original-page text as navigation context when it can reconcile the original PDF against the run's source MD5. Source-reconciled printed labels and physical page indexes remain distinct, and the optional additive `physical_pages` section field is a navigation hint, never factual evidence. Model-supplied printed labels absent from the source reconciliation and physical indexes absent from the supplied source pages are removed; removals are logged by count. The new input participates in materialization cache identity. Original-source mismatches fail before provider access; OCR-replacement text retains the existing retrieval route until its physical correspondence is independently established. A shifted-number control correctly returned printed labels 1 and 2 for physical pages 2 and 3, and no printed label for the unnumbered physical page 4 (775 input / 3,530 output tokens, estimated $0.001842, 26.067 seconds). In an isolated real component run with the Capgemini original PDF and retained source-bound store, the model initially copied physical 82 into printed `pages`; source reconciliation removed that unsupported label. After adding the separate physical locator, a second real component run located About Capgemini at physical 82 with no printed label, methodology at 64–69, references at 70–71 and authors at 72–75. It used two Luna calls, 36,861 input / 8,741 output tokens, one search, estimated $0.010557 and 49.388 seconds. An independent Luna High review supplied with 32 original-page images scored page mapping, navigation and methodology at 9 each (33,303 input / 6,537 output tokens, $0.006599, 33.943 seconds; request `resp_028936ecf0c5a59e006b280a6f02f087d2b946992f0a05d78a`). The reviewer explicitly lacked images for intermediate pages yet treated the first two criteria as passes; under the frozen missing-evidence rule they remain **UNRESOLVED** for full Stage A acceptance. It also noted an omitted profile-chart reference and an unstated formal study-design label; the methods prompt now prohibits assigning an unstated label. These component outputs preceded that last prompt change and were produced from an uncommitted candidate, so final acceptance requires a fresh pinned boundary run and complete-source review. Focused source/evidence/prompt/schema tests passed 285 cases; the sequential, parallel and OCR routing suite passed 23 cases using a short Windows temp root; Ruff, mypy and the unchanged prompt-fixture gate passed. No stage is accepted yet.

**SG1 pinned full-source review — 2026-12-20, FAIL:** Producer `9bd977596c07d7249afa9c3f80023168a1b56b3c`, original Capgemini PDF SHA-256 `612f362e1bff3c307e4db4aed38414f7b3ac85dd5cba4742ef78625cd225ef3e`, retained source-prepared checkpoint SHA-256 `4219dd8a5c1f967a7b99e3a468c091ed14a72f3fd4625ed3511e8d637a573c24`, and base configuration SHA-256 `20ba194f839e6858056bd8c2035d619ef77582e3241dc43fa8a6e6aa5170d7f9`. The source-preparation implementation and its prompts did not change between the checkpoint producer `261b6e50061413f7001ba363ac3f0fa8e62241f6` and the pinned revision; the current canonical PDF service re-extracted all 82 pages. Fresh isolated DocMap→methods generation used two Luna calls, 39,246 input / 8,737 output tokens, one file search, estimated $0.010793, and 47.399 seconds; no application-level output cache was reused. The independently assessed source boundary included all 82 original full-page images, extracted pages, source identity/title, current DocMap, methods and source-page reconciliation. Luna High scored identity/title **9**, parsing completeness **8**, physical mapping **9**, structure/navigation **9**, methodology accessibility **9**, visual accessibility **9**. The report therefore **fails Stage A**: flattened chart extraction on physical pages 17, 19, 32 and 38 loses material label/value/series relationships. The review used 90,748 input / 6,603 output tokens, estimated $0.012376, 38.685 seconds (request `resp_09e72eabd7f81828006b280c77ce9887d2b631dbf621b7dad0`). Its optional suggestions include a populated source publisher and a more complete profile-chart inventory; neither is an established material error. Stage B remains blocked by the parsing failure.

**SG1 chart root-cause probes:** With page gating disabled, the canonical candidate extractor produced 83 candidates on 55 pages in 17.046 seconds but missed physical pages 17 and 32 while finding 19 and 38. Isolated per-page diagnostics show zero raw candidate rectangles on both missed pages, before ranking or page gating. The caption/drawing collector requires horizontal overlap with a narrow caption even though the bars are shifted to its right; on page 17, 20 drawing rectangles fell in the caption's vertical band and none met that overlap test. A four-page experiment used separate Luna High full-page transcription and independent visual review calls: pages 19, 32 and 38 were reviewed as source-grounded, while page 17 correctly retained eight unresolved series/value associations. The original page visibly uses two purple bar colors that do not match the corresponding legend swatches; those bindings must not be invented. The eight calls used 18,548 input / 14,203 output tokens, estimated $0.008956. These are exploratory independent-model assessments, not retained production transcripts or full-report parsing acceptance; the generated transcriptions were not retained for a separate row-by-row human audit. A complete source-aware chart inventory and safe transcription/handoff are still required; do not assume the existing candidate detector has adequate recall.

**SG1 visual-inventory feasibility:** A Luna High full-page inventory control classified all 15 independently selected positive and negative pages correctly, including the four parsing failures and the omitted methodology-profile charts (11,381 input / 966 output tokens, estimated $0.001621, 7.203 seconds). Two separate seven-batch inventories then examined all 82 original pages and independently returned the same 29 chart/table pages, with no unresolved page classifications. They used 105,642 input / 12,080 output tokens in 14 calls, estimated $0.016606, with wall times 12.706 and 11.961 seconds. The existing ungated candidate extractor missed 14 of those 29 pages; manual full-page inspection confirmed examples on pages 9, 15, 25 and 31 as well as 17 and 32. The agreement is preliminary single-report evidence, not proof of generalized recall. Page 17 also illustrates source-level ambiguity: the preceding narrative discusses the same chart, while the chart's purple bars do not match two legend swatches; potential narrative/chart inconsistencies require source-based semantic review, not positional guessing. No chart inventory or exploratory transcription has been promoted into production authority. Hosted CI for `9bd977596c07d7249afa9c3f80023168a1b56b3c` passed tests, both mutation partitions and release evidence.

**SG1 source-reading reuse investigation:** The existing `report_vs/validate/visual_source_reading` prompt and `source_reading_matches_binding` contract were exercised against all 29 chart pages found by the two source inventories, using original full-page images and a separate Luna High visual review for each reading. Under the original prompt, 28 readings were independently scored at least 9 with no identified material errors; physical page 41 scored 8 because it incorrectly treated the people satisfying a percentage statement as the respondent base. The 58 calls used 145,223 input / 54,367 output tokens and estimated $0.041710; this was a development experiment, not production source-stage output. The existing reader faithfully preserved the missing/mismatched legend uncertainty on pages 17 and 32 without inventing series. A targeted clarification distinguishing the measured numerator from the respondent base was independently reviewed on page 41 at 10/10; the final consolidated prompt also passed that case and four affected qualitative, chart-ambiguity and survey-wave controls (pages 13, 17, 32 and 64). A broader same-prompt rerun is still required; none of these readings has been promoted into verified facts. The unchanged prompt-fixture gate in the current dirty worktree was 20 estimated tokens over its total threshold, with the separately retained uncommitted repair-prompt edit adding approximately 56–57 estimated tokens; the clean committed revision must be checked by hosted CI. Do not remove the unrelated edit or relax thresholds.

**SG1 source-reading count correction:** A further independent review of 24 chart-page readings under the denominator clarification found 23 passes and one failure: physical page 67 lists all six education categories correctly but incorrectly asserts there are five. Original-page inspection confirms the contradiction. The source-reading prompt now prohibits adding an aggregate count or total not explicitly shown. With that clarification, a fresh page-67 reading and separate review scored 10 with no material errors or omissions; separate fresh readings and reviews for pages 13, 17, 32, 41 and 64 scored 10, 9, 10, 10 and 10 respectively. The chart legend ambiguities on pages 17 and 32, and absent bars on page 67, remain explicitly unresolved at the source, not invented facts. The six corrected-page experiments used 12 Luna High calls; individual request IDs, timings and cost ledgers are retained with the restricted development artifacts. Focused visual-generator, source-context, binding and prompt tests passed (88 tests). The unchanged fixture gate on the dirty worktree measured 133,696 versus 131,684 baseline tokens (+1.53%) and failed; the unrelated repair-prompt edit remains present and the clean committed revision requires hosted verification. Ruff also reported an import-order issue in the unchanged `tests/test_verified_claims_visual_authority_page_binding.py`. These results have different prompt identities from the earlier 23 passes and cannot be combined as a formal 29-page acceptance. Source-stage production integration and a fresh pinned boundary review remain required; SG1 Stage A remains **FAIL**.

**SG1 same-prompt visual reading sweep:** Using the corrected prompt at `99a40bc22bf10f989fe88644ef4c899f758085d2`, fresh individual readings and separate Luna High image reviews of the remaining 23 chart pages all returned scores of at least 9 and no identified material errors or omissions. Together with the six corrected-prompt controls above, this gives 29/29 passing *development reviews* of the 29 inventoried original pages; it is not acceptance of the full source boundary or a production-integrated output. Across these 58 reading and review calls, the retained ledgers record 145,912 input / 48,997 output tokens and estimated $0.039086; the 23-page portion took 82.753 seconds at four concurrent workers. Seven reviews identified source-level uncertainties, which must remain visible rather than being resolved by unsupported inference. The current source stage has a narrowly scoped two-panel chart-label path, while the existing visual source reader is used later during claim verification. A source-bound, cache-compatible full-page handoff is still required, followed by a fresh integrated full-source review and deterministic checks; prior incompatible checkpoint outputs must not be presented as that implementation.

**SG1 supplement feasibility review:** A separate full-source Luna High review supplied all 82 original images, the pinned production source artifacts and the 29 development-only readings. It judged that the readings substantially address the observed chart relationship gap, while correctly keeping production parsing at **8/10 FAIL** because those readings are not production output; it also retained the source's ambiguous legend and absent-value cases. Its other criterion scores were 9, 10, 10, 9 and 10 for identity/title, physical mapping, navigation, methodology and visual accessibility respectively, but this mixed-input feasibility probe is not a formal acceptance assessment. The call used 105,569 input / 8,499 output tokens, estimated $0.014806 and 42.299 seconds (request `resp_0ea56220b5976e3e006b285130852887d28dfb46f739c1bcd6`). The production integration must mark visual readings as model-derived, preserve source and page/image identity, and retain independent claim verification; the existing source evidence route already distinguishes model-derived visual spans from verbatim PDF text. **Stage A remains FAIL.**

**SG1 source-reading boundary, partial implementation:** A versioned generator boundary now reuses the existing visual reader, checks the original PDF SHA-256 before rendering, maps one-based physical pages to full-page images, records their SHA-256 digests and prompt/execution identity, and returns provisional readings without caching unvalidated model output. Missing source identity, a mismatched PDF, an empty or reused page render, missing image hashes and wrong-page model output fail closed. On the original Capgemini physical page 67 the boundary produced a source-bound reading in 10.713 seconds; a separate full-page Luna High review scored it **10/10**, with no material errors or omissions and no invented values for absent bars (reading request `resp_07ff52e13bbb8e77006b285332203887d290d93b360798b7e5`, review `resp_00b004d2a3dbcb92006b285357bb6087d29f4ba65f090f694f`). The two calls used 7,037 input / 2,472 output tokens and estimated $0.001940. Focused visual-reading, claim-generation and source-binding tests passed 59 cases; Ruff, mypy and the generated contract snapshot gate passed. This is a component proof only: the source preparation workflow does not yet invoke the boundary, and page inventory, checkpoint reuse and source-evidence handoff remain unfinished. **Stage A remains FAIL.**

**SG1 hosted-CI correction:** Runs for `99a40bc2` and `b373f0de` failed one default-suite test because it asserted the previous literal denominator instruction after the prompt was clarified. The `b373f0de` run had 9,644 passed, 29 skipped and one failed; both mutation partitions passed, while `release_evidence` failed its full-CI prerequisite. The test now checks the actual numerator/base distinction, source-established denominator, unspecified denominator and unsupported-count prohibition. The focused reading-contract and visual-generator suite passes 81 tests. Fresh hosted CI is required; the earlier failures are not reported as passes.

**SG1 source-page inventory, partial implementation:** A bounded Luna High inventory uses full, hash-bound original pages and retains a separate classification for every physical page; incomplete, duplicate, malformed and truncated responses fail closed, and `unresolved` pages must remain eligible for reading. A real 82-page Capgemini component probe returned all 31 pages in the earlier inclusive reference inventory, plus pages 57 and 59, which contain large numeric callouts rather than charts; it had no unresolved outcomes. Seven calls used 243,460 input / 2,384 output tokens, estimated $0.025537 and 23.316 seconds with four concurrent workers. This does not establish cross-report recall or production source-stage integration. The new prompt requires an additional fixture namespace. The unchanged fixture gate initially failed its namespace and aggregate checks; the official baseline builder was run on a temporary clean export of the current committed revision with only the intended inventory prompt, fixture, model policy and namespace registry changes overlaid, excluding the unrelated uncommitted repair prompt. Baseline coverage increased from 58 to 59 namespaces, total estimated tokens from 131,684 to 134,238, and estimated fixture cost from $0.066041 to $0.029255 using the existing current pricing configuration; historical prompt and pricing drift accounts for changes beyond the new 598-token inventory fixture. The builder also refreshed existing changed namespaces: editorial coverage challenge, editorial theme coverage, insight analysis, candidate visual discovery, category-fit repair, DocMap and its scope selector, methods, grounding, public editorial quality, visual correction, visual verification, visual comparison and visual reading. No thresholds, fixtures for existing namespaces, pricing inputs or instructions were relaxed. The unchanged fixture gate passes both the clean export and current worktree. Independent full-boundary acceptance, production orchestration and cache-compatible handoff are still required; **Stage A remains FAIL**.

**SG1 coordinated visual preparation, component evidence:** The source coordinator inventories all physical pages in bounded batches, reads every chart or unresolved page, checks source/page binding and requires the reading image digest to match its inventory. Work is scheduled in bounded groups so a permanent failure does not start all remaining calls. An uncommitted component probe on the original Capgemini PDF produced seven inventory batches and 37 readings, retaining all 31 pages from the prior inclusive reference plus six additional pages, in 78.250 seconds. Its 44 Luna calls used 371,887 input / 48,618 output tokens and estimated $0.061501. Separate Luna reviews of the 37 readings all returned at least 9 and no identified material chart errors or omissions; these 37 calls used 133,739 input / 21,721 output tokens, estimated $0.024237 and 37.268 seconds. These reviews focused on charts and tables and do not establish full prose accuracy or end-to-end acceptance. Prompt-aware checkpoint reuse, workflow invocation and downstream source-evidence handoff remain unfinished. Hosted CI for `e5d894a4` passed all jobs, including tests, both mutation partitions and release evidence; the newer inventory revision remains under CI. **Stage A remains FAIL.**

**SG1 source handoff integration, not yet accepted:** New verified source runs now prepare the source-bound visual manifest before writing the source checkpoint. Source and selection resumes structurally validate retained data, check the current prompt/model execution identities and verify original-PDF and rendered-image hashes before reuse; stale or missing visual data is rebuilt for the active processing run, without changing historical approval identity. A rebuilt resume checkpoint is updated so the next resume does not repeat the model calls. Discovery receives visual observations and their uncertainties as separately labeled, nonverbatim `source_pdf_visual` spans; independent visual claim verification remains necessary for factual authority. A provider-free workflow test covers fresh source checkpointing, cache reuse, changed-image rebuild and stale-prompt rebuild followed by reuse. A retained-artifact Capgemini handoff replay produced 82 native page spans and 37 provisional visual spans, with uncertainty retained on 14 pages; it did not run fresh source preparation or establish stage acceptance. Hosted CI for `79240675` passed all jobs, including tests, mutation and release evidence. A pinned fresh source-stage run and full independent assessment are still required; **Stage A remains FAIL**.

**SG1 fresh Capgemini source checkpoint:** Runtime revision `9a0f9d70223011930b7b049c75dc42d86375e2bb` processed the original PDF SHA-256 `612f362e1bff3c307e4db4aed38414f7b3ac85dd5cba4742ef78625cd225ef3e` to `C:\v94\out\.checkpoints\report_generation\sg1-capgemini-source-9a0f9d70\source_prepared.json` (checkpoint SHA-256 `e44b01e81b1755404ce8dd860fc203f6a091d265067efe17e95841e2a3e2f34e`) in 106.214 seconds. It made 43 Luna calls, using 367,359 input / 44,648 output tokens and estimated $0.059064. The manifest contains seven inventory batches and 35 readings, including all 31 pages in the prior inclusive visual inventory. A production source-evidence handoff replay checked source/image/prompt identities and produced 82 native page spans and 35 explicitly model-derived visual spans; 15 visual spans retain source uncertainty. Separate Luna High reviews of the 35 actual readings reported scores of 9 or 10 and no material chart/table errors or omissions (35 calls, 126,281 input / 19,188 output tokens, estimated $0.022222, 42.967 seconds). This is not a full source-boundary acceptance: current DocMap/methodology generation and the independent six-criterion full-source assessment are still outstanding. Hosted CI for `9a0f9d70` failed one test because its new manifest prerequisite was not supplied by an older provisional-handover fixture; 9,672 tests passed, 29 skipped and both mutation partitions passed, while release evidence failed its full-CI prerequisite. The test now constructs a real source-bound manifest using fake external boundaries and still checks the original provisional-handover failure; a separate test checks the new missing-manifest failure. **Stage A remains FAIL pending the complete assessment and green CI.**

**SG1 full-source assessment — 2026-12-25, FAIL:** Fresh DocMap and methods generation from the `9a0f9d70` source checkpoint produced 19 sections in 61.109 seconds, with two Luna calls, two file-search calls, 48,611 input / 13,606 output tokens and estimated $0.016664. All observed retrieved excerpts identified the previously verified original source file. DocMap SHA-256 `d2b3b469aa8293192dc51ecc4e950ac733948aa6927c2839ab1b7b0a703cbaca`; methods SHA-256 `d9d30c7928c1bb8bc40c23c8f95a8851024e887e6e8fb753a01d69a798759b4a`. An independent Luna High review with all 82 source images scored identity/title **9**, parsing **8**, physical mapping **9**, navigation **9**, methodology **9**, and visual accessibility **9** (325,597 input / 10,248 output tokens, estimated $0.037684, 54.471 seconds; request `resp_0ac08990c919b385006b2e9cf49d8887d299a4c7a2e9f07eff`). The material error is the DocMap's Figure 18 key point: it reports 45% overall, but original physical page 38 shows 35% overall and 45% for the Netherlands. The source-stage visual reading correctly preserved both labels and values. Root cause: DocMap navigation received flattened native text but excluded the separately retained visual reading. The producer now supplies source-bound, explicitly provisional full-page readings alongside native excerpts, omits conflicting or oversized readings rather than truncating them, and keeps independent visual verification as factual authority. The corresponding source context participates in DocMap cache identity. This correction still requires a fresh targeted DocMap replay and full assessment; **Stage A remains FAIL**. Hosted CI for test-and-evidence revision `0bbd63e2` passed all jobs, including tests, both mutation partitions and release evidence.

**SG1 targeted page-38 replay — FAIL:** On revision `cbe10421`, the exact retained source checkpoint supplied all 35 bound visual readings to the DocMap, including page 38's 35% overall and 45% Netherlands associations. A fresh DocMap call produced 35% overall, 66% India and 11% France, eliminating the value/category swap (40,442 input / 8,999 output tokens, estimated $0.008544, 36.222 seconds). However, it described the result as “social commerce purchases” rather than the share of consumers who reported having bought via social media. An independent page-38 Luna review found that measure ambiguity material and scored the key point **7/10 FAIL** (3,118 input / 2,023 output tokens, estimated $0.001323; request `resp_0229914c84340a96006b2e9f4d91ec87d2875266e50be5fd89`). The reviewer also listed omitted intermediate country values; that list alone does not establish a material omission in a concise DocMap, which cannot reproduce every chart row. The DocMap instruction now explicitly requires the measured population, outcome and denominator and distinguishes respondent shares from transaction shares. A new targeted replay is required before another full-boundary assessment. **Stage A remains FAIL.**

**SG1 targeted page-38 correction:** On revision `1f89ba7f`, a fresh DocMap replay over the same source checkpoint produced 35% of surveyed consumers overall, 66% in India and 11% in France. Independent Luna High review against original physical page 38 scored this key point **9/10 PASS**, noting mildly imprecise wording but no material error or omission (request `resp_033aa97b1307aec2006b2ea01a091c87d283880c5ed651cd51`). Generation used 40,484 input / 10,616 output tokens and estimated $0.009356; review used 3,096 input / 678 output tokens and estimated $0.000649. DocMap and methods were then freshly regenerated together from the same source checkpoint on the current implementation, with all observed file-search results bound to the previously verified original file (two calls, two file searches, 61,035 input / 12,843 output tokens, estimated $0.017525, 57.316 seconds). Their SHA-256 digests are `49ea2a0ca4614510465fde8450eb29a64e658413bb8529bb044c6884bbaf3615` and `558c90f2915ff4d626a6f7373d75cc3b3c079c6bf7877ab9bebc45019681ccc7` respectively. The page-38 targeted pass does not establish complete source-boundary acceptance; the full independent assessment remains required.

**SG1 full source assessment — FAIL:** Independent review of the regenerated `1f89ba7f` artifacts against all 82 original PDF pages scored methodology 8/10 and the other five source criteria 9/10 (request `resp_059a3a1963847c80006b2ea09d776c87d2af1f5786bc61fd08`). The methods artifact omitted the income and employment profile-page pointers and did not flag differing question and subgroup bases. The methods call received its separate file-search results but not the source-bound page context already prepared for DocMap. The subsequent change supplies bounded native page excerpts to verified-mode methods, retains file search, and requires explicit source support for any base/population association; model-derived visual readings are not promoted into methods. A fresh replay and independent source review are required. **Stage A remains FAIL.**

**SG1 source-context replay — FAIL:** Revision `3d9bef1b` regenerated DocMap and methods from the same validated source checkpoint (two Luna calls, no file-search calls, 65,796 input / 6,958 output tokens, estimated $0.010059, 31.813 seconds). Methods now included all six profile pages and several narrower question bases. Independent review against all 82 original pages scored identity 10, parsing 9, mapping 10, navigation 10, methodology **8**, and visual accessibility 9 (request `resp_048a0d4d61f2785d006b2ea27e6bb087d2abb198e216d17c60`). It identified omitted 6,000-person figure bases on pages 9 and 22. Inspection found the page-9 source note was truncated from the shorter DocMap excerpt; page 22's note was present but omitted by the model. The methods input now uses separately bounded, whitespace-compacted source pages and explicitly requests material figure-specific bases without inventing their cause. This is a targeted correction, not an accepted outcome; fresh generation and independent assessment remain required.

**SG1 expanded-context replay — FAIL:** Revision `2064def4` regenerated both artifacts in 47.785 seconds, and its methods preserved the two figure bases. Independent full-PDF review scored methodology 9 but identity **8**: the model supplied a source-backed publisher in `provenance_roles.publisher_name` while leaving `doc_map.publisher` empty (request `resp_0d71afcde7bf12ab006b2ea3c4967087d284dd42f256f840da`). The source-stage payload publisher was also empty; it is deliberately unresolved at that stage and a title-resolution publisher *candidate* must not be silently promoted as an established identity. The review additionally requested a separate subtitle field, which the current source identity contract does not define; the cover subtitle remains in retained title-resolution evidence. DocMap now explicitly asks the model to keep its two publisher fields consistent when the source establishes an unambiguous publisher. A new replay and assessment are required; neither the incomplete component replay nor the previous review establishes Stage A acceptance.

**SG1 Stage A candidate — independent quality PASS, engineering gate pending:** On `20682cb15eafef3491192915d88d00ce47da6fcd`, using config SHA-256 `e42798c909d21aabda0e0b54e1a4c6e9340a3040472353be4e19df4e4009b890`, the same source checkpoint `e44b01e81b1755404ce8dd860fc203f6a091d265067efe17e95841e2a3e2f34e` was revalidated and DocMap/methods were freshly generated with no application-level output cache. DocMap SHA-256 `592c5b63743e837574f8979257449925ac97c469746351f6b2612d57d43f60b4`; methods SHA-256 `7c8aa298e1e480b63aa23d763206d52d89e28274b2a9c04ba8e3994519b18417`. Two Luna calls used 74,347 input / 13,466 output tokens, estimated $0.014167, 51.869 seconds, and made no file-search calls. Independent Luna High review against all 82 original PDF pages scored identity, parsing, mapping, navigation, methodology and visual accessibility **9/10 each**, with zero material factual errors (request `resp_001307dfcab3d88e006b2ea4f39f4c87d299285ec1382a7ae5`, 326,560 input / 9,487 output tokens, estimated $0.0374, 53.966 seconds). It identified only immaterial omissions and four visual-inventory false positives. Focused tests (106), Ruff, mypy and the prompt-fixture gate passed; hosted CI on the producer SHA remains in progress. Stage A must not advance until applicable engineering checks pass. The unrelated ZIP and repair prompt were excluded.

**SG1 Stage A — ACCEPTED:** The candidate above passed the expanded 149-test source/handover suite and all hosted jobs on `20682cb1`, including default tests, both mutation partitions and release evidence (run `51820311061`). The source-generation portion was reused only after source, page-image, visual prompt and execution identity checks; affected DocMap and methods were freshly produced. Stage B is now active. Its additional report is the frozen 140-page Activate PDF, SHA-256 `5f960886c6d6ee8cf355b4d469a6c1bc12080cd85351b4cb457c8565ae9dd4f2`; it has not yet been assessed.

**SG1 Stage B Activate baseline — FAIL:** On the same producer `20682cb1`, the frozen 140-page PDF produced checkpoint SHA-256 `360e180bbfc04b3ed6836387f7626cd80ccad288bdbed22a8b002637527334d6`, DocMap `580bc5f10a6f7dc16710359d14b1cffe90855662e3685168a999c1c73cf474ee` and methods `b5ab4098d5de924630111f74ca76b4ff9797bb7b69d4ea63bb205b75b09dd6cf`. Source preparation used 133 Luna calls, 1,572,566 input / 158,167 output tokens, estimated $0.236354 and 356.604 seconds; fresh DocMap/methods used three calls including one structured-output recovery, 189,463 input / 21,077 output tokens, estimated $0.029485 and 88.678 seconds. The independent full-PDF review used 975,948 input / 14,786 output tokens, estimated $0.104988 and 90.339 seconds (request `resp_0ba54a1bed5a867e006b2ea9938ae087d28e9cd5bd6bf5c32f`): identity and page mapping scored 9; parsing, navigation, methodology and visual accessibility scored **8**. Physical page 111 contains charts but the 12-page inventory batch classified it negative. Methods applied the 820 owner-only base to the broader smart-speaker ownership measure, whose source gives 4,900, and omitted an ambiguous left/right sports-base distinction. The source's contents references also identify section-divider pages before the substantive pages, while DocMap retained only the latter. Inspection confirms these source relationships; an individual-page inventory probe identified page 111 correctly. A further 20-page negative-control probe reclassified five pages, including the actual page-111 charts and a qualitative matrix, while preserving the inspected contents-page negative. These observations motivate individual-page inventory, cache invalidation for batched manifests, source-bound provisional visual context for methods, and explicit divider/content navigation. No new Stage B acceptance is claimed; rerun the affected Activate boundary first, then revalidate Capgemini because the producer changed.

**SG1 Activate targeted follow-up — FAIL:** A fresh `7f47a634` DocMap/methods component probe used the original hash-checked pages and existing provisional readings, not an accepted new source manifest. Two Luna calls cost $0.025041 and took 56.250 seconds. Methods correctly separated the 4,900 and 820 smart-speaker bases, and DocMap included the source divider alongside the first substantive page. A separate Luna High review of original physical pages 28, 83 and 133 found the sports figure's separate 4,047 and 2,406 bases still inadequately distinguished (request `resp_0d325e8d724b99f6006b2ee51e287c87d29f5f040249c5bf22`; 18,096 input / 5,344 output tokens, $0.004482). Its podcast citation objection compared physical page 133 with printed page 133 and does not establish an error; other statements outside the three supplied pages remain unassessed. The first review attempt exhausted its 4,096-token output budget and returned no parseable verdict ($0.003858); the measured bounded retry supplied the review above. Methods now receives an exact high-reasoning policy and must retain distinct figure/panel bases without extending one base across unsupported pages. The result remains provisional and requires replay and full source assessment.

**SG1 Activate methodology adjudication:** The `e3a3f87f` retained-input probe used two Luna calls, 158,539 input / 17,089 output tokens, estimated $0.024398 and 72.752 seconds. It preserved both sports bases and flagged the exact source-to-panel relation cautiously. A targeted review of four original pages still rated the limited methods output 5/10, considering that caution erroneous and requiring the unexplained superscript to be repeated in methods (request `resp_000e89937efcf7c8006b2ee61b9ab887d2b9606a556953e4cc`, $0.006081). Independent adjudication against the same source pages and the actual source-stage contract found the caution defensible, the superscript uncertainty accessible in the retained page reading, and the podcast printed-page reference accurate (request `resp_011ddaafbdf21232006b2ee66426a087d29fe15846855b86ce`, 26,242 input / 2,708 output tokens, $0.003978). These findings resolve the specific targeted disagreements, not the full report. The revised individual-page inventory and all remaining Stage B criteria still require fresh production-boundary generation and full independent assessment.

**SG1 Activate fresh source rerun — FAIL:** Source preparation on `e3a3f87f` completed with 140 individual-page inventories and 121 selected readings, including the previously missed physical pages 33 and 111. It used 262 Luna calls, 1,601,395 input / 171,914 output tokens, estimated $0.246145 and 471.449 seconds, versus 133 calls, $0.236354 and 356.604 seconds for the batched baseline. Fresh DocMap/methods required two calls and $0.024943 in 72.237 seconds, but methods materialized as `[{}, {}]` with status `generated`; no full quality assessment was attempted. The canonical methods schema allows open-ended objects, but the strict provider projection turns that alternative into an empty-only object; independently, the existing list confidence function awarded a positive score even when no item was substantive. The provider response is now constrained to substantive strings while the persisted schema still accepts legacy object entries; empty entries no longer count as substantive and enter existing bounded recovery. Source/prompt identities must be checked before reusing the fresh manifest for the affected-stage rerun. Stage B remains **FAIL**.

**SG1 Activate affected-stage rerun — FAIL:** On `de5bcdd0`, the fresh single-page source manifest passed existing source, image, prompt and execution-identity checks and was reused; fresh DocMap and methods used two Luna calls, 160,856 input / 14,841 output tokens, estimated $0.023506 and 63.693 seconds. Methods contained ten substantive strings and retained the distinct bases. Independent review of all 140 original pages scored identity, mapping, navigation, methodology and visual accessibility 9, but parsing **8** (request `resp_0fde3f6f1affb754006b2eea86706087d2944932f04667c711`, 1,006,138 input / 8,950 output tokens, estimated $0.105089, 87.427 seconds). On physical page 138, partner identities are carried by logos, which native text does not extract; the chart-only inventory correctly found no chart but omitted a visual reading of the substantive image-only information. The inventory prompt now directs substantive image-only source information to the existing `unresolved` reading route without labeling it a chart or treating ordinary decoration as data. This changes the prompt identity and makes older manifests ineligible for reuse. A targeted page check and fresh report-level revalidation are required; **Stage B remains FAIL**.

**SG1 Activate image-only targeted check:** On `193a6d94`, the original source hash and page-image hashes were checked before the component probe. The revised inventory kept the cover and contents-page controls negative, classified the page-111 chart positive, and routed page 138 as unresolved; its source reading identified the three visible partner logos. Four inventory calls and one reading used 30,321 input / 454 output tokens and estimated $0.003260. Independent Luna High review against original physical page 138 scored the reading **10/10** with no material error or omission (request `resp_0d113c551e4884fa006b2eeba3319887d2a56c0b821027575a`, 6,060 input / 476 output tokens, $0.000844). This is a targeted pass only; the changed prompt invalidates the previous full manifest and the complete Activate source boundary must be regenerated and assessed before Stage B can pass.

**SG1 Activate revised boundary — quality pass after source adjudication; Stage B pending:** On `193a6d94` (production code unchanged by subsequent documentation and fixture-only commits), fresh source preparation produced 140 individual-page inventories and 122 readings, including physical pages 33, 111 and 138. Source checkpoint SHA-256 `9fc6083fb2865628b3df9e286f25bafbf5d4c11fcc9f396754bc9b0a72ab7df5`; DocMap SHA-256 `ab27f5527127f1debec9154e59778edffaebf84601fc1a8a970a33949e42366e`; methods SHA-256 `4815632794ab90d2ee9646de384b57340ccbc3e739525306d8612260f47066cc`. Source preparation used 263 Luna calls, 1,613,996 input / 166,898 output tokens, estimated $0.244878 and 487.599 seconds; fresh DocMap/methods used two calls, 168,239 input / 15,373 output tokens, estimated $0.027011 and 68.670 seconds. Full independent review against all 140 original pages scored five criteria 9 and methodology 8 (request `resp_0d46c400772015c5006b2eee7c201887d29354ebbcffad1730`, 1,008,219 input / 12,058 output tokens, $0.106851, 78.063 seconds), claiming the methods list assigned the wrong base to printed page 82. The methods entry actually excludes page 82 from that page range, and the separately retained, source-bound reading for physical page 83 explicitly preserves both 4,047 and 2,406 bases with their source labels. A separate Luna High adjudication against the original page and the complete source-stage contract found no misattribution or material omission and scored the disputed criterion 9 (request `resp_092fb152d6244a7f006b2eef02434887d2b781ff6f2527dd8f`, 7,385 input / 2,866 output tokens, $0.002171). This resolves the specific review disagreement; it does not establish two-report acceptance. Capgemini must be revalidated on the same production code and the corrected hosted CI run must pass.

**SG1 Capgemini source and accounting revalidation:** On `7ec6f0c2`, source preparation completed for the original 82-page PDF in 158.070 seconds, using 121 Luna calls (394,662 input / 48,214 output tokens, estimated $0.063594). It no longer aborted on the concurrent projection lease, but reconciliation exposed a separate existing incremental daily-export defect: stage and semantic-task totals were dropped despite matching event and token totals. Incremental exports now preserve both dimensions, and a checkpoint with the old incomplete daily shape triggers the existing full rebuild. The retained run's derived export was rebuilt from canonical SQLite and now reconciles all 121 events, token totals, cost, daily totals and checkpoint; no provider call was repeated for this correction. Expected fenced lease losses are logged as deferred. Accounting regression tests cover both defects. Source handoff, independent quality assessment and two-report acceptance remain outstanding.

**SG1 Capgemini source review on `453140ad`:** The current source handoff validated the retained source manifest and exposed 82 native pages and 38 source-bound visual readings. Fresh DocMap and methods generation used two Luna calls, 91,304 input / 12,859 output tokens, estimated $0.015560 and 58.044 seconds. The provider did not return file-search result IDs, so retrieval attribution remains unconfirmed. The independent Luna High review against all 82 original page images scored each of the six source criteria 9, with no material error identified (request `resp_05ddd238bbafebfd006b2f7acfbfac87d2929f66468683379e`; 344,221 input / 7,893 output tokens, $0.038369, 48.045 seconds). It noted a minor cover-summary subtitle inconsistency, blank source-payload publisher despite identified publisher elsewhere, and locally scoped visual-image paths. This supports Capgemini source quality, not full two-report acceptance: Activate must be revalidated against the final implementation and hosted CI must pass. Hosted CI on `453140ad` identified a formatting failure; the subsequent change is formatting-only.

**SG1 Activate navigation regression on `7eb2d001`:** A new DocMap and methods run reused the compatible 140-page source manifest, but independent review scored structure/navigation 8 and the other five criteria 9 (request `resp_0d486285d0a695c1006b2f7be33d4487d2b1397510a6cb81ca`). Original PDF inspection confirmed that physical pages 4, 50 and 112 are repeated contents dividers; substantive content begins on 5, 51 and 113. The generated section ranges included those contents-only dividers first, consistent with the earlier prompt instruction but not with the required direct navigation to section content. The DocMap instruction now starts ranges at substantive pages, records verified divider locations separately and retains dividers containing substantive material. The prompt regression gate and focused tests pass. Re-run Activate first and assess the actual output, then revalidate affected Capgemini output; Stage B remains unaccepted.

**SG1 cross-report divider distinction:** Activate regenerated on `825acb69` and independently scored 9/9/10/9/9/9 (request `resp_0bd0b30b9d86b4c7006b2f818c016487d2a0ecf01b3cb6509e`). Capgemini regenerated with the same prompt and scored 8 for navigation, 9 elsewhere (request `resp_0cff518d21126e03006b2f8246ec6487d297e2116792bd62a5`). Source inspection confirmed Capgemini physical pages 8, 20, 30, 40 and 46 are dedicated section title pages, unlike Activate’s repeated generic contents pages. The previous correction was overbroad: it excluded genuine section-opening title pages. The revised instruction retains section-specific dividers and excludes only generic repeated contents pages. Both reports require fresh affected-stage verification; Stage B remains unaccepted.

**SG1 Activate methods omission on `41896da3`:** Capgemini passed all six independent criteria (request `resp_0dee420c2ebf6517006b2f837afcc487d2b04f22daddd2747c`). Activate navigation passed, but methodology scored 8 (request `resp_0489b9867ec99b26006b2f8418eb0487d2b31bb17660253ffb`): its methods summary omitted the premium-video churn comparison periods and cost-estimation caveats on physical page 69, and the effective-bundle definition on physical page 76. The original source and actual methods-input construction confirm both footnotes were present in source-bound page excerpts and provisional readings without truncation. The existing methods prompt now explicitly requests material comparison periods, measure definitions and estimation assumptions with source pages; no extra model stage was added. This is a targeted correction awaiting fresh affected-stage and cross-report verification; Stage B remains unaccepted.

**SG1 methods scope probe on `61ec4354`:** Full-report DocMap/methods regeneration used two Luna calls, 161,535 input / 16,676 output tokens, estimated $0.024492 and 75.025 seconds. The source-qualified prompt still omitted the page-69 churn-period and programming-cost qualifications and page-76 effective-bundle definition. A separate component probe passed only physical pages 63–80 as source spans to the existing generation workflow; it recovered all three source-backed details with their printed page references. The probe used two calls, 47,951 input / 17,586 output tokens, estimated $0.021088 and 82.297 seconds. Its partial DocMap and methods are diagnostic only, not a complete or accepted report output. This supports a source-context scope limitation; production chunking, canonical merging, cache identity, failure handling and cross-report behavior remain to be designed and verified. Do not treat the prompt change or the probe as Stage B acceptance.

**SG1 bounded methods implementation in verification:** Verified source contexts over 20 pages are now grouped in ordered windows of at most 20 pages, with one-page overlap, through the report-analysis orchestrator. Each window uses the existing methods prompt, structured-output validation and bounded recovery; only the complete aggregate is stored or materialized. Exact duplicate entries are removed without semantic merging. A distinct methods processing version and the complete ordered batch inputs prevent reuse of pre-batching outputs. Regression tests cover ordered coverage, both evidence-pack execution paths, source-sensitive reuse identity, exact-only deduplication and failure without partial methods publication. This implementation is not yet accepted: live Activate and Capgemini revalidation and independent source review remain required.

**SG1 two-report stage — ACCEPTED on `b8a83c0c`:** The same source preparation, DocMap and methods code and frozen rubric were used with base `src/config/app.yaml` SHA-256 `4731596a53b77a990ebe838f995f72f94f17170a5ed0826efd23f004f170ea26`; isolated output/state paths, worker limit 4, $1 run budget and 1,800-second runtime limit were applied per report. Original PDFs matched the frozen Capgemini (`612f362e1bff3c307e4db4aed38414f7b3ac85dd5cba4742ef78625cd225ef3e`) and Activate (`5f960886c6d6ee8cf355b4d469a6c1bc12080cd85351b4cb457c8565ae9dd4f2`) SHA-256 identities. The production reuse boundary validated source manifests prepared on `7ec6f0c2` and `193a6d94`, respectively, against current source identity, visual prompts and image hashes; checkpoint SHA-256 values were `3ac29a3f222886f971d1fc72abd00f77ea7649a50a432bd266b8e270e33770a2` and `9fc6083fb2865628b3df9e286f25bafbf5d4c11fcc9f396754bc9b0a72ab7df5`. Fresh DocMap/methods artifacts had SHA-256 values Capgemini `530a17665e40e532af3b2803be8ece8462984d72f420db9dfd4b262d39b796df` / `3cec8e9f892b965dae4993845c2ed79926067537abb09c3199d53b560953de73`, Activate `6c727b872481a6835f6f202e888071eae773a395d0a9271d45a4e5f4baf3afec` / `49bca5badac38dc106cf40bd63ecd6f2f87f5cf88b5cbdd05c1a059f0af46270`. Capgemini generation used six Luna calls, 103,172 input / 14,431 output tokens, $0.017533 and 76.287 seconds; Activate used nine calls, 181,689 input / 31,827 output tokens, $0.034082 and 152.494 seconds. Provider file-search result IDs were not returned in these generations; the retained PDF pages, page-bound text, source identity and visual readings were supplied directly. Independent Luna High review against all original page images scored every criterion 9 for each report, with no material factual error or unresolved material deficiency: Capgemini request `resp_042377f1f9838356006b2fa7bd891c87d28050264c604df46d`, 345,073 input / 10,122 output tokens, $0.039568, 58.301 seconds; Activate request `resp_07a88edac5a7bc5f006b2fa6dbd1cc87d2922f0218126c41f8`, 1,011,785 input / 12,316 output tokens, $0.107337, 84.537 seconds. The Activate artifact now preserves the previously missed churn periods, programming-cost caveats and effective-bundle definition. Capgemini review noted minor blank publisher metadata, cover-summary wording, a source-chart ambiguity and workstation-local image paths; source identity and all pages remained available. Hosted CI run `51931444497` passed tests, both mutation partitions and release evidence; focused evidence-pack and report-analysis suites passed 129 and 133 tests, respectively. Full review evidence is retained in the access-controlled local audit directories, and source images currently use workstation-local paths. This accepts the two-report source stage only, not the five-report stage or end-to-end publication.

**SG1 five-report expansion on `b8a83c0c` — FAIL:** KPMG, Reuters and Adjust source preparation completed against frozen PDF hashes, with 42, 47 and 41 singleton inventories; source usage was 61 / 77 / 67 Luna calls, estimated $0.039768 / $0.057564 / $0.068457. Their generated DocMap/methods artifacts used four Luna calls each, estimated $0.011435 / $0.017489 / $0.014356. First independent full-image reviews scored KPMG 9/8/9/9/8/9 (request `resp_06a8966e19a203b6006b2fabf2dd9487d2af9252498647fe0d`), Reuters 9/8/9/9/9/8 (`resp_0c9b44d22aad13cb006b2fabf1bf1087d28adc6300dfff39bd`), and Adjust 9/8/9/8/9/8 (`resp_0ef7efc736b30cf0006b2fabf172b487d2aef5ae32bba1f953`), in the frozen criterion order. KPMG methods contained an overbroad claim that sample scope was unstated despite the report's overall scope; the methods prompt now scopes absence claims to the examined figure or page. The KPMG parsing objection about 56% and 71% on physical page 12 was independently adjudicated against the original image, native text and visual reading: both values were already present and correctly contextualized (request `resp_0d3b01c608614ed0006b2fadf9857087d2b442ad7d8bf07937`, score 9, $0.001340); this does not resolve the methods failure. Reuters physical page 13 was genuinely misread as −48% instead of −18%. A production-boundary Luna probe with untrusted original-page text returned −18%; with a deliberately corrupted hint it omitted the conflicting value and marked it unresolved (two calls, $0.002442). A stronger negative control supplied the same erroneous −48% as the initial visual misreading at 180 DPI; the reader repeated it without uncertainty (request `resp_0bf2d83d80f21bf7006b2fb91ff77c87d2a7cb98ab6a03b503`), so the native hint is not an independent factual safeguard. Two full-page 360-DPI probes returned the correct −18%, including with that erroneous hint (requests `resp_014dbb8b228f38ed006b2fba1ee7ec87d291276b8e103677f1` and `resp_04662813951160c6006b2fba1f3be087d29bb5a557ed247d30`); the clean-hint probe left a different cell uncertain. Source preparation now uses 360-DPI original pages, with resolution included in manifest reuse. These probes are not a guarantee of visual accuracy and require independent cohort evaluation. Adjust page 7 had unlabelled bar estimates reported as exact; a source-bound production probe now labels them approximate and records uncertainty ($0.001603). Its contents page points to conclusion page 41 although the conclusion is on physical/printed page 40; the DocMap instruction now requests explicit conflict annotation. Its native extractor also corrupted sparse decimal characters: original-page inspection and the public PDF service confirm the existing alternative extraction preserves 5.8, 10.6 and $1.23 on page 3, 4.36 and 6.35 on page 26, and $13.67 on page 33. Native extraction now selects that alternative only when it is healthier and preserves all other non-whitespace characters. Visual readings receive the matching original-PDF native text as an untrusted hint, retain image authority and hash each hint for reuse compatibility. These are targeted results, not cohort acceptance: the changed extraction, prompt and visual-input identities require fresh affected-source generation and independent review. Prompt fixture regression fails in the report family (+663 tokens versus its 642-token allowance). Contrary to the earlier hypothesis, hosted CI on the committed tree reproduced the same report-family failure, so the unrelated local regeneration-prompt edit does not explain it. Thresholds and baseline have not been changed; the prompt contribution and a quality-preserving correction require investigation.

**SG1 focused rerun on `aac114e2` — FAIL:** KPMG, Reuters and Adjust fresh source preparation produced complete physical-page inventories and source-bound handoffs, followed by new methods/DocMap artifacts. The first independent full-original-page-image reviews scored, respectively, 9/8/9/9/8/9 (`resp_0109defb1478087f006b2ff05afcdc87d28ed9162e9b74ee02`), 9/9/9/9/8/8 (`resp_06028d24b1b68cb7006b2ff059940c87d2bda70efb337a7353`), and 9/8/9/9/9/8 (`resp_09ea48d692a6de75006b2ff0585e7c87d2a96c68b897ac5833`). Each contains unresolved deficiencies requiring adjudication; no report is accepted on these results. The reviewers flagged contradictory methodology statements across page windows (KPMG and Reuters), missing or uncertain visual relationships (KPMG and Reuters), Adjust native-text rank associations, and an unselected annotated performance illustration on Adjust physical page 24. The Adjust page-24 diagram was independently checked against the original full-page image; provisional readings already contain explicit ranked rows for physical pages 16, 26 and 33, so the ranking objection requires source-based adjudication rather than assuming either representation is authoritative. The unmodified inventory classified page 24 as `no_chart_or_table`; an initial general diagram instruction still failed the live check (`resp_0792f4b9cb1e2f56006b2ff101df8087d298da719ae5a22a51`). A more explicit instruction for results-linked callouts classified it as `chart_or_table` (`resp_0498a053580a1d99006b2ff13295ac87d290b9ec1e6d291e2f`), while the original contents page remained `no_chart_or_table` (`resp_0797c9de96a77890006b2ff18fc24087d2b5912e30e287870a`). These are targeted probes, not a cohort acceptance. At 360 DPI source preparation used 61 / 75 / 67 calls and $0.115851 / $0.138431 / $0.213633, taking 193.566 / 168.773 / 232.037 seconds, compared with $0.039768 / $0.057564 / $0.068457 and 99.832 / 134.977 / 143.815 seconds previously. Separate DocMap/methods generation cost $0.018223 / $0.017438 / $0.016840. Higher cost and latency require further quality and sustainability evaluation. Review images were original-page renders from the matching prior source identity; current 360-DPI source artifacts were independently assessed as payloads. Hosted run `51976793479` failed because the contract snapshot was stale; the generated snapshot was updated in `3eea16a0`. Hosted run `51977982003` passed tests and both mutation partitions, but release evidence failed the prompt fixture regression described above.

**SG1 reconciliation experiment:** On retained KPMG and Reuters source artifacts, separate Luna High calls reconciled the provisional methods against original-PDF native page text. They corrected the observed cross-window scope and date contradictions in the inspected output; this is a targeted experiment, not independent factual acceptance of all returned statements. KPMG used 23,276 input / 1,781 output tokens, $0.003218 and 13.142 seconds (`chatcmpl-EzPNZaq2xt4zJMC1zLNwxxNzRuB7W`); Reuters used 28,736 / 4,634, $0.005191 and 29.534 seconds (`chatcmpl-EzPNZlzf1FMxjMXq9CQB3fNAGsibN`). The production change sequences source-aware reconciliation after successful page windows through the existing structured-output path, propagates failure, and increments the methods cache processing version. It requires fresh production-boundary replay and independent review. The inventory wording is also changed based on the positive and negative controls above. A duplicate extraction directive already covered by the methods system prompt was removed; the unchanged local fixture regression gate then passed with report-family delta +632 tokens, below the existing +642 allowance. Hosted CI must confirm the committed state.

**SG1 source rerun on `a256e1c8` — FAIL:** KPMG, Reuters and Adjust source preparation completed with 42 / 47 / 41 page inventories; Adjust physical page 24 was selected and its reading preserved the iOS/Android callouts with the undefined metric qualified. The production methods reconciliation ran once after each report's three windows: KPMG / Reuters / Adjust analysis used five calls costing $0.019603 / $0.024410 / $0.023913 and taking 74.539 / 104.329 / 86.475 seconds. Source preparation cost $0.114530 / $0.139105 / $0.218773 and took 231.372 / 161.506 / 226.893 seconds. First independent full-page review scored KPMG 9/8/9/9/9/8 (`resp_04ee78128e2b783f006b2ff836d8e487d2999a249857f689cb`), Reuters 9/8/9/9/9/8 (`resp_0cee635c704624db006b2ff834527c87d2bedaef329e79893c`), and Adjust 8/9/9/9/9/9 (`resp_0642cff5d0e85b0e006b2ff83402c887d2be1cdb2b48e1048a`). The methodology scores improved for KPMG and Reuters, but the stage still fails. Review identified materially wrong KPMG page-11/page-12 category associations; provisional readings are not factual authority, and downstream verification must not assume them correct. Reuters page 13 again falsely marked the visible −21% as a −24% conflict; two independent-image adjudication probes repeated the incorrect −24% (`resp_0ab45c923662971d006b2ff721a53887d288f0ac3947066ea0`, `resp_0ec09202423c7bfc006b2ff721a52c87d2993e45afe9bdf14f`), and a blind full-page reading did likewise (`resp_070fa97dfef7a9f8006b2ff7d3ad4487d2a3e473f76f9a1006`). This experiment must not be used to resolve the conflict. Reuters page 47 native text contains a black header and page number not legible on the dark rendered back cover; the original visual reading remains separately available. Adjust's cover visibly identifies Adjust, but source and DocMap publisher fields remain empty even though title resolution records it as a candidate; the source-stage `resolve_publisher` intentionally returns empty, and DocMap owns the later publisher decision. A cover-reading prompt trial extracted the Adjust logo but changed the clearly visible 2026 edition to 2025 (`resp_013e61a6fd19823e006b2ff9de2bcc87d2909d084083ad1ce5`); that prompt was reverted. Promotion requires source-bound resolution, not blindly copying the candidate. A targeted blind question about the Reuters cell also returned the incorrect −24% (`resp_0a22c64d766b9824006b2ff988e6d487d2910f770962ccf9e6`); repeated correlated vision outputs do not establish its value. A further production-reader probe supplied the original page's native text plus PyMuPDF block coordinates; the reader still asserted the same false visual conflict and omitted the value (`resp_0c5d4e73bb3e368e006b2ffa786c8c87d28a0d135b592cd59a`). The geometry-hint trial was not shipped. Full review evidence is retained in the access-controlled audit directory. Hosted CI run `51980526272` passed tests, both mutation partitions and release evidence. No sub-goal is accepted on these results.

**SG1 full-page PDF-input investigation:** Three Luna High calls through the existing `openai_ocr_pdf` boundary on uncropped, single-page PDFs recovered the actual Reuters physical-page-13 table values and the KPMG physical-page-11/12 category mappings missed by image-only reading. A second set used the existing `split_pdf_for_ocr` service; raster comparisons of its derived pages against the original pages were identical at the tested rendering resolution, and the same three associations were transcribed correctly (`resp_0a9d98096056e17a006b2ffb85889c87d290a3725dd650d497`, `resp_0ae05f32d8beaa35006b2ffb85cce087d2a9b994154b346ddc`, `resp_05fad59132005cf6006b2ffb8600a887d2a2df4cb7c9e59abb`). Additional page probes recovered the Adjust cover logo and Reuters back-cover details, but the unqualified OCR prompt incorrectly presented estimates from unlabelled Adjust page-7 bars as exact. A qualified OCR prompt labelled those estimates approximate while retaining the tested Reuters/KPMG associations (`resp_008a3f2ae20aa834006b2ffc11836887d2bd4400828d500a1b`, `resp_0af074ed2d1be3d6006b2ffc11411887d2a3c9781d210e665d`, `resp_0ea3aee9b70450b2006b2ffc11832c87d288b511a5d14e5e78`). A structured-output probe encoded observations and uncertainties in the existing OCR text field: the first Reuters back-cover result simultaneously included non-visible native header/page text as observations and flagged it as invisible (`resp_0ac8b1ffe8953666006b2ffe5ad73887d28f0c919ef0102e12`), so that output was unsafe to treat as a source reading. An explicit visible-content instruction omitted those hidden observations on a follow-up (`resp_0bc8e32ff8e076ea006b2ffe9b063487d2b05e9311d96cfb60`) while retaining the tested Reuters/KPMG associations and approximate-bar caveat (`resp_0dda41529d8eb8d5006b2ffe9b106c87d2a5234e813ef4f310`, `resp_0209a58cc2c767e4006b2ffe9b6e1487d29696587a6e7775d1`, `resp_048f321743995692006b2ffe9b14d887d2b503e02439af2a85`). These are component-level experiments on provisional transcriptions, not verified claims or cohort acceptance. The nested JSON text has not been adopted as a production contract. Evaluate provenance, whole-document coverage, prompt behavior on negative controls, cost and downstream compatibility before changing the production route.

**SG1 combined page-context prototype:** Source reader calls using both the original full-page image and the source-derived uncropped PDF page produced the correct tested Reuters page-13 and KPMG page-11/page-12 mappings, preserved approximate wording on Adjust page 7, and retained visible cover and back-cover identities in targeted controls. The production reader boundary then repeated the Reuters/KPMG/Adjust checks with source and derived-file hashes and rendered-page comparison (`resp_030bb81e45b153a4006b300301443c87d2824cfe8274cba3a2`, `resp_06a2cc9cb3e368cd006b300300fa4487d285103cc37746bc21`, `resp_01e200060a84d764006b30030155a087d29ae27e71c429a693`). These are provisional model observations; neither a successful hash check nor model agreement establishes factual truth. The implementation uses the existing PDF splitter and provider service, validates singleton source-page mapping and both input hashes, rejects a differently rendered page, and includes the derived PDF hash in manifest reuse. Fresh production source-stage generation, independent evaluation and complete CI are still required.

**SG1 Capgemini revalidation blocked by accounting race:** The first revised Capgemini source run stopped after 25.842 seconds with retryable `llm_usage_projection_busy`, after one identity and 20 inventory calls. Outcome finalization can update canonical usage while another worker is materializing a derived export; the old code then reset the checkpoint and attempted an immediate rebuild, allowing the lease conflict to abort processing. It also could let an in-flight snapshot commit after an outcome change. The correction invalidates the checkpoint and fences in-flight generations in the same SQLite transaction as the outcome update, defers only busy or fenced projections, and leaves canonical usage intact for the existing finalizer. Controlled concurrency regressions cover both first projection and an existing checkpoint, at the ledger and accounting boundaries; the 66-test ledger/accounting/budget suite passed. A fresh affected-report run and full hosted checks remain required.

**SG1 queue regression:** Hosted CI on `de5bcdd0` passed both mutation partitions but failed three full queue-chain cases because the provider fake recognized `methods_v1` only after the actual provider schema was intentionally versioned to `methods_v2`; release evidence correctly failed its prerequisite. Updating that test fixture to the new schema identity restored all four local queue-lineage tests in 52.32 seconds. Hosted CI must pass on the corrected revision before acceptance.

**SG1 negative experiments and materiality:** A 29-page prototype with a separate generic chart-row schema produced 24 provisional passes, two failures, two conservatively unresolved outcomes and one invalid qualitative-table response (57 calls, 137,399 input / 60,844 output tokens, estimated $0.044169, 85.628 seconds). Targeted changes repaired the qualitative table and the incorrectly generalized survey-wave population. An independent materiality recheck found page 38's unexplained highlight inconsequential, but page 32's unnamed series materially ambiguous. A nearby-page trial on page 17 also misattributed a 71% functional-performance figure to product quality; its independent review caught the error, and nothing was promoted. Adding a separate visible-color field preserved page 32's color/value grouping while leaving the series meanings unresolved. Two broader inventories that included qualitative tables each found the same 31 pages; the two additional pages, 76–77, are contributor-acknowledgment tables rather than research chart data and contain personal names, so they were not transcribed in the chart pilot. A temporary caption-offset detector prototype recovered pages 17 and 32, but the resulting figure crops visibly cut off legend or axis content. It was reverted despite passing 58 focused tests and the existing candidate benchmark. These are development results only; the original page evidence and downstream visual verification remain authoritative.

---
 
## A8. Compare retained model-call replay bundles

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ARCH-I`.

- **Baseline:** Model-call audit/replay contracts and a no-provider replay builder exist (`src/services/_llm_service/audit.py`). Bundles retain prompt/model/schema/cache and usage/validation fields but do not guarantee selected-evidence, execution-policy or output/artifact identities. Canonical zero-provider comparison/disposition remains unimplemented; join compatible retained artifacts safely and classify missing provenance incomplete rather than equivalent.
- **Target behaviour:** A read-only comparison command accepts two compatible replay bundles and deterministically explains whether they are equivalent, compatible-but-changed, incomplete, malformed, or materially regressed. It never calls a provider and never emits retained prompt/source/model-output content.
- **What to implement, in order:**
  1. Define one typed comparison request/response contract around baseline bundle, candidate bundle, artifact family, and optional compatibility expectations.
  2. Inventory safe bundle/linked-artifact fields; add a versioned adapter/link for retained evidence, policy, output and artifact identities. Extract only provenance-proven fields and distinguish absent, unknown and malformed values before comparison.
  3. Implement deterministic field-level classification for equivalent, expected-compatible change, material regression, missing evidence, and malformed bundle cases; bound the output and preserve stable ordering.
  4. Add a CLI/operator surface that prints the summary and references retained artifacts without provider construction or external writes.
  5. Add fixtures from real retained bundles and document the command in the existing recovery/evidence workflow rather than creating another evidence system.
- **Acceptance criteria:**
  - Equivalent bundles produce an identical deterministic result across repeated runs and no false regression.
  - Changed prompt/policy/evidence/schema/output cases identify the exact changed safe fields and artifact family without printing prompt, source, or model-response text.
  - Missing and malformed bundles fail with typed bounded diagnostics rather than partial success. Evidence/policy/output identity cannot be inferred from prompt/model equality; legacy bundles remain explicitly incomplete.
  - Tests cover equivalent, changed, missing, malformed, and deterministic-order cases and prove zero provider calls/external writes by default.

### Luna implementation prompt — A8

```text
Work on A8 — Compare retained model-call replay bundles at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="arch-i"></a>
#### ARCH-I — Test whether verified selection can replace a redundant insight-generation step

**Primary canonical owner:** [A8](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Investigation; promote only on evidence.

- **Priority / effort / dependencies:** P2 / S investigation, M only if proven / follow-ups A–C, `A8`, `A21`, `E13`, `P6`; optimization, not a prerequisite for the quality changes.
- **Evidence / diagnosis:** `generation.py` currently creates `insights_candidates`, can supplement with retained findings, and then generates `insights_final`. A better verified/ranked evidence slate may make the separate candidate-generation model call unnecessary for some sources; equivalence has not been demonstrated. Smaller prompts or fewer calls alone do not prove better or faster reports.
- **Luna implementation:** A/B compare the existing two-stage route with a route that constructs candidate facts from approved findings and uses the existing final-insight semantic synthesis. Keep the same source corpus, coverage constraints, factual validators, model policy and parallel opportunity. Gate removal of the intermediate family on blind analytical-depth/report-specificity and first-pass quality, not on JSON validity or cost alone. Reuse E9 prompt-family caching, A8 model-call attribution and current checkpoint/repair contracts; no new provider or scheduling service.
- **Success criteria:** Candidate-stage elimination occurs only where editorial quality, relevant theme/counter-signal coverage, grounding and reliability are at least equivalent; it produces a measured total wall-clock or cost gain without higher downstream repair burden. Otherwise preserve the current two-stage pipeline and document the negative result.
- **Validation:** Repeat the frozen five-report comparison, affected prior-failure cases and representative P6 editorial review with identical prompt/model policy; report exact calls, input/output tokens, cost, wall-clock critical path, repairs, abstentions and review findings. Publication stays disabled.

**Implementation order:** First verify the existing P0-severity grounding/verifier prerequisites and baseline source-fidelity behavior. Then implement A+B as the shared eligible candidate and editorial slate, C+D as upstream validation and dependent-repair consistency, and E–G as downstream consumers. Investigate H/I only after measuring the quality and reliability effect. Preserve P6/E15/A21 independent release evidence; do not auto-enable WordPress publication or change sandbox HTTP policy as part of this work.

**Luna implementation prompt — ARCH-I (copy/paste)**

```text
Implement ARCH-I — Test whether verified selection can replace a redundant insight-generation step.
Objective: Deliver the verified behavior specified immediately above under canonical A8.
Source: docs/backlog/A-autonomy.md, technical slice ARCH-I.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A8 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## A15. Complete explicit model-policy coverage and policy-effectiveness evidence

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ING-09`.

- **Baseline:** Production configuration/namespace preflight, registered prompt policies and retained policy matrices already exist. Compatibility-default behavior remains where registration is not required, and empty injected policy settings can skip matrix checks; reconcile production reachability instead of asserting an observed live bypass. Legacy config adaptation is distinct from provider-call fallback. `policy-effectiveness` already projects calls, validity/cache, latency coverage, tokens/cost and regeneration counts; attributable compatible-cohort quality conclusions remain open.
- **Target behaviour:** Every reachable production model call resolves through one explicit versioned policy with no compatibility fallback. Operators can compare compatible policy cohorts for calls, validity, reuse, latency, tokens, cost, and validated-output quality without changing routing automatically.
- **What to implement, in order:**
  1. Reconcile actual provider call sites against the finite registry/preflight matrix, including registration-disabled resolution, empty injected policy settings and test-only overrides. Separate supported legacy config adaptation from live compatibility-default fallback.
  2. Replace only proved reachable provider-call compatibility fallbacks with explicit registered resolution; preserve routing/model/timeouts/retrieval/schema/retry/cache behavior and explicit test-only seams.
  3. Preserve existing startup/prompt fail-closed checks, policy identity and cache invalidation; cover any uncovered direct-call boundary rather than rebuild preflight.
  4. Extend existing policy-effectiveness output with attributable compatible-cohort sample/coverage, unavailable cost/latency/validation and validated-output quality linkage. Define actual-provider versus reuse denominators; schema validity alone is not editorial quality.
  5. Run retained-corpus and bounded live evidence for representative high-cost namespaces; produce operator-reviewable no-change/recommendation conclusions only when compatibility/sample requirements are met.
- **Acceptance criteria:**
  - No reachable provider call uses compatibility-default fallback; unregistered production namespaces fail before provider construction/I/O. Supported legacy configuration adaptation remains distinct.
  - Policy hashes invalidate incompatible cache/replay reuse while preserving valid compatible reuse.
  - Retained and bounded live checks cover all production policy families and show complete bounded effectiveness fields or explicit `insufficient_evidence`/unknown states.
  - No command automatically changes model/provider/policy from effectiveness results; existing semantic/output contracts and retry ownership remain unchanged.

### Luna implementation prompt — A15

```text
Work on A15 — Complete explicit model-policy coverage and policy-effectiveness evidence at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="ing-09"></a>
#### ING-09 — Make a configured global model cap apply across transport operations

**Primary canonical owner:** [A15](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, two slices; land before ING-01 production concurrency increase. **Owner:** canonical LLM service; preserve family-specific operator configuration. Extension to existing A6/A15 controls, not replacing budgets/circuit breakers.

**Evidence and impact:** `src/contracts/ingest.py:460–465,501–506` defines process-wide family caps. `src/services/_llm_service/policy.py:79–81,101–125` keys rate limiters by `scope:operation_name`; `_get_rate_limiter_state()` therefore allocates independent semaphores for different operations in the same scope. `src/generators/structured_output_execution.py:197–212` can choose either vector-store Responses or chat-JSON for a family. `src/orchestrators/report_pipeline_orchestrator.py:971–988` correctly supplies caps to evidence/artifact clients; the gap is limiter identity, not absence of a limiter. **Confirmed:** operation-specific semaphores do not enforce one aggregate family cap. Observed excess concurrency/provider throttling has not been measured.

**Luna implementation:** (1) Separate limiter scope identity from circuit-breaker operation identity. Reuse one process-wide limiter per explicit family/resource scope across compatible model-call transports; leave unrelated external operations and family limits distinct. (2) Define behavior when concurrent clients attempt conflicting policy values: deterministic configuration failure or one immutable active policy, never replacing a semaphore while calls are in flight. Retain bounded wait/rate telemetry. Extend the typed policy only if needed and document process-wide rather than distributed semantics.

**Success criteria:** With family cap=2, simultaneous chat and Responses calls across three report clients never exceed two aggregate active calls; configured minimum interval applies between any family call starts. Evidence and artifact caps remain independently enforceable, circuit-breaker diagnostics keep correct operation identity, and no permit leaks after exceptions.

**Validation:** `python -m pytest -q tests/test_llm_service.py tests/test_llm_service_boundary.py tests/test_run_budget_side_effects.py`; use event-controlled fake provider functions through the actual public LLM clients for mixed operations, multiple clients, exception release and conflicting policies. Run the existing evidence/artifact parallelism benchmarks to confirm unchanged successful output and count/spacing evidence.

**Luna implementation prompt — ING-09 (copy/paste)**

```text
Implement ING-09 — Make a configured global model cap apply across transport operations.
Objective: Deliver the verified behavior specified immediately above under canonical A15.
Source: docs/backlog/A-autonomy.md, technical slice ING-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A15 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## A17. Calibrate deterministic admission thresholds from retained preflight funnels

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ING-03`, `ING-10`.

- **Baseline:** Admission decisions and hashed funnel records exist, but compatible threshold calibration/proposals remain absent. Required-work forecasting covers configured evidence families (default `doc_map`), not the complete source-to-review-ready pipeline. Rejected-source outcomes are censored unless independently labelled/replayed; admitted-only success cannot establish false-rejection rates or safe threshold changes.
- **Target behaviour:** A read-only calibration surface compares only compatible admission cohorts, quantifies cost/work avoided versus downstream completion/validation quality, and emits threshold proposals only when minimum sample/confidence/improvement gates are met. It never mutates admission policy.
- **What to implement, in order:**
  1. Define the compatibility key for admission cohorts from preflight/policy/configuration/runtime decision hashes and exclude incompatible versions deterministically.
  2. Build a read-only funnel report for each threshold family: native-text, page/size limits, evidence-potential, duplicate/quarantine and related deterministic rejection reasons.
  3. Join bounded downstream outcomes to admitted cases so the report can show completion/validation rates and provider/vector/model work actually incurred or avoided. Declare the forecast horizon/stages and forecast-versus-actual attribution. Rejected cases stay censored/unknown without independent labels or controlled shadow replay; missing prices/excluded stages cannot become a complete zero-cost estimate.
  4. Add counterfactual threshold proposal logic with configured minimum sample, confidence, and material-improvement gates; report an impact range and abstain on weak/noisy evidence.
  5. Add CLI/tests and one bounded retained/live replay proving the report is deterministic and side-effect free.
- **Acceptance criteria:**
  - Incompatible decision versions never enter the same cohort or proposal.
  - The report exposes denominator, admitted/rejected outcomes, downstream completion/validation, and avoided provider/vector work using bounded metadata only.
  - Threshold proposals include exact compatible decision hashes, sample/confidence evidence, and counterfactual impact; insufficient evidence produces an explicit no-change result.
  - Tests prove deterministic ordering and zero model/vector/external writes; no threshold/configuration is modified automatically.

### Luna implementation prompt — A17

```text
Work on A17 — Calibrate deterministic admission thresholds from retained preflight funnels at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="ing-03"></a>
#### ING-03 — Admit structurally valid image-only reports to a bounded OCR route

**Primary canonical owner:** [A17](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three slices; ING-10 for trustworthy forecast. **Owner:** admission preflight; narrow A17/A21 implementation subtask, not a blanket lowering of text thresholds.

**Evidence and impact:** `src/orchestrators/admission_preflight_orchestrator.py:381–427` rejects low native-text sources as `insufficient_content` after initial and middle sampling. `src/generators/_report_source_generator/workflow.py:95–146` later supports OCR after `pdf_text_unextractable`. The admitted path can therefore exclude a valid wholly scanned report before its OCR fallback runs. **Confirmed ordering gap;** prevalence and lost usable reports are unknown. Blank/corrupt files must continue to be rejected.

**Luna implementation:** (1) Add an admission result for valid, attributed PDFs with native text unavailable but visible page/image evidence and configured OCR capability. Reuse canonical integrity/page/sample services; native failure is not structural corruption. (2) Forecast a capped OCR plan and defer on missing capability/budget; retain the decision and reason in the current admission contract with an explicit version adapter. (3) Route admitted OCR candidates through the existing source-preparation fallback; require downstream text/evidence validity before review readiness. Retain `insufficient_content` for demonstrably blank material.

**Success criteria:** All labelled usable scan fixtures reach OCR source validation; all labelled blank/corrupt fixtures make zero model calls and remain rejected. OCR-disabled, unavailable or over-budget cases produce typed hold/rejection with no hidden live call. No publication/readiness gate is weakened.

**Validation:** `python -m pytest -q tests/test_admission_preflight_orchestrator.py tests/test_report_pipeline_admission.py tests/test_report_source_generator.py`; build a local native PDF, equivalent image-only PDF, genuinely blank PDF and corrupt PDF. Add canonical ingest-to-analysis provider-free replay with fake OCR text for the image-only PDF and explicit downstream page provenance. Add the labelled scan stratum to A21 before claiming a production recall improvement.

**Luna implementation prompt — ING-03 (copy/paste)**

```text
Implement ING-03 — Admit structurally valid image-only reports to a bounded OCR route.
Objective: Deliver the verified behavior specified immediately above under canonical A17.
Source: docs/backlog/A-autonomy.md, technical slice ING-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A17 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-10"></a>
#### ING-10 — Forecast complete review-ready work and show forecast error

**Primary canonical owner:** [A17](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three slices; none; ING-03/ING-04 contribute OCR feature counts when available. **Owner/backlog:** active A17 admission calibration plus existing A15 policy-effectiveness telemetry; retain hard per-call budget enforcement from closed A6/A12.

**Evidence and impact:** `src/orchestrators/admission_preflight_orchestrator.py:879–930`, `_forecast_required_work()`, estimates one call per required evidence family with sampled-character input and output maxima, omitting downstream artifact/validation/category/crop/OCR work. `_forecast_budget_decision():976–991` labels this `forecast_method='explicit'`, confidence=1.0. The retained queue-configured five cohort used 192 model calls in total. **Confirmed limited estimate/misleading confidence:** it is not a complete report cost forecast. The 192 historical calls do not directly establish per-case forecast error without joining compatible decisions; perform that join first.

**Luna implementation:** (1) Define the forecast scope explicitly as source-to-awaiting-review, reusing current planned required families, compatible retained artifacts and policy pricing. Count only work that will run; estimate conditional OCR/crop/repair work separately with stated range/confidence. (2) Join existing admission decisions to finalized compatible usage by source/run and stage, retaining prediction versus actual calls/tokens/spend/runtime with sample counts and coverage. (3) Use conservative calibrated ranges only when enough compatible retained cases exist; otherwise label low-confidence bounded estimates. Emit operator proposals through A17, not automatic thresholds or fabricated certainty. Keep actual reservation/enforcement at every external boundary.

**Success criteria:** Every forecast names scope, covered stages, excluded/conditional work and confidence basis; no partial estimate claims 100% confidence. Deterministic fixtures include all configured families and subtract proven cache hits correctly. On at least 20 compatible retained reports, calibrated 90% cost bands cover at least 90% of actual outcomes; insufficient samples explicitly abstain from calibration. Budget-blocked work still makes zero provider calls.

**Validation:** `python -m pytest -q tests/test_admission_preflight_orchestrator.py tests/test_run_budget_ledger_service.py tests/test_run_budget_side_effects.py`; fixtures for native versus OCR, warm versus cold artifact reuse, unknown price, no compatible history and changed policy identities. Replay retained finalized usage without external calls, assert exact denominators and predicted/actual joins, then use the frozen A21 lane for an optional separately authorized bounded live calibration.

**Review verification limitation:** Repository source, contracts, backlog and retained benchmark artifacts were inspected. Attempted `python -m pytest -q tests/test_report_source_generator.py tests/test_admission_preflight_orchestrator.py tests/test_workflow_supervisor_parallelism.py tests/test_report_analysis_orchestrator_decomposition.py` stopped before collection because the available Python has no `pytest` installed. No tests or live workflows were claimed to pass; no source was changed. All future commands above are implementation validation requirements, not results from this review.

**Luna implementation prompt — ING-10 (copy/paste)**

```text
Implement ING-10 — Forecast complete review-ready work and show forecast error.
Objective: Deliver the verified behavior specified immediately above under canonical A17.
Source: docs/backlog/A-autonomy.md, technical slice ING-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A17 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## A18. Harden discovery recall and authoritative acquisition handoff

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `DISC-01`, `DISC-02`, `DISC-03`, `DISC-04`, `DISC-05`, `DISC-06`, `DISC-07`, `DISC-08`, `DISC-09`, `DISC-10`, `SYS-07`.

- **Baseline:** HTTP/browser discovery, semantic screening, landing qualification, snapshots and route memory exist. Low HTTP confidence is still filtered before screening; URL presence drives novelty, cached candidates dominate recovery and acquisition queue payloads lose qualification context. Domain/social-host matching, title-only deduplication and shrinkage checks on mixed partial refreshes add deterministic risks. Ground-truth recall, reversible decisions, executable recovery and lossless handoff remain open; incident rates are unmeasured.
- **Target behaviour:** Discovery is high-recall, reversible, and the single authority for report qualification. Acquisition receives the complete typed qualification context and decides *how* to obtain the report rather than independently re-deciding *whether* it is a report. First-run completeness and deferred recovery are explicit and executable.
- **What to implement, in order:**
  1. Retain a hash-pinned gold corpus of roughly 15–20 representative publishers and known report URLs spanning static, pagination, JS-hydrated, mixed-content, gated, multilingual, direct-PDF, and external/microsite cases; score recall and precision independently of production discovery.
  2. Convert the HTTP `0.60` confidence cutoff to ranking/triage for plausible candidates; reserve deterministic hard rejection for indisputable junk. Treat English keywords, multilingual evidence, and same-domain status as features rather than eligibility requirements. Correct compound/public-suffix host identity and exact-or-subdomain social matching; union ordinary and embedded-card observations instead of suppressing existing extraction when header anchors exist.
  3. Separate observation from decision state with lifecycle (`observed`, `screened`, `qualified`, `acquisition_attempted`, `acquired`), decision/policy hashes, reason/confidence/time, and deterministic re-screen conditions. Missing model decisions stay undecided/deferred with orchestrator-owned bounded recovery. Do not reject distinct editions/routes by title alone; merge only qualified aliases with retained route evidence.
  4. Route typed deferred-recovery recipes through the existing durable queue/remediation boundary with bounded attempts/idempotent terminal states, or remove `scheduled` terminology where no executor exists.
  5. Introduce one lossless typed qualified acquisition context carrying canonical URL/title, candidate PDF URL, source-page URLs, discovery provenance/confidence, route recommendation, and qualification/policy identity through the durable queue.
  6. Bypass the ad-hoc report-likelihood readiness classifier for discovery-qualified candidates; keep it only for direct/ad-hoc URLs that did not pass discovery.
  7. Require bounded first-run completeness proof (terminal pagination, declared total/structured source agreement, sitemap/archive corroboration, or one verification browser pass) before the first snapshot becomes authoritative. Preserve prior qualified identities on unexplained partial refresh even when one new report exists; require completeness proof before interpreting disappearance as removal.
- **Acceptance criteria:**
  - Fixed gold corpus reaches at least **97% report recall** with no material precision regression from the retained baseline; recall and precision are reported separately.
  - Mixed accepted/rejected delta fixtures prove a false negative remains eligible for later re-screening, and policy-hash changes can reconsider prior decisions without a new URL observation.
  - Plausible multilingual/external-host/report-detail cases are not hard-dropped solely for missing English tokens/domain equality; obvious junk stays deterministic/no-model.
  - At least one retained deferred-recovery case executes through the canonical durable path to `recovered|failed|held` with bounded attempts and idempotent replay.
  - The production worker receives the same candidate PDF/source-page/provenance/route evidence available to direct/audit execution.
  - Discovery-qualified candidates reach route planning without a second report-likelihood rejection; direct/ad-hoc URLs retain the fail-closed readiness guard.
  - First-run snapshots cannot become long-lived baselines without an explicit completeness proof.

### Luna implementation prompt — A18

```text
Work on A18 — Harden discovery recall and authoritative acquisition handoff at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="disc-01"></a>
#### DISC-01 — Build an independent, stage-attributed discovery recall benchmark

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0; M; none. Foundation for the other nine tickets. Align with A18.1 and A21; reuse compatible retained acquisition evidence rather than selecting easy new publishers.
- **Verified evidence:** `src/generators/publisher_inventory_coverage_generator.py::_evaluate_coverage:61–143` evaluates observed candidate counts and earlier snapshots; `_is_undercoverage_regression:175–191` only compares production output with previous output. Neither supplies a denominator of known eligible publisher reports. A18 explicitly identifies the missing ground-truth measurement at `CONSOLIDATED_TODO.md:176–179`.
- **Impact / bounded implementation:** Add a hash-pinned manifest and replay runner covering 15–20 publishers, at least 200 eligible reports and 100 hard negatives. Include static, paginated, JS-hydrated, mixed content, gated, multilingual, external-host, direct PDF, duplicate-edition and blocked-page strata. Establish eligibility labels from retained publisher inventory evidence with a second review; model guesses must not become labels. Replay canonical `discover_publisher_inventory` orchestration with only external boundaries replaced by recorded HTTP/browser/model responses, an isolated database and fake artifact storage. Attribute each miss to extraction, HTTP triage, deterministic screen, semantic screen, landing qualification or persistence; include candidate-level confusion matrices and cost/latency. Expose a proposed runner such as `scripts/quality/evaluate_discovery_recall.py`; document its exact CLI once implemented. A deterministic replay establishes control-flow behavior; it cannot prove fresh live-browser/provider recall.
- **Success criteria:** 100% cohort members have eligibility, canonical identity and source hash; repeat replay produces identical deterministic results; initial baseline captured before tuning. Release gate reaches ≥97% eligible-report recall, ≥95% precision, and no stratum below 90% recall. No outcome-based cohort replacement; report raw TP/FP/FN counts and confidence intervals alongside percentages.
- **Validation:** Add `tests/test_discovery_recall_benchmark.py` with a hidden known report absent from production candidates, a false-positive product PDF, duplicate aliases and an abstention; prove the denominator stays fixed. Run `python -m pytest -q tests/test_discovery_recall_benchmark.py tests/test_publisher_inventory_orchestrator.py tests/test_publisher_inventory_generator.py`. Run the proposed replay runner on identical retained inputs before/after every discovery change; no network, email or publication side effects.

**Luna implementation prompt — DISC-01 (copy/paste)**

```text
Implement DISC-01 — Build an independent, stage-attributed discovery recall benchmark.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-02"></a>
#### DISC-02 — Replace irreversible heuristic rejection with bounded triage of plausible report candidates

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0; M; DISC-01, DISC-04 for persistence of deferred cases. Implements A18.2; combine changes here rather than separately adding many language keyword lists.
- **Verified evidence:** `src/services/_publisher_inventory_service/_fetch/discovery.py::discover_inventory_via_http:207–226` removes candidates below 0.60 before semantic screening. `_discovery_activity/candidates.py::_score_http_candidate_confidence:282–315` assigns score mainly from English report markers. `_looks_like_report_candidate:390–394` rejects other domains before later title/context checks. `src/generators/_publisher_inventory_candidate_screening/deterministic.py::_prefilter_screening_decision:148–245` hard-rejects unsupported PDFs, query-based listing hints, generic CTAs and unknown candidates. Positive screening already exists; do not merely add another model pass to every item.
- **Impact / bounded implementation:** Preserve plausible report cards as observations; retain the HTTP score as ordering, not an eligibility decision. Keep deterministic rejection for unambiguous navigation/legal/social/junk identities. Send weak but report-card-supported candidates through existing landing inspection and semantic screening within the current publisher deadline/candidate budgets, carrying extracted title/context and provenance. Missing English tokens and domain equality alone must not reject candidates. Unknown candidates beyond the budget become typed deferred decisions with reasons; never silently disappear. Move only relevant operational budget knobs into canonical configuration; keep eligibility invariants code-owned. Include German/Spanish/Italian/French/Polish and external microsite evidence, avoiding a blanket acceptance of all outbound links.
- **Success criteria:** 100% labeled plausible reports that currently fail only a score/language/domain heuristic reach qualification or explicit deferred state; no obvious junk is sent to the model in the deterministic negative fixtures. DISC-01 reaches ≥97% recall and ≥95% precision. Proposed cost guard: no more than 20% increase in semantic-screen tokens per eligible report versus frozen baseline; report any recall/cost tradeoff rather than hide it by dropping candidates.
- **Validation:** Extend `tests/test_publisher_inventory_service/test_http_and_html_parsing.py` and `tests/test_publisher_inventory_candidate_screening_generator.py` with a 0.55 report, non-English detail slug, external report card, query-bearing document link, generic download CTA with a real report title, legal PDF and ordinary external product page. Run `python -m pytest -q tests/test_publisher_inventory_service/test_http_and_html_parsing.py tests/test_publisher_inventory_candidate_screening_generator.py tests/test_publisher_inventory_candidate_quality_generator.py tests/test_publisher_inventory_orchestrator.py`, then the fixed replay.

**Luna implementation prompt — DISC-02 (copy/paste)**

```text
Implement DISC-02 — Replace irreversible heuristic rejection with bounded triage of plausible report candidates.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-03"></a>
#### DISC-03 — Correct host identity so unrelated domains cannot be treated as publisher siblings or social sites

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1; S–M; DISC-01. Independent of DISC-02; it corrects identity features even when domain identity no longer gates eligibility.
- **Verified evidence:** `src/services/_publisher_inventory_service/_discovery_activity/urls.py::_apex_domain:57–61` takes the last two labels, so `publisher.co.uk` and `other.co.uk` both become `co.uk`; `_is_same_inventory_domain:35–40` treats them as equal. `_discovery_activity/candidates.py::_looks_like_report_candidate:360–361` uses substring matching against social host markers; `constants.py:69–76` includes `x.com`, so a synthetic innocent host such as `analyticsbox.com` matches that suffix substring. These are deterministic correctness risks, not claims about observed production incident frequency.
- **Impact / bounded implementation:** Replace social-host substring matching with normalized exact-or-subdomain equality (`host == allowed` or `host.endswith('.' + allowed)`). Replace two-label apex comparison with an existing compatible PSL-aware utility if available; otherwise add one canonical deterministic host-identity helper with a pinned offline public-suffix source and no runtime network fetch, subject to dependency policy. Preserve distinct tenant identities on shared hosting/private suffixes; IDNA-normalize and remove trailing dots. Reuse the helper in origin-host recovery to avoid inconsistent attribution; do not introduce a general domain registry service.
- **Success criteria:** Zero wrong equality/exclusion decisions on at least 30 labeled host pairs, including UK/JP compound suffixes, private hosting tenants, legitimate publisher subdomains, trailing dots and IDN. Same-publisher subdomain behavior stays unchanged; no new runtime network calls or per-candidate provider cost.
- **Validation:** Add observable extraction/recovery cases to existing service tests: unrelated `*.co.uk`, actual `sub.linkedin.com`, lookalike `linkedin.com.example.org`, and `analyticsbox.com`. Run `python -m pytest -q tests/test_publisher_inventory_service/test_http_and_html_parsing.py tests/test_publisher_inventory_service/test_preflight_and_routes.py tests/test_publisher_inventory_service/test_browser_traversal.py`; replay the external-host stratum from DISC-01. If adding a package, also follow repository `dependency-upgrade` policy and update the lock/constraints owner.

**Luna implementation prompt — DISC-03 (copy/paste)**

```text
Implement DISC-03 — Correct host identity so unrelated domains cannot be treated as publisher siblings or social sites.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-04"></a>
#### DISC-04 — Separate seen URLs from qualified decisions and enable safe re-screening

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0; M–L; DISC-01. Implements A18.3. Persisted-contract change requires an explicit version transition/migration; split implementation into migration, selection and replay commits.
- **Verified evidence:** `src/generators/publisher_inventory_generator.py::build_publisher_inventory_snapshot:92–106` defines new candidates solely by URL absence from the prior raw snapshot. `src/orchestrators/publisher_inventory_orchestrator.py:309–325` screens only `build_response.new_items`. `src/generators/publisher_inventory_coverage_generator.py::_evaluate_coverage:119–143` preserves the snapshot when every new item is rejected, but permits it when a mixed delta has at least one qualified report; the rejected members can then become permanently seen.
- **Impact / bounded implementation:** Keep raw observations independent of per-candidate disposition in the existing report-store persistence boundary. Version a typed decision record with observation/content hash, screening/qualification policy and prompt hashes, outcome (`observed`, `screened`, `qualified`, plus acquisition milestones where already authoritative), reason, timestamps and retry eligibility. Select candidates by absent decision, changed evidence/policy, retryable/deferred decision due time or explicit re-screen request, not solely URL novelty. Reuse unchanged final decisions and acquired identities. Backfill legacy raw snapshots as observed/unqualified unless retained qualification evidence proves otherwise; never label legacy URLs acquired. Commit candidate decisions atomically with the relevant workflow state and preserve the previous authoritative snapshot on failure.
- **Success criteria:** In mixed accepted/rejected delta replay, 100% rejected plausible reports remain reconsiderable; a policy change reconsiders all eligible prior decisions without needing a new URL. Identical input/policy replay causes zero repeat model calls for final compatible decisions and zero duplicate source/acquisition queue records. Migration and restart preserve all previous qualified/acquired identities with zero count loss.
- **Validation:** Extend `tests/test_publisher_inventory_orchestrator.py` and integration report-store tests with two-report mixed delta, second-run policy change, unchanged successful replay, transient failure due date, crash between decision persistence and snapshot publication, and legacy migration replay. Run `python -m pytest -q tests/test_publisher_inventory_orchestrator.py tests/test_publisher_inventory_generator.py tests/test_report_store_service.py`; run discovery→durable-acquisition handoff on isolated state with downstream acquisition faked and publication disabled.

**Luna implementation prompt — DISC-04 (copy/paste)**

```text
Implement DISC-04 — Separate seen URLs from qualified decisions and enable safe re-screening.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-05"></a>
#### DISC-05 — Require first-run completeness evidence and protect against partial-refresh replacement

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0; M; DISC-01. Implements A18.7 and also closes the partial-refresh gap beyond A18's first-run requirement.
- **Verified evidence:** `src/services/_publisher_inventory_service/_fetch/discovery.py::discover_inventory_via_http:80–83,189–204,235–238` stops on page budget, loops/duplicate anchors or absent next link; it can still return candidates as success at `290–323`. Response truncation is logged at `155` but is not a completeness decision here. `src/generators/publisher_inventory_coverage_generator.py::_is_undercoverage_regression:178–187` skips first runs, single-page comparisons and any shrinkage with raw/qualified additions; `_evaluate_coverage:136–142` defaults to an allowed snapshot.
- **Impact / bounded implementation:** Add typed traversal termination/completeness evidence to service response and version persisted snapshot metadata. Distinguish terminal pagination, declared-total agreement, truncation, cycle, budget exhaustion and unknown completeness. For first runs lacking proof, perform at most one existing bounded browser verification or mark the snapshot provisional; retain provisional discoveries but do not use them as a long-lived authoritative baseline. Refresh runs with unexplained report-set shrinkage must preserve earlier qualified identities even if one new report was found; do not interpret budget/timeout disappearance as publisher deletion. Confirm removal via positive publisher evidence or repeated complete snapshots according to a documented policy. Reuse existing traversal evidence rather than inventing another crawler.
- **Success criteria:** Zero truncated/budget-exhausted/unknown first-run fixtures become authoritative. Zero earlier qualified reports are removed by a partial refresh containing a new report. Complete terminal fixtures remain accepted with zero unnecessary browser calls. Fixed corpus first-run recall ≥97%; no cap bypass or unbounded verification retries.
- **Validation:** Add first-run hidden pagination, byte-truncated HTML, repeated page fingerprint, page-cap exhausted, one-page JS subset, and refresh 20→10 reports plus one new report fixtures. Run `python -m pytest -q tests/test_publisher_inventory_service/test_http_and_html_parsing.py tests/test_publisher_inventory_service/test_browser_traversal.py tests/test_publisher_inventory_orchestrator.py`; replay the complete and incomplete traversal strata through canonical orchestration and assert persisted authoritative/provisional state.

**Luna implementation prompt — DISC-05 (copy/paste)**

```text
Implement DISC-05 — Require first-run completeness evidence and protect against partial-refresh replacement.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-06"></a>
#### DISC-06 — Turn deferred recovery records into executable, idempotent recovery work

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0; M; DISC-04; use existing durable queue/remediation machinery. Implements A18.4.
- **Verified evidence:** `src/orchestrators/_publisher_inventory_orchestrator/candidate_flow.py::_record_deferred_candidate_recovery_cache:179–207` reuses an existing `scheduled` record and sets new records to `scheduled` when enabled; `208–227` only persists a cache record. There is no enqueue/execution in this function. A18 baseline explicitly confirms that scheduling is not yet an authoritative executed second pass (`CONSOLIDATED_TODO.md:176`). `_publisher_inventory_candidate_quality/workflow.py:154–168` already creates typed recipes, so recipe construction does not need replacement.
- **Impact / bounded implementation:** Bind supported recipes to an existing durable queue handler that invokes canonical browser/landing inspection boundaries, then reuses canonical qualification. Use stable candidate + observation/policy/action idempotency identity, persisted due/lease/attempt count and explicit `recovered`, `failed` or `held` terminal states. `scheduled` is legal only after a durable queue record exists. Recovered data feeds DISC-04 re-screening and source recording. Initially support the existing concrete recipe actions only; cap each recipe at two attempts and current publisher/browser budget. If an action has no executor, persist `held` with a reason rather than claiming scheduling. Do not build a new scheduler or spawn a second crawler.
- **Success criteria:** 100% `scheduled` records correspond to runnable durable work. All retained recovery fixtures reach a terminal outcome within ≤2 attempts; duplicated delivery/restart causes zero repeated source writes. Proposed recovery target: ≥80% of independently labeled recoverable blocked/JS cases become qualified; impossible/unavailable cases terminate visibly without promoting an unrelated page.
- **Validation:** Add isolated queue integration cases for scheduled→lease→recover, restart after canonical inspection, duplicate delivery, permanent blocker, unsupported action and budget exhaustion. Extend `tests/test_publisher_inventory_orchestrator.py` and existing queue/remediation handler tests identified during implementation. Run the canonical queue worker against recorded service responses and a temporary database; downstream email/acquisition/publication remain disabled. Report actual attempts, latency, terminal state and source-count equality on replay.

**Luna implementation prompt — DISC-06 (copy/paste)**

```text
Implement DISC-06 — Turn deferred recovery records into executable, idempotent recovery work.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-07"></a>
#### DISC-07 — Scope landing-page evidence to the report instead of shared navigation/footer content

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1; M; DISC-01. Not a duplicate of existing landing quality checks; this changes the evidence feeding them.
- **Verified evidence:** `src/services/_publisher_inventory_service/_fetch/parsing.py::_LandingPageInspectionHtmlParser:273–371` accumulates all visible text, all forms and all link/button labels. `_fetch/inspection.py::_inspect_landing_page_item:322–355,371–380` derives report/download/document signals from page-wide combined text. `src/generators/_publisher_inventory_candidate_quality/evaluation.py::_qualify_observation:64–70,419–449` uses those booleans to accept gated/downloadable report pages. A report advertisement or newsletter form in chrome can contaminate the target-page signals; actual production frequency is not established by this source review.
- **Impact / bounded implementation:** Retain minimal typed evidence locations for candidate-associated main/article/report container, actual downloadable link target and actual report form. Separate main evidence from nav/footer/related content rather than deleting potentially useful raw observations. Anchor download/form signals to the resolved report title/heading/container or explicit structured metadata; generic newsletter/search forms are not report gates. Preserve current deterministic qualification for conclusive cases; send genuine ambiguous evidence to the bounded triage path. Detect truncation and classify insufficient evidence as deferred rather than proof of absence. Keep full page content outside standard logs.
- **Success criteria:** Zero acceptance on at least 30 hard-negative pages where only footer/sidebar supplies report/form/download terms. ≥95% acceptance of at least 30 genuine gated/downloadable reports with varied DOM structures; DISC-01 precision ≥95% with recall decrease ≤1 percentage point compared with the prior change. No added model calls for unambiguous fixture cases.
- **Validation:** Extend `tests/test_publisher_inventory_service/test_runtime_and_inspection.py` and `tests/test_publisher_inventory_candidate_quality_generator.py` with blog + report sidebar, product + newsletter form, genuine report form, report CTA behind a sibling container, malformed HTML and truncated evidence. Run `python -m pytest -q tests/test_publisher_inventory_service/test_runtime_and_inspection.py tests/test_publisher_inventory_candidate_quality_generator.py tests/test_publisher_inventory_orchestrator.py`; replay through source persistence and assert rejected pages never produce qualified records.

**Luna implementation prompt — DISC-07 (copy/paste)**

```text
Implement DISC-07 — Scope landing-page evidence to the report instead of shared navigation/footer content.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-08"></a>
#### DISC-08 — Deduplicate by report identity after qualification, preserving alternative routes

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1; M; DISC-01, DISC-04. Coordinate with the lossless acquisition context ticket in the interconnections bucket.
- **Verified evidence:** `src/generators/_publisher_inventory_candidate_screening/response_policy.py::_candidate_duplicate_key:283–289` collapses non-generic title fingerprints. `_deduplicate_screening_response:159–190` picks a winner and rejects the alternatives before landing quality; `_candidate_selection_key:292–303` prefers no query, early page and short path/URL, not document availability or verified identity. Different regional/year editions with equal displayed titles can merge; a short dead URL can win over a working report route.
- **Impact / bounded implementation:** Before qualification only merge proven URL aliases while unioning observations/provenance. Treat title equality as a candidate group, not evidence of duplicate reports. Qualify group members within existing limits, then merge only if retained canonical/redirect/document identity or edition metadata proves equivalence. Keep distinct period/geography/language editions. Preserve compatible PDF/detail/source-page aliases as alternative routes on the surviving report rather than recording them rejected. Prefer verified direct document/detail evidence, while leaving acquisition route choice to acquisition. Do not use an LLM for exact URL alias collapse and do not invent byte identity before a PDF exists.
- **Success criteria:** Zero distinct-edition merges on at least 40 labeled pairs; zero report losses when the lexically preferred URL fails and another works. Proven aliases create exactly one qualified source/queue entity with 100% route/provenance retention. Duplicate qualification work for exact URL aliases is zero.
- **Validation:** Extend `tests/test_publisher_inventory_candidate_screening_generator.py` and `tests/test_publisher_inventory_orchestrator.py` with identical titles but different region/year, dead short URL + live gated URL, detail + PDF alias, tracking URL alias and locale editions. Run `python -m pytest -q tests/test_publisher_inventory_candidate_screening_generator.py tests/test_publisher_inventory_candidate_quality_generator.py tests/test_publisher_inventory_orchestrator.py`; isolated discovery→queue roundtrip must retain all compatible alternative routes and one canonical identity.

**Luna implementation prompt — DISC-08 (copy/paste)**

```text
Implement DISC-08 — Deduplicate by report identity after qualification, preserving alternative routes.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-09"></a>
#### DISC-09 — Union ordinary anchors with embedded report cards and improve card-associated titles

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1; S–M; DISC-01, DISC-02. Not a rewrite of existing component extraction or WordPress AJAX supplementation.
- **Verified evidence:** `src/services/_publisher_inventory_service/_fetch/discovery.py::discover_inventory_via_http:170–175` only invokes existing component-link extraction when no ordinary anchors exist; a normal header/navigation can therefore suppress that route on pages whose report cards live in embedded components. `_extract_component_link_anchors` already exists in `_discovery_activity/candidates.py:145–184`. `_fetch/parsing.py::_InventoryHtmlParser.handle_endtag:246–265` finalizes `context_text` when the anchor closes, before a later sibling report heading can be seen; `_extract_candidates_from_html:113–141` retains the first occurrence of a URL.
- **Impact / bounded implementation:** Always union the current ordinary and embedded-component anchor outputs, deduplicate normalized URL observations and choose the strongest non-generic card title while retaining source provenance. Complete container-associated title collection before evaluating generic CTAs, so a later sibling heading can qualify the report without URL keyword dependence. Start with the already-supported component patterns and recorded publishers. Add standards-based JSON-LD `Report`/`CreativeWork`/`ItemList` only if DISC-01 includes missed eligible reports that the existing extractors cannot cover; this optional extension belongs to the same bounded parser, not a provider fallback. Reject malformed/unbounded embedded payloads with explicit diagnostics.
- **Success criteria:** 100% known reports on at least 10 mixed ordinary-anchor/component fixtures are observed, with zero duplicate canonical URLs. 100% generic-CTA-before-heading fixtures retain the correct heading. No extra HTTP/model calls; local parsing median overhead <10% relative to identical HTML baseline (report raw times, no noisy single-run proof).
- **Validation:** Extend `tests/test_publisher_inventory_service/test_http_and_html_parsing.py` with navigation anchors + embedded cards, same URL in both paths with different titles, CTA preceding sibling title, malformed escaped component payload, and irrelevant embedded links. Run `python -m pytest -q tests/test_publisher_inventory_service/test_http_and_html_parsing.py tests/test_publisher_inventory_generator.py tests/test_publisher_inventory_orchestrator.py`; fixed replay verifies downstream qualification and duplicate source counts, not merely parser output.

**Luna implementation prompt — DISC-09 (copy/paste)**

```text
Implement DISC-09 — Union ordinary anchors with embedded report cards and improve card-associated titles.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="disc-10"></a>
#### DISC-10 — Treat missing semantic decisions as incomplete work, with orchestrator-owned bounded recovery

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1; M; DISC-01, DISC-04; DISC-06 if retry is deferred. Read repository `llm-change-eval` skill for the eventual model/schema change.
- **Verified evidence:** `src/generators/_publisher_inventory_candidate_screening/llm_batches.py::_screen_candidate_batch:152–204` recursively calls itself for missing decisions; `205–210` replaces remaining omissions with `_fallback_screening_decision`. `deterministic.py::_fallback_screening_decision:122–126` returns `accepted=False` for unknown cases. The one-item case bypasses the repair condition at `llm_batches.py:157`. This conflates model-output incompleteness with semantic rejection and owns repeat provider calls inside a generator.
- **Impact / bounded implementation:** Validate complete one-to-one candidate ID coverage independently of semantic content. Return typed per-candidate `undecided`/incomplete work or a partial typed response; never turn an omission into final semantic rejection. Orchestrator performs at most one smaller/single-item missing-only call within shared time/token budget, including a missing decision for an original one-item batch; if still incomplete, persist a deferred decision for canonical recovery. Keep valid decisions and deterministic provable junk outcomes; retries must not resubmit valid members. Preserve strict handling of duplicate/unknown IDs, boolean schema, reasons and ungrounded output. Record omission rate and calls/tokens without raw prompts. Update versioned contracts and canonical prompts only if needed for the new decision semantics.
- **Success criteria:** Zero final rejection caused solely by a missing provider decision. At most one immediate repair call per incomplete batch; zero successful members resent; budget exhaustion yields visible deferred state. Complete-response fixtures keep identical decisions/provider call count. Proposed live-evaluation threshold, only if later separately authorized: ≥99% complete candidate decisions after the bounded repair, with all residual omissions retained for re-screening.
- **Validation:** Extend `tests/test_publisher_inventory_candidate_screening_generator.py` and `tests/test_publisher_inventory_orchestrator.py` with one missing item, whole batch absent, omitted original singleton, duplicate/unknown candidate ID, bad boolean, repair still incomplete and timeout/cost budget exhausted. Use boundary provider fakes rather than monkeypatching private helpers. Run `python -m pytest -q tests/test_publisher_inventory_candidate_screening_generator.py tests/test_publisher_inventory_orchestrator.py`; replay missing-decision cohort through persistence and subsequent recovery, assert exact external-call count and no lost candidates.

Discovery review limitations: source inspection only; no live publishers, models or production database were accessed, and no runtime improvement is claimed. Existing retained evidence was inventoried but no production-frequency or baseline rate was derived from it. Validation commands above are implementation acceptance work, not tests run during this documentation-only review.

**Luna implementation prompt — DISC-10 (copy/paste)**

```text
Implement DISC-10 — Treat missing semantic decisions as incomplete work, with orchestrator-owned bounded recovery.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice DISC-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-07"></a>
#### SYS-07 — Carry authoritative discovery qualification into acquisition

**Primary canonical owner:** [A18](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** SYS-01, discovery classification tasks. **Backlog:** A18, explicitly open.

**Evidence / diagnosis (confirmed):** `_publisher_discovery_handler` builds acquisition payloads from accepted new report URLs (`acquisition.py:177-210`) but retains title/URL rather than the qualification verdict, evidence locator and classifier/policy identity. `_report_download_orchestrator/candidate_readiness.py` performs another candidate-readiness assessment from URL/title/source signals. The backlog A18 specifically requires discovery-qualified candidates to reach route planning without a second report-likelihood rejection, while ad-hoc URLs retain the guard.

**Implementation for Luna:** Add a typed immutable discovery qualification reference/hash and carry candidate identity, verdict, evidence locator and policy version into acquisition. Resolve and validate it before route planning. Reuse only the report-likelihood verdict; structural PDF verification, rights/credentials, source identity, form restrictions and budgets must still run. Direct/manual URLs continue through ordinary readiness assessment; incompatible qualification triggers reassessment or explicit hold.

**Success criteria:** A valid accepted discovery candidate is not rejected again solely by weaker title/URL heuristics. Direct/ad-hoc false positives remain rejected. Missing, stale, forged or unrelated qualification cannot bypass acquisition safeguards.

**Validation:** Extend `tests/test_workflow_queue_registry.py`, `tests/test_report_download_orchestrator.py` and `tests/test_publisher_inventory_orchestrator.py` with accepted opaque URL, ad-hoc same URL, stale verdict and wrong candidate identity. Run those suites plus `tests/test_acquisition_ingest_handoff_orchestrator.py`; measure false-negative changes on the DISC labeled cohort.

**Luna implementation prompt — SYS-07 (copy/paste)**

```text
Implement SYS-07 — Carry authoritative discovery qualification into acquisition.
Objective: Deliver the verified behavior specified immediately above under canonical A18.
Source: docs/backlog/A-autonomy.md, technical slice SYS-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A18 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## A19. Harden acquisition routes, terminal semantics, and artifact verification

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ACQ-01`, `ACQ-02`, `ACQ-03`, `ACQ-04`, `ACQ-05`, `ACQ-06`, `ACQ-07`, `ACQ-08`, `ACQ-09`, `ACQ-10`.

- **Baseline:** Route execution/terminal budgets, required Drive-archive preflight, retained-file/MD5 handoff and route economics exist. Cross-route structural/completion semantics remain incomplete: polling can follow `email_required` without a verified submission watermark, mailbox materialization precedes relevance/structural checks, and route/source learning can precede required archive completion. Extend these boundaries rather than rebuild browser, archive, polling or budgets.
- **Target behaviour:** Every acquisition mechanism converges on one ingest-compatible structurally verified artifact definition with truthful terminal states, bounded resource use, and mechanism-level economics. Cheap deterministic paths remain first; Browser Use stays a last resort.
- **Current scoped evidence (through 2026-10-08):** Mailbox ZIP attachments have code-owned resource ceilings and typed per-attachment failures with sibling continuation (`bafd72ed`). IMAP selection is read-only with UID/UIDVALIDITY identity handling (`207d6213`). Queue-backed mailbox polling now requires schema 2.0 with the persisted verified request ID and exact submission watermark; only `email_requested` emits a mailbox child, legacy payloads fail closed, same-workflow retries reuse the request, and a new workflow ID creates a separate generation. HTML link candidates preserve exact signed URL bytes and carry bounded link-local context; signed query values are redacted from structured logs. Focused queue/request and link-selection tests cover these boundaries; broader route, structural artifact verification, accounting, and live-mailbox delivery proof remain active.
- **What to implement, in order:**
  1. Correct terminal/mail semantics: only verified `email_requested` may enqueue mailbox work; `email_required` is identity/configuration hold. Carry verified form-submission timing/request identity into mailbox payloads. Split broad access blockers into rate-limit/transient, JS/WAF challenge, CAPTCHA, authentication, forbidden/access-blocked, and terminal not-found classes. Carry a verified submission event ID/timestamp and effective configuration across acquisition/mailbox queue redelivery; URL identity alone cannot identify a new request.
  2. Reuse the canonical `pdf-integrity-v1` structural checks before success, route-memory promotion, cache population, durable archive completion, or ingest handoff for HTTP, browser, mailbox/ZIP, cache, private-API and specialist PDF outputs. Distinguish `artifact_verified_locally`, `artifact_archived`, and `acquisition_complete`.
  3. Harden HTTP/cache without making them browser-first: permit one evidence-triggered browser recovery when an apparent direct PDF proves to be HTML/WAF/viewer content; rank embedded/opaque/extensionless PDF candidates from explicit candidate evidence, DOM/CTA relation, MIME/response evidence and source relation before lexical hints; revalidate mutable cache entries with available ETag/Last-Modified/final URL/content-length/version evidence.
  4. Gate browser side effects: automatic pre-LLM form submission runs only for `browser_email_form` or strong proven report-delivery form evidence; generic PDF-click pages cannot submit newsletter/contact/demo forms. Keep deterministic playbooks/private APIs ahead of Browser Use where eligible; use a generic acquisition prompt when route family is genuinely uncertain.
  5. Make listing-hub recovery exceptional/self-healing by persisting the resolved canonical detail/download target back to source/discovery state for the next run.
  6. Unify onsite/specialist completeness: one evaluator for direct HTTP/browser capture; truncated content is never complete; HTML/Markdown remain support artifacts while ingest is PDF-only; Adobe text-only output is labelled explicitly; Issuu retains all-declared-pages verification with bounded concurrency/disk streaming.
  7. Make mailbox acquisition metadata-first and bounded: rank sender/subject/timestamp/body snippet/attachment metadata/anchor text before materialization; share affinity scoring for links and attachments; bound ZIP member count/single+total decompressed bytes/compression ratio/PDF count; suppress by message+exact normalized URL+failure class; continue through bounded lower-ranked candidates after candidate-specific failures; improve IMAP filtering/windowing. Preserve signed delivery URLs, use stable provider message IDs and nonmutating IMAP reads, and schedule due polls durably instead of occupying workers during long waits; retain finite expiry/read budgets.
  8. Persist mechanism-level accounting (`planned_route_family`, `resolution_method`, route kind/outcome/status, browser/Agent/mailbox usage, latency, resource counts, cost) and feed it into A14 rather than creating a parallel policy system.
  9. Reserve/finalize budgets for actual HTTP/browser/model/form/mailbox/PDF/Drive operations instead of a generic PDF-processing reservation for every attempt.
- **Acceptance criteria:**
  - `email_required` never polls; `email_requested` always carries verified submission timing and an older matching email cannot satisfy a newer request.
  - Static HTTP timeout cannot alone produce email-required/requested terminal evidence.
  - One shared structural verifier rejects malformed/truncated pseudo-PDFs consistently on every acquisition path before success is learned.
  - Onsite terminal success produces a structurally verified PDF while ingest remains PDF-only and records publisher-supplied versus rendered capture.
  - Apparent `.pdf` HTML/WAF/viewer wrappers get at most one bounded browser recovery; genuine PDFs complete without browser launch.
  - Opaque/extensionless valid PDF fixtures can succeed from DOM/MIME/candidate evidence without title tokens; probing remains bounded.
  - Pre-LLM automation cannot submit unrelated lead/newsletter/contact forms on a PDF-click route.
  - Listing-hub success repairs the future acquisition target so the next run does not repeat listing discovery.
  - Truncated onsite content is never complete; Adobe/Issuu semantics are explicit and memory/concurrency bounded.
  - Mailbox fixtures prove irrelevant messages do not materialize attachments, ZIP bombs are bounded, one failed same-host link does not suppress a valid sibling, and a retryable top candidate does not block a bounded valid lower-ranked candidate.
  - Route economics distinguish the actual resolution mechanisms and contain the resource/cost/latency fields required by A14.
  - Mutable cache freshness changes invalidate reuse; immutable/versioned sources retain cheap reuse.
  - Required archive failure leaves a recoverable pre-completion state and converges idempotently after storage recovers.
  - Route-specific budget tests prove operations are blocked only by the limits for side effects actually attempted.

### Luna implementation prompt — A19

```text
Work on A19 — Harden acquisition routes, terminal semantics, and artifact verification at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="acq-01"></a>
#### ACQ-01 — Preserve one verified submission identity across acquisition and mailbox queues

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0 / M / none. **Backlog:** A19.1; A20 mailbox configuration preflight.
- **Evidence and impact:** `_acquisition_handler` in `src/orchestrators/_workflow_queue_handlers/acquisition.py:288–316` queues both `email_requested` and `email_required`, sets `request_watermark=""`, and uses source identity/digest as `delivery_request_id`. `_mailbox_delivery_handler:370–373` therefore loses the watermark and often resolves `workflow_request_id=0`, disabling request-scoped rejection persistence. `record_deferred_mail_delivery_request` in `src/orchestrators/_report_download_orchestrator/workflow.py:1060–1122` correctly requires `email_requested` and creates a numeric durable request, but uses run start as submission time and does not expose this record to the queue. This is an observed contract mismatch; actual old-email misacquisition frequency is unknown.
- **Bounded implementation for Luna:** Extend the acquisition result with the durable mail request identifier and confirmed submission timestamp/reference. Emit a mailbox child only after verified `email_requested`, with the real request ID and the exact persisted watermark. Return an actionable identity/configuration hold for `email_required`. Version/adapt persisted queue payloads explicitly; legacy jobs with no verified request evidence must be held for reconciliation rather than pretending they were submitted. Keep existing side-effect deduplication, and define a separate explicit new submission generation for legitimate later resubmission without reopening a succeeded old request. Update `docs/workflows/mailbox-acquisition.md` and queue contract schemas.
- **Success criteria:** Zero mailbox jobs from identity-only `email_required`; every new mailbox job refers to one persisted verified submission; watermark/recipient/report identity round-trips unchanged; replay produces one form side effect and one mailbox job; a newer report submission cannot silently reuse the completed old request.
- **Validation:** Local queue integration: missing identity, static gate, verified submit, delayed receipt, old matching email, crash after durable submission, replay, and explicit later submission. Commands: `python -m pytest -q tests/test_workflow_queue_decomposition.py tests/test_report_download_orchestrator.py tests/test_workflow_control_orchestrator.py tests/test_state_service.py`; then `python scripts/ci/check_contract_schemas.py`. Include the normal acquisition → mailbox → verified artifact → ingest handoff through production orchestration with isolated state.

**Luna implementation prompt — ACQ-01 (copy/paste)**

```text
Implement ACQ-01 — Preserve one verified submission identity across acquisition and mailbox queues.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-02"></a>
#### ACQ-02 — Make IMAP reads non-mutating and message identities genuinely stable

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Priority / effort / dependencies:** P0 / M / ACQ-01 for request correlation, otherwise independent. **Backlog:** A19.7 (extends IMAP hardening).
- **Evidence and impact:** `_search_imap_messages`, `src/services/mailbox_acquisition_service.py:413–439`, opens a writable mailbox, uses sequence-number `search`/`fetch`, fetches `(RFC822)`, and saves the sequence number as `provider_message_id`. Sequence numbers can change after expunges; full RFC822 fetch can set the Seen flag. The contract describes these IDs as stable in `src/contracts/mailbox_acquisition.py:64–66`. `_adapt_email_message:697` trusts sender Date, while `_message_date_to_utc:819–828` substitutes current time for malformed Date. This can admit old messages as new. Protocol defects are observed; live server behavior was not probed.
- **Bounded implementation for Luna:** Use read-only SELECT/EXAMINE, UID SEARCH and UID FETCH with `BODY.PEEK[]` (metadata first when ACQ-04 lands), and provider/account/mailbox/UIDVALIDITY/UID-scoped IDs. Use IMAP INTERNALDATE for receipt time; retain header Date only as optional provenance. Add a versioned adapter for legacy sequence IDs that invalidates unsafe seen caches rather than equating them to UIDs. Report UIDVALIDITY change as cursor reset and continue within bounds.
- **Success criteria:** Polling changes no message flags; deleting an earlier message cannot change the identity of another message; mailbox/account collisions are impossible in fixture tests; invalid sender Date never becomes evidence of post-submission receipt.
- **Validation:** Protocol fake records IMAP commands and flags; test EXPUNGE, UIDVALIDITY rollover, two accounts with same UID, malformed Date, and old INTERNALDATE with recent sender Date. Add service-boundary tests and run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_state_service.py tests/test_workflow_control_orchestrator.py`; include no downstream ingest for an old email.

**Luna implementation prompt — ACQ-02 (copy/paste)**

```text
Implement ACQ-02 — Make IMAP reads non-mutating and message identities genuinely stable.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-03"></a>
#### ACQ-03 — Retrieve report mail without top-ten starvation or coarse-window false matches

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / ACQ-01, ACQ-02. **Backlog:** A19.7.
- **Evidence and impact:** IMAP only filters `SINCE` a calendar day and takes latest `max_results` (`mailbox_acquisition_service.py:407–425`), with no publisher/recipient/report filter. Gmail `_gmail_query:489–502` rounds a minute window to days, builds an ungrouped OR expression, and `_search_gmail_messages:347–360` reads one result page. Defaults are a 120-minute window and 10 results (`src/config/app.yaml:846–849`). Thus unrelated newer messages can hide a valid delivery; Gmail query scope needs explicit grouping proof. The production starvation rate is unmeasured.
- **Bounded implementation for Luna:** Pass verified request time into `MailboxSearchRequest`, compile explicit Gmail grouping `recipient AND time AND (publisher OR title OR report terms)`, and enforce an exact receipt window after retrieval. Apply recipient/sender/title metadata narrowing to IMAP. Use bounded pagination or UID batches, preferably persisting a request cursor; add a low-budget fallback for forwarded/alias-recipient deliveries only with strong publisher/report evidence. Do not use an unrestricted all-mail search or unbounded scan. Define a finite delivery retention/expiry horizon so late mail does not fall outside an arbitrary rolling 120-minute window.
- **Success criteria:** A requested report ranked after 25 unrelated messages is found within the configured scan budget; old and wrong-recipient fixtures are excluded; all retrieval work remains capped; a valid delayed message remains eligible until request expiry; search query grouping is exact in fake-provider tests.
- **Validation:** Replay recipient alias/forward, 25-message noise, page two result, old same-title message, late delivery, empty/very generic title, and budget exhaustion. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_mailbox_acquisition_config.py tests/test_workflow_control_orchestrator.py`. Collect scanned/fetched counts and correct-report precision/recall on frozen sanitized mail fixtures; target 100% expected match decisions in that fixture set.

**Luna implementation prompt — ACQ-03 (copy/paste)**

```text
Implement ACQ-03 — Retrieve report mail without top-ten starvation or coarse-window false matches.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-04"></a>
#### ACQ-04 — Rank message and attachment metadata before downloading or writing bytes

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / ACQ-02, ACQ-03. **Backlog:** A19.7.
- **Evidence and impact:** `_gmail_message_parts` downloads every named attachment (`mailbox_acquisition_service.py:592–608`); `_adapt_gmail_message:538–546` and `_adapt_email_message:700–708` materialize all eligible PDFs/ZIPs before `_filter_messages_after_watermark` and report affinity selection in `mail_report_acquisition_orchestrator.py:163–184`. Unrelated or old mail can therefore incur attachment fetch, decompression, and disk writes before exclusion.
- **Bounded implementation for Luna:** Add typed attachment references carrying provider ID, attachment ID/MIME path, filename, type and declared size. Return envelope/snippet/attachment metadata first. The generator ranks request affinity; the orchestrator asks the canonical mailbox service to fetch only eligible message bodies and top-ranked attachment references. Keep payload bytes out of workflow payloads and logs; preserve provenance and finite candidate/byte limits. Combine attachment and link affinity rules but do not introduce an LLM for metadata matching.
- **Success criteria:** Unrelated/pre-watermark messages cause zero attachment downloads or writes; a fixture with 10 noisy messages and one delivery fetches at most the selected report attachment(s); observable report selection is unchanged for existing valid fixtures; total bytes fetched decrease versus eager baseline on the frozen noise cohort.
- **Validation:** Protocol/service fakes count list/get/attachment calls and bytes; local temporary directory asserts zero artifacts for rejected metadata; compare eager baseline counters with new counters, including a filename-only correct report and generic-subject delivery. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_workflow_control_orchestrator.py tests/test_workflow_queue_decomposition.py`; complete one normal mailbox-to-ingest fixture.

**Luna implementation prompt — ACQ-04 (copy/paste)**

```text
Implement ACQ-04 — Rank message and attachment metadata before downloading or writing bytes.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-05"></a>
#### ACQ-05 — Preserve signed URLs and capture actual HTML link context

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0 / M / ACQ-04 for structured metadata; URL preservation can land first. **Backlog:** A19.7, with signed-link correction beyond its current wording.
- **Evidence and impact:** `_clean_url` globally `unquote`s URLs (`mailbox_acquisition_service.py:844–845`), which can turn encoded query delimiters into separators and change signed URLs. `_dedupe_strings:852–860` lowercases complete URLs; `select_mail_report_link_candidates` also deduplicates by complete lowercased URL (`mail_report_acquisition_generator.py:66–69`), although paths/query values can be case-sensitive. HTML anchors are collected without anchor text (`mailbox_acquisition_service.py:835–838`), while candidate context searches plain-text body only (`mail_report_acquisition_generator.py:59–74,181–195`). HTML-only opaque tracking CTAs can lose their report context.
- **Bounded implementation for Luna:** Preserve the literal navigable HTTP URL, decode HTML entities once through parsing, and normalize only scheme/host/default port for identity while preserving path/query case and encoding. Add typed link metadata with anchor text and a bounded nearby text excerpt, deriving evidence from that link rather than any report phrase anywhere in the message. Only unwrap known tracking redirects when an unambiguous encoded target exists and preserve the original URL/provenance; otherwise use normal acquisition safely. Keep sensitive signed parameters out of standard logs.
- **Success criteria:** Encoded delimiter, plus, token-case and repeated query fixtures reach acquisition with byte-equivalent URL semantics; two distinct case-sensitive asset URLs remain distinct; HTML-only legitimate report CTA is selected; unsubscribe/privacy/social CTAs are excluded even inside a report-delivery message.
- **Validation:** Local HTTP fixture rejects altered signatures and serves two case-distinct assets; HTML-only email includes one valid opaque report link and negative CTAs. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_http_acquisition_service.py`; add contract serialization checks and sanitized-log assertions.

**Luna implementation prompt — ACQ-05 (copy/paste)**

```text
Implement ACQ-05 — Preserve signed URLs and capture actual HTML link context.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-06"></a>
#### ACQ-06 — Verify and rank attachment PDFs before declaring acquisition success

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0 / M / ACQ-04, ACQ-07 bounds. **Backlog:** A19.2 and A19.7; reuse the shared PDF integrity work.
- **Evidence and impact:** `_materialize_attachment` writes any `.pdf` name or `application/pdf` bytes (`mailbox_acquisition_service.py:732–747`), and `_acquire_matching_attachment` returns the first `.pdf` artifact after broad subject/body checks (`mail_report_acquisition_orchestrator.py:436–498`). It does not structurally validate PDF bytes, rank filenames/attachment semantics, or verify source/report affinity. Route memory is promoted immediately after this (`:185–192`). A corrupt PDF or unrelated first attachment can appear successful before ingest rejects it. Canonical structural checks exist in `src/services/_pdf/text.py` around `validator_version="pdf-integrity-v1"`; use the public PDF service entrypoint, not its private helper.
- **Bounded implementation for Luna:** Use one deterministic affinity rank for attachment and link candidates, including filename/title/publisher/recipient/time. Verify each selected PDF through the canonical structural validator before route promotion/handoff. Quarantine bounded invalid candidates with typed reasons, continue to a lower-ranked eligible artifact, and abstain on ambiguous different-report ties. Use content hashes and attachment/MIME identifiers in output filenames to avoid same-basename overwrite. Keep verified local acquisition versus durable archive completion distinct.
- **Success criteria:** Zero success or route promotion for renamed HTML, empty/truncated/corrupt PDF, wrong-report attachment or ambiguous tie; correct report selected when a brochure precedes it; two same-basename PDFs retain separate content/provenance; verified report completes one ingest handoff.
- **Validation:** Real local tiny PDFs and corrupt fixtures, not mocked validation; multi-attachment mail with brochure then target; two ZIP members sharing basename; route-memory boundary fake asserts no promotion on failure. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_acquisition_ingest_handoff_orchestrator.py tests/test_report_download_orchestrator.py tests/test_state_service.py` plus the repository PDF validator tests identified by Luna before editing.

**Luna implementation prompt — ACQ-06 (copy/paste)**

```text
Implement ACQ-06 — Verify and rank attachment PDFs before declaring acquisition success.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-07"></a>
#### ACQ-07 — Enforce finite ZIP and attachment resource limits before decompression

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Priority / effort / dependencies:** P0 / S–M / ACQ-04 improves avoidance but is not required. **Backlog:** A19.7.
- **Evidence and impact:** `_materialize_zip_pdfs`, `mailbox_acquisition_service.py:754–785`, iterates every PDF member and calls `archive.read(member)` with no compressed/uncompressed byte, member, PDF count or ratio limits. `MailboxAcquisitionSettings` has no attachment limits. A large/bomb-like archive can consume substantial memory/disk and stop unrelated acquisition. This is an observed missing bound; no hostile live archive was examined.
- **Bounded implementation for Luna:** Define code-owned mandatory safe ceilings, with narrower operator limits if appropriate, for raw attachment bytes, archive member count, individual and cumulative uncompressed bytes, PDF count and compression ratio. Check declared sizes before reading, stream/decompress with a hard output limit to defend inaccurate metadata, reject encrypted/unsupported entries with stable candidate-level codes, write atomically only after validation, and clean partial files. Do not support recursive nested archives.
- **Success criteria:** Every configured resource bound is enforced before excessive allocation/write; oversized, highly compressed, malformed and encrypted fixtures yield explicit candidate failures; valid small ZIP still produces verified PDFs; rejecting one archive leaves no partial outputs and does not discard another eligible report candidate.
- **Validation:** Generate local archives for each exact-limit and limit+1 case, many empty members, repeated basenames, high compression, malformed archive and encrypted metadata; assert maximum bytes read/written and cleanup. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_mailbox_acquisition_config.py`; add a bounded mailbox-to-ingest success/failure pair.

**Luna implementation prompt — ACQ-07 (copy/paste)**

```text
Implement ACQ-07 — Enforce finite ZIP and attachment resource limits before decompression.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-08"></a>
#### ACQ-08 — Continue past candidate failures and suppress only the exact failed asset

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / ACQ-01 and ACQ-05. **Backlog:** A19.7.
- **Evidence and impact:** `run_mail_report_acquisition`, `mail_report_acquisition_orchestrator.py:239–278`, raises immediately when the first candidate has a retryable failure, skipping lower-ranked valid candidates. `_suppress_rejected_mailbox_candidates:716–730` suppresses message+host rather than exact URL; `_record_mailbox_candidate_rejection:770–786` stores host/error with a blanket seven-day expiry. SQLite uniqueness is request+message+host+reason (`src/services/_state_service/mail_delivery.py:265–270`). One bad CDN asset can therefore suppress the correct asset from the same email. Existing `test_mail_report_acquisition_stops_on_retryable_candidate_download_error` explicitly locks in first-transient abort behavior.
- **Bounded implementation for Luna:** Within a finite candidate/time/budget cap, continue after candidate-specific transient or permanent failures; immediately abort global authentication, budget or invalid-contract failures. Persist suppression by request+stable message identity+exact safe URL identity/hash+failure class; use retry-after/short backoff for transient and longer expiry only for stable permanent failure. Aggregate error evidence after all eligible candidates fail without nested hidden retries. Version/migrate rejection storage and adapt legacy host-only records so they cannot suppress unrelated URLs.
- **Success criteria:** First candidate timeout plus second valid PDF succeeds in the same bounded attempt; failed same-host URL never suppresses another URL; global budget/auth error causes zero further provider calls; a transient asset becomes eligible after its backoff; replay does not repeat a still-suppressed permanent URL.
- **Validation:** Update the first-transient test to new observable semantics; add same-host/different-path, identical URL from different message, expired suppression, global budget, all-failed aggregate and cap tests. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_state_service.py tests/test_workflow_control_orchestrator.py tests/test_workflow_queue_decomposition.py` and contract schema checks.

**Luna implementation prompt — ACQ-08 (copy/paste)**

```text
Implement ACQ-08 — Continue past candidate failures and suppress only the exact failed asset.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-09"></a>
#### ACQ-09 — Replace worker-blocking delivery waits with durable, bounded poll scheduling

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / L / ACQ-01–03 and ACQ-08. **Backlog:** A19 bounded recovery; reuse existing queue scheduling rather than creating a scheduler.
- **Evidence and impact:** The mailbox orchestrator loops and sleeps (`mail_report_acquisition_orchestrator.py:140–159,325–356`), with default 900-second timeout and 60-second interval (`app.yaml:848–849`). Within the loop, it continues passing original seen IDs instead of updated poll state (`:157,170–176`). `run_due_mail_delivery_requests` processes requests sequentially (`workflow_control_orchestrator.py:1612–1629`); retryable errors are immediately due again, discard new seen IDs, and always clear the existing cursor (`:1637–1653`). Thus waits can monopolize workers and repeat expensive reads; receipt latency/cost under production load remains unmeasured.
- **Bounded implementation for Luna:** Make each production mailbox job one bounded scan, atomically checkpoint evaluated-message/candidate outcomes and cursor, then defer through the canonical queue at `next_attempt_after_utc` with bounded backoff/jitter and request expiry. Reuse verified submission age; do not resubmit a form merely because mail is late. Distinguish unseen, inspected-with-retryable-candidate, permanently rejected, and successful message states so a blanket seen flag cannot discard a transiently failed valid link. Add claim/lease protection or use the existing canonical queue lease to prevent duplicate concurrent request polls. Keep CLI synchronous polling only as an explicitly bounded wrapper around the same one-scan operation.
- **Success criteria:** No production worker sleeps awaiting delivery; empty-inbox attempt returns after one bounded scan; request resumes after restart with cursor/outcomes intact; transient candidate is retried when due; ten delayed requests cannot serialize ten 900-second waits; concurrent workers cause one active request poll and one ingest handoff; final expiry produces a stable operator-actionable outcome.
- **Validation:** Fake clock plus real temporary queue/state: delayed mail after three polls, crash between fetch/checkpoint, transient asset, two competing workers, expiry, long delivery delay, and unrelated noise. Run `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_workflow_control_orchestrator.py tests/test_workflow_queue_worker_failures.py tests/test_workflow_queue_service.py tests/test_workflow_queue_decomposition.py`; replay the full local submission→deferred mail→artifact→ingest chain.

**Luna implementation prompt — ACQ-09 (copy/paste)**

```text
Implement ACQ-09 — Replace worker-blocking delivery waits with durable, bounded poll scheduling.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="acq-10"></a>
#### ACQ-10 — Account for actual mailbox work and measure the verified delivery funnel

**Primary canonical owner:** [A19](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / ACQ-01, ACQ-04 and ACQ-09. **Backlog:** A19.8–9; feed A14 economics, not a second controller.
- **Evidence and impact:** `_reserve_mailbox_read` reserves one mailbox read (`mailbox_acquisition_service.py:63–95`), but search can issue list/search plus many message and attachment gets (`:347–374,592–599`). Finalization records provider attempt count (`:199–207,221–228`), not actual operations/bytes; reservation of one can also precede two provider attempts on fallback (`:152–183`). Existing logs show message/candidate/poll counts but no end-to-end confirmed-submission→correct-delivery rate. Therefore nominal budget usage can understate work, and a form confirmation cannot establish actual delivery success. Production delivery baselines are unavailable in this review.
- **Bounded implementation for Luna:** Clarify the existing `mailbox_read` unit (logical scan versus external call); record both actual provider calls and bytes with correct budget reservations/finalization through the canonical authority, including failures and fallback. Enforce per-request ceilings before each external step, and map global exhaustion to durable defer without bypass. Add one sanitized funnel keyed by durable request ID: verified submission, message observed, matched candidate, PDF verified, archived/ingest handoff, expired, plus receipt latency and candidate rejection reason. Report `verified correct acquisitions / verified submissions` with fixed maturity window and pending denominator; do not count `email_required` or pending deliveries as successes. Reuse retained evidence/telemetry exports.
- **Success criteria:** Fake call counters equal ledger usage for list/get/attachment/fallback/failure paths; configured ceilings are never exceeded; all terminal funnel outcomes reconcile to persisted requests without double count; a frozen local cohort has 100% outcome accounting and measured p50/p95 latency/call/byte counts. A live improvement target must be set only after a sanctioned baseline; no invented uplift.
- **Validation:** Protocol fakes instrument every operation; temporary usage ledger tests exhaustion before attachment download, failed OAuth/provider call, fallback and replay idempotency. Export a synthetic cohort containing success, late/pending, false match, corrupt PDF and expiry; independently reconcile exported totals with SQLite. Run `python -m pytest -q tests/test_llm_usage_ledger_service.py tests/test_mail_report_acquisition_orchestrator.py tests/test_workflow_control_orchestrator.py tests/test_workflow_queue_evidence.py` and `python scripts/ci/check_contract_schemas.py`.

**Review validation status:** Source/contracts/config/backlog/tests inspected. Attempted `python -m pytest -q tests/test_mail_report_acquisition_orchestrator.py tests/test_mailbox_acquisition_config.py`; it did not execute because the available Python environment lacks `pytest` (`No module named pytest`). No live Gmail/IMAP/browser/form calls or source modifications were made. The commands above are future implementation checks, not claimed passing checks.

**Luna implementation prompt — ACQ-10 (copy/paste)**

```text
Implement ACQ-10 — Account for actual mailbox work and measure the verified delivery funnel.
Objective: Deliver the verified behavior specified immediately above under canonical A19.
Source: docs/backlog/A-autonomy.md, technical slice ACQ-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A19 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
 
## A20. Prove clean-room capability readiness before first external work

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** none; outcome specification stands alone.

- **Baseline:** Profiles, path/LLM/prompt preflight, browser-doctor, dependency locks and canaries exist, but not one complete profile-derived capability proof. Path checks can create directories and write/delete fixed-name probes; successful policy preflight persists a matrix. These are reversible local probes, not a zero-local-write doctor. Distinguish no default external writes from uniquely scoped local probe/output writes and retain missing/skipped prerequisite evidence.
- **Target behaviour:** One capability doctor with no default external writes resolves exact intent/profile stages and capabilities before costly/mutating workflow work. Explicit local probes/proof artifacts are uniquely scoped, cleaned or declared and safe under concurrency. It distinguishes `ready`, `degraded-but-supported`, `not_required`, `not_checked` and `blocked`, retaining safe remediation and configuration/policy/build identity without exposing/changing secrets.
- **What to implement, in order:**
  1. Extend the existing pipeline-preflight contracts and orchestrator rather than adding a parallel health framework. Derive required checks from the canonical workflow/queue registry, selected run profile, planned side effects, and generated capability manifest; a stage cannot start if a required capability is absent from the proof.
  2. Add deterministic local probes for Python/locked-package compatibility, required imports and subprocess tools, configured font/template/prompt/schema assets, PDF/render/OCR availability, browser package/runtime compatibility, writable paths plus configurable free-space floor, and every canonical SQLite store's migration level, integrity, foreign keys, and bounded lock/write probe. Probes may create only uniquely named temporary files/transactions and must clean them up. Use uniquely named cleaned local probes and explicit write ownership; writability is not SQLite schema health/lockability. Consume existing R5 dependency-lock proof rather than recreate lock tooling.
  3. Add opt-in bounded live probes for the exact external capabilities selected by the profile: Drive list/read and optional archive-write authority, LLM model/structured-output compatibility, vector-store access, mailbox read/search, browser launch/network, and WordPress schema/auth/readback. Use zero-write/read-only operations wherever the provider supports them; any write probe must be explicitly enabled, budgeted, uniquely scoped, verified, and reversed.
  4. Reconcile operator policy before work: active price-card attestation, budget authority/ledger availability, source and target identity, publication approval mode, queue controls, recovery gates, and required secret *names* without ever printing values. Make `not_checked` blocking for a required capability when a live run is requested.
  5. Expose the same report through CLI and operator UI, with a bounded summary plus a retained detailed artifact. Every blocker must name the failed stage/capability, stable error code, safe evidence, exact next command/config key, whether automatic repair is prohibited, and the command to rerun the same proof.
  6. Prove the workflow from clean supported Windows and Ubuntu environments using the hash-locked install, empty runtime stores, a copied value-free local overlay, and sandbox/read-only credentials. Keep the ordinary CI lane provider-free and run live probes only behind the existing guarded integration controls.
- **Acceptance criteria:**
  - For every registered runnable intent/profile, the doctor lists all required stages and capabilities with no required stage left `not_checked`; manifest/registry drift fails a deterministic test.
  - Clean supported Windows and Ubuntu runs install from `requirements.lock`, initialize/migrate empty stores, resolve all assets/tools, and reach a retained `ready` or explicitly supported `degraded-but-supported` proof without source-code or committed-config edits.
  - Missing/wrong binary, stale schema, corrupt database, insufficient disk, locked store, incompatible browser, missing price, absent credential name, wrong provider model, denied Drive/mailbox/WordPress capability, and TLS/clock failure each block before the affected external/costly operation with one actionable stable code.
  - A required live capability cannot inherit a green result from a skipped probe. Offline planning remains available and labels live capabilities `not_checked` without pretending the workflow is executable.
  - Default execution performs zero provider/model/browser/mailbox/Drive/WordPress writes, logs no secret values or submitted/source content, leaves no probe artifacts, and produces identical ordered output for identical environment state.
  - Tests cover the capability matrix, local probe cleanup, redaction, profile-specific omission, live-guard behavior, and proof invalidation when configuration, policy, build, dependency, schema, or tool identity changes; canonical setup/configuration/troubleshooting docs carry the one supported procedure.

### Luna implementation prompt — A20

```text
Work on A20 — Prove clean-room capability readiness before first external work at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
## A21. Establish a representative first-attempt end-to-end reliability SLO

**Canonical status:** Active as of the archived 2026-10-08 reconciliation. **Mapped technical slices:** `ING-01`, `ING-02`, `ING-04`, `ING-05`, `ING-06`, `ING-07`, `SYS-01`, `SYS-02`, `SYS-03`, `SYS-04`, `SYS-05`, `SYS-06`, `SYS-08`, `SYS-09`, `SYS-10`, `CODE-01`, `CODE-02`, `CODE-03`, `CODE-06`, `CODE-07`, `CODE-08`, `CODE-09`, `ART-01`, `ART-02`, `ART-03`, `ART-04`, `ART-05`, `ANA-02`, `ANA-07`, `GRD-01`, `GRD-02`, `GRD-03`, `GRD-04`, `GRD-08`, `VER-01`, `VER-02`, `VER-03`, `VER-04`, `VER-05`, `VER-07`, `VER-09`, `ARCH-A`, `ARCH-C`, `ARCH-H`.

- **Current scoped evidence (through 2026-10-08):** Semantic validation requires attributable verdicts and quotes; retryable execution errors reach bounded queue retries; OCR text cache identity binds to derived PDF checksum/extractor, and inconsistent cached PDF-text provenance is rejected (`bafd72ed`). Queue changes reconcile expired outbox leases and reject incompatible idempotency-key reuse (`207d6213`). Signal publication now retains frozen candidate manifests with checksum/readback and report-attribution fixes (`296afecb`, `2e6eae39`, `83a8d250`). Focused tests were added, but no fresh exact-HEAD full-graph, external-readback or editorial-quality acceptance was observed.

- **Baseline:** Queues/checkpoints/lineage, first-pass/recovery telemetry, final-package/readiness binding and approved idempotent publication exist. The historical `bfab37bbd1e4c194c027f14dd54817fb61f940a6` 2/20 result is no longer the latest full-cohort measurement. The [October 2–3 full20 frozen-source run](../../docs/quality/reliability-cohort-20260927-grounding/full20-grounding-readiness-20261002/measurement.json), producer `23fec7388553041aabcc3e1e0775abb559c6695d`, records 18 final validations/packages, 16/20 readiness passes (80%), four typed failures, 720 calls, estimated $1.321959, 8/20 bounded repairs and zero operator interventions. The subsequent [selected-four regression](../../docs/quality/remaining-four-finalization-20261003/measurement.json), producer `9466f4c0b718c691817a820793b4fa97ac5d8040`, records all four former failures passing validation/readiness with 134 calls. Publication was disabled in both. Combining those revisions cannot prove a single-revision 20/20 result. Neither lane proves current-HEAD fresh discovery/acquisition, no-repair conversion, human acceptance or approved publish/readback/replay. A21 stays Active; E13 owns item-scoped repair and E11 remains a scoped structured-validity milestone. Current local regression coverage verifies bounded explicit requeue and terminal handling of final-attempt lease expiry; it does not add a fresh full-graph replay or change the retained cohort results.
- **Current scoped evidence — 2026-11-01:** The provider-free authority/contract slice adds exact verified source identity, serialized authority snapshot reentry, canonical verified analytics projection, and cross-report source-validation eligibility. The local CPython 3.12 suite passed 8,360 tests with coverage floors, configured static gates, mutation 67/68 at existing thresholds, and the retained quality comparator passing. This strengthens the lineage/reliability contract but does not measure first-attempt conversion, live report quality, recovery rate, operator intervention, or publication readback; A21 remains Active and no reliability improvement is claimed.
- **Target behaviour:** A frozen representative program measures the probability that a newly admitted source reaches an immutable `awaiting_review` package on its first submitted workflow attempt, with no operator repair, cohort substitution, ungoverned retry, or reuse of derived editorial artifacts. After explicit approval, the ready subset reaches authenticated sandbox readback and a zero-write replay. Failures remain visible in the denominator and drive shared, publisher-agnostic prevention work.
- **What to implement, in order:**
  1. Preserve implemented first-attempt/first-pass/recovery/operator/replay classifications and reconcile them with immutable final-package/report-scoped readiness. Fill missing attribution rather than build another scorecard or count internally repaired success as first-pass.
  2. Freeze a stratified cohort by reusing the A18 discovery corpus, P6 editorial cohorts, and retained acquisition-route evidence where identities remain compatible. Cover direct PDF, report-page extraction, browser, gated/mailbox, on-site capture, short/long, native/OCR, data-heavy/narrative, multi-publisher, and visual/no-usable-visual cases; add only missing strata and never select or replace members based on generated outcome.
  3. Run two bound lanes on the exact implementation SHA: a deterministic provider-free replay of retained external-boundary fixtures for the whole queue graph, and a controlled live/sandbox lane from real discovery/acquisition through source ingest, analysis, render, analytics projection, publication readiness, Signal/Briefing opportunity where eligible, explicit approval, WordPress publication, authenticated readback, and identical-package replay.
  4. Complete missing cohort-bound stage/attempt/usage/intervention and queue-health joins using existing reliability entities/transitions/Pareto. Retain exact cohort/configuration/policy/build/fixture identity and denominator/availability; unavailable attribution is never zero.
  5. Preserve the selected-four corrections, then rerun the unchanged full20 on one promoted revision before assigning a current failure Pareto. Fix only reproduced shared causes at their owner; never reimplement proven fixes, relax gates/retries, delete failed members or combine revisions into synthetic 20/20 success. Confirm previously failing processes first, then the complete required cohort.
  6. Add a release-facing SLO check with separate deterministic and controlled-live dispositions. Test both default manual approval and the *separately opted-in* `autonomous_mvp` policy-gated approval through the canonical ledger and isolated sandbox readback. Enabled code is **not** proof of public auto-publication safety: reconcile P6 editorial and E15 visual acceptance before permitting unattended public writes.
- **Acceptance criteria:**
  - The frozen cohort and stratum manifest are hash-pinned before execution, every admitted member remains in every denominator, and derived report/editorial/crop/readiness caches are empty at start; only explicitly declared immutable source/route fixtures may be reused.
  - The provider-free full-graph replay completes **100%** of eligible entities to the expected terminal state with zero orphan jobs, lost outbox events, stale-lease commits, duplicate effective side effects, or unclassified failures.
  - In the controlled live lane, at least **95%** of valid admitted sources reach `awaiting_review` on the first submitted attempt without operator intervention, at least **90%** pass publish readiness without targeted editorial regeneration, and **100%** reach a typed terminal state within configured bounds. Source-invalid/rights/credential blockers are reported separately but remain in the intake funnel.
  - After checksum-bound approval (manual by default; automatic only in the explicitly enabled policy lane), **100% of publish-ready admitted packages attempted against the healthy sandbox** receive authenticated metadata/content/media readback, and replaying identical package requests performs zero WordPress post writes; target outages remain explicit unavailable evidence, not a pass.
  - Policy-enabled approvals fail closed on warnings, stale/changed packages, unsupported or unresolved claims, incomplete assets, missing no-override provenance and disabled configuration. Before public unattended writes, document the release decision and prove or enforce holds for unresolved P6/E15 acceptance; deterministic readiness alone is not independent human quality acceptance.
  - Stage results identify first-pass, internally repaired, retried, operator-requeued, and permanently held outcomes separately with exact calls/tokens/cost/duration; no successful retry rewrites the original first-attempt result.
  - Each promoted fix improves the compatible cohort's first-attempt conversion or cost/time-to-terminal without reducing source fidelity, editorial P6 scores, E15 crop acceptance/coverage, acquisition recall, or publication safeguards; the final evidence is bound to one exact SHA and the release surface.

- **Current scoped evidence — 2026-12-16:** The fresh Activate/Capgemini pair on `dd73ff65d0f007d52d4640737220708855b89799` ended 0/2 publication-ready, with 808 provider calls, estimated $1.055929 and 5,792.281 seconds combined. Activate exhausted repair after a successful optional-period removal was discarded with a rejected multi-target candidate; Capgemini stopped when a structured-output repair supplied paraphrased provenance instead of exact public-text bindings. The original source and retained candidate replays identify the respective handovers; neither automated readiness nor independent quality acceptance is established. These findings do not close A21.

- **Follow-up scoped evidence — 2026-12-19:** The fresh isolated pair at `57b058fc32e720d623a6d7b5b179fb1577a719c4` ended 1/2 automatically ready: Activate passed after one bounded repair (611 Luna calls, estimated $0.699824, 3,980.422 seconds), while Capgemini failed `artifact_final_insight_coverage_invalid` (143 calls, $0.299876, 1,532.906 seconds). There were no publication writes; the user's ZIP was restored and hash-checked. Activate's principal cited chart relationships were inspected against physical PDF pages, but repetition and absent signals/quotes remain editorial limitations and a complete independent acceptance is not claimed. Capgemini first repaired an actually missing quick-commerce proposition; the subsequent review flagged the lack of a general directional-guidance caveat within a specific insight, although its survey context and unstated item base were already stated. The original challenge confirmed that gap. One retained-input replay with a materiality-aware instruction refuted it, while a second full-context replay confirmed it, demonstrating instability. That challenge input repeated nine canonical facts as JSON inside the final insights as well as supplying the complete facts separately. Two replays with only those exact duplicate copies removed refuted the caveat gap; a separate retained-input control still confirmed the genuinely missing quick-commerce proposition. These component outcomes do not establish end-to-end success or general reliability. The challenge now keeps all canonical facts and public text while omitting only exact canonical fact copies from its insight input; nonidentical evidence is retained. A fresh failing-report run and independent audit are still required. A21 remains active.

- **Further failing-report evidence — 2026-12-19:** A fresh Capgemini-only run on `da6fed79a6899efa13d2db6f9b3056e0ea87a7e4` again failed `artifact_final_insight_coverage_invalid` after one targeted rewrite (154 Luna calls, estimated $0.334561, 1,694.359 seconds); no publication write occurred and the ZIP was restored and hash-checked. The post-repair reviewer alleged two missing qualifications: a study-wide directional caveat for switching statistics and a disclaimer on the quick-commerce interviewee's organizational affiliation. The latter was explicitly present in the insight, and the independent challenger quoted and refuted it; because another gap was confirmed, the mixed-verdict handoff retained the original negative assessment. Two unchanged-input repeats of the coverage reviewer disagreed on report completeness, demonstrating instability. With an instruction to reread the entire public insight and judge the materiality of general study-wide caveats, two repaired-roster probes and a further exact-prompt replay returned complete. Both an earlier probe and an exact-prompt control on the original roster still reported the genuinely absent quick-commerce proposition. These limited component replays are not an end-to-end pass. The coverage prompt now includes that clarification; all population, measurement, attribution, timeframe and forecast protections remain. The mixed-verdict handoff and independent premium-quality acceptance still require investigation; A21 remains active.

### Luna implementation prompt — A21

```text
Work on A21 — Establish a representative first-attempt end-to-end reliability SLO at the current MarketLense HEAD.
Owner specification: docs/backlog/A-autonomy.md; canonical status: CONSOLIDATED_TODO.md.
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
 
<a id="ing-01"></a>
#### ING-01 — Refill ready queue work while long analysis jobs are running

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three implementation slices; ING-09 should land before materially increasing provider concurrency. **Owner:** workflow supervisor; implement as an A21 performance subtask. D1 remains deferred: no new DAG engine or deployable.

**Evidence and impact:** `src/orchestrators/workflow_supervisor_orchestrator.py:218–281`, `_run_worker_batches_parallel()`, constructs a fixed candidate list and dispatches at most `max_jobs_per_queue` jobs from each queue during a pass. A downstream queue marked idle stays inactive throughout the pass even if upstream work subsequently enqueues its inputs. Retained `docs/quality/frozen-five-ingestion-performance-baseline-20261004-queue-configured.json`, `telemetry.queue_concurrency` and timing rows, shows cap=5, observed=1 and source-ingest waits up to approximately 896 seconds. **Confirmed:** fixed-pass scheduling and retained observations. **Hypothesis:** work-conserving refill materially reduces cohort time; increasing limits alone is not proven to do so.

**Luna implementation:** (1) Add a provider-free scheduling fixture with five ready sources, slow analyses, fast render/readiness jobs and a child becoming ready after an idle probe. (2) Replace the precomputed dispatch snapshot with bounded round-robin refill of ready queues; recheck an idle queue only after a completion/outbox materialization can have created work. Preserve durable queue worker limits, total-job allowance, lease uniqueness and runtime stop. (3) Add ready/running/idle/dispatch-gap counts to existing telemetry, then benchmark unchanged workloads before selecting defaults.

**Success criteria:** Identical job identities, terminal outcomes and zero publication writes; configured cap=1 remains serial; configured cap=3 actually overlaps independent jobs without exceeding three. Provider-free cohort median time improves at least 25% over five repeated equivalent runs; promote a production default only after compatible retained/live evidence passes all existing quality gates.

**Validation:** `python -m pytest -q tests/test_workflow_supervisor_parallelism.py tests/test_workflow_supervisor_orchestrator.py tests/test_workflow_control_supervisor.py`; extend those tests with idle-to-ready transitions, failure, budget defer and runtime exhaustion. Reuse `scripts/quality/benchmark_ingest_parallelism.py`; a supervisor fixture benchmark must separately report scheduler time because that existing benchmark alone does not validate supervisor dispatch.

**Luna implementation prompt — ING-01 (copy/paste)**

```text
Implement ING-01 — Refill ready queue work while long analysis jobs are running.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-02"></a>
#### ING-02 — Bind extracted OCR text to the derived OCR artifact identity

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

**Priority / effort / dependencies:** P0; S–M, two slices; none. **Owner:** report-source cache. Targeted correctness extension to closed E7/E9; those closures do not prove this subsidiary cache is fresh.

**Evidence and impact:** `src/generators/_report_source_generator/source_loading.py:330–345`, `_load_text()`, uses `text_cache_key(runtime.md5, runtime.settings)` for both native and `ocr_text` extraction. `src/generators/report_generation_shared.py:141–153` includes original MD5 and extraction limits, but no derived OCR PDF/prompt/model identity. By contrast `src/generators/pdf_text_ocr_generator.py:92–103` invalidates the OCR response/PDF on prompt/model changes. **Confirmed cache-key mismatch:** a newly generated OCR PDF can therefore encounter an older matching `ocr_text` cache for the same original source. Frequency and real affected reports are unmeasured.

**Luna implementation:** (1) Extend the source-cache binding input to carry a canonical analysis-artifact checksum or OCR aggregate compatibility hash. Keep native extraction keyed to original content. (2) Version the OCR-text key to include derived artifact identity plus extractor generation/limits; do not merely include the path. Invalidate legacy OCR-text entries through the version transition while retaining native cache reuse. Record identity/hash and hit/miss reason without source text.

**Success criteria:** Same original PDF with two different valid OCR outputs always returns the matching current text; changing OCR prompt/model/policy invalidates only incompatible derived text. An unchanged OCR artifact performs zero extra OCR/model calls and no redundant extraction.

**Validation:** `python -m pytest -q tests/test_report_source_generator.py tests/test_prompt_family_minimal_execution.py`; add fixtures containing original PDF A, OCR output A1 and A2 with distinct page text, same original MD5, and a legacy cache. Exercise the real cache reader/writer and canonical source preparation with fake PDF/model service boundaries. Check downstream page spans against the new OCR output.

**Luna implementation prompt — ING-02 (copy/paste)**

```text
Implement ING-02 — Bind extracted OCR text to the derived OCR artifact identity.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-04"></a>
#### ING-04 — Recover weak pages without OCRing every healthy page

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; L, four independent slices; ING-02/ING-03. **Owner:** PDF OCR and report source preparation. New bounded efficiency/correctness extension; preserve the existing native-first policy and canonical PDF boundary.

**Evidence and impact:** `src/generators/_report_source_generator/text_validation.py:267–374` samples native confidence and requests OCR at document level. `src/generators/pdf_text_ocr_generator.py:170–199` splits the entire source and loops all chunks; no selected-page set is supplied. **Confirmed:** fallback is full-document despite the `native_first_selective` policy name. **Hypothesis:** mixed native/scanned reports lose weak pages when sampled pages look healthy, or incur unnecessary full OCR when fallback triggers. Do not promise improvement on fully scanned documents.

**Luna implementation:** (1) Retain per-page native availability/confidence for the actual extracted range, with explicit unevaluated pages. (2) Add an optional ordered page-selection contract to canonical OCR splitting; preserve source page numbers when grouping sparse pages. (3) Merge validated OCR only for selected weak pages with native text for healthy pages; create a page-preserving analysis artifact rather than renumbering into a shorter document. (4) Keep full-document OCR for explicit `always` or truly wholly unreadable sources. Gate any selection algorithm change on the retained mixed-PDF corpus.

**Success criteria:** A 20-page fixture with two unreadable content pages sends only those two pages to OCR, retains all 20 provenance positions and healthy text unchanged. OCRed-page count decreases by at least 80% on that fixture, while all labelled recoverable evidence remains available; fully scanned fixture coverage is unchanged. Duplicate/out-of-range OCR pages fail closed.

**Validation:** `python -m pytest -q tests/test_report_source_generator.py tests/test_openai_ocr_service.py tests/test_claim_validation_source_pages.py`; extend fixtures with interleaved scans, intentionally blank pages, nonconsecutive weak pages and rotated pages. Run `python scripts/ci/check_pdf_candidate_benchmark.py` plus affected source-to-selection replay to prove crop/source coordinates still refer to the original PDF.

**Luna implementation prompt — ING-04 (copy/paste)**

```text
Implement ING-04 — Recover weak pages without OCRing every healthy page.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-05"></a>
#### ING-05 — Persist validated OCR chunks before later chunks can fail

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three slices; ING-02; ING-04 optional. **Owner:** OCR artifact reuse. Extension to closed E9; no additional hidden retry loop.

**Evidence and impact:** `src/generators/pdf_text_ocr_generator.py:194–304` accumulates chunk results in memory; aggregate cache writing occurs only after all chunks and PDF rendering finish at approximately lines 312–344. If a later chunk/provider call or final rendering fails, successful earlier chunk responses have no reusable per-chunk artifact. **Confirmed reuse gap;** actual wasted cost is not measured.

**Luna implementation:** (1) Define a versioned chunk result with source content identity, selected source-page range/set, chunk bytes hash, prompt/policy/model/schema identity, validated mapped pages and usage reference. (2) Atomically materialize a chunk only after schema and source-page mapping validate; before each chunk call resolve an exact compatible result. (3) Assemble only a complete ordered chunk set, then render through the current service. Keep retries with orchestrators and leave partial work visibly incomplete; do not mark an aggregate cache hit from incomplete chunks.

**Success criteria:** On a three-chunk fixture failing at chunk three, replay performs no provider call for chunks one/two and produces the same canonical aggregate/page provenance after chunk three succeeds. Changed prompt/model/chunk bytes invalidate affected results; interrupted writes or duplicate/missing page output never become reusable. Cost/usage attribution counts first-run and replay calls once each.

**Validation:** `python -m pytest -q tests/test_report_source_generator.py tests/test_openai_ocr_service.py tests/test_prompt_family_minimal_execution.py`; inject failures through the public OCR client and render service, not private helper patching. Test corrupt sidecars, atomic-write interruption, invalid page maps and final-render-only retry. Compare provider-call counts and output hashes before/after on an unchanged local source.

**Luna implementation prompt — ING-05 (copy/paste)**

```text
Implement ING-05 — Persist validated OCR chunks before later chunks can fail.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-06"></a>
#### ING-06 — Reject inconsistent cached PDF-text provenance instead of silently dropping pages

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

**Priority / effort / dependencies:** P0; S–M, two slices; none. **Owner:** source-cache contract validation; surgical correctness extension to E7/E9 and R3.

**Evidence and impact:** `src/generators/_report_source_generator/cache_io.py:95–127`, `_adapt_cached_text()`, accepts numeric counts/density without consistency/range/finite checks and silently skips malformed page entries. `src/generators/report_source_cache.py:108–124` treats any non-None adapted value with the key as a hit. `src/contracts/pdf_text.py:13–64` dataclasses describe page/count semantics without runtime validators. `src/orchestrators/report_analysis_orchestrator.py:488–499` uses retained pages as grounding spans. **Confirmed:** a malformed cache can be reused with missing/invalid provenance even when top-level text/counts look valid; runtime frequency unknown.

**Luna implementation:** (1) Implement deterministic semantic validation of supported source-cache versions: integer nonnegative counts, finite nonnegative density, `char_count == len(text)`, positive unique ordered page numbers within the known source range and valid page texts. Account for legitimate text truncation explicitly; do not require concatenated page text to equal truncated global text. (2) Invalid/incomplete current-version caches become a reasoned cache miss and are regenerated through canonical extraction; older caches lacking optional pages must follow an explicit compatibility policy, not silently masquerade as fully provenance-capable. Apply analogous finite/range checks to PDF info/contents adapters.

**Success criteria:** Every malformed fixture is rejected or adapted explicitly; none yields a false hit or unsupported page span. Valid current entries reuse with zero PDF/model calls. Legacy adaptation is deterministic and documented, preserving legitimate truncated text semantics.

**Validation:** `python -m pytest -q tests/test_report_source_generator.py tests/test_claim_validation_source_pages.py tests/test_source_identity_provenance.py`; table-driven cache fixtures for duplicate/negative/out-of-range pages, NaN density, mismatched count, malformed page object, valid truncation and older schema. Replay downstream grounding with a real valid cache and prove stable source spans.

**Luna implementation prompt — ING-06 (copy/paste)**

```text
Implement ING-06 — Reject inconsistent cached PDF-text provenance instead of silently dropping pages.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ing-07"></a>
#### ING-07 — Stop launching artifact work once a required artifact has failed

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, two slices; none. **Owner:** analysis artifact scheduler. Targeted cost extension to existing bounded batches, not generic concurrency infrastructure.

**Evidence and impact:** `src/orchestrators/_report_analysis_orchestrator/artifact_batches.py:76–107`, `_execute_artifact_step_batch()`, eagerly submits every task; it collects all future outcomes, then calls `cancel()` only after `as_completed()` has exhausted them. **Confirmed:** that cancellation cannot prevent queued provider work by that point. A failed required artifact can consequently be followed by avoidable calls. Savings depend on failure frequency and batch shape; not measured.

**Luna implementation:** (1) Submit at most the effective worker count and refill as results arrive, preserving stable output key semantics. (2) On the first required failure, stop refill and cancel futures that have not started; allow already-running boundary calls to finish safely and account for their usage. Surface the original typed failure and retain validated completed-family artifacts through existing materialization; do not claim interruption of active HTTP requests. (3) Preserve the sequential path and existing retry ownership; clarify any genuinely optional task before excluding it from fail-fast policy.

**Success criteria:** With eight tasks and two workers, an immediate required-task failure causes no provider call from a task still unscheduled when the failure was observed. Maximum concurrency stays two; successful batches retain exact output/schema/provenance. Already-started calls are accounted, and no incomplete batch is promoted.

**Validation:** `python -m pytest -q tests/test_report_analysis_orchestrator_decomposition.py tests/test_artifact_parallelism_benchmark.py tests/test_artifact_generator.py`; add event-controlled fake external clients covering first/last failure, simultaneous completion, cancellation and successful out-of-order responses. Reuse `scripts/quality/benchmark_artifact_parallelism.py` for no-failure output/time parity and a failure lane reporting avoided calls.

**Luna implementation prompt — ING-07 (copy/paste)**

```text
Implement ING-07 — Stop launching artifact work once a required artifact has failed.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ING-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-01"></a>
#### SYS-01 — Preserve effective configuration across the entire acquisition-to-publication graph

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P0. **Effort:** M. **Depends on:** none. **Backlog:** A18/A19/A21 implementation detail; complements existing downstream configuration-isolation work.

**Evidence / diagnosis (confirmed):** `src/orchestrators/_workflow_queue_handlers/acquisition.py:153-415` loads discovery, acquisition and mailbox settings with `ConfigLoadRequest(path="")`. Its child payloads omit `config_path`; `src/orchestrators/acquisition_ingest_handoff_orchestrator.py:135-158` carries only acquisition route in attributes. Conversely, `_workflow_queue_handlers/report_pipeline.py:370-376` and `analytics.py:187-188` honor a carried configuration path. An isolated acquisition job can therefore enter default stores/settings before the already-fixed downstream isolation takes effect. A path alone also does not pin mutable configuration between workers.

**Implementation for Luna:** Add a versioned, non-secret effective-configuration reference/hash to the common queue envelope, with an adapter for legacy payloads. Resolve it through the configuration service, verify compatibility before external I/O, and propagate it through discovery, acquisition, mailbox, verified handoff and all children. Retain immutable public settings/provenance or reject incompatible drift; continue resolving credentials through the canonical service. Extend the existing isolation test rather than create another configuration loader.

**Success criteria:** Every child preserves the effective configuration identity. A temporary-config full graph touches only its designated databases/artifact roots; drift fails before any provider or storage write. Default CLI behavior remains supported through an explicit legacy adapter.

**Validation:** Extend `tests/test_workflow_queue_config_isolation.py` and `tests/test_acquisition_ingest_handoff_orchestrator.py` with two distinct temporary configurations, service-boundary fakes and a mid-run configuration change. Run `python -m pytest -q tests/test_workflow_queue_config_isolation.py tests/test_validation_queue_lineage.py tests/test_acquisition_ingest_handoff_orchestrator.py`; run the contract snapshot gate after contract migration.

**Luna implementation prompt — SYS-01 (copy/paste)**

```text
Implement SYS-01 — Preserve effective configuration across the entire acquisition-to-publication graph.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-02"></a>
#### SYS-02 — Maintain real lease ownership throughout long-running workflows

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P0. **Effort:** M. **Depends on:** none. **Backlog:** A21/R2. Separate from CODE-01/02 attempt exhaustion and ING supervisor throughput.

**Evidence / diagnosis (confirmed gap; outage manifestation conditional):** `workflow_worker_orchestrator.py:56-172` executes the handler synchronously, never calls the existing `heartbeat_workflow_job`, and passes its same `now_utc` to claim, start and completion. The supervisor passes its start timestamp to every worker (`workflow_supervisor_orchestrator.py:289-304`). Its singleton lease is acquired once and not renewed, while the parallel loop waits for running futures beyond its dispatch deadline (`:238-282`). Base supervisor lease is 180 seconds, but report-stage leases and handlers are much longer (`src/config/app.yaml:961-977,1050-1061`). A second supervisor/reaper can reclaim still-active work; frozen time can let an expired worker appear current.

**Implementation for Luna:** Use an injectable clock whose production value advances. Renew worker and singleton leases at bounded intervals while work is active; keep I/O in queue services and heartbeat ownership in orchestrators. Detect lease loss and stop new irreversible/provider operations at safe boundaries. Do not change at-least-once delivery or manufacture exactly-once guarantees. Enforce a dispatch deadline separately from an honest drain duration.

**Success criteria:** No worker commits against an expired/reassigned lease; long healthy jobs retain ownership; a second supervisor stays busy until the first exits or genuinely loses ownership. Crash recovery still works after renewal stops.

**Validation:** Extend `tests/test_workflow_supervisor_orchestrator.py`, `tests/test_workflow_control_supervisor.py` and `tests/test_workflow_queue_worker_failures.py` using clock/service seams and a blocking controlled handler. Exercise elapsed lease, heartbeat failure, owner replacement, exception cleanup and process-loss recovery. Run these focused suites plus `tests/test_workflow_supervisor_parallelism.py`.

**Luna implementation prompt — SYS-02 (copy/paste)**

```text
Implement SYS-02 — Maintain real lease ownership throughout long-running workflows.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-03"></a>
#### SYS-03 — Give maintenance queues explicit capability semantics before enabling them

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P0. **Effort:** L split into one adapter per PR. **Depends on:** SYS-01/02 for enabled execution. **Backlog:** A21/R2; architecture documentation already acknowledges unmigrated adapters.

**Evidence / diagnosis (confirmed):** `_workflow_queue_handlers/registry.py:173-196,374-442` defaults maintenance registrations to `_verified_reference_handler`. `shared.py:177-206` accepts nonempty reference/hash strings and returns `output_verified=True`, without opening/verifying them or executing repair, retention, reconciliation or evidence generation. This is a documented compatibility bridge, not proof those domain actions are implemented.

**Implementation for Luna:** First mark each registry capability as operational or reference-only and reject newly requested operational maintenance for reference-only adapters with an actionable typed hold. Preserve intentional compatibility reads. Then wire existing canonical orchestrators individually, starting with `artifact_repair` and `public_render_repair`; only enable a queue after its observable domain effect, checkpoint, retry policy and downstream handoff are tested. Do not invent a generic DAG or parallel repair subsystem.

**Success criteria:** Operational repair/maintenance never reports success merely because strings exist. Every enabled adapter performs and verifies its declared effect; unavailable adapters remain explicit, without provider calls or dropped requests.

**Validation:** Extend `tests/test_workflow_queue_registry.py` and `tests/test_workflow_queue_architecture.py` with capability matrix, missing/corrupt artifact and real local repair fixtures. Run both plus `tests/test_workflow_queue_service.py`; run lineage/minimum-execution tests for repair adapters. Update the canonical asynchronous-queue documentation after capability changes.

**Luna implementation prompt — SYS-03 (copy/paste)**

```text
Implement SYS-03 — Give maintenance queues explicit capability semantics before enabling them.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-04"></a>
#### SYS-04 — Hash and identify each stage's actual output, rather than reuse the source PDF hash

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** SYS-03 for maintenance semantics. **Backlog:** A21/E13/R2.

**Evidence / diagnosis (confirmed):** `_workflow_queue_handlers/report_pipeline.py:593-605` returns an HTML output reference when present, but `output_content_hash=source_hash`, the original PDF hash. Before render, output reference likewise points to the source rather than the stage checkpoint. `complete_workflow_job` persists this pair as stage output and attempt evidence (`services/_workflow_queue_service/completion.py:74-208`). It cannot truthfully prove the referenced stage artifact's bytes or distinguish two renders of one PDF.

**Implementation for Luna:** Define stage-specific output reference/hash semantics using existing checkpoint manifests and artifact lineage. Source ingest may identify its prepared checkpoint; selection/analysis identify their manifests; render identifies HTML/package checksum. Keep source hash in its existing input/provenance field. Verify each hash through the file/artifact service before success and migrate legacy evidence explicitly; do not compare unlike MD5/SHA-256 formats.

**Success criteria:** All newly succeeded report stages have a reference whose stored digest matches the declared output type. Changing HTML or a selected crop changes the relevant output digest while source identity remains constant; tampering blocks completion/resume.

**Validation:** Extend `tests/test_report_queue_publication.py`, `tests/test_validation_queue_lineage.py`, `tests/test_report_checkpoint_lineage_validation.py` with unchanged-PDF/changed-output and tampering cases. Run these suites plus `tests/test_workflow_queue_service.py`; check contract schemas and retained evidence exports.

**Luna implementation prompt — SYS-04 (copy/paste)**

```text
Implement SYS-04 — Hash and identify each stage's actual output, rather than reuse the source PDF hash.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-05"></a>
#### SYS-05 — Prove crash convergence between domain persistence and queue completion

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** SYS-04, CODE idempotency fixes. **Backlog:** A21/R7. **Diagnosis:** integration-risk hypothesis, not a claim the existing queue outbox is non-atomic.

**Evidence:** `complete_workflow_job` atomically commits job success and child outbox within the state database. However, verified handoff writes source observations/report metadata in the reports database before that queue commit (`acquisition_ingest_handoff_orchestrator.py:108-135,190-242`); report processing writes files/checkpoints and analytics to other stores before returning. These boundaries cannot share the current state-db transaction. Existing idempotency/checkpoints mitigate replay; comprehensive crash convergence must be demonstrated rather than assumed.

**Implementation for Luna:** Build a local fault-injection matrix around the real graph: after retained file write, source identity upsert, checkpoint promotion, domain side effect, before success commit, and before/after outbox materialization. First reproduce divergence; fix only failing seams with existing stable domain keys, verified readback and retained completion receipts. Do not add distributed transactions or a second ledger unless a reproduced gap requires it.

**Success criteria:** Each tested crash followed by restart converges to one effective domain result and one effective downstream job, with compatible lineage and no duplicate external effect. Invalid/incomplete writes are held, never treated as reusable.

**Validation:** Extend `tests/test_acquisition_ingest_handoff_orchestrator.py`, `tests/test_workflow_queue_service.py`, `tests/test_validation_queue_lineage.py`; use subprocess termination or injected public service boundaries with temporary SQLite and files. Run the deterministic full-graph lane described by A21; no live publication is needed.

**Luna implementation prompt — SYS-05 (copy/paste)**

```text
Implement SYS-05 — Prove crash convergence between domain persistence and queue completion.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-06"></a>
#### SYS-06 — Add cooperative stop checks for already-running expensive work

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** SYS-02. **Backlog:** A21/A15. **Diagnosis:** observed capability gap, not an assertion that pause currently promises cancellation.

**Evidence:** `services/_workflow_queue_service/completion.py:308-350` permits cancellation only for pending/retry-wait jobs. Queue controls prevent new claims, but `workflow_worker_orchestrator.py:87-114` proceeds through a synchronous handler without checking a later emergency stop. A running analysis/browser job can continue incurring cost after the operator stops intake.

**Implementation for Luna:** Preserve existing pause/drain semantics. Add a distinct durable stop-request control for active work and a bounded check at existing stage/provider/side-effect boundaries. Complete any in-flight atomic write safely; retain resumable checkpoints and typed stopped outcome. Keep polling outside pure helpers and separate this control from publication approval. Wire the stop signal through existing orchestrator dependencies, not global monkeypatches.

**Success criteria:** After a stop is observed, zero new external calls or downstream jobs are started; already in-flight work is accounted for. Stop/restart preserves compatible checkpoints and cannot duplicate writes. Pause continues to mean intake pause unless explicitly requesting stop.

**Validation:** Extend `tests/test_workflow_queue_worker_failures.py` and `tests/test_workflow_control_supervisor.py` with controlled handlers whose public boundary records calls. Request stop after one stage/call, assert the second never starts, then resume safely. Include stop during checkpoint commit and publication preflight; run existing report lineage and publish queue tests.

**Luna implementation prompt — SYS-06 (copy/paste)**

```text
Implement SYS-06 — Add cooperative stop checks for already-running expensive work.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-08"></a>
#### SYS-08 — Reconcile retained artifact integrity as well as queue row existence

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** SYS-04/05. **Backlog:** A21/R7. **Diagnosis:** confirmed reconciliation coverage gap, not a claim every completed artifact is broken.

**Evidence:** `services/_workflow_queue_service/health.py:273-314` repairs materialized-outbox rows whose job is missing and reports succeeded jobs with empty output references. A nonempty path with deleted/modified bytes is not checked. Resume lineage validation can fail later, but the queue health surface can remain green while its retained output is unusable.

**Implementation for Luna:** Add a bounded integrity-check pass through existing artifact/file services for succeeded jobs' canonical output references/digests and required artifacts. Distinguish unavailable storage from missing/corrupt output. Record a typed anomaly and reuse the minimum-regeneration/remediation pathway; do not mutate historical success, silently regenerate or contact providers during health reads. Bound work by count/cursor and check one shared artifact only once per pass.

**Success criteria:** Deleted/tampered completed outputs are detected in the next selected integrity pass; intact outputs produce no remediation. A corrupt render plans render/readiness repair only, preserving source/evidence and publication approval invalidation. Health reads make zero provider or WordPress calls.

**Validation:** Extend `tests/test_workflow_queue_service.py`, `tests/test_workflow_queue_evidence.py` and `tests/test_minimal_execution_enforcement.py` with deleted HTML, changed manifest, inaccessible storage and shared artifact cases. Assert bounded reads and smallest valid repair plan; run all three suites.

**Luna implementation prompt — SYS-08 (copy/paste)**

```text
Implement SYS-08 — Reconcile retained artifact integrity as well as queue row existence.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-09"></a>
#### SYS-09 — Make reliability exports tell the same truth as authoritative terminal results

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** S. **Depends on:** none. **Backlog:** A21/R1. **Diagnosis:** confirmed reporting defect.

**Evidence:** `scripts/quality/export_reliability_run_evidence.py:397-431` reads authoritative terminal results but still hardcodes `audit_findings.status="failed_reliability_targets"` and says success thresholds were not met. The older export path repeats the literal near line 707. `docs/quality/remaining-four-finalization-20261003/README.md` explicitly acknowledges that 4/4 readiness passed while the exporter retained that failure label. This makes downstream dashboards/release interpretation misleading.

**Implementation for Luna:** Derive disposition from immutable cohort outcomes plus explicit target/phase definitions. Separate readiness passed, SLO failed, publication not attempted and publication unavailable; absence of approved publishing cannot imply readiness failure. If no threshold is retained, label threshold evaluation unavailable rather than invent it. Generate audit sentences from the same projection used for CSV/funnel views and preserve prior evidence as historical.

**Success criteria:** All-pass, partial-fail, missing-threshold and no-publish exports have consistent machine fields and prose. `awaiting_review` is readiness success with human review pending; it is never counted as a completed live publication. Existing evidence files are not rewritten without deliberate regeneration.

**Validation:** Extend `tests/test_export_reliability_run_evidence.py` with all four dispositions and contradiction assertions. Run `python -m pytest -q tests/test_export_reliability_run_evidence.py tests/test_workflow_queue_evidence.py`; project a copied retained 4-report result into temporary output and compare counts with its authoritative JSON.

**Luna implementation prompt — SYS-09 (copy/paste)**

```text
Implement SYS-09 — Make reliability exports tell the same truth as authoritative terminal results.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="sys-10"></a>
#### SYS-10 — Treat downstream capacity as durable backpressure, not spent execution attempts

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority:** P1. **Effort:** M. **Depends on:** CODE-03 outbox recovery. **Backlog:** A21/A15. **Diagnosis:** confirmed policy gap; frequency requires measurement.

**Evidence:** `services/_workflow_queue_service/submission.py:119-135` correctly rejects a full queue with retryable `workflow_queue_at_capacity`. `outbox.py:97-115` counts every such materialization failure against the same finite outbox attempt limit and can dead-letter it. Thus a correctly completed upstream stage can lose automatic downstream progress merely because the next queue stays full; no domain work failed. Existing per-queue caps should remain.

**Implementation for Luna:** Classify capacity exhaustion as a bounded deferral with retained event identity, age/deadline and next eligible time. Do not spend domain failure attempts while no job or side effect starts. Surface old/exhausted deferrals as operator-held with exact reason; add queue-pressure summary to existing health. Optionally stop new upstream dispatch when downstream saturation is established, using the existing fixed graph, not an adaptive scheduler.

**Success criteria:** Filling a downstream queue across more than the ordinary retry count then draining it yields exactly one child automatically. Capacity limits are never exceeded; expired deferral is visible and recoverable; malformed submissions still consume/fail normal attempts. No infinite busy retry loop.

**Validation:** Extend `tests/test_workflow_queue_service.py`, `tests/test_workflow_queue_evidence.py`, `tests/test_workflow_supervisor_orchestrator.py` with temporary queues at capacity, advanced clock, draining, duplicate materialization, malformed payload and deadline cases. Run these suites and verify backlog/health counts reconcile to the retained outbox.

**Luna implementation prompt — SYS-10 (copy/paste)**

```text
Implement SYS-10 — Treat downstream capacity as durable backpressure, not spent execution attempts.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice SYS-10.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-01"></a>
#### CODE-01 — Make explicit requeue grant a real, bounded recovery attempt

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Status/evidence:** Confirmed and locally reproduced. `src/services/_workflow_queue_service/completion.py:351–394`, `requeue_workflow_job`, sets an exhausted dead-letter job back to `pending` without changing its attempt allowance. `leasing.py:201–205`, `claim_next_workflow_job`, excludes `attempt_count >= max_attempts`. A one-attempt job failed, was explicitly requeued, and remained `pending, attempt_count=1, max_attempts=1`; the next claim returned `None`. The existing test named `test_retry_budget_defer_cancel_and_explicit_requeue` does not actually exercise exhausted explicit requeue.
- **Trigger/impact:** An operator repairs the underlying failure and requeues exhausted work. The UI/CLI reports recovery but the job can never run, leaving acquisitions, ingest, or publication preparation indefinitely stuck.
- **Luna implementation:** Amend only the canonical requeue service and its CLI contract as necessary. Preserve lifetime attempt history; on an explicit authorized requeue grant one bounded additional attempt by advancing the allowance to at least `attempt_count + 1`. Record the granted allowance in the existing transition details. Do not reset attempt numbers, delete audit rows, or allow automatic infinite retries.
- **Success criteria:** Every valid explicit requeue is claimable once; after another failure it returns to an appropriate bounded terminal state. Old attempt history remains unchanged and new attempt numbers stay unique.
- **Validation:** Add a service-level real-SQLite test covering `max_attempts=1 -> failure -> requeue -> claim/start -> failure`; also test replay/repeated requeue and an invalid lifecycle state. Run affected worker failure and CLI tests.
- **Priority/effort/dependencies/backlog:** P1 / S / no prerequisite. Concrete regression extension of A21/R3; A10's completed remediation adapters do not establish this queue behavior.

**Luna implementation prompt — CODE-01 (copy/paste)**

```text
Implement CODE-01 — Make explicit requeue grant a real, bounded recovery attempt.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-02"></a>
#### CODE-02 — Terminalize exhausted crashed jobs instead of creating unclaimable pending work

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Status/evidence:** Confirmed and locally reproduced. `src/services/_workflow_queue_service/leasing.py:134–165`, `release_expired_workflow_leases`, unconditionally sends expired `leased`/`running` jobs to `pending`; the claim filter at lines 201–205 rejects exhausted attempts. Expiring a running job at `attempt_count=max_attempts=1` produced `pending` followed by `claim=None`.
- **Trigger/impact:** A process dies or misses its lease on its final allowed attempt. The job is neither runnable nor truthfully terminal; pending-depth limits and health summaries continue to count dead work. The unfinished attempt audit also lacks a terminal outcome.
- **Luna implementation:** In the same existing reaper transaction, distinguish an expired lease before start from an expired running attempt. Return work to pending only when automatic attempt allowance remains; otherwise set `dead_letter` with a stable exhaustion/lease-expiry reason. Close the corresponding running attempt with its actual lease-expired outcome. Preserve previous external-effect metadata; never infer that an external write did not happen.
- **Success criteria:** After reaping, zero automatic pending jobs have exhausted allowance; final-attempt expiry is terminal and visible; a leased-but-not-started job does not incorrectly consume an attempt.
- **Validation:** Real-SQLite cases for first/final running attempt, leased-before-start, already heartbeated lease, stale completion rejection, and idempotent reaper replay. Run queue health/evidence tests and a local worker crash/restart scenario.
- **Priority/effort/dependencies/backlog:** P1 / S / coordinate with CODE-01 and SYS lease-renewal work, but this is the independent crash fallback. A21/R3 extension, not a claim that A3 is absent.

**Luna implementation prompt — CODE-02 (copy/paste)**

```text
Implement CODE-02 — Terminalize exhausted crashed jobs instead of creating unclaimable pending work.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-03"></a>
#### CODE-03 — Reclaim expired outbox leases so committed downstream work survives a crash

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Status/evidence:** Confirmed source defect; crash execution not performed. `src/services/_workflow_queue_service/outbox.py:75–91`, `materialize_workflow_outbox`, commits `status='leased'` before enqueueing the child. Its selector accepts only `pending/retry_wait`. `health.py:273–313`, `reconcile_workflow_queue`, repairs materialised events referencing missing jobs but never expired leased events. Repository-wide `workflow_outbox` search found no alternative expired-lease reaper.
- **Trigger/impact:** The process exits after leasing an event, including after creating a child but before acknowledging it. The committed parent stays succeeded while its event is never materialised/reconciled, breaking the pipeline despite transactional outbox intent.
- **Luna implementation:** Extend canonical queue reconciliation to atomically reclaim only expired outbox leases with bounded attempt accounting and a stable reason. Replay the existing enqueue deduplication boundary; if a child already exists, reconcile to that compatible child. Fence acknowledgement by lease generation/owner and check update rowcount so an expired materialiser cannot acknowledge someone else's lease. Do not add a second scheduler.
- **Success criteria:** Both crash windows recover to exactly one effective child; no expired leased event remains stuck; stale materialisers cannot change a renewed event; poison events end in bounded dead-letter state.
- **Validation:** Use subprocess crash tests or controlled persisted-state fixtures at lease-before-enqueue and enqueue-before-ack. Run two materialisers against real SQLite, advance injected public clock input, reconcile, and assert one child plus one final event. Include unexpired lease and malformed submission cases.
- **Priority/effort/dependencies/backlog:** P1 / M / CODE-09 compatibility checks strengthen replay. A21/R3 extension. Cross-store domain/queue atomicity belongs to SYS work; this fix is wholly within the existing outbox state machine.

**Luna implementation prompt — CODE-03 (copy/paste)**

```text
Implement CODE-03 — Reclaim expired outbox leases so committed downstream work survives a crash.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-06"></a>
#### CODE-06 — Reject foreign-identity and unsupported-schema checksum sidecars

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Status/evidence:** Confirmed and locally reproduced. `src/services/file_cache_service.py:99–164`, `resolve_md5_sidecar`, verifies size/time but never record `file_id` equality. `_record_from_payload:263–289` accepts arbitrary/missing schema versions and substitutes request identity when absent. A sidecar written for `fileA` returned a checksum cache hit for a request for `fileB`. Ingest `_resolve_cache_hit` assigns `sidecar_response.resolved_md5` as runtime source MD5 without hashing on this path.
- **Trigger/impact:** Copied/misassociated sidecars, cache-path reuse, or future incompatible records. Work can inherit another source's hash/provenance or evade actual hashing; that undermines artifact reuse and source identity.
- **Luna implementation:** Require exact normalized file identity and a supported sidecar version before a hit. Treat legacy missing identity/version or unsupported versions as explicit misses requiring the existing actual-file hash path; write back only after successful revalidation. Keep basename/name informational. Make sidecar writes atomic via unique sibling temporary file and replace to avoid partial JSON, using existing file-service conventions where present.
- **Success criteria:** Wrong/missing identity and unknown schemas produce no `resolved_md5`; valid same-identity records preserve hits; fallback recomputes from real bytes and repairs the sidecar.
- **Validation:** Extend `tests/test_file_cache_service.py` with foreign/missing ID and supported/unknown version fixtures; run ingest-file cache integration with real local PDF bytes and controlled boundary services. Assert the expensive path is skipped only for valid records and provenance stays source-bound.
- **Priority/effort/dependencies/backlog:** P1 / S / independent of CODE-07. Concrete integrity extension to completed E7/E8/P11, not a proposal to rebuild identity reuse.

**Luna implementation prompt — CODE-06 (copy/paste)**

```text
Implement CODE-06 — Reject foreign-identity and unsupported-schema checksum sidecars.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-06.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-07"></a>
#### CODE-07 — Stop losing subsecond freshness in the checksum cache

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Status/evidence:** Confirmed and locally reproduced. `src/services/file_cache_service.py:361–367`, `_normalize_mtime`, truncates to integer seconds, also encoded in `src/contracts/file_cache.py`, `FileCacheMd5SidecarRecord.mtime_utc`. Writing four bytes at `mtime=1000.1`, caching their MD5, replacing with different four bytes at `1000.9`, and resolving returned `hit=True` with the wrong hash. Both ingest cache and prefetch trust this sidecar shortcut before hashing.
- **Trigger/impact:** Same-size rapid rewrite/replacement within a second, including retries or concurrent file delivery. The cache can label changed bytes with the old MD5 and incorrectly reuse analysis/artifacts. This is an integrity defect, not just a missed cache optimization.
- **Luna implementation:** Add nanosecond file modification identity to the canonical file stat contract/service and a versioned sidecar format. Optionally include file-generation/inode identity where portable, but do not promise stat alone detects deliberately preserved timestamps. Treat old second-granularity records as one-time misses and recompute hashes. Preserve the existing authoritative Drive checksum comparison; version changes require an adapter/miss policy, not silent reinterpretation.
- **Success criteria:** Same-size changes with distinct observed subsecond mtimes cannot hit; unchanged files hit without full hashing; legacy records safely refresh. When filesystem precision is insufficient, resolve by hash instead of falsely declaring freshness.
- **Validation:** Real-file controlled `os.utime(ns=...)` test, same-size replacement, legacy format miss, unchanged warm replay, and unavailable/coarse stat precision cases. Run ingest-file and prefetch cache tests; assert source hash equals actual bytes after change.
- **Priority/effort/dependencies/backlog:** P1 / M / coordinate version transition with CODE-06. E7/E8/P11 integrity regression; no new hashing algorithm or general cache layer required.

**Luna implementation prompt — CODE-07 (copy/paste)**

```text
Implement CODE-07 — Stop losing subsecond freshness in the checksum cache.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-08"></a>
#### CODE-08 — Make idempotency checksum validation atomic with the upsert

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Status/evidence:** Source-grounded concurrency risk, not locally reproduced. `src/services/idempotency_service.py:257–311`, `record_outcome`, performs checksum SELECT before any `BEGIN IMMEDIATE`, then its upsert unconditionally updates `input_checksum` and outcome. `_conn` commits setup before yielding. Two writers can both observe an absent row; the later upsert can overwrite the first with a different checksum, bypassing the sequential mismatch guard already tested in `tests/test_idempotency_service.py`.
- **Trigger/impact:** Concurrent callers record the same logical key with different input hashes. A durable completed effect may be rebound to incompatible inputs, defeating the central publication/acquisition/discovery duplicate-side-effect safety assumption.
- **Luna implementation:** Place read, mismatch validation, and write inside a single immediate transaction, or use an equivalent conditional write plus readback with stable typed mismatch handling. Never overwrite another input checksum. Preserve valid same-checksum update behavior only where the public contract intentionally permits it; do not add service-owned workflow retries.
- **Success criteria:** Concurrent conflicting submissions produce one persisted checksum and a typed mismatch for the incompatible writer; no successful return claims a checksum different from its stored record. Compatible replay retains existing behavior.
- **Validation:** Real SQLite multiprocess/thread contention with barriers at public entry, incompatible and compatible payloads, database-busy errors, and sequential mismatch tests. Repeat enough to exercise scheduling, checking stored data and outcomes. A service-level proof does not establish exactly-once external writes; existing publish/readback tests remain required downstream.
- **Priority/effort/dependencies/backlog:** P1 / S / no prerequisite. R3/A21 extension, complements SYS cross-store convergence rather than duplicating it.

**Luna implementation prompt — CODE-08 (copy/paste)**

```text
Implement CODE-08 — Make idempotency checksum validation atomic with the upsert.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="code-09"></a>
#### CODE-09 — Reject queue deduplication keys reused for incompatible jobs

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Status/evidence:** Confirmed and locally reproduced. `src/services/_workflow_queue_service/submission.py:108–117`, `enqueue_workflow_job`, returns the existing job on `(deduplication_scope,idempotency_key)` without comparing queue, job type, input hash, policy/processing version, or typed payload. Same key/scope with a different `input_content_hash` returned `created=False` and the original hash. The uniqueness domain can also span queue names; it is not a validated compatibility contract.
- **Trigger/impact:** Key construction error or policy/input change accidentally reuses a logical key. Required new work is silently suppressed, or a downstream outbox links to an unrelated prior job. It can look like successful reuse while preserving stale analysis.
- **Luna implementation:** Define a small canonical semantic compatibility comparison for existing/new submissions: queue and job type/version, normalized payload/input identity, processing/prompt policy, immutable artifact refs, and entity identity. Return reuse only if compatible; otherwise raise a stable nonretryable idempotency-conflict AppError with bounded hashes/field names. Exclude scheduling metadata such as availability/priority from semantic equality where intentionally mutable. Audit outbox acknowledgment so conflicts never masquerade as materialised success.
- **Success criteria:** Compatible duplicate submissions still create exactly one effective job; differing semantic inputs cannot return a successful reuse. No external calls occur to diagnose a conflict.
- **Validation:** Real-SQLite same/different hash, queue/type, policy version, artifact refs, and concurrent submissions; outbox conflict becomes typed terminal error. Run queue config-isolation, registry, and workflow handoff tests.
- **Priority/effort/dependencies/backlog:** P1 / M / helps CODE-03 recovery. Specific R3/A21 correctness fix; SYS-05 tests cross-store crash convergence, while this enforces the concrete queue compatibility invariant.

**Luna implementation prompt — CODE-09 (copy/paste)**

```text
Implement CODE-09 — Reject queue deduplication keys reused for incompatible jobs.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice CODE-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="art-01"></a>
#### ART-01 — Retain completed artifact families before a later family fails

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1 / M, three slices / none; complementary to ING-07, which owns dispatch cancellation. **Backlog:** A21/E9 extension; successful checkpoint reuse remains implemented.

**Evidence / diagnosis:** `src/generators/_artifact_generator/generation.py:687–706` retains individual model outputs only in local `family_outputs`; `:1165–1216` stores them inside the final assembled artifact pack after cover and distribution work finish. `src/orchestrators/_report_generation_orchestrator/checkpoints.py:371–403,722–740` materializes artifact families at analysis/render-complete checkpoints. **Confirmed narrower gap:** an exception before assembly/checkpoint prevents those newly completed artifact outputs from entering this reuse path. Previously retained families can still be reused; actual repeated-call cost is unmeasured.

**Luna implementation:** (1) Add a failure-after-summary/quotes fixture through the real generator with only model/store boundaries faked. (2) Stage each schema/reference-valid output through existing retained storage with exact producing identity, input hash and verified dependency hashes. Keep raw family output separate from transformed public output; retain private soft-copy bindings. (3) Give staged results an explicit unpromoted status: they cannot masquerade as `validation_status=pass`, public acceptance or canonical reusable proof. Resume may load the staged candidate to avoid another generation call, but must run the normal final transforms, grounding/semantic gates and promotion before the ordinary reuse reader can accept it. Version/adapt contracts where necessary; do not weaken their pass requirement. Orchestrators own recovery; no new ledger or private retry loop.

**Success criteria:** Failure in the final distribution family followed by replay makes zero calls for earlier compatible, validated families; missing/changed/corrupt dependency or incomplete binding prevents reuse. Overall report still requires normal validation/readiness. Failed writes never become reusable.

**Validation:** `python -m pytest -q tests/test_artifact_generator.py tests/test_prompt_family_materialization.py tests/test_prompt_family_minimal_execution.py tests/test_report_checkpoint_lineage_validation.py`; add interrupted-write, late-failure, changed-input and invalid-soft-copy cases with temporary stores. Replay canonical analysis→validation→render after recovery; report exact avoided calls including failed first-run calls.

**Luna implementation prompt — ART-01 (copy/paste)**

```text
Implement ART-01 — Retain completed artifact families before a later family fails.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ART-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="art-02"></a>
#### ART-02 — Make editorial-plan reuse real, with complete family registration

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

**Priority / effort / dependencies:** P1 / S–M / none; ART-01 for failure-before-checkpoint reuse. **Backlog:** targeted E9/A21 correction, not a claim E9's implemented families lack reuse.

**Evidence / diagnosis:** `src/generators/_artifact_generator/generation.py:116–127,842–851` declares `report_vs/artifacts/editorial_plan` and resolves it through the same pre-call reuse reader as other families. However, `src/orchestrators/_report_generation_orchestrator/checkpoints.py:722–976`, `_record_prompt_family_materializations()`, persists summary, candidate/final insights, quotations, cover and distribution outputs but never the editorial-plan family. **Confirmed registration omission:** the successful checkpoint path cannot create the plan materialization that its later reader requests. An unchanged composite artifact-cache hit can still avoid all generation, so the practical effect is specifically composite misses and minimum regeneration.

**Luna implementation:** (1) Register the producing plan output and identity through the existing materializer with verified DocMap/evidence dependencies. Specify whether the reusable value is raw normalized plan or the deterministically stabilized plan, and preserve a separate versioned transformation identity; do not falsely assign model provenance to later deterministic additions. (2) Add the plan to existing family dependency/compatibility mappings where it actually feeds summary, candidates, final insights and distribution. (3) Add a bounded parity test over declared generation roots, persisted family roots and planner dependencies to catch another missing family; do not introduce a general plugin registry.

**Success criteria:** A successful cold run followed by an incompatible composite-cache but identical plan-input replay makes zero editorial-plan model calls. Changed plan prompt/evidence invalidates the plan and its genuine dependents only; unrelated quotations remain reusable. Every declared reusable production family has an exercised producer/readback path.

**Validation:** `python -m pytest -q tests/test_artifact_generator.py tests/test_prompt_family_materialization.py tests/test_prompt_family_minimal_execution.py tests/test_report_artifact_registry.py`; new plan-only warm replay, stabilization-version change and prompt-change fixtures. Validate downstream theme identity/coverage, not merely a stored filename.

**Luna implementation prompt — ART-02 (copy/paste)**

```text
Implement ART-02 — Make editorial-plan reuse real, with complete family registration.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ART-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="art-03"></a>
#### ART-03 — Send each artifact family only its required evidence context

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1 / M, three slices / ART-02 for dependency-parity coverage. **Backlog:** E9/A21 efficiency extension; existing October retrieval savings remain intact.

**Evidence / diagnosis:** `src/generators/artifact_normalization.py:133–150`, `artifact_base_variables()`, serializes the complete DocMap and evidence packs. `src/generators/_artifact_generator/generation.py:870–900,986–1023` spreads that payload into quotes, candidates, final insights and cover semantics. Quotations prompt `src/prompts/report_vs/artifacts/quotes/user.yaml:3–24` requires copying retained candidates exactly, yet also receives all packs. Cover semantics receives full packs plus summary and insights. `generation.py:485–505` hashes all supplied variables, so unrelated input changes can also defeat family reuse. **Confirmed broad input scope; hypothesis:** narrower sufficient context reduces tokens, distraction and avoidable cache misses without lowering quality.

**Luna implementation:** Freeze per-family input/usage and output baselines first. Add deterministic generator-owned projections with explicit source identity, approved evidence IDs/spans, necessary methods/limitations and relevant editorial themes. Start with quotes and cover, then final insights; leave evidence-sensitive summary/Expert View unchanged unless equivalence is demonstrated. Prompt service still renders/hashes resources; new projections carry a version in relevant-input identity. Do not silently truncate evidence or drop counter-signals to satisfy a token target. A projection lacking required context must use the current bounded full-context path or hold explicitly.

**Success criteria:** Quotes/cover median estimated prompt tokens decrease at least 25% on the same frozen cohort, with zero lost selected evidence/qualifiers and no higher repair or abstention rate. Irrelevant pack change preserves eligible reuse; any relevant source change invalidates it. Report actual calls/cost separately from token estimates.

**Validation:** `python -m pytest -q tests/test_artifact_generator.py tests/test_artifact_evidence_binding.py tests/test_prompt_fixture_corpus_regression.py tests/test_prompt_family_minimal_execution.py`; add irrelevant-versus-relevant pack-change and long-report projection fixtures. Run the canonical prompt fixture gate and retained analysis→render lane; semantic-quality promotion needs bounded model evaluation plus P6 review, not fixture output equality alone.

**Luna implementation prompt — ART-03 (copy/paste)**

```text
Implement ART-03 — Send each artifact family only its required evidence context.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ART-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="art-04"></a>
#### ART-04 — Apply upstream family policy before producing dependent public copy

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1 / M / none; ART-01 preserves valid earlier work. **Backlog:** A21/E13 generation sequencing subtask; no duplicate of ING-07 scheduler cancellation.

**Evidence / diagnosis:** `src/generators/_artifact_generator/generation.py:1010–1036` creates cover semantics; `:1106–1141` then produces Expert View and LinkedIn copy. Only afterwards, `:1148–1163`, `apply_artifact_family_policy()` can replace weak summary/insights/quotes with empty values. The policy is implemented in `src/generators/_artifact_generator/family_policy.py:28–97,196–282`. **Confirmed ordering:** dependent generation can consume families that the final policy later rejects. Assembly and verification still protect public output; it is not evidence that invalid copy currently publishes. Avoidable calls and downstream abstention rates require measurement.

**Luna implementation:** Separate deterministic upstream-status evaluation from final distribution status. Apply summary/insight/quote policy after binding and source-display correction, before constructing downstream context. If a required premise family is rejected, record an explicit dependency hold or supported abstention and leave its existing orchestrator-owned repair route intact. Generate distribution only when its actual retained premises meet eligibility; a genuinely optional quote is not a universal prerequisite. Derive cover from approved source context or defer it when no grounded basis exists. Preserve distinct generation and public-validation identities.

**Success criteria:** No dependent prompt contains an upstream family that final assembly has deterministically abstained. Weak required-insight fixtures make zero Expert/LinkedIn calls until repaired; strong quote-less reports retain supported distribution. Successful supported reports keep equivalent factual coverage and no increased calls.

**Validation:** `python -m pytest -q tests/test_artifact_generator.py tests/test_report_analysis_generator.py tests/test_report_analysis_orchestrator_decomposition.py tests/test_soft_copy_finalization.py`; add weak-summary, insufficient-insights, optional-quotes-absent and successful-repair fixtures through public model boundaries. Assert call order/count and eventual readiness; do not merely inspect helper return values.

**Luna implementation prompt — ART-04 (copy/paste)**

```text
Implement ART-04 — Apply upstream family policy before producing dependent public copy.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ART-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="art-05"></a>
#### ART-05 — Use a deterministic quotation fast path where semantic selection is unnecessary

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1 / S–M / none; GRD-08 before promoting attribution-sensitive quotes. **Backlog:** E9/A21 narrow optimization; grounding owns verbatim/speaker proof.

**Evidence / diagnosis:** `src/generators/_artifact_generator/generation.py:865,891–898` always adds the quote model task; `:968–982` already falls back to retained candidates if output is empty. `src/prompts/report_vs/artifacts/quotes/user.yaml` instructs exact copying of up to three complete candidates, with no rewriting. `src/generators/artifact_normalization.py:2185–2235` provides a deterministic retained-candidate fallback. **Confirmed redundant opportunity:** candidate-empty and uniquely eligible small pools can enter a model call whose permitted output is already tightly constrained. It is not established that every candidate can be ranked safely without semantic judgment.

**Luna implementation:** Determine authoritative candidate-pack completeness/status first; missing/failed extraction is not proof that a report has no quotations. For a complete empty pool record supported `not_found`/abstention. For at most three distinct candidates passing the canonical quote/source/attribution checks, copy them deterministically in retained order. Preserve exact text, ID and location; never infer a speaker. Use the current semantic family only when a larger or genuinely ambiguous pool needs relevance selection. Persist a deterministic producer/version and its dependencies rather than inventing a model prompt identity. Keep caller/readiness adapters explicit.

**Success criteria:** Complete-empty and uniquely eligible ≤3-candidate fixtures make zero quote model calls, while approved final text/ID/location exactly match source candidates. Failed/incomplete pool holds visibly; conflicting attribution cannot enter the fast path. Genuine selection cases stay bounded and quality-equivalent.

**Validation:** `python -m pytest -q tests/test_artifact_generator.py tests/test_artifact_normalization.py tests/test_report_analysis_generator.py tests/test_prompt_family_minimal_execution.py`; add empty-complete versus missing pack, one/three/four candidates, duplicate quote and ambiguous-speaker fixtures. Validate quote-less downstream render and GRD-08 source-attribution tests before promotion.

**Luna implementation prompt — ART-05 (copy/paste)**

```text
Implement ART-05 — Use a deterministic quotation fast path where semantic selection is unnecessary.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ART-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ana-02"></a>
#### ANA-02 — Separate successful persistence from usable analytical coverage

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three slices; none; consume GRD-10 eligibility results when available. **Owner/backlog:** projection completeness contract and cross-report input readiness; extension beneath A21, not a replacement for SYS-09 reliability exports or source-validation gates.

**Evidence and impact:** `src/generators/_analytics_projection/workflow.py:58–76,99–129` defaults missing evidence/artifact families to empty maps/lists. Builders skip non-object rows (`builders.py:38–40,83–85,126–128,233–235`). `src/services/_analytics_store/projection_write.py:783–790` nevertheless returns `projected`; cross-report readiness checks only that status (`source_selection.py:113–119`). **Confirmed:** `projected` means persistence succeeded, not that required analytical evidence is present or that dropped rows were deliberate. Empty quotes or metrics can be legitimate; do not impose arbitrary minimum counts or call this a reproduced production corruption.

**Luna implementation:** (1) Derive a compact versioned coverage result from the authoritative analysis families: present/absent/not-applicable, approved input count, projected count, intentional omission count and typed invalid-row reason. Do not duplicate full evidence or logs. (2) Persist coverage atomically with existing projections; retain `projected` as persistence status and add a distinct analytical-eligibility decision. (3) Make source selection require eligible evidence for the requested classes; diagnostic reads expose deficiencies without promoting them. Invalid expected rows fail with typed errors; genuinely not-applicable families remain permissible.

**Success criteria:** Every omitted expected row has a stable reason; 100% of malformed/absent required-family fixtures are ineligible, while all labelled legitimate-empty cases remain usable. Reprojecting an incomplete newer analysis cannot silently replace usable evidence with an apparently complete empty set. No added LLM calls.

**Validation:** Extend `tests/test_analytics_projection_foundation.py`, `tests/integration/test_analytics_store_cross_report_reads.py` and `tests/test_cross_report_analysis_input_generator.py`; run those three files with `python -m pytest -q`. Fixtures distinguish no quotes, intentionally excluded quotes, missing summary, malformed finding and unsupported legacy coverage. Validate canonical projection→source-selection state transitions in a temporary store.

**Current authority-lineage evidence — 2026-11-01:** The implementation now
enforces the verified source identity/PDF/fact-digest eligibility part of this
slice and keeps stale or legacy rows diagnostic-only. It does not claim the
full analytical-coverage result specified above; missing-family completeness
and legitimate-empty classification remain open proposal work under ANA-02.

**Luna implementation prompt — ANA-02 (copy/paste)**

```text
Implement ANA-02 — Separate successful persistence from usable analytical coverage.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ANA-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ana-07"></a>
#### ANA-07 — Require item-level support before counting a Signal's evidence

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies:** P1; M, three slices; ANA-06; ANA-04 optional. **Owner/backlog:** Signal evidence matching/scoring; extends existing extraction beneath A21, not a new taxonomy or audience feature.

**Evidence and impact:** `_evidence_matches_signal()` in `src/generators/_cross_report_analysis_input/evidence_signals.py:386–407` returns true when the report's taxonomy contains the signal label, even if the item's text does not. Signal scoring then counts all those items as recurrence and supporting sources (`520–563`). Thus a broadly tagged report can make unrelated evidence appear to support every inherited tag. Separately, `_topic_terms()` sorts tokens (`shared.py:63–69`), while the multiword regex uses that sorted order (`397–404`), missing differently ordered phrases before falling back to report metadata. **Confirmed mechanisms; measured false-support rate unknown.**

**Luna implementation:** (1) Separate candidate-report eligibility from item relevance: inherited tags may admit a report, never prove an individual evidence item supports a proposition. (2) Use deterministic item/topic/entity matching preserving phrase order, with bounded existing semantic relevance only when justified; return matched/uncertain/unrelated with reasons. (3) Compute recurrence/support/source diversity only from matched evidence and abstain or label weak coverage when insufficient. Retain uncertain items for diagnostics, not confident candidate evidence; leave final grounding/publication gates intact.

**Success criteria:** On 50 labelled item/signal pairs, unrelated inherited-tag items contribute zero support; item-match precision reaches at least 95% with recall at least 90%. Multiword/reordered paraphrase fixtures preserve relevant matches. Increasing unrelated items in an eligible report cannot increase signal confidence or recurrence. Pure deterministic matching makes zero provider calls.

**Validation:** `python -m pytest -q tests/test_cross_report_analysis_input_generator.py tests/test_signal_candidate_generator.py tests/test_signal_candidate_orchestrator.py`. Fixtures include a five-topic report with one relevant finding, literal multiword phrases, synonyms, title-only matches and no item-level support; replay canonical extraction and compare exact supporting evidence IDs plus labelled precision/recall.

**Luna implementation prompt — ANA-07 (copy/paste)**

```text
Implement ANA-07 — Require item-level support before counting a Signal's evidence.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ANA-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-01"></a>
#### GRD-01 — Make the report evidence registry collision-safe

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P0 / M, two slices / none / evidence-pack and claim-provenance contracts. **Backlog:** concrete A21 source-integrity subtask; strengthens closed A9/E9 without declaring their identity/reuse mechanisms absent. This is evidence-input identity, not VER's semantic verdict-ID completeness.

**Evidence and impact:** `src/generators/claim_validation_generator.py:176–212`, `_evidence_index()`, walks all list-valued pack fields and writes a plain `indexed[evidence_id]` entry. Conflicting IDs overwrite silently. `src/generators/validation/evidence.py:55–59,68–73` likewise replaces mappings. **Confirmed and locally reproduced:** findings and quote candidates sharing `same` resolve to the latter pack; `validate_retained_claims()` reports the quote-supported assertion supported. That is not proof final publication accepts it, but the canonical support binding is ambiguous before downstream checks.

**Luna implementation:** (1) Introduce one deterministic registry builder keyed by report/source identity, evidence family and local ID; retain explicit compatibility aliases only when unique. Detect conflicting duplicate text/pages/pack owners before constructing claim references. Exact identical repeats may deduplicate with preserved aliases. (2) Route generation, soft-copy bindings and validation through that registry, with a versioned persisted-reference adapter. Ambiguous legacy references must hold/regenerate the affected artifact, never choose alphabetical pack order. Keep current semantic batching/reuse.

**Success criteria:** Every accepted reference resolves to exactly one approved record; duplicate conflicting IDs yield a typed integrity failure before provider calls. Reordering packs does not change support ownership, hashes or outputs. Unique existing references remain compatible through the declared adapter.

**Validation:** Extend `tests/test_artifact_evidence_binding.py`, `tests/test_claim_validation_generator.py` and `tests/test_soft_copy_claim_provenance.py`; run all three. Add cross-pack identical-ID/different-text, different-page, case-alias collision, same-record duplicate and reordered-pack fixtures. Exercise public generation-to-retained-claim bindings with recorded model boundaries; assert the selected source family and text hash, not only a passed disposition.

**Luna implementation prompt — GRD-01 (copy/paste)**

```text
Implement GRD-01 — Make the report evidence registry collision-safe.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice GRD-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-02"></a>
#### GRD-02 — Separate authoritative source support from generated navigation context

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P0 / M, three slices / GRD-01 / validation evidence preparation. **Backlog:** A21 source-fidelity extension and E16 source-backed facts. Not a request to remove already implemented File Search reuse or create another retrieval service.

**Evidence and impact:** `src/generators/validation/evidence.py:61–143`, `collect_evidence_texts()`, collects artifact evidence, generated DocMap summaries/key points and generated finding text alongside PDF text. `src/generators/validation/preparation.py:42–50` turns that mixed collection into support windows. `src/generators/claim_validation_generator.py:190–203` also merges assertion and evidence fields. **Confirmed:** a derived invented assertion enters the local support corpus; whether any particular full pipeline incorrectly accepts it is unmeasured. The separate evidence-fidelity stage already filters findings/quotes, but DocMap/navigation context must not become independent proof of its own assertion.

**Luna implementation:** (1) Tag retained support records as authoritative source spans, fidelity-approved derived summaries with source roots, or navigation-only context. (2) Build factual support windows from source spans/approved rooted records only; DocMap remains useful for locating sections, not a substitute for missing source evidence. Preserve source/page/span identity through windowing and constrain neighbor expansion to the same source sequence rather than adjacent unrelated generated texts. (3) Bind support roots into existing evidence hashes; incompatible legacy windows become a bounded miss, not a blanket fresh retrieval.

**Success criteria:** Copying a claim into artifacts/DocMap cannot create new factual support. Every factual window has an inspectable source root and hash. Valid source paraphrases remain evaluable; unavailable authoritative support stays unknown/held, never silently supported. Identical approved inputs retain existing zero-provider reuse.

**Validation:** Run `python -m pytest -q tests/test_validation_evidence_retrieval.py tests/test_validation_doc_map_evidence.py tests/test_retained_claim_grounding.py`. Add self-echo, conflicting source, navigation-only, neighboring unrelated text and valid exact-source fixtures; replay canonical evidence preparation→grounding with recorded results and inspect actual evidence submitted at the public model boundary.

**Luna implementation prompt — GRD-02 (copy/paste)**

```text
Implement GRD-02 — Separate authoritative source support from generated navigation context.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice GRD-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-03"></a>
#### GRD-03 — Preserve complete page sets and explicit page-number semantics

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P1 / M, three slices / GRD-01; ING-06 protects upstream cached pages / claim evidence references. **Backlog:** A9/A21 provenance extension; not another OCR/cache repair.

**Evidence and impact:** Findings retain plural `pages` in `src/generators/evidence_packs/findings_strategy.py:48–59`, but `src/generators/claim_validation_generator.py:205–211`, `_evidence_index()`, only reads singular `page`. Quote normalization keeps `pages[0]` at `src/generators/evidence_packs/quote_candidates_strategy.py:51–70`. `_source_page_for_reference()` at claim-validation lines 836–879 treats DocMap pages as printed labels and other pages as physical numbers, using inferred header/footer text for DocMap resolution. **Confirmed lossy representation/implicit convention:** downstream source binding may lack the full evidence page set. Existing exact-page hashing and printed-to-physical resolution are real; their extension is required, not replacement by blind PDF indexing.

**Luna implementation:** (1) Version references to retain ordered source span/page sets with declared `physical_pdf` versus `printed_label` semantics. (2) Resolve printed labels once into an explicit unique mapping tied to the original source identity, preserving both coordinates; unknown/ambiguous labels remain unresolved. Carry findings' plural pages and multi-page quotes through normalization, soft-copy and semantic evidence assembly. (3) Add a legacy adapter using existing conventions only when provably unambiguous; retain an unavailable-provenance state otherwise. Do not change crop zero-based coordinates silently.

**Success criteria:** Two-page findings/quotes retain both physical page roots and corresponding printed labels through persistence/replay. Front matter offsets, missing printed labels and duplicate labels cannot bind to a guessed page. Page-source changes invalidate affected evidence identities without forcing unrelated model regeneration.

**Validation:** Run `python -m pytest -q tests/test_claim_validation_source_pages.py tests/test_evidence_pack_generator.py tests/test_soft_copy_claim_provenance.py`; add physical 44/printed 42, duplicate printed 42, Roman front matter, two-page quote and legacy singular/plural fixtures. Canonical analysis→claim-package replay must prove unchanged source/page roots reach downstream rendered citations.

**Luna implementation prompt — GRD-03 (copy/paste)**

```text
Implement GRD-03 — Preserve complete page sets and explicit page-number semantics.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice GRD-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-04"></a>
#### GRD-04 — Treat ambiguous page recovery as ambiguity, not a tie-breaking opportunity

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P1 / S–M, two slices / GRD-03 / source-reference recovery. **Backlog:** bounded A21 evidence-fidelity reliability subtask; preserve current conservative recovery and explicit abstention.

**Evidence and impact:** `src/generators/claim_validation_generator.py:1530–1573`, `_matched_source_pages()`, returns `exact[:1]` when the same text appears on multiple pages. Its approximate route uses `max(quantity_overlap, token_overlap, page)`, so equal support scores favor a page number rather than proven unique origin. `_source_references()` at lines 1493–1527 turns that choice into authoritative source references. **Confirmed arbitrary ambiguity resolution;** production misbinding frequency is unknown. A repeated executive-summary metric and its detailed page can have identical words but different denominators/notes, making lineage certainty important.

**Luna implementation:** (1) Return a bounded typed recovery result distinguishing declared-page resolution, unique exact match, unique conservative approximate candidate and ambiguous/unavailable. Include candidate page IDs, match reasons and a scalar score margin, without logging text. (2) Require uniqueness or independently bound section/span context before promoting a recovered page. When multiple matches have genuinely identical approved evidence semantics, retain the candidate set or explicit equivalent-source status rather than fabricate a unique origin. Reuse existing source fidelity to resolve support; ambiguous lineage must not trigger unbounded retrieval or silent full-document support.

**Success criteria:** Equal-score approximate candidates and repeated exact snippets never silently become a uniquely asserted page. A unique valid match remains recoverable. Input-order/page-number changes cannot manufacture a different accepted lineage. Ambiguity has an observable stable reason and a bounded hold/abstention route.

**Validation:** Run `python -m pytest -q tests/test_claim_validation_generator.py tests/test_claim_validation_source_pages.py tests/test_evidence_compatibility.py`. Extend the public `validate_evidence_fidelity()` fixtures with repeated snippets, equal quantities/different populations, two exact hits, unique exact hit and unique approximate hit; replay reordered source spans and assert provenance outcomes. Track recovered/ambiguous/unresolved denominators separately on a retained labelled source cohort before claiming higher success rates.

**Luna implementation prompt — GRD-04 (copy/paste)**

```text
Implement GRD-04 — Treat ambiguous page recovery as ambiguity, not a tie-breaking opportunity.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice GRD-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="grd-08"></a>
#### GRD-08 — Bind quote wording and speaker attribution separately to exact source spans

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

**Priority / effort / dependencies / owner:** P1 / M, three slices / GRD-03/06 / quotation source provenance. **Backlog:** A9/A21 source identity and quote fidelity extension; artifact-stage work owns quote discovery/selection, not this factual support binding.

**Evidence and impact:** `src/generators/evidence_packs/quote_candidates_strategy.py:44–70` normalizes `source`, `citation`, `speaker`, `author` or even `evidence_id` into one `source` string and keeps only one page. Final quotes retain `speaker` in `src/generators/artifact_normalization.py:1524–1531`, but `src/generators/claim_validation_generator.py:368–420` creates the quotation candidate from quote `text`; `_checks()` at lines 578–600 verifies wording against joined retained text, not the separately displayed speaker. **Confirmed representational/check-input gap:** attribution lacks an equally explicit binding. Broader grounding may detect some attribution drift; current incident frequency is unknown.

**Luna implementation:** (1) Retain exact source quote span(s) with original-source/page/offset hashes, normalized-match policy and separately source-backed speaker identity/context. Preserve unknown attribution instead of substituting report publisher/author. (2) Carry distinct verbatim/excerpt/explicit paraphrase semantics through approved quote generation; edited omissions may use ordered source spans but cannot imply one contiguous verbatim statement. (3) Build speaker attribution as its own factual premise within existing claim packages and bind final quote display to approved wording/attribution roots. Do not add publisher-name exceptions or a model call when exact source support is sufficient.

**Success criteria:** Correct wording assigned to the wrong speaker is never source-approved; absent attribution stays unknown/omitted. Multi-page quotes retain both roots; reordered or meaning-changing omissions fail/hold. Existing honest paraphrases remain clearly labelled and supported rather than forced into verbatim format.

**Validation:** Run `python -m pytest -q tests/test_claim_validation_generator.py tests/test_evidence_pack_generator.py tests/test_grounding_protected_facts.py tests/test_render_service_public_prose.py`. Add two speakers/same sentence, report-author versus interviewed-speaker, cross-page quote, safe ellipsis, negation omission and honest paraphrase fixtures; inspect final rendered attribution against approved retained roots through analysis-to-render replay.

**Luna implementation prompt — GRD-08 (copy/paste)**

```text
Implement GRD-08 — Bind quote wording and speaker attribution separately to exact source spans.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice GRD-08.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-01"></a>
#### VER-01 — Require one semantic verdict for every requested item

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Priority / effort / dependencies:** P0 / S / none; coordinate with GRD response contracts. Extend the existing validator, not a second judge.
- **Evidence / diagnosis:** Confirmed contract gap: `src/schemas/semantic_validation_output.schema.json:5–30` permits empty response arrays and unconstrained IDs. `src/generators/validation/semantic.py:460–534` parses whatever rows arrive, silently skips blank IDs, and overwrites duplicate IDs in dictionaries; it never compares returned IDs with the request assembled at `428–457`. `run_semantic_validation():316–350` can materialize a schema-valid primary output before this semantic completeness check. Other grounding/readiness gates still protect claims; the defect is that this particular verifier can report incomplete work as a normal outcome.
- **Luna implementation:** Derive canonical expected metric/quote ID sets from the existing semantic payload; reject duplicate or blank input IDs before calling the model. Validate the returned set, multiplicity and family before parsing, on fresh outputs and reusable materializations. Missing, duplicate, unknown or wrong-family rows produce a stable typed completeness failure; never synthesize a supported verdict. Move successful materialization after complete response validation and bump the owning processing/validator identity. Preserve the existing orchestrator-owned bounded recovery and compatible old-reader behavior, but incompatible verdicts must regenerate.
- **Success criteria:** Every requested item has exactly one attributable verdict; partial/all-empty output for nonempty input fails this rule. Legitimately empty requests make zero calls with explicit non-applicability. Incomplete outputs are never retained as independently reusable successful validations.
- **Validation:** Add complete, omitted-last-item, all-empty, duplicate, foreign and blank-ID cases to `tests/test_validation_generator.py`, covering fresh and reused responses through `validate_report()`. Run `python -m pytest -q tests/test_validation_generator.py tests/test_prompt_family_materialization.py tests/test_publish_readiness_gate.py`. Test production readiness, not only parsing.

**Luna implementation prompt — VER-01 (copy/paste)**

```text
Implement VER-01 — Require one semantic verdict for every requested item.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-01.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-02"></a>
#### VER-02 — Make malformed or unavailable semantic judgments explicit, not ordinary warnings

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0 / M / VER-01; extend existing semantic schema and failure taxonomy.
- **Evidence / diagnosis:** Confirmed weak judge-output contract: `semantic_validation_output.schema.json:14–15,27–28` accepts arbitrary strings for booleans/confidence. `semantic.py:472–484,505–517` coerces unknown confidence to zero and derives rejection severity from model-supplied confidence; a false verdict with low/malformed confidence becomes warning-only. `semantic.py:393–425` converts nonretryable semantic execution failures into a warning. `validation_generator.py:131–138` labels a warning-only aggregate `pass`; readiness's `_validation_result():636–657` rejects errors/deferred issues, not these warning-only execution gaps. This proves an ambiguous verifier disposition, not that other retained-claim gates can be bypassed.
- **Luna implementation:** Version the model schema to require booleans and finite numeric confidence within [0,1]; canonical compatibility adapters may recognize explicitly documented legacy literals only. Separate content findings from verifier execution/completeness status. A failed required judge is `not_verified`/blocking, not a claim contradiction; uncertain unsupported material requires existing removal/abstention/review policy rather than being accepted because the judge expresses low confidence. Keep retryable infrastructure failures retryable and avoid broad threshold changes. Propagate the typed execution status into readiness through the current validation contract.
- **Success criteria:** Malformed confidence, unknown boolean strings, invalid JSON and exhausted judge recovery cannot satisfy a required semantic gate. Uncertainty is visible and never silently treated as support. Known supported/contradicted outcomes retain their existing factual safeguards and model-call bounds.
- **Validation:** Add boundary fixtures for negative/over-one/NaN/string confidence, unknown boolean values, refused/truncated output, nonretryable schema failure and low-confidence disagreement. Run `python -m pytest -q tests/test_validation_generator.py tests/test_grounding_semantic_outcomes.py tests/test_publish_readiness_gate.py tests/test_prompt_dry_run_validation.py`. Record any changed legacy compatibility behavior; no live model is required to establish fail-closed disposition.

**Luna implementation prompt — VER-02 (copy/paste)**

```text
Implement VER-02 — Make malformed or unavailable semantic judgments explicit, not ordinary warnings.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-02.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-03"></a>
#### VER-03 — Persist proof of required rule execution, not only a list of issues

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / VER-01/02; extends P15 and existing validation contracts.
- **Evidence / diagnosis:** Confirmed observability/acceptance-proof gap: `src/contracts/validation.py:60–105` persists aggregate status and issues, but no required/executed/nonapplicable rule inventory or validation mode. `registry.py:84–87` emits only findings, so a successful executed rule and an omitted rule both contribute nothing. Mode selection at `90–102` excludes semantic and grounding for `inline_deterministic`, while `deferred_grounding` selects only grounding. The current explicit inline call (`_report_analysis_orchestrator/validation.py:1864–1869`) intentionally handles an already-rejected deterministic candidate; initial analysis defaults to full validation. `validation_generator.py:110–124,220–235` records a deferred issue and readiness blocks it. No production skipped-rule bypass is asserted; the residual gap is positive execution proof.
- **Luna implementation:** Add versioned per-rule evidence to the canonical `ValidationReport`: rule identity/version, applicability, disposition, checked-item count and compatible input identity. Determine required rules from the existing registry and current report contents, not operator-supplied arbitrary lists. Distinguish empty/nonapplicable from skipped/deferred/error. Merge compatible inline/deferred evidence without overwriting completed earlier checks; otherwise require a normal full validation. Readiness checks complete required coverage before accepting the aggregate. Provide explicit legacy interpretation that forces refresh where coverage cannot be proven.
- **Success criteria:** A successful report proves every applicable mandatory rule ran against compatible inputs. Deferred-only output cannot masquerade as full validation. Empty quotes are nonapplicable; removed semantic evidence is not a success. Serial and parallel runs yield equivalent canonical coverage.
- **Validation:** Extend `tests/test_validation_generator.py`, `tests/test_validation_queue_lineage.py` and `tests/test_publish_readiness_gate.py` for full/inline/deferred mode compositions, missing rows, incompatible input identities, nonapplicable rules and serial/parallel equivalence. Run these suites plus `tests/test_validation_run_manifest.py`. Validate the canonical queue's supported configuration before claiming an async failure; keep this proposal a coverage-proof extension until that behavior is reproduced.

**Luna implementation prompt — VER-03 (copy/paste)**

```text
Implement VER-03 — Persist proof of required rule execution, not only a list of issues.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-03.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-04"></a>
#### VER-04 — Preserve retryable validation failures through the orchestration boundary

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Scoped implementation reported; verify current HEAD.

- **Priority / effort / dependencies:** P0 / S / none; extends canonical AppError/retry ownership, not CODE queue recovery.
- **Evidence / diagnosis:** Confirmed loss of error semantics: `src/orchestrators/_report_analysis_orchestrator/validation.py::_run_validation_with_fallback:217–306` catches every `Exception` and converts it into an ordinary failed `ValidationReport` without preserved `AppError` semantics. This includes a retryable `AppError` deliberately rethrown by `semantic.py:393–404`. The fallback issue at `269–275` has no stable rule/failure code, retryability or cause identity. The outer workflow cannot distinguish a temporary unavailable verifier from a valid completed rejection using this return value. The fallback is correctly fail-closed; the improvement is recoverability and diagnosis, not weaker acceptance.
- **Luna implementation:** Catch `AppError` separately, retain safe bounded code/cause metadata, and rethrow retryable errors to the existing orchestrator/queue retry mechanism. Keep a persisted non-publishable execution diagnostic if needed, but do not replace the exception with an ordinary content-validation result. Nonretryable validation execution failures receive stable rule/violation codes distinct from actual unsupported claims. Unexpected programming exceptions remain fail-closed and actionable. Do not add generator retries, inflate existing limits or expose raw exception/prompt/source content in logs.
- **Success criteria:** A transient verifier timeout follows the existing bounded retry path and can later complete without user requeue. A completed unsupported-claim verdict does not retry as an infrastructure failure. Exhaustion produces one typed terminal reason and never permits publication. Error context is redacted and stable enough for cohort failure attribution.
- **Validation:** Exercise canonical report-analysis dependencies with public-boundary fakes returning retryable AppError, nonretryable AppError, unsupported validation and unexpected exceptions. Run `python -m pytest -q tests/test_report_analysis_orchestrator_decomposition.py tests/test_validation_generator.py tests/test_validation_queue_lineage.py tests/test_atomic_regeneration_contract.py`. Add focused behavior cases to the existing report-analysis/atomic suite rather than relying on decomposition checks alone. Include a queue replay showing retry→success and retry exhaustion; component tests alone cannot prove workflow retry behavior.

**Luna implementation prompt — VER-04 (copy/paste)**

```text
Implement VER-04 — Preserve retryable validation failures through the orchestration boundary.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-04.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-05"></a>
#### VER-05 — Add a deterministic adversarial corpus for the complete acceptance path

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / VER-01–04 for fixes; extend A21/R1 existing retained fixtures, not CROP-01 visual labels.
- **Evidence / diagnosis:** The repository already has focused verification suites (`tests/test_validation_generator.py`, `test_publish_readiness_gate.py`, `test_regeneration_candidate.py`) and an exact-identity frozen repair runner, `scripts/quality/replay_validation_repair_benchmark.py:532–680`. That benchmark preflights frozen repair cases; it is not evidence that every release gate rejects independently mutated negative fixtures. The migration evidence at `docs/quality/gpt6-luna-evaluation-20260923.md:49–72` supplies real classes: untrusted evidence rendered, provider markers, share mistaken for CAGR, and provenance failures. Gap is regression coverage assurance, not a claim that current guards miss those examples.
- **Luna implementation:** Start with a small hash-pinned subset of already-valid retained report packages. Define deterministic one-defect mutation operators with expected rejecting boundary/rule: omit judge verdict, change identity, corrupt readiness result, remove required rule, introduce unsupported sentence, swap forecast/observation or reference, alter protected field outside repair scope, and leak raw provider marker. Reuse canonical production validation/readiness orchestration with recorded external-boundary verdict fixtures. Include unmodified positive controls and legitimate near-neighbor cases to detect overblocking. Store approved fixture evidence through existing retention conventions; no public writes or new generic fuzzing framework.
- **Success criteria:** All critical invalid mutations are rejected at their specified boundary with stable reasons; positive controls remain accepted. Every mutation stays in the denominator, expected unavailable prerequisites are distinct from successful rejection, and execution uses zero providers/emails/publication. Claimed coverage lists exact rule IDs and input/validator hashes.
- **Validation:** Add `tests/test_verification_acceptance_mutations.py` as a proposed new suite and wire it into the existing relevant quality gate. Run it with `tests/test_publish_readiness_gate.py tests/test_regeneration_candidate.py tests/test_public_report_quality_gate.py`; repeat serial/parallel fixture replay. Baseline existing rejection outcomes before changing behavior, and never update expected outcomes merely to make a failing implementation pass.

**Luna implementation prompt — VER-05 (copy/paste)**

```text
Implement VER-05 — Add a deterministic adversarial corpus for the complete acceptance path.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-05.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-07"></a>
#### VER-07 — Reject internally inconsistent persisted readiness decisions

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P0 / S–M / VER-03 coverage schema; extends P15/current checksum-bound readiness boundary.
- **Evidence / diagnosis:** Confirmed consumer-side consistency gap: `publish_readiness_generator.py:513–572` accepts arbitrary per-rule statuses/IDs and an empty `rule_results` list. `verify_publish_readiness():575–618` checks aggregate `status`, schema/version, content checksum, HTML/configuration/revision and expiry, but does not require the canonical rule set, unique IDs or all mandatory per-rule statuses `pass`. The normal producer correctly computes `all(item.status == "pass")` at `474–476`. `_artifact_signature():1721–1727` is a self-computed SHA-256 integrity checksum, not an authorization signature; it cannot by itself establish semantic consistency. This is a malformed-producer/legacy-consumer risk, not evidence of malicious access or an observed release.
- **Luna implementation:** Define required readiness rule IDs/applicability alongside the existing producer rules, code-owned and versioned. At parse/verify boundaries reject duplicate/unknown/omitted mandatory results, unsupported statuses/versions, aggregate disagreement and incomplete required validation coverage. Preserve explicit documented nonapplicability, never encode it as arbitrary success. Use normal refresh planning for incompatible old decisions. Do not rerun expensive quality models at publication and do not introduce cryptographic infrastructure without a separate security need; reuse the retained checksum and provenance.
- **Success criteria:** A checksum-valid readiness payload with empty rules, one failed required rule, duplicate or missing IDs, or inconsistent aggregate status cannot authorize publication. Current well-formed passing decisions remain reusable with zero model calls; expired/stale policies still refresh through the existing mechanism.
- **Validation:** Add crafted canonical-hash payloads to `tests/test_publish_readiness_gate.py`, proving integrity alone is insufficient. Run `python -m pytest -q tests/test_publish_readiness_gate.py tests/test_publish_readiness_refresh.py tests/test_publish_readiness_refresh_measurement.py tests/test_control_plane_quality_gates.py`. Exercise the publication preflight consumer with no external write, and verify legacy refresh rather than silently broadening acceptance.

**Luna implementation prompt — VER-07 (copy/paste)**

```text
Implement VER-07 — Reject internally inconsistent persisted readiness decisions.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-07.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="ver-09"></a>
#### VER-09 — Run cheap mandatory prerequisites before launching expensive verification

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / VER-03; ING-09 global provider limit remains separate.
- **Evidence / diagnosis:** Confirmed avoidable-work path: `registry.py:30–63` places deterministic claim support/quality and semantic checks in the same bootstrap stage. In parallel mode `130–140` launches all bootstrap and independent grounding work before deterministic failures are collected. `claim_support.py:77–125` can already identify absent/unknown evidence references and missing spans without a provider. Rejected invalid input can therefore consume semantic/grounding calls despite mechanically known prerequisite failure. This is not permission to skip final gates for a valid candidate or to accept incomplete diagnostics as success.
- **Luna implementation:** Introduce the smallest registry prerequisite distinction: schema/identity/required source-reference completeness first, then probabilistic checks only for inputs eligible for meaningful judgment. Preserve useful deterministic diagnostics and classify skipped costly checks `blocked_by_prerequisite` in VER-03's coverage result. Failed prerequisites remain non-publishable and route to existing typed repair/recovery. Keep independent costly checks parallel for eligible reports; do not serialize all validation or bypass checks merely because an editorial warning exists. Measure exact source-identical cohorts before/after using existing usage ledger and retained rule timings.
- **Success criteria:** Structurally unjudgeable fixture inputs invoke zero semantic/grounding providers and retain the same or stronger blocking reason. Valid controls still execute every required rule and produce equivalent readiness/claim disposition. Calls, cost and time decrease for the measured invalid-input cohort without moving failure detection downstream or weakening acceptance. Report actual deltas rather than promising an unmeasured percentage.
- **Validation:** Add counting public-provider fakes and malformed/valid controls to `tests/test_validation_generator.py`; test both worker modes and deferred behavior. Run this suite plus `tests/test_validation_evidence_retrieval.py tests/test_grounding_semantic_outcomes.py tests/test_publish_readiness_gate.py`. Validate the affected downstream repair/readiness path on the frozen corpus; record eligibility denominators, zero-call rejection counts and complete coverage before accepting the optimization.

**Luna implementation prompt — VER-09 (copy/paste)**

```text
Implement VER-09 — Run cheap mandatory prerequisites before launching expensive verification.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice VER-09.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="arch-a"></a>
#### ARCH-A — Reuse an item-level verified evidence pool rather than re-verifying source facts per artifact

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / `GRD-01/02/05/07/09`, `E16`; extends `A21` evidence integrity and `ART-04` upstream family policy. No new retrieval service, database or independent grounding judge.
- **Evidence / diagnosis:** `evidence_pack_generator.py` already runs `validate_evidence_fidelity()` against PDF-derived spans and `exclude_untrusted_evidence()` for findings and quote candidates before artifact generation. Retained support outcomes and provenance exist, but the verified candidate's eligibility, source-root binding, protected qualifiers and later editorial priority are not one coherent downstream selection contract. The evidence-pack family confidence score measures content presence/completeness, not factual certainty.
- **Luna implementation:** Reuse retained per-claim fidelity results and source/evidence identities. Expose a compact versioned candidate view with candidate ID, source family, exact evidence binding, support disposition, methodological/applicability qualifiers, provenance and validation identity. Reuse existing materialization/cache rules only when claim text, evidence, validator and source identity match. Unsupported candidates are ineligible; unresolved candidates may receive bounded existing semantic evidence checks or remain held, not silently promoted. Do not conflate an interpretive recommendation with a verified source-stated fact.
- **Success criteria:** Every selected factual candidate resolves to one unambiguous approved source binding and compatible current verification; no quarantined, stale or unresolved material fact enters downstream public generation as verified. Unknown methodology remains explicitly unknown. Previously supported evidence retains its eligibility without an unnecessary provider call.
- **Validation:** Add focused source-ID collision, stale evidence, mismatched cohort/period/denominator, incomplete provenance and support-grade fixtures through existing evidence/claim public boundaries. Run the affected claim-validation, evidence-fidelity, serialization/reuse and readiness suites, then at least one real previously failed report. Record newly avoided and introduced provider calls separately.

**Luna implementation prompt — ARCH-A (copy/paste)**

```text
Implement ARCH-A — Reuse an item-level verified evidence pool rather than re-verifying source facts per artifact.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ARCH-A.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="arch-c"></a>
#### ARCH-C — Validate generated insight candidates before dependent prose and substitute approved reserves

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Proposal; revalidate at current HEAD.

- **Priority / effort / dependencies:** P1 / M / follow-ups A/B, `ART-04`, `VER-09`, `E13`; extends `A21` first-pass reliability.
- **Evidence / diagnosis:** `generation.py` builds and normalizes insight candidates, fills gaps from findings, produces final insights and then schedules Expert View, LinkedIn and cover generation. Full claim grounding and public editorial validation happen after artifact assembly. Existing final-insight reference checks and protected candidate factual restoration do not establish that every newly worded material claim is factually supported before dependent generation.
- **Luna implementation:** At the candidate and finalized-insight boundaries, reuse `validate_retained_claims()`, protected-fact/numeric/reference checks and compatible cached semantic verdicts. Reject mechanically proven invalid facts before launching dependent families. Batch semantic adjudication only for unresolved material new assertions; avoid a second full report-level grounding pass. Prefer substitution from the approved, theme-compatible reserve, then bounded local correction or abstention under the existing planner. Do not force a rigid insight count unsupported by source breadth.
- **Success criteria:** A known wrong value, unit, period, geography, cohort, denominator, unsupported causal premise or source reference cannot seed Expert View, LinkedIn, Key Figures or cover semantics. A valid substitute preserves theme diversity and provenance. Eligible reports still complete all final grounding/readiness rules; fewer repairs must not be obtained by dropping meaningful reporting.
- **Validation:** Replay real failed-insight cases plus positive and ambiguous controls; assert downstream model calls do not start on proven-invalid prerequisites, substitutions reference only approved evidence, and final textual/semantic quality is maintained. Measure first-pass pass rate, downstream calls, repairs, tokens and wall-clock time on identical frozen inputs.

**Luna implementation prompt — ARCH-C (copy/paste)**

```text
Implement ARCH-C — Validate generated insight candidates before dependent prose and substitute approved reserves.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ARCH-C.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
<a id="arch-h"></a>
#### ARCH-H — Consolidate only proven redundant validation work and short-circuit unjudgeable inputs

**Primary canonical owner:** [A21](../../CONSOLIDATED_TODO.md). **Proposal disposition:** Investigation; promote only on evidence.

- **Priority / effort / dependencies:** P2 / S–M investigation before changes / `VER-09`, `VER-05/06`, `A21`; preserve all release guards.
- **Evidence / diagnosis:** `validation.semantic` judges metric/quote support; `validation.grounding` judges broader public/retained claims including some metrics and quotations. Their scopes overlap but are not shown to be interchangeable. Public editorial checks also run before and after regeneration and again on final output; some unchanged-input work may be reusable. Parallel provider execution means deleting one call does not guarantee equivalent wall-clock savings.
- **Luna implementation:** On an unchanged frozen cohort, attribute each validator's unique hard-failure detections, false positives, reused verdicts, calls and critical-path time. Move cheap structural/source-reference prerequisites ahead of expensive semantic work per existing VER-09 rather than serializing eligible verification wholesale. Reuse an unchanged deterministic/editorial report only with exact artifact/input/policy/validator identity. Remove or merge a semantic pass only if independent adversarial/human adjudication proves no lost critical coverage. Keep render-specific HTML checks and final checksum/source/claim readiness distinct.
- **Success criteria:** Invalid mechanically unjudgeable inputs consume no unnecessary provider calls; valid inputs execute all mandatory checks. No newly accepted unsupported claim, missing verdict or stale readiness package; any wall-clock/cost gain is measured rather than estimated. If equivalence is unproven, retain both semantic paths without adding a new abstraction.
- **Validation:** Run VER-05 adversarial positive/negative controls, VER-06 labelled judgments where available, full validation/readiness tests and the immutable five-report cohort; compare unique rejection coverage, false-accept/false-reject counts, usage and end-to-end timings.

**Luna implementation prompt — ARCH-H (copy/paste)**

```text
Implement ARCH-H — Consolidate only proven redundant validation work and short-circuit unjudgeable inputs.
Objective: Deliver the verified behavior specified immediately above under canonical A21.
Source: docs/backlog/A-autonomy.md, technical slice ARCH-H.
Constraints: Read AGENTS.md and the owning code, contracts, tests and source evidence.
Confirm the diagnosis still exists at current HEAD; if already fixed, only verify and reconcile.
Reuse existing services and validator/orchestration boundaries; avoid duplication and scope creep.
Meet this slice's explicit success/acceptance criteria without relaxing source or release safeguards.
Verification: Run the listed focused tests plus affected downstream/real-report checks
where the specification calls for them. Inspect actual outcomes and document any unrun gates.
Update A21 and proposal disposition only with verifiable SHA/cohort/test evidence.
Commit and push the smallest proven change.
```
 
---
