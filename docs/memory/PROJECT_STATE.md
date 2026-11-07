# Current project state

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
