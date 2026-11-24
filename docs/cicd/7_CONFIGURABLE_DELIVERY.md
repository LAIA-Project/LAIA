# Configurable Delivery and exact-winner runtime admission

Requester **jnmonsanto**, Stage 6 approved8 November2026. Implemented and tested
locally; no workflow published/dispatched, shared MLflow/VM modified or image pushed.

## Current selection policy

Delivery now runs the same [shared training engine](../model-development/0_CONFIGURABLE_TRAINING.md)
as configurable experiments. It does not hardcode logistic/profile/scaler or
select a lucky sampling seed. The notebook remains feature-only.

Explicit requester decision: **if no quality minima are configured, choose the
best complete candidate even below80% delayed-flight precision**. The earlier
80% was an example, not a required value. Use `selection.minimum: {}` to declare
no minima. Configured minima still gate the equal-fold/equal-seed aggregates.
Missing selection configuration is different from explicitly empty minima.

Development ranking uses aggregate macro-F1 across every declared seed and outer
fold to select one best complete recipe per configured family. Each champion
gets a development-only final search/refit; all are frozen before Q4 is read.
The same full/capped eligible Q4 population then ranks finalists by macro-F1.
Delay precision, severe recall and name break exact ties in both stages. Precision/recall,
severity/confusion matrices and subgroup support remain visible in reports.
Missing/incomplete candidate procedures cannot win; completed alternatives can
win despite recorded failures elsewhere. Resource/refit/registration failures or
no eligible candidate block packaging. No probability scores are invented for
probability-less classifiers.
Q4 is historically inspected selection/validation data, not an independent test.
No Q4 fitting, hyperparameter search or threshold tuning occurs. Configured
minima apply to development aggregates and Q4 scores. A family without a complete
eligible champion blocks selection rather than silently disappearing.

## Select the configuration

Set repository variable **`LAIA_TRAINING_CONFIG`** to a checked-out, regular,
non-symlink JSON basename such as `configs/training/baseline_delivery.json`. The path must
match `configs/training/[A-Za-z0-9_.-]+.json`; no traversal, remote config URL or
silent default. This documentation does not authorize setting the variable.

[`baseline_delivery.json`](../../configs/training/baseline_delivery.json) is a bounded starting
example (no notebook export), not a claim of a newly best model:

- Fixed logistic `max_iter1500`, numeric/categorical/cyclic date × clock, robust scaling, scheduled arrival
  included and five projections (45 procedures, at most 676 fits).
- Three sampling seeds42–44, fixed classifier42, explicit final-refit42.
- Pooled pre-Q4 development, five outer folds,10,000 retained rows per split.
- Search disabled; explicit empty quality minima; exports enabled.
- `selection.q4_comparison: {"seed":42}`: full eligible Q4, no cap.
-26 maximum fits (25 outer+one final refit), explicit `max_fits1000`.

Edit/copy an example through a reviewed source change to choose all/subset of
14 model families, date/clock/scaler alternatives, whole-source exclusions,
PCA/LDA scope/count,
per-model grid/no-grid and seed counts5/10/20. Delivery requires
`export_models:true`, pooled development, explicit `selection.metric/minimum`,
`selection.q4_comparison`, and `resources.max_fits`
even without search. Existing research examples with export false are not
deployment-ready without these explicit changes. Enabled search adds inner/final
fit counts; use dry-run first:

Omit `q4_comparison.max_rows` for full Q4, as in the current baseline. Add a
positive cap (for example10,000) to evaluate one reproducible shared reservoir
sample instead. `seed` is required; null/zero/negative caps are invalid. Fit
planning reserves each model family's final search/refit; Q4 inference/storage
adds cost beyond these fits.

### Optional fold-local source selection

The notebook automatically exports a versioned `feature-selection-policy.json`
with exploratory rankings and data/source/configuration provenance. To enable
it, commit the reviewed compatible artifact under `configs/training/` and set
`feature_selection.policy_path` to its exact repository path. Then set repository
variable `LAIA_FEATURE_SELECTION_POLICY` to the same value. When a config opts
in, the workflow rejects an unset/different path, symlinks, missing or
untracked artifacts; it explicitly copies the validated artifact and schema
into the isolated training directory and passes `--feature-selection-policy`
to `scripts.training.delivery`. Supplying this argument when selection is
disabled also fails.

The absent config setting preserves the existing candidate list. With selection,
each recipe also gets a selector counterpart, ranked/recomputed inside every
inner training split; top-1…top-8 raw sources are searched with model parameters.
All eight source groups must remain available, so `drop_sources` is rejected.
Set the required `resources.max_feature_selection_tests` and budget the expanded
`max_runs`/`max_fits`; dry-run reports complete upper bounds and fails rather
than silently extending a cap. Q4 remains frozen from source scoring/tuning.
Policy checksum, source score curves/frequencies and provenance are logged to
MLflow with the exact selected config.

```bash
python -m scripts.training.delivery \
  --training-config configs/training/baseline_delivery.json --dry-run
```

Export-enabled configurations (all shipped files except `baseline_delivery.json`) need the explicit artifact
argument (it is rejected when the configuration sets `enabled: false`):

```bash
python -m scripts.training.delivery \
  --training-config configs/training/delivery.json \
  --feature-selection-policy configs/training/policies/feature-selection-policy.json \
  --dry-run
```

No flight data read, tracker creation or registry mutation occurs in dry-run.
Real execution requires data/new output and authenticated MLflow settings plus
`MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME`, `LAIA_RELEASE_ID`. The workflow
supplies exact tested `LAIA_SOURCE_SHA`. No quality threshold is read from old
`MODEL_MIN_*` or `MODEL_SELECTION_MODE` environment variables.

## Delivery sequence and artifacts

1. Admit only successful same-repository CI for push to develop and checkout its
   exact tested SHA. Verify configured names/path and authenticated MLflow API.
2. Copy exact shared packages, training/tracking CLI files, dependency manifests,
   feature JSON, schema and selected training JSON into a marked isolated directory.
3. Build an owned job-scoped CPU training image from
   [`deploy/training/Dockerfile`](../../deploy/training/Dockerfile). It installs
   pinned model/schema/tracking dependencies and native `libgomp1`; no notebook,
   test suite, credentials or whole-checkout COPY enters the image.
4. Run configuration/model/dependency/fit-budget dry-run **before BTS acquisition**.
5. Fetch all24BTS2022–2023archives; run the shared nested/fixed engine under
   existing4CPU/4GiB/pid limits. Config controls sample/seed/search/projection.
6. Log candidate/outer/inner reports, select each family's development champion
   and search/refit each using pre-Q4 data only. Freeze every finalist before
   opening Q4 outcomes; stream one shared full/capped Q4 population to compare
   them. Register only the exact best finalist, with no post-Q4 retraining.
7. [`delivery.py`](../../scripts/training/delivery.py) verifies winner status,
   eligibility/name, model/config/report checksums and registered reference,
   then copies exact `selected/` bytes to root packaging paths. No extra refit.
8. Prepare the default-deny recursive serving context with the exact fitted
   configuration. Existing workflow build/push and release chain are unchanged
   in permission/trigger scope; **they were not executed remotely in this stage**.
9. Upload complete run evidence: `experiment.json`, `summary.json`, `ranking.csv`,
   seed/candidate reports, `selected/` model/config/report, root model/config/report,
   `mlflow.json`. Preserve failures, inner search and final parameters. Owned
   job training containers/image and workspace have scoped cleanup.
   Include `finalists/<model>/`, `q4-comparison.json` and Q4 counts/role/hash.
   The temporary full-population JSONL is excluded from upload; source archives/
   hashes and explicit cap/seed permit reproduction. MLflow logs all finalist
   reports/Q4 scores but registers only the selected bundle.

The source `configs/flight_features.json` remains a local frozen baseline input.
Its active profile is not edited by selecting a model. The engine creates the
selected deterministic recipe, includes its actually fitted settings in the
predictor's configuration and exports that exact JSON for serving.

## Staging and runtime identity

All model families use the same pinned CPU serving dependencies.
[`Dockerfile`](../../Dockerfile) installs native `libgomp1`; serving runs as
UID10001 and does not import optional MLflow clients.

New candidate manifests carry both model and **feature-config file** SHA-256.
Staging checks those exact image bytes plus source revision, runs `/classify`,
performs existing persistent-service/cleanup/record gates, then approves only the
matching MLflow version. Registry tags bind release/source/model/config bytes.
Historical records without config checksum retain their prior compatibility path;
new Delivery always supplies it. No alias lookup chooses a model for packaging.
Production promotion still uses the same immutable staged image/source-tree
chain, not a retrain. Nothing here changes remote protections or grants rollout.

## Verified local evidence and limits

- Final software suite **688 passed/21 opt-in skipped in195.29s**.
- Actual owned runtime-only image **all14 families passed in53.65s**: trusted
  synthetic PCA/model/config bundles, nonroot/read-only/network-none,1CPU/1GiB,
  ordered batch/single/offline parity and invalid input400. Images removed.
- Owned actual training image isolated-copy/native/schema/MLflow/all14 factory
  import and26-fit dry-run acceptance **1 passed in99.56s**. Image removed.
- Actual temporary localhost MLflow **2 passed in61.17s**, including configurable
  nested Delivery exact bytes and Staging config/model/version alias match.
- Focused Delivery/registry/workflow tests61 passed; lint/types/schema/editor and
  pinned actionlint/ShellCheck validated all four workflows.

Two initial container failures are recorded honestly: synthetic fixture directory
permissions blocked UID10001, corrected only for those fixtures; training image
initially omitted declared schema dependency, corrected to install
requirements-experiments. Neither failed run is success evidence.

These fixtures do not measure real model utility, RAM, fit latency or inference
capacity on the VM. Array/fit bounds are not hard native timeouts; between-fit time
checks do not interrupt a native fit. Training schema/data valid folds and
resource gates can still reject a real all-model grid. Native Debian library
resolution is not a bit-identical OS package lock; Python base/model requirements
remain pinned. Default-branch workflow publication, runner/network acceptance,
shared MLflow/PostgreSQL/VM health and real BTS workload commissioning remain
separately authorized Stage7/operational work.

The old `train_candidates.py`/fixed policy remain **legacy regression references**
for unchanged historical artifact/Staging tests, not supported automated Delivery
entry points. `train_flights.py` remains the distinct local train-only baseline.

## Staged-versus-deployed model warning — 10 November 2026

The Deployment workflow (push to `main`) now warns, before rolling out, when the staged model scored below the model currently deployed. It never blocks: the release is deployed either way. The earlier idea of failing Delivery before the image build was dropped.

- **Comparison:** the staged version's logged `q4_selection.macro_f1` against that of the version holding the MLflow `production` alias. Both must have been scored on the same Q4 population, checked through the `laia.q4_population_sha256` version tag written at registration.
- **Warning:** a worse score, a missing metric, a different Q4 population or an unreachable MLflow produces a `::warning::` annotation on the run; the step is `continue-on-error`. No `production` alias (first deployment) or the same version already deployed produces no warning.
- **`production` alias:** the new step "Record deployed model version in MLflow" sets it, and tags the version `laia.status=production-deployed`, only after the rollout and the production monitoring check both succeeded, and only for a release that passes the same chain and registry-lineage checks as the `staging` alias. A failure of this step is itself non-blocking but leaves the next comparison stale.
- **Limits:** Q4 already influenced model selection, so this is a regression hint, not an unbiased proof. The `production` alias does not exist until one release has been deployed with this change, so the first run after merge compares nothing. The Deployment workflow now needs `vars.MLFLOW_TRACKING_URI` and the MLflow secrets on the production runner. Implemented in `scripts/tracking/mlflow_tracking.py` (`warn-regression`, `approve-production`) and covered by `tests/tracking/test_promotion_gate.py`; not yet run against the real MLflow server or the production runner.
