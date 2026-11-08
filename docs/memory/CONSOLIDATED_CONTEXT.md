# Consolidated project context — 25 October 2026

> Current notebook navigation, 2026-11-08 — jnmonsanto:
> [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb)
> is the renamed training-only descriptive notebook. Older names and study
> descriptions below are retained historical evidence, not its current behavior.

> Latest feature-analysis extension — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto: Expanded the L03 flight notebook with all safe-variable violin/categorical plots, train-only H/BH-FDR/H-based eta-squared and categorical diagnostics, chronological inner-training univariate ROC-AUC selection, numeric PCA95/PCA2/LDA2 with retained categorical branches, and72 logistic/tree/forest configuration comparisons. Corrected real January2022/January2023 pilot:2000 rows per period,72 evaluated/no failures,45figures; source hashes match. Final test untouched.148 tests passed/3existing Docker skips. No stage/commit/push/remote publication/deployment. See [L03 experiment protocol](../feature-engineering/L03_FEATURE_EXPERIMENTS.md).

> **Latest implementation update — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto:** Implemented the first local L03 flight adaptation: full-column24-month official snapshot acquired/verified; config-driven legal feature selection, strict raw API validation and numeric/textual/cyclic time profiles; fixed disjoint train2022/validationJan–Sep2023/testOct–Dec2023; shared predictor/evaluation/ingestion, notebook and bounded CLI. Tail and Flights retained raw/audit-only with documented semantics/availability. Separate local flight service preserves Iris app/workflows/Docker. 140 tests passed/3 existing image-gated Docker checks skipped; fresh notebook synthetic run passed. Real2-month2000/2000 pilot macroF1 .309377, severe recall .012195; no final-test evaluation. No MLflow publication/deployment/stage/commit/push. Current detail: [FEATURE_CONTRACT](../feature-engineering/FEATURE_CONTRACT.md). Earlier no-flight-code statements below describe the preceding memory refresh.

Requester: **jnmonsanto**. Original consolidation: 2026-10-25T12:48:56.435000+00:00. Summary and reconciliation by Codex, with no implementation changes. This review updates this chat's context; continuity in other chats depends on reading these files. Translated into English at the requester's instruction; source references and factual scope are preserved.

## Latest refresh — 2026-10-25T12:57:34.252764+00:00

Requested by jnmonsanto after the English translation. A fresh inventory covered all 99 eligible project files present at intake, including historical snapshots. Compared with the earlier full checkpoint, all application code, workflows, source documents and binary artifacts are unchanged; only memory records/translations changed. Existing conclusions below remain supported at the same evidence level. No external fetch, live GitHub/VM check or runtime test was performed.

All available interaction files passed original-prefix preservation checks, including committed prefixes where available. The catalogue now excludes fenced quotations when enumerating events and includes the later translation requests, file list and this refresh. Historical transcripts remain in their original languages; derived memory prose is English.

The exact Git index and ordinary H flags are preserved. Newly refreshed memory remains unstaged. This is synchronization of the active chat context with repository evidence, with portable handoff through these files.

## Current verified state

- Active branch: `model-feature-engineering`, explicitly requested and created from `develop` at `6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0`. Local `develop` and the saved `origin/develop` reference match that commit after this chat's fetch and fast-forward. No additional fetch was performed during the refresh.
- The nine previously staged memory files were preserved byte for byte in the index. The refresh added working-tree changes without automatically staging them.
- No commits, pushes, PRs, tests, training, images, deployments, SSH connections or service changes were performed during the refresh.
- The application remains Flask/Iris: `train.py` fits LogisticRegression; `app.py` loads the model and exposes POST `/predict` and `/predict_batch`. It has no `/classify`, complete schema validation or dedicated health endpoint.
- CI/CD code and tests are integrated into this local history; their presence does not establish a new successful execution or current server state.

## Mandatory project requirements

Primary source: [assignment v1.1](../assignment/mlops_project_flight.v1.1.pdf), reviewed through its eight-page text extraction. Develop on BTS flights from 2022–2023 that were neither cancelled nor diverted and have a valid arrival delay. Predictors may use only information available before scheduled departure.

Labels: `on_time` for delay <15 minutes; `moderate_delay` for 15–<60; `severe_delay` for ≥60. Negative delays remain on_time; missing values are not valid labels.

Required API: POST `/classify`, JSON `instances` containing raw BTS attributes, and `classifications` containing one class per record in the original order. Validate requests and handle unseen categories. Assignment examples do not fix every input field: the full evaluator contract, batch limits, network route and registration remain to be confirmed.

Required: Git/GitHub, experiment and model version tracking through MLflow or equivalent, automated tests/training/packaging/deployment, overall and airline/origin monitoring, drift detection and alerts under delayed labels. DVC and continuous training are bonuses. Checkpoint: 10 November 2026; final submission: 11 December 2026. Iris demo success does not satisfy these business requirements.

## Data, features and models: existing plans without implementation evidence

Sources: [dataset plan](../feature-engineering/DATASET_PLAN.md), [overall plan](../planning/IMPLEMENTATION_PLAN.md).

- Proposed acquisition: 24 monthly partitions, geography All, Reporting Carrier On-Time Performance table. Validate one pilot month and actual headers first; do not invent acquisition URLs.
- Recommended compact download: 19 fields = eight predictor candidates + three label/eligibility fields + eight identity/audit fields. These are not 19 mandatory model inputs.
- Candidates: `FL_DATE`, `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`, `CRS_DEP_TIME`, `CRS_ARR_TIME`, `CRS_ELAPSED_TIME`, `DISTANCE`, subject to evaluator availability and temporal auditing.
- `ARR_DELAY`, `CANCELLED`, `DIVERTED` are preparation/audit fields outside X. Actual operational times/delays, subsequent causes and outcomes are prohibited, including indirect derivatives.
- Manifests/checksums, explicit aliases, immutable originals, quality/exclusion reports and separate predictor/label/identity views are planned outputs, not datasets already acquired in this checkout.
- Proposed folds: train on 2022 → validate January–March 2023; train through March 2023 → validate April–June; train through June 2023 → validate July–September. Protected holdout: October–December 2023. Fit preprocessing/selection/PCA/LDA only on each fold's training portion.
- Proposed baselines: Dummy and logistic regression; bounded LightGBM challenger. Proposed metrics: macro-F1, per-class metrics/support, severe recall/AP, probability-based ROC/PR, airline/origin breakdowns and resource costs. These are recommendations, not experimental results.
- No BTS ingestion implementation, flight feature/predictor package, versioned dataset, MLflow experiments, DVC, Compose or monitoring implementation was found among inspected files. Empty directories do not establish completed work.

## CI/CD present in source

Sources: four [workflows](../../.github/workflows/1_ci.yml), `scripts/`, `tests/`, Dockerfile and requirements.

- Hosted CI for develop/main PRs, develop pushes and manual validation; pinned dependencies, actionlint/ShellCheck, pytest, unpublished build, model integrity, API and Docker rollout scenarios.
- Delivery admits successful CI from a trusted develop push; uses the tested SHA, isolated training, explicit build context, GHCR digest and candidate provenance.
- Staging admits the exact run/attempt's candidate, checks origin/tree/model hash/image revision and Iris API behavior, records results and publishes evidence only after success.
- This Deployment version is manual from main; selects artifacts by tree/run with pagination/expiry/provenance and supports strictly identified local recovery bundles.
- `release.py` retains per-run records and checksums; `rollout.py` preserves the old container and verifies health after recovery; `runtime_workspace.py` limits cleanup to marked resources; `runner_preflight.py` checks tools/storage.
- Explicit Dockerfile COPY instructions, default-deny `.dockerignore` and an isolated context helper replace the former whole-checkout build. Python 3.10 dependencies are pinned; runtime is nonroot. The historical model was not deserialized for inspection.

## Historical evidence and reconciliation of older statements

Latest source: [CI/CD implementation report](../cicd/CICD_IMPLEMENTATION_REPORT_2026-10-24.md), attributed to brunodu/BrunoSuDu. It is a referenced technical report, not a complete operations transcript. This session did not repeat its tests or inspect linked services/VMs live.

- The report documents final PR CI with **79 passed, 3 skipped** in the general phase and **3 passed** in the Docker step for `9530a15`; earlier notes describing 24 tests refer to an earlier stage.
- It documents Delivery failure because jq was missing, subsequent installation/verification on VM1, ACL checks under real users and a training/build/API exercise; it does not establish acceptance of the complete new automatic chain.
- It documents VM2 foundations (Docker/jq/ACL, runner-production user and directories), without a registered Production Runner or final application at that time.
- Local history verifies `da975b4`, `7c7171c`, merge `ad89dfd` (PR #9), hardening `3328d86`, cold-start correction `9530a15`, report `e1f17b5` and merge `6e2c3cf` (PR #10 message). Older statements that PR #10 is open or its changes await develop integration no longer describe this checkout. Merge messages do not establish current reviews/checks.
- Live main/default-branch state, GitHub rules, complete CI→Delivery→GHCR→Staging execution, Production Runner, deployment and monitoring were not revalidated during this refresh. Historical concerns about old main definitions remain verification questions, not new observations.

## Infrastructure and contributions

[VM inventory](../vm/VM-configs.md): VM1 .202 training/tracking/staging, 6 CPU/8 GiB/50 GB; VM2 .230 production, 2 CPU/4 GiB/25 GB; VM3 .166 monitoring, 2 CPU/4 GiB/25 GB. Address .166 in the older VM2 note conflicts with this inventory.

- José Monsanto: disk expansion on all three VMs on 22 October, performed by the user with guidance; screenshot-backed logs show root 48G on VM1 and 23G on VM2/VM3. Not repeated now.
- Miguel: initial four workflows and runner setup, attributed through existing history/minutes/records.
- brunodu: CI/CD fixes/hardening, tests and infrastructure preparation described in cited sources. Observed Git author names do not automatically identify requesters or replace contribution provenance.
- André/José: feature-engineering/model preferences in meeting minutes do not establish completed experiments. Weekly Tuesday meeting at 21:15, without an explicit timezone in the original minutes.

## Interactions and consolidation limits

The [original chronological index](interactions/INDEX.md), [derived catalogue](INTERACTION_CATALOG.md) and original records are preserved. This session covers fetch, requester confirmation as `jnmonsanto`, develop fast-forward, memory audit, branch/staging and refresh.

Pre-memory history and exchanges from 20/22/24 October are available only to the extent preserved in records. Explicit gaps remain in post-cutoff replies/timestamps/original push evidence. The later CI/CD report states that its creation/translation did not resume automatic conversation recording; a complete transcript of its summarized operations is unavailable. Do not fabricate backfills.

The refresh performed a global inventory and targeted review of content, events, plans, code and the later report. Some long outputs were truncated; the catalogue extracts navigation from all logs and does not claim line-by-line semantic rereading of every historical quotation. PDFs were reviewed through text/metadata without repeating visual inspection of every page. Credential contents, Git internals, serialized binary semantics and external sources were not semantically inspected.

## Identified next work, without execution authorization

1. Features/model: confirm inputs, validate a BTS pilot month, schema/aliases, manifests, eligibility/targets and temporal splits before EDA/modeling.
2. Define versioned training, complete predictor, evaluation/quality gates, lineage and serving interfaces for CI/CD integration.
3. Revalidate default-main/reviews/protections and the actual chain before claiming operational acceptance; production and monitoring remain distinct deliveries.
4. Preserve member attribution and historical gaps. Implementation, commits, pushes and external writes still require specific authorization.

## Memory language preference — 2026-10-25T12:53:56.070616+00:00

jnmonsanto requested English for memory material created in this session outside `interactions/`. Translate narrative text and derived headings; preserve original names, source filenames, event IDs and immutable interaction wording. Existing staged content is preserved until a separate staging request.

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

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

## MLflow local implementation — 2026-11-07T16:34:17.742036+00:00 — jnmonsanto

Approved task branch `codex/mlflow-staging` at fetched base `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, worktree `/tmp/laia-mlflow-worktree`. Original checkout remains model-feature-engineering with its existing memory changes; staging empty and Hflags preserved. No commit/push/PR/VM/GitHub changes. Local changes implement12candidate validation-only search plus dummy, configurable provisional gates, MLflow run/model lineage, exact selected config/model/image linkage, staging alias after successful rollout/checks. HTTPS /mlflow sharedadmin setup uses Nginx BasicAuth, persistentPostgreSQL/artifacts, root-owned hostsecret preparation and trustedTLS/VPNallowlist. Main deployment/monitoring unchanged.

Validation: full512passed5skipped before last added host/TLS cases; final affected40passed; realMLflowHTTP1passed and HTTPS/authentication1passed; Ruff/mypy35/actionlint+ShellCheck/Compose/diff checks passed. No realBTS final-test evaluation. ServerPython3.12/PostgreSQL runtime, actual VM/runner deployment, TLS/VPN, capacity, reboot and restore remain unverified. Provisional .30macroF1/.05severeRecall/.01dummyImprovement need team calibration; base/service tags and dependency closure not fully immutable. User asked how to inspectHTTPS; commands supplied, output pending.

Evidence: task checkout `docs/mlflow/SETUP_AND_PIPELINE.md`, `docs/mlflow/LOCAL_VALIDATION.md`, daily event MLFLOW-IMPLEMENT-20261107-11. Nonsecret setup bundle `/tmp/laia-mlflow-vm-setup-20261107.tar.gz`. Temporary worktree/bundle must be retained until an authorized commit/publication or deliberate transfer; no automatic persistence guarantee beyond local files.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.
