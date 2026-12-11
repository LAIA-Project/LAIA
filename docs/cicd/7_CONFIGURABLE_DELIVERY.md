# Configurable Delivery and exact-winner runtime admission

> Notebook default: [compact search](../model-development/COMPACT_SEARCH.md). Latest completed comparison: [categorical follow-up](../model-development/experiments/2026-12-08-categorical/REPORT.md). The [7 December mixed study](../model-development/experiments/2026-12-07-four-models/REPORT.md), not the categorical follow-up, is explicitly prepared as the reviewed default frozen bundle below.

> **Architecture reconciliation, 11 December 2026 — `final-steps`, `264dc08`:**
> [implemented CI/CD source map](2_CICD_SUMMARY.md) describes the four checked-out
> local workflow definitions, identities, artifacts and failure semantics.
> Current Delivery verifies reviewed frozen bundles and performs Q4 inference;
> it does not run the historical Stage 6 training/configuration procedures below.
> The current limits are 480 workflow minutes, 4 CPU/`4g`/256 PIDs for inference.
> These are checkout facts, not confirmation of published workflow definitions
> or new VM/registry commissioning. Production model-regression comparison and
> alias update are nonblocking; forwarding verification is local, not a
> cross-host delivery proof.

The checked-out release is the four-model **mixed-feature** bundle, not the
categorical follow-up or operational cascade. Later operational candidate,
history-seed and disabled-workflow records on `feat/probabilistic-delay-features`
are separate evidence, not the implementation of this branch. Fresh parent-
supplied GitHub evidence below confirms mixed-release Q4/Staging and current
manual disabling of Delivery/Deployment. No VM or live MLflow was inspected.

**Reading order:** the frozen-bundle and DVC sections below are current source
behavior. All sections headed **Historical** retain the earlier rationale and
commands only. In particular `LAIA_TRAINING_CONFIG`,
`LAIA_FEATURE_SELECTION_POLICY`, Stage 6 minima and `scripts.training.delivery`
are not inputs/steps of the current `2_delivery.yml`. Their presence in the
repository does not mean this release refits models.

Historical requester **jnmonsanto**, Stage 6 approved8 November2026. Implemented and tested
locally; no workflow published/dispatched, shared MLflow/VM modified or image pushed.

## Verified mixed-release Q4 and Staging — 8 December 2026

Provenance: parent session's **11 December, approximately 13:22–13:26 WET**
read-only GitHub inspection, including JSON inside successful Delivery's
`training-report` ZIP artifact **16190499919**, without loading model weights.

[Delivery 48111304768](https://github.com/LAIA-Project/LAIA/actions/runs/48111304768)
succeeded December 8 at 16:52 UTC; the report selects **`extra_trees`**.
All four frozen finalists used the same **1,725,357 eligible Q4 rows**:

| Model | Macro-F1 | Severe precision | Severe recall | Accuracy |
| --- | ---: | ---: | ---: | ---: |
| ExtraTrees | **0.351930** | 6.7438% | 33.6454% | 57.4862% |
| LightGBM | 0.348256 | 7.1576% | 30.0696% | 55.9990% |
| CatBoost | 0.340721 | 6.4055% | 33.2546% | 54.3147% |
| Balanced RF | 0.328222 | 6.2301% | 43.6503% | 50.3086% |

Rounded display values are from supplied report JSON. These are Q4
**model-selection** metrics, not an independent final test. ExtraTrees wins
macro-F1, but severe precision remains low; successful release checks do not
imply a satisfactory quality threshold was met.

Candidate artifact **16192527180** binds source
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, tree
`67173a1b75e3919455309712a08002b4f0189209`, successful develop CI
**48102274074**, MLflow `flight-delay-model` version **13** /
run `6f12f60f8cc64fc29ce3d68ffa1a14ea`, and image
`ghcr.io/laia-project/laia/ml-flask-app@sha256:5788c08b5fd2802b68dc687b66974e28ec226908425c95a2261211d602ab2424`.
Predictor SHA-256:
`a3eba2c29b6a741227b310350e2fa45879ef3cdeebcc816db5d03bd88c9fab07`.

[Staging 48114740458](https://github.com/LAIA-Project/LAIA/actions/runs/48114740458)
succeeded at 17:09 UTC. Earlier
[Deployment 48107944920](https://github.com/LAIA-Project/LAIA/actions/runs/48107944920)
failed at 16:36 UTC at **Find staged release with identical content**,
before that successful Delivery/Staging. No newer Deployment was found among
the inspected latest runs. This verifies Q4 and Staging, **not successful
production rollout**, today's running model or current MLflow aliases.

At the December 11 inspection, default branch was `main`; CI/Staging records
were `active`, Delivery/Deployment `disabled_manually`. Legacy
`2_continuous_delivery.yml`, `3_continuous_staging.yml`,
`4_continuous_deployment.yml` registry records also showed `active`, which
alone establishes no execution. This evidence supersedes pending mixed-release
Q4 statements; the separate later operational-cascade Q4 remains unrun.

## Reviewed frozen-bundle input — 7 December 2026

The current [Delivery workflow](../../.github/workflows/2_delivery.yml) accepts
any bundle supported by the existing local exporter, schema, model runtime and
strict frozen-artifact verifier. This is not support for arbitrary pickle files
or unknown classifier types. José Nuno Monsanto chose the **reviewed Git
checkout** route; external uploaded/VM-directory admission is not implemented.

Repository variable **`LAIA_FINALIST_MANIFEST`** selects a repository-relative
regular manifest, default `configs/finalists/manifest.json`. Both
[PR contract CI](../../.github/workflows/1_ci.yml) and Delivery use it. The
manifest must be tracked and source model/audit paths must remain inside the
checkout without symlink ancestors or traversal. Its embedded experiment is
the reviewed configuration, checked against current shared features, schema,
baseline catalog, recipes, parameters, seeds, scores and file hashes. No
hard-coded family, selected seed or experiment preset is required.

### Adopt an export

**Adoption recorded 8 December; present in `final-steps` at `264dc08` — @jnmonsanto:** the default
`configs/finalists/` now contains the December 7 mixed-feature study's four
validation-selected models: LightGBM42, CatBoost44, ExtraTrees45, BalancedRF46.
The older logistic/tree default and its ten weight files are removed from the
current directory, not from Git history. Exactly four blobs total 118,523,897
bytes (113.03 MiB); the largest is 77,266,349 bytes, below ordinary GitHub's
100 MiB per-file limit. Audits/manifests add storage beyond predictor bytes.
No categorical-study weight or local learning-curve diagnostic is included.

Manifest seed policy `best_validation` and scope `selected_only` preserve all
five-seed evidence per family; `validation.json` and `selection.json` hashes
bind that evidence. `experiment.json` matches the embedded completed experiment.
Full original study directories remain unchanged. The existing CI/Delivery
defaults select this bundle without variable/workflow changes; explicit
`LAIA_FINALIST_MANIFEST` overrides still take precedence.

The bundle is now present in this branch's committed source; the original
preparation alone was not remote-run evidence. The dated section above now
establishes successful mixed-release Delivery/Staging.
PR CI checks the frozen contract; enabled Delivery requires successful develop-push
CI after integration. Original training used local ZIPs, not DVC provenance;
Delivery's separately versioned Q4 DVC fetch remains unchanged. No direct VM
transfer, registry publication, variable mutation or deployment is established
by local adoption.

1. Preserve the completed local run. In a separately authorized release change,
   copy a **trusted** exporter bundle to a reviewed Git directory. Prefer
   `vm-candidates/<bundle-id>/` for `best_validation`: include manifest,
   `validation.json`, `selection.json` and `blobs/` together. Do not copy
   checkpoints, cached data, credentials or a whole run indiscriminately.
2. Legacy version2 requires every declared seed blob; its historical
   validation-hash metadata does not require an otherwise unused audit file.
   Full version3 requires every seed blob and audit; full temporal exports also
   require learning-curve evidence and every referenced diagnostic artifact.
   Selected-only temporal exports deliberately omit those local diagnostics.
3. Use ordinary Git blobs, not LFS pointers: checkout has `lfs: false`.
   Larger models can exceed ordinary-Git hosting limits; check sizes rather
   than assuming the historical sub-megabyte bundle size applies.
4. Use the default reviewed path, or separately authorize setting
   `LAIA_FINALIST_MANIFEST` to the adopted manifest's relative path.
   Local artifact paths are examples only; ignored/uncommitted local results
   are not available in the tested CI/Delivery checkout.
5. Review and merge through the existing gates. The mixed temporal release is
   locally prepared as above; do not infer a successful push, PR/check, VM run,
   model registration or image publication from that preparation.

Read-only local preflight (no data, fitting or model deserialization):

```bash
python -m scripts.training.prepare_frozen_bundle \
  --manifest configs/finalists/manifest.json --check
```

### Automated preparation and execution

Delivery admits only successful same-repository develop-push CI and checks out
that exact SHA. It builds the existing pinned inference environment from an
isolated source/config context, then runs
[prepare_frozen_bundle.py](../../scripts/training/prepare_frozen_bundle.py)
with the checkout mounted read-only and network disabled. Strict validation of
the complete source occurs before staging or Q4 acquisition. A fresh isolated
destination receives checksum-verified copies and an explicit matching
`experiment.json`; preparation neither fits nor deserializes predictors.
The isolated runtime includes both baseline catalogs and the feature schema.
The workflow-policy regression prepares the actual reviewed bundle from the
same workspace copy commands; an opt-in Docker check also uses the Delivery
image. Local validation does not establish a successful remote Delivery.
For `workflow_run`, the workflow definition comes from the default branch
(`main`), even though it checks out the tested develop SHA. Changes to the
Delivery workflow must therefore reach `main` before a new Delivery uses them;
the existing staged-tree and reviewed release gates still apply.

For `best_validation`, a validated full export is staged as selected-only.
All-seed validation/selection audits remain intact, but nonselected weights and
learning-curve diagnostics do not enter VM inference. Legacy retains all seeds.
The complete prepared directory is mounted at `/frozen:ro`, keeping audit files
beside `blobs/` for runtime revalidation. The evaluator receives explicit
manifest, blobs and experiment paths. It loads exactly the frozen selected
artifact per family (all members for legacy), performs inference on the common
DVC-backed eligible Q4 population, logs candidates and registers only the exact
winner. No encoding/hyperparameter/seed search or retraining occurs on the VM.
Existing tracking/data-version tags and serving/release-lineage gates remain.

Local fixture/contract verification is not live VM/MLflow commissioning.
Q4 selects the winning family, so its scores are model-selection evidence,
not an independent final test.

### DVC-backed Q4 admission and lineage

The DVC change from PR #42 is retained by the generic frozen-bundle workflow:

1. CI validates source, configured manifests and frozen artifact checksums
   without pulling real BTS archives. Delivery checks out the exact successful
   develop-push CI SHA, so its Q4 pointer is versioned with the tested source.
2. After frozen-bundle verification, the runner must provide DVC **3.67.1**.
   The workflow adds the runner's user-local executable directory to `PATH`,
   overrides remote `vm1` locally to `/srv/laia/dvc-store`, and runs
   `dvc pull data/raw/bts_q4.dvc`. No development dataset pull or BTS website
   fallback is part of this step.
3. October, November and December filenames come from the restored
   `data/raw/bts_q4/manifest.json`; required files must exist. DVC checks the
   versioned object hashes. The dataset is mounted at `/data:ro` and the
   prepared frozen bundle at `/frozen:ro`.
4. The `.dir` MD5 from the checked-out pointer is passed as `LAIA_DATA_VERSION`.
   [frozen_delivery.py](../../scripts/training/frozen_delivery.py) records
   `laia.q4_dvc_md5` on every finalist's MLflow run and the registered winning
   model version. `laia.q4_population_sha256` separately identifies the
   evaluated population; it is not the DVC directory hash.

The release JSON schema is unchanged: follow its tested source commit to the
pointer and its MLflow reference to the data-version tag. DVC manages data,
not frozen-model blob admission or model registration. No `dvc repro` training
DAG or automatic retraining is introduced.

Runner provisioning, store/group permissions and the historical data restore
record are in [the DVC setup guide](../dvc/0_SETUP_AND_USAGE.md#how-delivery-uses-it).
Its pending VM1/VM3 commissioning items are not satisfied by local tests or
by merely merging these files. Do not install clients, change remotes on a VM,
restart runners or dispatch Delivery without the required authorization.

## Historical release boundary — 6 December 2026

The notebook/CLI now supports local
[joint derived-feature search](../model-development/DERIVED_FEATURE_ABLATIONS.md).
The new opt-in experiment does not automatically replace the release config or
model bundle. For a release, the reviewed experiment must match
`configs/training/notebook.json` and a fresh frozen finalist manifest/blobs.
Joint exports bind the selected fixed parameters across all five seeds;
Delivery verifies the complete recipe/config/bytes and performs Q4 inference,
then tracks/registers the winner. No local joint `--track`, automatic publication
or deployment is introduced. Existing frozen-bundle compatibility is retained.

Training can now use a bounded run-scoped cache. It is not packaged as cache
files or required by exported inference: each predictor retains its fitted
transforms, with no cache object/path dependency. Original frozen-bundle contract
checks remain applicable. Local `cache.json` reports are diagnostic and do not
authorize model publication, VM writes or a release.

## Historical Stage 6 selection policy — 8 November 2026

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

## Historical training-on-Delivery configuration (Stage 6)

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

## Historical Stage 6 Delivery sequence and artifacts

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
