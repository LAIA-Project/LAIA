# Configurable chronological flight-model training

> Start with the [complete lifecycle, rationale, split chronology and commands](../planning/PROJECT_LIFECYCLE.md).
> Notebook default: [compact search](COMPACT_SEARCH.md), 975 base fits/five final
> seeds. The mixed and fixed-categorical temporal studies are completed;
> later operational work exists on a separate branch, not integrated here.
> DVC inputs are optional through explicit local overrides. Local exports do
> not automatically replace reviewed release configuration.


Requester: **jnmonsanto**. Stage 3 implemented locally, **8 November 2026**.
This is software behavior, not new BTS model-quality evidence or a VM rollout.
Stage6 now connects [configurable Delivery](../cicd/7_CONFIGURABLE_DELIVERY.md)
to this engine. Empty declared minima are allowed by explicit requester decision.

## Additional study step — 7 December 2026

[temporal-large.json](../../configs/training/temporal-large.json) is an opt-in
extension of compact training: four expanding 2022 windows, 48 complete
encodings/all three training policies, three encoding-diverse finalists/family,
eight-setting grids and a fixed five-seed 50k/100k/200k learning curve.
The current four-model preset compares LightGBM/CatBoost/ExtraTrees/BalancedRF:
2,364 base fits/3,738 maximum GPU/CPU attempts and 60 shared-natural-2023 evaluations.
It completed 2,352 fits, with 12 equivalent tuning tasks reused, in 1h22m20.68s.
Only the prespecified 200k size enters the 20-member main export and
four-candidate VM bundle; 40 smaller-size members remain diagnostic.
The original three-family temporal study's 2,061 fits/45 evaluations/15 members
are historical evidence, not current four-model counts.
The compact default, historical protocols and
completed results are retained. See
[rationale, sampling, evidence and commands](TEMPORAL_LARGE_SEARCH.md).

The completed study used original local files explicitly, not DVC lineage.
Omitting `--data` selects strict DVC development-input verification;
`--dvc-pull` is the explicit-only restore option. Notebook inputs have the
equivalent `LAIA_NOTEBOOK_INPUTS` override. This is input/lineage integration,
not a `dvc.yaml` training DAG. See [DVC choices](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).
The [generic guide](GENERIC_PROTOCOLS.md) covers the original fourteen registry
families plus the three new adapters and their policy/category restrictions.
The older stage descriptions below retain their historical protocol scope;
the current notebook training cells use the shared local exporter.

## Entry points and ownership

**6 December joint protocol:**
[derived-feature ablations](DERIVED_FEATURE_ABLATIONS.md) now supports fixed
subset/projection/parameter candidates through `validation.search_protocol:
"joint"`. Notebook and CLI use the local finalist exporter, with five 2022
chronological folds/five seeds and one fixed final fit per family/seed; no inner
or final parameter search. January–September 2023 is separate frozen validation;
Q4/MLflow belongs to VM Delivery. The opt-in exhaustive JSON enables this mode
with all compatible subsets and PCA/LDA alternatives, retaining budget guards.
Omitted/`nested` protocol preserves the legacy behaviors documented below.

The subsequent caching stage adds `laia_flights/cache.py` and an opt-in bounded
run-scoped context for extraction, shared base preparation, subset-specific
PCA/LDA and held-out transforms. It binds exact train rows/labels/seed/definitions
and runtime identity, isolates cached copies and preserves export/inference
independence. See the ablation guide for limits and `cache.json` counters.
Verified local joint-search resumption is implemented; bounded local workers and optional booster GPUs are now implemented.

- [`training.py`](../../laia_flights/training/__init__.py): bounded planning, nested/fixed
  evaluation, complete-seed aggregation, optional thresholds, final search/refit.
- [`research.py`](../../laia_flights/training/configuration.py): validated configuration,
  feature matrices and fold-fitted preprocessing/PCA/LDA.
- [`research_models.py`](../../laia_flights/models/registry.py): all 14 CPU
  families, including separate Gaussian LDA/Fisher and boosting label adapters.
- [`evaluation.py`](../../laia_flights/training/evaluation.py): shared whole-date folds,
  macro/delay/severity metrics and subgroup reports. Frozen production trainer
  imports these helpers without changing its recipe or selection policy.
- [`run_experiments.py`](../../scripts/training/run_experiments.py): thin CLI over the
  engine, source identity and explicit optional tracking setup.
- [`ExperimentTracking`](../../scripts/tracking/mlflow_tracking.py): MLflow adapter
  sharing the existing exact-artifact publisher. API serving does not import it.

The old research fold loop was removed. Historical configurable Delivery
invoked this engine through `scripts.training.delivery`; current VM Delivery
invokes `scripts.training.frozen_delivery` and does **no fitting**.
Stages 4–5 subsequently completed contextual moves and the
[feature-only notebook](../feature-engineering/11_FEATURE_ONLY_NOTEBOOK.md).
The current notebook's final cells call this local exporter for predictive
search/fitting/validation; its descriptive cells remain separate. Legacy fixed
tournaments and significance-based selection helpers
are retired. The frozen fit remains a local/regression reference, not Delivery policy.

## Configuration

Use [the schema](../../configs/training/schema.json) and
[the full feature/model guide](../feature-engineering/10_CONFIGURATION_DRIVEN_EXPERIMENTS.md).
Any explicit subset of the 14 registry names is valid; the
[all-model example](../../configs/training/all_models.json) enumerates every one.
[The nested-search example](../../configs/training/unified_training.json)
selects logistic, Gaussian LDA, Fisher LDA and LightGBM.

Each model has fixed `parameters`, optionally overridden by Cartesian
`search.param_grid` arrays. `search.enabled: false` requires an empty grid.
An enabled empty grid runs one fixed-setting inner trial; this permits the same
protocol for mathematically fixed classifiers without invented hyperparameters.
JSON does not instantiate arbitrary estimator objects.

Date/clock/scaler/representation lists form candidate **procedures**; all source
groups (including arrival) use the same `drop_sources` exclusion mechanism.
Different hyperparameters may win for the same procedure in different outer folds.
That is nested validation, not a global grid tuned on future outer labels.

## Historical fold-local top-k selection (retained explicit switch)

The older notebook exported a versioned `feature-selection-policy.json` with
exploratory rankings/provenance; that export has been removed. This legacy
path is not used by current compact search. Training does not consume an artifact just because it is
present: every configuration must declare `feature_selection.enabled`; with `true`
add `policy_path` and set `resources.max_feature_selection_tests`. The path must point to a valid artifact
compatible with all eight raw sources and the required classes. Missing/invalid/
incompatible artifacts fail closed. Selection cannot be combined with
`drop_sources`; it never restores an excluded field. `enabled: false` leaves
candidate generation fixed-only.

The scorer uses numeric η²H and bias-corrected Cramér’s V, averages cyclic
coordinate pairs before logical source components, ranks midpoints separately
within statistic families, and treats valid zeros as zero points. Four
configurable whole-date blocks use a common deterministic balanced subsample
size, the minimum class count across all blocks, with no minimum-support gate,
pooling, or extra BH vote. Sparse-cell diagnostics are warnings; mathematical
undefinedness is a hard scoring failure. The block mean, sample SD and
`max(0, mean - λ·SD)` stability contribute equally to total source score.

For each configured recipe an unchanged baseline and selector counterpart are
evaluated. Each inner training split recomputes source scores without seeing its
validation dates, then jointly searches top-1…top-8 sources and all model
parameters. Complete candidates rank by macro-F1, delay precision, severe
recall, fewer sources, then deterministic candidate ID. Outer and final
development selection independently recompute rankings; Q4 is inference-only.
Reports/MLflow include source score traces, feature-count curves/frequencies,
artifact checksum and provenance. Dry-run budgets include added candidates,
fits and association tests; limits are never increased automatically.

## Legacy nested chronology and seeds

The following algorithm describes `nested`, not compact's fixed 2022 windows
or temporal learning curves. Current periods are listed in the
[lifecycle split table](../planning/PROJECT_LIFECYCLE.md#4-chronology-what-is-fitted-on-which-period-and-why).

1. For each sampling seed, stream the same common eligible-input population for
   every recipe. Preserve prevalence in expectation; do not balance classes.
2. Select 2022 alone, or declared January 2022–September 2023 development data.
   Reservoir sampling is capped independently per historical train/validation
   split. Q4 outcomes are skipped before eligibility inspection; Q4 was opened
   historically, so no pristine-holdout claim is made.
3. Partition sorted whole dates into six near-equal blocks. Train on expanding
   earlier blocks, evaluate on the next whole-date block (five outer folds).
   All classes must occur on both sides. Never shuffle dates or silently replace
   insufficient chronological folds with random splits.
4. If search is enabled, divide **only that outer training partition** into
   `inner_folds + 1` whole-date blocks. For every parameter combination, independently
   fit vocabulary/scaling/projection/covariance/classifier on inner training rows,
   score later inner validation rows, and average inner macro-F1.
5. Select a fully completed inner trial by highest mean macro-F1, breaking exact
   ties by deterministic grid index (sorted parameter names, supplied value order).
   Refit it on all outer training rows; only then score the outer future block.
6. Average outer fold metrics equally within a seed, then average seed means
   equally. Sampling seeds vary; `classifier_seed` stays fixed. A seed does not
   shuffle temporal boundaries. Count form expands `base_seed ... base_seed+count-1`.

Required date counts apply inside the earliest outer training window too.
For example, three inner folds need at least four distinct dates there, with
every class in each side. A small or imbalanced sample can legitimately fail.

## Selection and quality gates

Only a procedure completing **all declared seeds and all outer folds** can rank.
There is no successful-seed-only averaging or lucky-seed selection.

Macro-F1 ranks procedures. Exact ties use delay precision, severe recall, then
the deterministic recipe name. Per-fold confusion matrices, support, probability
metrics and airline/origin subgroup reports remain visible. Sparse subgroups
below 30 observations are explicitly marked, not scored as reliable estimates.

Optional policy:

```json
"selection": {
  "metric": "macro_f1",
  "minimum": {
    "delay_precision": 0.8,
    "delay_recall": 0.1,
    "severe_precision": 0.5
  }
}
```

These values are **illustrative, not adopted project thresholds**. Set thresholds
from development evidence before a commissioned workload. Omitted selection
normalizes to macro-F1 with **no thresholds**, preserving fixed research defaults.
Each configured minimum applies to the equal-fold/equal-seed aggregate, not
every individual fold; in Q4 mode it also applies to finalist Q4 scores.
Equality passes. Ineligible procedures remain in ranking
with explicit violations. If none qualifies, no final fit/registration happens
and the CLI exits nonzero.

Delay precision collapses moderate/severe predictions into a warning; it does
not guarantee correct severity. Zero warnings yield zero delay precision/recall,
not an undefined metric fabricated as success. MDC, Mahalanobis, Fisher and
default SVM expose no probabilities; probability metrics are explicitly unavailable.

Invalid or nonconvergent grid trials remain in the saved trace with reasons and
stderr notices. They cannot win by averaging only successful inner folds.
Other fully completed grid trials may still be selected. A failed entire search
or outer fit excludes that procedure/seed; a different complete procedure may
still win. The summary/CLI retain partial-candidate failures (nonzero CLI status).
Seed SD is descriptive, not a confidence interval. Choosing among many outer
scores creates selection optimism: the winner's score is **not an unbiased,
independent final-test result**.

## Historical VM-training family finalists and one exported model

This retained `selection.q4_comparison` training mode is **not the current VM
release implementation**. Current Delivery receives reviewed frozen local
artifacts, restores Q4 and runs inference/MLflow without development fitting,
final parameter search or a new refit.

Delivery requires `selection.q4_comparison`, exports enabled and pooled
development. The current baseline declares `{"seed":42}`, with no `max_rows`:
**full eligible October–December2023** is compared. An optional positive
`max_rows` caps one shared deterministic reservoir sample; null/zero/negative
are invalid, and omission means full data.

1. Choose the best complete eligible development procedure per configured family.
   A family without a champion stops selection.
2. Resample development once with the final seed; perform each champion's fresh
   inner grid and final fit using only pre-Q4 rows.
3. Freeze all finalist model/config bytes before inspecting Q4 labels.
4. Build one shared eligible Q4 JSONL population, requiring input coverage for
   October, November and December. Record counts, cap/seed and population hash.
5. Stream inference for every finalist; rank Q4 macro-F1, then delay precision,
   severe recall and deterministic name. Apply configured minima.
6. Copy the exact winning bundle into `selected/`, without retraining or
   Q4-driven recipe/threshold/seed/hyperparameter changes. Register only it.

The selected model is fitted on the declared development sample, not Q4.
Q4 is now **selection/validation data**, superseding the earlier no-Q4-selection
policy; it is historically inspected and never an independent final test.
`test_evaluated:false` describes the absence of independent testing; explicit
`q4_selection` reports what was evaluated.

Exact streamed confusion/class/warning metrics and carrier/origin support are
saved, with log-loss for probability-capable models. AUC/AP are explicitly
unavailable in streaming mode to avoid retaining every probability row.
The temporary population JSONL is not uploaded to MLflow/Actions; metadata,
original input hashes, source code, cap/seed and finalist reports are retained.
Any Q4 read/inference/support failure blocks publication; it cannot substitute
the development winner as a success-shaped fallback.

### Development-only research export

`export_models: false` evaluates procedures only.
When true **without `q4_comparison`**:

1. Select the highest-ranked eligible aggregate procedure.
2. Resample the declared development population with `final_refit_seed` and the
   same per-split cap. This is a reproducible **sample**, not every BTS row.
3. For searched procedures, run a fresh chronological grid on this final
   development sample using fixed `classifier_seed`; do not pick hyperparameters
   by their outer or lucky-seed scores.
4. Fit the selected settings once on that final sample, with classifier randomness
   set to `final_refit_seed`. Deterministic estimators have no random-state setting.
5. Export exact pipeline, feature configuration, effective parameters, final-search
   trace, source/input hashes and predictor checksum under `selected/`.

No implicit ensemble, in-sample training score used for ranking,
or fallback to a previously fitted seed model on refit failure.
The earlier research per-seed export format is deliberately superseded; its old
artifacts are preserved rather than rewritten.

## Budgets and dry-run

`max_runs` bounds seed/procedure pairs **before grid materialization**.
Enabled searches additionally require explicit `resources.max_fits`.

For `S` seeds, `O` outer folds, `I` inner folds and per-procedure grid size `G`:

- Outer fits: `S * O * number_of_procedures`.
- Inner fits: `S * O * sum(G for searched procedures)`.
- With exports: reserve `I * max(G)` final-search fits and one final refit.
- With Q4 comparison: reserve `I * sum(max(G) per model family)` final-search
  fits and one final refit per family. No additional fit after Q4 selection.
- Count is a conservative upper bound including failed fit attempts. Early
  invalid trials can consume fewer attempts. Final search uses the winner's grid,
  not necessarily the largest grid reserved by planning.

`max_seconds` is checked **between** fits and Q4 batches/scan records and includes sampling after initial
lineage hashing; it cannot interrupt a running native fit. Optional
`estimated_seconds_per_fit` produces an explicit estimate and rejects an
estimated workload exceeding `max_seconds`. Without a supplied benchmark estimate,
`estimated_seconds` is null: no timing is invented. `max_dense_bytes` checks array/
covariance shapes, not total process/SVD peak memory. There is no VM capacity,
hard timeout or OS CPU/RAM isolation guarantee from these checks.

```bash
.laia-venv/bin/python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

Shipped search example: **20 seed/recipe runs, 100 outer + 825 inner = 925 fits**;
exports disabled, max_fits 1000. All-model fixed example: **350 runs, 1,750 outer
fits + 1 optional winner refit = 1,751 maximum**. These commands validate models,
dependencies, CPU device and names; do not open flight data or connect to MLflow.

Actual evaluation must be explicitly commissioned, especially on the VM:

```bash
.laia-venv/bin/python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json \
  --data /absolute/path/to/development.csv --output artifacts/new-run
```

Existing output directories are rejected. Results include experiment lineage,
`seed-*/candidate-*/report.json`, `summary.json`, `ranking.csv`, and (when enabled)
`selected/{predictor.joblib,feature_config.json,report.json}`.
Resource aborts persist non-success status and raise; tracker operations are marked
pending until completed, so an outage cannot leave a success claim or local fallback.

## Explicit MLflow opt-in

Enable exports and supply configured authenticated endpoint variables using
the existing [integration guide](../cicd/6_MLFLOW_DEVELOP_INTEGRATION.md).
Never embed or log credentials in configuration or command arguments.

```bash
.laia-venv/bin/python -m scripts.training.run_experiments \
  --experiment /path/to/export-enabled-config.json \
  --data /path/to/development.csv --output artifacts/new-tracked-run \
  --track --experiment-name flight-development \
  --model-name flight-delay-model --release-id separately-authorized-release
```

This command is an **external write** and requires separate authorization for
the targeted service. It is documentation, not permission to run it.
Without `--track` no client/service is created. MLflow stores/logs results; the
Python runner, not MLflow, selects the winner. Candidate seed runs log inner/outer
metrics and full reports. The aggregate winner logs ranking/config lineage,
sampling SD, exact fitted bundle and candidate run IDs, then registers one version.
In Q4 mode, all finalist reports and their Q4 metrics are logged as selection
evidence; only the exact selected finalist is registered.
It does not set Staging/Production aliases or package/deploy images.

Local synthetic fixtures and a temporary localhost MLflow server verify software
behavior; they establish neither a real-flight winner nor live Actions/VM readiness.

## Stage 3 validation evidence — 8 November 2026

- Full Python 3.10 suite: **631 passed, 6 opt-in skipped**, 146.62s.
- Focused chronological/research/config/frozen-MLflow suite: **120 passed**.
- Actual temporary MLflow shared nested-run/one-version registration plus frozen
  artifact/Staging-alias regression: **2 passed**. A final shared-service test also
  verifies MLflow's config fingerprint against the exact exported final-seed JSON.
- Multi-value grids and disabled searches execute for every tunable model family;
  fixed MDC/Mahalanobis use empty grids. Every actual nested fit's date set matches
  its declared train partition. Trusted serialization and `/classify` parity pass.
- Real configured threshold rejection, incomplete-seed exclusion, invalid inner
  grids, final-refit failures, fit-budget aborts and tracking outages are covered.
- Ruff, mypy (62 files), all shipped experiment schemas and dependency checks pass.

These validations train synthetic fixtures, not BTS performance models. The
temporary MLflow service is isolated localhost test infrastructure, not the VM.

### Local joint-search continuation (6 December 2026)

`resources.checkpoint.enabled: true` enables verified fold/refit/validation
checkpoints. Repeat the local CLI command with `--resume`, identical data/config/
source/runtime and the same owned output directory. Notebook users set
`LAIA_NOTEBOOK_RESUME=1` and the original explicit `LAIA_NOTEBOOK_OUTPUT_DIR`.
An exclusive OS lock protects writes; incomplete/corrupt tasks are recomputed.
The preprocessing/PCA/LDA cache remains in memory and restarts empty. Full planned
workload caps still apply; bounded local execution is available. Checkpoints
are local operational evidence, not release dependencies or VM training input.
See [resumption protocol, counters and recovery limitations](DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training).

### Bounded workers and optional GPUs (6 December 2026)

`resources.execution` enables spawned local joint-fold workers with parent-only
checkpoint writes and private caches. Explicit CPU/thread, parent/worker memory
reservations and detected affinity/cgroup capacity limit concurrency. Memory
admission is not a hard RSS/VRAM cap. `accelerator: "auto"` probes XGBoost/LightGBM,
serializes GPU fits and falls back to CPU when unavailable; forest and PCA/LDA
remain CPU. GPU builds/drivers are optional and separate from CPU serving.
Auto-mode budgets include a possible additional CPU attempt for each booster fit;
unchanged safety caps still block the full exhaustive workload. `execution.json`
records device/concurrency/cache evidence; resolved backend/thread identity must
match on resume. No GPU speedup or real hardware transfer has been verified.
See [resource, resumption and accelerator details](DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).

## Measured local performance — 6 December 2026

A four-season 2022 BTS benchmark used 10,000 eligible flights, the three declared
model families, all five projection arms and five chronological folds. Across
nine small cases, 330 fold fits completed without failed candidates. On the
i9-9900K machine with 64 GB RAM, eight workers with one thread took 15.02 seconds
(repeat: 14.77 seconds) for the 30-fold stress mix, versus 66.53 seconds with one
worker. Peak summed process-tree RSS was 2.13 GiB. Recommend 8×1 for dedicated
bounded studies or 4×1 for lighter work, retaining the portable 2×1 default.
No source/config settings were changed. GPU was not usable from this environment.

Uniform-subset calibration extrapolates 8.08 years at 8×1; the broad-feature
stress mix gives about 14 years. These are conditional scenarios, not confidence
bounds or a guarantee. The eager full catalog and verbose Gaussian/fold reports
also imply much more RAM/disk than this machine has. Keep full-study caps blocked;
stream candidate/aggregate state and compact diagnostics before a full run,
without excluding valid feature combinations. See [measurements, scope, machine
profile and caveats](benchmarks/2026-12-06/REPORT.md).

## Bounded staged search implemented — 6 December 2026

Use `configs/training/ablations/staged.json` for the earlier forest/XGBoost/LightGBM
study. All 14 model families remain selectable via the baseline catalog. The new
protocol budgets 500 subset/projection pairs, 50 promotions, five survivors,
40 parameter trials, ten local alternatives and three confirmation recipes per
family, followed by five final seeds. CPU cap: 4,350 attempts; 2,442 seeded
candidate evaluations; 15 held-out inference evaluations. Search scores are
compact, the full catalog is never materialized, and `selection.json` is bound
into the frozen manifest. Current final sample cap is 10,000 eligible 2022 rows.
Validation labels are sampled only after selection; no Q4 fitting occurs. This
is a heuristic search, not exhaustive coverage. The legacy experiment and
default release bundle are preserved. See [protocol, source provenance, stopping
rules, resource budgets and release evidence](STAGED_SEARCH.md).

## Validation-selected VM candidates — implemented 6 December 2026

The staged experiment uses `selection.seed_policy: "best_validation"`. Train and
validate all five classifier seeds on fixed populations, choose each family's
validation winner by macro-F1/delay precision/severe recall/lowest seed, and
retain every artifact and validation record locally. A version3 selected-only
bundle under `vm-candidates/<bundle-id>/` carries only the chosen three weights
plus all-seed audit metadata. The VM evaluates those exact candidates, deploys
the Q4 winner with its own selected seed/hash, and logs `q4_selected.*` and all
validation scores in MLflow. Existing version2 bundles retain legacy behavior.
Use the matching reviewed experiment/catalog when verifying/adopting a new
bundle; legacy release defaults are unchanged. Q4 is model-selection evidence
when it chooses promotion. See [bundle paths, verification, seed policy and
scientific limits](VALIDATION_SEED_HANDOFF.md). No actual VM transfer/MLflow write occurred here.

## Current compact study — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. No compact BTS experiment or transfer has been run.

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](COMPACT_SEARCH.md).
