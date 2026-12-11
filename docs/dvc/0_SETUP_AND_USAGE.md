# DVC data versioning — setup and usage

> The [system map](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md#mlflow-and-dvc-across-releases) compares DVC’s role in local fitting, Q4 evaluation, candidate packaging and production startup.

Raw BTS archives are versioned with DVC. Git stores only small `.dvc` pointer files;
the archives themselves live in a shared remote on VM1 (`laia-dev`). This is the
optional data-versioning bonus of the assignment.

## Operational cascade update — 11 December 2026

The local [DVC-backed Q4 workflow](../../.github/workflows/5_operational_q4.yml)
pulls the frozen [`models/operational-cascade.dvc`](../../models/operational-cascade.dvc)
candidate and the separate Q4 pointer, then performs **no-fit evaluation**.
Its successful evidence is designed to trigger local Delivery, which
registers that same candidate in MLflow and publishes its image; it does not
select a new family on Q4. The candidate's six DVC objects were published to
VM1, but its Git pointer remains untracked. The workflow and subsequent
release have not run end to end. The studies used independently verified local
archives, not proven DVC training lineage. DVC does not provide an automatic
training DAG or live retraining. For current placement, seeds, status and
prerequisites, use the [project lifecycle guide](../planning/PROJECT_LIFECYCLE.md).

The remainder of this guide records the earlier frozen-model DVC integration;
references to Delivery itself pulling Q4 and selecting a winner apply to that
historical path, not the new operational-cascade chain.

## Integration and evidence boundary — 7 December 2026

PR #42 added the pointers, pinned DVC client, Delivery Q4 fetch/data-version
tags and monitoring export tooling; merge `c31cce1` incorporated them into the
model-training branch. The current [README overview](../../README.md#dvc-data-versioning-and-pipeline-lineage)
and [Delivery guide](../cicd/7_CONFIGURABLE_DELIVERY.md#dvc-backed-q4-admission-and-lineage)
describe how this combines with reviewed generic frozen-model bundles.

CI checks contracts/software without pulling real BTS archives. Delivery
restores Q4 only after validating the frozen bundle. DVC versions input data;
MLflow remains the experiment/model registry. There is no `dvc.yaml` training
DAG, `dvc repro` step, automatic data push, automatic retraining or automatic
versioning of monitoring exports. The subsequent
[local CLI input integration](#local-searchtrainingvalidation-input-mode)
explicitly verifies development inputs and records lineage without changing
that boundary.

The VM setup/restore/export statements below are the DVC change's recorded
December 6 handoff, not a fresh audit of host connectivity, installed clients or
cron. The December 7 documentation update has not contacted any VM, transferred
data, installed cron, run Delivery or published to MLflow. The
[outstanding checks](#not-done-yet) remain unverified here.

**Subsequent live download test, December 7:** after the requester verified
VM1's SSH host trust, DVC3.67.1 successfully pulled the development pointer
into an isolated repository with an empty cache. Strict local-input checks
verified all21monthly ZIPs and the manifest,587765209bytes total and directory
MD5 `9e4ee93b31efb25dd0b67396f5d10f94.dir`. Total test time was146.70seconds.
The test used the existing SSH agent and temporary account/agent-only settings,
retained host-key verification, then removed the temporary download/cache.
The working dataset and pointer were unchanged; their previously identified
mismatch still needs a separately authorized restore. This establishes
development download access, not Q4 access, Delivery execution, cron, training
or permanent workstation configuration. See the
[attributed test record](../memory/interactions/2026-12-07.md#dvc-development-download-verified---jnmonsanto).

## What is tracked

**Version 1 is the initial dataset: the BTS 2022-2023 data the assignment tells us to
develop on (24 monthly archives).** It is kept as two DVC outputs, committed together and
tagged `data-v1`. Everything that arrives later from the teacher is a following version.

| Pointer | Folder | Content | Used by |
| --- | --- | --- | --- |
| `data/raw/bts.dvc` | `data/raw/bts/` | Development archives 2022-01 to 2023-09 and their `manifest.json` | Laptop training and notebook |
| `data/raw/bts_q4.dvc` | `data/raw/bts_q4/` | Q4 2023 archives (2023-10 to 2023-12) and their `manifest.json` | Delivery on VM1 (inference only, never training) |
| `data/rounds.dvc` (not yet checked in; created by the first reviewed `dvc add`) | `data/rounds/` | Labelled live predictions exported from the evaluator rounds | Monitoring evidence, retraining reference |

Dev data and Q4 are separate outputs so a job that needs Q4 does not pull the
development data. Explicit development-only inputs and the training loader's
date checks must still exclude Q4; plain `dvc pull` restores both outputs.
Later versions are new commits
of these pointers: new BTS files the teacher releases go into `data/raw/bts` or
`data/raw/bts_q4`, and each evaluator export goes into `data/rounds`.

## One-time setup per person

```bash
python -m venv .venv && . .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dvc.txt
dvc remote modify --local vm1 user <your-vm-user>
dvc remote modify --local vm1 keyfile <path-to-your-ssh-private-key>
```

`.dvc/config` holds the shared remote URL (`ssh://10.17.0.155/srv/laia/dvc-store`).
User and key go in `.dvc/config.local`, which Git ignores. Never put a password or
key in a committed file. You need the university network or VPN and your account in
the `laia-data` group on VM1.

## Everyday commands

```bash
dvc pull data/raw/bts.dvc            # fetch the development data
dvc pull data/raw/bts_q4.dvc         # fetch Q4 only
dvc pull                             # fetch every versioned dataset
dvc status                           # local data matches the pointers?
dvc status -c                        # and VM1 has everything the pointers need?
```

Pull only what you need: the whole set is about 700 MB. `.gitignore` lists each data folder
by name and has no negated rules; with negated (`!`) patterns DVC 3.67.1 did not find the
pointers, so plain `dvc status` and `dvc pull` reported nothing.

## Local search/training/validation input mode

**DVC is supported but optional for local search + training + validation.**
The CLI defaults to verified DVC inputs when `--data` is omitted; explicit
local files opt out. This applies to checkpointed joint, staged and compact
finalist exports, including temporal learning curves. Install both the
experiment environment and [optional DVC requirements](../../requirements-dvc.txt);
the client must be exactly **3.67.1**. This mode requires checkpointing.

```bash
# Data-free plan: no DVC commands or archive reads, even with --dvc-pull.
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run

# Use an already restored, unchanged development snapshot.
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-dvc-study
```

Verified DVC is the CLI default unless `--data` explicitly overrides it;
`--dvc-data` remains a mutually exclusive compatibility flag. It uses this checkout's fixed
`data/raw/bts.dvc` pointer, not a configurable pointer or Q4 directory. It:

1. Checks the pinned client and `dvc status --json data/raw/bts.dvc`.
2. Requires exactly the 21 January 2022–September 2023 manifest partitions,
   unique safe ZIP filenames and no symlinks or extra directory entries.
3. Verifies each file's size/SHA-256 and the complete directory MD5/size against
   the pointer, including the manifest. A locally edited manifest is not a
   replacement for the reviewed DVC version.
4. Binds portable `data_provenance` into checkpoint identity and the final
   manifest: pointer path/SHA-256, DVC directory MD5, manifest SHA-256, client
   version and all 21 archive identities. Inputs are rechecked at run completion.
5. Preserves that metadata through selected-only bundles and reviewed Delivery
   preparation. CI/VM validate its shape/archive consistency without DVC,
   development-data access or a new serving dependency.

Missing/modified data or client errors stop the run; there is no download
fallback. To explicitly restore **only** the development output before
verification, add `--dvc-pull` to the real-run command, with authorized remote
read access. That flag conflicts with `--data` and is never executed by dry-run.
It can change local dataset/cache bytes: inspect/preserve intentional data
edits first. Neither flag uploads data, changes Git pointers, starts Q4
selection, registers models or creates a `dvc.yaml` pipeline.

Resume uses the same arguments/output plus `--resume`. Changing even the
pointer's bytes with identical ZIPs changes run identity and rejects reuse;
switching between `--data` and DVC mode also requires a fresh run directory.
The existing archive/code/runtime/population guards remain active.
Old explicit `--data` runs remain supported and do not claim DVC lineage.

### Choosing local files instead

This mode needs the normal experiment environment but not the DVC client,
remote credentials or network. For the existing original archive names:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --data data/raw/bts/*_2022_*.zip data/raw/bts/*_2023_[1-9].zip \
  --output artifacts/my-temporal-local-study
```

Verify the twelve 2022 and nine January–September 2023 files first; filename
matching alone is not data validation. The loader still enforces the local
no-Q4 boundary. This command runs the **same search/training/validation
protocol**, records exact archive identities and preserves resumability,
but does not claim that those bytes belong to the reviewed DVC snapshot.
Do not add `--dvc-data` or `--dvc-pull` to this override.

| Choice | DVC checks | Implicit pull | Portable DVC provenance |
| --- | --- | --- | --- |
| No `--data` / optional `--dvc-data` | Required | Never | Yes |
| `--dvc-pull` | Required after explicit restore | Never: flag is express restore | Yes |
| Explicit `--data` | Not invoked | Never | No; archive identities remain |
| `--dry-run` | Not invoked | Never, even with pull flag | No new dataset validation |

### What the completed four-model study actually used

The requester deferred DVC restoration for comparability with earlier tests.
The [completed December 7 study](../model-development/experiments/2026-12-07-four-models/REPORT.md)
therefore used original local ZIPs explicitly: **2,352 classifier fits,
60 validation evaluations, 1h22m20.68s**, with no DVC lineage in its manifest.
Local DVC support and a successful download test are not evidence that this
training run used DVC.

The isolated reviewed DVC download totaled **587,765,209 bytes**, versus
**587,762,597 bytes** for the original working directory, a difference of
2,612 bytes. Original ZIPs match their own manifest; exact remote/original
per-archive equivalence was not established. Do not silently restore, relabel
the old run, or resume it in DVC mode. A later DVC-backed experiment needs
an accepted version and a new output directory. Original data was not replaced.

### Notebook and custom callers

The notebook now uses `laia_flights.data.dvc_inputs.development_inputs()` by
default and passes `data_provenance` to `export_finalists`. Its descriptive
analysis still reads only 2022 training archives; frozen validation uses the
complete reviewed development snapshot. `LAIA_NOTEBOOK_INPUTS` is the explicit
non-DVC override. Custom callers should pass the helper's `(paths, provenance)`
similarly. Legacy noncheckpointed CLI protocols require explicit `--data`.
No automatic notebook pull is introduced. Data versioning
does not validate every row's semantics: the existing loaders still enforce
chronological splits and reject local Q4 rows.

For an explicit notebook override, set a JSON array containing all 21 verified
development paths, not a glob string:

```text
LAIA_NOTEBOOK_INPUTS=["data/raw/bts/<first-development-archive>.zip", "..."]
```

The abbreviated value above is an input-shape illustration, not an executable
complete dataset list. Its presence selects non-DVC mode. The experiment
configuration still controls 2022 training and natural pre-Q4 validation;
DVC chooses/verifies bytes, not the statistical protocol.

### Scope: input lineage, not a DVC training DAG

There is no `dvc.yaml` or `dvc repro` search/train/validate stage graph.
The existing notebook/CLI orchestrates fitting; DVC verifies and optionally
restores inputs. Checkpoint SQLite resumes work; JSON manifests and frozen
bundles carry model provenance. Model-output upload/versioning, monitoring
round publication, MLflow registration and release adoption remain separate
reviewed operations. Choosing DVC inputs authorizes none of those writes.

## Adding or changing data (a new version)

```bash
python -m scripts.data.download_bts --output data/raw/bts --partition 2024-01   # or copy files in
dvc add data/raw/bts                 # recomputes the hash, rewrites data/raw/bts.dvc
dvc push data/raw/bts.dvc            # uploads only the files that are new
git add data/raw/bts.dvc
git commit -m "feat(dvc): add <what changed>"
```

Each commit of a pointer is one data version. Tag important ones.

## Restoring an older version

```bash
git checkout <commit-or-tag>         # a commit that has the older pointer
dvc checkout data/raw/bts.dvc        # restores exactly those files from the local cache
dvc pull data/raw/bts.dvc            # if they are not in the local cache
```

## Version record

| Version | Pointer | Hash (`md5`) | Files | Bytes | Content |
| --- | --- | --- | --- | --- | --- |
| v1 (`data-v1`) | `data/raw/bts.dvc` | `9e4ee93b31efb25dd0b67396f5d10f94.dir` | 22 | 587,765,209 | 2022-01 to 2023-09 + manifest |
| v1 (`data-v1`) | `data/raw/bts_q4.dvc` | `07b7308cb761bfa7bf01ac4ed174d5fd.dir` | 4 | 85,855,288 | 2023-10 to 2023-12 + manifest |
| v2, v3, ... | `data/rounds.dvc` | recorded here when each export is committed | | | Evaluator rounds, tagged `rounds-<stamp>` |

Verified on 2026-12-06: after deleting the local data and cache, `dvc pull` restored the
archives from VM1 and the SHA-256 values of the 2022 archives match those pinned in
`configs/training/policies/feature-selection-policy.json`. The initial data was pushed in
two steps (2022 first, then 2023 and Q4); the second step uploaded only the new files.
That intermediate 2022-only state is not a version: it was never committed.

## How Delivery uses it

`.github/workflows/2_delivery.yml`, step "Fetch versioned Q4 test archives", replaces the
old download from the BTS website:

1. Requires `dvc` 3.67.1 for the runner user and fails with a clear message otherwise.
2. Points the remote at the local directory (`dvc remote modify --local vm1 url /srv/laia/dvc-store`),
   because the runner runs on VM1. The committed SSH URL is for laptops.
3. Runs `dvc pull data/raw/bts_q4.dvc`. DVC checks every file hash, so a damaged or missing
   store stops the release. There is deliberately **no fallback** to the BTS website: a
   release must use exactly the versioned data.
4. Reads the pointer hash and passes it to frozen inference as `LAIA_DATA_VERSION`.
   `scripts/training/frozen_delivery.py` stores it as the tag `laia.q4_dvc_md5` on every
   MLflow run and on the registered model version, which links data, code and model.

The release manifest schema is unchanged, so a release is tied to its data through MLflow
and through the pointer file in the tested commit.
The tag is the DVC directory MD5 (including its `.dir` suffix), not the SHA-256
of individual ZIPs or the filtered evaluation population. The registered
winner separately carries `laia.q4_population_sha256`. DVC does not distribute
model weights in this workflow: those remain reviewed Git-checkout artifacts
admitted by `LAIA_FINALIST_MANIFEST`.

### One-time runner setup on VM1 (needs sudo)

`pipx`, `python3-pip` and `python3-venv` are already installed on VM1, and `runner-training`
is already in the `laia-data` group **according to the December 6 handoff**.
Recheck those prerequisites under an approved VM inspection. Its recorded
remaining procedure is:

```bash
sudo -u runner-training -H pipx install "dvc[ssh]==3.67.1"
sudo systemctl restart actions.runner.LAIA-Project-LAIA.laia-dev-training.service
sudo -u runner-training -H bash -lc 'export PATH="$HOME/.local/bin:$PATH"; id; dvc --version; ls /srv/laia/dvc-store/files/md5 | head -3'
```

Restart the service only when no job is running (`ps -eo args | grep Runner.Worker` is empty);
the restart is needed so the service sees the group. Expect `laia-data` in the `id` line and
`3.67.1`. Until this is done, Delivery on a branch with this change fails at the DVC step.

## Versioning evaluator rounds (labelled live predictions)

The evaluator's requests and labels are kept only in the VM3 monitoring ledger, which prunes
live rows after 30 days. The subcommand `export-labelled` writes the labelled, non-fallback
live/manual predictions of a window as one deterministic file plus `<file>.meta.json`
(window, `as_of`, row counts, columns, SHA-256 of the stored bytes).

**Format** (checked against a real VM3 ledger on 2026-12-06): one row per prediction with
`prediction_id`, `request_id` (our ID), `source_request_id` (the evaluator's UUID),
`row_index`, `mode`, `occurred_at`, `model_version`, `config_sha256`, `predicted_class`, `label`,
`label_available_at`, `flight_key`, `OP_CARRIER_FL_NUM`, `outcome_json` (the evaluator's 15 BTS
outcome fields such as `ARR_DELAY` and `DEP_DELAY`, as JSON) and then one column per predictor
(the 8 legal inputs). The outcome fields are known only after departure: use them to evaluate,
never as features. Sandbox rows are excluded unless `--mode sandbox` is given.

**One complete day per file.** `--day YYYY-MM-DD` selects a UTC day and refuses to run until
`--as-of` is 12 hours after the day ends (the slowest live label seen took about 10.5 h).
Consecutive UTC-day windows do not overlap. For fixed source data, modes and
cutoff, the output bytes are deterministic; existing output paths are refused.
The 12-hour wait is based on observed delays, **not a guarantee that every
future label has arrived**. Only labels known by `as_of` enter the export.
If later labels appear, preserve the original evidence and review a corrected
snapshot explicitly rather than assuming a once-exported file is complete.
An output name ending in `.csv.gz` is written as deterministic gzip.

```bash
python -m scripts.monitoring.monitoring export-labelled --db <ledger-copy>.sqlite3 \
  --day 2026-12-05 --as-of 2026-12-06T13:15:00Z --output data/rounds/rounds-2026-12-05.csv.gz
```

Never run it against the live ledger file, only against a backup copy. The files hold evaluator
flight rows: they go to the DVC store on VM1, not to Git.

### Daily export on VM3 (cron)

`deploy/monitoring/export-rounds.sh`, started by `deploy/monitoring/cron/laia-rounds-export` at
13:15 UTC, copies the ledger once and writes `rounds-<day>.csv.gz` plus its `.meta.json` into
`/srv/laia/rounds-exports/` for each of the last three days not exported yet (so a missed run
heals itself). It never touches Git or DVC: registering files as a data version stays manual
([guide](1_ROUNDS_VERSIONING_GUIDE.md)). The copy of the ledger is removed on exit, and the run
stops if less than 2 GiB is free.
The cron expression relies on the host's scheduling timezone; confirm UTC
before installation because the cron file does not set `CRON_TZ`. Existing
CSV exports are skipped, not refreshed when new labels arrive. Backfill gaps
older than the three-day retry range explicitly while ledger rows still exist.

One-time installation on VM3 (needs sudo; a production change):

1. The monitoring image on VM3 must contain `export-labelled`. After this change is on `develop`,
   build and load a new image with the procedure in
   [the cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md) (stages C and D) and put the
   new `deploy/monitoring` bundle under `/opt/laia/monitoring/releases/` as in stage E, so that
   `/opt/laia/monitoring/current/deploy/monitoring/export-rounds.sh` exists and is executable.
2. Create `/etc/laia/config/rounds-export.env` (root, mode 0600):
   ```
   IMAGE=sha256:<id of the new monitoring image>
   OUT_OWNER=<your VM user, so that you can scp the files>
   ```
3. Dry run for yesterday, then look at the result:
   ```bash
   sudo DAYS=$(date -u -d yesterday +%F) /opt/laia/monitoring/current/deploy/monitoring/export-rounds.sh
   ls -lh /srv/laia/rounds-exports/ && cat /srv/laia/rounds-exports/*.meta.json | head -30
   ```
4. Install the cron job and check it the next day in `/var/log/laia-rounds-export.log`:
   ```bash
   sudo install -m 0644 -o root -g root /opt/laia/monitoring/current/deploy/monitoring/cron/laia-rounds-export /etc/cron.d/laia-rounds-export
   ```

The files are kept on VM3 until you have versioned them; nothing deletes them, so check the disk
now and then. The size per day is unmeasured: the first dry run tells.

## Verification recorded by the DVC implementation

The results below were supplied with the merged DVC feature. They are
historical validation evidence, not tests rerun for this documentation update.

- Full test suite on this branch: 786 passed, 23 skipped (the skips need a Docker image),
  ruff and mypy clean; every `run` block of the Delivery workflow passes `bash -n`.
- New tests: `tests/monitoring/test_monitoring_export.py` (window, labels known at `as_of`,
  mode filter, evaluator request ID / row index / flight number, `--day` waiting for late
  labels and not overlapping, deterministic gzip, command line),
  `tests/deployment/test_export_rounds_cron.py` (script parses, isolation and cleanup,
  cron runs daily as root after the 12 h label wait), `tests/training/test_data_version_tag.py`
  and `test_delivery_pulls_versioned_q4_through_dvc_and_fails_closed` in
  `tests/deployment/test_workflow_policies.py`.
- The export format was derived from a real VM3 ledger copy (2026-12-06: 559,000 predictions,
  label delay 1 h to 10.5 h) and the code was run on the repo's synthetic demo ledger.

## Not done yet

These are the feature handoff's open commissioning items; no new live check
in this documentation task establishes whether an operator has since completed
them. Confirm actual state before any installation, restart or release.

- **The Delivery change has never run on VM1.** The runner setup above is not done, and
  actionlint (a CI step) could not be run locally. Run Delivery on a branch before relying on it.
- **The cron job has never run.** `export-rounds.sh` was only syntax-checked and covered by
  static tests; its Docker calls need the new monitoring image on VM3, which is not built or
  loaded yet. Do the dry run in "Daily export on VM3" before installing the cron file.
- **No real export exists.** `export-labelled` was run only on synthetic ledgers; nothing from
  VM3 has been exported or versioned, and no round data is in the DVC store. The size per
  exported day is unmeasured.
- Storage is one directory on VM1; it is not backed up elsewhere.
- README/current usage guides now prefer DVC for restoring the existing
  reviewed development snapshot. `download_bts` remains the acquisition route
  for new official files, followed by separately authorized `dvc add`/push and
  reviewed pointer commits; restoration and acquisition are different operations.
