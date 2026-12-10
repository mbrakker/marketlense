# Public Editorial Quality Gate

> **Documentation type:** Current reference
> **Canonical topic:** Canonical report publish-readiness gate
> **Update trigger:** Rule, repair, release-gate, or retained-benchmark changes.

`publish_readiness.json` is the one release decision for each public report. It is produced only after rendering and binds the exact final HTML plus the normalized final WordPress body projection. It includes the report ID, hashes for the retained artifacts, HTML and projection hashes, every rule result, configuration and policy hashes, producer revision, expiry, staleness conditions, classified provenance, and a SHA-256 signature over the artifact itself. WordPress preflight consumes and verifies this artifact; it does not run a separate editorial interpretation of the package.

The ingest cohort manifest may record `publish_ready` only when its outcome carries an explicit `pass` from that artifact. Existing HTML without a readable passing artifact, and HTML with a failed artifact, are cache misses that are reprocessed; neither may be inferred to be ready from file existence.

The existing `public_editorial_quality_before.json`, `public_editorial_quality_after.json`, and regeneration-attempt reports remain private repair diagnostics. They use the same deterministic editorial rules to decide whether a field has enough retained evidence for scoped repair, but they are not independently publishable or a second release policy. The final readiness artifact is authoritative.

`PublicEditorialQualityReport` is a versioned private audit artifact. It records the report ID, stable rule ID, severity, affected artifact and field, retained evidence IDs, deterministic explanation, repair eligibility and status, validator version, and schema version. It is never rendered as reader-facing content.

For a collective analytical-depth or distinctness failure, the independent
semantic review may nominate exact evidence-bound insight `so_what` or
`now_what` items for scoped repair. Each must be classified as interpretation
or recommendation, retain an item-bound evidence ID, and name that item's
permitted target. A nomination cannot authorize a factual claim, quote, source
rebind, or whole-insight removal. Invalid nominations fail closed; an empty or
absent list remains an abstention. The report-level failure remains blocking
until the repaired candidate passes independent validation and editorial review.
The versioned review identity prevents reuse of incompatible earlier verdicts.

The retained Summary `tldr`, `card_tldr_compact`, and `executive_summary` share
the same evidence-linked public-prose checks and the existing `summary` repair
target. This ensures the short standalone report-card sentence is validated
before it can supply SEO or social metadata.

In verified-facts mode, a nonempty public data period is an item in the
existing independent grounding review, bound to the canonical verified facts.
An unsupported optional period may be removed by scoped transactional repair;
the candidate must pass the same independent revalidation before promotion.
Verified rendering and cover generation use the resulting analysis period,
including an explicit abstention, instead of restoring a stale database value.
The dates and forecast qualifications in retained facts are not changed.

## Source-fidelity hard gate

The assessment separates reader-facing quality measurements from
publishability. A high report-quality score never offsets an unresolved
source-fidelity failure. `publishable` is false while any of these unwaivable
classes remains open: unsupported factual claim; incorrect numeric value;
incorrect value/label relationship; incorrect timeframe; incorrect
denominator/cohort/geography; forecast represented as observed; incorrect
report identity; incorrect publisher/author attribution; or malformed/truncated
public claim.

Each assessed surface has a stable atomic item ID and smallest repair target.
The inventory covers summary variants, final-insight text and implications, key
figures, quotes, chart cards, Expert View, LinkedIn, and rendered identity
metadata. Final readiness projects unresolved hard failures as
`publish_readiness.source_fidelity`, so publication fails closed even if an
earlier aggregate validation result passed.

For final insights, the atomic ID is `insight:<insight-entity-id>:<field>`.
The stable entity ID comes from the retained `id` (or compatible
`insight_id`) field; an `evidence_id` is never an editorial identity. Evidence
IDs remain separately attached to the validation issue and repair grounding
package, so an evidence rebind does not change the public item or redirect a
targeted repair. Repair planning resolves the public insight ID before any
ambiguous affected-section text.

The existing grounding call is the single batched LLM source-fidelity audit. It
receives the atomic public-item inventory, retained evidence, and report
identity metadata, and judges source fidelity only—not writing quality.
Deterministic numeric, temporal, tuple-relationship, malformed-fragment, and
metadata checks run first. Supported failures use the item's atomic target;
unmappable or exhausted failures remain non-publishable with diagnostics.
Evidence-pack findings each represent one independently verifiable
proposition, and the linked evidence text itself must establish every material
detail carried into public copy, including population, measure, period, and
source qualifiers. For a chart or table, source visual layout determines a
label/value association; OCR or extraction order alone cannot establish a
reversed tuple. An ambiguous layout remains unresolved, while a clearly
supported conflicting tuple remains blocking.
If bounded rewrite and evidence-rebind attempts cannot support an insight's
`so_what` or `now_what`, safe removal clears only the failed implication leaf.
The supported insight text and source binding remain subject to the same full
candidate validation; unsupported factual insight text remains blocking.

Standalone key-figure displays retain their numeric-grounding checks, while
their linked label and explanation carry the temporal-integrity requirement;
a compact display need not repeat dates that those public prose fields retain.
Key-figure supporting copy reuses the linked retained final insight when one is
available, rather than reconstructing a comparison from separated metric
metadata. This preserves the already grounded source display, including its
comparison endpoints and forecast qualifiers.

Numeric grounding compares explicit universal quantity primitives in canonical
form. It normalizes equivalent notation such as `$3T` and `$3 trillion`,
`20%` and `20 percent`, or `2x` and `2 times`, including magnitude notation
that represents the same total. It preserves currency, unit-family, count-unit,
sign, ratio, range, and timeframe distinctions. This numeric comparison does
not establish that different business
subjects or metrics are equivalent; semantic grounding and the unchanged
publication-readiness decision remain responsible for that validation.
Unsupported-number checks and the numeric values inside period, category, and
cohort relationships use the same quantity parser and matcher. A relationship
failure is emitted only when its value and label binding can be parsed
unambiguously; equivalent precision and magnitude notation remains equivalent,
while a proven value, unit, or period inversion remains blocking. Direction
checks bind one explicit direction to its exact subject and, when present, its
matching quantity. Mixed or ambiguous bindings stay unknown. Geography aliases
are limited to `US`, `U.S.`, and `United States`, plus `UK`, `U.K.`, and
`United Kingdom`; broader or ambiguous geography comparisons stay unknown.
Quantity extraction recognizes data-rate units and can retain a count unit
after neutral descriptive words following a magnitude. It also treats `H:MM`
viewing durations as one minute-valued time quantity (rather than independent
hour and minute numbers), recognizes financial source shorthand `mil` and `bil`
as million and billion, and recognizes compact forecast labels such as `2024E`.
Semicolons remain quantity boundaries, so a year followed by `; respondents`
does not become a respondent count; an explicitly connected phrase such as
`2024 respondents` remains a count.
The `k` thousand abbreviation must be attached to a value or an explicit
currency-scale form; punctuation in `U.K.` does not supply a numeric magnitude.
An `index` or `indices` header can identify a following unadorned index value.
Explicit count nouns such as `countries` and `gainers` keep a count from
inheriting a nearby percentage unit. Hyphenated measurement units such as
`28-day` remain time quantities; temporal compounds such as `next-12-month`
match the same duration written as `next 12 months`, while ordinal compounds
such as `first-90-day` retain the number without inferring a duration.
An explicit sample-size token such as `n=220` remains a count and is not
reclassified from nearby percentage values. Compact year spans such as
`2015–20` are temporal context; the abbreviated ending year is not separately
treated as a numeric claim.
Singular and plural time-unit spellings normalize to the same unit. Each
quantity is associated with its nearest explicit temporal expression in the
sentence, so an edition year and distinct comparison years do not all attach
to every value. Equally near time expressions remain together, and a clear
value or period mismatch remains blocking.

Protected-fact quantity dimensions report `compatible` when every explicit
claim quantity matches linked evidence. A clear one-to-one mismatch remains
`incompatible`; when a claim or evidence contains several independently stated
quantities and their relationship cannot be paired safely, the dimension stays
`unknown`. The retained-claim numeric check marks a material quantity
`unresolved` when linked evidence has no comparable quantity or has an
ambiguous multi-value relationship. A one-to-one value or unit mismatch remains
`unsupported`; both unresolved and unsupported claims block publication.

An explicitly spelled percentage from zero through ninety-nine is parsed as
the same percentage as its digit form. An unadorned number following an index
header retains the `index` unit family, so a table's index values are not
treated as counts. Each explicit quantity in a claim must still match a value
and unit in its linked evidence; separate cited facts may support different
values and units within the same claim.

Protected timeframe checks compare years attached to observed facts with other
observed years, and forecast years with other forecast years. A report's
edition or publication year does not become an observation period. A year
listed for a different forecast in mixed evidence does not contradict an
observed claim; when the linked evidence does not establish a comparable
period, the dimension stays unknown. An explicit same-status period mismatch
remains blocking, and a claim within a linked source date range is compatible.
Compact hyphen and en-dash year ranges, such as `2024-2025` and `2024–2025`,
are parsed as continuous intervals. Independent years joined by `and` remain
separate observations and are not treated as a range.
The same temporal handling applies to abbreviated ending years such as
`2015–20`: the range is retained as timeframe context and its suffix is not
treated as an independent metric value.
Attribution and population checks likewise stay unknown when their syntax only
identifies a generic report/article/pronoun or a negated expectation clause,
rather than a named source or population.

Quote validation matches every exact quoted span against the linked source
text. Explanatory prose around a quote may paraphrase the source, but the
quoted words themselves must occur in the cited evidence; a missing or
fabricated quoted span remains blocking. A complete short sentence ending in
terminal punctuation is not classified as a fragment. A metric explicitly
joining source categories with a combined predicate may use their sum rounded
to the displayed precision when each component has one unambiguous linked
percentage. A mismatched component, value, unit, period, or ambiguous source
row remains blocking.

## Blocking rules

The gate blocks public release unless semantic and grounding validation passed, a current retained claim-grounding package has zero unsupported and unresolved factual claims, category decisions agree, every material claim has a valid retained evidence ID, and every regenerated artifact was promoted. Unsupported factual claims block as unsupported; unresolved material claims block as incomplete grounding, not as proven falsehood. The package must match the final artifact and publication projection, evidence packs, source identity, validator versions, configuration, and policy. Semantic prompt/model/execution identities are required when semantic grounding ran. Readiness verifies these identities deterministically and makes no provider call. It also blocks unsupported numeric claims; source-proven comparative temporal loss and malformed `in to` / `between and` comparisons; internal IDs and evidence tokens; placeholders; malformed extraction and OCR fragments; mojibake; missing rendered assets; duplicate boilerplate; filename-style titles and duplicated years; fragments; generic figure labels; unsupported certainty; empty or non-specific decision implications; mechanical labels; literal truncation; private paths and Drive URLs; and invalid public source links.

After the normal bounded regeneration loop, rendering is permitted only when the
matching canonical validation report passes. A failed or missing canonical
validation report returns the typed `validation_failed` ingest outcome without
calling the HTML renderer, updating report metadata with an HTML path, or
creating a readiness artifact. The retained artifacts, failed validation, and
rejected-candidate audits remain private diagnostics; they are never a final
public report.

It inspects headings, body text, captions, quotations, link labels and hrefs, alt attributes, JSON-LD, canonical and Open Graph metadata. A public chart card must be linked end-to-end to an accepted crop candidate, source page, evidence ID, insight ID, caption, and public takeaway. Weak, text-only, or incomplete cards are omitted during rendering and a mismatch between that public projection and the retained card set fails readiness. Cropping is not modified by this gate.

A standalone key-figure display is checked as a grounded numeric value, not as sentence prose. Its accompanying label and explanation remain subject to public-prose checks; this avoids falsely rejecting a supported display such as `70 percent` solely because it is intentionally not a sentence. The displayed quantities must be supported by the linked retained source text; the metric spine value alone is not source evidence.

Duplicate detection compares normalized claim-token sets and material-number overlap. The temporal-integrity rule activates only when public prose restates both non-year values of a retained source comparison with at least two distinct temporal qualifiers. It requires the source's explicit quarter, half-year, month/year, fiscal-year, and forecast markers, but does not infer missing periods or treat the shared `2025` in `Q1 2025` versus `Q2 2025` as a conflict. Regexes are otherwise used only for deterministic syntax defects such as IDs and placeholders; semantic duplication is not determined by a regex alone.

## First-run prevention

First-run artifact assembly removes editorial scaffold labels from executive-summary prose (for example, `Answer:` and `Implication:`) before the artifact is retained or rendered. The summary prompt also requires direct public prose. Doc-map extraction retains an explicitly named source publisher for the public report-card boundary. Expert-comment generation must not infer causal operational outcomes—such as fewer vendors, lower cost, or faster delivery—unless retained source material explicitly states them. An incomplete model-produced insight candidate set is completed with distinct, evidence-backed findings only when needed to cover a theme in the retained editorial plan; final selection retains one supported representative per plan theme without independently deriving a second theme set. Targeted final-insight repair retains explicit, report-specific `so_what` and `now_what` implications, so the public decision-quality gate does not need to reject a structurally incomplete repair. Public citation rendering removes internal evidence identifiers even when a model has wrapped one in quotes, contains an internal suffix, or names an evidence-pack provenance label. Before reference validation, quote and insight candidates with only a `source:page:N` location hint are discarded, while that hint is removed from spans on otherwise grounded records; it never substitutes for retained evidence. Renderer-only semantic keys used in public `data-*` attributes are hyphenated so they are not internal identifier tokens in the delivered document. The extraction-fragment detector distinguishes actual split words from intentional pipe-separated public taxonomy labels, and permits the short edition-designator segment of the renderer's own pipe-separated report title (for example, `Report | Q1 2026`), while still flagging bare single-letter or numeric pipe remnants. The truncation detector blocks unresolved terminal ellipses in public fields and rendered text blocks; it permits in-sentence ellipses such as a source chapter heading ending in a question. Publish readiness projects its rendered scaffolding result from the canonical public-editorial issues and uses the same quality evaluation, including source metadata evidence, for editorial quality and source fidelity. When the public coverage map is present, the renderer uses topic key points for signal cards and suppresses repeated chapter summaries, so a table-of-contents sentence is not printed in multiple public sections. These publisher-agnostic controls prevent known readiness defects at their origin; semantic and grounding validation remain the release defence-in-depth.

Numeric DocMap extraction keeps each table or chart value beside its explicit
row and column labels. Numeric candidate insights bind `evidence_id` to the
supporting `findings` entry; DocMap section IDs remain structural references,
not source evidence. This preserves metric/category relationships from
extraction through semantic validation. A failed derived key figure is repaired
through its linked source insight, then rebuilt by the canonical deterministic
finalizer; the figure projection is never accepted as an independent source
patch. If the figure cannot be resolved to one source insight, scoped repair
abstains and validation remains blocking.

The [Mintel readiness repair evidence](mintel-readiness-repair-20260925.json) retains the exact frozen source hash, the two before-run `literal_truncation` issues and affected item ID, the three projected readiness failures, and the passing isolated same-source run with its rendered HTML hash.

When a model produces an invalid compact card TLDR, normalization may replace it
only with a complete, already evidence-linked claim that meets the configured
word limit. The final direct-source summary fallback keeps `tldr` and
`executive_summary` grounded in its direct claims and selects the first complete
direct claim within the 18-word limit for `card_tldr_compact`. It never
truncates or invents a compact sentence; if no suitable direct claim exists,
the summary family abstains with its public summary fields empty, and the
artifact remains valid without summary claims. The summary prompt now requires
the compact TLDR to match an explicitly evidence-bound `claim_evidence_map`
claim, so deterministic fallback can retain the same direct source support. If
the summary family abstains, card projection reuses an existing final insight
that meets the compact sentence contract, preferring one outside the two
featured card insights. It copies that exact grounded sentence into both card
TLDR sizes and never rewrites the retained Summary or invents a replacement.
In verified-mode first-pass generation, after the initial factual insight roster
is selected and before coverage repair, the focused analysis prompt jointly drafts each
insight's implication and action using only its complete bound verified facts.
It cannot replace the factual proposition, evidence identities, pages, spans,
or metrics. The output remains subject to independent grounding, editorial
review, and publication readiness; a valid model response is not approval.
Subsequent scoped coverage repairs preserve unaffected editorial fields.
Insights introduced by a later coverage repair retain that repair's authored
wording and remain subject to the same independent review gates.

If no retained insight qualifies, the card remains blocked. After three failed grounding
repairs for Expert View, that optional family abstains rather than retaining
speculative causal synthesis.

Once all public-copy families have generated and before canonical artifact
assembly validates or retains them, a deterministic source-display pass preserves
the exact uniquely linked display for public metrics and comparisons: sign,
decimal precision, currency, magnitude, percentage, ratio, range, unit,
timeframe, quarter, half, month/year, fiscal year, and forecast notation. It
applies to summary prose, final-insight prose and metric fields, Expert View,
and LinkedIn copy. A display already verbatim in linked source evidence remains
unchanged even when another source display has a similar shortened form. If an
abbreviated display could refer to two retained source displays, it remains
unchanged for the existing validation gates to assess. These fail-closed
controls also restore an ordered set of percentage displays only when every
explicit public category has exactly one matching labelled source display;
otherwise they abstain. They never select between competing facts,
relax a quality rule, or repair a report manually. The LinkedIn publication and
LinkedIn-regeneration namespaces use their separately configured execution
policies because that surface must restate retained evidence faithfully; schema,
grounding, semantic, editorial, and signed-readiness gates still run unchanged.
When public prose keeps both endpoints of a uniquely retained source range but
omits its intervening unit or source-relative timeframe, the same pass restores
that exact source range display. It abstains if more than one retained display
has those endpoints.

Metric relationship validation recognizes compact regional tables only when a
preceding row explicitly supplies unique category labels and each positional
row has exactly the same number of numeric cells. The inferred
region/category/value binding prevents the first cell after a row label from
being treated as the row's only value. A mismatched region, category, period,
cohort, denominator, or ambiguous/incomplete row remains a blocker; an
adjacent value cannot authorize a claim.

Before this pass evaluates an insight, its displayed evidence is rebound from
the uniquely linked canonical evidence span; model-supplied evidence prose is
not an authority for public grounding. If a final-insight body contains a
material numeric display absent from that canonical evidence and its retained
metric, the body is replaced before initial validation with the exact linked
evidence statement. The pass never manufactures a display, selects among
multiple source values, or changes unsupported non-numeric prose. Numeric-only
comparison permits a standalone display to omit a timeframe only when every
other canonical primitive matches its linked source; two explicit, conflicting
timeframes remain a validation failure.

Artifact-quality checks evaluate a visible source topic heading together with
its accompanying topic summary, so the source heading supplies the displayed
category signal. Chart captions and key-figure labels are treated as structured
display labels rather than sentence prose, while their other retained-text and
grounding checks remain active. Opening-sentence detection also keeps dotted
abbreviations such as `U.S.` with the following clause.

After a vector store has indexed a source, retryable provider failures while
mirroring locally retained taxonomy/category metadata are recorded as deferred
metadata synchronization and do not stop report analysis. The canonical local
classification, source artifacts, and every validation/readiness gate remain
unchanged; non-retryable metadata contract or configuration failures still stop
the workflow.

Complete report titles remain retained in source evidence and metadata. At the public rendering boundary, the complete normalized title is used in the HTML heading and derived SEO title when it fits the configured display limit. When it does not fit, a colon, en dash, or em dash followed by whitespace marks a clarification subtitle and only the primary segment is used. The renderer never character-truncates a primary report name, avoiding cover-layout overflow without rewriting source provenance or splitting ordinary hyphenated words.

Public SEO titles append an inferred source year only when the normalized report title contains no year. A title-contained year remains the report's public identity even when source-period metadata differs. Explicit source periods render as `Period`, not as a report-edition label; when an inferred year conflicts with a title year and no explicit source period establishes its meaning, it is omitted from public identity. These presentation rules do not alter retained source metadata.

## Provenance and staleness

The retained provenance distinguishes the internal acquisition path, internal archive URL, publisher landing page, original report URL, and MarketLense article URL. Internal locations are recorded only as retained hashes and are never legal public original-source links. A public source hyperlink is allowed only when it matches resolved publisher provenance; otherwise the source section renders `Source URL: Not available` without a link. Missing a public URL alone is not a publish blocker; unresolved publisher identity, unsafe URLs, or missing source disclosure remain blockers.

The readiness decision becomes stale if the final HTML, normalized publication projection, any hashed artifact, configuration, policy, producer revision, or expiry changes. The WordPress projection verifies the same body hash after image URLs are replaced by WordPress media URLs, so the upload step cannot silently change public text, links, or metadata.

## Advisory measurements and repair

The retained report includes non-blocking measurements for insight-role diversity, repeated syntax, excessive verbosity, card-to-insight, figure-to-evidence and figure-to-insight linkage, source-note completeness, and action specificity. They are review signals, not a public score. A public card is accepted only when it carries the retained candidate ID, evidence ID, source page, insight ID, and caption; weak or incomplete cards are omitted by rendering rather than displayed as limited evidence. A source section without a public original-source link must instead state `Source URL: Not available`; a local path, Drive URL, or unverified URL is never an acceptable substitute.

## Repair and waivers

Only a failed field with retained source text, explicit evidence ID, and a supported existing regeneration target may be regenerated. Passing fields remain unchanged. A source-fidelity, numeric, metric-relationship, or grounding failure quarantines its implicated evidence IDs from that atomic repair: its prompt receives only deterministic, retained alternative evidence selected from the source packs. The rejected public copy and synthesis context are diagnostic inputs, never substitute evidence. If an approved alternative is absent, the repair diagnostic records `abstained`, does not use a generic replacement, and the final readiness artifact remains failed.

Before a regenerated artifact can be promoted, deterministic candidate validation
requires material-evidence continuity. A stable internal artifact identifier is
the default continuity key. If a regeneration normalizes that identifier, the
candidate is continuous only when exactly one material record in the same
artifact family retains the identical evidence-ID set and source-page set.
Ambiguous, cross-family, incomplete, or changed-evidence cases remain blocked;
the validator never chooses between candidate records or treats identifier
normalization as a waiver.

Targeted regeneration preserves derived artifact roots whose inputs are outside
the declared mutation scope. In particular, `topics_covered` remains byte-for-
byte unchanged for soft-copy-only repairs; it is reassembled only when `summary`
or `insights_final` is in scope. Candidate scope validation therefore measures
the requested repair instead of unrelated projection enrichment.

Final-insight regeneration also keeps its fixed-size roster one-to-one with
the prior material stable IDs. A duplicate model ID cannot displace another
retained insight: the duplicate or newly introduced slot is deterministically
replaced with the displaced prior item before candidate validation, while an
explicit repair for the first occurrence remains intact.

The former `ingest.validation.public_editorial_quality.disabled_rule_waivers` setting applies only to retained repair diagnostics. It cannot waive the signed final HTML/projection decision or allow WordPress to reinterpret a failed artifact.

## CI and human review

`python -m scripts.ci.check_public_report_quality --minimum-reports 15` renders the retained golden corpus, requires zero active render/editorial blockers, and compares advisory coverage and duplicate counts to `public_editorial_quality_baseline.json`. Run the blinded human-review template in [public-editorial-human-evaluation.md](public-editorial-human-evaluation.md) on the retained 30-report corpus before declaring the editorial-quality acceptance criterion complete.
