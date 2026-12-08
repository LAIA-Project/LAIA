# Tracking, delivery, monitoring and troubleshooting

Created 8 November 2026. Local software acceptance and operational VM/Actions
commissioning are distinct. Do not run shared writes solely because this guide
contains a command.

## MLflow and exact identity

Install [tracking requirements](../../requirements-tracking.txt) only in the
training/tracking environment. Configure `MLFLOW_TRACKING_URI` and authenticated
`MLFLOW_TRACKING_USERNAME`/`MLFLOW_TRACKING_PASSWORD` privately. Never print/store
credentials in notebooks, configs, PRs, logs or serving images. Confirm current
approved endpoint/TLS/VPN policy rather than copying a historical VM address.

The evaluator, not the registry, ranks the reviewed frozen finalists on a common
DVC-backed Q4 population and registers **one exact frozen winning predictor**.
For new-policy bundles it evaluates the locally validation-selected seed per
family; legacy bundles aggregate seeds. It logs each finalist's Q4 scores,
recipe/seed/hash and selection evidence. No VM fitting or MLflow automatic
"pick best" replaces this policy.
The bundle is a trusted full joblib predictor/config/report, not an MLflow pyfunc
flavor. Serving does not import MLflow or choose by a mutable alias.

The historical training-on-Delivery CLI below remains available but is **not**
invoked by the current Actions workflow. Its real execution writes tracking
state and requires separate authorization; see [training](2_FEATURES_AND_TRAINING.md)
for protocol-specific local tracking support.

```bash
python -m scripts.training.delivery \
  --training-config configs/training/baseline_delivery.json --dry-run
```

Only dry-run is read-only. Real invocation additionally needs `--data`, a new
`--output`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME`, `LAIA_RELEASE_ID` and
connection credentials. The workflow supplies exact tested `LAIA_SOURCE_SHA`.
No old `MODEL_MIN_*`/`MODEL_SELECTION_MODE` variable chooses current settings.

## Workflow chain

**Current frozen-model workflow (7 December update):** CI verifies the reviewed
bundle without pulling real BTS data. Delivery restores only the versioned Q4
output via DVC, tests the frozen locally selected artifacts and publishes the
exact winner; it does not train on the VM. The `LAIA_FINALIST_MANIFEST`
repository variable selects the same tracked manifest for CI and Delivery.
The older training-on-Delivery settings and limits below are historical.
Use [the current Delivery guide](../cicd/7_CONFIGURABLE_DELIVERY.md) for admission
and [implemented architecture](../cicd/2_CICD_SUMMARY.md) for full failure semantics,
triggers, resource limits and evidence retention.

| Workflow | Trigger and runner | Behavior |
| --- | --- | --- |
| [CI](../../.github/workflows/1_ci.yml) | PR **to develop**, develop push or manual; self-hosted VM1 `flight-training` | Dependencies/schema/lint/types/software/containers/monitoring checks; no publish |
| [Delivery](../../.github/workflows/2_delivery.yml) | Successful same-repository **push CI on develop**; `flight-training` | Exact tested SHA, frozen-bundle verification, DVC Q4 pull, frozen inference, exact MLflow winner, GHCR candidate |
| [Staging](../../.github/workflows/3_staging.yml) | Successful Delivery; `flight-staging` | Immutable digest/source/model/config identity, smoke/persistent service, record/cleanup, matching MLflow version alias |
| [Deployment](../../.github/workflows/4_deployment.yml) | **Push to main**, automatic; `flight-production` | Exact staged source-tree/digest promotion and rollback attempt, no retrain |

PR/manual CI does not authorize/trigger the accepted training chain. Merge to
develop under team policy generates a push; never push directly to develop.
Main promotion is a separately reviewed authorized release, **not manual-only**.

Current timeout/caps: self-hosted CI main job20minutes, Delivery480minutes with
4CPU/`4g`/256-PID inference containers, Staging15minutes with 1CPU/`1g`/256-PID
API containers, Deployment20minutes. CI's frozen-contract job is PR-only;
Delivery rechecks bundles after successful push CI. No path filter skips docs.
The separate stage concurrency groups do not reserve VM-wide capacity.

Regression comparison only warns. Failures inside rollout attempt restoration;
later forwarding verification failure fails the job but does not restore the
previous API automatically. Forwarding verification checks local configuration
and cursor status, not VM3 receipt. The production alias update is best-effort
after rollout and forwarding pass; serving uses packaged bytes even if it fails.
Production currently defaults to all-interface port8000 without explicit API
CPU/RAM/PID limits in the rollout call; Staging binds loopback and has limits.
Do not assume the reverse proxy establishes host firewall enforcement.

### Historical training-on-Delivery settings

Repository setting `LAIA_TRAINING_CONFIG` must be an explicitly reviewed checked-
out regular non-symlink JSON matching `configs/training/[A-Za-z0-9_.-]+.json`.
Required shared MLflow variable/secret names are above. Editing a local JSON does
not set that GitHub variable or deploy the new recipe.

Delivery requires `export_models:true`, pooled development, explicit
macro-F1/`minimum` declaration (empty allowed), `selection.q4_comparison` and
explicit `max_fits`. It copies packages/config/schema/
dependency closure into an owned isolated directory, builds the CPU training image,
counts before acquiring all24months (development plus Q4), executes under 4 CPU/4GiB/256pids and 90 workflow
minutes, then copies the **exact selected model/config bytes** for runtime packaging.
These limits are ceilings, not VM reservations/capacity proof.
Development fitting excludes Q4; only frozen family champions are compared
there. Q4 is selection/validation, not independent final testing. The baseline
omits `q4_comparison.max_rows` for full eligible Q4; add a positive cap for one
shared reproducible sample. Full inference adds time/storage beyond fit counts.

New candidate/registry/Staging identity includes source SHA/tree, model SHA256,
feature-config **file byte** SHA256, image digest, run/version/release provenance.
Staging only approves the matching registry version after its acceptance gates;
alias lookup does not determine packaged bytes. Historical candidates retain
their admitted compatibility path.

### Current DVC operator requirements

The runner user needs DVC 3.67.1 and access to `/srv/laia/dvc-store`. Delivery
uses a local remote override, pulls `data/raw/bts_q4.dvc`, and fails rather than
substituting website data. The pointer hash becomes `LAIA_DATA_VERSION` and
`laia.q4_dvc_md5` on all finalist MLflow runs and the registered winner.
The release schema is unchanged; code/pointer lineage comes from the tested
Git commit. See [DVC provisioning and pending live checks](../dvc/0_SETUP_AND_USAGE.md).
Do not treat its historical runner/group notes as a new VM verification.

`workflow_run` definitions need default-branch publication. A develop merge alone
may execute old definitions; updating default main may automatically attempt
production. Deliberately plan any disable/enable/settings/merge under specific
authorization. Documentation commits change the Git tree and can invalidate
staged-source matching; do not manufacture an artifact match or add retraining
on production promotion.

## Commissioning status

Retained local acceptance:688 software passed/21 opt-in skipped; actual serving
image 14 model tests, actual training image 1 and temporary localhost MLflow 2 passed.
These are trusted synthetic fixtures/temporary servers, not new real BTS/model
utility or current shared VM/database/network/Actions acceptance.

Start a separately approved pilot with the 26-fit example, measure scan/fit/refit/
tracking times, peak RAM/disk/cache, class/date support, p95 inference and coexistence
with staging/PostgreSQL/monitoring. Agree actual limits instead of inventing an SLA.
Dense bounds and between-fit time checks cannot guarantee process RSS or stop
native fits. See [current commissioning](../cicd/8_UNIFIED_TRAINING_COMMISSIONING.md).

## Monitoring

The merged [labelled export tooling](../dvc/0_SETUP_AND_USAGE.md#versioning-evaluator-rounds-labelled-live-predictions)
preserves eligible monitoring rows before ledger retention removes them:
use a backup copy, a closed UTC day and the recorded label cutoff; keep the
data and hash-metadata sidecar together. Supplied cron targets 13:15 UTC on a
UTC-configured host, but installation/new monitoring image/live execution
remain separate production operations. Exports do not automatically become
training data: [DVC versioning](../dvc/1_ROUNDS_VERSIONING_GUIDE.md) and any
retraining require their own review and authorization.

Monitoring is opt-in: durable producer SQLite spool, authenticated central
forwarding, delayed-label matching by scheduled-flight identity, class/airline/
origin reports, drift and Prometheus/Grafana/Alertmanager. Dashboards/alerts use
configured windows/support; a quiet stream is not proof of good performance.

Safe local synthetic demonstration (new directory, no Docker/VM):

```bash
python -m pip install -r requirements-monitoring.txt
python -m scripts.monitoring.monitoring demo --output artifacts/my-monitoring-demo
```

For a full isolated local stack use the
[operator guide](../monitoring/1_LOCAL_MONITORING.md). Its `init` generates private
secret files and optional synthetic fixture; Compose starts central monitoring/
shipper/observability. Inspect actual file ownership before container access:
Docker/Linux bind secret ownership is not changed by a YAML mode declaration.
Never grant world-readable credentials or log values.

For actual production, producer volume/config/read token/CA/shipper must be
provisioned and verified under explicit permission. Delayed labels need availability
times and matched identity; unmatched/cancelled/diverted labels are reported.
Optional strict match mode remains. Current monitoring limits include release-
window/drift-reference/host-alert/external-notification acceptance; see protected
[findings](../memory/OPEN_FINDINGS.md) and current operational source.

## Tests and troubleshooting

Small software checks for relevant changed contexts:

```bash
python -m pytest -q tests/training tests/models tests/features tests/serving
python -m ruff check .
python -m mypy
python -m check_jsonschema --schemafile configs/flight_features.schema.json \
  configs/flight_features.json
```

Full software suite: `python -m pytest -q`. Opt-in actual container/MLflow tests
are separate and need Docker or a configured temporary dependency environment:
see [runtime tests](../../tests/deployment/test_model_runtime.py),
[training image test](../../tests/deployment/test_training_runtime.py) and
[actual MLflow tests](../../tests/tracking/test_mlflow_http.py). They use owned
fixtures/images; never replace them with untrusted model files.

| Symptom | Check/action |
| --- | --- |
| Frozen-manifest admission failure | Check `LAIA_FINALIST_MANIFEST`, tracked checkout paths, embedded experiment/audits, schema and exact hashes; local outputs are not automatically adopted |
| Historical training CLI configuration failure | Review `LAIA_TRAINING_CONFIG`/path/export/selection/max_fits only for that older entry point |
| Fit plan too large | Reduce declared family/encoding/projection/grid/sample/seed scope deliberately; do not evade guards |
| Missing fold classes/dates | Inspect recorded support, expand appropriate earlier development sample; no random-split fallback |
| Partial trials/nonconvergence | Read saved errors/search traces; incomplete procedures cannot rank |
| No eligible winner | Inspect aggregate minima/metrics; do not silently lower configured thresholds |
| Native boosting import failure | Match pinned dependencies and `libgomp1`; no GPU shortcut |
| `/health`503 | Model absent/config mismatch or enabled monitoring storage unwritable |
| `/classify`400 | Check loaded OpenAPI, required sources, dates/HHMM/aliases and whole-batch shape |
| MLflow/network/auth failure | Verify host **and container** route/auth privately; no fallback registration |
| Staging healthy but registry failed | Release remains blocked; Docker and alias are not one transaction |
| No production artifact match | Check exact source tree/run/digest and default-branch workflow version; docs alter tree too |

## Team Git/AI rules

Read [AGENTS.md](../../AGENTS.md) and unchanged [memory rules](../MEMORY_RULES.md).
Confirm requester identity, automatically record prompts/replies/actions, preserve
others' work/index flags and redact secrets. No implementation/commit/push/PR/
settings/VM/external mutation without specific authorization.

Task branches start from reviewed up-to-date origin/develop, never direct develop
commits/pushes. Require another member's approval and passing checks for PR merge.
Main release is separate. Every commit (including squash/merge) uses Conventional
Commits, with breaking-change marker when applicable.

To request preparation, ask for an exact message, named safe files, branch and
push destination, then separately approve the proposal. Material new scope requires
renewed approval. Never stage all dirty work indiscriminately.

Before an approved commit/push, consolidate records/checkpoints and log exact
approval/operations with a pending-outcome cutoff. After successful cutoff, only
approved operations/read-only verification occur; final outcomes/reply are
backfilled at the next interaction. Failure resumes normal logging; no extra
cleanup commit, silent amend, reset or stash to hide unrelated work.
