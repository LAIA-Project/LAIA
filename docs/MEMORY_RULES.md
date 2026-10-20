# Memory and interaction recording rules

Authority: José Nuno Monsanto's standing instructions, 2026-10-20, recorded in the daily interaction log. Root [AGENTS.md](../AGENTS.md) applies to every interaction and all tools/providers.

## Storage and navigation

The actual log path is `docs/memory/interactions/YYYY-MM-DD.md` relative to the repository root. References to `memory/interactions` mean this path under `docs`, not a second root-level memory directory. Use Europe/Lisbon calendar dates and ISO 8601 timestamps including the UTC offset when available. Never invent original event times; use `original timestamp unavailable; recorded at …` for backfills. Filesystem modification times and Git commit times are not chat timestamps.

Use existing topic folders for domain records. Use `docs/memory/` for cross-domain state and handoff. Create a new context folder only when no existing context fits. Avoid copying whole existing documents into memory; link to the source, summarize with attribution, and label uncertainties. Keep source references portable and maintain [INVENTORY.md](memory/INVENTORY.md).

## Every-turn procedure

1. Read root rules, current state, latest logs and relevant domain records. Confirm the current user using a verified GitHub username or a name supplied by them. If unknown, ask. Until an answer arrives, append an explicit `identity pending` intake entry with a stable exchange ID; append the answer and a correction linking the same ID. Do not invent attribution or permanently leave records unattributed. For concurrent users, never infer identity from the last person to use the checkout.
2. Immediately append the user prompt verbatim (explicitly redact secrets/personal data when necessary), identity, time, exchange ID and request scope. Record attached text separately with its provenance; do not invent unavailable attachments. An identity answer is itself an interaction to log.
3. Append every user-visible assistant progress update and question verbatim. For tool-based questions record the exact question and answer. Record every tool/action with timestamp, user attribution, tool name, relevant arguments or command, paths/line ranges read, intent, result/exit code, files changed and failures. Exact outputs are optional unless necessary evidence; redacted accurate outcomes are mandatory. Batch calls may share an entry but enumerate every subcall. Capture action details, not hidden reasoning.
4. Append actions promptly; an action may first be recorded as intended/in progress, followed by its observed outcome. Log the logging operation as a bounded batch (target files, append/create operation, result); do not recurse infinitely to log logging itself. Verify writes and report failures. A later correction is appended, never silently substituted.
5. Keep topic findings/decisions and current state up to date, linking evidence and responsible person. Label proposals, accepted decisions, historical claims, live observations and unverified statements. A meeting preference is not proof of work completed. An issue draft is not a created GitHub issue.
6. Before ending the turn, append the exact final answer that will be sent. Record validation and final repository state. If the final answer changes before sending, append the corrected actual answer with its relationship to the earlier draft. Never claim complete historical logging without evidence.

Suggested entry fields: `event_id`, `recorded_at`, `occurred_at` (or unavailable), `user`, `assistant/provider`, `kind`, `request/authorization`, `verbatim text` or `action details`, `outcome`, `evidence`, `related event IDs`. Use fenced blocks for exact prompts/replies so Markdown does not alter wording. Every associated action/reply must carry user attribution or inherit an explicit enclosing exchange attribution.

## Append-only records and concurrent editing

Daily interaction logs are append-only. Do not truncate, rewrite, reorder or deduplicate the original log text. Correct errors with a new attributed entry referencing the original. Current-state summaries/inventories may be refreshed, but log the before/after change and preserve prior snapshots. Preserve transcripts in their original language.

Before appending, reread the tail and use unique IDs (time, author, session suffix/sequence). Serialize local appends when possible. On merge conflicts retain both contributors' entries and original IDs/timestamps. Add a reconciliation entry and a chronological index ordered by original event time, with recording time as tie-breaker; do not pretend backfills occurred at recording time. Unknown original times remain explicitly unknown in their known relative order. Shared records do not authorize an automatic commit, push, PR, fetch or merge.

## Synchronization and consolidation checklist

Before and after every authorized fetch, pull, commit, push, PR operation or merge, and on a memory refresh request, apply the relevant steps below. Record intentions before execution and outcomes only after verification:

1. Record request, identity, exact command/tool, branch/remotes, current HEAD/status, staged/unstaged changes and index flags before the operation. Preserve all existing work and flags. Fetch updates remote-tracking refs, not proof of a working-tree merge or production deployment.
2. Record result, actual local HEAD/branch and remote-tracking state with observation time. Inspect incoming changes and every user's interaction records, not just the current user's log. PR remote state requires a fresh GitHub read; do not derive it from local Git.
3. Consolidate logs without deleting originals. Create/update `docs/memory/interactions/INDEX.md` with chronological date/author/event references, noting late arrivals, conflicts, missing records and unresolved attribution. Retain source timestamp/timezone and add a Lisbon representation when determinable. Preserve local logs not present remotely and newly arrived remote logs; never resolve by choosing one side wholesale.
4. Append findings, decisions, verification and actual commit hashes/PR URLs only when observed. Verify a new commit with `git show`/`git log`; distinguish a commit existing locally from being pushed or merged. Record push result separately. Record failed/rejected operations too.
5. Refresh file inventory/hash snapshot, recent commit history, status and topic notes affected by incoming changes. Read applicable changed instructions before further work. Update the handoff and open findings, without presenting a saved snapshot as current.

## Commit and push recording sequence

1. **Before committing:** record all user prompts, approvals, assistant replies/progress and actions available so far, including the planned commit operation. Refresh and consolidate memory and the interaction index. Inspect branch, HEAD, diffs and index flags; preserve unrelated and pre-existing staged work. Stage only the approved safe paths on the authorized task branch. Immediately before executing the commit, inspect the staged content and verify that the latest approved interaction records, including approval, are present. If the approved scope omits necessary records, disclose the omission and resolve the scope before committing; never silently add unrelated files or credentials. Material changes to the proposal require renewed approval.
2. **After committing:** verify the actual commit with `git show`/`git log`, including its message and paths. Append the observed hash and outcome, then refresh the relevant status/history and memory. These new records are working-tree changes; the commit cannot contain its own final hash. Record failures accurately if no commit was created.
3. **Before pushing:** confirm express push authorization for the branch and destination. Record that authorization, the planned command/destination, and the exact commit(s) intended for upload. Inspect current state and verify which interaction records are already committed and which remain local. Report the coverage boundary. Do not imply that a push will include uncommitted records, and do not create another commit or amend one without express authorization.
4. **After pushing:** verify and record the actual result and observed remote ref when available. Distinguish confirmed success from failure or an uncertain outcome. Refresh/consolidate the affected records and report any logs still local. Push success is not PR approval, merge or deployment evidence.

A push transfers commits only. The commit hash entry, pre-push interaction entries, push outcome and subsequent replies normally remain local until a later expressly authorized commit and push. Carry them forward without deleting or rewriting prior records. Never start an automatic commit/log loop, silently amend, or claim that a single commit/push synchronized events that occurred afterward. Record the final response before sending it, as required by the every-turn procedure.

## Checkpoint file monitoring

At session start, significant work boundaries and synchronization events compare paths, sizes and SHA-256 content hashes against the last snapshot. Include hidden source/workflow files and empty context directories; exclude `.git` internals, dependencies, runtime caches and secret values. Record excluded paths and reasons. Do not hash low-entropy secrets (e.g. password notes); metadata only. Do not store a mutable hash of the append-only interaction log inside itself; record coverage/exclusions and use an external snapshot if needed. Record additions/removals/modifications, attributed author when known and unknown otherwise. Never infer authorship solely from mtime or Git user configuration.

No continuous watcher exists at bootstrap. These checks detect changes when run, not every intervening edit. Keep snapshots under `docs/memory/snapshots/`, and a readable latest overview in `REPOSITORY_STATE.md`. A snapshot should include its own coverage boundary and avoid circular hashes of generated snapshots.

## Security, report evidence and historical gaps

Redact credentials and sensitive personal/customer data explicitly before persisting prompts, replies or tool details. Do not copy emails, unrelated students' names, public-key bodies or temporary signed URLs when they are not needed. Keep necessary team attribution and project account references. Preserve original sensitive documents in place unless a specific change is authorized; memory maintenance does not authorize secret rotation, Git staging or external changes.

Retain technical rationale, alternatives, failures, measurements, raw evidence locations, work ownership and cross-reviews for the eventual detailed report and individual defenses. Do not treat AI authority as evidence. Report exactly what tests ran and what they establish. Reading workflow YAML does not mean it passed; reading a runbook does not mean a VM is configured.

Bootstrap imported the visible chat history with unavailable original message times, and a separate action history. It cannot recover other chats, tool outputs no longer available, or earlier interactions alluded to in the older planning documents. See [handoff history](memory/HANDOFF_HISTORY.md) and [historical transcript](memory/interactions/HISTORICAL_CHAT.md). The user's earlier request to undo/disregard the first reorganization was carried out; its inclusion as historical evidence is authorized by the later explicit export request, not a revival of that plan.

## Explicit repository credential exception

José Nuno Monsanto expressly authorized tracking the existing `docs/vm/vm-pws.txt` on 2026-10-20 as the sole credential-bearing repository file (fail-safe). Include it only within approved commit/push scope; exclude every other credential. Do not duplicate its contents in memory, tool output, issues or PR text. Continue metadata-only inventory without content hashes, and exclude it from Docker build contexts. Preserve the original file unchanged unless separately instructed.
