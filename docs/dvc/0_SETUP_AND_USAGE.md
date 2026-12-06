# DVC data versioning — setup and usage

Raw BTS archives are versioned with DVC. Git stores only small `.dvc` pointer files;
the archives themselves live in a shared remote on VM1 (`laia-dev`). This is the
optional data-versioning bonus of the assignment.

## What is tracked

**Version 1 is the initial dataset: the BTS 2022-2023 data the assignment tells us to
develop on (24 monthly archives).** It is kept as two DVC outputs, committed together and
tagged `data-v1`. Everything that arrives later from the teacher is a following version.

| Pointer | Folder | Content | Used by |
| --- | --- | --- | --- |
| `data/raw/bts.dvc` | `data/raw/bts/` | Development archives 2022-01 to 2023-09 and their `manifest.json` | Laptop training and notebook |
| `data/raw/bts_q4.dvc` | `data/raw/bts_q4/` | Q4 2023 archives (2023-10 to 2023-12) and their `manifest.json` | Delivery on VM1 (inference only, never training) |
| `data/rounds.dvc` (created by the first export) | `data/rounds/` | Labelled live predictions exported from the evaluator rounds | Monitoring evidence, retraining reference |

Dev data and Q4 are separate outputs so a job that needs Q4 does not pull the
development data, and Q4 cannot reach training by accident. Later versions are new commits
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
4. Reads the pointer hash and passes it to training as `LAIA_DATA_VERSION`.
   `scripts/training/frozen_delivery.py` stores it as the tag `laia.q4_dvc_md5` on every
   MLflow run and on the registered model version, which links data, code and model.

The release manifest schema is unchanged, so a release is tied to its data through MLflow
and through the pointer file in the tested commit.

### One-time runner setup on VM1 (needs sudo)

`pipx`, `python3-pip` and `python3-venv` are already installed on VM1, and `runner-training`
is already in the `laia-data` group. What remains:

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
After that the day's file never changes and consecutive days never overlap, so DVC stores each
row once. An output name ending in `.csv.gz` is written as deterministic gzip.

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

## Verification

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

- **The Delivery change has never run on VM1.** The runner setup above is not done, and
  actionlint (a CI step) could not be run locally. Run Delivery on a branch before relying on it.
- **The cron job has never run.** `export-rounds.sh` was only syntax-checked and covered by
  static tests; its Docker calls need the new monitoring image on VM3, which is not built or
  loaded yet. Do the dry run in "Daily export on VM3" before installing the cron file.
- **No real export exists.** `export-labelled` was run only on synthetic ledgers; nothing from
  VM3 has been exported or versioned, and no round data is in the DVC store. The size per
  exported day is unmeasured.
- Storage is one directory on VM1; it is not backed up elsewhere.
- `docs/usage/*` and the README still describe `download_bts` for acquiring development data;
  that remains the way to acquire new files, which are then versioned with `dvc add`.
