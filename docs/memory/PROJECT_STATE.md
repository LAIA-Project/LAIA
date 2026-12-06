# Current project state

## Local sync checkpoint — 2026-12-06 — jnmonsanto

Fetched `origin`, fast-forwarded local `main` to `b341b4c`, and created local
`feat/model-training-configuration` at `origin/develop` (`2993b54`). The fetched
commits changed no files compared with the prior local HEAD. Pre-existing
uncommitted documentation records remain in the worktree. This is a local Git
observation, not evidence of deployment or newly implemented training work.
See the [interaction record](interactions/2026-12-06.md).

## v4 monitoring cutover progress — 2026-11-25 — brunodu

VM3 runs the v4 central monitoring service from release `20261125-ccb85f0` with
image `sha256:0dc2d281…` and a fresh v4 ledger (v3 backup verified and kept);
nginx accepts 16m. The same image is loaded on VM2, but VM2 still runs the old
shipper, v3 spool and v3 API, so leaderboard-format requests are still rejected in
production. VM2's cutover and the production release wait for the finalist bundle
(CI `finalist-contract` and Delivery currently fail without `configs/finalists/`),
a successful Staging run and PR #38. Progress and commands:
[v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md),
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard follow-ups and pipeline state — 2026-11-24T23:41:52+00:00 — brunodu

`develop` and `main` are both at `039746a` (PR #37 from dtoandre, merged directly
into `main` by jnmonsanto, carrying PR #36). Production is unchanged: the
Deployment stopped at "Find staged release", and Delivery currently fails because
the training runner lacks `git-lfs` (`lfs: true` in `2_delivery.yml`). PR #36's
serving code passed Staging on VM1. Branch `fix/leaderboard-review-followups`
(commit `3a3bdd1`, merge with develop `f321264`) fixes the post-merge review
findings and adds the [v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md);
local validation on the merged tree: 771 passed / 24 skipped, ruff and mypy clean,
promtool rules and tests pass. The v4 monitoring image still has to be built and
loaded by hand on VM3 and VM2 before any production release. Details:
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard contract — 2026-11-24T20:40:09+00:00 — brunodu

`develop` is at `9088ba1` (PR #35, warning-only promotion comparison, merged
2026-11-24). Branch `feat/leaderboard-contract` holds uncommitted work awaiting
commit approval: `/classify` accepts the course leaderboard envelope
(`request_id`, `mode`; up to 2,000 rows and 8 MiB) with per-row `on_time`
fallback; new `/labels` callback joins outcomes by mode, external request ID
and position; monitoring ledger schema v4 (mode, source request ID, outcomes,
fallback flags) with a separate label cursor through VM2 → VM3 `/ingest`;
mode-aware retention (sandbox 24 h, live/manual 30 days), cached reports
(live 3-day model window, sandbox 1 h, 1-day label grace, label-delay
p50/p95), Grafana mode filter and fallback ratio, report-stale alert. Local
validation: full pytest 762 passed / 23 skipped, ruff and mypy clean; Codex
reports promtool and the isolated Docker acceptance passed. Not deployed; the
first v4 release needs ledger reinitialization (see
[runbook](../monitoring/1_LOCAL_MONITORING.md)). Open items:
[OPEN_FINDINGS](OPEN_FINDINGS.md). Scope snapshot:
[2026-11-24-leaderboard-commit-prep-files.tsv](snapshots/2026-11-24-leaderboard-commit-prep-files.tsv).

## Commit preparation synchronization — 2026-11-09T01:46:00+00:00 — jnmonsanto

Memory re-synchronized after the LNCS report (`docs/report/`) and the earlier
01:20 refresh; no source change since. Live observation: branch
`docs/intermediate-delivery-report`, HEAD and `origin/develop`
`760b4a3f603b388f560fcd5fc72070bf64a7f0ec`, 55 modified and 25 untracked paths,
nothing staged. A single conventional commit of the reviewed work (63 non-memory
paths plus memory records) is awaiting explicit approval of its message and scope;
nothing is committed or pushed yet. Scope snapshot:
[2026-11-09-commit-prep-files.tsv](snapshots/2026-11-09-commit-prep-files.tsv).
Interaction log: [2026-11-09](interactions/2026-11-09.md). Latest validation remains
738 passed, 21 skipped, 12 notebook tests deselected (known saved-output assertion);
no tests were rerun in this sync.

## Verified memory refresh — 9 November 2026 — jnmonsanto

Current source and all latest available records reconciled; see
[full refresh](REFRESH_2026-11-09.md). This section supersedes older configuration
names/counts and pending roster status below; original histories are preserved.

- `baseline_delivery.json`: **45 procedures,135 runs,676 fits**; logistic,3date ×
  3clock × robust ×5representations,3seeds,no grid,**notebook selector disabled**.
- `delivery.json`: expanded logistic grid,**selector enabled**,480procedures/
  2400runs/**498073fits**,1320256association tests; workload not commissioned.
- Notebook has training-only encoding diagnostics and policy export; shared
  selector scores source effects/stability, and training recomputes top-k rankings
  fold-locally. Pinned artifact contract matches current feature configuration.
- Eight candidate source groups include scheduled arrival. Selector-enabled mode
  requires all8 and empty drop_sources; disabled mode allows explicit exclusions.
  Serving follows the exact fitted selected subset, ignores extras and400s missing
  required fields. Old models are not reconfigured by source edits.
- All five configs explicitly set feature_selection.enabled; four enable the
  pinned export, baseline deliberately defers it. Hosted LAIA_TRAINING_CONFIG
  remains **user-reported delivery.json**, not independently verified here.
- README now covers formulas, config/pipeline variables and phases; all four
  roster number/class values are confirmed in latest original records/README.
- Latest recorded regression **738passed21skipped12notebook-tests-deselected**;
  no new tests run. Notebook retains outputs in8code cells, so empty-output test
  limitation persists. README validation text still leads with older731 result.
- Local branch docs/intermediate-delivery-report at760b4a3,55tracked dirty paths
  at intake plus selector additions; staging empty/flags preserved. No fetch,
  remote verification, source changes, commit, push or deployment in refresh.
- Nov9 events recorded inside Nov8 log now have chronology links; summary-only
  incoming final replies remain explicit gaps, not reconstructed transcripts.


## Baseline consumes exported selector policy — 2026-11-08T23:19:16+00:00 — jnmonsanto

The user-approved baseline now pins the exact notebook export preserved at
`configs/training/policies/feature-selection-policy.json`. Original export and
preserved artifact share SHA256
`ccece420f76860c0faff71397ad3776c4e00974d9068fce1c59f889c9b2ded59`.
The full grid/seeds remain; 240 fixed and 240 selector procedures require
2,400 seed/procedure runs, up to 498,073 fits and 1,320,256 association tests.
These are admitted computational ceilings, not measured runtime certification.
Both research and explicitly pinned Delivery dry-runs passed. Subsequent
directly affected regression batches: 56 passed and 15 passed; Ruff and
whitespace passed. No large training, commit, push, hosted setting or VM change.
Repository remains dirty with prior work preserved.

## Fold-local source-selection design implemented — 2026-11-08 — jnmonsanto

The expressly approved three-stage source-selection design is implemented
locally. Shared scoring uses η²H for numeric sources and bias-corrected
Cramér’s V for categorical sources, pairs cyclic effects before logical-source
averaging, assigns within-family midrank points, and applies block-level
stability scoring. Four date-only chronological blocks share one balanced
without-replacement row sample across all sources/encodings. There are no
minimum-support gates beyond mathematical validity; sparse-cell warnings do
not gate admission.

Selection is opt-in. The notebook exports a versioned policy artifact; training
requires explicit compatible admission, recomputes scores only within each
inner training split, jointly searches top-1…8 and model parameters, uses
macro-F1/delay precision/severe recall/source-count/canonical-ID tie breaks,
then rescoring occurs on outer training and development-only final refit.
Frozen Q4 is inference-only. Selector counterparts retain original candidates;
budgets account for expanded fits and association tests. Delivery requires an
explicit pinned policy path and verifies the selected feature identity.
MLflow logs policy and selection evidence.

Focused related regression completed: 244 passed, one notebook saved-output
assertion intentionally deselected in the broad pass; the assertion also
fails when run alone because the notebook retains pre-existing saved outputs.
Ruff, mypy (28 source files), and `git diff --check` pass. No full repository
suite, real BTS training, hosted workflow, VM operation, or Q4 tuning occurred.
See [feature-selection guide](../model-development/0_CONFIGURABLE_TRAINING.md),
[daily interaction evidence](interactions/2026-11-08.md), and
[scoped final hash snapshot](snapshots/2026-11-08-feature-selection-final-files.tsv).
No commit, push, or GitHub mutation.

## Descriptive encoding diagnostics added — 2026-11-08 — jnmonsanto

Notebook section 3a now compares four date/three clock encodings on shared
training rows, with examples/cardinalities/dimension estimates/association
diagnostics and separate encoding-diagnostics.json export. Boundary probes
verify CSV conversion (API numeric strings remain rejected), midnight, leap
days, actual month lengths, unit-circle pairs and ordinal-day origin.
Validated exact cell on first 2000 eligible real 2022 records, explicitly not
the default reservoir; twelve recipes passed, no model fitting or future labels.
Notebook schema/all code syntax, editor diagnostics and scoped whitespace pass.
Original notebook cells/outputs retained; rerun all cells for a consistent new
full notebook evidence run. README/usage describe new section. Local only.

## Intermediate-delivery documentation branch — 2026-11-08 — jnmonsanto

Created and checked out local `docs/intermediate-delivery-report` from verified
live/current `origin/develop` at `760b4a3f603b388f560fcd5fc72070bf64a7f0ec`.
Requester intends README revision and intermediate-delivery report based on
existing evidence; no README/report edits performed yet. No commit, push or PR.
Prior c2105c7 publication verified in available chat evidence and backfilled;
other contributors' records retained without claiming their pending outcomes.
Checkout clean at branch creation; mandatory memory updates now uncommitted.

## Merged branch publication approved — 2026-11-08 — jnmonsanto

User approved staging all three pending memory files, commit
`docs(memory): record develop merge and branch reconciliation`, then normal
push of codex/mlflow-actions to same-name origin branch. Includes existing
merge feca040; no source changes, PR, force-push or protected-branch mutation.
Commit/push pending at cutoff; successful verification deferred for backfill.

## Develop merged into task branch locally — 2026-11-08 — jnmonsanto

Approved local merge `feca040b057ea7fcf6eb32f585307957ec90b1e6` on
`codex/mlflow-actions`, parents `e600df3` and `2acf668`. Exact message:
`chore(sync): merge develop into codex/mlflow-actions`, no coauthor.
Committed tree unchanged; develop ancestry fully included (2 ahead/0 behind).
No push. Pending interaction log preserved byte-for-byte during merge;
ordinary post-merge memory records remain uncommitted. No source changes.

## Memory follow-up commit/push approved — 2026-11-08 — jnmonsanto

Current checkout `codex/mlflow-actions`, after expressly requested switch with
all pending memory edits preserved. User approved the preceding draft message
by requesting commit and push at 03:59. Scope: this state, interaction index,
and November 8 daily log only. Local/live remote tip both `9fe1d45` at preflight.
No source changes, PR, merge or force-push. Follow-up commit and push pending
at logging cutoff; successful outcome will be backfilled next interaction.

## Branch synchronization observed — 2026-11-08 — jnmonsanto

At 03:52 interaction, live remote SHA comparison confirms all eight local
branches equal their same-name origin branches. `main` and `develop` both point
to `2acf66893ba1005b0fad9521f02e2c15cb165061`. Local Git history identifies
that commit as merge of PR #27 from codex/mlflow-actions; that branch's
`9fe1d45` tip is an ancestor, with develop four commits ahead and none behind.
Checkout is now develop, changed outside this assistant's actions; no switch,
fetch, merge, commit or push performed in this interaction.
Previous approved memory commit/push succeeded at 9fe1d45; deferred evidence
and exact reply are now backfilled. Working tree clean at intake, then ordinary
memory recording introduces local documentation changes.

## Replacement commit verified locally — 2026-11-08 — jnmonsanto

HEAD verified as `e26d696702385860189c4d8f4c11b61b34d142ff` on
`codex/mlflow-actions`. All 318 approved changed/nonignored paths were committed
with the previous message, without a Copilot trailer. No push or PR performed.
Checkout was clean before this interaction's mandatory memory backfill; this
record and the daily log now introduce ordinary local documentation changes.
The pending-cutoff sections below are historical intentions, not current status.

## Approved replacement commit pending — 2026-11-08 — jnmonsanto

Prior local commit3c48d7ea5dec318555935a224616ecfe2b0433b7 succeeded and was not
pushed. User now approved replacing it by soft reset to its parent and a single
commit containing all318reviewed changed/nonignored paths, including20earlier
excluded records/checkpoints and current backfill/state updates. Same exact
Conventional Commit message, no Copilot coauthor, local only. No data/environment/
credential force-add. New commit outcome pending at cutoff.

## Approved local commit pending — 2026-11-08 — jnmonsanto

Requester approved exact comprehensive Conventional Commit after removing
Copilot coauthor trailer.298reviewed paths included,20older unrelated records/
checkpoints retained dirty. Branch codex/mlflow-actions; no push/PR authorized.
Full local regression716passed21skipped, repository Ruff/mypy passed.
Commit outcome is pending at logging cutoff; do not infer a hash or publication.

## Delivery best-of-family Q4 selection — 2026-11-08 — jnmonsanto

Explicit user change supersedes prior no-Q4-selection policy. Development
chronological validation chooses each configured family's best complete eligible
recipe; all champions get development-only final search/refit before Q4 labels.
Full eligible October–December2023 then selects among frozen finalists by
macro-F1/delay precision/severe recall/name. No Q4 fitting or retuning.
Q4 is selection/validation, historically inspected, not independent final testing.
Baseline and bounded Delivery config declare `q4_comparison:{"seed":42}` without
`max_rows` (full Q4); a positive optional cap selects one shared reservoir.
Baseline remains logistic-only240procedures60010fits plus full-Q4 inference.
118affected synthetic training/workflow/smoke/MLflow tests passed; lint/types/
workflow YAML+Bash/schema/dry-run checks passed. All local/uncommitted; actual
Q4 workload, VM capacity, remote publication/registry/Staging unverified.

## Unified predictor selection — 2026-11-08 — jnmonsanto

Scheduled arrival now uses the same `drop_sources` mechanism as all other
predictor groups. Removed the separate training `include_arrival` key, factor,
candidate setting/name segment and builder argument. Generated recipes include
arrival by default; shipped no-arrival examples explicitly drop `CRS_ARR_TIME`
to preserve their prior behavior. Full-feature baseline retains240procedures/
60010fits.146 targeted synthetic tests passed; lint and editor diagnostics passed.
Real expanded training/deployment not run. All work remains local/uncommitted.

## Baseline expansion — 2026-11-08 — jnmonsanto

Supersedes prior1501-fit baseline below: logistic C[.1,1,10] nested grid,
all4scalers,scheduled arrival always enabled,all date/clock/projection choices
and5seeds retained.240procedures1200seed-runs60010max fits. Exact regression,
Delivery dry-run/schema/lint/editor checks passed. Real VM time/RAM unmeasured;
existing90minute workflow unchanged,not certified for expanded workload.

## Requested baseline Delivery config — 2026-11-08 — jnmonsanto

[baseline_delivery.json](../../configs/training/baseline_delivery.json) admits
logistic/all4date/all3clock/5projection choices,5seeds,robust/noarrival/fixed params,
macro-F1 ranking/delay precision reporting,explicit empty minima,one winner export.
60procedures300seed-runs1501fits. Delivery dry-run/schema and22synthetic Delivery
tests passed. GitHub selection/real workload/MLflow registration/Staging not run;
current reviewed PR merge/develop-push chain required,not unmerged PR deployment.

## Notebook path update — 2026-11-08 — jnmonsanto

Current notebook: [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Renamed to describe training-only descriptive feature analysis, not baseline
training. README/docs/tests/self-hash references updated. Historical names in
prior state/log/snapshot entries below are retained as evidence, not current paths.

## Latest local update — Stage7, 2026-11-08 — jnmonsanto

Stages1–6 implementation locally validated; Stage7 commissioning/resource/evidence
plan and exact safe commit proposal/path scope complete. New docs:
[commissioning](../cicd/UNIFIED_TRAINING_COMMISSIONING.md),
[proposal](../planning/UNIFIED_TRAINING_COMMIT_PROPOSAL.md).
Fresh no-data dry-runs delivery26/unified925/logistic-grid900/all-model1751 fits.
Earlier software688/21 skipped, actual serving14/training1/localhost MLflow2
retained; documentation-only stage does not rerun those tests or real BTS.
Explicit empty minima are allowed per requester; not80%-precision certification.
No current-VM/GitHub/release-capacity claim; main push automatically deploys under
existing source. Separate authorization gates remain for remote publication/
configuration and each commit/push/PR/VM operation.
Existing task branch/local origin/develop0eff0c4 snapshot unchanged,no fetch,
index empty,dirty unrelated/older records preserved. This supersedes Stage6's
pending-Stage7 heading below, not historical evidence.

## Latest local update — Stage6, 2026-11-08 — jnmonsanto

[Configurable Delivery](../cicd/CONFIGURABLE_DELIVERY.md) is implemented locally:
required LAIA_TRAINING_CONFIG selects reviewed export-enabled JSON; shared
multi-seed/nested/fixed engine selects one complete aggregate winner and packages
exact registered bytes. Requester explicitly allows empty minima/below80% delay
precision; configured thresholds still gate. Staging binds model/config/image/
source/version before alias approval. All14 CPU models verified in actual nonroot
serving image; actual isolated training image validates schema/MLflow/model imports.
Native libgomp1 included; job images cleaned. Old frozen trainer is a regression
reference, not Delivery policy; local frozen model config and notebook unchanged.
Final software688/21 opt-in skipped; actual runtime14,training1,localhost MLflow2
passed,static/workflow checks passed. No real BTS/VM/remote/Git write. Stage7
commissioning/commit proposal remains gated. Publication/config variable not set.

## Latest local update — Stage 5, 2026-11-08 — jnmonsanto

[Stage5](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-5-completed-locally--8-november-2026)
is complete. [Notebook guide](../feature-engineering/FEATURE_ONLY_NOTEBOOK.md):
train-only descriptive feature evidence, missingness/availability/distributions/
associations/redundancy/subgroup support and optional manual raw shortlist.
No model/encoding/scaler/PCA/LDA tournament or validation fit in the notebook.
Obsolete engines/plots and four temporary import exports retired; durable legacy
fitted-class compatibility preserved. Frozen Delivery unchanged via dedicated
exact-fit helper. Default development sampler unchanged; train-only notebook
withholds future labels before eligibility. Tagged schema matches ordinal source.
Final full suite663 passed/6 skipped, actual localhost MLflow2 passed, lint/type/
schemas/editor checks passed. Synthetic notebook execution only; no new real BTS
study/winner claim, image build, VM/remote/Git write. Stage6 integration awaits
approval. See [scoped checkpoint](snapshots/2026-11-08-stage5-features.tsv).

## Latest local update — Stage 4, 2026-11-08 — jnmonsanto

[Stage 4](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-4-completed-locally--8-november-2026)
completed locally: contextual library/script/test packages, `configs/training/`,
recursive runtime copies and active command/workflow/lineage references.
[Actual layout](../planning/CONTEXTUAL_REPOSITORY_LAYOUT.md) records durable
serialized-class exports and temporary notebook exports. Five exact approved
Iris-only files retired, including separately approved root `test_api.py`.
Final full suite **640 passed/6 opt-in skipped**; both relocated actual localhost
MLflow tests passed, plus lint/type/schema/workflow validation. Notebook unchanged;
no real-data rerun, VM operation, image build, external write, commit or push.
Frozen Delivery remains unchanged. Stage 5 notebook rewrite and Stage 6
selectable-model Delivery/runtime admission still require separate approval.

The sections below are historical checkpoints; old flat paths describe their
then-current layout, not supported current commands.

## Latest local update — Stage 3, 2026-11-08 — jnmonsanto

[Stage 3](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-3-completed-locally--8-november-2026)
is complete locally. Shared `training.py` executes fixed/nested chronological
grids, all-seed aggregate ranking, optional explicitly configured minima, budget
preflight, one independently seeded final search/refit and optional exact MLflow
registration. Research CLI delegates to it; frozen Delivery only reuses unchanged
fold/metric helpers and retains its fixed logistic policy.

Full Python 3.10 suite 631 passed/6 opt-in skipped; focused tests120 passed;
real temporary localhost MLflow winner/checksum/config-hash evidence and frozen
Staging-alias regression passed. Ruff/mypy/schemas/dependency checks passed.
No new real-flight quality study, VM/container/remote operation, commit/push,
move/delete or notebook rewrite. Task branch codex/mlflow-actions, HEAD unchanged
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, no staged files/non-H index flags
at checkpoint. Existing dirty work retained. Next gate: separately approved Stage 4.
See [training guide](../model-development/CONFIGURABLE_TRAINING.md).

## Latest local update — Stage 2, 2026-11-07 — jnmonsanto

Approved [unified-training Stage 2](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-2-completed-locally--7-november-2026)
is implemented locally: 14 model families, distinct Gaussian/Fisher LDA,
CPU LightGBM, sampling seed counts, fixed classifier/final-refit seeds, and
declarative per-model grids. Existing runner rejects enabled grids until Stage 3;
it does not silently ignore search. Optional research exports apply final-refit
classifier seed. Shared pinned CPU dependencies installed/validated locally, not
verified in VM/container runtime.

Full suite 606 passed/5 opt-in skipped; final inference-thread change subsequently
passed 75 affected tests. Ruff, mypy, schemas and dependency consistency passed.
No new real BTS study, remote operation, commit/push, notebook rewrite, move/delete
or Delivery-policy change. Branch `codex/mlflow-actions`, unchanged HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; existing dirty work preserved, zero staged,
no non-H index flags at observed checkpoint. See daily log for failures/corrections.
Next authorized gate is not yet approved: Stage 3 engine/search/MLflow adapter.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Recorded 2026-10-20, Europe/Lisbon. Setup requester: **José Nuno Monsanto**, confirmed in chat. This is a dated handoff, not live status.

## Purpose, people and scope

Group 6, Advanced Artificial Intelligence Laboratory, 2026–2027. The roster in `docs/assignment/groups_v2.pdf` lists José Nuno Monsanto, André Silva, Bruno Su Du and Miguel Santos. Git on this workstation reports `José Carvalho`; do not use that configuration to override José Nuno Monsanto's confirmed identifying name. GitHub usernames for all members have not been verified in this setup.

The new Codex project is intended to be centered solely on this repository root (original local path `/mnt/Data/LAIA/Project`) and its code and docs. The parent `/mnt/Data/LAIA` also contains practical/lecture/topic materials, which are outside the new project's scope. Do not depend on parent-only files without explicitly importing authorized evidence.

Current remote: `git@github.com:LAIA-Project/LAIA.git`; branch `develop`, tracking `origin/develop`. Successful SSH clone occurred in this visible chat. GitHub plugin access was initially denied (404), then succeeded after the user's retry. HTTPS local clone failed first on network restrictions and then missing local credentials; SSH worked after network approval. No commits or pushes were made by the assistant. No repository settings, PRs, issues, VM state or external application state were changed.

## Assignment requirements

Source: `docs/assignment/mlops_project_flight.v1.1.pdf`, updated 12 October 2026. The planning annotation PDF yields the same extracted text; extraction emitted a damaged-stream warning for that copy. Subsequent visual inspection of all eight annotated pages confirmed highlights on key requirements/deliverables and grading, plus the architecture diagram; no additional requirement was inferred from highlight color. Use the clean assignment for requirements.

- Train/develop/validate on 2022–2023 BTS domestic Reporting Carrier On-Time Performance flight data. Future years are reserved for centralized evaluation. Exclude cancelled/diverted flights and missing/invalid recorded arrival delay.
- Only pre-scheduled-departure information is legal as a predictor. Arrival delay is supervision; actual departure/arrival operations and delay causes are not predictor inputs.
- Arrival delay <15 → `on_time`; 15–<60 → `moderate_delay`; ≥60 → `severe_delay`. Preserve early arrivals and exact boundaries.
- Required batch endpoint `/classify`: JSON `instances` array of raw BTS-named flight records; response `classifications` array of these strings in input order. Meaningful validation errors and unseen-category robustness are required. FastAPI is an example, not mandated.
- GitHub/GitHub Actions, automated tests/training, Docker packaging/deployment, reproducible preprocessing, MLflow or equivalent experiment/model tracking and promotion evidence.
- Delayed-label overall and subgroup performance, particularly operating airline and origin airport; input/performance drift and demonstrated alerting.
- At least two VMs; recommended project plan uses three. DVC and continuous training are optional bonuses, not prerequisites to core completion.
- Checkpoint **10 November 2026** (5%): baseline, code/experiment versioning, automation, containerized training/serving and endpoint registration. Final **11 December 2026** (95%): full system, monitoring/drift, technical report, self- and peer-assessment. Five core evaluation dimensions carry 20% each; optional bonus up to +10%; the stated passing minimum is 35%.
- Every member must demonstrate contribution and understand the whole project; merely copying a baseline or citing an AI as justification is insufficient.

## Implemented source versus plans

The checked-out source is a minimal Iris example: Flask `/predict` and `/predict_batch`, logistic-regression training on `load_iris`, a tracked joblib model, and two light API tests. It does not yet implement flight data, `/classify`, data normalization/eligibility, temporal evaluation, MLflow, DVC, durable prediction records or monitoring.

Four checked-in workflows provide CI on develop, trusted push-derived delivery on a training runner, staging smoke checks and main/manual production rollout using image digests and checksum-chained JSON records. This is source behavior, not verified execution. Deployment matches staged artifacts by source tree hash. See inventory for exact files and limitations. Older tutorial reviews describe a different upstream repository, not the current local files.

There is no lockfile, `.gitignore`, `.dockerignore`, Compose deployment definition, shared `src/flight_delay` package, dataset or verified report output in the initial checkout. Do not create missing implementation structures without an express request.

## Existing planning direction (not implementation proof)

`docs/feature-engineering/DATASET_PLAN.md`: acquire 24 monthly partitions, all geography, immutable source snapshots and checksums; recommended compact 19-column acquisition distinguishes eight predictor candidates, three label/eligibility fields and eight identity/audit fields. Predictor count differs from download count. Validate actual headers and evaluator fields before freezing schema.

`docs/planning/IMPLEMENTATION_PLAN.md`: expanding chronological development folds through September 2023; protected October–December 2023 holdout; dummy/logistic baseline then bounded LightGBM challenger; macro-F1, severe-class PR/recall and subgroup support, probability-based ROC/PR with fixed class order; fold-contained preprocessing/EDA/selection/PCA/LDA, no leakage. Refit for deployment is distinct from the independently evaluated model. Shared predictor must give identical offline/API and single/batch results.

`docs/cicd/implementation_plan_cicd.md`: four conceptual stages, trusted handoffs and original-source identity, immutable release manifests and image/model versions, actual staging, persistent production, fail-closed required checks, controlled rollout/rollback, delayed-label records and monitoring. Many target paths and names are proposals and differ from this checkout.

## Infrastructure inventory and limitations

Source: `docs/vm/VM-configs.md`; all Ubuntu Server 22.04, documented allocation, not a new live-host inspection.

| Role | Host | IP | vCPU / RAM / disk |
| --- | --- | --- | --- |
| VM1 training, MLflow/data and staging | laia-dev | 10.17.0.202 | 6 / 8 GiB / 50 GB |
| VM2 production and durable event spool | laia-prod | 10.17.0.230 | 2 / 4 GiB / 25 GB |
| VM3 monitoring/events/labels | laia-monitor | 10.17.0.166 | 2 / 4 GiB / 25 GB |

VM3 disk name is `laia-monitoring`, distinct from hostname. Three VMs are not high availability. Staging should match the production application envelope, not consume all VM1 resources. Documented initial training cap is 4 CPUs/~4 GiB with training paused during staging. These are proposed bounds, not benchmark evidence. Runner labels route jobs but do not secure them; Docker socket access is effectively host-root access.

The runbooks report previously configured SSH accounts, but this setup did not connect to hosts. Actual deployment, protections, runner registration/health, MLflow, backups, evaluator route, TLS and DNS remain unverified here. The two consolidated VM configuration sheets are byte-identical. `VM1_runner_setup.md` contradicts VM2's inventory IP and references absent diagnostic workflows; read `OPEN_FINDINGS.md` before using it.

## Meeting context

Original minutes: `docs/meetings/Ata Reunião 1 10 13.txt` (13 October, year inferred from project context). They discuss 2 versus 3 VMs: three preferred, start with the professor's two-VM pipeline and expand if needed. This differs from later three-VM recommended plans; retain chronology instead of claiming unanimous final provisioning proof.

Recorded preferences: André and José on feature engineering/initial models; Bruno on GitHub; Miguel on server configuration. André and Bruno tasked with obtaining GitHub student benefits. Weekly short meeting: Tuesday 21:15, approximately 15 minutes; original note has no explicit timezone (Europe/Lisbon is the working project timezone). These are meeting-record assignments/preferences, not verified completed work or permanent ownership.

## Next handoff

### Team onboarding update — 2026-10-20

José Nuno Monsanto requested a root README for Docker operation and shared AI workflow. `README.md` now documents an explicit six-file tar build context (to exclude local docs/secrets), container-local Iris training/startup, demo requests and cleanup, current pipeline behavior, and AI instruction/memory onboarding. No Docker build, test, training or deployment was executed to write it; commands were checked structurally and against source/official Docker docs.

New standing team policy: no direct commits/pushes on develop; use a task branch from up-to-date develop and a PR back into develop, with at least one other team member's approval and required checks. AGENTS now records this rule. Each commit, push, remote write, PR and merge still requires its specific express authorization; the request to encourage agent-assisted commits does not authorize a commit now. GitHub enforcement/settings remain unverified and unchanged. Do not merge every branch automatically in the name of memory synchronization. Preserve all contributors' interaction records and consolidate the chronological index at synchronization boundaries.

Read root `AGENTS.md` and `docs/MEMORY_RULES.md` first. Identify the active user. Refresh live status/file monitoring; use the inventory to load relevant sources only. Resolve/document the existing discrepancies before executing runbooks. Current request authorizes documentation/memory setup only. Nothing is staged, committed, pushed or published by this setup. Preserve the existing credential file; never include its value in records or indiscriminate Git/build operations.

### Commit convention — 2026-10-20T17:21:41+01:00

José Nuno Monsanto requested that every commit follow Conventional Commits. README now requires the format, gives examples and breaking-change notation, and covers merge/squash messages. Documentation only; no enforcement tooling or commit created.

### Commit proposal approval example — 2026-10-20T17:23:58+01:00

José Nuno Monsanto requested a README example for proposing a Conventional Commit covering work since the last commit, showing the message, awaiting approval, revising on feedback, then committing and pushing only within that approval. README includes the verbatim request and clarifies file/branch/destination review, preservation of unrelated work, and independent PR/merge authorization. This documentation request did not authorize an actual commit or push.

### Standing commit rules promoted to AGENTS — 2026-10-20T17:26:11+01:00

At José Nuno Monsanto’s request, root AGENTS.md now makes Conventional Commits (including merge/squash) and the proposal/approval/revision workflow explicit standing agent instructions. Both commit and push require approval within their expressly requested scope. README remains the user-facing example; memory retains provenance. No commit/push authorized or performed.

### Required README reading — 2026-10-20T17:27:03+01:00

José Nuno Monsanto requested explicit README reading in AGENTS.md. The session-start reading route now requires root README.md after AGENTS.md, followed by memory rules, current state and relevant logs. Verified case-sensitive relative README link.

### Commit preparation — 2026-10-20T17:27:56+01:00

José Nuno Monsanto requested a Conventional Commit. Proposed `docs: add team onboarding and shared AI workflow rules` for AGENTS.md, README.md, docs/MEMORY_RULES.md and docs/memory/ only, on proposed codex/team-ai-workflow branch. Approval pending under standing rule; no branch/commit/push performed. Existing domain documents excluded.

### Explicit pre/post commit and push recording — 2026-10-20T17:32:35+01:00

José Nuno Monsanto authorized clarification of the proposed recording sequence. AGENTS now mandates pre-commit staged-record verification and pre/post push recording; MEMORY_RULES supplies the detailed four-step procedure and includes push in synchronization coverage; README aligns. Later records remain local until separately authorized commit/push. Existing commit proposal remains pending; no commit/push approval inferred.

### Authorized commit execution — 2026-10-20T17:34:58+01:00

José Nuno Monsanto approved the revised message and commit/push scope. Fetched origin/develop unchanged at 4429874; created codex/team-ai-workflow preserving all existing files. Preparing one docs-only commit; actual hash and push result not yet known. Original domain documents remain excluded.

### Verified local documentation commit — 2026-10-20T17:35:45+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` verified on codex/team-ai-workflow with exact approved message and 23 approved files. Push authorized but not yet observed. Post-commit log/state updates remain uncommitted; no automatic additional commit.

### Verified task-branch push — 2026-10-20T17:36:29+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` pushed to origin/codex/team-ai-workflow; independently verified by ls-remote. 23 approved instruction/onboarding/memory files only. Existing domain documents and credential note excluded. No PR/merge. Post-commit memory records remain local; no additional commit authorized.

### Remaining documentation tracking request — 2026-10-20T17:44:05+01:00

José Nuno Monsanto requested tracking remaining files and another Conventional Commit for review before pushing. Proposed inclusion: 13 pre-existing non-credential docs plus outstanding memory records/checkpoints. Credential note remains excluded. New commit message approval pending; no additional push authorized.

### Credential-note inclusion expressly authorized — 2026-10-20T17:46:32+01:00

José Nuno Monsanto explicitly authorized existing docs/vm/vm-pws.txt as sole credential-bearing tracked file, a fail-safe. Supersedes earlier exclusion for the next approved scope; no other credentials authorized. AGENTS/README/MEMORY_RULES aligned. Contents never copied to memory or printed. Revised commit proposal pending approval; no new commit/push.

### Approved second documentation commit — 2026-10-20T17:53:29+01:00

José Nuno Monsanto approved revised message and commit/push including sole credential note. Fetched task branch unchanged at 0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30; no incoming records or conflicts. Preparing second commit with all remaining documentation and latest records; credential contents untouched and omitted from output/logs.

### Verified second local commit — 2026-10-20T17:54:39+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` verified with exact approved message and 26 paths including the authorized credential note. All original files now tracked. Push authorized, result pending; post-commit records remain local.

### Verified second push — 2026-10-20T17:55:12+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` pushed and independently verified on origin/codex/team-ai-workflow. All original documentation tracked including sole authorized credential note. No untracked files before final generated snapshot; post-commit memory remains local until separately authorized commit/push. No PR/merge.

### Clean checkout logging cutoff — 2026-10-20T18:26:49+01:00

José Nuno Monsanto authorized replacing immediate post-commit logging with a successful-completion cutoff. AGENTS, MEMORY_RULES and README now require complete pre-commit records and cutoff, approved commit/push and read-only verification, chat-only successful outcome/final reply, and backfill at next interaction before new work. Failures/uncertainty/unexpected changes resume local logging. No extra commits, hidden/discarded work or push permission implied. Historical post-operation logging guidance above is superseded for successful cutoff flows. Current change authorizes policy edits only; no new commit/push. Previous unlogged question/reply repaired verbatim in daily record with unknown original times.

### Approved cutoff-policy commit/push — 2026-10-20T18:31:29+01:00

José Nuno Monsanto approved message `docs: keep checkout clean after successful commits and pushes` and scope AGENTS/README/MEMORY_RULES plus outstanding memory records/checkpoints, on codex/team-ai-workflow. Refreshed remote equals local 80f995789a7a796859ab5f11cb57cbf2d3275011. Preparing logging cutoff; commit/push outcomes pending. Successful events will be reported in chat and backfilled next interaction; failures resume logging.

### Meeting #2 registered — 2026-10-20T19:55:34+01:00

Meeting #2 source: `docs/meetings/Ata Reunião 2 10 20.txt`, dated 10/20 (2026 inferred from project context; no meeting time stated). User supplied the file; minute author not identified. Minutes mention an MLflow lesson and Grafana configuration as topics, not verified installations. They attribute VM/runner configuration discussion to Miguel, report two installed runners (staging and training) and a prior test while also saying the current setup does not yet do anything useful. Treat these as meeting-reported claims, not independently verified infrastructure/CI evidence. Open question: how GitHub Actions connectivity works with the VPN; no answer accepted or implementation authorized. José’s section emphasizes attributable contributions, README run instructions, automation of questions and AGENTS-based recording of questions/choices. Original wording/typos preserved; no new GitHub issues or tasks created.

Previous cutoff commit 266e70a verified/pushed in prior exchange and now backfilled. Current local branch develop at f2e2186; merge messages observed locally, GitHub review/check/deployment state unverified. Proposed new task branch codex/meeting-2026-10-20; commit/push message approval pending.

### Meeting #2 commit/push approved — 2026-10-20T19:59:33+01:00

José Nuno Monsanto approved `docs(meetings): record October 20 meeting and refresh project memory`, source minutes plus related memory records/checkpoints. Refreshed origin/develop unchanged at f2e2186f0c9b50411f65d197f2d987e5820e2cf3; created codex/meeting-2026-10-20 preserving work. Commit and push pending at logging cutoff; successful results deferred to next interaction.

### CI/CD summary reviewed — 2026-10-20T20:26:42+01:00

José Nuno Monsanto added CICD_SUMMARY.md; registered and reviewed against four workflow sources and commit 4429874. See docs/cicd/CICD_SUMMARY_REVIEW.md for qualifications, especially conditional records and rollback without readiness verification. Source remains unchanged. Prior meeting cutoff outcomes backfilled (479717a pushed and verified clean). Current develop/local origin-develop at 005e067; merge message observed, live PR checks unverified. New commit/push proposal pending approval.

### CI/CD documentation commit/push approved — 2026-10-20T20:45:35+01:00

José Nuno Monsanto approved `docs(cicd): add pipeline summary and source-based review`, both docs/cicd/CICD_SUMMARY.md and CICD_SUMMARY_REVIEW.md plus related memory/checkpoints. Created codex/cicd-summary from refreshed unchanged origin/develop 005e06755779993edc1f7033af0e3d78ea5d2e8a. Commit/push pending; successful post-cutoff evidence to be backfilled next interaction.

### Meeting #2 additional follow-ups — 2026-10-20T20:55:15+01:00

Five requester-added lines in `docs/meetings/Ata Reunião 2 10 20.txt` record these follow-ups: have VM1 dev build/run the app image and expose the service with “NJINXS” (interpreted as Nginx, spelling not corrected); use agents in the project with AGENTS rules and synchronized context; install MLflow and create a run script based on the class tutorial, with model promotion still to investigate; create Docker Compose for app/MLflow; integrate code from José’s personal machine. These are planned tasks, not completed implementation. No explicit owners/deadlines are assigned by these new lines; placement under “José:” identifies the minutes section, not sole implementation ownership. Personal-machine code and the referenced tutorial/script are not supplied here and have not been reviewed. Network exposure/VPN routing, Compose topology, promotion criteria and import scope remain unspecified. Preserve existing credential/build-context constraints and source-versus-plan distinctions.

Prior CI/CD cutoff results backfilled: 02ee6f8 pushed/verified clean on codex/cicd-summary. Current request authorizes recording/review and commit/push proposal only; quoted meeting tasks do not authorize execution.

### Meeting follow-ups commit/push approved — 2026-10-20T20:56:48+01:00

José Nuno Monsanto approved `docs(meetings): record deployment and MLflow follow-ups`, revised meeting #2 source plus related memory/checkpoints, using existing codex/cicd-summary. Refreshed remote unchanged at 02ee6f86808769ffcc8ea05d155b1935f5da1362. Commit/push outcomes pending cutoff; successful results deferred for next-interaction backfill.

### VM1 disk expansion verified — 2026-10-22T10:00:33.566671+01:00

Requester/operator: José Monsanto; assistant supplied guided steps, requester executed VM commands. Supplied terminal screenshots show GPT repair, partition 3 extension, pvresize, lvextend -r and online ext4 growth. Final df: root 48G total/11G used/35G available/24%; lsblk: 50G disk, 2G boot, 48G partition and root LV; vgs VFree 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM1-20261022-expansion-verified, attachment referenced there. Verified through screenshot, not assistant SSH access. No reboot needed for completed online resize; backup/snapshot existence unverified. Other VMs unchanged by this exchange.

### VM3 (.166) root expansion verified — 2026-10-22T10:06:54.785513+01:00

Requester/operator José Monsanto executed guided lvextend -r using 11.50 GiB already free in ubuntu-vg; no partition resize or pvresize needed. Screenshot final checks on 10.17.0.166 show root 23G total/6.1G used/16G available/29%; disk 25G, boot 2G, partition and root LV 23G, VG free 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM3-20261022-expansion-verified. Verification through user-supplied screenshots, not assistant SSH. Online resize completed; no reboot needed; backup existence unverified. VM2 .230 has not been inspected or changed in this chat.

### VM2 (.230) root expansion verified; three-VM work complete — 2026-10-22T10:10:46.164399+01:00

Requester/operator José Monsanto executed guided lvextend -r using existing VG free space. Final user screenshot on 10.17.0.230: root 23G total/6.2G used/16G available/29%; disk 25G, boot 2G, partition/root LV 23G; VG free 0. Evidence: [today's log](interactions/2026-10-22.md), VM2-20261022-expansion-verified. This supersedes earlier same-day statement that VM2 had not been inspected/changed. All three expansions now screenshot-verified: .202 root 48G/35G available; .166 root 23G/16G available; .230 root 23G/16G available. User executed VM operations; assistant provided guidance and records only. No reboot required for completed online resizes; no backup/snapshot existence claimed. No commit/push performed or authorized for these records.

### Approved VM documentation commit/push cutoff — 2026-10-22T10:20:33.912373+01:00

José Monsanto approved `docs(vm): disk expansion across all three VMs`, eight memory paths. Refreshed origin/develop unchanged at d589a5047dbdd01c2349bd810c19fe852664169c; created codex/vm-disk-expansion preserving records. Commit/push outcomes pending; successful results deferred to next interaction. Prior proposals pending statements superseded by this approval.

### VM1 shared release-directory correction — 2026-10-24 — brunodu

The supplied handoff reports VM1 root 48 GB/31 GB available, both runners active, ACL package installation, root-owned /srv/releases creation and named/default ACL grants for runner-training and runner-staging. These were manual server operations reported by the requester, not Git-applied infrastructure or assistant SSH work. Earlier disk expansion remains attributed to José Monsanto's screenshot-backed 22 October record.

Live GitHub read on 24 October verified Delivery 39755307580 (22 October) passed training/image publication but failed writing candidate manifest because /srv/releases was missing or not writable. Local branch codex/fix-release-directory-acl starts at freshly fetched origin/develop 9463b1243fca6540ee9b105ac139d4c820068686. Two workflow commands now explicitly use install -d -m 0770. Actual local Linux ACL tests verified both runner identities, repeated existing-directory use, strict umasks, record handoff, unrelated-user denial and legacy restrictive-directory limitations; both YAML files and eight shell run blocks passed syntax checks. See ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md and interactions/2026-10-24.md.

No commit/push/PR/merge/rerun/deployment performed. Real Delivery-to-Staging validation remains pending approval. Existing F06 Docker-context concern remains unresolved; the patch changes only directory mode. The formerly deferred brunodu 22 October read-only exchange has been appended to the shared daily record without rewriting José Monsanto's entries.

### Local ACL commit approved — 24 October 2026 — brunodu

brunodu approved the existing exact 13-file proposal and subject `fix(ci): preserve shared release directory ACL permissions` for one local commit on codex/fix-release-directory-acl. HEAD before commit 9463b1243fca6540ee9b105ac139d4c820068686. Source and validation unchanged; no extra test run required. Commit outcome pending at the daily logging cutoff; no push/PR/rerun/deployment approved. Successful result and final reply must be backfilled next interaction.


### Local commit verified; push requested — 24 October 2026 — brunodu

Commit da975b4419c5d429a587fca9111b440bcddf2f62 was created and verified locally with the approved subject and 13 paths, parent 9463b12. Previous post-commit checkout was clean; results/exact reply are now backfilled in the daily log. User separately requested push of the existing commit to origin/codex/fix-release-directory-acl. Pre-push ls-remote found no destination branch. No new commit, PR, merge, rerun or deployment authorized. Required new memory records remain local uncommitted changes; push outcome pending cutoff verification.


### Push verified; CI/CD outline proposed — 24 October 2026 — brunodu

Previous push was verified: origin/codex/fix-release-directory-acl at da975b4419c5d429a587fca9111b440bcddf2f62, matching local HEAD; no additional commit or PR. Current request is an ordered outline only. Proposed sequence: agree team interfaces; isolate build context and trusted publication/production; review/integrate existing ACL correction with default-main workflow definition coordination; strengthen hosted CI; validate existing demo Delivery-to-Staging; integrate real flight training/API; verify controlled VM2 deployment and healthy rollback; connect monitoring and retain reproduction/evidence. This is a proposal, not new implementation authorization or proof of successful real runs.

Keep model/feature development with their owners. CI/CD consumes a versioned training interface, complete predictor/preprocessing artifact, evaluation report/threshold decision, API examples/startup/health interface, infrastructure routing/permissions and monitoring correlation/version/event contracts. Publishing/merging workflow changes remains separately authorized.


### CI/CD steps 2–5: local implementation and validation — 24 October 2026 — brunodu

User explicitly skipped alignment and requested implementation using existing interfaces. Preserved original train.py/app.py/tracked model, adopted Iris contracts. Working-tree changes now implement allowlisted image context, pinned runtime/dev dependencies/base images, fresh-model API tests, hosted CI with unpublished build/smoke/policy checks, isolated Delivery training and strict source/model/image Staging validation. Production source trigger is manual-only from main. Local Python 3.10/Linux suite: 24 passed; pip check/actionlint/ShellCheck passed; actual nonroot container training, image build, checksum/filesystem/user and HTTP checks passed; synthetic Docker exclusion check passed. See ../cicd/CI_VALIDATION_AND_COMMISSIONING.md.

These new edits are not committed/pushed. Current HEAD remains da975b4. Remote PR/review, controlled default-main definition update and a real reviewed develop-push CI-to-Delivery-to-Staging run remain unperformed and require independent authorization/another reviewer. Branch list observed protected:false; administrator enforcement not configured. Do not claim all five steps or real VM chain acceptance completed.


### Hardening publication approved; PR opened — 24 October 2026 — brunodu

User approved the exact 27-file subject/branch/push/PR proposal. PR #9 opened to develop: https://github.com/LAIA-Project/LAIA/pull/9, initial head da975b4 pending the immediate new commit/push. Commit subject ci: isolate Iris builds and validate trusted releases. No source change since the passing local checks; 19 implementation/document hashes matched the reviewed snapshot. Other-team-member review, merge, controlled default-main synchronization and real chain execution remain pending/unapproved. Final new hash/push/CI results unknown before cutoff and must be observed/backfilled later.

## Fetch checkpoint — 2026-10-25T12:32:28.381790+00:00 — jnmonsanto

Fetched origin/develop d589a50 → 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; local codex/vm-disk-expansion remains 664c2310d2f49a2df73a6019dbb226d152b3df79. No merge/pull/source edits. Incoming history includes VM docs merge, ACL fix, build isolation and release/rollback hardening; these are fetched source/history, not new validation or deployment evidence. All remote interaction blobs inspected; local originals retained and remote records indexed without merging branches. AGENTS/MEMORY_RULES unchanged. Prior cutoff exact reply/original push evidence unavailable. Only mandatory local records changed; staging empty and H flags preserved.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Task branch — 2026-10-25T12:39:07.154040+00:00 — jnmonsanto
Created and switched to explicitly requested model-feature-engineering from develop at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; all local memory changes preserved. Staging authorized for these records; no commit/push requested.

## L03 adaptation planning — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
Created [detailed proposal](../feature-engineering/L03_ADAPTATION_PLAN.md) from current project plans and local class materials. First validation: notebook/shared-code scope, pilot acquisition/fields, temporal splits and baseline ladder. No implementation or experiments; original L03 and current Iris service preserved. Pre-existing staging unchanged.

## First local flight adaptation — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
Implemented the first local L03 flight adaptation: full-column24-month official snapshot acquired/verified; config-driven legal feature selection, strict raw API validation and numeric/textual/cyclic time profiles; fixed disjoint train2022/validationJan–Sep2023/testOct–Dec2023; shared predictor/evaluation/ingestion, notebook and bounded CLI. Tail and Flights retained raw/audit-only with documented semantics/availability. Separate local flight service preserves Iris app/workflows/Docker. 140 tests passed/3 existing image-gated Docker checks skipped; fresh notebook synthetic run passed. Real2-month2000/2000 pilot macroF1 .309377, severe recall .012195; no final-test evaluation. No MLflow publication/deployment/stage/commit/push.
See [feature contract](../feature-engineering/FEATURE_CONTRACT.md), [acquisition/pilot evidence](../feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md) and [source manifest](../feature-engineering/BTS_SOURCE_MANIFEST.json). Active branch remains model-feature-engineering at6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; original index/flags verified identical. Full data/artifacts ignored locally; raw data covered by manifest checksums, not ordinary Git.

## Flight code comments — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
Added explanatory comments/docstrings across first-stage flight implementation, tests and notebook. Executable ASTs unchanged for13 Python files/six notebook cells;140 tests passed,3 existing Docker checks skipped. Config/data/artifacts unchanged, original staging/flags preserved; no commit/push. Evidence: interactions/2026-10-25.md, L03-COMMENTS-20261025-13; checkpoint snapshots/2026-10-25-flight-comments-files.tsv.

## L03 feature analysis extension — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
Expanded the L03 flight notebook with all safe-variable violin/categorical plots, train-only H/BH-FDR/H-based eta-squared and categorical diagnostics, chronological inner-training univariate ROC-AUC selection, numeric PCA95/PCA2/LDA2 with retained categorical branches, and72 logistic/tree/forest configuration comparisons. Corrected real January2022/January2023 pilot:2000 rows per period,72 evaluated/no failures,45figures; source hashes match. Final test untouched.148 tests passed/3existing Docker skips. No stage/commit/push/remote publication/deployment.
See [protocol](../feature-engineering/L03_FEATURE_EXPERIMENTS.md), [pilot results](../feature-engineering/L03_PILOT_RESULTS_2026-10-25.md). Prior descriptions of PCA/LDA as deferred are historical. The full21-month development-sample run, uncertainty, final feature/model acceptance and one-time final testing remain pending.

## Correlation matrix display — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Added a dedicated annotated training-only numeric Spearman heatmap immediately after distribution plots and before H-tests;21 notebook cells. Nominal codes/outcomes excluded; constants gray n/a; CSV/PNG saved. Fresh real pilot prefix executed/visually checked; downstream experiment cells byte-identical to prior source, no model rerun. Index/flags preserved; no commit/push.
Preview: ignored artifacts/feature-experiments-20261025-183433-039260/correlation-preview.ipynb and train-correlation-spearman.png. Prior72-run results remain historical unchanged model evidence.

## Local environment naming preference — 2026-10-25T18:49:41.635792+00:00 — jnmonsanto
Requester requires `.laia-venv`, superseding assistant setup examples using `.venv`. User reports creating the earlier environment; recreation guidance supplied, completion not verified. No environment/gitignore changes performed by assistant. Treat `.laia-venv` as an excluded runtime/dependency directory in future inventories; never ingest its installed files as project source.

## Project environment recreated — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
Explicitly authorized recreation completed: `.laia-venv` usesPython3.10.22 with71compatible packages from requirements-flight-dev.txt; full148-test suite passed/3existing Docker image-gated skips. Old verified standard nonsymlink `.venv` removed after replacement checks; new folder ignored inGit. Activation verified only in assistant child shell; external VS Code terminal/kernel still requires user selection/activation. Original index/flags preserved; no commit/push. Runtime folders excluded from checkpoint coverage.

## Flight-stage commit/push proposal — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
Prepared exact53-file proposal `feat(features): add leakage-safe flight feature experiments` on model-feature-engineering to origin/model-feature-engineering, including pending session memory. Live ls-remote confirms develop6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0 and no destination branch; no fetch/merge. Approval pending under standing rules; index/flags untouched, no commit/push. See COMMIT_PROPOSAL_2026-10-25.md. Latest148-pass/3skip environment check reused after source-hash equality; data/environment/models/artifacts/credentials excluded.

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

<!-- Local additions preserved 2026-11-07T17:18:38.626603+00:00; prior checkout model-feature-engineering; jnmonsanto; incoming content retained above. -->

## Fetched project reconciliation — 2026-11-04T11:20:27.143610+00:00 — jnmonsanto

Scope: fetch and memory synchronization only. Local branch `model-feature-engineering` remains at `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3`; no pull, merge, branch switch, source edit, commit or push. `origin/develop` is `3a604f3f5e4393fe661de4777ed0f5fdacdbcb11`; `origin/main` is `2ceea3ebbb392dfea03f2c363b7faf2e738eb646`. Fetched source differs from this checkout.

- Incoming Git history: flight features merged in #12/#14; persistent staging #16; flight serving/Delivery #18; promotions to main #13/#15/#17/#19 (merge subjects observed locally, live GitHub reviews/checks not verified). Miguel Santos authored 6fb86e6, d0bc188, 7b8876c and 98749b1 per Git metadata; his incoming records confirm his work scope. Git author identity is separate from requester identity.
- Fetched Docker/context/CI now package flight_app.py, laia_flights and feature config, use a synthetic flight fixture, check /health and /classify labels/order/invalid input, and retain legacy Iris files. CI adds Ruff, permissive mypy and structural JSON Schema validation, with check-jsonschema pinned to 0.38.2. CI runs for develop PRs and develop pushes (not main PRs).
- Delivery downloads/caches 21 official BTS months (2022-01 through 2023-09), selects months before protected test start, trains logistic baseline with 50,000 rows per development split, 2GiB/90-minute limits, passes source SHA into container and uploads training report/config. Model quality gate, actual runner resource adequacy and complete end-to-end success remain unverified. Test period remains protected.
- Staging maintains labeled loopback service laia-staging on port8001 after checks/cleanup; attempts previous-image restoration on failed replacement; publication now requires deployment success. Nginx installation appears only in a Git commit message, not assistant-verified host evidence.
- Production workflow now automatically deploys on pushes to main; manual dispatch removed. Source-tree release matching remains. Current main differs from develop by `.github/workflows/diag_staging_runner.yml` and `diag_training_runner.yml`, so exact tree matching can block deployment. No live Actions or deployment inspected.
- Incoming Miguel Santos records report149 tests passed/5skipped, Ruff/mypy/schema passing; actionlint/container build/real BTS runner chain not validated there. These are historical reported checks, not checks rerun today. User-pasted production VM output in his record shows runner service connected/listening and Docker access; labels, ACL write test, reboot persistence, variables and real deployment remain unverified.
- README still incorrectly says production is manual-only and CI targets main PRs; local AGENTS/project-state historical Iris claims are stale relative to fetched source. Preserve original historical entries; this reconciliation supersedes their current-state implications. MLflow, DVC, delayed-label monitoring, final-model acceptance, final-test evaluation and subgroup analysis remain outstanding.
- Original November1/3 logs imported byte-for-byte; all earlier original logs and October28 local suffix preserved. Remote interaction blob inventory: [snapshot](snapshots/2026-11-04-remote-interactions.tsv). Incoming reply summaries and unknown times remain summaries/unknown; no transcript reconstruction. Prior cutoff exact chat/push-verification evidence unavailable; fetched ancestry establishes commits reached remote history, not original operation times or replies.

<!-- Incoming append from origin/develop, reconciled 2026-11-07T15:37:56.659833+00:00 by jnmonsanto exchange FETCH-20261107-01 -->

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

## VM1 SSH evidence — 2026-11-07T15:50:42.959834+00:00 — jnmonsanto

User-pasted terminal output confirms access as `jnac-laia` to `10.17.0.202`, actual guest hostname `iaia-dev` (inventory name `laia-dev`), Ubuntu22.04.5 LTS, and sudo validation with no visible error. Banner reports restart required. Assistant did not connect or change host state; MLflow installation/availability unverified. See interactions/2026-11-07.md, MLFLOW-SSH-20261107-04.

## MLflow access preference — 2026-11-07T16:07:15.385429+00:00 — jnmonsanto

Requester now prefers one shared web login at `https://10.17.0.202/mlflow/` over VPN, replacing the preceding Linux-password/PAM proposal. Proposed implementation: host Nginx Basic Auth plus HTTPS, private MLflow/PostgreSQL Compose services and persistent volumes/startup. No installation or endpoint validation confirmed. Existing Nginx/certificate/VPN details and execution of earlier instructions remain pending. See MLFLOW-INSTALL-20261107-08 in interactions/2026-11-07.md.

## MLflow workflow integration proposal — 2026-11-07T16:10:03.684067+00:00 — jnmonsanto

Requester wants merge-to-develop tracking and asks about main monitoring. Recommendation (not implemented): instrument successful-CI Delivery training with MLflow, retain exact candidate lineage through staging/production, log successful deployment metadata without retraining, retain existing separate continuous monitoring and optionally export windowed delayed-label summaries to MLflow. Use VM1 runner/private tracking route/trusted certificate; preserve protected final test. See MLFLOW-WORKFLOWS-20261107-09 in interactions/2026-11-07.md.

## MLflow scope confirmed — 2026-11-07T16:13:21.272433+00:00 — jnmonsanto

Focus on develop→staging: successful CI, configured candidate training logged in MLflow, validation-based selection/quality gates, registered full predictor and immutable image, staging rollout/checks then staging approval. Main later promotes same approved image; Prometheus/Grafana monitor production continuously with delayed-label evaluation. Candidate search/thresholds and implementation remain pending; no pipeline edits or infrastructure completion claimed. Supersedes broader immediate integration scope from prior proposal. See MLFLOW-SCOPE-20261107-10 in interactions/2026-11-07.md.

## MLflow local implementation — 2026-11-07T16:34:17.742036+00:00 — jnmonsanto

Approved task branch `codex/mlflow-staging` at fetched base `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, worktree `/tmp/laia-mlflow-worktree`. Original checkout remains model-feature-engineering with its existing memory changes; staging empty and Hflags preserved. No commit/push/PR/VM/GitHub changes. Local changes implement12candidate validation-only search plus dummy, configurable provisional gates, MLflow run/model lineage, exact selected config/model/image linkage, staging alias after successful rollout/checks. HTTPS /mlflow sharedadmin setup uses Nginx BasicAuth, persistentPostgreSQL/artifacts, root-owned hostsecret preparation and trustedTLS/VPNallowlist. Main deployment/monitoring unchanged.

Validation: full512passed5skipped before last added host/TLS cases; final affected40passed; realMLflowHTTP1passed and HTTPS/authentication1passed; Ruff/mypy35/actionlint+ShellCheck/Compose/diff checks passed. No realBTS final-test evaluation. ServerPython3.12/PostgreSQL runtime, actual VM/runner deployment, TLS/VPN, capacity, reboot and restore remain unverified. Provisional .30macroF1/.05severeRecall/.01dummyImprovement need team calibration; base/service tags and dependency closure not fully immutable. User asked how to inspectHTTPS; commands supplied, output pending.

Evidence: task checkout `docs/mlflow/SETUP_AND_PIPELINE.md`, `docs/mlflow/LOCAL_VALIDATION.md`, daily event MLFLOW-IMPLEMENT-20261107-11. Nonsecret setup bundle `/tmp/laia-mlflow-vm-setup-20261107.tar.gz`. Temporary worktree/bundle must be retained until an authorized commit/publication or deliberate transfer; no automatic persistence guarantee beyond local files.

## Requester correction — 2026-11-07T16:35:36.510910+00:00 — jnmonsanto

Requester explicitly wanted installation guidance for VM1 at10.17.0.202 rather than local implementation. Assistant acknowledged misunderstanding, stopped further local implementation and preserved uncommitted task-worktree changes. Current next step is user-run VM service/volume/HTTPS inspection; no VM installation performed. Sharedadmin, HTTPS/mlflow and persistence requirements retained. See MLFLOW-VM-CORRECTION-20261107-12 in daily log.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

## MLflow VM HTTP installation guidance — 2026-11-07T16:46:25.426156+00:00 — jnmonsanto

User explicitly selects HTTP over existingVPN, endpoint http://10.17.0.202/mlflow/, sharedadmin login. HTTPS prerequisite superseded within this requestedscope. Supplied fresh-install operatorsteps for /opt/laia/mlflow and /etc/laia/mlflow, MLflow3.16.0/PostgreSQL16/loopback5000/persistentvolumes, Nginxpasswordauth underexistingport80site. No newlocalimplementation files or VMcommands executed byassistant. Existingproject/file/volume checks and actualNginxsite/output required before overwriting anything; success remains unverified. See MLFLOW-VM-HTTP-20261107-15.

## Existing MLflow stack reported on VM1 — 2026-11-07T16:49:15.940268+00:00 — jnmonsanto

Userterminal confirms laia-mlflowproxy at127.0.0.1:5000, internalmlflow, healthyPostgreSQL16, namedartifact/postgresvolumes, /opt/laia/mlflow directory. Earlier installation apparently executed byuser; exact configuration/version/login not yetverified. Preserve .env and volumes; replace freshinstallguide with adaptation after read-onlyversion/prefix/loginname/Nginxsiteinspection. DesiredHTTP10.17.0.202/mlflow/sharedadmin retained. No assistantremoteexecution. See MLFLOW-EXISTING-VM-20261107-16.

## Existing VM adaptation instructions — 2026-11-07T16:52:03.673163+00:00 — jnmonsanto

Userconfirms MLflow3.16.0/no staticprefix/sharedwebuserjnmonsanto and defaultHTTPsite /etc/nginx/sites-available/laia-staging. Suppliedbackup+exclusiveComposeoverride+admincredentialrotation+MLflow/proxyrecreation+hostlocationedit+401/OKchecks. PreserveDB/env/volumes/currentstaging. No userexecutionresults yet and no assistantVM/localimplementationchanges. See MLFLOW-ADAPT-VM-20261107-17.

## VM reported running; Actions integration reviewed — 2026-11-07T17:03:13.016745+00:00 — jnmonsanto

User says allrunning after VMHTTP/mlflow/adminadaptation; no rawverificationresults provided. Existing fetchedDelivery alreadychains successfuldeveloppushCI onVM1 but trainsone logistic/noMLflow. Next: manuallyconfigureURI/experiment/modelvariables and admincredentialssecrets, verifyauthenticatedAPI plus trainingcontainerreachability, then implementlogging/selection/registry/staginglineage withagreedpolicy. Review6gtrainingcap/sharedmemory and defaultbranchworkflowdefinitions. Localimplementationremainsdeleted; no source/GitHubchanges or newbranch. See MLFLOW-ACTIONS-REVIEW-20261107-18.

## One-time feature holdout result — 2026-11-07T17:04:14+00:00 — jnmonsanto

The requested protected Oct–Dec 2023 evaluation was initially run on a bounded 2,000-flight reservoir sample for the preselected validation leader `textual/all/logistic` (validation macro-F1 0.3774; aggregate-metric tie with `textual/pca_2/logistic`). The preliminary sample scored 0.3362 macro-F1, 0.7825 accuracy, 0.5282 macro OvR AUC, 0.0525 severe AP and 4/72 severe recall. It was not a full-Q4 score; the eligible common-input population was 1,725,357. The separate feature/API test files passed 68 tests. The sample result was superseded by the full-population measurement below; do not tune against this opened holdout. See [test results](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md). Source code unchanged.

## Full Q4 holdout evaluation — 2026-11-07T17:29:09+00:00 — jnmonsanto

Extended the same frozen candidate and 2,000-row 2022 training reservoir to score all 1,725,357 eligible common-input flights in the protected Q4 2023 test period. Full-test metrics: accuracy 0.7900, macro-F1 0.3489, macro OvR AUC 0.5602, log loss 0.6254, severe average precision 0.0511 and severe recall 3,471/71,145 (4.88%). This does not change model selection; do not tune on test outcomes. The report retains the earlier 2,000-row test result only as a preliminary diagnostic in interaction history. Total scan/fit/score runtime was 998.89 seconds. See [full holdout report](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md).

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Real-data feature-study run — 2026-11-07T19:06:01+00:00 — jnmonsanto

Executed the revised notebook on the cached full manifest and 21 development archives only, default 2,000-row reservoir cap per period. All 36 date/clock/scaler logistic candidates completed five expanding whole-date folds within 2022. Top encoding: numeric month/day/weekday, cyclic minute-of-day scheduled departure, MaxAbs scaling; mean macro-F1 0.34856 (fold SD 0.05510). Runner-up was cyclic date plus ordinal trend / categorical clock / MaxAbs at 0.34844 (SD 0.05407); the 0.00012 margin is tiny versus variation. Adding scheduled arrival ranked highest among ablations at 0.35996 (SD 0.07679), but paired gains were [-0.00133,-0.00063,+0.00029,+0.05721,+0.00145], almost all due to fold 4. No-scaling ablation did not converge by 1,500 iterations; other nine ablations completed. Training reservoir support was 1,552 / 286 / 162 for on_time / moderate_delay / severe_delay. No candidate was frozen; manual review gate skipped the previously used Jan–Sep 2023 report. Q4 test archives were excluded and evidence says `test_evaluated=false`. Full report and ignored evidence: [feature-study guide](../feature-engineering/BASELINE_FEATURE_STUDY.md), `artifacts/feature-experiments-20261107-184619-536208/`. Do not claim a settled best feature recipe. Delivery still uses its separate four-profile search; reviewed recipe adoption remains pending. No code/config/trainer/workflow change in this run.

## Five-seed feature-study repeat — 2026-11-07T20:42:50+00:00 — jnmonsanto

Repeated the notebook with a prespecified 10,000-row cap per split and reservoir seeds 42–46. Each seed evaluated 36 date/clock/scaler settings across five expanding 2022 folds and ten ablations. The full manifest was validated; only 21 pre-Q4 archives were passed to the sampler. Training/Jan–Sep eligible valid-predictor population counts were 6,532,003 / 5,018,044. Q4 was not opened and the outer 2023 sample was not used for candidate selection.

The highest across-seed mean macro-F1 was `categorical/categorical/robust`, 0.318135 (between-seed sample SD 0.006351, range 0.311026–0.327189), with 2/5 individual seed wins. Runner-up `categorical/categorical/maxabs` scored 0.318056; the 0.000079 gap is negligible relative to variation. Four different settings led the individual seeds. The aggregate leader's severe-delay recall averaged 1.16%. Adding scheduled arrival to each seed-specific reference gained +0.004011 macro-F1 on average across seeds (positive in 5/5 seeds, 20/25 matched folds), a useful but not definitive hypothesis. The no-scaling ablation failed convergence in every seed; nine other ablations completed each time.

No recipe was frozen, and active feature config/Delivery remain unchanged. Complete per-seed and aggregate evidence is in ignored `artifacts/feature-experiments-20261107-n10000-s{42..46}/` and `artifacts/feature-experiments-20261107-n10000-seeds42-46/`; see [the feature-study report](../feature-engineering/BASELINE_FEATURE_STUDY.md). The source notebook remained unchanged. No tests were rerun, and no commit/push occurred.

### Detailed report added — 2026-11-07T20:55+00:00 — jnmonsanto

Created [the comprehensive five-seed feature-study report](../feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) from the retained run evidence. It includes all 36 candidates' per-seed mean macro-F1 values and aggregate ranking, seed-winner and fold summaries, all nine successful ablations, paired arrival fold changes, methodology, data exclusions, metric meanings, caveats, and verified evidence hashes. This is documentation only; the candidate remains provisional and the active feature config/Delivery policy is unchanged.

### Explicit baseline freeze — 2026-11-07T22:33:27+00:00 — jnmonsanto

Requester approved freezing categorical/categorical/robust across training and deployment wiring. Local default is now `categorical_robust`; Delivery validates only that logistic recipe plus a diagnostic dummy. Robust scaling covers duration/distance only; date and departure components plus airline/airports are unscaled one-hot categories; year/arrival excluded. Five pooled-development chronological folds and no minimum performance thresholds retained from the latest accepted automation policy. Exact fitted config/model are exported, tracked in MLflow and packaged for existing Staging/production release admission. Convergence warnings fail frozen fits. This explicit choice supersedes prior "no recipe freeze" status, not historical uncertainty.

Validation: full Python 3.10 suite 531 passed/5 opt-in skipped; separate actual temporary MLflow registration/artifact/Staging-alias test passed. Whole-tree Ruff, mypy 35 source files, JSON schema and actionlint/ShellCheck passed. See [frozen specification](../feature-engineering/FROZEN_BASELINE_CONFIGURATION.md). No real BTS training, commit, push, GitHub mutation or VM deployment; live pipeline remains unverified. Branch remains `codex/mlflow-actions` with pre-existing dirty work preserved.

### Configuration-driven multi-model research — 2026-11-07T22:59:30+00:00 — jnmonsanto

Implemented explicitly requested JSON research runner for logistic, Euclidean MDC, pooled Ledoit–Wolf Mahalanobis centroid, Fisher LDA, Gaussian NB, QDA, KNN, SVC, tree, forest, AdaBoost and optional CPU XGBoost. Date/clock/scaler/arrival grids and numeric-only/full encoded PCA/LDA are independently configurable. Five chronological folds, multiple sampling seeds, train-only Gaussian/correlation diagnostics, explicit non-probabilistic metric status and failures, all-seed-complete ranking, optional matching model/config exports and dense-shape guards. Research never mutates frozen Delivery settings or promotes models. See [experiment guide](../feature-engineering/CONFIGURATION_DRIVEN_EXPERIMENTS.md).

Final local evidence: 58 research tests, full suite 589 passed/5 skipped, separate real temporary MLflow roundtrip passed; lint/type (38 source files)/schema/workflow/dependency checks passed. No new real-flight quality study, commit/push/GitHub/VM writes. Editor/test optional CPU XGBoost dependencies installed; serving runtime requirements unchanged.

### Unified pipeline redesign requested — 2026-11-07T23:30:22+00:00 — jnmonsanto

Requester now wants configurable all-model/subset Delivery, optional per-model grid search, configurable seed counts, LightGBM and clarified LDA/Fisher semantics, a feature-only notebook and contextual code/script/test folders with verified Iris removal. Approved **Stage 1 inventory/documented plan only**. Created [reorganization proposal](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md); no source/notebook moves/edits/deletions or workflow changes. Prior frozen Delivery behavior remains current until later stage approval. Plan requires model/search/seed/runtime decisions before implementation, nested chronological selection proposal and exact Iris deletion candidates.


## Production monitoring prepare incident — 2026-11-08T15:33:31+00:00 — BrunoSuDu

Live GitHub read confirmed `main@e8e0189` and failed Deployment [42489530308](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308). Prepare failed after staged release `r42479334113-1` passed chain verification. Rollout and forwarding verification were skipped. Staging [42485995804](https://github.com/LAIA-Project/LAIA/actions/runs/42485995804) artifact `13618514356` for tree `07136fe2da3315435e4898de12c8e0dc74e57ea4` was unexpired when checked. The latest successful Deployment was PR #25 (`db21945`, run 42386855854); the active VM2 containers still require independent verification.

Monitoring image and Compose path drift is tracked as M11. VM2 accepts the existing SSH public key but the Windows agent is disabled and this client could not complete authentication. Checkpoint A remains pending the live image, import and container checks. Build and subsequent VM or GitHub operations await their respective confirmations. [M11](OPEN_FINDINGS.md) · [Interaction](interactions/2026-11-08.md)


### Checkpoint A verified — 2026-11-08T15:38:32+00:00 — BrunoSuDu

SSH confirmed the VM2 image pin, file metadata and the old host bundle. The requester performed the Docker checks with local sudo on VM2 and supplied terminal output. The pinned image fails the new monitoring import, the API digest matches PR #25 and the old shipper is healthy. This supersedes the earlier SSH-blocked observation. Await explicit confirmation to start the isolated build from `e8e0189`. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md)


### Checkpoint B candidate ready for review — 2026-11-08T15:52:33+00:00 — BrunoSuDu

Built and saved Linux/amd64 monitoring image `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from the exact `e8e0189` tree. Image inspect, three isolated imports, default UID/GID 10001/10001 and layer/byte audit passed for the application scope. Base OS and installed libraries include cache, bytecode and bundled sample data. The archive remains local. No change to the VM2 image pin, no production rerun. Await approval to load the exact archive, back up and replace the single `LAIA_MONITORING_IMAGE` line and run Compose validation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


### Checkpoint C configuration verified, Docker evidence pending — 2026-11-08T16:12:36+00:00 — BrunoSuDu

Accepted B candidate staged on VM2 with exact Compose in private `/tmp/laia-monitoring-e8e0189.jhdKUjg5`; both checksums verified. VM2 current producer.env contains the approved pin. Its date-only backup `producer.env.bak-20261108` matches byte-for-byte except for the pin. Both are 0644 root:root, Compose exit 0. The root-side Docker load/inspect outcome still requires the authenticated operator's output. No rerun authorization or mutation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu)


### New model release in production — 2026-11-08T16:36:29+00:00 — BrunoSuDu

Release `r42479334113-1` is in production from source `093480d165e605e1b5867e4ecd9047d678f76113`, tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. Deployment on main `e8e0189` succeeded on Bruno's attempt 2, verified through Actions at `2026-11-08T16:09:00Z`. API digest `sha256:870e585ed9b66795b18b4cca1d26d76cb8fd05508c59c64ea58cff1d66fca5b9`. VM2 shipper uses `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee`; Bruno's post-deploy terminal evidence shows it healthy. Workflow forwarding counts were 0/0/0 (checkpoint/last_sequence/pending). Old image and dated config backup retained for observation and rollback. VM3 and VM2's older host bundle remain follow-ups, alongside the registry delivery gap. [Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2) · [M11](OPEN_FINDINGS.md)

Bruno reported fast-forwarding develop to main on José's request using `git push origin origin/main:develop` at an unknown time. A subsequent fetch and live refs confirmed both at `e8e0189`, with identical trees before and after the fast-forward. The separate documentation branch `docs/vm2-monitoring-image-backfill-e8e0189` starts at that verified tip. [Reconciliation](interactions/2026-11-08.md)


### VM2 backfill publication approved — 2026-11-08T16:44:21+00:00 — BrunoSuDu

Approved the exact one-commit, one-push and one-PR proposal on `docs/vm2-monitoring-image-backfill-e8e0189` based on `e8e0189`. Target the same remote task branch and a PR to develop. This is publication approval for the ten documentation paths only. Production state remains the verified earlier attempt 2. Publication outcomes pending cutoff verification. [Approval and scope](interactions/2026-11-08.md#monitoring-vm2-20261108-publish--bruno-su-du-brunosudu)

### README architecture and access review — 2026-11-08T17:15:50.624896+00:00 — jnmonsanto

README now opens with production VM2 10.17.0.230, GET health/OpenAPI and POST classify access, network requirements and example. Added three-VM/release diagram, exact artifact lifecycle, Python call/config/dependency flow, Docker roles and historical feature-study explanation. Corrected stale Delivery timeout 90 to actual 480 minutes; distinguished baseline_delivery.json from frozen delivery.json and both from live setting/model identity. Read-only GitHub confirms Deployment 42489530308 attempt 2 success; direct approved GET /health returned 200 ready=true monitoring_ready=true. No classification POST or live hardware/VM3/database audit. Documentation checks only, no implementation/build/training/commit/push/PR/VM mutation. Existing three dirty records preserved. Evidence: [interaction](interactions/2026-11-08.md), [README](../../README.md).

### Feature-analysis export documentation — 2026-11-08T17:18:23.195939+00:00 — jnmonsanto

README feature-only notebook section expanded with exact setup, sampling/data boundary, five analysis steps, eleven artifact entries (including conditional shortlist), interpretation limits and explicit handoff to training. Source notebook read but not executed/changed; export names verified against cells.

### Group-first README — 2026-11-08T17:22:47.549958+00:00 — jnmonsanto

README now starts with project/group table, followed by Contents and production access. Contents follows actual section order. Assignment roster confirms names only; student numbers requested and pending, explicitly labeled rather than guessed. Documentation-only order/whitespace validation passed.

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Corrected stale no-arrival defaults in delivery/unified/all_models/logistic_feature_grid (baseline already full), and categorical_robust source profile now includes arrival hour/minute: eight raw sources/twelve logical features. User's explicit arrival-unless-dropped policy supersedes prior historical freeze rationale; earlier assistant explanations did not correctly reflect current intended default. Shared builder already honored drop_sources; audit found no extra filter in selection/export/tracking/build context/API. Updated synthetic packaging and raw-input fixtures, static OpenAPI/current guides/README; historical freeze evidence retained with superseding note. Added end-to-end tests for no drop/every individual source drop, exact exported config/build-context/API and missing-arrival validation. Existing artifacts retain embedded config; no automatic production change. Full escalated Python3.10 suite:731passed21opt-in-skipped3warnings,139.57s; current config-enumeration test separately1passed after small assertion refinement. Whole-tree Ruff/mypy51/schema/Delivery26-fit dry-run/whitespace/README link checks pass. No actual BTS training, Docker build/publication, VM/GitHub mutation, commit or push.

### README arrival/API reconciliation — 2026-11-08T17:42:20.440056+00:00 — jnmonsanto

README reconciled with eight raw/twelve logical default features, all shipped configs including arrival unless explicitly dropped, exact export/deployment boundary, per-flight extra/missing/invalid behavior, whole-batch400 and strict outer instances envelope, missing-arrival error example and retained731passed21skipped/focused4passed evidence. No source changes or test rerun. Documentation checks passed.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

Created26-page A4LNCS intermediate report under docs/report/ from current README, qualified by newer memory evidence. Includes math/algorithm/rationale,676fit baseline versus selector sweep, temporal nesting/Q4, code/configuration, VM/Docker/Actions/MLflow/API/monitoring, historical scores and limitations. PDF compiled/rendered/visually reviewed; editable TeX, clean Overleaf ZIP and source manifest available. Overleaf browser tab enumerated but UI operations repeatedly failed before/after requester reconnection and runtime reset; no Overleaf edits or uploads occurred. Existing source unchanged, no new training/tests/deployment/commit/push.

2026-11-24 — dtoandre. Checkout inicialmente limpo em main ae95a2d (merge do PR #34), origin/main local no mesmo commit e origin/develop local em 32b6788. O repositório inclui treino temporal para atrasos de voos BTS, API por lotes, MLflow, quatro workflows e monitorização. A evidência de produção consultada é histórica. Relatório intermédio em docs/report/.
2026-11-24T16:31:46.9037073+00:00 — dtoandre. Revalidação local: main e origin/main em ae95a2d, origin/develop em 32b6788. À entrada havia cinco caminhos de memória modificados ou novos. Sem alterações de implementação observadas.
2026-11-24T17:07:39.7780382+00:00 — dtoandre confirmou o desenho pretendido: treino, engenharia de features e validação cronológica locais no Jupyter; apenas teste dos pipelines finalistas congelados na VM. Implementação pendente. Q4 historicamente usado para seleção.
2026-11-24T17:11:52.3878863+00:00 — dtoandre. Correção que prevalece sobre sugestões anteriores: períodos cronológicos separados para treino e validação locais; exportar o melhor pipeline de cada modelo segundo validação; Q4 exclusivo para testes na VM. Sem escolha de vencedor global pedida. Datas pré-Q4 ainda propostas.
2026-11-24T17:21:08.7035718+00:00 — dtoandre. Sincronizado com develop em 9088ba1 (PR #35). Nova verificação de promoção em Deployment; decisão anterior de treino local continua por implementar.
2026-11-24T17:38:52.8768181+00:00 — dtoandre. Implementado localmente em feat/testes-validacao: treino 2022, validação pré-Q4 2023, um finalista congelado por família. Delivery testa Q4 e publica a escolha prévia local. Notebook sintético 8 receitas / 2 finalistas, suite 753 passaram / 23 skips / 3 avisos QDA, teste adicional promoção aprovado. Sem treino BTS, transferência, commit, push, staging ou VM.
2026-11-24T17:56:38.4663696+00:00 — dtoandre. Protocolo multi-seed implementado localmente: 5+ seeds, ranking por família em folds de treino 2022, validação separada, comparação média Q4 no PR, identidade do vencedor verificada depois do merge em develop e promoção do digest em main. Q4 agora é seleção. Notebook sintético 24 receitas, 610 fits previstos, 10 pipelines; 754 testes passaram e 23 skips. Sem execução em infraestrutura.
2026-11-24T22:18:29.3047563+00:00 — dtoandre. Configuração única em configs/training/notebook.json (models, features.source_sets, validation.seeds); manifesto verificado no PR e na VM1. Q4 real exclusivo da VM1 após successful push CI em develop. MLflow com execução por família, métricas por seed, configuração e registo do vencedor. README atualizado. Suite final 757 pass/23 skips/3 avisos, validação sintética do notebook e tracking real em armazenamento temporário. Ainda sem confirmação nas VMs e sem publicação.
2026-11-24T22:35:11.3272722+00:00 — dtoandre aprovou o commit e push com todos os 30 caminhos, incluindo a nota vazia. Resultados pendentes no cutoff.
2026-11-24T22:42:55.1960835+00:00 — dtoandre. Reconciliação local: pipeline multi-seed do notebook e Q4 na VM coexistem com contrato leaderboard (fallback por linha e callback /labels). Ainda sem publicação desta integração.

## 2026-12-03 reading checkpoint — José Nuno Monsanto

Completed sequential project-text familiarization outside docs: 170 text files, including all 48 files under tests, all notebook text/stored outputs/metadata and 15 decoded plots. Coverage details and read ranges are in interactions/2026-12-03.md (SOURCE entries); the file/hash checkpoint is snapshots/2026-12-03-outside-docs-reading.tsv. Ten finalist blobs (424231 bytes) were byte-read and SHA256-verified; static pickle inspection reached joblib raw-array blocks, so their contents are **not claimed fully interpreted**. No deserialization or application/test execution occurred. The 72 internal .git files were excluded from project-content reading. Empty .agents/.aws/.codex directories and absence of symlinks verified.

Live local Git at this boundary: main tracks origin/main, HEAD 223b1a7b63f4698f396ca0635a7a8435ce70c7e2; tracked/staged source unchanged, all 392 tracked index flags H. Local memory updates remain uncommitted. No fetch, remote verification, commit, push or deployment performed. Existing source now implements flight inference/training/monitoring; older scaffold descriptions in AGENTS are historical. The current Delivery workflow evaluates frozen notebook finalists on Q4 and packages exact selected seed bytes; this reading does not establish current deployed state or fresh test results.


## 2026-12-03T21:09:49.211722+00:00 remaining-binary/Git inspection — José Nuno Monsanto

Supersedes the preceding partial binary/Git coverage limitation for **safe static inspection**. All ten current finalist artifacts (424231 bytes) fully parsed through exact EOF by a temporary inert symbolic opcode inspector; all 60 raw arrays decoded, no external constructor/reducer invoked. Embedded configs/seeds/fingerprints match the manifest; numeric values finite; all five trees have valid connected acyclic child references and depth 8. Two retired historical model pickles also fully inert-parsed (eight arrays). No model loaded or executed.

Every current physical .git file (81 files, 7683036 bytes) byte-read and accounted, including all 51 loose objects, pack/idx/reverse-index, full text of 14 sample hooks, refs/reflogs/config and working index. All 1384 available objects, including unreachable, consumed and checked: 89 commits, 461 trees, 834 blobs. All 1333 packed entries CRC/zlib/length and pack/index/reverse-index checks pass; all 392 working-index entries and 60 cache-tree entries decoded. git fsck --full --strict --no-reflogs and verify-pack pass; eight dangling trees preserved. All 17 binary Git blobs accounted; historical PDFs/ZIP are exact current-doc matches. Credential-note content and reflog emails protected from outputs/records.

Evidence: snapshots/2026-12-03-model-static-inspection.json, snapshots/2026-12-03-retired-model-static-inspection.json and snapshots/2026-12-03-git-static-inspection.json; actions in interactions/2026-12-03.md BINARY-GIT entries. Static byte/structure coverage is distinct from manual line-by-line rereading of every historical source revision, runtime testing and live remote verification. No source changes, tests, network, hooks, model execution, commit or push. Prior 180-file outside-docs checkpoint unchanged.

## 2026-12-03T22:31:21+00:00 current-state review continuation — José Nuno Monsanto

Reused the same-day full-reading and coverage evidence recorded in `interactions/2026-12-03.md` and the dated snapshots: onboarding and memory records, current documentation, and the 180-file outside-docs project-text review. The current daily log was read through line 1709 before this continuation. No historical Git revision was read for this review. A fresh read-only Git check confirmed `main`/`origin/main` at `223b1a7b63f4698f396ca0635a7a8435ce70c7e2`, no staged paths, and no non-`H` index flags. Current dirty/untracked paths are memory records and snapshots only; no source, configuration, workflow, script or test path changed. No deployment, remote state or test/build/training result was newly verified. Detailed status: `REPOSITORY_STATE.md`; interaction evidence and coverage boundary: `interactions/2026-12-03.md`.
