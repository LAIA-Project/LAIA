# Unified flight training: proposed commit for approval

> **Superseded for approval by the subsequent documentation reorganization.**
> This proposal and its stable scope TSV describe the Stage7 pre-rename checkout.
> Renames, new usage guides and README changes require a fresh actual-file review
> and revised authorization; do not stage or execute this historical list.

Requester **jnmonsanto**, Stage7,8 November2026. **Proposal only**: no files
staged, no commit, push, branch switch, fetch or PR operation.

## Exact proposed message

```text
feat(training)!: unify configurable flight training and delivery

Add multi-model chronological search and complete-seed winner selection.
Separate descriptive feature analysis from model evaluation.
Organize flight code, scripts and tests into contextual packages.
Retire the Iris demo and package the exact MLflow-selected flight artifact.
Preserve fitted-class compatibility and record validation and commissioning gates.

BREAKING CHANGE: flat script commands and non-serialized legacy helper imports
are retired; use contextual python -m entry points. Iris endpoints are removed.

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
```

## Branch and intended destination

- Proposed existing task branch: **`codex/mlflow-actions`**.
- Current local HEAD/base snapshot:
  `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`.
- Local origin/develop is the same SHA, divergence0/0; this is not live remote
  freshness evidence. Reflog records the existing checkout onto this task branch.
- Future push destination, **only if explicitly authorized**:
  `origin` → `refs/heads/codex/mlflow-actions`,
  repository `git@github.com:LAIA-Project/LAIA.git`.
- Proposed eventual PR base: develop. No PR creation/merge is authorized.
- Branch currently tracks origin/develop. Never use an unqualified push that
  could target develop. Do not create/switch a new branch over this dirty checkout.

Refresh remote refs under separate authorization before synchronization or
publication. If incoming changes affect scope/message/base/destination, resolve
deliberately, revalidate and seek renewed approval. No force-push/amend planned.

## Specific proposed scope

[The TSV](UNIFIED_TRAINING_COMMIT_SCOPE.tsv) lists **every currently changed or
untracked path**, its Git status and proposed inclusion/exclusion. It is a path
review inventory, **not a staging command** or a promise that future files qualify.
Proposed inclusion consists of:

1. Complete flight library/script/test contextual migration and compatibility
   exports, including old-path deletions/new package files and package initializers.
2. Model/config/search/training/Delivery/MLflow implementation; pinned CPU/schema/
   tracking requirements, runtime/training Dockerfiles and active workflows.
3. Migration-coupled serving/monitoring import, directory-COPY/ignore/Compose and
   operator-document updates; no new monitoring policy or VM provisioning.
4. Five explicitly approved Iris-only removals, including the separately approved
   root test. Generated model artifacts are not included.
5. Feature-only notebook, historical feature/model/MLflow study and decision
   evidence directly related to this work, current guides/stage plan.
6. Shared state/findings/inventory/handoff/index and November7–8 attributable
   interaction records; named model/research/reorganization and Stage3–7 snapshots.

The proposal intentionally covers the coherent accumulated feature/training work
since HEAD, not just the final Delivery adapter. A Stage6-only file selection
would omit required earlier shared engine/models/context packages.

Excluded and preserved locally:

- October28 interaction additions, November4 synchronization log/checkpoints,
  pre-existing consolidated-context additions and other earlier snapshot batches.
  These concern separate synchronization/operational history; do not silently
  include them to make the checkout clean.
- Separate historical Q4 census report; its provenance remains linked and local.
- Any credentials, ignored data/artifacts/environments/caches, runtime model bytes
  or files not explicitly in the inclusion list. The existing credential exception
  file is unchanged and **not in this proposed commit**.

Some included shared summary/daily files also contain earlier attributable entries:
their existing content must be preserved and reviewed, not rewritten as only this
stage's contributions. Exclusion is not deletion and does not revoke memory
retention. The proposed commit **will leave the checkout dirty** with excluded
records; this is intentional and must be acknowledged before approval.

## Safety and validation notes

- Index empty; no non-H skip-worktree/assume-unchanged flags observed. No staged
  work touched. Live final state must be refreshed immediately before any commit.
- Model binary deletion is metadata-only; no deserialization/secret file inspection.
- Local obvious private-key/GitHub-token/access-key marker check of selected
  source/config/task narrative/November7–8 logs returned no matches. This is a
  bounded content check, **not an exhaustive secret/security certification**.
  Final included logs/snapshots still require safe-path/content review at staging.
- Actual Stage6 software688/21 skipped, actual image14+training1 and temporary
  MLflow2 passed; no Stage7 code change or need to rerun those suites.
- Historical daily logs contain verbatim trailing spaces; preserve them rather
  than formatting transcripts to satisfy a blanket diff-whitespace check.
- Main currently deploys automatically on push. See
  [bootstrap/resource plan](../cicd/8_UNIFIED_TRAINING_COMMISSIONING.md) before any
  reviewed main synchronization; no production pause/disable has been performed.

## Approval and execution boundary

Stage7 approval allows this proposal, **not its execution**. Require a fresh
explicit authorization identifying this exact message, branch and inclusion list,
and whether permission covers local commit only or also its push. PR/merge/VM/
settings/workflow operations remain independent.

Immediately before an approved operation:

1. Reread live status/diff/index flags and the exact inclusion manifest; preserve
   unrelated work. Recheck actual included content and authorization.
2. Refresh/consolidate available memory; append approvals/exact operations and a
   clearly marked logging cutoff with pending outcome, under the memory rules.
3. Stage only approved named paths; verify staged contents/message and excluded
   work. If cutoff/approval recording materially expands scope, obtain renewed
   approval rather than staging broadly.
4. Commit, then authorized push only. Read-only verify actual commit hash,
   destination/result and tracked/staged/untracked state; report intentional
   dirty exclusions. Post-success logs/final reply follow deferred backfill rules.
5. On failure/uncertainty, return to normal logging; never silently amend/create
   another commit or delete/stash work to obtain a clean checkout.
