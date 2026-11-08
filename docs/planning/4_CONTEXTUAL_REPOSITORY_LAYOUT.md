# Contextual repository layout — Stage 4

Requester **jnmonsanto**, approved 8 November 2026. This records local migration,
not a commit, deployment or new flight-quality experiment.

## Library

| Original module | Current implementation |
| --- | --- |
| `laia_flights/data.py` | `laia_flights/data/__init__.py` |
| `laia_flights/features.py` | `laia_flights/features/__init__.py` |
| `laia_flights/eda_plots.py` | `laia_flights/features/plots.py` |
| `laia_flights/feature_study.py` | `laia_flights/features/study.py` |
| `laia_flights/model.py` | `laia_flights/models/predictor.py` |
| `laia_flights/research_models.py` | `laia_flights/models/registry.py` |
| `laia_flights/experiments.py` | `laia_flights/training/representations.py` |
| `laia_flights/research.py` | `laia_flights/training/configuration.py` |
| `laia_flights/training.py` | `laia_flights/training/__init__.py` |
| `laia_flights/evaluation.py` | `laia_flights/training/evaluation.py` |
| `laia_flights/api.py` | `laia_flights/serving/api.py` |
| `laia_flights/contract.py` | `laia_flights/serving/contract.py` |
| `laia_flights/flight_identity.py` | `laia_flights/monitoring/identity.py` |
| `laia_flights/monitoring_report.py` | `laia_flights/monitoring/report.py` |
| `laia_flights/monitoring_service.py` | `laia_flights/monitoring/service.py` |
| `laia_flights/monitoring_sink.py` | `laia_flights/monitoring/sink.py` |
| `laia_flights/monitoring_store.py` | `laia_flights/monitoring/store.py` |
| `laia_flights/monitoring_transport.py` | `laia_flights/monitoring/transport.py` |

Use contextual imports in new code. The root flight application stays
[`flight_app.py`](../../flight_app.py).

### Narrow compatibility, not duplicate implementations

Trusted flight artifacts can contain old pickle class paths. Four root import
exports remain for `model`, `experiments`, `research`, `research_models`; their
classes resolve to the contextual implementations. Existing serialized artifacts
are not rewritten; newly trained artifacts use contextual class paths.

At the Stage 4 checkpoint, the notebook was intentionally unchanged. Its imports of root
`eda_plots`, `feature_study`, `evaluation` and the BTS `sha256` helper are preserved
with **temporary import-only exports**, not old CLI entry points. Stage 5 has now:

- Updated notebook imports to the contextual APIs.
- Removed the temporary plot/study/evaluation/hash import exports.
- Removed obsolete hardcoded tournaments after replacing their notebook/test
  consumers; retained feature associations, legal encoding helpers, learned
  transformers and serialized-class exports.
- Narrowed the four durable artifact exports to actually needed serialized classes.

This sequencing avoids breaking the current notebook mid-migration or advertising
its model-dependent study as the final feature-only notebook. See the
[current notebook boundary and handoff](../feature-engineering/11_FEATURE_ONLY_NOTEBOOK.md).

## Scripts

All names retain their original basename, now under the context below. Package
initializers are present. Supported commands use `python -m scripts.<context>.<name>`.
There are no permanent compatibility commands for the old flat script layout.

| Context | Moved scripts |
| --- | --- |
| `scripts/data/` | `download_bts.py` |
| `scripts/training/` | `train_flights.py`, `train_candidates.py`, `run_experiments.py` |
| `scripts/tracking/` | `mlflow_tracking.py` |
| `scripts/deployment/` | `prepare_build_context.py`, `producer_runtime.py`, `release.py`, `rollout.py`, `runner_preflight.py`, `runtime_workspace.py`, `smoke_api.py` |
| `scripts/monitoring/` | `monitoring.py`, `validate_monitoring_stack.py` |
| `scripts/fixtures/` | `train_flight_fixture.py` |

The shared engine is the configurable research and Delivery path. Stage6 adds
`scripts/training/delivery.py`; `train_candidates` is now a legacy fixed-policy
regression reference, not the automated entry point. `train_flights` remains the distinct train-only local reference
with disjoint validation; it does not promote models.

Examples:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
python -m scripts.fixtures.train_flight_fixture --output /tmp/new-flight-fixture.pkl
python -m scripts.deployment.prepare_build_context \
  --model /tmp/new-flight-fixture.pkl --output /tmp/new-runtime-context
```

These examples are not authorization for real-data training, builds or deployment.

## Tests

| Context | Basenames moved intact |
| --- | --- |
| `tests/data/` | `test_bts_acquisition.py` |
| `tests/features/` | `test_flight_features.py`, `test_feature_study.py` |
| `tests/models/` | `test_flight_experiments.py`, `test_research_experiments.py` |
| `tests/training/` | `test_chronological_training.py`, `test_training_configuration.py` |
| `tests/serving/` | `test_flight_api.py`, `test_flight_identity_api.py` |
| `tests/tracking/` | `test_mlflow_http.py`, `test_mlflow_pipeline.py` |
| `tests/monitoring/` | `test_monitoring_config.py`, `test_monitoring_integration.py`, `test_monitoring_report.py`, `test_monitoring_store.py`, `test_monitoring_transport.py`, `test_flight_identity.py`, `test_flight_label_matching.py` |
| `tests/deployment/` | `test_build_context.py`, `test_flight_fixture.py`, `test_producer_runtime.py`, `test_release.py`, `test_rollout_docker.py`, `test_rollout.py`, `test_runtime_workspace.py`, `test_workflow_policies.py` |

New [`test_migration_compatibility.py`](../../tests/models/test_migration_compatibility.py)
checks newly trained flight artifacts saved under legacy class paths for all
14 families, restored in fresh recursive runtime contexts. It checks notebook
imports without executing data acquisition/studies and validates isolated
frozen-training imports. It never loads the retired Iris binary.

## Configurations and packaging

The four files under `configs/experiments/` moved to `configs/training/`:
[`schema.json`](../../configs/training/schema.json),
[`all_models.json`](../../configs/training/all_models.json),
[`logistic_feature_grid.json`](../../configs/training/logistic_feature_grid.json),
[`unified_training.json`](../../configs/training/unified_training.json).
The schema title now describes configurable chronological training.
[`flight_features.json`](../../configs/flight_features.json) stays at its current
runtime contract path.

Module-relative repository roots and recursive source hashes are updated.
Workflow exact copy lists preserve contextual script paths, imports and current
frozen policy. Active operational docs and monitoring Compose commands use new
paths. Original evidence, reports, chronological logs and the notebook stay intact.

Runtime context copies only recursive Python source, with nested relative paths,
not caches/docs/credentials. Default-deny rules admit package directories and
Python modules. Monitoring image and overlay copies retain context directories
rather than flattening same-named modules. All these are **local source changes**:
no new image built/published, no VM rollout or runtime capacity claim.

## Exact retirements

Removed the unchanged, approved Iris-only files:

- Root `app.py`.
- Root `train.py`.
- `scripts/train_fixture_model.py`.
- Historical `model_data/model.pkl` binary (never deserialized).
- Root `test_api.py`: eight Iris-only endpoint tests, discovered after source
  retirement and removed with **separate explicit approval**. Flight API tests
  remain intact in `tests/serving/`.

No directory or historical document was deleted. `model_data/model.pkl` remains
the **generated trusted flight artifact path** used by Docker, Compose, checksums
and release verification. A fresh model must be supplied to context preparation.
No credentials or unrelated dirty content were removed.

Stage 5 (feature-only notebook) was subsequently approved and completed locally.
Stage 6 (selectable Delivery/runtime integration) was subsequently approved and
verified locally; see [the current integration](../cicd/7_CONFIGURABLE_DELIVERY.md).
Commit, push, VM and external writes remain independent.

## Final local verification

After all five approved retirements: **640 tests passed, 6 opt-in skipped** in
159.30s. Seventeen new migration checks cover every registered model family,
notebook imports, exact retirements and isolated frozen-workspace imports.
Both relocated temporary localhost MLflow integration tests passed separately.
Ruff, mypy (53 configured files), schemas, editor diagnostics and scoped whitespace
checks passed. Pinned actionlint/ShellCheck validated all four workflows.

The notebook SHA-256 remains
`327dddc9e64a082fa37704c38f5611782ade82f5f75307dfe787da37a7b3b321`.
These are synthetic/local compatibility checks, not new BTS quality results,
image-build evidence or deployed VM verification.
