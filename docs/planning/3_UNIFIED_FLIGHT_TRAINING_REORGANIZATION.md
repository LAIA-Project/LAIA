# Unified flight training and repository reorganization

Requester: **jnmonsanto**. Request: 7 November 2026, 23:27:18 UTC.
**Stage 1 only: read-only inventory and proposal. Implementation is not approved
by approval of this document.**

## Requested outcome

- Feature-focused notebook, without a model/encoding/hyperparameter tournament.
- Configuration-driven chronological evaluation of feature encodings, no
  projection/PCA/LDA, all models or a selected subset, and optional grid search.
- Configurable repetition counts/seeds, including 5, 10 or 20.
- One shared training/selection engine for local research and VM Delivery.
- Log candidate evidence to MLflow; select and register the exact winning recipe
  and refitted artifact; Staging and production serve the matching pipeline.
- LightGBM plus the existing model families; clarify LDA versus Fisher LDA.
- Contextual package/script/test folders and removal of verified Iris-only code.
- Preserve flight API, monitoring, acquisition, release provenance, rollback,
  credentials, historical records and unrelated working-tree changes.

## Verified current implementation

Read-only inspection covered current source paths, runtime entry points, workflow
references, model factory, research runner, MLflow client, notebook cells and
legacy Iris files. No training, deserialization, notebook execution, source edit,
move or deletion occurred in Stage 1.

1. `configs/flight_features.json` defaults to `categorical_robust`.
   `model.fit_baseline` routes that profile to fixed logistic/robust fitting.
   `scripts/train_candidates.py` admits only that production recipe. This is the
   previous approved freeze, not the newly requested multi-model policy.
2. Research has 12 classifier names, date/clock/scaler/arrival grids, numeric/full
   PCA/LDA and explicit sampling seed lists, but **no hyperparameter grid search**.
   It never publishes a model or writes MLflow. LightGBM is absent.
3. `fisher_lda` currently uses scikit-learn `LinearDiscriminantAnalysis`.
   `lda` currently denotes a preprocessing projection, not a second classifier.
4. `scripts/run_experiments.py` owns fold fitting/ranking; `train_candidates.py`
   separately owns production fold fitting/tracking. Shared library code currently
   imports a script for chronological fold helpers. These are consolidation targets.
5. The notebook has 21 output-free cells. It includes exploratory distributions,
   correlations and associations, then a fixed-logistic encoding tournament and
   ablations. Those model-comparison cells must move to the evaluation runner.
6. `flight_app.py` serves a serialized `FlightPredictor`; Docker already runs the
   flight app, not Iris. The serving requirements do not include optional XGBoost.
7. Build contexts copy only top-level Python modules. The default-deny Docker
   ignore rules allow only top-level package modules. Nested reorganization would
   break packaging unless those rules and context builders are updated together.
8. Workflow commands, exact script-copy lists, Compose import strings, tests,
   configuration lookup paths and lineage hashing assume the current flat layout.
9. The tracked historical `model_data/model.pkl` was **not loaded**. Its packaged
   path is also used for newly trained flight artifacts, release checks and Compose.
   Removing the historical file must not remove that runtime artifact contract.
10. Existing tests include flight API/model serialization, monitoring, BTS,
    workflow provenance, resource ownership/cleanup and rollback. These are flight
    safeguards, not disposable Iris tests.

Initial Git observation: branch `codex/mlflow-actions`, HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; 26 modified tracked paths,
72 untracked paths, no staged work and no non-H index flags.
This is a dirty shared checkout. No switch/reset/stash is proposed.

## Proposed contextual layout and migration map

The following are **proposed destinations**, not files already moved.
Keep root `flight_app.py` as the operator/container entry point.

| Destination context | Current files to consolidate or move |
| --- | --- |
| `laia_flights/data/` | `data.py`, acquisition/eligibility helpers |
| `laia_flights/features/` | `features.py`, `eda_plots.py`, train-only associations/feature diagnostics extracted from `experiments.py` |
| `laia_flights/models/` | predictor contract from `model.py`, registry/classifiers from `research_models.py`, model adapters |
| `laia_flights/training/` | folds/metrics currently imported from scripts; representation pipelines from `experiments.py`/`research.py`; unified search, evaluation, selection and lineage |
| `laia_flights/serving/` | `api.py`, `contract.py` |
| `laia_flights/monitoring/` | all six `monitoring_*.py` modules plus `flight_identity.py` |
| `scripts/data/` | `download_bts.py` |
| `scripts/training/` | one evaluation CLI replacing duplicated `run_experiments.py`/`train_candidates.py`; local training entry point only if it has a distinct supported role |
| `scripts/tracking/` | `mlflow_tracking.py` |
| `scripts/deployment/` | `prepare_build_context.py`, `release.py`, `rollout.py`, `runner_preflight.py`, `runtime_workspace.py`, `producer_runtime.py`, `smoke_api.py` |
| `scripts/monitoring/` | `monitoring.py`, `validate_monitoring_stack.py` |
| `scripts/fixtures/` | flight-only `train_flight_fixture.py` |
| `tests/data/` | `test_bts_acquisition.py` |
| `tests/features/` | `test_flight_features.py`, relevant feature-study/diagnostic tests |
| `tests/models/` | classifier/projection/serialization portions of research and experiment tests |
| `tests/training/` | unified runner, grid/no-grid, seed and selection tests |
| `tests/serving/` | `test_flight_api.py`, relevant identity API and contract tests |
| `tests/tracking/` | `test_mlflow_pipeline.py`, `test_mlflow_http.py` |
| `tests/monitoring/` | monitoring and flight identity/label matching tests |
| `tests/deployment/` | build context, flight fixture, producer runtime, release, rollout, runtime workspace and workflow policy tests |
| `configs/training/` | shared validated model/feature/search/seed/evaluation configuration; explicit Delivery configuration |
| `notebooks/` | existing notebook rewritten in place as feature exploration |

Use package `__init__.py` files and explicit package imports. Avoid permanent
compatibility wrappers for every old command; update supported callers/docs in the
same stage. Temporary migration wrappers, if necessary, need an explicit removal
point. Preserve stable serialized-class import paths for deployed artifacts using
a narrowly scoped compatibility export or document a coordinated retraining cutover.
Do not make serving unable to load its current trusted flight model mid-migration.

### Exact Iris deletion candidates

| Path | Evidence / condition |
| --- | --- |
| `app.py` | Iris-era `/predict` and `/predict_batch`; import-time joblib loading. Not the current Docker entry point. |
| `train.py` | Explicit `load_iris` training. |
| `scripts/train_fixture_model.py` | Runs the legacy `train.py`; distinct from flight fixture trainer. |
| `model_data/model.pkl` | Historical tracked artifact, referenced as Iris by current flight entry-point comments; do not deserialize to prove its content. Remove only the tracked legacy file after approval, preserving the directory/path contract for generated flight artifacts. |

Also update `mypy.ini` legacy file inputs and legacy-only narrative references.
Do not delete historical documents/logs or credentials. Final reference checks
must cover all supported executable surfaces before deletion. No blanket recursive
deletion of `model_data`, tests, scripts or packages.

### Consolidation candidates, not immediate deletions

- `feature_study.py`: preserve deterministic date/clock recipe generation and
  relevant leakage/encoding tests in the feature/training libraries. Retire its
  fixed-logistic comparison engine after the unified engine replaces it.
- `experiments.py`: preserve association helpers, learned transformer and shared
  predictor functionality; retire the duplicate hardcoded tournament afterward.
- `research.py`, `research_models.py`: become the unified configuration/pipeline/
  registry implementation, not discarded merely because their names say research.
- `run_experiments.py`, `train_candidates.py`, `train_flights.py`: consolidate
  duplicate evaluation policy while preserving useful CLI and fixture contracts.
- Existing study reports and notebooks' historical evidence files remain evidence.

## Model semantics requiring a decision

**LightGMB is interpreted as LightGBM**, subject to confirmation before adding the
dependency and classifier adapter.

Fisher's discriminant projection and Gaussian LDA are related and often produce
equivalent discriminant subspaces under shared covariance assumptions. Proposed:

- `lda` classifier: Gaussian generative LDA with configured priors/covariance
  solver and optional supported shrinkage.
- `fisher_lda` classifier: an explicitly specified Fisher projection followed by
  a declared classifier, such as nearest centroid in discriminant space.
- `representation.kind: lda`: supervised feature projection before any chosen
  classifier, independently configurable.

The second option is genuinely a pipeline with different decision rules, **not
two aliases for the same scikit-learn estimator advertised as separate models**.
Requester approval of the exact Fisher decision rule is required.

All model families remain available by registry name; use an explicit model list
for subsets and a validated `all` expansion if desired. Probability-less models
retain valid classification metrics; no fabricated probabilities for MLflow.
Serving supports all families, but still deploys one selected complete pipeline
per release, not necessarily an ensemble.

## Evaluation, optional search and seed policy

Proposed policy:

1. Notebook produces an attributable feature shortlist and legal-input contract,
   not a claim of universally optimal features from associations alone.
2. Configurations declare feature subsets, date/clock representation, scaler,
   PCA/LDA scope/components, model parameters and per-model `search.enabled` /
   `param_grid`. Disabled search evaluates the explicit fixed parameters.
3. For comparable generalization evidence, perform **nested chronological
   validation** when search is enabled. Inner folds tune hyperparameters on each
   outer training partition; outer later-date folds evaluate the tuned procedure.
   No vocabulary/scaler/projection/covariance fit uses outer validation labels.
4. Without search, evaluate fixed configurations on the same outer date folds.
5. Rank complete candidate procedures by configured aggregate macro-F1 across
   folds/seeds, retaining precision/recall/confusion matrices and subgroup support.
   Selecting among many outer scores still induces selection optimism; do not call
   the winner's selection score an unbiased independent final-test result.
6. Repeat with explicit seed list or deterministic `seed_count` + base seed.
   Separate reservoir sampling seeds from estimator seeds; document whether the
   latter stay fixed or vary. Never select the luckiest seed's fitted artifact.
7. Final hyperparameters are selected on the approved development population using
   chronological search, then the exact recipe is refitted once with a configured
   final seed. Seed repeats do not implicitly authorize an ensemble.
8. MLflow logs candidate/seed/fold/search lineage. The runner chooses and registers
   the completed winner; MLflow stores results and model versions.
9. Delivery packages its exact selected config/model/dependencies. Staging admits
   matching lineage/image/model and approves that version. Production stays a
   separate reviewed promotion, without retraining.

Q4 has already been inspected historically: no further feature/model/search/seed
selection on Q4 and no pristine-holdout claim. “Tests on the VM” here means model
development evaluation jobs, distinct from software unit/integration tests.
This newly requested selectable-model Delivery policy supersedes the old fixed
logistic freeze **only after the implementation stage is expressly approved**.

Grid search must be available for every registry entry, but non-tunable models may
use an empty grid or disabled search. Do not invent meaningful hyperparameters for
mathematically fixed estimators. Mahalanobis covariance choices can be declared
explicitly rather than modifying its mathematics silently.

## Notebook boundary

Retain acquisition/eligibility counts, class distribution, missingness, legal
availability/leakage checks, raw feature distributions, temporal/subgroup variation,
numeric/categorical associations, correlation/redundancy and assumption plots.
Make train-only provenance and uncertainty explicit. Export a reviewed shortlist/
feature artifact with rationale and hashes.

Remove in-notebook encoding/scaler model tournaments, PCA/LDA model selection,
hyperparameter grids, MLflow registration and deployment. Correlation or p-values
alone must not automatically discard a useful feature or establish a best model.
Model-dependent feature ablations belong to the evaluation engine; the notebook
may consume their saved evidence later with its provenance, not rerun them silently.

## Runtime and cross-cutting changes

- Update Docker/context recursion/default-deny rules for nested packages while
  excluding docs, caches, data, Git and credentials.
- Include supported winning-model dependencies in serving; decide full pinned
  all-model runtime versus selected-model manifests before implementation.
- Keep optional MLflow/training clients out of API-only import paths.
- Update workflow copy lists/commands/cache paths, Compose import strings,
  `Path(__file__)` roots, source hash recursion, tests and operational docs.
- Bound nested-CV fit counts, SVD/covariance memory, CPU/thread counts and timeout;
  a 20-seed all-model grid is not automatically safe on the current 4 GiB cap.
- Add explicit dry-run fit/time-budget estimates and fail before data reads when
  declared bounds are exceeded. No resource-limit guarantee from array shape alone.
- Preserve `/classify`, input order, class order, batch parity, unseen categories,
  monitoring identity, event transport, release checksum chains and rollback.

## Approval-gated implementation stages

| Stage | Deliverable | Approval boundary |
| --- | --- | --- |
| 1 (this document) | Inventory, proposed structure, deletion list, open design decisions | Read-only inspection/docs only |
| 2 | Agree LDA/Fisher definition, seed/search/selection semantics, runtime dependency strategy; implement validated shared config/model registry and LightGBM | No moves/deletions/notebook/VM writes |
| 3 | Unified chronological engine, optional grid search, seed aggregation, local artifacts and MLflow adapter | Synthetic/local temporary-service tests only |
| 4 | Contextual moves, caller/path/serialization compatibility updates, approved Iris deletion | Show exact path changes; preserve historical records and dirty work |
| 5 | Feature-only notebook rewrite and smoke validation | No real BTS execution unless separately approved |
| 6 | Delivery/Staging/runtime packaging integration; all-model inference acceptance | Local tests/builds only within explicit authorization; no remote deployment |
| 7 | Final evidence, resource commissioning plan and safe commit proposal | Commit/push/PR/VM actions independently authorized |

After each stage: report changed paths, validation, failures, remaining decisions
and preserved work, then stop for next approval. If implementation reveals a
material design change or incompatible deployed artifact, stop before proceeding.

## Validation plan

Use synthetic datasets to test every registry family and explicit LDA/Fisher
semantics, grid/no-grid, model subsets, 5/10/20 seed expansion, fold containment,
inner/outer leakage boundaries, final refit rules, probability capability and
serialization/offline/API parity. Validate matrix fit counts and invalid/missing
configs without running a large real-data search.

Regression-test acquisition, monitoring, release identity, staging alias, rollback
and clean resource ownership. Validate schemas, lint, types, notebook outputs and
workflow shell. All-model runtime load/predict checks must use newly trained trusted
fixtures; never load the legacy pickle or promote synthetic models to the real VM.

Local passing tests do not establish VM capacity or successful Actions deployment.
No new software tests were run for this documentation-only Stage 1.

## Stage 2 completed locally — 7 November 2026

Requester **jnmonsanto** approved separate Gaussian `lda` and Fisher projection
plus equal-prior nearest-centroid classification, variable sampling seeds with
fixed classifier randomness and an explicit final-refit seed, and shared pinned
CPU model dependencies. Stage 2 implements those definitions; it does not
implement the unified search/selection engine.

- Registry now contains 14 families including distinct LDA/Fisher and LightGBM.
  Fisher supplies classifications, not artificial probabilities. Previously saved
  Gaussian estimators remain unchanged; older `fisher_lda` JSON must use `lda`
  to retain its old meaning.
- Schema accepts explicit sampling seeds or deterministic `seed_count/base_seed`,
  fixed `classifier_seed`, `final_refit_seed`, `inner_folds` and per-model
  `search.enabled/param_grid`. Sampling count 5/10/20, bounded expansion, conflicts,
  model subsets and grid keys are validated. Fixed seed reaches estimator factories
  and optional research refits use the explicit final seed.
- CPU XGBoost 3.1.2 and LightGBM 4.6.0 live in shared runtime requirements.
  CPU device guards reject GPU requests. LightGBM's adapter preserves class order,
  native probabilities and the resolved inference thread budget without warning
  suppression. Native container libraries and all-model Delivery admission remain
  Stage 6; no container/VM readiness is claimed.
- [`unified_training.json`](../../configs/training/unified_training.json)
  demonstrates four models and optional grids. Dry-run: 20 seed/candidate runs,
  100 outer fits and 825 planned inner fits, explicitly reporting that search
  execution is unavailable. Enabled search is rejected before data/output work;
  disabled search continues fixed-parameter research evaluation.
- All-model fixed example: 70 recipes, 350 seed/recipe runs, 1,750 outer fits
  and 350 optional research refits. Synthetic regression tests execute the
  one-seed 70-recipe matrix, not a real five-seed BTS tournament.

Validation: full Python 3.10 suite **606 passed, 5 opt-in skipped**. Afterwards,
the final LightGBM inference thread-budget fix passed all **75 affected tests**.
Whole-repository Ruff, mypy (60 files), all three experiment schemas and dependency
consistency passed. An earlier full run had one test-setup failure: seed settings
had been inserted in the wrong fixture; corrected setup then passed the full suite.
The first targeted run's 68 upstream LightGBM feature-name warnings were eliminated
through equivalent fitted-booster inference, not filtered or ignored.

No files moved/deleted; notebook unchanged; frozen Delivery selection unchanged.
No new real-flight training, commit, push, remote write, VM action or container
build. Existing dirty/staged/index state preserved. **Stage 3 awaits separate
approval** for the shared nested chronological engine and MLflow adapter.

## Stage 3 completed locally — 8 November 2026

Requester **jnmonsanto** approved continuation at 2026-11-07T23:57:03.311+00:00.
The shared library engine and optional MLflow adapter are now implemented:

- New `laia_flights/training.py` owns bounded planning, fixed/nested chronological
  evaluation, complete-seed ranking, optional configured minimum quality metrics,
  final development re-search/refit and exact artifact export.
- The research CLI delegates to that library instead of duplicating fold logic.
  Chronological fold and delay-metric helpers now live in shared evaluation and
  are reused by frozen Delivery without changing its recipe/selection policy.
- Every tunable family passed real synthetic multi-value grid tests plus disabled
  search; mathematically fixed MDC/Mahalanobis use enabled empty grids without
  invented hyperparameters. All inner fit populations and date windows were
  checked against actual outer training boundaries. PCA/LDA scopes retain the
  existing fold-fitted implementation and 70-recipe synthetic matrix coverage.
- Candidate procedures rank only after every declared seed/fold completes;
  optional thresholds apply to equal-fold/equal-seed aggregates. No project
  precision/recall thresholds were invented: omitted policy means no minima.
- Enabled search requires explicit `max_fits`. Planning includes outer, inner,
  final-search upper bound and one refit. Optional elapsed-time checks happen
  between fits, not hard OS/native timeouts; no VM capacity guarantee is claimed.
- Intentional export change: `export_models` now exports **one aggregate winner**
  at `selected/`, not per-seed models. Its final sample and classifier use
  `final_refit_seed`; the final development grid keeps `classifier_seed` fixed.
  Final config/hash reflect the actual fitted settings, not the earlier recipe.
  Fit/seed/threshold/registration failures never substitute a seed artifact.
- Explicit opt-in MLflow adapter logs seed/outer/inner/search lineage and candidate
  run IDs, then registers only the exact winner. No alias change or deployment
  is triggered by this adapter.

Validation: **631 passed, 6 opt-in skipped** in the full Python 3.10 suite;
affected engine/research/config/frozen-MLflow tests **120 passed**. Actual temporary
localhost MLflow tests passed for both shared nested selection/registration and
the unchanged frozen artifact/Staging-alias roundtrip; final config-hash assertion
was separately verified against the real service. Ruff, mypy (62 files), three
experiment schemas and dependency consistency passed. A prior focused run had
one error-message compatibility assertion failure; five-fold wording was restored
without changing date boundaries. No failing result is counted as passing evidence.

See [the detailed training guide](../model-development/0_CONFIGURABLE_TRAINING.md)
for configuration, exact algorithm, outputs, fit-count formulas, gates and limits.
No real BTS experiment, actual VM operation, container build, workflow dispatch,
remote write, commit/push, file move/deletion or notebook rewrite occurred.
Existing dirty work/staged/index state was preserved. **Stage 4 awaits separate
approval** for contextual moves, serialization/caller compatibility and the exact
previously inventoried Iris retirements; Stages 5–6 remain separately gated.

## Stage 4 completed locally — 8 November 2026

Requester **jnmonsanto** approved `next` for contextual migration. The additional
root Iris-only `test_api.py` retirement received separate explicit approval after
its obsolete trainer import blocked collection.

- Moved 59 library/script/test files into functional packages; moved research
  configuration files to `configs/training/`. See the
  [actual layout and compatibility policy](4_CONTEXTUAL_REPOSITORY_LAYOUT.md).
- Updated active callers, module commands, workflow isolated-copy lists, package
  roots, recursive source lineage, default-deny runtime contexts and monitoring
  image/overlay directory copies. Frozen Delivery selection is unchanged.
- Preserved fitted-class loading through legacy module exports, verified for all
  14 model families using newly trained synthetic fixtures in fresh runtime-only
  subprocesses. No historical pickle was loaded.
- Removed exactly five approved Iris-only paths: root `app.py`, `train.py`,
  `test_api.py`, `scripts/train_fixture_model.py`, historical `model_data/model.pkl`.
  Generated trusted flight models still use the established artifact path.
- Notebook bytes remain unchanged. Temporary notebook import exports and its
  still-consumed tournament helpers remain until Stage 5 replaces the consumers.

Final validation: **640 passed, 6 opt-in skipped in 159.30s**. The count excludes
eight retired Iris endpoint tests and includes 17 new migration tests. Separately,
both actual temporary localhost MLflow roundtrips passed after relocation
(51.93s). Ruff, mypy (53 configured files), configuration schemas, editor
diagnostics and scoped whitespace checks passed; pinned actionlint/ShellCheck
passed all four workflows. Earlier failed collection and obsolete workflow
assertion are recorded, not counted as successful validation.

No real BTS training, VM action, image build/publication, workflow dispatch,
commit, push or external mutation occurred. Existing work and index flags were
preserved; nothing staged. **Stage 5 awaits separate approval** for feature-only
notebook rewriting and retiring its obsolete consumers/temporary exports.
Stage 6 selectable-model Delivery/runtime admission remains separately gated.

## Stage 5 completed locally — 8 November 2026

Requester **jnmonsanto** approved `continue` at00:41:09.863+00:00 after Stage4.
The notebook is now training-only descriptive feature evidence, with availability,
exclusive population exclusions/overlapping field audits, all-feature plots,
exploratory associations/FDR/effect sizes, Spearman redundancy and monthly/
airline/origin class proportions with support. It exports exact evidence/provenance
and an optional manually reviewed raw-feature shortlist, not a model configuration.
No classifier/scaler/PCA/LDA/search/MLflow fit or predictive validation remains.

- Sampler explicitly withholds validation before eligibility/labels in train-only
  mode; default training/validation sampling and reservoir seeds remain unchanged.
- Shared batched extraction/association helpers live in the feature context.
  Removed fixed feature tournaments, univariate model AUC and unused model plots.
- Removed four previously planned temporary notebook import exports; narrowed
  durable legacy modules to fitted classes, preserving serialized learned state.
- Dedicated frozen fit preserves robust/logistic/seed42/max_iter1500 and matching
  exported config until Stage6. Tagged feature schema now includes source-supported
  ordinal_day and the actual contextual implementation path.

See [the complete notebook guide](../feature-engineering/11_FEATURE_ONLY_NOTEBOOK.md).
Final suite **663 passed/6 opt-in skipped in166.82s**, including real synthetic
notebook execution, explicit future-label/no-fit tripwires, complete review/
shortlist guards, all14-family legacy loading and unchanged training/API/monitoring
contracts. Actual temporary localhost MLflow checks **2 passed in61.35s**;
Ruff/mypy49/schema/editor/scoped whitespace passed. Configurable CLI dry-run925
fits unchanged. Earlier658 full and108/89 focused results precede final acceptance.

No real BTS run/new winning-feature claim, VM action, image build, workflow
dispatch, external mutation, staged change, commit or push occurred. Historical
evidence and existing dirty work retained. **Stage6 awaits separate approval**
for selectable-model Delivery/Staging/runtime integration. Remote operations,
VM workloads and Git writes retain independent permission gates.

## Stage 6 completed locally — 8 November 2026

Requester **jnmonsanto** approved `ok proceed` at00:59:13.139+00:00. Clarified
quality policy: if no minima are configured, select the best complete procedure
even below the earlier80% delay-precision example. No numerical gate invented;
explicit configured minima remain enforced.

- Delivery now requires a reviewed checked-out training JSON, export enabled and
  explicit selection/fit budget. It dry-runs before acquisition in an owned pinned
  CPU training image, invokes the shared engine/MLflow adapter, and packages only
  the exact registered aggregate winner; no fixed profile/model/scaler assertion.
- Added bounded5-seed fixed-logistic delivery example,26 fits; all14/subsets,
  encodings/scalers/arrival/PCA/LDA/grids/seed counts use the same schema/engine.
- Exact model/config byte checks tie root exports to selected artifacts, candidate
  manifest, Staging image and MLflow version before alias approval. Historical
  candidate compatibility is retained; new Delivery always emits config checksum.
- Runtime/training images include native libgomp1. Training installs model/schema/
  tracking manifests, not dev notebooks. CI tests notebook dependencies, schemas
  and all14-family actual-image inference. Owned local test images removed.
- Local frozen baseline and old frozen trainer remain clearly labeled regression
  references; the workflow uses configurable Delivery, not the old trainer.

Final software **688 passed/21 opt-in skipped in195.29s**; actual serving image
**14 passed53.65s**; actual isolated training image imports/preflight **1 passed
99.56s**; actual temporary localhost MLflow **2 passed61.17s**. Focused61 checks,
Ruff/mypy50/schema/editor/scoped whitespace and pinned actionlint/ShellCheck passed.
Initial synthetic mount permission and missing jsonschema training-image failures
were fixed and rerun, not counted as passes. See
[complete integration/commissioning guide](../cicd/7_CONFIGURABLE_DELIVERY.md).

No BTS experiment/winner-quality claim, remote workflow publication/dispatch,
image push, shared MLflow/VM mutation, staged change, commit or push occurred.
Resource caps/native imports/synthetic inference do not establish real VM
capacity. **Stage7 awaits approval** for final commissioning/evidence/safe commit
proposal; each commit/push/PR/VM/remote operation requires separate authorization.

## Stage7 documentation and safe proposal complete — 2026-11-08 — jnmonsanto

Approved prompt `ok move on to stage 7`. Delivered
[commissioning/resource/evidence plan](../cicd/8_UNIFIED_TRAINING_COMMISSIONING.md),
[exact commit proposal](5_UNIFIED_TRAINING_COMMIT_PROPOSAL.md) and
[path scope](UNIFIED_TRAINING_COMMIT_SCOPE.tsv).
Fresh four-config dry-runs verify26/925/900/1751 fit budgets; no data/tracking/fits.
Existing Stage6 test/image/MLflow evidence retained, no new real performance claim.
Current main push triggers production; default-branch workflow bootstrap and
capacity must be deliberately commissioned under separate authorization.
Exact message/branch/destination/files are proposed only. Older separate records
excluded and preserved; checkout intentionally remains dirty, index empty.
Stages1–6 local implementation and Stage7 plan are complete. No source edit,
fetch/commit/push/PR/settings/VM/deployment occurred in Stage7. Next actions require
the specific independent approvals described in the proposal.
