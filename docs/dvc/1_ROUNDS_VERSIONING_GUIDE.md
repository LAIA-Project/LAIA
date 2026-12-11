# Guide: register evaluator rounds as a new data version

**Source audit: 11 December 2026, `final-steps` at `264dc08`, @jnmonsanto.**
Export CLI, shell wrapper and cron template exist; `data/rounds.dvc` does not.
No VM access/export/DVC/Git operation was performed for this update.
Later operational-candidate DVC records on another branch do not establish
commissioning of this labelled-round pipeline.

Once separately installed and verified, the supplied daily cron on VM3 writes
one file per UTC day into `/srv/laia/rounds-exports/`. The merged feature handoff
does not establish that it has been commissioned; check the
[setup/evidence boundary](0_SETUP_AND_USAGE.md#not-done-yet) first. Turning those
files into a **data version** is a manual, reviewed step: it is a commit of the pointer file
`data/rounds.dvc`, so it follows the team rules (task branch from `develop`, pull request,
review by someone else, Conventional Commits). Do it when you need a reproducible dataset, for
example before a retraining or once a week. One version can hold many days.

Commands are for Git Bash or Linux. You need the university network or VPN, DVC set up as in
[the setup guide](0_SETUP_AND_USAGE.md), and Python (the one in your DVC virtual environment is fine).
The commands below are an operator procedure, not authorization to create a
branch, transfer evaluator rows, push data/Git, open/merge a PR or push a tag.
Obtain the specific approvals and preserve any existing local work first.

## 1. Check what is waiting on VM3

```bash
ssh laia-monitor 'ls -lh /srv/laia/rounds-exports/ | tail -20; tail -5 /var/log/laia-rounds-export.log'
```

An installed successful daily job produces `rounds-YYYY-MM-DD.csv.gz` and its
`.csv.gz.meta.json`. A missing day can mean uninstalled cron, failed/skipped
execution or an older gap: inspect before concluding which. The log may not
exist before the first run. UTC-day selection does not force the cron host to
UTC; verify its timezone (the template has no `CRON_TZ`).

Separately authorized backfill uses `DAYS=<day>` while ledger rows remain
(live/manual retention defaults to 30 days). The wrapper retries only the last
three days and skips existing CSVs, even if labels subsequently arrive.
It does not check completeness of an existing CSV/sidecar pair. Preserve
earlier exports and review late-label corrections explicitly.

## 2. Start a task branch from develop

```bash
git fetch origin
git switch -c data/rounds-2026-12-05 origin/develop       # name it after the last day you add
```

## 3. Get the files already versioned, then add the new ones

```bash
if [ -f data/rounds.dvc ]; then
  dvc pull data/rounds.dvc || exit 1
else
  mkdir -p data/rounds                 # first reviewed version: no pointer yet
fi
ls data/rounds | tail -4                                       # which days are already in
scp 'laia-monitor:/srv/laia/rounds-exports/rounds-2026-12-0[1-5].csv.gz*' data/rounds/
```

Copy only days that are not already in `data/rounds/`. Never edit or rename a file in there.
Do not treat a failed pull as an empty initial version: stop and resolve the
remote/access/data error before adding exports.

## 4. Check the files before versioning them

```bash
python -c "
import datetime, glob, hashlib, json
days = []
for f in sorted(glob.glob('data/rounds/*.csv.gz')):
    meta = json.load(open(f + '.meta.json'))
    ok = hashlib.sha256(open(f, 'rb').read()).hexdigest() == meta['sha256']
    days.append(datetime.date.fromisoformat(meta['day']))
    print(meta['day'], 'rows', meta['rows'], 'requests', meta['requests'], 'as_of', meta['as_of'][:16], 'OK' if ok else 'HASH MISMATCH')
gaps = [str(a + datetime.timedelta(days=1)) for a, b in zip(days, days[1:]) if (b - a).days != 1]
print('missing days after:', gaps or 'none')
"
zcat data/rounds/rounds-2026-12-05.csv.gz | head -3                  # eyeball the columns
```

Use `.venv/Scripts/python` (Git Bash on Windows) or `python` if it is on your path. It prints one
line per day. Look for: no `HASH MISMATCH`, `missing days after: none`, and `as_of` at least
12 hours after the end of each day. This illustrative inspection script
**prints**, but does not fail on, a hash mismatch or missing day; stop before
`dvc add` on either. Check filename/day agreement, sidecar presence, expected
UTC range, uniqueness, mode/model/config provenance and actual row counts.
A zero-row day needs explanation; request rates are workload-dependent,
not a fixed 48 × 1,000 admission requirement.
That delay is an admission rule, not proof of complete labels: metadata records
the actual cutoff and only labels available then are included. Keep data and
sidecar together; investigate missing/late rows before adopting a version.
`outcome_json` and the label are post-departure evidence, never predictors.
The exporter excludes fallback and unlabelled predictions, defaults to
live/manual, and only includes labels available at `as_of`; it is not an
export of all received requests. Keep sandbox separate. A 12-hour wait is
based on earlier observed delays, not proof that future labels are complete.

## 5. Create the new data version

```bash
dvc add data/rounds                 # recomputes the hash; creates or updates data/rounds.dvc
dvc push data/rounds.dvc            # uploads only the files that are new to VM1
```

`dvc add` prints a new `md5` for the folder: write it down for step 6.

## 6. Record it and commit

Add one row to the "Version record" table in `docs/dvc/0_SETUP_AND_USAGE.md` (version number, the
`md5` from `data/rounds.dvc`, number of files and days, tag name). Then:

```bash
git add data/rounds.dvc docs/dvc/0_SETUP_AND_USAGE.md
git commit -m "feat(dvc): add evaluator rounds 2026-12-01 to 2026-12-05"
git push -u origin data/rounds-2026-12-05
gh pr create -R LAIA-Project/LAIA --base develop --title "feat(dvc): add evaluator rounds 2026-12-01 to 2026-12-05"
```

The commit message follows Conventional Commits and describes which days were added. Do not
push to `develop` directly.

## 7. Review, merge, tag

1. Ask a teammate to review the PR and wait for the CI checks.
2. Merge only with explicit authorization, another team member's approving
   review and required checks. Follow the agreed merge strategy; Conventional
   Commits also applies to merge/squash messages. Restorability requires the
   reviewed pointer tree, not preservation of a particular feature-branch SHA.
3. With separate tag/push authorization, tag the actual reviewed merge result:
   ```bash
   git fetch origin && git tag -a rounds-2026-12-05 -m "Evaluator rounds up to 2026-12-05" origin/develop
   git push origin rounds-2026-12-05
   ```

## 8. Check that a fresh checkout can restore it

Use a separate clean checkout/worktree with authorization; do not detach or
overwrite a dirty working tree merely to test restoration.

```bash
git switch --detach rounds-2026-12-05
dvc pull data/rounds.dvc && ls data/rounds | wc -l          # file count = 2 per day
```

## What can go wrong

| Problem | What to do |
| --- | --- |
| Added a wrong file before step 5 | Preserve the evidence; remove it from the proposed dataset only with authorization, then revalidate. Do not delete the original export. |
| Already ran `dvc push` with a wrong file | Correct the reviewed snapshot with authorization and republish. An unreferenced remote object may retain sensitive rows and consume space; do not assume it is harmless or run garbage collection indiscriminately. |
| `dvc push` cannot connect | VPN, your user in `.dvc/config.local`, group `laia-data` on VM1. |
| `dvc add` says the output is ignored by Git, or plain `dvc status` finds nothing | `.gitignore` must list the data folders by name (`/data/rounds/`) and have no `!` rules under `data/`; update your branch from `develop`. |
| Version needed for a retraining | Note the tag; in the training run record the `md5` of `data/rounds.dvc` (and never use the `outcome_json` fields as features). |

Nothing here removes data from VM3. Delete old exports there only after the version is merged
and the restore in step 8 worked, with separate deletion authorization and
retention/backup review. Versioning rounds neither retrains a model nor makes
their outcomes legal pre-departure predictors. MLflow registration, release
adoption and deployment remain separate reviewed steps.
