# Operational cascade work plan

Requested by José Nuno Monsanto on 10 December 2026. Preserve existing
models and the frozen research source contract. This is implementation
tracking, not evidence that the cascade is ready to train or deploy.

## Seed-enabled local continuation — 11 December

The local adapter can use a separate checksum-verified SQLite seed without
inserting synthetic predictions or labels into the monitoring ledger.
Candidate-report, feature-configuration and airport-timezone identities
must match; the persistent operational database records the seed hash and
activation time and refuses an unseeded restart after binding. Seed bytes
are checked during history lookup. The builder admits only development
dates through a 2023-10-01 cutoff and uses explicitly simulated outcome
availability. The optional Q4 evaluator seed is verified separately and
does not relax its existing full-run DVC checks. Synthetic tests cover
time boundaries, mixed dates, alias guard, row limit, integrity, activation,
monitoring isolation and chronological seeded inference.

The previous exported container archive predates this adapter. A new image
must be built and verified; the Compose seed override is local preparation
only. An October seed is not recent history for January production. Seed
build/lookup performance, populated-history latency, safe retention,
the direct Delivery/Staging/Deployment chain and real monitoring transport
are not established. Q4 has been examined before and is not pristine.
The [README](../../README.md#reproducing-studies-and-preparing-history)
documents local entry points and the deployment boundaries.

After VM1 DVC permissions were repaired, the previously authorized
candidate-only push succeeded and DVC reported the candidate cache and
remote in sync. The candidate pointer remains untracked in Git. Local CI
now pulls this candidate for the no-fit smoke test only on trusted `develop`
pushes; pull requests use a synthetic candidate. This DVC-backed CI path
has not run on the runner. The Q4
DVC cloud status reported its files as remote-only; no Q4 data was pulled.
The local DVC-backed Q4 workflow now accepts the independently verified
October seed and prepares release evidence. It is now connected to Delivery
in local workflow code but remains uncommissioned. After José's approval,
the October seed was transferred to VM1 and its checksum verified; the
repository seed and results variables are configured. Runner access and
capacity for the full evaluation remain unverified.

José selected the GitHub bootstrap route and a January 2024 replay on
11 December. The local Q4 workflow now prepares a checksum-verified January
seed from the existing evaluation ledger, filtering both arrivals and
simulated callback availability strictly before 1 January UTC. It hashes
the checkpointed ledger, binds the seed to the Q4 report and candidate,
and retains the seed on the runner rather than uploading individual flight
data. Synthetic tests cover the cutoff, input tampering and seeded reads.
The exporter does not refit or rerun predictions and has not run on real Q4.

The live default branch is `main`; its Delivery and Deployment workflows
were manually disabled with José's approval on 11 December, while Staging
remains active. Disabling automation does not itself stop an existing
service. The new Q4 workflow is not present on `main`; it must exist on the default branch before manual
dispatch, while evaluation is restricted to the reviewed `develop` commit.
The eventual candidate pointer, CI, Q4, Delivery and Staging code must be
reviewed together before Q4 is run: the release checks bind evaluation and
CI to the exact source SHA and tree. The old Delivery, Staging and
Deployment implementations do not operate the cascade and must not be
re-enabled for it.

This route does not authorize GitHub writes, commits, pushes, workflow
dispatch or further runner configuration or seed transfer. The January seed has not
been generated or provisioned to either environment; Q4 completion time
and production latency have not been established.

The locally built October seed contains 550,398 events and passed an
independent SQLite integrity and checksum check after its builder reported
a temporary cleanup error. The cleanup implementation was changed and
tested on the same filesystem, but the full build was not rerun. In an
isolated container with the real frozen candidate, one synthetic flight
and that seed returned HTTP 200 in 72.636 seconds at one CPU and a 3 GiB
memory limit. This exceeds the 30-second target and is not a 1,000-flight,
Q4 or target-VM benchmark. Do not mark the seeded service deployable.

The local [direct Q4 workflow](../../.github/workflows/6_operational_direct_q4.yml)
uses the reviewed Git candidate and an independently trusted manifest of all
three archive checksums instead of DVC. It requires separately provisioned
runner paths and a reviewed seed hash, verifies data before and after the
no-fit evaluation, and has not been dispatched or commissioned. On
success it uploads the aggregate report and source/run-bound evidence.
The DVC Q4 workflow now feeds the local Delivery admission path; the
direct-manifest workflow does not. José chose to require complete Q4 before Staging and main
deployment. The old
DVC-backed Q4 workflow remains available. The direct path does not integrate
Delivery, Staging or Deployment, prove actual Q4 provenance or overcome the
latency and retention gates; its eight-hour timeout may be insufficient.

## Local release-chain integration — 11 December

The local DVC Q4 → Delivery → Staging → main Deployment jobs bind the
candidate, Q4 evidence, CI/source identity, January seed, MLflow version
and image digest. Legacy jobs are disabled locally. The rollout checks an
isolated seeded prediction, persistent state and image identities before
replacing API and shipper, and attempts rollback if the rollout fails. A
running shipper and readable queue do not prove receiver delivery. MLflow
alias failure after rollout fails the workflow without automatic rollback.
The required runner variables, separate production seed provision, bootstrap
ordering and outstanding safety gates are listed in the
[README](../../README.md#local-operational-cascade-release-path).
These uncommitted changes have not run against GitHub or the VMs.
Remote Delivery and Deployment are disabled; enabling either requires
separate authorization. The reviewed operational Delivery workflow must be
enabled before Q4 completes so its completion can trigger Delivery;
Deployment must be enabled before the authorized main promotion.

1. **Shared feature semantics.** Implement and test receipt/date-isolated
   arrival priors and request-bounded schedule/departure context. Do not
   treat partial request schedules as a complete airport schedule. Handle
   missing inputs, unknown airports/timezones, repeated identities and
   same/future-day outcomes without introducing labels into predictors.
2. **Day-ordered replay.** Index complete development schedules and usable
   outcomes, create chronological request batches without filtering
   schedules by outcome, simulate callbacks after the last request flight
   date and arrival, and share the serving feature calculator. Bound memory,
   source rows and compute; preserve source/config/timezone hashes and
   explicitly record simulation limitations.
3. **Local train and validation.** Select natural-prevalence chronological
   train, calibration, decision and January–September 2023 validation
   populations; fit exactly one LightGBM/CatBoost cascade with calibration.
   Run bounded 10%/50%/100% coverage sensitivity checks without fitting
   additional cascades. Exclude Q4 locally and respect the approved 48-GiB
   address-space ceiling. The original four-hour cutoff was superseded for
   the continuation after it interrupted replay. Persist reproducible
   metrics, model and provenance.
4. **Store, serving and monitoring.** Persist request inputs, predictions,
   and delayed outcomes transactionally with idempotent retry/conflict
   handling and `live`/`sandbox` isolation. Join `/labels` by request and
   position, calculate the same features as replay and retain monitoring
   and error reporting. Verify nulls, unseen values, cold starts, out-of-
   order events, duplicate requests and 1,000-row/30-second behavior.
5. **Frozen VM Q4 path.** Define trusted model/runtime/source hashes and
   DVC lineage, then adapt a no-fit VM test path for the exact frozen
   candidate and Q4 population. Keep Q4 test evidence separate from
   training and model selection. Q4 has been used in prior project work,
   so it is not a pristine independent holdout. Publication, VM transfer
   and deployment retain separate authorization requirements.
6. **Verification and history.** Exercise synthetic end-to-end replay and
   serving, frozen compatibility, no-fit CI and the actual container. Test
   resource and latency limits, document coverage and safety limitations,
   and update the [development history](PROJECT_EVOLUTION_SINCE_PR_52.md)
   and project memory. Preserve any pre-existing worktree changes.

## Current progress

The authorized local run timed out at its four-hour deadline on 11 December
while replaying features. The last logged flight date was 24 September
2023. Fitting and validation did not start, and no completed candidate or
run report was observed. On José's request, a separate recovery pipeline
started at 01:57 UTC without a deadline, preserving partial output. It
verified source and target evidence and reconstructed overlap; recovery
and training completed at 02:12:56 UTC.
Recovered partition counts are 200,000/10,000/10,000/10,000 and all three
coverage scenarios contain 101 rows. On 10,000 2023 validation flights,
accuracy was 0.7662, macro-F1 0.3514, and all 755 severe cases were missed.
Do not deploy this candidate. See the
[recovered-run report](experiments/2026-12-11-operational-recovery.md). The
original operational source hash at startup and exclusion counts were not
persisted and are recorded as provenance limitations.

The operational package now includes BTS adaptation, request-bounded
features, replay, callback ingestion and a local cascade training path.
Replay requires schedules independently of outcome eligibility. A no-fit
33-day benchmark processed 570,998 source rows and 100 targets in 121.77
seconds with 1,385 MiB peak RSS; it is not a full-run estimate. A synthetic
cascade passed a 1,000-row API test locally. The authorized real local run
started at approximately 21:50 UTC on 10 December 2026; its output is
`../../artifacts/operational-local-2026-12-10/`. At 21:50:28 it was
replaying 1 January 2022; no fit or validation result was yet available.

The local orchestrator limits child-process virtual address space using
`RLIMIT_AS`, not measured physical RSS, and enforces a four-hour maximum
deadline for its replay and training subprocesses. Replay and serving
share feature assembly; synthetic parity and fallback tests pass. The
standalone inference API stores predictions, callbacks, monitoring events
and an arrival-time index in one SQLite database. Its loader requires an
independently trusted report hash before loading a model. These components
are not yet wired into Delivery. A trusted DVC release, retention policy,
real-data Q4 inference, Delivery integration and 1,000-row latency with a
populated history on the VM remain unverified. An inference-only Q4 runner
and a chronological synthetic test exist; full runs require a clean DVC
target and a trusted candidate report hash. The manually dispatched
`../../.github/workflows/5_operational_q4.yml` is an unexecuted
inference-only path; it requires `develop`, an independently trusted
report SHA-256, the candidate DVC pointer, DVC 3.67.1 and a preconfigured
absolute persistent `LAIA_Q4_RESULTS_DIR` on the self-hosted runner.
The runner's DVC remote access and matching runtime must be configured and
verified separately. It does not publish artifacts or change Delivery.
Dispatch and transfers still require explicit authorization. Do not treat
the candidate as deployable.

The separate operational image uses a single Gunicorn worker and requires
the candidate and monitoring database as external mounts. Its build
context is generated from an explicit runtime allowlist; no model, data,
docs or credentials are copied into it. CI builds the image, checks that unconfigured startup fails, and runs an
unfitted synthetic candidate through a 1,000-row request and callback
restart check, without fitting or publishing. A successful start also
requires the exact Python and package
versions recorded in the candidate report, matching source and timezone
hashes, and a writable persistent database directory for UID/GID 10001.
The image has not yet been verified with the actual candidate, the VM
volume configuration or concurrent evaluator traffic. A local synthetic
empty-history 1,000-row container request took 0.094 seconds; a separate
synthetic 100,001-event history took 12.94 seconds. Neither result proves
the 30-second limit on the VM or with a realistic production model. A
500,001-event synthetic check using a 64-MiB container `/tmp` failed with
HTTP 503: SQLite reported `database or disk is full` during the history
query. With a 1-GiB `/tmp`, the same-sized batch completed in **65.439
seconds**, exceeding 30 seconds. This is a deliberately concentrated
synthetic history, not a VM or real-model measurement, but demonstrates
that neither the temporary-storage setting nor latency is production-ready.
The history features include global smoothing, so filtering unrelated
routes without proving exact equivalence would change model inputs.
Preserve the active run's source identity; optimize only with feature
parity, provenance and populated-history validation.
Use a single serving process for now; multi-worker ordering has not been
established.

An isolated prototype in
`../../scripts/deployment/operational_history_prototype.py` avoids the
SQLite wide-row temporary sort by sorting bounded history in memory. It is
not wired into serving, Q4, the image or Delivery. Initial tests compare
the ordered rows and resulting features with the original implementation,
including receipt/event boundaries and mode isolation. In a local
500,001-event synthetic container check with 64 MiB `/tmp`, it returned
1,000 predictions in 65.388 seconds with peak process RSS 2,363.5 MiB.
This avoids the earlier temporary-storage failure but does not meet the
30-second target. Concurrent writes, deployment provenance, realistic
histories and the actual candidate still require independent verification.

An additional isolated decoded-event cache prototype is not wired into
serving. On the same concentrated 500,001-event synthetic history, its
raw-row path took 57.186 seconds to decode cold and 17.379 seconds warm
for history reading, decoding and 1,000-row feature assembly, excluding
model inference; peak process RSS was 1,901 MiB. A separate 100,001-event
case matched the original event lists and all 1,000 feature rows exactly.
These are not end-to-end or VM measurements. Cold-start latency remains
over budget, and bounded cache eviction, concurrent updates, retention,
memory limits, provenance and actual-candidate inference remain release
blockers. Do not integrate the prototypes during the source-hashed run.

For a 100,001-event synthetic scan with capacity 50,000, the original
bounded LRU re-decoded every event on a repeat (12.269 seconds). A revised
isolated prototype retains batch-start hits even when earlier misses evict
them; the repeat re-decoded 50,001 events in 6.997 seconds with identical
event results, versus 12.641 seconds cold. Peak process RSS for this
revised check was 518.9 MiB. These are decoding-only timings, not 1,000-row
end-to-end measurements; the per-batch snapshot may retain additional
evicted objects beyond the persistent cache capacity. Cold starts,
concurrency, real workloads and deployment provenance remain unresolved.

A separate materialized-event codec prototype in
`../../scripts/deployment/operational_materialized_event_prototype.py`
reconstructs already-validated event objects from serialized fields without
repeating schedule inference. It checks mode, configuration and timezone
identity, preserves DST folds and duplicate/conflict handling, and fails on
unusable input. Its isolated SQLite prototype now provides atomic batch
insertion, idempotent retries, an event-count capacity limit, and the same
receipt/date/arrival boundaries and ordering as the original query. Small
synthetic tests compare selected events against the operational store,
exercise simultaneous retry writers, and restore a backup taken while an
uncommitted write was present. A payload checksum detects changes to
returned rows, not omissions or adversarial tampering. It refuses to open
the operational database and is not connected to callbacks, serving, Q4 or
the image. On one low-priority 2,000-event synthetic local
check, validation/materialization took 0.194 seconds; the original
in-memory decode took 0.145 seconds and a SQLite read plus materialized
decode took 0.061 seconds, with 33.4 MiB process peak RSS. The materialized
data was written beforehand, and OS caches were not cleared. This is a
small decoding microbenchmark, not a cold-disk or end-to-end latency result.
Atomic updates with the real callback ledger, migration, complete corruption
detection, realistic concurrent traffic, large workloads, retention and
actual-model/VM behavior remain unverified. Do not integrate it into the
running source-hashed pipeline or a release on this evidence.

On 11 December a receipt-order index was added to this isolated prototype;
SQLite's query plan no longer required a wide-row temporary sort for the
tested query. A 1,000-row varied-route/class synthetic parity test passed.
On the retained concentrated synthetic fixture, the 100,000-event
feature-only comparison exactly matched all 1,000 feature rows: the
restricted original path took 12.577 seconds, and materialized first and
repeat reads took 7.381 and 7.137 seconds. Materializing those events
took 345.051 seconds; cumulative peak RSS was 616,980 KiB and the prototype
database was 94,511,104 bytes. The source query was tailored to the
synthetic request prefix, OS caches were not cleared, and these timings
exclude HTTP, persistence and model inference. This is not a production
latency measurement or an update-throughput guarantee. On 500,001 events,
all 1,000 feature rows again matched exactly. The restricted original path
took 62.854 seconds and first/repeat materialized reads took 31.943/32.526
seconds. Both materialized timings exceed 30 seconds even before HTTP,
monitoring writes or model inference. Materializing the additional 400,001
events took 7,688.526 seconds; cumulative peak RSS was 2,422,300 KiB and
the database was 473,305,088 bytes. These timings used a single-threaded,
low-priority process; they do not establish production throughput.

The generic monitoring retention routine must not be used on this
operational database: a synthetic check showed that its wall-clock
request-age cutoff can delete an event still needed by the 30-day flight
window. A safe policy must account for separate clocks, delayed callbacks,
retries and monitoring export; no pruning policy is enabled by the
operational launcher. A local SQLite backup/restore test preserved feature
outputs, saved predictions and callback idempotency. This is not a
concurrent-write, VM recovery or post-backup reconciliation test.
The isolated prototype does not prune: reaching its configured event-count
limit rejects the entire write batch, leaving prior events intact. This is
an experimental fail-closed capacity guard, not a production policy.
Safe deletion would require a verified lower bound on future query event
times and flight dates, plus explicit guarantees for late callbacks,
retries, exports and recovery. No such evaluator watermark or retention
guarantee has been established; if historical requests can arrive without
a bound, receipt age alone cannot justify deletion. Storage sizing,
operational alerts and an approved capacity response are still needed.

The operational Gunicorn factory can optionally expose authenticated
`/metrics` when `LAIA_MONITOR_READ_TOKEN_FILE` points to a readable
monitoring read-token file. Without the variable, the route is absent;
an invalid or unreadable configured token fails startup. It counts HTTP
responses, including failures, for `/classify` and `/labels`, records
duration histograms, and exposes the shipping queue. If queue inspection
fails, HTTP counters remain available and `laia_operational_queue_available`
is zero with an error logged. Counters are process-local, reset on restart
and do not replace durable failed-request records. Durations measure app
processing through response creation, not network delivery. The current single
worker/thread can delay scraping during a long request. Local Prometheus
rules cover server errors, classification processing above 30 seconds and
queue inspection failures; rule tests exercise firing and resolution.
These rules require an authenticated `flight-producer` scrape target.
Thresholds, routing and scraping are not commissioned on the VM.
The current operational image passed the actual CI build and synthetic
smoke steps locally: missing configuration failed startup, metrics rejected
an unauthenticated request and initialized the counters before any requests,
a 1,000-row request completed, exposed metrics passed `promtool check
metrics`, and callback idempotency survived a restart. This is a no-fit
fixture with empty history; the real candidate, populated-history latency
and VM were not tested. CI also runs the monitoring configuration tests.

The monitoring CLI shipper now offers `--operational-store`: initialize
the operational database through the inference service first, then use
this flag to require its tables and disable generic cleanup. The shipper
also detects operational tables without the flag and skips cleanup; the
flag avoids relying on detection during cleanup. The monitoring `serve`
command rejects an operational database; the central monitoring database
must be separate. A local synthetic test ships predictions and delayed
callbacks over loopback HTTP to a separate authenticated receiver, checks retries and
preserves feature history. This does not provision a VM, protect against
direct prune calls or establish retention, capacity or recovery policy.
The existing monitoring Compose example targets the older service; do not
use its generic shipper configuration for this operational database.

The separate `../../deploy/operational/compose.yaml` is a local preparation
template, not a deployed or commissioned service. It requires the operator
to supply the reviewed image reference (use an immutable digest), trusted
report hash, candidate and persistent state directories, metrics token
file, loopback port, history limit, and CPU, memory and `/tmp` limits. Use
absolute host paths; candidate and token mounts are read-only and missing
mount paths are not created. State must be writable and the token readable
by UID/GID 10001. The image loader verifies the candidate report, runtime,
source and timezone identity. The template exposes the API and authenticated
metrics only on loopback; an approved private proxy/TLS route and firewall
are separate VM tasks. The single worker can delay both health and metrics
requests while classification is running; a failed health check during
load needs investigation, not automatic promotion.

Set the required `LAIA_OPERATIONAL_*`, `LAIA_TRUSTED_REPORT_SHA256` and
`LAIA_MAX_HISTORY_ROWS` environment variables to reviewed values, then use
`docker compose -f deploy/operational/compose.yaml config` to inspect the
resolved local configuration. Do not put secret contents in the environment
or logs. Starting it, transferring a candidate or changing VM configuration
requires separate authorization. It does not configure the central
Prometheus target or run a monitoring shipper by itself.

The optional `../../deploy/operational/compose.shipper.yaml` adds a shipper
using the same state directory, `--operational-store` and a verified HTTPS
CA. Inspect it together with the base file using `docker compose -f
deploy/operational/compose.yaml -f deploy/operational/compose.shipper.yaml
config`. It requires an independently reviewed monitoring image that
includes the operational-store guard, a private HTTPS endpoint, a distinct
ingest token file, CA file and explicit shipper resource limits. Use an
immutable image digest and ensure all mounted files are readable by UID/GID
10001. Its startup waits for API health; this is not proof of central
delivery or continued scrape availability. Never use generic pruning or a
central monitoring server against the operational database. The optional
shipper template has only had its configuration parsed locally, not been
run against a real monitoring image or endpoint. Actual VM networking,
token permissions, persistence, recovery, resource limits and model-backed
latency remain unverified.

After review, the shipper can be configured with an approved private
monitoring endpoint and token file:

```sh
python -m scripts.monitoring.monitoring ship \
  --db /path/to/initialized-operational.sqlite \
  --operational-store --target https://monitor.example \
  --token-file /path/to/ingest-token --interval 5
```

Paths and endpoint are placeholders; configure network access, TLS,
credentials and persistent storage separately. Do not run generic
retention or a central monitoring server against the operational database.

To prepare a local image context after review, use an absent directory:

```sh
python -m scripts.deployment.prepare_operational_context --output /path/to/new-context
docker build --tag laia-operational:local /path/to/new-context
```

The container expects `LAIA_CANDIDATE_DIR`,
`LAIA_TRUSTED_REPORT_SHA256`, `LAIA_AIRPORT_TIMEZONES`, `LAIA_MONITOR_DB`
and positive `LAIA_MAX_HISTORY_ROWS`. Mount the verified candidate
read-only and the monitoring database directory read-write; do not place
either in the image. Bind the container port only to an approved host
interface. VM deployment and model transfer remain separately authorized.

## Local candidate packaging after the run

Only after the run completes, verify its `run.json`, report, model,
validation results and provenance. Supply the independently checked report
hash and matching timezone CSV to the no-fit packaging command, using an
absent output directory:

```sh
python -m scripts.training.package_operational_candidate \
  --candidate artifacts/operational-local-2026-12-10/candidate \
  --output models/operational-cascade \
  --airport-timezones /path/to/verified-airport-timezones.csv \
  --trusted-report-sha256 <verified-report-sha256>
```

The package checks source/runtime identity and all copied bytes and does
not invoke DVC, fit, publish or transfer anything. The output parent must
exist; the output itself must not. Producing a DVC pointer and making the
bundle available to a VM are separate operations requiring the applicable
authorization. A pointer and accessible DVC data must exist before the
manual Q4 workflow can run. This pathway has not yet been exercised on an
actual VM.

## Selected policy: minimum local deployment preparation

On 11 December José requested the minimum local preparation for deploying
the adjusted policy. The existing no-fit packager verified the selected
candidate and airport mapping and created
`../../artifacts/operational-policy-bundle-2026-12-11/`. Its report SHA-256
is `87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`;
`bundle.json` records hashes for the model, configuration, report and
airport mapping. This is a local DVC-ready bundle, not a DVC publication
or a released model.

The existing local operational image
`sha256:96d3af6a92ae3c1518496974a24401f320af9b3214f3c7f1d3eb3f1055c2f83f`
loaded the actual candidate under the trusted loader and served one
synthetic sandbox flight. Health, authenticated metrics and queue status,
classification, one indexed delayed callback, and prediction/callback
idempotence after container restart passed with a persistent test
database. The image was run with the template's non-root user, read-only
filesystem and dropped capabilities; Compose configuration also resolved
with explicit local test values. Six targeted Compose/loader tests passed.
An initial test harness timed out after restart because it reused an
ephemeral host port; rediscovering the changed port resolved the test.
The test container and temporary database were removed. The local image ID
is not evidence of publication or a reviewed registry digest.

**Remaining release gates:** the synthetic 500,001-event feature benchmark
and actual-model, populated-history 1,000-row/30-second checks remain
outstanding; synthetic feature-only timing is not end-to-end VM timing.
Safe operational history retention and capacity response remain unresolved,
and generic monitoring pruning must not be used. Actual VM resource
limits, persistence/recovery, monitoring delivery/alerts and trusted
runtime/source compatibility require verification. The no-fit Q4 workflow
is not yet commissioned or wired to Delivery and requires reviewed source,
candidate DVC lineage and runner setup. Q4 has been examined in prior work,
so it is not a pristine independent holdout; the selected policy was tuned
on the reported 2023 validation set. These are blockers or explicit
release risks, not tasks automatically resolved when the benchmark ends.
VM access, transfer, publication, workflow dispatch and deployment require
separate authorization.

## Local DVC preparation and synthetic evaluator check

On 11 December José requested further local release preparation. The
verified selected-policy bundle was prepared at the Q4 workflow's expected
`../../models/operational-cascade/` path and added to the **local** DVC
cache with DVC 3.67.1. The unstaged pointer is
`../../models/operational-cascade.dvc`, with directory MD5
`9bbc77be23b08a37d0aa2b28f8100f64.dir` and five files.
The directory object and all five cached files were verified against the
local bundle; `dvc status` reported up to date. The candidate loader,
exact multipliers, airport mapping and bundle SHA-256 values were checked
again. No DVC push occurred; the candidate is not available on the VM.
This does not retroactively create verified DVC lineage for the original
training data.

The actual candidate also ran through the no-fit Q4 evaluation code on
six generated synthetic flights over two dates, with six indexed
callbacks. This was the explicitly partial synthetic mode: no real Q4
data, DVC Q4 provenance or VM was tested. Ten targeted no-fit evaluator,
Compose, candidate-loader and workflow-gate tests passed. The existing
manual Q4 workflow still needs a reviewed commit on `develop`, separately
authorized publication/transfer of the candidate, accessible Q4 DVC data,
matching VM runtime/source and a configured persistent results directory.
Delivery remains disabled. The latency, retention, capacity, monitoring,
recovery and evaluation caveats above remain release gates.

On the next local check, the actual candidate in the existing operational
image served 1,000 generated synthetic flights with empty history in
0.2675 seconds end to end on a one-CPU, 1-GiB local container. All
1,000 outputs were valid classes. This is not a populated-history,
concurrency, cold-disk or VM measurement. Six targeted tests covering
local backup/restore, idempotency, operational shipper retention guards,
and metrics authentication/error handling also passed. They do not
establish a safe long-term retention policy or VM monitoring/recovery.

## Direct handoff preparation without DVC

On 11 December José requested a direct deployment path while a colleague
addresses DVC separately. The previously smoke-tested local image
`sha256:96d3af6a92ae3c1518496974a24401f320af9b3214f3c7f1d3eb3f1055c2f83f`
was exported without publication to
`../../artifacts/operational-direct-2026-12-11/operational-image.tar`
(283 MiB, SHA-256
`8cf7656b912fe7feb0995c6072de3fd15962c5f2f075727a5f36496952822c9c`).
Its archive configuration, runtime settings and layer diff IDs match the
inspected local image. An initial attempt incorrectly equated the Docker
image ID with the archive config digest; that comparison failed and is not
used as a verification claim. The tar has not been loaded on the target VM.
The existing verified candidate bundle is separate and approximately 3.7 MiB.

The original tar above predates the assignment compatibility adapter.
The updated `laia-operational-assignment:local` image, ID
`sha256:e101b204d35d225c8868bd1489467f283b07886daafca338a26aa4c95acfdd58`,
uses the unchanged, hash-verified candidate and defaults omitted request
metadata to `live` plus a generated ID. A local isolated real-candidate
container check passed two `instances`-only requests, verified distinct live
IDs and confirmed invalid explicit metadata is rejected. Its exported tar is
`../../artifacts/operational-direct-2026-12-11/operational-image-assignment.tar`
(SHA-256 `014bd62d57cd1863a3d8802cc6791bae664788206b2d76c595a8d1fe558c9465`).
The prior tar is retained but must not be mistaken for this updated image.

After confirming that the VM1 SSH account cannot write the runner's shared
storage, José selected a Git handoff. The verified five-file bundle was
copied to `../../models/operational-release/` for review, not staged,
committed or pushed. The initial local CI workflow verified the independently
pinned report hash and exercised that Git copy in an isolated no-fit
container. The current local CI workflow instead pulls the candidate from
DVC for the same check on trusted `develop` pushes; this has not run on the
runner. This does not yet update the
disabled Delivery, old-format Staging or Deployment workflows; it is not a
production release.

After explicit authorization and confirmation of the destination, transfer
the image tar, verified bundle and `../../deploy/operational/compose.yaml`
via an authenticated route with host verification. Independently check the
tar and candidate hashes at the destination before loading. Configure a
reviewed image reference, independently trusted report hash, persistent
directory, token file, resource limits and loopback port; do not copy
secrets into the image or candidate. Verify source/runtime compatibility
and health, classifications, callbacks, persistence and monitoring on the
actual VM before any traffic switch. Preserve the existing service and a
rollback path. This plan is not authorization, deployment, independent
evaluation, or a waiver of the latency, retention and monitoring gates.

## Completed feature-only stress benchmark

The isolated low-priority prototype completed on 11 December. At 500,001
concentrated synthetic history events and 1,000 target flights, feature rows
matched exactly. The original feature path took 62.854 seconds; materialized
first/repeat paths took 31.943/32.526 seconds, after 7,688.526 seconds of
one-time materialization. Peak process RSS was approximately 2.31 GiB,
and the prototype database was 473,305,088 bytes. It excludes HTTP, model
inference and VM behavior; it does not meet the 30-second end-to-end target
and is not integrated into serving. The 100,000-event comparison and other
measurement limitations remain in the interaction log.
