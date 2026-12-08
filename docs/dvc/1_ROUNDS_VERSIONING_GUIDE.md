# Guide: register evaluator rounds as a new data version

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

Every day should have a `rounds-YYYY-MM-DD.csv.gz` and a `.csv.gz.meta.json`. A day missing here
is a failed or skipped run: read the log, and backfill with `DAYS=<day>` while the ledger still
has the rows (live rows are pruned after 30 days). The log file only exists after the first
cron run, so `tail` fails until then.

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
line per day. Look for: no `HASH MISMATCH`, `missing days after: none`, no day with `rows` 0 (unless
nothing was sent that day), about 48 requests of 1,000 rows on a normal day, and `as_of` at least
12 hours after the end of each day.
That delay is an admission rule, not proof of complete labels: metadata records
the actual cutoff and only labels available then are included. Keep data and
sidecar together; investigate missing/late rows before adopting a version.
`outcome_json` and the label are post-departure evidence, never predictors.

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
| `dvc add` says the output is ignored by Git, or plain `dvc status` finds nothing | `.gitignore` must list the data folders by name (`/data/rounds/`) and have no `!` rules under `data/`; update your branch from `develop`. |
| Version needed for a retraining | Note the tag; in the training run record the `md5` of `data/rounds.dvc` (and never use the `outcome_json` fields as features). |

Nothing here removes data from VM3. Delete old exports there only after the version is merged
and the restore in step 8 worked.
