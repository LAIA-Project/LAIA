# Current project state

## Monitoring flight-date fix on VM3 — commit proposed; awaiting approval — 2026-12-11 — brunodu

- PR #56 (`390208d`) was approved and merged into `develop` by jnmonsanto
  (merge `49b7726`, 2026-12-11 20:19 UTC); the develop push CI passed. Its own
  `pull_request_target` CI runs ended in `startup_failure` (cause not found;
  `main` already had the new workflows); a manual CI run on `390208d` passed.
- Deployed to VM3 on 2026-12-11 at about 20:39 UTC: image
  `sha256:6aef0699…` built from `49b7726`, release
  `/opt/laia/monitoring/releases/20261211-49b7726` (develop's
  `deploy/monitoring` plus the local, not yet committed new-IP files), six healthy
  containers, healthz 200, ledger version 4. Online backup before the switch:
  `/srv/laia/monitoring-backups/flight-date-vm3-20261211-203606` (566 requests,
  566,000 predictions, integrity ok). The previous release `20261125-ccb85f0` and
  image `sha256:0dc2d281…` are kept for rollback.
- Class-share metrics work in both modes. The live flight-date table failed:
  the `GROUP BY` sorted every retained row in a temporary file and the container's
  `/tmp` is a 64 MB tmpfs (`database or disk is full`). Reproduced locally with the
  same limits; the earlier local simulation had run without them.
- Fix on `fix/monitoring-flight-date-streaming` (from `49b7726`): stream the rows and
  count them in Python; a regression test checks the query plan has no temporary
  B-tree or automatic index. 306 monitoring tests, ruff and mypy pass; under VM3
  limits (read-only root, 64 MB `/tmp`, 512 MB, 0.5 CPU) the new code returns the
  same 1,029 live groups as the old query, in about 3.4 s.
- After merge the image must be rebuilt and VM3 redeployed with the same
  prepare/switch procedure. The new-IP files still need their own PR.

## Monitoring class-share comparison and flight-date performance — commit approved; outcome pending — 2026-12-11T19:46:10+00:00 — brunodu

brunodu approved commit, push and a PR into `develop` for branch
`feat/monitoring-flight-date-performance`, created from `origin/develop` `50e27cb`
in a separate worktree. The main checkout stays on `fix/leaderboard-review-followups`
with its unrelated uncommitted VM IP files, untouched.

- Exports `laia_monitor_class_share{class,source}` (predicted versus actual class
  shares over the same labelled predictions in the model window).
- Adds display-only `laia_monitor_flight_date_*` gauges from
  `MonitoringStore.flight_date_counts` (SQLite `GROUP BY` over all retained
  predictions, 31 newest `FL_DATE`s per model, no alerts; a failure there is logged
  and does not stop the main report).
- Grafana: predicted (blue) versus actual (grey) class-share bars and a
  "Performance by flight date" table. No schema change; VM2 behaviour unchanged.
- Verified on the develop base: 305 monitoring tests, ruff (whole repository),
  mypy (69 files). A local run of the central service with VM3-shaped traffic
  (866,000 live and 144,000 sandbox predictions) matched the 2026-12-11 VM3 check
  (live macro-F1 0.332 versus 0.318, severe recall 0.006 versus 0.006). On the
  development PC one all-mode refresh took about 6.5 s, of which flight-date grouping
  took about 2.1 s; VM3 timing is not measured. The live flight-date cadence on VM3 is
  unknown; the simulation assumed one date per 6 hours.
- Delivery and Deployment workflows were `disabled_manually` when checked on
  2026-12-11. VM3 needs a new monitoring image and dashboard file after merge,
  which requires separate authorization. Commit hash, push result and PR URL are
  pending next-interaction backfill.

## Full-scope publication approved; outcome pending — 11 December 2026 — @jnmonsanto

Requester approved the exact 46-path proposal and normal push to
`origin/final-steps`, updating PR #53 without merging. Message:
`chore: finalize report, CI safeguards and artifact provenance`; no trailer.
Pre-commit checks: 14 focused tests pass, path allowlist matches, no detected
credential-pattern matches in pending text/ZIP members. Historical credentials
are not purged by their current-file deletion. Commit/push results and final
checkout status remain pending at the logging cutoff and require next-turn backfill.

## Full-scope commit proposal rechecked — 11 December 2026, 18:34 UTC — @jnmonsanto

Live `final-steps` and remote head remain `72564e2`; PR #53 remains open/draft
to `develop`. All 46 pending paths match the existing full-scope allowlist.
Focused policy checks rerun: 14 passed, 45 deselected. The broader earlier
missing-`joblib` limitation is unchanged. Exact proposed message:
`chore: finalize report, CI safeguards and artifact provenance`, without
co-author trailer per the recorded request. Awaiting explicit approval before
staging/commit/push; no merge requested. See the [proposal](../planning/REPORT_COMMIT_PROPOSAL_2026-12-11.md).

## Early pilot schemas recovered — 11 December 2026 — @jnmonsanto

The current24-page report includes23model/versionfeature rows. Both earlypilotlogicalschemas are recovered from pinnedsource/datum records; fittedPCA/vocabulary state remains unavailable. This supersedes earlier unknownlogicalschema notes. Overleaf/rootPDF/sourcepackage synchronized; changes uncommitted.

## Current report — exact features,24pages — 11 December 2026 — @jnmonsanto

The latest report has fivechapters,16tables and15visualassets. Table4 lists21model/versionfeaturedefinitions andselectionroutes; Table5 expands history/context. Earlier23/35/39pageentriesarehistory. Overleaf/rootPDF/sourcepackage synchronized. Twoearlypilotschemasremain explicitlyunverified; no commit/push.

## Current report — 23 pages — 11 December 2026 — @jnmonsanto

The latest report uses the five assignment topics,17tables and15visualassets. It supersedes the35/39-page snapshots below. See [current report guide](../report/README.md). Overleaf/rootPDF/sourcepackage synchronized; changes uncommitted.

## Workflow documentation refreshed — 11 December 2026 — @jnmonsanto

README/CI guide now cover all five local workflow definitions, purposes,
per-job hosted/VM placement and explicit commit/push/PR/merge/manual event
matrices for develop/main. No main-targeting PR CI is configured. Live 16:59
GitHub reads confirm private/main, active CI/Staging, disabled Delivery/
Deployment, absent moderation and older published PR CI. Documentation clearly
separates local policy changes from live enforcement. 240 local links/anchors
pass; all workflow/runner labels covered; prior code/test bytes unchanged.

## Local external-PR policy — 11 December 2026 — @jnmonsanto

Implemented requested collaborator-only PR handling, plus explicitly approved
self-hosted CI gate. New hosted moderation workflow closes opened/reopened
non-collaborator PRs without checkout; trusted-base CI checks collaborator
status on a hosted runner before either VM job checks out PR code. Unknown
authors/API failures cannot reach those jobs. Push/manual behavior preserved.
Six implementation/test/documentation paths changed; 16 focused tests and
workflow lint passed. Uncommitted/unpublished; no visibility or remote change.
Credential history still requires separate remediation before public exposure.

## Copilot synchronized with Codex records — 11 December 2026, 16:40 UTC — @jnmonsanto

Current local HEAD is `72564e2117e74438cffba80e5732cec7869ef16a`
on `final-steps`. This documentation/report commit was published according
to the recorded push verification. A fresh read-only GitHub check confirms
[PR #53](https://github.com/LAIA-Project/LAIA/pull/53) remains open/draft,
targeting `develop` at that exact head. The final local report has **39 pages**
and the latest authoring records describe **14 figures**; older 38-page/
13-figure summaries below are superseded.

The latest recorded GitHub deployment investigation identifies Decision Tree,
seed 42, MLflow version 11; this sync did not probe the live VM or repeat
deployment inspection. ExtraTrees/version 13 remains separate Q4/staging
evidence; historical/cascade research was not released.

The explicit subsequent credential-removal request was executed locally:
the credential file is absent, its deletion is uncommitted, and GitHub/history
were not purged. Do not restore it from older preservation instructions.
Data/model pointers and existing memory work remain uncommitted; index empty.
See [sync log](interactions/2026-12-11.md#copilot-codex-sync-20261211-1640--jnmonsanto).
No source, model, infrastructure or remote mutation in this refresh.

## Documentation commit awaiting approval — 11 December 2026 — @jnmonsanto

Current deliverable is the **39-page** report with **14 figures**, including the section 7.1 VM table/connection schematic; earlier 38-page/13-figure entries below are dated history. Root `report.pdf` matches the downloaded Overleaf PDF. [Commit proposal](../planning/DOCUMENTATION_COMMIT_PROPOSAL.md) covers documentation/report/related records only on `final-steps`; four existing data/model-pointer paths are excluded and will remain dirty. No staging, commit or push performed. No co-author trailer requested.

## Copilot context synchronized after Codex report work — 11 December 2026 — @jnmonsanto

Loaded Codex's report reconciliation, authoring/completion log, report guide,
current README and shared state. Independently verified all 50 report-checkpoint
files and 97 local manifest rows; package/source/13-figure parity and 52 rendered
contents items pass. The current report is 38 pages, not the superseded draft.
Live Overleaf compile/persistence remains Codex's recorded verification, not
a new browser check. No report, README, model or deployment changes in this sync.

## Scientific report and shared visual comparison — 11 December 2026 — @jnmonsanto

Reconciled README and38-page final scientific report with the retained production tree/version11, separate ExtraTrees/version13 Q4/staging and unreleased historical/cascade work. Both include13shared figures, feature tables, curves, matched controls and selection-bias limits. Live Overleaf updated and persists after reload;Errors0/Warnings2. No liveVM/prod change. See [reconciliation](REFRESH_2026-12-11_REPORT_REVISION.md).

## Probabilistic research retained, not released — 11 December 2026 — @jnmonsanto

Requester confirmed the final release decision: insufficient time to
confidently commission changed CI/CD, DVC/history, monitoring, stateful
serving and complete the new model's Q4 test. The existing production model
was retained; the research branch was not promoted to staging/production.
Candidate/October-seed storage did occur and must not be confused with rollout.

The supplied 50-page old probabilistic report was analyzed against pinned
70b7675 research reports. README now contains five architecture/results/
cost tables, chronological rationale, availability/cold-start rules,
local-vs-Q4/seed-mean-vs-artifact/policy-selection distinctions, blockers and
qualified future potential. Cascade lost matched macro-F1 to flat LightGBM;
0.426893 remains in-sample policy selection. No predicted future gain.

Fresh read-only GitHub evidence resolves the last successful production
record: Deployment47880120419, release r47876601339-1, tree seed42, MLflow
version11, SHA d22340b828e96196312d28f99481aabf11686ff33ab5ee9c30971ed72b302edb.
Its exact artifact Q4 macro-F1 is 0.33267561745383517, not the legacy tree
family mean 0.3313262001399394. ExtraTrees45/version13 remains separate
Q4/staging evidence, not successful production evidence. No live VM probe.
See [production evidence](snapshots/2026-12-11-probabilistic-production-evidence.json).

README/lifecycle documentation only, plus mandatory records; source, PDF,
models, DVC/VM state and remote configuration unchanged. No training/Q4 run,
commit/push/deployment. Earlier pending-release research notes are historical.

## README scientific presentation — 11 December 2026 — @jnmonsanto

README now uses neutral experiment/implementation descriptions rather than
requester or contributor activity attribution; the project-team roster and
scientific provenance/limitations remain. Its single contents list is at the
top and links all 40 sections/subsections in order. Navigation/wording and
whitespace checks passed. No implementation or remote change.

## CI placement rationale clarified — 11 December 2026 — @jnmonsanto

Requester clarified that VM-hosted CI was chosen for paid GitHub usage
avoidance and security. README, lifecycle, CI summary and runner decision now
explain hosted Actions compute allowance/overage rather than authentication
token fees, plus private execution/network/credential control and the
persistent-runner PR-code risk. No invoice or current hardening was verified.
This is distinct from the VM-capacity-driven move of model search to local
execution. Documentation only; no workflow, VM or Git publication changes.

## VM1 DVC synchronized — 11 December 2026 — @jnmonsanto

User expressly authorized VM1 DVC publication, then selected the original
verified local development manifest, both existing operational/historical
research bundles, and remote-only Q4 verification. DVC 3.67.1 add/push
succeeded, nine objects pushed. Current development directory:
`08116058b4c7526c5507bd1b79190e55.dir`, 587,762,597 bytes/22 files.
All 21 ZIPs were already identical; only manifest provenance changed.

Operational/research directory hashes remain respectively
`9bbc77be23b08a37d0aa2b28f8100f64.dir` and
`96f28628304a9581933c38767f291e6c.dir`; local pointers now exist on
final-steps, without importing their later-branch code or adopting a release.
Local/remote status for these three targets returned `{}`; actual local
development-input adapter passed. Independent VM1 hashing verified all 38
unique file objects/five directory objects including unchanged Q4 and the
preserved previous development version. No Q4 pull/scoring, model load,
training, GC, Git commit/push, workflow or deployment.

Current store access is verified for the authorized SSH account, not runner
service identity, monitoring/MLflow commissioning or backup status.
Pointers/docs remain uncommitted; other Git checkouts still select their old
pointers. See [current versions](../dvc/0_SETUP_AND_USAGE.md#current-synchronized-versions--11-december-2026)
and [verification evidence](snapshots/2026-12-11-dvc-sync-remote.json).

## Documentation and release evidence audit — 11 December 2026 — @jnmonsanto

On `final-steps` at `264dc08`, documentation now joins the complete notebook /
top-k / staged / compact / temporal history with the later branch-qualified
history/cascade work. Start at the [lifecycle guide](../planning/PROJECT_LIFECYCLE.md)
for rationale, exact periods, runnable local commands, tests and tool integrations.
This branch does not contain the later operational implementation at `70b7675`;
carried-over entries below remain attributed history, not current source state.

Fresh read-only GitHub evidence supersedes pending mixed-release notes:
Delivery 48111304768 and Staging 48114740458 succeeded on 8 December.
ExtraTrees45 won frozen Q4 evaluation over 1,725,357 flights, macro-F1
0.3519296614; candidate evidence records MLflow flight-delay-model version 13.
The earlier latest Deployment 48107944920 failed its identical-staged-content
gate. As observed on 11 December, CI/Staging are active and Delivery/Deployment
are disabled manually. This does not establish a current production model,
MLflow alias or VM service; no VM was contacted.

DVC's verified development-input adapter exists, but completed original-ZIP
studies/later replay are not a DVC training DAG. Local search/fitting/validation
is separate from VM1 no-fit Q4 release testing and subsequent Staging smoke.
The 0.426893 later cascade score is reused-label policy selection, not an
independent test or a model available on this branch.

Final validation passed: 355 local links/anchors across 13 narrative documents,
seven pinned cross-branch targets and whitespace checks. Scoped checkpoint:
12 existing documents modified, one lifecycle guide added, 64 covered paths
unchanged; implementation/config/workflow/test/notebook bytes remain at HEAD.
An attempted compact dry-run with system Python stopped at missing `joblib`;
no data/training/dependency installation occurred. No code/workflow/model,
VM, commit, push or remote configuration was changed.

## Branch context — 11 December 2026 — @jnmonsanto

The current branch `final-steps` starts at develop commit `264dc08`.
Later entries below describe work on the separate
`feat/probabilistic-delay-features` branch and do not imply that its code
exists on `final-steps`.

## Publication verified — 11 December 2026 — @jnmonsanto

Commit `70b767570fb463a7fd5ea9194c7ae02c26459b39` was pushed to
`origin/feat/probabilistic-delay-features`; remote and local hashes matched.
The prior clean status preceded mandatory backfill, which now modifies memory.
The latest direct-release work remains unfinished with three prior test
failures.

## Publication preparation — 11 December 2026 — @jnmonsanto

The user approved committing all 261 nonignored changed paths, including the
generated operational-release bundle, on `feat/probabilistic-delay-features`
and pushing that branch to `origin`. Commit and push outcomes are pending.
The most recent direct-release changes remain unfinished; the preceding
focused run reported 98 passed, 3 failed and 1 skipped.

## Lifecycle documentation reconciliation — 11 December 2026 — @jnmonsanto

The [lifecycle guide](../planning/PROJECT_LIFECYCLE.md) now connects the
initial feature and logistic studies through the operational cascade, with
commands, chronological boundaries, DVC, CI, no-fit Q4, serving, monitoring
and release gates. README and the DVC, CI/CD, monitoring and search guides
now distinguish current local implementation from older workflows; obsolete
notebook training instructions were corrected. A local compact dry-run
reported 48 recipes, 1,625 maximum fit attempts and 15 validation
evaluations. A 304-link/anchor check and scoped whitespace checks passed.
No release or experiment was run. Existing commit/push proposal was
superseded and needs refreshed scope and explicit approval.

## VM1 Q4 seed provision — 11 December 2026 — @jnmonsanto

José authorized VM1 Q4 seed provisioning and two GitHub variables. The
422 MiB October seed was transferred and verified at
`/srv/laia/operational-q4/october-seed.sqlite`, SHA-256
`c537d10a2093db2269290fb6a7840205415daf3908b07756b5d2c0a950a9c467`.
The shared results directory is `/srv/laia/operational-q4/results`; both
repository variables reference these paths. ACLs allow the training runner
to write and the staging runner and container UID 10001 to read the
appropriate files. Local Q4 workflow source now unmasks the exported
January seed's inherited read ACL. Q4 has not run and actual runner access
has not been exercised. VM1 had about 11 GiB free before transfer; capacity
for a complete Q4 run remains unknown.

## Local release-chain integration — 11 December 2026 — @jnmonsanto

Local workflows connect the DVC Q4 evaluation to Delivery, Staging and
main Deployment using source/candidate/seed evidence, MLflow and an
operational API/shipper rollout with attempted rollback. The legacy jobs
are disabled in the local checkout. José authorized disabling the live
Delivery and Deployment workflows; GitHub reported both
`disabled_manually`, while Staging remained active. No Q4 evaluation, seed transfer,
VM rollout, Git commit or push occurred. Bootstrap ordering, real
monitoring delivery, VM readiness, Q4 duration and the unmet
populated-history latency target remain unresolved. See the
[work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md#local-release-chain-integration--11-december).

## DVC candidate publication — 11 December 2026 — @jnmonsanto

After VM1 DVC permissions changed, the previously authorized candidate-only
push succeeded (six objects); DVC subsequently reported the local candidate
cache and remote in sync. `models/operational-cascade.dvc` remains
untracked. Q4 DVC status reported its files as remote-only; Q4 archives were
not pulled or evaluated. The local DVC-backed Q4 workflow now requires the
separately verified history seed and produces release evidence. Focused
tests passed, but the workflow is uncommissioned and Delivery, Staging
and Deployment remain unwired. The live default-branch legacy Delivery
is still enabled. A follow-up tracking validation edit initially denied by
an SDK hook error was retried after José's continuation request and passed
focused checks.

José selected the GitHub route and January 2024 replay. Locally, trusted
`develop` CI pulls the candidate from DVC, and Q4 can export a
cutoff-safe January seed from its checkpointed callback ledger without
refitting or rerunning predictions. Synthetic cutoff tests pass, but Q4,
the seed export and its Delivery/Staging/Deployment handoff have not run
on the VM. Full deployment and populated-history latency remain unverified.

## Overleaf synchronization — 11 December — José Nuno Monsanto

Read-only reconciliation of recent experiment and operational evidence is recorded in
[the report refresh](REFRESH_2026-12-11_REPORT.md). The latest 0.426893 macro-F1
is in-sample policy selection on reused validation labels; it is not an independent
test. Live Overleaf source was updated and survived a reload; its 37-page PDF compiles
with zero errors and two package warnings. The November detail is labelled historical. Existing implementation
work and unfinished release integration are preserved.


## Operational release admission preparation — 11 December 2026 — @jnmonsanto

José specified full Q4 evaluation before Staging and deployment from
`main`. Local work added Q4 report/evidence artifact generation and
source/run/candidate/data/seed admission checks, including successful
same-source CI provenance. Delivery, Staging and Deployment are **not
yet connected** to the cascade or these checks; the legacy Delivery job
remains disabled. The Q4 workflow has not been dispatched. The measured
72.636-second populated-history request and January history handoff remain
unresolved; an eight-hour Q4 overrun is only a risk, not a measurement.
No commit, push or deployment has occurred. See the latest interaction log
and [limited checkpoint](snapshots/2026-12-11-release-admission.tsv).
Read-only inspection found the three GitHub runner services online, with
runner accounts in the Docker group and release-directory ACLs. The SSH
account could not inspect Docker containers; José chose to skip that
inspection. The live services and operational monitoring remain unverified.

## Seed-enabled local preparation — 11 December 2026 — @jnmonsanto

The optional separately verified historical seed, seed-aware direct serving
and chronological synthetic Q4 replay are implemented locally. The seed
is separate from actual monitoring predictions and binds to the candidate,
config, timezone and operational database. Synthetic focused checks passed;
see the [work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md#seed-enabled-local-continuation--11-december).
The README now describes the development sequence, entry points, direct
architecture and seed limitations. A new local image was built and passed
an isolated unseeded real-candidate smoke; the older exported image does not
include the seed adapter. An August–September development seed build was
started; its completion and coverage were not yet verified at this entry.
No Q4 data, VM, remote Git operation or deployment was used. Production
history availability, realistic latency, monitoring and the actual release
workflow integration remain open.

Subsequent seed verification found 550,398 rows and SQLite integrity
`ok` in `../../artifacts/operational-direct-2026-12-11/history-seed-2023-10-01.sqlite`,
SHA-256 `c537d10a2093db2269290fb6a7840205415daf3908b07756b5d2c0a950a9c467`.
Its build exited with a temporary-directory cleanup error after creating
the file; the verified-empty residue was removed and the cleanup mechanism
was changed and tested on the same filesystem. The seed's receipt times
are simulated; it does not supply January 2024 history or establish Q4
evaluation, deployment or realistic performance.

An isolated local seeded real-candidate smoke returned HTTP 200 for one
synthetic flight in 72.636 seconds (one CPU, 3 GiB container limit,
550,398-row seed), exceeding the 30-second target. This confirms a release
blocker rather than production readiness; it is not a full Q4 or VM test.

The local Q4 evaluator also supports a separately trusted three-archive
SHA-256 manifest, checked before and after evaluation, as an alternative to
DVC. A separate manual direct-Q4 workflow uses the Git candidate, verified
seed and reviewed manifest; it is not commissioned or dispatched. Synthetic
three-month tests passed. Delivery/Staging/Deployment remain unintegrated;
Q4-to-January handoff, latency and production-history availability remain
open. See the [operational work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md#seed-enabled-local-continuation--11-december).

## Direct candidate handoff prepared locally — 11 December 2026 — @jnmonsanto

José requested preparation without DVC and a README chronology. The README
now covers the historical-feature studies, two-stage model, selected
decision policy, validation and release limits. The tested local image was
exported as `../../artifacts/operational-direct-2026-12-11/operational-image.tar`
(SHA-256 `8cf7656b912fe7feb0995c6072de3fd15962c5f2f075727a5f36496952822c9c`);
archive runtime configuration and layer diff IDs match the local image.
The candidate bundle remains separate. Destination transfer, VM image
loading, deployment, traffic switch and the remaining acceptance gates have
not been completed; see `../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

The original image predates the assignment request adapter. Its successor,
`../../artifacts/operational-direct-2026-12-11/operational-image-assignment.tar`,
SHA-256 `014bd62d57cd1863a3d8802cc6791bae664788206b2d76c595a8d1fe558c9465`,
was rebuilt locally and tested with the real frozen candidate. Metadata-free
assignment requests now default to live with generated unique IDs as José
selected; explicit invalid metadata remains rejected. This local fix does
not yet integrate the operational model into the GitHub release workflows.
José subsequently selected a Git handoff. A verified bundle was prepared in
`../../models/operational-release/`, and CI source gained an isolated real
candidate smoke check. These changes remain uncommitted; Delivery, Staging
and Deployment still require cascade-specific integration and commissioning.

The 500,001-event synthetic prototype benchmark has completed: 1,000 feature
rows matched; original/materialized feature assembly took 62.854/31.943
seconds, excluding HTTP and model inference. One-time materialization took
7,688.526 seconds. The prototype is not integrated and does not demonstrate
the 30-second end-to-end target. See the operational work plan.

## VM1 DVC publication blocked — 11 December 2026 — @jnmonsanto

José authorized pushing only the selected operational candidate to the
configured VM1 DVC remote. After verifying the SSH host and confirming
the VM account, DVC could read remote status but the push failed with
permission denied. The account is not a member of the `laia-data` group;
the remote cache directory is group-owned by `laia-data` and not writable
by the account. Remote status reported all five candidate files and their
directory object as new, so publication has not been verified. No Git
commit/push, Q4 dispatch or deployment occurred. Resolve access through
an authorized administrator or an already authorized account; do not make
the DVC store world-writable.

## Real-model local batch check — 11 December 2026 — @jnmonsanto

The actual operational candidate returned 1,000 classifications for
generated synthetic flights in 0.2675 seconds, using a one-CPU, 1-GiB
local container with empty history. Six focused synthetic backup,
shipper/retention-guard and metrics tests passed. This is not a
populated-history or VM latency measurement and does not resolve safe
retention, capacity or VM recovery. See
`../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

## Local operational candidate DVC pointer — 11 December 2026 — @jnmonsanto

The selected-policy candidate is locally DVC-tracked at
`../../models/operational-cascade.dvc` and
`../../models/operational-cascade/`, with DVC 3.67.1 status up to date.
The directory object and five cached files were checked against the
candidate; the trusted loader and exact policy also passed. A six-flight
generated synthetic partial run exercised the real candidate through the
no-fit evaluator; ten targeted tests passed. No real Q4 data or VM was
used and no DVC push or publication occurred. The pointer and ignore
change are unstaged, and original training data lacks verified DVC lineage.
Delivery remains disabled and the other release gates remain open. See
`../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

## Minimum local deployment preparation — 11 December 2026 — @jnmonsanto

The selected-policy candidate was packaged without fitting or publication
at `../../artifacts/operational-policy-bundle-2026-12-11/`, including its
verified airport mapping and `bundle.json` hashes. Its trusted report
SHA-256 is `87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`.
The existing local operational image loaded this real candidate and
passed a one-flight synthetic smoke for health, classification, indexed
callback, authenticated metrics and queue, and persistence/idempotence
after restart. Compose configuration and six targeted tests passed. This
does not validate populated-history latency, VM deployment or operational
readiness. Feature-store performance, retention/capacity, VM monitoring
and recovery, no-fit evaluation/lineage and release integration remain
open; see `../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.
No VM transfer, publication, deployment, commit or push occurred.

## Locally installed decision policy — 11 December 2026 — @jnmonsanto

At José's request, the selected multiplier policy
`[1, 3.5, 6.481417095341909]` was installed without refitting in a new
local candidate at `../../artifacts/operational-policy-2026-12-11/`.
Its report SHA-256 is
`87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`.
The original recovered candidate is unchanged. The trusted loader
verified the new candidate; probabilities were unchanged and the expected
confusion matrix was reproduced. Macro-F1 0.42689 was measured on the
same 2023 examples used to select the policy, not an independent test.
Coverage scenarios were rescored; original recovery limitations remain.
No serving default, VM, deployment, publication, commit or push changed.
See `../model-development/experiments/2026-12-11-operational-decision-diagnostic.md`.

## Interrupted replay recovery — 11 December 2026 — @jnmonsanto

José requested continuation without repeating the four-hour cutoff. At
01:57 UTC, a separate local recovery and automatic training/validation
pipeline started as detached shell `2622`; the Python recovery process
was verified alive with a 48-GiB address-space limit. It does not impose
an overall deadline. The original partial files remain untouched.
Thirteen targeted tests passed, including uninterrupted/recovered parity
with a very late arrival; Ruff and mypy passed. Recovery first verifies
input hashes, membership, history and replayed overlap. The original
operational source hash at replay startup and exclusion counters were not
persisted; this limitation is recorded in recovery evidence. At about
02:13 UTC recovery completed with 200,000/10,000/10,000/10,000 partition
rows and 101 rows in each coverage scenario; 882 overlapping partition
rows and 90 overlapping coverage rows were checked. Prepared evidence
SHA-256 is `28cfcb922d23b7bd57a7d600630ca6b842ee45bf68bcd9c21d06eeee460c7eb3`.
The automatic training and validation completed at 02:12:56 UTC. On
10,000 natural-prevalence validation flights accuracy was 0.7662 and
macro-F1 0.3514; all 755 severe cases were missed (zero severe recall).
Model, feature configuration and prepared-evidence hashes matched the
candidate report. This candidate is not suitable for deployment. See
`../model-development/experiments/2026-12-11-operational-recovery.md`. Log:
`/home/jnmonsanto/.copilot/session-state/f3ba37d3-85b4-4014-8b42-92a750957c18/files/operational-recovery-2026-12-11.log`.
No VM transfer, Q4 execution, publication, commit or push occurred.

The isolated feature-store benchmark completed at 04:25:50 UTC. At
500,001 concentrated synthetic events, all 1,000 feature rows matched;
the original restricted path took 62.854 seconds and materialized first
and repeat reads took 31.943 and 32.526 seconds. Those feature-only times
exceed 30 seconds and exclude model inference and HTTP. Adding the final
400,001 events took 7,688.526 seconds at low priority; peak RSS was
2,422,300 KiB. This prototype is not integrated or production-ready.

## Operational serving and active local replay — 10 December 2026 — @jnmonsanto

At 01:50 UTC on 11 December, the authorized local run exited with
`TimeoutExpired` at its four-hour limit during feature replay. The last
logged flight date was 24 September 2023; fitting and validation did not
start. Partial feature files remain under
`../../artifacts/operational-local-2026-12-10/features/`; no completed
candidate or run report was observed. See the later recovery entry above.

At 01:48 UTC on 11 December, an operational Compose template was added with
explicit resource limits, loopback binding and external candidate/state
and metrics-token mounts. A local no-fit synthetic candidate passed
Compose health, authenticated metrics, 1,000-row classification and
restart persistence. A separate optional operational-store HTTPS shipper
override passed configuration parsing only; the monitoring image and
endpoint were not run. Nine focused tests, Ruff and mypy passed. VM
integration, realistic latency, recovery and release remain unverified.

At 01:39 UTC on 11 December, the separate materialized-event prototype
included a bounded SQLite index; 24 API/ingestion tests covered selection
parity, atomic batch failures, simultaneous retries, old history and backup
during an uncommitted write. Ruff and mypy passed. It is not integrated with
the operational callback ledger; safe production retention, recovery,
concurrency and large-scale performance remain open. Replay had reached
27 August 2023; fitting had not begun.

At 01:24 UTC on 11 December, an isolated materialized-event codec prototype
passed event/feature parity, duplicate/conflict, provenance and DST fold
tests. A single 2,000-event synthetic microbenchmark measured 0.061 s
SQLite read plus decode versus 0.145 s original in-memory decode after
0.194 s up-front materialization; no cold-disk, full-request, actual-model
or VM claim is justified. It is not integrated into the operational store
or active run. Twenty API/ingestion tests, Ruff and mypy passed. Replay
had reached 23 July 2023; fitting had not begun.

At 01:13 UTC on 11 December, the exact local CI operational image build
and no-fit smoke passed with the latest factory, including metrics
authentication, zero-initialization, promtool parsing and callback retry
after restart. A synthetic empty-history 1,000-row request took 0.117 s;
this is not a real-model or VM latency result. Monitoring configuration
tests are now included in the CI no-fit selection; 28 targeted tests and
workflow lint passed. Replay had reached 26 June 2023; fitting had not begun.

On 11 December local operational alert rules for HTTP server errors,
classifications exceeding 30 seconds of application processing and queue
inspection failures passed Prometheus rule tests for firing and resolution.
The latest empty and populated factory metrics passed promtool; 179 selected
no-fit and monitoring tests passed with Ruff and mypy. VM scraping, routing
and production thresholds remain unverified. At 01:05 UTC replay had reached
7 June 2023; fitting had not started.

On 11 December an optional authenticated operational `/metrics` exporter
was added outside the active hashed source trees. It counts HTTP responses
and durations independently of durable prediction records and reports queue
availability. It is disabled without a read-token file; counters are
process-local, not durable, and actual VM scraping and alerts are unverified.
The full operational image was built locally and its synthetic 1,000-row
request and authenticated metrics passed `promtool check metrics`. At
00:54 UTC replay had reached 11 May 2023; fitting had not started.

On 10 December, a synthetic operational backup/restore check preserved
history-derived features, saved predictions and callback idempotency.
Separately, generic wall-clock monitoring retention deleted an event
still inside the target's flight-event window; do not apply that cleanup
to the operational database. Safe retention and capacity management are
unresolved; backup under concurrent writes and VM recovery remain untested.
The local monitoring CLI now protects operational shipping from generic
cleanup, requires an initialized database in `--operational-store` mode,
and refuses to run the central monitoring server against that database.
Synthetic prediction/label shipping and retry tests passed; the VM wiring,
direct-prune protection and long-term retention policy remain unresolved.
An isolated cache change reduced repeat decoding of 100,001 synthetic
events with capacity 50,000 from 12.269 to 6.997 seconds, while preserving
repeat event results. The prototype is not integrated; cold starts,
snapshot memory, concurrency and real inference remain unverified. The
expanded no-fit CI suite passed 127 tests; Ruff and mypy passed. After
refining delayed-label ordering and using loopback HTTP, 37 operational API
and monitoring integration tests and Ruff passed.

At 23:38 UTC, the run remained alive and replay had reached 27 October
2022; fitting and validation had not started. An isolated raw-row cache
prototype measured 17.379 seconds warm for history reading, decoding and
1,000 feature rows, excluding inference, while cold decoding alone took
57.186 seconds for 500,001 concentrated synthetic events; peak RSS was
1,901 MiB. Exact event and feature
parity passed on 100,001 synthetic events. This prototype is not connected
to serving; cold start, bounded-cache behavior and real-model/VM latency
remain unresolved. See the operational work plan for limitations.

At 22:59 UTC replay remained active and had reached 18 July 2022; fitting
had not started. The new isolated Gunicorn image was built locally with
Python 3.10.20 and the same recorded model-library versions as the running
training environment. A no-fit synthetic container served 1,000 instances
and persisted a callback across restart; selected CI tests passed 119,
with Ruff, mypy (125 files) and actionlint passing. With 100,001 synthetic
history events the same-sized batch took 12.94 seconds. At 500,001 events
and 64-MiB container `/tmp`, SQLite exhausted temporary storage and
returned HTTP 503. With 1 GiB temporary space the same-size batch completed
in 65.439 seconds, exceeding 30 seconds. The history is concentrated
synthetic data, not proof of actual model or VM latency, but exposes an
unresolved release blocker. Do not treat the image as production-ready.

The standalone operational API now shares feature assembly with replay and
uses the monitoring SQLite database for predictions, delayed callbacks and
an indexed arrival history. It preserves live/sandbox isolation, retry
results and monitoring events, and tests nulls, unseen origins and
callback exclusions. A trusted candidate loader checks the report, model,
configuration, runtime, source and timezone hashes before deserialization.
A synthetic local cascade served 1,000 requests within 30 seconds; this is
not a populated-history or VM benchmark. Retention and production
deployment remain unresolved.

The authorized local replay/train process started around 21:50 UTC as
detached shell `2356`, with output under
`../../artifacts/operational-local-2026-12-10/`. At 22:15 UTC it was
replaying 29 March 2022, with no fit or validation results yet; check
the process and console before reporting its current status. The process
uses eight model threads, a 48-GiB child address-space ceiling and a
four-hour deadline. Do not edit `laia_flights/` or `laia_operational/`
while it runs; source identity is checked before completion.

An inference-only Q4 evaluator and synthetic chronological test now exist.
It requires a clean local DVC Q4 target and an independently trusted
candidate report for full runs. DVC 3.67.1 clean/modified checks passed
against a temporary synthetic local target in an isolated environment;
real Q4 data were not tested. A manually dispatched VM Q4 workflow and
local candidate packager were added but have not run with an actual
candidate or on a VM. The existing Delivery workflow remains disabled.
The expanded no-fit CI selection passed 115 tests locally; full Ruff,
mypy (122 files) and actionlint passed. No VM access, actual Q4 test,
remote publication, commit or push occurred.

## Earlier operational replay checkpoint — 10 December 2026 — @jnmonsanto

The operational BTS adapter, day-ordered replay, feature materializer,
callback ledger and one-cascade local training entrypoint now exist. A
33-day non-Q4, no-fit benchmark processed 570,998 source rows and 100
targets in 121.77 seconds, with 1,385 MiB peak RSS; this does not establish
full-run performance. At that earlier checkpoint, synthetic cascade
training worked but no real operational run had started. The runner's address-space ceiling is
`RLIMIT_AS`, not an RSS measurement.

The no-fit CI selection passed locally (100 tests); full Ruff and mypy
passed. Seven focused runner/training
tests passed, including synthetic missing-numeric and unseen-category
model inputs; these do not verify the HTTP request contract. The previous
frozen research artifacts and source hash match their manifest. Their
smoke test could not run in the available Python 3.10 environment because
the recorded runtime requires Python 3.12.13.

At that checkpoint, serving/replay equivalence, missing-field and unknown-timezone behavior,
transactional monitoring, trusted DVC release, VM Q4 inference and batch
latency remain unverified or unimplemented. No VM access, Q4 testing,
deployment, publication, commit or push occurred.

## Operational prior foundation - 10 December 2026 - @jnmonsanto

The new [operational arrival-prior calculator](../../laia_operational/priors.py)
reuses the established research prior formulas while separating evaluator
receipt time from historical event time. It isolates modes, admits only
earlier flight dates and strictly earlier receipts, and uses scheduled
departure as an event-time upper bound. This bound is not evidence of the
evaluator's unknown logical request time. At that earlier checkpoint, the
calculator had not yet been wired to replay or measured. Python 3.10
no-fit CI selection then passed 79 tests; full Ruff and mypy passed.

## Local training and VM Q4 test clarification - 10 December 2026 - @jnmonsanto

José clarified that training and validation are local, while testing on the
last quarter is intended to run on the VM. No model fitting is permitted on
the VM, including synthetic fitting. The local Delivery workflow is
temporarily disabled because it currently tests and publishes the older
frozen-finalist bundle, not the new operational cascade; this is not a
restriction on VM Q4 testing. The cascade's replay, serving and VM test
integration remain incomplete. Q4 was used in earlier project evaluations,
so it must not be described as a previously untouched independent holdout.

## Day-ordered cascade adaptation started - 10 December 2026 - @jnmonsanto

José approved a separate day-ordered replay and local retraining of one
LightGBM/CatBoost cascade, with up to 48 GiB RAM and four hours' elapsed
runtime. Training and development validation must run locally; the intended
last-quarter test runs on a VM without fitting. The evaluator's
page says live traffic proceeds in chronological windows without repeats,
and outcomes are delivered after its request's last flight date; sandbox
repeats a fixed January 2024 sample and delivers outcomes immediately.
Exact request lead times and flight coverage remain unknown.

The cascade-only fitting helper
[`hierarchical_single.py`](../../scripts/training/hierarchical_single.py)
fits the calibrated cascade without the existing paired runner's flat
comparator. Availability, ledger and initial prior-calculation foundations
also exist, but are not integrated. Seven hierarchical research tests and
Ruff passed; the old frozen cascade smoke contract passed. The day-ordered feature replay,
serving/store integration, performance checks and retraining are **not yet
implemented or run**. Preserve existing models and the separately approved
10%/50%/100% bounded sensitivity checks; do not claim production readiness.

## Hierarchical research CI preparation - 10 December 2026 - @jnmonsanto

José selected all five cascade seeds and DVC storage for a separate CI
integration, without deployment. A local DVC pointer and cache contain the
five original models, feature configuration and report; no DVC upload has
occurred. CI pull requests check metadata without deserializing models, while
an opt-in manual `develop` job can pull and verify trusted artifacts and
synthetic predictions in the recorded runtime. See
[CI notes](../cicd/HIERARCHICAL_RESEARCH_CI.md). Existing Delivery and
release guards remain separate.

Local model hash/provenance and inference checks passed, as did eight final
focused tests, Ruff and mypy. A wider focused run passed 28, skipped one and
excluded one existing legacy-delivery test; that test previously failed in
this dirty checkout with `Invalid all-seed validation summary`. No GitHub
workflow was dispatched, Q4 accessed, deployment made or model retrained.

## Full hierarchical research comparison completed - 10 December 2026 - @jnmonsanto

The cache-only recovery completed all five flat and hierarchical seeds.
On the same 10,000 validation flights, mean macro-F1 is 0.406953 flat
versus 0.404415 hierarchical; severe recall is 7.95% versus 8.77%.
Both miss most severe flights. The [full report](../model-development/experiments/2026-12-10-hierarchical-full.md)
records precision, false alerts, historical comparisons, provenance and
simulation limits. Ten model hashes and five seed records matched the report.
The successful retry used one thread; the earlier native crash remains
unexplained. Outputs are local research only, not release approved.

### Earlier execution history

José approved a five-seed production-scale research comparison: up to
200,000 January–September 2022 training flights, separate late-2022
calibration/decision samples and 10,000 January–September 2023 validation
flights, matched flat comparator and previous validation identities where
eligible. At 12:09:33 UTC the bounded research command started in attached
shell session `2152`, output `artifacts/hierarchical-full-2026-12-10/`.
At 14:39 UTC it had indexed all 11,843,885 source rows and materialized all
47 feature batches, then failed before the first fit because CatBoost thread
settings bypassed the execution context. No full-run model or validation
result exists. The 6.7-GiB index and partition hashes are preserved for a
verified recovery attempt. At 14:45:18 UTC the corrected recovery started
as attached shell session `2165`, with the original 18:09:33 UTC deadline;
at 14:47:21 it had passed initial index checks and reached feature batch 1
of 47. By 16:26 it reconstructed all four partition hashes exactly and
saved checksummed partition caches; seed 42 training then exited with code
139 (native crash, cause not yet determined). No full-run model or validation
result exists. Check the live process, console and report before asserting its status. The approved limit is
8 cores, 16 GiB address space and six hours; Q4 2023 is excluded.

The new disk-indexed replay passed 23 focused tests and exactly reproduced
all 9,000 real pilot examples. It has not yet been validated at full scale
and its index is not resumable. Final BTS schedules/receipts are simulated,
2022 initial history is incomplete, and aircraft/weather/live queues remain
unavailable. The validation identities were independently reconstructed and
matched the prior population digests, but the new sampler may replace
ineligible targets and records whether the final population still matches.

## Reduced-input real BTS pilot - 10 December 2026 - @jnmonsanto

José authorized and the assistant completed a bounded, single-seed paired
training/validation pilot. The [report](../model-development/experiments/2026-12-10-hierarchical-pilot.md)
records design, metrics and constraints. On the same 2,000 January 2023
flights, flat LightGBM macro-F1 was 0.4090 and severe recall 31.79%;
the hierarchical model scored 0.3692 and 6.07%, respectively. This is not a
production comparison or representative full-year assessment. Results use
optimistic simulated schedule/event availability and incomplete prior history.
An initial run exposed a BTS departure-delay alias bug; it was corrected,
21 focused tests and Ruff passed, and the original invalid output was
preserved. The corrected report and model checksums were verified. No Q4,
deployment, publication, commit or push occurred.

## Reduced-input hierarchical research path - 10 December 2026 - @jnmonsanto

José requested implementation of the entire alternative, following approval
of a two-hour cutoff, already-received departures, simulated BTS inputs and a
16-value additional feature inventory. Implemented the separate
[offline research CLI](../../scripts/training/run_hierarchical_research.py):
bounded BTS replay, point-in-time prior and context features, paired flat
LightGBM and LightGBM/CatBoost cascade fitting, distinct chronological
calibration/decision/evaluation periods, probability metrics and separate
research-only output. The [plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
describes exact semantics, simulated availability and limitations.

Synthetic end-to-end testing passed. A combined research/compact/history/
serving run passed 111 tests before final focused adjustments; the final
18 new focused tests passed with warnings as errors. Ruff and mypy passed on
the new modules. The CLI help ran without data. No real-data experiment,
deployment, publication, commit or push occurred.

**Not the full production architecture:** as-of aircraft assignments,
historical weather forecasts and live queue feeds are unavailable; final BTS
schedule publication/receipt are optimistic simulations, not evidence of
historical availability. The alternative is not integrated into ordinary
serving, monitoring, DVC/MLflow or Delivery. Its in-memory replay has no
full-scale performance, resume or production-readiness evidence. Existing
pipelines and defaults were not changed.

## Alternative implementation started - 10 December 2026 - @jnmonsanto

José authorized a separately selectable implementation and approved a
two-hour cutoff, already-observed departure events before arrival, synthetic
and reduced-input research, and a 16-value additional feature inventory.
Exclude aircraft features until an as-of assignment is verified; BTS
schedules and receipts are simulations and weather/queue feeds are missing.
The [plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
records the choices and limits. The standalone-only status described below
is superseded by the reduced-input research path above.

Added [hierarchical classifier](../../laia_flights/models/hierarchical.py)
and [focused tests](../../tests/training/test_hierarchical_classifier.py).
The conditional classifier is an uncalibrated, standalone building block,
not a completed alternative pipeline. Four focused tests and a 44-test
combined cascade/compact run passed; Ruff and mypy passed on the new module
(Ruff also checked its tests). BTS feature/replay wiring, calibration,
threshold selection, paired evaluation, serving and release remain unfinished.
No real-data experiment, deployment or external write occurred.

## Hierarchical architecture plan and project narrative - 10 December 2026 - @jnmonsanto

José requested a complete plan for historical priors, operational state,
point-in-time features, a LightGBM/CatBoost cascade, calibration and decision
policy, plus a narrative since the last merged PR. The
[plan](../model-development/HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
and [narrative](../model-development/PROJECT_EVOLUTION_SINCE_PR_52.md) are
local documentation, not evidence that the proposed architecture is
implemented. Cutoff, as-of data sources, live departure-observation policy,
feature inventory and acceptance criteria remain open. The plan retains the
existing batch class contract while specifying a compatible probability
interface and separate release approval. The narrative distinguishes #52
(latest merged overall) from #51 (local develop base), and local research from
deployed evidence. No new experiment, source/configuration change or
publication was performed for this request.

José subsequently asked that the proposed pipeline remain an alternative
rather than a substitution. The plan now explicitly preserves the ordinary
and history-research paths, defaults and contracts, with separate
configuration/artifact identity and regression gates. Source inspection
shows history training is opt-in and ordinary serving remains separate;
this is not a fresh end-to-end rerun or proof that all dirty shared changes
are behaviorally identical to a historical release.

## Kernel-history comparison completed - 10 December 2026 - @jnmonsanto

The fixed-recipe 200k-row LightGBM comparison completed locally: baseline
`artifacts/kernel-study-baseline-2026-12-10-v4` and two-classifier history
`artifacts/kernel-study-history-2026-12-10-v4`. Both use four chronological
2022 windows and the same 10,000 January-September 2023 validation flights.
The history run's pairing check verified matching populations and provenance.
Both classifier arms were present and trained in all five checksum-verified
seed artifacts; every final 200k training row had a history probability
vector. Validation fallback/route-support distributions were not measured.

Five-seed means, baseline -> history: macro-F1 0.383985 -> 0.386398;
accuracy 53.41% -> 54.334%; severe precision 12.824% -> 13.256%;
severe recall 43.311% -> 43.841%; severe AP 0.128582 -> 0.135935;
log loss 1.018617 -> 1.011377. Seed 42 is selected for each arm. The
selected history model raises severe true positives 327 -> 331 while reducing
false severe alerts 2,223 -> 2,166 on this sample. The improvement is small
and 86.74% of its severe alerts remain false; it is not proof of a useful or
generalizable improvement. The implementation uses three numeric probability
columns, not one scalar, and a matched base/history classifier.

The last verified deployment record identifies a tree, not the prepared
LightGBM, and the live service was not checked. On the identity-matched
validation sample the tree scored macro-F1 0.324825, accuracy 75.96%,
severe precision 16.67%, and recall 1.19%. The earlier prepared LightGBM
selected seed scored macro-F1 0.386320 and severe recall 41.325% on its
saved validation sample; its row identity versus this run has not been
independently proven. These are development/model-selection observations,
not independent test results. Q4 was not used in this study.

Actual-arrival eligibility exclusions and the further narrow scheduled-duration
exclusion are recorded in the [interaction log](interactions/2026-12-10.md).
The history run took 1h31m08s with peak RSS 10,375,716 KiB; baseline took
34m47.74s. No deployment, publication, commit, push or VM transfer occurred.

## Matched history predictor integration verified - 9 December 2026 - @jnmonsanto

The opt-in matched predictor now routes complete, finite, normalized
`HISTORY_P_ON_TIME`, `HISTORY_P_MODERATE_DELAY` and
`HISTORY_P_SEVERE_DELAY` rows to its history member. Rows with no history use
the base member, which is trained on all fit rows; the history member trains
only when eligible rows cover all configured classes. Fit-budget planning
accounts for both models. Durable receipts require scheduled duration and
retain it in history seeds. These changes remain local and uncommitted; they
do not approve release or production activation.

Updated stale regression fixtures/assertions for kernel parameters, scheduled
duration, v2 history-store schemas, and probability distributions. Added an
explicit result-list annotation in
[historical_rates.py](../../laia_flights/features/historical_rates.py) after
mypy identified an inference mismatch. Verification: 365 focused
training/history/serving/backup/integration tests passed; after the annotation
change, 106 kernel/history tests passed. Ruff passed on the affected source and
test files; configured mypy passed for 86 source files. The first test command
selected Python 3.14 and could not build SciPy without a Fortran compiler;
re-running under Python 3.12 succeeded. No complete repository suite,
real-data experiment, deployment or publication was run.

`git diff --check` reports one trailing-space line in the already-dirty
8 December interaction log; it was not changed. At 23:02 UTC the checkout
remained on `feat/probabilistic-delay-features`, HEAD
`264dc083c48dbac084ab24f98b608c66c1a2ca56`, with 31 modified and 60 untracked
paths, nothing staged and zero special index flags. No commit, push or remote
operation occurred. The bounded four-file checkpoint is
[matched-history-regressions.tsv](snapshots/2026-12-09-matched-history-regressions.tsv).
Final post-recording check at 23:04:40 UTC: 31 modified and 61 untracked paths,
none staged and zero special index flags. The extra untracked path is the new
bounded regression checkpoint; the pre-recording snapshot above correctly
retains its earlier count.

## Paired LightGBM study complete: marginal benefit - 9 December 2026 - @jnmonsanto

José approved the two prepared real-data arms and comparison report after
requesting acceleration. Both new `paired-phase-a-*-2026-12-09-1630` runs
exited 0: baseline 16:56:56 UTC, history 18:03:25 UTC. Combined outer wall
time **94m13.84s**, **38 journaled classifier fits**, **30 validation
evaluations**. All study fits GPU, single attempt/no fallback. Eight duplicate
tuning-fold tasks reused. Preserved previous outputs/released weights.

At the predesignated 200k size, five-seed mean macro-F1 **0.380738 → 0.382592**,
severe precision **12.42% → 12.76%**, recall **42.38% → 47.55%**, accuracy
**53.31% → 51.99%**. Selected baseline seed 45/history seed 42, not the means.
History took **2.39×** baseline wall time and still produces ~87% false severe
alerts. Macro-F1 regressed at 50k/100k and in the December screening holdout;
severe AP did not improve and log loss worsened at 200k.

[Completed report and derived evidence](../model-development/experiments/2026-12-09-paired-history/REPORT.md)
record protocol, all sizes/seeds, pairing, timings and limitations.
Both complete bundles independently passed byte/audit/configuration checks;
pairing verification reproduced the saved shared-population hash. Same
10,000 validation flights and base inputs/labels. All 63 recorded source
hashes per arm and 22 prior implementation checkpoint paths remain unchanged.

All 21 ZIP hashes verified before launch; original local inputs, not DVC
lineage. Q4 excluded; Jan–Sep 2023 is iterative validation, not an independent
final test. Seed SD is not temporal uncertainty. Aggregate history accounting
covers 11,550,058 admitted events; target-level support/cold-start/fallback
histograms and peak resources are unmeasured.

Recommendation (not user approval): retain the released baseline, pause
additional history-store production build-out and agree the recall/false-alert
acceptance criterion before another study. Research release guard still
refuses standalone deployment. No source/configuration changes, new experiment,
VM transfer, MLflow publication, deployment, commit or push during reporting.

## Pinned post-backup receipt reconciliation - 9 December 2026 - @jnmonsanto

José approved surviving-ledger reconciliation into a fresh location, never
activation. New `capture-receipts` snapshots only the surviving monitor,
including committed WAL, to a standalone checksum-pinned file. New
`reconcile-receipts` privately verifies that snapshot and the old coordinated
backup, checks producer/overlapping receipt/audit lineage and model/seed/
timezone/schema compatibility, and combines the entire surviving ledger
with old histories. Restores missing accepted effects in availability order
before pending events; original receipt times, blocked records and audits
are retained. Replay budgets/storage failures/accepted-truth contradictions
refuse publication. Shared validation and marker-last fresh-directory
publication are reused. No predictor load or outbox initialization.

35 targeted backup/reconciliation/actual synthetic model/seed/HTTP/CLI tests,
Ruff and mypy (85 files) passed; one additional test-only caller-source-
replacement regression passed independently afterward. This is staged recovery only:
`activation_permitted=false`, `post_snapshot_receipts_reconciled=false`.
Final producer quiescence, final snapshot/gap verification, operator cutover
and realistic zero-loss/crash/rollback evidence remain separate authorized
operations. Unknown lost receipts cannot be recreated from an old backup.
No operational recovery/service action, real-data run, dependency install,
external write, commit or push. Prior work remains preserved.

Remaining: actionable incidents/coverage/freshness metrics; production
minimal packaging/WSGI/loader admission; authenticated/protected operators/
clocks; concrete migrations when needed; host commissioning, load/crash/
durability/rollback proof; real-data paired study and acceptance/release
review. See [policy and limits](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#pinned-post-backup-receipt-reconciliation--9-december-2026).

## Uninstalled historical research supervision - 9 December 2026 - @jnmonsanto

José approved local Linux systemd templates, not installation/activation.
Added independent API/replay units and one protected shared JSON array of
existing research CLI arguments. `scripts.monitoring.history_service`
offers `check`, `serve`, `replay`, requiring absolute paths and restrictive
configuration ownership/permissions. Shared admission verifies trusted
manifest/seed/timezone/model binding and existing schemas/outbox without
initialization, model load or recovery. Configuration help cannot falsely
exit as a successful precheck. API retains private verified-byte loading;
worker retains original receipt availability, bounded/fair recovery and
restored SIGINT/SIGTERM handlers. Ordinary startup/production guards remain.

49 targeted runtime/ingestion/synthetic paired integration tests passed;
Ruff and mypy (84 source files) passed. Two units passed offline systemd
syntax verification with only the unavailable install interpreter replaced
in temporary copies. No actual service manager, restart/stop/host-layout
commissioning, real-store/model/data operation, install/build/deployment,
dependency change, commit or push occurred. Existing local work is preserved.

Remaining: authorized commissioning/operational evidence, production minimal
packaging/WSGI/loader admission, authenticated/protected operators and clocks,
post-backup receipt reconciliation, concrete migrations when needed, incident/
coverage/freshness metrics, load/crash/durability/rollback and real-data paired
evaluation/release review. Research supervision templates do not close these
production gates. See [policy and limits](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#uninstalled-research-supervisor-templates--9-december-2026).

## Loopback-only historical research runtime - 9 December 2026 - @jnmonsanto

José approved a separate research CLI, not a change to ordinary/production
startup. `scripts.monitoring.history_serve` requires explicit acknowledgement,
loopback IP literal, trusted manifest pin, seed/timezone/model binding and
already initialized stores/outbox. It verifies/copies the selected predictor
blob into a private spooled stream before joblib loading, rechecks readiness
and rejects mismatched configuration. Source replacement after copying cannot
change deserialized bytes; both memory/disk-spooled cases are tested.

Wires shared historical prediction and callback ingestion without initializing
stores, backfilling the outbox or starting a worker. New ingestor
`initialize_outbox=False` preserves its default elsewhere. Actual server
clock applies; old BTS requests remain rejected. Optional protected metrics
work. This requires the research environment/training modules and is not
production WSGI/minimal-image packaging or release admission.

419 related regression tests passed, including actual newly fitted synthetic
bundle/seed/CLI/HTTP parity and retained frozen/Delivery guards; final
overlapping 13-case runtime follow-up, Ruff and mypy (83 files) passed.
No operational listener/service, non-synthetic predictor load, real-data run,
dependency install, external write, deployment, commit or push occurred.
Ordinary entrypoint is unchanged; prior dirty work is preserved and unstaged.

Next gates: production loader/release packaging and supervised installation,
authenticated/protected operations/trusted clocks, receipt reconciliation
and concrete migrations when needed, actionable incidents/coverage/freshness,
realistic load/crash/durability/rollback evidence and authorized real-data
paired evaluation. Production release remains blocked.
See [runtime command/policy/evidence](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#loopback-only-historical-research-runtime--9-december-2026).

## Non-destructive schema lifecycle - 9 December 2026 - @jnmonsanto

José approved required-layout/compatibility admission, new-location-only
upgrades and rejection of automatic/destructive downgrades. Monitoring v4/
history v1 remain unchanged; no concrete migration or speculative header
bump was needed. Existing store handles recheck required structure; history
also verifies namespace/version inside write and feature snapshots. Serving/
archive validation share these checks. Partial outboxes are not repaired.

Schema incompatibility is a distinct retryable storage failure: callback
receipts stay pending with original availability; worker retries/logs;
central ingestion returns logged 503 rather than invalid-delivery 400.
The read-only `schema-plan` verifies a pinned backup, requires a fresh
destination and reports compatible current schemas/no migration/no store
write/no activation. Unsupported source/target versions and destructive
downgrades fail explicitly. Post-backup receipt reconciliation remains a
mandatory separate operational gate, not implemented or proved by a plan.

405 affected regression tests passed; final overlapping 25-case central
integration run, Ruff and mypy (82 files) passed after the final source edit.
Includes actual synthetic model/seed/HTTP/archive/CLI admission and unchanged
post-backup receipts. No real migration/recovery, operational service action,
real-data run, dependency install, external write, commit or push occurred.
Prior local work remains preserved and unstaged.

Remaining: concrete migration/rollback transforms when needed, post-backup
receipt recovery/reconciliation, authenticated operators/protected paths/
trusted clocks, actionable incidents/coverage/freshness, realistic capacity/
crash/durability evidence, runtime/model-loader/release packaging and
supervised installation. Research-only deployment guards remain intact.
See [schema policy/commands/limits](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#non-destructive-schema-lifecycle-admission--9-december-2026).

## Coordinated historical backup/restore - 9 December 2026 - @jnmonsanto

Implemented the approved bounded writer pause across monitoring/live/sandbox
and restore only into a new destination. The existing operator CLI now provides
`backup`, `verify-backup`, `restore-backup`. Capture uses one cooperative
deadline (default 5 seconds), includes committed WAL data, and validates
integrity, schemas, complete model/configuration/seed bindings, applied
receipt consistency and remediation links. Archive is checksum-pinned and
no-overwrite; restore publishes completion metadata last and never activates
stores. Source journal modes remain unchanged; recovered portable snapshots
are DELETE-journal files. Missing stores are not initialized by preflight.

389 affected regression/integration tests passed, including actual newly
fitted synthetic model/seed/HTTP/CLI restore parity, pending-after-history-
commit replay, immutable conflicts, WAL and failure/no-overwrite checks.
Ruff and configured mypy (82 files) passed. This does not prove hard-real-time
pause bounds, production capacity, kill/power-loss recovery or real-store
backup/restore/rollback. No real-data run, actual operational backup/restore,
service operation, deployment, dependency install, commit or push occurred.
Extensive prior local work remains preserved and unstaged.

Remaining: migration/downgrade, authenticated operator controls/protected
paths/trusted clocks, actionable coverage/freshness/incidents, realistic
load/crash/durability/rollback exercises, runtime/model-loader/release packaging
and supervised worker installation. Research-only deployment guards remain.
See [backup contract/commands](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#coordinated-history-backup-and-new-location-restore--9-december-2026).

## Historical outbox recovery and remediation - 9 December 2026 - @jnmonsanto

Added bounded replay worker and model-bound operator CLI. On explicit start,
the worker recovers pending events immediately and polls fair fixed-high-water
sweeps; failing rows/new arrivals do not starve other namespaces or older
retries. Storage and acknowledgement failures retain pending receipts.
Model/history validation runs inside history writes. Existing initialized
monitor/history connections no longer recreate missing databases; constructors
retain explicit new-store creation.

José approved audited replacement receipts at remediation time. Only
known-identity/time unresolved-schedule or history-conflict records qualify;
operator cannot edit identity, classification or outcomes. Original blocked
events remain unchanged. Audit plus pending replacement is one idempotent
transaction. New successful labels are unavailable until strictly after the
new receipt; same-label seeds keep legitimate earlier activation availability,
and conflicting truth cannot be overwritten.

373 monitoring/serving/history/paired integration tests passed; final 20-case
ingestion run verifies remediation cutoff ties and immutable conflicting truth.
Ruff and mypy (81 files) passed. Synthetic model/seed/HTTP/outbox/bound worker
CLI path is verified, not real-data/production recovery or power-loss evidence.

Nothing is automatically installed or started by the API/runtime. CLI provides
`replay`, `remediate`, `status`; supervisor/service integration remains open.
Raw blocked metrics include retained originals and are not an unresolved
incident count. Actor is asserted, not authenticated. Migration/downgrade,
access controls, trusted clocks, coverage/freshness/incident reporting,
backup/restore, realistic performance/crash/rollback and complete release
packaging remain open; research-only guards remain. No real-data seed,
experiment, worker/service start, deployment, dependency install, commit/push.
See [recovery contract and commands](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#bounded-recovery-and-audited-remediation--9-december-2026).

## Opt-in historical prediction serving - 9 December 2026 - @jnmonsanto

Implemented `HistoryServing` and `create_app(..., history=...)`: resolve
canonical identity/schedule, query internal historical features and retain
ordered/chunked predictions. José approved explicit rejection of missing/
unresolvable context, explicit live/sandbox mode, server receipt cutoff and
rejection at/after departure. Future receipts and self-outcomes are excluded.
Client-supplied history fields are rejected. Valid empty history uses trained
cold-start values; invalid history-aware context/input rejects the batch.
Ordinary models retain the existing API/fallback contract.

Startup, health and lookup verify required activated-store compatibility,
expected complete model binding/options, loaded configuration, namespace,
seed pins and timezone identity; missing/incompatible state fails explicitly.
Lookup binding is checked inside the feature read snapshot. Ingestion must
share paths/timezones and uses the same schedule resolver. Existing label
outbox updates affect historical context, not model weights.

Validation: 183 affected tests passed; final nine-test serving rerun verifies
2+1-row predictor chunking. Final readiness/seed/API run: 12 passed after
adding missing-history/receipt-table rejection; Ruff and mypy (79 files)
passed again. Includes actual
newly fitted synthetic seed-to-HTTP predictor parity, live callback evolution,
strict cutoff/self-exclusion/isolation and no silent storage fallback.

This is library-only integration, not enabled by `flight_app` or a deployment.
Trusted loader must verify predictor artifact bytes and supply binding from
the verified release, not infer trust from mutable live metadata. Readiness
does not establish coverage/freshness or full integrity. Historical BTS replay
is rejected by this live policy; a simulation clock/evaluation contract is
still separate. Recovery/remediation, clock/coverage policy, migrations,
backup/restore, access controls, realistic performance/crash/rollback and
full runtime/release packaging remain open. Research-only guards remain.
No real-data seed, experiment, deployment, commit or push.
See [serving contract](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#opt-in-history-aware-classification--9-december-2026).

## Model-bound historical seeds - 9 December 2026 - @jnmonsanto

Implemented `scripts/training/history_seed.py`: reconstruct full canonical
identities from pinned development inputs, prove equality with verified
immutable training history and bind the selected model/configuration,
manifest, feature/source/timezone identities and history options. Build and
activation publish complete new databases without overwriting existing
paths. Shared eligibility and event validation are reused; transactional
streaming batches roll back completely on malformed/interrupted input.

José approved `activation_time`: simulation seeds retain simulated
actual-arrival availability/outcomes; new live/sandbox stores admit seeded
labels only at explicit activation. Simulated timestamps remain provenance,
not observed live outcomes. Later same-label callbacks remain compatible,
and release-binding verification permits subsequent valid live updates.

Validation: 178 directly affected tests passed; focused Ruff, configured
mypy (78 files) and CLI help passed. A final seed/resume run passed 19 tests
(including the already-covered synthetic seed case, now asserting identical
rebuild SHA-256); final focused Ruff passed. No real-data seed, experiment, deployment,
dependency installation, commit or push occurred. Existing local work is
preserved on `feat/probabilistic-delay-features`, HEAD `264dc08`.

This is fresh-store-only activation, not migration/merge. Trusted-clock
enforcement, pre-activation queued-callback remediation, full-scale costs,
`/classify`, readiness, automatic outbox recovery and operational hardening
remain open. Research-only release guards remain. Next serving integration
must preserve point-in-time semantics and the public batch contract.
See [seed contract and CLI](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#model-bound-seeds-and-fresh-store-activation--9-december-2026).

## Corrected mixed-feature paired presets - 9 December 2026 - @jnmonsanto

Both `paired-phase-a` presets now match the released mixed-feature LightGBM:
numeric calendar/departure, cyclic arrival, class weighting, robust scaling,
no projection and the exact 100-estimator catalog recipe. The only preset
differences are history features and enhanced rolling holdouts; normalized
protocols are identical. One grid point equals the retained baseline, so neither arm can
choose a different hyperparameter recipe. Five final seeds, 50k/100k/200k
curves, four chronological windows and natural 2023 validation are preserved.

Per-arm caps: 17 candidate runs, 46 GPU/CPU attempts (23 CPU-only fits), with
15 final refits/evaluations. History-aware planning now explicitly reports
research-only output and zero VM candidates. No real-data study was started;
earlier categorical artifacts and the current released weights are unchanged.
Use fresh outputs, matching pinned time-aware supervision and the same
source/runtime for a separately authorized paired study. Matching released
configuration does not promise identical samples, predictions or scores.

Validation: 72 temporal/history/resume tests passed; both data-free CLI
dry-runs, Ruff and mypy (77 source files) passed. Next gate: separately
authorized real-data paired evidence/resource measurement. Production
seeding/serving and recovery/hardening remain open. See the
[preset contract](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#corrected-paired-mixed-feature-presets--9-december-2026).

## Mandatory paired research-export gate - 9 December 2026 - @jnmonsanto

History-aware public compact export now requires `--paired-baseline` (or
`paired_baseline_path`) referencing a complete validated time-aware baseline.
Missing/selected-only baseline, protocol mismatch and source/runtime mismatch
fail before output creation. Generated paired populations and selected
recipes must match before final refits. Manifest checks bind and cross-check
population/provenance/history evidence; checkpoint identity pins baseline
audit bytes, including both completion rechecks.

Synthetic public baseline/enhanced export and fit-free resume pass. Source,
protocol, same-size population and audit-content mismatches are rejected.
History-aware bundles are research-only and cannot generate VM candidates;
ordinary time-aware bundles preserve their audits. Frozen release preparation
and Delivery enforce the same history guard before output/Q4/model loading.
Expanded regression: 139 passed, one skipped; additional frozen-handoff and
legacy tests: 14 passed, one skipped. The paired pipeline was rerun after
adding packaging guards; Ruff and mypy passed (77 source files).

The previous blanket research-export block is superseded by these mandatory
checks, not by production approval. No real-data pair is verified; mixed-
feature comparison presets still need correction. Production seeding/model
binding, `/classify`, outbox recovery and operational hardening remain open.
No experiment, deployment, commit or push occurred. See the
[current gate and remaining checklist](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#mandatory-paired-research-export-gate--9-december-2026).

## Paired population evidence - 9 December 2026 - @jnmonsanto

Time-aware compact runs now record paired-population evidence for natural
and balanced 2022 folds, holdouts, final reservoirs, learning curves and
validation. Ordered identities, labels/base predictors, supervision, quotas,
source/runtime/timezone provenance, seeds and selected model recipes are
compared by a programmatic verifier; added history values are excluded.
Baseline CLI sampling can opt into pinned time-aware supervision using both
airport mapping and explicit SHA arguments, without enabling history
predictors. Defaults/presets are unchanged.

Synthetic independently sampled arms match; equal-size changes to flights,
labels, predictors, order, cutoffs, curve rows, validation labels, seeds,
weighting and source identity fail. Expanded regression: 121 passed, one
skipped; Ruff and mypy passed (77 source files).
The verifier is not yet required by public export or release validation;
the export guard remains. No real-data pair is verified, categorical presets
remain unsuitable as the released mixed-feature comparator, and no
experiment, deployment, commit or push occurred.

## Internal historical finalist validation - 9 December 2026 - @jnmonsanto

The internal compact exporter now attaches rolling 2023 natural-history
features after saving the 2022 selection. Optional canonical identity
retention preserves the natural validation reservoir and keeps identity out
of predictor records. Ordered identity/base-record/label evidence is recorded
separately from history values in validation audit files; missing/duplicate
identity and identity/predictor conflicts fail explicitly. This is evidence
for future pairing, not proof that the two study arms match.
End-of-run identity checks now forward the initial history inputs.

A synthetic internal pipeline exercises tree fitting and every final seed,
selection-before-validation, receipt updates, unchanged base rows and the
final identity check. The expanded sampler/training regression passed 138
tests; Ruff and mypy passed (77 source files). Public history-aware export
remains guarded pending full 2022/2023 population pairing and release
verification. No real-data experiment, deployment, commit or push occurred.

## Experiment history wiring - 9 December 2026 - @jnmonsanto

The experiment CLI accepts `--history-store` for natural-history compact
experiments and forwards it to the guarded exporter and sampler. Configuration
supports boolean `compact_search.rolling_holdout_history`, requiring
natural-history features; existing presets/defaults are unchanged.
Checkpoint identity verifies a supplied immutable store and binds logical
content, source/configuration, airport mapping, timezone data, availability
policy and holdout cutoff. Natural-history checkpoints require the mapping.
This is preparatory wiring: the public export guard remains, and rolling
2023 finalist validation and population pairing are still pending. No run or
deployment occurred. Targeted history/configuration/resume tests passed 73;
DVC/generic compatibility passed 33 with one skipped; Ruff and mypy passed
(77 source files).

## Opt-in rolling 2022 holdouts - 9 December 2026 - @jnmonsanto

The programmatic sampler and single-query attachment helper support
`rolling_holdout_history=True`; the default remains frozen at fit. Rolling
holdout features use each target's scheduled departure and simulated arrival
availability; model-fit admission remains unchanged. This is not wired into
experiment configuration or export, and paired identity and release
safeguards remain open. The expanded synthetic regression passed 161 tests,
focused Ruff passed and configured mypy passed 77 source files. No real-data
experiment ran.

## Rolling validation research helper - 9 December 2026 - @jnmonsanto

`rolling_validation_history` computes per-departure historical model inputs
for explicitly supplied 2023 validation schedules from a temporary eligible
natural-history population, including simulated validation receipts. It is
for use only after selection: it reads validation outcomes. Synthetic tests
cover strict ties, early-arrival self-exclusion, order, missing/duplicate
targets and Q4 rejection. It is not connected to finalist export or serving;
paired sampling/identity and run provenance remain open and the export guard
is unchanged. An expanded regression passed 159 tests, focused Ruff passed
and configured mypy passed 77 source files. No real-data experiment ran.

## Model deployment must carry historical context - 9 December 2026 - @jnmonsanto

José specified that a future history-aware model must reach production with
the historical context used to derive training features and then incorporate
eligible live labels. This is a requirement, not a completed deployment.
The verified offline 2022 store and writable live/sandbox event stores remain
separate; no seed/import or model/snapshot binding exists. The offline table
does not retain the complete canonical identity and provenance required by
the writable event-store API, so copying database rows is not a verified
import. See the [implementation plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#implementation-todo--production-history-and-training-integration).
Model parameters should remain fixed while shared historical features are
recomputed from time-safe evolving history, unless retraining is separately
implemented and authorized.

## Opt-in callback history ingestion - 9 December 2026 - @jnmonsanto

José chose to retain unresolved history events and acknowledge a callback
after durable monitoring/outbox commit even when the history store is down.
An opt-in `HistoryIngestor` now joins `/labels` monitoring receipts to
namespace-isolated writable history stores via a transactional, independent
outbox. It retains actual callback receipt time, stable event identity and
minimal eligibility context; errors and unresolved inputs remain pending or
blocked, and repeated delivery has one history effect. Callback replay is
bounded to 100 events; authenticated metrics report outbox states.

This is local prototype code, not enabled by default or deployed. No worker
automatically drains or resumes the queue; blocked-event remediation and
availability-time policy remain open. Pre-activation callback receipt times
are not reconstructed, and old unmatched callbacks are unrecoverable from
the existing ledger. Production schema migration/downgrade, retention,
backups, process/power crash validation, trusted clock, coverage and alerting
still need work; `/classify` remains disconnected. Synthetic tests passed 251
across history, monitoring, serving and sampling; Ruff and configured mypy
(77 source files) passed. No experiment or deployment occurred.

## Shared history features and holdout alias fix - 9 December 2026 - @jnmonsanto

The writable prototype's batch model-feature lookup now uses the same
forward-chaining calculations and field mapping as the training sampler.
Synthetic comparisons cover sampled training/final/holdout rows, strict ties,
self-exclusion, early arrival, cold start, origin/global fallback and one
consistent SQLite read snapshot. The lookup is not connected to serving and
its online cost is unmeasured.

The parity test exposed a pre-existing aliasing bug: a flight shared between
holdout and final training could have holdout features overwritten with values
from its later departure cutoff, and holdout metadata could overwrite final
availability metadata. Both attachment paths now isolate population rows and
records; holdout metadata is separate. Current holdout behavior remains
frozen at fit time, not rolling. Final synthetic regression: 162 tests passed;
a prior expanded run including compact search passed 193. Ruff and configured
mypy (76 source files) passed. No experiment or deployment was performed.
Existing enhanced results must not be inferred from these synthetic checks.

## Writable event-store prototype - 9 December 2026 - @jnmonsanto

The local, namespace-bound SQLite prototype in
[`history_events.py`](../../laia_flights/features/history_events.py) stores
canonical identity, origin-local schedule, label, explicit availability,
optional outcome time and provenance. It provides transactional duplicate and
conflict handling, bounded receipt replay and shared natural-history queries.
It preserves the first accepted availability, rejecting earlier subsequent
receipts and corrections. Tests cover synthetic point-in-time parity, restart,
injected write rollback and concurrent retries: 157 focused tests passed;
Ruff and configured mypy (76 source files) passed.

It is not integrated into training or serving and is not production-ready.
The caller supplies timestamps; trusted live receipt capture, outbox,
correction policy, migration, backup, crash/power-loss and capacity testing
remain open. No real-data experiment, VM action, commit, push or deployment
was performed. Source changes can invalidate the offline store's source hash.

## Paired-history experiment correction - 9 December 2026 - @jnmonsanto

The history-enabled retry's worker was no longer present at 01:16 Lisbon;
its original shell output and exit reason are unavailable, and its initial
checkpoint still says running with zero tasks. This is not a completed result.
Earlier claims that this retry had reached fitting were unsupported.

The completed baseline is not yet a valid paired comparison: its configuration
uses the categorical LightGBM follow-up, whereas the mixed-feature study had
the higher 200k mean macro-F1. The baseline did not enable the history-aware
time gating used in the enhanced configuration, so identical populations
have not been established. The experimental SQLite estimates also require
scheduled departure as well as availability before admitting a historical
flight, contrary to the approved immediate-arrival simulation for early
arrivals. Its in-memory history and whole-store fingerprints need further
scalability and point-in-time verification. Do not rely on the current
enhanced path or start another comparison until these gates are addressed.
The earlier natural-history integration and smoke entries below describe
limited tests, not end-to-end readiness.

**Later correction:** single-query and batch estimators now admit labels
strictly by availability and exclude the target; single-query snapshot
fingerprints exclude future and target rows. Sampling retains origin-local
scheduled clocks for time buckets. Targeted tests passed (95), as did Ruff
and configured mypy (73 files). This does not resolve in-memory scalability,
2023 feature generation, paired-population identity, cache/resume or durable
storage. José requested a durable reusable history store after fixing the
integration; it has not yet been implemented.

**Further progress:** batch history reads now stream from SQLite without the
per-flight Python dictionary or sorted copy. Eligible malformed timing raises
instead of being silently omitted, and the temporary store is closed on
sampling failure. Natural-history finalist export now fails early until its
validation features and paired population are verified. A focused suite
passed 111 tests; Ruff and mypy (73 files) passed. This is not a measured
real-scale bound, a completed integration, or a durable store.

## Local durable history prototype - 9 December 2026 - @jnmonsanto

A verified, immutable local SQLite store can now be built from development
files and reopened read-only for programmatic historical estimates and
`sample_training` reuse without rebuilding the 2022 natural population.
It binds source bytes, feature config, airport mapping, timezone data and
project Python sources, verifies logical content and SQLite integrity, and
publishes atomically without overwriting an existing file. See the
[feature-store plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#durable-local-history-store--9-december-2026).
This is not yet a production feature store: 2023 label history, `/labels`,
online updates, experiment-CLI wiring, paired validation, resume binding,
capacity, backup and deployment remain open. No real-data store or new model
experiment was run. The final focused regression suite passed 119 tests;
Ruff and configured mypy (75 source files) passed.

## Natural-history audit and early-arrival limitation - 8 December 2026 - @jnmonsanto

The post-resolver 2022 manifest-verified archive audit found 6,532,012 valid
histories, no invalid histories and no duplicate identities; measured
fit-boundary exclusions and resource use are in the
[plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#natural-history-audit---8-december-2026).
Separately, 47 of 6,532,012 finite-timing eligible rows had simulated arrivals
before their scheduled departures; overlap with the nine ambiguous schedules
is unknown. A synthetic counterexample exposed a delay in the original
historical fold builders. Both fold builders now admit early arrivals for
other flights while excluding each target's own outcome from its rate and
version-3 fingerprint; focused tests include rolling/frozen holdouts and
reference parity. They remain in-memory research foundations, not an
integrated scalable pipeline.
No model experiment, VM access or deployment occurred.

## Opt-in natural-history training integration - 8 December 2026 - @jnmonsanto

`NaturalHistoryStore` is now SQLite-backed and synthetic-tested for cold starts,
strict cutoffs, target exclusion, fallback groups and order-independent
fingerprints. `sample_training` accepts explicit opt-in route/route-time
history settings with a timezone mapping; it builds natural history before
reservoir/balance selection, attaches model-compatible fields and reports the
feature-config hash. The default and existing experiment entry point remain
unchanged. Focused tests passed 91; the broader suite passed 529 before this
wiring and is rerunning. No model experiment ran.

## Real-data smoke and runner mapping - 8 December 2026 - @jnmonsanto

The experiment runner now accepts `--airport-timezones` and optional
`--airport-source-sha256`, requiring a matching pinned mapping for opt-in
natural-history configs and rejecting missing/mismatched mappings. Targeted
CLI/history tests passed 51, the broad suite passed 543. A bounded January
2022 real-row smoke admitted 503,529 eligible histories and produced a finite
route estimate for a target; it did not fit models or open Q4. The 21-archive
full smoke was stopped after 41 minutes as not bounded enough for a first
gate. This closes the explicit mapping/real-row smoke blocker; cache/resume,
real-scale resource and paired experiment gates remain open.

## Compact recipe integration - 8 December 2026 - @jnmonsanto

The compact-search schema and policy now accept an opt-in
`natural_history_features` configuration with alpha, minimum support, route
and route/coarse-time groups and a pinned airport-source SHA-256. Compact
model specs append the historical fields only for that opt-in configuration;
default specs are unchanged. Local finalists requires an explicitly supplied
pinned `AirportTimezones` mapping and rejects hash mismatches. Targeted recipe
and sampling tests passed 119; no model experiment ran.

At José's request, a November 2022 investigation tested the nine ambiguous
schedules against BTS scheduled arrival and elapsed time. All nine yielded
one consistent departure instant using the pinned airport mapping and local
tzdb, without using outcomes to choose the instant. José approved this
same-source conditional inference; it is now implemented in the BTS adapter,
with explicit errors for unresolved cases, and both adapter paths resolved the
nine. This is not independently verified ground truth. The post-resolver
full audit accepted all nine. Details and remaining checks are in the
[plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#natural-history-audit---8-december-2026).

## Supervision gating and fold-boundary decision - 8 December 2026 - @jnmonsanto

The plan now reflects the requested ordering, including a production feature
store as a deliverable. A synthetic-tested `supervision_at_fit` helper admits
only labels available strictly before a global fit instant; it is not wired
into training. Existing local-calendar-date windows overlap across time zones:
the plan documents a Los Angeles/Guam counterexample. José chose to retain
local-date holdouts, fit at an early global instant and simulate prediction at
scheduled departure. The fit instant must precede the full holdout population;
late training departures and unavailable labels must be excluded and counted.
Synthetic-tested helpers can resolve a schedule without outcomes and compute
the fit boundary from a caller-supplied complete holdout, counting excluded
departures and unavailable labels. An opt-in compact sampler now uses these
semantics before reservoir sampling, rejecting duplicate eligible 2022 flight
identities and retaining timing as non-predictor metadata. A boundary-only
audit of 21 verified development archives succeeded; cutoffs are in the
[plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#42-split-specific-rules).
The option is not connected to the training entry point, rates are not
computed and the full sampler has not been run on real data. No model
experiment, VM operation or deployment was performed.

## Historical airport timezone coverage - 8 December 2026 - @jnmonsanto

A hash-pinned airport CSV loader and development-origin coverage audit now
exist, with focused tests. The 2023-12-30 `airportsdata` snapshot maps all
11,843,885 rows and 372 origin codes in the 21 hash-verified development
archives; this checks coverage, not identity or historical timezone accuracy.
A 2026 snapshot lacks PBI after the airport's later code change. The 25 other
origins with differing zone names had identical minute-by-minute offsets
during the audited interval under local tzdb `2026f`. Source hashes, caveats
and validation details are in the [plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#airport-mapping-coverage-audit---8-december-2026).
Feature training, serving, coverage of timing failures and independent mapping
verification remain open. No model experiment, VM access or deployment ran.

## BTS historical row adapter - 8 December 2026 - @jnmonsanto

Added a synthetic-tested [row adapter](../../laia_flights/data/historical_rates.py)
for simulated arrival receipts. It checks permitted development dates before
outcome access, reuses existing label and scheduled-flight identity rules, and
requires caller-supplied origin IANA zones. Invalid, ineligible, unresolved and
ambiguous rows fail explicitly. This is not integrated into CSV streaming,
training or serving; a verified versioned timezone mapping and a population
coverage audit remain open. No real-data experiment, VM access or deployment
was performed. Related regressions passed 248 tests; Ruff and configured mypy
passed (71 files).

## Simulated outcome receipt and cold start - 8 December 2026 - @jnmonsanto

User superseded the earlier verified-only availability decision: treat current
flight labels as final, start historical features with an explicit unavailable
state, and simulate receipt of outcomes to update history over time. User
selected simulated receipt immediately after actual arrival. The synthetic
research implementation now represents
empty history with `None` probabilities and zero count and optionally advances
holdout history after simulated label availability, without refitting the
model. It can calculate simulated arrival from a timezone-resolved scheduled
instant, departure delay and actual elapsed duration, and rejects ambiguous or
nonexistent local DST times. A trustworthy airport-to-timezone mapping and full
BTS ingestion remain missing. It is not connected to training or serving. The existing `/labels`
endpoint records outcome callbacks for monitoring, but does not update the
feature store. It is linked to predictions, so online population coverage,
deduplication and missing flight identity need design before integration.
Latest targeted regressions passed 117 tests; Ruff and project-wide mypy
passed (70 files). No real-data experiment, VM access or deployment was
performed.

## Probability-feature implementation: verified availability chosen - 8 December 2026 - @jnmonsanto

User requested implementation of the planned phase and removal of the plan
pointer from README; the pointer was removed. The existing 2022 BTS archives
do not establish per-label availability times. A BTS release-history search
found a marketing-carrier page, not evidence for the operating-carrier table;
the operating table release-history fetch timed out. User chose `verified`: implement timestamp-only foundations and do not invent
BTS publication dates. That original decision was later superseded as recorded
above. A synthetic-tested, in-memory historical-rate
foundation now exists in `laia_flights/features/historical_rates.py` with
focused tests; see the [plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md)
for its contract and limitations. The caller must establish eligibility and
availability provenance; the source string is not proof. Final verification:
95 targeted tests passed, Ruff passed and project-wide mypy passed for 70
source files. A real-data simulation still requires an agreed receipt policy
and implementation, not verified historical BTS release timestamps. Training,
serving and release integration, scalable processing, the prediction clock
and store milestones remain incomplete. The plan's separate
experiment and VM/store-installation approvals still apply.

On continuation, added a synthetic fold-reference implementation: per-row
training cutoffs and a fixed fit-boundary holdout snapshot, with snapshot
fingerprints and boundary/duplicate checks. It materializes and rescans
history for each training row and is not suitable for real-data scale.
Callers must still prove eligibility, label availability and fit-supervision
timing. It is not integrated into the training pipeline. At that point,
the targeted feature/compact regression passed 98 tests; Ruff and mypy
passed (70 source files).

The next continuation added a separate incremental synthetic fold path, with
the same rate/fallback logic, strict time boundaries and frozen holdout, and a
distinct version-2 snapshot fingerprint. It sorts and retains history in
memory; production-scale RAM and runtime are not established. In a single
local synthetic comparison of 1,000 historical flights and 250 training
targets, reference and incremental rates matched and elapsed times were
3.072 s and 0.019 s respectively. This is not a real-data performance claim.
The existing reference is retained for comparison. No training/serving
integration or real-data experiment was performed. The latest feature/compact
regressions passed 105 tests; Ruff and project-wide mypy passed (70 files).

On an earlier continuation, obtained the official FGJ reporting-carrier
release-history page and recorded 2021–2022 monthly first-release dates in the
[plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#availability-investigation-8-december-2026).
This corrects the earlier inability to fetch the operating-table page. It
does not verify that today's ZIP labels equal those originally released, and
the 2022-08 release row is blank. Historical first releases and revisions
are evidence, not requirements under the subsequently chosen final-value
simulation. Model-fit label timing and warm-up still need a simulated policy.
No simulation or real-data experiment was run.

## Historical probability feature and feature-store plan - 8 December 2026 - @jnmonsanto

User requested a thorough phased development plan and a documentation-based
VM placement assessment, not implementation or VM access.
[Plan](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md) covers
route/coarse-time then weekday/month/time groups, natural-population smoothing,
label-availability and point-in-time safeguards, paired experiments and a
local table/optional Feast proof of concept. VM1 is only a provisional
store host candidate; current free CPU, memory and disk are unknown without
an authorized live audit. The 24 October free-space report is historical.
No feature, experiment, store or infrastructure operation was performed.

## Probabilistic feature research branch - 8 December 2026 - @jnmonsanto

User requested a task branch and discussion of historical class-probability
features and feature stores, not implementation. Created local
`feat/probabilistic-delay-features` from verified origin/develop 264dc083,
preserving both uncommitted memory files byte-for-byte and their H index flags;
nothing staged or pushed. Candidate approach: chronological, label-availability
aware, smoothed historical multiclass rates with training-only construction,
natural prevalence and versioned serving snapshots. These are proposals, not
implemented features or evidence of improved model performance. Production
Deployment 48107944920 remained failed attempt 1 when checked.

## Delivery and Staging succeeded; Deployment rerun pending - 8 December 2026 - @jnmonsanto

Delivery 48111304768 and Staging 48114740458 succeeded. Delivery's finalist
evaluation, image push and report upload steps succeeded; Staging's smoke
checks, persistent staging replacement, MLflow approval and validated-release
upload steps succeeded. GitHub lists unexpired staging artifact 16191579855,
named for tree 67173a1b75e3919455309712a08002b4f0189209, matching the current
main and develop tree. This verifies artifact metadata, not independent
inspection of its content or current service state. Deployment 48107944920
remains failed attempt 1; production rollout has not been verified. A rerun
can apply the normal release-chain checks; no workflow rerun was initiated.

## Delivery rerun in progress - 8 December 2026 - @jnmonsanto

At approximately 17:03 Lisbon, develop push CI 48102274074 attempt 2 had
succeeded and triggered Delivery 48111304768. Delivery had passed frozen
bundle verification and Q4 archive retrieval, and was evaluating finalists;
its completion, image publication and subsequent Staging are not established.
Deployment 48107944920 remained the original failed attempt 1 from 16:36,
before any rollout. Main and develop still had tree 67173a1b75e3919455309712a08002b4f0189209.
Wait for Delivery and Staging, then verify the matching staged release before
a separately authorized Deployment rerun. No remote writes were made.

## Main bootstrap merge and Deployment gate - 8 December 2026 - @jnmonsanto

PR #52 merged develop to main 82d0a021. The live main Delivery definition now
copies the feature schema. Main and develop 264dc083 have matching tree
67173a1b75e3919455309712a08002b4f0189209. Deployment 48107944920 failed
finding a successful unexpired staged release, before rollout. The last
Delivery failed under the old default-branch definition and Staging skipped.
Proposed next step is rerunning all jobs of develop push CI 48102274074 under
the updated main definition, observing Delivery and Staging, then verifying
matching release provenance before rerunning Deployment. Delivery may evaluate
Q4 and publish MLflow/image artifacts; Staging may update its service. These
are proposals only; no rerun, deployment or remote mutation was performed.

## Delivery failure after PR #51 merged to develop - 8 December 2026 - @jnmonsanto

PR #51 merged into develop 264dc083; its push CI 48102274074 passed.
Delivery 48104670687 failed at frozen-bundle preparation with the same missing
`/work/configs/flight_features.schema.json`; Staging 48104776828 skipped.
The live default branch main c0a3c889 still has the old Delivery workspace
copy command, whereas live develop includes the schema. `workflow_run` uses
the default-branch definition even when it checks out the tested develop SHA.
Q4 fetching/evaluation and image publication were skipped. The failure is
consistent with the expected bootstrap sequencing, not evidence that the
fixed workflow failed remotely. No merge, rerun or deployment was performed.

## Delivery schema branch/commit/push approved - 8 December 2026 - @jnmonsanto

User approved creating `fix/delivery-feature-schema` from current origin/develop
1077502828112030712166d27c31a51af06ccb88, preserving the nine modified files,
committing `fix(ci): include feature schema in delivery runtime` without a
coauthor trailer, and pushing to the matching origin task branch.
The requested PR text was provided. The user explicitly requested no later
memory cutoff and approved a one-operation exception: record through approval,
then report actual branch/commit/push/verification and final reply in chat only,
without deferred backfill. This entry is preparatory; no execution outcome is
claimed. No PR creation, merge, workflow dispatch or deployment is authorized.

## Delivery schema fix: PR description and publication requested - 8 December 2026 - @jnmonsanto

User requested a PR message, a Conventional Commit without coauthor trailer and
push with no deferred memory cutoff. Local schema copy/test/guide changes
remain uncommitted; 37 related tests including the actual Delivery image passed.
Live develop 1077502828112030712166d27c31a51af06ccb88 and local HEAD 261a0bf
have identical trees; prior PR #49 is merged. A new task branch from the live
develop commit is needed under team policy and requires specific authorization.
Proposed `fix/delivery-feature-schema` was absent locally and remotely on
inspection. The live develop commit and origin/develop ref are present locally.

The user requests no later logging debt. A one-operation exception is proposed:
include records through approval, then report actual commit/push verification
and final answer in chat only with no deferred backfill; do not make a permanent
rule change or assert unknown outcomes. No branch switch, PR creation, commit,
push, deploy or workflow dispatch has been performed yet.

## Delivery workspace schema fix locally validated - 8 December 2026 - @jnmonsanto

User authorized a local implementation. Delivery workflow now copies
`configs/flight_features.schema.json` alongside the feature configuration into
its isolated runtime. A new always-run policy regression executes the actual
workflow copy commands and prepares the current reviewed frozen bundle from
the isolated workspace. Before the fix it reproduced the missing-schema
failure. An opt-in test repeats that preparation in the actual pinned Delivery
Docker image, using workflow-equivalent isolation and mounts.

Local validation: 37 related tests passed with the Docker check enabled;
regular workflow-policy mode 23 passed/1 Docker skip; Ruff and whitespace
passed. actionlint unavailable locally and not run. No Q4 evaluation, release
model fitting, live Delivery, remote writes, commit or push. Actual remote
workflow remains unmodified and the PR/deployment bootstrap needs separate
authorization; `workflow_run` uses the definition on default branch `main`.

## Develop CI rerun passed; Delivery missing feature schema - 8 December 2026 - @jnmonsanto

The user re-ran develop push CI 48074644989; attempt 2 passed. It triggered new
Delivery 48093741693, which copied both baseline catalogs correctly, resolving
the prior missing-v2 failure, but stopped at frozen-bundle staging because
`/work/configs/flight_features.schema.json` was absent from the isolated
workspace. The workflow copies `flight_features.json` but not its schema;
`laia_flights/features/ablation.py` loads the schema from the runtime tree.
Staging 48093844010 skipped; no staged artifact exists for the identical
develop/main tree. Q4 evaluation/image publication did not run.

User requested investigation only; no code change or workflow rerun by the
assistant. Candidate fix: include the schema in the isolated Delivery
workspace and test the actual mixed frozen-bundle admission through the exact
isolated workflow, rather than relying only on a full-checkout contract.
This fix is not implemented or validated and additional missing inputs remain
possible. Safe publication/release sequencing needs separate authorization.

## PR #50 merged; production blocked by Delivery packaging - 8 December 2026 - @jnmonsanto

Read-only GitHub observations: PR #49 CI passed at 261a0bf; PR #49 merged into
develop 1077502828112030712166d27c31a51af06ccb88; develop push CI succeeded.
PR #50 merged to main c0a3c889e54e825866c9367a91bc254d060619cc. Both commits
have identical tree `4a1ce9616e1ed543dfc552f2f37bf9f939ec6e52`.

Delivery run 48076741021 failed verifying frozen candidates because its
isolated `/work` lacked `configs/training/policies/model-baselines-v2.json`.
Logs show it checked out correct develop source 107750 but used a workflow
definition that copied only v1. At event time main/default branch was old
50aea575, whose Delivery workflow copied only v1; develop and current main
workflow copy both catalogs. Staging 48077062308 skipped after Delivery failed;
no staged artifact exists for that tree. Production deployment 48077425899
failed safely at selection before rollout. No production service state was
independently inspected.

User requested investigation only: no workflow rerun, source edit, deployment or
remote mutation was performed. Possible recovery is to rerun develop push CI
now current main carries the corrected workflow, verify new Delivery and
Staging succeed for the same tree, then separately rerun the failed production
deployment after a matching staged artifact exists. This recovery is proposed,
not executed or guaranteed; failures must be diagnosed rather than bypassed.

## PR #49 CI-fix commit/push approved - 8 December 2026 - @jnmonsanto

User approved exact message `fix(ci): provide writable tmp for model runtime tests`
without a coauthor trailer, for the one-line test fix plus six related memory
files. Approved non-force push to origin/feat/model-training-configuration,
updating existing open PR #49. Local image tests: 17 passed; Ruff/whitespace
passed. This entry precedes execution: outcome is unknown. A successful
post-cutoff result and exact final reply are deferred for backfill next
interaction; no PR creation/edit or merge authorized.

## PR #49 CI failure and local fix - 8 December 2026 - @jnmonsanto

Live PR #49 targets develop from feat/model-training-configuration, head
59e0133; test job failed on the LightGBM serving-image fixture while the
finalist-contract job passed. User authorized the hardened writable /tmp tmpfs
in the existing test. All 17 local image tests passed, including LightGBM;
Ruff and whitespace checks passed. The change remains uncommitted at this
preparation checkpoint and remote PR CI is not yet rerun.

User requested commit/push to the same PR; exact commit scope/message must
receive approval before execution. No new PR, merge or deployment authorized.

## Pending records approved for commit and push - 8 December 2026 - @jnmonsanto

Jose Nuno Monsanto explicitly approved
`docs(memory): record release publication and PR handoff` for the five modified
memory records on feat/model-training-configuration, pushed to its existing
origin task branch, without a coauthor trailer. This includes the prior release
publication backfill and complete supplied PR description.

The user also explicitly approved a one-operation logging exception: all
available records through approval are included; the actual resulting commit
hash, push verification and final reply will be reported in chat only, with no
deferred backfill obligation from this operation. This does not change ordinary
logging for future work or authorize a PR/merge. Execution has not happened at
the time of this record; do not infer success from this preparatory entry.

## Mixed release published; PR description requested - 8 December 2026 - @jnmonsanto

Verified release commit `1d6a3f53866318ce3e42f50c0b9ea6017d9e0560` was pushed to
`origin/feat/model-training-configuration`; local and live remote hashes matched,
ahead/behind was 0/0 and checkout was clean at successful publication.
Post-cutoff outcome and exact reply are now backfilled in the
[daily log](interactions/2026-12-08.md#release-publication-backfill-and-pr-message-request---jnmonsanto---2026-12-08t0424408870000).
GitHub accepted the 73.69 MiB blob with a recommendation warning.

At 04:24:40 UTC Jose Nuno Monsanto requested a thorough PR message, not PR
creation or merge. Live GitHub compare reports develop base `658f893`, task
head `1d6a3f5`, three commits ahead, none behind, 135 changed files.
The description must cover accumulated generic training/DVC/GPU work,
completed mixed/categorical studies and four-model mixed-release adoption.
Remote CI/Delivery success is not established by this inspection. Mandatory
backfill/description records make the local checkout dirty again; no new
commit/push is authorized.

## Mixed-feature default release prepared - 8 December 2026 - @jnmonsanto

Userrequestedmixedstudyfrozenmodelsforcommit/push,thenuser-createdPRtodevelop.
ClarifiednoconcurrentVMtransfer/noagentPRcreation. Rejectedpreservinglegacy
modelsincurrentrelease:configs/finalistsnowcontainsexactlyLightGBM42,CatBoost44,
ExtraTrees45,BalancedRF46from7Decembermixedstudy. No categoricalweights.
Superseded10legacylogistic/treeblobsremovedfromcurrentcheckout,recoverablein
Gitparent3f5c29c;completedlocalstudiesuntouched.

Selected-onlybest_validationmanifest+matchingexperiment/selection/validation
auditsretainall20members'evidence.118523897predictorbytes/113.03MiBtotal,
largest77266349bytes,allbelow100MiB. ExactCIprepare_frozen_bundle--checkpassed,
36targetedtestspassed/1MLflowskipped,Ruffpassed,174doclinkschecked;allfourtrusted
modelsCPUpredictionsmokeononesyntheticnonQ4rowpassed. Nofitting/Q4evaluation.
Legacycompatibilitytestnowbuildsownlegacyfixture;initialmissingfixturefeature
configfailurefixed. No productioncode/workflow/GitHubvariablechanges.

RepositoryvariablelistreturnednoLAIA_FINALIST_MANIFESToverride;remote taskhead
observed3f5c29c,sameaslocalpreparationparent. Thisisremoteobservation,noclaimwe
pushedpreviousmerge. Commit/pushproposalexplicitlyapproved;executionoutcomependingcutoffverification;
PRlefttouser.
Deliveryrequirespostmerge successfuldeveloppushCI,notjustfeaturepush/PRCI.

## Approved develop integration, commit pending - 8 December 2026 - @jnmonsanto

Backfilledverifiede739585commit/noCo-authored-by/nopush/cleansuccessfromprevious
chat. Userrequestedpullfromdevelop. Fetchedorigin/develop658f893;branchdiverged
1local/8incomingcommits. Userexplicitlyapprovedmerge(notrewritinghistory),
documentationreconciliationandlocalcommit:
`chore(merge): integrate origin/develop CI runner updates`,notrailer,nopush.

Mergeconflictlimitedtodocs/cicd/2_CICD_SUMMARY.md: retaineddetailedflight/frozen
architectureandincorporatedincomingVM1selfhostedCI/without-sudo decision.
IncomingCIworkflow/testchangesretained,decisionrecordoriginalattributionunknown
preserved. README/currentarchitecture/operations andhistoricalplanentrynotes
aligned;originaldatedplanbodiesremainhistorical.48affectedworkflow/monitoring
testspassed. Nobackgroundtraining/VMcommandsrun. Mergecommitoutcomepending;
successfulresult/exactreplydeferredafterrecordcutofffornextbackfill.

## Approved accumulated commit, outcome pending - 8 December 2026 - @jnmonsanto

Userapprovedfull111file accumulatedscope andexactConventionalCommitmessage:
`feat(training): generalize model studies with DVC and categorical support`.
Branchfeat/model-training-configuration,precommitHEAD8458031. Includestraining/
DVC/GPU/configs/tests/notebook/dependencies,Deliverypolicycopy,allcurrenttopic
docs/reports/mandatorymemory andcommit-preparationrecords. NoCo-authored-by
trailer,nostagingignoredmodels/data/credentials,nopush. Modelsremainlocal.
Stagingappearedexternallyduringapproval;all111pathsmatchedapprovedscope,
noactorinferred,nofilesdiscarded. Finalrecordcutoff/outcomesindailylog;
successfulcommitverification/finalreplymustbebackfillednextinteraction.

## Completed-study documentation and preserved bundles - 8 December 2026 - @jnmonsanto

README andtemporalguide nowincludecompletedcategoricalresults,200kfive-seed
comparisonagainstpreviousmixedsearch,learningcurvepattern,OOM/restartprovenance
andpublicationlimits. [Dedicated report](../model-development/experiments/2026-12-08-categorical/REPORT.md)
retains fullprecisionJSON,28metriccomparisonrows,12aggregate/60seedCSVrecords,
winningfeature/parameters,embeddedexperiment andrunidentity.
Same21archivebyteidentities andvalidationhashes verified.172editedtopiclinks/
anchors andall60seedmetrics/sourceJSONhashes/deltas validated.

Previousmixed20-member andselected4bundles verifiedagainwithoutmodelloading;
newcategoricalfull/selectedalsoverified. Priorselected113.03MiBtotal/largest
73.69MiB; newselected293.68MiBtotal/largest260.70MiB. Allunderignoredartifacts;
trackedconfigs/finalists unchanged. Newlargest exceedsGitHub100MiBfilelimit;
Deliverylfs:false meansLFSrequiresintegration,notblindadoption.
No commit/push,staging,modelcopy,VM/MLflow orcode/configchange authorized here.

## Categorical isolated run completed - 8 December 2026 - @jnmonsanto

Supersedes in-progress status below. Detached run exited0; statecomplete at
03:42:27.043157UTC,2112classifierfits,12reusedtasks,60finalvalidations.
Full frozenbundle contract/hashverification passed using currentcategoricalpreset
withoutmodeldeserialization. 200k five-seed meanmacroF1:LightGBM0.383178910,
CatBoost0.372675770,ExtraTrees0.380618070,BalancedRF0.382532852.
Selectedseeds44/44/44/46. Severeprecision11.89–12.41%; qualityissue persists.
No independentfinaltest/VMtransfer/MLflowpublication. Detailed comparison and
full selectedbundle verification remain separate; this entry records completion.

## GPU-isolated categorical restart - 8 December 2026 - @jnmonsanto

The first categorical attempt stopped at01:59:11UTC: nativeCatBoost CUDAOOM
aborted a child andbroke theouterpool after1546completedfoldtasks.
That interruptedoutput is preserved,notmigrated. José Nuno Monsanto expressly
approved implementation/tests thenfreshoutput/rerun ratherthan checkpointreuse.

Opt-in isolatedGPUprobe/fit subprocesses nowrelease theirCUDAcontexts before
releasing thesingleGPUslot. Nativechilddeath triggers oneauditedCPUretry in the
survivingouterworker, preservingweights/options/fitbudget; nonacceleratorerrors
stillpropagate. Categoricalpreset usesCpuPinnedMemory andGPUfraction0.4.
CPUinference/exportreceive estimatorinhostRAM; subprocessstartup/transport adds
cost. Otherpresets omit theseflags andretainexistingexecution/search behavior.
No guarantee thatpeakOOM cannot recur; no provedleak ormodelqualityclaim.

Validation78regressiontests passed/1GPUtest initiallyskipped; explicitrealGPU
testthenpassed(two10k-rowcategoricalCatBoostdepth6/200iterationsfits,
LightGBMOpenCL andCPUprediction). Ruffpassed,mypy50sourcefilespassed,
10top-levelpresetsvalidated;3186attemptbudget unchanged.

Fresh detachedlocalrun started02:22UTC:
`artifacts/temporal-categorical-isolated-2026-12-08`; console sibling `.console.log`.
At02:23:02UTC parentPID2140728 alive,checkpointstatusrunning,initialsampling/
no tasks yet. Original21developmentZIPoverride,notDVC,noQ4/noMLflow/VMrelease.
Do not edit source/config duringrun; oldresumeidentityprotections retained.
See [GPU recovery and progress](../model-development/TEMPORAL_LARGE_SEARCH.md#gpu-memory-recovery-and-fresh-restart).

## Fixed categorical grid prepared, not run - 8 December 2026 - @jnmonsanto

José Nuno Monsanto authorized backward-compatible implementation and explicitly
selected128hyperparameter settings/model. Added the separate
[temporal-categorical preset](../../configs/training/temporal-categorical.json)
and optional `compact_search.fixed_encoding`. Without that key the existing
compact48recipe search and temporal encoding-diverse promotion remain unchanged;
both original presets are byte-identical to this request's before checkpoint.

New preset: categorical calendar/departure/arrival hour-minute, numeric distance/
duration; LightGBM/ExtraTrees class-weighted, CatBoost class-balanced,
BalancedRF natural external/intrinsic balancing. All128settings and catalog
baseline compete on the same four2022windows; no feature screening or policy
shortlisting. Baselines retained if tuning regresses; failed baseline does not
block valid grid trials. Same50k/100k/200k,five-seed learning curve and natural
10k2023sample.128-grid choices are engineering ranges, not proven optima.

Upperbounds2124basefits(0screen+16baseline+2048grid+60final),3186GPU-first
attempts,576candidate/seedruns,60finalvalidationevaluations. ExistingGPU/
fallback/cache/checkpoint/frozen-handoff guards reused; verifier checks fixed
baselines and complete grids. Changed source/config identity requires a new
output; never resume completed studies against changed code or overwrite them.
See [protocol and data-comparability warning](../model-development/TEMPORAL_LARGE_SEARCH.md#fixed-categorical-hyperparameter-follow-up--8-december-2026).

Validation:84passed/1skipped targeted regression tests, Ruff passed, mypy69files,
12configs validated, old/new dry budgets correct, four existing frozen bundles
verified without deserialization,153topic links/anchors passed. All fits were
synthetic tests; **no new BTS study launched**, data restored, VM/MLflow release,
commit or push. Prior original/DVC equivalence issue remains unresolved.

## CI-grounded architecture reconciled - 8 December 2026 - @jnmonsanto

At José Nuno Monsanto's request, traced all four current workflow definitions
and their release/rollout/monitoring/tracking/frozen-evaluation helpers.
[Implemented architecture](../cicd/2_CICD_SUMMARY.md) now supersedes the obsolete
Iris overview; README and eight related guides/navigation sections are aligned.
Original dated plans/commissioning records remain explicitly historical.

Local search/train/validation exports reviewed frozen bundles. Hosted CI gates
same-repository develop-push Delivery; VM1 verifies/infer-scores DVC Q4,
registers the exact winner and publishes a digest. VM1 persistent Staging
approves the exact version and tree artifact; separately reviewed main pushes
automatically promote matching-tree bytes to VM2. VM3 is independent monitoring,
not an automated retraining/promotion controller. No VM fitting occurs.

Important boundaries: PR-only contract job, repeated Delivery verification,
480-minute Delivery/4CPU/4g inference caps; warning-only model regression,
best-effort production alias, and local-only forwarding verification. A failure
after healthy rollout need not restore the previous API. The deployment record's
rollout result is not the final job conclusion. Production defaults to
all-interface8000 without explicit API CPU/RAM/PID limits in that call; this
is documented, not changed. Default-branch publication and live VM state were
not checked; inherited Delivery catalog-copy modification remains unpublished
local evidence, not a confirmed remote fact.

Validation:242local links/anchors, workflow/helper assertions and whitespace
passed;126-path checkpoint shows only10authorized docs changed/116unchanged
source/config/workflow/original-summary paths. No software/Docker/VM tests,
remote mutation, training, configuration fix, commit or push.

## Monitoring v4 documentation synchronized - 8 December 2026 - @jnmonsanto

At Jose Nuno Monsanto's request, read and preserved
[BrunoSuDu's supplied monitoring summary](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md).
README and monitoringarchitecture/operator/validation/VMrouting plus VMinventory
now document v4,VM2spool→VM3TLS/ACK/dedup,labelcallbackmodes andforwarding,
global/airline/origin metrics,previous-window drift,3day/1hour model windows,
6hourservice(1hoursandbox),30day/24hourretention,13rules(ninenonhost/fourhost),
calibration/hostmetrics/notification/image/recovery limits anddatedhistory.
Historicalv3/11rule/17panel evidence remains labelledhistorical; backupcounts
74requests/10050predictions do not establish rowsmigrated into freshv4.

Latest reported November30addresses:VM1.155/VM2.162/VM3.152 on10.17.0/24.
No new connectivity check. Checked-in monitoring Nginx/discovery/Grafana
templates stilluse original .230/.166; flagged as a redeploymentrisk,notfixed
under documentation-only authorization. Node targets empty; hostcoverage
notcommissioned. Productionmonitoringimages remainmanual/pinned independently.
See [deployment warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).

Validation passed169local links/anchors,documentedconfiguration/rule/example
checks and46before/afterhashes:onlysixauthorizeddocs changed;40scopefiles,
including suppliedsummary,historicalrecords,source/config/workflows unchanged.
No applicationtests/services/VM/network/deployment/retraining/commit/push.
This supersedes outdatedmonitoringnavigation,not the completedmodelstudy.

## Completed-study documentation and evidence - 8 December 2026 - @jnmonsanto

The December7 request is documented in README, DVC setup, temporal/generic/
configurable/compact model guides, training usage and Delivery admission.
The [dedicated report](../model-development/experiments/2026-12-07-four-models/REPORT.md)
and six generated evidence files preserve all60seed evaluations/12groups,
exact experiment/active recipes/runtime identity, selected metrics/matrices,
input/source hashes and actual mixed-device accounting.
Source/config/raw results unchanged; no new model run, DVCrestore or release.

Important comparison-basis correction: LightGBM leads the200k five-seed mean
(.386315); ExtraTrees45 leads selected-single-seed macroF1(.386895).
Other selected scores:LGB42 .386320,Cat44 .381771,Balanced46 .380122.
Severe precision remains12.22-12.67%. New LGB result essentially replicates
prior .386313; reused2023/seedselection are not an independent final test.
Actual full-study backends:990CPU,675CatBoostCUDA,687LightGBMOpenCL fits;
no recordedCPUfallback. Selectedbundle120217425bytes; not adopted/transferred.

DVC is an optional input/lineage route despite CLI/notebook default.
Explicit files bypass DVC; current completed study used original archives.
No automaticpull/trainingDAG/modelupload. Original/remote2612byte directory
difference unresolved; original ZIPs match their own manifest, not proof of
remote equivalence. Future restoration/version choice remains deferred.
Validation:60rows/12groups/fiveseeds/20export/40diagnostics/fourselected,
all metrics/SDs/recipes/provenance,50sourcehashes,prior boundary hashes and
231localdocumentationlinks/anchors passed; rounded report/README tables checked.
See [checkpoint](snapshots/2026-12-08-four-model-documentation.tsv) and
[attributed continuation](interactions/2026-12-08.md).

## Four-model study complete and bundles verified - 7 December 2026 - @jnmonsanto

User-launched original-data study completed23:43:07.740126UTC; observed23:44:20.
Parent2075662exited;session/run_statecomplete.2292searchfoldfits+60finalrefits
=2352actualclassifierfits;60finalvalidationevaluations. Journalelapsed4940.68s
(1h22m20.68s). No interrupted/unfinished task at final checkpoint snapshot.
Full20export-size-member bundle and selected4familybundle contract/hash checks
passed without predictor deserialization.40smaller-size diagnostic members
remain in learningcurve evidence. Output
[temporal-four-models](../../artifacts/temporal-four-models-2026-12-07);
selectedbundle vm-candidates/a096a1c453564ba25de6fbced842a6cdb60d8849f45f983fd0ada648f5997da1.

200kfive-seedmeanmacroF1:LightGBM.386314713,ExtraTrees.384795864,
CatBoost.379646435,BalancedRF.377257850. SelectedvalidationseedsLGB42/
Cat44/Extra45/Balanced46. Meansevereprecision12.22-12.67%,recall41.32-48.64%;
falsealertproblem remains. Reused2023validation,notindependentfinaltest.
No new run/retraining/VMtransfer/MLflowpublication/commit/push performed here.
Previous pending-status entries below are historical.

## Selected feature recipes verified - 7 December 2026 - @jnmonsanto

Actual running-study selection.json active profiles retain all predictor
quantities, noyear/PCA/LDA. LightGBM calendar_numeric/departure_numeric/
arrival_cyclic,class_weighted;CatBoost calendar_categorical/departure_numeric/
arrival_numeric,class_balanced;ExtraTrees calendar_cyclic/departure_numeric/
arrival_cyclic,class_weighted;BalancedRF calendar_numeric/departure_time_of_day/
arrival_cyclic,naturalexternal/per-treebalanced. Robust numeric scaling all;
CatBoost nativecategories, others sparseDictVectorizeronehot. Cyclicarrival
meansseparatehour/minute sinecos pairs; BalancedRFdeparture is1440minperiod.
Recipes frozen on2022selection before2023validation, not retuned per finalcap.

## Partial validation results inspected - after23:18UTC - @jnmonsanto

Read-only live checkpoint snapshot contained41completed final validations.
On the shared natural10000-flight2023sample(755severe),200kfive-seedmeans:
LightGBM macroF1.386314/accuracy.5374/severeprecision.126695/recall.413245;
CatBoost.379646/.51952/.123355/.472053. ExtraTrees200kseed42only:
.381094/.5358/.121951/.450331;not comparable five-seed aggregate yet.
ExtraTrees100kfive-seedmeanmacroF1.386074. BalancedRFpending at observation.
No completed-family severe-precision breakthrough;~87%predictedseverealerts
false on this reusedvalidation. No independent-test/winner/bundle claim.
Metrics read from JSON checkpoint results, never loaded serialized predictors.

## Final stage40/60 - 2026-12-07T23:17:12+00:00 - @jnmonsanto

Live PID2075662 active56m27s. Checkpoint2292completefolds,
40completefinalrefits/40completevalidationtasks,1refitrunning.
Latestcompletedrefit diagnostic100000/extra_trees-seed-46.joblib,CPU1attempt.
Verified family-outer/size-inner exporter ordering:LightGBM/CatBoost15eachdone,
ExtraTrees50k/100kdone,200kactive;BalancedRF15remainafterExtraTrees.
Final reports/manifest not yet written.20fitsremainincludingactive.
No wall-time ETA or completed bundle/quality claim. No source/data intervention.

## Final fits advancing - 2026-12-07T23:03:18+00:00 - @jnmonsanto

Live PID2075662 active42m34s. Read-only checkpoint:2292complete searchfolds,
34completelearning_curve_refit and34completelearning_curve_validation,
1refitrunning. Selection evidencecomplete; sessionrunning. Final phase34/60
fit-validationpairscomplete(~57%),26remainincludingactivefit. execution.json
exists; finalcurve/validation/manifest absent. Ten local releaseblobfiles,
not proof complete20exportmembers because duplicates may share bytes.
No completion ETA or final performance claim. No intervention/source/data edit.

## Search completed; final-stage transition - 2026-12-07T22:49:30+00:00 - @jnmonsanto

PID2075662 active28m46s. Live checkpoint2292completefoldtasks plus completed
selection_evidence, no runningfoldtasks at observation. Selection file exists:
screening1920attempts, tuning372attempts(384upperbound;12reusedfits).
Metadata covers all screen/tune policies. Parent remainsactive; only resource
tracker child, so worker search pools finished. Final learningcurve/validation/
manifest not yet present; transitioning to final fits/validation, not complete.
No completion ETA inferred from fit counts. No intervention/code/data changes.

## Screening active - 2026-12-07T22:43:30+00:00 - @jnmonsanto

Live PID2075662 elapsed22m45s. Read-only checkpoint reports1627complete fold
tasks plus8running; metadata populations cover natural/weighted/balanced
screening only, so still screening(1920logicalfoldtasks;about85%complete).
Eight active worker children observed plus multiprocessing helper. No selection,
execution, learning-curve or final manifest yet. Invocation run_state still
shows initialzero counts and is not live fit progress. Next384tuningfits/
60finalfits and validation, with variable per-stage cost; no reliable completion
ETA inferred from screening count. No intervention/source/config/data edits.

## User-launched four-model study active - 2026-12-07T22:22:29+00:00 - @jnmonsanto

Live process2075662 runs the prepared temporal-four-models command with original
21development archives, elapsed1m44s and104%CPU at observation. Output directory
exists; journal invocation state running since22:20:47.063664UTC. Read-only
checkpoint query found0tasks/0recordedpopulations: initial preparation, not
completed model fits. No adjacent .log observed; process stdout capture not
verified. Do not edit source/config/data while active. This status supersedes
earlier no-study-started records. No intervention or background watcher started.

## Four-model launch prepared on original data - 7 December 2026 - @jnmonsanto

Requester explicitly deferred DVC for this run to preserve comparisons with
original data. No restore or backup performed. Use explicit --data original
21ZIP globs, not --dvc-pull; SHA256s/sizes match the original local manifest.
Original DVC-directory mismatch remains; no false DVC provenance claimed.

Actual tiny synthetic GPU checks now passed CatBoost CUDA and LightGBM OpenCL.
Installed LightGBM lacks CUDA learner; active temporal preset changed only its
GPU backend preference to"gpu" (OpenCL). A tiny native-categorical weighted
CatBoost GPU fit and explicit CPU prediction/pickle roundtrip also passed.
This verifies capability/portability, not full-flight throughput/memory.
Resource admission8workers/1thread. Forests remain CPU-only.
15temporaltests and exact explicit-data CLI dry-run passed; no new dependencies.
Logical2364fits/60validationevaluations,3738retry-inclusive attemptcap.
Original data/source artifacts unchanged; no real study started.

User-run command will use existing /tmp/laia-ablation-venv/bin/python and new
artifacts/temporal-four-models-2026-12-07, both run directory and adjacent .log
confirmed unused. New [two-path checkpoint](snapshots/2026-12-07-four-model-launch.tsv)
supersedes prior hashes only for preset/guide. No commit/push.

## DVC defaults and GPU-first studies - 7 December 2026 - @jnmonsanto

Requester chose DVC default with explicit non-DVC override and preservation
of existing forest algorithms. CLI/no-input and notebook default paths now
verify reviewed development DVC bytes and export lineage. CLI --data and
notebook LAIA_NOTEBOOK_INPUTS explicitly opt out. No implicit pull, local Q4
or silent mismatch fallback; legacy noncheckpointed CLI needs explicit --data.

Active compact/temporal-large/generic-six-model presets acceleratorauto;
XGBoost/LightGBM/CatBoost capability-fit GPU first. CatBoost shares existing
single-GPU-slot, weighted retry and fit-budget accounting; CPU inference is
explicit. ExtraTrees/Balanced RF stay CPU with unsupported-backend reason.
Actual backend/probe/fallback reasons recorded; unrelated errors propagate.
Logical fits975/2364/1758 remain unchanged; retry-inclusive caps1625/3738/2733.
Saved artifacts/configurations and notebook outputs are preserved. No actual
GPU throughput/success claim or new flight study. Source changes invalidate
old resume identities intentionally.

Verification135passed plus54passed/2opt-in-skipped in overlapping focused
suites, Ruff/mypy50 clean,131guide links, actual three CLI dry-runs and
notebook output/ID/count equality against HEAD passed.
[Task checkpoint](snapshots/2026-12-07-dvc-default-gpu-first.tsv).
Original development snapshot mismatch still blocks default real study;
restore requires separate authorization. No training/data restore,
dependency change, commit or push.

## DVC remote download verified - 7 December 2026 - @jnmonsanto

After requester verified/accepted VM1 host trust, isolated development-only
`dvc pull data/raw/bts.dvc --jobs 2` succeeded from an empty temporary cache.
Complete21archive-plus-manifest snapshot passed the strict input helper:
587765209bytes, directory9e4ee93b31efb25dd0b67396f5d10f94.dir; total test146.70s.
Approved project key mode0600, existing SSH agent and temporary agent-only
configuration used; server-key verification retained. No private-key contents
read/copied/hashed or passphrase requested. Temporary download/cache removed;
original pointer/all22working files hash-identical before/after. Original local
pointer mismatch remains; no working-data restore, Q4, training, upload or
permanent DVC configuration change. Earlier no-remote-operation statements
below describe their earlier boundaries, not this successful download test.

## Local DVC input/lineage implemented — 7 December 2026 — @jnmonsanto

Requester chose input_lineage, not a dvc.yaml output/reproduction pipeline.
Local CLI now accepts mutually exclusive --dvc-data/--data plus explicit
--dvc-pull. DVC mode requires checkpointed joint/staged/compact export, pinned
client3.67.1 and exact development-only21archive snapshot. It validates
pointer/manifest/files/directory identity, binds portable data_provenance into
resume and export manifests, and preserves lineage through thin/prepared
bundles. Dry-run performs no input/DVC/network work. No implicit fetching,
Q4 admission, upload, auto-Git or MLflow operation.
See [DVC local mode](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

Final verification73passed/1opt-in skipped, Ruff/mypy69,140local links and
seven actual historical bundles passed. A real pinned-client temporary
no-SCM DVC add/status fixture confirms directory hashing; prepared validation
works with optional DVC/YAML imports blocked. DVC client installed only in
existing temporary validation environment after missing-module failure.
No serving dependency/workflow/config/model/data edits in this task.
[Eleven-path checkpoint](snapshots/2026-12-07-dvc-local-inputs.tsv).

**Before a real DVC-input study:** current local development directory failed
pointer admission. Archive SHA256s match its local manifest, but total bytes
587762597 differ from reviewed pointer587765209 and directory MD5 differs.
No claim which individual file needs replacement without original object
evidence. Dataset/pointer unchanged; do not silently re-add local bytes or
weaken the guard. Review/explicitly restore the approved version first.
No real experiment, remote pull/push, VM operation, MLflow, commit or push.

## Four-model temporal preset configured — 7 December 2026 — @jnmonsanto

Requester explicitly chose LightGBM + CatBoost + ExtraTrees + Balanced RF.
[temporal-large.json](../../configs/training/temporal-large.json) now selects
catalogv2, those four families and BalancedRF natural-only external input.
Existing four windows,10k/5k search caps,top3/eight-setting grids,
50k/100k/200k final caps,seeds42–46 and predesignated200k export remain.
CLI/schema verify1920screen+384tune+60final=2364CPUfits,636candidate/seedruns,
60validationevaluations,20exportmembers/fourVMcandidates.
All four families will be searched/refitted; no saved incumbent substitution.

32 focused temporal/generic tests and Ruff passed;127local documentation
links/whitespace checked. Original saved temporal manifest experiment equals
the original GitHEAD config and its full bundle still verifies read-only.
New [checkpoint](snapshots/2026-12-07-temporal-four-models.tsv) covers six
configuration/test/docs paths; inherited work preserved. README/current guide
separate new plan from historical three-family results and pinned config.

Estimate90–150minutes/reserve up to3hours on the prior eight-worker setup:
unmeasured allowance, not a benchmark/deadline/proportional fit scaling.
No new flight experiment or inference, dependency/workflow/engine edit,
DVC/VM/MLflow operation, commit, push or PR mutation. Training not started.
This supersedes the earlier paused-scope note, not the historical study evidence.

## Merged DVC documentation synchronized — 7 December 2026 — @jnmonsanto

Documentation-only request completed against the actual merged PR42 source:
[README overview](../../README.md#dvc-data-versioning-and-pipeline-lineage),
[DVC setup/evidence](../dvc/0_SETUP_AND_USAGE.md),
[Delivery lineage](../cicd/7_CONFIGURABLE_DELIVERY.md#dvc-backed-q4-admission-and-lineage),
rounds versioning, monitoring and current usage guides now agree.
Git holds separate development/Q4 pointers; current Delivery restores Q4 with
pinned DVC3.67.1 after frozen admission and logs directory identity to MLflow.
Exports use a monitoring backup with explicit cutoff; cron/manual versioning
are not automatic retraining. Twelve-hour admission is not label completeness.
Pending runner/VM3 setup statements are inherited feature-handoff evidence,
not fresh live verification.

207 local Markdown links and topic-doc whitespace passed. Eight-file
[documentation checkpoint](snapshots/2026-12-07-dvc-documentation.tsv);
all31 prior generic-task paths checked, only README changed as expected.
No new code/config/workflow change, experiment, VM/DVC operation, MLflow
publication, commit or push. Existing dirty generic implementation preserved.
Six-model study discussion is paused; the proposed3738-fit plan was calculated
only, not configured or run.

## Generic protocols and additional models — 7 December 2026 — @jnmonsanto

Authorized local implementation complete, uncommitted on
`feat/model-training-configuration`, HEAD `8458031`.
[Generic protocol guide](../model-development/GENERIC_PROTOCOLS.md) and
[six-model opt-in](../../configs/training/generic-six-models.json) document
configured families/policies/windows/seeds/grids/curve caps. Added native
CatBoost, ExtraTrees and internally balanced RF, bringing registry to17.
Baseline catalogv1 bytes and all historical study presets/artifacts unchanged;
v2 is explicit and bound into selection and checkpoint identity.

Verification:546passed/23skipped, Ruff, mypy67 and compileall passed;
nine root experiment plans and all seven legacy/full/thin frozen bundles verify.
Synthetic native/BF multi-size export includes nonlargest predesignated export,
full/thin contract verification and reviewed Delivery preparation. Opt-in
container/extended tests remain skipped; no live VM commissioning implied.
Six-model CPU plan1758fits/894runs/30validation evaluations, not a measured run.
No new flight experiment, model adoption, transfer, MLflow publication, commit,
push, PR modification or merge. Existing PR43 still contains only pushed work;
this new implementation is not there until separately authorized commit/push.
Scientific limitations and independent review requirements remain unchanged.

## PR43 created — 7 December 2026 — José Nuno Monsanto (@jnmonsanto)

[PR43](https://github.com/LAIA-Project/LAIA/pull/43) is open/non-draft:
`feat(training): add temporal studies and frozen-bundle delivery`.
Base develop53e966b, headfeaturebranch8458031. Thorough verified body covers
full208-file branch, model-study protocols/results/limitations, execution/
identity safeguards, canonical-mean repair, generic frozen-bundle Delivery,
local validation and reviewer/rollout boundary. Hostedtest/finalist-contract
checks currently IN_PROGRESS, no approving review verified; not merged.

CLI installation/authentication was expressly approved after unavailable
GitHub write tools. Authentication verifiedjnmonsanto/repository push access.
Earlier unsupported auth flag corrected; no secret value handled or logged.
No additional commit/push/source edit/model adoption/VM publication.
Mandatory commit-outcome backfill and PR records remain uncommitted locally.
Final snapshot:finalist-contractSUCCESS/testIN_PROGRESS; no reviewdecision,
PR stillOPEN/notmerged. Source/doc hashes andHEAD unchanged;7memory records
dirty/empty index/no untracked files. Concurrent side-chat history preserved.

Verified commit/push backfill at2026-12-07T16:02:36.468+00:00, @jnmonsanto:
8458031dfd189669e749bbb1bb8dc88ff35d1853 committed/pushed exact19approved
paths, no trailer; remote matches, checkout was clean immediately afterward.
Now authorized PR creation from featurebranch todevelop, not actual merge,
extra commit/push or model adoption. Current base53e966b/head8458031;
full208-file branch scope includes model studies plus generic Delivery.
Mandatory backfill/PR records dirty checkout locally; do not auto-commit.

Commit/push preparation at2026-12-07T15:56:10.401+00:00, @jnmonsanto:
all19pending generic-Delivery/label/tests/docs/memory files proposed together,
message `feat(delivery): accept reviewed frozen training bundles` plus default
Copilot trailer. Local and liveorigin featurebranch bothc31cce1; no staging,
commit or push yet. Exact proposal awaiting approval; no new model adoption.
Approval subsequently received:commit AND push same19paths, exact message
without coauthor trailer. Preparation/cutoff verification pending; outcomes
not yet known. No extra commit or release operation authorized.

## Generic reviewed-bundle Delivery — 7 December 2026 — José Nuno Monsanto

Express local implementation request and reviewed-Git input choice now have
working source/tests/docs. CI and Delivery share LAIA_FINALIST_MANIFEST,
default configs/finalists/manifest.json, and derive the exact reviewed
experiment from that manifest. Preparation uses existing strict contracts,
current schema/features/catalog, protected source paths, checksum-verified
copies and a fresh isolated destination. Selected-seed exports preserve
all-seed audit but stage only selected weights; legacy preserves all seeds.
Runtime mounts the whole bundle read-only with explicit experiment/audit/blob
paths, before unchanged exact-winner tracking and release gates.

36 focused tests, Ruff and mypy67 passed; actual legacy and six full/thin
staged/compact/temporal exports verified read-only. Broader existing training
regression:273passed/1skipped in215.52s; the extended full-temporal preparation
integration then passed separately in17.93s. First targeted run exposed and repaired obsolete
legacy validation-hash metadata handling; no strict verifier weakened.
No model adoption, GitHub variable change, commit/push, Docker build, DVC pull,
VM/Q4 BTS execution or MLflow publication. Existing old release files remain
unchanged. Live branch c31cce1 feature branch; all task edits unstaged.
The earlier automated-wiring blocker below is superseded for local source
capability, not for reviewed artifact adoption or live commissioning.

## Local results finalized without retraining — 7 December 2026 — José Nuno Monsanto

Explicit repair approval at 02:25:15.602Z supersedes the pending-authorization
entry below. Both new aggregation paths now use canonical mean_scores.
All 45 saved fits/evaluations matched immutable journal evidence; only
16 aggregate metric entries and dependent report hashes were canonicalized.
Postprocessing finished at 02:35:23.529825Z; full bundle (15 members),
selected-only bundle (three candidates) and index independently verified.
Original reports/state/checkpoint/trained identity retained under the run's
postprocessing/canonical-mean-2026-12-07 folder. Original interrupted lifecycle
state intentionally remains unchanged; do not resume against changed source.

Five-seed 200k macro-F1 RF .373500 / XGB .377284 / LGB .386313;
severe precision 11.66% / 11.96% / 12.67%; recall 52.37% / 44.11% / 41.32%.
XGB 100k macro-F1 .380147 exceeds 200k; export remains prespecified 200k.
Selected seeds RF43/XGB42/LGB42. Reused 2023 validation is not independent test
evidence; Q4 untouched. All 66 historical files unchanged. Targeted 49 tests,
Ruff and mypy66 passed; corrected regression demonstrably fails old helper.
See [study results](../model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair)
and [worklog](interactions/2026-12-07.md). No retraining/transfer/publication/
commit/push; extensive prior dirty work preserved, no staging or flag changes.

The [completed-study protocol report](../model-development/experiments/2026-12-07-temporal-large/REPORT.md)
now records actual eight-source features and supports. Winning encodings:
RF categorical calendar/whole-day cyclic departure/separate cyclic arrival;
XGB cyclic calendar/whole-day cyclic clocks; LGB numeric calendar/separate
numeric departure/separate cyclic arrival. RF/XGB selected tuned settings;
LGB retained its screened baseline. Raw/eligible totals reconcile:
2022 6,729,125/6,532,003; Jan–Sep2023 5,114,760/5,018,044.
These were reported from saved evidence, not new training or test execution.

Process documentation clarification now incorporated with explicit requester
approval: README, study guide and report describe fresh per-window/per-size
fits, independently sampled nonnested search periods, arithmetic fold-score
ranking, nested final rows/fixed seeds, and no larger-size grid repetition.
Existing history/results retained; documentation-only change.

Pipeline-readiness clarification: actual temporal selected-only bundle verifies
and frozen VM inference/MLflow selection code supports it. The local Delivery/
CI defaults still target the old logistic/tree reviewed release, notebook.json
and default experiment arguments. New bundle/experiment/catalog/evidence
adoption and isolated-workflow wiring are not yet implemented. Live VM/MLflow/
published workflow state and actual Q4 evaluation are unverified; no operation
was authorized or executed by the readiness question.

## Approved model-study commit — 7 December 2026 — José Nuno Monsanto

Merge preparation update: approved prerequisite memory commit completed as
04c8160a788130bca6fbfb814722173f17f336ee (no trailer/no push).
Fetchedorigin/develop53e966b and merged into current task branch with
--no-ff --no-commit; no conflicts,19incoming DVC/monitoring/workflow paths.
41targeted tests/Ruff/mypy66passed; actual temporal thin bundle still verifies.
Final merge commit pending explicit proposal approval. No retraining, DVC pull,
VM or registry operation; old frozen release defaults still not adopted anew.

Merge completion verified:c31cce1at15:25:46Z,24paths,two parents,clean immediately
afterward,no assistant push. At15:33readiness check,core exact selected-seed VM
path supportsRF43/XGB42/LGB42but automated Delivery stilloldlogistic/tree and
notebook experiment. DVC merge did not adopt temporal artifacts/config/catalog/
audit evidence. Actual thin bundle reverifies; no VM run or MLflow write.
Successful merge cutoff/backfill completed in daily log; current logs dirty.

Update verified at15:16:36Z: approved commit actually completed as
a9f498dc39507d472dd84636cc512d62e8ee0cef at15:04:48Z,182paths,no coauthor,
no assistant push. User subsequently committed13previous exclusions as
ae02d2d866a3f836e88642651f87bc3a83594b12. Current task branch atae02d2d,
clean before new mandatory logging. Its fetchedorigin/develop diverges3/6;
pull stopped requesting reconciliation policy. Recommend explicit merge,
not rewrite history. No assistant merge/rebase/fetch/push performed.
Successful cutoff actions/reply backfilled in daily log; original pending
entry below retained as preparation history.

Requester approved the exact182-file model-study scope on the existing task
branch, explicitly removing the Co-authored-by trailer. Local commit only,
no push. Message: feat(training): add resumable staged and temporal model studies.
Included implementation/config/tests/notebook/CI schema admission, documentation,
aggregate evidence and attributed memory. Excluded empty .editorconfig and12
unrelated Copilot handoff/sync snapshots remain; checkout will not be clean.
Precommit verification at15:03:40Z confirms HEAD1f698fa, no pre-existing staging,
approved paths intact and non-transcript diff-check passed. Commit outcome
pending; successful post-cutoff results/final reply must be backfilled next turn.

## Training/validation finished; export failed — 7 December 2026 — José Nuno Monsanto

Read-only inspection at02:23:38Z: all2016searchfolds,45curve refits,
45curve validations and1selection task complete. Process absent; session
interrupted at02:17:09Z. learning_curve.json,validation.json,manifest.json
exist, but selected-only VM index absent. Full contract raises
"Invalid all-seed validation mean": new curve exporter used statistics.mean
instead of canonical mean_scores, producing RF-only float differences of
5.55e-17–1.11e-16. Models/results remain saved; export not verified complete.
This is a bug in the new implementation, not a model-training failure.
No repair/source/run mutation authorized or performed yet; seeking express
permission for code fix and transparent local finalization without retraining.
Do not blindly resume after changing source or rewrite checkpoint identity.

## Three-size final training/validation active — 7 December 2026 — José Nuno Monsanto

Latest read-only inspection confirms10learning_curve_refit tasks complete,
10learning_curve_validation complete and1refit running; all2016searchfolds
complete. Resume processPID1785380 active, elapsed23m09. Config explicitly
has50k/100k/200k, five seeds42–46,200kexport, shared10k2023sample. Finalreports
not yet published. This is the requested full three-size study, not a separate
10k-only experiment; no additional command is needed while it runs.

## Preliminary 2022 selection scores — 7 December 2026 — José Nuno Monsanto

Read-only inspection at02:05:26Z: all2016folds and selection evidence complete;
final curve/validation/manifest files absent, resumed process still active.
Selected four-window mean scores (not2023validation):
RFmacroF1.371898/severeprecision.125130/recall.417646;
XGB.378605/.126924/.261683;LGB.376070/.130905/.153462.
Policies RFbalanced,boostersweighted. Cannot compare these selection scores
directly with historical2023validation or claim larger-sample gains.
See [run selection](../../artifacts/temporal-large-2026-12-07/selection.json)
and [worklog](interactions/2026-12-07.md). Final results remain pending.

## Screening/tuning complete; final phase pending — 7 December 2026 — José Nuno Monsanto

Read-only status at02:01:10Z:2016completedfold records, all evaluated;
selection_evidence complete. Resumed processPID1785380 active, elapsed15m12.
No learning_curve_refit/validation records yet. This establishes finished
2022screen/tuning and frozen selection, not finished final models or 2023
quality results. Likely preparing shared2023validation population per source
execution order. No assistant-launched run or process/artifact/source mutation.

## Resume invocation active — 7 December 2026 — José Nuno Monsanto

Read-only inspection at01:47:33Z confirms a new --resume processPID1785380,
session started01:45:59Z, active at~102%CPU and1m35elapsed.1257completedfold
records remain,8unfinished records; no additional completed folds yet.
Likely rebuilding archive samples before task reuse. This verifies an active
resume invocation, not final results or completion of all identity/task checks.
No assistant-launched run or process/run mutation.

## User-run study stopped; continuation available — 7 December 2026 — José Nuno Monsanto

The requester reported closing the terminal. Read-only inspection at01:44:22Z:
known parentPID1684891 and its children absent; checkpoint contains1257complete
fold records and8unfinished records. Session still says running because abrupt
termination did not update lifecycle state. Exclusive nonblocking lock check
confirms no writer holds the run lock. Supplied the same command with explicit
--resume; continuation is not yet executed/verified. Sampling will repeat;
verified completed tasks can be reused. No source/model/data change, process
signal or assistant-launched run. See [worklog](interactions/2026-12-07.md).

## User-run temporal-large study in progress — 7 December 2026 — José Nuno Monsanto

José Nuno Monsanto launched the complete local study himself. Read-only checkpoint
inspection at01:42:17Z: session running since01:16:13Z, known parentPID1684891
active,1216completedfoldtasks/eightrunning. A subsequent read confirmed1224
completedfolds, all with evaluated outcomes, and eight busy CPU workers.
These are in-progress screening/tuning tasks, not final validation results.
No learning-curve refit/validation task was present in the inspected stage counts.
No assistant-launched run, process signal, source change, VM transfer or
publication. See [attributed progress log](interactions/2026-12-07.md).

## Temporal-large study — implementation verified — 7 December 2026

Requester José Nuno Monsanto (@jnmonsanto) explicitly selected the **all-policy
50k/100k/200k variant, exporting 200k** after clarification. This replaces the
initial fixed-policy interpretation for this task, not historical results.
The new [study guide](../model-development/TEMPORAL_LARGE_SEARCH.md) records
the rationale: broader temporal evidence, encoding-diverse tuning and a
prespecified learning curve, without assuming larger grids cure false alerts.

Planned CPU upper bound 2,061: 1,728 screening, 288 tuning, 45 final fits.
Four expanding 2022 windows; all 48 complete encodings/three training policies;
three distinct encoding finalists per family; unchanged eight-setting grids.
200k is designated for export before shared natural 2023 evaluation; smaller
sizes are diagnostic only. Existing compact notebook default, completed staged
and compact runs, and reviewed deployment artifacts remain unchanged.
Implementation is verified: final source-frozen full suite **920 passed,
22 skipped** (263.54s, three existing QDA warnings); whole-tree Ruff and mypy
(66 source files), all ten config schema/semantic checks, exact new/old dry-runs,
historical release and both completed full/thin artifact contracts pass.
Synthetic integrated coverage verifies all 45 final fits/evaluations,
15 export members/three VM candidates, training-only weights, fixed validation
and interrupted resume. Smaller-size artifacts remain local diagnostics.
All 66 prior run files match the preservation checkpoint.
**No new real-flight run or quality result, VM transfer, publication, commit
or push**.
See [December 7 worklog](interactions/2026-12-07.md).

## Read-only Copilot handoff verification — 6 December 2026 — José Nuno Monsanto

The handoff's branch and HEAD match live Git: `feat/model-training-configuration`
at `1f698fa3d81104e873f05bff70f0c7fc65ffc73a`. The existing worktree remains
dirty (29 modified tracked paths, 123 untracked paths at inspection), with no
staged changes or nonstandard index flags. Both `artifacts/staged-full-2026-12-06`
and `artifacts/compact-full-2026-12-06` exist; artifact contents were not opened.

Read-only inspection of [the compact guide](../model-development/COMPACT_SEARCH.md),
[the completed report](../model-development/experiments/2026-12-06-compact/REPORT.md),
[`compact.json`](../../configs/training/compact.json), [compact search](../../laia_flights/training/compact.py),
[sampling](../../laia_flights/training/compact_data.py) and [finalist export](../../scripts/training/local_finalists.py)
confirms the described source path: 48 full-information encoding recipes, three
training-only imbalance policies, 2022-only recipe selection, frozen selection
before 2023 validation outcomes are sampled, and Q4 rejection. Cache/resume identity
and weighted accelerator retry protections were verified in source/tests by
inspection. No tests were run in this interaction; the previously reported 906
passes and 22 skips remain implementation-stage evidence.

Still unresolved: the acceptable severe-alert precision/recall and accuracy
trade-off, any probability calibration/decision threshold, and whether the current
validation-selected candidates meet a quality bar for transfer or publication.
Severe precision remains about 12%; 2023 results have informed repeated selection,
and Q4 was not used in this comparison. No new experiment or implementation is
authorized until the requester supplies a specific next request. Read-only
checkpoint: [interaction log](interactions/2026-12-06.md),
[file inventory](snapshots/2026-12-06-copilot-handoff-233208-files.tsv),
[Git state](snapshots/2026-12-06-copilot-handoff-233208-git.txt).

## Completed compact study — 6 December 2026 — José Nuno Monsanto

José Nuno Monsanto executed artifacts/compact-full-2026-12-06. Verified end-to-end
complete2026-12-06T22:49:44.467759+00:00; started22:21:58.049655 (journal27m46.42s).
975CPUfits(960evaluatedfolds+15finalrefits),15validationevaluations,991complete
ledger tasks,onecompleted session,SQLitequick_checkok; no failedfolds/restarts.
Both old/new full15-model and selected-only3-model bundles passcontracts/hashes
withoutpredictordeserialization. Newbundleid db48515ba8d48e36d6824b0881114ad6c3756530a6161883a5fbd91e64a0a67f.

Five-seed means oldstaged→compact:
- RFmacroF1.339887→.370414;severerecall4.03%→49.22%(+45.19pp).
- XGB.336346→.379397;3.58%→40.66%(+37.09pp).
- LGB.337046→.374122;3.71%→39.07%(+35.36pp).
SelectedRFseed43:macroF1.371433/severerecall49.01%;XGB42:.379397/40.66%;
LGB42:.374122/39.07%. RFclass_balanced49998rows(16666/class);boostersclass_weighted
50000naturalrows(39511on/7025moderate/3464severe). Chosenencodings RFcycliccalendar/
numericclocks;XGBnumericcalendar/cyclicwholeclocks;LGBnumericcalendar/categorical
departure/cyclicwholearrival. Exactparameters/all15seeds/hashesstoredinreport.

Natural2023validation has10000rows(7793on/1452moderate/755severe). Archivecontents
all21/SHA256,sortediterator+samplersource,featurecontract,seed42/cap10000 andnumeric/
boosterPythonlibraryversions matchpreviousrun; supports confirmed. Thussamevalidation
sample followsdeterministically; independentper-flight IDsnotarchived. Source/runtime
identitiesdifferonlyasexpectedfornewimplementation; multipletraininginterventions
changed,so noisolatedcausalclaim. FiveSDreflectclassifiernotdatauncertainty;boosters
identicalacross5seedsnotzerogeneralizationuncertainty.

Improvementcomeswithsevereprecision~11.7–12.1%(~88%severealertsnot severe),accuracy
~50.8–52.7%instead~73–74%. Anydelayrecall~63–68%,precision~29–30%. SevereAP~.132
versus~.094–.099previous(prevalence.0755);probabilitycalibrationstilllimited. No
approvedoperatingpoint/qualityfloor, no demonstrationoverfittingeliminated; Q4not
usedinthisstudy/comparison. Currentcandidatequalityremainstobejudgedbeforetransfer.

READMEand10relevantguidesupdated;new7evidence/reportfilesunder
[completed comparison](../model-development/experiments/2026-12-06-compact/REPORT.md).
Arithmetic/mean-SD/selectedmatrixmetric/JSON/CSV/linkchecksandbundleverifierspassed.
No code/config/model edits,training/inference rerun,VMtransfer/MLflowpublication,
commit/push. Originalfrozenfilescheckpointunchanged. Pipeline906-testsoftwareevidence
isfromimplementationtask,not a newtestexecutionhere. CompactpeakRSSnotmeasured;
observedjournalelapsed10.8%shorterthanold31m07.70s,fitcount76.8%lower.


## Compact encoding/imbalance pipeline — implementation-stage snapshot — José Nuno Monsanto

Current notebook default: `configs/training/compact.json`, protocol `compact`.
Keeps all8predeparture sources/5identity predictors and calendar/bothclock quantities;
48groupedencodingrecipes, noyear or PCA/LDA predictor projections. Threepolicies:
natural/unweighted, same-natural/inverse-frequency trainingweights, andunique
class-balanced reservoirs drawnfromeachwindow's full eligible rawtrainingpool.
Holdouts/2023staynatural; 2023outcomes sampledonlyafterselection.json freezeswinners.
Two2022windows: April1–July15→July16–31; July1–October15→October16–31.
Defaults10kactualtraining/5kholdout perwindow,50kfinal2022training(49998balanced),
10kshared2023validation. Actualsupports/sha persist; rareclassquota downsamples
otherreservoirs uniformly (notprefixes), no duplication/synthesis.

CPUupperbound975fits:864screen+96grid+15final;495candidate/fidelityevaluations,
15validationinference. Top2encoding/policy pairs/family get8settingregularizationgrid;
retain screened baselines ifgrid regresses. Familywinner chosenon2022twowindows;
finalseeds42–46sharefixedtrainingpopulations. All15weights retained; version3
selected-onlyVMbundle exports3validationselectedartifacts. Fullperclassreports,
confusionmatrices/AP/AUC/logloss/trainingcounts persisted and verified. Existing
cache/source-runtimeidentity/resume/parentjournal/spawnedCPUadmission retained;
weightedboosterGPUCPUretry preservesrowweights,autoGPUworstcasecap1625.
Historicalbaseline/exhaustive/stagedconfigsandfrozenbytespreserved.

Notebook descriptivecells/outputs preserved; newtraining-onlyPCA/LDA diagnostic
cell capped1000rows, no modelselection influence. README nowdocuments baseline,
rankedtopkversusinfeasiblecombinatorialstudy, measuredstagedrun/diagnosis andcompact
rationale. Yearconstantjustifiesomission; overfit/imbalance/LDAconcentration are
observedassociation/plausiblecontributors, notproofofoneisolatedcauseorPCAfailure.
[Current guide](../model-development/COMPACT_SEARCH.md).

Finalfullsuite906passed22skipped3knownQDAwarnings248.23s;ruffwholetreepassed,
mypy66sourcefilespassed,9schema/semanticconfigspassed,oldfrozencontractpassed,
notebookcompile/preservedoutputs andactualPCA/LDAplot+JSONsmokepassed. Tests cover
all3families,5seedlocalruns/3candidatehandoff, balancingweights/labels, chronology,
resume/interruption/parallelism/GPUretry andsparsequotauniformity. Installedexisting
pinnedMatplotlib3.10.7 into/tmptrainingvenv(afterapprovedPyPIaccess) fornotebooksmoke;
requirementsunchanged. No realcompactBTSexperiment/GPUbenchmark/VMtransfer/MLflow
publication/commit/push. Newqualityandruntime remainunmeasured;prior45–90minplanning
rangeisnotverified. Existingweakrealcandidatesremainlocalpendingnewstudy.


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

## Local sync checkpoint — 2026-12-06 — jnmonsanto

Fetched `origin`, fast-forwarded local `main` to `b341b4c`, and created local
`feat/model-training-configuration` at `origin/develop` (`2993b54`). The fetched
commits changed no files compared with the prior local HEAD. Pre-existing
uncommitted documentation records remain in the worktree. This is a local Git
observation, not evidence of deployment or newly implemented training work.
See the [interaction record](interactions/2026-12-06.md).

## v4 monitoring cutover progress — 2026-11-25 — brunodu

VM3 runs the v4 central monitoring service from release `20261125-ccb85f0` with
image `sha256:0dc2d281…` and a fresh v4 ledger (v3 backup verified and kept);
nginx accepts 16m. The same image is loaded on VM2, but VM2 still runs the old
shipper, v3 spool and v3 API, so leaderboard-format requests are still rejected in
production. VM2's cutover and the production release wait for the finalist bundle
(CI `finalist-contract` and Delivery currently fail without `configs/finalists/`),
a successful Staging run and PR #38. Progress and commands:
[v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md),
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard follow-ups and pipeline state — 2026-11-24T23:41:52+00:00 — brunodu

`develop` and `main` are both at `039746a` (PR #37 from dtoandre, merged directly
into `main` by jnmonsanto, carrying PR #36). Production is unchanged: the
Deployment stopped at "Find staged release", and Delivery currently fails because
the training runner lacks `git-lfs` (`lfs: true` in `2_delivery.yml`). PR #36's
serving code passed Staging on VM1. Branch `fix/leaderboard-review-followups`
(commit `3a3bdd1`, merge with develop `f321264`) fixes the post-merge review
findings and adds the [v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md);
local validation on the merged tree: 771 passed / 24 skipped, ruff and mypy clean,
promtool rules and tests pass. The v4 monitoring image still has to be built and
loaded by hand on VM3 and VM2 before any production release. Details:
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard contract — 2026-11-24T20:40:09+00:00 — brunodu

`develop` is at `9088ba1` (PR #35, warning-only promotion comparison, merged
2026-11-24). Branch `feat/leaderboard-contract` holds uncommitted work awaiting
commit approval: `/classify` accepts the course leaderboard envelope
(`request_id`, `mode`; up to 2,000 rows and 8 MiB) with per-row `on_time`
fallback; new `/labels` callback joins outcomes by mode, external request ID
and position; monitoring ledger schema v4 (mode, source request ID, outcomes,
fallback flags) with a separate label cursor through VM2 → VM3 `/ingest`;
mode-aware retention (sandbox 24 h, live/manual 30 days), cached reports
(live 3-day model window, sandbox 1 h, 1-day label grace, label-delay
p50/p95), Grafana mode filter and fallback ratio, report-stale alert. Local
validation: full pytest 762 passed / 23 skipped, ruff and mypy clean; Codex
reports promtool and the isolated Docker acceptance passed. Not deployed; the
first v4 release needs ledger reinitialization (see
[runbook](../monitoring/1_LOCAL_MONITORING.md)). Open items:
[OPEN_FINDINGS](OPEN_FINDINGS.md). Scope snapshot:
[2026-11-24-leaderboard-commit-prep-files.tsv](snapshots/2026-11-24-leaderboard-commit-prep-files.tsv).

## Commit preparation synchronization — 2026-11-09T01:46:00+00:00 — jnmonsanto

Memory re-synchronized after the LNCS report (`docs/report/`) and the earlier
01:20 refresh; no source change since. Live observation: branch
`docs/intermediate-delivery-report`, HEAD and `origin/develop`
`760b4a3f603b388f560fcd5fc72070bf64a7f0ec`, 55 modified and 25 untracked paths,
nothing staged. A single conventional commit of the reviewed work (63 non-memory
paths plus memory records) is awaiting explicit approval of its message and scope;
nothing is committed or pushed yet. Scope snapshot:
[2026-11-09-commit-prep-files.tsv](snapshots/2026-11-09-commit-prep-files.tsv).
Interaction log: [2026-11-09](interactions/2026-11-09.md). Latest validation remains
738 passed, 21 skipped, 12 notebook tests deselected (known saved-output assertion);
no tests were rerun in this sync.

## Verified memory refresh — 9 November 2026 — jnmonsanto

Current source and all latest available records reconciled; see
[full refresh](REFRESH_2026-11-09.md). This section supersedes older configuration
names/counts and pending roster status below; original histories are preserved.

- `baseline_delivery.json`: **45 procedures,135 runs,676 fits**; logistic,3date ×
  3clock × robust ×5representations,3seeds,no grid,**notebook selector disabled**.
- `delivery.json`: expanded logistic grid,**selector enabled**,480procedures/
  2400runs/**498073fits**,1320256association tests; workload not commissioned.
- Notebook has training-only encoding diagnostics and policy export; shared
  selector scores source effects/stability, and training recomputes top-k rankings
  fold-locally. Pinned artifact contract matches current feature configuration.
- Eight candidate source groups include scheduled arrival. Selector-enabled mode
  requires all8 and empty drop_sources; disabled mode allows explicit exclusions.
  Serving follows the exact fitted selected subset, ignores extras and400s missing
  required fields. Old models are not reconfigured by source edits.
- All five configs explicitly set feature_selection.enabled; four enable the
  pinned export, baseline deliberately defers it. Hosted LAIA_TRAINING_CONFIG
  remains **user-reported delivery.json**, not independently verified here.
- README now covers formulas, config/pipeline variables and phases; all four
  roster number/class values are confirmed in latest original records/README.
- Latest recorded regression **738passed21skipped12notebook-tests-deselected**;
  no new tests run. Notebook retains outputs in8code cells, so empty-output test
  limitation persists. README validation text still leads with older731 result.
- Local branch docs/intermediate-delivery-report at760b4a3,55tracked dirty paths
  at intake plus selector additions; staging empty/flags preserved. No fetch,
  remote verification, source changes, commit, push or deployment in refresh.
- Nov9 events recorded inside Nov8 log now have chronology links; summary-only
  incoming final replies remain explicit gaps, not reconstructed transcripts.


## Baseline consumes exported selector policy — 2026-11-08T23:19:16+00:00 — jnmonsanto

The user-approved baseline now pins the exact notebook export preserved at
`configs/training/policies/feature-selection-policy.json`. Original export and
preserved artifact share SHA256
`ccece420f76860c0faff71397ad3776c4e00974d9068fce1c59f889c9b2ded59`.
The full grid/seeds remain; 240 fixed and 240 selector procedures require
2,400 seed/procedure runs, up to 498,073 fits and 1,320,256 association tests.
These are admitted computational ceilings, not measured runtime certification.
Both research and explicitly pinned Delivery dry-runs passed. Subsequent
directly affected regression batches: 56 passed and 15 passed; Ruff and
whitespace passed. No large training, commit, push, hosted setting or VM change.
Repository remains dirty with prior work preserved.

## Fold-local source-selection design implemented — 2026-11-08 — jnmonsanto

The expressly approved three-stage source-selection design is implemented
locally. Shared scoring uses η²H for numeric sources and bias-corrected
Cramér’s V for categorical sources, pairs cyclic effects before logical-source
averaging, assigns within-family midrank points, and applies block-level
stability scoring. Four date-only chronological blocks share one balanced
without-replacement row sample across all sources/encodings. There are no
minimum-support gates beyond mathematical validity; sparse-cell warnings do
not gate admission.

Selection is opt-in. The notebook exports a versioned policy artifact; training
requires explicit compatible admission, recomputes scores only within each
inner training split, jointly searches top-1…8 and model parameters, uses
macro-F1/delay precision/severe recall/source-count/canonical-ID tie breaks,
then rescoring occurs on outer training and development-only final refit.
Frozen Q4 is inference-only. Selector counterparts retain original candidates;
budgets account for expanded fits and association tests. Delivery requires an
explicit pinned policy path and verifies the selected feature identity.
MLflow logs policy and selection evidence.

Focused related regression completed: 244 passed, one notebook saved-output
assertion intentionally deselected in the broad pass; the assertion also
fails when run alone because the notebook retains pre-existing saved outputs.
Ruff, mypy (28 source files), and `git diff --check` pass. No full repository
suite, real BTS training, hosted workflow, VM operation, or Q4 tuning occurred.
See [feature-selection guide](../model-development/0_CONFIGURABLE_TRAINING.md),
[daily interaction evidence](interactions/2026-11-08.md), and
[scoped final hash snapshot](snapshots/2026-11-08-feature-selection-final-files.tsv).
No commit, push, or GitHub mutation.

## Descriptive encoding diagnostics added — 2026-11-08 — jnmonsanto

Notebook section 3a now compares four date/three clock encodings on shared
training rows, with examples/cardinalities/dimension estimates/association
diagnostics and separate encoding-diagnostics.json export. Boundary probes
verify CSV conversion (API numeric strings remain rejected), midnight, leap
days, actual month lengths, unit-circle pairs and ordinal-day origin.
Validated exact cell on first 2000 eligible real 2022 records, explicitly not
the default reservoir; twelve recipes passed, no model fitting or future labels.
Notebook schema/all code syntax, editor diagnostics and scoped whitespace pass.
Original notebook cells/outputs retained; rerun all cells for a consistent new
full notebook evidence run. README/usage describe new section. Local only.

## Intermediate-delivery documentation branch — 2026-11-08 — jnmonsanto

Created and checked out local `docs/intermediate-delivery-report` from verified
live/current `origin/develop` at `760b4a3f603b388f560fcd5fc72070bf64a7f0ec`.
Requester intends README revision and intermediate-delivery report based on
existing evidence; no README/report edits performed yet. No commit, push or PR.
Prior c2105c7 publication verified in available chat evidence and backfilled;
other contributors' records retained without claiming their pending outcomes.
Checkout clean at branch creation; mandatory memory updates now uncommitted.

## Merged branch publication approved — 2026-11-08 — jnmonsanto

User approved staging all three pending memory files, commit
`docs(memory): record develop merge and branch reconciliation`, then normal
push of codex/mlflow-actions to same-name origin branch. Includes existing
merge feca040; no source changes, PR, force-push or protected-branch mutation.
Commit/push pending at cutoff; successful verification deferred for backfill.

## Develop merged into task branch locally — 2026-11-08 — jnmonsanto

Approved local merge `feca040b057ea7fcf6eb32f585307957ec90b1e6` on
`codex/mlflow-actions`, parents `e600df3` and `2acf668`. Exact message:
`chore(sync): merge develop into codex/mlflow-actions`, no coauthor.
Committed tree unchanged; develop ancestry fully included (2 ahead/0 behind).
No push. Pending interaction log preserved byte-for-byte during merge;
ordinary post-merge memory records remain uncommitted. No source changes.

## Memory follow-up commit/push approved — 2026-11-08 — jnmonsanto

Current checkout `codex/mlflow-actions`, after expressly requested switch with
all pending memory edits preserved. User approved the preceding draft message
by requesting commit and push at 03:59. Scope: this state, interaction index,
and November 8 daily log only. Local/live remote tip both `9fe1d45` at preflight.
No source changes, PR, merge or force-push. Follow-up commit and push pending
at logging cutoff; successful outcome will be backfilled next interaction.

## Branch synchronization observed — 2026-11-08 — jnmonsanto

At 03:52 interaction, live remote SHA comparison confirms all eight local
branches equal their same-name origin branches. `main` and `develop` both point
to `2acf66893ba1005b0fad9521f02e2c15cb165061`. Local Git history identifies
that commit as merge of PR #27 from codex/mlflow-actions; that branch's
`9fe1d45` tip is an ancestor, with develop four commits ahead and none behind.
Checkout is now develop, changed outside this assistant's actions; no switch,
fetch, merge, commit or push performed in this interaction.
Previous approved memory commit/push succeeded at 9fe1d45; deferred evidence
and exact reply are now backfilled. Working tree clean at intake, then ordinary
memory recording introduces local documentation changes.

## Replacement commit verified locally — 2026-11-08 — jnmonsanto

HEAD verified as `e26d696702385860189c4d8f4c11b61b34d142ff` on
`codex/mlflow-actions`. All 318 approved changed/nonignored paths were committed
with the previous message, without a Copilot trailer. No push or PR performed.
Checkout was clean before this interaction's mandatory memory backfill; this
record and the daily log now introduce ordinary local documentation changes.
The pending-cutoff sections below are historical intentions, not current status.

## Approved replacement commit pending — 2026-11-08 — jnmonsanto

Prior local commit3c48d7ea5dec318555935a224616ecfe2b0433b7 succeeded and was not
pushed. User now approved replacing it by soft reset to its parent and a single
commit containing all318reviewed changed/nonignored paths, including20earlier
excluded records/checkpoints and current backfill/state updates. Same exact
Conventional Commit message, no Copilot coauthor, local only. No data/environment/
credential force-add. New commit outcome pending at cutoff.

## Approved local commit pending — 2026-11-08 — jnmonsanto

Requester approved exact comprehensive Conventional Commit after removing
Copilot coauthor trailer.298reviewed paths included,20older unrelated records/
checkpoints retained dirty. Branch codex/mlflow-actions; no push/PR authorized.
Full local regression716passed21skipped, repository Ruff/mypy passed.
Commit outcome is pending at logging cutoff; do not infer a hash or publication.

## Delivery best-of-family Q4 selection — 2026-11-08 — jnmonsanto

Explicit user change supersedes prior no-Q4-selection policy. Development
chronological validation chooses each configured family's best complete eligible
recipe; all champions get development-only final search/refit before Q4 labels.
Full eligible October–December2023 then selects among frozen finalists by
macro-F1/delay precision/severe recall/name. No Q4 fitting or retuning.
Q4 is selection/validation, historically inspected, not independent final testing.
Baseline and bounded Delivery config declare `q4_comparison:{"seed":42}` without
`max_rows` (full Q4); a positive optional cap selects one shared reservoir.
Baseline remains logistic-only240procedures60010fits plus full-Q4 inference.
118affected synthetic training/workflow/smoke/MLflow tests passed; lint/types/
workflow YAML+Bash/schema/dry-run checks passed. All local/uncommitted; actual
Q4 workload, VM capacity, remote publication/registry/Staging unverified.

## Unified predictor selection — 2026-11-08 — jnmonsanto

Scheduled arrival now uses the same `drop_sources` mechanism as all other
predictor groups. Removed the separate training `include_arrival` key, factor,
candidate setting/name segment and builder argument. Generated recipes include
arrival by default; shipped no-arrival examples explicitly drop `CRS_ARR_TIME`
to preserve their prior behavior. Full-feature baseline retains240procedures/
60010fits.146 targeted synthetic tests passed; lint and editor diagnostics passed.
Real expanded training/deployment not run. All work remains local/uncommitted.

## Baseline expansion — 2026-11-08 — jnmonsanto

Supersedes prior1501-fit baseline below: logistic C[.1,1,10] nested grid,
all4scalers,scheduled arrival always enabled,all date/clock/projection choices
and5seeds retained.240procedures1200seed-runs60010max fits. Exact regression,
Delivery dry-run/schema/lint/editor checks passed. Real VM time/RAM unmeasured;
existing90minute workflow unchanged,not certified for expanded workload.

## Requested baseline Delivery config — 2026-11-08 — jnmonsanto

[baseline_delivery.json](../../configs/training/baseline_delivery.json) admits
logistic/all4date/all3clock/5projection choices,5seeds,robust/noarrival/fixed params,
macro-F1 ranking/delay precision reporting,explicit empty minima,one winner export.
60procedures300seed-runs1501fits. Delivery dry-run/schema and22synthetic Delivery
tests passed. GitHub selection/real workload/MLflow registration/Staging not run;
current reviewed PR merge/develop-push chain required,not unmerged PR deployment.

## Notebook path update — 2026-11-08 — jnmonsanto

Current notebook: [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Renamed to describe training-only descriptive feature analysis, not baseline
training. README/docs/tests/self-hash references updated. Historical names in
prior state/log/snapshot entries below are retained as evidence, not current paths.

## Latest local update — Stage7, 2026-11-08 — jnmonsanto

Stages1–6 implementation locally validated; Stage7 commissioning/resource/evidence
plan and exact safe commit proposal/path scope complete. New docs:
[commissioning](../cicd/UNIFIED_TRAINING_COMMISSIONING.md),
[proposal](../planning/UNIFIED_TRAINING_COMMIT_PROPOSAL.md).
Fresh no-data dry-runs delivery26/unified925/logistic-grid900/all-model1751 fits.
Earlier software688/21 skipped, actual serving14/training1/localhost MLflow2
retained; documentation-only stage does not rerun those tests or real BTS.
Explicit empty minima are allowed per requester; not80%-precision certification.
No current-VM/GitHub/release-capacity claim; main push automatically deploys under
existing source. Separate authorization gates remain for remote publication/
configuration and each commit/push/PR/VM operation.
Existing task branch/local origin/develop0eff0c4 snapshot unchanged,no fetch,
index empty,dirty unrelated/older records preserved. This supersedes Stage6's
pending-Stage7 heading below, not historical evidence.

## Latest local update — Stage6, 2026-11-08 — jnmonsanto

[Configurable Delivery](../cicd/CONFIGURABLE_DELIVERY.md) is implemented locally:
required LAIA_TRAINING_CONFIG selects reviewed export-enabled JSON; shared
multi-seed/nested/fixed engine selects one complete aggregate winner and packages
exact registered bytes. Requester explicitly allows empty minima/below80% delay
precision; configured thresholds still gate. Staging binds model/config/image/
source/version before alias approval. All14 CPU models verified in actual nonroot
serving image; actual isolated training image validates schema/MLflow/model imports.
Native libgomp1 included; job images cleaned. Old frozen trainer is a regression
reference, not Delivery policy; local frozen model config and notebook unchanged.
Final software688/21 opt-in skipped; actual runtime14,training1,localhost MLflow2
passed,static/workflow checks passed. No real BTS/VM/remote/Git write. Stage7
commissioning/commit proposal remains gated. Publication/config variable not set.

## Latest local update — Stage 5, 2026-11-08 — jnmonsanto

[Stage5](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-5-completed-locally--8-november-2026)
is complete. [Notebook guide](../feature-engineering/FEATURE_ONLY_NOTEBOOK.md):
train-only descriptive feature evidence, missingness/availability/distributions/
associations/redundancy/subgroup support and optional manual raw shortlist.
No model/encoding/scaler/PCA/LDA tournament or validation fit in the notebook.
Obsolete engines/plots and four temporary import exports retired; durable legacy
fitted-class compatibility preserved. Frozen Delivery unchanged via dedicated
exact-fit helper. Default development sampler unchanged; train-only notebook
withholds future labels before eligibility. Tagged schema matches ordinal source.
Final full suite663 passed/6 skipped, actual localhost MLflow2 passed, lint/type/
schemas/editor checks passed. Synthetic notebook execution only; no new real BTS
study/winner claim, image build, VM/remote/Git write. Stage6 integration awaits
approval. See [scoped checkpoint](snapshots/2026-11-08-stage5-features.tsv).

## Latest local update — Stage 4, 2026-11-08 — jnmonsanto

[Stage 4](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-4-completed-locally--8-november-2026)
completed locally: contextual library/script/test packages, `configs/training/`,
recursive runtime copies and active command/workflow/lineage references.
[Actual layout](../planning/CONTEXTUAL_REPOSITORY_LAYOUT.md) records durable
serialized-class exports and temporary notebook exports. Five exact approved
Iris-only files retired, including separately approved root `test_api.py`.
Final full suite **640 passed/6 opt-in skipped**; both relocated actual localhost
MLflow tests passed, plus lint/type/schema/workflow validation. Notebook unchanged;
no real-data rerun, VM operation, image build, external write, commit or push.
Frozen Delivery remains unchanged. Stage 5 notebook rewrite and Stage 6
selectable-model Delivery/runtime admission still require separate approval.

The sections below are historical checkpoints; old flat paths describe their
then-current layout, not supported current commands.

## Latest local update — Stage 3, 2026-11-08 — jnmonsanto

[Stage 3](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-3-completed-locally--8-november-2026)
is complete locally. Shared `training.py` executes fixed/nested chronological
grids, all-seed aggregate ranking, optional explicitly configured minima, budget
preflight, one independently seeded final search/refit and optional exact MLflow
registration. Research CLI delegates to it; frozen Delivery only reuses unchanged
fold/metric helpers and retains its fixed logistic policy.

Full Python 3.10 suite 631 passed/6 opt-in skipped; focused tests120 passed;
real temporary localhost MLflow winner/checksum/config-hash evidence and frozen
Staging-alias regression passed. Ruff/mypy/schemas/dependency checks passed.
No new real-flight quality study, VM/container/remote operation, commit/push,
move/delete or notebook rewrite. Task branch codex/mlflow-actions, HEAD unchanged
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, no staged files/non-H index flags
at checkpoint. Existing dirty work retained. Next gate: separately approved Stage 4.
See [training guide](../model-development/CONFIGURABLE_TRAINING.md).

## Latest local update — Stage 2, 2026-11-07 — jnmonsanto

Approved [unified-training Stage 2](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-2-completed-locally--7-november-2026)
is implemented locally: 14 model families, distinct Gaussian/Fisher LDA,
CPU LightGBM, sampling seed counts, fixed classifier/final-refit seeds, and
declarative per-model grids. Existing runner rejects enabled grids until Stage 3;
it does not silently ignore search. Optional research exports apply final-refit
classifier seed. Shared pinned CPU dependencies installed/validated locally, not
verified in VM/container runtime.

Full suite 606 passed/5 opt-in skipped; final inference-thread change subsequently
passed 75 affected tests. Ruff, mypy, schemas and dependency consistency passed.
No new real BTS study, remote operation, commit/push, notebook rewrite, move/delete
or Delivery-policy change. Branch `codex/mlflow-actions`, unchanged HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; existing dirty work preserved, zero staged,
no non-H index flags at observed checkpoint. See daily log for failures/corrections.
Next authorized gate is not yet approved: Stage 3 engine/search/MLflow adapter.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Recorded 2026-10-20, Europe/Lisbon. Setup requester: **José Nuno Monsanto**, confirmed in chat. This is a dated handoff, not live status.

## Purpose, people and scope

Group 6, Advanced Artificial Intelligence Laboratory, 2026–2027. The roster in `docs/assignment/groups_v2.pdf` lists José Nuno Monsanto, André Silva, Bruno Su Du and Miguel Santos. Git on this workstation reports `José Carvalho`; do not use that configuration to override José Nuno Monsanto's confirmed identifying name. GitHub usernames for all members have not been verified in this setup.

The new Codex project is intended to be centered solely on this repository root (original local path `/mnt/Data/LAIA/Project`) and its code and docs. The parent `/mnt/Data/LAIA` also contains practical/lecture/topic materials, which are outside the new project's scope. Do not depend on parent-only files without explicitly importing authorized evidence.

Current remote: `git@github.com:LAIA-Project/LAIA.git`; branch `develop`, tracking `origin/develop`. Successful SSH clone occurred in this visible chat. GitHub plugin access was initially denied (404), then succeeded after the user's retry. HTTPS local clone failed first on network restrictions and then missing local credentials; SSH worked after network approval. No commits or pushes were made by the assistant. No repository settings, PRs, issues, VM state or external application state were changed.

## Assignment requirements

Source: `docs/assignment/mlops_project_flight.v1.1.pdf`, updated 12 October 2026. The planning annotation PDF yields the same extracted text; extraction emitted a damaged-stream warning for that copy. Subsequent visual inspection of all eight annotated pages confirmed highlights on key requirements/deliverables and grading, plus the architecture diagram; no additional requirement was inferred from highlight color. Use the clean assignment for requirements.

- Train/develop/validate on 2022–2023 BTS domestic Reporting Carrier On-Time Performance flight data. Future years are reserved for centralized evaluation. Exclude cancelled/diverted flights and missing/invalid recorded arrival delay.
- Only pre-scheduled-departure information is legal as a predictor. Arrival delay is supervision; actual departure/arrival operations and delay causes are not predictor inputs.
- Arrival delay <15 → `on_time`; 15–<60 → `moderate_delay`; ≥60 → `severe_delay`. Preserve early arrivals and exact boundaries.
- Required batch endpoint `/classify`: JSON `instances` array of raw BTS-named flight records; response `classifications` array of these strings in input order. Meaningful validation errors and unseen-category robustness are required. FastAPI is an example, not mandated.
- GitHub/GitHub Actions, automated tests/training, Docker packaging/deployment, reproducible preprocessing, MLflow or equivalent experiment/model tracking and promotion evidence.
- Delayed-label overall and subgroup performance, particularly operating airline and origin airport; input/performance drift and demonstrated alerting.
- At least two VMs; recommended project plan uses three. DVC and continuous training are optional bonuses, not prerequisites to core completion.
- Checkpoint **10 November 2026** (5%): baseline, code/experiment versioning, automation, containerized training/serving and endpoint registration. Final **11 December 2026** (95%): full system, monitoring/drift, technical report, self- and peer-assessment. Five core evaluation dimensions carry 20% each; optional bonus up to +10%; the stated passing minimum is 35%.
- Every member must demonstrate contribution and understand the whole project; merely copying a baseline or citing an AI as justification is insufficient.

## Implemented source versus plans

The checked-out source is a minimal Iris example: Flask `/predict` and `/predict_batch`, logistic-regression training on `load_iris`, a tracked joblib model, and two light API tests. It does not yet implement flight data, `/classify`, data normalization/eligibility, temporal evaluation, MLflow, DVC, durable prediction records or monitoring.

Four checked-in workflows provide CI on develop, trusted push-derived delivery on a training runner, staging smoke checks and main/manual production rollout using image digests and checksum-chained JSON records. This is source behavior, not verified execution. Deployment matches staged artifacts by source tree hash. See inventory for exact files and limitations. Older tutorial reviews describe a different upstream repository, not the current local files.

There is no lockfile, `.gitignore`, `.dockerignore`, Compose deployment definition, shared `src/flight_delay` package, dataset or verified report output in the initial checkout. Do not create missing implementation structures without an express request.

## Existing planning direction (not implementation proof)

`docs/feature-engineering/DATASET_PLAN.md`: acquire 24 monthly partitions, all geography, immutable source snapshots and checksums; recommended compact 19-column acquisition distinguishes eight predictor candidates, three label/eligibility fields and eight identity/audit fields. Predictor count differs from download count. Validate actual headers and evaluator fields before freezing schema.

`docs/planning/IMPLEMENTATION_PLAN.md`: expanding chronological development folds through September 2023; protected October–December 2023 holdout; dummy/logistic baseline then bounded LightGBM challenger; macro-F1, severe-class PR/recall and subgroup support, probability-based ROC/PR with fixed class order; fold-contained preprocessing/EDA/selection/PCA/LDA, no leakage. Refit for deployment is distinct from the independently evaluated model. Shared predictor must give identical offline/API and single/batch results.

`docs/cicd/implementation_plan_cicd.md`: four conceptual stages, trusted handoffs and original-source identity, immutable release manifests and image/model versions, actual staging, persistent production, fail-closed required checks, controlled rollout/rollback, delayed-label records and monitoring. Many target paths and names are proposals and differ from this checkout.

## Infrastructure inventory and limitations

Source: `docs/vm/VM-configs.md`; all Ubuntu Server 22.04, documented allocation, not a new live-host inspection.

| Role | Host | IP | vCPU / RAM / disk |
| --- | --- | --- | --- |
| VM1 training, MLflow/data and staging | laia-dev | 10.17.0.202 | 6 / 8 GiB / 50 GB |
| VM2 production and durable event spool | laia-prod | 10.17.0.230 | 2 / 4 GiB / 25 GB |
| VM3 monitoring/events/labels | laia-monitor | 10.17.0.166 | 2 / 4 GiB / 25 GB |

VM3 disk name is `laia-monitoring`, distinct from hostname. Three VMs are not high availability. Staging should match the production application envelope, not consume all VM1 resources. Documented initial training cap is 4 CPUs/~4 GiB with training paused during staging. These are proposed bounds, not benchmark evidence. Runner labels route jobs but do not secure them; Docker socket access is effectively host-root access.

The runbooks report previously configured SSH accounts, but this setup did not connect to hosts. Actual deployment, protections, runner registration/health, MLflow, backups, evaluator route, TLS and DNS remain unverified here. The two consolidated VM configuration sheets are byte-identical. `VM1_runner_setup.md` contradicts VM2's inventory IP and references absent diagnostic workflows; read `OPEN_FINDINGS.md` before using it.

## Meeting context

Original minutes: `docs/meetings/Ata Reunião 1 10 13.txt` (13 October, year inferred from project context). They discuss 2 versus 3 VMs: three preferred, start with the professor's two-VM pipeline and expand if needed. This differs from later three-VM recommended plans; retain chronology instead of claiming unanimous final provisioning proof.

Recorded preferences: André and José on feature engineering/initial models; Bruno on GitHub; Miguel on server configuration. André and Bruno tasked with obtaining GitHub student benefits. Weekly short meeting: Tuesday 21:15, approximately 15 minutes; original note has no explicit timezone (Europe/Lisbon is the working project timezone). These are meeting-record assignments/preferences, not verified completed work or permanent ownership.

## Next handoff

### Team onboarding update — 2026-10-20

José Nuno Monsanto requested a root README for Docker operation and shared AI workflow. `README.md` now documents an explicit six-file tar build context (to exclude local docs/secrets), container-local Iris training/startup, demo requests and cleanup, current pipeline behavior, and AI instruction/memory onboarding. No Docker build, test, training or deployment was executed to write it; commands were checked structurally and against source/official Docker docs.

New standing team policy: no direct commits/pushes on develop; use a task branch from up-to-date develop and a PR back into develop, with at least one other team member's approval and required checks. AGENTS now records this rule. Each commit, push, remote write, PR and merge still requires its specific express authorization; the request to encourage agent-assisted commits does not authorize a commit now. GitHub enforcement/settings remain unverified and unchanged. Do not merge every branch automatically in the name of memory synchronization. Preserve all contributors' interaction records and consolidate the chronological index at synchronization boundaries.

Read root `AGENTS.md` and `docs/MEMORY_RULES.md` first. Identify the active user. Refresh live status/file monitoring; use the inventory to load relevant sources only. Resolve/document the existing discrepancies before executing runbooks. Current request authorizes documentation/memory setup only. Nothing is staged, committed, pushed or published by this setup. Preserve the existing credential file; never include its value in records or indiscriminate Git/build operations.

### Commit convention — 2026-10-20T17:21:41+01:00

José Nuno Monsanto requested that every commit follow Conventional Commits. README now requires the format, gives examples and breaking-change notation, and covers merge/squash messages. Documentation only; no enforcement tooling or commit created.

### Commit proposal approval example — 2026-10-20T17:23:58+01:00

José Nuno Monsanto requested a README example for proposing a Conventional Commit covering work since the last commit, showing the message, awaiting approval, revising on feedback, then committing and pushing only within that approval. README includes the verbatim request and clarifies file/branch/destination review, preservation of unrelated work, and independent PR/merge authorization. This documentation request did not authorize an actual commit or push.

### Standing commit rules promoted to AGENTS — 2026-10-20T17:26:11+01:00

At José Nuno Monsanto’s request, root AGENTS.md now makes Conventional Commits (including merge/squash) and the proposal/approval/revision workflow explicit standing agent instructions. Both commit and push require approval within their expressly requested scope. README remains the user-facing example; memory retains provenance. No commit/push authorized or performed.

### Required README reading — 2026-10-20T17:27:03+01:00

José Nuno Monsanto requested explicit README reading in AGENTS.md. The session-start reading route now requires root README.md after AGENTS.md, followed by memory rules, current state and relevant logs. Verified case-sensitive relative README link.

### Commit preparation — 2026-10-20T17:27:56+01:00

José Nuno Monsanto requested a Conventional Commit. Proposed `docs: add team onboarding and shared AI workflow rules` for AGENTS.md, README.md, docs/MEMORY_RULES.md and docs/memory/ only, on proposed codex/team-ai-workflow branch. Approval pending under standing rule; no branch/commit/push performed. Existing domain documents excluded.

### Explicit pre/post commit and push recording — 2026-10-20T17:32:35+01:00

José Nuno Monsanto authorized clarification of the proposed recording sequence. AGENTS now mandates pre-commit staged-record verification and pre/post push recording; MEMORY_RULES supplies the detailed four-step procedure and includes push in synchronization coverage; README aligns. Later records remain local until separately authorized commit/push. Existing commit proposal remains pending; no commit/push approval inferred.

### Authorized commit execution — 2026-10-20T17:34:58+01:00

José Nuno Monsanto approved the revised message and commit/push scope. Fetched origin/develop unchanged at 4429874; created codex/team-ai-workflow preserving all existing files. Preparing one docs-only commit; actual hash and push result not yet known. Original domain documents remain excluded.

### Verified local documentation commit — 2026-10-20T17:35:45+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` verified on codex/team-ai-workflow with exact approved message and 23 approved files. Push authorized but not yet observed. Post-commit log/state updates remain uncommitted; no automatic additional commit.

### Verified task-branch push — 2026-10-20T17:36:29+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` pushed to origin/codex/team-ai-workflow; independently verified by ls-remote. 23 approved instruction/onboarding/memory files only. Existing domain documents and credential note excluded. No PR/merge. Post-commit memory records remain local; no additional commit authorized.

### Remaining documentation tracking request — 2026-10-20T17:44:05+01:00

José Nuno Monsanto requested tracking remaining files and another Conventional Commit for review before pushing. Proposed inclusion: 13 pre-existing non-credential docs plus outstanding memory records/checkpoints. Credential note remains excluded. New commit message approval pending; no additional push authorized.

### Credential-note inclusion expressly authorized — 2026-10-20T17:46:32+01:00

José Nuno Monsanto explicitly authorized existing docs/vm/vm-pws.txt as sole credential-bearing tracked file, a fail-safe. Supersedes earlier exclusion for the next approved scope; no other credentials authorized. AGENTS/README/MEMORY_RULES aligned. Contents never copied to memory or printed. Revised commit proposal pending approval; no new commit/push.

### Approved second documentation commit — 2026-10-20T17:53:29+01:00

José Nuno Monsanto approved revised message and commit/push including sole credential note. Fetched task branch unchanged at 0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30; no incoming records or conflicts. Preparing second commit with all remaining documentation and latest records; credential contents untouched and omitted from output/logs.

### Verified second local commit — 2026-10-20T17:54:39+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` verified with exact approved message and 26 paths including the authorized credential note. All original files now tracked. Push authorized, result pending; post-commit records remain local.

### Verified second push — 2026-10-20T17:55:12+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` pushed and independently verified on origin/codex/team-ai-workflow. All original documentation tracked including sole authorized credential note. No untracked files before final generated snapshot; post-commit memory remains local until separately authorized commit/push. No PR/merge.

### Clean checkout logging cutoff — 2026-10-20T18:26:49+01:00

José Nuno Monsanto authorized replacing immediate post-commit logging with a successful-completion cutoff. AGENTS, MEMORY_RULES and README now require complete pre-commit records and cutoff, approved commit/push and read-only verification, chat-only successful outcome/final reply, and backfill at next interaction before new work. Failures/uncertainty/unexpected changes resume local logging. No extra commits, hidden/discarded work or push permission implied. Historical post-operation logging guidance above is superseded for successful cutoff flows. Current change authorizes policy edits only; no new commit/push. Previous unlogged question/reply repaired verbatim in daily record with unknown original times.

### Approved cutoff-policy commit/push — 2026-10-20T18:31:29+01:00

José Nuno Monsanto approved message `docs: keep checkout clean after successful commits and pushes` and scope AGENTS/README/MEMORY_RULES plus outstanding memory records/checkpoints, on codex/team-ai-workflow. Refreshed remote equals local 80f995789a7a796859ab5f11cb57cbf2d3275011. Preparing logging cutoff; commit/push outcomes pending. Successful events will be reported in chat and backfilled next interaction; failures resume logging.

### Meeting #2 registered — 2026-10-20T19:55:34+01:00

Meeting #2 source: `docs/meetings/Ata Reunião 2 10 20.txt`, dated 10/20 (2026 inferred from project context; no meeting time stated). User supplied the file; minute author not identified. Minutes mention an MLflow lesson and Grafana configuration as topics, not verified installations. They attribute VM/runner configuration discussion to Miguel, report two installed runners (staging and training) and a prior test while also saying the current setup does not yet do anything useful. Treat these as meeting-reported claims, not independently verified infrastructure/CI evidence. Open question: how GitHub Actions connectivity works with the VPN; no answer accepted or implementation authorized. José’s section emphasizes attributable contributions, README run instructions, automation of questions and AGENTS-based recording of questions/choices. Original wording/typos preserved; no new GitHub issues or tasks created.

Previous cutoff commit 266e70a verified/pushed in prior exchange and now backfilled. Current local branch develop at f2e2186; merge messages observed locally, GitHub review/check/deployment state unverified. Proposed new task branch codex/meeting-2026-10-20; commit/push message approval pending.

### Meeting #2 commit/push approved — 2026-10-20T19:59:33+01:00

José Nuno Monsanto approved `docs(meetings): record October 20 meeting and refresh project memory`, source minutes plus related memory records/checkpoints. Refreshed origin/develop unchanged at f2e2186f0c9b50411f65d197f2d987e5820e2cf3; created codex/meeting-2026-10-20 preserving work. Commit and push pending at logging cutoff; successful results deferred to next interaction.

### CI/CD summary reviewed — 2026-10-20T20:26:42+01:00

José Nuno Monsanto added CICD_SUMMARY.md; registered and reviewed against four workflow sources and commit 4429874. See docs/cicd/CICD_SUMMARY_REVIEW.md for qualifications, especially conditional records and rollback without readiness verification. Source remains unchanged. Prior meeting cutoff outcomes backfilled (479717a pushed and verified clean). Current develop/local origin-develop at 005e067; merge message observed, live PR checks unverified. New commit/push proposal pending approval.

### CI/CD documentation commit/push approved — 2026-10-20T20:45:35+01:00

José Nuno Monsanto approved `docs(cicd): add pipeline summary and source-based review`, both docs/cicd/CICD_SUMMARY.md and CICD_SUMMARY_REVIEW.md plus related memory/checkpoints. Created codex/cicd-summary from refreshed unchanged origin/develop 005e06755779993edc1f7033af0e3d78ea5d2e8a. Commit/push pending; successful post-cutoff evidence to be backfilled next interaction.

### Meeting #2 additional follow-ups — 2026-10-20T20:55:15+01:00

Five requester-added lines in `docs/meetings/Ata Reunião 2 10 20.txt` record these follow-ups: have VM1 dev build/run the app image and expose the service with “NJINXS” (interpreted as Nginx, spelling not corrected); use agents in the project with AGENTS rules and synchronized context; install MLflow and create a run script based on the class tutorial, with model promotion still to investigate; create Docker Compose for app/MLflow; integrate code from José’s personal machine. These are planned tasks, not completed implementation. No explicit owners/deadlines are assigned by these new lines; placement under “José:” identifies the minutes section, not sole implementation ownership. Personal-machine code and the referenced tutorial/script are not supplied here and have not been reviewed. Network exposure/VPN routing, Compose topology, promotion criteria and import scope remain unspecified. Preserve existing credential/build-context constraints and source-versus-plan distinctions.

Prior CI/CD cutoff results backfilled: 02ee6f8 pushed/verified clean on codex/cicd-summary. Current request authorizes recording/review and commit/push proposal only; quoted meeting tasks do not authorize execution.

### Meeting follow-ups commit/push approved — 2026-10-20T20:56:48+01:00

José Nuno Monsanto approved `docs(meetings): record deployment and MLflow follow-ups`, revised meeting #2 source plus related memory/checkpoints, using existing codex/cicd-summary. Refreshed remote unchanged at 02ee6f86808769ffcc8ea05d155b1935f5da1362. Commit/push outcomes pending cutoff; successful results deferred for next-interaction backfill.

### VM1 disk expansion verified — 2026-10-22T10:00:33.566671+01:00

Requester/operator: José Monsanto; assistant supplied guided steps, requester executed VM commands. Supplied terminal screenshots show GPT repair, partition 3 extension, pvresize, lvextend -r and online ext4 growth. Final df: root 48G total/11G used/35G available/24%; lsblk: 50G disk, 2G boot, 48G partition and root LV; vgs VFree 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM1-20261022-expansion-verified, attachment referenced there. Verified through screenshot, not assistant SSH access. No reboot needed for completed online resize; backup/snapshot existence unverified. Other VMs unchanged by this exchange.

### VM3 (.166) root expansion verified — 2026-10-22T10:06:54.785513+01:00

Requester/operator José Monsanto executed guided lvextend -r using 11.50 GiB already free in ubuntu-vg; no partition resize or pvresize needed. Screenshot final checks on 10.17.0.166 show root 23G total/6.1G used/16G available/29%; disk 25G, boot 2G, partition and root LV 23G, VG free 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM3-20261022-expansion-verified. Verification through user-supplied screenshots, not assistant SSH. Online resize completed; no reboot needed; backup existence unverified. VM2 .230 has not been inspected or changed in this chat.

### VM2 (.230) root expansion verified; three-VM work complete — 2026-10-22T10:10:46.164399+01:00

Requester/operator José Monsanto executed guided lvextend -r using existing VG free space. Final user screenshot on 10.17.0.230: root 23G total/6.2G used/16G available/29%; disk 25G, boot 2G, partition/root LV 23G; VG free 0. Evidence: [today's log](interactions/2026-10-22.md), VM2-20261022-expansion-verified. This supersedes earlier same-day statement that VM2 had not been inspected/changed. All three expansions now screenshot-verified: .202 root 48G/35G available; .166 root 23G/16G available; .230 root 23G/16G available. User executed VM operations; assistant provided guidance and records only. No reboot required for completed online resizes; no backup/snapshot existence claimed. No commit/push performed or authorized for these records.

### Approved VM documentation commit/push cutoff — 2026-10-22T10:20:33.912373+01:00

José Monsanto approved `docs(vm): disk expansion across all three VMs`, eight memory paths. Refreshed origin/develop unchanged at d589a5047dbdd01c2349bd810c19fe852664169c; created codex/vm-disk-expansion preserving records. Commit/push outcomes pending; successful results deferred to next interaction. Prior proposals pending statements superseded by this approval.

### VM1 shared release-directory correction — 2026-10-24 — brunodu

The supplied handoff reports VM1 root 48 GB/31 GB available, both runners active, ACL package installation, root-owned /srv/releases creation and named/default ACL grants for runner-training and runner-staging. These were manual server operations reported by the requester, not Git-applied infrastructure or assistant SSH work. Earlier disk expansion remains attributed to José Monsanto's screenshot-backed 22 October record.

Live GitHub read on 24 October verified Delivery 39755307580 (22 October) passed training/image publication but failed writing candidate manifest because /srv/releases was missing or not writable. Local branch codex/fix-release-directory-acl starts at freshly fetched origin/develop 9463b1243fca6540ee9b105ac139d4c820068686. Two workflow commands now explicitly use install -d -m 0770. Actual local Linux ACL tests verified both runner identities, repeated existing-directory use, strict umasks, record handoff, unrelated-user denial and legacy restrictive-directory limitations; both YAML files and eight shell run blocks passed syntax checks. See ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md and interactions/2026-10-24.md.

No commit/push/PR/merge/rerun/deployment performed. Real Delivery-to-Staging validation remains pending approval. Existing F06 Docker-context concern remains unresolved; the patch changes only directory mode. The formerly deferred brunodu 22 October read-only exchange has been appended to the shared daily record without rewriting José Monsanto's entries.

### Local ACL commit approved — 24 October 2026 — brunodu

brunodu approved the existing exact 13-file proposal and subject `fix(ci): preserve shared release directory ACL permissions` for one local commit on codex/fix-release-directory-acl. HEAD before commit 9463b1243fca6540ee9b105ac139d4c820068686. Source and validation unchanged; no extra test run required. Commit outcome pending at the daily logging cutoff; no push/PR/rerun/deployment approved. Successful result and final reply must be backfilled next interaction.


### Local commit verified; push requested — 24 October 2026 — brunodu

Commit da975b4419c5d429a587fca9111b440bcddf2f62 was created and verified locally with the approved subject and 13 paths, parent 9463b12. Previous post-commit checkout was clean; results/exact reply are now backfilled in the daily log. User separately requested push of the existing commit to origin/codex/fix-release-directory-acl. Pre-push ls-remote found no destination branch. No new commit, PR, merge, rerun or deployment authorized. Required new memory records remain local uncommitted changes; push outcome pending cutoff verification.


### Push verified; CI/CD outline proposed — 24 October 2026 — brunodu

Previous push was verified: origin/codex/fix-release-directory-acl at da975b4419c5d429a587fca9111b440bcddf2f62, matching local HEAD; no additional commit or PR. Current request is an ordered outline only. Proposed sequence: agree team interfaces; isolate build context and trusted publication/production; review/integrate existing ACL correction with default-main workflow definition coordination; strengthen hosted CI; validate existing demo Delivery-to-Staging; integrate real flight training/API; verify controlled VM2 deployment and healthy rollback; connect monitoring and retain reproduction/evidence. This is a proposal, not new implementation authorization or proof of successful real runs.

Keep model/feature development with their owners. CI/CD consumes a versioned training interface, complete predictor/preprocessing artifact, evaluation report/threshold decision, API examples/startup/health interface, infrastructure routing/permissions and monitoring correlation/version/event contracts. Publishing/merging workflow changes remains separately authorized.


### CI/CD steps 2–5: local implementation and validation — 24 October 2026 — brunodu

User explicitly skipped alignment and requested implementation using existing interfaces. Preserved original train.py/app.py/tracked model, adopted Iris contracts. Working-tree changes now implement allowlisted image context, pinned runtime/dev dependencies/base images, fresh-model API tests, hosted CI with unpublished build/smoke/policy checks, isolated Delivery training and strict source/model/image Staging validation. Production source trigger is manual-only from main. Local Python 3.10/Linux suite: 24 passed; pip check/actionlint/ShellCheck passed; actual nonroot container training, image build, checksum/filesystem/user and HTTP checks passed; synthetic Docker exclusion check passed. See ../cicd/CI_VALIDATION_AND_COMMISSIONING.md.

These new edits are not committed/pushed. Current HEAD remains da975b4. Remote PR/review, controlled default-main definition update and a real reviewed develop-push CI-to-Delivery-to-Staging run remain unperformed and require independent authorization/another reviewer. Branch list observed protected:false; administrator enforcement not configured. Do not claim all five steps or real VM chain acceptance completed.


### Hardening publication approved; PR opened — 24 October 2026 — brunodu

User approved the exact 27-file subject/branch/push/PR proposal. PR #9 opened to develop: https://github.com/LAIA-Project/LAIA/pull/9, initial head da975b4 pending the immediate new commit/push. Commit subject ci: isolate Iris builds and validate trusted releases. No source change since the passing local checks; 19 implementation/document hashes matched the reviewed snapshot. Other-team-member review, merge, controlled default-main synchronization and real chain execution remain pending/unapproved. Final new hash/push/CI results unknown before cutoff and must be observed/backfilled later.

## Fetch checkpoint — 2026-10-25T12:32:28.381790+00:00 — jnmonsanto

Fetched origin/develop d589a50 → 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; local codex/vm-disk-expansion remains 664c2310d2f49a2df73a6019dbb226d152b3df79. No merge/pull/source edits. Incoming history includes VM docs merge, ACL fix, build isolation and release/rollback hardening; these are fetched source/history, not new validation or deployment evidence. All remote interaction blobs inspected; local originals retained and remote records indexed without merging branches. AGENTS/MEMORY_RULES unchanged. Prior cutoff exact reply/original push evidence unavailable. Only mandatory local records changed; staging empty and H flags preserved.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Task branch — 2026-10-25T12:39:07.154040+00:00 — jnmonsanto
Created and switched to explicitly requested model-feature-engineering from develop at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; all local memory changes preserved. Staging authorized for these records; no commit/push requested.

## L03 adaptation planning — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
Created [detailed proposal](../feature-engineering/L03_ADAPTATION_PLAN.md) from current project plans and local class materials. First validation: notebook/shared-code scope, pilot acquisition/fields, temporal splits and baseline ladder. No implementation or experiments; original L03 and current Iris service preserved. Pre-existing staging unchanged.

## First local flight adaptation — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
Implemented the first local L03 flight adaptation: full-column24-month official snapshot acquired/verified; config-driven legal feature selection, strict raw API validation and numeric/textual/cyclic time profiles; fixed disjoint train2022/validationJan–Sep2023/testOct–Dec2023; shared predictor/evaluation/ingestion, notebook and bounded CLI. Tail and Flights retained raw/audit-only with documented semantics/availability. Separate local flight service preserves Iris app/workflows/Docker. 140 tests passed/3 existing image-gated Docker checks skipped; fresh notebook synthetic run passed. Real2-month2000/2000 pilot macroF1 .309377, severe recall .012195; no final-test evaluation. No MLflow publication/deployment/stage/commit/push.
See [feature contract](../feature-engineering/FEATURE_CONTRACT.md), [acquisition/pilot evidence](../feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md) and [source manifest](../feature-engineering/BTS_SOURCE_MANIFEST.json). Active branch remains model-feature-engineering at6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; original index/flags verified identical. Full data/artifacts ignored locally; raw data covered by manifest checksums, not ordinary Git.

## Flight code comments — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
Added explanatory comments/docstrings across first-stage flight implementation, tests and notebook. Executable ASTs unchanged for13 Python files/six notebook cells;140 tests passed,3 existing Docker checks skipped. Config/data/artifacts unchanged, original staging/flags preserved; no commit/push. Evidence: interactions/2026-10-25.md, L03-COMMENTS-20261025-13; checkpoint snapshots/2026-10-25-flight-comments-files.tsv.

## L03 feature analysis extension — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
Expanded the L03 flight notebook with all safe-variable violin/categorical plots, train-only H/BH-FDR/H-based eta-squared and categorical diagnostics, chronological inner-training univariate ROC-AUC selection, numeric PCA95/PCA2/LDA2 with retained categorical branches, and72 logistic/tree/forest configuration comparisons. Corrected real January2022/January2023 pilot:2000 rows per period,72 evaluated/no failures,45figures; source hashes match. Final test untouched.148 tests passed/3existing Docker skips. No stage/commit/push/remote publication/deployment.
See [protocol](../feature-engineering/L03_FEATURE_EXPERIMENTS.md), [pilot results](../feature-engineering/L03_PILOT_RESULTS_2026-10-25.md). Prior descriptions of PCA/LDA as deferred are historical. The full21-month development-sample run, uncertainty, final feature/model acceptance and one-time final testing remain pending.

## Correlation matrix display — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Added a dedicated annotated training-only numeric Spearman heatmap immediately after distribution plots and before H-tests;21 notebook cells. Nominal codes/outcomes excluded; constants gray n/a; CSV/PNG saved. Fresh real pilot prefix executed/visually checked; downstream experiment cells byte-identical to prior source, no model rerun. Index/flags preserved; no commit/push.
Preview: ignored artifacts/feature-experiments-20261025-183433-039260/correlation-preview.ipynb and train-correlation-spearman.png. Prior72-run results remain historical unchanged model evidence.

## Local environment naming preference — 2026-10-25T18:49:41.635792+00:00 — jnmonsanto
Requester requires `.laia-venv`, superseding assistant setup examples using `.venv`. User reports creating the earlier environment; recreation guidance supplied, completion not verified. No environment/gitignore changes performed by assistant. Treat `.laia-venv` as an excluded runtime/dependency directory in future inventories; never ingest its installed files as project source.

## Project environment recreated — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
Explicitly authorized recreation completed: `.laia-venv` usesPython3.10.22 with71compatible packages from requirements-flight-dev.txt; full148-test suite passed/3existing Docker image-gated skips. Old verified standard nonsymlink `.venv` removed after replacement checks; new folder ignored inGit. Activation verified only in assistant child shell; external VS Code terminal/kernel still requires user selection/activation. Original index/flags preserved; no commit/push. Runtime folders excluded from checkpoint coverage.

## Flight-stage commit/push proposal — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
Prepared exact53-file proposal `feat(features): add leakage-safe flight feature experiments` on model-feature-engineering to origin/model-feature-engineering, including pending session memory. Live ls-remote confirms develop6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0 and no destination branch; no fetch/merge. Approval pending under standing rules; index/flags untouched, no commit/push. See COMMIT_PROPOSAL_2026-10-25.md. Latest148-pass/3skip environment check reused after source-hash equality; data/environment/models/artifacts/credentials excluded.

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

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

<!-- Incoming append from origin/develop, reconciled 2026-11-07T15:37:56.659833+00:00 by jnmonsanto exchange FETCH-20261107-01 -->

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

## VM1 SSH evidence — 2026-11-07T15:50:42.959834+00:00 — jnmonsanto

User-pasted terminal output confirms access as `jnac-laia` to `10.17.0.202`, actual guest hostname `iaia-dev` (inventory name `laia-dev`), Ubuntu22.04.5 LTS, and sudo validation with no visible error. Banner reports restart required. Assistant did not connect or change host state; MLflow installation/availability unverified. See interactions/2026-11-07.md, MLFLOW-SSH-20261107-04.

## MLflow access preference — 2026-11-07T16:07:15.385429+00:00 — jnmonsanto

Requester now prefers one shared web login at `https://10.17.0.202/mlflow/` over VPN, replacing the preceding Linux-password/PAM proposal. Proposed implementation: host Nginx Basic Auth plus HTTPS, private MLflow/PostgreSQL Compose services and persistent volumes/startup. No installation or endpoint validation confirmed. Existing Nginx/certificate/VPN details and execution of earlier instructions remain pending. See MLFLOW-INSTALL-20261107-08 in interactions/2026-11-07.md.

## MLflow workflow integration proposal — 2026-11-07T16:10:03.684067+00:00 — jnmonsanto

Requester wants merge-to-develop tracking and asks about main monitoring. Recommendation (not implemented): instrument successful-CI Delivery training with MLflow, retain exact candidate lineage through staging/production, log successful deployment metadata without retraining, retain existing separate continuous monitoring and optionally export windowed delayed-label summaries to MLflow. Use VM1 runner/private tracking route/trusted certificate; preserve protected final test. See MLFLOW-WORKFLOWS-20261107-09 in interactions/2026-11-07.md.

## MLflow scope confirmed — 2026-11-07T16:13:21.272433+00:00 — jnmonsanto

Focus on develop→staging: successful CI, configured candidate training logged in MLflow, validation-based selection/quality gates, registered full predictor and immutable image, staging rollout/checks then staging approval. Main later promotes same approved image; Prometheus/Grafana monitor production continuously with delayed-label evaluation. Candidate search/thresholds and implementation remain pending; no pipeline edits or infrastructure completion claimed. Supersedes broader immediate integration scope from prior proposal. See MLFLOW-SCOPE-20261107-10 in interactions/2026-11-07.md.

## MLflow local implementation — 2026-11-07T16:34:17.742036+00:00 — jnmonsanto

Approved task branch `codex/mlflow-staging` at fetched base `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, worktree `/tmp/laia-mlflow-worktree`. Original checkout remains model-feature-engineering with its existing memory changes; staging empty and Hflags preserved. No commit/push/PR/VM/GitHub changes. Local changes implement12candidate validation-only search plus dummy, configurable provisional gates, MLflow run/model lineage, exact selected config/model/image linkage, staging alias after successful rollout/checks. HTTPS /mlflow sharedadmin setup uses Nginx BasicAuth, persistentPostgreSQL/artifacts, root-owned hostsecret preparation and trustedTLS/VPNallowlist. Main deployment/monitoring unchanged.

Validation: full512passed5skipped before last added host/TLS cases; final affected40passed; realMLflowHTTP1passed and HTTPS/authentication1passed; Ruff/mypy35/actionlint+ShellCheck/Compose/diff checks passed. No realBTS final-test evaluation. ServerPython3.12/PostgreSQL runtime, actual VM/runner deployment, TLS/VPN, capacity, reboot and restore remain unverified. Provisional .30macroF1/.05severeRecall/.01dummyImprovement need team calibration; base/service tags and dependency closure not fully immutable. User asked how to inspectHTTPS; commands supplied, output pending.

Evidence: task checkout `docs/mlflow/SETUP_AND_PIPELINE.md`, `docs/mlflow/LOCAL_VALIDATION.md`, daily event MLFLOW-IMPLEMENT-20261107-11. Nonsecret setup bundle `/tmp/laia-mlflow-vm-setup-20261107.tar.gz`. Temporary worktree/bundle must be retained until an authorized commit/publication or deliberate transfer; no automatic persistence guarantee beyond local files.

## Requester correction — 2026-11-07T16:35:36.510910+00:00 — jnmonsanto

Requester explicitly wanted installation guidance for VM1 at10.17.0.202 rather than local implementation. Assistant acknowledged misunderstanding, stopped further local implementation and preserved uncommitted task-worktree changes. Current next step is user-run VM service/volume/HTTPS inspection; no VM installation performed. Sharedadmin, HTTPS/mlflow and persistence requirements retained. See MLFLOW-VM-CORRECTION-20261107-12 in daily log.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

## MLflow VM HTTP installation guidance — 2026-11-07T16:46:25.426156+00:00 — jnmonsanto

User explicitly selects HTTP over existingVPN, endpoint http://10.17.0.202/mlflow/, sharedadmin login. HTTPS prerequisite superseded within this requestedscope. Supplied fresh-install operatorsteps for /opt/laia/mlflow and /etc/laia/mlflow, MLflow3.16.0/PostgreSQL16/loopback5000/persistentvolumes, Nginxpasswordauth underexistingport80site. No newlocalimplementation files or VMcommands executed byassistant. Existingproject/file/volume checks and actualNginxsite/output required before overwriting anything; success remains unverified. See MLFLOW-VM-HTTP-20261107-15.

## Existing MLflow stack reported on VM1 — 2026-11-07T16:49:15.940268+00:00 — jnmonsanto

Userterminal confirms laia-mlflowproxy at127.0.0.1:5000, internalmlflow, healthyPostgreSQL16, namedartifact/postgresvolumes, /opt/laia/mlflow directory. Earlier installation apparently executed byuser; exact configuration/version/login not yetverified. Preserve .env and volumes; replace freshinstallguide with adaptation after read-onlyversion/prefix/loginname/Nginxsiteinspection. DesiredHTTP10.17.0.202/mlflow/sharedadmin retained. No assistantremoteexecution. See MLFLOW-EXISTING-VM-20261107-16.

## Existing VM adaptation instructions — 2026-11-07T16:52:03.673163+00:00 — jnmonsanto

Userconfirms MLflow3.16.0/no staticprefix/sharedwebuserjnmonsanto and defaultHTTPsite /etc/nginx/sites-available/laia-staging. Suppliedbackup+exclusiveComposeoverride+admincredentialrotation+MLflow/proxyrecreation+hostlocationedit+401/OKchecks. PreserveDB/env/volumes/currentstaging. No userexecutionresults yet and no assistantVM/localimplementationchanges. See MLFLOW-ADAPT-VM-20261107-17.

## VM reported running; Actions integration reviewed — 2026-11-07T17:03:13.016745+00:00 — jnmonsanto

User says allrunning after VMHTTP/mlflow/adminadaptation; no rawverificationresults provided. Existing fetchedDelivery alreadychains successfuldeveloppushCI onVM1 but trainsone logistic/noMLflow. Next: manuallyconfigureURI/experiment/modelvariables and admincredentialssecrets, verifyauthenticatedAPI plus trainingcontainerreachability, then implementlogging/selection/registry/staginglineage withagreedpolicy. Review6gtrainingcap/sharedmemory and defaultbranchworkflowdefinitions. Localimplementationremainsdeleted; no source/GitHubchanges or newbranch. See MLFLOW-ACTIONS-REVIEW-20261107-18.

## One-time feature holdout result — 2026-11-07T17:04:14+00:00 — jnmonsanto

The requested protected Oct–Dec 2023 evaluation was initially run on a bounded 2,000-flight reservoir sample for the preselected validation leader `textual/all/logistic` (validation macro-F1 0.3774; aggregate-metric tie with `textual/pca_2/logistic`). The preliminary sample scored 0.3362 macro-F1, 0.7825 accuracy, 0.5282 macro OvR AUC, 0.0525 severe AP and 4/72 severe recall. It was not a full-Q4 score; the eligible common-input population was 1,725,357. The separate feature/API test files passed 68 tests. The sample result was superseded by the full-population measurement below; do not tune against this opened holdout. See [test results](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md). Source code unchanged.

## Full Q4 holdout evaluation — 2026-11-07T17:29:09+00:00 — jnmonsanto

Extended the same frozen candidate and 2,000-row 2022 training reservoir to score all 1,725,357 eligible common-input flights in the protected Q4 2023 test period. Full-test metrics: accuracy 0.7900, macro-F1 0.3489, macro OvR AUC 0.5602, log loss 0.6254, severe average precision 0.0511 and severe recall 3,471/71,145 (4.88%). This does not change model selection; do not tune on test outcomes. The report retains the earlier 2,000-row test result only as a preliminary diagnostic in interaction history. Total scan/fit/score runtime was 998.89 seconds. See [full holdout report](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md).

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Real-data feature-study run — 2026-11-07T19:06:01+00:00 — jnmonsanto

Executed the revised notebook on the cached full manifest and 21 development archives only, default 2,000-row reservoir cap per period. All 36 date/clock/scaler logistic candidates completed five expanding whole-date folds within 2022. Top encoding: numeric month/day/weekday, cyclic minute-of-day scheduled departure, MaxAbs scaling; mean macro-F1 0.34856 (fold SD 0.05510). Runner-up was cyclic date plus ordinal trend / categorical clock / MaxAbs at 0.34844 (SD 0.05407); the 0.00012 margin is tiny versus variation. Adding scheduled arrival ranked highest among ablations at 0.35996 (SD 0.07679), but paired gains were [-0.00133,-0.00063,+0.00029,+0.05721,+0.00145], almost all due to fold 4. No-scaling ablation did not converge by 1,500 iterations; other nine ablations completed. Training reservoir support was 1,552 / 286 / 162 for on_time / moderate_delay / severe_delay. No candidate was frozen; manual review gate skipped the previously used Jan–Sep 2023 report. Q4 test archives were excluded and evidence says `test_evaluated=false`. Full report and ignored evidence: [feature-study guide](../feature-engineering/BASELINE_FEATURE_STUDY.md), `artifacts/feature-experiments-20261107-184619-536208/`. Do not claim a settled best feature recipe. Delivery still uses its separate four-profile search; reviewed recipe adoption remains pending. No code/config/trainer/workflow change in this run.

## Five-seed feature-study repeat — 2026-11-07T20:42:50+00:00 — jnmonsanto

Repeated the notebook with a prespecified 10,000-row cap per split and reservoir seeds 42–46. Each seed evaluated 36 date/clock/scaler settings across five expanding 2022 folds and ten ablations. The full manifest was validated; only 21 pre-Q4 archives were passed to the sampler. Training/Jan–Sep eligible valid-predictor population counts were 6,532,003 / 5,018,044. Q4 was not opened and the outer 2023 sample was not used for candidate selection.

The highest across-seed mean macro-F1 was `categorical/categorical/robust`, 0.318135 (between-seed sample SD 0.006351, range 0.311026–0.327189), with 2/5 individual seed wins. Runner-up `categorical/categorical/maxabs` scored 0.318056; the 0.000079 gap is negligible relative to variation. Four different settings led the individual seeds. The aggregate leader's severe-delay recall averaged 1.16%. Adding scheduled arrival to each seed-specific reference gained +0.004011 macro-F1 on average across seeds (positive in 5/5 seeds, 20/25 matched folds), a useful but not definitive hypothesis. The no-scaling ablation failed convergence in every seed; nine other ablations completed each time.

No recipe was frozen, and active feature config/Delivery remain unchanged. Complete per-seed and aggregate evidence is in ignored `artifacts/feature-experiments-20261107-n10000-s{42..46}/` and `artifacts/feature-experiments-20261107-n10000-seeds42-46/`; see [the feature-study report](../feature-engineering/BASELINE_FEATURE_STUDY.md). The source notebook remained unchanged. No tests were rerun, and no commit/push occurred.

### Detailed report added — 2026-11-07T20:55+00:00 — jnmonsanto

Created [the comprehensive five-seed feature-study report](../feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) from the retained run evidence. It includes all 36 candidates' per-seed mean macro-F1 values and aggregate ranking, seed-winner and fold summaries, all nine successful ablations, paired arrival fold changes, methodology, data exclusions, metric meanings, caveats, and verified evidence hashes. This is documentation only; the candidate remains provisional and the active feature config/Delivery policy is unchanged.

### Explicit baseline freeze — 2026-11-07T22:33:27+00:00 — jnmonsanto

Requester approved freezing categorical/categorical/robust across training and deployment wiring. Local default is now `categorical_robust`; Delivery validates only that logistic recipe plus a diagnostic dummy. Robust scaling covers duration/distance only; date and departure components plus airline/airports are unscaled one-hot categories; year/arrival excluded. Five pooled-development chronological folds and no minimum performance thresholds retained from the latest accepted automation policy. Exact fitted config/model are exported, tracked in MLflow and packaged for existing Staging/production release admission. Convergence warnings fail frozen fits. This explicit choice supersedes prior "no recipe freeze" status, not historical uncertainty.

Validation: full Python 3.10 suite 531 passed/5 opt-in skipped; separate actual temporary MLflow registration/artifact/Staging-alias test passed. Whole-tree Ruff, mypy 35 source files, JSON schema and actionlint/ShellCheck passed. See [frozen specification](../feature-engineering/FROZEN_BASELINE_CONFIGURATION.md). No real BTS training, commit, push, GitHub mutation or VM deployment; live pipeline remains unverified. Branch remains `codex/mlflow-actions` with pre-existing dirty work preserved.

### Configuration-driven multi-model research — 2026-11-07T22:59:30+00:00 — jnmonsanto

Implemented explicitly requested JSON research runner for logistic, Euclidean MDC, pooled Ledoit–Wolf Mahalanobis centroid, Fisher LDA, Gaussian NB, QDA, KNN, SVC, tree, forest, AdaBoost and optional CPU XGBoost. Date/clock/scaler/arrival grids and numeric-only/full encoded PCA/LDA are independently configurable. Five chronological folds, multiple sampling seeds, train-only Gaussian/correlation diagnostics, explicit non-probabilistic metric status and failures, all-seed-complete ranking, optional matching model/config exports and dense-shape guards. Research never mutates frozen Delivery settings or promotes models. See [experiment guide](../feature-engineering/CONFIGURATION_DRIVEN_EXPERIMENTS.md).

Final local evidence: 58 research tests, full suite 589 passed/5 skipped, separate real temporary MLflow roundtrip passed; lint/type (38 source files)/schema/workflow/dependency checks passed. No new real-flight quality study, commit/push/GitHub/VM writes. Editor/test optional CPU XGBoost dependencies installed; serving runtime requirements unchanged.

### Unified pipeline redesign requested — 2026-11-07T23:30:22+00:00 — jnmonsanto

Requester now wants configurable all-model/subset Delivery, optional per-model grid search, configurable seed counts, LightGBM and clarified LDA/Fisher semantics, a feature-only notebook and contextual code/script/test folders with verified Iris removal. Approved **Stage 1 inventory/documented plan only**. Created [reorganization proposal](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md); no source/notebook moves/edits/deletions or workflow changes. Prior frozen Delivery behavior remains current until later stage approval. Plan requires model/search/seed/runtime decisions before implementation, nested chronological selection proposal and exact Iris deletion candidates.


## Production monitoring prepare incident — 2026-11-08T15:33:31+00:00 — BrunoSuDu

Live GitHub read confirmed `main@e8e0189` and failed Deployment [42489530308](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308). Prepare failed after staged release `r42479334113-1` passed chain verification. Rollout and forwarding verification were skipped. Staging [42485995804](https://github.com/LAIA-Project/LAIA/actions/runs/42485995804) artifact `13618514356` for tree `07136fe2da3315435e4898de12c8e0dc74e57ea4` was unexpired when checked. The latest successful Deployment was PR #25 (`db21945`, run 42386855854); the active VM2 containers still require independent verification.

Monitoring image and Compose path drift is tracked as M11. VM2 accepts the existing SSH public key but the Windows agent is disabled and this client could not complete authentication. Checkpoint A remains pending the live image, import and container checks. Build and subsequent VM or GitHub operations await their respective confirmations. [M11](OPEN_FINDINGS.md) · [Interaction](interactions/2026-11-08.md)


### Checkpoint A verified — 2026-11-08T15:38:32+00:00 — BrunoSuDu

SSH confirmed the VM2 image pin, file metadata and the old host bundle. The requester performed the Docker checks with local sudo on VM2 and supplied terminal output. The pinned image fails the new monitoring import, the API digest matches PR #25 and the old shipper is healthy. This supersedes the earlier SSH-blocked observation. Await explicit confirmation to start the isolated build from `e8e0189`. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md)


### Checkpoint B candidate ready for review — 2026-11-08T15:52:33+00:00 — BrunoSuDu

Built and saved Linux/amd64 monitoring image `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from the exact `e8e0189` tree. Image inspect, three isolated imports, default UID/GID 10001/10001 and layer/byte audit passed for the application scope. Base OS and installed libraries include cache, bytecode and bundled sample data. The archive remains local. No change to the VM2 image pin, no production rerun. Await approval to load the exact archive, back up and replace the single `LAIA_MONITORING_IMAGE` line and run Compose validation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


### Checkpoint C configuration verified, Docker evidence pending — 2026-11-08T16:12:36+00:00 — BrunoSuDu

Accepted B candidate staged on VM2 with exact Compose in private `/tmp/laia-monitoring-e8e0189.jhdKUjg5`; both checksums verified. VM2 current producer.env contains the approved pin. Its date-only backup `producer.env.bak-20261108` matches byte-for-byte except for the pin. Both are 0644 root:root, Compose exit 0. The root-side Docker load/inspect outcome still requires the authenticated operator's output. No rerun authorization or mutation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu)


### New model release in production — 2026-11-08T16:36:29+00:00 — BrunoSuDu

Release `r42479334113-1` is in production from source `093480d165e605e1b5867e4ecd9047d678f76113`, tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. Deployment on main `e8e0189` succeeded on Bruno's attempt 2, verified through Actions at `2026-11-08T16:09:00Z`. API digest `sha256:870e585ed9b66795b18b4cca1d26d76cb8fd05508c59c64ea58cff1d66fca5b9`. VM2 shipper uses `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee`; Bruno's post-deploy terminal evidence shows it healthy. Workflow forwarding counts were 0/0/0 (checkpoint/last_sequence/pending). Old image and dated config backup retained for observation and rollback. VM3 and VM2's older host bundle remain follow-ups, alongside the registry delivery gap. [Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2) · [M11](OPEN_FINDINGS.md)

Bruno reported fast-forwarding develop to main on José's request using `git push origin origin/main:develop` at an unknown time. A subsequent fetch and live refs confirmed both at `e8e0189`, with identical trees before and after the fast-forward. The separate documentation branch `docs/vm2-monitoring-image-backfill-e8e0189` starts at that verified tip. [Reconciliation](interactions/2026-11-08.md)


### VM2 backfill publication approved — 2026-11-08T16:44:21+00:00 — BrunoSuDu

Approved the exact one-commit, one-push and one-PR proposal on `docs/vm2-monitoring-image-backfill-e8e0189` based on `e8e0189`. Target the same remote task branch and a PR to develop. This is publication approval for the ten documentation paths only. Production state remains the verified earlier attempt 2. Publication outcomes pending cutoff verification. [Approval and scope](interactions/2026-11-08.md#monitoring-vm2-20261108-publish--bruno-su-du-brunosudu)

### README architecture and access review — 2026-11-08T17:15:50.624896+00:00 — jnmonsanto

README now opens with production VM2 10.17.0.230, GET health/OpenAPI and POST classify access, network requirements and example. Added three-VM/release diagram, exact artifact lifecycle, Python call/config/dependency flow, Docker roles and historical feature-study explanation. Corrected stale Delivery timeout 90 to actual 480 minutes; distinguished baseline_delivery.json from frozen delivery.json and both from live setting/model identity. Read-only GitHub confirms Deployment 42489530308 attempt 2 success; direct approved GET /health returned 200 ready=true monitoring_ready=true. No classification POST or live hardware/VM3/database audit. Documentation checks only, no implementation/build/training/commit/push/PR/VM mutation. Existing three dirty records preserved. Evidence: [interaction](interactions/2026-11-08.md), [README](../../README.md).

### Feature-analysis export documentation — 2026-11-08T17:18:23.195939+00:00 — jnmonsanto

README feature-only notebook section expanded with exact setup, sampling/data boundary, five analysis steps, eleven artifact entries (including conditional shortlist), interpretation limits and explicit handoff to training. Source notebook read but not executed/changed; export names verified against cells.

### Group-first README — 2026-11-08T17:22:47.549958+00:00 — jnmonsanto

README now starts with project/group table, followed by Contents and production access. Contents follows actual section order. Assignment roster confirms names only; student numbers requested and pending, explicitly labeled rather than guessed. Documentation-only order/whitespace validation passed.

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Corrected stale no-arrival defaults in delivery/unified/all_models/logistic_feature_grid (baseline already full), and categorical_robust source profile now includes arrival hour/minute: eight raw sources/twelve logical features. User's explicit arrival-unless-dropped policy supersedes prior historical freeze rationale; earlier assistant explanations did not correctly reflect current intended default. Shared builder already honored drop_sources; audit found no extra filter in selection/export/tracking/build context/API. Updated synthetic packaging and raw-input fixtures, static OpenAPI/current guides/README; historical freeze evidence retained with superseding note. Added end-to-end tests for no drop/every individual source drop, exact exported config/build-context/API and missing-arrival validation. Existing artifacts retain embedded config; no automatic production change. Full escalated Python3.10 suite:731passed21opt-in-skipped3warnings,139.57s; current config-enumeration test separately1passed after small assertion refinement. Whole-tree Ruff/mypy51/schema/Delivery26-fit dry-run/whitespace/README link checks pass. No actual BTS training, Docker build/publication, VM/GitHub mutation, commit or push.

### README arrival/API reconciliation — 2026-11-08T17:42:20.440056+00:00 — jnmonsanto

README reconciled with eight raw/twelve logical default features, all shipped configs including arrival unless explicitly dropped, exact export/deployment boundary, per-flight extra/missing/invalid behavior, whole-batch400 and strict outer instances envelope, missing-arrival error example and retained731passed21skipped/focused4passed evidence. No source changes or test rerun. Documentation checks passed.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

Created26-page A4LNCS intermediate report under docs/report/ from current README, qualified by newer memory evidence. Includes math/algorithm/rationale,676fit baseline versus selector sweep, temporal nesting/Q4, code/configuration, VM/Docker/Actions/MLflow/API/monitoring, historical scores and limitations. PDF compiled/rendered/visually reviewed; editable TeX, clean Overleaf ZIP and source manifest available. Overleaf browser tab enumerated but UI operations repeatedly failed before/after requester reconnection and runtime reset; no Overleaf edits or uploads occurred. Existing source unchanged, no new training/tests/deployment/commit/push.

2026-11-24 — dtoandre. Checkout inicialmente limpo em main ae95a2d (merge do PR #34), origin/main local no mesmo commit e origin/develop local em 32b6788. O repositório inclui treino temporal para atrasos de voos BTS, API por lotes, MLflow, quatro workflows e monitorização. A evidência de produção consultada é histórica. Relatório intermédio em docs/report/.
2026-11-24T16:31:46.9037073+00:00 — dtoandre. Revalidação local: main e origin/main em ae95a2d, origin/develop em 32b6788. À entrada havia cinco caminhos de memória modificados ou novos. Sem alterações de implementação observadas.
2026-11-24T17:07:39.7780382+00:00 — dtoandre confirmou o desenho pretendido: treino, engenharia de features e validação cronológica locais no Jupyter; apenas teste dos pipelines finalistas congelados na VM. Implementação pendente. Q4 historicamente usado para seleção.
2026-11-24T17:11:52.3878863+00:00 — dtoandre. Correção que prevalece sobre sugestões anteriores: períodos cronológicos separados para treino e validação locais; exportar o melhor pipeline de cada modelo segundo validação; Q4 exclusivo para testes na VM. Sem escolha de vencedor global pedida. Datas pré-Q4 ainda propostas.
2026-11-24T17:21:08.7035718+00:00 — dtoandre. Sincronizado com develop em 9088ba1 (PR #35). Nova verificação de promoção em Deployment; decisão anterior de treino local continua por implementar.
2026-11-24T17:38:52.8768181+00:00 — dtoandre. Implementado localmente em feat/testes-validacao: treino 2022, validação pré-Q4 2023, um finalista congelado por família. Delivery testa Q4 e publica a escolha prévia local. Notebook sintético 8 receitas / 2 finalistas, suite 753 passaram / 23 skips / 3 avisos QDA, teste adicional promoção aprovado. Sem treino BTS, transferência, commit, push, staging ou VM.
2026-11-24T17:56:38.4663696+00:00 — dtoandre. Protocolo multi-seed implementado localmente: 5+ seeds, ranking por família em folds de treino 2022, validação separada, comparação média Q4 no PR, identidade do vencedor verificada depois do merge em develop e promoção do digest em main. Q4 agora é seleção. Notebook sintético 24 receitas, 610 fits previstos, 10 pipelines; 754 testes passaram e 23 skips. Sem execução em infraestrutura.
2026-11-24T22:18:29.3047563+00:00 — dtoandre. Configuração única em configs/training/notebook.json (models, features.source_sets, validation.seeds); manifesto verificado no PR e na VM1. Q4 real exclusivo da VM1 após successful push CI em develop. MLflow com execução por família, métricas por seed, configuração e registo do vencedor. README atualizado. Suite final 757 pass/23 skips/3 avisos, validação sintética do notebook e tracking real em armazenamento temporário. Ainda sem confirmação nas VMs e sem publicação.
2026-11-24T22:35:11.3272722+00:00 — dtoandre aprovou o commit e push com todos os 30 caminhos, incluindo a nota vazia. Resultados pendentes no cutoff.
2026-11-24T22:42:55.1960835+00:00 — dtoandre. Reconciliação local: pipeline multi-seed do notebook e Q4 na VM coexistem com contrato leaderboard (fallback por linha e callback /labels). Ainda sem publicação desta integração.

## 2026-12-03 reading checkpoint — José Nuno Monsanto

Completed sequential project-text familiarization outside docs: 170 text files, including all 48 files under tests, all notebook text/stored outputs/metadata and 15 decoded plots. Coverage details and read ranges are in interactions/2026-12-03.md (SOURCE entries); the file/hash checkpoint is snapshots/2026-12-03-outside-docs-reading.tsv. Ten finalist blobs (424231 bytes) were byte-read and SHA256-verified; static pickle inspection reached joblib raw-array blocks, so their contents are **not claimed fully interpreted**. No deserialization or application/test execution occurred. The 72 internal .git files were excluded from project-content reading. Empty .agents/.aws/.codex directories and absence of symlinks verified.

Live local Git at this boundary: main tracks origin/main, HEAD 223b1a7b63f4698f396ca0635a7a8435ce70c7e2; tracked/staged source unchanged, all 392 tracked index flags H. Local memory updates remain uncommitted. No fetch, remote verification, commit, push or deployment performed. Existing source now implements flight inference/training/monitoring; older scaffold descriptions in AGENTS are historical. The current Delivery workflow evaluates frozen notebook finalists on Q4 and packages exact selected seed bytes; this reading does not establish current deployed state or fresh test results.


## 2026-12-03T21:09:49.211722+00:00 remaining-binary/Git inspection — José Nuno Monsanto

Supersedes the preceding partial binary/Git coverage limitation for **safe static inspection**. All ten current finalist artifacts (424231 bytes) fully parsed through exact EOF by a temporary inert symbolic opcode inspector; all 60 raw arrays decoded, no external constructor/reducer invoked. Embedded configs/seeds/fingerprints match the manifest; numeric values finite; all five trees have valid connected acyclic child references and depth 8. Two retired historical model pickles also fully inert-parsed (eight arrays). No model loaded or executed.

Every current physical .git file (81 files, 7683036 bytes) byte-read and accounted, including all 51 loose objects, pack/idx/reverse-index, full text of 14 sample hooks, refs/reflogs/config and working index. All 1384 available objects, including unreachable, consumed and checked: 89 commits, 461 trees, 834 blobs. All 1333 packed entries CRC/zlib/length and pack/index/reverse-index checks pass; all 392 working-index entries and 60 cache-tree entries decoded. git fsck --full --strict --no-reflogs and verify-pack pass; eight dangling trees preserved. All 17 binary Git blobs accounted; historical PDFs/ZIP are exact current-doc matches. Credential-note content and reflog emails protected from outputs/records.

Evidence: snapshots/2026-12-03-model-static-inspection.json, snapshots/2026-12-03-retired-model-static-inspection.json and snapshots/2026-12-03-git-static-inspection.json; actions in interactions/2026-12-03.md BINARY-GIT entries. Static byte/structure coverage is distinct from manual line-by-line rereading of every historical source revision, runtime testing and live remote verification. No source changes, tests, network, hooks, model execution, commit or push. Prior 180-file outside-docs checkpoint unchanged.

## 2026-12-03T22:31:21+00:00 current-state review continuation — José Nuno Monsanto

Reused the same-day full-reading and coverage evidence recorded in `interactions/2026-12-03.md` and the dated snapshots: onboarding and memory records, current documentation, and the 180-file outside-docs project-text review. The current daily log was read through line 1709 before this continuation. No historical Git revision was read for this review. A fresh read-only Git check confirmed `main`/`origin/main` at `223b1a7b63f4698f396ca0635a7a8435ce70c7e2`, no staged paths, and no non-`H` index flags. Current dirty/untracked paths are memory records and snapshots only; no source, configuration, workflow, script or test path changed. No deployment, remote state or test/build/training result was newly verified. Detailed status: `REPOSITORY_STATE.md`; interaction evidence and coverage boundary: `interactions/2026-12-03.md`.


## Revised training requirements — 2026-12-06 — José Nuno Monsanto

Requester rejects further logistic comparison, requests conceptually justified
candidates, all leakage-safe inputs and grid search. Supersedes the preceding
logistic-inclusive fixed-parameter recommendation. Proposed RF/XGBoost/LightGBM
with four grid candidates each on all eight cleared sources:1170fits for one
shared encoding,5seeds,5outer/3inner folds. Not implemented or trained; exact
model/grid/encoding settings remain recommendations. Active notebook and existing
finalist bundle unchanged. See EXCHANGE-20261206-ENSEMBLES-AND-GRID in
[December6 record](interactions/2026-12-06.md).


## Feature-subset intent clarified — 2026-12-06 — José Nuno Monsanto

Requester wants multiple ablations through combinations of all leakage-safe raw
sources; supersedes assistant interpretation that every fit must retain all eight.
Notebook already exports exploratory association/stability rankings and top1..8
subsets; shared engine implements fold-local top-k x parameter search. This is
ranked-prefix selection, not exhaustive255nonempty subsets. Active notebook still
uses3explicit source_sets with automatic selection disabled. Existing source_sets
can represent255subsets; current export requires them and validator forbids mixing
with enabled automatic selection. No configuration edits/training performed. See
EXCHANGE-20261206-EXISTING-SUBSET-SEARCH in December6 interaction log.


## Ablation granularity correction — 2026-12-06 — José Nuno Monsanto

Requester specifies ablation on features rather than source sets. Prior assistant
proposal to enumerate255raw-source subsets is too coarse. Keep all cleared raw
inputs available; compare subsets of derived feature groups within chronological
training and model grids. Existing source-ranking heuristic is nonexhaustive and
can miss interactions; it is not inherently invalid as screening. Automatic
selector currently filters raw sources. Exact derived-feature grouping remains
to be settled; no code/config change performed. See FEATURE-VERSUS-SOURCE daily entry.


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

2026-12-06 — José Nuno Monsanto proposed fixed-baseline feature screening, subsequent adaptive hyperparameter search, final seeded training. Research assessment saved as `../model-development/STAGED_SEARCH_PROPOSAL.md`, unimplemented proposal. Recommend shortlist/featurecheckback, budgeted rather than exhaustive search, 1screen/3confirm/5finalseeds,2022selection only. All591871subsets at onebaseline/seed/fold×3models×5arms still8878065tasks. Code/config unchanged; examplethresholds/budgets require agreement, exactparameter sources distinguished from defaults.

2026-12-06 José Nuno Monsanto follow-up: stagedproposal expandedto14baselinefamilies (logisticremainsexcluded), parameterlessmdc/mahalanobisskipmodeltuning. Workedcap500pairs/50promotions/5survivors/40trials/10featurechecks/3recipes×3seeds×5foldconfirm/5refits yields850M+600Tfits:4350forcurrent3,17650forall13nonlogistic,19100all14onlyifreenabled.10survivors6600/26200/28400. All14constructorsacceptedproposedparams,nofits. Exactsettingsprovenancedistinguishespapers/defaults/engineeringchoices. Source/config unchanged; countsareunimplementedbudgetcaps. See STAGED_SEARCH_PROPOSAL.md and ALL-MODELS-COUNTS interaction.

2026-12-06 — José Nuno Monsanto clarified logistic regression must remain selectable. Only the current experiment omits it, selecting random forest/XGBoost/LightGBM. Registry and exhaustive config already match; no source/config change. Proposal disabled/re-enable language corrected. Earlier historical exclusion wording does not remove capability. Current staged3modelcap4350 unchanged.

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

2026-12-06 José Nuno Monsanto requestedpipelineclarificationandaskedwhetheronebestvalidationseedartifactperfamilyisviable. Recommendationrecorded in ../model-development/VALIDATION_SEED_HANDOFF.md:yesasexplicitmodelselection,validateall5artifactsononesharedpopulation,retainseeddistributionandallprovenance,hand3frozencandidatestotheVM. Q4winnerselectioncannotclaimuntouchedfinaltestscore. Currentcodeinsteadtestsall15anddeploysfirstseedofmeanQ4winningfamily;oneartifacthandoffnotimplemented. Actualpilotno2023validation/VM/MLflowregistration. Code/configunchangedpendingexplicitpolicyimplementation.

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

2026-12-06 — José Nuno Monsanto: notebook top-k export/manual shortlist removed; descriptive evidence preserved. All21 development archives verified; full configured staged run started at artifacts/staged-full-2026-12-06 (results pending). See ../model-development/experiments/2026-12-06-staged/REPORT.md.

2026-12-06 — José Nuno Monsanto: full staged run **complete**, superseding pending launch entry above.4200fits(4185search+15refits),15validationevaluations,31min10.21s,peakRSS2.815GiB/PSS2.354GiB;15localweights retained,3selected-onlybundle verified. Seedsforest44/xgboost42/lightgbm42;selectedmacroF1.341692/.336346/.337046,severerecall3.6–4.1%(weak). Full21devinputsverified;Q4untouched. Notebookdescriptivestudypreserved/topkremoved;newtestpassed,relatedsuite293pass/1skip. Evidence/report5files under ../model-development/experiments/2026-12-06-staged/ (REPORT.md,results.json,selection-summary.json,development-inputs.json,run-identity.json); tests/features/test_notebook_study.py added. NoVMtransfer/MLflowpublication/commit/push.

## Delay-performance diagnosis — 6 December 2026 — José Nuno Monsanto

Read-only reconstruction/inference confirmed the frozen training population hash and reproduced all three selected validation summaries. Final training has 733 severe examples; the initial 996-row screening fit has only 69. All selected models use full-matrix LDA (680/353/394 encoded inputs → 2 axes). No unprojected recipe was promoted; only 3/1/2 later unprojected rechecks used LDA-tuned parameters; all confirmation candidates remained LDA-all. Training macro-F1 RF0.99975/XGB0.68249/LGB0.71573 versus validation~0.34 demonstrates end-to-end overfitting. Severe AP0.094–0.099 versus prevalence0.0755 shows weak ranking; 88–89% of severe validation flights predicted on time. No class weighting; export quality minimums empty. Recommendation (not implemented): balanced promotion/matched projections, fold-local weights, learning curves/larger samples, stronger regularization, per-class diagnostic persistence and predeclared quality gates. Dense LDA at100k exceeds current256MiB limit; profile/admit before raising samples. No retraining/config/source/model edits or VM transfer. See ../model-development/experiments/2026-12-06-staged/ANALYSIS.md and diagnostics.json/search-diagnostics.json.

2026-12-06 — José Nuno Monsanto proposed fixed-core, encoding-only comparisons instead of feature-subset ablation, excluding year and keeping PCA/LDA notebook-only. Supported for the next experiment: year is constant2022; retain all scheduled predictor quantities and compare numeric/categorical/cyclic encodings with semantic exclusions. Balanced unique training samples with natural chronological holdouts are valid; compare against natural/unweighted and natural/class-weighted policies. Prefer class-stratified sampling from full eligible fold-training archives, not discarding the old10ksample down to2199rows. Implementation pending, no config/source/model changes or retraining. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto: exhaustive encoding-only feasibility verified by pure enumeration:27calendar ×10departure ×10arrival=2700unique conflict-free recipes retaining all5identity predictors. Existingcatalogalreadyomitsyear;legacyprofilesincludeit. Onefixedbaseline/seed,3models×3folds→24300fits/policy,72900for3policies;5folds→40500/121500. Proposedtop5tuning+confirmation+final1950additionalfits,26250totalonepolicy. All proposed, no config/code/training changes. Runtime illustrativehours at10k, unmeasured atlargernewsettings; representativebenchmarkrequired. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto requested cheaper baseline-window→smallgrid→fivefinalseed protocol. Proposed48structuredencodingrecipes(3calendarstyles×4departure×4arrival),2seasonalchronologicalwindows,top2recipes/family,8gridsettings,onefrozenrecipe×5seeds/family:288+96+15=399fits,15validationinference. Three imbalancepolicies initialcross→975fits. No predictorquantities dropped; mixedcomponent encodings omitted deliberately. Proposed10kactualtraining/window,50kfinal2022training; runtime20–45min(onepolicy)/45–90min(three) isunmeasuredplanningonly,ZIPpreparationalonepreviously~15min. No configuration/code/training changes. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto will run the compact study manually and reportcompletion. Verifiedall21developmentarchivesexist and shellpatterns *_2022_*.zip / *_2023_[1-9].zip matchthemexactly,excludingQ4. TestedtemporaryPythonexists; suggestednewoutput artifacts/compact-full-2026-12-06 doesnotexistyet. No traininglaunchedhere. Aftercompletioncompareper-familyfive-seedmean/sampleSDandvalidation-selectedmacroF1/severerecall withprior artifacts/staged-full-2026-12-06;checkinput/validationprovenance andreportfidelity/policychanges,thenupdateREADME/docs/memory asrequested. Preservecode/config/datawhile running/resuming;mandatorymemory/docsrecordsdo notaltertrainingidentity.

## Report section 7.1 VM table and topology — 11 December 2026 — @jnmonsanto

Added recorded OS/CPU/RAM/disk/IP/runners/services table and inter-VM/release connections schematic, citing allocation/address history. Report is now39pages/14figures (original13shared withREADME); localPDF/LaTeX/ZIP and Overleaf updated. Live compile0errors/2packagewarnings and persisted source verified afterreload; localpages26–27 visually checked. Prior source fingerprint matched before overwrite. No VMprobe/change, codeedit, commit/push. [Checkpoint](snapshots/2026-12-11-report-vm-71.tsv).

## Actual Overleaf downloads added — 11 December 2026 — @jnmonsanto

Saved direct browser downloads underdocs/report: overleaf-export-2026-12-11.pdf(39pages) andoverleaf-source-2026-12-11.zip(17files/14figurePDFs). main.tex/allfigurebytesmatch currentlocalsource;ZIPCRCpasses. ExistinglocalPDF/packagepreserved; actualOverleafPDFdiffersinbytes fromlocalbuild. DownloadwaiterforZIPtimedoutbutexactnewDownloadsfilewasverifiedandcopied. NoGitstaging/commit/push. [Checkpoint](snapshots/2026-12-11-overleaf-download.tsv).


## Approved commit execution — 2026-12-11T15:28:21.158278+00:00 — @jnmonsanto

Approval received from @jnmonsanto for exact98-path documentation/report scope and message `docs(report): reconcile project documentation and final report`, plus push to `origin/final-steps`. Execution pending; no co-author trailer. Four excluded data/model-pointer paths will remain dirty. Final outcomes are deferred after the cutoff.


## Verified documentation commit and push — 2026-12-11T15:30:32.171238+00:00 — @jnmonsanto

Verified commit72564e2117e74438cffba80e5732cec7869ef16a with exact approved message and98paths, no co-author trailer; pushed to origin/final-steps; independent ls-remote matches. Four excluded data/model-pointer paths preserved. Verification whitespace failure triggered normal logging; postcommit records are local/uncommitted, no extra commit. See daily log for correction of earlier whitespace-pass claim.


## Draft documentation PR — 2026-12-11T15:33:35.406493+00:00 — @jnmonsanto

Draft PR #53 created: https://github.com/LAIA-Project/LAIA/pull/53; final-steps→develop, head72564e2117e74438cffba80e5732cec7869ef16a, base264dc083c48dbac084ab24f98b608c66c1a2ca56; onecommit/98files. Documentation/report only; drafttrue, open/unmerged. Local pending pointers and memoryupdates preserved. No newcommit/push/merge.


## Current deployed-model evidence — 2026-12-11T16:06:51.934288+00:00 — @jnmonsanto

Fresh read-only GitHub check confirms latestsuccessful production remains tree/seed42/MLflowflight-delay-modelv11, release r47876601339-1, run47880120419 attempt2 (7December~18:00UTC). Three newer deployments failedbefore rollout; noVMprobe. Matching predictorbytes hash verified without loadingjoblib. Evidence:snapshots/2026-12-11-current-deployed-model.json.


## VM credential removal — 2026-12-11T16:11:49.599050+00:00 — @jnmonsanto

@jnmonsanto explicitly requested removal of VMcredentials. Removed docs/vm/vm-pws.txt from workingtree withoutreading/hash/backup. Deletionuncommitted; currentHEAD/GitHub/historystillcontainfile. No authorization used forcommit/push/historyrewrite. Earlierstandingpreservation exception overridden for thisrequestedremoval; do not restoreautomatically.


## Shorter report and workflow synchronization — 2026-12-11T17:24:25.934646+00:00 — @jnmonsanto

Report synchronized with latest local README/workflow policy and 16:59 evidence;35pages from39,15figures, new Actions event/runner diagram and perhostjobtable. FourauthorstudentIDs andGitHubURL beforeabstract. LocalPDF/package/rootreport and actualOverleafworkflowPDF updated; olderdownloads preserved. LiveOverleaf saved/reloaded/compiled35pages0errors2packagewarnings. No workflow/code/Gitcommit/push/VMchange.


## Five-chapter report revision — 2026-12-11T17:43:08.290975+00:00 — @jnmonsanto

Currentreportis23pages, fiveassignmentchapters,17tables/14figureenvironmentsusing15assets.35/39pageentriesarehistory. ShortdirectSTE-inspiredprose, nofullcomplianceclaim. StudentIDs/repoURL retained. Overleafupdated/reloaded/compiled; rootPDFmatchesactualdownload. NoGitcommit/push/VMchange.


## Exact feature report table — 2026-12-11T18:03:36.144403+00:00 — @jnmonsanto

Currentreport24pages/fivechapters/16tables/15visualassets. Table4 exactlogicalfeatures+derivation/selection covers21model/versionrows; Table5history/contextblockexpansion. Replacesbroaderfeaturetables. Twoearlypilotschemasexplicitlyunverified. Overleafsaved/reloaded; actual24pagePDFmatchesroot. NoGitcommit/push.


## Early pilot logical-schema recovery — 2026-12-11T18:11:14.276946+00:00 — @jnmonsanto

Both previouslyunknown earlypilot logicalschemas recoveredfrom3f5765dprofiles/trainingcode+dated25Octrecords. Table4now23rows;reportstays24pages. Originalignoredartifactsabsent; fittedPCAcount/loadings/vocabularynotrecovered. Overleafsaved/reloaded/compiled24pages2warnings;localPDF/package/rootactualPDFsynced;noGitcommit/push.


## Linkable report references — 2026-12-11T18:17:32.804596+00:00 — @jnmonsanto

Reportrepositoryreferencesnowclickable: featureledger/earlyschemasbibitems,fullpaths/permalinksforotherrepoevidence.24pagesunchanged. NewprovenanceJSONGitHublinkexplicitlypendingpublication; noGitcommit/push. Overleaf/local/root/packageupdatedandPDFURIannotationsverified.


## Latest report commit proposal — 2026-12-11T18:26:30.357484+00:00 — @jnmonsanto

Latestreportcommitproposal awaitsapproval: docs(report): streamline report and document feature provenance; 28exactpaths in docs/planning/REPORT_COMMIT_SCOPE_2026-12-11.tsv. final-steps72564e2→origin/final-steps afterapprovalupdatesdraftPR53. No co-author trailer; unrelatedcode/README/tests/pointers/credentialdeletionexcluded. No staging/commit/push.

### Full-scope clean-checkout proposal — @jnmonsanto — 2026-12-11T18:31:47.479217+00:00

Supersedes report-only scope: all 46 pending paths are proposed, including workflows/tests, README/CI docs, DVC/model pointers, credential deletion and all memory/report artifacts. Exact message: `chore: finalize report, CI safeguards and artifact provenance`. Branch final-steps at 72564e2; normal push to origin/final-steps updates draft PR53 after explicit approval. No staging/commit/push performed. Changed-policy checks14passed; broader selection35passed/1skipped/1failed(missing joblib). See [proposal](../planning/REPORT_COMMIT_PROPOSAL_2026-12-11.md) and [interaction](interactions/2026-12-11.md). Clean success requires logging cutoff and read-only post-success verification; outcomes deferred for next-interaction backfill.

## 2026-12-20 14:29 UTC · @jnmonsanto · defense-1220
Local main 9119f8c (#60) includes 1ecc95e and 54f802e. Clean intake. [Defense guide](../planning/DEFENSE_GUIDE.md) reconciles tree v11 production record, ExtraTrees v13 staging and research. No live checks. See interactions/2026-12-20.md and snapshots/2026-12-20-defense.sha256 (prior Dec 7 temporal report comparison in adjacent TSV, authors unknown).

## 2026-12-21 · [vm-ip-1221](interactions/2026-12-21.md) · identity pending

[Reported addresses](../vm/1_VM-configs.md) are VM1 laia-dev 10.17.0.200 (previously .155), VM2 laia-prod 10.17.0.162 and VM3 laia-monitor 10.17.0.152. DVC still configures .155. Verify the store, MLflow tracking URI and allowed hosts before use. [Monitoring templates](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning) still refer to .230 and .166. Documentation only. No live verification.

## 2026-12-21 · @jnmonsanto · [chore-1221](interactions/2026-12-21.md)

Attribution confirmed for all Dec 21 entries, including the VM inventory update.
Approved documentation and study guide commit on `codex/vm-ips-study-docs`
from develop 8b96572, push to origin and draft PR to develop. Outcomes pending.
The original IP records remain historical. No operational configuration edits.

## 2026-12-21 · @jnmonsanto · [actions-61](interactions/2026-12-21.md)
Verified ba73c5f pushed and [PR #61](https://github.com/LAIA-Project/LAIA/pull/61)
merged into develop as 4391223. [Push CI](https://github.com/LAIA-Project/LAIA/actions/runs/50828851984)
passed. GitHub reports Delivery and Deployment manually disabled. Staging is
active and requires successful Delivery. MLflow repository URI host matches
VM1 .200. No workflow changes, rerun or VM access.

## 2026-12-21 15:32 UTC · @jnmonsanto · [enable-actions-1221](interactions/2026-12-21.md)
Following explicit authorization, re-enabled Delivery and Deployment in
[GitHub Actions](https://github.com/LAIA-Project/LAIA/actions). The subsequent
workflow listing showed all nine records active, including CI and Staging.
This supersedes the earlier disabled state. No run was requested or dispatched.

## 2026-12-21 · @jnmonsanto · [Actions records](interactions/2026-12-21.md)

Fetched develop 4391223 includes PR #61. The approved follow-up captures
the workflow investigation and reactivation, including all pending changes.
No workflow YAML or runtime settings change in this commit. See the daily
log for the publication cutoff and subsequent verification.
