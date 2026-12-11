# Development plan: historical delay probabilities and a feature store

> The [feature-store chronology](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md#how-the-feature-store-evolved) links this research history to the later callback ledger, operational replay and seed strategy.

**Latest evidence — 9 December, completed paired study:** both fresh arms
finished, and complete bundle/population verification passed. At 200k,
history changes mean macro-F1 0.380738 → 0.382592, severe precision
12.42% → 12.76%, recall 42.38% → 47.55%, and accuracy 53.31% → 51.99%.
Combined wall time 94m13.84s; history alone cost 2.39× baseline.
[Report, all sizes/seeds and limitations](../model-development/experiments/2026-12-09-paired-history/REPORT.md).
Recommendation, not release authorization: pause additional production
build-out and retain the released baseline unless the false-alert/recall
trade-off is explicitly accepted. Real-data pairing is now established for
these two runs; per-target support/fallback coverage and operational readiness
are not. Earlier checkpoint statements below retain their historical scope.

**Earlier 9 December correction (superseded for pairing):** A paired baseline did run, but it does not yet
establish a valid comparison with the history arm; the history retry is no
longer running and its exit reason is unknown. The temporary SQLite store is
not durable or production-ready. At José's request, a durable reusable history
store is required after the current integration safeguards are corrected;
training/testing reuse and eventual real `/labels` updates remain separate
acceptance gates. No deployment or external service operation is authorized.

The SQLite single-query and batch estimators now admit other flights when
their label becomes available, even before their scheduled departure, and
exclude the target itself. Single-query snapshot hashes use only admitted,
non-target history. Training records now retain the origin-local clock for
route/time grouping. Focused synthetic tests establish these fixes, not
full-scale or end-to-end readiness. At that checkpoint, remaining blockers included unbounded
request/output memory and unmeasured real-scale resources, 2023
historical-feature pipeline verification, paired population equivalence and
release readiness. Later sections distinguish implemented local safeguards
from remaining production and real-scale verification.

**Current export status:** the blanket research-export block has been
replaced by the mandatory [paired-evidence gate](#mandatory-paired-research-export-gate--9-december-2026).
Synthetic end-to-end verification and the corrected mixed-feature comparison
presets are complete; real-data equivalence is now independently verified
for the completed paired runs above. Production integration remains gated.
Earlier checkpoint sections retain their then-current limits.

The batch estimator now streams history from SQLite rather than keeping every
historical flight and a second sorted copy in Python; grouping counters and
the requested samples still consume memory, and full-scale resource use has
not been measured. Natural-history population construction now counts known
label exclusions but raises on malformed eligible timing, and sampling
closes its temporary database on failure. As a safety gate, natural-history
finalist export without a validated paired baseline fails before creating
output. Other export paths remain available.

### Durable local history store — 9 December 2026

The local store builder now writes a reusable, **immutable SQLite database**
containing eligible 2022 natural-history records with simulated arrival
availability. It is an offline research store, not the production feature
store: it does not ingest 2023 labels, accept `/labels`, maintain online
updates, or serve predictions. The existing history-enabled finalist export
guard remains in force. No real-data store has been built or benchmarked.

To build a new store from approved development files, using an already verified
airport CSV and its SHA-256:

```bash
python -m scripts.training.build_history_store \
  --data "$DEVELOPMENT_CSV_OR_ZIP" \
  --airport-timezones "$AIRPORT_CSV" \
  --airport-source-sha256 "$AIRPORT_SHA256" \
  --output "$HISTORY_STORE"
```

`--data` accepts multiple paths. The destination's parent must already exist;
an existing destination is never overwritten. The CLI defaults to the compact
sampler's `cyclical_with_arrival` feature profile; `--profile` selects another
profile explicitly. Build scans the natural
population before sampling, rejects Q4 dates, and publishes only after
successful completion using a temporary file in the same directory and an
exclusive atomic link. Interrupted temporary files are not treated as stores;
an interrupted build must currently restart rather than resume.
Source files and configuration, airport mapping, timezone data and project
Python sources are fingerprinted; inputs and sources are rechecked after
construction. Opening a store requires the same identities, checks SQLite
integrity and a logical content hash, and holds a read-only snapshot for the
reader's lifetime. Integrity checks scan the database; no real-scale runtime,
disk or memory guarantee has been established.

For programmatic sampling, pass the same development paths, feature config
and pinned timezone mapping used to construct the store, together with
`history_store_path` and the existing `natural_history_features` argument to
`sample_training`. `open_history_store` also exposes verified read-only
estimates. Store metadata records exclusions, source identity and content hash.
The experiment CLI now accepts a store input as preparatory wiring, but
history-aware finalist export remains blocked. Rolling 2023 validation
integration, paired populations and actual-label production integration
are still required before end-to-end use.
Treat this file as rebuildable experiment data; backup, restore, retention,
concurrent real-label ingestion and deployment remain separate work.

### Rolling validation research helper — 9 December 2026

`rolling_validation_history` in
[`compact_data.py`](../../laia_flights/training/compact_data.py) computes
model inputs for explicitly supplied validation schedules after selection,
using the complete eligible development history through the validation
interval and simulated arrival availability. It excludes the target itself,
applies strict availability before each scheduled departure, rejects duplicate
or unmatched targets and protected Q4 input, and keeps target order.
The helper reads validation outcomes to build history and must not run during
search. It uses a temporary store; source fingerprints, paired population
identity, bounded real-scale performance, finalist integration and rolling
2022 holdouts remain unverified. It is not a production seed, experiment or
deployment, and the export guard remains in place.

### Opt-in rolling 2022 holdouts — 9 December 2026

The programmatic sampler and single-query attachment helper now accept
`rolling_holdout_history=True`. Holdout features then use each flight's
scheduled departure as cutoff, while training-label admission remains fixed
at the fold's original fit boundary. Other eligible flights contribute only
when their simulated arrival is strictly before the cutoff; the target's own
label is excluded. The previous frozen-fit behavior remains the default.
Metadata identifies the rolling cutoff when enabled. Synthetic tests compare
the batched and single-query paths, strict ties, early-arrival self-exclusion
and unchanged fit populations. Experiment configuration now exposes this
option as described below, but export remains guarded. No experiment was run.

### Experiment-input and checkpoint wiring — 9 December 2026

The CLI accepts `--history-store PATH` only for compact experiments with
`natural_history_features`. It forwards the path alongside the pinned
airport mapping through finalist export to the sampler. Set
`compact_search.rolling_holdout_history` to `true` to request per-departure
holdout features; the setting is boolean, defaults to frozen history when
absent, and requires natural-history features. Existing presets are unchanged.

Checkpoint identity now requires the pinned mapping for natural-history
experiments. It binds the mapping contents, timezone-data hashes, feature
configuration, source/archive identity, availability policy and holdout cutoff.
When a durable store is supplied, its integrity and provenance are verified
and its logical content hash/count are included; its location alone is not
its identity. The sampler independently verifies it again when opened.
In-memory transform caches continue to key on actual records and the
effective feature configuration, not the database path.

This is **preparatory wiring, not an enabled export path**. The public
exporter still rejects natural-history models before creating output.
Synthetic tests verify configuration/CLI forwarding, internal sampler
arguments, checkpoint identity, corrupt-store rejection and the unchanged
guard. They do not establish end-to-end search/validation parity. Rolling
2023 validation attachment, paired populations and release/store binding
remain the next gates; no experiment, publication or deployment occurred.

### Internal finalist validation integration — 9 December 2026

The internal compact finalist pipeline now samples validation with optional
canonical flight identities retained as audit metadata, after writing the
2022 selection evidence. When natural-history features are configured, it
attaches rolling history using eligible natural development flights and
simulated arrival receipts. It preserves the sampled rows, labels, order and
prevalence, and never passes the flight number as a predictor.
Earlier validation receipts can inform later validation predictions, but
model parameters and selection are not updated from those receipts.

The sampler's identity retention is opt-in and does not change ordinary
development sampling. Historical validation rejects missing/duplicate
identities and identity/predictor conflicts rather than silently dropping
rows. `validation_population.json` fingerprints ordered identities, base
predictors and labels separately from the added history values;
`validation_history.json` records that population, cutoff, smoothing/support,
feature configuration and history-source metadata. These local audit files
are preparation for pairing, not proof that the baseline and enhanced study
are already paired. Release-contract validation of this evidence remains open.
Both final checkpoint identity rechecks now receive the same history inputs
as the initial check.

A synthetic internal-pipeline test exercises real tree fitting and validation,
verifies selection-before-validation, admission of prior 2023 receipts,
unchanged base rows, all final seeds and the end-of-run identity check.
The surrounding regression passed 138 tests; Ruff and mypy passed.
**Public history-aware export remains blocked.** Matching 2022 training and
fold populations, full baseline/enhanced protocol comparison, release/store
binding and production lookup/seeding are still incomplete. No real-data
experiment, publication or deployment occurred.

### Paired-population evidence and verifier — 9 December 2026

The time-aware compact pipeline now writes `paired_population.json` for
either arm, alongside validation audit files.
`paired_population_evidence` in
[`compact_data.py`](../../laia_flights/training/compact_data.py) records
ordered identity/base-predictor/label hashes for every natural and balanced
2022 fold population, chronological holdout, final reservoir, learning-curve
sample and validation reservoir. Population hashes include schedule and
availability metadata; supervision records fit cutoffs, eligibility and
class quotas.
Protocol/source fingerprints bind archives, configuration, source/runtime,
timezone provenance and seeds; selected recipe summaries include model
parameters, encodings and imbalance policies. Added history values and the
two arm-specific history options are intentionally excluded from equality.

The baseline CLI can opt into the same time-aware supervision using
`--airport-timezones PATH --airport-source-sha256 SHA256` without
`natural_history_features`. Both arguments are required for that opt-in
baseline mode; a missing or incorrect SHA fails explicitly. Existing
baseline defaults/presets are unchanged.

`verify_paired_populations(baseline_evidence, history_evidence)` compares the
generated records and raises on a different population, source, supervision,
protocol or selected recipe. A match produces hashes of both evidence
records and their shared comparison content. The verifier is programmatic;
**it is not yet a mandatory public-export input or release-contract check**.
Different tuning winners or weighting policies are rejected as a strict
fixed-recipe pair, not silently treated as a history-only comparison.
This does not correct the categorical historical presets or establish
comparison against the released mixed-feature LightGBM.

Synthetic tests independently sample both arms and demonstrate equal
evidence apart from their arm marker. Same-size changes to identities,
labels, predictors, ordering, cutoffs, learning-curve rows, validation labels,
seeds, weighting or source identity are rejected. The expanded regression
passed 121 tests with one skipped; Ruff and mypy passed. No real-data paired
study, deployment, commit or push occurred. Public natural-history export
remains blocked pending enforced evidence/release validation and the
remaining release safeguards.

### Mandatory paired research-export gate — 9 December 2026

The public compact exporter now accepts `paired_baseline_path`; the CLI
exposes `--paired-baseline DIRECTORY`. A history-aware run requires a complete,
validated **time-aware baseline bundle**, not its selected-only VM directory.
The baseline must already contain generated population/provenance evidence.
Missing input, a different normalized experiment protocol or a different
source/runtime/timezone identity fails before the new output directory is
created. Dry-run planning does not require existing baseline files.

Both arms must use the same pinned airport mapping. Run the baseline with
`--airport-timezones PATH --airport-source-sha256 SHA256`; add
`--paired-baseline BASELINE_DIRECTORY` to the enhanced run, together with its
required airport mapping and optional verified `--history-store PATH`.
These are invocation requirements, not authorization to run an experiment.

After freezing 2022 selection and attaching rolling validation features,
generated evidence must match the validated baseline before final refits.
This strict fixed-recipe gate rejects different model parameters, encodings,
weighting policies or seeds as well as different populations. It does not
silently convert independently selected pipelines into a history-only
comparison.

The manifest binds fixed-name population, validation and run-provenance JSON
files by checksum. The enhanced bundle also retains the original baseline
manifest and population evidence, rolling-history metadata and the verified
pairing result. Checkpoint/resume identity pins the baseline manifest,
population, provenance and validation-evidence bytes; both completion checks
revalidate them. The bundle validator cross-checks these audits against the
experiment, selected recipes, archives, feature configuration, final training
counts and per-class validation support, without loading predictors.

History-aware bundles are explicitly `history_mode: "offline_research"`.
They do **not** generate standalone VM candidates, and the VM publisher
rejects them until reproducible production seeding and serving integration
exist. Frozen release preparation and Delivery enforce the same guard before
creating outputs or reading Q4/predictors. Ordinary time-aware baseline VM
bundles and frozen release preparation retain their required audits.

Synthetic baseline-to-enhanced export and resume pass; mismatched source,
protocol or same-size populations fail, selected-only baselines are rejected,
and altered audit bytes or semantic contents fail validation. The expanded
regression including temporal exports passed **139 tests with one skipped**;
additional frozen-handoff/legacy tests passed **14 with one skipped**.
The synthetic paired pipeline was rerun after adding the packaging guards;
Ruff and configured mypy (77 source files) passed. No real-data paired study, deployment, publication,
commit or push occurred. This gate establishes implementation safeguards,
not measured model improvement, production readiness or real-scale capacity.

### Corrected paired mixed-feature presets — 9 December 2026

The [baseline](../../configs/training/paired-phase-a-baseline.json) and
[history](../../configs/training/paired-phase-a-history.json) presets now
fix the recipe of the actual released mixed-feature LightGBM, verified
against the selected member's complete metadata in the
[release manifest](../../configs/finalists/manifest.json), not the categorical
follow-up:

- Numeric calendar components and departure hour/minute; cyclic arrival
  hour/minute; unchanged carrier/route/distance/duration information.
- Robust numeric scaling, no projection and class-weighted natural training.
- 100 estimators, learning rate 0.1, 31 leaves, unlimited depth and minimum
  child weight 1.0; the canonical one-thread/CPU model configuration matches
  the version-2 catalog baseline exactly. Existing bounded GPU-first execution
  and weight-preserving CPU fallback remain enabled.
- One declared parameter-grid point, identical to the retained catalog
  baseline. There is no alternative hyperparameter or encoding to select.
  The existing engine can revisit that same recipe in baseline/tuning stages;
  fit accounting remains conservative rather than promising a cache hit.

Both arms keep the same four expanding 2022 windows, sampling/search seeds,
five final seeds 42–46 and 50k/100k/200k learning curves. Export size remains
predesignated at 200k and the natural January–September 2023 validation cap
remains 10,000. The released selected seed 42 is included, but existing
validation-seed selection is not replaced with a forced winner.

Only the enhanced preset adds `natural_history_features` and enables
`rolling_holdout_history`. It adds exactly ten history predictors while
preserving every baseline predictor; training-only weighting and natural
holdout/validation prevalence are unchanged. Strict normalized-protocol
equality and source/population checks remain mandatory.

Per arm, the dry-run reports **17 candidate runs**, **23 CPU fits**, or a
conservative **46 GPU/CPU attempts**, including 15 learning-curve refits and
15 validation evaluations. The presets now cap candidate runs/attempts at
17/46 instead of retaining the categorical search's much larger allowance.
This is a fit budget, not a time or memory measurement. The baseline plans
one selected VM candidate; the history arm explicitly plans zero candidates
and reports `history_mode: "offline_research"`.

Before any separately authorized study, use fresh output directories and
the same approved archive bytes, lineage mode, current source/runtime and
pinned airport mapping in both arms. The baseline needs both
`--airport-timezones` and `--airport-source-sha256`; the enhanced invocation
also needs `--paired-baseline` pointing to that complete new baseline bundle.
An optional immutable store must match the current code/source identity.
Do not resume the earlier categorical baseline under these changed presets.
Earlier run artifacts and the released weights remain untouched.

The existing-file regression verifies the effective baseline feature
configuration and complete model recipe against the released member,
single-point candidates including the retained baseline, identical normalized
protocols, ten added history inputs, workload caps and research-only planning.
Temporal/history/resume tests passed **72**; both data-free CLI dry-runs,
Ruff and configured mypy (77 source files) passed. This proves configuration
correspondence, not equivalent trained predictions or a real-data performance
gain: time-aware supervision can change the new baseline's eligible sample.
No new real-data study, deployment, publication, commit or push occurred.

**Status:** requested by José Nuno Monsanto. On 8 December 2026 the user
subsequently directed us to treat current labels as final, start with explicit
missing history, and simulate receipt of outcomes immediately after actual
arrival. Simulated receipt is not a claim about historical BTS publication.
A synthetic-tested research foundation now exists;
the wider
training, serving, experiment and store milestones remain pending. No VM
resource audit or store installation was performed.
Figures below describe recorded evidence or explicit candidate settings, not
measured improvement or approved operating limits.

### Implemented foundation and remaining boundary

[`historical_rates.py`](../../laia_flights/features/historical_rates.py) exposes
`Flight`, `LabeledFlight`, `HistoricalSnapshot` and `Rate`. It builds a snapshot
from caller-supplied eligible, natural-population flight records, explicit
timezone-aware outcome/availability timestamps, a history boundary, a
prediction cutoff and a named availability source. It discards flights outside the
history boundary and labels not available strictly before the snapshot cutoff.
Admitted duplicate identities and outcomes later than availability are rejected.
The caller remains responsible for proving timestamps and eligibility; a source
name is recorded provenance, **not verification**. Under the user's chosen
simulation, timestamps must be identified as simulated.

`simulate_arrival_label` derives the arrival instant from an already resolved
origin-local scheduled departure instant plus actual departure delay and
actual gate-to-gate elapsed minutes, and sets simulated receipt to that
arrival. Those actual values are used only to simulate historical label
availability, never as predictors for the same flight. `local_departure`
resolves a caller-supplied IANA timezone and rejects ambiguous or nonexistent
DST local times rather than guessing. The new
[BTS row adapter](../../laia_flights/data/historical_rates.py) checks the
permitted development date before reading any outcomes, reuses the existing
eligibility, severity and flight-identity rules, requires an explicit
origin-to-IANA-zone mapping and constructs a simulated arrival receipt.
Cancelled/diverted rows are identified as ineligible; malformed rows, missing
zones, unresolved ambiguous clocks and invalid actual timing fail explicitly.
The adapter is synthetic-tested and used by the opt-in audit/sampler, but not
connected to the model-training entry point.
Its caller must audit and account for exclusions and provide and record a
trustworthy, versioned airport-to-timezone mapping. Its full post-resolver eligible-row audit is recorded below; processing
scalability for rate construction remains unmeasured. The
[BTS table description](https://transtats.bts.gov/TableInfo.asp?gnoyr_VQ=FGJ)
defines departure delay and gate-to-gate elapsed time; the
[source manifest](BTS_SOURCE_MANIFEST.json) lists those raw columns.

### Airport mapping coverage audit - 8 December 2026

The [mapping loader and origin audit](../../laia_flights/data/airport_timezones.py)
accept a local CSV only after its SHA-256 matches an explicit expected digest.
Duplicate IATA codes, malformed records and unknown IANA zones fail. The
returned mapping is read-only. The audit uses only flight date and origin,
checks the configured development boundary before origin access and counts
missing/invalid entries; coverage is not validation of physical identity.

Candidate source: [airportsdata, 2023-12-30 commit](https://github.com/mborsetti/airportsdata/tree/c87a186792e8299e860fb4c9315b14a4fcd560ac)
([CSV](https://raw.githubusercontent.com/mborsetti/airportsdata/c87a186792e8299e860fb4c9315b14a4fcd560ac/airportsdata/airports.csv),
SHA-256 `7b3057dca80e3f3a37e764fccad1eb683f8cb28ce437c4d8b4a488b37e1e465d`).
The public source is MIT-licensed; see its
[license](https://github.com/mborsetti/airportsdata/blob/c87a186792e8299e860fb4c9315b14a4fcd560ac/LICENSE).
The original CSV is not included in this repository; retrieve the immutable
URL and verify its digest before use. The project warns that accuracy is not
guaranteed and closed airports are absent. A snapshot from the end of 2023
is a candidate for the 2022-September 2023 study, **not proof** of historical
code identity or of every assigned timezone. Preserve its exact digest and
the runtime IANA database identity alongside every future experiment.

An aggregate scan of the 21 2022 and January-September 2023 ZIPs verified
against the existing source manifest found **11,843,885 rows and 372 distinct
origin codes, all mapped**; zero invalid dates/origins or out-of-period rows.
The audit included all records, not just eligible flights, and inspected no
outcome values. It did not open Q4. Local Python was 3.10.20 and the system
IANA database was `2026f` (`tzdata.zi` SHA-256
`49d01476c12dacecef55c4b02dc7080c743325880081f332701f682ca840262c`).

For comparison, a [2026-12-07 snapshot](https://github.com/mborsetti/airportsdata/tree/2ebe87f9f98f76f6edb084ea51283b85f1b5fe0f)
omitted PBI, affecting 44,718 rows: the
[FAA documents](https://www.faa.gov/regulations_policies/orders_notices/index.cfm/go/document.information/documentID/1045316)
the later PBI/KPBI to DJT/KDJT code change. The 2023 source supplies PBI as
`America/New_York`. For the other 371 study origins, 25 had different zone
names between snapshots; the nine distinct differing zone pairs had identical
UTC offsets at every minute from 2021-12-31 through 2023-10-01 UTC under the
local `2026f` database. This checks that interval only; it does not prove
either mapping is correct or interchangeable in other years.

| 2023 zone | 2026 zone | Study origin codes |
| --- | --- | --- |
| America/New_York | America/Detroit | APN, CIU, CMX, DTW, ESC, FNT, GRR, MBS, MKG, MQT, TVC |
| America/New_York | America/Indiana/Indianapolis | FWA, IND |
| America/Anchorage | America/Juneau | GST, JNU |
| America/Chicago | America/Menominee | IMT |
| America/Anchorage | America/Sitka | KTN, SIT, WRG |
| America/Anchorage | America/Nome | OME, OTZ |
| America/Denver | America/Boise | PIH, SUN |
| America/Juneau | America/Sitka | PSG |
| America/Anchorage | America/Yakutat | YAK |

Before using this candidate for a study, audit airport identity and time-zone
accuracy independently, account for DST gaps/folds, invalid clock and actual
timing rows and duplicate flight identities, and retain counts by reason.
Reproducibility also requires recording the actual timezone database files or
package used; a CSV hash alone is insufficient. Neither mapping has been
connected to the model pipeline or production and no model experiment ran.

`build_fold_rates` provides a synthetic reference for per-row training
snapshots at the earlier of request and scheduled departure, and one frozen
history snapshot at the fit boundary for holdout rows. It rejects targets on
the wrong side of that boundary and duplicate target identities, returns the
snapshot fingerprint with each result, and marks an empty history as
`probabilities=None`, `count=0`, `level="unavailable"` rather than inventing a
prior. It does not verify fit-label availability or whether caller-supplied
records are an eligible natural population. The caller must establish those
conditions and the prediction clock. This reference materializes all history
and rescans it for every training row; it is not a scalable implementation.

`build_fold_rates_incremental` is a separate synthetic-tested alternative. It
sorts candidate history by label availability, advances counts strictly
before each cutoff and restores target
order. It uses the same rate and fallback logic as the reference. By default
holdout history is frozen at the fit boundary; an explicit `update_holdout`
option allows subsequent labels to update it strictly after their simulated
availability, without refitting the model. Both fold builders exclude a
target's own outcome from its rate and fingerprint even if it arrived before
its scheduled departure. The incremental builder hashes the ordered admitted
records; its version-3 fingerprint differs from the reference's version-3
scheme even for the same history. Neither is compatible with earlier fold
identities. The standalone `HistoricalSnapshot` retains its separate
scheduled-history-boundary contract and version-1 identity. Never substitute
these identities as if they were the same scheme. A historical
1,000-history/250-target synthetic check measured 3.072 s
for the reference and 0.019 s for the incremental path on this local run,
with identical rates. This is not a real-data performance guarantee: it still
sorts/materializes history, targets, counts and identities in memory, and
peak RAM and production-scale behavior have not been measured.

The snapshot supports route, route/coarse clock, route/weekday, route/month and
route/weekday/month/coarse-clock lookups. Callers explicitly supply `alpha`
and minimum support; fallbacks are route, origin and global history. Empty
history is explicitly unavailable; target identity already in the snapshot,
future snapshot, invalid input or impossible label timing fails. The fingerprint covers the
admitted records, cutoffs and named source; a complete experiment identity
must additionally include feature parameters, code, source files and runtime.

This is **not wired into model training, CSV streaming, the API, frozen bundles
or Feast**. It does not construct an availability source, serialize release
snapshots, establish real-world prediction clocks or bound peak memory for
millions of flights. Integrating per-row forward-chaining/fold orchestration,
source-byte evidence, production-scale lookup and training/serving parity are
still required. Synthetic tests include held-out-label poisoning, but a full
pipeline tripwire is still required. It must not be used for production or
claimed as a tested real-data study. Focused synthetic and
existing-feature/compact regressions are recorded in the interaction log.

## 1. Objective and recommendation

Add **historical, target-derived features** that summarize the distribution of
arrival-delay severity for a scheduled route and increasingly detailed calendar
contexts. Test whether they improve the existing flight models, especially the
severe-delay precision/recall trade-off, without using information unavailable
when a prediction would have been made.

Build in this order:

1. Establish label-availability and timestamp semantics; build a safe historical
   lookup and an identical-data baseline.
2. Test **route + coarse departure-time group** features.
3. If justified, add **route + weekday/month/time-of-day** context, first as
   separate interactions and then, only with adequate support, as a joint group.
4. Evaluate a small, isolated feature-store proof of concept against that
   reference. If a VM-hosted store is justified and capacity is verified,
   **VM1 is the provisional first choice**, not an installation decision.
5. Promote only after reproducibility, point-in-time, serving, resource,
   security and release gates pass. Existing releases and experiments remain
   intact.

A feature store is a catalog and retrieval layer for reusable features: it
organizes definitions and sources, helps obtain historical training values and
can serve current inference values. It **does not by itself compute trustworthy
statistics or prove that labels were available**. A versioned table can support
the initial experiment; an actual platform is a separate, testable decision.

## 2. Current evidence and constraints

- The task predicts **arrival**, not departure, severity for eligible completed
  flights: `on_time` if arrival delay <15 minutes; `moderate_delay` if
  15–<60; `severe_delay` if ≥60. Cancelled/diverted flights and invalid targets
  are excluded from the historical completed-flight population, not predicted
  through these labels. See the [dataset plan](0_DATASET_PLAN.md).
- The existing contract uses scheduled inputs, shared feature configuration
  and a frozen predictor/config identity. Flight date and scheduled departure
  clock are **local**, not a UTC timestamp. Airport time-zone/DST and `2400`
  handling must be explicitly resolved; naive local-to-UTC conversion is not
  valid. See the [feature contract](2_FEATURE_CONTRACT.md) and current
  [feature extraction](../../laia_flights/features/__init__.py).
- [Compact sampling](../../laia_flights/training/compact_data.py) uses 2022
  chronological windows, samples natural or balanced training rows, and
  withholds 2023 validation outcomes before the training pass. It currently
  returns raw records/labels, **not** historical target-rate features.
  Implementing this proposal requires a deliberate data/feature pipeline
  extension; simply adding new fields to a JSON profile is insufficient.
- The [four-model study](../model-development/experiments/2026-12-07-four-models/REPORT.md)
  has four expanding 2022 windows and 50k/100k/200k final sizes. Its 200k
  five-seed mean macro-F1 was 0.386315 for LightGBM, with 12.670% severe
  precision and 41.325% severe recall on the sampled validation population.
  These are **existing comparison evidence**, not a guarantee or causal
  estimate for new features. Weighted/balanced training can distort class
  probability calibration.
- January–September 2023 has already been inspected repeatedly and is
  **iterative validation/model-selection evidence**, not a fresh independent
  test. The existing frozen-model Delivery has already evaluated Q4 2023.
  Keep Q4 out of local feature selection and tuning; do not describe repeated
  Q4 comparisons or a newly selected model as an untouched independent test.
  Agree a later genuinely independent evaluation population before making
  a generalization claim.
- Request prediction cutoff is **no later than scheduled departure**. For a
  request made earlier, information available by the scheduled departure but
  not yet available at the request must not be used. The runtime contract for
  late, historical or future-dated requests and the trusted request clock
  must be explicitly agreed before deployment.

## 3. Feature design

### 3.1 Common definitions

Use the ordered labels `on_time`, `moderate_delay`, `severe_delay` and
scheduled origin, destination, origin-local scheduled departure time and
flight date. Derive weekday and month deterministically from the scheduled
date. A route is the **ordered** `(origin, destination)` pair: JFK→LAX is not
LAX→JFK. Normalize identities using the same input contract as serving.

For each historical group, expose:

- `p_on_time`, `p_moderate_delay`, `p_severe_delay`: smoothed natural-population
  proportions, finite and in [0, 1], summing to one within numerical tolerance.
- `history_count`: number of distinct eligible historical flights contributing
  to the estimate; optionally a fallback level and snapshot age for audit and
  an explicitly tested missing-history indicator.

The three rates are correlated and sum to one; keeping all three is an initial
interpretable candidate, not an assertion that all three improve every model.
Do not pass arrival-delay values, cancellation flags or individual past outcomes
as raw predictors.

Use natural eligible history **before** model reservoir sampling, class
balancing or weights; otherwise the rates cease to describe natural
prevalence. A historical flight may contribute only once per intended group;
audit duplicates and conflicting source records instead of assuming a flight
identity is unique. The feature population is separate from the model's
balanced/weighted training sample.

For class `k`, a candidate smoothed rate is
`(n_k + alpha * prior_k) / (n + alpha)`, with `n = sum(n_k)`. Here the prior
is a broader, independently time-safe natural-population distribution and
`alpha > 0` controls shrinkage. Fit/select `alpha`, minimum support, history
window and any fallback rule **only on permitted training/2022 development
windows**. Use explicit broader-group fallback, e.g. route+context → route →
origin → global prior. This is a proposed hierarchy, not a claim that it is
optimal. Record counts, selected level and exact prior/snapshot identity.
No observed historical support: use only an independently admissible prior,
or mark the row unavailable under a documented policy; never derive a prior
from the future merely to fill a missing value.

### 3.2 Phase A: route + coarse time

Start with route-only rates/count and **route × departure-time bucket**
rates/count. A concrete initial candidate is four origin-local buckets:
`[00:00,06:00)`, `[06:00,12:00)`, `[12:00,18:00)`, `[18:00,24:00)`.
The existing input contract rejects raw `2400`; the last interval end is not
permission to accept that input. This binning is an experimental choice, fixed
before comparison and not a discovered optimum. Reuse the same bucketing at
training and serving. Measure route/bucket support, fallback rate and class
counts before expanding.

### 3.3 Phase B: richer temporal context

Prespecify a small, staged comparison, not a combinatorial sweep:

1. Add **route × weekday**.
2. Add **route × month**.
3. Add or refine **route × time-of-day** only if Phase A support permits it.
4. Evaluate the combined feature set; optionally test the full joint
   `(route, weekday, month, time bucket)` lookup only after measuring sparsity
   and defining minimum support and hierarchical fallbacks.

Each group's rates and counts are independent candidate feature families;
keep a clear baseline, Phase A-only and incremental Phase B comparisons.
Feature selection and smoothing choices remain within the 2022 development
procedure. Avoid interpreting conditional historical associations as causes
or as calibrated probabilities for an individual flight.

## 4. Point-in-time and leakage contract

### 4.1 Two times, not one

Define `prediction_cutoff` as the earlier of the trusted actual prediction
time and scheduled-departure cutoff. For offline backtests use a declared
simulated prediction time that reproduces the intended service workflow.
Schedule-time zone mapping, ambiguous DST times, early/late requests and
invalid dates need explicit resolution; do not invent timezone precision.

For each historical label, distinguish:

1. **Outcome/event time:** when the flight outcome occurred.
2. **Availability time:** when that label/version was actually accessible to
   the feature-building process, including reporting, ingestion and correction
   delays.

For a prediction at cutoff `t`, include a label only when the relevant eligible
outcome is known and its observed or explicitly simulated availability is
**strictly before `t`**.
Exclude the target flight itself and all unavailable, future, duplicate or
ambiguous records. Define tie handling at boundary timestamps, late corrections,
time zones and snapshot materialization times explicitly; do not rely on input
row order. All training and scoring must use the same as-of rules.

**Simulation decision:** the user directs that current values be treated as
final and outcomes be simulated as received over time, rather than gating
them on BTS's historical release dates. An actual arrival time, scheduled
departure, archive filename or today's download time is not proof of when BTS
published a label; this is a simulation of a different outcome feed. The user
chose receipt immediately after actual arrival; test delay sensitivity before
a study. Live service updates must instead use actual receipt times.

#### Availability investigation, 8 December 2026

The official [reporting-carrier release history by release](https://transtats.bts.gov/releaseinfo.asp?6o=FGJ&qv52ynB=4ryrn5r)
does provide first-release **dates** for our table. Its identity matches the
[table profile](https://transtats.bts.gov/TableInfo.asp?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr&V0s1_b0yB=D)
and the reporting-carrier filenames in the
[source manifest](BTS_SOURCE_MANIFEST.json), not the separate marketing table.
The history fetched on 8 December 2026 had SHA-256
`254f87312648c3a2af783c93b353f28168c8162a9f1e234a5a8d9020d08037b4`.
The captured HTML is in the local session files, not a versioned archive.

| Flight month | BTS first-release date shown |
| --- | --- |
| 2021-10 | 2022-01-06 |
| 2021-11 | 2022-01-26 |
| 2021-12 | 2022-02-28 |
| 2022-01 | 2022-04-13 |
| 2022-02 | 2022-04-28 |
| 2022-03 | 2022-05-19 |
| 2022-04 | 2022-06-23 |
| 2022-05 | 2022-07-20 |
| 2022-06 | 2022-08-26 |
| 2022-07 | 2022-09-22 |
| 2022-08 | **Not identified:** a 2022-10-26 row has no release description |
| 2022-09 | 2022-12-02 |
| 2022-10 | 2023-01-10 |
| 2022-11 | 2023-02-07 |
| 2022-12 | 2023-03-16 |

The user has decided to treat current flight-level values as final, so
reconstructing revisions is not a requirement for the proposed simulation.
These dates remain evidence about BTS, not the simulated outcome feed. The
[by-data view](https://transtats.bts.gov/releaseinfo.asp?6o=FGJ&qv52ynB=qn6n)
explicitly distinguishes filed, revised, missing and deleted data; its current
carrier list is not proof of historical row contents. The locally documented
January 2022 ZIP was acquired in October 2026, not on its 2022 release date.
We have not found original as-released flight files, per-record revision times,
or a release timezone/time of day. A date cannot be used as an exact timestamp.

Implications: the existing 2022 fold windows and full-year final training
assume labels based on flight dates; they are not automatically valid for a
simulated operational fit. For example, on 2023-01-01 the table had not yet
first released the October, November or December 2022 data according to the
dates above. A provenance-safe study must gate **model supervision as well as
historical-rate inputs**, use comparable baseline and feature populations,
and re-evaluate warm-up and fold coverage. Older 2021 history is a possible
warm-up source, not an already acquired or verified source.

The history investigation is retained as provenance, not a requirement to
recover older data versions. The chosen simulated receipt is actual arrival;
model supervision and feature updates must respect the same declared
availability. No experiment has yet been run.

### 4.2 Split-specific rules

For each 2022 window, build the history only from the allowed earlier natural
population and time-safe sources. Each training row receives the feature state
available **before that row's own cutoff**, e.g. by forward-chaining
out-of-time snapshots/joins. Never calculate an aggregate from the entire
training fold and attach it back to every row in that fold: that includes
future and often self labels.

Model parameters are fitted at the fold boundary using only labels available
by the simulated fit time. Subsequent holdout predictions may update history
using earlier holdout outcomes strictly after their simulated receipt, as the
user requested, but never their own or future outcomes. A fixed-history
comparison remains available. The feature state and update policy must be
identical wherever paired evaluation requires them; a rolling holdout measures
an updating service, not an independent static holdout. Do not use Q4 labels
for local tuning.

The synthetic `supervision_at_fit` helper now admits a training label only
when its availability is strictly before an explicit timezone-aware global
fit instant; it counts unavailable labels and rejects duplicate training
identities and departures at or after that instant. It is not yet wired into
sampling or model fitting.

**Fold-boundary decision:** the existing windows use airport-local
calendar dates, which overlap in absolute time across airports. For example,
2022-04-15 23:30 in Los Angeles is 2022-04-16 06:30 UTC, whereas
2022-04-16 00:30 in Guam is 2022-04-15 14:30 UTC. A single global model
cannot be trained after the first flight and simultaneously predict the
second. either retain local-date holdouts and use a sufficiently early global
fit instant with explicit training-row exclusions, or define the study
windows by global UTC instants and record changed populations. José chose
the first option and simulated prediction **at scheduled departure**. Compute
the global fit instant before any holdout prediction from all valid scheduled
holdout flights before inspecting their outcomes or sampling; exclude and
count invalid schedules, training departures and labels unavailable at the
fit boundary. Use the same admitted
rows for paired baseline/feature models and document the resulting population
changes. `prepare_scheduled_history_flight` obtains a scheduled flight without
reading outcomes; `local_date_supervision` computes the earliest fit instant
from caller-supplied complete schedules, counts departures at/after fit and
labels unavailable at fit, and rejects duplicate identities. These are
synthetic-tested foundations: their caller must supply the complete,
outcome-independent holdout schedules, and the functions are not yet integrated
into model fitting. Their in-memory cost is unmeasured at full scale.

An opt-in `history_timezones` argument to
[`sample_training`](../../laia_flights/training/compact_data.py) now performs
a schedule-only boundary pass followed by a sampling pass. It withholds
2023 outcomes, rejects Q4, gates training departures and simulated label
availability strictly before each fit, records exclusion counts and keeps
flight identity/timing outside model inputs. An ephemeral SQLite index fails
on duplicate eligible 2022 identities. The default sampling path remains
unchanged when the option is absent. Invalid historical timing fails
explicitly rather than being silently dropped; a policy for any unresolved
cases in other populations is still needed.

The boundary-only pass was run against the 21 manifest-hash-verified
development archives and the pinned 2023 airport mapping. For the four
`temporal-large` holdouts the earliest scheduled fit cutoffs were
`2022-04-15T21:00:00Z`, `2022-07-15T22:00:00Z`,
`2022-10-15T20:45:00Z` and `2022-12-15T21:35:00Z`; the 2023 validation fit
cutoff was `2022-12-31T21:35:00Z`. This pass did not inspect outcome fields or
fit models. These cutoffs reflect the recorded snapshot, tzdb and source
archives, not fixed configuration values.

### Natural-history audit - 8 December 2026

The 12 manifest-hash-verified 2022 archives contained 6,729,125 rows.
The audit counted 181,286 cancellations, 15,826 diversions, one invalid
arrival delay and nine eligible rows with ambiguous local departure times
under the original strict resolver.
The remaining 6,532,003 valid histories had 6,532,003 distinct scheduled
flight identities: 5,155,207 on-time, 919,074 moderate and 457,722 severe.
No duplicate identity was detected. At audit time, the opt-in sampler failed
on the nine ambiguous timestamps rather than guessing.

José requested investigation rather than immediate exclusion. In a separate
November 2022 scan, all nine eligible ambiguous departures were on November 6.
For each, there was exactly one departure instant consistent with the
scheduled destination-local arrival and scheduled elapsed minutes, under the
pinned airport mapping and local tzdb. This used scheduled fields to choose
the candidate, not actual departure, arrival or delay; outcome fields were
used only to identify the audit's eligible population. The
[BTS field definitions](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ)
describe both schedule clocks as local and `CRSElapsedTime` as CRS elapsed
minutes. This is a promising **conditional inference from the same BTS
records**, not independent proof of the schedule or of airport/timezone
accuracy. Destination zones were available for these nine, but their complete
coverage is not established. José approved this inference. The BTS adapter
now uses only scheduled fields to resolve ambiguous departure folds and
rejects missing, inconsistent, nonexistent or non-unique cases. Focused
tests cover both folds, destination DST, date rollover and outcome
independence; a real-schedule check resolved the nine and agreed between
schedule-only and labeled paths. The full audit was then rerun as described
below. A reliable mapping remains an assumption and is not established by
internal consistency.

The post-resolver rerun verified the same 12 archive hashes and airport CSV.
It found 6,532,012 valid history rows and distinct identities, no invalid
history or duplicate identity, and 5,155,214 on-time, 919,075 moderate and
457,723 severe rows. Cancellation, diversion and invalid-arrival-delay counts
were unchanged. This establishes that all nine previously ambiguous rows
were accepted by the resolver, not that the inferred times are independently
verified.

| Fit, post-resolver | Available | Scheduled at/after fit | Label unavailable at fit |
| --- | ---: | ---: | ---: |
| Window 0 | 1,790,628 | 6,756 | 2,843 |
| Window 1 | 3,470,772 | 6,110 | 2,888 |
| Window 2 | 5,167,054 | 5,520 | 2,406 |
| Window 3 | 6,265,388 | 7,187 | 2,953 |
| Final | 6,525,105 | 4,480 | 2,427 |

These are row counts before model sampling, not fit or validation results.
The initial audit took 886.71 seconds, with peak RSS 1,285.65 MiB and a
517,115,904-byte temporary SQLite index. The post-resolver audit took 822.58
seconds after hash verification, with peak RSS 43.17 MiB and a
516,427,776-byte logical temporary index. These are observations of the
respective audit processes, not resource estimates for rate construction or
model training.

A separate scan counted 47 of 6,532,012 eligible rows with finite timing
whose simulated actual arrival precedes their scheduled departure, each by
less than 60 minutes. That denominator includes the nine ambiguous local
times; their overlap with the 47 has not been determined. A synthetic
counterexample confirmed that the original builders delayed such an outcome
until its source's scheduled departure, even for a different flight. Both
fold builders now admit outcomes strictly after availability for other
flights while excluding the target's own outcome from rates and fingerprints.
Focused synthetic tests cover equal cutoffs, frozen and rolling holdouts,
intervening updates and reference parity; the prediction clock is unchanged.
These in-memory research builders are not the still-needed scalable
natural-population pipeline.

The opt-in sampler calculates historical rate features only when explicitly passed
`natural_history_features={alpha, min_support, groups}` together with
`history_timezones`. It now prepopulates a SQLite-backed natural-history store
before reservoir/balance construction and attaches route plus route/coarse-time
probability, count and unavailable fields. The default sampler remains
unchanged. The opt-in experiment entry point, real-scale resource use,
cache/resume identity and validation/serving parity remain unverified.

**Real-data smoke - 8 December 2026:** A bounded January 2022 archive smoke
loaded 537,902 raw rows into the historical adapter/store path. It admitted
503,529 eligible history rows and explicitly counted 34,373 invalid,
cancelled, diverted or otherwise ineligible rows. A February 1, 2022 target
received a finite route estimate with 759 contributing rows. The smoke did
not fit models, open Q4 or establish full-archive/long-window runtime.

The existing server [`POST /labels`](../../laia_flights/serving/api.py) records
callback outcomes for monitoring with the actual receipt time; it does not
currently update these historical features. Its callback is correlated to
recorded predictions, and the monitoring identity can be absent or repeated
across predictions. A future adapter must deduplicate by a reliable physical
flight identity, handle unmatched labels, retries/conflicts and separate
live/sandbox state, and define recovery and atomicity. It must also reconcile
whether training uses all eligible flights while the online feed only labels
predicted flights; otherwise the historical rate populations differ.

2022 is currently the earliest identified development source. At cold start,
the feature has no prior: expose an explicit unavailable state and zero count,
not a fabricated probability. Training/serving must later use the same
model-compatible encoding of that state. Compare baseline and feature model
on the same rows.

### 4.3 Snapshots, provenance and serving

Each snapshot records schema/feature version, class order, source/archive
identities and hashes, eligible population, grouping and smoothing rules,
label-availability policy, history interval, latest admitted label
availability, generation time, effective/as-of time and content hash. A
snapshot computed today for an old backtest is a **retrospective simulation**,
not evidence that the file existed at the old date. Snapshot and cache keys
must include fold, cutoffs, feature definition, input/availability identity
and code/config version. Changed source/config/data means a new run identity;
preserve the existing resume and cache protections.

For a frozen release, bind the model, feature configuration and exact
snapshot/registry version and checksum into the bundle/release manifest.
Enforce `snapshot_effective_time <= prediction_cutoff` and validate that every
contributing label was allowed. A later/current snapshot must not be applied
to historical flights merely because it is available now. Fail clearly if
the bound snapshot is missing, corrupt, stale beyond an agreed limit or from
the future; unknown routes follow the **documented trained fallback**, not an
unannounced global default. Preserve batch order, duplicate rows and the
existing externally required `/classify` contract; review existing invalid-row
and monitoring behavior rather than silently changing it.

An immutable snapshot bundled with the model is the initial serving candidate:
it avoids making VM2 inference depend on VM1's availability. It still needs
size, memory, latency and point-in-time/backdated-request tests. A mutable
latest-only online store cannot answer arbitrary past-as-of queries; support
historical requests through versioned snapshots/as-of storage or explicitly
restrict them under an agreed contract.

## 5. Experimental protocol and gates

1. **Data/availability audit:** document eligible population, missing labels,
   duplicate/conflicting identities, archive identities, real versus assumed
   availability, history support, cold starts, bucket/time-zone handling and
   cost. Do not run protected-period feature selection.
2. **Leakage tests before fitting:** synthetic time fixtures verify own-label
   exclusion, future and equal-boundary exclusion, delayed publication,
   corrections, shuffled input order, unseen route and cold-start behavior.
   Poison/change validation/Q4 labels and prove training features, priors,
   caches and selected configurations do not change. Check every
   snapshot's maximum label availability against its cutoff.
3. **Paired control:** use the same source bytes, eligible rows, warm-up rule,
   chronological windows, sample identities, random seeds, model family,
   hyperparameters, imbalance policy and runtime in both arms. First use the
   previously selected mixed-search LightGBM recipe as a bounded reference,
   subject to compatibility; baseline without rates vs Phase A rates. Use
   the existing 2022 windows where history suffices, and record any changed
   windows or lost coverage. Do not claim exact comparability to a past run
   if input bytes, rows or warm-up differ.
4. **Incremental Phase B:** compare route+weekday, route+month and finer clock
   groups against Phase A on the same folds/rows. Fix the small search budget,
   smoothing grid and promotion rule before executing. Retain the no-feature
   baseline if an extension regresses. Only after a promising bounded test
   consider the remaining three existing families and the five-seed,
   50k/100k/200k protocol. Report actual fits, CPU/GPU, elapsed time, memory,
   source hash and any fallback; no runtime or resource improvement is assumed.
5. **Metrics:** report per-window and aggregate macro-F1, each class's
   precision/recall/F1 and support, confusion matrices, severe precision,
   recall and average precision, accuracy, multiclass log loss and calibration
   diagnostics, plus coverage, sample counts and sparse/unseen-route subgroup
   results. Fit any calibration/threshold policy on a separate natural-prevalence
   chronological 2022 slice; do not use 2023 for tuning that slice. Specify
   evaluation uncertainty across time, not just model seeds.
6. **Decision:** before running, the team agrees a primary metric and
   acceptable severe-precision/recall, latency, coverage and resource
   trade-offs. Report deltas and uncertainty; no numerical improvement
   threshold is invented here. Retain unchanged existing models if no
   defensible improvement is demonstrated.
7. **2023 validation:** freeze the candidate and rules after 2022 development;
   compare on the same natural validation rows, noting prior 2023 reuse and
   any additional feature-selection exposure. Local Q4 remains excluded.
   A separately reviewed new final evaluation population is needed for an
   independent performance claim.

Add focused future tests for identical offline/serving feature values,
probability bounds/sum, class order, zero/sparse support, smoothing,
fallback, corrupted/missing/future snapshots, cached versus uncached results,
resume identity, batch order and frozen-bundle compatibility. Preserve
existing CPU/GPU fallback, model-weight, identity and release checks.

## 6. Feature-store options and proof of concept

| Option | Value | Cost / limitation | Initial role |
| --- | --- | --- | --- |
| Versioned local historical tables and bundled snapshot | Smallest dependency and no new service; straightforward reproducibility | Team owns definitions, as-of joins, versions and tests | **Reference and first experiment** |
| Feast local SDK, file offline store and SQLite online store | Real feature registry and historical/online retrieval can be compared with the reference | Additional dependencies, storage and operations; latest online values do not provide arbitrary historical versions | **Optional isolated proof of concept** |
| Centrally hosted store/service | Shared catalog and potentially fresh multi-client features | Network/auth, availability, observability, backups and contention; a new runtime dependency | Only if a measured need and capacity justify it |

[Feast's quickstart](https://docs.feast.dev/getting-started/quickstart) shows a
local Parquet offline/SQLite online example; Feast is a **candidate**, not an
installed or selected dependency. Its current quickstart requires Python 3.11+,
whereas this repository's [CI](../../.github/workflows/1_ci.yml) and Delivery
image use Python 3.10. Select and pin a verified compatible version or isolate
the proof of concept in a compatible environment; do not assume compatibility
or change production Python as part of this plan.

The separate aggregate-building job remains responsible for legally available
natural-history data, smoothing and snapshots. Register route/context keys,
feature types, source/version, event and availability timestamps, TTL and
class order; obtain historical features through point-in-time joins and compare
every output with the trusted reference. Materialize only explicitly approved
snapshots; test cold-start, staleness and offline/online parity.

Important Feast caveat: its
[point-in-time documentation](https://docs.feast.dev/getting-started/concepts/point-in-time-joins)
states that default joins constrain event time but do **not** generally filter
created time to the entity timestamp. Where the selected version/backend
supports it, test `filter_by_created_timestamp=True` and its behavior with
missing timestamps and corrections. Unsupported backends must fail the
acceptance gate; never assume the flag works across all stores. Even a
correct join cannot fix aggregates already computed using future labels.
Retrospective simulation timestamps must be identified as simulated, not
represented as actual historical ingestion.

An isolated prototype must not connect to production databases, publish
features, install services or change project dependencies without a separate
implementation/operations request. Evaluate footprint, version compatibility,
point-in-time and fallback semantics, restore, p95 batch latency and security
against the versioned-table baseline. If requirements can be met without the
platform, document that choice; do not install infrastructure solely to
demonstrate a tool.

## 7. VM documentation and capacity decision

The [VM allocation](../vm/1_VM-configs.md) is a documented allocation, **not
a fresh capacity measurement**:

| Host | Recorded allocation | Documented roles / evidence | Placement assessment |
| --- | --- | --- | --- |
| VM1 `laia-dev` | 6 vCPU, 8 GiB RAM, 50 GB total disk | MLflow/tracking and PostgreSQL metadata, DVC/data, CI/training and Staging runners/service. Recent Delivery and Staging workflows succeeded; exact live inventory not re-audited. | **Best provisional home** for a small offline catalog/materialization job: near data/training, more nominal capacity. CI and Delivery compete with tracking/staging; measure first. |
| VM2 `laia-prod` | 2 vCPU, 4 GiB RAM, 25 GB total disk | Production API/proxy, release runner and durable monitoring spool/shipper. | Avoid placing shared store here initially: inference/rollout and spool compete for a small host. A read-only release snapshot in the serving image is a separate deployment design, not a store server. |
| VM3 `laia-monitor` | 2 vCPU, 4 GiB RAM, 25 GB total disk | Monitoring ledger, ingestion/reporting, Prometheus, Grafana, Alertmanager, blackbox and receiver. | Avoid initially: preserve monitoring isolation, event backlog and retention capacity. |

The older [three-VM plan](../vm/0_THREE_VM_CONFIGURATION_SHEET.md) proposes
PostgreSQL for VM3 monitoring, while the later
[monitoring work summary](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
describes the implemented VM3 ledger as SQLite. Treat the later record as
reported historical operational evidence, not proof of current services.
VM1's documented PostgreSQL is MLflow metadata, **not** evidence of an
existing feature store; do not share its database or credentials by default.
No installed Feast/Redis feature store is documented in the inspected project
sources. Old VM addresses in templates are explicitly flagged in the
[monitoring deployment guide](../monitoring/3_VM_DEPLOYMENT.md); do not use
them without reconciliation.

**How much is left? Unknown.** The 6/8/50 and 2/4/25 allocations are total
host resources, not free capacity. A user-supplied
[24 October VM1 observation](../vm/4_VM1_RELEASE_PERMISSIONS_2026-10-24.md)
reported 48 GB root, 15 GB used and 31 GB available; it is historical, not a
current free-space value or proof of the `/srv/laia` filesystem layout.
Delivery currently caps its container at 4 CPUs/4 GiB and Staging uses a
separate serving envelope; caps are **not reservations or measured usage**.
CI also runs on the training runner. VM3's monitoring Compose specifies
per-service caps, not live consumption. The monitoring summary reports no
host node exporters, so CPU/RAM/disk monitoring is not established by that
stack. Do not subtract caps from allocations and call the result free.

Before any VM installation, obtain separate authorization for a **read-only,
time-stamped capacity audit** on each relevant host. Record:

- OS-visible CPU, RAM and available memory; CPU load and peaks while idle,
  during CI/Delivery and during Staging, including simultaneous workloads.
- Filesystem mount mapping, disk bytes and inodes available on OS, data,
  Docker, logs and backup volumes; existing DVC, image and model footprint,
  growth/retention and rollback space.
- Running services/containers, effective limits and observed peak RSS,
  CPU, disk I/O, OOM/restart history and existing network exposure. Redact
  credentials and sensitive values; do not print environment secrets.
- Store prototype's measured RAM/CPU/disk, data refresh peak, p95 lookup
  latency, backup/restore size and contention with CI, Delivery, Staging,
  production and monitoring. Agree minimum headroom, service latency and
  stop/rollback thresholds with the team before installation.

VM1 is only the first candidate **if** these measurements show headroom and
the service owners approve. If not, keep the prototype local/offline, schedule
bounded materialization outside competing jobs, request more resources, or
consider another host after a new capacity and failure-domain review. Do not
deploy a shared feature server to VM2/VM3 simply because it fits on paper.

## 8. Proposed implementation and rollout milestones

**Execution order confirmed by José Nuno Monsanto on 8 December 2026:**

1. Finish airport identity, timing, eligibility and duplicate-flight audits;
   construct natural-population chronological history and gate both features
   and supervised labels by simulated arrival.
2. Integrate point-in-time historical features into training, including
   explicit model-compatible cold-start encoding, leakage tests and
   cache/resume identity.
3. Run a small paired 2022 baseline versus route/coarse-time study, then
   evaluate richer weekday/month/time groups. A promising result motivates
   the broader search across LightGBM, CatBoost, ExtraTrees and Balanced Random
   Forest, followed by selected-model training and natural-prevalence
   January–September 2023 validation. Record actual costs and preserve all
   earlier runs. The exact study budget and promotion criteria remain to be
   agreed before fitting.
4. Develop an isolated production-store prototype alongside this work, then
   implement durable real-receipt updates, prediction lookup and
   `/labels` integration, including identity, retry, conflict, recovery and
   population-coverage rules. A production feature store is a required
   deliverable; an offline reference is not a substitute. Its technology and
   VM placement remain open.
5. Verify end-to-end parity, security, capacity, monitoring, backups and
   rollback before reviewed release and deployment.

### Implementation TODO — production history and training integration

José requested this implementation breakdown on 9 December 2026. All items
below are **open** unless explicitly marked otherwise. The existing immutable
2022 store is an offline prototype, not the writable production store.
The first task within the production-store workstream is the writable event
store; this does not change the previously confirmed study/rollout order or
authorize a run, deployment or infrastructure operation.

**Local writable prototype, 9 December:** An isolated SQLite event store
now records canonical flight identity, origin-local schedule, label,
availability, optional outcome time and provenance. Namespaces are bound
per database. Transactions preserve the first accepted availability and
reject conflicting labels, schedule changes and earlier receipts for an
already recorded flight; repeated event IDs are idempotent and distinct
consistent receipts are retained for bounded sequence-based replay. Queries
reuse the natural-history estimator with a read transaction. Synthetic tests
cover reopen, rollback after an injected write failure, concurrent retries,
cutoff ties, early arrivals, self-exclusion and reference parity.

This is **not a production-ready live store**: timestamps are supplied by the
caller and have not yet been bound to trusted real receipt time; late earlier
receipts and corrections are explicitly rejected rather than reconciled.
No process-crash/power-loss, backup, migration, access-control or capacity
validation has been done. It is not connected to `/labels`, `/classify`, the
experiment CLI or the immutable offline snapshot. Production storage choice,
ingestion/outbox design, missing-identity handling and coverage remain open.

**Shared feature progress, 9 December:** The writable prototype exposes a
batch model-feature lookup using the same forward-chaining rate calculation
and model-field mapping used by training. Synthetic tests compare actual
sampled training and holdout rows with the writable store at their respective
cutoffs, including self-exclusion, ties, early arrivals, cold starts and
fallbacks. A read transaction keeps each batch on one SQLite snapshot.

That comparison exposed a sampling alias: one flight could be both a window
holdout and a final-training row, and later feature attachment overwrote the
holdout's fit-boundary values with its later departure-time values. Population
items and their mutable records are now separated before attachment, and the
holdout no longer overwrites the final row's availability metadata. This
fix preserves the current **frozen** holdout cutoff; rolling holdout behavior
remains an open task. The synthetic tests do not establish end-to-end serving
parity. The prototype batch lookup streams history up to the latest requested
cutoff and has not been benchmarked for online latency; it is not wired into
`/classify`. Model/configuration, availability policy and timezone mapping
identity still need a production release contract.

**Opt-in callback ingestion prototype, 9 December:** José chose to retain
unresolved history events for remediation and acknowledge callbacks after
the monitoring label and durable outbox commit, even if the separate history
store is temporarily unavailable. The opt-in `HistoryIngestor` is constructed
with the monitoring store, separate live/sandbox writable stores and a pinned
airport-timezone mapping, then passed as `history_ingestor` to `create_app`.
This is not enabled by default or wired into deployment configuration.

Matched callback labels and history-outbox events commit in the same SQLite
transaction. The history consumer uses the server's original callback receipt
time, freezes the resolved local schedule and mapping hash, and writes with a
stable per-producer/prediction event ID. A crash between history write and
outbox acknowledgement can be replayed idempotently. The outbox retains its
own minimal context even if monitoring rows are pruned. Missing identities,
unmatched or conflicting labels, ineligible/contradictory outcomes and
unresolvable schedules are retained as blocked events; other rows continue.
Only outcome fields used to validate eligibility/classification are copied.
Where eligibility fields are absent, this prototype relies on the callback
source's eligibility filtering. An unavailable history database leaves its
event pending; failure of the monitoring/outbox transaction returns an error.
History queue counts are exposed on the existing authenticated metrics route
when the ingestor is configured.

Each callback attempts at most 100 pending events; `replay_pending` can drain
remaining work explicitly, but **no background replay worker or automatic
restart recovery is installed**. Blocked events are inspectable, but a
verified remediation workflow and its availability-time policy are not yet
implemented. Older monitoring label events are retained blocked with unknown
original callback time rather than backdated; earlier unmatched callbacks
cannot be reconstructed from the old monitoring ledger. A later exact retry
can establish a new, conservative receipt time. The additive prototype outbox
does not yet have a production schema migration/upgrade and downgrade
strategy; old binaries do not know to populate it. Production rollout also
requires trusted clock, alerting, access controls, retention/backup, real crash
testing, coverage analysis and operational replay. `/classify` is not wired
to the store; no deployment or live service was changed.

**Deployment requirement, 9 December — José Nuno Monsanto:** A future
history-aware model must be deployed with the historical context used to
derive its training features, and that context must be updated as eligible
live ground truth arrives. This means retaining the model's frozen feature
definitions and parameters while querying evolving history; it does not
mean changing model weights on every callback.

The current offline database and writable event store are separate. The
offline `history` table retains hashed flight identity and derived schedule
context, whereas the writable event store requires complete canonical
identity and receipt provenance. At requirement capture, a verified seed/import
path was missing; the implementation below now addresses fresh-store seeding
without inventing missing identities. Before release, require
a reproducible seed from appropriately preserved complete history or pinned
source data; bind its content, cutoff, feature definitions, timezone data and
availability provenance to the model release. Keep simulated-arrival
availability distinct from real callback receipt times. Verify point-in-time
training/serving parity, strict cutoff and self-exclusion, duplicate/conflict
handling, plus any gap between the seed and live receipts. Maintain
live/sandbox isolation, durable replay and rollback. Respect the separate
evaluation boundary and never use protected Q4 data for local tuning.
This requirement does not authorize an experiment, transfer or deployment.

### Model-bound seeds and fresh-store activation — 9 December 2026

Implemented locally by request of José Nuno Monsanto in
[history_seed.py](../../scripts/training/history_seed.py), with synthetic
end-to-end coverage. This completes the seed construction/activation
primitive, **not production deployment or serving integration**.

The builder requires the original pinned development inputs, a verified
immutable training history database, pinned airport/timezone data and a
complete verified history-aware research bundle. Select one model family
explicitly. It reconstructs complete canonical flight identities using the
same eligibility iterator as training, then proves history count, logical
content and filtering counts equal the immutable training history. It binds
the selected predictor, effective configuration, full manifest, smoothing/
history options, feature/source identities and timezone versions. Source and
model identity are rechecked before publication. A simulation seed retains
the original simulated actual-arrival availability and outcome timestamps.

**Approved availability policy:** José selected `activation_time`. Import
into a new `live` or `sandbox` database gives every seeded label availability
at activation; exact cutoff ties remain excluded. Original simulated times
are retained in receipt provenance and the unchanged simulation seed, not
represented as observed live outcome timestamps. Later callbacks use actual
receipt time. Same-flight/same-label callbacks at or after activation are
duplicates with no second feature effect; conflicting labels and attempts
to backdate availability remain errors.

CLI templates below use placeholder values; they document interfaces, not
authorization to build a real-data seed or activate a production store.
Pass each original development input after `--data`; do not include Q4.
Outputs must have existing, non-symlink parent directories and must not exist.

```bash
python -m scripts.training.history_seed build \
  --data PINNED_DEVELOPMENT_INPUTS \
  --history-store VERIFIED_TRAINING_HISTORY.sqlite3 \
  --airport-timezones PINNED_AIRPORT_MAPPING.csv \
  --airport-source-sha256 PINNED_AIRPORT_SOURCE_SHA256 \
  --bundle COMPLETE_VERIFIED_HISTORY_RESEARCH_BUNDLE \
  --model SELECTED_MODEL_FAMILY \
  --output NEW_SIMULATION_SEED.sqlite3

python -m scripts.training.history_seed activate \
  --seed VERIFIED_SIMULATION_SEED.sqlite3 \
  --seed-sha256 APPROVED_SEED_SHA256 \
  --bundle COMPLETE_VERIFIED_HISTORY_RESEARCH_BUNDLE \
  --model SELECTED_MODEL_FAMILY \
  --activated-at TRUSTED_CURRENT_UTC_TIMESTAMP_WITH_OFFSET \
  --namespace live \
  --output NEW_LIVE_HISTORY.sqlite3
```

Both operations return the published SHA-256 and binding metadata. They
construct a complete temporary database, checkpoint WAL into the main file,
validate SQLite integrity, fsync and publish without overwrite. Activation
reads the checksum-pinned main seed file read-only/immutable; sidecar/WAL
changes are deliberately outside that artifact. Do not edit a sealed seed
or use an actively written database as the seed artifact.

`verify_history_release` checks the activated store's model/seed/namespace
binding without freezing the evolving live receipt contents. It does not
load predictors, approve a release or provide a live integrity-monitoring
service. It is not yet wired into readiness. The immutable simulation seed
and its approved SHA must be retained for reproduction/rollback; restoring
later live receipts requires the still-pending operational backup/replay plan.

Synthetic verification: **178 tests passed** across event storage,
historical features, callback ingestion, historical sampling and compact
export. Coverage includes seed reconstruction, reproducible metadata,
activation cutoff ties, provenance retention, subsequent callback evolution,
source/checksum/logical-content rejection, no-overwrite, namespace isolation,
CLI build/activation and whole-batch rollback. Ruff and configured mypy
(78 source files) passed. This is not a full-scale performance measurement.
A final seed/resume run passed 19 tests, including the same synthetic seed
case with an added assertion of byte-identical rebuild SHA-256; focused Ruff
passed again. These 19 are not all additional unique cases.

Remaining gates: fresh-store activation is not a migration or merge into an
existing live database. Activation time is supplied explicitly by the caller;
trusted-clock enforcement is not implemented. Operators must not backdate
activation. Already queued callbacks whose receipt precedes activation can
conflict for seeded flights and require an explicit remediation policy.
Full-scale construction/import memory, disk, transaction and latency costs
are unmeasured. `/classify`, readiness, automatic outbox recovery, schema
migrations, backup/restore, access controls and crash/load/rollback evidence
remain pending. All history-aware VM/frozen/Delivery publication guards
remain in place; no real-data seed build, deployment or experiment occurred.

### Opt-in history-aware classification — 9 December 2026

Implemented by request of José Nuno Monsanto in
[HistoryServing](../../laia_flights/serving/history.py) and the existing
[API factory](../../laia_flights/serving/api.py). This is local opt-in library
integration; the runtime entry point and deployment configuration do not
enable it. Existing research-only VM/frozen/Delivery guards remain.

José explicitly approved these policies:

- Require complete canonical flight identity, including flight number, and
  a resolvable origin-local schedule. Do not guess missing context.
- Require explicit `live` or `sandbox` mode and query only that namespace.
- Use server receipt time as cutoff; reject requests at or after scheduled
  departure. Admit only labels strictly before receipt, excluding the target's
  own label. A label arriving between receipt and departure is not available
  to that prediction.

For a history-aware model, pass `history=HistoryServing(...)` to `create_app`.
Construct it with both activated namespace stores, the pinned airport mapping,
the **complete expected model binding from the verified release** and approved
per-namespace simulation seed hashes. `verify_history_release` can establish
that binding against the validated bundle. The trusted model loader must
separately verify the actual predictor artifact bytes; comparing an in-memory
configuration is not proof of estimator identity. Never derive the expected
binding solely from an unverified mutable live database.

Startup rejects missing/incompatible history context. `/health` checks both
stores read-only for schema/namespace, activated-seed metadata checksum,
expected complete model binding (including smoothing/support options),
actual loaded feature configuration, seed pins, activation time, airport
mapping and startup timezone-data identity. Prediction repeats compatibility
checks in the same SQLite snapshot used for feature reads; history options
cannot change between the preliminary option read and that snapshot. These
are compatibility/readability checks, not whole-live-database integrity,
coverage/freshness monitoring, trusted-clock enforcement or backup validation.

The API generates historical inputs internally and rejects client-supplied
`HISTORY_` fields or configured aliases. Invalid history-aware context/input
rejects the whole batch with 400; corrupt, missing or incompatible required
history returns 503 with logging. It does not emit a plausible class for a
failed lookup. Valid empty history uses the frozen feature calculator's
trained cold-start/fallback encoding. The response remains one ordered class
per row, including duplicates; enriched input is prepared before bounded
predictor chunks. Ordinary models retain their existing contract, including
invalid-row `on_time` behavior. Generated OpenAPI distinguishes these paths.

When ingestion is also configured, it must share the exact namespace paths
and timezone mapping with prediction. Both use the same published-schedule
resolver, including DST ambiguity rules. The monitoring ledger records the
canonical identity and enriched feature context so later eligible `/labels`
receipts update the appropriate store through the existing durable outbox.
Model weights remain fixed. Automatic restart replay/remediation is still
pending; callbacks covering only predicted flights still do not establish
complete all-flight production coverage.

Synthetic evidence: **183 tests passed** across serving, callback ingestion,
event/history calculation and compact export. A newly fitted local synthetic
paired bundle is reconstructed into a seed, activated, loaded and exercised
through `/classify`, with direct enriched-predictor parity. Other cases cover
cutoff ties, exclusion of future receipts and self-outcomes, order/duplicates,
namespace isolation, evolving `/labels`, missing/changed state with no database
recreation, binding/smoothing mismatch, malformed context, spoofed fields and
ordinary API preservation. A final nine-test serving rerun additionally
verifies bounded chunks (2+1 rows). Ruff and mypy (79 files) passed.
After adding readiness rejection for missing history/receipt tables, the
final focused serving plus actual seed/API integration run passed **12 tests**;
Ruff and mypy passed again. These focused reruns overlap the 183-test suite.

Live receipt-time policy is intentionally distinct from the earlier
scheduled-departure simulation cutoff. **Historical BTS requests are rejected
under this live policy**, even in the sandbox namespace; a replay simulator
needs a separately designed trusted clock and evaluation contract. Synthetic
tests inject an explicit clock; they do not prove availability of historical
real-world receipts or measure deployment performance.

Remaining: automatic outbox recovery, blocked/older callback remediation,
coverage/staleness policy, trusted clocks, schema migrations, backup/restore,
access controls and realistic load/crash/rollback evidence; full runtime/
release packaging and verified model loading; separately authorized real-data
paired study. No real-data seed, experiment, deployment, commit or push occurred.

### Bounded recovery and audited remediation — 9 December 2026

Implemented locally by request of José Nuno Monsanto in
[HistoryReplayWorker](../../laia_flights/monitoring/history_replay.py) and the
[operator CLI](../../scripts/monitoring/history_replay.py). No worker, timer,
service or automatic deployment has been installed or started. The command
must be started explicitly under a separately configured process supervisor
to obtain recovery after an actual process/host restart.

The worker replays immediately on start, then polls until SIGINT/SIGTERM
requests a cooperative stop. Defaults are 100 events/page, at most 10 pages/
tick and a five-second wait after each tick. Each sweep pins its high-water
mark; a failing old receipt cannot monopolize the front page or starve the
other namespace, and continuous new arrivals cannot prevent returning to old
retries. The cursor is ephemeral: process restart safely starts from pending
receipts again. Idempotent event insertion and conditional acknowledgements
retain exactly-once history effects, not exactly-once delivery.

Monitoring/history storage failures remain pending with explicit logs.
Failure to acknowledge after a committed history write is retried safely
and does not prevent other rows from progressing. Existing databases open
with SQLite `mode=rw`; disappearance is an error, never implicit creation
of an empty replacement. Constructors still explicitly create new stores.
The worker CLI requires existing, separate monitoring/live/sandbox paths,
the complete verified history bundle/model, both approved seed hashes and
pinned airport/timezone data. The expected release is checked again inside
each history write transaction; incompatibility remains pending rather than
writing into a different release.

**Approved remediation policy:** José selected an audited replacement
receipt at remediation time. Only blocked `unresolved_schedule` or
`conflicting_history_event` records with known identity/receipt and live/
sandbox mode are eligible. Original events remain unchanged and retained.
Operator supplies a stable operation ID, asserted actor and justification,
not replacement flight fields, labels or outcomes. One transaction copies
the original context into a new pending event and records the audit link.
Same operation ID and request is idempotent, including after a lost response;
changed actor/reason/original sequence conflicts. The CLI uses current UTC,
not an operator-supplied historical timestamp.

A successful new label is available strictly after remediation receipt;
the original callback timestamp is preserved only as original evidence.
An already-known same-label seed keeps its earlier legitimate activation
availability: the new receipt never backdates or replaces it. Conflicting
labels still fail normal ingestion and remain blocked. Missing/unknown
identity or original receipt time, unmatched predictions and invalid/
ineligible/conflicting monitoring outcomes cannot be force-repaired.
Creating a retry does not guarantee its acceptance. Correct upstream
evidence or a separately reviewed repair path is still required.

CLI templates below are documentation, not authorization to run against
real stores. Supply existing approved paths and hashes; do not use Q4 data
for local tuning or invoke a real seed/build/deployment as a side effect.

```bash
python -m scripts.monitoring.history_replay replay \
  --monitor-db MONITOR.sqlite3 \
  --live-history LIVE_HISTORY.sqlite3 \
  --sandbox-history SANDBOX_HISTORY.sqlite3 \
  --live-seed-sha256 APPROVED_LIVE_SEED_SHA256 \
  --sandbox-seed-sha256 APPROVED_SANDBOX_SEED_SHA256 \
  --bundle COMPLETE_VERIFIED_HISTORY_BUNDLE \
  --model SELECTED_MODEL_FAMILY \
  --airport-timezones PINNED_AIRPORT_MAPPING.csv \
  --airport-source-sha256 PINNED_AIRPORT_SOURCE_SHA256

python -m scripts.monitoring.history_replay status --monitor-db MONITOR.sqlite3

python -m scripts.monitoring.history_replay remediate \
  --monitor-db MONITOR.sqlite3 --sequence BLOCKED_SEQUENCE \
  --operation-id STABLE_REMEDIATION_ID --actor REVIEWED_OPERATOR \
  --reason "Verified incident repair; original identity and label unchanged"
```

`replay --once` executes one bounded tick, not an unbounded drain. Its JSON
reports processed/applied/blocked/retry counts and whether the sweep finished;
exit 1 indicates retryable work, 2 newly blocked work, otherwise 0. Persistent
polling is the fair-backlog recovery mode; repeatedly starting `--once` resets
its cursor. `status` prints bounded blocked-event diagnostics without flight/
outcome contents. Raw blocked counts **include preserved original events**,
even after a replacement succeeds; they are not an actionable-unresolved
backlog metric. The audit table retains replacement sequence/status links.
Actor is an operator assertion, not an implemented authentication mechanism.

Verification: **373 monitoring/serving/history/paired integration tests
passed**, including an actual newly fitted synthetic model/seed/HTTP/outbox/
model-bound worker CLI path without predictor deserialization by the worker.
A final 20-case ingestion run additionally asserts exact remediation cutoff
ties and that conflicting labels cannot overwrite seeded truth. Focused Ruff
and configured mypy (81 source files) passed. Tests simulate failures and
worker restart; they do not prove OS kill/power-loss or production capacity.

Remaining gates: supervised service/heartbeat/readiness installation, full
runtime/release packaging and verified predictor loading, production schema
migration/downgrade, access controls, trusted clocks, actionable coverage/
freshness/blocked-incident reporting, backup/restore and real load/crash/
rollback evidence. These prototypes do not lift history-aware VM/frozen/
Delivery guards or authorize real-data experiments, seed builds or deployment.

### Coordinated history backup and new-location restore — 9 December 2026

Implemented locally for @jnmonsanto after explicit approval of a bounded
write pause and new-location-only restore. The
[backup module](../../laia_flights/monitoring/history_backup.py) reuses the
existing SQLite backup helper; the
[operator CLI](../../scripts/monitoring/history_replay.py) shares verified
release admission with replay. Existing-only constructors neither initialize
missing databases/outboxes nor change source journal mode during admission.
The CLI never loads the predictor; verified bundle bytes and complete model/
configuration/seed/timezone bindings are still required for capture.

Capture acquires `BEGIN IMMEDIATE` on the monitoring, live and sandbox
databases in canonical path order, with one shared monotonic deadline. It
requires three distinct existing files, including distinct inodes, and
non-symlink source/destination paths and parents. Separate read connections
copy committed SQLite state, including WAL, while all three writer locks
remain held. Reads continue; writes may wait or return the existing storage
failure if their own timeout expires. Default budget is **5 seconds**, with
explicit `--max-pause-seconds` accepting positive finite values up to 300.
Deadline checks are cooperative between backup pages and operations, not a
hard-real-time interruption of blocked filesystem calls. Lock failure or
deadline expiry releases acquired locks and does not publish an archive.
This is not a measured production-size pause/capacity guarantee.

Writer locks are released before integrity scans, hashing and archive
packaging. The private 0700 staging directory contains sealed standalone
DELETE-journal copies; source journal modes remain unchanged. The published
0600, no-overwrite ZIP_STORED archive has exactly four allowlisted members:
`monitor.sqlite3`, `live.sqlite3`, `sandbox.sqlite3`, `manifest.json`.
Its manifest pins capture time, schema versions through checked database
headers, each database size/SHA-256, full expected model binding, effective
configuration and both seed hashes. The command returns the archive SHA-256;
retain it through a separately trusted channel. Integrity/foreign-key checks,
required schema/namespace/producer metadata, activated-seed bindings, applied
outbox-to-receipt identity/class/time/schedule agreement and remediation
original/replacement links are checked before publication and again on
verification/restore. Missing/schema-incompatible inputs fail explicitly.

A history commit followed by a still-pending monitoring acknowledgement is
a legitimate snapshot boundary, not corruption. Pending events and their
original receipt times survive restore and replay idempotently; audit records
and original blocked events remain intact. Seed receipts need no outbox row,
and pruned predictions need not remain for independent outbox/audit retention.
Legacy blocked events also remain evidence, not silently deleted input.

Verification/restore require the expected archive SHA-256 and reject
unexpected, duplicate or compressed archive members; files are explicitly
streamed, never extracted by arbitrary archive path. Restore validates in
private staging **before** exclusively creating a new 0700 destination.
It publishes 0600 database files without overwrite, syncs them and the
directory, then links the fully written `restore.json` completion marker
last and syncs directories. Failure can leave an explicitly incomplete
destination; never activate it or silently reuse/remove it. A failure during
final durability checks leaves an uncertain result requiring inspection,
not automatic retry/activation. Existing empty or populated destinations
are rejected. Restored snapshots remain in DELETE journal mode; production
journal-mode/concurrency admission and service switching remain separate
authorized operations. The tool neither migrates schemas nor activates
databases, starts replay, updates models or switches services.

Templates only; placeholders need actual reviewed paths/pins. These commands
have not been run on project/production stores:

```bash
python -m scripts.monitoring.history_replay backup \
  --monitor-db MONITOR.sqlite3 \
  --live-history LIVE.sqlite3 --sandbox-history SANDBOX.sqlite3 \
  --live-seed-sha256 LIVE_SEED_SHA --sandbox-seed-sha256 SANDBOX_SEED_SHA \
  --bundle RESEARCH_BUNDLE --model MODEL \
  --airport-timezones PINNED_AIRPORTS.csv --airport-source-sha256 AIRPORT_SHA \
  --output NEW_BACKUP.zip --max-pause-seconds 5

python -m scripts.monitoring.history_replay verify-backup \
  --backup NEW_BACKUP.zip --backup-sha256 TRUSTED_ARCHIVE_SHA

python -m scripts.monitoring.history_replay restore-backup \
  --backup NEW_BACKUP.zip --backup-sha256 TRUSTED_ARCHIVE_SHA \
  --output NEW_RECOVERY_DIRECTORY
```

Default feature base is `configs/flight_features.json`; use `--features` for
the release's actual base. Verify/restore use the pinned archive and require
no connection to active databases. Before any future activation, independently
admit the restored model/configuration/timezone/seed bindings against the
trusted release and configure supervised replay. An archive checksum is an
integrity pin, not operator authentication, encryption or model-release approval.

Verification: **389 monitoring/serving/history/paired integration tests passed**,
including WAL data, simultaneous writer exclusion/read availability, restored
feature parity, pending-after-commit replay, preserved remediation conflicts,
corrupt/hash/schema/namespace/binding/audit rejection, lock/copy interruption,
partial restore and no overwrite/missing-file recreation. The actual CLI path
also verifies newly fitted synthetic predictor/seed/HTTP recovery parity.
Ruff and configured mypy (**82 source files**) passed. This is synthetic
application-level fault injection, not process-kill/power-loss or real-store
backup/restore/rollback evidence.

Production gates remain: schema migration/downgrade; authenticated operators,
protected paths and trusted clocks; actionable coverage/freshness/incidents;
realistic load and crash/durability/rollback exercises; complete runtime/model
loader/release packaging and supervised recovery installation. Research-only
guards stay intact. No real-data seed/experiment, real backup/restore, service
installation/start, deployment, dependency install, commit or push occurred.

### Non-destructive schema lifecycle admission — 9 December 2026

José approved compatibility/migration admission, fresh-location-only upgrades
and rejection of automatic/destructive downgrades. Existing physical schemas
remain **monitoring v4 and event-history v1**: inspection of committed/current
definitions showed no concrete need for a new schema. No hypothetical upgrade
transform, header bump, destructive reinitialization or data-losing downgrade
was added.

[Monitoring storage](../../laia_flights/monitoring/store.py) now checks required
base tables/columns and complete optional outbox/remediation/producer metadata.
Existing-only connections recheck admission, not just constructors. An
incomplete outbox is rejected, not silently repaired or assigned a new producer.
[History storage](../../laia_flights/features/history_events.py) checks version,
required tables/columns and namespace at admission, inside event-write
transactions, and inside point-in-time feature snapshots. Serving readiness/
release checks and archive verification reuse these validators. Views cannot
masquerade as required tables. Checks cover required structure, not exhaustive
DDL equivalence, all constraint definitions or arbitrary data semantics;
SQLite integrity/foreign-key and release/cross-store checks remain separate.
No automatic in-place schema operation is introduced.

`SchemaCompatibilityError` distinguishes an unavailable/incompatible store
from invalid input. Ingestion retains valid callbacks pending and preserves
their original availability time; schema failures cannot become permanent
`conflicting_history_event` labels. Polling retries/logs these failures.
Central `/ingest` returns logged **503 `monitoring_unavailable`**, not a
misleading invalid-delivery 400 or acknowledgement. Existing healthy models/
monitoring/history behavior remains covered by regression tests.

The existing [operator CLI](../../scripts/monitoring/history_replay.py) adds
read-only admission:

```bash
python -m scripts.monitoring.history_replay schema-plan \
  --backup PINNED_BACKUP.zip --backup-sha256 TRUSTED_ARCHIVE_SHA \
  --destination NEW_RECOVERY_DIRECTORY \
  --monitor-schema 4 --history-schema 1
```

Template only; no actual operational command was run. The defaults come
from the runtime schema constants. Admission verifies the pinned archive
using private temporary copies, requires an absent destination with an
existing non-symlink parent, and creates no destination or active-store
changes. Its JSON explicitly reports:

- `status: "compatible_no_migration"`, `migration_required: false`;
- actual admitted source/current target schemas and model binding;
- `store_writes_performed: false`, `activation_permitted: false`;
- `rollback_requires_post_backup_receipt_reconciliation: true`.

Older/unknown source schemas are unsupported by current archive admission.
Lower target versions are rejected as destructive downgrade; higher targets
are rejected because **no migration implementation exists**. A copy/restore
is never labelled a migration. Any future concrete transformation needs
explicit source/target support, new-location output, preserved receipts/
audits/bindings, focused migration/rollback tests and separate approval for
real execution. This command is not an implemented migration engine.

**Rollback boundary:** schema compatibility is not rollback approval or a
proof that an old snapshot contains all current receipts. `schema-plan`
does not inspect active databases or reconcile post-backup arrivals. Code
rollback must first be compatible with the retained current stores; restoring
an older backup must not activate it until post-backup receipt/audit recovery
has been separately planned, authorized and verified. Neither planning nor
restore switches services or discards current data.

Verification: **405 monitoring/serving/history/paired tests passed** after
the main change, including actual newly fitted synthetic model/seed/HTTP/
archive/`schema-plan` CLI integration. A final **25-case monitoring integration
run** passed after the central 503 distinction; it overlaps that regression
and is not an additional 25 unique cases. Ruff and mypy (**82 source files**)
passed after the final source edit. New cases cover live-handle schema/
namespace drift, missing columns/tables/views, partial outboxes, unchanged
database bytes after rejection, pending callback recovery at original receipt
time, retry polling, no invented migration, checksum/fresh-destination
admission and preservation of labels received after a backup.

All evidence is synthetic/local. Real schema transformation/downgrade,
post-backup reconciliation, process/power-loss and capacity/rollback evidence
remain unimplemented/unverified as applicable. Authenticated operators,
protected paths/trusted clocks, actionable incident/coverage/freshness metrics,
full runtime/model-loader/release packaging and supervised recovery
installation remain gates. Research-only release guards remain. No actual
store migration, service operation, experiment, deployment, dependency
install, commit or push occurred.

### Loopback-only historical research runtime — 9 December 2026

José approved a separate, explicitly acknowledged loopback-only research
entrypoint, not a production release or service operation. Added
[history_serve.py](../../scripts/monitoring/history_serve.py), reusing the
existing operator release preflight. The ordinary
[flight entrypoint](../../flight_app.py), frozen/VM/Delivery rejection guards
and model selection policy remain unchanged.

Admission requires the reviewed full research bundle and a **separately
trusted manifest SHA-256**, requested model family, expected live/sandbox
seed hashes, pinned airport mapping/source, and already initialized distinct
monitor/history stores. The selected seed/predictor/effective configuration
come from the verified release; the CLI cannot substitute a different model
path or override transforms. Existing complete model, manifest, history
options/source/timezone and activated-store bindings are checked before
deserialization. Missing or incompatible files/outbox fail; no database,
seed, journal-mode conversion, migration or outbox backfill is performed.

Only the selected hash-addressed blob is streamed into a private
`SpooledTemporaryFile`, using an 8 MiB spooling threshold and bounded read
chunks. Larger snapshots spill to an OS-private temporary file; this is
**not** an 8 MiB process/model memory limit. SHA-256 is checked on the actual
copied bytes. Manifest/store readiness is rechecked, then joblib receives
that verified stream, **not the original mutable path**. The private copy
is closed after loading; loaded configuration must match the full release
configuration/digest and the existing API fingerprint guard. This closes
the checksum-then-reopen source race. It does not sandbox pickle execution:
only use your own trusted reviewed artifacts/pins, never an arbitrary bundle
whose hash was merely calculated from untrusted input.

The app wires the shared `HistoryServing`, matching monitor/model hash and
`HistoryIngestor(..., initialize_outbox=False)` with transactional release
verification. Existing callers retain the ingestor's default initialization
behavior. New runtime startup never enables/bootstrap-backfills an outbox.
Callbacks use actual server receipt availability; each retains the existing
bounded best-effort replay/outbox semantics. There is **no embedded worker,
automatic replay thread, service/supervisor installation or startup drain**.
Persistent recovery still needs the separately supervised replay command.

The supplied CLI accepts only loopback **IP literals** (default `127.0.0.1`;
`::1` is also loopback), not wildcard/private/public addresses or DNS names.
It requires `--acknowledge-research-only`, disables Flask debug/reloader
and uses port 8002 by default. This is a local research development server,
not a production WSGI endpoint or supported externally bound embedding.
There is no public simulation-clock option: old historical BTS requests are
rejected even in sandbox; future valid synthetic requests are used in tests.
The existing optional protected `/metrics` read token is supported.
Prediction/label operator authentication, filesystem hardening, trusted
clocks and production admission remain separate gates.

Template only; executing it on actual stores or starting a listener needs
separate express authorization. It was not run operationally:

```bash
python -m scripts.monitoring.history_serve \
  --acknowledge-research-only \
  --bundle RESEARCH_BUNDLE --manifest-sha256 TRUSTED_MANIFEST_SHA \
  --model MODEL --features configs/flight_features.json \
  --monitor-db MONITOR.sqlite3 \
  --live-history LIVE.sqlite3 --sandbox-history SANDBOX.sqlite3 \
  --live-seed-sha256 LIVE_SEED_SHA --sandbox-seed-sha256 SANDBOX_SEED_SHA \
  --airport-timezones PINNED_AIRPORTS.csv --airport-source-sha256 AIRPORT_SHA \
  --host 127.0.0.1 --port 8002
```

Add `--monitor-read-token-file PROTECTED_TOKEN_FILE` only when protected
producer metrics are wanted. Never put the token value in arguments/logs.
This path currently requires the full research Python environment: complete
bundle validation and predictor class loading depend on training modules.
No minimal serving-image packaging, image build or production model-loader
integration is claimed.

Verification: **419 monitoring/serving/history/paired regression tests passed**,
with complete newly fitted synthetic model/seed/bundle/CLI admission, future-
flight HTTP predictor parity, live callback evolution and existing frozen/
Delivery rejection checks. Wrong seed and missing monitoring file fail
before deserialization or listener capture. The actual CLI test intercepts
Flask `run`; it opens no listener. Focused runtime tests additionally cover
manifest/blob/binding/ack/loopback/outbox/symlink failures, startup non-
initialization, config mismatch, old-flight rejection, namespace isolation
and protected metrics. The final **13-case runtime follow-up** passed,
including both memory-backed and >8 MiB disk-spooled source-replacement
cases; it overlaps the broader regression. Ruff and configured mypy
(**83 source files**) passed; only test coverage changed after that full run.

Remaining: trusted production loader/minimal release packaging and supervised
worker installation; authenticated/protected operations and clocks;
post-backup receipt recovery/reconciliation and concrete migrations when
needed; actionable incidents/coverage/freshness; realistic resource/load/
crash/power-loss/rollback evidence; separately authorized real-data paired
study and release review. Production guards remain. No operational service
installation/start, existing non-synthetic predictor load, real-data seed/
experiment, deployment, dependency install, commit or push occurred.

### Uninstalled research supervisor templates — 9 December 2026

José approved **local research-only systemd templates**, not installation,
activation, production admission or real-store operations. Added the
[API unit](../../configs/monitoring/systemd/laia-history-research-api.service),
[replay unit](../../configs/monitoring/systemd/laia-history-research-replay.service),
[shared argument example](../../configs/monitoring/history-research.args.example.json)
and [supervisor entrypoint](../../scripts/monitoring/history_service.py).
The standalone research CLI and operator CLI retain their behavior. Shared
admission and signal lifecycle reuse the existing implementations rather than
introducing a second release validator or replay engine.

The shared configuration is a **JSON array of CLI argument strings**, not a
shell script or environment file. There is no shell/environment expansion.
Both units use `/etc/laia-history-research/runtime.args.json`. It must be an
absolute, existing non-symlink regular file owned by root or the running user,
with mode 0400/0440/0600/0640; a root-owned 0640 file readable by the dedicated
service group is the intended installed layout. Every path argument must be
absolute, including the explicitly supplied `--features` override. The example
uses deliberately invalid placeholder pins/model: replace them only with
independently reviewed trusted release values, never values inferred from an
untrusted download. `--help` inside configuration is an error, not a successful
admission bypass. Optional metrics-token **file paths**, never secret values,
can be added using the existing `--monitor-read-token-file` argument.

`check` verifies explicit acknowledgement, loopback literal/port, manifest pin,
full bundle/model/seed/timezone/configuration binding, existing store schemas
and already-enabled outbox. It rechecks the manifest after admission. It
reports `compatible_research_state`/`production_admitted=false`, without model
deserialization, listener, worker, outbox enable/backfill or logical store
writes. This is admission, **not an HTTP readiness, model-memory, metrics-token,
coverage/freshness, trusted-clock or full operational-integrity test**. SQLite
may still perform ordinary read-connection locking/sidecar bookkeeping.
Successful preflight is not a reservation: the process repeats admission on
start; the API additionally retains verified private-copy deserialization and
per-request compatibility checks.

Template only; no command below was run on operational stores:

```bash
python -m scripts.monitoring.history_service check \
  --config /etc/laia-history-research/runtime.args.json
```

The same entrypoint's `serve` and `replay` operations are invoked by the units.
`serve` runs only the acknowledged loopback Flask research development server,
with debug/reloader disabled and no worker. `replay` never loads a predictor
or initializes the outbox; it uses the existing fair fixed-high-water sweeps
with defaults of 100 rows/batch, at most 10 batches/tick and a 5-second wait.
Pending events retain **original receipt availability**, not worker restart
time. Schema/storage outages remain retryable and logged; blocked outcomes
remain operator-visible rather than silently discarded.

Unit layout and policy:

- Dedicated `laia-history-research` user/group; code/full research environment
  under `/opt/laia-history-research`, runtime arguments under `/etc/`, and
  all three already initialized writable databases under
  `/var/lib/laia-history-research`. Units do **not** create/bootstrap these
  stores, accounts, directories, virtual environments or seeds.
- Read-only system, protected home/kernel/control groups, no new privileges,
  private devices/temp, umask 0077 and a single explicit writable state
  directory. Replay permits Unix-domain sockets only; API also permits
  IPv4/IPv6, with application-enforced loopback binding. These are templates,
  not proof that a particular host/kernel enforces every sandbox directive.
- Independent processes: neither unit starts the other, embeds replay in
  the API nor supplies a false readiness dependency. `Type=simple` means
  systemd's active state alone does **not** establish HTTP readiness.
- `Restart=on-failure`, 5-second delay, at most three starts/60 seconds,
  120-second startup budget and 30-second stop budget. SIGINT/SIGTERM requests
  replay stop; an in-progress bounded tick completes before the next poll.
  Prior signal handlers are restored when the runner exits. Systemd kills
  the control group after the stop budget; these are configured budgets, not
  measured worst-case I/O bounds or a claim that the API gracefully drains
  in-flight requests. Durable/idempotent receipt recovery remains essential.
- Journal output retains explicit startup/retry/blocked errors. Process
  restart policy does not supply queue/heartbeat/freshness incident monitoring.

Before any separately authorized commissioning: protect parent directories,
code/release/pins and token files from untrusted writes; provision the dedicated
account/state permissions and full compatible research dependencies; initialize
and verify the correct stores through the separately approved seed/outbox
workflow; verify host clock, all paths and resource capacity; review rendered
units and config; test readiness, failure/restart/shutdown, request retries and
recovery under realistic load. Loopback is **not authentication** on a shared
host. No installation/enable/start/daemon-reload, image build or VM operation
is implied or was performed.

Verification is synthetic: shared checks leave quiescent database bytes
unchanged and forbid joblib/listener/worker/bootstrap; actual pending labels
recover with original availability and sandbox isolation; simulated installed
SIGINT/SIGTERM handlers terminate the bounded worker and are restored.
The complete newly fitted synthetic model/seed/bundle goes through shared
configuration check and captured API startup/HTTP parity. Unit syntax is
verified offline using temporary copies with only the uninstalled interpreter
path replaced by the validation interpreter; no unit is loaded by a service
manager. This does **not** verify the intended host layout or a real systemd
restart/stop. Production packaging, WSGI/loader admission, authenticated
operations, post-backup receipt reconciliation, migrations, incident metrics,
load/crash/power-loss/rollback evidence and authorized real-data evaluation
remain separate gates. Frozen/Delivery rejection remains unchanged.

Final targeted runtime/ingestion/paired integration selection: **49 passed**;
changed-file Ruff and configured mypy (**84 source files**) passed after
the final source change. No further source changes followed these checks.

### Pinned post-backup receipt reconciliation — 9 December 2026

José approved a surviving-ledger recovery policy, implemented in
[history_reconciliation.py](../../laia_flights/monitoring/history_reconciliation.py)
and the existing [operator CLI](../../scripts/monitoring/history_replay.py).
This is **local tooling**, not an operational snapshot/restore, cutover or
production-admission authorization.

`capture-receipts` uses SQLite online backup to snapshot the surviving monitor,
including committed WAL data, without requiring the history databases to be
healthy. The private snapshot is sealed into standalone DELETE journal mode,
checked for schema/integrity/foreign keys/outbox/audits, then published without
overwrite at mode 0600. It reports its SHA-256, producer, outbox high-water,
state counts and completion time. Its positive copy budget defaults to five
seconds (maximum 300), cooperative rather than hard-real-time; it does not
bound subsequent integrity validation, hashing or all filesystem I/O.

`reconcile-receipts` requires **both** trusted archive and receipt-snapshot
SHA-256 pins, pinned timezone mapping/source and a fresh destination. The
receipt file is streamed into private storage and the copied bytes are checked;
subsequent replay/comparisons use that copy, not a mutable caller path or its
WAL sidecars. It must itself be a valid standalone DELETE database. The source
monitor is authoritative **as captured**, including retained predictions,
labels, cursors and audits; pruned monitoring records are not resurrected from
the old backup. Durable outbox rows/audits already in the backup must survive.

Admission rejects a different producer, missing/modified overlapping immutable
receipts or audits, changed known receipt times/frozen schedules, terminal-state
regressions and incompatible model/seed/timezone/configuration/schema. The
existing explicit pre-activation receipt-time completion transition remains
allowed; unknown original availability is never invented.

In private staging, use the old verified histories plus a copy of the newer
complete monitoring ledger. Requeue source-applied effects absent from the old
histories; retain existing applied effects and blocked originals. Restore
**previously accepted truth first**, ordered by original receipt availability,
then replay original pending events. This handles concurrent/out-of-insertion-
order receipts without letting a conflicting provisional label displace an
accepted outcome. Reuse shared ingestor/strict cutoff/self-exclusion/isolation
and transactional release checks; neither model weights nor receipt availability
are changed. No predictor is deserialized.

Replay budget defaults to **10,000 events**, explicitly configurable up to
100,000. Exceeding it refuses publication rather than silently truncating;
it bounds replay rows, not snapshot/validation cost. Storage retry or inability
to reconstruct a previously applied effect also refuses publication. Existing
pending conflicts may become blocked under normal ingestion rules; report new
blocked/applied/retry counts and final totals explicitly. These are retained
incidents, not successful historical feature contributions.

After cross-store checksum/integrity/release/applied-receipt/audit validation,
publish only into a fresh 0700 directory, database files 0600, and a fully
written **`reconciliation.json` last**. It records both source pins, source
high-water/counts, replay/final counts and new combined manifest/checksums.
There is deliberately no misleading old `restore.json`. Interrupted
publication may leave an incomplete directory; never activate/reuse/overwrite
it automatically.

Templates only; none were run on operational stores:

```bash
python -m scripts.monitoring.history_replay capture-receipts \
  --monitor-db SURVIVING_MONITOR.sqlite3 --output RECEIPTS.sqlite3
python -m scripts.monitoring.history_replay reconcile-receipts \
  --backup OLD_BACKUP.zip --backup-sha256 TRUSTED_BACKUP_SHA \
  --receipts RECEIPTS.sqlite3 --receipts-sha256 TRUSTED_RECEIPTS_SHA \
  --airport-timezones PINNED_AIRPORTS.csv --airport-source-sha256 AIRPORT_SHA \
  --output FRESH_RECONCILED_DIRECTORY --max-events 10000
```

Both operations report **`activation_permitted=false`**. Snapshot capture
reports `post_snapshot_receipts_included=false`; reconciliation reports
`post_snapshot_receipts_reconciled=false`. A high-water describes only that
snapshot; it does not prove that no later receipts exist. Separately authorize
producer/worker quiescence, a final consistent capture, final gap/receipt
verification and any cutover. If the surviving ledger is unavailable or
incomplete, this tool cannot recover unknown/lost external receipts; never
claim a zero-loss recovery from the old backup alone. Authentication, protected
paths and trusted clocks remain commissioning requirements, not established
by SHA pins or asserted actor names.

Verification: **35 targeted backup/reconciliation/actual synthetic paired
integration tests passed**; changed-file Ruff and mypy (**85 source files**)
passed. Includes accepted-first/availability ordering, original cutoff ties,
pending/blocked/audit preservation, post-snapshot exclusion, corruption and
lineage/budget/timezone refusals, storage/conflicting accepted truth, WAL
capture and full generated model/seed/HTTP/CLI history parity. Source inputs
remain unchanged in quiescent tests. Shared original backup/restore/schema
tests still pass. No real-data capture/recovery, operational service action,
dependency change, image build, external/VM write, commit or push occurred.
Production/frozen/Delivery guards remain.

An additional test-only source-replacement regression (1 case) passed
afterward: changing the caller's receipt snapshot after private verification
does not alter recovered effects or the recorded trusted pin. No application
source changed after the 35-case/static verification; focused test Ruff passed.

### Production integration checklist

Earlier unchecked prototype items below remain production acceptance gates;
the dated implementation sections above distinguish implemented local
primitives from unverified operational behavior.

1. **Writable, versioned history store**
   - [x] Reconstruct a model-bound simulation seed and activate it into a
     fresh live/sandbox store using the approved activation-time policy,
     preserving original simulated timestamps separately.
   - [ ] Extend or replace the read-only
     [prototype](../../laia_flights/training/history_store.py) with a durable
     event store retaining complete flight identity, route/local scheduled
     context, outcome class, availability time and provenance.
   - [ ] Implement transactional writes, duplicate and conflict detection,
     point-in-time queries, replay and crash recovery. Separate simulated
     development history from real receipts and isolate live/sandbox data.
   - [ ] Decide storage technology, schema/migration and recovery design
     before production integration. Retain the immutable offline snapshot
     where useful for reproducible training.

2. **Shared point-in-time feature calculation**
   - [ ] Use a common implementation for offline training and serving,
     building on [historical rates](../../laia_flights/features/historical_rates.py).
     For every target and cutoff, admit labels strictly before that cutoff,
     exclude the target's own outcome, and return identical route and
     route/coarse-time probabilities, counts and unavailable flags.
   - [ ] Preserve the declared smoothing, support thresholds and fallback
     hierarchy, with explicit cold-start encoding. Record feature definitions,
     cutoff, availability policy and timezone mapping/version.

3. **Ground-truth ingestion through `/labels`**
   - [ ] Connect the [callback](../../laia_flights/serving/api.py) and
     monitoring ledger to the writable store using actual receipt time.
     Resolve each request/row position to a reliable physical flight identity.
   - [ ] Ensure retries have exactly-once *effects* and handle missing
     identities, unmatched labels, duplicate and conflicting outcomes,
     late/out-of-order receipts and recovery explicitly. If the monitoring
     ledger and history store use separate transactions, use a durable outbox
     and replay rather than assuming an atomic cross-database write.
   - [ ] Keep live and sandbox updates separate; resolve the population
     mismatch between natural all-flight training history and callbacks that
     may cover only predicted flights. Decide how such gaps are reported.
   - [x] Implement the opt-in bounded replay worker, fair restart sweeps and
     immutable audited retry receipts at the approved remediation-time cutoff.
   - [ ] Install and verify supervised production recovery, protected operator
     access, schema upgrade/downgrade, actionable incidents and capacity.

4. **Prediction serving through `/classify`**
   - [x] Implement the opt-in local serving primitive: resolve target context
     and the approved receipt cutoff, obtain internal point-in-time inputs,
     preserve ordered predictions and expose explicit input/storage failures.
   - [ ] Complete production integration of target context/cutoff and obtain
     history features from the shared implementation, attach them internally,
     and pass them to the frozen predictor without changing the external
     batch contract or row ordering.
   - [ ] Decide explicit behavior for requests without a flight number,
     unresolved timing, unavailable/stale store data and unknown routes.
     Preserve the trained cold-start/fallback behavior; do not guess an
     identity or silently substitute a success-shaped result for a failure.
   - [ ] Bind the model, feature configuration and store/snapshot identity in
     the deployable release contract and verified artifact loader. Local
     opt-in compatibility/readiness checks are implemented as described above.

5. **Search, training and validation integration**
   - [x] Pass the verified durable store through
     [run_experiments.py](../../scripts/training/run_experiments.py) and
     finalist export into sampling. Include source, store content, feature
     definition, timezone and cutoff identities in run/cache/resume keys.
   - [x] Generate rolling point-in-time features for chronological 2022
     holdouts and January–September 2023 validation after model selection,
     simulating ground-truth receipt at actual arrival. Preserve strict
     cutoff ties, self-exclusion and training-only balancing/weighting.
   - [x] Prepare fixed paired presets matching the released mixed-feature
     LightGBM recipe, with bounded workloads and rolling enhanced holdouts.
     Verify their complete effective recipe/configuration and allowed arm
     differences without launching a real-data experiment.
   - [ ] Verify paired baseline/enhanced flight identities, folds, seeds,
     weights and validation rows; compare against the released mixed-feature
     LightGBM, not the categorical follow-up. Keep Q4 out of local tuning and
     treat reused 2023 results as iterative validation, not an independent
     final test.
   - [x] Replace the blanket research-export block in
     [local_finalists.py](../../scripts/training/local_finalists.py) with
     mandatory validated-baseline, pairing, manifest and resume checks.
     Keep history-aware VM publication blocked until production seeding
     and serving are implemented. Synthetic verification does not complete
     the real-data/mixed-feature comparison item above.

6. **Safeguards and implementation tests**
   - [ ] Implement schema migration, backup/restore, health/readiness and
     explicit storage failure handling; measure realistic resource use and
     lookup latency before selecting deployment placement.
   - [ ] Test cutoff ties, early and late arrivals, self-exclusion, empty and
     fallback groups, timezone/DST boundaries and parity with the trusted
     reference. Test duplicate/conflicting callbacks, missing identities,
     crashes/replay, concurrent reads/writes, live/sandbox isolation,
     training/serving feature parity and unchanged public batch behavior.
   - [ ] Verify backup restoration, restart, model/store compatibility and
     rollback before a separately authorized deployment.

The order does not itself authorize a specific experiment, VM access, store
installation, publication or deployment. Q4 stays outside local tuning; it
has already been used by Delivery. Previously reused 2023 data is iterative
validation, not an independent test; agree a genuinely independent final
evaluation population.

| Milestone | Work and acceptance evidence | Authorization |
| --- | --- | --- |
| 0. Approve assumptions | Data source availability, label delays, request cutoff, 2022 warm-up, metric/trade-off, compute budget and selected comparison | Team decision; no code or run implied |
| 1. Safe reference | Shared time-safe aggregation/snapshot contract, versioning, synthetic leakage and parity tests; preserve previous data/models | Separate implementation request |
| 2. Phase A | Paired route/coarse-time 2022 experiment; report support, gaps, full metrics/cost and retained baseline | Separate run approval |
| 3. Phase B | Bounded incremental weekday/month/time groups and 2023 validation after freeze | Separate run approval |
| 4. Store evaluation | Isolated Feast or alternative proof of concept, tested PIT behavior and reference parity; no shared services | Separate install/implementation approval |
| 5. VM capacity | Read-only audit and bounded prototype benchmark; owner-approved limits and placement | Separate VM-access approval |
| 6. Release integration | Reviewed snapshot/model binding, bundle admission and Delivery/Staging/production parity, monitoring, restore and rollback; independent evaluation plan | Separate code, infrastructure, publication and deployment approvals |

Suggested implementation touchpoints, subject to design review: shared feature
and input contract under `laia_flights/features/` and
`configs/flight_features*.json`; per-fold sampling and run identities under
`laia_flights/training/`; frozen bundle admission and tracking under
`scripts/training/` and `scripts/tracking/`; serving and release manifests
under `laia_flights/serving/` and `scripts/deployment/`. Extend the actual
workflow copy/build context and image acceptance tests when a snapshot is
required; the current Delivery workspace and frozen-bundle path do not
automatically contain a new feature store or snapshot.

Explicitly test failure policy against the existing API contract: unknown
entities use a trained, recorded fallback; corrupt/missing/incompatible
required state is surfaced and must not silently produce a plausible model
answer. Review readiness, batch limits, monitoring, backwards compatibility
and rollback as one change. Do not change deployed models, response schema,
production infrastructure or store credentials as a side effect of planning.

## 9. Decisions still needed

1. How will real callback delays be compared with the selected immediate
   arrival simulation, and how will delay sensitivity be stress-tested?
2. What is the actual prediction moment, timezone/DST policy and behavior for
   historical or post-departure requests? Can an evaluator supply the needed
   scheduled route/date/time fields reliably?
3. How will the unavailable state be encoded for each model, and which
   temporal support threshold and smoothing values are acceptable?
4. What primary metric, severe-alert trade-off, compute budget and minimum
   coverage/headroom thresholds should be agreed before experiments?
5. Which store implementation should satisfy the requested production feature
   store, and who owns its backups and production incident response?
6. How will a new untouched final evaluation population be obtained after
   repeated 2023 model selection and the existing Q4 Delivery evaluation?
