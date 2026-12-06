# Guide: register evaluator rounds as a new data version

The daily cron on VM3 writes one file per UTC day into `/srv/laia/rounds-exports/`. Turning those
files into a **data version** is a manual, reviewed step: it is a commit of the pointer file
`data/rounds.dvc`, so it follows the team rules (task branch from `develop`, pull request,
review by someone else, Conventional Commits). Do it when you need a reproducible dataset, for
example before a retraining or once a week. One version can hold many days.

Commands are for Git Bash or Linux. You need the university network or VPN, DVC set up as in
[the setup guide](0_SETUP_AND_USAGE.md), and `jq`.

## 1. Check what is waiting on VM3

```bash
ssh laia-monitor 'ls -lh /srv/laia/rounds-exports/ | tail -20; tail -5 /var/log/laia-rounds-export.log'
```

Every day should have a `rounds-YYYY-MM-DD.csv.gz` and a `.csv.gz.meta.json`. A day missing here
is a failed or skipped run: read the log, and backfill with `DAYS=<day>` while the ledger still
has the rows (live rows are pruned after 30 days).

## 2. Start a task branch from develop

```bash
git fetch origin
git switch -c data/rounds-2026-12-05 origin/develop       # name it after the last day you add
```

## 3. Get the files already versioned, then add the new ones

```bash
dvc pull data/rounds.dvc 2>/dev/null || mkdir -p data/rounds   # the first time there is no pointer yet
ls data/rounds | tail -4                                       # which days are already in
scp 'laia-monitor:/srv/laia/rounds-exports/rounds-2026-12-0[1-5].csv.gz*' data/rounds/
```

Copy only days that are not already in `data/rounds/`. Never edit or rename a file in there.

## 4. Check the files before versioning them

```bash
for f in data/rounds/*.csv.gz; do
  expected=$(jq -r .sha256 "$f.meta.json"); actual=$(sha256sum "$f" | cut -d' ' -f1)
  [ "$expected" = "$actual" ] || echo "HASH MISMATCH: $f"
done
jq -c '{day, rows, requests, as_of}' data/rounds/*.meta.json         # one line per day
zcat data/rounds/rounds-2026-12-05.csv.gz | head -3                  # eyeball the columns
```

Look for: no `HASH MISMATCH`, no day with `rows` 0 (unless nothing was sent that day), no gap in
the list of days, and `as_of` at least 12 hours after the end of each day.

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
2. Merge with a normal merge commit (not squash), so the commit that holds the pointer stays in history.
3. Tag the merge commit and push the tag:
   ```bash
   git fetch origin && git tag -a rounds-2026-12-05 -m "Evaluator rounds up to 2026-12-05" origin/develop
   git push origin rounds-2026-12-05
   ```

## 8. Check that a fresh checkout can restore it

```bash
git switch --detach rounds-2026-12-05
dvc pull data/rounds.dvc && ls data/rounds | wc -l          # file count = 2 per day
```

## What can go wrong

| Problem | What to do |
| --- | --- |
| Added a wrong file before step 5 | Delete it from `data/rounds/` and redo step 5. |
| Already ran `dvc push` with a wrong file | Fix it and run step 5 again. The extra object stays in the store, unreferenced, and does no harm. |
| `dvc push` cannot connect | VPN, your user in `.dvc/config.local`, group `laia-data` on VM1. |
| `dvc add` says the output is ignored by Git | `.gitignore` must contain `!/data/*.dvc`; update your branch from `develop`. |
| Version needed for a retraining | Note the tag; in the training run record the `md5` of `data/rounds.dvc` (and never use the `outcome_json` fields as features). |

Nothing here removes data from VM3. Delete old exports there only after the version is merged
and the restore in step 8 worked.
