# Unified flight training: evidence and commissioning plan

Stage7 requester **jnmonsanto**, approved8 November2026. This is a documented
plan and local evidence consolidation, **not** operational authorization or a
claim of a commissioned VM/GitHub release.

## Evidence boundary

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
