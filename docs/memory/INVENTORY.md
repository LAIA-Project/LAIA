# Repository and documentation inventory

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Initial audit: 2026-10-20 for José Nuno Monsanto. Paths below are relative to the repository root. Every original non-`.git` file was enumerated; text source/workflow/documents were read, PDFs text-extracted, the credential note handled without exposing its value, and the serialized model inspected as bytes only. See inspection boundaries below. Read current files before acting on this snapshot. This inventory describes purpose and behavior, not verified execution.

## Root source and model

| Path | What it contains / how it is used |
| --- | --- |
| `AGENTS.md` | Shared provider-independent entry instructions created in this setup: project context, mandatory language/logging/identity rules, independent authorization boundaries, docs routing and evidence handling. Load before all work. |
| `README.md` | Team onboarding guide requested 20 October: safe allowlisted Docker demo build/run, current CI/CD behavior versus planned flight system, AI startup prompt, documentation routing, explicit action/commit/push/PR/merge authorizations, task branches from develop, independent approval and append-only memory conflict reconciliation. Commands documented, not deployed/tested end to end during authoring. Root entry-point exception expressly requested by user. |
| `app.py` | Flask app; imports joblib/NumPy and immediately loads `model_data/model.pkl` using a relative path. POST `/predict` reads a single `features` vector and returns numeric `prediction`; POST `/predict_batch` reads vectors and returns integer `predictions`. Direct execution starts development server on `0.0.0.0:8000`. No `/classify`, explicit schema validation, readiness or durable event logging. Importing it executes model deserialization. |
| `train.py` | Loads scikit-learn Iris, fits `LogisticRegression(max_iter=200)` on all rows, writes `model_data/model.pkl` with joblib. No held-out evaluation, BTS ingestion, MLflow, config, temporal split or model registry. Executing overwrites the tracked model; not executed in this audit. |
| `test_api.py` | Two Flask test-client tests importing the actual app/model: one checks successful single prediction and presence of its key; the other checks batch response count of ten. Uses Iris vectors. Does not establish flight contract, class correctness, validation, unseen categories, parity or concurrency. Not run in inventory work. |
| `requirements.txt` | Unpinned Flask, scikit-learn, joblib, NumPy and requests. pytest installed separately in CI. No lockfile or declared MLflow/DVC/FastAPI/monitoring dependencies. |
| `Dockerfile` | `python:3.10`, `/app`, pip install requirements, `COPY . .`, then `python app.py`. Training not performed at image startup. Entire repository/build context is copied without a current ignore file, including local docs if built from this working tree. |
| `model_data/model.pkl` | Tracked serialized joblib/pickle model asset loaded by app and replaced by training. Training source suggests Iris logistic regression; exact stored object/weights not verified. A non-executing opcode scan encounters joblib binary data at byte 537; that is an inspection limit, not proof of corruption. File size/hash recorded in snapshot, never unpickled in this setup. |

## Automation: `.github/workflows/`

| Path | Current source behavior |
| --- | --- |
| `.github/workflows/1_ci.yml` | Workflow `CI`; pull requests/pushes targeting develop; hosted Ubuntu, Python 3.10, pip requirements + pytest, `pytest -v`. Read-only contents, per-ref concurrency cancels earlier runs. No lock/lint/build/flight quality gates. |
| `.github/workflows/2_delivery.yml` | `Delivery`; successful CI workflow_run on develop, admitted only for push in this repository. VM runner `flight-training`; checkout exact upstream tested SHA; train in Python container; build/push lowercase GHCR `ml-flask-app` image tagged by run/attempt, record immutable digest. Candidate JSON links source SHA/tree/CI run, delivery identity and model SHA-256. Requires writable `/srv/releases`; stores/upload artifact `release-candidate` with 90-day retention. No MLflow or BTS lineage. |
| `.github/workflows/3_staging.yml` | `Staging`; successful Delivery in same repository; runner `flight-staging`. Downloads candidate from exact upstream run; checks candidate phase/repository/develop branch; pulls digest, starts temporary loopback container, waits via Iris `/predict`, checks numeric prediction and two-row batch count. Always attempts cleanup; writes staging pass/fail record referencing candidate checksum and persists `/srv/releases`. Uploads `staged-<source tree>` only after checks pass; explicitly fails failed checks. No actual flight contract/load/event/parity gates. |
| `.github/workflows/4_deployment.yml` | `Deployment`; main pushes or manual source SHA, manual admitted only from main. Runner `flight-production`; checkout selected source, resolve tree, find nonexpired matching `staged-<tree>` artifact via GitHub read, verify candidate tree/repository and staging checksum/pass. Pull exact digest, replace persistent `flight-api` at port 8000, probe Iris endpoint, attempt prior-image restart on failed candidate. Writes chained deployment record and workflow artifact; uses `/srv/releases` if writable. Production concurrency serialized. Does not prove live evaluator reachability or current deployment. Rollback path does not probe restored image. |

Workflow labels, `/srv/releases`, JSON artifacts and image namespace above are observed source contracts. Older plans use `/srv/laia/releases`, different filenames, main-driven chains and `laia-serving` images: do not assume equivalence without reconciliation.

## `docs/assignment/` — assignment and team authority

| Path | Contents / use |
| --- | --- |
| `docs/assignment/mlops_project_flight.v1.1.pdf` | Professor's full assignment, v1.1 of 12 October 2026. Defines flight-delay classes/population, legal pre-departure data, 2022–2023 development years, raw BTS batch `/classify` contract, validation/unknown categories, delayed-label and subgroup monitoring, minimum VM architecture, milestones, deliverables/grading and individual understanding requirements. Clean extraction succeeded; primary requirements source. |
| `docs/assignment/groups_v2.pdf` | Administrative group roster. Group 6: José Nuno Monsanto, André Silva, Bruno Su Du, Miguel Santos. No technical requirements. Other groups' names are not copied into new memory. |

## `docs/cicd/` — pipeline tasks and release documentation

| Path | Contents / use |
| --- | --- |
| `docs/cicd/implementation_plan_cicd.md` | 15-section planning document (13 October, infrastructure authority revision 16 October). Maps professor tutorial's CI/delivery/staging/deployment responsibilities to hosted CI, VM1 training/staging, VM2 production, VM3 monitoring or two-VM fallback. Defines profile migration, tutorial fixes, immutable source/data/model/image manifests, phase checksum chains, trusted automatic/manual admission, search/selection policy and quality gates, secrets/permissions, delayed-label monitoring, optional CT/DVC and checkpoint increments. Refers to old owner/repository and proposed modules/files; does not establish implemented state. |
| `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` | Byte-identical duplicate of VM context sheet below (verified 20 October). Keep it for historical organization; no deduplication performed. Contains architecture, concrete allocation, security, ordered command-level provisioning, GitHub/runner adaptation and commissioning checklist. Its old links/owner references need reconciliation. |

## `docs/dvc/` — data versioning

Initially empty directory retained by user. Intended for DVC/lineage design, data snapshot/version decisions, remote configuration documentation without credentials, pipeline provenance and clean-checkout reproduction evidence. No DVC code/configuration exists in the initial checkout. Empty directories are not retained by ordinary Git without a tracked file; no placeholder was added just to imply implementation.

## `docs/feature-engineering/` — acquisition and data science

| Path | Contents / use |
| --- | --- |
| `docs/feature-engineering/DATASET_PLAN.md` | 11-section BTS acquisition and ground-truth plan, 13 October. Describes prior read-only inspection of official field/download pages (not rechecked online in this setup). January–December 2022 and 2023, geography All, same reporting-carrier table. Recommends 19-field compact acquisition; separates predictor candidates, eligibility/target and audit identity. Discusses aliases/CSV headers, manual/prezipped/verified scripted acquisition tradeoffs, no guessed archive URLs, immutable originals/Parquet manifests and quality counts, temporal EDA/feature experiments and raw-record API/monitoring implications. Has no downloaded dataset. Its “current page selection” statements are historical, not current browser state. |

Eight proposed predictors: `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`, `CRS_DEP_TIME`, `CRS_ARR_TIME`, `CRS_ELAPSED_TIME`, `DISTANCE`. Labels/filters: `ARR_DELAY`, `CANCELLED`, `DIVERTED`, excluded from `X`. Audit alternatives include flight number/carrier and airport IDs and calendar columns. Actual downloaded/evaluator schema remains to verify. Scheduled HHMM parsing, unknown categories and training-only transforms are core safeguards; PCA/LDA cannot legalize leaked outcomes.

## `docs/meetings/` — original minutes and attributable decisions

| Path | Contents / use |
| --- | --- |
| `docs/meetings/Ata Reunião 1 10 13.txt` | Portuguese original minutes, meeting #1 dated 10/13 (year not explicit). Mentions Codex/Claude for reading assignment; debate of 2 versus 3 VMs, three preferred but two-VM professor pipeline first; André/Bruno on student GitHub benefits; André/José prefer feature engineering and initial models, Bruno GitHub work, Miguel server configuration. Weekly Tuesday 21:15, ~15-minute bullet-point meeting. Retain exact source wording/typos, distinguish preferences/assignments from verified completion. |
| `docs/meetings/Ata Reunião 2 10 20.txt` | Original Portuguese meeting #2 minutes, 20 October (year inferred). MLflow/Grafana topics; Miguel’s reported VM/two-runner setup and prior test; unresolved GitHub Actions/VPN connectivity question; José’s contribution attribution, README and agent-recording reminders. Meeting claims, not live verification. Added by requesting user; original preserved. |

Future issue/TODO extraction stays local until a specific GitHub write is requested. Preserve speaker/decision attribution; ask when minutes do not identify a decision-maker rather than guessing.

## `docs/model-development/` — modeling evidence

Initially empty directory retained by user. Intended for model-development planning, comparative experiment summaries, temporal evaluation, model cards, class/subgroup metrics and accepted modeling decisions. Existing general model proposals remain in the implementation plan; they are not fitted/benchmarked flight models. New model notes belong here rather than generic memory when context fits.

## `docs/planning/` — cross-domain plans and tutorial reference

| Path | Contents / use |
| --- | --- |
| `docs/planning/IMPLEMENTATION_PLAN.md` | 15-section engineering roadmap, initially 12 October, three-VM revision 13 October and infrastructure authority update 16 October. Separates assignment requirements from recommendations; evaluator clarifications, two/three-VM topology/migration, ingestion and label legality, strict prediction-time leakage controls, chronological folds and holdout, macro/per-class/subgroup metrics and ROC/PR, EDA/H-tests/scaling/PCA/LDA, bounded model ladder, MLflow lineage, robust shared API predictor, CI/CD, durable events/delayed labels/drift/alerts, optional CT/DVC, meaningful tests, weekly schedule and definition of done. Original folder-state claims describe the planning date, not today's checkout. Parent lab references are outside the new project scope. |
| `docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md` | Review of `joaoplay/laia-tutorial` snapshot `5649bc3c69728c98195227b977a36b80ab232660`. Explains four-stage structure, wrong workflow_run source identity, skipped manual/E2E paths, premature staging alias, moving tag/model divergence, ephemeral deployment, weak placeholder tests and missing flight/monitoring capabilities. Recommends deliberate reuse with attribution and project-specific implementation. Describes that tutorial snapshot, **not** these local workflow files. Links not re-fetched during this audit. |
| `docs/planning/Projeto LAIA Anotarions.pdf` | Annotated assignment copy. Extracted text equals clean assignment, but pdftotext emits damaged flate-stream warning. All eight pages were rendered and visually inspected during setup: highlights emphasize 2022–2023 development data, future-year/eligibility restrictions, MLflow/DVC, automation, efficient resources, baseline checkpoint, report documentation and the grading/pass threshold. These highlights add emphasis, not new requirements. Page 5 architecture diagram matches the clean copy (VM1 tracking/optional data versioning; VM2 serving and monitoring). Preserve original copy; use clean assignment as textual requirements authority. |

## `docs/vm/` — infrastructure inventory and runbooks

| Path | Contents / use |
| --- | --- |
| `docs/vm/VM-configs.md` | Compact declared VM allocation table: Ubuntu 22.04, VM1 dev/training/staging 6 CPU/8 GiB/50 GB `.202`, VM2 production 2 CPU/4 GiB/25 GB `.230`, VM3 monitoring 2 CPU/4 GiB/25 GB `.166`. Includes host and disk names. Documentary inventory, no live capacity verification in this setup. |
| `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` | 833-line consolidated runbook, prepared 15 October/revised 16 October. Sections 1–8: architecture/selected resources, staging-production parity, prerequisite inventory/TBDs, network/credential ownership, bootstrap/runner/MLflow/production/monitoring/backups, four-stage release/immutable identity, proposed config/tree, commissioning A01–A17 and sources. Section 9: ordered portal/OS/SSH/firewall/TLS/Docker/storage/proxy and per-VM service procedures with placeholders, runner privilege, monitoring/labels/backups. Section 10: old BrunoSuDu repository settings, role-specific three-runner registration, tutorial adaptation, GHCR/config delivery and initial diagnostics. Commands are recipes, not execution evidence; many referenced files remain absent. |
| `docs/vm/VM_USERS_CONFIG.md` | Individual VM account creation/sudo and SSH-key installation/hardening, verification in a second session, and migration of mistaken `adms-laia` account to `amds-laia`. Other account identifiers: `brunodu`, `miguels-laia`, `jnac-laia`. Contains public keys; bodies not duplicated in new memory. Describes an `admin` password-login exception unlike the generic consolidated SSH policy; confirm actual approved host policy before changing it. Some commands replace authorized_keys or retire accounts; never execute them as part of a read/planning request. |
| `docs/vm/VM1_runner_setup.md` | Focused Docker/runner user/directory/registration/service/verification guide for training+staging, variables/secrets and diagnostics. Source uses old repository and wrong production IP versus inventory. References absent diagnostic workflows and older workflow names. Root-equivalent Docker access explicitly acknowledged. Not proof services were installed or passed diagnostics. |
| `docs/vm/vm-pws.txt` | Existing sensitive credential note. Content reviewed only through a redacting inspection boundary; value withheld from output/new records. Preserve in place, metadata-only inventory, no content hash because low-entropy secret hashing risks disclosure. Do not stage, publish or include in build context. |

## Memory documents created for this handoff

| Path | Purpose / maintenance |
| --- | --- |
| `docs/MEMORY_RULES.md` | Detailed every-turn recording, append-only corrections, author identification, concurrency, sync/consolidation, file monitoring, redaction and final-report evidence procedure. |
| `docs/memory/PROJECT_STATE.md` | Portable current-context summary: group, requirements, source versus plans, infrastructure, meeting context, authorization and handoff. Refresh with provenance. |
| `docs/memory/INVENTORY.md` | This file; explanatory inventory and reading map for all source/docs and generated memory. |
| `docs/memory/OPEN_FINDINGS.md` | Attributed observed discrepancies, limitations and proposed follow-ups; no remote issues created. |
| `docs/memory/HANDOFF_HISTORY.md` | Visible chat's actions and project migration history, including undone work and evidence limitations. |
| `docs/memory/REPOSITORY_STATE.md` | Timestamped local branch/remotes/status, recent commits, index flags and monitoring baseline. A saved snapshot, not live GitHub/deployment state. |
| `docs/memory/snapshots/2026-10-20-initial-files.tsv` | Original pre-setup file manifest: relative paths, sizes, SHA-256 (secret excluded). Used to verify original source/docs stayed unchanged. |
| `docs/memory/snapshots/2026-10-20-setup-files.tsv` | Post-setup monitoring baseline including new instructions/docs except recursive memory logs/snapshots; explicit exclusions recorded alongside Git state. |
| `docs/memory/snapshots/2026-10-20-final-files.tsv` | Final static-file snapshot after PDF visual-review notes and final documentation verification; prior snapshots retained. |
| `docs/memory/snapshots/2026-10-20-readme-files.tsv` | Static-file monitoring checkpoint after README authoring and the new branch/review policy; earlier baselines retained. |
| `docs/memory/interactions/2026-10-20.md` | Append-only dated setup interaction/action record, attribution and exact prompt/replies. Backfills marked with unknown original times. |
| `docs/memory/interactions/HISTORICAL_CHAT.md` | Verbatim visible user/assistant message backfill predating setup, preserving the initial undo/disregard request. No fabricated timestamps or unavailable chats. |
| `docs/memory/interactions/INDEX.md` | Chronological exchange/source index and consolidation coverage; reconcile all users at synchronization events. |

## Inspection boundaries

`.git/` is Git-managed metadata, not documentation memory. Status/remotes/index flags/recent history were read through Git; object database, hooks and credential configuration were not exhaustively dumped. All original 24 working-tree files outside `.git` are represented here and in the initial manifest. There were ten tracked implementation/workflow/model files and fourteen pre-existing docs files.

Binary model was not loaded/executed; model semantics cannot be certified by a filename or training script. PDFs were text-extracted; all eight annotated-assignment pages were additionally rendered and visually inspected, with clean assignment pages 4–5 reviewed for architecture comparison. Rendered content was readable despite the damaged-stream warning; this does not establish structural PDF integrity or recover any nonrendered hidden annotations. No source execution, Docker build, tests importing pickle, host configuration, network source revalidation, Git fetch/pull, commit, push or remote write was part of this documentation setup. No continuous watcher runs. Empty docs contexts are documented explicitly, not mistaken for missing implementation directories.

## Tracking and credential authorization update — 2026-10-20T17:53:29+01:00

José Nuno Monsanto authorized tracking all remaining original documentation, including existing docs/vm/vm-pws.txt as the sole credential-bearing fail-safe. Earlier exclusion references are historical. Contents remain excluded from memory/tool output and metadata-only checkpoints; build context still excludes docs. Second documentation commit/push authorized and being prepared on codex/team-ai-workflow; no PR/merge. Snapshot additions since README baseline are preserved under docs/memory/snapshots and identified in dated repository checkpoints.

## Logging cutoff policy update — 2026-10-20T18:26:49+01:00

AGENTS.md, docs/MEMORY_RULES.md and README.md now describe successful commit/push cutoff with chat-only results followed by next-interaction backfill. Existing dated snapshots/logs remain historical evidence; no continuous service added. Current checkpoint is listed in REPOSITORY_STATE.md.

## CI/CD summary added and reviewed — 2026-10-20T20:26:42+01:00

- `docs/cicd/CICD_SUMMARY.md`: requester-added overview of commit 4429874/four-stage scaffold pipeline, manifests/digests/tree identity/prerequisites/recovery. Original unchanged; source claims require qualifications.
- `docs/cicd/CICD_SUMMARY_REVIEW.md`: static comparison with actual workflows; conditional audit records, unverified rollback, Iris-versus-flight distinction, candidate null chain root, readiness timeout limit and tracked-credential build context. No execution or fixes.

## Meeting #2 additions — 2026-10-20T20:55:15+01:00

`docs/meetings/Ata Reunião 2 10 20.txt` now includes five user-added follow-up lines: VM1 app Docker exposure/Nginx, agent synchronization/rules, MLflow script and promotion exploration, app/MLflow Compose, and José’s personal-machine code integration. Original text retained, no implementation evidence. See dated PROJECT_STATE entry for analysis and unresolved scope.

## VM expansion review — 2026-10-22T10:16:12.613993+01:00 — José Monsanto

Today’s VM troubleshooting log: interactions/2026-10-22.md; chronological index updated. Checkpoints: snapshots/2026-10-22-vm1-intake-files.tsv and snapshots/2026-10-22-vm-expansion-review-files.tsv. Three screenshot-verified root expansions; original screenshots referenced as temporary attachments, not durable copies.

## VM1 release-permission work — 2026-10-24 — brunodu

- docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md: attributed manual VM1 handoff, exact ACL commands, verified historical Delivery failure, two-line workflow fix, actual local Linux ACL/syntax evidence and remaining real-run/legacy-directory limits.
- .github/workflows/2_delivery.yml and 3_staging.yml: release subdirectory creation now explicitly uses mode 0770; other behavior unchanged in this patch.
- interactions/2026-10-24.md: attached request verbatim, language preference, reads/edits/validation/failures and commit proposal; no commit or remote mutation.
- interactions/2026-10-22.md: existing José Monsanto history preserved; late brunodu CI/CD inspection backfill appended with unknown original clock times and original attachment.
- snapshots/2026-10-24-brunodu-before-fetch-files.tsv and snapshots/2026-10-24-brunodu-final-files.tsv: work-boundary file/hash checkpoints; credential note metadata only, .git/caches/interactions/snapshots excluded from content hashes. The second checkpoint is produced at final verification; do not infer a continuous watcher.

### Approved-scope pre-commit checkpoint — 24 October 2026 — brunodu

The prior two standalone 24 October file snapshots remain preserved. A fresh checkpoint is embedded in REPOSITORY_STATE.md to retain the approved 13-path scope; interaction/snapshot/cache/Git contents, credential hashes and the checkpoint-containing overview itself are excluded. Approval and logging cutoff are in interactions/2026-10-24.md; no new repository file introduced.


### Push-only checkpoint — 24 October 2026 — brunodu

No new source file or implementation change. Existing local commit da975b4 verified; current uncommitted additions are mandatory interaction/state/index/handoff/checkpoint records. A safe pre-push checkpoint is embedded in REPOSITORY_STATE.md, excluding credential content hashes, self-reference and generated/log/cache/Git contents. Prior snapshots remain unchanged.


### Outline-only exchange — 24 October 2026 — brunodu

Existing daily log now contains verified da975b4 push backfill, exact current outline request, planning evidence and final outline. No separate outline artifact, implementation file, new snapshot file, commit or remote write created. Refreshed current state/index/handoff and embedded safe work-boundary checkpoint in REPOSITORY_STATE.md; existing records retained.


### Implemented local CI hardening — 24 October 2026 — brunodu

New implementation files: .dockerignore (default deny), .gitignore (generated Python cache only), .github/actionlint.yaml (known runner labels), requirements-dev.txt (pinned test dependencies), scripts/__init__.py, scripts/prepare_build_context.py (explicit new context), scripts/train_fixture_model.py (existing training in temp output), scripts/smoke_api.py (bounded stdlib HTTP checks), tests/test_build_context.py and tests/test_workflow_policies.py (packaging/authorization/admission regression gates). Updated four workflows, Dockerfile, runtime requirements, API tests and README. New narrative evidence/PR/bootstrap plan: docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md. No full Flight Delay implementation. Snapshot for this boundary is created after final memory refresh; old checkpoints retained.


### Approved hardening publication — 24 October 2026 — brunodu

Existing 27-path inventory/snapshot retained; new pre-commit checkpoint embedded in REPOSITORY_STATE.md rather than add a 28th path or overwrite the prior snapshot. PR #9 now exists; approval/initial-head/body evidence is in interactions/2026-10-24.md. The source remains the previously validated implementation.

## 2026-10-25T12:32:28.381790+00:00 — jnmonsanto fetch records
New 2026-10-25 daily log, fetched-interaction navigation and file checkpoint under memory; fetched source files remain in origin/develop only.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Complete checkpoint inventory — 2026-10-25T12:57:34.252764+00:00 — jnmonsanto

At intake, 99 eligible files were present. Each path below was checked; source semantics remain as previously reviewed because source hashes are unchanged. Snapshot files are historical checkpoints, not current state. Exclusions: .git internals, protected tool configuration, dependencies/caches and symlink targets. Credential note received size-only coverage; model received a byte hash without deserialization. Empty context directories: docs/dvc, docs/model-development.

| Path | Coverage |
| --- | --- |
| `.dockerignore` | Text identity and structural/context reconciliation |
| `.gitignore` | Text identity and structural/context reconciliation |
| `AGENTS.md` | Text identity and structural/context reconciliation |
| `Dockerfile` | Text identity and structural/context reconciliation |
| `README.md` | Text identity and structural/context reconciliation |
| `app.py` | Text identity and structural/context reconciliation |
| `requirements-dev.txt` | Text identity and structural/context reconciliation |
| `requirements.txt` | Text identity and structural/context reconciliation |
| `test_api.py` | Text identity and structural/context reconciliation |
| `train.py` | Text identity and structural/context reconciliation |
| `.github/actionlint.yaml` | Text identity and structural/context reconciliation |
| `.github/workflows/1_ci.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/2_delivery.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/3_staging.yml` | Text identity and structural/context reconciliation |
| `.github/workflows/4_deployment.yml` | Text identity and structural/context reconciliation |
| `docs/MEMORY_RULES.md` | Text identity and structural/context reconciliation |
| `docs/assignment/groups_v2.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/assignment/mlops_project_flight.v1.1.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/cicd/CICD_IMPLEMENTATION_REPORT_2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CICD_SUMMARY.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CICD_SUMMARY_REVIEW.md` | Text identity and structural/context reconciliation |
| `docs/cicd/CI_VALIDATION_AND_COMMISSIONING.md` | Text identity and structural/context reconciliation |
| `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` | Text identity and structural/context reconciliation |
| `docs/cicd/implementation_plan_cicd.md` | Text identity and structural/context reconciliation |
| `docs/feature-engineering/DATASET_PLAN.md` | Text identity and structural/context reconciliation |
| `docs/meetings/Ata Reunião 1 10 13.txt` | Text identity and structural/context reconciliation |
| `docs/meetings/Ata Reunião 2 10 20.txt` | Text identity and structural/context reconciliation |
| `docs/memory/CONSOLIDATED_CONTEXT.md` | Text identity and structural/context reconciliation |
| `docs/memory/HANDOFF_HISTORY.md` | Text identity and structural/context reconciliation |
| `docs/memory/INTERACTION_CATALOG.md` | Text identity and structural/context reconciliation |
| `docs/memory/INVENTORY.md` | Text identity and structural/context reconciliation |
| `docs/memory/OPEN_FINDINGS.md` | Text identity and structural/context reconciliation |
| `docs/memory/PROJECT_STATE.md` | Text identity and structural/context reconciliation |
| `docs/memory/REFRESH_COVERAGE_2026-10-25.md` | Text identity and structural/context reconciliation |
| `docs/memory/REPOSITORY_STATE.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-20.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-22.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/2026-10-25.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/HISTORICAL_CHAT.md` | Text identity and structural/context reconciliation |
| `docs/memory/interactions/INDEX.md` | Text identity and structural/context reconciliation |
| `docs/memory/snapshots/2026-10-20-agents-commits-172611-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-approval-172358-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cicd-precommit-204535-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cicd-review-202642-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-clean-cutoff-182649-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-commit-proposal-172756-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-conventional-172141-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-cutoff-precommit-183129-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-final-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-initial-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting-additions-precommit-205648-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-195534-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-additions-205515-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-meeting2-precommit-195933-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-postpush-173629-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-precommit-173458-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-readme-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-readme-route-172703-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-recording-flow-173235-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-second-postpush-175512-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-second-precommit-175329-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-session-171922-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-setup-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-20-track-docs-174405-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-22-vm-expansion-review-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-22-vm1-intake-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-brunodu-before-fetch-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-brunodu-final-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-24-ci-hardening-local-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-develop-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-english-memory-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-fetch-files.tsv` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-fetched-interaction-index.md` | Historical checkpoint inventory |
| `docs/memory/snapshots/2026-10-25-refresh-files.tsv` | Historical checkpoint inventory |
| `docs/planning/IMPLEMENTATION_PLAN.md` | Text identity and structural/context reconciliation |
| `docs/planning/Projeto LAIA Anotarions.pdf` | PDF byte identity; prior text/metadata review retained |
| `docs/planning/TUTORIAL_REPOSITORY_ANALYSIS.md` | Text identity and structural/context reconciliation |
| `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM-configs.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM1_runner_setup.md` | Text identity and structural/context reconciliation |
| `docs/vm/VM_USERS_CONFIG.md` | Text identity and structural/context reconciliation |
| `docs/vm/vm-pws.txt` | Metadata only; credential contents excluded |
| `model_data/model.pkl` | Binary hash; no deserialization |
| `scripts/__init__.py` | Text identity and structural/context reconciliation |
| `scripts/prepare_build_context.py` | Text identity and structural/context reconciliation |
| `scripts/release.py` | Text identity and structural/context reconciliation |
| `scripts/rollout.py` | Text identity and structural/context reconciliation |
| `scripts/runner_preflight.py` | Text identity and structural/context reconciliation |
| `scripts/runtime_workspace.py` | Text identity and structural/context reconciliation |
| `scripts/smoke_api.py` | Text identity and structural/context reconciliation |
| `scripts/train_fixture_model.py` | Text identity and structural/context reconciliation |
| `tests/test_build_context.py` | Text identity and structural/context reconciliation |
| `tests/test_release.py` | Text identity and structural/context reconciliation |
| `tests/test_rollout.py` | Text identity and structural/context reconciliation |
| `tests/test_rollout_docker.py` | Text identity and structural/context reconciliation |
| `tests/test_runtime_workspace.py` | Text identity and structural/context reconciliation |
| `tests/test_workflow_policies.py` | Text identity and structural/context reconciliation |

## L03 adaptation additions — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
- `docs/feature-engineering/L03_ADAPTATION_PLAN.md`: detailed proposed adaptation, evidence, review gates and validation choices.
- `docs/memory/snapshots/2026-10-25-l03-plan-files.tsv`: boundary checkpoint; excludes Git/dependencies/caches/protected directories and snapshot subtree; credential metadata only. Captured before final memory appends; not a continuous watcher.

## Flight adaptation inventory — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
- `configs/flight_features.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/__init__.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/features.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/data.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/model.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/evaluation.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/api.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `laia_flights/contract.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `flight_app.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `scripts/download_bts.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `scripts/train_flights.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `requirements-flight-dev.txt` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `notebooks/01_flight_features_baseline.ipynb` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_flight_features.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_flight_api.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `tests/test_bts_acquisition.py` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/FEATURE_CONTRACT.md` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/BTS_SOURCE_MANIFEST.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `docs/feature-engineering/flight-openapi.json` — new local feature-stage implementation/evidence; see FEATURE_CONTRACT for responsibilities.
- `data/raw/bts/`: ignored24 original ZIPs/manifest; raw archive checksums preserved in domain manifest. `artifacts/flight-pilot-20261025/`: ignored trusted new pilot artifact/report/config, not production.
- `docs/memory/snapshots/2026-10-25-flight-implementation-files.tsv`: source/document boundary checkpoint; data/artifacts covered separately, secret metadata-only.

## Flight comments checkpoint — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
`snapshots/2026-10-25-flight-comments-files.tsv` records current source/document hashes after annotation. Coverage excludes Git/protected paths/dependencies/caches/data/artifacts/snapshot subtree; credential metadata only. No new implementation paths beyond existing annotated files.

## L03 analysis inventory — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
- `laia_flights/experiments.py`: shared safe-feature association/selection/projection/grid code, with complete serializable predictors.
- `laia_flights/eda_plots.py`: numeric violins, nominal comparisons, ROC and PCA/LDA plot helpers.
- `tests/test_flight_experiments.py`: eight new leakage/selection/projection/inference tests.
- `notebooks/01_flight_features_baseline.ipynb`: expanded19-cell source notebook, no stored outputs.
- `docs/feature-engineering/L03_FEATURE_EXPERIMENTS.md`: methods and limitations; `L03_PILOT_RESULTS_2026-10-25.md`: corrected real pilot evidence.
- `artifacts/feature-experiments-20261025-182902-895963/`: ignored executed pilot notebook,45PNG figures, screening/comparison CSVs and source/data/config-hashed JSON evidence. Earlier synthetic and pre-label-correction runs retained separately.
- `docs/memory/snapshots/2026-10-25-flight-eda-files.tsv`: boundary checkpoint; raw data/artifacts covered separately by experiment manifests.

## Correlation preview — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Updated21-cell notebook and L03_FEATURE_EXPERIMENTS.md protocol. Ignored artifacts/feature-experiments-20261025-183433-039260 holds fresh8-cell EDA preview,14figures and correlationCSV. New checkpoint snapshots/2026-10-25-flight-correlation-files.tsv excludes raw/artifact assets (separate evidence), protected dirs/Git/dependencies/cache/snapshot subtree; credential metadata only.

## Environment metadata — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
`.laia-venv/` is now the verified projectPython3.10.22 environment,71installed packages; installed/runtime content is excluded from source inventory/hashing. Old `.venv/` removed within express user scope. `.gitignore` adds .laia-venv/. New metadata/source checkpoint: snapshots/2026-10-25-laia-environment-files.tsv.

## Commit review records — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
`COMMIT_PROPOSAL_2026-10-25.md` contains exact message/branch/destination and53safe paths pending approval. `snapshots/2026-10-25-feature-commit-files.tsv` records timestamped append-only source/document checkpoint batches; runtime/protected/Git/rawdata/artifact/snapshot subtrees excluded and credential metadata-only.
