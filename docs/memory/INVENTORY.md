# Repository and documentation inventory

## Lifecycle documentation — 11 December 2026 — @jnmonsanto

The [project lifecycle guide](../planning/PROJECT_LIFECYCLE.md) is the
cross-domain map of historical evidence, reproduction and local release
design. README, DVC, CI/CD, monitoring and compact/temporal search guides
were reconciled; the [bounded checkpoint](snapshots/2026-12-11-lifecycle-documentation.tsv)
records their identities, not a whole-tree scan.

## Cascade release integration - 11 December 2026 - @jnmonsanto

The local [rollout](../../scripts/deployment/operational_rollout.py), DVC
Q4 and release workflows, focused tests and
[work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md#local-release-chain-integration--11-december)
are covered by the [bounded checkpoint](snapshots/2026-12-11-cascade-release-integration.tsv).
This is not a full inventory or proof of a remote release.

## Operational prior foundation - 10 December 2026 - @jnmonsanto

[Prior calculator](../../laia_operational/priors.py) and
[focused tests](../../tests/features/test_operational_priors.py) add
mode- and receipt-aware arrival priors without changing the research source
tree. They are not yet integrated with training, serving or the ledger.
The [development narrative](../model-development/PROJECT_EVOLUTION_SINCE_PR_52.md)
now records the subsequent cascade research and operational transition.

## Hierarchical research CI - 10 December 2026 - @jnmonsanto

[CI notes](../cicd/HIERARCHICAL_RESEARCH_CI.md) describe the separate
metadata and opt-in trusted-model checks for five DVC-tracked cascade
artifacts. DVC content exists locally; remote publication remains pending.
[Bounded checkpoint](snapshots/2026-12-10-hierarchical-ci.tsv) records
the directly changed CI and contract paths, not a full repository scan.

## Full hierarchical comparison - 10 December 2026 - @jnmonsanto

[Full research report](../model-development/experiments/2026-12-10-hierarchical-full.md)
records the five-seed comparison and recovery. The
[cache-only runner](../../scripts/training/run_hierarchical_cached_research.py)
verifies feature-cache and source provenance before fitting. The ignored
local output directory is `artifacts/hierarchical-full-2026-12-10-cached/`.

## Hierarchical pilot - 10 December 2026 - @jnmonsanto

[Pilot report](../model-development/experiments/2026-12-10-hierarchical-pilot.md)
documents the corrected real-BTS matched comparison, input provenance,
initial invalid run and limitations. Reproduction inputs and outputs are in
the git-ignored `artifacts/hierarchical-pilot-2026-12-10-v2/` directory.

## Reduced-input research implementation - 10 December 2026 - @jnmonsanto

Added [BTS replay](../../laia_flights/data/hierarchical_replay.py),
[historical priors](../../laia_flights/features/hierarchical_priors.py),
[schedule/departure context](../../laia_flights/features/hierarchical_context.py),
[feature composition](../../laia_flights/features/hierarchical_research.py),
[paired training](../../laia_flights/training/hierarchical_research.py) and
[research CLI](../../scripts/training/run_hierarchical_research.py), plus
focused data/feature/training tests. The
[plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
records simulated-source assumptions and unavailable full-architecture gates.
The [13-path checkpoint](snapshots/2026-12-10-reduced-research.tsv) covers
these additions, the earlier classifier/test and the plan.

## Alternative classifier foundation - 10 December 2026 - @jnmonsanto

Added [two-stage classifier](../../laia_flights/models/hierarchical.py) and
[focused tests](../../tests/training/test_hierarchical_classifier.py).
The [implementation plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
records José's approved reduced-input research decisions and explicitly
distinguishes the incomplete standalone classifier from an operational
pipeline. The [bounded checkpoint](snapshots/2026-12-10-hierarchical-classifier.tsv)
covers these three paths only. No real-data experiment or deployment occurred.

## Hierarchical plan and evolution narrative - 10 December 2026 - @jnmonsanto

Added [implementation plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
and [post-PR narrative](../model-development/PROJECT_EVOLUTION_SINCE_PR_52.md).
The former specifies the full requested architecture and unresolved gates;
the latter describes provenance, current evidence and intended direction.
These are local documentation, not an authorized implementation or release.
The [bounded checkpoint](snapshots/2026-12-10-hierarchical-plan.tsv) covers
only these two documents.

On the subsequent alternative-pipeline question, the plan was updated to
preserve the existing paths, defaults and contracts. Its new one-file hash is
recorded in [alternative-plan checkpoint](snapshots/2026-12-10-alternative-plan.tsv);
the earlier checkpoint retains the previous content hash.

## Matched history predictor regression repair - 9 December 2026 - @jnmonsanto

Verified the three-probability matched predictor and repaired stale regression
coverage for kernel history settings, required scheduled duration, and v2
history schema expectations. The implementation uses a base predictor for all
rows and an optional history predictor for complete eligible rows with all
classes; cold-start rows remain classifiable without fabricated probabilities.
The history fit budget is doubled when both members are requested. See
[predictor](../../laia_flights/models/predictor.py),
[training integration](../../laia_flights/training/__init__.py),
[history serving](../../laia_flights/serving/history.py), and the affected
test modules:
[training resume](../../tests/training/test_training_resume.py),
[ingestion](../../tests/monitoring/test_history_ingestion.py), and
[backup/reconciliation](../../tests/monitoring/test_history_backup.py).
365 focused integration tests passed, followed by 106 estimator/history tests
after a type annotation fix; Ruff and configured mypy passed. No full-suite,
real-data or deployment evidence is implied. The four-path bounded checkpoint
is [matched-history-regressions.tsv](snapshots/2026-12-09-matched-history-regressions.tsv).

## Completed paired history study - 9 December 2026 - @jnmonsanto

Added [comparison report](../model-development/experiments/2026-12-09-paired-history/REPORT.md),
[derived JSON](../model-development/experiments/2026-12-09-paired-history/comparison.json)
and [30 seed/size rows](../model-development/experiments/2026-12-09-paired-history/per-seed.csv).
Both fresh local artifact directories `paired-phase-a-*-2026-12-09-1630`
completed and remain preserved; no raw data/model copies added to documentation.
README, plan/current records and findings distinguish marginal measured benefit
from production readiness. The [study checkpoint](snapshots/2026-12-09-paired-history-study.tsv)
adds reviewed presets/report/output JSON evidence to the unchanged 22-path
implementation boundary. No source/configuration or release change.

## Post-backup receipt reconciliation - 9 December 2026 - @jnmonsanto

Added [reconciliation module](../../laia_flights/monitoring/history_reconciliation.py);
extended the existing operator CLI with capture/reconciliation and extracted
shared audit/publication helpers from coordinated backup. Extended existing
backup and complete compact synthetic integration tests. No dependency or
production entrypoint/configuration change. README, feature-store plan and
current records distinguish staged recovery from final cutover and later
receipts. No real snapshot, dataset/model output or installed service added.
The [bounded twenty-two-file checkpoint](snapshots/2026-12-09-history-reconciliation.tsv)
extends the supervision boundary with the new reconciliation module.

## Uninstalled research supervisor templates - 9 December 2026 - @jnmonsanto

Added [shared supervisor entrypoint](../../scripts/monitoring/history_service.py),
[placeholder argument configuration](../../configs/monitoring/history-research.args.example.json)
and [two research-only systemd units](../../configs/monitoring/systemd/).
Updated existing serving/operator helpers and runtime/compact integration
tests; no monitoring/training library or dependency change in this task.
README, feature-store plan and current records describe policy, evidence and
unverified operational gates. The
[bounded twenty-one-file checkpoint](snapshots/2026-12-09-history-supervision.tsv)
extends the prior runtime boundary with four new implementation/template
paths. No real-data/model output, installed service or production release
artifact was added.

## Historical research runtime - 9 December 2026 - @jnmonsanto

Added [separate research serving CLI](../../scripts/monitoring/history_serve.py)
and [runtime tests](../../tests/serving/test_history_runtime.py). Updated
existing ingestor's opt-out initialization, shared operator file-admission
wording and two existing ingestion/compact tests. Six source/test paths
changed, with no dependency or production configuration change. README,
feature-store plan and current records describe approved policy and limits.
The [bounded seventeen-file checkpoint](snapshots/2026-12-09-history-runtime.tsv)
extends the prior schema boundary with the two new files. No data/model,
image, service unit or deployment artifact was added.

## Schema lifecycle safeguards - 9 December 2026 - @jnmonsanto

Updated nine existing source paths: monitor/history schema validators,
serving adapter/API, backup/replay/ingestion/service and operator CLI.
Extended six existing monitor/history/compact test files. No application
source file or dependency was added. README, feature-store plan and current
records describe approved policy and limits. The
[bounded fifteen-file checkpoint](snapshots/2026-12-09-history-schema.tsv)
extends the prior backup checkpoint with five existing source/test paths
newly covered by this boundary, not five newly created files.
No physical schema change, actual migration or deployment artifact was added.

## Coordinated history recovery archives - 9 December 2026 - @jnmonsanto

Added [backup module](../../laia_flights/monitoring/history_backup.py) and
[focused backup tests](../../tests/monitoring/test_history_backup.py).
Updated existing SQLite backup helper, monitor/history existing-only
constructors, operator CLI and compact synthetic integration test; six
source/test paths changed in this task. README, feature-store plan and
current records describe approved policy, commands and limits. The
[bounded ten-file checkpoint](snapshots/2026-12-09-history-backups.tsv)
extends the prior recovery boundary with both new paths. No dependency,
real-data/model artifact or deployment output was added; prior work remains.

## Historical recovery and remediation - 9 December 2026 - @jnmonsanto

Added [replay worker](../../laia_flights/monitoring/history_replay.py) and
[operator CLI](../../scripts/monitoring/history_replay.py). Updated existing
monitoring ledger/ingestor, history event write guard and tuple/Row binding
compatibility; extended two existing test files. README, feature-store plan
and current records describe approved policies and operational limits.
Added [bounded eight-file checkpoint](snapshots/2026-12-09-history-recovery.tsv).
No dependency, real-data/model output, service configuration or deployment
artifact was added; prior local work remains preserved.

## Historical serving integration - 9 December 2026 - @jnmonsanto

Added [history serving adapter](../../laia_flights/serving/history.py) and
[API tests](../../tests/serving/test_history_api.py). Updated existing API/
OpenAPI, shared event metadata/snapshot validation, ingestion schedule resolver,
seed CLI reuse and existing synthetic compact seed integration test. README,
feature-store plan and current records describe the opt-in path and limits.
Added [bounded eight-file checkpoint](snapshots/2026-12-09-history-serving.tsv).
No dependency, real-data/model artifact or deployment output was added;
ordinary runtime configuration and all prior work remain preserved.

## Model-bound history seeding - 9 December 2026 - @jnmonsanto

Added [seed builder/activation CLI](../../scripts/training/history_seed.py).
Updated existing event-store batch insertion, shared compact eligibility
iterator, immutable history digest and two existing test files. Refreshed
the feature-store plan and current memory records. The
[bounded seed checkpoint](snapshots/2026-12-09-history-seeding.tsv) covers
these six source/test paths. No dependency, model artifact, real-data seed
or deployment output was added. Earlier local work remains preserved.

## Mixed-feature paired presets - 9 December 2026 - @jnmonsanto

Corrected the two existing untracked `configs/training/paired-phase-a-*.json`
presets to the released LightGBM recipe and bounded single-point workload.
Updated compact planning and two existing tests; refreshed feature-store
plan/current state. Added a [bounded six-file checkpoint](snapshots/2026-12-09-mixed-paired-presets.tsv)
including the unchanged released manifest as reference. No new executable,
dependency, trained artifact or real-data output was added; prior run
artifacts and all unrelated work remain preserved.

## History research-export integration - 9 December 2026 - @jnmonsanto

Existing sampler/checkpoint/export/CLI/contract and VM/frozen packaging/
Delivery modules updated; two existing training test files extended.
No new executable, dependency, data or model artifact was added in this
continuation. The existing feature-store plan and current memory records
were refreshed; the [bounded ten-file checkpoint](snapshots/2026-12-09-history-export-gate.tsv)
adds code/test identity evidence. Earlier untracked history prototypes and
study presets remain preserved, not reattributed to this step.

## Mixed release adoption candidate - 8 December 2026 - @jnmonsanto

configs/finalists/:replacedmanifest,addedexperiment/selection/validationaudits,
added4mixedselectedblobs,removedexact10legacyblobs. OriginalsretainedinGitand
completedstudyruns. Onehandofftestupdated;README/adoptionguide/handoffguide/
categoricalreportcrossreferencealigned. No newworkflow/dependencies.
[Before11files](snapshots/2026-12-08-mixed-adoption-before.tsv) /
[after8files](snapshots/2026-12-08-mixed-adoption-after.tsv),explicitartifacthashes.
Metadata/auditfilesarepartofrelease;diagnosticmodels/checkpoints/dataexcluded.

## Develop integration inventory - 8 December 2026 - @jnmonsanto

Incoming5files:CIworkflow,CIoverview,newrunnerdecision,workflowpolicytests and
monitoringconfigtests. Conflictingoverviewreconciled;README/usageoperations and
twohistoricalplanentrynotesaligned. No source/model/data/dependencychanges.
Mandatorymemory/backfillalsoincludedinexplicitlyapprovedlocalmerge.

## Approved commit preparation - 8 December 2026 - @jnmonsanto

Added [precommit snapshot](snapshots/2026-12-08-commit-preparation.tsv),
refreshedmandatoryrecords.111existingmodified/newapprovedpathspluspreparation
records;nomodel/data/credentialfileadded. Frozenreleasebundleunchanged.
Commitnotyetobserved;read-onlypostcommitoutcomedeferredtofutureinteraction.

## Completed categorical evidence - 8 December 2026 - @jnmonsanto

Added [categorical experiment report/evidence](../model-development/experiments/2026-12-08-categorical/REPORT.md):
REPORT.md,results.json,comparison.csv,learning-curve.csv,per-seed.csv,
selection-summary.json,experiment.json,run-identity.json.
UpdatedREADME,temporalguide andpreviousmixedreportcrosslink. Generatedfromsaved
JSON/checkpoint,notfreshfits/predictions. Neitherartifactbundles norrelease
configsmodified. No source/config/dependencychanges.

## GPU-isolation recovery - 8 December 2026 - @jnmonsanto

Sevenpathsupdated: execution.py,parallel.py,execution schema,categoricalpreset,
paralleltestfile,README,temporalguide. No new executablefile/dependency.
[Before82path checkpoint](snapshots/2026-12-08-gpu-isolation-before.tsv).
[After82path checkpoint](snapshots/2026-12-08-gpu-isolation-after.tsv) and
[Git boundary](snapshots/2026-12-08-gpu-isolation-git.txt):7changed/75unchanged.
New authorizedruntimeoutput: artifacts/temporal-categorical-isolated-2026-12-08
and siblingconsolelog; originalinterruptedoutput preserved. Not modelquality
evidence untilcomplete. Runtimeartifacts/data/secrets/mutablelogs nothashed.

## Fixed categorical grid implementation - 8 December 2026 - @jnmonsanto

Added [temporal-categorical.json](../../configs/training/temporal-categorical.json).
Modified compact engine,training schema,frozen contract,twoexisting test files,
README andcompact/temporal guides. Old compact/temporal-large configurations and
allcoveredworkflow/unrelatedsource paths unchanged. New generated checkpoints:

- [Before81paths](snapshots/2026-12-08-fixed-categorical-before.tsv).
- [After82paths](snapshots/2026-12-08-fixed-categorical-after.tsv).
- [Delta8modified/1added/73unchanged](snapshots/2026-12-08-fixed-categorical-delta.tsv).
- [Read-only Git boundary](snapshots/2026-12-08-fixed-categorical-git.txt).

No new executable scripts, model/data artifacts or narrative report files.
Hash coverage excludes secrets, binary models/data,caches,Gitinternals and
mutablelogs/state. Synthetic test outputs are temporary pytest-owned files.

## CI-grounded architecture refresh - 8 December 2026 - @jnmonsanto

Updated10existing topic/entry documents: README; cicd0/2/6/7/8; planning0;
usage0/5; monitoring0. Canonical current architecture is now
[cicd2](../cicd/2_CICD_SUMMARY.md); dated plans retain their original evidence.
No new implementation or standalone report. New generated checkpoints:

- [Before126paths](snapshots/2026-12-08-ci-architecture-before.tsv).
- [After126paths](snapshots/2026-12-08-ci-architecture-after.tsv).
- [Delta10docs/116unchanged](snapshots/2026-12-08-ci-architecture-delta.tsv).
- [Gitboundary](snapshots/2026-12-08-ci-architecture-git.txt).

Coverage includes source/config/workflows and targetdocs/originalmonitoringsummary;
excludes all secrets, binary models/data, caches, Git internals and mutable logs/
state. This is checkpoint monitoring, not a continuous watcher.

## Monitoring documentation refresh - 8 December 2026 - @jnmonsanto

User-added original [monitoring work summary](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
was alreadypresent at intake and is preservedunchanged; its body attributes
the work toBrunoSuDu. EditedexistingREADME,monitoring0/1/2/3 andVMallocation
guide;historicalmonitoring4/5unchanged. No application/config/report additions.
New checkpoint files:

- [Before46paths](snapshots/2026-12-08-monitoring-docs-before.tsv).
- [After46paths](snapshots/2026-12-08-monitoring-docs-after.tsv).
- [Delta:sixdocsmodified/40pathsunchanged](snapshots/2026-12-08-monitoring-docs-delta.tsv).
- [Gitboundary](snapshots/2026-12-08-monitoring-docs-git.txt).

Coverage includes scopedmonitoringsource/config/workflows andoriginaldocs,
not secrets/runtimedatabases/data/models/caches/Gitinternals/mutablelogs.
No continuouswatcher or infrastructureaction was established.

## Completed four-model documentation - 8 December 2026 - @jnmonsanto

New context [2026-12-07-four-models](../model-development/experiments/2026-12-07-four-models/):
REPORT.md plus generated results.json,learning-curve.csv,per-seed.csv,
selection-summary.json,experiment.json,run-identity.json.
No code/tooling/model/data additions. Updated existing README,DVCsetup,
temporal/generic/configurable/compact guides,trainingusage andDelivery guide.
New Lisbon-date [interaction continuation](interactions/2026-12-08.md).
New checkpoint artifacts:

- [15path SHA256/bytes inventory](snapshots/2026-12-08-four-model-documentation.tsv).
- [Comparison delta](snapshots/2026-12-08-four-model-documentation-delta.tsv):
  six modified covered docs,two newly-coveredexistingdocs,seven added report/
  generatedevidencefiles;newly-covered does not mean newlycreated.
- [Read-only Git boundary](snapshots/2026-12-08-four-model-documentation-git.txt):
  branch/HEAD,status,emptyindex,relevantflags,recentfivecommits.

No application removals. Checkpoint excludes mutable logs/state,Gitinternals,
dependencies/caches,datasets/modelbinaries andallsecretmaterial.
Prior source/config/test/notebook boundaries and50run-source hashes unchanged.
No continuous watcher implied.

## Original-data launch preparation - 7 December 2026 - @jnmonsanto

Existing temporal preset/guide updated, no application file additions.
New [two-file checkpoint](snapshots/2026-12-07-four-model-launch.tsv) covers
working OpenCL preference and original-data run guidance/results counts.
No new dataset/model/run output; original inputs preserved.

## DVC/GPU default continuation - 7 December 2026 - @jnmonsanto

No new application paths. Updated existing CLI/execution/CatBoost adapter,
three active configs, notebook, six regression modules and six guides.
New [19path checkpoint](snapshots/2026-12-07-dvc-default-gpu-first.tsv)
supersedes prior hashes only for those paths. No dataset/model/secret coverage
changes; mutable records excluded. Earlier inherited untracked files preserved.

## Local DVC input support — 7 December 2026 — @jnmonsanto

New [data helper](../../laia_flights/data/dvc_inputs.py) and
[input/CLI/export tests](../../tests/training/test_dvc_inputs.py).
Existing checkpoint/CLI/export/contract modules, optional DVC requirements,
README/DVC setup/training usage/temporal guide updated. No dvc.yaml, lockfile,
new pointer or model artifact. [Task hashes](snapshots/2026-12-07-dvc-local-inputs.tsv)
cover11nonmemorypaths; existing snapshots remain historical evidence.

## Four-model temporal configuration — 7 December 2026 — @jnmonsanto

Modified existing [preset](../../configs/training/temporal-large.json),
[dependent regression](../../tests/training/test_temporal_large.py),
README, temporal/generic guides and historical report configuration reference.
Only new file is mandatory [six-path checkpoint](snapshots/2026-12-07-temporal-four-models.tsv).
No new model/source/configuration file; original fitted bundles retained.
Historical report links the old Git configuration; new root preset is not
silently treated as provenance for the completed three-family study.

## DVC documentation refresh — 7 December 2026 — @jnmonsanto

Updated existing README, two [DVC guides](../dvc/), current
[Delivery guide](../cicd/7_CONFIGURABLE_DELIVERY.md), usage training/repository/
operations guides and [monitoring operator guide](../monitoring/1_LOCAL_MONITORING.md).
New mandatory bounded [documentation checkpoint](snapshots/2026-12-07-dvc-documentation.tsv).
No new implementation or dataset pointer: exactly two raw-data pointers exist;
rounds.dvc remains prospective. Historical guides/reports retain their evidence;
current false DVC-unimplemented claims are corrected.

## Generic protocols inventory — 7 December 2026 — @jnmonsanto

New task files:
- [Generic protocol guide](../model-development/GENERIC_PROTOCOLS.md).
- [Six-model opt-in](../../configs/training/generic-six-models.json).
- [Version2 catalog](../../configs/training/policies/model-baselines-v2.json).
- [Native CatBoost adapter](../../laia_flights/models/catboost.py).
- [Adapter regressions](../../tests/training/test_additional_models.py).
- [Generic protocol/export regressions](../../tests/training/test_generic_protocols.py).

Updated registry, schema/catalog loading, compact/staged/configuration engines,
native representation/cache/checkpoint identity, frozen exporter/verifier,
Delivery catalog packaging, runtime dependency pins, dependent tests, README
and historical-guide navigation. Original v1 catalog and study artifacts retain
their bytes. [Source checkpoint](snapshots/2026-12-07-generic-protocols.tsv)
is bounded task-file monitoring, not a full-tree inventory/continuous watcher.

## PR43 checkpoint — 7 December 2026 — @jnmonsanto

Created [PR43](https://github.com/LAIA-Project/LAIA/pull/43) from pushed8458031
to develop53e966b. Full208changed paths,84outside historicalmemory scope,
include earlier model studies and generic Delivery, not just latestrename.
No repository implementation/newartifact files created for PR preparation.
Temporary session-body input removed after remotebody verification.
CLI installed with express authorization; source/dependency manifests unchanged.
Current mandatory backfill/PR records dirty locally, not automatically committed.

## Generic frozen-export Delivery — 7 December 2026 — José Nuno Monsanto

New [preparation CLI](../../scripts/training/prepare_frozen_bundle.py) reuses the
strict verifier and checksum-copy prior art; no new model/schema/runtime format.
Changed CI/Delivery workflow input and isolated preparation/runtime wiring,
focused seed-handoff/workflow tests plus the existing temporal full-export
integration, README, Delivery guide and handoff guide.
No notebook, study configuration, trained artifact or original run changed.
Local validation and adoption boundaries are in the
[daily interaction record](interactions/2026-12-07.md). Older inventory
statements remain historical, not current deployment evidence.
Regression273passed/1skipped; extended temporal preparation integration,
Ruff/mypy67passed. Checkpoint coverage is task/contract files, not a full-tree
or continuous monitoring claim.
Checkpoint [hash/delta](snapshots/2026-12-07-generic-delivery-154909-files.tsv)
and [Git boundary](snapshots/2026-12-07-generic-delivery-154909-git.txt)
preserve earlier snapshots and disclose subsequent logging writes.

## Temporal-large implementation verified — 7 December 2026 — José Nuno Monsanto

New authorized opt-in configuration
[`temporal-large.json`](../../configs/training/temporal-large.json) and
[study rationale/runbook](../model-development/TEMPORAL_LARGE_SEARCH.md).
README study-history step 6 and compact/usage guides preserve earlier history.
All-policy 50k/100k/200k scope was confirmed by the requester; 200k export is
prespecified. Source/schema/tests implemented by one coding agent; parent handled
documentation, logging and source-frozen integration verification.
Final suite920passed/22skipped; Ruff/mypy66sourcefiles,10configs,
historical release and both completed full/thin bundle contracts passed.
66 preserved run files unchanged. No full BTS run or remote operation.

Final [manifest](snapshots/2026-12-07-temporal-large-final-010224-files.tsv),
[delta](snapshots/2026-12-07-temporal-large-final-010224-delta.tsv) and
[Git snapshot](snapshots/2026-12-07-temporal-large-final-010224-git.txt)
supersede the intake boundary below; record coverage and final counts in the
daily interaction log. No source/default/deployment claims derive solely from
these snapshots.

Intake [manifest](snapshots/2026-12-07-temporal-large-intake-001723-files.tsv),
[delta](snapshots/2026-12-07-temporal-large-intake-001723-delta.tsv) and
[Git checkpoint](snapshots/2026-12-07-temporal-large-intake-001723-git.txt)
cover 329 files during implementation; 11 changes versus the previous fit
estimate boundary, including agent source changes already in progress.
29 tracked modifications/147 untracked at that check, nothing staged or
specially flagged; branch/HEAD unchanged. The in-progress boundary is retained.

## Fit/time estimate checkpoint — 2026-12-07T00:04:36+00:00 — José Nuno Monsanto

Planning-only response estimated a four-fold paired encoding-by-small-grid study:
~879 fits with current per-family imbalance policies held fixed, ~909 including
two larger-sample learning-curve sizes; repeating all three policies would be
~2,031–2,061 fits. Runtime estimates are explicitly uncertain and derived from
the measured compact run. The report confirms 975 total classifier fits
(960 screen/grid, 15 final refits), 646.03 seconds of timed search calls and
27m46s total journal elapsed; peak RSS was not externally measured. No
implementation/run/test initiated. Live Git checkpoint: branch
`feat/model-training-configuration`, HEAD `1f698fa3d81104e873f05bff70f0c7fc65ffc73a`,
29 modified tracked paths, 141 untracked paths, zero staged entries, zero
nonstandard index flags. Snapshot set:
[manifest](snapshots/2026-12-07-fit-runtime-estimate-000436-files.tsv),
[delta](snapshots/2026-12-07-fit-runtime-estimate-000436-delta.tsv) and
[Git status](snapshots/2026-12-07-fit-runtime-estimate-000436-git.txt).

## Next-study recommendation checkpoint — 2026-12-06T23:55:39+00:00 — José Nuno Monsanto

Read-only recommendations recorded in the daily interaction log: broader
forward-chaining evidence and matched encoding/hyperparameter evaluation before
expanding the grid; separate learning-curve and calibration/decision-policy work;
no experiment or implementation initiated. Snapshot set:
[manifest](snapshots/2026-12-06-next-study-recommendations-235539-files.tsv),
[delta](snapshots/2026-12-06-next-study-recommendations-235539-delta.tsv) and
[Git status](snapshots/2026-12-06-next-study-recommendations-235539-git.txt).
Sensitive and ignored paths retain their documented exclusions.

## Configuration/training overview checkpoint — 2026-12-06T23:46:04+00:00 — José Nuno Monsanto

Read-only explanation of preset purposes and current compact process, grounded in
live configs, notebook default, CLI routing and usage/model-development docs.
Snapshot files:
[manifest](snapshots/2026-12-06-config-training-overview-234604-files.tsv),
[delta](snapshots/2026-12-06-config-training-overview-234604-delta.tsv) and
[Git status](snapshots/2026-12-06-config-training-overview-234604-git.txt).
Credential and example environment contents are metadata-only; ignored data,
artifacts, caches and dependencies are excluded. Point-in-time checkpoint only.

## Concurrent interaction reconciliation — 2026-12-06T23:37:22+00:00 — José Nuno Monsanto

Observed the late 23:30Z project-analysis entry after the earlier handoff tail
read; retained it and the earlier memory content, and added a chronological
index entry plus a correction at the current log tail. The prior `233208`
snapshot predates this appended log section. New file/hash, delta and Git
snapshots are recorded as
[manifest](snapshots/2026-12-06-copilot-handoff-233722-files.tsv),
[delta](snapshots/2026-12-06-copilot-handoff-233722-delta.tsv) and
[Git state](snapshots/2026-12-06-copilot-handoff-233722-git.txt).

## Copilot handoff checkpoint — 2026-12-06T23:32:08+00:00 — José Nuno Monsanto

Added [file/hash manifest](snapshots/2026-12-06-copilot-handoff-233208-files.tsv),
[delta from the compact-comparison checkpoint](snapshots/2026-12-06-copilot-handoff-233208-delta.tsv)
and [Git snapshot](snapshots/2026-12-06-copilot-handoff-233208-git.txt). The
manifest excludes Git internals, ignored data/artifacts/caches/dependencies,
symlinks, snapshot files and credential contents. The daily log is covered by this
external snapshot at the checkpoint boundary; its later final-reply append is not
part of that hash. `docs/vm/vm-pws.txt` and `deploy/monitoring/.env.example` are
metadata-only. This point-in-time check is not a continuous watcher.

The earlier `233008` attempt is retained as a superseded checkpoint: its delta
compared unlike coverage for the daily log and `.env.example`. The corrected
checkpoint uses the same content-hash coverage as the prior compact-comparison
snapshot and records those two paths metadata-only.

## Copilot sync inventory — 2026-12-06 — José Nuno Monsanto

Added file/hash, covered-path delta and Git checkpoints under `snapshots/2026-12-06-copilot-sync-*`. Refreshed current state, handoff, open-findings context and daily/index records. Historical records retained. Credential path metadata only; snapshot/caches and Git internals excluded.

## Commit-preparation inventory — 2026-11-09T01:46:00+00:00 — jnmonsanto

Added [commit-prep snapshot](snapshots/2026-11-09-commit-prep-files.tsv) (63
non-memory paths: 48 modified/new tracked-area source, config, test, doc and
workflow files plus the new `docs/report/` set and selector sources). New active
memory: `interactions/2026-11-09.md`, `REFRESH_2026-11-09.md` and earlier 11-09
snapshots, all unstaged. Prior snapshots preserved.

## Baseline selector integration — 2026-11-08T23:19:16+00:00 — jnmonsanto

Added `configs/training/policies/feature-selection-policy.json`, byte-identical
to the user's 23:04 notebook export. Changed baseline admission/budgets,
schema/workflow safe path guard, directly affected Delivery tests and
README/configuration/baseline usage. Nested policies directory is excluded
from ordinary experiment JSON glob. No executable helper or new experiment
configuration needed. Verified 71 affected tests across two runs and both
dry-runs; full training/full-suite remain unperformed. See chronological log
and updated project state for counts and artifact SHA256.

## Fold-local source-selection implementation — 2026-11-08 — jnmonsanto

- Added `laia_flights/features/selection.py`, a versioned policy and artifact
  contract/schema, four-block shared balanced sampling, effect-size/rank/
  stability calculations, and strict artifact admission.
- Extended the training engine/configuration for selector counterparts,
  fold-local top-1…8 plus parameter search, outer/refit rescoring, deterministic
  eligibility/tie-breaks, selection traces, and fit/association-test budgets.
- Added notebook policy export; exact policy-path/selected-config verification
  to Delivery and its workflow; source effects, rank curves, frequencies and
  policy provenance to MLflow logging.
- Added scoring, balancing, validity, leakage, expanded-budget, final-refit,
  Delivery, MLflow and workflow tests. Related regression: 244 passed,
  one known saved-notebook-output check deselected; Ruff/mypy/whitespace passed.
- Updated README, feature/training, model-development, usage and Delivery
  guidance. [Scoped current-file snapshot](snapshots/2026-11-08-feature-selection-final-files.tsv)
  records content hashes without replacing the pre-existing dirty-work baseline.
  Notebook outputs were intentionally preserved. No real BTS run, full suite,
  VM, hosted workflow, GitHub write, commit or push.

## Expanded all-records commit scope — 2026-11-08 — jnmonsanto

Replacement includes original318changed paths:298implementation/docs/current
memory plus20older October/November sync/proposal/SSH/undo/census checkpoint
records. No new source files since tested commit. All history/attribution/
provenance gaps preserved; credential-note coverage metadata-only. Current
backfill/state/index updates are inside existing reviewed paths.

## Q4 finalist comparison — 2026-11-08 — jnmonsanto

New [training/q4.py](../../laia_flights/training/q4.py) streams a shared full/
optional-capped eligible Q4 population and fixed-model metrics.
New [test_q4_selection.py](../../tests/training/test_q4_selection.py) covers
family champion ordering, no Q4 fits, exact winning bytes, cap/full handling,
metric parity, missing-family/quarter/failure/threshold gates and tracking.
Engine/Delivery/schema/baseline/bounded config/workflow/MLflow/smoke updated;
README and usage/training/Delivery guides document Q4 selection role. Original
study records remain historical. Temporary population JSONL not uploaded.

## Expanded baseline recipe — 2026-11-08 — jnmonsanto

Existing baseline_delivery.json now includes allscalers,scheduledarrival and
logistic C grid; explicit budget60010fits,not older1501. Matching exact admission
regression/README/config/baseline guides updated; no new runtime workflow or
external setting changes.

## Baseline release comparison — 2026-11-08 — jnmonsanto

- [configs/training/baseline_delivery.json](../../configs/training/baseline_delivery.json):
  separate fixed-logistic all-date/clock/numeric-full PCA/LDA comparison,5seeds/
  explicit macro-F1/no floors/export/1501fit upper bound.
- [docs/usage/6_BASELINE_DELIVERY.md](../usage/6_BASELINE_DELIVERY.md): exact choices,
  warning precision rationale, PR-merge trigger/GitHub selection/MLflow pinning/
  resource boundaries.
- Existing Delivery test extended to verify exact config shape/admission/budget;
  README/start/config/layout navigation updated,not remote selection.

## Notebook rename — 2026-11-08 — jnmonsanto

`notebooks/01_flight_features_baseline.ipynb` moved to
[notebooks/01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Current references and source-hash checks updated; no change to analytical scope.
Earlier inventory/log/snapshot entries preserve old names and original hashes.

## Stage7 inventory update — 2026-11-08 — jnmonsanto

- `docs/cicd/UNIFIED_TRAINING_COMMISSIONING.md`: current synthetic/software/image/
  MLflow evidence boundary, verified config fit counts, resource pilot ladder,
  automatic-main/default-branch-bootstrap hazard and independent approval gates.
- `docs/planning/UNIFIED_TRAINING_COMMIT_PROPOSAL.md`: exact Conventional Commit/
  breaking change/coauthor, task branch/destination, inclusion/exclusion, intentional
  dirty remainder and logging-cutoff execution sequence; proposal not authorization.
- `docs/planning/UNIFIED_TRAINING_COMMIT_SCOPE.tsv`: every currently changed/new
  named path classified for proposed inclusion or preserved exclusion.
- `docs/memory/snapshots/2026-11-08-stage7-commissioning.tsv`: scoped source/config/
  plan/proposal comparison to Stage6; no credentials or model deserialization,
  environments/cache/mutable log hashing or continuous watcher.
- Current plan/state/findings/handoff/Git snapshot/index/daily record refreshed.
  No application/source/workflow edit or executable tool file added in Stage7.

## Stage6 inventory update — 2026-11-08 — jnmonsanto

- New scripts/training/delivery.py, configs/training/delivery.json,
  deploy/training/Dockerfile and [integration guide](../cicd/CONFIGURABLE_DELIVERY.md).
- New tests/training/test_delivery.py, tests/deployment/test_model_runtime.py,
  tests/deployment/test_training_runtime.py. Updated release/tracking/actual
  MLflow/workflow tests and all3 active CI/Delivery/Staging workflows.
- Runtime Dockerfile includes native libgomp1; exact fitted feature-config file
  checksum now part of new candidate/registry/Staging identity. Legacy fields/
  artifacts retain compatibility. Root model/generated paths unchanged.
- Active README/feature/model/cicd/layout/planning docs updated. Historical frozen
  trainer retained/labeled regression-only. No notebook/runtime JSON change.
- [Scoped checkpoint](snapshots/2026-11-08-stage6-delivery.tsv) compares available
  Stage5 hashes; credentials/model/environment/caches/mutable memory excluded.

## Stage 5 inventory update — 2026-11-08 — jnmonsanto

- Rewritten13-cell output-free feature notebook; new
  [guide](../feature-engineering/FEATURE_ONLY_NOTEBOOK.md) and
  `tests/features/test_feature_notebook.py` (synthetic execution, sampling/review guards).
- `features/study.py` now train-only descriptive/encoding helpers; batched
  extraction in features; training representations retain fitted transformer/
  exact frozen fit only. Removed duplicate tournaments/univariate AUC/model plots.
- Removed four temporary exports (`laia_flights/eda_plots.py`,
  `laia_flights/feature_study.py`, `laia_flights/evaluation.py`,
  `scripts/download_bts.py`); narrowed four durable fitted-class exports.
- Default runtime feature JSON untouched; feature schema path/ordinal enum updated.
  Related tests/docs updated, historical evidence preserved.
- [Stage5 checkpoint](snapshots/2026-11-08-stage5-features.tsv) compares available
  Stage4 paths/hashes; credentials/models/caches/mutable memory excluded.

## Stage 4 inventory update — 2026-11-08 — jnmonsanto

- Contextual library: `data`, `features`, `models`, `training`, `serving`,
  `monitoring`; scripts/tests grouped by data/features/models/training/serving/
  tracking/deployment/monitoring/fixtures as applicable.
- Four configuration JSONs relocated to `configs/training/`. New migration
  compatibility tests and [layout guide](../planning/CONTEXTUAL_REPOSITORY_LAYOUT.md).
- Retired exactly root `app.py`, `train.py`, separately approved `test_api.py`,
  `scripts/train_fixture_model.py`, historical `model_data/model.pkl`.
- Notebook unchanged; durable serialized-class and temporary notebook imports
  retained deliberately. No directory/credential/unrelated work removal.
- [Scoped checkpoint](snapshots/2026-11-08-stage4-contextual.tsv) covers current
  source/config/packaging files and compares available Stage 3 hashes; excludes
  credentials, caches, environments and circular mutable memory hashes.

Older inventory entries below retain historical paths as provenance.

## Stage 3 inventory update — 2026-11-08 — jnmonsanto

- New `laia_flights/training.py`: shared bounded fixed/nested chronological
  procedure evaluation, complete-seed selection and single winner artifact.
- New `tests/test_chronological_training.py`: all-family meaningful grids/fixed
  modes, actual date containment, thresholds, failures and MLflow lifecycle.
- New `docs/model-development/CONFIGURABLE_TRAINING.md`: exact algorithm/config/
  budgets/selection/export/tracking guide and validation evidence.
- Updated shared evaluation/research/schema, thin research CLI, existing tracker
  adapter, related examples/tests/guide. No path moves/deletions or notebook edits.
- [Stage 3 checkpoint](snapshots/2026-11-08-stage3-training.tsv) scopes hashes,
  sizes, prior comparisons and preserved live Git state; no continuous monitoring.
  No secret values/hashes or historical model deserialization.

## Stage 2 inventory update — 2026-11-07 — jnmonsanto

- `laia_flights/research_models.py`: 14 CPU classifier families, separate
  Gaussian/Fisher definitions and label-preserving boosting adapters.
- `laia_flights/research.py`, `configs/experiments/schema.json`: normalized
  seed/count settings, fixed estimator/final seed and declarative model grids.
- `scripts/run_experiments.py`: explicit search refusal pending Stage 3,
  planned inner-fit reporting and separately seeded optional research refits.
- New `configs/experiments/unified_training.json`: search-enabled preview only;
  new `tests/test_training_configuration.py`: Stage 2 semantic/resource tests.
- Updated all-model example, research tests, shared pinned dependency manifests
  and experiment guide. No paths removed/moved; notebook unchanged.
- [Scoped checkpoint](snapshots/2026-11-07-stage2-model-config.tsv) records
  implementation hashes/deltas and notebook identity; it is not continuous
  monitoring or a whole-filesystem inventory. Credentials/model contents excluded.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Initial audit: 2026-10-20 for José Nuno Monsanto. Paths below are relative to the repository root. Every original non-`.git` file was enumerated; text source/workflow/documents were read, PDFs text-extracted, the credential note handled without exposing its value, and the serialized model inspected as bytes only. See inspection boundaries below. Read current files before acting on this snapshot. This inventory describes purpose and behavior, not verified execution.

## Root source and model

| Path | What it contains / how it is used |
| --- | --- |
| `AGENTS.md` | Shared provider-independent entry instructions created in this setup: project context, mandatory language/logging/identity rules, independent authorization boundaries, docs routing and evidence handling. Load before all work. |
| `README.md` | Team onboarding guide requested 20 October: safe allowlisted Docker demo build/run, current CI/CD behavior versus planned flight system, AI startup prompt, documentation routing, explicit action/commit/push/PR/merge authorizations, task branches from develop, independent approval and append-only memory conflict reconciliation. Commands documented, not deployed/tested end to end during authoring. Root entry-point exception expressly requested by user. |
| `app.py` | Flask app; imports joblib/NumPy and immediately loads `model_data/model.pkl` using a relative path. POST `/predict` reads a single `features` vector and returns numeric `prediction`; POST `/predict_batch` reads vectors and returns integer `predictions`. Direct execution starts development server on `0.0.0.0:8000`. No `/classify`, explicit schema validation, readiness or durable event logging. Importing it executes model deserialization. |
| `train.py` | Loads scikit-learn Iris, fits `LogisticRegression(max_iter=200)` on all rows, writes `model_data/model.pkl` with joblib. No held-out evaluation, BTS ingestion, MLflow, config, temporal split or model registry. Executing overwrites the tracked model; not executed in this audit. |
| `test_api.py` | Two Flask test-client tests importing the actual app/model: one checks successful single prediction and presence of its key; the other checks batch response count of ten. Uses Iris vectors. Does not establish flight contract, class correctness, validation, unseen categories, parity or concurrency. Not run in inventory work. |
| `requirements.txt` | Unpinned Flask, scikit-learn, joblib, NumPy and requests. pytest installed separately in CI. No lockfile or declared MLflow/DVC/FastAPI/monitoring dependencies. |
| `Dockerfile` | `python:3.10`, `/app`, pip install requirements, `COPY . .`, then `python app.py`. Training not performed at image startup. Entire repository/build context is copied without a current ignore file, including local docs if built from this working tree. |
| `model_data/model.pkl` | Tracked serialized joblib/pickle model asset loaded by app and replaced by training. Training source suggests Iris logistic regression; exact stored object/weights not verified. A non-executing opcode scan encounters joblib binary data at byte 537; that is an inspection limit, not proof of corruption. File size/hash recorded in snapshot, never unpickled in this setup. |

## Automation: `.github/workflows/`

| Path | Current source behavior |
| --- | --- |
| `.github/workflows/1_ci.yml` | Workflow `CI`; pull requests/pushes targeting develop; hosted Ubuntu, Python 3.10, pip requirements + pytest, `pytest -v`. Read-only contents, per-ref concurrency cancels earlier runs. No lock/lint/build/flight quality gates. |
| `.github/workflows/2_delivery.yml` | `Delivery`; successful CI workflow_run on develop, admitted only for push in this repository. VM runner `flight-training`; checkout exact upstream tested SHA; train in Python container; build/push lowercase GHCR `ml-flask-app` image tagged by run/attempt, record immutable digest. Candidate JSON links source SHA/tree/CI run, delivery identity and model SHA-256. Requires writable `/srv/releases`; stores/upload artifact `release-candidate` with 90-day retention. No MLflow or BTS lineage. |
| `.github/workflows/3_staging.yml` | `Staging`; successful Delivery in same repository; runner `flight-staging`. Downloads candidate from exact upstream run; checks candidate phase/repository/develop branch; pulls digest, starts temporary loopback container, waits via Iris `/predict`, checks numeric prediction and two-row batch count. Always attempts cleanup; writes staging pass/fail record referencing candidate checksum and persists `/srv/releases`. Uploads `staged-<source tree>` only after checks pass; explicitly fails failed checks. No actual flight contract/load/event/parity gates. |
| `.github/workflows/4_deployment.yml` | `Deployment`; main pushes or manual source SHA, manual admitted only from main. Runner `flight-production`; checkout selected source, resolve tree, find nonexpired matching `staged-<tree>` artifact via GitHub read, verify candidate tree/repository and staging checksum/pass. Pull exact digest, replace persistent `flight-api` at port 8000, probe Iris endpoint, attempt prior-image restart on failed candidate. Writes chained deployment record and workflow artifact; uses `/srv/releases` if writable. Production concurrency serialized. Does not prove live evaluator reachability or current deployment. Rollback path does not probe restored image. |

Workflow labels, `/srv/releases`, JSON artifacts and image namespace above are observed source contracts. Older plans use `/srv/laia/releases`, different filenames, main-driven chains and `laia-serving` images: do not assume equivalence without reconciliation.

## `docs/assignment/` — assignment and team authority

| Path | Contents / use |
| --- | --- |
| `docs/assignment/mlops_project_flight.v1.1.pdf` | Professor's full assignment, v1.1 of 12 October 2026. Defines flight-delay classes/population, legal pre-departure data, 2022–2023 development years, raw BTS batch `/classify` contract, validation/unknown categories, delayed-label and subgroup monitoring, minimum VM architecture, milestones, deliverables/grading and individual understanding requirements. Clean extraction succeeded; primary requirements source. |
| `docs/assignment/groups_v2.pdf` | Administrative group roster. Group 6: José Nuno Monsanto, André Silva, Bruno Su Du, Miguel Santos. No technical requirements. Other groups' names are not copied into new memory. |

## `docs/cicd/` — pipeline tasks and release documentation

| Path | Contents / use |
| --- | --- |
| `docs/cicd/implementation_plan_cicd.md` | 15-section planning document (13 October, infrastructure authority revision 16 October). Maps professor tutorial's CI/delivery/staging/deployment responsibilities to hosted CI, VM1 training/staging, VM2 production, VM3 monitoring or two-VM fallback. Defines profile migration, tutorial fixes, immutable source/data/model/image manifests, phase checksum chains, trusted automatic/manual admission, search/selection policy and quality gates, secrets/permissions, delayed-label monitoring, optional CT/DVC and checkpoint increments. Refers to old owner/repository and proposed modules/files; does not establish implemented state. |
| `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` | Byte-identical duplicate of VM context sheet below (verified 20 October). Keep it for historical organization; no deduplication performed. Contains architecture, concrete allocation, security, ordered command-level provisioning, GitHub/runner adaptation and commissioning checklist. Its old links/owner references need reconciliation. |

## `docs/dvc/` — data versioning

Initially empty directory retained by user. Intended for DVC/lineage design, data snapshot/version decisions, remote configuration documentation without credentials, pipeline provenance and clean-checkout reproduction evidence. No DVC code/configuration exists in the initial checkout. Empty directories are not retained by ordinary Git without a tracked file; no placeholder was added just to imply implementation.

## `docs/feature-engineering/` — acquisition and data science

| Path | Contents / use |
| --- | --- |
| `docs/feature-engineering/DATASET_PLAN.md` | 11-section BTS acquisition and ground-truth plan, 13 October. Describes prior read-only inspection of official field/download pages (not rechecked online in this setup). January–December 2022 and 2023, geography All, same reporting-carrier table. Recommends 19-field compact acquisition; separates predictor candidates, eligibility/target and audit identity. Discusses aliases/CSV headers, manual/prezipped/verified scripted acquisition tradeoffs, no guessed archive URLs, immutable originals/Parquet manifests and quality counts, temporal EDA/feature experiments and raw-record API/monitoring implications. Has no downloaded dataset. Its “current page selection” statements are historical, not current browser state. |

Eight proposed predictors: `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`, `CRS_DEP_TIME`, `CRS_ARR_TIME`, `CRS_ELAPSED_TIME`, `DISTANCE`. Labels/filters: `ARR_DELAY`, `CANCELLED`, `DIVERTED`, excluded from `X`. Audit alternatives include flight number/carrier and airport IDs and calendar columns. Actual downloaded/evaluator schema remains to verify. Scheduled HHMM parsing, unknown categories and training-only transforms are core safeguards; PCA/LDA cannot legalize leaked outcomes.

## `docs/meetings/` — original minutes and attributable decisions

| Path | Contents / use |
| --- | --- |
| `docs/meetings/Ata Reunião 1 10 13.txt` | Portuguese original minutes, meeting #1 dated 10/13 (year not explicit). Mentions Codex/Claude for reading assignment; debate of 2 versus 3 VMs, three preferred but two-VM professor pipeline first; André/Bruno on student GitHub benefits; André/José prefer feature engineering and initial models, Bruno GitHub work, Miguel server configuration. Weekly Tuesday 21:15, ~15-minute bullet-point meeting. Retain exact source wording/typos, distinguish preferences/assignments from verified completion. |
| `docs/meetings/Ata Reunião 2 10 20.txt` | Original Portuguese meeting #2 minutes, 20 October (year inferred). MLflow/Grafana topics; Miguel’s reported VM/two-runner setup and prior test; unresolved GitHub Actions/VPN connectivity question; José’s contribution attribution, README and agent-recording reminders. Meeting claims, not live verification. Added by requesting user; original preserved. |

Future issue/TODO extraction stays local until a specific GitHub write is requested. Preserve speaker/decision attribution; ask when minutes do not identify a decision-maker rather than guessing.

## `docs/model-development/` — modeling evidence

Initially empty directory retained by user. Intended for model-development planning, comparative experiment summaries, temporal evaluation, model cards, class/subgroup metrics and accepted modeling decisions. Existing general model proposals remain in the implementation plan; they are not fitted/benchmarked flight models. New model notes belong here rather than generic memory when context fits.

## `docs/planning/` — cross-domain plans and tutorial reference

| Path | Contents / use |
| --- | --- |
| `docs/planning/IMPLEMENTATION_PLAN.md` | 15-section engineering roadmap, initially 12 October, three-VM revision 13 October and infrastructure authority update 16 October. Separates assignment requirements from recommendations; evaluator clarifications, two/three-VM topology/migration, ingestion and label legality, strict prediction-time leakage controls, chronological folds and holdout, macro/per-class/subgroup metrics and ROC/PR, EDA/H-tests/scaling/PCA/LDA, bounded model ladder, MLflow lineage, robust shared API predictor, CI/CD, durable events/delayed labels/drift/alerts, optional CT/DVC, meaningful tests, weekly schedule and definition of done. Original folder-state claims describe the planning date, not today's checkout. Parent lab references are outside the new project scope. |
| `docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md` | Review of `joaoplay/laia-tutorial` snapshot `5649bc3c69728c98195227b977a36b80ab232660`. Explains four-stage structure, wrong workflow_run source identity, skipped manual/E2E paths, premature staging alias, moving tag/model divergence, ephemeral deployment, weak placeholder tests and missing flight/monitoring capabilities. Recommends deliberate reuse with attribution and project-specific implementation. Describes that tutorial snapshot, **not** these local workflow files. Links not re-fetched during this audit. |
| `docs/planning/Projeto LAIA Anotarions.pdf` | Annotated assignment copy. Extracted text equals clean assignment, but pdftotext emits damaged flate-stream warning. All eight pages were rendered and visually inspected during setup: highlights emphasize 2022–2023 development data, future-year/eligibility restrictions, MLflow/DVC, automation, efficient resources, baseline checkpoint, report documentation and the grading/pass threshold. These highlights add emphasis, not new requirements. Page 5 architecture diagram matches the clean copy (VM1 tracking/optional data versioning; VM2 serving and monitoring). Preserve original copy; use clean assignment as textual requirements authority. |

## `docs/vm/` — infrastructure inventory and runbooks

| Path | Contents / use |
| --- | --- |
| `docs/vm/VM-configs.md` | Compact declared VM allocation table: Ubuntu 22.04, VM1 dev/training/staging 6 CPU/8 GiB/50 GB `.202`, VM2 production 2 CPU/4 GiB/25 GB `.230`, VM3 monitoring 2 CPU/4 GiB/25 GB `.166`. Includes host and disk names. Documentary inventory, no live capacity verification in this setup. |
| `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` | 833-line consolidated runbook, prepared 15 October/revised 16 October. Sections 1–8: architecture/selected resources, staging-production parity, prerequisite inventory/TBDs, network/credential ownership, bootstrap/runner/MLflow/production/monitoring/backups, four-stage release/immutable identity, proposed config/tree, commissioning A01–A17 and sources. Section 9: ordered portal/OS/SSH/firewall/TLS/Docker/storage/proxy and per-VM service procedures with placeholders, runner privilege, monitoring/labels/backups. Section 10: old BrunoSuDu repository settings, role-specific three-runner registration, tutorial adaptation, GHCR/config delivery and initial diagnostics. Commands are recipes, not execution evidence; many referenced files remain absent. |
| `docs/vm/VM_USERS_CONFIG.md` | Individual VM account creation/sudo and SSH-key installation/hardening, verification in a second session, and migration of mistaken `adms-laia` account to `amds-laia`. Other account identifiers: `brunodu`, `miguels-laia`, `jnac-laia`. Contains public keys; bodies not duplicated in new memory. Describes an `admin` password-login exception unlike the generic consolidated SSH policy; confirm actual approved host policy before changing it. Some commands replace authorized_keys or retire accounts; never execute them as part of a read/planning request. |
| `docs/vm/VM1_runner_setup.md` | Focused Docker/runner user/directory/registration/service/verification guide for training+staging, variables/secrets and diagnostics. Source uses old repository and wrong production IP versus inventory. References absent diagnostic workflows and older workflow names. Root-equivalent Docker access explicitly acknowledged. Not proof services were installed or passed diagnostics. |
| `docs/vm/vm-pws.txt` | Existing sensitive credential note. Content reviewed only through a redacting inspection boundary; value withheld from output/new records. Preserve in place, metadata-only inventory, no content hash because low-entropy secret hashing risks disclosure. Do not stage, publish or include in build context. |

## Memory documents created for this handoff

| Path | Purpose / maintenance |
| --- | --- |
| `docs/MEMORY_RULES.md` | Detailed every-turn recording, append-only corrections, author identification, concurrency, sync/consolidation, file monitoring, redaction and final-report evidence procedure. |
| `docs/memory/PROJECT_STATE.md` | Portable current-context summary: group, requirements, source versus plans, infrastructure, meeting context, authorization and handoff. Refresh with provenance. |
| `docs/memory/INVENTORY.md` | This file; explanatory inventory and reading map for all source/docs and generated memory. |
| `docs/memory/OPEN_FINDINGS.md` | Attributed observed discrepancies, limitations and proposed follow-ups; no remote issues created. |
| `docs/memory/HANDOFF_HISTORY.md` | Visible chat's actions and project migration history, including undone work and evidence limitations. |
| `docs/memory/REPOSITORY_STATE.md` | Timestamped local branch/remotes/status, recent commits, index flags and monitoring baseline. A saved snapshot, not live GitHub/deployment state. |
| `docs/memory/snapshots/2026-10-20-initial-files.tsv` | Original pre-setup file manifest: relative paths, sizes, SHA-256 (secret excluded). Used to verify original source/docs stayed unchanged. |
| `docs/memory/snapshots/2026-10-20-setup-files.tsv` | Post-setup monitoring baseline including new instructions/docs except recursive memory logs/snapshots; explicit exclusions recorded alongside Git state. |
| `docs/memory/snapshots/2026-10-20-final-files.tsv` | Final static-file snapshot after PDF visual-review notes and final documentation verification; prior snapshots retained. |
| `docs/memory/snapshots/2026-10-20-readme-files.tsv` | Static-file monitoring checkpoint after README authoring and the new branch/review policy; earlier baselines retained. |
| `docs/memory/interactions/2026-10-20.md` | Append-only dated setup interaction/action record, attribution and exact prompt/replies. Backfills marked with unknown original times. |
| `docs/memory/interactions/HISTORICAL_CHAT.md` | Verbatim visible user/assistant message backfill predating setup, preserving the initial undo/disregard request. No fabricated timestamps or unavailable chats. |
| `docs/memory/interactions/INDEX.md` | Chronological exchange/source index and consolidation coverage; reconcile all users at synchronization events. |

## Inspection boundaries

`.git/` is Git-managed metadata, not documentation memory. Status/remotes/index flags/recent history were read through Git; object database, hooks and credential configuration were not exhaustively dumped. All original 24 working-tree files outside `.git` are represented here and in the initial manifest. There were ten tracked implementation/workflow/model files and fourteen pre-existing docs files.

Binary model was not loaded/executed; model semantics cannot be certified by a filename or training script. PDFs were text-extracted; all eight annotated-assignment pages were additionally rendered and visually inspected, with clean assignment pages 4–5 reviewed for architecture comparison. Rendered content was readable despite the damaged-stream warning; this does not establish structural PDF integrity or recover any nonrendered hidden annotations. No source execution, Docker build, tests importing pickle, host configuration, network source revalidation, Git fetch/pull, commit, push or remote write was part of this documentation setup. No continuous watcher runs. Empty docs contexts are documented explicitly, not mistaken for missing implementation directories.

## Tracking and credential authorization update — 2026-10-20T17:53:29+01:00

José Nuno Monsanto authorized tracking all remaining original documentation, including existing docs/vm/vm-pws.txt as the sole credential-bearing fail-safe. Earlier exclusion references are historical. Contents remain excluded from memory/tool output and metadata-only checkpoints; build context still excludes docs. Second documentation commit/push authorized and being prepared on codex/team-ai-workflow; no PR/merge. Snapshot additions since README baseline are preserved under docs/memory/snapshots and identified in dated repository checkpoints.

## Logging cutoff policy update — 2026-10-20T18:26:49+01:00

AGENTS.md, docs/MEMORY_RULES.md and README.md now describe successful commit/push cutoff with chat-only results followed by next-interaction backfill. Existing dated snapshots/logs remain historical evidence; no continuous service added. Current checkpoint is listed in REPOSITORY_STATE.md.

## CI/CD summary added and reviewed — 2026-10-20T20:26:42+01:00

- `docs/cicd/CICD_SUMMARY.md`: requester-added overview of commit 4429874/four-stage scaffold pipeline, manifests/digests/tree identity/prerequisites/recovery. Original unchanged; source claims require qualifications.
- `docs/cicd/CICD_SUMMARY_REVIEW.md`: static comparison with actual workflows; conditional audit records, unverified rollback, Iris-versus-flight distinction, candidate null chain root, readiness timeout limit and tracked-credential build context. No execution or fixes.

## Meeting #2 additions — 2026-10-20T20:55:15+01:00

`docs/meetings/Ata Reunião 2 10 20.txt` now includes five user-added follow-up lines: VM1 app Docker exposure/Nginx, agent synchronization/rules, MLflow script and promotion exploration, app/MLflow Compose, and José’s personal-machine code integration. Original text retained, no implementation evidence. See dated PROJECT_STATE entry for analysis and unresolved scope.

## VM expansion review — 2026-10-22T10:16:12.613993+01:00 — José Monsanto

Today’s VM troubleshooting log: interactions/2026-10-22.md; chronological index updated. Checkpoints: snapshots/2026-10-22-vm1-intake-files.tsv and snapshots/2026-10-22-vm-expansion-review-files.tsv. Three screenshot-verified root expansions; original screenshots referenced as temporary attachments, not durable copies.

## VM1 release-permission work — 2026-10-24 — brunodu

- docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md: attributed manual VM1 handoff, exact ACL commands, verified historical Delivery failure, two-line workflow fix, actual local Linux ACL/syntax evidence and remaining real-run/legacy-directory limits.
- .github/workflows/2_delivery.yml and 3_staging.yml: release subdirectory creation now explicitly uses mode 0770; other behavior unchanged in this patch.
- interactions/2026-10-24.md: attached request verbatim, language preference, reads/edits/validation/failures and commit proposal; no commit or remote mutation.
- interactions/2026-10-22.md: existing José Monsanto history preserved; late brunodu CI/CD inspection backfill appended with unknown original clock times and original attachment.
- snapshots/2026-10-24-brunodu-before-fetch-files.tsv and snapshots/2026-10-24-brunodu-final-files.tsv: work-boundary file/hash checkpoints; credential note metadata only, .git/caches/interactions/snapshots excluded from content hashes. The second checkpoint is produced at final verification; do not infer a continuous watcher.

### Approved-scope pre-commit checkpoint — 24 October 2026 — brunodu

The prior two standalone 24 October file snapshots remain preserved. A fresh checkpoint is embedded in REPOSITORY_STATE.md to retain the approved 13-path scope; interaction/snapshot/cache/Git contents, credential hashes and the checkpoint-containing overview itself are excluded. Approval and logging cutoff are in interactions/2026-10-24.md; no new repository file introduced.


### Push-only checkpoint — 24 October 2026 — brunodu

No new source file or implementation change. Existing local commit da975b4 verified; current uncommitted additions are mandatory interaction/state/index/handoff/checkpoint records. A safe pre-push checkpoint is embedded in REPOSITORY_STATE.md, excluding credential content hashes, self-reference and generated/log/cache/Git contents. Prior snapshots remain unchanged.


### Outline-only exchange — 24 October 2026 — brunodu

Existing daily log now contains verified da975b4 push backfill, exact current outline request, planning evidence and final outline. No separate outline artifact, implementation file, new snapshot file, commit or remote write created. Refreshed current state/index/handoff and embedded safe work-boundary checkpoint in REPOSITORY_STATE.md; existing records retained.


### Implemented local CI hardening — 24 October 2026 — brunodu

New implementation files: .dockerignore (default deny), .gitignore (generated Python cache only), .github/actionlint.yaml (known runner labels), requirements-dev.txt (pinned test dependencies), scripts/__init__.py, scripts/prepare_build_context.py (explicit new context), scripts/train_fixture_model.py (existing training in temp output), scripts/smoke_api.py (bounded stdlib HTTP checks), tests/test_build_context.py and tests/test_workflow_policies.py (packaging/authorization/admission regression gates). Updated four workflows, Dockerfile, runtime requirements, API tests and README. New narrative evidence/PR/bootstrap plan: docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md. No full Flight Delay implementation. Snapshot for this boundary is created after final memory refresh; old checkpoints retained.


### Approved hardening publication — 24 October 2026 — brunodu

Existing 27-path inventory/snapshot retained; new pre-commit checkpoint embedded in REPOSITORY_STATE.md rather than add a 28th path or overwrite the prior snapshot. PR #9 now exists; approval/initial-head/body evidence is in interactions/2026-10-24.md. The source remains the previously validated implementation.

## 2026-10-25T12:32:28.381790+00:00 — jnmonsanto fetch records
New 2026-10-25 daily log, fetched-interaction navigation and file checkpoint under memory; fetched source files remain in origin/develop only.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Complete checkpoint inventory — 2026-10-25T12:57:34.252764+00:00 — jnmonsanto

At intake, 99 eligible files were present. Each path below was checked; source semantics remain as previously reviewed because source hashes are unchanged. Snapshot files are historical checkpoints, not current state. Exclusions: .git internals, protected tool configuration, dependencies/caches and symlink targets. Credential note received size-only coverage; model received a byte hash without deserialization. Empty context directories: docs/dvc, docs/model-development.

| Path | Coverage |
| --- | --- |
| `.dockerignore` | Text identity and structural/context reconciliation |
| `.gitignore` | Text identity and structural/context reconciliation |
| `AGENTS.md` | Text identity and structural/context reconciliation |
| `Dockerfile` | Text identity and structural/context reconciliation |
| `README.md` | Text identity and structural/context reconciliation |
| `app.py` | Text identity and structural/context reconciliation |
| `requirements-dev.txt` | Text identity and structural/context reconciliation |
| `requirements.txt` | Text identity and structural/context reconciliation |
| `test_api.py` | Text identity and structural/context reconciliation |
| `train.py` | Text identity and structural/context reconciliation |
| `.github/actionlint.yaml` | Text identity and structural/context reconciliation |
| `.github/workflows/1_ci.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/2_delivery.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/3_staging.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/4_deployment.yml` | Text identity and structural/context reconciliation |
| `docs/MEMORY_RULES.md` | Text identity and structural/context reconciliation |
| `docs/assignment/groups_v2.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/assignment/mlops_project_flight.v1.1.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/cicd/CICD_IMPLEMENTATION_REPORT_2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CICD_SUMMARY.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CICD_SUMMARY_REVIEW.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md` | Text identity and structural/context reconciliation |
| `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` | Text identity and structural/context reconciliation |
| `docs/cicd/implementation_plan_cicd.md` | Text identity and structural/context reconciliation |
| `docs/feature-engineering/DATASET_PLAN.md` | Text identity and structural/context reconciliation |
| `docs/meetings/Ata Reunião 1 10 13.txt` | Text identity and structural/context reconciliation |
| `docs/meetings/Ata Reunião 2 10 20.txt` | Text identity and structural/context reconciliation |
| `docs/memory/CONSOLIDATED_CONTEXT.md` | Text identity and structural/context reconciliation |
| `docs/memory/HANDOFF_HISTORY.md` | Text identity and structural/context reconciliation |
| `docs/memory/INTERACTION_CATALOG.md` | Text identity and structural/context reconciliation |
| `docs/memory/INVENTORY.md` | Text identity and structural/context reconciliation |
| `docs/memory/OPEN_FINDINGS.md` | Text identity and structural/context reconciliation |
| `docs/memory/PROJECT_STATE.md` | Text identity and structural/context reconciliation |
| `docs/memory/REFRESH_COVERAGE_2026-10-25.md` | Text identity and structural/context reconciliation |
| `docs/memory/REPOSITORY_STATE.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-20.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-22.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-25.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/HISTORICAL_CHAT.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/INDEX.md` | Text identity and structural/context reconciliation |
| `docs/memory/snapshots/2026-10-20-agents-commits-172611-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-approval-172358-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cicd-precommit-204535-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cicd-review-202642-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-clean-cutoff-182649-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-commit-proposal-172756-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-conventional-172141-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cutoff-precommit-183129-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-final-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-initial-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting-additions-precommit-205648-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-195534-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-additions-205515-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-precommit-195933-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-postpush-173629-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-precommit-173458-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-readme-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-readme-route-172703-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-recording-flow-173235-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-second-postpush-175512-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-second-precommit-175329-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-session-171922-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-setup-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-track-docs-174405-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-22-vm-expansion-review-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-22-vm1-intake-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-brunodu-before-fetch-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-brunodu-final-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-ci-hardening-local-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-develop-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-english-memory-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-fetch-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-fetched-interaction-index.md` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-refresh-files.tsv` | Historical checkpoint inventory |
| `docs/planning/IMPLEMENTATION_PLAN.md` | Text identity and structural/context reconciliation |
| `docs/planning/Projeto LAIA Anotarions.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md` | Text identity and structural/context reconciliation |
| `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM-configs.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM1_runner_setup.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM_USERS_CONFIG.md` | Text identity and structural/context reconciliation |
| `docs/vm/vm-pws.txt` | Metadata only; credential contents excluded |
| `model_data/model.pkl` | Binary hash; no deserialization |
| `scripts/__init__.py` | Text identity and structural/context reconciliation |
| `scripts/prepare_build_context.py` | Text identity and structural/context reconciliation |
| `scripts/release.py` | Text identity and structural/context reconciliation |
| `scripts/rollout.py` | Text identity and structural/context reconciliation |
| `scripts/runner_preflight.py` | Text identity and structural/context reconciliation |
| `scripts/runtime_workspace.py` | Text identity and structural/context reconciliation |
| `scripts/smoke_api.py` | Text identity and structural/context reconciliation |
| `scripts/train_fixture_model.py` | Text identity and structural/context reconciliation |
| `tests/test_build_context.py` | Text identity and structural/context reconciliation |
| `tests/test_release.py` | Text identity and structural/context reconciliation |
| `tests/test_rollout.py` | Text identity and structural/context reconciliation |
| `tests/test_rollout_docker.py` | Text identity and structural/context reconciliation |
| `tests/test_runtime_workspace.py` | Text identity and structural/context reconciliation |
| `tests/test_workflow_policies.py` | Text identity and structural/context reconciliation |

## L03 adaptation additions — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
- `docs/feature-engineering/L03_ADAPTATION_PLAN.md`: detailed proposed adaptation, evidence, review gates and validation choices.
- `docs/memory/snapshots/2026-10-25-l03-plan-files.tsv`: boundary checkpoint; excludes Git/dependencies/caches/protected directories and snapshot subtree; credential metadata only. Captured before final memory appends; not a continuous watcher.

## Flight adaptation inventory — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
- `configs/flight_features.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/__init__.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/features.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/data.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/model.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/evaluation.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/api.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/contract.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `flight_app.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `scripts/download_bts.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `scripts/train_flights.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `requirements-flight-dev.txt` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `notebooks/01_flight_features_baseline.ipynb` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_flight_features.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_flight_api.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_bts_acquisition.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/FEATURE_CONTRACT.md` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/BTS_SOURCE_MANIFEST.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/flight-openapi.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `data/raw/bts/`: ignored24 original ZIPs/manifest; raw archive checksums preserved in domain manifest. `artifacts/flight-pilot-20261025/`: ignored trusted new pilot artifact/report/config, not production.
- `docs/memory/snapshots/2026-10-25-flight-implementation-files.tsv`: source/document boundary checkpoint; data/artifacts covered separately, secret metadata-only.

## Flight comments checkpoint — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
`snapshots/2026-10-25-flight-comments-files.tsv` records current source/document hashes after annotation. Coverage excludes Git/protected paths/dependencies/caches/data/artifacts/snapshot subtree; credential metadata only. No new implementation paths beyond existing annotated files.

## L03 analysis inventory — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
- `laia_flights/experiments.py`: shared safe-feature association/selection/projection/grid code, with complete serializable predictors.
- `laia_flights/eda_plots.py`: numeric violins, nominal comparisons, ROC and PCA/LDA plot helpers.
- `tests/test_flight_experiments.py`: eight new leakage/selection/projection/inference tests.
- `notebooks/01_flight_features_baseline.ipynb`: expanded19-cell source notebook, no stored outputs.
- `docs/feature-engineering/L03_FEATURE_EXPERIMENTS.md`: methods and limitations; `L03_PILOT_RESULTS_2026-10-25.md`: corrected real pilot evidence.
- `artifacts/feature-experiments-20261025-182902-895963/`: ignored executed pilot notebook,45PNG figures, screening/comparison CSVs and source/data/config-hashed JSON evidence. Earlier synthetic and pre-label-correction runs retained separately.
- `docs/memory/snapshots/2026-10-25-flight-eda-files.tsv`: boundary checkpoint; raw data/artifacts covered separately by experiment manifests.

## Correlation preview — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Updated21-cell notebook and L03_FEATURE_EXPERIMENTS.md protocol. Ignored artifacts/feature-experiments-20261025-183433-039260 holds fresh8-cell EDA preview,14figures and correlationCSV. New checkpoint snapshots/2026-10-25-flight-correlation-files.tsv excludes raw/artifact assets (separate evidence), protected dirs/Git/dependencies/cache/snapshot subtree; credential metadata only.

## Environment metadata — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
`.laia-venv/` is now the verified projectPython3.10.22 environment,71installed packages; installed/runtime content is excluded from source inventory/hashing. Old `.venv/` removed within express user scope. `.gitignore` adds .laia-venv/. New metadata/source checkpoint: snapshots/2026-10-25-laia-environment-files.tsv.

## Commit review records — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
`COMMIT_PROPOSAL_2026-10-25.md` contains exact message/branch/destination and53safe paths pending approval. `snapshots/2026-10-25-feature-commit-files.tsv` records timestamped append-only source/document checkpoint batches; runtime/protected/Git/rawdata/artifact/snapshot subtrees excluded and credential metadata-only.

<!-- Local additions preserved 2026-11-07T17:18:38.626603+00:00; prior checkout model-feature-engineering; jnmonsanto; incoming content retained above. -->
## One-time feature holdout evaluation — 2026-11-07T17:04:14+00:00 — jnmonsanto
- `docs/feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md`: one-time Oct–Dec2023 held-out sample results for validation leader `textual/all/logistic`, including features, class metrics, sampling, archive checksums and limitations. Test evaluation used2000 sampled rows, not the full eligible population.

## Full Q4 holdout evaluation — 2026-11-07T17:29:09+00:00 — jnmonsanto
- Updated `docs/feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md` with the full eligible Oct–Dec 2023 test population (1,725,357 flights), class metrics, confusion matrix, source archive hashes and limitations. The earlier 2,000-row test sample is preliminary only; the fixed validation leader and sampled training reservoir were unchanged.
- Work-boundary checkpoint: `docs/memory/snapshots/2026-11-07-holdout-census-files.tsv`, `docs/memory/snapshots/2026-11-07-holdout-census-git.txt` and `docs/memory/snapshots/2026-11-07-holdout-census-delta.tsv`. Coverage excludes Git internals, dependencies/caches, raw BTS data, ignored artifacts, the snapshot subtree, the append-only daily log and credential contents.

## Feature/MLflow metric clarification — 2026-11-07T17:44:04+00:00 — jnmonsanto
- Read-only explanation recorded in `docs/memory/interactions/2026-11-07.md` (FEAT-METRICS-20261107-06): separates training-only feature screening, validation macro-F1 ranking in the 72-candidate experiment, and the newer MLflow quality gates. Checkpoint: `docs/memory/snapshots/2026-11-07-feature-metrics-files.tsv`, `docs/memory/snapshots/2026-11-07-feature-metrics-git.txt` and `docs/memory/snapshots/2026-11-07-feature-metrics-delta.tsv`; coverage excludes the append-only daily log and secret contents.

## Epoch-time feature engineering question — 2026-11-07T17:53:18.619+00:00 — jnmonsanto
- Read-only recommendation recorded in `docs/memory/interactions/2026-11-07.md` (FEAT-EPOCH-20261107-07): test ordinal date as an additional ablation, retain local-clock/cyclic representations, and do not fabricate UTC epochs without timezone/DST/rollover data. The already-opened Q4 holdout must not be used for new feature selection.
- Work-boundary checkpoint: `docs/memory/snapshots/2026-11-07-epoch-features-files.tsv`, `docs/memory/snapshots/2026-11-07-epoch-features-git.txt` and `docs/memory/snapshots/2026-11-07-epoch-features-delta.tsv`; coverage excludes the append-only daily log and credential contents.

## Date versus clock scale clarification — 2026-11-07T18:13:11.134+00:00 — jnmonsanto
- Read-only explanation recorded in `docs/memory/interactions/2026-11-07.md` (FEAT-DATE-SCALE-20261107-08): scheduled departure/arrival clocks can share the same 24-hour cyclic encoding, while FL_DATE should retain calendar-appropriate encoding; scale numeric columns through train-fitted preprocessing as needed. No code/experiment change.
- Work-boundary checkpoint: `docs/memory/snapshots/2026-11-07-date-scale-files.tsv`, `docs/memory/snapshots/2026-11-07-date-scale-git.txt` and `docs/memory/snapshots/2026-11-07-date-scale-delta.tsv`; coverage excludes the append-only daily log and credential contents.


## Fetch inventory — 2026-11-04T11:20:27.143610+00:00 — jnmonsanto

Working-tree code remains on model-feature-engineering; fetched source changes listed in [change inventory](snapshots/2026-11-04-incoming-paths.tsv). New remote schema configs/flight_features.schema.json validates config structure; mypy.ini and ruff.toml configure CI checks; scripts/train_flight_fixture.py generates synthetic CI models; tests/test_flight_fixture.py checks fixture predictions. New local memory: original November1/3 logs, November4 interaction, remote interaction/path/hash checkpoints. Dependencies, ignored data/artifacts, Git internals excluded; vm-pws.txt metadata only.

- 2026-11-07T15:37:56.659833+00:00 — jnmonsanto: fetch-only checkpoint adds November6 incoming original, same-day November7 reconciliation, remote-log blob inventory and file/Git/delta snapshots; fetched monitoring source remains outside checked-out branch.

- 2026-11-07T16:34:17.742036+00:00 — jnmonsanto — task-worktree additions: scripts/train_candidates.py (bounded selection), scripts/mlflow_tracking.py (lineage/registry approval), scripts/configure_mlflow.py (hostsecrets/TLS), configs/model_selection.json (provisional policy), requirements-tracking.txt (optional client), deploy/mlflow/ (Compose/server/proxy), docs/mlflow/ (setup and validation), tests/test_mlflow_*.py (logic/real integration/host checks). Delivery/Staging, context builder, release validation and .gitignore extended; source only in approved task worktree.

- 2026-11-07T16:38:47.581253+00:00 — jnmonsanto — Local MLflow task source/tests/deploy/docs and setupbundle listed previously have been deleted at requester direction. Retained memorylogs/snapshots are historical evidence only; no MLflow implementation added to currentcheckout.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

- 2026-11-07T18:26:20.917711+00:00 — jnmonsanto: five-fold logistic-only selection/no thresholds implemented locally; 66 affected tests passed; Ruff/mypy/actionlint/ShellCheck passed. See integration guide and daily CV final verification.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Real-data baseline feature study — 2026-11-07T19:06:01+00:00 — jnmonsanto
- Executed all 21 cells of the revised notebook via nbclient on `.laia-venv` Python 3.10.22; source notebook remains output-free. Complete manifest verified: 24 monthly ZIPs, 643 MiB; notebook opened the 21 pre-Q4 archives only. Sample cap 2,000 per split; five expanding date folds used 2022 only.
- Main-grid result: all 36 candidates evaluated. `numeric/cyclic/maxabs` led at mean macro-F1 0.34856 (SD 0.05510), but the next configuration scored 0.34844 (SD 0.05407). Conditional `with_arrival` had mean 0.35996 (SD 0.07679) versus reference 0.34856; paired gains were concentrated in fold 4. No-scaling ablation failed convergence; remaining nine completed.
- Decision remains exploratory; no feature recipe frozen. Manual 2023 report gate stayed closed; Q4 excluded (`test_evaluated=false`). The notebook did not modify active config or Delivery trainer. Report added to `docs/feature-engineering/BASELINE_FEATURE_STUDY.md`.
- Ignored evidence directory: `artifacts/feature-experiments-20261107-184619-536208/`; complete JSON SHA-256 `b110cf3ef743fe3c14b1664c9fffab14cf46a629b9a54bd0b03ca2917fdd53d5`. Key outputs: encoding/scaling CV CSV, paired fold CSV/plot and group-ablation CSV. Snapshot/checkpoint for this work boundary: `docs/memory/snapshots/2026-11-07-real-feature-study-{files,git,delta}.*`.

## Five-seed baseline feature study — 2026-11-07T20:42:50+00:00 — jnmonsanto
- Five complete real-data notebook executions, sample limit 10,000 per split, seeds 42–46; 36 candidates and ten ablations per seed, five expanding 2022 folds. Only 21 pre-Q4 archives used; Q4 not opened and 2023 not used for feature selection.
- Highest aggregate mean macro-F1: `categorical/categorical/robust` 0.318135, between-seed SD 0.006351, two seed wins; next candidate 0.318056 (gap 0.000079). Four configurations won at least one seed. Mean severe-delay recall of the aggregate leader: 1.16%.
- Adding scheduled arrival beat each seed's matched reference in all five samples, +0.004011 average; 20/25 paired folds positive. No-scaling ablation failed convergence for all five; remaining nine completed. No final recipe frozen.
- Full report: `docs/feature-engineering/BASELINE_FEATURE_STUDY.md`. Ignored evidence: `artifacts/feature-experiments-20261107-n10000-s{42..46}/feature-study-evidence.json`, `artifacts/feature-experiments-20261107-n10000-seeds42-46/` aggregate JSON/CSV. Current-work boundary snapshot files are `docs/memory/snapshots/2026-11-07-feature-study-5seed-{files,git,delta}.*`.
- Detailed standalone results report: `docs/feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md`; includes full 36-candidate table with each seed's macro-F1, aggregate dispersion/wins/severe recall, all successful ablation summaries, paired arrival fold deltas, protocol, data boundaries, checksums and interpretation. Generated from the retained ignored evidence; no new experiment run.

### Frozen baseline implementation — 2026-11-07T22:33:27+00:00 — jnmonsanto

- New specification: `docs/feature-engineering/FROZEN_BASELINE_CONFIGURATION.md`; requester decision, exact seven raw predictors/ten logical features, preprocessing/classifier settings, local versus pooled-development Delivery protocol, MLflow/Staging/production identity chain, validation and limitations.
- Default profile `categorical_robust` in `configs/flight_features.json`; frozen routing in `laia_flights/model.py`, shared identifier in `features.py`, matching local exports in `scripts/train_flights.py`, fixed candidate policy in `scripts/train_candidates.py`/`mlflow_tracking.py`, pre-packaging report guard in Delivery. Existing Staging/production use the admitted artifact, without retraining.
- Related README, baseline/detailed study and MLflow guide linked/updated. Historical study scores preserved. Tests verify exact recipe, fold/refit robust scaling, config/hash/API parity and policy/convergence failures.

### Multi-model research configuration — 2026-11-07T22:59:30+00:00 — jnmonsanto

- `configs/experiments/schema.json`, `all_models.json`, `logistic_feature_grid.json`: strict experiment schema and runnable research matrices, separate from production feature config.
- `laia_flights/research.py`, `research_models.py`: fold-fitted numeric/full projections, all requested classifier families, continuous Gaussian diagnostics, memory guards and explicit probability capability.
- `scripts/run_experiments.py`: research CLI, dry-run, chronological multi-seed results/failures/exports; no tracking or deployment.
- `requirements-experiments.txt`: optional CPU XGBoost/jsonschema; dev tests include it, runtime unchanged.
- `tests/test_research_experiments.py`: 58 tests including 60-candidate synthetic runner matrix and undefined-normality handling. Documentation: `docs/feature-engineering/CONFIGURATION_DRIVEN_EXPERIMENTS.md`.

- `docs/planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md`: Stage 1 approved read-only inventory and proposal, 2026-11-07, jnmonsanto; contextual migration map, exact Iris deletion candidates, unified configurable search/seed/MLflow design, notebook boundary and seven approval gates. Not implemented.


## VM2 monitoring incident evidence — 2026-11-08T15:38:32+00:00 — BrunoSuDu

- [8 November interaction log](interactions/2026-11-08.md) records the checkpoint, source/GitHub evidence, direct SSH reads and operator-supplied Docker results.
- [Intake](snapshots/2026-11-08-vm2-monitoring-a-intake-files.tsv) and [checkpoint A](snapshots/2026-11-08-vm2-monitoring-a-final-files.tsv) manifests cover local Git-visible files and empty documentation directories. Secret-named paths and active records are metadata only.
- [M11](OPEN_FINDINGS.md) tracks the incompatibility of the installed VM2 monitoring image with current production Compose.


### Monitoring image build evidence — 2026-11-08T15:52:33+00:00 — BrunoSuDu

The B source export and Docker image tar are in the thread's external artifact directory. Exact Windows paths, source/tree, image ID, sizes, hashes and checks are recorded in the [interaction](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu). [Checkpoint B](snapshots/2026-11-08-vm2-monitoring-b-final-files.tsv) is the checkout manifest and does not include the external build artifacts.


### VM2 deployment inputs — 2026-11-08T16:12:36+00:00 — BrunoSuDu

The exact candidate image tar and e8e0189 shipper Compose are in the VM2 temporary staging directory recorded in the [interaction](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu). Backup path, file metadata, single-assignment comparison and quiet validation evidence are in the same record. No VM contents are stored in this inventory.


### VM2 repair reconciliation — 2026-11-08T16:36:29+00:00 — BrunoSuDu

The [8 November interaction record](interactions/2026-11-08.md) retains the develop prefix, imported A/B/C records, Bruno's manual terminal evidence, live Actions step results and two fetch checkpoints. The external original nine-file backup is recorded in the interaction. [Backfill checkpoint](snapshots/2026-11-08-vm2-monitoring-backfill-files.tsv) compares the appended memory against fetched develop. Archive and producer configuration stay outside the repository; recorded configuration evidence is limited to the approved image pin, backup path and metadata.

## README architecture audit — 2026-11-08T17:15:50.624896+00:00 — jnmonsanto

Expanded root README with professor access, three-VM/release diagram, Python execution/config/dependency flow, distinct Docker artifacts and feature-study provenance; corrected 480-minute Delivery cap. Added [README audit checkpoint](snapshots/2026-11-08-readme-audit-files.tsv), covering tracked materialized files plus this exchange's new records; secret paths/active memory records metadata-only, generated snapshot subtree excluded. No new application code.

### Feature-analysis export documentation — 2026-11-08T17:18:23.195939+00:00 — jnmonsanto

Added scoped snapshot `snapshots/2026-11-08-readme-feature-exports.tsv`; README changed since prior audit, five inspected feature/config/notebook source files unchanged.

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Arrival-default revision: existing configs/profile/fixture/current docs/static OpenAPI/tests revised; added intake/final checkpoint TSVs. 23 non-memory tracked paths differ from intake. No added application files.

### README arrival/API reconciliation — 2026-11-08T17:42:20.440056+00:00 — jnmonsanto

README reconciliation updated; added scoped checkpoint snapshots/2026-11-08-readme-arrival-api.tsv (README changed; five source/config/test dependencies unchanged).

## Memory synchronization — 2026-11-09T01:20:30.595236+00:00 — jnmonsanto

Added REFRESH_2026-11-09.md, November9 daily journal and snapshots/2026-11-09-memory-refresh-files.tsv. Reconciled selector additions: configs/feature_selection_{policy.json,policy.schema.json,artifact.schema.json}, configs/training/policies/feature-selection-policy.json, laia_flights/features/selection.py, tests/fixed_config.py and selector feature/training/Delivery/tracking test modules. Notebook encoding diagnostics/policy export, altered configs/workflow and README current; actual files inspected, no ownership inferred from mtime.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

New report context docs/report/: intermediate-report.tex, intermediate-report.pdf(26pages), overleaf-report.zip(main.tex+unmodified installedllncs.cls+instructions), README.md and source-manifest.tsv. New scoped checkpoint snapshots/2026-11-09-lncs-report-files.tsv. No external figures required; diagrams vector TikZ, bibliography embedded.


## 2026-12-03T21:09:49.211722+00:00 additional safe-inspection evidence — José Nuno Monsanto

- snapshots/2026-12-03-model-static-inspection.json: all10current models parsed to EOF, full decoded numeric arrays, references, ranges and manifest checks; no executable code.
- snapshots/2026-12-03-retired-model-static-inspection.json: both historical model pickle versions parsed to EOF as inert data.
- snapshots/2026-12-03-git-static-inspection.json: every81physical .git file and1384stored object, all392index entries and60cache-tree records, complete pack/loose-object structural/checksum coverage; credential content not duplicated.

Earlier outside-docs-reading.tsv retains its original partial-binary classification as historical evidence; these later records supersede it for static artifact inspection, without rewriting the prior snapshot. Actions/provenance: interactions/2026-12-03.md BINARY-GIT-01 onward.

## 2026-12-03 current-state review continuation — José Nuno Monsanto

Reused the verified same-day full-read records for current memory and documentation and the 180-file outside-docs project-text coverage; see `interactions/2026-12-03.md` and the dated coverage manifests. The live checkout recheck at 22:31Z found only memory documents/snapshots modified or untracked, no staged paths, and no special index flags. No new project-content coverage claim is made for historical Git revisions, which were explicitly out of scope. Current Git details are in `REPOSITORY_STATE.md`; this continuation and its precise evidence boundary are in the daily interaction log.


## Derived-feature ablation inventory — 2026-12-06 — José Nuno Monsanto

New implementation: `laia_flights/features/ablation.py`; tests:
`tests/training/test_derived_ablations.py`; opt-in config:
`configs/training/ablations/exhaustive.json`; guide:
`docs/model-development/DERIVED_FEATURE_ABLATIONS.md`. Modified training schema,
configuration expansion, local_finalists and notebook cells1/16. Added
`docs/memory/snapshots/2026-12-06-derived-ablations-{files.tsv,delta.tsv,git.txt}`.
Prior files/history preserved; detailed outcomes in today's interaction record.


## Cyclic clock parts — 2026-12-06 — José Nuno Monsanto

Updated features/ablation.py automatic catalog, tests/training/test_derived_ablations.py
and docs/model-development/DERIVED_FEATURE_ABLATIONS.md. Added cyclic-clock-parts
file/hash/delta/Git checkpoints. Four new logical feature candidates, no new
implementation paths. Historical checkpoints preserved.


## Projection alternatives — 2026-12-06 — José Nuno Monsanto

Updated opt-in configs/training/ablations/exhaustive.json, derived-ablation tests
and guide. No new classifier/transform implementation files; existing PCA/LDA
engine reused. Added pca-lda file/hash,delta,Git checkpoints. Prior history retained.


## Joint protocol inventory — 2026-12-06 — José Nuno Monsanto

New tests/training/test_joint_search.py. Updated trainingconfiguration/plan/schema,
localfinalist/CLI integration,opt-inexhaustiveJSON,notebookguidance,README and
currentusage/model-development/cicd documentation. Addedjoint-searchfile/hash,
delta,Gitcheckpointset. No new runtime dependency or release model artifact.


## Training-cache inventory — 2026-12-06 — José Nuno Monsanto

Added laia_flights/cache.py and tests/training/test_training_cache.py. Updated
ResearchRepresentation,baseFeatureRepresentation,predictor feature extraction,
localfinalist/standalone run contexts,cache resource schema/opt-in config and
joint-export stats assertion. README/current model/usage/cicd guides updated.
Added training-cache file/hash,delta,Git checkpoints. No cache payload files are
committed or loaded from disk; successful generated runs emit cache.json metrics.

Resumability additions (José Nuno Monsanto, 2026-12-06): `laia_flights/checkpoint.py`, `tests/training/test_training_resume.py`; checkpoint schema/config, joint fold/export driver, CLI, notebook and current guides updated. Expected run-only SQLite/lock/state/staging files are outside source inventory. See DERIVED_FEATURE_ABLATIONS resumption section.

Resumability checkpoint set: `snapshots/2026-12-06-training-resume-files.tsv`, `-delta.tsv`, `-git.txt`; comparison to training-cache checkpoint; credential paths metadata-only and snapshots excluded from recursive hashes.

2026-12-06 José Nuno Monsanto — additions `laia_flights/training/execution.py`, `laia_flights/training/parallel.py`, `tests/training/test_parallel_execution.py`; checkpoint/export/budget/adapter/schema/exhaustive config and current docs updated. Runtime-only `execution.json` is operational evidence, not source or deployment dependency.

Parallel/GPU checkpoint set: `snapshots/2026-12-06-parallel-gpu-files.tsv`, `-delta.tsv`, `-git.txt`; comparison to training-resume; hidden files included, credentials metadata-only. Full856pass/22skip; no real GPU/BTS benchmark.

Benchmark evidence6files under `docs/model-development/benchmarks/2026-12-06/`: REPORT.md,protocol.json,results.json,candidate-memory.json,validation.json,recommended-execution.json. Localdata/artifacts ignored and summarized by hashes/counts only. Checkpoint `snapshots/2026-12-06-benchmark-{files.tsv,delta.tsv,git.txt}` follows parallelGPUboundary. Requester José Nuno Monsanto.

Added `docs/model-development/STAGED_SEARCH_PROPOSAL.md` — research-backed unimplemented design discussion for José Nuno Monsanto,2026-12-06. Baseline sources, shortlist/halving/searchplateau/seedpolicy and limitations.

Updated STAGED_SEARCH_PROPOSAL.md with all-model baseline coverage and exact worked counting budget. Checkpoint `snapshots/2026-12-06-all-models-staged-counts-{files.tsv,delta.tsv,git.txt}` follows staged-search-proposal boundary. Requester José Nuno Monsanto,2026-12-06.

2026-12-06 José Nuno Monsanto — new staged.py/baselines.py, baselinepolicyJSON, stagedexperimentJSON, test_staged_search.py, STAGED_SEARCH.md, stagedbenchmark REPORT/resultsJSON; schema/export/planner/CLI/contract/checkpoint/foldguard/CIglob/notebook/currentdocs updated. Snapshot snapshots/2026-12-06-staged-implementation-{files.tsv,delta.tsv,git.txt} follows logistic-selectability. Runtime pilot/input/model files remain ignored local artifacts, summarized by hashes.

Added docs/model-development/VALIDATION_SEED_HANDOFF.md — José Nuno Monsanto,2026-12-06:actualpilotclarification,seedvalidationdefinition,scientificselection-biaslimitsandproposed3artifactVMhandoff;notimplemented.

2026-12-06 José Nuno Monsanto: added scripts/training/seed_policy.py,vm_bundle.py andtests/training/test_validation_seed_handoff.py; updatedseedpolicy/schema/stagedconfig/export/contract/VM/CLI/checkpoint/stagedplan/notebook/README/currentguides. Immutabletransferbundlesandfullrunareoutputartifacts,notchecked-inreleaseadoption. Checkpoint snapshots/2026-12-06-validation-seed-handoff-{files.tsv,delta.tsv,git.txt} followsseed-handoff-review.

2026-12-06 — José Nuno Monsanto: notebook top-k export/manual shortlist removed; descriptive evidence preserved. All21 development archives verified; full configured staged run started at artifacts/staged-full-2026-12-06 (results pending). See ../model-development/experiments/2026-12-06-staged/REPORT.md.

2026-12-06 — José Nuno Monsanto: full staged run **complete**, superseding pending launch entry above.4200fits(4185search+15refits),15validationevaluations,31min10.21s,peakRSS2.815GiB/PSS2.354GiB;15localweights retained,3selected-onlybundle verified. Seedsforest44/xgboost42/lightgbm42;selectedmacroF1.341692/.336346/.337046,severerecall3.6–4.1%(weak). Full21devinputsverified;Q4untouched. Notebookdescriptivestudypreserved/topkremoved;newtestpassed,relatedsuite293pass/1skip. Evidence/report5files under ../model-development/experiments/2026-12-06-staged/ (REPORT.md,results.json,selection-summary.json,development-inputs.json,run-identity.json); tests/features/test_notebook_study.py added. NoVMtransfer/MLflowpublication/commit/push.

Full-run checkpoint: snapshots/2026-12-06-staged-full-run-files.tsv, -delta.tsv, -git.txt; 309 files, 16 changed paths, six additions, no removals. Requester José Nuno Monsanto.

2026-12-06 — José Nuno Monsanto: added ANALYSIS.md, diagnostics.json and search-diagnostics.json under docs/model-development/experiments/2026-12-06-staged; report links follow-up. Analysis-only evidence, no source/config/model edits.

2026-12-06 — José Nuno Monsanto: added ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md, discussion/design only; fixed predictor information/encoding alternatives/year/PCA-LDA scope and safe imbalance sampling comparison.

2026-12-06 — José Nuno Monsanto: encoding-only proposal expanded with verified2700recipe enumeration, exactfitbudgets and qualified runtime guidance. Checkpoint snapshots/2026-12-06-encoding-feasibility-{files.tsv,delta.tsv,git.txt}. No implementation.

2026-12-06 — José Nuno Monsanto: encoding-only proposal now includes compact48recipe/399fit design and975fit three-policy alternative; timingranges are unmeasured planning only. Checkpoint snapshots/2026-12-06-compact-encoding-budget-{files.tsv,delta.tsv,git.txt}.

2026-12-06 — José Nuno Monsanto: added configs/training/compact.json, laia_flights/training/compact.py, compact_data.py, tests/training/test_compact_search.py and docs/model-development/COMPACT_SEARCH.md. Updated schema/sharedfold+weightedfit/boosterretry/export/checkpoint/CLI/verifier/notebook andtests/features/test_notebook_study.py/tests/training/test_delivery.py. READMEfullstudyhistoryand10affectedguidesupdated;earlierproposalmarkedhistoricalimplementedvariant. Final906pass/22skip;no realcompactrun.

Compactimplementation checkpoint: snapshots/2026-12-06-compact-implementation-files.tsv, -delta.tsv, -git.txt;319files/38changes/6additions/0removals. Empty.editorconfigdetectedwithunknownprovenance,preservedandnotclaimedasanimplementationcontribution. Requester José Nuno Monsanto.

Compact manualrun guide checkpoint: snapshots/2026-12-06-compact-user-run-guide-{files.tsv,delta.tsv,git.txt}, requesterJosé Nuno Monsanto; no newsource/docs/modelartifacts, usercompletionpending.

2026-12-06 — José Nuno Monsanto: added7filesunder docs/model-development/experiments/2026-12-06-compact/: REPORT.md,results.json,comparison.json,comparison.csv,per-seed.csv,selection-summary.json,run-identity.json. Read-onlyverification/aggregateevidence foruser-runcompactstudy; no rawflightrecords/modelblobs copied. README+10guidesandmemorycompleted-resultsupdated.

Completedcompactcomparison checkpoint snapshots/2026-12-06-compact-comparison-{files.tsv,delta.tsv,git.txt};326files/25changes/7additions/18modifications/0removals. README/documentation/memoryonly;no source/config changes. Requester José Nuno Monsanto.

2026-12-07 — José Nuno Monsanto: temporal-large all-policy preset, compact
sampling/search/export extensions, focused tests and additive guide/README
implemented (see daily worklog). User-run output now retains three-size
learning_curve.json, all 45 per-seed results/predictors, 15 export blobs and
three selected-only local candidates. The authorized aggregate-only repair
adds postprocessing/canonical-mean-2026-12-07/ with original reports/state/DB,
trained_identity.json and repair.json. These are local output evidence, not
a checked-in or deployed release. Source fix is limited to two canonical mean
calls and focused regression. Historical staged/compact outputs unchanged.

Repair work-boundary snapshot:
snapshots/2026-12-07-temporal-large-repair-024000-{files.tsv,delta.tsv,git.txt}.
330 tracked/nonignored files, ten content modifications since implementation,
no covered additions/removals; original credential/environment metadata unchanged.
Ignored run outputs have separate receipt/model-hash preservation coverage.
Final memory/log appends follow snapshot sampling.

2026-12-07T02:47+00:00 — José Nuno Monsanto requested a detailed completed-study
report. Added ../model-development/experiments/2026-12-07-temporal-large/REPORT.md
and linked it from the study guide. Includes eight raw sources, actual winning
encodings/parameters, pre-one-hot dimensions, reconciled archive exclusions,
four holdout supports, actual nested three-size populations, shared validation,
workload, results and repair/test limits. Report SHA-256 at validation:
06864e64736f15abbe50441e48dfe848f37af60f9e88eaa932a6d76da8fac1d4.
Documentation only; no experiment/model/config changes.

Report-boundary snapshots:
snapshots/2026-12-07-temporal-large-report-024700-{files.tsv,delta.tsv,git.txt};
331 covered files, one new report/six documentation-memory modifications,
no removals. Final log/state writes follow sampling.

2026-12-07 window explanation checkpoint:
snapshots/2026-12-07-window-explanation-025349-{files.tsv,delta.tsv,git.txt}.
Targeted seven-file coverage: four consulted sources and completed report
unchanged; only daily log/index changed. No application edits or experiment.

Documentation-completeness checkpoint:
snapshots/2026-12-07-documentation-completeness-030121.txt. README, temporal
guide and report hashes unchanged; targeted assessment/Git evidence only.

2026-12-07T03:03:08.218+00:00 — José Nuno Monsanto authorized incorporating
process clarifications into README, temporal guide and completed report.
Targeted eight-file hash/Git checkpoint:
snapshots/2026-12-07-process-documentation-030308.txt. Three narrative files
changed, five source/config files unchanged; no new application work/run.
Memory/log writes follow checkpoint sampling.

Frozen-pipeline readiness checkpoint:
snapshots/2026-12-07-frozen-pipeline-readiness-030723.txt. Ten consulted workflow/
source/config/runtime hashes and actual temporal thin-manifest hash unchanged;
read-only inspection, no artifact adoption/VM operation.

Approved commit scope:
snapshots/2026-12-07-model-study-commit-scope.txt lists182exact paths including
that record. Requester approved all related study implementation/tests/config/
notebook/docs/aggregate evidence/memory; no credentials or weights/data/cache.

Approved sync preparation: fetchedorigin/develop53e966b; uncommitted merge adds
DVC config/ignore files, BTS development/Q4 DVC pointers,requirements-dvc.txt,
docs/dvc guides,daily-export script/cron,monitoring export changes/tests and
Delivery Q4/data-version tags.19incoming changed paths; no source conflict,
no incoming memory log. These are existing contributor changes, not assistant
implementation. Local docs prerequisite commit04c8160verified; final merge
commit pending. No DVC data download or VM/MLflow operation.
Excluded .editorconfig and12unrelated copilot-handoff/copilot-sync snapshots.
Local commit only, explicit no Co-authored-by trailer; result pending cutoff
verification and deferred backfill, not claimed completed in this inventory.

- 11 December report synchronization: [REFRESH_2026-12-11_REPORT.md](REFRESH_2026-12-11_REPORT.md), [limited evidence checkpoint](snapshots/2026-12-11-report-sync.tsv), and updated [report edition guide](../report/README.md). Live December Overleaf revision is distinct from preserved November local artifacts.

## Overleaf artifact download — 2026-12-11T09:56:55.917524+00:00 — José Nuno Monsanto

Report mirror adds docs/report/llncs.cls, overleaf-README.md, overleaf-sync.json and archive/2026-11-09/; current PDF/TeX/ZIP/manifest and edition guide refreshed.

## Lifecycle report revision — 2026-12-11T11:09:02.761750+00:00 — José Nuno Monsanto

Reconciled the report with the 11 December lifecycle guide and README. Added historical Q4 evidence, corrected the last reported evaluator address and documented DVC publication, October seed provisioning, exact-source CI and Q4 admission, January seed transfer, matching-tree promotion and monitoring evidence limits. Inspected notebook code resolves conflicting docs: its bounded PCA/LDA cell is visualization only. Live Overleaf and repository PDF/source are synchronized at 40 pages. Archived the earlier 37-page revision. See [report guide](../report/README.md) and [artifact verification](../report/overleaf-sync.json).

## Architecture and experiment map — 2026-12-11T11:28:59.006152+00:00 — José Nuno Monsanto

The README and 50-page Overleaf revision contain the CI/VM and model schematics, feature and result table, historical feature-store chronology, monitoring responsibilities, MLflow/DVC lifecycle and two protocol-qualified charts. [Shared guide](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md) links lifecycle, DVC, MLflow, monitoring, VM and historical research evidence. The PDF and source mirror match the new Overleaf build. See [report guide](../report/README.md) and [checkpoint](snapshots/2026-12-11-report-system-map.tsv). This is documentation work and retains the previously documented commissioning status.
