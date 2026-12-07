# Exhaustive derived-feature ablations

> Superseded as the default local study by [compact encoding/imbalance search](COMPACT_SEARCH.md). This document retains the previous protocol.

Implemented for José Nuno Monsanto's 6 December 2026 request. The earlier
association/stability ranking remains exploratory source-level evidence. It does
not remove candidates from this search. No real-flight ablation experiment has
been run by this implementation task.

## Joint chronological selection

The opt-in example sets `validation.search_protocol: "joint"`. Each compatible
feature subset, representation, model family and declared parameter combination
is a separate fixed candidate. Enabled parameter grids are expanded once, rather
than searched again inside every fold. Each candidate is evaluated on the same
five expanding whole-date folds of 2022 for each of seeds 42–46. Scores average
folds equally within seed, then seeds equally. A candidate needs complete
successful results across every seed/fold to qualify; failed/inapplicable
projections remain recorded. Score ties use the existing delay-precision,
severe-recall and deterministic-candidate-name order.

One complete candidate is selected per family using these training CV scores.
It is then refitted on 2022 for each seed with exactly the selected parameters:
three families give fifteen final fits, with no final parameter search. Frozen
finalists are evaluated separately on January–September 2023; validation minima
can stop an export but do not choose a different candidate. Q4 is evaluated only
on VM1. The CV scores are selection evidence; repeated redesign based on the 2023
results would also make that period selection data.

Omitting `search_protocol`, or setting `nested`, preserves existing inner-fold
search for old experiments and frozen bundles. Joint mode requires 2022-only
training, at least five distinct seeds, local exports and no ranked-source
selection/local Q4 comparison. It is an explicit protocol change, not identical
statistical evidence obtained through faster execution.

The notebook and `scripts.training.run_experiments` both use the same local
finalist exporter for joint mode. The CLI retains the original reviewed JSON in
the manifest, without injecting operational defaults. Direct legacy
`run_training` rejects joint configs so it cannot produce a different global
winner/export policy. Local joint `--track` is rejected before network setup;
MLflow tracking of the frozen finalists belongs to VM Delivery.

Run-scoped caching and verified result resumability are implemented as described
below. Bounded local workers and optional booster GPUs are implemented too.


## Resuming interrupted joint training

The exhaustive example enables `resources.checkpoint: {"enabled": true}`.
Checkpointing is supported only by the local joint-search exporter. Start with a
new output directory; to continue it, repeat the same command with `--resume`:

```bash
python -m scripts.training.run_experiments --experiment configs/training/ablations/exhaustive.json --data /path/to/development.csv --output /path/to/run
python -m scripts.training.run_experiments --experiment configs/training/ablations/exhaustive.json --data /path/to/development.csv --output /path/to/run --resume
```

The full example still exceeds its deliberate safety caps. Review the dry-run
and explicitly configure an affordable workload before starting. Resume never
raises those caps or removes feature combinations. `--dry-run` only reports the
full planned workload; it does not inspect checkpoints or estimate remaining work.

For the notebook, set `LAIA_NOTEBOOK_RESUME=1` and the same explicit
`LAIA_NOTEBOOK_OUTPUT_DIR` before running setup/input and training cells again.
The checkpoint is under that directory's `finalists/` folder. EDA cells are not
checkpointed. API callers use `export_finalists(..., resume=True)`.

The SQLite WAL journal (`checkpoint.sqlite3`, with any `-wal`/`-shm` companions)
stores checksummed JSON outcomes for each candidate/seed/chronological fold,
selected final refit, and frozen validation evaluation. A task becomes complete
only after its result is committed. A failed/inapplicable fold is a terminal
recorded outcome and cannot qualify a candidate. Interrupted tasks are retried;
completed results are verified and reused. Corrupt task payloads and missing or
corrupt model blobs are recomputed. Final models are content-addressed, published
atomically and SHA-256 verified before deserialization. CV reuse loads no model
or persisted preprocessing pickle. A corrupt database fails closed; do not edit
its rows or supply checkpoints from untrusted sources.

Resume requires identical experiment JSON, feature contract, ordered resolved
input paths and file bytes, Python/library identities and training source bytes.
Sampled populations and fold indices are bound as well. Configuration, budget,
input-location, implementation or runtime changes require a new output directory.
Input files are hashed again and samples reconstructed on every invocation;
resume is not instantaneous. Documentation-only changes do not invalidate it.
An OS-held exclusive lock prevents concurrent writers and is released on process
exit; the remaining `run.lock` file is harmless. Preserve the entire owned run
directory; copy/backup it only after the writer exits. A hard termination may
leave unused staging files and a running session marker, never a completed task.

`run_state.json` reports invocation status and counters; SQLite retains session
history and cumulative task attempts. `classifier_fits_started` counts attempts
started in that invocation, including interrupted attempts, rather than claiming
completed fits. A hard kill cannot supply a final invocation counter. Completed
record counts alone are not proof that every artifact has just been verified.
Fit admission still checks the full planned workload; only newly executed fits
consume the invocation's fit budget. Atomic JSON reports/manifest are rebuilt
from verified results, and completion requires the frozen bundle contract check.
An interrupted directory is not a release bundle. Local checkpoints and staging
files are operational evidence and are not dependencies of deployed predictors.

The in-memory feature/preprocessing/PCA/LDA cache is rebuilt after interruption;
only completed task outcomes and final model artifacts persist. No fitted
transform is shared across folds by resumption. All valid subsets, projection
arms and five seeds remain eligible. Bounded workers are described below.
The journal grows with completed tasks; the full exhaustive workload has not
been benchmarked for journal size, scan cost or runtime.


## Bounded parallel execution and optional GPUs

The exhaustive JSON enables `resources.execution` for local joint export. This
requires checkpointing; omission or `enabled: false` preserves sequential legacy
execution. There is no distributed service or automatic launch of full training.
The example requests:

```json
"execution": {
  "enabled": true,
  "max_workers": 2,
  "threads_per_worker": 1,
  "cpu_budget": 2,
  "memory_budget_bytes": 4294967296,
  "worker_memory_bytes": 1073741824,
  "parent_memory_bytes": 1073741824,
  "accelerator": "auto",
  "lightgbm_gpu_backend": "cuda",
  "gpu_device": 0
}
```

Worker admission takes the minimum of requested workers, usable CPU budget
(divided by threads per worker), and available memory after the parent reserve
(divided by the per-worker reservation). CPU affinity and Linux cgroup-v2 quota
are considered; available RAM and cgroup-v2 remaining memory cap the declared
budget when detectable. Other systems use available detection and the explicit
budget. Admission is repeated after each seed is sampled, before spawning.
Insufficient capacity stops execution rather than oversubscribing it. Keep
`threads_per_worker` small when comparing many independent candidates. Declared
model/grid `n_jobs` must be one: execution owns native/estimator thread limits,
sets BLAS/OpenMP environment variables before spawn and uses `threadpoolctl`.
The parent does not fit a final model while fold workers run. Final refits and
validation remain sequential, under the same thread policy.

Each worker reservation must cover at least three `max_dense_bytes` limits plus
its cache payload budget. This is a conservative admission floor, **not a hard
RSS limit or proof of peak usage**. Python records, sparse matrices, native
models, temporary copies and process startup also consume RAM. Size the parent
reserve for all retained seed populations, candidate settings and reports, and
choose larger worker reservations after measuring your data. Use a container or
job-scheduler memory limit for hard isolation. No portable VRAM quota is imposed.
A single model can still exhaust RAM/VRAM; reduce sample/model sizes or allocation
limits deliberately. The full exhaustive candidate/report catalog itself remains
large; worker bounds do not make 887 million base fits inexpensive.

Fold jobs are generated lazily with at most one outstanding job per admitted
worker. Spawned workers receive one seed's records/labels once, hold private
bounded caches and never receive the SQLite connection or journal context.
The parent verifies reuse, marks attempts, dispatches jobs and commits completed
JSON results immediately in completion order. Selection/report aggregation uses
the original candidate/fold/seed order, independent of completion order. Failed
candidates may have more folds attempted in parallel than sequential short-circuit
execution, but cannot win and the full-fold workload bound already covers them.
On an ordinary interrupt the pool settles running jobs and the parent saves
successful results before releasing its lock; native fits cannot be interrupted
by `max_seconds`. Workers monitor the parent's process sentinel and exit if it
dies. Tasks without a durable result are retried, even if a fit actually finished.
A crash can therefore repeat unverified work, never intentionally skip it.

Caches are process-local, reset for each seed's new pool and after restart.
There is no cross-worker fitted-state sharing. Each fold still fits preprocessing,
PCA and label-dependent LDA on training rows only. `cache.json` describes the
parent cache; `execution.json` records admitted plan, selected devices, seed-level
worker PIDs, in-flight maximum and aggregated worker cache counter deltas. Cache
hit rates depend on scheduling and are not promised to match sequential reuse.
A completed resume dispatches no fold fits, although input hashing/sampling and
small accelerator capability probes still run.

### Accelerator selection and CPU fallback

`accelerator: "cpu"` explicitly uses CPUs. With `"auto"`, a tiny synthetic
capability fit probes each supported booster before opening the run journal;
probes are diagnostics, not flight-data CV fits. XGBoost must actually report a
CUDA device, because it can silently fall back to CPU. LightGBM uses the selected
`cuda` or OpenCL `gpu` backend; this is not automatic switching between builds.
Absent hardware, drivers or GPU build support selects CPU and records a reason.
A shared semaphore permits only **one active GPU fit** across workers, including
CPU-fallback handling; this is not multi-GPU scheduling. GPU contexts themselves
can retain memory, so concurrent workers are not a VRAM usage guarantee.

| Model or stage | Acceleration behavior |
| --- | --- |
| Random forest and other scikit-learn models | CPU; bounded estimator/native threads |
| XGBoost | CUDA histogram training when supported; CPU histogram fallback |
| LightGBM | CUDA or OpenCL build when supported; CPU fallback |
| Extraction, scaling, PCA and LDA | CPU; fold isolation and cache keys unchanged |

A recognized accelerator/device/allocation failure during booster fitting retries
once on CPU; arbitrary data/parameter/model errors propagate. The retry consumes
a separate fit-budget attempt and records actual device/fallback evidence in
fold/final-member metadata. Auto-mode admission reserves a possible second fit
for every booster fold/refit; unused reservations are released. For the complete
example this is **887,806,515 base fits plus at most 591,871,010 CPU-retry fits =
1,479,677,525 attempts**, before optional diagnostic probes. CPU mode has the
original base bound. These are upper bounds, not measurements; unchanged safety
caps still block the full grid. Dry-run distinguishes retry allowance from base
fold/refit counts. No combinations, projection arms or seeds are dropped.

The manifest retains the declared CPU-portable recipe; execution metadata records
hardware choices separately. GPU-trained boosters are configured for CPU
inference, and exported predictors retain no pool, lock, journal or cache object.
Runtime/library versions and resolved devices/thread counts bind checkpoints.
A different available worker count may be admitted on resume, but a change from
GPU to CPU (or vice versa) requires a new run to avoid mixing backend evidence.
The current software source change also invalidates older resume identities.
CPU/GPU arithmetic can differ; bitwise equivalence and deterministic GPU results
are not promised. Compare scores and repeat seeds rather than assuming a speedup.

### Optional training environment

The default Linux requirements intentionally pin `xgboost-cpu==3.1.2` for a small
CPU serving runtime. That distribution cannot use GPUs even on a GPU host. In a
**separate training environment**, install normal project training/notebook
requirements first, then replace the CPU-only XGBoost distribution with the full
`xgboost==3.1.2` build, keeping versions aligned. Do not install both distributions
in one environment or replace serving dependencies. CUDA hardware/driver/runtime
compatibility must match that version. No dependencies or drivers were installed
by this implementation.

LightGBM CUDA/OpenCL support also depends on its build and platform. Build the
pinned `lightgbm==4.6.0` with the appropriate CUDA/OpenCL CMake option in that
separate environment when needed; selecting a JSON backend cannot add support
to a CPU build. CUDA LightGBM is Linux/NVIDIA specific; OpenCL can target other
supported devices. CPU fallback works without optional GPU toolchains.
See the official [XGBoost 3.1 installation guide](https://xgboost.readthedocs.io/en/release_3.1.0/install.html),
[XGBoost GPU guide](https://xgboost.readthedocs.io/en/release_3.1.0/gpu/index.html),
[LightGBM 4.6 installation guide](https://lightgbm.readthedocs.io/en/v4.6.0/Installation-Guide.html)
and [LightGBM device parameters](https://lightgbm.readthedocs.io/en/v4.6.0/Parameters.html#device_type).
Successful GPU-path behavior is tested with controlled adapters; real CUDA/OpenCL
training, GPU-to-CPU artifact transfer and speedups still need hardware validation.

## Leakage-safe run-scoped caching

The example enables:

```json
"cache": {"enabled": true, "max_bytes": 134217728, "max_entries": 256}
```

This setting belongs inside `resources`. Omitted/disabled caching preserves the
uncached path. Notebook/CLI local exports and legacy standalone training establish
an isolated cache context for that run and reset it on success or exception.
Direct `fit_research` callers can explicitly enter a training-cache context.

The bounded LRU stores only internally produced in-memory serialized payloads;
it never loads a disk cache. Reads produce isolated copies, so one candidate
cannot mutate the reusable state for another. These layers are reused:

- Deterministic extracted batches and atomic derived-feature columns, including
  reuse across different subsets. Full-profile validation runs before atomic
  reuse; strict extra-field rules, aliases, batch limits and errors are retained.
- Training-fold-fitted base vocabulary/scaling, shared where equivalent across
  model/grid and projection alternatives. Constant-removal variants have distinct
  keys where their selected-column settings differ.
- Fitted subset-specific PCA/LDA and prepared training matrices, shared across
  model families and parameter settings with the same preparation requirements.
- Held-out transformed matrices, keyed to the exact fitted-state identity and
  ordered input features. No held-out vocabulary/scaler/projection fitting occurs.

Preparation keys include the full ordered raw training records, training labels,
sampling/classifier seed, feature contract, transformation settings, dense-memory
limit and source/Python/library identity. Training labels are included
conservatively even for unsupervised transforms; LDA always binds the labels it
actually consumes. Different folds cannot share state merely because their
selected feature values happen to look equal. Model family and hyperparameters
are excluded from preprocessing identity; classifiers are always fitted anew.
PCA/LDA are never fitted on all features and sliced for a smaller subset.

Cache identity uses contents, not mutable object IDs. Changes to values/order,
labels, features, seed, scaler, projection/components, memory policy or runtime
identity prevent incompatible reuse. Extraction distinguishes chunked training
and bounded prediction calls, so cached training features cannot bypass API batch
validation. Non-JSON inputs fall back to original validation/extraction. Fitted
state fingerprints also prevent caller-mutated transforms poisoning another
candidate's held-out matrix cache.

`max_bytes` bounds stored serialized payload bytes, and `max_entries` bounds entry
count. It is not a total-RSS promise: live matrices/models, keys, serialization
and copies need additional memory. LRU entries are evicted and oversized payloads
are not cached; computation still proceeds normally. A successful export writes
`cache.json` with stage hit/miss, eviction and size counters. No raw records or
labels are written to that report. Standalone training also adds those counters
to its summary.

The exported predictor contains fitted transforms, not a cache object or path.
It can be loaded in a fresh process with no active cache. Internal identity tokens
are not a dependency on cache storage. The cache disappears at run end: it does
not implement result resumption or persistent cross-run reuse.

## Search units and exclusions

The search operates on feature definitions after deterministic extraction, before
fold-fitted encoding/scaling. Month and weekday are independently selectable even
though both come from `FL_DATE`. Each categorical feature is one unit, including
all of its fold-fitted one-hot columns. Each cyclic feature is one unit containing
both sine and cosine coordinates.

Every nonempty compatible subset of the declared catalog is evaluated. There is
no ranking, top-k cutoff, significance gate or mandatory raw-source group.
Alternative encodings of the same source/extracted quantity cannot coexist.
Calendar-name aliases are recognized: `weekday` and `weekday_name` are the same
quantity, as are `month` and `month_name`. Names do not determine compatibility.
A whole-clock `minutes_since_midnight` feature conflicts with hour and minute
representations from that same clock; hour and minute can coexist independently.
Departure and arrival clocks remain independent. Output-column name collisions
also exclude a combination.

When cyclic clock encoding is declared, the automatic catalog includes cyclic
hour (period 24), cyclic minute (period 60) and cyclic whole-time-of-day (period
1,440) for both departure and arrival. Each hour's numeric/categorical/cyclic
alternatives exclude each other; the same rule applies to each minute. A cyclic
hour can coexist with a cyclic or differently encoded minute. The whole-clock
cycle excludes all separate hour/minute alternatives of that clock. This expands
only exhaustive ablation candidates; legacy whole-recipe clock encodings are
preserved. An explicit custom catalog is never supplemented automatically.

This establishes representation compatibility, not a proof that a subset will
predict well. It does not attempt to remove every statistical dependency between
different quantities, such as route distance and scheduled duration.

## Configuration

The opt-in example is
[`configs/training/ablations/exhaustive.json`](../../configs/training/ablations/exhaustive.json).
It uses the proposed forest/XGBoost/LightGBM families and four parameter-grid
combinations per family. Their performance is unverified. The existing active
release configuration and frozen finalist bundle are preserved.

To configure exhaustive mode, remove `features.source_sets`, keep `drop_sources`
empty and `feature_selection.enabled` false, then add:

```json
"derived_ablation": {"enabled": true}
```

In this mode `features.date_encodings` and `clock_encodings` declare candidate
alternatives rather than whole-recipe encoding grids. The example uses numeric,
categorical and cyclic alternatives for both. `numeric_scalers` and
`representations` still cross with each valid subset and model. All learning,
including hyperparameter search, remains inside chronological training splits.
Local validation is January–September 2023; Q4 is reserved for VM evaluation.

The opt-in example now compares five representation arms for every subset:

| Kind | Scope | Components |
| --- | --- | --- |
| None | Numeric (no projection) | All selected encoded features |
| PCA | Numeric only; categorical columns retained | 95% of training variance |
| PCA | Complete encoded matrix | 95% of training variance |
| LDA | Numeric only; categorical columns retained | Up to two discriminant dimensions |
| LDA | Complete encoded matrix | Up to two discriminant dimensions |

PCA/LDA are preprocessing alternatives, not extra classifier families. The
example retains robust numeric scaling; scaling and projections are learned
inside each training fold, separately for its selected subset. LDA also uses only
that fold's training labels. The fitted projection is exported with the exact
predictor. PCA variance retention is not a guarantee of preserved target signal.

Numeric-only projections cannot run when a subset has no nonconstant numeric
inputs; the engine records that candidate as failed rather than quietly replacing
it with an unprojected fit. Rank-deficient LDA and dense-memory failures are also
recorded explicitly. With three classes LDA has at most two discriminant
dimensions and fewer when the selected matrix has fewer columns. Some small
subsets therefore do not reduce dimension or cannot support a projection.

For a bounded catalog, supply explicit deterministic feature definitions instead:

```json
"derived_ablation": {
  "enabled": true,
  "candidates": [
    {"name": "numeric_day_of_week", "source": "FL_DATE", "extract": "weekday", "encoding": "numeric"},
    {"name": "categorical_day_of_week", "source": "FL_DATE", "extract": "weekday", "encoding": "categorical"},
    {"name": "cyclic_day_of_week", "source": "FL_DATE", "extract": "weekday", "encoding": "cyclic", "period": 7, "offset": 1},
    {"name": "numeric_month", "source": "FL_DATE", "extract": "month", "encoding": "numeric"}
  ]
}
```

This catalog has seven valid nonempty subsets: no weekday, or exactly one of its
three representations, crossed with absent/present month, excluding the empty
case. The three weekday alternatives never coexist. The custom catalog uses the
same supported extractors and leakage/availability rules as serving; it does not
execute arbitrary user code or enable new feature formulas.

## Workload and notebook use

The full example contains 28 candidates and **591,871 valid nonempty subsets**:
five identity features give `2^5` choices, three calendar quantities give `4^3`
choices, and each scheduled clock gives `17` choices (four hour choices crossed
with four minute choices, or a standalone cyclic clock). Each component's four
choices are absent/numeric/categorical/cyclic. Exclude the empty set.

With three models, five seeds, five chronological folds, four fixed parameter
combinations per model and five representation arms, the joint protocol requires
35,512,260 complete candidates and 177,561,300 candidate/seed runs. Five fold fits
per run give 887,806,500 fits, plus fifteen final fits: **887,806,515 base classifier
fits**. The old nested protocol's corresponding upper bound was 2,885,371,320.
There are no inner-fold/final-search fits in joint mode; `inner_folds` remains a
legacy setting and has no effect on joint counts or execution. Preprocessing and
projection fits are additional operations. These are upper bounds, not runtime
estimates or guarantees that every projected subset is applicable.
The example deliberately retains the existing `max_runs=135` and
`max_fits=676`; planning rejects it before Cartesian subset expansion or data
loading. No caps are raised automatically and no candidates are silently sampled.
The conflict graph is counted component-wise before enumeration, avoiding a
materialized powerset for workload rejection.

Caching reduces repeated extraction/preparation work, not the 887,806,515
base classifier-fit bound. Auto-GPU mode separately reserves possible CPU retries
as described above. No feature combinations, grids or seeds are dropped;
the full experiment remains blocked by the same resource caps.

Read-only workload check from the repository root:

```bash
python -m scripts.training.run_experiments --experiment configs/training/ablations/exhaustive.json --dry-run
```

The full example exits with an explicit workload/budget error. Narrow the declared
catalog for a smoke experiment, or deliberately budget the complete search before
running it. A narrower catalog is exhaustive only over that declared catalog.

The notebook accepts `LAIA_NOTEBOOK_EXPERIMENT` as its experiment JSON path;
its default remains `configs/training/notebook.json` for compatibility. Set it
before starting the kernel to opt into the new example, and check its workload
before executing the data/EDA/training cells. The environment variable selects a
local experiment; it does not change CI's release configuration.

The exported predictor carries the exact selected feature definitions and fitted
transforms, so serving never rebuilds the subset from an inference batch. The
manifest binds the catalog, model grid, seed and effective subset/configuration.
Before a release, the reviewed experiment must be placed at the active release
configuration path and a fresh matching finalist bundle exported. Existing
model blobs/manifests are not rewritten or presented as new training results.

## Verification

Tests compare enumeration against an independent brute-force oracle, cover
calendar aliases/clock overlaps/name collisions, reject illegal inputs, ensure
oversized grids fail before enumeration, and exercise chronological synthetic
grid search, export, manifest verification and API inference. Real-data quality,
complete-catalog execution and deployed behavior remain unverified.

Cache tests additionally compare cached/uncached predictions and probabilities,
verify changed training labels/rows/order/dates/seed/settings/runtime invalidate
state, protect against held-out category leakage and caller mutation, exercise
base reuse across projection arms and atom reuse across subsets, retain original
validation errors/batch limits, verify bounded LRU behavior and load fresh
synthetic exported predictors outside the cache context.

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
