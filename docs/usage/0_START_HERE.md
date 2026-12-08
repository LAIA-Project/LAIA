# Using LAIA: start here

> Current local training: [compact encoding/imbalance search](../model-development/COMPACT_SEARCH.md), with 975 CPU fits and five final seeds. Earlier baseline/staged examples below retain their historical or release-specific scope; local exports do not automatically replace reviewed release configuration.


Created 8 November 2026 for jnmonsanto. These are **current instructions**, not
proof of a live deployment. Commands are examples for an authorized operator;
reading this guide does not authorize an AI to train, deploy or write remotely.

## Choose a task

| Goal | Entry point |
| --- | --- |
| Understand the whole project | [Root README](../../README.md) |
| Understand implemented workflow gates, artifact identities and rollback limits | [Current CI/CD architecture](../cicd/2_CICD_SUMMARY.md) |
| Change models, dates, clocks, scaling, seeds or grids | [Configuration guide](1_CONFIGURATION.md) |
| Run exhaustive derived-feature combinations with joint chronological search | [Joint ablation guide](../model-development/DERIVED_FEATURE_ABLATIONS.md) |
| Inspect raw features or evaluate procedures | [Notebook and training guide](2_FEATURES_AND_TRAINING.md) |
| Serve a trusted predictor or test the batch contract | [Serving guide](3_SERVING.md) |
| Find library/scripts/tests/docs and old document paths | [Organization guide](4_REPOSITORY_AND_DOCUMENTATION.md) |
| Track/register/release/monitor | [Operations and troubleshooting](5_OPERATIONS.md) |
| Run the requested logistic encoding/PCA/LDA release comparison | [Baseline Delivery](6_BASELINE_DELIVERY.md) |
| Review historical findings, rather than today's commands | Numbered topic folders and [rename map](documentation-renames.tsv) |

**8 December architecture update:** local studies create reviewed frozen
exports; the current automated VM1 Delivery only evaluates them on DVC Q4 and
publishes the exact winner. The older `scripts.training.delivery` commands and
Stage 6/7 examples below describe the retained training engine, not the current
workflow entry point. Production runs on a reviewed main push, not manual
dispatch. Consult the current architecture before using historical release
instructions or treating a local model as adopted.

## Environment

Use the tested **Python 3.10** runtime. From a clean new checkout:

```bash
git clone --branch develop git@github.com:LAIA-Project/LAIA.git
cd LAIA
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-flight-dev.txt
python -m pip check
```

If a checkout/environment already exists, inspect it instead of replacing it.
Windows activation is `.venv\Scripts\Activate.ps1`. Use the selected environment's
Python for all commands; an existing project's environment may have a different
name. `requirements-flight-dev.txt` includes notebook/development tooling;
`requirements-dev.txt` is the smaller software-test dependency closure.

| Manifest | Purpose |
| --- | --- |
| [requirements.txt](../../requirements.txt) | Pinned inference/model CPU runtime |
| [requirements-experiments.txt](../../requirements-experiments.txt) | Runtime plus training-config schema validation |
| [requirements-dev.txt](../../requirements-dev.txt) | Software tests/lint/types/schema tools |
| [requirements-flight-dev.txt](../../requirements-flight-dev.txt) | Notebook and full development environment |
| [requirements-tracking.txt](../../requirements-tracking.txt) | Optional MLflow SDK; not required by API serving |
| [requirements-monitoring.txt](../../requirements-monitoring.txt) | Monitoring web/service runtime |

Install optional tracking/monitoring manifests only for those tasks.
All 14 supported model families are CPU-based; XGBoost/LightGBM native runtime
requirements are included in the training/serving image. Linux needs `libgomp1`
for these families; the supplied images install it.

## Safe first checks

These validate configuration without reading BTS data, fitting or accessing MLflow:

```bash
python -m scripts.training.delivery \
  --training-config configs/training/baseline_delivery.json --dry-run
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

Expected fit upper bounds are 26 and 925 for the current examples. If a configuration
changes, trust its new dry-run output, not this historic number. A valid plan is
not proof of enough chronological class support or RAM for an actual fit.

## Boundaries

- Only information available before scheduled departure may be a predictor.
  Actual arrival delay is a training outcome, never an API predictor.
- Runtime model/config pairs must come from **trusted training**. Joblib/pickle
  loading executes code; never load the retired Iris artifact or downloaded models
  of unknown provenance.
- Notebook evidence does not adopt a shortlist/config automatically. Editing
  training JSON does not change a deployed model.
- Shared GitHub/MLflow/VM operations need specific authorization and real evidence.
  Stages 1–6 are tested locally; Stage 7 is a commissioning plan, not VM acceptance.
- Read [AGENTS.md](../../AGENTS.md), [memory rules](../MEMORY_RULES.md) and
  [project state](../memory/PROJECT_STATE.md) for team attribution/authorization.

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
admission is not a hard RSS/VRAM cap. `accelerator: "auto"` probes XGBoost/LightGBM,
serializes GPU fits and falls back to CPU when unavailable; forest and PCA/LDA
remain CPU. GPU builds/drivers are optional and separate from CPU serving.
Auto-mode budgets include a possible additional CPU attempt for each booster fit;
unchanged safety caps still block the full exhaustive workload. `execution.json`
records device/concurrency/cache evidence; resolved backend/thread identity must
match on resume. No GPU speedup or real hardware transfer has been verified.
See [resource, resumption and accelerator details](../model-development/DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).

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
