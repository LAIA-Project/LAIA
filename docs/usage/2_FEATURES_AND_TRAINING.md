# Feature analysis, experiments and one final model

> Start with the [complete lifecycle, rationale, periods and run commands](../planning/PROJECT_LIFECYCLE.md).
> Notebook default: [compact search](../model-development/COMPACT_SEARCH.md),
> 975 base fits/1,625 maximum attempts. The four-model temporal and categorical
> follow-up are completed studies; later operational work is on a separate
> branch, not integrated in this checkout. Local exports do not automatically
> replace reviewed release configuration.


Created 8 November 2026; current protocol clarified 6 December 2026. Responsibilities:
**notebook/CLI = exploratory evidence plus local 2022 training/pre-Q4 validation;
VM1 Delivery = frozen-finalist Q4 evaluation and MLflow release tracking**.
VM limitations motivated moving search/fitting off the shared VM.
The `flight-staging` job on that same VM then checks the image/API; it does not
perform a second training or Q4 selection. See the
[precise periods and reasons](../planning/PROJECT_LIFECYCLE.md#4-chronology-what-is-fitted-on-which-period-and-why).

## Completed four-model temporal step — 7 December 2026

Select [temporal-large.json](../../configs/training/temporal-large.json) explicitly
through `LAIA_NOTEBOOK_EXPERIMENT` or the shared CLI; the compact default remains.
The [new protocol guide](../model-development/TEMPORAL_LARGE_SEARCH.md) explains
four expanding 2022 windows, all three training-only imbalance policies, three
encoding-diverse finalists/family, retained baselines and the fixed
50k/100k/200k learning curve. The current LightGBM/CatBoost/ExtraTrees/BalancedRF
preset has2,364basefits/3,738maximum GPU/CPU attempts and60evaluations
on one shared natural 2023 sample. Only the prespecified 200k size contributes
to the twenty full release artifacts/four VM candidates; smaller sizes are
local diagnostics, not a 2023-selected size tournament.

This separates broader temporal coverage from more rows per final fit without
claiming an independent final test or a solution to the measured false-alert
problem. Preserve the completed staged and compact artifacts; choose a new output
directory and retain checkpoint companions for explicit resume. Full run commands
and runtime limitations are in the guide.

The user-run experiment completed in **1h22m20.68s**, with 2,352 actual fits
(twelve equivalent tuning tasks reused). 200k five-seed mean macro-F1:
LightGBM 0.386315, CatBoost 0.379646, ExtraTrees 0.384796, Balanced RF 0.377258.
Severe precision remains 12.22–12.67%; 2023 is reused model-selection evidence.
Selected seeds 42/44/45/46 are distinct from the aggregate basis;
ExtraTrees 45 has the highest individual macro-F1, 0.386895.
CatBoost used CUDA, LightGBM OpenCL, the forests CPU; no recorded fallback.

The run deliberately used original 21 ZIPs via `--data` after the requester
deferred DVC restoration. It claims no DVC lineage. The
[report](../model-development/experiments/2026-12-07-four-models/REPORT.md)
and [60 seed rows](../model-development/experiments/2026-12-07-four-models/per-seed.csv)
record exact encodings, parameters, supports, metrics, backend/runtime and
provenance. The four selected mixed-study artifacts were subsequently adopted
into the reviewed source bundle in
[`configs/finalists/`](../../configs/finalists/); other study outputs remain
local diagnostics. Source adoption does not prove deployment.

## Joint exhaustive experiment — 6 December 2026

Use [the joint configuration](../../configs/training/ablations/exhaustive.json)
through `LAIA_NOTEBOOK_EXPERIMENT` or the `scripts.training.run_experiments` CLI.
Its enabled grids expand into fixed subset/projection/parameter candidates.
Every applicable candidate uses five chronological 2022 folds and seeds 42–46.
Select one complete candidate per family, then refit it once per seed with the
same selected parameters; no inner or final parameter search. Frozen local
validation uses January–September 2023 and cannot select a replacement candidate.
Q4 stays VM-only. See the
[complete ablation/protocol guide](../model-development/DERIVED_FEATURE_ABLATIONS.md).

All 591,871 compatible derived-feature subsets and five representation arms are
retained; rankings are exploratory. The full upper bound is 887,806,515
classifier fits. Caps remain 135 runs/676 fits and reject that workload before
expansion. Run-scoped caching now reuses deterministic features and equivalent
fold-fitted encoding/scaling/PCA/LDA states without using held-out rows for fit.
The 128 MiB/256-entry example cache emits `cache.json` on successful export;
classifier counts are unchanged. It does not yet resume results or use workers.
Below, references to inner tuning/global winner or local Q4 describe legacy
standalone research, not joint mode or the current frozen Delivery workflow.

## 1. Acquire and preserve data

### Restore the reviewed development version

**11 December synchronization:** the current local pointer uses the original
experiment manifest, directory MD5 `08116058b4c7526c5507bd1b79190e55.dir`.
All 21 ZIP bytes match the earlier remote snapshot; only manifest provenance
changed. Development and model objects are verified on VM1, while Q4 is
unchanged. See the [version/evidence table](../dvc/0_SETUP_AND_USAGE.md#current-synchronized-versions--11-december-2026).
Local pointer changes still need separate Git publication before other
checkouts can select them. Old checkpoints cannot be resumed against a new
pointer merely because the archives match.

Raw BTS bytes are now versioned with DVC. Follow the
[DVC setup guide](../dvc/0_SETUP_AND_USAGE.md) to install the pinned client and
configure your private SSH identity in ignored `.dvc/config.local`, then:

```bash
dvc pull data/raw/bts.dvc
dvc status
```

This restores the **21 development months plus their manifest** from the
versioned pointer in the current Git checkout. Record that Git revision and
pointer hash with study evidence; exporter archive checksums remain applicable.
Do not use plain `dvc pull` as a local-training shortcut: it also retrieves the
separate Q4 output. Input selection and loader date checks still enforce the
local no-Q4 boundary; DVC is not itself a leakage guard.

Integrated CLI search/training/validation now defaults to verified DVC inputs:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-dvc-study
```

This verifies the exact pointer/manifest/archive bytes and binds DVC lineage
to checkpoint/export identity; it never fetches implicitly. Add `--dvc-pull`
only when explicitly intending to restore the development output; dry-run
does not pull. `--dvc-data` remains an optional compatibility flag. Explicit
`--data` selects a non-DVC override and conflicts with `--dvc-data`/`--dvc-pull`.
Notebook default inputs also verify DVC and preserve lineage; its explicit
`LAIA_NOTEBOOK_INPUTS` override remains non-DVC. See
[admission, lineage and resume rules](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

To deliberately use original local data without DVC, the equivalent protocol is:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --data data/raw/bts/*_2022_*.zip data/raw/bts/*_2023_[1-9].zip \
  --output artifacts/my-temporal-local-study
```

Verify the manifest and 21 development files; do not broaden to Q4.
No DVC client, pull or DVC provenance is involved in this override.
Use a new directory when changing input mode/version. The examples do not
authorize restoration or another experiment, and do not overwrite completed
December 7 evidence.

### Acquire new official archives

The downloader discovers official Reporting Carrier full-column archive links;
it does not guess a URL, extract ZIP members or remove outcome/audit columns.
It stores compressed archives and a local manifest with byte hashes, table/header/
partition evidence; verified existing archives may be reused, unmatched bytes
fail rather than being overwritten.

An explicitly bounded acquisition example:

```bash
python -m scripts.data.download_bts --output data/raw/bts \
  --partition 2022-01 --partition 2022-02 --workers 2
```

No `--partition` downloads the **21 development months**, January 2022–September
2023. Current VM Delivery instead restores the separate
`data/raw/bts_q4.dvc` version for frozen inference; it does not download Q4
from the website. Downloader scope is independent of the sampler's later label
protection. Raw data, generated artifacts and environments stay outside Git;
small `.dvc` pointers are tracked. Adding/pushing a new data version is a
separately authorized reviewed operation, not an automatic downloader side effect.

The notebook default requires the complete 21-month development manifest; its
exploratory sections open only the twelve 2022 archives, while local finalist
training/validation uses all development months. For a smaller study use `LAIA_NOTEBOOK_INPUTS`
and record that subset instead of pretending the manifest is complete.

## 2. Notebook exploration and local finalist training

Open [the notebook](../../notebooks/01_flight_feature_analysis.ipynb) in VS Code/
Jupyter with the project Python 3.10 environment and notebook dependencies.
Prespecify input, cap and seed before examining outcomes:

```bash
export LAIA_NOTEBOOK_INPUTS='["data/raw/bts/your-2022-archive.zip"]'
export LAIA_NOTEBOOK_SAMPLE_LIMIT=2000
export LAIA_NOTEBOOK_OUTPUT_DIR=artifacts/my-feature-evidence
```

Use an actual existing file instead of the placeholder. The output must be new.
Without explicit output the notebook creates an ignored timestamped directory.
The first configured `validation.seeds` entry sets the exploratory sampling seed.
Run all cells. Retain source outputs empty; do not commit raw rows/large figures.

Evidence includes availability/leakage, overlapping missing/invalid counters,
class/month/carrier/origin support, distributions, Kruskal-Wallis/chi-square
associations with effect sizes/BH corrections, Spearman redundancy and JSON/CSV/
figures. The sample is training-only; future labels are withheld before eligibility.
Calendar/local-clock coordinates are descriptive, not a chosen predictive encoding.

Section 3a compares all four date and three clock encodings on the same training
sample. It shows raw-to-derived examples, categorical cardinalities, extracted
dimensions and sample-based one-hot dimension estimates. Synthetic boundary
probes check midnight continuity, leap days, actual month lengths and complete
sin/cos pairs. `encoding-diagnostics.json` stores the twelve descriptive recipes,
association diagnostics and boundary evidence separately from the original
numeric-profile report. Different effect measures are not ranking scores;
coordinate-wise sin/cos tests are not a joint circular test. Actual fold-fitted
dimensions and predictive performance remain the training engine's responsibility.

No automatic effect-size/p-value cutoff adopts features. Source-removal
hypotheses belong in separately reviewed experiments and require joint
predictive evaluation; the notebook no longer has a `REVIEWER` shortlist cell.

The former manual shortlist and `feature-selection-policy.json`/top-k export
were removed. Legacy engine selection remains available for historical
experiments; current notebook statistics do not filter compact candidates.
See the [top-k rationale and its limits](../planning/PROJECT_LIFECYCLE.md#ranked-top-k-useful-diagnostic-incomplete-subset-search).

Training-only PCA/LDA cells fit bounded descriptive projections. The final
notebook section then calls the same local finalist exporter as the CLI:
it searches 2022 encodings/policies/parameters, refits final seeds, scores
January-September 2023 and verifies bundles. It never scores Q4 or registers
MLflow. To run the complete workflow, provide all verified development inputs;
the one-archive subset example above is for descriptive work and cannot
satisfy the final training/validation windows.

For a complete CLI run, use either input command in section 1 above after:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
```

Repeat the chosen run command with `--resume` only for identical source,
runtime, configuration, input identities/mode and output. See the
[end-to-end run instructions](../planning/PROJECT_LIFECYCLE.md#5-run-local-search--final-training--validation).

## 3. Legacy nested predictive experiments (not the compact default)

Validate/count without input reads:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

To execute a reviewed config on actual declared archives, use an unused output:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json \
  --data data/raw/bts/your-2022-archive.zip data/raw/bts/your-2023-archive.zip \
  --output artifacts/my-reviewed-experiment
```

These filenames are placeholders, not shipped samples. Sufficient distinct dates
and all-class support must exist on both sides of every outer/inner fold.
Archive size or a valid dry-run does not establish that support.

The legacy nested engine below differs from the current compact/temporal
exporter. In particular, its pooled-development and final-search behavior is
not performed by current frozen VM Delivery. The shared legacy engine:

1. Reservoir-samples the common eligible completed-flight population for each
   declared seed. Cancelled/diverted/missing-label/invalid-required-input rows are
   excluded with counts. No class balancing or random date shuffle.
2. Uses 2022 alone or pre-Q4 pooled development. Splits whole sorted dates into
   six near-equal blocks; five expanding-window outer folds score later dates.
3. Fits vocabulary/scaling/projection/classifier on training only. Enabled grids
   repeat that fitting in chronological **inner** folds within outer training.
4. Selects a complete inner trial by mean inner macro-F1; refits on outer training,
   then evaluates that outer future partition.
5. Requires every declared seed/fold for ranking. A failed trial/procedure stays
   visible; successful folds alone do not qualify a candidate.
6. Averages folds equally within seeds, then seeds equally; ranks macro-F1,
   breaking exact ties by delay precision, severe recall, deterministic name.
7. Enforces configured minima. No eligible procedure means no final export.
8. Research without Q4 comparison resamples development with `final_refit_seed`,
   searches/refits one global winner. Historical VM-training `selection.q4_comparison`
   instead selects one complete eligible recipe per model family, runs each
   champion's development-only final search/refit, then freezes all finalists.
9. Only after freezing, reads shared eligible Q4 flights and evaluates all
   finalists without fitting. Q4 macro-F1 (same tie-breakers/minima) selects
   the final model; exact winning bytes are copied, not retrained.

### Optional fold-local source selection

This is the retained historical top-k path, not a current notebook export or
compact-search step. Every configuration declares `feature_selection.enabled`; with `true` and a pinned
`policy_path` each recipe gains a selector counterpart, with `false` candidate
generation and training behavior stay fixed-only. A missing block is rejected. Each configured recipe gains a selector
counterpart while the original is retained. The artifact must describe all eight
legal sources and the required classes; a missing/invalid/incompatible artifact
fails admission. Any `drop_sources` exclusion rejects selection, never restores
excluded sources.

Scores use η²H for numeric coordinates and bias-corrected Cramér’s V for
categorical coordinates. Each cyclic sin/cos pair is averaged before equally
averaging that source's logical components. Within each statistic family, a
source receives `100 * (count_below + 0.5 * count_equal) / family_size`;
exact-zero effects receive zero and undefined effects fail. Four configurable
consecutive whole-date blocks are approximately count-balanced using dates only.
Every block uses the same deterministic, without-replacement balanced sample
size, equal to the smallest count for any class in any block; all sources and
encodings therefore see identical selected row indices for that split. No
minimum-support threshold or category pooling is applied. Sparse expected
cells are warnings only; there are no additional BH votes.

For each outer-training population, rankings are recomputed independently inside
each inner-training fold. The engine searches top-1 through top-8 raw sources
jointly with the complete parameter grid, even when estimator parameters are
fixed. Complete trials rank by macro-F1, delay precision, severe recall, fewer
sources and deterministic candidate ID. Outer evaluation recomputes scores on
outer training only; final development search/refit does so again. Q4 remains
frozen inference-only for this purpose. Traces record policy checksum,
per-source effects/points/stability, inner curves, outer selection frequencies,
and provenance; MLflow logs the same selection evidence.

Count expanded work before execution with `--dry-run`. Selector counterparts
increase procedure/run and fit counts. `max_fits` and the required
`max_feature_selection_tests` cap expanded estimator fits and raw-coordinate
association tests across blocks, nested folds and refit. Under-budget settings
fail clearly rather than silently increasing limits.

Do not select a lucky seed/fold or reinterpret the winner's outer score as an
unbiased final test: choosing among many procedures creates selection optimism.
Q4 was opened historically and is **non-pristine**. In explicit Q4 mode it is
second-stage selection/validation data, never preprocessing/model-fitting data
or an independent final test. Do not tune recipes, seeds or thresholds on it.
The current baseline uses full eligible Q4. Optional
`selection.q4_comparison.max_rows` caps one shared reservoir sample; omission
means full data. `seed` fixes that sample if capped.

## 4. Reports and artifacts

Inspect `experiment.json`, `summary.json`, `ranking.csv`, seed/candidate fold and
search reports. Export-enabled runs add:

```text
selected/
  predictor.joblib
  feature_config.json
  report.json
```

The predictor contains deterministic raw extraction plus all learned preprocessing
and the classifier. Keep the entire bundle and source/input/config hashes, not
just classifier coefficients or a copied JSON. Final report records effective
parameters, seed, support, final search and checksums. Q4 mode adds
`finalists/<model>/` bundles, `q4-population.json` (counts/hash/role) and
`q4-comparison.json` (all finalist scores/ranking/winner). A shared JSONL
population supports bounded-memory evaluation; its full flight rows are not
uploaded to MLflow. The winner's matching finalist report is copied unchanged.
Independent `test_evaluated` stays false; Q4-selection evidence is explicit.
Class/confusion/warning/subgroup metrics are exact across batches; log-loss is
streamed for probabilistic models. Q4 AUC/AP are explicitly unavailable in this
mode rather than retaining every probability row in RAM.

Metrics include macro-F1, accuracy, class precision/recall/F1, collapsed delayed-
warning precision/recall, severe precision/recall, confusion matrices and airline/
origin support; probability metrics only when supported. Groups below 30 rows
are marked insufficient. A high majority-class accuracy may coexist with poor
delay recall. Seed SD is descriptive, not a confidence interval.

The general experiment CLI exits nonzero on partial-candidate failures even when
complete alternatives rank; inspect saved statuses/traces. Delivery can package
a complete registered eligible winner despite recorded alternative failures,
but cannot fallback on incomplete seeds, failed final fit or failed registration.

## 5. Optional tracking and distinct local baseline

No tracking occurs by default. Explicit registration example, after installing
tracking requirements and privately configuring authenticated MLflow:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/baseline_delivery.json \
  --data data/raw/bts/your-development-archive.zip \
  --output artifacts/my-tracked-experiment \
  --track --experiment-name flight-delay-development \
  --model-name flight-delay-model --release-id my-reviewed-local-run
```

This mutates MLflow; it is not a read-only test or a GitHub release. Export must
be enabled and all three names supplied; see [operations](5_OPERATIONS.md).

For the separate frozen train-only local reference:

```bash
python -m scripts.training.train_flights \
  --data data/raw/bts/your-2022-archive.zip data/raw/bts/your-2023-archive.zip \
  --output artifacts/my-baseline --limit 10000
```

It fits 2022 training once and reports disjoint January-September 2023 validation;
its model choices are logistic/dummy, not the 14-family engine. It neither
registers nor deploys. `scripts.training.train_candidates` is a retained legacy
fixed-policy regression reference, **not current Delivery**.

## Resource planning

For joint exhaustive mode, complete candidates are compatible derived subset ×
scaler × representation × model × fixed parameter combination. With S seeds,
O chronological folds, C complete candidates and M model families, classifier
fits are S*O*C + S*M. There is no inner or final parameter search. The opt-in
example has C=35,512,260, S=5, O=5, M=3: 887,806,515 fits, above retained caps.

For legacy nested mode, procedures are model × date × clock × scaler × representation combinations.
`drop_sources` is one shared set, not another product. For S seeds, C procedures,
O outer folds, I inner folds and grids Gc: outer=S*O*C, inner=S*O*I*sum(Gc) for
enabled search. Export adds at most I*max(Gc) final-search fits plus one refit.
No-search procedures contribute zero inner fits.

The all-model/projection example is 1,751 fits with five seeds; ten/twenty seeds
would yield 3,501/7,001 at the same settings. It is **not** a recommended first VM
run. Start with 26-fit Delivery and measure wall time/peak RSS/disk/network/inference
under concurrent services before expanding; see the
[commissioning plan](../cicd/8_UNIFIED_TRAINING_COMMISSIONING.md).

### Local joint-search continuation (6 December 2026)

`resources.checkpoint.enabled: true` enables verified fold/refit/validation
checkpoints. Repeat the local CLI command with `--resume`, identical data/config/
source/runtime and the same owned output directory. Notebook users set
`LAIA_NOTEBOOK_RESUME=1` and the original explicit `LAIA_NOTEBOOK_OUTPUT_DIR`.
An exclusive OS lock protects writes; incomplete/corrupt tasks are recomputed.
The preprocessing/PCA/LDA cache remains in memory and restarts empty. Full planned
workload caps still apply; bounded local execution is available. Checkpoints
are local operational evidence, not release dependencies or VM training input.
See [resumption protocol, counters and recovery limitations](../model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training).

### Bounded workers and optional GPUs (6 December 2026)

`resources.execution` enables spawned local joint-fold workers with parent-only
checkpoint writes and private caches. Explicit CPU/thread, parent/worker memory
reservations and detected affinity/cgroup capacity limit concurrency. Memory
admission is not a hard RSS/VRAM cap. `accelerator: "auto"` probes XGBoost/LightGBM/CatBoost,
serializes GPU fits and falls back to CPU when unavailable; forest and PCA/LDA
remain CPU. GPU builds/drivers are optional and separate from CPU serving.
Auto-mode budgets include a possible additional CPU attempt for each booster fit;
unchanged safety caps still block the full exhaustive workload. `execution.json`
records device/concurrency/cache evidence; resolved backend/thread identity must
match on resume. No GPU speedup or real hardware transfer has been verified.
See [resource, resumption and accelerator details](../model-development/DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).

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
profile and caveats](../model-development/benchmarks/2026-12-06/REPORT.md).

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
rules, resource budgets and release evidence](../model-development/STAGED_SEARCH.md).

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
scientific limits](../model-development/VALIDATION_SEED_HANDOFF.md). No actual VM transfer/MLflow write occurred here.

## Current compact study — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. A compact BTS experiment has now completed; no VM transfer has occurred (see completed results below).

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](../model-development/COMPACT_SEARCH.md).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](../model-development/experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
