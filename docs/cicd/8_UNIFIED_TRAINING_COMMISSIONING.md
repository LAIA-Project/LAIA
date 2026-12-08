# Unified flight training: evidence and commissioning plan

> **Current CI-grounded architecture, 8 December 2026:** see
> [the implemented workflow map](2_CICD_SUMMARY.md) and
> [frozen-bundle Delivery](7_CONFIGURABLE_DELIVERY.md). The Stage 7 evidence and
> VM-fitting workload estimates below remain dated history. Current VM1
> Delivery performs frozen inference only (480-minute workflow,
> 4 CPU/`4g`/256-PID containers); it does not execute those training plans.
> Completed local BTS studies and historical monitoring commissioning have
> their own evidence; this old checklist is not proof of their current absence
> or of a new release. No new commissioning was run for this revision.

> Current local training: [compact encoding/imbalance search](../model-development/COMPACT_SEARCH.md), with 975 CPU fits and five final seeds. Earlier baseline/staged examples below retain their historical or release-specific scope; local exports do not automatically replace reviewed release configuration.


Stage7 requester **jnmonsanto**, approved8 November2026. This is a documented
plan and local evidence consolidation, **not** operational authorization or a
claim of a commissioned VM/GitHub release.

## Evidence boundary

**6 December software update:** local
[joint-search implementation](../model-development/DERIVED_FEATURE_ABLATIONS.md)
adds fixed parameter-grid candidates, exact fit planning and per-family/seed
frozen export through notebook/CLI. Synthetic round trips and regression checks
are local evidence only. Full BTS execution, fresh joint release artifacts and
VM commissioning remain unverified. The Stage 7 evidence below is historical;
its nested-search workload formulas do not describe the new opt-in protocol.

The subsequent run-scoped cache implementation has synthetic equivalence,
invalidation and leakage-boundary tests; it does not establish a real-data speedup
or hardware/RSS capacity. Benchmark cache hit rates/eviction and total RSS before
increasing experiment limits. Verified local joint-search resumption is implemented; bounded local workers and optional booster GPUs are now implemented.

| Surface | Verified local evidence | Still not established |
| --- | --- | --- |
| Config/model/search/seed engine | Shared chronological inner/outer fitting, complete-seed ranking, fixed/search and14 families covered by tests | Real BTS optimum, cost or generalization for the expanded model set |
| Feature notebook | Synthetic full execution, no classifier/PCA/LDA fit, future-label tripwires, source output-free and manual shortlist guards | New real-data feature-review conclusions |
| Software | Stage6 final688 passed/21 opt-in skipped; Ruff/types/schema/editor/actionlint/ShellCheck passed | Passing hosted checks on a committed proposal |
| CPU serving image | Actual nonroot/read-only/network-none14-family inference acceptance; synthetic PCA/model/config artifacts | Real VM peak memory, latency, throughput or statistical eligibility |
| CPU training image | Actual isolated copies/schema/MLflow/native all-model imports and26-fit dry-run | Successful real multi-seed/grid run under shared VM constraints |
| MLflow | Two actual owned temporary localhost roundtrips, selected bytes and exact version/config/model Staging approval | Live VPN routing/auth, shared PostgreSQL/artifact store/restore behavior |
| Publication | Source/artifact checks and job-scoped cleanup tested locally | GitHub variables, workflow publication, runner installation, GHCR push, staging/production rollout |

Detailed algorithms and results are in
[configurable training](../model-development/0_CONFIGURABLE_TRAINING.md),
[feature notebook](../feature-engineering/11_FEATURE_ONLY_NOTEBOOK.md) and
[Delivery integration](7_CONFIGURABLE_DELIVERY.md). Counts above are retained
validation evidence, not rerun software tests for this documentation-only stage.
No local synthetic artifacts should be promoted to shared model serving.

The five-seed historical logistic study remains exploratory: best aggregate
categorical/categorical/robust macro-F1 was0.318135, with only2/5 seed wins and a
0.000079 margin. It does not establish the best representation for14 families.
Previously inspected Q4 is non-pristine. **Policy update requested by jnmonsanto,
8 November2026:** Delivery now selects one development champion per family and
uses Q4 to select among frozen finalists. This supersedes the earlier blanket
no-Q4-selection policy, not the prohibition on Q4 fitting, recipe/grid/seed/
threshold tuning or pristine-holdout claims. Q4 scores are selection/validation
results, not independent final-test evidence. The baseline uses full eligible Q4;
optional `selection.q4_comparison.max_rows` caps a shared sample. See current
[baseline instructions](../usage/6_BASELINE_DELIVERY.md). Historical Stage7
software/workload evidence below predates this behavior and is not its validation.

## Prespecified workloads and resource ladder

Fresh Stage7 CLI dry-runs verified the shipped files without data reads/fits or
tracking creation:

| Config | Procedures | Seeds | Outer fits | Inner fits | Final search upper bound | Refit | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_delivery.json` | 45 | 3 | 675 | 0 | 0 | 1 | **676** |
| `unified_training.json` | 4 | 5 | 100 | 825 | 0 | 0 | **925** |
| `logistic_feature_grid.json` | 36 | 5 | 900 | 0 | 0 | 0 | **900** |
| `all_models.json` | 70 | 5 | 1,750 | 0 | 0 | 1 | **1,751** |

Only `baseline_delivery.json` is already admitted as a Delivery example. The others need
explicit selection/minima/export/max_fits changes as applicable before automated
release: all-model example lacks explicit selection and max_fits, logistic
feature grid does not export, unified sample does not export. No file was changed
to enlarge its workload in Stage7.

For fixed70-procedure all-model experiments, holding the same five outer folds:
10 seeds imply3,500 outer fits+one refit;20 imply7,000+one. A hypothetical
14-model ×36 date/clock/scaler recipes ×5 representations matrix is2,520
procedures:5/10/20 seeds imply63,000/126,000/252,000 outer fits before grids.
These are arithmetic illustrations, **not approved workloads or VM estimates**.
Current max_runs bounds reject such expansion unless deliberately revised.

For candidate procedures indexed by c, sampling seeds S, outer folds O, inner
folds I and enabled grid sizes Gc:

- Outer fits: `S * O * C`.
- Inner fits: `S * O * I * sum(Gc)`; disabled search contributes zero.
- Export adds at most `I * max(Gc)` for final search and one final fit.
- Increasing sample size changes cost without changing fit count.

Delivery currently caps training at4CPU/4GiB/256pids/90 workflow minutes. Staging
smoke/serving uses1CPU/1GiB. These are ceilings, not a guarantee that the VM has
headroom. The256MiB dense-array allowance does not bound complete process RSS:
one-hot dimensions, covariance/SVD workspaces, native libraries, copies and
classifier state can dominate. One-hot cardinality and kernel/covariance methods
need particular attention. The sampler cap bounds retained rows, not raw scan
time; repeated seed/final scans increase I/O.

Recommended progression, each real execution requiring separate authorization:

1. Review the exact config and no-minima/quality policy; agree real-data budget.
2. Read-only VM tool/storage/headroom observation under existing tracking and
   staging load. Existing runner preflight tests basic capacity/storage only
   (including a stale Iris error string); it does **not** certify all-model4GiB
   capacity. Do not change VM quotas/tools/permissions while merely inspecting.
3. Start the26-fit example on a bounded, explicitly recorded development sample,
   not the1,751-fit all-model grid. Measure total scan/fit/refit/tracking time,
   peak RSS, OOM/exit status, dimensions and inference latency/support.
4. Pilot a small prespecified family/projection subset and meaningful bounded
   grids. Native warnings/failures remain visible. Do not silently swap algorithms
   or select partial folds to obtain a successful run.
5. Set conservative max_runs/max_fits and measured time estimates before expanding.
   Budget all-model benchmarking separately from routine release training.
6. Expand seed count/sample only with recorded evidence and approval. Preserve
   fixed classifier seed and explicit final seed; do not choose a lucky seed.

`max_seconds` checks occur between fits; they cannot stop an active native fit.
Workflow/container limits may kill a process without its final report. No hard
RAM/timeout guarantee, minimum headroom target, p95 SLA or20-seed authorization
is invented here. Owners must agree quantitative VM/service acceptance limits.

## Authorization-gated publication and commissioning sequence

| Gate | Required decision/evidence | Authorization boundary |
| --- | --- | --- |
| Safe commit | Exact message, file list, preserved exclusions, task branch; fresh local state/flags and approved logging cutoff | Separate explicit local commit approval |
| Remote refresh | Fetch/read current develop/main refs and incoming logs; assess conflicts/default-branch source | Fetch authorization; integration is separate |
| Push | Existing approved commit, exact origin task-branch destination; never push to develop/main directly | Separate explicit push approval |
| PR/checks | PR into develop, required checks and another team member's approving review | PR creation/merge independent |
| Bootstrap | Deliberate workflow definition synchronization and shared-job timing | Each disable/enable, settings write and merge requires specific approval |
| Config/network | Set reviewed LAIA_TRAINING_CONFIG; verify scoped auth/VPN from host/container | Specific GitHub write/VM inspection authorization |
| Real Delivery | Successful same-repository **push CI** and exact tested SHA/run/attempt; permitted data/workload | Explicit real-training/operational permission |
| Staging | Model/config hashes, image digest/revision, exact MLflow run/version; smoke/deploy/cleanup/record/alias evidence | Specific shared rollout authorization |
| Production | Reviewed main promotion with exact staged source tree/digest, monitoring/rollback readiness | Separate production operation approval |

**Current local production source is automatic on push to main**, unlike older
manual-only commissioning descriptions. The Stage6 diff only changes contextual
commands; it does not disable that trigger. A main workflow-sync merge can therefore
attempt production admission/rollout. Do not follow the old Iris/manual bootstrap
instructions as if current. Any proposed temporary disabling or trigger change
needs explicit authorization; none was performed here.

Delivery/Staging `workflow_run` definitions depend on default-branch publication.
Merely merging source/config into develop may not run the new definitions.
Do not trigger jobs with a throwaway commit, dispatch a manual CI and call it an
accepted push event, or merge source trees to manufacture matching release
evidence. Refresh remote state before proposing the actual bootstrap operations.

The current branch is `codex/mlflow-actions`, with HEAD and **local snapshot**
origin/develop both `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. No Stage7 fetch
occurred; no live branch/review/check/default-main claim follows. The branch tracks
origin/develop, so any authorized push must use an **explicit task-branch target**,
not an unqualified `git push`.

## Evidence to retain during later authorized operation

- Config/source/schema/dependency hashes, row/exclusion/class support, sampling/
  classifier/final seeds, scope and exact fit plan.
- Every candidate/seed/outer/inner/grid failure, date boundary and metric; aggregate
  ranking/gate violations, final-search settings and exact selected artifact bytes.
- CI/Delivery/Staging run URLs/IDs/attempts, exact Git source SHA/tree, immutable
  GHCR digest, candidate/staging chain and matching registered MLflow version.
- Runtime health, batch/single parity, unseen categories, actual label/interface
  compatibility and airline/origin support.
- VM resource/latency observations and concurrent-service health; container
  ownership cleanup; persistent staging replacement/rollback outcome.
- Monitoring producer spool, configured tokens/CA metadata only, shipper forwarding,
  delayed-label match and alias/image/version continuity. Existing M04/M07/M09
  operational findings remain unless separately verified.

Never copy credentials/raw flight data into shared logs/PRs. Do not claim a
failure-free transaction between Docker rollout and MLflow alias writes: a
registry outage can leave staging healthy but publication blocked. Do not promote
an eligible empty-minima model as meeting80% precision or a production quality SLA.

## Stage7 outcome

Commissioning is **planned, not executed**. Software implementation through
Stage6 is validated locally. Commit proposal/scope are available in
[the proposal](../planning/5_UNIFIED_TRAINING_COMMIT_PROPOSAL.md) and
[exact path inventory](../planning/UNIFIED_TRAINING_COMMIT_SCOPE.tsv).
No source change, new real model selection, dependency installation, VM action,
remote mutation, staging, commit or push was performed in Stage7.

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
