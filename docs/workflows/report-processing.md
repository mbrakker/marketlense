# Report Processing

> **Documentation type:** Current reference
> **Canonical topic:** Report processing workflow
> **Update trigger:** Ingest, extraction, analysis, rendering, or checkpoint changes.

## Canonical report workflow entrypoints

`src/orchestrators/ingest_orchestrator.py::run_ingest` controls batch ingest. It delegates individual files to `src/orchestrators/ingest_file_orchestrator.py::run_ingest_file`, which validates source material and invokes `src/orchestrators/report_pipeline_orchestrator.py::run_report_pipeline`.

The pipeline delegates stage sequencing to `src/orchestrators/report_generation_orchestrator.py::run_report_generation`; the analysis stage is entered through `src/orchestrators/report_analysis_orchestrator.py::run_report_analysis`. Queue workers use explicit `stop_after_stage` boundaries so `source_prepared`, `selection_complete`, `analysis_complete`, and `render_complete` are durable handoffs rather than implicit direct chaining. The workflow extracts and validates report text, prepares evidence and visual candidates, generates structured artifacts, validates output, and renders the publication package. At analysis and render completion, independently verified prompt-family materialisations preserve family-level provenance; an enforced prompt-only repair reuses the retained source and unaffected families, then revalidates and rerenders locally.

`resume_from_stage` supports `source_prepared`, `selection_complete`, `analysis_complete`, `render_complete`, and `latest_safe` when the applicable retained checkpoint passes validation.

Final insight selection removes duplicate claim text even when provisional
evidence IDs differ. When several final insights carry the same claim, the
selector reuses distinct wording and factual bindings from retained candidates
with the same stable insight IDs, then applies the normal candidate validators
to the resulting artifact. Evidence IDs do not make repeated public claims
distinct, and candidate content cannot bypass grounding or semantic validation.

Table-of-contents topic briefs preserve Unicode text and supplied section IDs.
Title-only matches bind to pages only when the normalized section title is
unique; ambiguous headings retain the topic without borrowing another
section's pages.

Regeneration-attempt lineage is part of the retained analysis checkpoint. A
resume preserves each candidate artifact location, candidate audit location,
and promotion outcome, so render/readiness evaluates the artifact that the
analysis stage actually promoted; a missing value in a legacy checkpoint keeps
the contract default rather than being inferred.

A render-only resume reuses report-card assets only when the complete validated
report-card manifest is also retained. If that manifest is missing, the renderer
regenerates the deterministic cover set and manifest before the package can
reach the blocking publication boundary; it never reports a package as ready
with orphaned card assets. Each small, medium, and large cover records its own
SHA-256. Warm reuse checks the saved bytes together with the safe path,
dimensions, style, and semantic fingerprint; a checksum-less legacy asset or
changed file is regenerated.
The manifest must be written successfully before readiness can pass. When the
summary abstains, final insights must retain at least one complete, directly
supported sentence of 18 words or fewer for the compact card. If no such insight
is available, card rendering fails with `card_tldr_compact_invalid` and readiness
remains blocked. Insight generation and repair preserve exact population and
denominator scope; a per-group value cannot be restated as an across-group value.
The manifest is persisted with a compact target-hash and random-token temporary
filename and atomic replacement. The shorter name keeps deeply nested isolated
output paths within the supported Windows path limit while retaining per-target
write serialization and stale temporary-file cleanup.
Deterministic cover seeds hash the semantic artifact payload without its
`_cache` execution telemetry, so cache hits and misses do not alter cover
identity while content changes still do.

PDF previews, refinements, and crop regions keep fingerprint sidecars beside
their rendered artifacts. Crop artifact filenames and, when a deep workspace
would otherwise exceed the Windows-safe path budget, their report directory
are deterministically compacted with a content-derived suffix. Concurrent
workers may produce the same eligible artifact, so each sidecar write uses a
unique temporary file followed by an atomic replace. A bounded retry absorbs
transient Windows replacement contention. This makes the cache race-safe
without treating a missing sidecar as a valid cache hit; an interrupted write
is simply regenerated.
Crop-refinement boxes use canonical unrotated, crop-relative PDF points. The
page-render contract records the rotation/crop/media boxes and versioned affine
maps between those points, the displayed page, and image pixels. The model sees
candidate boxes in the displayed frame and returned boxes are mapped back once
before PDF cropping. Invalid model geometry is rejected; out-of-page or
near-page expansions fall back to the validated source candidate, unless its
source metadata explicitly identifies a full-page target. Final crop rendering
maps canonical boxes through page rotation before applying the image clip.
Primary figure extraction applies the same 240-character absolute-path budget
before asking PyMuPDF to write its image. Deep isolated runs deterministically
compact the report asset directory and, when needed, the image filename with a
slug-derived suffix. If the output root itself leaves no safe path, figure
extraction returns its existing no-image result instead of surfacing a native
file-write exception through the report-selection queue.
Report-analysis packs use the same bounded-path rule at their canonical store
boundary: both the final pack destination and its atomic-write temporary path
are checked. When either exceeds its Windows path budget, the report directory
is deterministically compacted with a slug-derived suffix. Every producer and
downstream reader resolves that one canonical path through the analysis-pack
service, including the crop-refinement cache; a directory that still cannot fit
fails with `analysis_pack_path_too_long` instead of a later generic write
failure.

Immutable analysis-generation files retain the same report directory, full-hash
layout, manifest, and shared writer lock. On Windows, their destinations and
atomic-write temporary paths must also fit the Windows safety budget; an
oversized generation fails before its manifest is changed. On POSIX, generation
writes use the native filesystem limits and the same atomic replacement
protocol. A POSIX generation whose paths exceed Windows limits is not portable
to Windows without relocating the output root; its format is unchanged.

PDF cache paths use the same safety budget for both the final destination and
the unique atomic-write temporary file. Deep isolated runs compact the cache
directory and key filename together, so neither `os.replace` target exceeds
the supported Windows path length.

Final figure selection promotes only an accepted `publication_strict` crop
rendered at the configured final DPI and carrying its QA sidecar and image
SHA-256. Crop cache entries bind both the image and QA sidecar checksums;
candidate previews are re-rendered at final DPI before selection. The report
renderer rechecks the fingerprint and QA sidecars, candidate/page/type, image
checksum, strict profile, and configured final DPI. Missing, changed, or
mismatched proof omits the figure and records a bounded rejection reason.
Legacy or embedded images without this proof are omitted.
Native extracted text remains keyed by the original source MD5 and extraction
limits. OCR-derived text is keyed by the verified checksum of the rendered OCR
PDF, extraction limits, and extractor generation; a legacy OCR-text entry
misses after this identity transition. If the rendered artifact has no verified
checksum, extraction runs without OCR-text cache reuse. Cache events record the
hashed key and hit or miss reason without source text.
OCR chunk responses must contain exactly one entry for every chunk page;
explicitly blank pages are valid, but missing, duplicate or malformed entries
fail rather than being assigned or synthesized. OCR cache identities include
the page-roster validation version. When native text was truncated by its
character budget, evidence extraction expands the source text before building
page spans, within the configured evidence-extraction safety limit.
Text cache schema `2.0` requires one valid page record for each extracted page,
with ordered page numbers inside the source range and an exact global character
count. A `1.0` text cache remains compatible only when it includes complete,
valid page records; a legacy cache without page spans is regenerated. The
global text may be a legitimate truncation of page-level text and is not
required to equal a page-text concatenation. Invalid cached PDF page counts,
contents-page positions, or confidence values are also regenerated through the
canonical PDF services.
The cached-PDF MD5 sidecar is reusable only when schema version `2.0`, the
exact Drive file ID, observed byte size, and exact observed modification time
in epoch nanoseconds match the request. Missing, second-granularity legacy,
unsupported, or foreign-identity sidecars are cache misses; when the exact
timestamp is unavailable, ingest recomputes the checksum from local bytes
without reusing or writing a sidecar. Otherwise ingest repairs the sidecar
with an atomic replacement. Filesystem stat identity does not detect a change
that deliberately preserves all observed metadata.
Pipeline checkpoints apply that rule at their own canonical path boundary. If
the normal pipeline, file, and stage hierarchy would exceed the same atomic
write budget, both writer and reader deterministically use a compact,
SHA-256-derived hierarchy. The checkpoint payload continues to retain the
complete pipeline, file, and stage identities; compaction never relaxes
checkpoint validation or replaces an I/O failure with success.
If a report pipeline still observes a missing local processing artifact, it
maps that OS-level condition to the configured bounded report-pipeline retry;
a persistent missing source or artifact remains a typed terminal failure.

Category selection is evidence-first. After the normal structured-output
recovery and one targeted category repair, a candidate that still has no
configured central support is explicitly recorded as an uncategorized
abstention. A complete fit response that rejects every configured category
with an explanation is recorded the same way even when no ambiguity repair was
needed. The report is not blocked and no portal category is invented; each
rejected candidate and its remediation status remain in the retained
category-fit audit payload. Publication readiness accepts only a non-empty,
fully rejected and explained fit set with the matching abstention marker; an
absent, ambiguous, or malformed category assignment still blocks publication.

Card titles retain the complete canonical title. The approved `xlong` scale
supports readable, normally spaced titles through 140 characters; only an
unbreakable token or a longer title is a render error, rather than silently
truncating public source metadata.

`ingest --force-report-cards` requests `latest_safe` when an existing rendered
package needs repair. Checkpoint validation includes the current editorial-plan
contract, so a legacy artifact package without that plan is rejected and the
pipeline restarts from the latest compatible retained stage. New files follow
the normal pipeline and therefore never request a nonexistent checkpoint.

A frozen-cohort replay receives one new, cohort-wide validation attempt number
with its previous attempt as parent. Every stage in that replay uses that same
lineage, so a recovered result supersedes a prior terminal failure without
mixing reports from different passes. Only a skipped result that explicitly
reuses a retained HTML package is eligible for a `publish_ready` closure;
state-only skips remain typed failures. A forced card/render repair also bypasses
the ordinary state “already processed” shortcut, so it can actually reach the
approved resume stage.

A completed render checkpoint is reusable only with an explicit passing
`publish_readiness` decision. A legacy, absent, or failed readiness decision
rejects that checkpoint and makes `latest_safe` fall back to an earlier validated
checkpoint; HTML existence never supplies readiness by inference.
The readiness artifact records a failed `publish_readiness.report_card_manifest`
rule when rendering did not produce the current card manifest, even if partial
HTML was written.

Once promotion or rollback has selected the canonical artifacts and the final
HTML is rendered, report finalization materializes exactly one
`retained_claim_validation` package immediately before publication readiness.
The package binds the report ID, final artifact and publication-projection
hashes, evidence-pack hash, source ID and checksum, validator versions,
configuration and policy hashes, claim/evidence identities, and any retained
semantic execution identities. The validation-stage package is only a
candidate: finalization reuses each semantic result only when its exact claim,
deterministic checks, evidence references, report, source, validator,
configuration, and policy identities still match. Results for changed claims
are discarded. The final package combines only matching semantic results with
deterministic checks rebuilt from the canonical artifacts, without a provider
call. Unsupported and unresolved factual claims remain `not_publishable` and
block readiness. The evidence-fidelity rule matches rendered claims against
untrusted findings by the typed source-pack and evidence-ID pair. Bare legacy
evidence IDs without typed source references continue to match conservatively.

The final package is written through the atomic report-analysis store before
readiness is evaluated. A finalization rerun with unchanged inputs has the same
package hash. If a required identity or final input prevents materialization,
the render outcome terminates with a typed
`retained_claim_materialization_*` reason. Readiness reads only the report's
final package; a candidate-only package is `package_invalid`, an absent final
package is `package_missing`, and a current package with unsupported or
unresolved claims is `not_publishable`. Readiness performs no semantic or
model calls and still rejects every stale artifact, evidence, source,
validator, configuration, policy, or semantic-execution identity.

If checkpoint lineage is subsequently found non-reusable, its retained processed
state does not suppress the next normal immutable-cohort replay. The ingest
selector explicitly returns that source to the repair path while preserving the
idempotent skip for reports whose retained readiness decision still passes.
When every `latest_safe` checkpoint is non-reusable, the repair pipeline starts
fresh from the already retained source PDF instead of consuming a rejected
checkpoint or aborting; the normal source, analysis, validation, and render
checks then establish replacement lineage.

The same render outcome fails closed when required report-card metadata, such
as publisher, fails public-metadata governance. Such a package remains a render
error with the typed reason and cannot be mistaken for a publication candidate.

Rendering also fails closed when the matching canonical analysis validation is
not `pass` after its bounded regeneration loop. The workflow records
`validation_failed` with no final HTML path, skips metadata-to-HTML linkage and
publish-readiness creation, and retains only the analysis artifacts and
candidate audits for diagnosis. A rejected regeneration candidate therefore
cannot be rendered as a public package or replace the artifact/validation pair
from which the next bounded attempt is planned.

Report-analysis validation makes one bounded local retry for execution errors.
If the required validator still returns a retryable `AppError`, the orchestrator
preserves its safe error code and cause identity and returns it to the durable
workflow queue for its configured bounded retry. It does not turn that failure
into an ordinary failed content report. Completed unsupported-content results
remain validation findings and do not trigger queue retries. Nonretryable
execution errors and unexpected exceptions remain fail-closed with a stable
`validation_execution` issue and no raw exception text in the diagnostic.

Before a regeneration candidate can be promoted, the deterministic candidate
gate checks changed factual soft-copy claims against their selected retained
evidence using the retained-claim validator. A changed numeric claim whose
value or unit is not entailed produces a claim-scoped
`regeneration_claim_support` issue with its stable claim ID and evidence IDs.
Interpretive and recommendation claims remain outside this factual quantity
gate. The normal numbers, grounding, and semantic validators still run on the
candidate; a failed candidate remains an audited snapshot and never replaces
canonical `artifacts.json`. When a numbers issue has an unambiguous retained
soft-copy claim, it carries that claim's evidence IDs for the repair planner.
Candidate audits also retain original and selected evidence IDs and source
pages for each soft-copy claim, including a rejected numeric repair.
For a claim-scoped `REBIND_EVIDENCE` repair, the retained evidence package uses
direct `findings` and `quote_candidates` only. Generated DocMap section
summaries cannot serve as direct source evidence for a factual rebind. If no
eligible direct alternative remains, the repair abstains from the claim rather
than preserving a section-summary binding.

Inside the analysis validation loop, each targeted repair attempt plans the
smallest mutable unit and resolves its strategy from an ordered, materially
distinct ladder before any model call:

1. Deterministic canonical correction when the failure is uniquely
   source-provable — canonical report identity (`metadata.title`,
   `metadata.publisher`) copied from the retained doc-map identity, an exact
   quote restored verbatim from its retained quote candidate, or protected
   insight metric fields copied from the retained same-stable-ID candidate.
   These repairs make zero model calls, are validated with the candidate, and
   travel with promotion/rollback as bounded payload identity overrides
   (`title`/`publisher` only).
2. A claim-scoped rewrite from the current valid evidence.
3. A rebind to the best compatible retained alternative, ranked by the bounded
   typed compatibility scorer (entity/subject, metric value and unit,
   geography, cohort/denominator, timeframe, observed/forecast status,
   source-page proximity, bounded lexical relevance). Quarantined evidence and
   evidence that conflicts on any protected dimension can never win; when no
   compatible alternative exists the repair abstains instead of inventing
   support.
4. Removal/abstention of the unsupported atomic item.

Insight selection retains each stable insight ID at most once, including when
candidate and final stages use different wording for the same item. Its
selection revision participates in the artifact cache identity. A safe-removal
replacement must introduce no new public-quality failures; unchanged failures
on retained siblings remain visible to their own repairs and final validation,
instead of preventing the failed item from being replaced.

When the exhausted grounding target is an insight's `so_what` or `now_what`,
safe removal clears only that exact implication field and retains the insight's
supported text and evidence binding. The planner authorizes that leaf directly;
errors in the insight's factual text still use the whole-item removal path and
must pass the normal candidate gate. Deterministic dependent rebuilding keeps
an accepted summary abstention when the Summary source root is byte-identical;
a changed Summary is rebuilt and validated normally.

Before a strategy in steps 2 or 3 reaches a provider for a quarantined Summary
claim-map target, the orchestrator checks the same canonical grounding package
used by regeneration. If it has no retained evidence, that strategy is skipped
and the existing ladder advances to safe removal, which remains available only
when the planner has an exact removal path. Summary claim-map failures resolve
evidence from the failed map entry alone, so sibling entries cannot lend their
evidence IDs or pages.
Repair action and strategy are planner-owned contract fields; provider echoes
are ignored while the returned patch remains constrained to the planned paths,
evidence, and candidate validation.

When several sentence-indexed claims in one public text family are repaired or
removed together, their paths are applied from the highest sentence index to
the lowest. This keeps each later mutation aligned with the original canonical
sentence grid as earlier sentences disappear.

For a blocking insight grounding failure, the planner also includes grounding
warnings on other leaves of the same stable insight. Unrelated quality warnings
do not expand the repair. An evidence rebind lets the planned repair select a
retained evidence ID and update the failed insight text; canonical artifact
binding then supplies its evidence text, pages, and source spans from the
retained span index. Candidate scope validation associates the evidence IDs
reported by each validated repair decision with that decision's authorized
changed paths, then recomputes the binding from retained source data. It accepts
the rebind only when the same insight's decision selected that evidence and the
evidence text, pages, and source spans match exactly.
Grounding evidence for an insight or summary claim combines the retained
finding statement with its authoritative source-PDF page when that page is
available, preserving qualifiers such as geography that a derived sentence may
omit.

Summary safe removal applies only to the exact claim-map or sentence paths in
the plan. When one target contains both public-copy and claim-map issues, the
generator resolves and removes each exact item together. If a public sentence's
retained provenance hash is stale, the planner's matching claim-map issue may
identify it only when both issues share the same retained claim identity and the
map text exactly matches one canonical sentence in that field. Otherwise the
attempt terminates with `summary_safe_removal_target_unresolved`; it does not
guess from neighboring claims. A family-level quality finding cannot identify
a sentence, so safe removal uses only independently identified claim IDs or
hashes for the deletion; the family-level finding remains subject to the full
candidate validation gate. Claim-map removals are applied by their original
item identity or index before the remaining authorized paths are copied, so
removing one entry cannot overwrite or duplicate its sibling. If removing a
sentence would empty a required summary field, the generator may reuse a
claim-map sentence only when retained summary provenance already binds the
identical sentence and evidence ID to canonical source spans, and the sentence
fits the field's existing length contract. Otherwise the attempt terminates
with a typed `summary_safe_removal_no_supported_replacement` reason; it does
not clear unrelated summary fields or let card validation fail later with an
unexplained empty TLDR.

When a LinkedIn post cannot be repaired at claim scope and the safe-removal
strategy clears the whole post, its retained soft-copy claims are cleared with
the public text. The provenance coverage check remains required before the
candidate is stored or promoted.

After a rollback, the next attempt restarts from the last promoted artifact and
the attempt's strategy fingerprint records the repair action, strategy, and
evidence actually selected by the generator, so a failed combination cannot be
repeated under another nominal label. Candidate audits retain this fingerprint
with the typed repair delta.

An insight or summary repair can also change the evidence displayed in the
derived topic inventory. Candidate scope validation rebuilds `topics_covered`
from the unchanged table of contents and the candidate's retained evidence;
only that exact deterministic change is eligible for promotion.
The same proof includes chart insight cards derived through key figures when
a summary repair changes the card inputs.

Before analysis, source preparation resolves one canonical report title using a
fixed hierarchy: an explicit cover/title-page title, a repeated in-document
header, clear source content, a clean acquired filename, then only specific,
credible PDF document metadata. Generic application/document labels (including
`PowerPoint Presentation`, `Presentation`, `Document`, `Report`, `PDF`,
`Untitled`, and Microsoft Office labels) and filename-only hashes or internal
IDs are rejected. Scoring rewards prominence, recurrence, publisher/report
language, and edition alignment; generic metadata cannot outrank visible source
evidence.

Only a material deterministic tie permits one bounded identity-resolution model
call. It receives the cover/title-page image, the first pages' text, filename,
and document metadata, and returns only title, edition, publisher candidate,
confidence, and short evidence. Model evidence is accepted only as a list;
missing or malformed evidence abstains to an empty evidence set rather than
interrupting title resolution. It never regenerates editorial artifacts.
The resolution is checkpointed and is the title authority for new source
preparation. If it finds no candidate, rendering may use the document-map title
only when that complete title appears in the retained first-page source text.
Grounding also accepts a public title only when it exactly matches the retained
explicit cover/title-page resolution. A generated DocMap heading cannot
contradict or replace that direct source identity. Rendering treats the same
verified explicit title as authoritative even when it matches a runtime title
or report slug, so its generated-looking execution name cannot invalidate
visible source evidence.
A generic/missing final title or one that conflicts with an explicit visible
source title remains a typed hard failure. Recovery is routed to
metadata/identity resolution rather than editorial regeneration. A missing
verified public source URL does not block that package; the public attribution
states `Source URL: Not available`.

Public title selection rejects runtime file-name slugs and decodes URL-encoded
canonical, PDF-metadata, and document-map titles before they reach the HTML,
metadata record, or source attribution. The cover's core signal selects one
grounded final-insight sentence for both fields. When the retained claim is too
long, deterministic clause selection keeps a short complete strategic clause
(including a supported outcome phrase) and never splits structured numeric
tokens such as thousands separators, times, or ratios. If no safe short clause
can be retained, the complete selected sentence is the heading; if no complete
sentence exists, the signal panel is omitted rather than emitting generic
system copy.

Card-cover title layout preserves the complete normalized title. When an
title word or hyphen segment is wider than an empty title line, the deterministic
cover renderer may wrap it at character boundaries for visual layout; it never
truncates, replaces, or adds title content. The configured title rectangle and
minimum font size remain binding, so a title that still cannot fit fails with
the typed cover-title overflow rather than producing an unreadable asset.

Acquisition persists canonical source identity before its terminal telemetry
for every retained, hashable successful artifact: a downloaded PDF and a
verified on-site capture follow the same source-record and observation path.
A configured publisher carries both its stable `publisher_id` and display name
on the acquisition request. The stable ID is retained in source identity and
resource accounting so admission can enforce a per-publisher cohort limit
without inferring provenance from a Drive filename or folder. For a retained
Drive artifact that has no prior source record, admission may establish that
identity only after local PDF integrity and text checks pass and the bounded
document sample contains one unambiguous publisher imprint. A repeated,
standalone `www.<publisher-domain>` header on at least two sampled pages is
such an imprint; its domain is retained as the publisher identity together
with the exact MD5 and Drive-artifact reference. This records a normal source
row and immutable identity observation before the cohort is frozen. Filenames,
folder names, and Drive IDs are never publisher evidence, and a document with
no unambiguous imprint remains ineligible for that limited cohort.
An accepted email request has no artifact to hash, so its telemetry status is
`provisional` until mailbox delivery retains and verifies the attachment; it
is never treated as a resolved or cohort-eligible report merely because the
form submission succeeded.
Mailbox ZIP materialization enforces code-owned caps of 25 MiB per attachment,
500 archive members, 16 MiB per member, 32 MiB total uncompressed data, 100 PDF
members, and a 100:1 compression ratio. It checks declared metadata before
decompression, streams PDF output under hard byte limits, validates the full
archive before writing, and atomically publishes each extracted PDF. A rejected
attachment returns a stable indexed candidate failure and does not suppress a
valid sibling attachment.

Before a Drive duplicate is acquired, ingest resolves the existing canonical
source identity from the Drive MD5 and checks the canonical report store for a
completed package with the same resolved identity and exact `md5:` content
hash. It never uses the title, publisher, filename, URL, Drive ID, email path,
or local path as a reuse key. A compatible ready package is returned as a
normal skip without a second download, PDF/OCR/extraction/vector/model pass or
independent report package. A stale rendered package resumes the matched
canonical owner from `analysis_complete`, so the existing minimum-regeneration
planner and E9 prompt-family materialisation logic decide the smallest safe
repair. The direct report-pipeline boundary makes the same owner substitution
for other acquisition routes after they have supplied a verified MD5; this
keeps route-specific acquisition separate while preventing duplicate research.
Missing, legacy, conflicting, ambiguous, or non-MD5-verifiable identities
remain on normal processing. The source-reuse events retain only an opaque
incoming reference hash, the canonical identity, matched package owner,
checkpoint, decision reason, and bounded avoided-work counters.

When a selected browser-route playbook contains validated private-API evidence,
acquisition attempts its deterministic HTTP route before browser preflight,
browser launch, or Browser Use. Endpoint schema, method, repeated-success
evidence, accepted status, required response markers, JSON-pointer extraction,
and final PDF validation remain mandatory. Any stale, rejected, or unavailable
private-API result records its fallback reason and continues through the normal
browser acquisition route without changing promotion thresholds.

Browser-form blocker claims are untrusted terminal evidence. The
`blocked_missing_identity_field` classification is emitted only when
deterministic matching of the encountered required fields against the resolved
identity profile (including publisher overrides and semantic aliases) finds an
effective value missing. A model claim alone cannot suppress an otherwise
configured form flow.

For `browser_email_form`, before a Browser Use agent is constructed, the
browser service attempts standard visible text inputs, native selects, and
comboboxes using only the resolved configured identity profile (including a
publisher override). The deterministic browser payload retains every resolved
configured identity field, so a late publisher-specific required enum remains
available to its matching control. It can check required legal/report-delivery agreements,
but never optional marketing or newsletter choices. A required field or select
with no matching configured value returns the typed
`blocked_unknown_required_enum` result; the workflow never generates text,
chooses a first visible option, or guesses an identity value. Unsupported DOM
controls, page drift, and failed deterministic interaction retain the existing
Browser Use fallback.

When a browser route reaches a PDF, a current-session local PDF that passes
normal artifact validation is retained even when its filename differs from the
landing-page title, provided its filename ties it to a browser-observed PDF
URL. If no file was emitted, recovery may fetch a PDF URL only when the browser
itself observed it as a document request; ordinary unobserved URL
candidates still require report-identity matching. Both paths retain the
existing native-PDF validation rather than treating a browser claim as
successful acquisition.

The same deterministic pass runs directly on Browser Use's asynchronous
`BrowserSession`; it awaits the already-open preflight page rather than opening
another session or bypassing form handling because startup is asynchronous. If
it must fall back, the Browser Use Agent runs on that same event loop, rather
than through a second `asyncio.run()` lifecycle that would invalidate the
retained CDP session.

When a standard required select or combobox is unresolved but the configured
identity profile may directly support one of its visible options, the service
makes one constrained model call before Browser Use. The response must cite an
exact configured key/value and an exact observed option; both are validated
before the existing deterministic helper fills the control. An unavailable,
invalid, or ungrounded response preserves the typed blocker rather than
guessing or escalating the identity decision to Browser Use.

A deterministic submit records the actual terminal URL, title, and HTML rather
than asserting confirmation fields. The existing terminal-evidence finalizer
is the sole authority for accepting email delivery, so a visible confirmation,
form disappearance, URL change, or other established terminal evidence must
verify the submit before it is considered successful. A verified deterministic
form therefore incurs zero Browser Use model calls and is never submitted
again by the fallback path. An unverified, ambiguous, or unsuccessful submit
keeps the existing preflight browser session and continues to Browser Use from
that exact page state; only an unknown required identity value ends as the
typed blocker without a Browser Use call.

After repairing a required lookup, the browser helper recognizes the report
form's visible `Access`, `Unlock`, and `Resource` CTAs as submit actions, in
addition to conventional submit/download/send labels. It applies that matching
only on the discovered form and still requires terminal confirmation evidence.
When a route is promoted for reuse, failed or unverified actions remain in the
attempt audit but are excluded from the active playbook; only successful,
verifiable steps become reusable guidance.

`region` and `covered_period` are optional card labels: placeholder, extraction
leakage, and prose-like values are deterministically omitted before manifest
validation, while a placeholder publisher or extraction leakage in required
metadata remains a blocking error. This prevents internal labels from reaching
WordPress without inventing metadata.
The report-card contract permits those omitted optional labels and renders an
unknown geography rather than manufacturing a period or location.
When a covered period is a complete month-by-month list, the card image uses
its deterministic first-to-last month range so the fixed small cover remains
readable; the complete period is retained in the manifest and HTML.

Run a configured batch with `python -m src.cli ingest --attempt-limit 1`. The
selection controls have deliberately distinct semantics:

| Control | Meaning | Release/reliability use |
| --- | --- | --- |
| `--cohort-size N --cohort-manifest <path>` | Freeze exactly `N` admitted reports, persist the immutable ordered membership, and retain every later failure in the denominator. | Required mode. |
| `--attempt-limit N` | Process no more than `N` unique selected reports; an error remains an attempted result, not a missing success. | Bounded ordinary operation only. |
| `--success-target N` | Explicitly continue with later candidates until `N` reports succeed or no candidates remain. | Prohibited. |

`--limit` is a deprecated alias for `--attempt-limit`; it emits a migration
notice and cannot be combined with the first-class option. Every acquired source, including
ordinary and success-target ingest, passes one deterministic admission
preflight after local acquisition and before vector-store creation, evidence
generation, OCR, or editorial model work. It verifies the retained artifact,
supported PDF type, parser structure, checksum identity, exact duplicate and
non-blocking near-title signal, active quarantine, bounded native text,
configured size/page limits, a non-public Drive-source classification, stable
title fallback, publisher sentinel, required evidence-family potential,
runtime paths/dependencies, model-policy coverage, and a bounded budget
forecast. The typed outcome is one of `admitted`, `duplicate`,
`unsupported_document`, `corrupt_source`, `insufficient_content`,
`missing_source_identity`, `policy_blocked`, `budget_blocked`, or
`quarantined`. Each decision retains the preflight version, configuration and
policy identities, deterministic decision hash, and bounded inspection and
forecast values. It does not create a vector store.

The report-pipeline entrypoint fails closed without that retained decision
hash. The durable report queue performs admission only for the first source
stage, retains the decision in the funnel, and carries its identity through
later checkpoint payloads; a legacy checkpoint without the identity is
admitted before it can resume. This prevents repeated text inspection while
also preventing a vector-store or editorial call on an unadmitted source.

Rejected sources return a skipped ingest outcome and are written to a retained
`out/admission/<run>-<decision-set>.json` acquisition/admission funnel. Fixed
cohorts also embed that decision set in their immutable manifest. They are not
admitted cohort members and therefore never enter the ingest reliability
denominator. A normalized title match remains only an operator
signal: the workflow never merges different content identities merely because
their titles are similar.

Release and reliability validation use `--cohort-size N --cohort-manifest
<path>`: files first pass that same admission, then the exact admitted IDs are
atomically persisted before report-generation work begins. The ordered
candidate pool continues only while this pre-manifest admission has fewer than
`N` accepted sources; a rejected candidate is retained in the manifest funnel
but is not silently included. After the manifest is written, no failure can
trigger a replacement. Re-running with only `--cohort-manifest <path>` replays
the same immutable members without a Drive reselection. A malformed manifest,
duplicate member, size mismatch, rejected admission candidate cannot enter the
cohort, and an insufficient eligible population fails closed. Admission
prefetches each selected source PDF and carries its deterministic local MD5
into the cohort member when the Drive listing omitted that metadata. The same
value is checked against PDF integrity before the manifest is frozen; it is not
inferred from a title or replaced with a non-content identifier. A filename is
optional in the metadata-only listing mode and is used only as an additional
duplicate signal; it is resolved later when presentation needs it, never
treated as required source identity.

New cohort manifests use schema `1.2`. Each member records its immutable
`report_id` (the Drive file ID), admitted `publisher_id`, canonical
`source_identity_id`, exact source-PDF MD5, and selection reason. The manifest
records the configuration hash, policy hash, cohort ID, derived validation-run
ID, and a redacted effective-configuration snapshot. Loading recomputes the
cohort and validation identities from those records, so an edited member list
fails closed rather than silently changing an existing cohort. Schema `1.0`
and `1.1` manifests remain readable for replay inspection, but a historical
checksum in `source_identity_id` is never accepted as canonical attribution.
A new membership must be frozen into a schema-`1.2` manifest with canonical
identity.

If an interrupted run cannot recreate its configuration identity, do not alter
the original manifest or admit replacements. The canonical provenance-recovery
operation may create a distinct linked manifest only when its policy hash still
matches. A producer revision transition requires explicit operator opt-in and
is retained as such; it copies every immutable member unchanged, derives a new
validation-run ID from the current configuration, and retains the source
manifest, source identities, operator reason, and timestamp. The normal `ingest
--cohort-manifest <linked-path>` command then resumes that exact cohort.

The publisher accepted by admission is retained unchanged in every frozen-cohort
stage record and in the immutable member ledger; later processing must not
replace it with an `unattributed` fallback.

The same rule applies to the admitted `source_identity_id`: report-analysis,
OCR fallback, figure-caption, regeneration, render, and readiness descendants
retain the canonical context identity when one is already bound to the run.
The PDF MD5 remains a checksum/cache/state value and `publisher_name` remains
display/model-context text; neither may populate a canonical identity field.
An admitted canonical publisher ID may legitimately equal the display name
(for example, `Mintel`) and remains valid when it was retained at admission.
Identity guards reject only explicit unattributed publisher sentinels, never a
canonical ID merely because it matches source-backed display metadata.
An admitted workflow with either canonical identity missing fails before model
or provider work. Isolated generators may continue without an identity, but
must disable retained prompt-family reuse/materialization rather than using MD5.

Publish a fixed cohort with the same `--cohort-manifest <path>` passed to
`publish-wp`. A frozen cohort automatically creates and retains a validation
run manifest. Its immutable member ledger is populated by discovery and is
checked independently of execution attempts, so a cohort report cannot vanish
from the final audit. Every stage record carries the validation and workflow
run IDs, cohort, report/source/publisher identity, attempt lineage, artifact
inputs and outputs, timestamps, typed result and retryability, repair and
supersession disposition, idempotency state, configuration and policy hashes,
and producer build identity.

An immutable validation run may contain bounded recovery replays, each with a
new workflow-run ID. Usage telemetry therefore requires a non-empty workflow
run ID plus exact validation-run and cohort identity; it does not require a
replay to impersonate the original workflow invocation. Configuration, policy,
and producer identities remain mandatory for every usage event.

The required chain is discovery, candidate qualification, acquisition,
admission preflight, source preparation and validation, evidence generation,
structured-output repair, taxonomy, category fit, artifact generation,
regeneration, grounding and semantic validation, rendering, final HTML
validation, ingestion, publication preflight, WordPress lookup and write,
authenticated readback, and repeat publication. A blocked downstream stage is
recorded explicitly when a terminal earlier failure makes it unsafe to run.
Each admitted report must finish with exactly one current state:
`published_verified`, `publish_ready`, `blocked`, `permanent_failure`,
`abstained`, `cancelled`, or `superseded`.

In the opt-in visual-authority workflow, text extraction, retrieval and DocMap
produce source-page-bound provisional hypotheses. These do not receive a
text-only factual verdict or become canonical evidence. The model selects
candidates from that provisional pool; the selected original PDF pages are
visually corrected and independently verified before canonical verified facts
are admitted. Editorial planning and generation after admission use the
verified-fact snapshot. Missing or conflicting source bindings and failed visual
verification fail closed. Provisional discovery is not materialized into the
ordinary findings or quote-family reuse cache.

New visual-authority facts retain their complete independent page reading in
provenance, together with its digest, source identity and inspected-page binding.
When present, the reading is validated against that binding before reuse and is
available to semantic grounding alongside the fact. It is a fallible transcription,
not an independent authority to override the original PDF or silently resolve a
conflict. Earlier facts without the additive reading field remain readable; new
processing checkpoints use the current admission-policy version.

In normal mode, after evidence-pack generation and before category or editorial artifact generation,
the evidence-fidelity gate compares generated findings and quote candidates with
retained PDF-derived source text. It records hashes, source provenance,
deterministic quantity/quote/protected-fact checks, semantic execution identity
when needed, and a supported/unsupported/unresolved disposition. Unsupported or
unresolved factual entries are removed from the editorial input and are never
used as downstream fallback material. A non-empty findings pack without retained
source spans or source text fails with `findings_source_evidence_unavailable`
before pack persistence; non-empty quote candidates likewise fail with
`quote_candidates_source_evidence_unavailable`. Empty packs may still abstain. Fractional
physical pages are not coerced to integers, and multiple distinct evidence
fragments require structured-output recovery rather than silent truncation.
When the
candidate-insights model exhausts its bounded JSON repair sequence, artifact
generation instead derives a bounded
replacement pool from the remaining fidelity-approved findings and quotes; every
replacement keeps one approved evidence ID and source excerpt. Other artifact
families still fail explicitly. If the approved pool cannot supply an artifact
family's minimum grounded content, the existing family policy records an
abstention rather than recreating rejected material. Publish readiness compares
the retained `evidence_fidelity` audit with material claims actually present in
the final HTML: an unsupported or unresolved candidate blocks only when its
evidence ID is linked to rendered text. Quarantined audit-only candidates do
not block publication. Deterministic support avoids a model call; unresolved factual
paraphrases use the existing semantic-validation boundary. Structured-output
recovery and the bounded validation regeneration loop run automatically only
for repairable artifacts, then promote a replacement solely after it passes the
same evidence and validation gates.

For the final repeat, pass `--require-full-validation-manifest`. It rejects a
closure with a missing terminal state, incorrect current-attempt overlap,
unreconciled cohort/current/terminal totals, a missing cohort member, duplicate
source identity, or an ambiguous WordPress lookup. A terminal outcome by itself
is not enough: for a `published_verified` report the second, unchanged
publication must retain a successful `repeat_publication` stage with reused
idempotency and no write. An ambiguous WordPress lookup blocks before any
WordPress create or update operation.

Passing `--cohort-manifest` makes that immutable member set the authoritative,
one-to-one publish set before any WordPress operation; it is not merely an
outcome-recording argument. Each admitted member must bind to exactly one
existing, identity-compatible, publish-ready Report artifact, and every binding
must succeed before any WordPress write. A missing, duplicate, changed, stale,
incompatible, ambiguous, or unready member aborts the full cohort without
silently excluding it or admitting unrelated artifacts. The ordered binding and
its deterministic candidate-set hash are retained with the manifest/cohort and
configuration/policy identities; see [publishing](publishing.md) for the
artifact location and validation details. Authenticated WordPress lookup covers
every visible status, including drafts, so a repeat can verify and reuse a
sandbox-draft post without creating a duplicate. A cohort's initial creation
also reads its exact returned post ID before its outcome is recorded.

All required model-generated JSON artifacts use
`structured_output_service`, including document maps, taxonomy, report context
category fit, evidence packs (findings, methods, limitations, scope and quote
candidates), report artifacts (summary, insights, expert commentary, LinkedIn
material and cover semantics), and model-backed grounding and semantic
validation output. The service requests provider JSON Schema constraints when
the endpoint supports them; fixed (`const`) response values retain their
concrete JSON types so strict provider schemas remain valid. It then applies
Unicode and fence normalization,
deterministic extraction/parsing, contract normalization, one deterministic
JSON repair, one model repair using the original response plus exact errors,
and one source-evidence regeneration. Every attempt writes a bounded audit
event with report ID, artifact family, attempt, error class, provider/model,
token/cost usage, and disposition. Empty or malformed output cannot be stored
as a successful artifact. A schema-valid explicit insufficient-evidence result
may abstain only for a downstream family contract that represents abstention;
required non-abstainable families finish as a typed permanent failure when the
bounded sequence is exhausted.

Before the artifact generator enters this structured-output path, it checks
each independently retained artifact prompt family against its exact retained
provenance. The eight current routes are editorial plan, summary, candidate
insights, quotes, final insights, cover semantics, expert comment, and LinkedIn
post. The editorial plan is generated once from DocMap and grounded evidence;
it retains one report thesis plus ordered themes, each with linked evidence
IDs. Summary, final insights, expert commentary, and the LinkedIn post consume
that same plan. Remapping a plan to verified facts preserves required facts,
alternative groups and limitation bindings only through unambiguous identities.
LinkedIn uses it to select one source-supported angle: for a
broad report it explicitly presents a representative lens rather than a
whole-report recap, while a narrow report may express its full thesis. Final
insights and the metric spine provide supporting proof, with report context used
for natural publisher attribution when available.
Reuse
requires a verified report/source identity, prompt and execution identities,
provider/model and model-policy namespace, schema/validator, semantic input,
configuration-policy, and output hashes, plus a passed validation state. A
missing or unverifiable record is a normal, explicit regeneration reason. The
generator retains bounded family telemetry with requested/reused/regenerated
families, reasons, avoided/actual model calls, token/cost usage, and available
provider-call duration. Reused outputs still pass deterministic assembly and
the normal report grounding, semantic, editorial, render, and publish-readiness
gates.

Vector-backed artifact reuse additionally requires verified content identity.
Report analysis currently leaves that identity absent because provider IDs and
timestamps do not prove the indexed bytes or current store membership; absent
vector provenance disables reuse. A family that needed structured-output repair
or regeneration is retained without primary-family reuse proof, so a later run
regenerates it through the primary route before it can converge to reusable
state.

The same pre-call retained-family check is applied at the owning generator for
the document map, every enabled evidence pack, taxonomy, context-category fit,
each figure caption, semantic validation, and grounding validation. A reused
semantic payload must contain exactly one verdict for each requested metric and
non-empty quote; incomplete or mismatched retained results are regenerated,
and incomplete fresh results block validation before materialization. Empty
semantic requests are recorded as not applicable. Reused payloads are still
normalized and schema-validated before they reach the normal grounding,
semantic, editorial, rendering, and publish-readiness gates. The
former composite evidence/taxonomy/validation cache files are not compatible
proof for these independent families; absent source or vector-content identity,
or any mismatch in prompt, schema, model policy, configuration, input, output,
or validation provenance, falls through to the existing bounded recovery and
minimum-regeneration flow.

Artifact-only prompt repair is limited to the retained editorial artifacts
(summary, insights, quotes, cover semantics, Expert Comment, and LinkedIn)
and the grounding or semantic validation families, because those have precise
checkpoint-based regeneration handlers. A changed upstream prompt family such
as taxonomy, document mapping, or an evidence pack instead resumes normal
analysis from the earliest compatible checkpoint. It must never be presented
to the artifact-only executor or treated as a successful narrow repair.

The retained-corpus E9 measurement is recorded in
[the bounded evidence note](../quality/e9-prompt-family-reuse-evidence-2026-08-27.md).
It distinguishes valid-family reuse from required quality repair; a retained
output that does not pass the unchanged gates is not presented as a compatible
zero-call replay.

When a second acquisition route resolves to the same verified canonical source
identity and exact content hash, the report-store source-reuse boundary selects
one compatible retained package before duplicate Drive acquisition or at the
generic pipeline entrypoint after verified acquisition. A ready package stops
the duplicate before PDF/OCR/extraction/vector/research work. A stale package
retains the compatible upstream owner and uses the existing minimum
regeneration planner; E9 remains responsible for independently compatible
prompt families below that checkpoint. The reports database records a bounded
decision row using only a hash of the incoming route reference; unknown
model/token/cost attribution remains unavailable rather than being inferred as
zero. See [source identity operations](../ops/source-publication-metadata.md).

Each non-prunable, reference-bearing artifact response (candidate insights,
final insights, and quotes) is also checked against the canonical document map
and evidence packs before it leaves that bounded structured-output recovery
path. An unknown evidence identifier therefore supplies the recovery prompt
with the exact grounding error; it cannot be deferred until shared artifact
assembly. Summary claims remain deterministically prunable when no source span
can be bound. The final assembly grounding and semantic gates remain blocking
defence-in-depth checks.

When primary candidate-insight output is incomplete, the first-run deterministic
fallback selects only distinct findings with both a retained finding ID and
substantive finding text. The finding ID remains the evidence reference. If an
optional evidence excerpt is absent, the retained finding text is used as that
candidate's excerpt; no new claim or evidence ID is invented. Fewer than two
such grounded items remains a typed card-content failure rather than triggering
an ungrounded card insight.

Before the reference check, the artifact boundary deterministically resolves
only unambiguous source aliases to their retained canonical identifiers: case
and compact finding forms such as `F1` for `F1_digital_identity`, document-map
section forms such as `doc_map:section-1`, and the document source identifier.
Ambiguous aliases and identifiers absent from retained evidence remain unknown
and enter the bounded recovery path; no publisher-specific mapping or
ungrounded fallback is permitted.

If final-insight generation abstains after that reference check, its empty
result remains empty. Candidate insights may complete a partial substantive
final-insight response, but they never replace a safety abstention or an
unknown-evidence rejection.

Final-insight selection follows the editorial plan's ordered themes rather
than independently deriving a second theme set from DocMap. It keeps the
strongest supported representative for each theme using only the plan's linked
evidence IDs, with model scores used only as a within-theme tie breaker. For a
very broad DocMap, a narrow deterministic guard may replace redundant,
lowest-priority themes only when section-linked findings demonstrate omitted
material evidence across earlier, middle, and later source areas. It preserves
the existing plan count and uses those existing findings; it is not a chapter
quota, does not run another model call, and does not activate for narrow or
one-sided reports. The plan requires two to seven evidence-backed themes, so
summary, final insights, and expert commentary share one thematic basis without
repeating its prose.
Expert commentary receives the plan plus a bounded context of the plan-linked
grounded evidence, final-insight `so_what` cues, retained limitations, and
counter-signals; it does not use Executive Summary prose as its source frame.
A non-empty Expert View must synthesize a relationship, tension, or supported
second-order implication across multiple findings or themes. When that
distinct synthesis is not supported, the expert family retains an explicit
empty abstention rather than paraphrasing a single finding.

Candidate generation is deterministically completed from retained findings
only when needed to cover an editorial-plan theme. The fallback preserves each
finding ID, text, and source evidence; it never invents editorial claims or
turns one weak candidate into several apparent insights. Fewer than two
grounded insights remains an insufficient-evidence outcome for bounded
recovery or explicit abstention rather than a padded result.

The publish-readiness identifier gate targets identifier-shaped internal tokens
and private locations, not ordinary editorial language such as
“evidence-backed” or “evidence-linked.” This preserves the public safety check
without rejecting grounded prose solely for describing its evidence quality.
Identifier-shaped strings in a public source URL's `href` are likewise not
rendered identifiers; private Drive and local-location URLs remain blocked.

The summary's public card TLDR sentence contract is also checked inside that
same structured-output recovery path, rather than only after all artifact calls
have completed. A summary claim-map validation issue resolves to its exact
claim-map leaf before any matching public soft-copy provenance identity, so a
derived sentence identity cannot redirect a source-claim repair. During final
artifact assembly, provenance is retained only for canonical material sentences
still present in the final public text; removed sentences lose stale bindings.
If an unbound Summary has no direct claim-map evidence from which to rebuild,
the Summary family is explicitly abstained and its copy is removed. Any
remaining non-empty sentence with incomplete provenance stays blocking. An
incomplete-provenance error names its artifact family. When Summary explicitly
abstains, report-card projection may copy an existing final
insight that meets the compact sentence contract; this does not change Summary
artifacts or create new claim text. Generated artifact payloads retain the
canonical selected category IDs separately from the human-readable category
labels used to ground prompts, so the publish-readiness category-consistency
gate can compare the same persisted assignment at analysis and render time.
Public citation lines
may show report title and page references, but never internal evidence tokens
such as `quote_02`; those identifiers remain in private artifact lineage.

Category-fit reconciliation is deterministic after the model returns its
schema-valid candidate set. Each rule audit records its stable mapping-rule ID,
explicit configured semantic concepts, and the exact retained context labels
that support the rule. Exclusion rules can match only an explicit diminishing
concept in central context (`title`, `overview`, or `key_findings`); loose token
overlap and unreferenced model rationale cannot reject a category.

An evidenced exclusion deterministically rejects the candidate. Otherwise,
explicit configured inclusion support in the title, overview, or key findings
deterministically promotes a candidate to primary, regardless of the model's
advisory rejection or score. Supported but non-central high-confidence coverage
is normalized to secondary. This prevents a low-scored model false negative from
blocking an evidence-backed category. Selected category IDs are always derived
from those normalized decisions, never from the provider's advisory selection
list, and retain at most five independently central categories (one primary and
up to four secondary categories under the model contract).

A primary or secondary candidate without deterministic inclusion support, and a
high-confidence rejected candidate without enough evidence to resolve it, are
ambiguous. They trigger exactly one category-only semantic reclassification only
when no supported assignment survives; that repair is routed to its declared
ambiguous IDs plus already supported selections and cannot introduce another
category or discard a supported selection. When the model omits all candidates
but an unreturned configured category has explicit central inclusion evidence,
the deterministic mapper selects it before the report can be treated as
uncategorized. An exhausted recovery remains a typed failure; it never becomes
an empty successful analysis package. A response with no category candidates
likewise triggers the bounded recovery and then fails closed. By contrast, an
all-rejected, schema-valid candidate set is an explicit uncategorized outcome:
it is not mistaken for an empty model response during analysis. Publication is
nevertheless prohibited until both the canonical and retained category assignments
contain the same non-empty normalized category set. The canonical Technology & Innovation
rules explicitly cover reports whose dominant subject is immersive experiences,
spatial computing, virtual worlds, or Metaverse technology.

Candidate ranking deterministically splits each candidate kind into at most
four-item batches, then uses zero-temperature structured output with a bounded
4,096-token completion allowance. This preserves a complete JSON result for
every candidate without silently truncating a large batch. Concurrent ranking
calls obtain distinct ledger ordinals;
an occupied derived-projection lease is logged as a bounded deferral while the
canonical SQLite event remains the source of truth and the workflow finalizer
materializes the projection.
Use `--rescan` only when the normal cursor should be bypassed. Queue operations and checkpoint recovery are
documented in [asynchronous workflow queue](../architecture/asynchronous-workflow-queue.md).
See [validation and regeneration](validation-and-regeneration.md), [artifact
model](../architecture/data-and-artifact-model.md), and
[configuration](../ops/configuration.md).
