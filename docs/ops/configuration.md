# Configuration

> **Documentation type:** Operational procedure
> **Canonical topic:** Runtime configuration
> **Update trigger:** Configuration resolution, operator-facing setting, or configuration asset changes.

`src/config/app.yaml` holds committed, environment-neutral defaults. `src/config/app.example.yaml` is the starter overlay for environment-specific settings. Do not place secrets in either file.

Configuration resolves in this order:

1. `src/config/app.yaml`, unless `MARKET_LENSE_CONFIG_PATH` selects another base file.
2. `app.local.yaml` next to the selected `app.yaml`, when present.
3. `app.<profile>.yaml` next to the selected `app.yaml` when `MARKET_LENSE_CONFIG_PROFILE` is set.
4. Environment variables where the configuration loader supports an override.

The explicitly selected profile is therefore authoritative over local-machine
overrides. This lets a named isolated validation profile reliably control its
paths and side-effect budgets while `app.local.yaml` still supplies local
defaults when no profile is selected.

`python -m src.cli capability-preflight --profile manual` explicitly evaluates
the base/manual configuration, even if `MARKET_LENSE_CONFIG_PROFILE` is set.
Use `--profile autonomous_mvp` to resolve the adjacent autonomous overlay. Both
forms continue to honor `MARKET_LENSE_CONFIG_PATH` and environment variables
supported by the selected configuration loaders.

An empty overlay value does not suppress a supported environment fallback. For a
no-WordPress-write validation preflight, explicitly set `WP_SITE_URL`,
`WP_ADMIN_URL`, and `WP_USERNAME` to empty values in the invoking process and
set `publish.run_budget.enabled: true` with an explicit
`max_wordpress_writes: 0`. That exact no-write configuration permits empty
WordPress credentials, records each candidate as
`wordpress_write_budget_zero`, and stops before target preflight,
authentication, or a WordPress request. Other profiles still require a valid
target and authentication at configuration load.

`MARKET_LENSE_PRODUCER_COMMIT` is an optional, non-secret 40-character commit SHA. The canonical configuration service reads it when CLI or UI code creates a runtime context, so retained manifest and log provenance identify the producing build without giving utilities environment access.

## Claim embedding policy

`llm_execution_policies.claim_embedding/generate` is the canonical policy for
claim vectors: `text-embedding-3-large`, `dimensions: 1024`, and a bounded
`batch_size: 25`. The policy identity is
`claim_embedding.vector.1024.v1`; the operational queue default is
`claim-embedding.openai-large-1024.v1`. Do not lower dimensions or point the
claim queue at `text-embedding-3-small`: the workflow rejects either setting.
Existing vectors with another model, version, or dimensionality remain
historical records and are automatically queued for re-embedding rather than
being reused. The retained small-model rate card exists only to support bounded
historical A/B comparisons; it is not an active claim-embedding route.

Loading application and browser-acquisition settings is credential-free: an absent Drive folder ID or LLM credential is represented as an empty setting so dry runs, planning, operator inspection, and deterministic acquisition-remediation timeout calculation work in a clean checkout. The workflow preflight and provider boundaries then fail closed immediately before the affected external operation, with the typed missing-credential code and corrective action. Browser acquisition validates `OPENAI_API_KEY` or `OPENROUTER_API_KEY` at its runtime boundary before Browser Use starts. Live ingestion, browser acquisition, and model calls therefore still require their real `.env` values; no credential default is introduced.

`browser_download.identity_config_path` resolves from
`BROWSER_DOWNLOAD_IDENTITY_CONFIG_PATH` when set, otherwise from the committed
value-free mapping template at `src/config/browser_download_identity.yaml`.
The environment variable must name an authorized untracked or secret-managed
profile when a form needs identity values. The loader keeps its existing field
and publisher-override schema; it does not merge or synthesize identity values.
See [Credentials](credentials.md#browser-form-identity) for the safe local
profile procedure and typed missing-value behavior.

All runtime data paths in `paths`, acquisition, analysis, cost, publication,
mailbox, and browser sections are resolved once to absolute paths. A profile
inside the repository is relative to the repository workspace even when it is
nested below another directory; an intentionally external configuration file
uses its containing directory as its portable workspace. Provider rate-card
paths remain relative to their configuration file so an external profile can
ship its matching rate card together.

An isolated live-canary profile must declare `paths.canary_state_root`. The
operational canary runner belongs under `scripts/quality/`; production
orchestrators do not directly create its files, inspect its SQLite state, or
invoke processes. Before
any provider work, pipeline preflight resolves the output, cache, state,
reports, signal, lock, usage-ledger, and cost-ledger paths and rejects the
profile if any lies outside that root. The profile must give the usage ledger
its own path under that root; a retained historical P6/P7 ledger is not a
valid canary input. Every provider request in the canary path must forward its
resolved usage-ledger path and, where its contract carries budget authority,
the resolved run budget, so image, OCR, and text accounting cannot fall back to
a shared default ledger. Source PDFs and versioned configuration mappings may stay
outside the root because they are immutable inputs, but derived run state may
not be reused.

Usage outcomes are recorded in the canonical SQLite ledger before derived JSONL
and daily exports are refreshed. When another worker is projecting the same
exports, the changed outcome invalidates and fences the older snapshot; the
projection is deferred until the existing finalizer can rebuild it. A missing
or invalid projection is not evidence that the canonical usage event was lost.

The important operator sections are `paths`, `ingest`, `publish`, `browser_download`, `mailbox_acquisition`, `publisher_discovery`, and `workflow_control`. The committed base keeps the supervisor, its normal worker batches, and both recovery reapers disabled. The reviewed `MARKET_LENSE_CONFIG_PROFILE=autonomous_mvp` overlay enables the lease-protected supervisor, bounded normal queue-worker batches, and remediation and deferred-work reapers with a two-record limit each. Queue controls, leases, attempts, fairness, idempotency, and workflow budgets continue to govern claimed work. `workflow_control.remediation_reaper.execution_enabled` and `workflow_control.deferred_work_reaper.execution_enabled` remain independent rollback gates, while their record limits, lease duration, and retry delay bound each invocation. `openai_models`, `llm_routing`, `llm_execution_policies`, and `cost` govern model routing and accounting. `llm_execution_policies` is the versioned namespace policy for provider/model, sampling, output limits, timeout, structured-output mode, compaction, pricing key, and same-provider fallback. Settings startup resolves the complete finite production namespace inventory before any provider client can be used; an unknown or uncovered reachable namespace rejects configuration. The workflow preflight then retains the exact resolved namespace/provider/model/full-policy matrix and policy hashes with the run-owned artifacts. Provider-owned retries remain forbidden and workflow retry policy remains orchestrator-owned. The compatibility adapter preserves historical non-report namespaces until they are explicitly migrated. An external host owns recurrence for `workflow_control.supervisor`; the command itself is one-shot. See the [autonomous-MVP runbook](autonomous-mvp.md) for the canonical invocation, bounded-pass settings, rollback, and health semantics.

The methods evidence-pack route uses a separate input budget and high reasoning because it can receive bounded native page excerpts and source-bound provisional visual readings with different figure-level bases. Visual readings remain unverified; this budget does not make them factual authority. Inputs above the configured limit remain subject to the existing compaction policy.

Visual source preparation renders original full pages at 360 DPI and binds that resolution to its manifest; older or differently rendered manifests are regenerated. For each selected page, the reader receives both its original-page image and a source-derived, uncropped single-page PDF. The original source SHA-256, chunk page mapping, chunk hash and a rendered-page match are checked before the provider call; the manifest binds the chunk hash for reuse. The page PDF and model reading remain provisional, not verified claims. Visual source readings also receive a bounded native-text hint extracted from the same original PDF page. The hint is untrusted: the original page image remains authoritative, and conflicting values must remain unresolved. The source manifest records a hash of each hint and cannot be reused when the current source-page hint differs or its hash is absent. Sparse replacement characters in native extraction trigger the existing alternate PDF extractor only when its output preserves the primary page's remaining characters; no missing character is guessed.

For verified source contexts with more than 20 available pages, report analysis runs the existing methods extraction over ordered page windows of at most 20 pages with one-page overlap. Each window retains its bound source identity and available physical and printed-page labels. Once all windows succeed, a source-aware model reconciliation resolves cross-window contradictions and preserves supported methods before the schema-validated aggregate is stored. Failure of a window or reconciliation prevents methods-pack publication, and prompt-family reuse includes the complete window inputs and the batching processing version. Legacy and shorter contexts retain the existing route.

Report-analysis `doc_map` uses the Responses semantic cache to retain its typed
File Search result excerpts when the vector-store content identity is known.
The current report-analysis workflow does not establish that identity, so this
persistent cache is bypassed until independent corpus proof is available.
The cache lives under the configured `paths.cache_dir`, is keyed by the exact
vector-store ID/content identity and retrieval prompt contract, and expires after
seven days. Keep that directory under the same filesystem access controls as
source PDFs and report-analysis artifacts; deleting its entry only causes the
next request to retrieve again. Scope, limitations, and taxonomy can
reuse those excerpts in memory for the same report run. If results are absent,
too large for the bounded prompt context, or unavailable from a compatible
cache entry, those tasks retain their existing File Search path. Taxonomy and
taxonomy repair use `retrieval_mode: inherit` so the workflow may choose JSON
generation when shared excerpts are present and File Search when they are not.
Methods uses its own File Search to retrieve methodology-specific source text.

Evidence-constrained first-pass artifact families use exact execution-policy
overrides rather than inheriting the broad `report_vs` policy. GPT-6 Luna uses
explicit `reasoning_effort` by task: low for narrow extraction, routing, quotes,
taxonomy, captions, identity resolution, and structured repair; medium for
evidence packs, summaries, editorial plans, LinkedIn, ranking, discovery, and
briefings; high for document mapping, insights, expert commentary, grounding
and semantic validation, cross-report analysis, and signals. Document mapping
uses high effort after live chart evidence showed repeated confusion between
growth rates and retail share. `report_vs` defaults to medium;
registered production namespaces resolve to a deliberate low, medium, or high
effort. Non-`none` effort suppresses sampling controls, and execution/cache
identities, audit records, and usage metadata retain the effective effort.
Verified-facts grounding uses the policy-only
`report_vs/validate/grounding/verified` override with GPT-6 Luna high while
reusing the shared grounding prompt; normal grounding retains its own policy.
The focused insight-analysis route also uses Luna high. The default
`ingest.run_budget` spend limit is $15 per run, shared across the configured
batch rather than allocated per report. At the observed approximately $0.50
per Capgemini report, this provides headroom for the default 20-report batch;
other reports may cost more. The limit remains subject to configured budget
enforcement and can be adjusted by operators for their workloads.
Structured JSON calls propagate this configured limit when no explicit budget
is supplied. Vector-store model requests still use their existing $6 fallback
and do not accept an explicit structured-output run budget; verified grounding
does not use vector search.
The summary route uses medium effort with its 8,192-token output cap; retained
usage showed high effort could consume that full budget on reasoning before a
complete structured summary was emitted.
The document-map, insight-candidate, and final-insight routes allow 16,384
output tokens because live GPT-6 responses exhausted the previous 8,192-token
cap on reasoning alone.

`analysis.validation_grounding_global_max_in_flight` bounds both the per-report
grounding batch workers and provider calls shared by validation clients in one
Python process. Its default is five. `analysis.validation_grounding_global_min_interval_ms`
spaces call starts by 250 milliseconds by default; set it to zero only when the
provider's rate policy and current workload support unpaced starts. Separate
worker processes each enforce their own cap.

Every configured generative route, including
`publisher_inventory/meaningful_candidate_screen`, is routed and priced as
`gpt-6-luna`. The browser/OpenRouter fallback uses `openai/gpt-6-luna` and
its separately retained provider rate card. `text-embedding-3-large` at 1,024 dimensions is the dedicated claim
embedding route; it is not a generative LLM fallback. Publisher-inventory settings retain the same resolved
`llm_execution_policies` map as application settings, so discovery and
candidate screening use the registered namespace policy rather than an
empty local policy set. Namespace policy and workflow-specific settings must agree;
the policy preflight rejects unknown or incompatible routes before provider I/O.

`ingest.validation.public_editorial_quality.disabled_rule_waivers` is the temporary staged-rollout escape hatch for the deterministic public-editorial release gate. Each mapping key is a stable rule ID and each value must be a concrete non-empty release-waiver reason. An empty or malformed entry has no effect; do not use this setting to suppress an unresolved reader-facing defect. It cannot suppress hard source-fidelity failures (for example, unsupported numeric claims or source identity mismatches); a repairable prose-only rule such as a sentence fragment remains eligible for a bounded regeneration attempt or an explicitly recorded temporary waiver.

`ingest.source_quarantine.enabled` is the single rollback switch for the deterministic source-PDF integrity gate. When enabled (the default), a source that fails the header, EOF, parser-open, or page-count check is recorded in the canonical state database and an unchanged upstream checksum is skipped before extraction, OCR, or model work. It does not delete source or cache bytes. Operators can review records with `source-quarantines` and revalidate a retained file with `revalidate-source-pdf`; successful validation clears the matching record and supersedes an earlier active checksum for the same source. Disable the switch only for a time-bounded incident rollback, because malformed inputs then follow the ordinary typed failure path and may consume repeated acquisition work.

`ingest.admission` controls the deterministic source-admission limits applied
to every retained Drive source before vector-store creation or any model call.
`min_text_chars` is evaluated with the existing bounded native-text sample;
`max_pages` and `max_source_bytes` reject sources above the configured
per-report limits (`null` disables either maximum); and
`required_evidence_families` must be a subset of the configured
`evidence_packs.registry`. `doc_map` is the required default because it is the
first evidence-family hard gate. The preflight does not treat a Drive artifact
as public provenance. It resolves publisher identity in this fixed order: an
existing exact-MD5 `report_sources` publisher record; otherwise one
unambiguous non-placeholder title/publisher pair from the retained `reports`
record with that exact MD5 (or `source_md5`); then one explicit publisher
imprint from the bounded PDF text sample. The retained-report fallback rejects
conflicting rows and never matches by title, filename, URL, or partial
publisher. Database and imprint results are persisted as immutable
source-identity observations whenever a `report_sources` row is available.
Ambiguous, placeholder, or missing publisher identity still rejects the source
before model work. A public source URL remains optional: it is retained only
when it is a safe HTTP(S) publisher URL and otherwise renders as `Source URL:
Not available`, without creating a public link or blocking publication. The
retained decision hash includes only bounded inspection values, identities,
and configuration/policy hashes, never source text or a rendered prompt. The
same runtime preflight also write-probes the configured usage-ledger path,
because the admission budget forecast and later provider reservations share
that canonical SQLite authority.

`src/config/category-mappings.yaml` owns the category-fit semantic policy.
Its `high_confidence_fit_threshold` must be strictly between zero and one and
defaults to `0.85` only when absent from an older mapping. A rejected model
candidate above that threshold is reconciled against the category's explicit
`semantic_concepts` (or its `core_tags` fallback), inclusion rules, central
report context, and evidenced exclusions. Explicit inclusion support in a
central context field selects the category even when the provider assigned a
low score or rejected it; an evidenced exclusion remains authoritative. Keep
semantic concepts specific and reviewable; they are the deterministic basis for
closure, while prose rules remain the editorial guidance sent to the provider.

Corpus rehabilitation has no automatic switch: planning is read-only and campaign execution is explicit. `corpus-rehabilitation-create` persists a bounded retained-evidence plan; `corpus-rehabilitation-approve --yes` records a bounded operator approval; and `corpus-rehabilitation-submit --yes` queues only reusable, checksum-bound candidates through the existing maintenance queue. The submitter rechecks retained classification and lineage before handoff, while incomplete candidates remain operator-held. It has no public-write path.

Use the generated [configuration reference](../generated/configuration-reference.md) for the current section inventory. It is generated from `src/config/app.example.yaml`; use the YAML and typed contracts as the final authority for values and validation.

## Typed operational run profiles

`workflow_control.run_profiles` is the single typed selector for operating outcomes. It composes existing preflight profiles, queue budget-profile references, concurrency resources, and already-approved model-policy tiers; it does not create budgets, routing rules, or mutable configuration. The available profiles are `safe_default`, `fast_cached`, `repair_failed`, `publish_ready`, `browser_acquisition`, `cost_saver`, and `high_quality`.

Use `python -m src.cli plan <intent> --profile <name>` to inspect a selection before execution. Plan output includes the profile name, deterministic hash, bounded effective selections, and a separate recommendation; a recommendation never changes the selected profile. CLI and UI resolve through the same typed resolver. A profile is resolved after the existing base-and-overlay configuration load: an explicit CLI/UI profile wins, otherwise the legacy-safe `safe_default` is selected; the environment/local overlays only determine the available profile definitions. Explicit bounded per-run overrides win over profile values. Unknown profiles, unknown queue-budget references, secret-like fields, unsupported override keys, incompatible workflows, and unbounded `repair_failed` targets fail before provider I/O.

Run profiles themselves cannot disable validation, evidence checks, the supervisor, remediation reaping, or deferred-work reaping. Human publication approval remains the base behavior. The separate `workflow_control.autonomous_publication_policy` is disabled in `app.yaml` and is enabled only by the explicit `autonomous_mvp` overlay; run-profile selection alone cannot enable it. Roll back selection by omitting the environment profile or UI profile field; this stops new automatic approvals while retained hashes remain readable in plans and run records.

## Side-effect budget authority

`cost.budget_authority` configures the single SQLite-backed authority used before provider calls, browser launches and Browser Use model calls, material Drive reads and writes, WordPress writes, PDF processing, retry attempts, and mailbox polls. Its `run`, `day`, and `publisher` sections accept the typed limits in `RunBudgetLimits`, including spend, calls, runtime, retries, browser launches, Drive reads/writes, WordPress writes, and mailbox reads. PDF processing remains an auditable effect, but it has no count-based admission limit in the committed configuration: processing admission is governed by the configured spend forecast and spend limit.

Legacy workflow fields such as `browser_download.run_budget.max_drive_writes` apply only to that run. Cross-run enforcement is opt-in through the explicit `cost.budget_authority.day` or `publisher` scope; usage from an earlier run must not block an unrelated run merely because its legacy per-run limit was lower.

Limits are inclusive: a prospective side effect that brings a metric exactly to its configured maximum is admitted and warned; the next prospective side effect is stopped. This keeps a configured one-PDF run capable of processing one PDF while retaining a hard bound. A configured limit of `0` is valid and blocks that side-effect type before its first request; use it for isolated no-write validation profiles such as `publish.run_budget.max_wordpress_writes: 0`.

`cost.pricing_path` points to the versioned operator rate card. Each active
model entry records its provider, exact model key, effective date, pricing
version, source note, input/cached-input/output rates, and any fixed tool
charge. The `__policy__` record holds unpriced configured routes before
provider I/O; do not use a zero rate as a substitute. Usage events retain the
selected pricing version and explicit report, workflow, prompt, publisher, and
artifact-family context when the caller has it. Historical events remain in an
`unknown` attribution bucket.

The bundled rate card includes the current OpenAI standard-processing GPT-5.6
family: `gpt-5.6` (the Sol alias), `gpt-5.6-sol`, `gpt-5.6-terra`, and
`gpt-5.6-luna`, plus the separately priced `openai/gpt-5.6-luna` OpenRouter
fallback. Terra and Luna use the lower rates effective July 30, 2026; each
record is versioned separately so historical usage retains the rate in effect
when it was recorded.

`enabled_effect_kinds` is an independent additive feature gate for each effect category. Removing a kind rolls back its pre-effect enforcement while retaining all earlier reservations, decisions, and actual-use records. Reservations expire after `reservation_ttl_seconds` (one hour maximum); completed effects finalize observed non-monetary use and release unused capacity. Provider monetary actuals remain in the existing LLM usage events and only reconcile their reservation.

`ingest.run_budget` sets retry and elapsed-runtime safeguards; it does not cap the number of PDFs. `browser_download.run_budget` and `publish.run_budget` remain the scoped acquisition and publication controls; all use the same `cost.usage_db_path` authority. The isolated browser-agent subprocess rehydrates the complete serialized `browser_download` settings contract, including Drive archive settings, isolated cost and usage paths, and scoped run-budget limits; it must never fall back to process-default accounting paths. Vector-store requests, including readiness-status polling and metadata updates, inherit the active report runtime's `RunBudget`, so their forecasts and actual usage are written to that same isolated ledger rather than a process-default ledger. `browser_download.route_suppression` is independently reversible: it requires a minimum of three compatible typed terminal failures, records a policy-compatibility hash and TTL, and can always be bypassed with the explicit acquisition revalidation option. It never permanently blacklists a publisher.

Optional numeric values in the serialized browser-worker configuration accept JSON numeric or string scalars only. Missing values remain unset; arrays, mappings, and other non-scalar values fail locally with a typed configuration error before browser work begins.

Publisher-inventory browser discovery applies its configured traversal timeout and also bounds final browser cleanup. A stalled browser shutdown is recorded as `publisher_inventory_browser_kill_failed` and cannot indefinitely hold the discovery workflow.

Opening the canonical usage database applies additive migration `003`: it extends the existing deferred-work audit rows with bounded lease, deadline, plan, artifact, idempotency, and terminal-remediation state. It is safe to rerun after interruption; no accounting rows are rewritten or discarded.

The Cost & Usage operator page displays the authority's allowed, prevented, avoided, expired-reservation, and override totals. Expiry-bound overrides require a typed actor, reason, scope, expiry, and policy version at the request boundary; they are not stored as reusable credentials or YAML bypasses.
