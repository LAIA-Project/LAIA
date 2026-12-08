# Broader temporal search and larger-sample learning curve

New study step authorized by José Nuno Monsanto on **7 December 2026**.
Configuration: [`temporal-large.json`](../../configs/training/temporal-large.json).
This is an opt-in extension of the compact protocol, not a replacement of
[`compact.json`](../../configs/training/compact.json) or either completed run.
Implementation verification and real-flight execution evidence are separate.

## Fixed categorical hyperparameter follow-up — 8 December 2026

José Nuno Monsanto requested a controlled categorical follow-up and selected
**128 parameter settings per family**. The separate
[`temporal-categorical.json`](../../configs/training/temporal-categorical.json)
is an opt-in preset, **completed locally on 8 December**. Existing compact/temporal-large
presets, results and model artifacts are unchanged.

The fresh GPU-isolated run completed **2,112 classifier fits /60 validations
in 1h19m39.53s**. At the predesignated 200k size, mean macro-F1 was
LightGBM0.383179, CatBoost0.372676, ExtraTrees0.380618, BalancedRF0.382533.
Only Balanced RF improved over its previous mixed-search mean; previous
LightGBM0.386315 remains the stronger 200k mean. Severe precision remains
11.89–12.41%. Same original archive bytes and validation sample hashes were
verified. See [the full comparison, all sizes/seeds and frozen-bundle inventory](experiments/2026-12-08-categorical/REPORT.md).

`compact_search.fixed_encoding` fixes calendar, departure and arrival to
`categorical`. Calendar components and each clock's hour/minute become categories;
carrier/airports remain categorical, distance/duration remain numeric with robust
scaling. Year and PCA/LDA stay excluded. CatBoost uses native categorical inputs;
the other current adapters use one-hot encoding.

There is **no feature/encoding screening or promotion** in this mode. Evaluate
the catalog baseline and every declared hyperparameter setting on all four
chronological 2022 windows; select by the existing macro-F1/tie-break rule and
retain the baseline if tuning regresses. A failed baseline does not prevent
valid grid settings from competing. Fixed mode requires `shortlist: 1` as an
explicit no-shortlisting declaration; it does not select a policy at baseline
and then discard other declared policies. Every policy declared for a model
gets its entire grid; this preset deliberately declares just one:

| Model | Fixed training policy | 128-setting Cartesian grid |
| --- | --- | --- |
| LightGBM | Natural rows, class-weighted | trees100/200 × rate0.05/0.1 × leaves7/15/31/63 × min-child20/50 × L2=0/1/5/10 |
| CatBoost | Unique class-balanced rows | iterations100/200 × depth3/4/5/6 × rate0.03/0.05/0.1/0.2 × L2=1/3/7/10 |
| ExtraTrees | Natural rows, class-weighted | trees100/200 × depth8/12/14/20 × min-leaf2/5/10/20 × features=sqrt/0.25/0.5/1.0 |
| Balanced RF | Natural external rows, intrinsic per-tree balancing | trees100/200 × depth8/12/16/20 × min-leaf2/5/10/20 × features=sqrt/0.25/0.5/1.0 |

These are bounded engineering search ranges, not proven optimal values.
Baseline parameters outside a declared grid remain eligible. The fixed policies
are the previous study's winners; their transfer to a different encoding is an
assumption made to focus the budget, not proof of optimal imbalance handling.
Training-only balance/weights and naturally distributed holdouts are unchanged.

The same four windows, sampling seed42, 10k/5k search caps, five classifier
seeds42–46, nested50k/100k/200k final samples and shared natural10k2023 validation
remain in effect. Export size stays200k in advance. No larger-size retuning or
local Q4 use is added. Reused2023 validation/seed selection is not an independent
final test. Encoding restriction and broader grids change together; do not
attribute any later score change solely to categorical encoding.

| Planned stage | Base maximum fits |
| --- | ---: |
| Feature screening | 0 |
| Retained baselines: 4 families × 4 windows | 16 |
| Grid: 4 families × 128 settings × 4 windows | 2,048 |
| Final learning curves: 4 × 3 sizes × 5 seeds | 60 |
| **Total before equivalent-task reuse** | **2,124** |

GPU-first admission reserves **3,186 attempts**, including possible CPU retries
for LightGBM/CatBoost, not additional models or validation samples. The plan has
576 candidate/seed runs,60final validation evaluations,20export-size members,
40smaller-size diagnostics and4selected candidates. Equivalent baseline/grid
fits may be reused. This is a fit cap, **not an execution-time estimate**;
200-tree/iteration settings can cost more than earlier100-tree fits.

Existing GPU-first/OpenCL capability checks, weight-preserving CPU fallback,
eight one-thread workers, single GPU slot, cache, source/data/runtime/config
identity and verified checkpoint/export protections remain active. Changed
code/configuration invalidates old checkpoint identity by design; preserve
completed directories and use a **new output**, not an old study's `--resume`.
New-mode exports verify the fixed recipe/policy baselines and full grid audit,
without bypassing the established frozen-bundle/selection checks.

### GPU-memory recovery and fresh restart

The original `artifacts/temporal-categorical-2026-12-08` attempt was interrupted
at 01:59:11 UTC after 1,546 completed fold tasks: CatBoost's native CUDA OOM
aborted a child process, bypassing Python exception fallback and breaking the
outer pool. Its source/config/checkpoint are preserved, not migrated. The exact
peak-allocation cause is not established; persistent contexts can contribute,
but no memory leak has been demonstrated.

José Nuno Monsanto authorized implementation, tests and a **fresh output/rerun**
on 8 December. The categorical preset now opts into these execution controls:

- `resources.execution.isolate_gpu_fits: true`: each GPU capability probe and
  fit runs in a fresh spawned child. A successful fit returns its estimator to
  host memory for existing CPU inference/export; the child exits before the
  caller releases its single GPU semaphore. Nested children watch their parent
  so they do not keep fitting after that parent dies.
- `catboost_gpu_cat_features_storage: "CpuPinnedMemory"`: store categorical
  values in pinned host RAM; this is partial offload, not unlimited GPU swapping.
- `catboost_gpu_ram_part: 0.4`: constrain CatBoost's GPU allocator fraction.
  Other necessary GPU buffers and other applications can still exhaust memory.

Native isolated-child death becomes an explicit accelerator failure; the
surviving outer worker uses the existing **one** CPU retry, preserving training
weights/categorical options, fit-budget accounting and recorded fallback reason.
Ordinary non-accelerator parameter/data exceptions still propagate. CPU fits do
not use the extra subprocess. CPU retry parameters do not contain the injected
GPU storage/fraction settings. These are execution controls, not grid parameters;
the model adapter continues rejecting user-supplied GPU-only model settings.
Omitting the controls preserves other presets' execution behavior.

Tests cover nested GPU-child death without losing the outer pool, process exit
between fits, subsequent GPU fits, weights/options, unrelated errors and old
feature-search/learning-curve behavior. Explicit real-GPU synthetic smoke
repeats depth6/200-iteration CatBoost fits on 10k rows/10 categorical columns
and checks LightGBM OpenCL plus CPU prediction. These tests are not model-quality
evidence or a guarantee about 200k final fits. Startup/serialization/pinned-RAM
transfers cost runtime; no revised runtime estimate is promised.

For progress, query the checkpoint **read-only**; `run_state.json` is a boundary
snapshot and can remain stale during a long search. Replace the example output
with the fresh run, not the preserved interrupted attempt:

```bash
python - <<'PY'
import sqlite3
path = "artifacts/temporal-categorical-isolated-2026-12-08/checkpoint.sqlite3"
with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as db:
    for row in db.execute("SELECT stage,status,COUNT(*) FROM tasks GROUP BY stage,status"):
        print(row)
PY
```

Changing source/config changes resume identity. Never remove/patch identity
checks or reuse the interrupted directory for this revised execution.

The authorized fresh run started on **8 December at 02:22 UTC**, output
`artifacts/temporal-categorical-isolated-2026-12-08`, console
`artifacts/temporal-categorical-isolated-2026-12-08.console.log`.
It completed at **03:42:27 UTC**. The preserved interrupted run was not migrated.
Full and selected-only bundles passed fresh contract/hash verification.
Completion is not a claim that OOM cannot recur under other workloads.

Read-only plan, no archives/network/fitting:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-categorical.json --dry-run
```

For a separately authorized run, use this experiment and a new output directory
with the [existing explicit-input run instructions](#run-commands). The CLI still
defaults to verified DVC inputs without automatic restoration; an explicit
`--data` override preserves original-archive comparison. **The previous study
used original ZIPs, not DVC lineage**: verify identical input bytes before
claiming a controlled data comparison. Do not silently restore/replace the
originals or assume the known local/DVC archive difference is resolved.

Omitting `fixed_encoding` retains the original48-recipe screening, policy
comparison and encoding-diverse temporal promotion. The notebook default remains
`compact.json`; selecting the new preset is explicit via the CLI or
`LAIA_NOTEBOOK_EXPERIMENT`. The completed study evidence above is distinct from
configuration/synthetic tests; no deployment or publication occurred.

## Completed four-model study — 7 December 2026

The user-run study completed **2,352 actual classifier fits and 60 final
validation evaluations in 1h22m20.68s**. Full 20-member and selected-four
bundles passed contract/hash verification. The run deliberately used original
local archives via `--data`, not DVC lineage; DVC restoration remains deferred.
No Q4 evaluation, VM transfer, MLflow publication or release adoption occurred.

| Family | 200k five-seed mean macro-F1 | Severe precision | Severe recall | Selected seed / artifact macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| LightGBM | **0.386315** | 12.670% | 41.325% | 42 /0.386320 |
| CatBoost | 0.379646 | 12.335% | 47.205% | 44 /0.381771 |
| ExtraTrees | 0.384796 | 12.362% | 45.325% | 45 /0.386895 |
| Balanced RF | 0.377258 | 12.222% | **48.636%** | 46 /0.380122 |

LightGBM leads the mean; ExtraTrees leads selected-single-seed macro-F1.
The new LightGBM mean essentially reproduces the previous 0.386313.
All 12 family/size aggregate groups, 60 seed scores, selected encodings/parameters,
supports/matrices, probability metrics, source/data hashes and caveats are in
the [dedicated report and durable evidence](experiments/2026-12-07-four-models/REPORT.md).
The historical three-family report below is preserved separately.

### Protocol and configured upper bound

The requester subsequently chose **LightGBM, CatBoost, ExtraTrees and Balanced
Random Forest** instead of the proposed six-model extension. The current
[`temporal-large.json`](../../configs/training/temporal-large.json) now uses
baseline catalog v2 and those four families. LightGBM is the incumbent because
its historical 200k five-seed mean macro-F1 was **0.386313**, versus 0.377284
for XGBoost and 0.373500 for RF. This is repeatedly used 2023 validation
evidence, not a held-out final-test win.

All four families are searched and refitted under the same protocol; the old
LightGBM weights are not silently substituted for this new run. Settings:

- The four expanding 2022 windows below, each capped at 10k training/5k natural
  holdout rows; 48 grouped encodings, top 3 distinct encodings/family and eight
  parameter settings per promoted encoding/policy pair.
- Natural, class-weighted and unique class-balanced training for LightGBM,
  CatBoost and ExtraTrees. Balanced RF receives natural/unweighted external
  data only, with its intrinsic per-tree balancing preserved.
- Nested 50k/100k/200k final samples, classifier seeds 42–46 at every size,
  one shared natural 10k January–September 2023 validation population.
  **200k remains predesignated for export.**
- Existing cache/checkpoint identity protections, up to eight one-thread workers
  and resource admission budgets; GPU-first LightGBM/CatBoost, CPU-only
  ExtraTrees/Balanced RF. No local Q4 use.

| Stage | Base maximum fits | Actual fits |
| --- | ---: | ---: |
| Screening: 48 × (3 families × 3 policies + 1 family × 1 policy) × 4 windows | 1,920 | 1,920 |
| Tuning: 4 families × 3 finalists × 8 settings × 4 windows | 384 | 372 |
| Final: 4 families × 3 sizes × 5 seeds | 60 | 60 |
| **Total** | **2,364** | **2,352** |

The configured upper bound is **636 candidate/seed runs**, 60 final validation evaluations,
20 export-size seed members, 40 smaller-size diagnostic models and four selected
VM candidates. It replaces the six-model proposal's 3,738 fits, not the saved
historical results. GPU-first mode now admits **3,738 fit attempts** including
up to1,374 possible CPU retries across LightGBM and CatBoost. This allowance
does not add candidates or validation evaluations. Capability checks select
CPU immediately if unavailable; otherwise GPU fits share one slot, preserve
weights on retry, and record actual backend/fallback reasons. Compatible
drivers/library builds are required. Completed task metadata records 990 CPU,
675 CatBoost CUDA and 687 LightGBM OpenCL fits, with no recorded full-study CPU
fallback. Twelve equivalent tuning-fold tasks were reused. This is measured
backend use, not a controlled GPU speedup comparison.
Explicit CPU execution has the same 2,364-fit base upper bound before
equivalent-task reuse. Saved prior runs are unchanged.

DVC-verified development inputs and lineage are now the CLI/notebook default.
Explicit `--data` / `LAIA_NOTEBOOK_INPUTS` retain non-DVC overrides. Restoring
missing/modified bytes is never automatic; the currently identified local
snapshot mismatch still requires a separately authorized restore before a
default-input study. Synthetic software tests and dry-runs require no real data.

**Historical scheduling estimate: approximately 90–150 minutes; reserve 3 hours.**
The observed completed journal interval was **82m20.68s**, not the earlier
planning allowance on the previously used eight-worker
machine. It was not a benchmark, deadline or guarantee of finishing below 4 hours.
There are 36.8% fewer fits than the six-model proposal, but no assumption of
proportional wall time: native CatBoost, balanced forests, sequential final
fits, archive scanning and shared-machine contention have different costs.
The old 27m46s compact run is not directly comparable, and saved temporal
execution metadata contains resumed/reused work rather than a clean full-run
wall-time benchmark. That last limitation concerns the historical three-family
run; the new four-model study has one complete invocation. No peak memory or
CPU/GPU speedup measurement was collected for it.

Configuration/dry-run validation does not start training. Use a fresh output
directory, for example `artifacts/my-temporal-local-study`; do not resume
the old three-family run with this changed identity. Its manifest retains the
original experiment, and the original source configuration is available at
[commit 8458031](https://github.com/LAIA-Project/LAIA/blob/8458031dfd189669e749bbb1bb8dc88ff35d1853/configs/training/temporal-large.json).
Existing fitted artifacts and results remain untouched.

### Recorded launch preparation: original data and verified GPU backends

On December7 the requester deferred DVC for this run to preserve comparisons
against the original local dataset. Use the explicit21archive `--data` command
in [run instructions](#run-commands); do not add `--dvc-pull`. All21original
ZIP sizes/SHA256s were checked against their local manifest. No data replacement
or real-flight study was performed during preparation. DVC remains a supported
default for later use; this command deliberately opts out and claims no DVC
lineage.

Tiny synthetic capability fits verified CatBoost CUDA and LightGBM OpenCL on
the current host. LightGBM CUDA is not compiled into the installed build, so
this preset now selects `lightgbm_gpu_backend: "gpu"` (OpenCL), not `"cuda"`.
Both boosters therefore try verified available GPU backends; forests remain
CPU-only. This is capability evidence, not a full-study runtime benchmark or
guarantee that every larger fit fits GPU memory. Weighted CPU fallback and its
attempt budget remain active. Use a fresh output directory and do not edit
source/configuration/data while running or resuming. These preparation checks
preceded the completed study; actual full-study device counts are above.

## Historical three-family study

The remaining rationale, 45-fit results and original 2,061-fit accounting below
describe the completed RF/XGBoost/LightGBM study, not the current model count.
The chronology, sampling and leakage rules also apply to the current preset.
The [generic engine](GENERIC_PROTOCOLS.md) accepts compatible per-model policies
and configurable windows, shortlists, grids, seeds and learning-curve caps.

## Why this next step

The [completed compact comparison](experiments/2026-12-06-compact/REPORT.md)
improved five-seed mean macro-F1 to 0.370–0.379 and severe recall to 39–49%,
but severe precision remained about 12% and accuracy about 51–53%. Severe average
precision was only about 0.132 against prevalence 0.0755. This is a reason to
investigate the evidence and trade-off, not a reason to assume that a larger
grid will fix false alerts.

The previous search used two seasonal windows and tuned only two
encoding/policy pairs per family. Training-row support and temporal coverage
are different questions. The new study therefore:

1. **Expands temporal evidence:** four strictly chronological, expanding 2022
   training windows span earlier and later seasons. Every candidate uses the
   same natural holdouts. Scores select a recipe; they are not unbiased tests.
2. **Keeps policy alternatives:** all three imbalance policies are screened
   again, as expressly chosen by the requester. This costs more than the
   approximately 909-fit fixed-policy alternative previously proposed.
3. **Protects encoding diversity:** promote three distinct encoding recipes per
   family, rather than allowing three policy variants of one encoding to occupy
   the whole shortlist. Each promoted encoding/policy pair receives its own
   eight-setting grid on all four windows. Retain its screened baseline if grid
   tuning regresses.
4. **Separates sample growth from recipe selection:** freeze one
   encoding/policy/parameter recipe per family on 2022 scores, then fit it at
   50k, 100k and 200k nominal training caps using the same five classifier seeds.
   Preselect 200k for export before examining 2023 results.

This is a bounded check of encoding–hyperparameter interaction among finalists,
**not** a recheck of all 48 encodings under every eventual winning parameter set.
Each promoted encoding carries its best screened policy; the grid does not
retune all three policies for that encoding. A different encoding/policy pair
could win outside this shortlist.
The eight-setting grids initially retain the compact regularization brackets.
Some old winners were at grid boundaries; that motivates a later, separately
specified targeted expansion if new temporal evidence supports it, not an
unbounded Cartesian search now.

All predictor quantities remain present. Year stays excluded because training
uses 2022 alone; PCA/LDA remain notebook-only diagnostics. Changing windows,
policy selection, shortlist and training sizes together does not establish a
single-factor cause for any change versus the old run.

## Declared temporal windows

All bounds are half-open: start included, end excluded.

| Training | Natural holdout |
| --- | --- |
| January 1–April 15, 2022 | April 16–30, 2022 |
| January 1–July 15, 2022 | July 16–31, 2022 |
| January 1–October 15, 2022 | October 16–31, 2022 |
| January 1–December 15, 2022 | December 16–31, 2022 |

Each window caps actual training rows at 10,000 and natural holdout rows at
5,000. This broadens the period represented, not the per-window fit size.
Expanding windows overlap; four-fold variability is not four independent
replications. Each holdout month has preceding training days, so categorical
month does not necessarily encounter an unseen category.

Natural/unweighted and natural/class-weighted use identical training rows;
weights are computed from training labels only. Balanced training uses unique
class reservoirs, with no synthetic/duplicated flights. Holdouts and the shared
January–September 2023 validation sample retain natural prevalence.
Actual supports and population hashes are recorded; nominal caps are not
guarantees of sufficient class support.

### How the search fits run

For one encoding/policy/parameter candidate:

1. Use the fixed training and holdout sample for window 1.
2. Fit a **fresh pipeline**, learning vocabulary, scaling, any training weights
   and classifier only from its training rows; predict its holdout rows.
3. Repeat independently for windows 2–4. Do not extend or warm-start the
   preceding model. Natural/weighted policies share 10,000 training rows per
   window; balanced training has 9,999 rows (3,333 per class). Every candidate
   uses the same 5,000 natural holdout rows for that window.
4. Rank by the **arithmetic mean of the four fold macro-F1 scores**, with the
   declared tie-breaks. This is not macro-F1 computed from pooled predictions.
5. Screen all 48 encodings/three policies per family, promote three distinct
   encodings with their best screened policies, evaluate eight settings per
   promoted pair on the same windows, and retain a screened baseline if better.
   Freeze one recipe per family before final 2023 evaluation.

Expanding dates do **not** imply nested search samples: each window has its
own deterministic reservoir. An April 20 flight qualifies for window 1's
holdout and later windows' training periods, although sampling may not select
it. This is valid chronological development; no individual fit uses its own
holdout or future rows for training.

## Larger-sample comparison and export boundary

After freezing recipe selection, each family receives seeds **42–46** at each
nominal all-2022 training cap:

| Nominal cap | Maximum exact three-class-balanced rows | Role |
| ---: | ---: | --- |
| 50,000 | 49,998 | Learning-curve reference |
| 100,000 | 99,999 | Learning-curve diagnostic |
| 200,000 | 199,998 | Predesignated export size |

Balanced quotas are limited by the available smallest class. All sizes are
samples, not training on all eligible 2022 flights. Recompute weights and fit
vocabulary/scaling independently on each actual training population. Keep the
population fixed across classifier seeds at a given size.

### How the final fits run

The final population is drawn from all eligible January–December 2022 flights,
including earlier search-holdout dates. It is separate from the four search
samples. Nestedness describes **rows, not continued model training**:

1. Deterministically shuffle the largest natural reservoir and take nested
   50k/100k/200k prefixes; balanced populations are nested within each class.
2. For each family/size, keep those rows fixed and fit five **fresh pipelines**
   with classifier seeds 42–46. Fit preprocessing on the training population
   and recompute training weights where required.
3. Evaluate every fit on the same natural 10,000-row Jan–Sep 2023 sample,
   then report five-seed mean/sample SD.

The 100k model does not continue the 50k model; the 200k model does not continue
the 100k model. Seeds change classifier randomness, not sampled flights.
**No encoding or parameter grid is rerun at these sizes.** The frozen
encoding/policy/parameters remain unchanged. Consequently, the curve measures
sample growth for the selected recipe, not its optimality at every size.
The 200k export cap remains prespecified, never chosen from validation scores.

All 45 fitted models are evaluated on **one shared natural 10,000-flight 2023
validation sample**. The smaller-size results are diagnostics, not alternative
export candidates. The full release bundle retains the fifteen 200k seed
artifacts; the selected-only bundle retains one validation-selected 200k artifact
per family. Size is never selected by these validation scores.

The natural learning-curve samples are deterministic nested subsets of the
largest natural reservoir; balanced samples are nested within each class.
The largest sample is shuffled deterministically before uniform smaller
subsamples are taken, rather than treating unshuffled reservoir slots as a
uniform prefix. The 50k point therefore is a new controlled reference, not a
byte-for-byte rerun of the historical compact final sample. Actual rows may
fall below requested caps; inspect that evidence before calling a flat curve
proof that more data cannot help. This preset requires exactly 10,000 eligible
validation rows and fails explicitly if that sample cannot be supplied.

Local outputs include:

| Path within the run | Evidence |
| --- | --- |
| `selection.json`, `training.json` | Frozen 2022 winner selection, screening/tuning traces and temporal scores |
| `learning_curve.json` | All sizes/families/seeds, actual class supports, training/validation fingerprints, full validation metrics and mean/sample SD of ranking scores |
| `diagnostics/learning_curve/models/50000/`, `100000/` | Forty smaller-size local model members, distinct from release blobs |
| `blobs/`, `validation.json`, `manifest.json` | Twenty 200k frozen members and their full-bundle audit |
| `vm-candidates/<id>/` | Four validation-selected 200k artifacts and their all-seed audit; not the smaller-size diagnostics |

Notebook runs place these inside their `finalists/` subdirectory; CLI output
uses the specified run directory directly. Blob filenames are content hashes;
byte-identical members can share physical files without reducing the number
of evaluated model/seed members.

Inspect full class reports, confusion matrices, severe precision/recall,
average precision, probability quality and actual support—not macro-F1 alone.
Five-seed mean/sample SD measures classifier randomness on fixed data, not
temporal or sampling uncertainty. Reused 2023 validation is model-development
evidence, not an independent final test. Q4 stays out of all local tuning;
VM family selection on Q4 is itself selection evidence.

## Historical three-family fit budget and runtime allowance

| Stage | Maximum CPU classifier fits |
| --- | ---: |
| 48 encodings × 3 policies × 3 families × 4 windows | 1,728 |
| 3 finalists × 8 settings × 3 families × 4 windows | 288 |
| 3 sample sizes × 5 seeds × 3 families | 45 |
| **Total** | **2,061** |

There are 549 candidate/fidelity runs and 45 final validation inference calls;
inference is not an additional classifier fit. Completed identical tasks may
reduce actual fits. Auto GPU mode must separately admit worst-case CPU retries
(3,435 fit attempts for these three families); the supplied preset is CPU-only.

The old compact run measured **975 fits in 27m46s journal elapsed**, including
646.03 seconds of timed search calls. The earlier broad-study allowance was
50–90 minutes at similar caps, plus 10–30+ minutes for larger-size diagnostics.
With 200k refits, reserve roughly **1–2 hours**, potentially longer; this is
not a benchmark or a runtime guarantee. Archive scanning, family-specific
scaling, memory pressure and shared-machine activity matter. No peak-RSS
measurement for the old compact run establishes capacity for this new one.

Caching, explicit resume, source/runtime/population identity and parent-only
journal ownership remain required. Preserve the whole run directory and all
SQLite companions. Never reuse either completed run's output directory.
Eight workers × one thread is a preset admission policy, not permission to
monopolize a shared machine or a hard RSS limit; use a reviewed lower-worker
configuration if needed.

Measure model/bundle bytes after the run before proposing a release transfer.
The larger forest artifacts need not satisfy older small-bundle size estimates.
Do not move diagnostic weights into the release blobs or enable a new storage/
publication mechanism as part of running this study.

## Run commands

From the repository root, activate the existing project environment (use its
actual path; `.venv` below is the portable setup example):

```bash
. .venv/bin/activate
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
```

For a real study, provide **only the 21 development archives** (January 2022
through September 2023) and a new output directory. Do not use a broad ZIP glob
that could include Q4. With the optional pinned DVC client installed, prefer:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-dvc-study
```

The default verifies already-restored bytes against `data/raw/bts.dvc`; it
does not fetch data. Add `--dvc-pull` only to explicitly restore the development
output first. DVC pointer/manifest/archive lineage is retained in checkpoint
identity and full/selected-only exports. Resume must retain the same source
mode and data version. A `--dry-run` remains data/network-free.
See [DVC admission and provenance](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

The notebook's existing development manifest route is:

```bash
export LAIA_NOTEBOOK_EXPERIMENT=configs/training/temporal-large.json
export LAIA_NOTEBOOK_OUTPUT_DIR=artifacts/my-temporal-notebook-study
```

Run the notebook's training/export cells with the complete development manifest.
The default notebook preset remains compact unless this override is set.
Alternatively, the currently available official archive basenames permit this
development-only CLI selection:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --data data/raw/bts/*_2022_*.zip data/raw/bts/*_2023_[1-9].zip \
  --output artifacts/my-temporal-local-study
```

The 2023 pattern selects single-digit months 1–9, not Q4 months 10–12.
The completed December7 four-model run used this explicit-input form with
`--output artifacts/temporal-four-models-2026-12-07`; that directory now
contains completed evidence and must not be used as a fresh example output.
Verify all twelve 2022 and nine 2023 development archives are present; a valid
filename match alone does not verify archive contents. For other filename
conventions provide an explicit verified development-only list.
Resume with the same input bytes,
configuration, source/runtime and output directory, adding `--resume`. Local
tracking/publication is not part of this command; any release configuration
and frozen export must be reviewed separately before VM transfer or MLflow use.

## Software verification before a real run

The focused regression suite exercises compact and temporal study behavior on
synthetic flights, not BTS model quality:

```bash
python -m pytest -q \
  tests/training/test_temporal_large.py \
  tests/training/test_compact_search.py \
  tests/training/test_validation_seed_handoff.py \
  tests/training/test_training_resume.py \
  tests/training/test_delivery.py
python -m check_jsonschema --schemafile configs/training/schema.json \
  configs/training/temporal-large.json
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
```

The last command now reports **3,738 maximum fit attempts, 60 final validation evaluations,
20 full export model members and four VM candidates** for the current preset.
It reads no flight data. The export/resume regression retains a separate
three-family synthetic fixture; generic tests cover native/intrinsic models.
For full repository regression use `python -m pytest -q`; existing optional
integration/Docker skips depend on the environment. Ruff and mypy retain the
repository's existing configuration. Do not interpret a passing software test
or artifact checksum as an approved severe-alert operating point.

### Historical three-family implementation verification — 7 December 2026

After the coding agent froze source, the final full repository regression
passed: **920 tests passed, 22 skipped**, with three existing QDA covariance
warnings, in **263.54 seconds**. Ruff passed repository-wide; mypy passed
66 source files. All ten experiment configurations passed schema and semantic
validation. CLI dry-run verified the exact 2,061-fit/45-evaluation/15-full-member/
three-candidate shape; historical compact still reports 975 fits.

Focused synthetic tests cover nested unique/class-balanced samples, encoding
diversity, forbidden protocol/size/seed changes, auto retry admission, exported-
size minima and cached path/config invalidation. An integrated fixture performs
all 45 final fits/evaluations with real lightweight classifiers, confirms one
shared validation population, training-only weights and balanced quotas, 15
export members/three VM candidates/thirty diagnostic models, and resumes after
an interruption without repeating verified fits. Its search scoring is stubbed
and its training populations are deliberately small; it is not a BTS-quality
or 200k-resource benchmark.

Both completed staged and compact full/selected-only contracts passed.
All **66 files across the two completed run directories** matched their
preservation checkpoint, with no additions/removals. The historical reviewed
release verifier passed without loading predictors.

The initial concurrent full-suite attempt failed three tests: one correctly
detected source changes during execution, one exposed an in-progress diversity
helper name error, and one had a test journal opened without explicit resume.
The latter two were corrected; source/runtime guards were retained. The final
source-frozen full suite above passes. No full BTS experiment, VM transfer,
MLflow publication, commit or push occurred.

## Completed local results and export repair

The [detailed completed-study report](experiments/2026-12-07-temporal-large/REPORT.md)
lists the actual winning features/parameters, record exclusions, per-window
class supports, three-size training populations and validation/test boundaries.

José Nuno Monsanto ran the study in
[artifacts/temporal-large-2026-12-07](../../artifacts/temporal-large-2026-12-07).
After an accidental terminal closure, explicit resume reused verified work.
The saved journal now contains **2,016 evaluated search folds, 45 final fits,
45 validation evaluations and one selection task**. All five seeds at every
size use the same natural 10,000-flight January–September 2023 population:
7,793 on-time, 1,452 moderate and 755 severe flights.

Five-seed means from [learning_curve.json](../../artifacts/temporal-large-2026-12-07/learning_curve.json):

| Nominal size | Family | Macro-F1 | Accuracy | Severe precision | Severe recall |
| --- | --- | ---: | ---: | ---: | ---: |
| 50k | RF | 0.371786 | 52.00% | 11.62% | 50.12% |
| 100k | RF | 0.371404 | 51.20% | 11.65% | 53.25% |
| 200k | RF | 0.373500 | 51.30% | 11.66% | 52.37% |
| 50k | XGBoost | 0.374336 | 52.20% | 11.93% | 40.53% |
| 100k | XGBoost | 0.380147 | 52.18% | 12.05% | 43.05% |
| 200k | XGBoost | 0.377284 | 51.59% | 11.96% | 44.11% |
| 50k | LightGBM | 0.380300 | 54.36% | 12.18% | 34.97% |
| 100k | LightGBM | 0.381703 | 53.89% | 12.07% | 38.28% |
| 200k | LightGBM | 0.386313 | 53.74% | 12.67% | 41.32% |

RF selected class-balanced training (actual counts 49,998/99,999/199,998);
both boosters selected class-weighted natural training at the nominal caps.
The predesignated 200k export selects RF seed 43 and booster seeds 42, retains
15 full members and creates three selected-only local candidates. The other
30 trained predictors remain diagnostic artifacts. Larger samples are not
uniformly better: XGBoost peaks at 100k on macro-F1. These results do not justify
choosing a new export size after seeing validation.

Relative to the earlier compact five-seed macro-F1 means
(RF 0.370414 / XGBoost 0.379397 / LightGBM 0.374122), the 200k follow-up shows
a small RF gain, a small XGBoost decrease and a larger LightGBM gain.
Severe precision still means roughly 87–88% of severe alerts are not severe.
This is reused development-validation evidence, not an independent final test
or isolated causal effect of sample size, encoding or imbalance policy.
Classifier-seed SD does not quantify temporal or data-sampling uncertainty.
The linked curve and per-seed validation evidence retain all score fields,
including AP/probability metrics and support; this table is a concise subset.

### Export failure and authorized repair

Training and evaluation finished before export failed at
2026-12-07T02:17:09.725929+00:00. The new exporter used `statistics.mean`
instead of the shared NumPy-based `mean_scores`, giving tiny inconsistent
aggregates (around 1e-16). The strict verifier correctly rejected them.
Both new aggregation paths now reuse the canonical helper; verifier equality
and checkpoint source/runtime/identity protections remain unchanged.

The requester expressly approved local repair without retraining. Postprocessing
finished at **02:35:23.529825+00:00** after checking every task checksum and
matching all 45 models/per-seed evaluations against immutable journal evidence.
Only aggregate means and dependent report hashes changed; selected seeds,
parameters, populations, model bytes and per-seed metrics did not.
Original reports, run state, checkpoint and trained-source identity are preserved
under [postprocessing/canonical-mean-2026-12-07](../../artifacts/temporal-large-2026-12-07/postprocessing/canonical-mean-2026-12-07).
The [repair receipt](../../artifacts/temporal-large-2026-12-07/postprocessing/canonical-mean-2026-12-07/repair.json)
records original/corrected hashes, 16 aggregate metric changes, all model hashes
and full/selected-only verification.

The original `run_state.json` and interrupted session remain unchanged:
**successful postprocessing is not a new successful training invocation**.
Do not issue ordinary `--resume` against this output after the source fix or
rewrite its checkpoint identity. Use the existing contract verifier to inspect
the finalized artifacts against their saved original experiment (the current
preset now selects different families):

```bash
python - <<'PY'
import json
from pathlib import Path
from laia_flights.features import load_config
from scripts.training.finalist_contract import validate_bundle

root = Path("artifacts/temporal-large-2026-12-07")
manifest = json.loads((root / "manifest.json").read_text())
validate_bundle(manifest, root / "blobs", manifest["experiment"], load_config())
print("Historical temporal bundle verified")
PY
```

Repair validation: 49 targeted tests passed; Ruff and mypy (66 files) passed.
The focused regression was checked to fail with the old helper and pass with
the fix. Its initial identical-value fixture did not expose the rounding issue;
it was corrected to use the actual varying RF accuracy sequence.
Both actual bundles and the selected-only index pass independent read-only
verification; all 66 historical staged/compact files remain unchanged.
No BTS retraining, Q4 evaluation, VM transfer, MLflow publication, commit or push
occurred during repair.
