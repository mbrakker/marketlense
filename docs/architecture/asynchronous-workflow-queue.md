# Asynchronous Workflow Queue

> **Documentation type:** Current reference
> **Canonical topic:** Durable asynchronous workflow execution
> **Update trigger:** Queue schema, worker lifecycle, handler registry, approval, or recovery changes.

MarketLense uses one SQLite-backed durable queue platform with explicit typed
logical queues. It is an at-least-once delivery system: an expired lease can
deliver a job again, while deterministic idempotency keys, domain hashes,
readback verification, lineage checks, and unique outbox event identities are
used to make effective outcomes exactly once. It is not a generic DAG engine
and it does not claim exactly-once delivery.

Queue rows retain only scalar context and immutable references. PDFs, source
text, prompts, HTML, vectors, mailbox state, acquisition state, costs, and
publication records remain in their existing canonical stores.

## Fixed graph

```mermaid
flowchart LR
  PD[publisher_discovery] --> RA[report_acquisition]
  RA --> MD[mailbox_delivery]
  RA --> SI[source_ingest]
  MD --> SI
  SI --> RS[report_selection] --> AN[report_analysis] --> RR[report_render]
  AN --> AR[artifact_repair]
  RR --> AP[analytics_projection]
  RR --> PR[publication_readiness]
  AP --> CE[claim_embedding]
  AP --> SC[signal_candidate] --> SG[signal_generation] --> CG[cover_generation]
  AP --> BO[briefing_opportunity] --> BG[briefing_generation] --> CG
  CG --> PR[publication_readiness]
  PR --> REVIEW[human review] --> WP[wordpress_publish] --> WPP[wordpress_projection]
```

The registry declares the critical queues above plus `artifact_repair`,
`source_revalidation`, `malformed_pdf_revalidation`, `recategorization`,
`vector_retention`, `wordpress_category_update`, `public_render_repair`,
`cost_reconciliation`, and `release_evidence_generation`. It rejects an
unregistered queue/job combination and rejects an unapproved downstream type.

`workflow_queue_service.py` and `workflow_queue_orchestrator.py` are stable
public facades. Their private capability families separate queue controls,
submission, leases, completion, outbox, health, approvals, and opportunities;
and acquisition, report-pipeline, analytics, signal, briefing, publishing, and
registry handler ownership. This is an internal movement-only decomposition:
the queue names, job types, registration order, transactions, retry policy,
and event contracts remain unchanged.

## Report checkpoint handoffs

```mermaid
flowchart LR
  A[verified source artifact] --> B[source_ingest]
  B --> C[source_prepared checkpoint]
  C --> D[report_selection]
  D --> E[selection_complete checkpoint]
  E --> F[report_analysis]
  F --> G[analysis_complete checkpoint]
  G --> H[report_render]
  H --> I[render_complete checkpoint]
  I --> J[analytics_projection]
  I --> R[publication_readiness]
  R --> REVIEW[human review]
  REVIEW --> WP[wordpress_publish]
```

The report-stage handlers invoke the existing report-generation entrypoint,
which has explicit `stop_after_stage` boundaries at
these checkpoints. A selection, analysis, or render worker resumes from the
prior validated checkpoint rather than re-running PDF extraction or earlier
model work. Analytics projection has a projection-only path from validated
analysis and render checkpoints.

The analytics projection worker reads the configuration path carried by the
report queue payload when it looks up the projected source. It carries the same
path through embedding, signal, briefing, cover, and publication-readiness
jobs, so an isolated validation run keeps its derived reads and writes in the
run's configured stores.

When the pipeline returns a terminal `error` outcome, the report-stage handler
persists its typed failure code (the code prefix before an optional detail
message) on the durable queue job. It does not replace that reason with a
generic queue wrapper or schedule another retry for a terminal outcome. This
keeps queue inspection, failure recovery, and validation evidence actionable
without retaining unbounded pipeline detail.

When bounded targeted regeneration replaces an artifact family, the regenerated
artifact retains the prior `_cache.prompts` identity map. The next queue worker
therefore validates the same immutable prompt provenance before resuming render;
missing or stale identities remain a fail-closed checkpoint error.

## Frozen validation queue lineage

`submit_frozen_validation_cohort_to_queue` is the single production bridge for
a frozen validation cohort with retained source artifacts. It creates one
durable queue root, stores that exact root as `validation_runs.workflow_run_id`,
and carries the immutable validation run, cohort, and attempt provenance in the
existing typed report queue payloads. Report-stage workers project that root
into the report-only `RunContext`; they do not redefine `RunContext.run_id` for
ordinary queue work. Each child report queue submission, including
`publication_readiness`, preserves the same fields and root.

Before a validation cohort is frozen, each admitted member must retain the
canonical `source_identity_id` and `publisher_id` returned by admission/source
provenance resolution. A PDF MD5 remains a content checksum only; neither it
nor a file ID can stand in for canonical source identity. Missing or
non-canonical admitted provenance fails before the manifest is written, while
the queue bridge continues to reject a caller payload that differs from the
immutable member.

The same pair remains authoritative at every report-scoped model boundary:
`RunContext.source_identity_id` is used for retained prompt-family, validation,
regeneration, rendering, and lineage identity fields, while
`RunContext.publisher_id` is used for model-usage and budget attribution.
MD5 remains only in fields explicitly documented as content checksums, and a
publisher display name remains only a display label.

Manifest creation and each stage write compare the queue root as part of
provenance. A missing, changed, or ambiguous root fails closed, so state-db
readiness, retry, requeue, and approval evidence cannot be attributed across
workflows that happen to share a report ID.

## Bounded deferred recovery handoffs

The workflow queue remains the canonical owner of normal `budget_deferred`
jobs. The separate legacy deferred-work ledger has exactly three approved
adapters: `report_generation` resumes only from an enforced, lineage-validated
`latest_safe` checkpoint; `report_download` enqueues one durable
`report_acquisition.v1` job; and `publisher_inventory` enqueues one durable
`publisher_discovery.v1` job. Both queue handoffs retain a deterministic key
derived from the original deferred identity and recovery-plan hash, so repeated
supervisor passes converge on one pending job. Any other legacy workflow is
held in remediation; there is no generic resume adapter. A missing, stale, or
incompatible report checkpoint is likewise held rather than reconstructed.

The foundation retains a verified-reference compatibility handler for domain
adapters that have not yet been migrated. It deliberately cannot manufacture
domain outputs or perform external writes; each remaining adapter must replace
that bridge before the corresponding queue is enabled for operational work.

`publisher_discovery`, `report_acquisition`, and `mailbox_delivery` invoke
their existing production orchestrators. They enqueue `source_ingest` only
through the canonical verified-acquisition handoff: it rechecks the retained
local PDF and content hash, records canonical source-identity provenance,
upserts a report record with a distinct report ID, and then derives content and
processing-version idempotency. This prevents a mirror URL from creating a
second ingest job and prevents a reused retained Drive ID from being silently
rebound to new bytes. Email-gated sources enqueue mailbox delivery instead of calling it in memory.
`publication_readiness` records immutable readiness. Human approval remains the
default: `queue-approve-publication --yes` calls the canonical approval service
and creates only a WordPress outbox event, never a WordPress write. The explicit
`workflow_control.autonomous_publication_policy` setting in the selected
`autonomous_mvp` overlay permits the readiness handler to call that same service
for a fully ready immutable package. `--dry-run` still carries a no-write
instruction to the durable job so the real publish preflight can be validated
without enabling live publication.

## Briefing fan-in

```mermaid
flowchart LR
  P1[projected report change] --> O[deterministic opportunity key]
  P2[projected report change] --> O
  P3[projected report change] --> O
  O --> Q{source count and publisher diversity}
  Q -- not eligible --> O
  Q -- eligible --> F[immutable source-set manifest]
  F --> G[one briefing_generation outbox event]
```

Opportunity membership uses sorted source hashes and distinct publisher IDs.
Frozen or generated opportunities are immutable; later source changes collect
in a later opportunity. No cross-publisher metric normalization is performed.
The `briefing_opportunity` worker now owns this aggregation and writes the
single frozen-generation outbox event; it performs no model generation itself.
The generation configuration hash includes all bounded selection and prompt
settings, so a deliberate compatibility change can be replayed without
mistaking a prior terminal configuration for the same effective request.
The Briefing generator marks only malformed `executive_takeaways` cardinality
or missing populated string values as retryable. The durable queue applies the
configured bounded attempt allowance (the default `briefing_generation`
control permits two attempts total) and dead-letters the job when that
allowance is exhausted. Grounding, evidence, and other invalid-output failures
remain fail-closed and non-retryable; retry does not repair or invent model
content.

## Approval and WordPress publication

```mermaid
sequenceDiagram
  participant R as publication_readiness
  participant D as durable review state
  participant O as workflow_outbox
  participant W as wordpress_publish worker
  R->>D: immutable package checksum -> awaiting_review / not_publishable
  Note over D: no WordPress write
  alt explicit autonomous policy + complete current readiness
    D->>D: policy actor approves exact checksum
  else default/manual path
    D->>D: human approves exact checksum
  end
  D->>O: one deduplicated wordpress_publish event
  O->>W: materialised job
  W->>D: recheck approval + package checksum
  W->>W: preflight, idempotent write, readback
```

Approval is bound to a package checksum. An automatic actor also carries the
policy ID and effective policy/configuration hashes; the approval note retains
source validation identities. Automatic approval requires `ready` required
assets, a fresh matching package checksum, blocking publication validation, and
clean family-specific evidence: signed, unexpired Report readiness with zero
unsupported/unresolved factual claims; issue-free Briefing validation; or an
approved Signal evidence package. Warnings, review/hold/repair decisions,
override paths, and incomplete or stale evidence do not auto-approve. The queue
does not fill missing confidence values to invoke `evaluate_publish_policy()`.

A changed package is a different readiness record and has no inherited
approval. Rejection does not enqueue publication. Human and automatic paths
both call `approve_publication_package()`; the WordPress worker continues to
call `publication_approval_is_valid()`, verify the current package bytes, and
use the same idempotent publisher with authenticated readback. Live execution
remains subject to the existing target and publication gates.

New Report publication packages use a version 3 immutable bundle. The package
checksum binds the rendered HTML, readiness snapshot, analysis generation,
report-card manifest and local image and cover bytes. Resolution checks the
bundle's asset paths, hashes and required references before publication, and
the publisher uses the verified HTML and readiness snapshots even if their
retained files change afterward. The
Media preparation occurs before approval; the package binds both the source
assets and the exact prepared upload bytes, filenames and MIME types. The
package verifier snapshots the verified assets before write-capable publication
preflight, and the publisher uploads those prepared bytes without rereading or
re-encoding mutable output files.
Missing assets on a failed-readiness report remain diagnostic and cannot make
that report publishable. If required assets are missing or invalid, a separate
checksum-bound diagnostic is recorded as not publishable; it is rejected by
the Report publication resolver and cannot inherit an approval. Historical v1
and v2 checksums and approvals retain
their original semantics; they are not retroactively bound to asset bytes.
New bundles reject `<source srcset>` until that responsive source can be
projected to verified media; the existing Report template uses an `<img>`
fallback and its supported `srcset` is removed by publication projection.

## Lease and retry lifecycle

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> leased: atomic due claim
  leased --> running: worker start / attempt audit
  leased --> pending: lease expires before start
  running --> pending: lease expires, automatic attempts remain
  running --> dead_letter: lease expires on final attempt
  running --> succeeded: output verified
  running --> retry_wait: bounded retryable error
  running --> budget_deferred: canonical budget decision
  running --> blocked: operator or source blocker
  running --> dead_letter: terminal/exhausted
  retry_wait --> leased
  budget_deferred --> leased
  blocked --> pending: explicit requeue
  dead_letter --> pending: explicit requeue
  pending --> cancelled
  retry_wait --> cancelled
```

A heartbeat extends only the owning unexpired lease. Completion and failure SQL
updates require the worker ID and unexpired lease, so a stale worker cannot
commit an external outcome after recovery has released its job. Reaping a lease
before worker start returns the job to `pending` without consuming an attempt.
Reaping a running lease closes that attempt as `lease_expired`; remaining
automatic attempts return to `pending`, while expiry on the final allowed
attempt becomes `dead_letter` with `lease_expired_attempts_exhausted`. The
reaper preserves external-effect evidence and does not infer that an external
write did not happen.

## Outbox and reconciliation

```mermaid
flowchart LR
  J[running job] --> V[verify retained domain output]
  V --> T[(one SQLite transaction)]
  T --> S[job succeeded + transition]
  T --> O[unique workflow_outbox event]
  O --> M[outbox materialiser]
  M --> C[deduplicated child job]
  X[queue reconcile] --> L[expired lease -> pending]
  X --> O
  X --> A[missing output reference anomaly]
```

If a process stops after the output write but before queue completion, domain
idempotency/readback allows replay. If it stops after completion but before
outbox materialisation, the retained outbox event creates the child later.
Reconciliation automatically repairs only deterministic store anomalies and
reports uncertain external effects for remediation.

## Operations

The CLI seeds configuration defaults from `workflow_queues` into durable
controls without overwriting an existing operator setting:

```text
python -m src.cli queue-list
python -m src.cli queue-health --queue report_analysis
python -m src.cli queue-pause report_acquisition --reason "provider incident"
python -m src.cli queue-resume report_acquisition
python -m src.cli queue-drain report_analysis --reason "planned maintenance"
python -m src.cli queue-inspect-job <job-id>
python -m src.cli queue-release-expired-leases
python -m src.cli queue-materialize-outbox
python -m src.cli queue-reconcile
python -m src.cli queue-migrate-deferred-work --yes
python -m src.cli queue-approve-publication --package-checksum <sha> --package-reference <path> --entity-type briefing --dry-run --yes
python -m src.cli workflow-worker --queue publisher_discovery --limit 1
```

`queue-cancel` and `queue-requeue` require `--yes`. A worker invocation is
bounded; an external supervisor decides recurrence. Queue health exposes status
counts, ages, expired leases, runtime estimates, attempts, and pending outbox
work without retaining prompts, source text, credentials, or raw provider data.
An explicit requeue preserves the lifetime attempt count and audit rows. If the
automatic allowance is exhausted, it grants one additional attempt and records
the new allowance on the `operator_requeue` transition; a repeated requeue while
the job is pending is rejected. Operators must verify retained input and
idempotency proof before authorizing that attempt.

## Provider-wait overlap

The supervisor remains disabled by default. When worker batches are explicitly
enabled, `max_parallel_workers` bounds all workers in a pass and
`max_jobs_per_queue` bounds active candidate workers for each queue. Candidates
are offered in queue rounds, and a successful worker returns its slot for that
queue's remaining backlog while runtime and `max_total_jobs` allow. Successful
work also materializes its outbox and makes newly eligible downstream queues
available in the same pass. An empty queue is skipped until scheduler progress
makes another check useful. Durable queue controls atomically enforce each
queue's own worker limit, enabled state, pause state, and emergency stop before
leasing a job. These limits overlap provider wait only; they do not relax
leases, retries, idempotency, output verification, outbox transactions, or
approval-gated publication.

SQLite remains appropriate for the current one-host, conservative-worker
deployment. Reassess PostgreSQL or a broker only after measured sustained lock
contention, queue-health query latency, or required independent multi-host
concurrency exceeds the bounded SQLite worker limits.

## Legacy budget-deferred compatibility

New queue-worker budget decisions use the canonical `budget_deferred` state;
there is no second due-work scheduler for new work. The retained usage-ledger
rows remain readable while `queue-migrate-deferred-work --yes` hands off the
currently supported `report_generation` records. The adapter verifies the
retained local PDF and creates a single `source_ingest` job with deterministic
legacy-work lineage, original due time, remaining attempt budget and plan hash.
It does not delete or mutate the historical row. Unsupported workflows, missing
artifacts and exhausted legacy retries are reported as unresolved for operator
action rather than being silently retried by a parallel scheduler.

## Domain queue adapters

`claim_embedding` delegates to the canonical claim/embedding store and its
existing oldest-first fairness, execution-lease, unchanged-content, retry and
cost-accounting rules. The workflow job only carries the claim/embedding row
reference; it never copies claim text or vector data into `workflow_jobs`.
Production claim embeddings use OpenAI `text-embedding-3-large` at exactly
1,024 dimensions. Their durable identity includes content hash, embedding
version, provider, model, and dimensions; queue health and lease admission
require that same identity, so a retained small-model or wrong-sized vector is
not reused. The worker leases every claim separately, then may submit up to 25
leased claim texts in one provider request and still persists each result,
queue transition, retry state, idempotency identity, and cost outcome
independently.
`signal_candidate` delegates to the existing source-linked deterministic
candidate extractor, retains candidates in the analytics store, and emits one
deduplicated `signal_generation` job per publication-eligible candidate group.
Semantic candidate approval alone does not make a group publication eligible:
the group must meet a floor of two source reports and two evidence items and
retain the exact topic/category relationship for every source. The generation
payload freezes candidate, report, evidence, topic, and per-source category IDs.
The worker reads and validates that exact set without reselecting under another
limit.
Removed or incompatible records fail with a typed manifest reason, and held
groups never enter `signal_generation`. Both workers reject malformed bounded
attributes before resolving application configuration or opening a projection
or provider operation.

`report_render` emits two independent durable handoffs: analytics projection and
Report publication readiness. The Report handoff carries the exact rendered HTML
reference and its retained `publish_readiness.json`; its checksum hashes both
immutable surfaces. A cohort manifest resolves only its admitted members' exact
HTML references (from the manifest or retained report metadata) before any
output-directory listing, so unrelated HTML is never a publication candidate.

`wordpress_publish` accepts an approved immutable Report, Briefing, or Signal
artifact. The approval transaction injects its durable approval ID and, for a
Report, the readiness reference from the retained readiness record into the
outbox submission; the worker rechecks that ID and checksum before contacting
WordPress. Report publication delegates to the existing canonical report
publisher with exactly one supplied candidate and the same readiness, lineage,
taxonomy/media, budget, idempotency, and authenticated-readback safeguards.
Briefing and Signal retain their established publisher path. Live writes remain
feature-gated; a verified Briefing or Signal post emits one deduplicated
`wordpress_projection` job.
`wordpress_projection` validates that verified post reference, then delegates
the public-entity read, deterministic intelligence build, and WordPress
readback-backed projection write to the existing projection orchestrator. It is
gated by the same live-publication authority, so a disabled site leaves the job
blocked for explicit operator action rather than creating a second write path.

## Configuration resolution

Queue payloads may carry the bounded `config_path` attribute already supported
by the report-stage adapters. Every migrated handler resolves that path through
the canonical configuration service before it opens its domain service. This
keeps compatibility and isolated live-validation profiles on the same typed
worker path while production jobs continue to use the canonical application
configuration when the attribute is absent. The attribute is a local operator
profile reference only: it never contains configuration content or secrets and
is validated before any provider or publishing operation.

## UI compatibility migration

Publisher Discovery, Report Download, Signal Candidate Extraction, Signal Post,
and Cross-Report Analysis launched from Streamlit submit the same typed durable
queue jobs as the CLI. Cross-report UI input enters `briefing_opportunity` and
uses canonical projected evidence to form a frozen manifest; Signal Post enters
`signal_candidate` and has the registered worker create independent generation
jobs. The UI run registry retains a user-facing run identifier and the durable
job ID, polls queue state, and forwards a safe cancel request; it does not start
or own a hidden workflow subprocess for these migrated flows. Existing UI-run
payloads that do not request queue submission continue through the bounded
compatibility worker while lower-risk legacy screens are migrated.
