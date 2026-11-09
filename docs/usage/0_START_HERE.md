# Using LAIA: start here

Created 8 November 2026 for jnmonsanto. These are **current instructions**, not
proof of a live deployment. Commands are examples for an authorized operator;
reading this guide does not authorize an AI to train, deploy or write remotely.

## Choose a task

| Goal | Entry point |
| --- | --- |
| Understand the whole project | [Root README](../../README.md) |
| Change models, dates, clocks, scaling, seeds or grids | [Configuration guide](1_CONFIGURATION.md) |
| Inspect raw features or evaluate procedures | [Notebook and training guide](2_FEATURES_AND_TRAINING.md) |
| Serve a trusted predictor or test the batch contract | [Serving guide](3_SERVING.md) |
| Find library/scripts/tests/docs and old document paths | [Organization guide](4_REPOSITORY_AND_DOCUMENTATION.md) |
| Track/register/release/monitor | [Operations and troubleshooting](5_OPERATIONS.md) |
| Run the requested logistic encoding/PCA/LDA release comparison | [Baseline Delivery](6_BASELINE_DELIVERY.md) |
| Review historical findings, rather than today's commands | Numbered topic folders and [rename map](documentation-renames.tsv) |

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
