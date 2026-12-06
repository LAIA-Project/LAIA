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
dvc data status                      # local data matches the pointers?
```

Name the `.dvc` file when pulling. Plain `dvc status` and `dvc pull` without a
target did not find the pointers when this was set up (DVC 3.67.1), while the
named form works.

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
live/manual predictions of a window as one deterministic CSV plus `<file>.meta.json`
(window, `as_of`, row counts, columns, CSV SHA-256). Features are one column each; the BTS
outcome is kept as `outcome_json`. Sandbox rows are excluded unless `--mode sandbox` is given.

Labels for the half-hourly stream arrive in a burst roughly every nine hours, so export
after a burst (or daily) and always with an explicit `--as-of`.

```bash
# 1. VM3, writers are not stopped: take a consistent copy with the existing backup command
#    (same pattern as docs/monitoring/5_V4_CUTOVER_CHECKLIST.md, with a fresh output name).
sudo docker run --rm --user 10001:10001 --network none -v "$VOL":/state -v "$B":/backup   --entrypoint python <IMAGE_ID> -m scripts.monitoring.monitoring backup   --db /state/events.sqlite3 --output /backup/rounds-$(date -u +%Y%m%dT%H%M%SZ).sqlite3

# 2. Laptop: copy the backup, export from the copy (the production image does not need rebuilding)
scp <vm3>:/srv/laia/monitoring-backups/<dir>/rounds-<stamp>.sqlite3 .
python -m scripts.monitoring.monitoring export-labelled --db rounds-<stamp>.sqlite3   --output data/rounds/rounds-<stamp>.csv --as-of 2026-12-06T18:00:00Z   --start 2026-12-01T00:00:00Z --end 2026-12-06T18:00:00Z

# 3. Version it (first time creates data/rounds.dvc; later exports are new versions of it)
dvc add data/rounds && dvc push data/rounds.dvc
git add data/rounds.dvc && git commit -m "feat(dvc): add evaluator round export <stamp>"
```

Never run the export against the live ledger file, only against a backup copy. The CSV holds
evaluator flight rows: it stays in the DVC store on VM1, not in Git, and the backup copy
should be deleted from the laptop afterwards.

## Verification

- Full test suite on this branch: 780 passed, 23 skipped (the skips need a Docker image),
  ruff and mypy clean; every `run` block of the Delivery workflow passes `bash -n`.
- New tests: `tests/monitoring/test_monitoring_export.py` (window, labels known at `as_of`,
  mode filter, determinism, no overwrite, command line), `tests/training/test_data_version_tag.py`
  and `test_delivery_pulls_versioned_q4_through_dvc_and_fails_closed` in
  `tests/deployment/test_workflow_policies.py`.

## Not done yet

- **The Delivery change has never run on VM1.** The runner setup above is not done, and
  actionlint (a CI step) could not be run locally. Run Delivery on a branch before relying on it.
- **No real export exists.** The export was tested only on synthetic ledgers; nothing from VM3
  has been exported or versioned, and no round data is in the DVC store.
- Storage is one directory on VM1; it is not backed up elsewhere.
- `docs/usage/*` and the README still describe `download_bts` for acquiring development data;
  that remains the way to acquire new files, which are then versioned with `dvc add`.
