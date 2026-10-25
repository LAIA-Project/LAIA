# Consolidated project context — 25 October 2026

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
