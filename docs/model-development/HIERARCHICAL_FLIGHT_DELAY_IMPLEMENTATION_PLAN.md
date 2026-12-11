# Implementation plan: point-in-time flight state and hierarchical delay prediction

Requested by José Nuno Monsanto on 10 December 2026. **Status: reduced-input
offline research path implemented; full architecture and release remain
incomplete.** José subsequently authorized implementation and
synthetic/reduced-input research; this document does not itself authorize
real-data experiments, external access, publication, Git operations or
deployment. Claimed superiority over a flat model is a hypothesis.

## 1. Objective and non-negotiable contract

Predict arrival-delay severity for an eligible flight before its scheduled
departure, using only information available at the actual prediction cutoff
`T`. Preserve the assignment's exclusive classes:

| Class | Actual arrival delay |
|---|---|
| `on_time` | less than 15 minutes |
| `moderate_delay` | at least 15 and less than 60 minutes |
| `severe_delay` | at least 60 minutes |

Use the signed delay without rounding before classification. Cancelled,
diverted or otherwise ineligible outcomes retain explicit exclusion counts
under the agreed dataset contract. The proposal's `>15`, `16–60` and `>60`
wording is **not** a change to these boundaries.

The full target architecture has four cooperating layers:

1. A versioned, offline historical-prior engine.
2. A point-in-time operational-state tracker.
3. A feature-store/alignment layer shared by replay and inference.
4. A two-stage probabilistic GBDT, followed by calibration and a decision rule.

It includes **all four requested feature pillars**, not merely the
previously discussed one or two additional probability columns. The three
prior groups alone can produce six probability columns; aircraft, traffic,
volatility, weather and calendar add more. Freeze an explicit feature catalog
and report both logical features and actual encoded model dimensions before
training. Avoid hidden feature expansion and obtain approval for the final
inventory. Keep the existing ordinary predictor and public batch behavior
available; the new architecture is an **alternative**, not an automatic
replacement.

### Alternative-pipeline compatibility

The existing schedule-only pipeline and the current opt-in history-aware
research pipeline must remain separately selectable. Implement the proposed
hierarchical pipeline behind its own explicit configuration and separately
versioned model/feature artifacts; do not silently change existing defaults,
configuration semantics, saved artifacts, APIs or monitoring behavior.
Shared components may be reused only with regression tests that protect
their established contracts. Bind each run to its own data, features, model,
calibration and decision identities so caches, checkpoints or live state
cannot be mixed across alternatives.

Selection should be explicit at training and at service initialization;
separate serving instances may be used for a side-by-side comparison. Do
not imply that the current service supports per-request model switching.
Keep old bundles runnable in their compatible environment and verify the
original training/serving paths and history research path after any shared
change. Deployment of any alternative, changing a default, and retirement of
an earlier path each require a separately reviewed decision and the
appropriate express authorization.

## 2. Decisions and prerequisites before implementation

Decisions below retain their original scope; the confirmed research choices
following José's clarification are recorded after the list.

1. **Prediction horizon and clock:** agree whether `T` is server receipt,
   a fixed lead time such as two hours, or a supported set of lead times.
   Define batch semantics, minimum lead time, late-request rejection and
   trusted-clock handling. The two-hour example is not an approved default.
2. **Data availability and access:** identify historical *as-of* sources for
   schedules, aircraft assignments and status estimates, departure events,
   airport state and issued weather forecasts, plus corresponding live
   feeds, licences, retention and authorization. BTS final monthly files
   alone do not prove what was known at `T`.
3. **Outcome versus live-observation policy:** retain the existing rule that
   a flight's arrival-delay label enters history only after it arrives and
   the label is available. The requested recent *departure* delay is a
   different real-time observation; agree whether a timestamped departure
   may contribute before that flight arrives, or only after arrival. Do not
   silently relax the historical-label rule.
4. **Feature definitions:** agree precise 30-day and 14-day window anchors,
   minimum support, smoothing/backoff, missing-value policy, traffic-window
   reference times, turnaround source and volatility statistic. Proposed
   examples below are not evidence of an approved operational definition.
5. **Acceptance and cost:** agree minimum severe precision/recall, alert
   capacity, macro-F1 and probability-quality goals, subgroup support floors,
   latency/resource limits, and an operational cost matrix if cost-based
   decisions are desired. Do not invent numerical benefit or speed targets.
6. **Final evaluation:** preserve the existing Q4 VM-only boundary and obtain
   separate authorization before any Q4 operation. The repeatedly inspected
   2023 validation set and earlier Q4 analysis are not pristine independent
   evidence; identify an appropriate later untouched test when available.

If a required source is missing or cannot establish its historical availability,
mark that pillar **blocked**. Synthetic checks or an explicitly labelled
reduced-input research baseline may proceed under José's subsequent explicit
authorization; they do not establish that the full proposed system works.

### Confirmed reduced-input research decisions

- Predict two hours before scheduled departure. A prior departure observation
  may be used before arrival when it was already observed and received; an
  arrival-delay label remains unavailable until arrival and receipt.
- Use the local BTS data as a **simulation**, not proof of actual historical
  schedule publication or event receipt. Aircraft-chain features are excluded
  until an as-of assignment is verified. Historical forecast weather and live
  queue data are unavailable.
- Retain the existing schedule inputs and add 16 approved logical values:
  moderate/severe probabilities for route, carrier+origin and origin+departure
  hour; the 30-day origin/hour severe rate; the 14-day volatility statistic;
  four scheduled airport counts; recent origin departure-delay mean; departure
  sine/cosine; and holiday proximity. Actual encoded dimensions may differ.
- Use trailing 30-day priors, additive smoothing strength 10 against global
  30-day class proportions, and an explicit missing state with no global
  history. Define volatility as the standard deviation of daily mean arrival
  delays over the preceding 14 days; it is missing with fewer than two
  nonempty days. Only previously arrived and available outcomes contribute.

### Implemented reduced-input offline research path

The separate [research entrypoint](../../scripts/training/run_hierarchical_research.py)
connects [BTS simulation](../../laia_flights/data/hierarchical_replay.py),
[point-in-time priors](../../laia_flights/features/hierarchical_priors.py),
[schedule/departure context](../../laia_flights/features/hierarchical_context.py)
and [paired training](../../laia_flights/training/hierarchical_research.py).
It is **not** wired into ordinary training, `/classify`, monitoring, DVC,
MLflow, Delivery or deployment. Synthetic end-to-end tests exercise both
models; there is no real-data benchmark or release approval.

- Priors use arrival-time windows with inclusive lower boundaries and strictly
  earlier receipt; volatility uses origin-local arrival dates and population
  standard deviation of daily means. Target outcomes are excluded.
- The four traffic counts use half-open ±1-hour windows, centered on the
  target's origin departure or destination arrival. Counts include the target
  schedule when applicable. Departure-delay mean uses the preceding two hours,
  excludes the target and requires an earlier receipt. Calendar proximity is
  absolute days to the nearest actual US federal holiday date, without
  substituting observed weekdays.
- The caller supplies the synthetic final-schedule publication instant. **The
  final BTS schedule may contain later revisions**; this optimistic simulation
  is not proof of leakage-free historical schedule availability. BTS event
  receipt is simulated at event time. Timezone mapping bytes are pinned, but
  system timezone-rule identity is explicitly marked unverified.
- The paired models use natural unweighted training and no numeric scaling,
  preserving later nonmissing values when a training feature is entirely
  absent. Both use the same features and chronological partitions; the
  cascade uses binary LightGBM followed by conditional binary CatBoost. A
  multiclass logistic calibrator is fitted to combined log probabilities on
  a separate period. A later period chooses moderate/severe multipliers from
  `{0.5, 1, 2}` for macro-F1, preferring weights closest to one on ties.
  Evaluation remains separate and uses natural prevalence.
- The entrypoint requires explicit local data, feature configuration,
  timezone file and SHA-256, development bounds, synthetic schedule
  publication, four chronological UTC cutoffs, a source-row budget and a new
  output directory. Optional target identities restrict model examples while
  all supplied rows still form the simulated context. Pass a feature
  configuration matching the desired baseline recipe; the CLI does not
  silently select a previous winner.
- Research output includes both serialized predictors and a report with
  source-row, timezone-mapping, feature-configuration, source-tree, entrypoint,
  partition and artifact hashes; class metrics, false alerts, log loss and
  Brier score; feature names and encoded dimensions. It is explicitly not
  DVC-verified or release-permitted. Trusted local artifacts only: do not
  deserialize an untrusted joblib file. An interrupted write may leave an
  incomplete new output directory, which the entrypoint will not overwrite.
- The source-row limit is not a memory guarantee: replay holds schedules and
  events in memory and has not been measured at full BTS scale. No resumability,
  full fitted-bundle compatibility, uncertainty study or live-feed safety is
  established by this prototype.

The separate [disk-indexed replay](../../laia_flights/data/hierarchical_disk_replay.py)
and [full-run entrypoint](../../scripts/training/run_hierarchical_full_research.py)
support the approved larger research comparison. The index retains source
events on disk and selects each bounded batch's context by event timestamps,
including late arrivals from older flight dates. An event-time equivalence
check matched all 9,000 targets of the real-BTS pilot; focused synthetic tests
also cover late arrivals and conflicting target schedules. The 2022–2023
full-scale run and its memory/runtime behavior must be verified separately.
Index construction is not resumable. A completed index from a failed run may
be reused read-only by the [recovery entrypoint](../../scripts/training/resume_hierarchical_full_research.py)
only after source/evidence checks and exact reconstruction of every recorded
partition hash; incomplete output must not be treated as a result. Temporal
holdback reserves late 2022 for calibration and decision selection, so
training is not the same population as the earlier full-2022 baseline.

## 3. Shared point-in-time data contract

For each target retain a stable identity, scheduled local and UTC instants,
prediction cutoff, source/version and the snapshot of facts actually known at
`T`. Resolve airport timezones, day rollover and DST explicitly. Preserve
source event time, issue/publication time where applicable, ingestion/receipt
time, revisions, and provenance for each observation.

- Admit an observed event only if its relevant event happened before `T` and
  the version used was available to the system before `T`. Define strict
  equality consistently; the current research history uses **strictly before**.
- A forecast may describe a future valid time, but its issue and receipt
  must be before `T`. Revisions arriving later cannot overwrite earlier
  snapshots used for replay.
- The target's own outcome is never a predictor. Earlier arrivals may
  contribute only after actual arrival **and** label receipt. Keep the
  currently used simulated-at-arrival policy labelled as an optimistic
  retrospective simulation, not observed live availability.
- A future scheduled flight may contribute to a published traffic schedule
  if that schedule version was already available at `T`; its future actual
  departure/arrival cannot. Keep scheduled and observed values distinct.
- Define stable deduplication, corrections, delayed/out-of-order events,
  no-history versus true-zero values, source freshness and explicit
  unavailability. Unknown or invalid events must not silently become zero.

The same feature definitions and event snapshots must be replayable offline
and served online. Store immutable experiment snapshots separately from mutable
live and sandbox state; bind them to source hashes, cutoff policy, code,
timezone version and schema. Preserve time-aware label admission at each
model-fit boundary as well as each target's prediction cutoff.

## 4. Feature pillars and deliverables

### A. Aircraft chain and propagation

Using only an aircraft assignment known at `T`, calculate:

- The previous flight's **actual or as-of estimated** arrival delay; retain
  the distinction and estimate issuance time.
- Turnaround slack: target scheduled departure minus previous actual or
  as-of estimated arrival minus a documented minimum-turnaround value.
- Number of legs actually flown by that aircraft on the relevant local day
  before `T`, based on timestamped observations.

Keep the final BTS `TAIL_NUM` as audit-only until historical assignment
availability is demonstrated; an aircraft swap can otherwise leak the future.
Define unknown assignment, missing prior flight, late/cancelled/diverted
flights, timezone, day boundary, stale estimates and turnaround provenance.
No actual future arrival or retrospective reconstructed chain may masquerade
as an as-of observation.

### B. Airport and airspace load

- Count scheduled departures and arrivals at origin and destination in the
  requested ±1-hour window, from a schedule snapshot available by `T`. Specify
  whether origin counts are centered on target departure and destination
  counts on target scheduled arrival, including timezone and boundary rules.
- Compute mean observed origin departure delay during the two hours before
  `T`, using only events permitted by the decision in §2.3.
- Capture the current origin departure queue or an explicitly defined
  queue-pressure measure from timestamped operational data available at `T`.
  Agree the source, meaning, update frequency and handling of incomplete or
  stale observations; scheduled traffic counts are not a live queue.
- Specify denominators, cancellations, incomplete feeds, empty windows,
  duplicate observations and event-versus-receipt time. Coverage and data
  freshness must accompany operational readiness.

### C. Historical priors and volatility

- Produce separately named, normalized `P(moderate_delay)` and
  `P(severe_delay)` for **route**, **carrier + origin**, and **origin +
  departure hour**. `P(on_time) = 1 - P(moderate) - P(severe)`. For each
  group, specify the eligible natural population, trailing window,
  hierarchical smoothing/backoff and support threshold. Use forward-chained
  out-of-fold/as-of estimates, exclude the target itself, and never balance
  validation/history to construct a natural prior.
- Provide the requested **30-day origin + hour severe-delay rate** and
  carrier/hub performance summaries as explicitly defined prior-engine
  outputs. Decide whether each is exposed directly to the classifier or
  contributes to an already catalogued smoothed prior; record the choice and
  resulting feature count.
- Add **14-day airport delay volatility**. Define its statistic, day/window
  timezone, arrival-label availability, minimum support and missing state
  before implementation.
- Capture support, fallback level and freshness as audit/monitoring metadata.
  Add them as model columns only if included in the approved feature catalog.

### D. Weather and calendar

- Add origin/destination wind speed, visibility, precipitation and
  thunderstorm/snow indicators from archived forecasts issued and received
  by `T` and valid for the relevant airport/time. Specify unit conversion,
  valid-time interpolation, lead time, stale/missing forecast handling and
  geographic mapping. Observed future weather is prohibited.
- Include active weather alerts known by `T` for the relevant airport/time,
  retaining issue, receipt, validity, revision and expiry. Treat unavailable
  alert data as missing, not evidence that no alert was active.
- Add cyclic scheduled departure minutes, weekday and holiday proximity,
  using a versioned, reproducible US holiday calendar. Keep scheduled versus
  actual timestamps separate. Confirm the final feature list and encoding.

## 5. Two-stage model and probability contract

The primary proposed implementation is a binary **LightGBM** disruption
detector on all eligible training flights and a binary **CatBoost** severity
classifier trained on eligible *delayed* flights only. Both consume the same
approved, point-in-time feature catalog unless a reviewed ablation explicitly
changes it. A flat multiclass LightGBM with the same inputs is the required
comparator; blending, other family choices and neural models are separate
experiments, not assumed improvements.

Let `q = P(delay >= 15 | X)` and
`r = P(delay >= 60 | delay >= 15, X)`. At inference, evaluate **both**
models for every flight and return, in the existing class order:

```
P(on_time)        = 1 - q
P(moderate_delay) = q * (1 - r)
P(severe_delay)   = q * r
```

Train stage 2 conditionally using known **training** labels; never gate it at
inference using the target's unknown outcome. Reject non-finite/out-of-range
stage outputs and verify the combined distribution is finite, in `[0, 1]`
and sums to one within tolerance. Explicitly handle single-class/insufficient
delayed training sets; never fabricate a trained model. Track both model
artifacts, feature transformations, seed, parameters, weights and class order.
The low-support second stage and `P(severe) <= q` can hurt severe detection;
measure rather than assume a gain.

The current [matched history predictor](../../laia_flights/models/predictor.py)
is a **cold-start router**, not this cascade. Decide explicitly whether the
cascade itself has a tested base/history fallback or a single missing-aware
contract; do not silently remove the requirement to classify cold-start
flights. CatBoost support, runtime dependencies and frozen serialization must
be verified in the serving image before release.

## 6. Calibration, decision policy and evaluation

1. Establish chronological model-training, calibration, threshold-selection
   and evaluation periods, with natural class prevalence. Generate
   out-of-fold predictions without using a target's own label or later
   information. Where nested folds are used, fit each model before its
   calibration/threshold observations and keep their evaluation separate.
2. Compare an uncalibrated baseline with a predeclared sigmoid/Platt or
   isotonic method when support is adequate; define fallback for sparse
   calibration sets. Validate **combined multiclass** probabilities, not just
   stage-specific calibration. Class weighting can distort raw probabilities.
   If a base model is refit after calibration, verify the calibration still
   applies; do not reuse it blindly.
3. Freeze a deterministic decision policy on a separate chronological
   selection set: e.g. class multipliers with a specified tie rule for
   macro-F1, or minimum expected cost using an approved cost matrix. Return
   exactly one class as well as a calibrated probability distribution through
   the compatible interface described below. Threshold selection changes
   labels, not stored probabilities.
4. Evaluate flat and cascade on identical target identities, populations,
   feature availability, windows and seeds. Predefine folds and the sample
   and aggregate policy before inspecting results. Compare:
   base only; +priors; +airport state; +aircraft chain; +weather/calendar;
   complete-feature flat versus complete-feature cascade. Use block
   ablations, including leave-one-block-out where feasible, to expose
   interaction/order effects rather than claiming isolated causality.
5. Report per-class support, precision, recall and F1, macro-F1, confusion
   matrices, severe true/false alerts, calibration/reliability, multiclass
   log loss and Brier score, severe average precision, latency, peak memory,
   feature coverage/freshness and per-carrier/origin subgroup results with
   support. Include multiple temporal windows and uncertainty beyond seed
   variation. Fixed thresholds and predictions must not be changed after
   viewing an independent test.

## 7. Implementation sequence and acceptance gates

| Phase | Deliverable | Prerequisite / acceptance gate |
|---|---|---|
| 0 | Approved cutoff, feeds, label policy, feature inventory and evaluation/cost decisions | §2 decisions documented; no speculative source availability |
| 1 | Versioned as-of event/schedule/forecast contracts and offline replay | Ties, self-exclusion, late events, revisions, timezone/DST and snapshot reproducibility tested |
| 2 | Offline historical priors and the full four-pillar feature catalog | Every source and exclusion/fallback counted; blocked feeds explicitly identified; offline/online parity on synthetic fixtures |
| 3 | Timestamped state tracker and aligned feature store | Idempotent receipt, bounded freshness, separate live/sandbox, readiness, replay/recovery and access controls tested |
| 4 | LightGBM/CatBoost cascade and matched flat comparator | Binary class-boundary, no hard gate, probability-simplex, cold-start and unsupported-class tests; artifacts reproducible |
| 5 | Time-separated calibration, thresholds and paired ablations | Frozen protocol, natural prevalence, identical populations, uncertainty and resource evidence; independent evaluation remains untouched |
| 6 | Frozen bundle, delivery, monitoring and reviewed deployment | Full bundle/seed/feature binding, CI/runtime parity and operational gates below; separate explicit release authorization |

Each phase may be split into bounded tasks, but do not claim a later phase
complete because its interface or a synthetic test exists. Performance and
choice of model remain empirical. Preserve current dirty work and source/
runtime/population identity protections; never bypass a matched-study gate.

## 8. Pipeline, DVC, MLflow, CI, serving and monitoring

- **Training and DVC:** version immutable BTS inputs, permitted forecast and
  schedule snapshots, source manifests, cutoff policy, feature code and
  snapshots. Link hashes/versions to every paired run. Existing DVC pointers
  cover BTS inputs; there is no existing automatic training DAG. Live mutable
  state and credentials must not be copied indiscriminately into Git or DVC.
- **MLflow and bundle:** record both estimators, preprocessing, class mapping,
  calibrator, thresholds/cost policy, feature and data identities, lineage,
  metrics and coverage as one verified release. Publication requires separate
  authorization. Compare full artifact parity, not just a single model file.
- **CI:** add focused boundary, timestamp/leakage, availability/revision,
  probability, calibration, decision and missing-feed tests; synthetic
  end-to-end train/replay/serve, bundle integrity, resume and rollback checks.
  CI must not silently fetch real data. Measure actual batch memory and
  latency with a bounded authorized performance test.
- **Serving:** retain the assignment's `/classify` batch contract and ordered
  `{"classifications": [...]}` class output. The new design **must also
  expose** calibrated three-class probabilities through a separately
  versioned, reviewed batch interface without changing existing clients. For
  example, a new endpoint could return ordered `classifications` and a
  same-length `probabilities` array, with each element naming `on_time`,
  `moderate_delay` and `severe_delay`; choose and document its final name,
  schema and compatibility policy before implementation. Apply the frozen
  decision policy to the same calibrated distribution returned for that
  row, with the specified tie rule. Require finite values in `[0, 1]`, sums
  within tolerance, correct order and explicit errors for unavailable
  calibration or invalid predictions; validate batch parity and API
  compatibility. Verify measured calibration rather than assuming it.
  External exposure and deployment require separate authorization. Define
  request-time cutoff, feature access, no-history handling, atomic
  model/store/version loading and explicit storage/feed errors.
  The current historical runtime is research-only; its presence is not
  production readiness.
- **Monitoring and operations:** track delayed-label receipt, source
  freshness/coverage, missingness and fallback, stage scores, predicted class,
  calibration and subgroup drift, latency, backlog, data errors and release
  identities. Preserve idempotency, namespaces, audit, access controls,
  backup/recovery, migration and rollback; establish real capacity and
  failure evidence before deployment.

## 9. Current evidence and boundaries

The latest local three-probability history study is a different design and
does **not** validate this full architecture. Its paired five-seed mean
macro-F1 was 0.383985 baseline versus 0.386398 history; 2023 is iterative
validation. See [current project state](../memory/PROJECT_STATE.md) and
[interaction evidence](../memory/interactions/2026-12-10.md). Existing local
history storage, research runtime and matched predictor may be reusable after
review; none supplies the unverified live weather, aircraft or schedule feeds.
The research history bundle is not approved for standalone production.
