# Repository and monitoring snapshot

## Publication preparation checkpoint - 11 December 2026 - @jnmonsanto

Before staging, branch `feat/probabilistic-delay-features` was at
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, with 261 nonignored changed
paths, nothing staged and no special index flags reported. The remote branch
was not present in the read-only lookup. The comparison with the preceding
lifecycle checkpoint is limited to the reported counts and branch state:
the earlier count was 208 porcelain entries, using a different status
presentation. No complete file/hash comparison was performed. Ignored model
outputs and credential contents are excluded from this checkpoint.

## Lifecycle documentation checkpoint - 11 December 2026 - @jnmonsanto

At 11:01:38 WET branch `feat/probabilistic-delay-features` remained at
`264dc08`, with 208 porcelain entries and nothing staged. The
[bounded checkpoint](snapshots/2026-12-11-lifecycle-documentation.tsv)
compares seven documentation paths with the prior snapshot: the overlapping
README changed; six paths were outside the prior coverage. This is not a
full inventory or attribution of concurrent work. No special index flags
were reported by the follow-up check. No Git write or deployment occurred.

## Cascade release integration checkpoint - 11 December 2026 - @jnmonsanto

At 10:30 WET the branch was `feat/probabilistic-delay-features` at
`264dc08`, with 201 porcelain entries and nothing staged. The
[bounded checkpoint](snapshots/2026-12-11-cascade-release-integration.tsv)
compares 13 overlapping nonsecret paths with the January-handoff snapshot;
six changed and seven did not. Seven additional paths are included, but
other files and concurrent changes are outside its scope. Recent local
commits: `264dc08`, `1ff6254`, `1077502`, `261a0bf`, `59e0133`. No Git
write, Q4 run or deployment occurred.

## Operational release admission checkpoint - 11 December 2026 - @jnmonsanto

At 05:20:17 WET the branch remained `feat/probabilistic-delay-features` at
`264dc08`; the worktree was dirty, with no staged diff or reported special
index flags. The [limited checkpoint](snapshots/2026-12-11-release-admission.tsv)
compares five nonsecret release files to the preceding checkpoint; two
overlapping paths changed. Other paths, runtime artifacts and secrets are
outside its scope. No Git write, Q4 run or deployment occurred.

## Direct Q4 checkpoint - 11 December 2026 - @jnmonsanto

The [limited 04:57:10 checkpoint](snapshots/2026-12-11-direct-q4.tsv)
compares five nonsecret files with the preceding snapshot. Two overlapping
paths changed; three were outside its coverage. Branch
`feat/probabilistic-delay-features` remained at `264dc08`, with no staged
diff or reported special index flags. No Q4 data or remote operation was
used for this local preparation.

## Seed-local checkpoint - 11 December 2026 - @jnmonsanto

The [limited 04:39:46 checkpoint](snapshots/2026-12-11-seed-local.tsv)
compares ten nonsecret files with the preceding snapshot. Five overlapping
paths changed; the other five were outside that earlier coverage. It is not
a full-tree inventory. The live branch remained
`feat/probabilistic-delay-features` at `264dc08` with extensive pre-existing
unstaged/untracked work, no staged diff and no special index flags observed.
Seed generation was still in progress at this checkpoint.

## Direct-handoff checkpoint - 11 December 2026 - @jnmonsanto

At 04:08:44 UTC the branch was `feat/probabilistic-delay-features` at
`264dc08`; existing work remained unstaged and no special index flags were
reported. The [13-path checkpoint](snapshots/2026-12-11-direct-handoff.tsv)
compares ten paths with the preceding checkpoint: the CI workflow and WSGI
entry point changed, eight did not. Three paths were outside the earlier
boundary. The checkpoint does not establish authorship or cover the full
tree. The local image tar and model bundle were verified separately; no VM
transfer or deployment occurred.

## Operational container checkpoint - 10 December 2026 - @jnmonsanto

At 22:52:16 UTC the branch was `feat/probabilistic-delay-features` at
`264dc08`; 178 porcelain entries were observed before this checkpoint, with
no staged diff or special index flags. The [ten-path container
checkpoint](snapshots/2026-12-10-operational-container.tsv) compares the
three overlapping paths with the preceding Q4 snapshot; other paths are
outside that comparison. These checkpoints are not a full-tree comparison
or continuous monitor. No Git mutation or VM access occurred.

## Operational Q4 checkpoint - 10 December 2026 - @jnmonsanto

At 22:15:53 UTC the branch was `feat/probabilistic-delay-features` at
`264dc08`; 171 porcelain entries were observed before this checkpoint,
with no staged diff or special index flags at preceding checks. The
[nine-path snapshot](snapshots/2026-12-10-operational-q4.tsv) covers the
Q4 evaluator, packaging, workflow, tests and history documents. None
overlaps the preceding reduced-research checkpoint; no full-tree comparison
or continuous monitoring is claimed. Recent local commits: `264dc08`,
`1ff6254`, `1077502`, `261a0bf`, `59e0133`. No Git mutation or VM access
occurred in this interval.

## Hierarchical pilot checkpoint - 10 December 2026 - @jnmonsanto

At 2026-12-10T04:35:55+00:00 the branch remained
`feat/probabilistic-delay-features` at `264dc08`; `git status --porcelain`
showed 108 entries, with untracked directories collapsed, and nothing staged.
The [pilot report](../model-development/experiments/2026-12-10-hierarchical-pilot.md)
and ignored corrected result directory preserve this run. Bounded SHA-256
checkpoint: replay `94bf8cc5590bfeedc63df39ff53814870b57f3a5234cfa061b935db2f1480ccc`,
replay tests `c4e67003ade0d89709b3cdae46fe7354e77686fa5381cee6b0d8f104c2c4d38c`,
pilot narrative `311bed45749ecb0feee68ef3ce5643aed647ccf52e5578182004b6034d4f2cf7`,
corrected report `1e1d76ae0a7a77b8f5868fb59ed0207067513e7a9260d2687d72a3be699d2aef`.
This is not a full-tree hash inventory or continuous monitor.

## Reduced-input research checkpoint - 10 December 2026 - @jnmonsanto

At 2026-12-10T04:16:41+00:00: branch
`feat/probabilistic-delay-features`, HEAD `264dc08`; 31 tracked changed,
79 untracked, nothing staged, zero special index flags. The
[13-path checkpoint](snapshots/2026-12-10-reduced-research.tsv) records
the new research implementation and plan, comparing with the earlier
three-path boundary; all other source, mutable logs, caches, data/models and
secrets are outside its scope. Counts precede this snapshot. No Git mutation,
real-data experiment or deployment occurred. `git diff --check` still reports
the pre-existing trailing whitespace in the 8 December interaction log.

## Alternative classifier checkpoint - 10 December 2026 - @jnmonsanto

Observed at 2026-12-10T03:59:13+00:00: branch
`feat/probabilistic-delay-features` at `264dc08`, 31 tracked changed and 68
untracked paths, nothing staged, zero special index flags. Counts precede
creation of the [three-file checkpoint](snapshots/2026-12-10-hierarchical-classifier.tsv),
which includes the new standalone classifier, tests and updated plan;
other files and datasets/models are outside its comparison. The alternative
pipeline is not complete. No real-data experiment, deployment or Git
mutation occurred.

## Alternative-plan clarification - 10 December 2026 - @jnmonsanto

The [one-file checkpoint](snapshots/2026-12-10-alternative-plan.tsv) records
the plan's new hash relative to the preceding two-document checkpoint. At
2026-12-10T03:42:13+00:00 the branch remained
`feat/probabilistic-delay-features` at `264dc08`, 31 tracked changed and 65
untracked paths, nothing staged and zero special index flags; these counts
precede creation of the new checkpoint. The compact configuration and the
referenced compact, baseline and history artifact directories exist locally.
Other files, model contents and external state were not verified in this
bounded check.

## Hierarchical plan checkpoint - 10 December 2026 - @jnmonsanto

Observed at 2026-12-10T03:39:55+00:00: branch
`feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, 31 tracked changed and 64
untracked paths, none staged and zero special index flags at the earlier
status inspection. This count precedes creation of the checkpoint itself.
Recent local commits: `264dc08`, `1ff6254`, `1077502`, `261a0bf`, `59e0133`.
The [bounded plan checkpoint](snapshots/2026-12-10-hierarchical-plan.tsv)
hashes the two new requested documents only; the latest located bounded
checkpoint did not cover them. All other paths, mutable logs, datasets,
models, secrets and caches are outside the comparison; this is not a full
repository snapshot or continuous watcher. No Git mutation or external
write occurred.

## Post-memory-write verification - 9 December 2026 - @jnmonsanto

Observed at 2026-12-09T23:12:00+00:00 after the explanatory memory update:
branch `feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, 31 modified and 61 untracked
paths, no staged paths and zero special index flags. No new paths, source
changes or Git mutations resulted from the memory update.

## Explanatory-task checkpoint - 9 December 2026 - @jnmonsanto

Observed at 2026-12-09T23:10:48+00:00: branch
`feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, 31 modified and 61 untracked
paths, no staged paths and zero special index flags. No source or
configuration changes were made for the explanation; memory documentation was
updated to record that the completed paired report covers the older
ten-feature design, not the current kernel-history design. No experiment,
commit, push, deployment or remote write occurred.

## Final post-recording check - 9 December 2026 - @jnmonsanto

Observed at 2026-12-09T23:04:40+00:00 after the four-path checkpoint and
memory updates: branch `feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, 31 modified and 61 untracked
paths, none staged, zero special index flags. Relative to the pre-recording
observation below, the single additional untracked path is the new bounded
regression checkpoint. No commit, push or remote-state change occurred.

## Matched-history regression checkpoint - 9 December 2026 - @jnmonsanto

Observed at 2026-12-09T23:02:17+00:00, before appending this record:
`feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`; 31 modified and 60 untracked
paths, none staged, zero special index flags. Recent local commits:
`264dc08`, `1ff6254`, `1077502`, `261a0bf`, `59e0133`. No fetch, remote
mutation or live remote-state claim.

The [bounded regression checkpoint](snapshots/2026-12-09-matched-history-regressions.tsv)
records hashes/sizes of three directly updated test files and the historical
rate estimator, compared to their latest located checkpoints. No paths were
removed from that four-file scope. All other dirty files, logs, data/models,
secrets and caches are explicitly outside its coverage. Validation is recorded
in [PROJECT_STATE.md](PROJECT_STATE.md); an existing trailing-space finding
in the Dec 8 interaction log remains untouched.

## Completed paired study/report checkpoint - 9 December 2026 - @jnmonsanto

Live branch `feat/probabilistic-delay-features`, HEAD `264dc08`; nothing
staged and zero special index flags at 18:08:05 UTC. Extensive existing
uncommitted work remains; no Git mutation or remote-state claim.
Both approved sequential studies exited 0 by 18:03:25 UTC: 38 journaled
study classifier fits, 30 validation evaluations, 94m13.84s outer wall time.
No application/configuration changes during the study/report.

Complete bundle/configuration/audit/weight-byte validation and independent
population pairing passed. All 63 recorded source hashes per arm and all
22 previous implementation-checkpoint hashes/sizes match current files.
The [47-path study checkpoint](snapshots/2026-12-09-paired-history-study.tsv)
covers those 22 implementation paths, two reviewed presets, three report
deliverables and twenty output JSON evidence files. It excludes other paths,
raw archives/models, secrets, caches and mutable records; not a watcher.

Only documentation/derived evidence was added after the runs. No new fits,
source change, dependency install, model deserialization, VM/service action,
MLflow publication, deployment, commit or push. Existing application tests
were not rerun for this report-only work.

## Post-backup receipt reconciliation checkpoint - 9 December 2026 - @jnmonsanto

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`, rechecked at
16:23:18 WET; 80 modified/untracked entries remain preserved, nothing
staged, zero special index flags. Latest five local commits remain `264dc08`, `1ff6254`,
`1077502`, `261a0bf`, `59e0133`; no live remote-state claim. The
[bounded twenty-two-file checkpoint](snapshots/2026-12-09-history-reconciliation.tsv)
extends the supervision boundary: four changed, seventeen unchanged, one
new, none removed. Documentation/mutable records, secrets, data/models,
caches and every other path are outside coverage; no continuous watcher.
All twenty-two checkpoint hashes/byte counts independently verified at
16:23:18 WET, alongside new section links and scoped/new-file whitespace.

35 targeted backup/reconciliation/actual synthetic paired CLI/HTTP cases
passed after the final application source change, with changed-file Ruff
and mypy (85 files). An additional test-only caller-source-replacement
case passed independently (1 test), then focused test Ruff passed.
Ordinary `flight_app.py` remains identical to local HEAD; scoped tracked
whitespace passed. Only test/documentation/checkpoint work followed the
successful 35-case/static run.

No operational store capture/restore/cutover, service action, real-data
experiment, image/dependency build/install, external/VM write, Git mutation,
commit or push. Staging markers deny automatic activation and explicitly
exclude post-snapshot receipts. Real cutover/reconciliation proof remains
an authorized commissioning gate, not established by synthetic recovery.

## Historical research supervision checkpoint - 9 December 2026 - @jnmonsanto

At 16:03:32 WET: preserved dirty checkout with 78 modified/untracked entries,
nothing staged and zero special index flags; branch
`feat/probabilistic-delay-features`, HEAD `264dc08` freshly rechecked.
No Git mutation or remote-state claim.
The [bounded twenty-one-file checkpoint](snapshots/2026-12-09-history-supervision.tsv)
extends the runtime boundary: four changed, thirteen unchanged, four new,
none removed. Final changed hashes observed at 16:02:10 WET after focused
verification. Documentation/mutable records, secrets, data/models, caches and
every other path are outside this boundary; no continuous watcher is implied.
All twenty-one hashes/byte counts were independently verified at 16:03:32,
alongside new section links and scoped/new-file whitespace. Ordinary
`flight_app.py` remains identical to local HEAD.

49 targeted runtime/ingestion/actual synthetic bundle/seed/HTTP tests passed
after the final source edit, plus Ruff/mypy (84 files). Original standalone
CLI and ordinary startup remain; systemd verification used temporary copies
with only the install interpreter path substituted, never a service manager.
No actual install/start/stop/restart, real-data/model/store operation, image
build, dependency install, external write, deployment, commit or push.
Source validation is not host-layout or production commissioning evidence.

## Historical research runtime checkpoint - 9 December 2026 - @jnmonsanto

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`, rechecked at
15:45:19 WET; nothing staged and zero special index flags. Prior dirty work
remains preserved. The
[bounded seventeen-file checkpoint](snapshots/2026-12-09-history-runtime.tsv)
extends the prior schema boundary with the new research serving script
and runtime tests. Four previously covered paths changed (ingestor, shared
operator script, ingestion tests, compact integration); eleven are unchanged.
No covered source was removed. Documentation/mutable records, secrets,
data/models, caches and every other path are outside this hash boundary;
no continuous watcher is implied.

419 related regression tests, focused Ruff and configured mypy (83 files)
passed. A final overlapping 13-case runtime follow-up covers the added
>8 MiB disk-spooled model-copy case; only test coverage changed after the
full run, no application source changed. Ordinary `flight_app.py` remains
identical to local HEAD; scoped tracked whitespace passed. Existing
production/frozen/Delivery guard assertions still pass.

No fetch/remote/VM operation, operational listener/service start, real-data
seed/experiment, existing non-synthetic predictor load, dependency install,
deployment, commit or push occurred. New CLI listener calls were captured in
synthetic tests; broader existing monitoring tests may use bounded local
test servers. Latest five local commits freshly rechecked: `264dc08`,
`1ff6254`, `1077502`, `261a0bf`, `59e0133`; no live remote-state claim.

## Historical schema lifecycle checkpoint - 9 December 2026 - @jnmonsanto

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`, rechecked at
15:05:12 WET; nothing staged and zero special index flags. Prior dirty work
remains preserved. The
[bounded fifteen-file checkpoint](snapshots/2026-12-09-history-schema.tsv)
records all fifteen source/test paths changed in this task. All ten prior
backup-checkpoint paths differ; five existing paths are newly covered,
not newly created application files. No source was removed. Documentation,
mutable records, secrets, data/models, caches and every other path are
excluded. This is checkpoint monitoring, not a continuous watcher.

405 regression/integration tests passed before the final central-ingestion
503 adjustment; the final overlapping 25-case monitoring integration run,
all changed-file Ruff and configured mypy (82 files) passed afterward. No
source changed after final validation. Scoped tracked whitespace passed.
Schemas remain monitor v4/history v1; admission never claims an implemented
migration/rollback or actual service activation.

No fetch, remote/VM operation, real-data run, dependency install, operational
schema migration/backup/restore, service install/start, deployment, commit
or push occurred. Existing local HEAD and previously recorded five-commit
history remain unchanged; no live remote-state claim.

## Coordinated history backup checkpoint - 9 December 2026 - @jnmonsanto

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`, rechecked at
14:49:40 WET; nothing staged and zero special index flags. Extensive prior
work remains dirty and preserved. The
[bounded ten-file checkpoint](snapshots/2026-12-09-history-backups.tsv)
extends the previous recovery boundary: monitor store, history event store,
operator CLI and compact integration tests changed; backup module and its
focused tests are new. Worker, ingestor, serving adapter and ingestion tests
are unchanged from recovery. No source was removed within this boundary.
All other paths, documentation/mutable records, secrets, data/models and
caches are excluded; no continuous watcher is implied.

389 affected regression/integration tests, focused Ruff and configured mypy
(82 files) passed. No source changed after that validation. Scoped changed
tracked whitespace passed. The full existing-tree check still reports old
trailing whitespace in the append-only 8 December interaction log; preserved.
No fetch/remote write, service operation, real-data experiment, real backup/
restore, deployment, dependency install, commit or push occurred. Latest five
local commits freshly rechecked: `264dc08`, `1ff6254`, `1077502`, `261a0bf`,
`59e0133`; no new live remote-state claim.

## Historical recovery checkpoint - 9 December 2026 - @jnmonsanto

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`, rechecked at
14:29:58 WET; nothing staged and zero special index flags. Extensive prior
dirty work remains preserved. The
[bounded eight-file checkpoint](snapshots/2026-12-09-history-recovery.tsv)
was measured at 14:27:42, with the final ingestion-test hash at 14:29:58.
Ingestor, event storage, serving binding compatibility and compact tests differ
from their serving checkpoint. Ledger and ingestion tests differ from their
earlier callback-outbox checkpoint. Worker and operator script are new; no
source removal occurred. Other paths, docs, mutable records, secrets, flight
data/model weights and caches are outside this boundary; no continuous watcher.

No Git fetch/commit/push or remote/deployment operation occurred. Latest local
HEAD is unchanged; previous five-commit history remains the earlier observed
`264dc08`, `1ff6254`, `1077502`, `261a0bf`, `59e0133`, not a fresh remote read.

## Historical serving checkpoint - 9 December 2026 - @jnmonsanto

At 12:05:40 WET, preserved extensive dirty work with nothing staged and zero
special index flags; latest five local commits remain `264dc08`, `1ff6254`,
`1077502`, `261a0bf`, `59e0133`. Branch/HEAD were rechecked at
12:08:03 WET: `feat/probabilistic-delay-features`, `264dc08`, still nothing
staged and zero special index flags.
The [eight-file checkpoint](snapshots/2026-12-09-history-serving.tsv)
captures serving/source/test changes; adapter/test hashes were refreshed
after required-table readiness checks at 12:08:03 WET.

Versus the seed checkpoint, event storage, seed CLI and compact tests changed.
The history-serving adapter and API tests are new. API/contract and ingestion
were outside the seed checkpoint; ordinary API source already contained
preserved outbox integration before this turn. Both API and ingestion hashes
also differ from their earlier callback-outbox checkpoint. Contract source
was clean at intake. No files were removed.
All other paths, documentation, mutable records, secrets, data/models and
caches are outside this bounded snapshot; no continuous watcher is implied.
No fetch, commit, push or live deployment verification occurred.

## Model-bound seed checkpoint - 9 December 2026 - @jnmonsanto

At 11:45 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work remained dirty, with nothing staged and no special
index flags. The [bounded six-file checkpoint](snapshots/2026-12-09-history-seeding.tsv)
was measured at 11:47:07 WET. Event storage and its tests differ from the
shared-history checkpoint (the event-store hash was unchanged in the later
callback checkpoint); compact sampling and its tests differ from the export
gate checkpoint. The immutable-store module was outside those earlier
checkpoint boundaries; the seed CLI is new in this continuation. No source
removal occurred. Earlier uncommitted changes remain preserved.

Latest five local commits remain `264dc08`, `1ff6254`, `1077502`,
`261a0bf`, `59e0133`. No fetch, commit, push or live remote/deployment
verification occurred. All other paths, documentation, mutable records,
secrets, flight data, model weights and caches are outside this bounded
checkpoint; it is not a continuous watcher or full-repository inventory.

## Mixed-feature paired preset checkpoint - 9 December 2026 - @jnmonsanto

At 11:23 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work remained dirty, with no staged paths or special
index flags. The [bounded six-file checkpoint](snapshots/2026-12-09-mixed-paired-presets.tsv)
covers two corrected presets, compact planner, two tests and the unchanged
released manifest reference. The preset hashes differ from their 11:18
pre-edit hashes recorded in the daily log; there were no source removals.
The compact planner differs from the experiment-history-wiring checkpoint;
the historical-sampling tests differ from both that checkpoint and the
paired-population checkpoint. The temporal-test file was clean at intake
and now contains the new released-recipe regression.
Other paths, mutable records, documentation, secrets, flight data, model
weights and caches are outside this boundary. This is not a continuous
watcher. The released directory has no tracked diff.

Latest five local commits remain `264dc08`, `1ff6254`, `1077502`,
`261a0bf`, `59e0133`; no fetch, commit or push occurred.

## History export-gate checkpoint - 9 December 2026 - @jnmonsanto

At 11:12 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work remained dirty, with no staged paths or special
index flags. The [bounded ten-file checkpoint](snapshots/2026-12-09-history-export-gate.tsv)
covers paired helpers/checkpoint identity, export/contract/CLI/VM/frozen
packaging/Delivery and two existing test files. Five overlapping paths
changed versus the paired-population checkpoint; the other five paths were
outside that checkpoint's coverage. No source removal occurred in this
continuation. All other paths, documentation, secrets and mutable logs are
excluded; this is checkpoint monitoring, not a continuous watcher.

Latest five local commits remain `264dc08`, `1ff6254`, `1077502`,
`261a0bf`, `59e0133`; no fetch, commit or push occurred. No current remote or
deployment state is inferred from this local observation.

## Paired population checkpoint - 9 December 2026 - @jnmonsanto

At 10:47 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths were reported. The
[bounded six-file checkpoint](snapshots/2026-12-09-paired-populations.tsv)
records pairing/CLI/export code and tests. The sampler, exporter, historical
sampling tests and compact tests changed versus the finalist-validation
checkpoint; CLI and resume tests changed versus experiment-history-wiring.
All other paths, documentation, secrets and mutable logs are excluded; this
is not continuous monitoring.

## Finalist history validation checkpoint - 9 December 2026 - @jnmonsanto

At 10:32 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths were reported. The
[bounded six-file checkpoint](snapshots/2026-12-09-finalist-history-validation.tsv)
records the data/sampling/export changes, tests and plan. The exporter and
two test files differ from their experiment-history-wiring checkpoint;
compact sampling and the plan differ from their rolling-holdouts checkpoint.
The generic data sampler was outside those bounded checkpoints. Other paths,
secrets and mutable logs are excluded; this is not continuous monitoring.

## Experiment history wiring checkpoint - 9 December 2026 - @jnmonsanto

At 10:14 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths were reported. The
[bounded eight-file checkpoint](snapshots/2026-12-09-experiment-history-wiring.tsv)
covers schema, checkpoint identity, compact policy, CLI/export wiring and
three training test files. The overlapping historical-sampling tests changed
since the rolling-holdouts checkpoint; the other seven paths were outside
that checkpoint. No files were removed. All other paths, secrets and mutable
logs are excluded; this is not continuous monitoring.

## Rolling holdout checkpoint - 9 December 2026 - @jnmonsanto

At 02:48 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths or special flags were
reported in the earlier check. All three files in the
[bounded checkpoint](snapshots/2026-12-09-rolling-holdouts.tsv) changed since
the preceding rolling-validation checkpoint. Other paths, secrets and mutable
logs are excluded; this is not continuous monitoring.

## Rolling validation checkpoint - 9 December 2026 - @jnmonsanto

At 02:44 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths or special flags were
reported in the earlier check. The
[bounded three-file checkpoint](snapshots/2026-12-09-rolling-validation.tsv)
records the sampler, its tests and the plan. All three differ from their
latest overlapping earlier checkpoints: the sampler and tests versus
`2026-12-09-shared-history-features.tsv`, and the plan versus
`2026-12-09-callback-history-outbox.tsv`. Other paths, secrets and mutable
logs are excluded; this is not continuous monitoring.

## Callback history outbox checkpoint - 9 December 2026 - @jnmonsanto

At 02:29 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged paths were reported. The
[bounded six-file checkpoint](snapshots/2026-12-09-callback-history-outbox.tsv)
covers the monitoring store, new consumer and tests, serving API, plan and
history store. Compared with the 02:18 checkpoint, the plan changed and the
overlapping history store did not; the remaining four paths were outside that
checkpoint. Other paths, secrets and mutable logs are excluded; this is not
continuous monitoring. No experiment, remote write, commit, push or
deployment occurred.

## Shared history checkpoint - 9 December 2026 - @jnmonsanto

At 02:18 WET, branch `feat/probabilistic-delay-features` remained at
`264dc08`; existing work was dirty and no staged paths were reported. The
[bounded seven-file snapshot](snapshots/2026-12-09-shared-history-features.tsv)
adds the sampler and its tests to the earlier five-file checkpoint. Compared
with that checkpoint, the event store, its tests, historical-rates source and
plan changed; historical-rates tests were unchanged. The two added paths were
not covered by the earlier checkpoint. Other paths, secrets and mutable logs
are excluded; this is not continuous monitoring. No experiment, remote write,
commit, push or deployment was performed.

## Writable history prototype checkpoint - 9 December 2026 - @jnmonsanto

At 02:08 WET the branch remained `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work was dirty and no staged or flagged paths were
reported in the preceding check. The
[bounded five-file checkpoint](snapshots/2026-12-09-writable-history.tsv)
adds the new writable-store implementation and tests. The three overlapping
paths have changed hashes compared with the 8 December 22:18 checkpoint;
those differences include prior work, not necessarily this exchange. All other
paths, secrets and mutable logs are excluded; this is not continuous
monitoring. Broad `git diff --check` reported pre-existing trailing whitespace
in the 8 December interaction log; the scoped check returned no errors.
No experiment, remote write, commit, push or deployment was performed.

## Compact natural-history recipe checkpoint - 8 December 2026 - @jnmonsanto

At 22:38 WET the task branch remained `feat/probabilistic-delay-features`,
HEAD `264dc08`; no staged changes and checked relevant index flags were H.
A [bounded seven-file snapshot](snapshots/2026-12-08-compact-recipe-integration.tsv)
records compact recipe, sampling, script, schema, test and memory hashes.
Compact natural-history fields are opt-in and default behavior is unchanged.
The post-integration suite passed 530 tests; project-wide Ruff and mypy passed.
No model experiment, commit, remote write or VM action occurred.

## Natural-history integration checkpoint - 8 December 2026 - @jnmonsanto

At 22:30 WET the task branch remained `feat/probabilistic-delay-features`,
HEAD `264dc08`; no staged changes and the checked relevant index flags were H.
The bounded
[seven-file implementation snapshot](snapshots/2026-12-08-natural-history-integration.tsv)
records source, test and plan hashes. It is not full-repository or continuous
monitoring. The opt-in pre-reservoir SQLite history integration passed the
final broad suite of 529 tests; project-wide Ruff and mypy passed. No model
experiment, VM operation, remote write, commit or deployment was performed.

## Historical-feature checkpoint - 8 December 2026 - @jnmonsanto

At 22:07 WET the task branch was `feat/probabilistic-delay-features`, HEAD
`264dc08`; existing work remained dirty and nothing staged. A bounded
[affected-file checkpoint](snapshots/2026-12-08-early-arrival-checkpoint.tsv)
records five file hashes, not a full inventory or continuous monitoring.
Compared with the affected-file checkpoint recorded at 20:58 WET, the compact
sampler hash is unchanged and the plan hash changed; the other checkpoint
paths were not directly comparable. Attribution is limited to the recorded
work. The post-resolver 2022 audit was in progress at that checkpoint and
subsequently completed; results are in the
[plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#natural-history-audit---8-december-2026).
A [later three-file checkpoint](snapshots/2026-12-08-early-arrival-after.tsv)
at 22:18 WET records the final feature code, tests and plan: code and plan
changed since 22:07; test content was unchanged. Other paths were not
rechecked by that bounded comparison.

## Approved clean Delivery schema publication - 8 December 2026 - @jnmonsanto

Pre-execution local branch feat/model-training-configuration, HEAD 261a0bf,
origin/develop and verified live develop 1077502828112030712166d27c31a51af06ccb88,
identical Git trees 4a1ce9616e1ed543dfc552f2f37bf9f939ec6e52.
Proposed fix/delivery-feature-schema absent locally and remotely at review.
Exactly nine approved modified files, none staged/untracked, index flags H;
local source/test/guide validations recorded below. User approved preserving
these changes while creating the new task branch at develop, exact no-trailer
subject `fix(ci): include feature schema in delivery runtime` and non-force
push to matching origin branch.

The explicit one-operation exception reports resulting hash, remote status and
final reply in chat only without deferred backfill. No future outcome is claimed
here and no PR creation/merge/deployment is authorized.

## Delivery schema publication preparation - 8 December 2026 - @jnmonsanto

Local feat/model-training-configuration HEAD 261a0bf, live develop and local
origin/develop 1077502828112030712166d27c31a51af06ccb88. Their source tree is
the same `4a1ce9616e1ed543dfc552f2f37bf9f939ec6e52`; live main has that tree
also. Prior PR #49 is merged. Proposed new local and remote branch
fix/delivery-feature-schema did not exist at inspection. No switch/create or
remote mutation has occurred.

Before this memory refresh, exactly eight paths were modified: workflow, test,
Delivery guide, five memory files; nothing staged/untracked, index flags H.
This checkpoint adds this mandatory repository-state record to the scope.
Local validation is 37 related tests with real Delivery Docker and Ruff;
actionlint unavailable. Bounded Git tree/status monitoring is not a continuous
watcher. Preserve existing work and verify live develop, branch absence,
working tree and flags immediately before any specifically authorized switch.

## Approved PR #49 fix publication checkpoint - 8 December 2026 - @jnmonsanto

Pre-execution task branch feat/model-training-configuration, parent HEAD and
live remote 59e0133cb0780a111c2bf427bd80fa157aa834fb; open PR #49 targets
develop. Seven approved paths: one test and six mandatory memory files. Nothing
staged/untracked; relevant index flags H; no code changes beyond one tmpfs
argument. Full local model-image suite 17 passed; Ruff and whitespace passed.

Approved subject `fix(ci): provide writable tmp for model runtime tests`, no
coauthor trailer, non-force push to origin/feat/model-training-configuration.
Check actual branch, parent, exact staged paths and flags immediately before
commit; no claim of execution or CI success at this checkpoint. Successful
post-cutoff outcomes will be backfilled at the next interaction.

## PR #49 fix preparation checkpoint - 8 December 2026 - @jnmonsanto

Branch feat/model-training-configuration, HEAD and observed live task ref
59e0133cb0780a111c2bf427bd80fa157aa834fb; PR #49 open against develop at the
same head. Initially only the model-runtime test and three memory records were
modified, index empty, relevant flags H. Test diff is the one-line writable
tmpfs argument; local 17-model test, Ruff and whitespace passed.

Bounded SHA-256 checkpoint before this summary refresh:
- tests/deployment/test_model_runtime.py:
  `8f315fd5fe24caf33f534ae8d149f7ff76a5b3cd749004f6de21802817f3bda3`
- docs/memory/OPEN_FINDINGS.md:
  `d188268b927b0a348d2777e7f88d777923dab0ac8919da6462c11b1f871d7324`
- docs/memory/interactions/INDEX.md:
  `36c6e7f60c6487629f76d33e2c56baf8c1b29985444e9024274e95060998b0f7`

The append-only daily log, now-changing summaries and secrets are excluded from
this bounded hash snapshot. No continuous watcher, remote integration, new
validation or publication is implied.

## Record-only commit/push approval checkpoint - 8 December 2026 - @jnmonsanto

Pre-execution branch feat/model-training-configuration, HEAD/live remote
1d6a3f53866318ce3e42f50c0b9ea6017d9e0560. Exactly five modified memory files,
no staged or untracked work at intake; all relevant index flags H. Read-only
diff review and whitespace checks passed. Only updates to handoff/project/
repository summaries and the interaction log/index are included; no source,
configuration, predictor or credential file is in scope.

Explicit approval covers exact message
`docs(memory): record release publication and PR handoff`, non-force push to
origin/feat/model-training-configuration, and no-deferred-backfill exception
for this operation. The execution/verification result is chat-only by request,
not a pending repository record. Existing release object/hash checkpoint below
is unchanged. The final execution gate must recheck scope, flags and branch;
this snapshot does not claim future success.

## Published release and PR-draft checkpoint - 2026-12-08 - @jnmonsanto

HEAD and published task-branch ref:
`1d6a3f53866318ce3e42f50c0b9ea6017d9e0560`.
Branch `feat/model-training-configuration`; develop live base `658f893`.
Read-only GitHub compare: 3 ahead, 0 behind, 135 files.
Local develop-relative delta: 71,920 insertions, 4,333 deletions.
Checkout was clean at intake; only mandatory memory records changed afterward.
Relevant memory index flags remain H; no flags changed or staging performed.

Release checkpoint comparison uses the committed tree and the existing
mixed-adoption before/after content-hash snapshots. Four release audit/config
Git blob identities read directly from HEAD:
- experiment: `925fbf42b42f889e3a99da46170c93ecf01bcdfc`
- manifest: `d6cd91a6e4277a0c3e0ffd251e69425b0252fc8a`
- selection: `ac2021bad7631f67ad44a3699ed36a98a7f848d6`
- validation: `28a404bd19ca0c0f42856b7092b6eede5841bc39`

No tracked model/source changes since publication; no new model deserialization,
training, full hash inventory, Q4 access, remote write or runtime validation.
This is a bounded Git/file checkpoint, not a continuous filesystem watcher.

## Mixed release candidate - 8 December 2026 - @jnmonsanto

Branchfeat/model-training-configuration,HEAD3f5c29c0d7a320b9791a600ecae0eade2d5731a1,
indexemptyatpreparationcheck. Defaultrelease8files:manifest/experiment/audits/
4selectedblobs;old11filesreconciledwithGitparent,noundocumentedmodeldeletion.
Before/afterreleasehashcheckpointsunderdocs/memory/snapshots.
No application/workflow/dependency/sourcechangesexceptonelegacycompatibility
testfixture;docs/memoryalsochanged. Upstreamread-onlyls-remoteheadmatches3f5c29c;
nopushperformedbeforecutoff. Exact32pathcommit/pushapproved,noforceorPRcreation;
executionresultpending. Finalreleasehashesstableandbranch/HEAD/flagsverified.

## Approved develop merge boundary - 2026-12-08T04:09:27.014021+00:00 - @jnmonsanto

CurrenttaskbranchHEAD e739585,MERGE_HEAD658f893,mergecommitnotyetcreated.
Incoming5filesplusrelatedcurrentdocumentation/mandatorymemoryrecords.
OneCIoverviewconflictresolvedincontent;indexawaitsexplicitstaging.
[Nine-file merge checkpoint](snapshots/2026-12-08-develop-merge.tsv).
48affectedtestspassed,editedcurrentdocswhitespace/conflictmarkercheckspassed.
No stash/reset/rebase/branchswitch/push. Commitpendingcutoff,normalGitverification
andnextinteractionbackfillwillestablishactualmergehash/cleanliness.

## Precommit boundary - 2026-12-08T03:59:22.407751+00:00 - @jnmonsanto

Branchfeat/model-training-configuration,HEAD8458031,noGitHEADmutationyet.
All111approvedmodified/newfiles observedstagedexternallyduringapproval,
633indexflagsH,nostagedcredentials/ignoredartifacts/data/releasebundle.
Nootherunstaged/untrackedfilesbeforemandatoryprecommitrecords.
[Safe code/document checkpoint](snapshots/2026-12-08-commit-preparation.tsv)
excludesmutablememory/secrets/ignoredmodels/data. Snapshot/updatedmemory included
inapprovedmandatoryrecords;aftercutoffonlyapprovedcommit/read-onlyverification.
No push. Commitoutcomeis pending,notclaimedhere.

## Categorical documentation boundary - 2026-12-08T03:51:57.475466+00:00 - @jnmonsanto

Samebranchfeat/model-training-configuration/HEAD8458031,emptyindex,allflagsH.
No source/config/releasefilechangesduringthisdocumentationrequest. Updated
README,temporalguide,oldreportcrosslink andadded8newcategoricalevidencefiles.
[91-path documentation checkpoint](snapshots/2026-12-08-categorical-documentation.tsv).
Comparisonagainst82-pathGPUaftercheckpoint:2coveredtopicfileschanged,80unchanged;
oldreportnotinthatbaselineandnowaddedtocoverage,plus8newevidencefiles.
Binarydata/models,secrets,mutablememory/Gitinternalsexcluded.
Bothold/newfullandselectedbundlesverifiedread-only;ignoredartifactsremainlocal.
No staging/commit/push/VM/MLflow ormodelreplacement.

## GPU-isolation boundary - 2026-12-08T02:24:44.616634+00:00 - @jnmonsanto

Samefeat/model-training-configuration/8458031dfd189669e749bbb1bb8dc88ff35d1853,
emptyindex/alltrackedflagsH. [Before82paths](snapshots/2026-12-08-gpu-isolation-before.tsv)
versus [after82paths](snapshots/2026-12-08-gpu-isolation-after.tsv):
7authorizedpaths changed,75unchanged; noexistinguserwork reverted.
[Git status/index/recentcommits](snapshots/2026-12-08-gpu-isolation-git.txt).
FreshlocalrunPID2140728 verifiedaliveafter2minutes,CPUactive,sampling;
checkpointinitialized/running,no tasks yet. Storedidentity confirms same21
archivebyteidentities andresolvedGPUdevices asinterruptedrun(CatBoostCUDA,
LightGBMOpenCL,ExtraTrees/BalancedRFCPU,1thread). Old1546tasks preserved.
No commit/push/DVCrestore/VM/MLflow/migration. Source/config frozenafterlaunch.

## Fixed categorical boundary - 2026-12-08T01:22:48.503445+00:00 - @jnmonsanto

Branchfeat/model-training-configuration,HEAD8458031dfd189669e749bbb1bb8dc88ff35d1853.
59modifiedtracked/39untrackedfiles,emptyindex,all582trackedflagsH.
No Gitmutation. [Before81paths](snapshots/2026-12-08-fixed-categorical-before.tsv)
compared with [after82paths](snapshots/2026-12-08-fixed-categorical-after.tsv):
8modifiedauthorized source/schema/test/docs,1addedpreset,73unchangedpaths.
Botholdsearchconfigs andallcoveredworkflows unchanged. Existingdirtywork
preserved. [Git boundary](snapshots/2026-12-08-fixed-categorical-git.txt)
retains status/index flags/recentfivecommits; mutablememory follows separately.
No existing model output changed; fourlegacy/completed bundles verified read-only.

## CI architecture boundary - 2026-12-08T00:45:19.854338+00:00 - @jnmonsanto

Branchfeat/model-training-configuration,HEAD8458031dfd189669e749bbb1bb8dc88ff35d1853.
59modifiedtracked/34untrackedfiles,emptyindex,all582trackedflagsH.
No Git mutation. Ten authorized docs differ from this request's
[before checkpoint](snapshots/2026-12-08-ci-architecture-before.tsv);
116covered source/config/workflow/original-summary paths unchanged.
[After](snapshots/2026-12-08-ci-architecture-after.tsv),
[delta](snapshots/2026-12-08-ci-architecture-delta.tsv) and
[read-only Git snapshot](snapshots/2026-12-08-ci-architecture-git.txt)
preserve the boundary and five recent commits; mutable memory follows separately.
Inherited source changes and the already-modified Delivery workflow remain intact.
No new experiment, VM/GitHub/MLflow/DVC operation, commit or push.

## Monitoring documentation boundary - 2026-12-08T00:24:18+00:00 - @jnmonsanto

Branchfeat/model-training-configuration,HEAD8458031dfd189669e749bbb1bb8dc88ff35d1853.
Observed53modifiedtracked/30untrackedfiles,emptyindex;all582trackedflagsH.
Inherited source/modeldevelopment changes preserved. No Gitmutation.
[Before](snapshots/2026-12-08-monitoring-docs-before.tsv)/
[after](snapshots/2026-12-08-monitoring-docs-after.tsv) cover46paths;
[delta](snapshots/2026-12-08-monitoring-docs-delta.tsv) shows sixdocsedited,
40otherpathsunchanged. Providedmonitoringsummary andhistorical4/5 unchanged.
[Gitsnapshot](snapshots/2026-12-08-monitoring-docs-git.txt) includes exact
recentfivecommits,status/relevantflags,recorded beforefinalmutablememoryrefresh.

No source/config/workflow/dataset/model change. No sensitivepaths hashed.
README addresses reflect latestreportedNovember30record,notliveavailability.
OldIPs remain in deploymenttemplates; source/hostdiscrepancy is an openfinding.
No network/VM/teststack/deployment/commit/push performed by this task.

## Documentation-only completion boundary - 2026-12-08T00:08:27+00:00 - @jnmonsanto

Branchfeat/model-training-configuration;HEAD8458031dfd189669e749bbb1bb8dc88ff35d1853.
Observed49modifiedtracked/25untrackedfiles,emptyindex;all582trackedflagsH.
Extensive inherited source/config/test/notebook work preserved. No Git writes.
Newest five commits:8458031 reviewedfrozenbundles,c31cce1 developmerge,
04c8160 memoryoutcome,ae02d2d memory/handoff,a9f498d temporalstudies
(exact observed spelling/messages in Git snapshot).

[Scoped checkpoint](snapshots/2026-12-08-four-model-documentation.tsv):
15documentation/evidencepaths;[delta](snapshots/2026-12-08-four-model-documentation-delta.tsv)
has6modifiedcovered/2newlycoveredexisting/7addedreportfiles.
[Git snapshot](snapshots/2026-12-08-four-model-documentation-git.txt)
was generated after checkpoints existed, before final mutable-memory refresh.
No removals/newsource/configedits;priorboundary non-documentation hashes and
50savedrun-source hashes match. Rawrun JSON hashes match;no modeldeserialization.
Mutable logs/state,sourceweights/data,dependencies/caches,Gitinternals and
secret paths excluded from new contenthash checkpoint.

Documentation records actual2352mixed-devicefits/60evaluations/82m20.68s,
12reusedtasks,unchanged~12%severeprecision,selectedseed-v-mean distinctions,
optionalDVC/defaultsemantics andoriginaldataprovenance. No restore,
retraining,VMtransfer/MLflow,commit/push/branchswitch/reset/stash.
Earlier launch-only snapshots below are historical.

## User-run study preparation - 2026-12-07T22:13:04+00:00 - @jnmonsanto

Same featurebranch/HEAD8458031; empty index, inherited work/flags preserved.
Only existing temporal preset OpenCL preference and current guide modified
outside mandatory memory. [Two-path checkpoint](snapshots/2026-12-07-four-model-launch.tsv)
supersedes those earlier hashes, no application additions/removals.
Original22datafiles retained,21ZIPs checksum-verified against originalmanifest;
no DVC operations/backup/restore. Tiny synthetic GPU capability and native
CatBoost weighted CPU-inference roundtrip passed. No saved model or real-flight
training. Both proposed run output/log still absent. No commit/push.

## DVC/GPU-first boundary - 2026-12-07T22:03:00+00:00 - @jnmonsanto

Same feature branch/HEAD8458031, empty index.48modifiedtracked/12untracked
before new19path [checkpoint](snapshots/2026-12-07-dvc-default-gpu-first.tsv);
snapshot addition makes13untracked. No relevant special index flags.
This request updates19existing source/config/test/notebook/guide paths, no
application additions/removals; earlier untracked adapter/tests/config remain
untracked and preserved. Prior11DVC/31generic/6temporal snapshots are historical;
this snapshot supersedes only covered paths. Memory records excluded from
their own hashes; secret-bearing paths remain excluded/metadata-only.
No new Git commit, remote mutation, dependency installation or dataset restore.
Checkpoint monitoring, not a continuous watcher.

## Successful DVC download-test boundary - 2026-12-07T21:40:09+00:00 - @jnmonsanto

Same feature branch/HEAD8458031, empty index,43modified tracked/12untracked
paths. Authentication continuation changed memory records and current DVC
evidence only, no source/config. Isolated empty-cache development pull fetched
23DVC objects and added22output files; strict21archive/directory verification
passed,587765209bytes,total146.70seconds. Temporary files removed; original
pointer and22development files SHA256-identical before/after. No Q4, original
restore, training, upload, commit or push. Earlier blocked boundary below is
historical, superseded by this verified download after requester host acceptance.

## DVC authentication-test boundary - 2026-12-07T21:35:15+00:00 - @jnmonsanto

Live branch feat/model-training-configuration, HEAD8458031, empty index;
43modified tracked paths and12untracked paths before this memory refresh.
No nondefault tracked index flags. No source/configuration edits in the
authentication continuation. Approved external project private-key mode
changed0664to0600; no key contents read/copied/hashed. Existing pointer and
all22development files SHA256-compared unchanged across isolated attempts.
Temporary caches/configurations/downloads cleaned automatically. No successful
remote download, original restore, study, upload, commit or push.
Host trust requires requester action; no insecure host-check override applied.

## DVC local-input boundary — 2026-12-07T18:22:58+00:00 — @jnmonsanto

Same featurebranch/HEAD8458031; prior work/index flags preserved, staged list
empty. Task adds [input/lineage helper](../../laia_flights/data/dvc_inputs.py)
and [regressions](../../tests/training/test_dvc_inputs.py); modifies four
existing source modules, optional DVC requirements and four docs. No new
workflow/source deployment layout: helper lives in the already-copied data
package, optional YAML import stays outside CI/serving validation.
[Eleven-file checkpoint](snapshots/2026-12-07-dvc-local-inputs.tsv).
Compared prior6temporal/8DVC/31generic paths; only expected task deltas.
73passed/1skipped,Ruff/mypy69/140links,all7actuallegacybundles verified.
Read-only local dataset admission rejected pointer mismatch; no real data
restoration or experiment happened. Preserve that finding before any run.

## Four-model temporal boundary — 2026-12-07T18:06:50+00:00 — @jnmonsanto

Branch/HEAD unchanged; task changes one config,one dependent test and four
existing docs, plus mandatory records. No new code module, artifact, dataset
or dependency. [Six-path checkpoint](snapshots/2026-12-07-temporal-four-models.tsv)
supersedes prior hashes only for its paths. Prior generic31paths/DVC8paths
checked with only expected task deltas. Original temporal manifest experiment
matches HEAD's three-family JSON; full bundle verifies against that saved
config without deserializing predictors. Root temporal JSON is now fourmodelv2;
do not verify/resume old evidence against the new configuration.
Actual dry-run2364fits/636runs/60validation/20members/4candidates.
32focusedtests/Ruff/schema/127links/whitespace passed. No real run timing,
model-quality claim or hosted/VM commissioning evidence added.

## DVC documentation boundary — 2026-12-07T17:54:51+00:00 — @jnmonsanto

HEAD8458031 and feature branch unchanged; empty index, inherited dirty work
and index flags preserved. Documentation-only task modifies README plus seven
existing DVC/Delivery/usage/monitoring guides; no topic-file additions/removals.
[Eight-file hash/size checkpoint](snapshots/2026-12-07-dvc-documentation.tsv)
supersedes the prior README hash only; corrected parsing verified all31
generic checkpoint files and found no other delta. No data/model/dependency/
credential reads or hashes; no Git history/remote mutation, VM or DVC action.
207local links and doc whitespace checked; no application tests rerun for prose.
Interaction logging has an explicit misplaced-entry correction in the daily
log/index; older entries and available evidence are retained.

## Generic protocols boundary — 2026-12-07T17:38:55+00:00 — @jnmonsanto

Branch `feat/model-training-configuration`, HEAD8458031 unchanged, no staging
or index flags changed. Source/test/doc modifications plus six new task files
and inherited mandatory memory records are uncommitted. No artifacts edited.
[Task-file hashes](snapshots/2026-12-07-generic-protocols.tsv) cover31 changed
nonmemory paths; v1 catalog hash separately recorded. Seven inherited memory
records are preserved and refreshed. Monitoring excludes credentials, raw data,
model weights, dependencies, caches, Git internals and mutable memory files.
No continuous watcher, remote mutation or post-implementation deployment.
Validation546passed/23skipped; nine root plans and seven historical bundles
verified; Ruff/mypy67/compileall pass. Current PR is not updated with this work.

## PR43 live boundary — 7 December 2026 — @jnmonsanto

Sourcebranchfeat/model-training-configuration,HEAD8458031 and live sameorigin
ref; develop53e966b.208changed branchpaths; existing DVC develop alreadymerged.
PR43OPEN/non-draft/bodyverified13,492characters/baseandheadexact.
Hostedtest/finalist-contract IN_PROGRESS; mergeStateUNSTABLE/no reviewdecision.
No merge, extra commit/push or source edit. New local changes are solely
mandatory commit-result backfill/PR memory records; prior source/label hash
checkpoints remain the reference, not a new whole-tree monitoring claim.
Finalcheckpoint16:22:15.197933:source/doc hashes match prior source/label
snapshots,HEAD8458031,7memorydirty/indexempty/no untracked/flags preserved.
LatestPRread:finalist-contractSUCCESS/testIN_PROGRESS/no reviewdecision.

Commit preparation:19pending safe files (16tracked modifications/3untracked),
HEADc31cce1 and liveorigin featurebranch matching; empty index/flags preserved.
Exact files/message/destination recorded in dailylog155610entry; awaiting
explicit approval. Scope includes prior2checkpoints, not new model artifacts.
Approval now confirmed for one commit AND push, without coauthor trailer;
same19paths and feature destination. Execution outcome pending.
Precutoff15:59:11.704847verification confirms exact19paths, empty index,
no special flags/unrelated files and unchanged reviewed source/doc hashes.
Logging cutoff now recorded; successful post-cutoff outcome deferred for
next-interaction backfill rather than another repository write/commit.

## Delivery label-only follow-up — 2026-12-07T15:52:38+00:00 — @jnmonsanto

Requested label changed to `Test frozen finalists in container`; two dependent
test expectations updated. Both targeted tests passed; whitespace passed.
HEADc31cce1/index empty/previous dirty work preserved. No behavior or release
change. Targeted checkpoint hashes, superseding prior hashes only for these
three files (not full-tree monitoring):

- `.github/workflows/2_delivery.yml`:868bd1f579e9f3b4b99605fc044382f9237f38821a5e28fc392548e06376e096
- `tests/deployment/test_workflow_policies.py`:197bfc36ba67c6a5d65aa3f12d420888f2797841d86f06ab7e43bcdcdbc3cf43
- `tests/tracking/test_mlflow_pipeline.py`:29b8eb3a55d4513ecc1d3fefd0125f279816df56e7789df8963658fe533596c2

## Generic Delivery implementation checkpoint — 7 December 2026 — José Nuno Monsanto

Live branchfeat/model-training-configuration,HEADc31cce1; nothing staged and
relevant index flags allH. Current task changes2workflows/new preparation CLI/
3existing tests and directly dependent docs; inherited memory retained.
[Targeted hash/delta coverage](snapshots/2026-12-07-generic-delivery-154909-files.tsv)
and [Git/recent-commit boundary](snapshots/2026-12-07-generic-delivery-154909-git.txt)
cover28files, not a whole-tree inventory or continuous watcher. Delta from
the earlier report includes prior merge/history; no source authorship inferred
from mtime. Final record/snapshot writes follow sampling.
Regression273passed/1skipped; extended temporal preparation integration,
Ruff/mypy67 and legacy plus6full/thin actual contracts passed. Existing release
bundle remains unchanged; no commit/push/adoption/VM/MLflow operation.

## Uncommitted develop merge — 7 December 2026 — José Nuno Monsanto

Current task branchHEAD04c8160a788130bca6fbfb814722173f17f336ee;
MERGE_HEAD53e966b304935c7f8201dba954a6b75032209adc after approvedfetch/merge.
No conflict entries or special flags;19incoming paths initially staged.
Incoming changes are DVC config/pointers,Delivery Q4 acquisition/data-version
tags and monitoring daily exports/tests/docs. No incoming docs/memory records
to reconcile; both contributor commit histories retained.
41targetedtests,Ruff/mypy66and actual thin-bundle verification passed.
Whitespace check flags only upstream DVC generated CRLF ignore files, retained
unchanged. Memory logging now additionally modified; final24-path proposal
includes19incoming paths plus five mandatory memory records. Merge uncommitted;
no push or remote infrastructure writes.

## Pull-divergence inspection — 7 December 2026 — José Nuno Monsanto

Read-only status15:16:36Z: feat/model-training-configuration at
ae02d2d866a3f836e88642651f87bc3a83594b12, upstreamorigin/feat/model-training-configuration,
clean before mandatory logs; no special index flags. Approveda9f498dcommit
exists, no assistant push. User committed13excluded files afterward.
Cachedorigin/develop at53e966bhas six commits absent fromHEAD;HEADhas three
absent fromorigin/develop. User pull fetched then stopped without merge:
reconciliation policy missing. No assistant fetch/merge/rebase/config write.
Current memory updates intentionally dirty; snapshot here is observational,
not a clean-state promise after logging or a live remote verification.

## Model-study commit preparation boundary — 7 December — José Nuno Monsanto

Precutoff live verification15:03:40Z: task branchfeat/model-training-configuration,
HEAD1f698fa3d81104e873f05bff70f0c7fc65ffc73a,29tracked changes/166untracked,
nothing staged and no special flags observed. Exact182-file proposal reviewed
and approved; non-transcript diff-check passed. Existing transcript whitespace
preserved. Thirteenexcluded untracked paths remain; no clean-checkout promise.
Approved [exact path list](snapshots/2026-12-07-model-study-commit-scope.txt)
is the scoped file inventory; no full content-hash snapshot newly claimed.
Local commit pending; no push. Successful cutoff results deferred to next turn.

Latest explanation-only boundary:
[targeted files](snapshots/2026-12-07-window-explanation-025349-files.tsv),
[delta](snapshots/2026-12-07-window-explanation-025349-delta.tsv),
[Git/recent commits](snapshots/2026-12-07-window-explanation-025349-git.txt).
Four consulted source files/completed report unchanged; scope changes only
daily log/index. Seven-file targeted coverage, not a full-tree checkpoint.
Memory overview/inventory and final bounded log append follow sampling.

## Completed-study report boundary — 7 December 2026 — José Nuno Monsanto

Added the requested detailed protocol/report; documentation and memory only.
[Files](snapshots/2026-12-07-temporal-large-report-024700-files.tsv),
[delta](snapshots/2026-12-07-temporal-large-report-024700-delta.tsv) and
[Git snapshot](snapshots/2026-12-07-temporal-large-report-024700-git.txt):
331 covered files, one added report/six modified documentation-memory paths,
no removed files versus the prior repair checkpoint. Source/config/artifact
changes are absent from this boundary delta. Same task branch/HEAD, no staging;
final memory/log writes follow sampling. Run report hashes remained unchanged.

## Temporal-large saved-result repair — 7 December 2026 — José Nuno Monsanto

Live task branch and HEAD unchanged:
`feat/model-training-configuration`, `1f698fa3d81104e873f05bff70f0c7fc65ffc73a`.
No staged changes or special index flags; extensive existing dirty work retained.
The authorized canonical-mean fix and aggregate-only postprocessing now pass
49 targeted tests, Ruff, mypy66 and both actual full/selected-only contracts.
All 45 predictor hashes/per-seed results and original checkpoint/state preserved.
All 66 historical staged/compact files unchanged. No retraining or remote writes.

Work-boundary [file snapshot](snapshots/2026-12-07-temporal-large-repair-024000-files.tsv),
[delta](snapshots/2026-12-07-temporal-large-repair-024000-delta.tsv) and
[Git/recent-commit snapshot](snapshots/2026-12-07-temporal-large-repair-024000-git.txt)
cover 330 tracked/nonignored files, ten actual content changes since the
implementation checkpoint, no additions/removals in that coverage. Secret/
environment files are metadata-only and unchanged; snapshots/runtime/data/
dependencies are excluded. Final summary/log writes follow the snapshot.
This is checkpoint monitoring, not continuous observation or a new deployment.

## Temporal-large implementation complete — 7 December 2026 — José Nuno Monsanto

Live branch remains `feat/model-training-configuration`, HEAD
`1f698fa3d81104e873f05bff70f0c7fc65ffc73a`. Existing dirty work and flags were
preserved; nothing staged, committed, pushed, transferred or published.
New opt-in temporal-large config/source/tests and additive README/guides are
verified:920passed/22skipped, Ruff, mypy66files,10config admission checks,
exact2061fit dry-run, historical release and both completed full/thin contracts.
All66files in staged/compact completed runs match the preservation checkpoint.
No real-flight experiment or new quality claim.

See [final manifest](snapshots/2026-12-07-temporal-large-final-010224-files.tsv),
[delta](snapshots/2026-12-07-temporal-large-final-010224-delta.tsv),
[Git snapshot](snapshots/2026-12-07-temporal-large-final-010224-git.txt) and
[attributed worklog](interactions/2026-12-07.md). Snapshots exclude their own
folder, Git internals, ignored runtime/data/dependencies and secret contents;
the stable sampling boundary precedes the final log append. This is checkpoint
monitoring, not a watcher.

## Model-study fit/time estimate — 2026-12-07T00:04:36+00:00 — José Nuno Monsanto

Planning-only estimate based on the completed compact run's report and search
guide: 975 classifier fits (960 screen/grid plus 15 final refits), 646.03 seconds
of timed search calls and 27m46s journal elapsed. Proposed next study arithmetic
is approximately 879 core fits with each model family’s current imbalance policy
fixed, or 2,031 if all three policies are rescreened; optional learning-curve
work adds 30 fits. Runtime ranges are estimates, not measured results. No
experiment, implementation, test, remote operation, VM transfer or publication
was started.

Live local Git state: branch `feat/model-training-configuration`, HEAD
`1f698fa3d81104e873f05bff70f0c7fc65ffc73a`, 29 modified tracked paths, 141
untracked paths, no staged changes and no nonstandard index flags. Existing work
preserved. See [interaction record](interactions/2026-12-06.md),
[checkpoint manifest](snapshots/2026-12-07-fit-runtime-estimate-000436-files.tsv),
[delta](snapshots/2026-12-07-fit-runtime-estimate-000436-delta.tsv) and
[Git snapshot](snapshots/2026-12-07-fit-runtime-estimate-000436-git.txt).

## Late interaction-log append recheck — 2026-12-06T23:37:22+00:00 — José Nuno Monsanto

A later-read tail contained a concurrently appended 23:30Z read-only project
analysis entry that was absent from the earlier log-tail read. Git still showed
branch `feat/model-training-configuration` at `1f698fa3d81104e873f05bff70f0c7fc65ffc73a`,
29 modified tracked paths, 129 untracked paths, no staged changes and no
nonstandard index flags. The append-only log was preserved; an index reconciliation
and chronological correction were added rather than moving or deleting existing
text. See the [interaction log](interactions/2026-12-06.md), [updated index](interactions/INDEX.md),
and [latest checkpoint](snapshots/2026-12-06-copilot-handoff-233722-git.txt).

## Live Copilot handoff checkpoint — 2026-12-06T23:29:10+00:00 — José Nuno Monsanto

Read-only local observation: branch `feat/model-training-configuration`, HEAD
`1f698fa3d81104e873f05bff70f0c7fc65ffc73a`, latest commit
`docs(memory): record December repository review`. At the check there were 29
modified tracked paths and 123 untracked paths, no staged changes, and no
nonstandard skip-worktree/assume-unchanged flags. The staged and compact full-run
artifact directories both exist; each had 27 regular files at depth two. No model
or data contents were opened or deserialized. No source/config changes, tests,
experiments, Git remote operations, VM transfer or MLflow publication occurred
during this interaction. The additional memory-only checkpoint files are recorded
in the [current Git snapshot](snapshots/2026-12-06-copilot-handoff-233208-git.txt);
the file/hash manifest and delta are in the same folder.

## Copilot reconciliation — 2026-12-06 — José Nuno Monsanto

Verified local branch `feat/model-training-configuration` at
`1f698fa3d81104e873f05bff70f0c7fc65ffc73a`, the approved local commit
`docs(memory): record December repository review` (13 memory files, no trailer).
Copilot's December 6 record documents an origin fetch, local main fast-forward to
`b341b4c`, and task branch creation from `origin/develop` `2993b54`.
The checkout was clean at this exchange's intake. This sync adds uncommitted
memory updates. Nothing staged; no special index flags. No new fetch, commit,
push, source changes, tests or deployment checks during this sync.

Next requested work in Copilot's record: first configure selected training
models, then develop a probability/mean-based feature step by step. Neither is
implemented by the recorded December work; model choices and feature design
remain to be specified. Existing flight implementation remains as previously read.
Prior cutoff outcome is now Git-verified; Copilot's exact post-cutoff final reply
and original verification output are unavailable, explicitly recorded as a gap.
Local refs are saved observations, not live remote/publication evidence.
See [daily reconciliation](interactions/2026-12-06.md),
[file checkpoint](snapshots/2026-12-06-copilot-sync-files.tsv),
[delta](snapshots/2026-12-06-copilot-sync-delta.tsv) and
[Git checkpoint](snapshots/2026-12-06-copilot-sync-git.txt).

## Sync checkpoint — 2026-12-06T13:51:18+00:00 — jnmonsanto

Fetched `origin`; local `main` fast-forwarded from `223b1a7` to `b341b4c`.
Current local branch `feat/model-training-configuration` starts at
`origin/develop` `2993b54` with zero ahead/behind commits. No path differences
between either fetched tree and the original HEAD; prior modified and untracked
memory work remains present, and nothing was staged. The December 6 interaction
record and this checkpoint add memory changes. No full filesystem/hash snapshot
was created at this checkpoint; the Git tree comparison does not establish
untracked or filesystem content changes. Credential contents were not read.

## Leaderboard follow-up checkpoint — 2026-11-24T23:41:52+00:00 — brunodu

Observed after `git fetch` (2026-11-24 ~23:25): `origin/develop` and `origin/main`
at `039746ac87a146383104c94ab62688ee12408206`. Local branch
`fix/leaderboard-review-followups` (no upstream yet): `3a3bdd1` (fixes, parent
`9d4096d`) and merge `f321264` (parents `3a3bdd1`, `039746a`). No skip-worktree or
assume-unchanged flags; `docs/vm/vm-pws.txt`, `laia_flights/features/`,
`laia_flights/models/` and `configs/` untouched by this branch. Scope hashes for the
11 non-memory paths:
[2026-11-24-leaderboard-followups-files.tsv](snapshots/2026-11-24-leaderboard-followups-files.tsv).
Checkpoint only, not a continuous watcher.

## Leaderboard commit-preparation checkpoint — 2026-11-24T20:40:09+00:00 — brunodu

Observed branch `feat/leaderboard-contract` (no upstream); HEAD and the local
`origin/develop` ref are `9088ba196a7701e862f4eac747a1734479a547c9` (remote refs
last fetched 2026-11-24 ~17:33; not refetched). 32 modified tracked paths, nothing
staged, no untracked files, no skip-worktree/assume-unchanged flags;
`docs/vm/vm-pws.txt` unchanged. Recent develop history: `9088ba1` merge of PR #35,
`e94f09f` promotion comparison (Miguel Santos), `32b6788` merge of PR #33. Scope
hashes for 31 non-memory paths:
[2026-11-24-leaderboard-commit-prep-files.tsv](snapshots/2026-11-24-leaderboard-commit-prep-files.tsv).
Delta versus `9088ba1`: modifications only, no additions or removals; this is a
checkpoint, not a continuous watcher.

## Commit-preparation checkpoint — 2026-11-09T01:46:00+00:00 — jnmonsanto

Observed branch `docs/intermediate-delivery-report`; HEAD and the remote-tracking
`origin/develop` ref are `760b4a3f603b388f560fcd5fc72070bf64a7f0ec`
(`git fetch --dry-run` reported no incoming refs; no fetch executed). 55 modified
tracked paths and 25 untracked paths, zero staged, no lowercase index flags. Drift
against the 01:20 and 01:36 snapshots: 216 covered files and all 5 report files
unchanged; only active memory files differ. New scope snapshot
[commit-prep](snapshots/2026-11-09-commit-prep-files.tsv) lists 63 non-memory paths.
Bounded checkpoint monitoring, not a continuous watcher. The credential file was
not intentionally read; an in-process hash computation is disclosed in the daily log.

## Baseline selector checkpoint — 2026-11-08T23:19:16+00:00 — jnmonsanto

Observed branch `docs/intermediate-delivery-report`, dirty tracked and untracked
work preserved, no staged entries in short status. Since the previous checkpoint,
added nested preserved policy artifact; baseline/schema/workflow/test/docs
modified in place. Exact source and copied policy hashes match:
`ccece420f76860c0faff71397ad3776c4e00974d9068fce1c59f889c9b2ded59`.
This is bounded checkpoint monitoring, not a continuous watcher or fresh
all-file hash scan. No commit/push/fetch/VM operation. Scope and validation
recorded in the daily interaction log.

## Feature-selection implementation final local checkpoint — 2026-11-08T22:47:05+00:00 — jnmonsanto

Observed branch `docs/intermediate-delivery-report`, HEAD
`760b4a3f603b388f560fcd5fc72070bf64a7f0ec`; local `develop` and
`origin/develop` refs were also at that commit in the current Git view. The
worktree has 41 modified/deleted tracked paths and 14 untracked paths, zero
staged paths, and no lowercase skip-worktree/assume-unchanged flags in the
tracked-index scan. This includes the 30 tracked modifications and five
untracked snapshots already present at 21:54 intake; preserve all unrelated
existing dirty work. Task-owned `tests/.pytest-work` and
`tests/.pytest-work-final` were removed after tests. The feature-selection
snapshot is [here](snapshots/2026-11-08-feature-selection-final-files.tsv).
No fetch, merge, commit, push, VM operation, or GitHub mutation was performed.

## Same-name branch publication proposal — 2026-11-08 — jnmonsanto

Live HEAD `e26d696702385860189c4d8f4c11b61b34d142ff`, branch
`codex/mlflow-actions`; origin fetch/push URL `git@github.com:LAIA-Project/LAIA.git`.
Only PROJECT_STATE.md and the November 8 interaction log were dirty at intake;
index empty, both tracked paths had normal `H` flags. Follow-up memory
reconciliation also updates this overview, interaction index and handoff.
No source/configuration changes or tests required for this documentation-only
proposal. Remote current tip not yet queried; no fetch/merge/force-push planned.
Proposed destination: `origin/codex/mlflow-actions`; commit/push pending approval.

## All-changes replacement checkpoint — 2026-11-08 — jnmonsanto

Observed old local commit3c48d7ea5dec318555935a224616ecfe2b0433b7, parent
0eff0c4a3a2c77a43557dd4942befc82ea1a7b85; codex/mlflow-actions, no push.
Pre-replacement index empty, normal flags.20previously excluded records plus
new daily backfill pending. User approved all318reviewed changed paths with
current memory updates, same exact message. Replacement intentionally includes
older independent records that previous scope preserved uncommitted. Source/
config/workflow unchanged since716passed21skipped test run.
Replacement outcome/cleanliness pending; post-cutoff result backfilled next turn.

## Commit preparation — 2026-11-08 — jnmonsanto

Actual branch codex/mlflow-actions, HEAD/local origin/develop
0eff0c4a3a2c77a43557dd4942befc82ea1a7b85, local divergence0/0, no fetch.
Index empty, normal flags. Read-only agent and main review318dirty individual
paths (32modified78deleted208untracked);298proposed inclusion/20excluded older
sync checkpoints/records, preserved locally. No credentials/models inspected
for execution. Safe VM-users guide is byte-identical renamed setup instructions.
Exact message/scope in session artifacts for approval; no commit/push yet.
The older Stage7 proposal is historical and does not govern this proposal.
Final pre-cutoff verification: exact318live status/path coverage,298include/
20exclude, empty index, expected branch/HEAD and all tracked flags normal.
Approved revised message SHA256:
2252d8e7044b9e0ffff889a9f82576128ca5e5222ad69add8d053bc9dd1d5055.
Approved scope TSV SHA256:
736617861c71fc98865883111bd8bc1468e4817d919a61f0250cb6cf59e004b8.
The message omits Copilot coauthor at explicit user request. Commit pending;
successful post-cutoff outcome/verification/chat reply deferred to next interaction.

## Q4 selection checkpoint — 2026-11-08 — jnmonsanto

Live branch codex/mlflow-actions,32modified78deleted132untracked status entries,
zero staged paths; existing work preserved. New Q4 source/test reside under
already untracked contextual directories. Runtime/workflow/schema/config/doc
hashes recorded in daily interaction log. No fetch/commit/push or VM check.
This is checkpoint monitoring, not a background watcher. Baseline fullQ4
admission60010fits and118targeted tests verified locally, not real-data training.

## Notebook rename checkpoint — 2026-11-08 — jnmonsanto

Current path: [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Original tracked path deleted/new path untracked pending an authorized commit;
only notebook self-hash path and consumers changed, no real data execution.
Earlier hash snapshots refer to the original name and are not rewritten.

## Stage7 local checkpoint — 2026-11-08 — jnmonsanto

Observed HEAD/local origin/develop0eff0c4a3a2c77a43557dd4942befc82ea1a7b85,
branch codex/mlflow-actions,local divergence0/0,no Stage7 fetch. Latest local
history:0eff0c4 merge #24,878e04e rollout mount-order test,11853e7 monitoring.
No new commits inferred. Origin SSH LAIA-Project/LAIA; no live checks/protection/
VM/GitHub state asserted.37 modified49 deleted tracked/168 untracked after new
Stage7 docs and inventory headers; zero staged,no special index flags.
New4 documentation/checkpoint files, no application/config/workflow change.
Scoped checkpoint compares known Stage6 paths plus new plan/proposal identities;
proposal TSV independently enumerates exact dirty-path inclusion/exclusion.
Credentials/model/cache/environment/mutable interaction contents excluded from
content checkpoint. Other pre-existing dirty work and flags preserved; no watcher.

## Stage6 final local checkpoint — 2026-11-08T01:20:12+00:00 — jnmonsanto

Branch codex/mlflow-actions, HEAD0eff0c4a3a2c77a43557dd4942befc82ea1a7b85 unchanged;
86 dirty tracked/164 untracked/zero staged/no non-H index flags. No commit/fetch/
push; five prior local commits unchanged. Notebook and root runtime feature JSON
hashes match Stage5. Stage6 adds configurable Delivery/config/training image/
tests/guide, updates3 workflows/runtime Dockerfile/exact config release identity.
[Scoped142-file checkpoint](snapshots/2026-11-08-stage6-delivery.tsv), generated
01:20:34Z:120 unchanged,13 changed,9 outside prior scoped coverage. Credential/
model/environment/cache/mutable memory excluded. No source deletions by Stage6.
Full software688/21 opt-in skipped; actual serving14/training1/localhost MLflow2
passed separately. Final static/schema/workflow/whitespace/dry-run26 checks passed.
Owned local test images removed. No VM/live GitHub/publication claim.

## Stage 5 local checkpoint — 2026-11-08T00:53:26+00:00 — jnmonsanto

Branch codex/mlflow-actions, HEAD0eff0c4a3a2c77a43557dd4942befc82ea1a7b85 unchanged.
Before final memory/checkpoint writes85 dirty tracked/155 untracked/zero staged;
no non-H flags observed. No commit/fetch/push; prior five local commits unchanged.
Notebook SHA-2567fcfbdac2b2b570fbd5b70901ec73d7e569c232dc8db9e243f56630fdd787fc7.
Runtime feature JSON not edited in this stage; observed SHA-256
8945d48ea885a7dd96d2211ee5bd60db3754ebd1a1b5f73ffd5576a22bd09579.
At00:56:17Z final full suite663/6 skipped, lint/type49 and925-fit dry-run passed.
Two actual localhost MLflow tests passed separately. No live deployment/GitHub
claim. [Scoped comparison](snapshots/2026-11-08-stage5-features.tsv) excludes
credentials/model contents, caches/environments and circular memory identities.

Final Stage5 checkpoint observed00:57:53+00:00:85 dirty tracked/156 untracked/
zero staged. Last five local commits unchanged.134 scoped files hashed:111 match
Stage4,19 changed,4 absent from prior scoped coverage. Four temporary exports
removed metadata-only; no credentials/models hashed. No new source edits after
final663-test acceptance; final additions are documentation/memory/checkpoint.

## Stage 4 local checkpoint — 2026-11-08T00:34:06+00:00 — jnmonsanto

Branch `codex/mlflow-actions`, HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85` unchanged. Before final memory writes:
84 dirty tracked, 153 untracked, zero staged; no non-H index flags observed.
No commits/fetches/pushes; last five local commits unchanged from Stage 3.
Source path additions/deletions are the contextual moves and five approved Iris
retirements, not staged Git renames. Existing dirty work retained.
[Scoped checkpoint](snapshots/2026-11-08-stage4-contextual.tsv) provides current
source/config/packaging hashes, available Stage 3 comparisons and old/new map.
Historical Iris model excluded from content inspection; credential path excluded.
Full suite640/6 skipped, two actual localhost MLflow integrations, static checks
and workflow validators passed. No deployment/live GitHub inference.

## Stage 3 local checkpoint — 2026-11-08T00:15:11+00:00 — jnmonsanto

Branch `codex/mlflow-actions`, local HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; no new commit/fetch/push.
Before final memory/checkpoint writes: 27 dirty tracked, 83 untracked, zero staged.
Existing changes retained. No non-H index flags observed. Last five actual local
commits unchanged; see [scoped snapshot](snapshots/2026-11-08-stage3-training.tsv).
Scope is Stage 3 library/CLI/config/tests/docs plus unchanged notebook identity,
not a filesystem-wide or continuous watcher. Credentials and serialized-model
contents excluded. No live GitHub/deployment inference from local Git state.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Observed: 2026-10-20T17:02:48+01:00 (Europe/Lisbon). Requester: José Nuno Monsanto. Local observation only; refresh before changes.

- Root at bootstrap: `/mnt/Data/LAIA/Project`; shared documentation uses repository-relative paths.
- Remote: `git@github.com:LAIA-Project/LAIA.git` (fetch and push).
- Branch: `develop`, upstream `origin/develop`.
- HEAD: `44298747208d3d86162b9aa881b4dce57d0519a7`.
- No fetch/pull, commit, push or remote write during this setup. Remote-tracking refs reflect the earlier clone. No live PR/deployment/settings state inferred.
- Git configured name observed as José Carvalho; user confirmed identifying name José Nuno Monsanto. Configured email intentionally omitted.

## Status

```text
## develop...origin/develop
?? AGENTS.md
?? docs/
```

No staged/unstaged changes to tracked files. Existing docs were already untracked before setup. Root AGENTS and memory additions remain untracked, unstaged and uncommitted.

## Index flags preserved

```text
H .github/workflows/1_ci.yml
H .github/workflows/2_delivery.yml
H .github/workflows/3_staging.yml
H .github/workflows/4_deployment.yml
H Dockerfile
H app.py
H model_data/model.pkl
H requirements.txt
H test_api.py
H train.py
```

All ten entries show H; no skip-worktree or assume-unchanged entries observed. No index flags changed. These are existing files, not newly authored by this setup.

## Recent local commits (existing history)

```text
44298747208d3d86162b9aa881b4dce57d0519a7 | 2026-10-20T13:22:32+01:00 | Miguel Santos | Created CI/CD yml in .github/workflows
887732743c1d148738f9e07ef2a049f3a38479fb | 2026-10-20T10:59:02+01:00 | Miguel Santos | Revert scaffolding commits to match main
c6fd46e1161bece591b62e834af60a421e3ae01d | 2026-10-19T22:24:53+01:00 | Miguel Santos | Added the rest of the scaffolding
34895dc8878a9efdd109b705bf86ca912abb3476 | 2026-10-19T22:20:36+01:00 | Miguel Santos | Created scaffolding for CI/CD workflows and project structure
795a1cb0cb454125ca403eef13f5e31a446af5d0 | 2026-10-13T22:21:42+01:00 | Miguel Santos | Refactor code structure for improved readability and maintainability
07360355022d46fa2b0f6676b0f57abd6f0b07cc | 2026-10-13T21:37:06+01:00 | Miguel Santos | fixed build stage
cf2d40839caaacb1e7034062876ba11109f618ec | 2026-10-13T21:31:11+01:00 | Miguel Santos | initial commit
```

Seven commits were returned. These predate setup; do not attribute them to this assistant or claim they were newly committed/pushed. Dates above are recorded Git author dates, not chat times or verified remote merge times.

## File monitoring baseline and coverage

`docs/memory/snapshots/2026-10-20-initial-files.tsv` enumerates the 24 original files (10 tracked implementation/workflow/model, 14 existing docs). Hashes were sampled during setup after reads; original paths were identified before authoring, and authoring operations only added new files. This is not a claim to have recovered pre-chat hashes. Final verification compares against this baseline and confirms no subsequent original-file modifications; Git verifies tracked source against HEAD.

`docs/memory/snapshots/2026-10-20-setup-files.tsv` records original files and newly created static instruction/memory files after authoring. Snapshots and interaction logs are excluded from their own circular hash coverage. They are separately checked for existence/readability and required transcript sections. Credential note receives size/path only, no secret hash/value. `.git` internals excluded; status/log/index are covered above. No dependency/cache directories exist in this checkout's baseline. Empty contexts `docs/dvc` and `docs/model-development` are explicitly inventoried.

Checkpoint monitoring only: no persistent watcher, automation or exhaustive intervening edit history. At future work boundaries compare manifests, record path/hash changes and refresh inventory/history. Do not overwrite these dated initial snapshots to conceal changes; create a new timestamped snapshot and append a change record.

## Final setup checkpoint — 2026-10-20T17:04:31+01:00

After visual-review refinements, `2026-10-20-final-files.tsv` is the latest static-file snapshot. Earlier baselines are retained. All original-file sizes/content hashes rechecked against the initial manifest (secret note size only); tracked diffs remain empty and index flags unchanged. Only new root instructions and docs memory files were authored. See interaction log for final checks and exact final reply.

## README checkpoint — 2026-10-20T17:16:44+01:00

Requester: José Nuno Monsanto. Added root README.md; updated new AGENTS.md, inventory, project state and interaction index/log for README/team policy. No existing tracked implementation changed. HEAD remains 44298747208d3d86162b9aa881b4dce57d0519a7, branch develop, all ten H flags preserved, no staged work, fetch/pull, commit, push, PR, merge or deployment. No branch switch performed. Before any requested commit, create the appropriate task branch from develop while preserving this work. New baseline: `snapshots/2026-10-20-readme-files.tsv`; excludes recursive snapshots/interactions and secret contents, as before.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
```

## Session checkpoint — 2026-10-20T17:19:22+01:00

Requester: José Nuno Monsanto. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`; local observation, no fetch. Tracked/staged diffs empty; ten H flags preserved. Static comparison before memory refresh: []. Credential contents excluded; size checked only. Empty directories: ['.agents', '.aws', '.codex', 'docs/dvc', 'docs/model-development']. New static manifest: `snapshots/2026-10-20-session-171922-files.tsv` (generated after this overview/index/log update; snapshot and interaction subtrees excluded). No implementation or external writes.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
origin	git@github.com:LAIA-Project/LAIA.git (fetch)
origin	git@github.com:LAIA-Project/LAIA.git (push)
H .github/workflows/1_ci.yml
H .github/workflows/2_delivery.yml
H .github/workflows/3_staging.yml
H .github/workflows/4_deployment.yml
H Dockerfile
H app.py
H model_data/model.pkl
H requirements.txt
H test_api.py
H train.py
44298747208d3d86162b9aa881b4dce57d0519a7 | 2026-10-20T13:22:32+01:00 | Miguel Santos | Created CI/CD yml in .github/workflows
887732743c1d148738f9e07ef2a049f3a38479fb | 2026-10-20T10:59:02+01:00 | Miguel Santos | Revert scaffolding commits to match main
c6fd46e1161bece591b62e834af60a421e3ae01d | 2026-10-19T22:24:53+01:00 | Miguel Santos | Added the rest of the scaffolding
34895dc8878a9efdd109b705bf86ca912abb3476 | 2026-10-19T22:20:36+01:00 | Miguel Santos | Created scaffolding for CI/CD workflows and project structure
795a1cb0cb454125ca403eef13f5e31a446af5d0 | 2026-10-13T22:21:42+01:00 | Miguel Santos | Refactor code structure for improved readability and maintainability
07360355022d46fa2b0f6676b0f57abd6f0b07cc | 2026-10-13T21:37:06+01:00 | Miguel Santos | fixed build stage
cf2d40839caaacb1e7034062876ba11109f618ec | 2026-10-13T21:31:11+01:00 | Miguel Santos | initial commit
```

## Conventional Commits documentation checkpoint — 2026-10-20T17:21:41+01:00

Requester: José Nuno Monsanto. README updated as requested; project state and append-only interaction index/log maintained. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`, develop, tracked/staged diffs empty, ten H flags preserved. No fetch/commit/push or external write. Snapshot: `snapshots/2026-10-20-conventional-172141-files.tsv`; same exclusions as preceding checkpoint.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
4429874 Created CI/CD yml in .github/workflows
8877327 Revert scaffolding commits to match main
c6fd46e Added the rest of the scaffolding
34895dc Created scaffolding for CI/CD workflows and project structure
795a1cb Refactor code structure for improved readability and maintainability
0736035 fixed build stage
cf2d408 initial commit
```

## README approval procedure checkpoint — 2026-10-20T17:23:58+01:00

Requester: José Nuno Monsanto. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`; develop. Tracked/staged diffs empty; ten H flags preserved. Only README and local memory updated; no Git mutations or external writes. Snapshot `snapshots/2026-10-20-approval-172358-files.tsv` uses preceding exclusions; credential note metadata only.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
4429874 Created CI/CD yml in .github/workflows
8877327 Revert scaffolding commits to match main
c6fd46e Added the rest of the scaffolding
34895dc Created scaffolding for CI/CD workflows and project structure
795a1cb Refactor code structure for improved readability and maintainability
0736035 fixed build stage
cf2d408 initial commit
```

## AGENTS commit policy checkpoint — 2026-10-20T17:26:11+01:00

Requester: José Nuno Monsanto. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`; develop, tracked/staged diffs empty, ten H flags preserved. AGENTS and local memory updated only. Snapshot `snapshots/2026-10-20-agents-commits-172611-files.tsv`; previous exclusions retained, credential metadata only. No Git mutations or external writes.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
4429874 Created CI/CD yml in .github/workflows
8877327 Revert scaffolding commits to match main
c6fd46e Added the rest of the scaffolding
34895dc Created scaffolding for CI/CD workflows and project structure
795a1cb Refactor code structure for improved readability and maintainability
0736035 fixed build stage
cf2d408 initial commit
```

## README reading route checkpoint — 2026-10-20T17:27:03+01:00

Requester: José Nuno Monsanto. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`; develop, tracked/staged diffs empty, ten H flags preserved. AGENTS reading route and local memory updated. Snapshot `snapshots/2026-10-20-readme-route-172703-files.tsv`; existing exclusions retained, credential note metadata only. No Git mutations or external writes.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
4429874 Created CI/CD yml in .github/workflows
8877327 Revert scaffolding commits to match main
c6fd46e Added the rest of the scaffolding
34895dc Created scaffolding for CI/CD workflows and project structure
795a1cb Refactor code structure for improved readability and maintainability
0736035 fixed build stage
cf2d408 initial commit
```

## Commit proposal checkpoint — 2026-10-20T17:27:56+01:00

Requester: José Nuno Monsanto. develop; HEAD/local origin/develop unchanged at 4429874; remote freshness unverified. No tracked/staged changes, ten H flags preserved. Proposal awaiting approval; no Git mutations. Snapshot `snapshots/2026-10-20-commit-proposal-172756-files.tsv`, same coverage/exclusions as previous checkpoint.

## Recording sequence checkpoint — 2026-10-20T17:32:35+01:00

Requester: José Nuno Monsanto. HEAD `44298747208d3d86162b9aa881b4dce57d0519a7`; develop; tracked/staged diffs empty, ten H flags preserved. AGENTS, MEMORY_RULES, README and local memory updated. No Git/external mutation. Snapshot `snapshots/2026-10-20-recording-flow-173235-files.tsv`, previous exclusions retained, credential metadata only.

```text
## develop...origin/develop
?? AGENTS.md
?? README.md
?? docs/
4429874 Created CI/CD yml in .github/workflows
8877327 Revert scaffolding commits to match main
c6fd46e Added the rest of the scaffolding
34895dc Created scaffolding for CI/CD workflows and project structure
795a1cb Refactor code structure for improved readability and maintainability
0736035 fixed build stage
cf2d408 initial commit
```

## Pre-commit checkpoint — 2026-10-20T17:34:58+01:00

Requester: José Nuno Monsanto. Branch codex/team-ai-workflow from fetched origin/develop 44298747208d3d86162b9aa881b4dce57d0519a7. No tracked/staged changes before approved staging; original ten H flags preserved. No incoming docs/logs. Snapshot `snapshots/2026-10-20-precommit-173458-files.tsv`; snapshots/interactions/git/cache directories excluded, credential metadata only.

## Verified commit/push checkpoint — 2026-10-20T17:36:29+01:00

Requester: José Nuno Monsanto. Branch codex/team-ai-workflow, upstream origin/codex/team-ai-workflow, local and independently verified remote HEAD `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30`. One approved commit, 23 added files. No staged work; post-commit PROJECT_STATE, REPOSITORY_STATE, interaction log/index and new snapshot remain local. Original domain docs remain untracked, excluded from commit. All original ten H flags preserved; new entries also H. No PR/merge/deployment claim. Snapshot `snapshots/2026-10-20-postpush-173629-files.tsv` excludes git/cache/interactions/snapshots and credential contents as before.

## Remaining documentation checkpoint — 2026-10-20T17:44:05+01:00

Requester: José Nuno Monsanto. Branch codex/team-ai-workflow HEAD 0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30, no prior staged changes. Preparing tracking of 13 original non-credential docs plus memory updates; credential note excluded. New message approval pending, no commit/push. Snapshot `snapshots/2026-10-20-track-docs-174405-files.tsv` uses previous exclusions; credential metadata only.

## Second pre-commit checkpoint — 2026-10-20T17:53:29+01:00

Requester: José Nuno Monsanto. codex/team-ai-workflow, HEAD and freshly fetched upstream 0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30; no incoming records. Staged scope approved including sole credential exception, all H flags preserved. Static checkpoint `snapshots/2026-10-20-second-precommit-175329-files.tsv` excludes git/cache/interactions/snapshots; credential metadata only. No second commit yet.

## Verified second commit/push checkpoint — 2026-10-20T17:55:12+01:00

Requester: José Nuno Monsanto. codex/team-ai-workflow, local/upstream/independently verified remote `80f995789a7a796859ab5f11cb57cbf2d3275011`. 26 approved changed paths in second commit; all original files tracked, sole credential exception explicitly included. Index empty; post-commit memory state/overview/log/index and new checkpoint remain local. No PR/merge/deployment evidence. Snapshot `snapshots/2026-10-20-second-postpush-175512-files.tsv` excludes git/cache/interactions/snapshots and credential contents/hashes.

## Clean cutoff documentation checkpoint — 2026-10-20T18:26:49+01:00

Requester: José Nuno Monsanto. HEAD `80f995789a7a796859ab5f11cb57cbf2d3275011`, codex/team-ai-workflow. Policy/README and memory edits only, index empty and H flags preserved. No fetch/commit/push this turn. Snapshot `snapshots/2026-10-20-clean-cutoff-182649-files.tsv`, same exclusions including credential contents/hash. Current request is not a commit/push flow, so ordinary logging continues and working tree remains dirty.

```text
80f9957 docs: track project references, plans and infrastructure runbooks
0f80fc9 docs: establish team onboarding and AI collaboration rules
4429874 Created CI/CD yml in .github/workflows
```

## Clean-cutoff pre-commit checkpoint — 2026-10-20T18:31:29+01:00

Requester: José Nuno Monsanto. codex/team-ai-workflow, local/refreshed remote 80f995789a7a796859ab5f11cb57cbf2d3275011; empty index before staging, H flags preserved. Approved scope includes all pending files, no unrelated work observed. Snapshot `snapshots/2026-10-20-cutoff-precommit-183129-files.tsv` uses same exclusions; credential metadata only. Commit/push pending; successful post-cutoff state must be verified from Git/chat and backfilled next interaction, not inferred from this pre-operation snapshot.

## Meeting #2 registration checkpoint — 2026-10-20T19:55:34+01:00

Requester: José Nuno Monsanto. Branch develop, HEAD/local origin/develop f2e2186f0c9b50411f65d197f2d987e5820e2cf3; no fetch this turn. Original H flags preserved, index empty. At intake only new meeting minutes untracked; now mandatory memory edits/checkpoint added. Existing develop checkout change/merge history observed, not performed by assistant. No live PR approval/check or deployment assertion. New snapshot `snapshots/2026-10-20-meeting2-195534-files.tsv` with previous exclusions, credential metadata only.

```text
f2e2186 Merge pull request #2 from LAIA-Project/codex/team-ai-workflow
266e70a docs: keep checkout clean after successful commits and pushes
80f9957 docs: track project references, plans and infrastructure runbooks
4bf4b8c Merge pull request #1 from LAIA-Project/codex/team-ai-workflow
0f80fc9 docs: establish team onboarding and AI collaboration rules
```

## Meeting #2 pre-commit checkpoint — 2026-10-20T19:59:33+01:00

Requester: José Nuno Monsanto. Branch codex/meeting-2026-10-20 created from refreshed origin/develop f2e2186f0c9b50411f65d197f2d987e5820e2cf3; temporarily tracks origin/develop until push -u. Index empty before approved staging; flags preserved. Minutes unchanged; memory records/checkpoints approved. Snapshot `snapshots/2026-10-20-meeting2-precommit-195933-files.tsv`; previous exclusions and credential metadata-only treatment retained. Commit/push outcomes pending; defer successful post-cutoff records to next interaction.

## CI/CD review checkpoint — 2026-10-20T20:26:42+01:00

Requester: José Nuno Monsanto. develop at 005e06755779993edc1f7033af0e3d78ea5d2e8a equals local origin/develop; no fetch this turn. At intake only summary untracked, empty index, H flags preserved. New review/memory updates now local; original summary/workflows unchanged. Snapshot `snapshots/2026-10-20-cicd-review-202642-files.tsv` excludes git/cache/interactions/snapshots and credential contents/hashes. No commit/push/PR/merge this turn.

```text
005e067 Merge pull request #4 from LAIA-Project/codex/meeting-2026-10-20
479717a docs(meetings): record October 20 meeting and refresh project memory
f2e2186 Merge pull request #2 from LAIA-Project/codex/team-ai-workflow
266e70a docs: keep checkout clean after successful commits and pushes
```

## CI/CD pre-commit checkpoint — 2026-10-20T20:45:35+01:00

Requester: José Nuno Monsanto. codex/cicd-summary from refreshed origin/develop 005e06755779993edc1f7033af0e3d78ea5d2e8a; temporary upstream origin/develop until push -u. Index empty before staging, flags preserved. Approved documents/memory only; original summary unchanged. Snapshot `snapshots/2026-10-20-cicd-precommit-204535-files.tsv` uses prior exclusions and credential metadata only. Outcomes pending, not proof of commit/push.

## Meeting additions checkpoint — 2026-10-20T20:55:15+01:00

Requester: José Nuno Monsanto. codex/cicd-summary HEAD 02ee6f86808769ffcc8ea05d155b1935f5da1362, tracks origin same branch. Saved origin/develop 005e067, no fetch this turn. At intake only five new minutes lines modified, empty index and H flags preserved. Local memory edits now added. Snapshot `snapshots/2026-10-20-meeting2-additions-205515-files.tsv` uses prior exclusions, credential metadata only. No new commit/push/PR/merge; proposal pending.

## Meeting additions pre-commit checkpoint — 2026-10-20T20:56:48+01:00

Requester: José Nuno Monsanto. codex/cicd-summary HEAD/refreshed upstream 02ee6f86808769ffcc8ea05d155b1935f5da1362; index empty before staging, flags preserved. Approved scope minutes plus memory; no unrelated edits observed. Snapshot `snapshots/2026-10-20-meeting-additions-precommit-205648-files.tsv` retains previous exclusions and credential metadata-only coverage. Commit/push pending; no implementation or infrastructure change.

## VM expansion review — 2026-10-22T10:16:12.613993+01:00 — José Monsanto

Local develop at d589a50, saved origin/develop equal; no fetch/live GitHub verification. Empty staging area, relevant tracked index flags H. Pending scope consists solely of eight docs/memory paths: project state, interaction index/log, intake/review snapshots, inventory, handoff and this overview. No source/credential modifications. Proposal codex/vm-disk-expansion from refreshed origin/develop, approval pending. Recent local history: d589a50 Merge pull request #6; 25e67cd docs(meetings): record deployment and MLflow follow-ups; 02ee6f8 docs(cicd): add pipeline summary and source-based review.

### Approved VM documentation commit/push cutoff — 2026-10-22T10:20:33.912373+01:00

José Monsanto approved `docs(vm): disk expansion across all three VMs`, eight memory paths. Refreshed origin/develop unchanged at d589a5047dbdd01c2349bd810c19fe852664169c; created codex/vm-disk-expansion preserving records. Commit/push outcomes pending; successful results deferred to next interaction. Prior proposals pending statements superseded by this approval.

## VM1 release-permission checkpoint — 2026-10-24 — brunodu

Initial local checkout was clean main at 93190bd560d7c20e2a89f3fff5fd570a01927468 with stale origin/main; HTTPS origin https://github.com/LAIA-Project/LAIA.git. Fetched only develop: origin/develop advanced from f2e2186 to 9463b1243fca6540ee9b105ac139d4c820068686. Created codex/fix-release-directory-acl from that base, currently tracking origin/develop until any separately authorized publication. Index was empty and all tracked flags ordinary H before source edits; final check follows in the daily log. No commit or push.

Incoming changes deliberately incorporated by starting the requested task branch at fetched develop: CI/CD summary/review, meeting #2, expanded shared history and two VM snapshots; obsolete diagnostic workflows absent on develop. No merge conflict or contributor-log replacement. The source patch consists only of two explicit 0770 modes. Documentation/memory records and two new snapshots accompany it; intended checkout remains dirty with the requested uncommitted work, not claimed clean.

Checkpoints: snapshots/2026-10-24-brunodu-before-fetch-files.tsv and snapshots/2026-10-24-brunodu-final-files.tsv. Coverage excludes Git internals, dependencies/caches, interaction content and generated snapshots; credential note size/path only, no content hash. Initial comparison with the old Linux-generated 20 October checkpoint found widespread byte differences consistent with Windows checkout line endings; Git initially showed no tracked content changes. Final comparison against the same-platform before-fetch checkpoint records both incoming branch changes and this task's edits; it cannot assign authorship from hashes alone. No separate immediate post-fetch disk snapshot was made before editing; do not interpret the final checkpoint as that earlier instant.

Recent verified fetched history: 9463b12 merge PR #7; 664c231 docs(vm): disk expansion across all three VMs; d589a50 merge PR #6; 25e67cd meeting follow-ups; 02ee6f8 CI/CD summary/review. These are existing commits, not new contributions by this assistant. GitHub-observed Delivery failure and requester-reported VM configuration are documented separately from local Git state.

## Approved local-commit checkpoint — 24 October 2026 — brunodu

Recording reference: 2026-10-24T16:16:26+01:00 (clock reference; operations follow). Branch codex/fix-release-directory-acl; HEAD and saved origin/develop 9463b1243fca6540ee9b105ac139d4c820068686. Approved one local commit, exact subject fix(ci): preserve shared release directory ACL permissions, same 13 paths. No fetch this turn; current remote state not newly queried. Empty index/all ordinary H flags/no unrelated files before staging. Commit outcome pending; no push authorized.

Checkpoint excludes .git, dependencies/caches, interaction contents, standalone snapshots and this overview itself to avoid circular hashes. Credential path metadata only. Prior snapshots preserved. Changed covered hashes since prior final snapshot: docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/PROJECT_STATE.md. These are approval-record refreshes; no source changes since prior checks.

```text
path	bytes	sha256
.github/workflows/1_ci.yml	621	7f0f90f2c64fef6740731e484713553af9d322f31e1412dd240d923e766f0ed5
.github/workflows/2_delivery.yml	3915	ac6207e1e9dd9cbe1cb34ed39b709fb2b51fc7502c66a98c93e728756a80f555
.github/workflows/3_staging.yml	4230	52035b9e98c05bc57010ce8468ef76381e297062823b9a6602e5823a162ae76b
.github/workflows/4_deployment.yml	5907	9d6bcc991ce5bd86dbc3d0e8f23515bc41a8dc2c65bdcc054adf636e767b8e6d
AGENTS.md	15520	83178d469c61251b617f013d43d6058d8ae1c378b57ee74ddd2a6c8ba4093a17
Dockerfile	128	88e8d4ddacdd8726eb93068cf607d4d735f4f5df96195a76b51fe70c61f923f4
README.md	20823	ad299b66912a36c8aea062e3cefcd1a4bf779c30b25884792e359b0d0c9bfa05
app.py	688	956eb9912ab5379b7c9175e4083c183f01e826d4cb94d46f648ebbe6cf419ae5
docs/MEMORY_RULES.md	13950	4991d3f1552a01d98c50c11ae1ab2367e8da5078b76fb8f2f8399194157d952c
docs/assignment/groups_v2.pdf	28965	882257615adc64781be757f87138de771d907d21c478e01deab837c3d2f9dc1f
docs/assignment/mlops_project_flight.v1.1.pdf	265465	e1f44861a94f6cbf9a63c81946fb5a2908fa207e9f8efc8897d76269bf6893f9
docs/cicd/CICD_SUMMARY.md	6158	2c612a94a533674010eeb3a738720874b11320b5e3832b7937f7d087487a79e3
docs/cicd/CICD_SUMMARY_REVIEW.md	2634	d491976b01d90e253863e466ba6f3f1160c0e04d1f20c85e9902fcdfbac22947
docs/cicd/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/cicd/implementation_plan_cicd.md	40338	24f8b4f5170bb76ba7c09ee4964ee039bc777dfcad9d93964793416f7d374dbc
docs/feature-engineering/DATASET_PLAN.md	22778	a99b9f93d008c58c47a903e4d97ef62ce4a1ce5d3346ce76a7fa287a8918ed4c
docs/meetings/Ata Reunião 1 10 13.txt	970	745f8a1b4f524c76f5e0710b1c242bb6e8e6785c8114b1cba68a093340dc6ea5
docs/meetings/Ata Reunião 2 10 20.txt	1751	dcc153090fc6fbb007f5e07ca3c289a0cc7ef3176acf472bab6ce45c6d3c8d10
docs/memory/HANDOFF_HISTORY.md	9128	6fe6ab9ab8d8dfff9b3f94dbd7f6801eacf6426b35405bbe96efd578338f7f5a
docs/memory/INVENTORY.md	23587	af31460334bf0373553a086cb9a785495b0b0275ea2862a59381b82fc8152bc6
docs/memory/OPEN_FINDINGS.md	7870	441ffbd333bd365a45d03146200b24737b7f033f0d68f1c4cddf104e95b62974
docs/memory/PROJECT_STATE.md	26295	27cb6f52c63626734b5a6dcbd481d2a502de94760da38279af614358443529e5
docs/planning/IMPLEMENTATION_PLAN.md	82473	78677d16609229c93e7b0598db4b4070b09537978971374f2b68ac3ba60e86ae
docs/planning/Projeto LAIA Anotarions.pdf	290292	1d3915df48eedf7c03bc05e7587c4be2a5d106ac0ffd24a5de805bc9f10b5cf0
docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md	18213	d8292c3653acafbda1c981156fd4005d8d931b5ba4018b19b03c3340b11b78cc
docs/vm/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/vm/VM-configs.md	626	44a3dd4d06825fb80253d1f4680e2165e988eaa71d3d222f2d87d5b29f8f0f1c
docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md	7527	8a1936aa7f342a2c5105f8a6e4bd6d45eb2f3a1b299cfb8221e11cdf7175b4d8
docs/vm/VM1_runner_setup.md	7816	a8e3e47ea7c014b39443c45386f4d5f8ccd2865133279c35ddfa040514b6d841
docs/vm/VM_USERS_CONFIG.md	7437	1f6c0c0719233d9b085cf4aac3d5d45d6f2f5ffa5efeac652a9a80876d9c3647
docs/vm/vm-pws.txt	11	METADATA_ONLY_SECRET
model_data/model.pkl	991	9518ebbd9500c9438be5a1b0d509f8f8eca432d36b9b0cddc0df6118a2a7ba41
requirements.txt	46	453808effc73fcf55d5890f4a62b0ffe42349a11abac4a4f2148ce6fb38f778c
test_api.py	888	6e41a726fea1880d13635e0f3e769e1c02d369925dcd333bf87b7ad0f69d6dd2
train.py	349	02fb13a138736560b09013961a6c9358b66b88c7a727e80691c25927ae69f610
```

Recent verified pre-commit history remains 9463b12, 664c231 and d589a50. Do not infer a new commit hash or successful push from this pending entry. Successful post-cutoff results/final reply belong in next-interaction backfill, not an extra commit.


## Push-only preflight checkpoint — 24 October 2026 — brunodu

HEAD da975b4419c5d429a587fca9111b440bcddf2f62; branch codex/fix-release-directory-acl; existing parent 9463b12 and subject fix(ci): preserve shared release directory ACL permissions verified. Initial intake clean; ordinary flags/empty index. HTTPS origin LAIA-Project/LAIA. Pre-push git ls-remote returned no refs/heads/codex/fix-release-directory-acl (exit 0). Saved origin/develop remains 9463b12; no fetch or claim of current remote develop. No incoming changes to merge.

Previous successful local-commit cutoff is backfilled. Now expected six uncommitted memory/index/log/overview files; no source or standalone snapshot changes. Authorized push transfers existing da975b4 only; these new records stay local, with no additional commit/amend/stash/reset. Outcome pending.

Safe file checkpoint excludes .git, dependency/cache directories, interaction/snapshot content and this overview; credential metadata only, no content hash. Earlier snapshots retained.

```text
path	bytes	sha256
.github/workflows/1_ci.yml	621	7f0f90f2c64fef6740731e484713553af9d322f31e1412dd240d923e766f0ed5
.github/workflows/2_delivery.yml	3915	ac6207e1e9dd9cbe1cb34ed39b709fb2b51fc7502c66a98c93e728756a80f555
.github/workflows/3_staging.yml	4230	52035b9e98c05bc57010ce8468ef76381e297062823b9a6602e5823a162ae76b
.github/workflows/4_deployment.yml	5907	9d6bcc991ce5bd86dbc3d0e8f23515bc41a8dc2c65bdcc054adf636e767b8e6d
AGENTS.md	15520	83178d469c61251b617f013d43d6058d8ae1c378b57ee74ddd2a6c8ba4093a17
Dockerfile	128	88e8d4ddacdd8726eb93068cf607d4d735f4f5df96195a76b51fe70c61f923f4
README.md	20823	ad299b66912a36c8aea062e3cefcd1a4bf779c30b25884792e359b0d0c9bfa05
app.py	688	956eb9912ab5379b7c9175e4083c183f01e826d4cb94d46f648ebbe6cf419ae5
docs/MEMORY_RULES.md	13950	4991d3f1552a01d98c50c11ae1ab2367e8da5078b76fb8f2f8399194157d952c
docs/assignment/groups_v2.pdf	28965	882257615adc64781be757f87138de771d907d21c478e01deab837c3d2f9dc1f
docs/assignment/mlops_project_flight.v1.1.pdf	265465	e1f44861a94f6cbf9a63c81946fb5a2908fa207e9f8efc8897d76269bf6893f9
docs/cicd/CICD_SUMMARY.md	6158	2c612a94a533674010eeb3a738720874b11320b5e3832b7937f7d087487a79e3
docs/cicd/CICD_SUMMARY_REVIEW.md	2634	d491976b01d90e253863e466ba6f3f1160c0e04d1f20c85e9902fcdfbac22947
docs/cicd/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/cicd/implementation_plan_cicd.md	40338	24f8b4f5170bb76ba7c09ee4964ee039bc777dfcad9d93964793416f7d374dbc
docs/feature-engineering/DATASET_PLAN.md	22778	a99b9f93d008c58c47a903e4d97ef62ce4a1ce5d3346ce76a7fa287a8918ed4c
docs/meetings/Ata Reunião 1 10 13.txt	970	745f8a1b4f524c76f5e0710b1c242bb6e8e6785c8114b1cba68a093340dc6ea5
docs/meetings/Ata Reunião 2 10 20.txt	1751	dcc153090fc6fbb007f5e07ca3c289a0cc7ef3176acf472bab6ce45c6d3c8d10
docs/memory/HANDOFF_HISTORY.md	9617	23957dd5c058dd99cde77618ea93ea2d343597a540e72f250d2123741bac786b
docs/memory/INVENTORY.md	24015	c62075f22753b2ed5b5eb0d0c8f48e3e0a73868bd28a2c2468bd3ea311958611
docs/memory/OPEN_FINDINGS.md	7870	441ffbd333bd365a45d03146200b24737b7f033f0d68f1c4cddf104e95b62974
docs/memory/PROJECT_STATE.md	26914	c93be545b76e0c98cb0f14764180513a5e6f4574a796f82c576b506fca289303
docs/planning/IMPLEMENTATION_PLAN.md	82473	78677d16609229c93e7b0598db4b4070b09537978971374f2b68ac3ba60e86ae
docs/planning/Projeto LAIA Anotarions.pdf	290292	1d3915df48eedf7c03bc05e7587c4be2a5d106ac0ffd24a5de805bc9f10b5cf0
docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md	18213	d8292c3653acafbda1c981156fd4005d8d931b5ba4018b19b03c3340b11b78cc
docs/vm/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/vm/VM-configs.md	626	44a3dd4d06825fb80253d1f4680e2165e988eaa71d3d222f2d87d5b29f8f0f1c
docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md	7527	8a1936aa7f342a2c5105f8a6e4bd6d45eb2f3a1b299cfb8221e11cdf7175b4d8
docs/vm/VM1_runner_setup.md	7816	a8e3e47ea7c014b39443c45386f4d5f8ccd2865133279c35ddfa040514b6d841
docs/vm/VM_USERS_CONFIG.md	7437	1f6c0c0719233d9b085cf4aac3d5d45d6f2f5ffa5efeac652a9a80876d9c3647
docs/vm/vm-pws.txt	11	METADATA_ONLY_SECRET
model_data/model.pkl	991	9518ebbd9500c9438be5a1b0d509f8f8eca432d36b9b0cddc0df6118a2a7ba41
requirements.txt	46	453808effc73fcf55d5890f4a62b0ffe42349a11abac4a4f2148ce6fb38f778c
test_api.py	888	6e41a726fea1880d13635e0f3e769e1c02d369925dcd333bf87b7ad0f69d6dd2
train.py	349	02fb13a138736560b09013961a6c9358b66b88c7a727e80691c25927ae69f610
```

Existing verified history: da975b4, parent 9463b12, preceding 664c231. These are local commit facts, not proof of push success. Push/final reply will be verified and deferred for next-interaction backfill; current expected dirty state must be reported.


## Outline-only work-boundary checkpoint — 24 October 2026 — brunodu

Local HEAD da975b4419c5d429a587fca9111b440bcddf2f62, same saved origin task-branch ref/upstream, six known unstaged memory files, no staged/untracked work or special flags. No fetch/live remote query in this turn; prior actual push and ls-remote verification backfilled. No new commit, source change, runtime check or VM operation.

Safe checkpoint excludes Git/dependencies/caches, interaction/snapshot contents and this overview; credential metadata only. Previous standalone snapshots retained.

```text
path	bytes	sha256
.github/workflows/1_ci.yml	621	7f0f90f2c64fef6740731e484713553af9d322f31e1412dd240d923e766f0ed5
.github/workflows/2_delivery.yml	3915	ac6207e1e9dd9cbe1cb34ed39b709fb2b51fc7502c66a98c93e728756a80f555
.github/workflows/3_staging.yml	4230	52035b9e98c05bc57010ce8468ef76381e297062823b9a6602e5823a162ae76b
.github/workflows/4_deployment.yml	5907	9d6bcc991ce5bd86dbc3d0e8f23515bc41a8dc2c65bdcc054adf636e767b8e6d
AGENTS.md	15520	83178d469c61251b617f013d43d6058d8ae1c378b57ee74ddd2a6c8ba4093a17
Dockerfile	128	88e8d4ddacdd8726eb93068cf607d4d735f4f5df96195a76b51fe70c61f923f4
README.md	20823	ad299b66912a36c8aea062e3cefcd1a4bf779c30b25884792e359b0d0c9bfa05
app.py	688	956eb9912ab5379b7c9175e4083c183f01e826d4cb94d46f648ebbe6cf419ae5
docs/MEMORY_RULES.md	13950	4991d3f1552a01d98c50c11ae1ab2367e8da5078b76fb8f2f8399194157d952c
docs/assignment/groups_v2.pdf	28965	882257615adc64781be757f87138de771d907d21c478e01deab837c3d2f9dc1f
docs/assignment/mlops_project_flight.v1.1.pdf	265465	e1f44861a94f6cbf9a63c81946fb5a2908fa207e9f8efc8897d76269bf6893f9
docs/cicd/CICD_SUMMARY.md	6158	2c612a94a533674010eeb3a738720874b11320b5e3832b7937f7d087487a79e3
docs/cicd/CICD_SUMMARY_REVIEW.md	2634	d491976b01d90e253863e466ba6f3f1160c0e04d1f20c85e9902fcdfbac22947
docs/cicd/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/cicd/implementation_plan_cicd.md	40338	24f8b4f5170bb76ba7c09ee4964ee039bc777dfcad9d93964793416f7d374dbc
docs/feature-engineering/DATASET_PLAN.md	22778	a99b9f93d008c58c47a903e4d97ef62ce4a1ce5d3346ce76a7fa287a8918ed4c
docs/meetings/Ata Reunião 1 10 13.txt	970	745f8a1b4f524c76f5e0710b1c242bb6e8e6785c8114b1cba68a093340dc6ea5
docs/meetings/Ata Reunião 2 10 20.txt	1751	dcc153090fc6fbb007f5e07ca3c289a0cc7ef3176acf472bab6ce45c6d3c8d10
docs/memory/HANDOFF_HISTORY.md	10206	dba3c98e3191d67b4de7a288f62d5875aa3b2fc7be9f3e9b43f68e894b735c0a
docs/memory/INVENTORY.md	24442	7c8ec6a0c8a0295a8ef4a2e29fb5275a000b0e64c507baf01d33a7e0e09a5b2b
docs/memory/OPEN_FINDINGS.md	7870	441ffbd333bd365a45d03146200b24737b7f033f0d68f1c4cddf104e95b62974
docs/memory/PROJECT_STATE.md	28062	dc787858a8ad5028f90673e7a0e431fd54b350d66a32703d5550150593f09161
docs/planning/IMPLEMENTATION_PLAN.md	82473	78677d16609229c93e7b0598db4b4070b09537978971374f2b68ac3ba60e86ae
docs/planning/Projeto LAIA Anotarions.pdf	290292	1d3915df48eedf7c03bc05e7587c4be2a5d106ac0ffd24a5de805bc9f10b5cf0
docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md	18213	d8292c3653acafbda1c981156fd4005d8d931b5ba4018b19b03c3340b11b78cc
docs/vm/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/vm/VM-configs.md	626	44a3dd4d06825fb80253d1f4680e2165e988eaa71d3d222f2d87d5b29f8f0f1c
docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md	7527	8a1936aa7f342a2c5105f8a6e4bd6d45eb2f3a1b299cfb8221e11cdf7175b4d8
docs/vm/VM1_runner_setup.md	7816	a8e3e47ea7c014b39443c45386f4d5f8ccd2865133279c35ddfa040514b6d841
docs/vm/VM_USERS_CONFIG.md	7437	1f6c0c0719233d9b085cf4aac3d5d45d6f2f5ffa5efeac652a9a80876d9c3647
docs/vm/vm-pws.txt	11	METADATA_ONLY_SECRET
model_data/model.pkl	991	9518ebbd9500c9438be5a1b0d509f8f8eca432d36b9b0cddc0df6118a2a7ba41
requirements.txt	46	453808effc73fcf55d5890f4a62b0ffe42349a11abac4a4f2148ce6fb38f778c
test_api.py	888	6e41a726fea1880d13635e0f3e769e1c02d369925dcd333bf87b7ad0f69d6dd2
train.py	349	02fb13a138736560b09013961a6c9358b66b88c7a727e80691c25927ae69f610
```

Only planning/memory records changed after the verified push. Exact current prompt, reviewer actions and final outline are in the daily log; real Delivery-to-Staging/flight-service/production validation remains pending.


## Local CI hardening checkpoint — 24 October 2026 — brunodu

HEAD remains da975b4419c5d429a587fca9111b440bcddf2f62 on codex/fix-release-directory-acl; upstream same saved task ref. Existing six local memory changes preserved and extended. No staged work or special flags. New implementation remains uncommitted, no new push/PR/merge/workflow execution. Local Linux suite 24 passed; pinned actionlint/ShellCheck, actual synthetic Docker exclusion, nonroot training and runtime model/user/filesystem/HTTP checks passed. Original app.py/train.py/model unchanged.

Checkpoint docs/memory/snapshots/2026-10-24-ci-hardening-local-files.tsv, 46 entries. Coverage excludes Git/dependencies/caches, logs/snapshots and this mutable overview; credential metadata only. Previous checkpoints retained. Compared with pre-hardening final snapshot (also includes intervening memory updates):

```text
added: .dockerignore
added: .github/actionlint.yaml
changed: .github/workflows/1_ci.yml
changed: .github/workflows/2_delivery.yml
changed: .github/workflows/3_staging.yml
changed: .github/workflows/4_deployment.yml
added: .gitignore
changed: Dockerfile
changed: README.md
added: docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md
changed: docs/memory/HANDOFF_HISTORY.md
changed: docs/memory/INVENTORY.md
changed: docs/memory/OPEN_FINDINGS.md
changed: docs/memory/PROJECT_STATE.md
added: requirements-dev.txt
changed: requirements.txt
added: scripts/__init__.py
added: scripts/prepare_build_context.py
added: scripts/smoke_api.py
added: scripts/train_fixture_model.py
changed: test_api.py
added: tests/test_build_context.py
added: tests/test_workflow_policies.py
```

Remote observations from this turn: develop 9463b12, main ffb0809b, both protected:false, no open PR at query time. Repository settings not changed. Workflow definitions on default main and actual VM/registry chain remain pending reviewed integration; local image label is explicitly local-uncommitted. No claim of live infrastructure success.


## Approved CI hardening pre-commit checkpoint — 24 October 2026 — brunodu

Branch codex/fix-release-directory-acl, pre-commit HEAD and live remote task ref da975b4419c5d429a587fca9111b440bcddf2f62. Live develop remains 9463b12; no incoming records or merge conflict. Initial index empty, exact 27 approved paths, all flags ordinary H. Source/document hashes matched prior tested snapshot before adding approval/PR metadata. PR #9 to develop created 2026-10-24T16:36:59Z with initial old head; new commit/push outcome pending. No merge or manual workflow dispatch.

Embedded checkpoint preserves prior standalone snapshots and approved path scope. Git/dependency/cache, interaction/snapshot contents and this mutable overview excluded; credential metadata only.

```text
path	bytes	sha256
.dockerignore	177	f6e57797df2cb2230b51ac2f5aad546aabd606c679ebd791ec312bcccc60e07a
.github/actionlint.yaml	97	dc9586190e1aa63fd5df96db116152ad424c9badf47932073be82f83be083413
.github/workflows/1_ci.yml	2534	cf9912a779792c285bc0885f03f93a7d4a1a84666d5f6890ebf348b643fb8f3b
.github/workflows/2_delivery.yml	5198	9dcd39340a6ee27c1816ad00663da279eb2643be35a088aca598ec13afdbc39a
.github/workflows/3_staging.yml	6126	6c2281dc72e4078787438110c6c94a694d7436c0aac09497d7adde8a1437533e
.github/workflows/4_deployment.yml	5974	b2cd307b9598be57d0b5368f80100ed098375c61fd9ff1c408670140d000ab0c
.gitignore	45	4cb18d750ab3d36453c88d0f1b380636848f501dadf444d3e442f2b7254ffe5f
AGENTS.md	15520	83178d469c61251b617f013d43d6058d8ae1c378b57ee74ddd2a6c8ba4093a17
Dockerfile	381	584f11fcc7d72d1c990e5b7f9fe2c237823bf7d3745e1254b9abd633034d41ce
README.md	19259	2bf9f444a86bd23f83137a1c758682a44d606aee806d017c475f143995c93423
app.py	688	956eb9912ab5379b7c9175e4083c183f01e826d4cb94d46f648ebbe6cf419ae5
docs/MEMORY_RULES.md	13950	4991d3f1552a01d98c50c11ae1ab2367e8da5078b76fb8f2f8399194157d952c
docs/assignment/groups_v2.pdf	28965	882257615adc64781be757f87138de771d907d21c478e01deab837c3d2f9dc1f
docs/assignment/mlops_project_flight.v1.1.pdf	265465	e1f44861a94f6cbf9a63c81946fb5a2908fa207e9f8efc8897d76269bf6893f9
docs/cicd/CICD_SUMMARY.md	6158	2c612a94a533674010eeb3a738720874b11320b5e3832b7937f7d087487a79e3
docs/cicd/CICD_SUMMARY_REVIEW.md	2634	d491976b01d90e253863e466ba6f3f1160c0e04d1f20c85e9902fcdfbac22947
docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md	11194	af4b0bcb104aea56fa8e78f63bb82751d5ce1ca9a83977b6985211c570a1cca3
docs/cicd/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/cicd/implementation_plan_cicd.md	40338	24f8b4f5170bb76ba7c09ee4964ee039bc777dfcad9d93964793416f7d374dbc
docs/feature-engineering/DATASET_PLAN.md	22778	a99b9f93d008c58c47a903e4d97ef62ce4a1ce5d3346ce76a7fa287a8918ed4c
docs/meetings/Ata Reunião 1 10 13.txt	970	745f8a1b4f524c76f5e0710b1c242bb6e8e6785c8114b1cba68a093340dc6ea5
docs/meetings/Ata Reunião 2 10 20.txt	1751	dcc153090fc6fbb007f5e07ca3c289a0cc7ef3176acf472bab6ce45c6d3c8d10
docs/memory/HANDOFF_HISTORY.md	11448	cef799ede18fe979550c4409697f0ff9fb1d51b9889fa55d1867b466ede6360f
docs/memory/INVENTORY.md	25700	8e23ef8373357188831757752a963a78a96420b67f0eff8b7484994865d3d1da
docs/memory/OPEN_FINDINGS.md	8805	fa78e753eb83b7dfca11032adb87d330279827f2423031a28c702853e52259f2
docs/memory/PROJECT_STATE.md	29996	fc7ab1b02b6fc5127865d89f22576296b63d039e56e3ba5331fc3b6b58f47166
docs/planning/IMPLEMENTATION_PLAN.md	82473	78677d16609229c93e7b0598db4b4070b09537978971374f2b68ac3ba60e86ae
docs/planning/Projeto LAIA Anotarions.pdf	290292	1d3915df48eedf7c03bc05e7587c4be2a5d106ac0ffd24a5de805bc9f10b5cf0
docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md	18213	d8292c3653acafbda1c981156fd4005d8d931b5ba4018b19b03c3340b11b78cc
docs/vm/THREE_VM_CONFIGURATION_SHEET.md	87194	9e0a9fe713c8f83867ebb334bd5fe07458127d88967bf92f8f7c6a83d23c2c55
docs/vm/VM-configs.md	626	44a3dd4d06825fb80253d1f4680e2165e988eaa71d3d222f2d87d5b29f8f0f1c
docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md	7527	8a1936aa7f342a2c5105f8a6e4bd6d45eb2f3a1b299cfb8221e11cdf7175b4d8
docs/vm/VM1_runner_setup.md	7816	a8e3e47ea7c014b39443c45386f4d5f8ccd2865133279c35ddfa040514b6d841
docs/vm/VM_USERS_CONFIG.md	7437	1f6c0c0719233d9b085cf4aac3d5d45d6f2f5ffa5efeac652a9a80876d9c3647
docs/vm/vm-pws.txt	11	METADATA_ONLY_SECRET
model_data/model.pkl	991	9518ebbd9500c9438be5a1b0d509f8f8eca432d36b9b0cddc0df6118a2a7ba41
requirements-dev.txt	214	13cbf88f58ce95a6727871dfcf767f5e7d4d7da7c0eaa73d5016b087219e8975
requirements.txt	362	e21240c0ac4c3405013326328400f6a0820652f3a626dd57cc8d04da7b5b05e2
scripts/__init__.py	59	5367f3103f4057ff9ed931c70ee160ca16177f3d2201d2346956b8a6e3d30412
scripts/prepare_build_context.py	1299	fdef06b67446537e197239b82e0dca4d2c873b97aaa63dffb7bebd9d8714429f
scripts/smoke_api.py	2304	091fe5fa860f0420117d5cb2ae923119967bc199fa513ddfb51b7d9b900fc259
scripts/train_fixture_model.py	1123	02d68d7c11d8fbe07098c3c9425bedccae1000f607c38e2dc3984130cb2cb1ba
test_api.py	2199	72867680dfcd5acab1b72a95f8fc393fbbda7f0da553c544ab19054b6538fe8a
tests/test_build_context.py	1254	619d837137400a33cfdfb41c79fa6053cb17798c6e5a2fe45696a22c0693ac9c
tests/test_workflow_policies.py	3664	41aae938b4cd324e9973770f3d51119ede78765e053fc2fb2f4ccc5f329e7465
train.py	349	02fb13a138736560b09013961a6c9358b66b88c7a727e80691c25927ae69f610
```

Existing observed commits da975b4, 9463b12, 664c231 retained; no new commit hash inferred. Approved pending subject ci: isolate Iris builds and validate trusted releases. After successful commit/push only read-only verification is planned; actual results/PR new head/CI status/final reply are deferred to next interaction.

## Fetch checkpoint — 2026-10-25T12:32:28.381790+00:00 — jnmonsanto

Fetched origin/develop d589a50 → 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; local codex/vm-disk-expansion remains 664c2310d2f49a2df73a6019dbb226d152b3df79. No merge/pull/source edits. Incoming history includes VM docs merge, ACL fix, build isolation and release/rollback hardening; these are fetched source/history, not new validation or deployment evidence. All remote interaction blobs inspected; local originals retained and remote records indexed without merging branches. AGENTS/MEMORY_RULES unchanged. Prior cutoff exact reply/original push evidence unavailable. Only mandatory local records changed; staging empty and H flags preserved.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Task branch — 2026-10-25T12:39:07.154040+00:00 — jnmonsanto
Created and switched to explicitly requested model-feature-engineering from develop at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; all local memory changes preserved. Staging authorized for these records; no commit/push requested.

## L03 plan boundary — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
Branch model-feature-engineering, HEAD 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0. Plan/memory writes only; index and tracked flags byte-identical to saved pre-authoring state. Recent history inspected, no fetch. Checkpoint: snapshots/2026-10-25-l03-plan-files.tsv. Changed versus prior refresh checkpoint: docs/memory/CONSOLIDATED_CONTEXT.md, docs/memory/HANDOFF_HISTORY.md, docs/memory/INTERACTION_CATALOG.md, docs/memory/INVENTORY.md, docs/memory/OPEN_FINDINGS.md, docs/memory/PROJECT_STATE.md, docs/memory/REFRESH_COVERAGE_2026-10-25.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md. Added: docs/feature-engineering/L03_ADAPTATION_PLAN.md. Credential content/hash excluded; snapshot subtree excluded. Authorship of inherited differences not inferred. Final log/state appends occur after snapshot coverage boundary.

## First local flight adaptation — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
Implemented the first local L03 flight adaptation: full-column24-month official snapshot acquired/verified; config-driven legal feature selection, strict raw API validation and numeric/textual/cyclic time profiles; fixed disjoint train2022/validationJan–Sep2023/testOct–Dec2023; shared predictor/evaluation/ingestion, notebook and bounded CLI. Tail and Flights retained raw/audit-only with documented semantics/availability. Separate local flight service preserves Iris app/workflows/Docker. 140 tests passed/3 existing image-gated Docker checks skipped; fresh notebook synthetic run passed. Real2-month2000/2000 pilot macroF1 .309377, severe recall .012195; no final-test evaluation. No MLflow publication/deployment/stage/commit/push.
See [feature contract](../feature-engineering/FEATURE_CONTRACT.md), [acquisition/pilot evidence](../feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md) and [source manifest](../feature-engineering/BTS_SOURCE_MANIFEST.json). Active branch remains model-feature-engineering at6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; original index/flags verified identical. Full data/artifacts ignored locally; raw data covered by manifest checksums, not ordinary Git.

Checkpoint comparison to prior L03 planning boundary: modified .gitignore, docs/feature-engineering/DATASET_PLAN.md, docs/feature-engineering/L03_ADAPTATION_PLAN.md, docs/memory/CONSOLIDATED_CONTEXT.md, docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/OPEN_FINDINGS.md, docs/memory/PROJECT_STATE.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md, docs/planning/IMPLEMENTATION_PLAN.md; added flight_app.py, requirements-flight-dev.txt, configs/flight_features.json, docs/feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md, docs/feature-engineering/BTS_SOURCE_MANIFEST.json, docs/feature-engineering/FEATURE_CONTRACT.md, docs/feature-engineering/flight-openapi.json, laia_flights/__init__.py, laia_flights/api.py, laia_flights/contract.py, laia_flights/data.py, laia_flights/evaluation.py, laia_flights/features.py, laia_flights/model.py, notebooks/01_flight_features_baseline.ipynb, scripts/download_bts.py, scripts/train_flights.py, tests/test_bts_acquisition.py, tests/test_flight_api.py, tests/test_flight_features.py. Snapshot excludes its subtree and final log/state appends, avoiding circular hashes. Task source changes attributed to current jnmonsanto request; inherited memory differences not reattributed.

## Flight code comments — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
Added explanatory comments/docstrings across first-stage flight implementation, tests and notebook. Executable ASTs unchanged for13 Python files/six notebook cells;140 tests passed,3 existing Docker checks skipped. Config/data/artifacts unchanged, original staging/flags preserved; no commit/push. Evidence: interactions/2026-10-25.md, L03-COMMENTS-20261025-13; checkpoint snapshots/2026-10-25-flight-comments-files.tsv.

Changed since implementation checkpoint: flight_app.py, docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/PROJECT_STATE.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md, laia_flights/api.py, laia_flights/contract.py, laia_flights/data.py, laia_flights/evaluation.py, laia_flights/features.py, laia_flights/model.py, notebooks/01_flight_features_baseline.ipynb, scripts/download_bts.py, scripts/train_flights.py, tests/test_bts_acquisition.py, tests/test_flight_api.py, tests/test_flight_features.py. No source additions/removals in this annotation task; snapshot precedes this final comparison append and excludes its own subtree.

## L03 feature analysis extension — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
Expanded the L03 flight notebook with all safe-variable violin/categorical plots, train-only H/BH-FDR/H-based eta-squared and categorical diagnostics, chronological inner-training univariate ROC-AUC selection, numeric PCA95/PCA2/LDA2 with retained categorical branches, and72 logistic/tree/forest configuration comparisons. Corrected real January2022/January2023 pilot:2000 rows per period,72 evaluated/no failures,45figures; source hashes match. Final test untouched.148 tests passed/3existing Docker skips. No stage/commit/push/remote publication/deployment.
See [protocol](../feature-engineering/L03_FEATURE_EXPERIMENTS.md), [pilot results](../feature-engineering/L03_PILOT_RESULTS_2026-10-25.md). Prior descriptions of PCA/LDA as deferred are historical. The full21-month development-sample run, uncertainty, final feature/model acceptance and one-time final testing remain pending.

EDA checkpoint compared to comments boundary: modified docs/feature-engineering/FEATURE_CONTRACT.md, docs/memory/CONSOLIDATED_CONTEXT.md, docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/OPEN_FINDINGS.md, docs/memory/PROJECT_STATE.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md, notebooks/01_flight_features_baseline.ipynb; added docs/feature-engineering/L03_FEATURE_EXPERIMENTS.md, docs/feature-engineering/L03_PILOT_RESULTS_2026-10-25.md, laia_flights/eda_plots.py, laia_flights/experiments.py, tests/test_flight_experiments.py. No removals observed in this scope. Snapshot precedes this final comparison append.

## Correlation matrix display — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Added a dedicated annotated training-only numeric Spearman heatmap immediately after distribution plots and before H-tests;21 notebook cells. Nominal codes/outcomes excluded; constants gray n/a; CSV/PNG saved. Fresh real pilot prefix executed/visually checked; downstream experiment cells byte-identical to prior source, no model rerun. Index/flags preserved; no commit/push.
Preview: ignored artifacts/feature-experiments-20261025-183433-039260/correlation-preview.ipynb and train-correlation-spearman.png. Prior72-run results remain historical unchanged model evidence.

Correlation boundary compared to prior EDA checkpoint: modified docs/feature-engineering/L03_FEATURE_EXPERIMENTS.md, docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/PROJECT_STATE.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md, notebooks/01_flight_features_baseline.ipynb. No source additions/removals in this task. Snapshot precedes this final comparison append.

## Project environment recreated — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
Explicitly authorized recreation completed: `.laia-venv` usesPython3.10.22 with71compatible packages from requirements-flight-dev.txt; full148-test suite passed/3existing Docker image-gated skips. Old verified standard nonsymlink `.venv` removed after replacement checks; new folder ignored inGit. Activation verified only in assistant child shell; external VS Code terminal/kernel still requires user selection/activation. Original index/flags preserved; no commit/push. Runtime folders excluded from checkpoint coverage.

Compared to last source checkpoint: modified .gitignore, docs/memory/HANDOFF_HISTORY.md, docs/memory/INVENTORY.md, docs/memory/PROJECT_STATE.md, docs/memory/REPOSITORY_STATE.md, docs/memory/interactions/2026-10-25.md, docs/memory/interactions/INDEX.md. Environment runtime addition/removal tracked metadata-only; snapshot precedes this comparison append and excludes snapshot subtree.

## Flight-stage commit/push proposal — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
Prepared exact53-file proposal `feat(features): add leakage-safe flight feature experiments` on model-feature-engineering to origin/model-feature-engineering, including pending session memory. Live ls-remote confirms develop6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0 and no destination branch; no fetch/merge. Approval pending under standing rules; index/flags untouched, no commit/push. See COMMIT_PROPOSAL_2026-10-25.md. Latest148-pass/3skip environment check reused after source-hash equality; data/environment/models/artifacts/credentials excluded.

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.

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

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

- 2026-11-07T16:34:17.742036+00:00 — jnmonsanto — MLflow implementation checkpoint: snapshots/2026-11-07-mlflow-implementation-{files,delta,git} capture local boundary; final repository-state append outside hash coverage. Source on approved isolated task worktree; original checkout memory-only dirty. Empty staging and Hflags preserved; no commit/push.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

- 2026-11-07T18:26:20.917711+00:00 — jnmonsanto: five-fold logistic-only selection/no thresholds implemented locally; 66 affected tests passed; Ruff/mypy/actionlint/ShellCheck passed. See integration guide and daily CV final verification.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Real-data feature-study checkpoint — 2026-11-07T19:09:19+00:00 — jnmonsanto

Live local observation: branch `codex/mlflow-actions`, HEAD `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; tracking `origin/develop`. Staging is empty and `git ls-files -v` reported no non-H index flags. The worktree remains dirty with existing concurrent changes; this continuation made memory/documentation updates only. No commit, push, source/workflow/config change, or new experiment execution. The completed notebook run and evidence are recorded in `PROJECT_STATE.md`, `INVENTORY.md`, and `BASELINE_FEATURE_STUDY.md`.

`git diff --check` reported trailing whitespace in existing transcript/terminal-output lines in `docs/memory/interactions/2026-11-07.md`; these raw append-only records were not normalized. Current file/Git checkpoints: `snapshots/2026-11-07-real-feature-study-{files,delta,git}.*`. The file manifest excludes snapshot recursion, ignored runtime/data artifacts, and the secret-bearing `docs/vm/vm-pws.txt`; the append-only interaction log is excluded from content hashing.

## Five-seed feature-study checkpoint — 2026-11-07T20:42:50+00:00 — jnmonsanto

Observed after all five runs: branch `codex/mlflow-actions`, HEAD `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, tracking `origin/develop`; 16 tracked dirty paths, 51 untracked, no staged paths, all tracked flags H. These changes include existing concurrent work and the documentation/memory updates recorded for this request. No source notebook or feature implementation was edited by this repeat. Ignored real-data evidence occupies five per-seed feature-experiment folders plus one aggregate folder; source notebook hash remains `327dddc9e64a082fa37704c38f5611782ade82f5f75307dfe787da37a7b3b321`. No temporary run directory remains. No commit/push or remote write.

Current snapshots: `snapshots/2026-11-07-feature-study-5seed-{files,git,delta}.*`. File coverage excludes ignored artifacts/data/dependencies, recursive snapshots and append-only interaction log; credential contents excluded. Comparison is against `2026-11-07-real-feature-study-files.tsv`.

## Detailed feature-study report — 2026-11-07T20:55+00:00 — jnmonsanto

Added `docs/feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md`; updated the baseline-study cross-reference and memory inventory/state/handoff/index. These are documentation and memory edits only. The pre-existing dirty implementation/workflow paths were not modified by this request. The ignored experiment artifacts remain local evidence, with SHA-256 values recorded in the report.

## Frozen baseline update — 2026-11-07T22:33:27+00:00 — jnmonsanto

Live branch/HEAD remain `codex/mlflow-actions` / `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local configuration/training/tests/Delivery now freeze `categorical_robust`; earlier MLflow and research work integrated without discarding other dirty paths. No staged work was present before implementation. No commit, push, fetch, remote setting/workflow dispatch or VM mutation. Scope checkpoint follows in `snapshots/2026-11-07-frozen-baseline-*`; it excludes credential contents and ignored data/dependencies.

## Research runner update — 2026-11-07T22:59:30+00:00 — jnmonsanto

Same branch/HEAD, no staged paths or non-H index flags; 26 dirty tracked and 69 untracked paths before new checkpoint bundle. New research modules/config/docs/requirements/tests; shared evaluator handles models without probability APIs; CI dev dependencies/cache updated. Earlier frozen-production settings preserved; original dirty work retained. Final full suite 589 passed/5 skipped, optional real local MLflow test passed. Scope snapshot follows in `snapshots/2026-11-07-research-config-*`. No commit/push/fetch/remote/VM operations.


## VM2 monitoring checkpoint A — 2026-11-08T15:39:23+00:00 — BrunoSuDu

Local branch `codex/monitoring-local-loop` at `878e04e2ac88ecd608e51a41a4c22b2c86706049`. Recent local commits `878e04e` (mount comparison), `11853e7` (monitoring), `6d67a06` (PR #22). Local remote-tracking main `e8e0189db89c8f2b58c122836461b59b6b183edc` matched live main in the GitHub read, and local origin/develop `093480d165e605e1b5867e4ecd9047d678f76113` shares that tree. No fetch or ref updates. Live deployment evidence is separate in the checkpoint record.

The [checkpoint A manifest](snapshots/2026-11-08-vm2-monitoring-a-final-files.tsv) was compared with [intake](snapshots/2026-11-08-vm2-monitoring-a-intake-files.tsv). Both cover 160 entries. The daily journal, interaction index, inventory, open findings and project state changed. No additions or removals within that coverage. This overview and the final journal append postdate the capture, and the snapshot directory is excluded. This is checkpoint monitoring. [Evidence](interactions/2026-11-08.md)


## VM2 monitoring checkpoint B — 2026-11-08T15:53:02+00:00 — BrunoSuDu

Local branch `codex/monitoring-local-loop` at `878e04e2ac88ecd608e51a41a4c22b2c86706049`. Current build used the archived Git objects for local `origin/main@e8e0189`, tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. No fetch or ref/index changes.

[Checkpoint B](snapshots/2026-11-08-vm2-monitoring-b-final-files.tsv) has 160 covered entries and compares to [checkpoint A](snapshots/2026-11-08-vm2-monitoring-a-final-files.tsv). The interaction log/index, inventory, findings, project state and overview changed, with no covered additions or removals. The B external export/image archive, generated snapshots and final log/overview writes are outside that capture boundary. [Build and validation evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


## VM2 repair and develop reconciliation — 2026-11-08T16:38:18+00:00 — BrunoSuDu

Observed current remote `develop` and `main` at `e8e0189db89c8f2b58c122836461b59b6b183edc`. Earlier fetched develop `093480d165e605e1b5867e4ecd9047d678f76113` is an ancestor, with identical tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. The manual ref move was reported by Bruno. The assistant fetched and verified it. The original branch `codex/monitoring-local-loop` remains `878e04e2ac88ecd608e51a41a4c22b2c86706049` and the first prepared branch pointer remains at `093480d`. Verified external backup of the nine original changed files.

The new branch `docs/vm2-monitoring-image-backfill-e8e0189` at fetched develop carries only the prepared append-only memory. No inherited contributor lines were replaced. The separate sparse worktree materializes instructions and memory, with the credential path absent. The proposed push destination was absent at the last read. No staging, commit, push or PR in this preparation.

The [backfill file checkpoint](snapshots/2026-11-08-vm2-monitoring-backfill-files.tsv) has 230 rows: 25 materialized tracked files and 205 paths represented by Git objects. Two secret-named paths are metadata only. Relative to the earlier B snapshot of the old branch, 148 paths are added, 78 removed from coverage and 53 differ in size or recorded hash. Those cross-branch/scope differences are inherited and carry no authorship inference. The new worktree's change set is six appended records and four new snapshots. Snapshot excludes its subtree and final daily/overview append hashes. [Interaction evidence](interactions/2026-11-08.md)


### Approved publication precheck — 2026-11-08T16:44:21+00:00 — BrunoSuDu

Task worktree HEAD `e8e0189`, ten approved memory paths only, 127 H and 205 S flags, zero staged paths. The original worktree has the same nine outstanding paths and is outside this publication. Live develop and main both at `e8e0189`; proposed remote branch and matching open PR absent at precheck. SHA-256 baseline from the existing backfill checkpoint is preserved. Final scope/hash validation will occur immediately before committing. [Interaction](interactions/2026-11-08.md)

## README audit checkpoint — 2026-11-08T17:15:50.624896+00:00 — jnmonsanto

Branch docs/intermediate-delivery-report, HEAD 760b4a3 (recent verified history: 760b4a3, 2799feb, e8e0189, 093480d, bddb71a). No staged changes, source/index flags preserved. Existing PROJECT_STATE/daily/INDEX edits retained; this exchange modifies README and memory only. [File checkpoint](snapshots/2026-11-08-readme-audit-files.tsv) compares current materialized tracked paths with prior VM2 backfill snapshot. Cross-scope differences are coverage observations, not newly authored changes. Active records metadata-only to avoid circular/outdated hashes; snapshot subtree, Git internals, ignored data/artifacts/dependencies/caches and secrets content excluded. No continuous watcher.

### Feature-analysis export documentation — 2026-11-08T17:18:23.195939+00:00 — jnmonsanto

Feature-export follow-up: same docs/intermediate-delivery-report branch; existing changes preserved, staging untouched. Scoped checkpoint `snapshots/2026-11-08-readme-feature-exports.tsv` shows README-only content change among inspected paths; source notebook/library/config hashes unchanged.

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Arrival-default boundary on docs/intermediate-delivery-report at760b4a3; source/config/test/doc edits and prior work remain uncommitted. Staging/index flags unchanged. Intake/final checkpoints compare206tracked non-memory/non-secret paths; 23 changed, no deleted covered files. Active records excluded from hashes. Full731passed21skipped plus targeted1passed; no remote state update.

### README arrival/API reconciliation — 2026-11-08T17:42:20.440056+00:00 — jnmonsanto

README-only follow-up on existing dirty docs/intermediate-delivery-report; existing implementation/docs preserved. Scoped readme-arrival-api checkpoint verifies only README changed among six inspected non-memory paths since arrival-default-final. No staging or remote operations.

## Memory synchronization — 2026-11-09T01:20:30.595236+00:00 — jnmonsanto

Memory synchronization observed branch docs/intermediate-delivery-report@760b4a3;55tracked changes at intake, index empty,no special flags. Local origin/develop760b4a3 and origin/main e8e0189 are cached refs only. Checkpoint242rows metadata-only for credentials/mutable memory;24selector-snapshot comparisons14changed,206arrival comparisons36changed,no previously covered path missing. Current source/config/README differ from earlier snapshots; no source/test modification or fetch in refresh. See REFRESH_2026-11-09.md.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

Report-only authoring boundary: all non-memory tracked/nonignored files covered by prior memory-refresh snapshot rehashed unchanged; added docs/report artifacts and mandatory memory/checkpoint only. Existing dirty implementation preserved; no staging/ref/source changes. Report source/PDF/ZIP hashes captured; compile auxiliaries and QA images outside repository.

2026-11-24 — dtoandre. Checkout inicialmente limpo em main ae95a2d (merge do PR #34), origin/main local no mesmo commit e origin/develop local em 32b6788. O repositório inclui treino temporal para atrasos de voos BTS, API por lotes, MLflow, quatro workflows e monitorização. A evidência de produção consultada é histórica. Relatório intermédio em docs/report/. Checkpoint: snapshots/2026-11-24-dtoandre-files.tsv.
2026-11-24T16:42:48.3014442+00:00 — dtoandre. Branch ativo feat/testes-validacao, upstream origin/feat/testes-validacao e referência remota verificada em 32b6788af5c28f74539ac93f39a9a220de8c4c96. Cinco caminhos de memória pendentes, nenhum staged.
2026-11-24T17:21:08.7035718+00:00 — dtoandre. HEAD, origin/develop e FETCH_HEAD em 9088ba196a7701e862f4eac747a1734479a547c9. Branch ativo dois commits à frente do upstream próprio. Cinco caminhos locais de memória pendentes.
2026-11-24 — dtoandre. Push confirmado de feat/testes-validacao para o branch remoto homónimo, até 9088ba1. Implementação permanece local e não commitada.
2026-11-24T22:35:11.3272722+00:00 — HEAD e upstream em 9088ba1 antes da publicação aprovada. 30 caminhos, índice inicialmente vazio, sem flags especiais.
2026-11-24T22:42:55.1960835+00:00 — dtoandre. Merge iniciado antes da sessão: HEAD 18c5d6e, MERGE_HEAD 9d4096d (PR #36). Três conflitos resolvidos; git ls-files -u vazio. Alterações de monitorização, serving e testes já integradas no índice preservadas. Sem commit de merge.


## 2026-12-03T21:09:49.211722+00:00 safe binary/Git checkpoint — José Nuno Monsanto

Local main/origin-main snapshot HEAD223b1a7b63f4698f396ca0635a7a8435ce70c7e2 unchanged; no fetch. Complete current .git byte/structure inventory in snapshots/2026-12-03-git-static-inspection.json:81files/1384objects, integrity checks passed, eight dangling trees preserved. Working index392stage0entries, no extended flags; no staging performed. Current and retired model artifacts fully inert-parsed; snapshots/2026-12-03-model-static-inspection.json and snapshots/2026-12-03-retired-model-static-inspection.json. All180outside-docs files unchanged versus previous checkpoint. Memory records remain locally modified/untracked, no commit/push. Coverage is bounded checkpoint inspection, no continuous watcher or execution/remote evidence.

## 2026-12-03T22:31:21+00:00 live checkout recheck — José Nuno Monsanto

Read-only status: local `main` at `223b1a7b63f4698f396ca0635a7a8435ce70c7e2`, tracking `origin/main`; status reports no divergence. The five-entry local log ends at the PR #39 merge. Four tracked modified paths are memory documents (`INVENTORY.md`, `OPEN_FINDINGS.md`, `PROJECT_STATE.md`, `REPOSITORY_STATE.md`); seven untracked paths are the current daily log and 2026-12-03 memory snapshots. No paths are staged. All 392 tracked index entries report `H`; no special flags were listed. No fetch or remote verification was performed. No source paths are changed. This checkpoint does not verify live deployments or remote state.


## Derived-feature ablation implementation — 2026-12-06 — José Nuno Monsanto

Implemented exhaustive nonempty compatible derived-feature subsets in
`laia_flights/features/ablation.py`, training configuration/schema expansion and
notebook finalist planning/export. Calendar representations of the same quantity
are mutually exclusive, aliases normalized, cyclic pairs/categorical vocabularies
atomic; whole-clock cyclic representations exclude overlapping hour/minute units.
Month and weekday can vary independently despite sharing FL_DATE. Rankings remain
exploratory and never prune this mode. Exact selected definitions travel in frozen
predictor/manifest and are checked by the existing release contract.

Notebook now supports LAIA_NOTEBOOK_EXPERIMENT; default release config/bundle
unchanged. New opt-in `configs/training/ablations/exhaustive.json` has no logistic
and proposes forest/XGBoost/LightGBM,4grid combinations each, all numeric/categorical/
cyclic alternatives.24candidates yield204799valid subsets,3071985seed/recipe runs
and199679220maximumfits. Existing135/676caps intentionally reject it before
subset expansion. No real-data training, publication or deployment occurred.

Validation:31focused pass/1optional skip; full suite766pass/22skip/20socket failures
in sandbox, then all20failed tests passed outside sandbox (combined786pass/22skip,
3existing QDA warnings). Whole-tree Ruff, mypy56sourcefiles, training schema/JSON
validation, dependency compatibility, original finalist contract and notebook
compile/output-preservation checks pass. Only synthetic test-owned predictors
were fitted/loaded. Test dependencies installed under /tmp, no repo dependencies
changed. See [guide](../model-development/DERIVED_FEATURE_ABLATIONS.md), new tests,
[interaction](interactions/2026-12-06.md) and derived-ablation boundary snapshots.
Changes are local/uncommitted; existing memory work preserved; no staged paths.


## Cyclic clock-component catalog extension — 2026-12-06 — José Nuno Monsanto

Explicitly requested follow-up implemented: automatic derived-ablation catalog
now includes cyclic_departure_hour/cyclic_arrival_hour (period24) and
cyclic_departure_minute/cyclic_arrival_minute (period60), with zero offsets.
Only added when cyclic clock encoding is declared; explicit custom catalogs and
legacy study recipes unchanged. Same-component encodings remain exclusive; hour
and minute may coexist; whole-clock cyclic excludes all separate components.
Catalog now28candidates/591871compatible nonempty subsets, superseding prior24/204799
counts. Opt-in3model grid requires8878065seed/recipe runs and577074420upper-bound
fits; existing135/676caps still reject before expansion. No real-data training.

Verification:36focusedtests passed/1optionalMLflow skipped in15.05s, independent
per-clock brute-force oracles and actual extraction of all four new candidates
(including midnight/2359 and separate hour/minute invariance); full tree Ruff,
mypy56sourcefiles, original finalist contract and scoped whitespace pass. Default
notebook.json/current frozen models unchanged. Docs/guide updated. Existing work
preserved; uncommitted, nothing staged; no commit/push/deployment. See today's
ADD-CYCLIC-CLOCK-PARTS interaction and cyclic-clock-parts checkpoint snapshots.


## PCA/LDA alternatives added — 2026-12-06 — José Nuno Monsanto

Opt-in configs/training/ablations/exhaustive.json now compares five representation
arms for every compatible subset: none; PCA numeric/all (95%training variance);
LDA numeric/all (up to2dimensions). Existing fold-local projection implementation
is reused; robust scaling retained. Numeric-only scopes retain categorical columns;
all scopes project the complete encoded matrix. No fitted transforms/labels from
validation or Q4 enter fitting. Invalid no-numeric candidates fail explicitly,
not silently replaced. Active release config/frozen artifacts unchanged.

591871subsets remain unchanged. Five representation arms increase upper bound to
44390325seed/recipe runs and2885371320classifier fits (2885371125outer/search+195
final); transform fitting is additional.135/676caps unchanged and verified to
reject before enumeration. No full-realdata training or protocol redesign.

Validation:89focusedpass/1optionalMLflow skip in41.63s plus2new inapplicable-scope
tests passed in0.67s (91unique focused pass/1skip). Tests cover exact per-subset
arm expansion,95%PCA/2dimLDA settings, no inference-time refit of projections/
scalers/vocabularies, trusted synthetic artifact serialization/API inference,
and logged failure for numeric-only projections on categorical-only subsets.
Whole-tree Ruff,mypy56sourcefiles,example schema and original finalist contract
pass. Guide updated; no commit/push/deployment. See ADD-PROJECTIONS daily entry
and pca-lda checkpoint snapshots.


## Joint chronological search implemented — 2026-12-06 — José Nuno Monsanto

Explicit validation.search_protocol joint is enabled in the opt-in exhaustive
experiment. It expands all feature/projection/model/grid combinations into fixed
candidates, evaluates5whole-date2022folds for each of5seeds and selects one complete
candidate per family by equal-fold/equal-seed CV. Fixed selectedparameters are
refitted for everyseed (15finalfits for3families),withoutinner/finalretuning.
January–September2023 remains frozen validation; Q4 isVM-only. CVscores are
selection evidence. Originalnestedprotocol is the omitted/default behavior for
legacyconfigs/bundles; active releaseconfig and frozenbytes unchanged.

Notebook andCLI sharefinalistexport; jointCLI rejects localtracking before network
setup and preservesoriginalexperimentJSON inmanifest. Sharedplanning counts
expandedfixedcandidates,0inner/0finalsearch and per-family/seedrefits; directlegacy
run_training rejectsjoint. Earlyfullgridguard counts591871subsets*5arms*12model/
parameterchoices*5seeds=177561300runs;887806500foldfits+15final=887806515upperfits.
Caps135/676notraised. All28candidates,encodingexclusions,PCA/LDA alternatives and
fiveseeds retained. Caching,resume,parallelworkers remain futurestages.

Evidence:fullsuite809passed/22skipped/3knownQDAwarnings in130.44s; afteradditional
VM-inference-only assertion/CLItracking/inactiveinnerfold checks,jointmodule
11passed in4.49s. Synthetictraining observesexact255fits withfixedparams across
seeds,2022onlyfits,2023validation andfullmanifest/API/syntheticQ4roundtripwithout
VM-sidefits. Whole-treeRuff,mypy56files,trainingJSON/schema,originalfrozencontract,
notebookcompile/outputpreservation and8Markdownfileslocallinks pass. README,
notebookguidance,usage0/1/2,modeldevelopment0/ablationguide,Delivery7/commissioning8
updated; historicalevidence retained. No actualBTSrun,remote/VMwrite,commit/push.
See IMPLEMENT-JOINT-SEARCH dailyentry and joint-search checkpointfiles.


## Leakage-safe training caching implemented — 2026-12-06 — José Nuno Monsanto

Added laia_flights/cache.py with a bounded, run-scoped LRU of internally produced
serialized payloads. Each read returns isolated state. Deterministic extraction
is reused by batch and atomic derived feature across subsets, after retaining
full-profile validation. Equivalent fold-fitted encoding/scaling is reused
across PCA/LDA alternatives; exact subset/fold projections and prepared matrices
are reused across models/parameter settings. Held-out transforms are keyed to
the fitted-state fingerprint and input contents; no held-out fitting occurs.

Preparation keys bind ordered raw training records, labels, seed, feature
contract, transform settings and source/Python/library identity. LDA binds the
labels actually supplied; caller mutations cannot poison another candidate.
Separate chunked-training/prediction extraction identities retain batch limits.
Cached and uncached predictions/probabilities agree in synthetic tests; exported
predictors work outside the cache context and contain no cache object/path.

Opt-in exhaustive JSON enables resources.cache:128MiB payloads/256entries. Omitted
or disabled cache preserves uncached behavior. Successful local exports write
cache.json counters; standalone summaries also include them. LRU eviction and
oversize bypass preserve execution. Payload budget is not total RSS. Caching
lasts one run and reads no disk-cache files; resume/parallel workers remain
pending. All feature combinations/arms/seeds and887806515classifier-fit upper
bound remain unchanged;135/676caps still block full training.

Final full suite832passed/22skipped/3knownQDAwarnings in126.19s. Focused cache/joint/
model suite97passed during development, plus final base-label-key check1passed.
Whole-tree Ruff,mypy57sourcefiles,training JSON/schema,originalfrozencontract,
scopedwhitespace and7Markdownlocallink checks pass. Updated README/currentguides,
new tests/training/test_training_cache.py and joint-export cache-report assertion.
No actual BTS experiment/speedup benchmark, dependencies, release model changes,
remote/VMwrites,commit/push. See IMPLEMENT-TRAINING-CACHE daily entry and cache
checkpoint files.

## Verified joint-search resumability — 6 December 2026

Requested by José Nuno Monsanto; implementation local/uncommitted on
`feat/model-training-configuration`. Opt-in exhaustive JSON enables
`resources.checkpoint.enabled`; only local joint export supports it. CLI
`--resume` or notebook `LAIA_NOTEBOOK_RESUME=1` plus original explicit output
continues an owned directory. SQLite WAL/FULL stores checksummed JSON fold,
refit and validation outcomes; atomic content-addressed model publication and
SHA checks precede any model load. OS locks reject concurrent writers and die
with the process. Strict config/features/input-path+bytes/source/runtime and
sampled-population/fold identities reject incompatible continuation. Unfinished
or corrupt task/artifact work is recomputed; complete valid work is reused.
Failed/inapplicable folds stay terminal and cannot win. Memory cache restarts
empty, so no fitted PCA/LDA transform crosses folds. Full planned-workload caps,
all591871subsets/projectionarms/fiveseeds and887806515fitupperbound unchanged.
Task attempts, completed records and invocation classifier attempts are distinct;
hard termination can leave incomplete session counters/staging evidence.
See [resumption protocol](../model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training)
and daily `EXCHANGE-20261206-IMPLEMENT-RESUMABILITY`. No full BTS run, distributed
workers, exhaustive-scale storage/runtime benchmark, commit, push or remote/VM
write. Focused interruption/recovery tests12pass; final full-suite evidence follows.

Final resumability validation (2026-12-06T16:34:02.199797+00:00, José Nuno Monsanto): full843passed/22skipped/3knownwarnings; all12focusedresume tests passed including extraCLIcase after fullcollection. Ruff, configuredmypy58files,7experiment+featureschemas, frozenbundlecontract and scopedwhitespace checks passed. Notebook training cells compile. No actual BTS training/commit/push. Final checkpoint: `snapshots/2026-12-06-training-resume-{files.tsv,delta.tsv,git.txt}`.

## Bounded parallel execution and optional GPUs — 6 December 2026

José Nuno Monsanto authorized local implementation; dirty work preserved on
`feat/model-training-configuration`, HEAD1f698fa, nothing staged. Added
`training/execution.py` and `training/parallel.py`: spawned per-seed fold pools,
CPU/thread and parent/worker RAM admission, cgroup-v2/affinity detection, bounded
outstanding jobs, private caches, parent-only checkpoint writes, deterministic
aggregation and interruption settlement. Workers monitor parent sentinel. Shared
GPU semaphore allows one active accelerator fit. Optional auto mode probes
XGBoost/LightGBM GPU builds and falls back to CPU; forest/extraction/PCA/LDA stay
CPU. Physical fallback attempts consume budget, separately from diagnostic
probes. CPU-portable exported settings retain no pool/journal/cache/lock.
Resolved backend/thread identity binds resume; current available workers may
shrink without changing declared policy. RAM reservation is admission, not a
hard RSS/VRAM cap; GPU contexts and parent candidate/report catalog still cost
memory. No exhaustive-scale resource/speedup benchmark exists.

Exhaustive config requests2workers/1thread,CPUbudget2,total4GiB,parent/worker1GiB,
autoGPU,LightGBMCUDAdevice0. All591871subsets,5projectionarms,5seeds and model
grids retained; base887806515fits plus591871010possibleCPUretries give
1479677525auto-attempt upper bound. Existing caps not raised; default release
config/frozen bundle unchanged. Docs/README/notebook/tests updated. Installed
booster capability probes selected CPU; actual GPU training/artifact transfer
and speedups require hardware verification. No dependencies installed, actual
BTS training, remote/VMwrites, commits or pushes. See ablation guide and daily
`EXCHANGE-20261206-PARALLEL-GPU`. Firstfull854pass/22skip; final regression follows.

Final parallel/GPU evidence (2026-12-06T16:51:43.433769+00:00, José Nuno Monsanto): full856passed/22skipped/3knownwarnings in160.73s; focusedparallel12pass; Ruff/mypy60files/7experiment+featureschemas/frozenbundlecontract/notebookcompile+outputpreservation/8guideslinkcheck/scopedwhitespace pass. No realGPU/BTSrun or dependencies/remote/VMwrites/commit/push. Snapshot `snapshots/2026-12-06-parallel-gpu-{files.tsv,delta.tsv,git.txt}` compares training-resume boundary; active memory sampled before final log.

## Real BTS benchmark — 6 December 2026 — José Nuno Monsanto

Downloaded verified2022-01/04/07/10 official archives (112808091compressedbytes,
109columns), reservoir10000seed42 from2194683eligible-valid/2261648raw rows.
No2023/Q4testdata. Machine i9-9900K8physical/16logicalCPU,~62.7GiBtotalRAM.
Ninecases330foldfits/no failures; productioncache/journal/worker flow. Recommend
8workers×1thread dedicated boundedruns or4×1lighter; portable2×1default unchanged.
Fixed30fold workload66.53s1×1,19.82s4×1,15.02s8×1(repeat14.77s),peakRSS2.13GiB.
Uniform12validsubsets across12family/gridentries/5arms,60folds:26.63s4×1,
17.24s8×1; all60checksums match. All30stressresults match1vs8workers too.

Conditionalbase887806515fit estimates8.08years uniform8×1 vs~14yearsstress8×1;
scenario8–14years,NOTconfidencebounds/guarantee. Currenteagerfullcatalog/report
retention also infeasible:1000candidateallocation24.49MB implies~810GiBcatalog;
uniformfoldpayloadmean116.8kB implies~104TBrawJSON;stresssample~2.09PB.
These are limitedsampleextrapolations; memory/diskbarriers stand evenbeforelong
fitrun. Needstreamedcandidate/aggregate state andcompact/deduplicatediagnostics,
preservingvalidcombinations; notimplementedbythisbenchmark. GPUunusablefrom
currentenvironment; noGPUbenchmark/install/driverchange. CPU profilebudget12GiB,
parent2GiB,worker1GiB is forboundedstudies, notfulleagercatalog.

Evidence: [benchmark report](../model-development/benchmarks/2026-12-06/REPORT.md),
rawresults/protocol/verificationJSON and machineexecutionfragment alongside.
Ignoreddata/raw/bts partialmanifest andartifacts/benchmark-2026-12-06 retainlocal
ZIPs/population/journals/harness/logs. Not a complete21monthrelease snapshot.
README/currentguides/memoryupdated; source/config/testhashes unchanged from
parallelGPUboundary. No fullsearch/finalexport/newsoftwaretestclaim, remote/VM
write,dependencyinstall,commit/push. See EXCHANGE-20261206-BENCHMARK dailyrecord.

## Staged search implemented — 6 December 2026 — José Nuno Monsanto

Newconfigs/training/ablations/staged.json selectsforest/XGBoost/LightGBM;
all14families includinglogistic remainselectable via versioned sourcedcatalog
configs/training/policies/model-baselines.json. Newtraining/baselines.py and
training/staged.py:500sampledpairs/model,50promotions,5survivors,40uniqueparameter
trials in10trialbatches(30trialfloor/3stalebatches/0.002cumulativegain),10local
featurechecks,3recipes×5folds×3seedconfirmation,5finalrefits/model. No fullcatalog
materialization. CompactmetricsomitGaussianmatrices/subgroupduplication.
Existingparentjournal/privatecaches/boundedworkers reused;scopedpopulations,
baselinehash andselection.json-boundmanifest protectresume/export. Validationdates
requiredpreflight,2023labels sampledonlyafterfreeze. Fivefinalclassifiersshareone
2022trainingreservoir, varyingclassifierseeds. Data caps2000screen/10000later,
NOTallrawBTSrows; treeiterationsbounded,search-batchplateauonly. Legacy/default
releaseconfigs/frozenbytes preserved.

CPUplan2442seededcandidateevaluations,4350fitcap(1500screen/450promote/1800tune/
450recheck/135confirm/15final),plus15heldoutinferenceevaluations. OptionalautoGPU
needs7250cap;configuredCPU8workers×1thread,12GiBadmission,parent2GiB/worker1GiB,
128MiBprivatecaches. Actualrunsmaylowerthroughpruning/duplicates/checkpoints.

Fullsuite868pass/22skip/3knownQDAwarnings170.53s;final14stagedtests14.29s after
missing-validation-datepreflight;targetedworkflow19pass. Ruff/mypy62files,
8experimentschemas/oldfrozencontract/notebookcompile+outputpreservation/11guide
locallinks/scopedwhitespacepass. NewCIglobvalidatesablationJSON. Pilot447attempts
including15refits241.63s,0failedfoldrecords,peakRSS1.87GiB/PSS1.43GiB,
meanfoldJSON1774bytes. Stageweighted4350budgetpredicts31.39minsearch/refits;
allow45–90minendtoendafterinputsavailable,withunmeasured21archiveIO/validation
andselection-widthuncertainty. Downloadsadditional. Notafullconfiguredrun or
releasevalidation/GPU/allrawdatasetbenchmark.

See [implemented protocol](../model-development/STAGED_SEARCH.md) and
[staged pilot](../model-development/benchmarks/2026-12-06-staged/REPORT.md), plus
EXCHANGE-20261206-IMPLEMENT-STAGED. README/notebook/currentguides/memoryupdated.
No dependencyinstall,remote/VMwrite,commit/push. Localuncommittedchanges remain
onfeat/model-training-configuration,HEAD1f698fa;priorworkpreserved.

## Validation-seed handoff implemented — 6 December 2026 — José Nuno Monsanto

Staged experimentselection.seed_policy=best_validation. Localrunretains5weights/
scores/configurations per family,mean/std andselectedseed/hashpointer. Ranking
validationmacroF1,delayprecision,severerecall,lowestseed beforeQ4. All5evaluatedon
same2023population; feature/parameterchoicesremain2022only. Newversion3manifest
all_membersfullscope plusimmutablevm-candidates/<id> selected_onlyscope:3weights,
all5auditmembermetadata/family,selection/validationJSON. CLIs/notebookprintthe
transferpath; transferonlythatdirectory,archivefullrun. Verifierrecomputeswinner/
summary/hash/configlegalitywithoutloadingmodels;oldversion2bundlesunchanged.

VMtestsonechosenartifact/family,neverretrains/switchesseedafterQ4,deploysactual
winningseed/hash/config. MLflowcodelogsq4_selected,eachcandidate'sseed/hash,
all5validationmetrics+mean/std/fullJSON,registersexactwinnerthrougholdgates.
NoactualMLflow/VMwriteperformed. Explicitreviewed--experiment supportedbyVM/
verifier;oldreviewedreleaseconfigandfrozenbytespreservedpendingnewbundleadoption.
Journaledselectionevidence/canonicalatomicJSONkeepresumebundleidentitystable;
missingthinweightsrepairfromfullrunwithoutnewfits. Caching/workerlimitsretained.

Fullsuite878passed/22skipped/3knownQDAwarnings197.90s. Focusedpolicy/staged/resume
33pass46.75s;newCLIcaseincludedinfullrun. Ruff,mypy64files,8experimentschemas,
oldfrozencontract,notebookcompile/outputpreservation,10guidelinks/workflowYAML/
scopedwhitespacepassed. 4350CPUfitcap/2442evaluations/15validationevaluations
unchanged;VMcandidateartifacts3. No realtraining/VMtransfer/MLflowregistration,
commit/push. Syntheticfixture/faketrackingvalidationonly. Q4winnerselectionremains
selectionevidence;noindependent-final-testclaim. Seeimplemented
../model-development/VALIDATION_SEED_HANDOFF.md andIMPLEMENT-VALIDATION-SEED-HANDOFF
interaction. Allchangeslocaluncommittedonfeat/model-training-configuration,
HEAD1f698fa;priorworkpreserved.

## Full staged run checkpoint — 6 December 2026 — José Nuno Monsanto

Local branch `feat/model-training-configuration`, HEAD `1f698fa`; prior dirty work preserved, nothing staged and no special index flags. Checkpoint `snapshots/2026-12-06-staged-full-run-{files.tsv,delta.tsv,git.txt}` covers 309 files, with 16 changed paths versus validation-seed-handoff (6 additions, 10 modifications). No removals. Hidden files included; credentials metadata only; ignored data/model artifacts and snapshot files excluded. This is a work-boundary checkpoint, not a continuous watcher. Active memory sampled before final recording. Full experiment completed and bundles verified; see ../model-development/experiments/2026-12-06-staged/REPORT.md.

Delay-analysis checkpoint — 6 December 2026 — José Nuno Monsanto: snapshots/2026-12-06-delay-performance-analysis-{files.tsv,delta.tsv,git.txt}; 312 covered files, 11 changes (3 additions, 8 modifications) versus staged-full-run, no removals, no staged files or special flags. Branch feat/model-training-configuration, HEAD1f698fa. Prior work retained; ignored artifacts excluded, credentials metadata-only. No continuous watcher. Active memory sampled before final recording.

Encoding-design checkpoint — 6 December 2026 — José Nuno Monsanto: snapshots/2026-12-06-encoding-design-{files.tsv,delta.tsv,git.txt};313coveredfiles/8changes(1addition,7modifications)/0removals versusdelay-performance-analysis. No stagedfiles/specialflags;branchfeat/model-training-configuration,HEAD1f698fa. Narrative design/memory only, no source/config/model changes. Secretsmetadataonly,ignoredartifacts excluded; checkpoint notcontinuouswatcher. Active memory sampled before final recording.

Encoding-feasibility checkpoint — 6 December 2026 — José Nuno Monsanto: snapshots/2026-12-06-encoding-feasibility-{files.tsv,delta.tsv,git.txt};313files/7modifiedpaths/0additions/0removals versusencoding-design. No stagedfiles/specialflags;branchfeat/model-training-configuration,HEAD1f698fa. Analysis/doc/memoryonly;ignoreddata/artifacts excluded,credentials metadata-only,active memory sampled before final recording. No continuouswatcher.

Compact-encoding-budget checkpoint — 6 December 2026 — José Nuno Monsanto: snapshots/2026-12-06-compact-encoding-budget-{files.tsv,delta.tsv,git.txt};313coveredfiles/8modified/0added/0removed versusencoding-feasibility. No stagedfiles/specialflags;branchfeat/model-training-configuration,HEAD1f698fa. Narrative proposals/memory only, no source/config/model changes. Secretsmetadataonly,ignoredartifacts excluded; checkpoint notcontinuouswatcher,active memory sampled before final recording.

## Compact implementation checkpoint — 6 December 2026 — José Nuno Monsanto

Local branch `feat/model-training-configuration`, HEAD `1f698fa`; existing dirty work preserved, nothing staged and no special index flags. Checkpoint `snapshots/2026-12-06-compact-implementation-{files.tsv,delta.tsv,git.txt}` covers319files/38changes versuscompact-encoding-budget (6additions,32modifications,no removals). Five additions are this implementation; empty `.editorconfig` is an unrelated newly detected file of unknown provenance, preserved unchanged. Hidden source included; credentials metadata-only; ignored datasets/model artifacts/dependencies and snapshots excluded. No continuous watcher. Active memory sampled before final recording. Final906passed/22skipped, lint/types/configs/notebook/frozencontract checks passed. No realcompactrunorremoteoperation.

Compact run-guide checkpoint — 6 December 2026 — José Nuno Monsanto: snapshots/2026-12-06-compact-user-run-guide-{files.tsv,delta.tsv,git.txt};319files/6modified/0added/0removed againstcompact-implementation. Source/config/data unchanged; onlymemory/handoff work. Branchfeat/model-training-configuration,HEAD1f698fa,0staged/0specialflags. No actualrunlaunched; suggestedoutputunused. Credentialsmetadataonly/ignoredartifacts excluded;active memory sampled beforefinalappend,notcontinuousmonitoring.

## Completed compact comparison checkpoint — 6 December 2026 — José Nuno Monsanto

`snapshots/2026-12-06-compact-comparison-{files.tsv,delta.tsv,git.txt}`:326coveredfiles/25changedpaths(7newreport/evidencefiles,18modified),no removals versuscompact-user-run-guide. EverychangedpathisREADME/docs/memory; trainingcode/config unchanged. Branchfeat/model-training-configuration,HEAD1f698fa,nostagedfiles/specialflags;prioruncommittedworkpreserved. Credentialsmetadata-only;ignoredrawdata/modelartifacts excluded;theircompletion/hashverificationrecordedseparately. Active memory sampled before final recording, no continuous watcher.

## Report synchronization checkpoint — 2026-12-11T05:42:17.946673+00:00 — José Nuno Monsanto

The [limited 12-path checkpoint](snapshots/2026-12-11-report-sync.tsv) covers nonsecret report evidence only. Existing unstaged/untracked implementation remains preserved; no staged changes or special index flags were observed. Current branch/HEAD remain feat/probabilistic-delay-features / 264dc08. This task changes memory/report guide only locally and the authorized live Overleaf document. No full-tree or continuous monitoring claim.

## Overleaf artifact download — 2026-12-11T09:56:55.917524+00:00 — José Nuno Monsanto

Report-only synchronization preserved existing dirty implementation and index flags; no staged paths observed before writes. HEAD 264dc08 on feat/probabilistic-delay-features. Report artifact hashes are in docs/report/source-manifest.tsv; original bytes remain in archive/2026-11-09/.

## Lifecycle report revision — 2026-12-11T11:09:02.761750+00:00 — José Nuno Monsanto

Report-only artifact and evidence hashes are recorded in [the checkpoint](snapshots/2026-12-11-report-lifecycle.tsv). Existing implementation edits and report archives were preserved. No Git mutation or release action.
