# Open findings and follow-up register

## Credential-file read incident — 2026-11-09 — jnmonsanto

A drift-check script hashed `docs/vm/vm-pws.txt` in process memory at about
01:44 UTC (value not shown, stored or copied; file unchanged). Rule: do not read
or hash that file. Mitigation: exclude the path before opening in future scripts.
Status: disclosed, no further action needed unless the owner decides otherwise.

## Feature-selection evidence boundary — 2026-11-08 — jnmonsanto

The approved local scoring/training/Delivery/MLflow implementation and focused
synthetic coverage are complete, but there is no real BTS model-utility result,
real-data resource pilot, hosted workflow/MLflow verification, VM evidence, or
frozen-Q4 run from this work. Do not describe the design as production- or
generalization-validated. The focused notebook static test
`test_notebook_has_no_model_tournament_or_mutation_calls` still fails because
the notebook contains pre-existing saved stream outputs; outputs were retained
to preserve prior work. Synthetic notebook execution and the other related
regressions passed. The broad validation deselected this one known assertion;
no full suite or real flight training was run.

## Q4 selection boundary update — 2026-11-08 — jnmonsanto

User expressly authorized selecting the best development recipe per family,
then the best frozen family finalist using Q4. Historical no-Q4-selection
statements are superseded; Q4-fitting/retuning and independent-holdout claims
remain prohibited. Current baseline fullQ4 inference plus60010fits has no real
VM runtime/RAM certification. A new untouched dataset would be needed for
independent generalization evaluation. Smoke inputs now contain arrival, fixing
the locally identified full-feature Staging blocker; real rollout still unverified.

Notebook navigation update — 2026-11-08 — jnmonsanto:
[01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb)
is the current feature-only notebook. Earlier findings retain historical paths.

## Stage7 commissioning boundaries — 2026-11-08 — jnmonsanto

Stage6 local engine/notebook/images/temporary MLflow acceptance complete, no
real expanded-family utility/VM capacity/hosted release proof. Empty explicit
minima allowed per user; the historical80% warning precision is not an active
floor unless configured. Required LAIA_TRAINING_CONFIG has not been set here.
Default-branch workflow publication requires deliberate bootstrap; current main
push source automatically attempts production, unlike older manual/Iris guidance.
Runner capacity preflight still has historical Iris wording and only basic
1CPU/1GiB/storage gates,not4GiB all-model certification. No code fix or remote
disable authorized in Stage7. M04/M07/M09 operation limits remain unless verified
in later separately authorized work. Exact scope excludes older independent
records; commit would leave dirty work. Safe proposal is not commit/push approval.

## Current status at 2026-10-25T12:57:34.252764+00:00 — jnmonsanto

| Findings | Current interpretation |
| --- | --- |
| F01/F02/F04/F08 | Historical repository/IP/path/workflow references remain inconsistent; original runbooks retained. |
| F03 | Duplicate VM configuration sheets still byte-identical. |
| F05/F10 | Flight data/model/API/lineage/monitoring requirements remain implementation gaps. |
| F06/F07 | Current packaging exclusions, pinned dependencies/base and nonroot runtime remedy earlier source issues; historical published images and import-time model loading retain their documented limits. |
| F09 | Release identity still depends on the exact source tree; documentation changes matter. |
| F11 | Current rollback source verifies recovery health; the older missing-probe observation is historical. |
| F12/F13/F18 | Damaged annotated-PDF stream warning and inspection/transcript gaps remain explicit. |
| F14/F15 | Keep meeting/topology chronology and requester attribution; this requester confirmed jnmonsanto. |
| F16/F17 | Later report documents VM1 checks/VM2 foundations, while complete new-chain/production acceptance and live main/protection state remain unverified here. |

Local history includes merge 6e2c3cf (PR #10 message), superseding older pending-integration statements for this checkout. No live PR review/check assertion follows from that fact. The original dated findings below are preserved.

Observed 2026-10-20 during read-only source/document inspection for José Nuno Monsanto. These are local findings and proposed follow-ups, **not GitHub issues or implementation authorization**. No changes to the original source/runbooks were made.

| ID | Finding and evidence | Follow-up / status |
| --- | --- | --- |
| F01 | Actual remote is `LAIA-Project/LAIA`; CI/CD and VM notes repeatedly target `BrunoSuDu/LAIA` and its GHCR paths/settings. | Historical owner references must be reconciled before using commands. Current remote observed; settings not checked. |
| F02 | `docs/vm/VM1_runner_setup.md` calls VM2 `10.17.0.166` and uses it in `PRODUCTION_URL`. `VM-configs.md` assigns production VM2 `.230` and monitoring VM3 `.166`. | Use inventory as documented allocation authority; verify live routing before implementation. |
| F03 | Both `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` and `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` have identical bytes. | Preserve both for now; choose a canonical document/redirect only if requested. |
| F04 | Reorganization broke relative Markdown links between context folders (listed below). | Inventory/state links supply a valid navigation route. Existing document link edits were not requested in this setup. |
| F05 | Source implements Iris `/predict` APIs; assignment requires raw BTS `/classify` and named delay classes. | Record as implementation gap, not completed work. Flight data/features/model/tracking/monitoring remain planned. |
| F06 | `docs/vm/vm-pws.txt` contains a credential note; Dockerfile copies the whole context; no `.dockerignore`/`.gitignore` in initial checkout. | Do not duplicate the value or build/publish/stage wholesale. Secret handling/build exclusion needs an explicit implementation/change request. Original file untouched. |
| F07 | Dependency versions are unpinned; tracked model loaded at Flask import; runtime is Python 3.10 versus proposed 3.12 in plans. | Reproducibility/compatibility are unverified. Do not load model to inspect it. |
| F08 | Runner note references `diag_training_runner.yml` and `diag_staging_runner.yml`; neither exists in local develop. It uses old long workflow filenames unlike the four current files. | Distinguish proposed/external/default-branch diagnostics from local presence; no claim of successful diagnostics. |
| F09 | Deployment artifacts are looked up by exact Git tree; adding docs changes that tree. A documentation commit may trigger existing CI/delivery because no path filtering exists. | Document the coupling before any requested commit/push. No workflow change or remote dispatch performed. |
| F10 | Current staging checks cover only Iris smoke behavior. Workflow manifests omit planned full BTS/data/MLflow lineage; no current Compose or monitoring implementation. | Green workflow source is not proof of assignment completion. Runtime and Actions outcomes were not tested. |
| F11 | Source rollback starts the previous image after failed candidate readiness but has no second readiness probe for that restored image. Staging admission also does not fully implement all planned provenance checks. | Static observations only; detailed engineering review/changes need a separate request. |
| F12 | Annotation PDF extracts identical text to clean assignment but emits `Bad block header in flate stream`. | All eight pages rendered/read visually; highlights emphasize existing requirements. Clean PDF remains requirements source. Successful rendering does not prove structural integrity or recover hidden annotations. |
| F13 | `.git` internals, model binary semantics, live VM state and older external chats are not exhaustively inspected. | Explicit inspection boundaries; never claim those were fully read or verified. Model byte/hash inventory is safe; no deserialization. |
| F14 | Meeting's two-VM-first decision differs from later three-VM recommended architecture. | Preserve dates/provenance; obtain actual deployment decision/evidence when relevant. |
| F15 | Git-configured name differs from roster/requester. | Resolved for this user: confirmed name José Nuno Monsanto. GitHub username remains unverified; future user must identify themselves. |

## Broken local links observed

- `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md`: `DATASET_PLAN.md`, `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `VM-configs.md`.
- `docs/cicd/implementation_plan_cicd.md`: `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `VM-configs.md`.
- `docs/feature-engineering/DATASET_PLAN.md`: `IMPLEMENTATION_PLAN.md`, `implementation_plan_cicd.md`.
- `docs/planning/IMPLEMENTATION_PLAN.md`: `THREE_VM_CONFIGURATION_SHEET.md`, `VM-configs.md`.
- `docs/vm/THREE_VM_CONFIGURATION_SHEET.md`: `DATASET_PLAN.md`, `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `implementation_plan_cicd.md`.

Correct context paths can be found in `INVENTORY.md`. Other plain-text references inside runbooks may also assume the old flat layout; the automatic check covered Markdown link syntax only.

### F06 authorization update — 2026-10-20T17:46:32+01:00

José Nuno Monsanto explicitly authorized tracking docs/vm/vm-pws.txt as sole credential-file exception (fail-safe). Earlier exclusion applies historically; inclusion is now allowed within approved commit/push scope. Build-context exclusion and no duplication into logs/output still apply. Original file unchanged.

### Meeting #2 follow-up — 2026-10-20T19:55:34+01:00

Minutes `docs/meetings/Ata Reunião 2 10 20.txt` ask how GitHub Actions connectivity works with the VPN. Unresolved meeting question; runner installation/test reports remain unverified against live hosts/Actions. No issue created or technical investigation requested.

### CI/CD summary review — 2026-10-20T20:26:42+01:00

See `docs/cicd/CICD_SUMMARY_REVIEW.md`: summary overstates guaranteed record creation and rollback; candidate chain root is null; flight terminology exceeds current Iris implementation. Current Delivery context plus tracked credential strengthens F06 exposure concern; no builds/publishing executed here or fix authorized. Findings are local review notes, not new GitHub issues.

### Meeting #2 follow-up scope — 2026-10-20T20:55:15+01:00

New minutes lines propose external app exposure/Nginx, MLflow/script/promotion, Compose and personal-machine code import. Owners/deadlines, routing/VPN details, promotion gates and supplied code/tutorial evidence remain unspecified. No implementation authorized by minutes review; no issues created.

### F16 — Shared release-directory ACL mask — 2026-10-24 — brunodu

Delivery 39755307580 failed at manifest storage (verified GitHub job/log read). Requester-supplied handoff reports the missing /srv/releases and parent ACLs were fixed manually on VM1, then reproduces install -d masking inherited runner write access. Local correction adds -m 0770 in Delivery and Staging only; Linux ACL and YAML/Bash checks passed. Real-run verification remains pending. Existing 0755 Training-owned release directories cannot be repaired by Staging; owner/admin repair needs an explicitly authorized operation. See ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md.

F06 remains open: the inspected historical run's image build/publication succeeded before manifest failure; current whole-repository build context can include the tracked credential note. No image contents inspected or secret copied. Review build exclusions before authorizing another build/publication; no Docker/credential changes in this patch.

Historical cutoff evidence: commit 664c231 exists in fetched develop history, but this chat lacks José Monsanto's original post-cutoff final reply and independent push-verification output. Preserve the gap; do not reconstruct it from the merge alone.

### F06 local packaging remedy and F17 commissioning gate — 24 October 2026 — brunodu

Local default-deny Docker context, explicit COPY and isolated allowlisted context helper implemented; actual synthetic exclusion and runtime filesystem checks passed. Existing credential note unchanged, never read/copied; any historical image exposure not inspected or claimed resolved. Local remedy is not remotely active until reviewed integration.

F17: default-main workflow_run definitions must be updated deliberately; current new source includes manual-only production so main synchronization will not automatically deploy once integrated. Old definitions may run on the first develop push. Real reviewed CI push event rerun/Delivery/Staging acceptance, branch protection enforcement and peer review remain pending. Manual CI dispatch deliberately cannot bypass Delivery push admission. See ../cicd/CI_VALIDATION_AND_COMMISSIONING.md.

## Findings reconciliation — 2026-10-25T12:48:56.435000+00:00 — jnmonsanto

- F01/F02/F04: old owner references, VM2 address .166 and relative links remain historical documentation issues; use the inventory and current paths. Original runbooks were not corrected.
- F03: duplicate VM sheets will be checked at the checkpoint; originals retained.
- F06: packaging remedy present in HEAD (default-deny, explicit COPY and context helper); historical image exposure not audited. Credential note preserved with metadata-only coverage.
- F07: dependencies/base now pinned to Python 3.10; app.py still loads the model during import. Do not infer flight reproducibility or permanent security.
- F11: current rollout checks health after rollback and preserves the previous container/configuration; the missing check concerned an older version. The latest report documents Docker tests; no new tests were executed here.
- F15: requester confirmed jnmonsanto in this chat; identity was not inferred from the local account.
- F16/F17: the later report documents actual jq/ACL checks on VM1 and VM2 preparation. Complete automatic-chain acceptance, Production Runner registration and main integration need current evidence. PR #10 appears as a merge in local history; live state/reviews were not consulted.
- F18: transcript gap for post-cutoff operations on 24 October, partly described by the technical report; do not claim a complete transcript or reconstruct missing messages.

Summary and provenance: [consolidated context](CONSOLIDATED_CONTEXT.md).

## Flight implementation findings — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
- Shared feature schema/validator and separate local flight API now implemented; the deployed/Iris release path is unchanged. No claim of flight deployment.
- All24 full-feature2022–2023 archives downloaded, each109 columns,673536711 compressed bytes. Archive/size/SHA integrity verified; full row-level duplicate/key/population audit beyond the2-month pilot remains open.
- Tail identity is retrospectively operated aircraft; as-of-scheduled-departure assignment evidence missing. Flights constant1.00 in all537902 January2022 rows, not demonstrated aircraft lifetime counter. Both withheld from model inputs.
- Strict2400 rejection, required raw fields/evaluator schema and final limits need review. No UTC timestamp without timezone/DST/rollover semantics.
- Three fixed disjoint windows implemented; final-test outcomes unconsumed by development. One-time final testing still pending model/feature freeze.
- Small real pilot severely underdetects delays (severe recall2/164); no production-quality claim. Weighting/ablation/challengers/full-data scaling and shared experiment tracking remain future work.

## L03 analysis evidence — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
PCA/LDA and statistical/ROC feature selection are now implemented and locally verified.72 real pilot configurations/45figures generated, but evidence covers January-only2000/2000 samples, not a full2022/2023 temporal comparison. Best pilot numeric/PCA95/tree macro-F1 .353637 vs Dummy .293915; weak severe recall remains a concern. Sparse categorical expected counts, dependent flights, constant January calendar variables and lack of date-block uncertainty limit selection claims. Complete source/data/config provenance retained, test_evaluatedFalse. No final production feature/model selection accepted.

## Monitoring findings — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Sources: [MONITORING-REVIEW-20261106-01 and CODEX-MONITORING-20261106-02](interactions/2026-11-06.md). Open unless stated.

- M01 (high): with monitoring enabled, `/classify` returns 400 for rows the model can classify when `OP_CARRIER_FL_NUM` is null, empty, non-numeric, 0, boolean or space-padded (`laia_flights/api.py`). Reproduced locally by Claude. VM2 production reportedly runs in monitored mode.
- M02 (high/medium): flight-identity label import rejects the whole file if any flight has no matching prediction (`laia_flights/monitoring_store.py`); a raw BTS monthly file will fail unless pre-filtered. Reproduced locally.
- M03: production VM2/VM3 changed from uncommitted code outside the PR/review policy; until merged, a normal main Deployment replaces the monitored container without monitoring.
- M04: Deployment workflow now requires VM2 monitoring provisioning (`/etc/laia/config/producer.env`, `laia-production-spool`, `/etc/laia/secrets/*`, CA).
- M05: Codex used `docs/vm/vm-pws.txt` for sudo, installed server software before the "confirm first" constraint, removed VM3's default Nginx site symlink and cleaned up remote diagnostic resources without an explicit chat approval. Review with the team.
- M06: no contemporaneous interaction log for the Codex session (the requester limited logging to "[记录]" messages); backfilled with paraphrased prompts.
- M07 (lower): central `/metrics` recomputes the full report per scrape (~2 s for 100k predictions locally); a permanently rejected batch blocks the shipper; no retention policy; 7-day default window vs possibly monthly label release; CI `timeout-minutes: 20` with the added full-stack job; the notification sink reuses the read token.

### Status update — 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu)

Source: [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).

- M01: fixed — invalid flight-identity metadata is stored as null; the `/classify` outcome is unchanged. Not yet deployed to VM2.
- M02: fixed — unmatched and cancelled/diverted outcomes are skipped and reported; `--require-all-matched` keeps the strict mode. Not yet deployed to VM3.
- M08 (new, fixed): re-importing the same label with a later availability time rejected the whole import; it is now a duplicate that keeps the first availability.
- M09 (new, open): the default 7-day rolling window and previous-window drift baseline may not fit round-based label releases; there is no training-data drift reference; node exporters are not deployed, so host alerts are inactive; alerts reach only the local sink on VM3.
- M10 (new, open, low): `tests/test_rollout_docker.py:129` compares container mounts in order, which Docker does not guarantee.
- M03/M04: unchanged until this branch is merged and deployed.

### Status update — 2026-11-07T00:44:37+00:00 — Bruno Su Du (brunodu)

- M10: fixed in the working tree — the Docker rollback test compares mounts by destination; it was the cause of the PR #24 CI failure. See [CI-FIX-20261107-03](interactions/2026-11-07.md).

<!-- Local additions preserved 2026-11-07T17:18:38.626603+00:00; prior checkout model-feature-engineering; jnmonsanto; incoming content retained above. -->

## Fetch findings — 2026-11-04T11:20:27.143610+00:00 — jnmonsanto

Current fetched source supersedes older Iris/manual-production assumptions. Main/develop diagnostic-workflow tree mismatch persists and may prevent staged-release lookup; README CI/manual-production prose is stale. No trained-model quality gate seen in incoming Delivery changes. Historical image exposure remains unaudited. Production-runner evidence is user-reported, not a new live check. See [reconciliation](PROJECT_STATE.md) and original [November3 record](interactions/2026-11-03.md).

<!-- Incoming append from origin/develop, reconciled 2026-11-07T15:37:56.659833+00:00 by jnmonsanto exchange FETCH-20261107-01 -->

## Monitoring findings — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Sources: [MONITORING-REVIEW-20261106-01 and CODEX-MONITORING-20261106-02](interactions/2026-11-06.md). Open unless stated.

- M01 (high): with monitoring enabled, `/classify` returns 400 for rows the model can classify when `OP_CARRIER_FL_NUM` is null, empty, non-numeric, 0, boolean or space-padded (`laia_flights/api.py`). Reproduced locally by Claude. VM2 production reportedly runs in monitored mode.
- M02 (high/medium): flight-identity label import rejects the whole file if any flight has no matching prediction (`laia_flights/monitoring_store.py`); a raw BTS monthly file will fail unless pre-filtered. Reproduced locally.
- M03: production VM2/VM3 changed from uncommitted code outside the PR/review policy; until merged, a normal main Deployment replaces the monitored container without monitoring.
- M04: Deployment workflow now requires VM2 monitoring provisioning (`/etc/laia/config/producer.env`, `laia-production-spool`, `/etc/laia/secrets/*`, CA).
- M05: Codex used `docs/vm/vm-pws.txt` for sudo, installed server software before the "confirm first" constraint, removed VM3's default Nginx site symlink and cleaned up remote diagnostic resources without an explicit chat approval. Review with the team.
- M06: no contemporaneous interaction log for the Codex session (the requester limited logging to "[记录]" messages); backfilled with paraphrased prompts.
- M07 (lower): central `/metrics` recomputes the full report per scrape (~2 s for 100k predictions locally); a permanently rejected batch blocks the shipper; no retention policy; 7-day default window vs possibly monthly label release; CI `timeout-minutes: 20` with the added full-stack job; the notification sink reuses the read token.

### Status update — 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu)

Source: [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).

- M01: fixed — invalid flight-identity metadata is stored as null; the `/classify` outcome is unchanged. Not yet deployed to VM2.
- M02: fixed — unmatched and cancelled/diverted outcomes are skipped and reported; `--require-all-matched` keeps the strict mode. Not yet deployed to VM3.
- M08 (new, fixed): re-importing the same label with a later availability time rejected the whole import; it is now a duplicate that keeps the first availability.
- M09 (new, open): the default 7-day rolling window and previous-window drift baseline may not fit round-based label releases; there is no training-data drift reference; node exporters are not deployed, so host alerts are inactive; alerts reach only the local sink on VM3.
- M10 (new, open, low): `tests/test_rollout_docker.py:129` compares container mounts in order, which Docker does not guarantee.
- M03/M04: unchanged until this branch is merged and deployed.

### Status update — 2026-11-07T00:44:37+00:00 — Bruno Su Du (brunodu)

- M10: fixed in the working tree — the Docker rollback test compares mounts by destination; it was the cause of the PR #24 CI failure. See [CI-FIX-20261107-03](interactions/2026-11-07.md).

### Fetch status — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto
Fetched main/develop trees now identical: prior diagnostic-workflow mismatch resolved. Monitoring M01/M02/M08/M10 fixes are committed in fetched ancestry; latest server rollout and hosted check/review status unverified. M04/M07/M09 operational boundaries remain; no claim of current VM fixes.

- 2026-11-07T16:34:17.742036+00:00 — jnmonsanto — MLflow commissioning pending: local implementation validated, but actual HTTPS/VPN/current installation/real CI chain/PostgreSQL/serverimage/reboot/restore not established. Provisional candidate gates need calibration; see MLFLOW-IMPLEMENT-20261107-11.

- 2026-11-07T16:38:47.581253+00:00 — jnmonsanto — Supersedes localimplementationavailability: discarded and removed as requested. VM-guided installation remains pending; no trackedcandidatepolicy or localMLflowcode now available.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.


### M11 — VM2 monitoring image and Compose module paths can diverge — 2026-11-08T15:32:55+00:00 — BrunoSuDu

**Open.** [Deployment attempt 1](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308) of `main@e8e0189` found and verified `r42479334113-1` for source tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. The production monitoring prepare step failed with a generic subprocess error and the API rollout was skipped. The previous successful Deployment was PR #25 on `main@db21945`. [Previous Deployment](https://github.com/LAIA-Project/LAIA/actions/runs/42386855854)

Commit `e26d696` moved monitoring code into packages. The checked-out `compose.shipper.yaml` imports `laia_flights.monitoring.store` and `laia_flights.monitoring.transport` in `spool-init` and invokes `scripts.monitoring.monitoring` for the shipper. It uses the separately installed immutable image in `/etc/laia/config/producer.env`. The layout handoff recorded that no new image was built or rolled out at the time. The mismatch is consistent with the observed failure if the 6 November image is still pinned. The exact image on VM2 and the import failure need the checkpoint A probe. The store source diff changes two imports and retains SQLite schema version 3. [Layout change](https://github.com/LAIA-Project/LAIA/commit/e26d696702385860189c4d8f4c11b61b34d142ff)

CI builds an isolated monitoring image from the checkout. Staging validates the candidate serving image. Both can pass while production points to an incompatible, separately provisioned monitoring image. A proposed production preflight would verify the installed image and import the Compose-referenced modules with no network or mounts before initialization. Pairing the image ID with the Compose revision in release evidence would make the runtime dependency reviewable. [Checkpoint record](interactions/2026-11-08.md#monitoring-vm2-20261108-a--bruno-su-du-brunosudu)


#### Checkpoint A confirmed — 2026-11-08T15:38:32+00:00 — BrunoSuDu

Direct SSH confirmed `/etc/laia/config/producer.env` mode `0644`, owner `root:root`, and pin `sha256:5ed9e3b22c03f524408ffe351918561e4b081e9dc0fc338df54830bc60db275a`. Bruno's on-VM Docker probe verified that installed ID and got `ModuleNotFoundError: No module named 'laia_flights.monitoring'` (exit 1). The target Compose uses this same import at the start of `spool-init`. The running API digest matches the last successful PR #25 deployment and the shipper remains healthy on the old image. The VM2 host bundle `20261106-e160756ab0be` still uses the old module names. The image/Compose mismatch is confirmed and remediation is open pending checkpoint B approval. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-a--bruno-su-du-brunosudu)


#### Checkpoint B candidate — 2026-11-08T15:52:33+00:00 — BrunoSuDu

The original monitoring Dockerfile at `e8e0189db89c8f2b58c122836461b59b6b183edc` (tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`) built Linux/amd64 image `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from a byte-verified isolated export. All three new module imports passed with effective UID/GID 10001/10001. A `docker save` archive with SHA-256 `5445c6517a366f9236014b201cb2a0d14a2d97da3f1e7ce53d2281ea63c4a087` is staged locally. Verified all ten layer digests and the exact 33 application files. No project credentials, dataset, models, runtime state or downloaded package cache were found by the audit. The original base and package install retain 2,386 Python library bytecode/cache paths, 133 dependency data-format paths and seven OS cache paths in the layers. A literal whole-image zero data/cache criterion remains unmet by the unchanged Dockerfile. No VM operation was performed. C awaits review of the exact candidate and pin. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


#### Checkpoint C configuration readback — 2026-11-08T16:12:36+00:00 — BrunoSuDu

The approved archive and exact e8e0189 shipper Compose were transferred to `/tmp/laia-monitoring-e8e0189.jhdKUjg5` on VM2, and both SHA-256 checks passed. Direct SSH verified that `/etc/laia/config/producer.env` now differs from `/etc/laia/config/producer.env.bak-20261108` only in its image pin `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee`. Both files are 0644 root:root. Quiet Compose validation with the exact staged file exited 0. The exact privileged commands and installed Docker image ID remain pending operator evidence because noninteractive sudo is unavailable. Deployment rerun remains gated. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu)


#### VM2 production repair verified — 2026-11-08T16:36:29+00:00 — BrunoSuDu

**VM2 resolved.** Bruno manually loaded `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from the local `e8e0189` build and updated the single image pin. The backup and edited producer configuration retained `0644 root:root` and quiet Compose validation passed. Bruno then reran the failed job. Production monitoring prepare, exact API rollout and forwarding verification passed on attempt 2. The new shipper was healthy in the operator snapshot. Keep old image `sha256:5ed9e3b22c03f524408ffe351918561e4b081e9dc0fc338df54830bc60db275a` and `producer.env.bak-20261108` for rollback through the one-to-two-day observation window. [Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2) · [Operator evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-manual-outcome--bruno-su-du-brunosudu-事后补记)

**Architecture gap remains open.** The production monitoring image is manually built and loaded from a local tar, outside the project registry release path. This replacement image was built locally from `e8e0189` and loaded on VM2 without publication to GHCR or another registry in this release. CI builds a fresh isolated stack and Delivery publishes the serving image. Staging validates that serving image. The chain does not build, publish or advance VM2's separately pinned monitoring image along with the production Compose. That delivery gap let the pre-move image persist when the checked-out Compose switched to new import paths. The direct failure was the missing module in `spool-init`. A follow-up could build and publish a monitoring image in CI, bind the same-release Compose and image digest in provenance, and deploy the pair by immutable digest with an import preflight.

**Other operational follow-ups.** The VM3 central stack still needs a paired image and `compose.yaml` upgrade according to the operator's account. The VM2 host bundle `/opt/laia/monitoring/releases/20261106-e160756ab0be` still uses the old module paths as verified at A. Those surfaces are separate from the runner-checkout Compose used in the successful rerun. No VM3 receipt evidence was obtained in this backfill. [Interaction](interactions/2026-11-08.md)

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Local arrival-default mismatch corrected: eight legal sources retained unless explicitly dropped. Deployment boundary remains: production was last observed serving a seven-source artifact; source fixes need new training/registration/image/Staging and reviewed production release. No newer live production check performed during implementation. No live GitHub variable setting inferred from local filenames. See November8 arrival-default interaction and final checkpoint.

## Memory synchronization — 2026-11-09T01:20:30.595236+00:00 — jnmonsanto

Refresh9November: notebook retains outputs in8code cells; latest recorded738passed21skipped12notebook-tests-deselected is not a clean full-suite result. README validation subsection still starts with earlier731/21 and lags newer recorded selection work. Baseline676-fit and expanded Delivery498073-fit/1320256-association-test workloads require measured capacity; hosted config is user-reported delivery.json, policy variable not freshly verified. Pinned artifact remains untracked in current checkout although enabled workflow requires tracked policy. No fixes/remote actions authorized or performed in this memory refresh.

## No candidate-versus-deployed model comparison gate — 2026-11-10 — Miguel Santos (identity unconfirmed; inferred from account email)

Observation from reading `.github/workflows/1_ci.yml`, `2_delivery.yml`, `3_staging.yml`, `4_deployment.yml` and searching `.github/workflows` and `scripts/` for comparison terms (better, improv, champion, incumbent, compare, regress, outperform): no step compares a newly trained candidate with the currently deployed production model, and none blocks deployment when the candidate is not better. Existing gates check that the model works, not that it is good: CI uses a fixture model; Delivery checks report fields (`status`, `test_evaluated == false`, `q4_selection.eligible`, MLflow version) and trains with `selection.minimum`; Staging runs `smoke_api` and approves in MLflow; Production rolls back on failed health checks only. `selection.minimum` compares candidates within one run and is `{}` in `configs/training/baseline_delivery.json`, so it sets no floor. The only human quality control is the reviewed develop-to-main merge. Earlier related notes (the 2026-11-04 fetch finding "no trained-model quality gate seen" and the user decision of no minimum thresholds) did not record the missing comparison against the deployed model. Status: open, not fixed; no code, workflow or GitHub change made. Possible future work, for the team to decide: read the production model's macro-F1 from MLflow, evaluate both on the same Q4 data in Staging and fail if the candidate is worse. Evidence is from reading source files only; no workflow run was inspected.

### Status update — 2026-11-11 — Miguel Santos (revises the 2026-11-10 update)

Design changed at the requester's direction: no blocking Delivery gate. The Delivery-stage step, `selection.promotion` config/schema and their test edits were removed (the files were restored from Git). Instead, `4_deployment.yml` (push to `main`) gets a non-blocking step that warns before rollout when the staged model's Q4 macro-F1 is below the model holding a new MLflow `production` alias, plus a step that sets that alias after a successful rollout and monitoring check. Code: `compare_with_production`, `approve_production`, `warn-regression` and `approve-production` in `scripts/tracking/mlflow_tracking.py`; tests in `tests/tracking/test_promotion_gate.py`. Local evidence: `tests/tracking` and `tests/training/test_delivery.py` 72 passed, 2 skipped; Ruff clean; full suite and mypy not re-run after the change. Not verified: actionlint, real MLflow server, production runner (needs MLflow variable/secrets), hosted workflow run. Still uncommitted on branch `feat/delivery-promotion-gate`; the finding stays open until reviewed, merged and exercised. Details in [CONFIGURABLE_DELIVERY](../cicd/7_CONFIGURABLE_DELIVERY.md).

### Status update — 2026-11-24 — recorded by brunodu

The warning-only comparison step was committed as `e94f09f` and merged to `develop` through PR #35 (MERGED 2026-11-24T17:14:31Z, merge `9088ba1`; GitHub `reviewDecision` empty). Not yet verified: a hosted `4_deployment.yml` run against real MLflow.

## Leaderboard contract open items — 2026-11-24 — brunodu

Branch `feat/leaderboard-contract` (uncommitted at recording time, base `9088ba1`). Local evidence: ruff, mypy, full pytest 762 passed / 23 skipped; Codex reports both CI promtool checks and the isolated Docker monitoring acceptance passed within 180 s (not rerun by Claude). Not deployed; no VM touched.
- Deployment: monitoring ledger schema v4 rejects v3 databases. VM3 and VM2 test ledgers must be backed up and reinitialized, and the old `flight-api` container removed before the first v4 release (runbook `docs/monitoring/1_LOCAL_MONITORING.md`). No rollback container exists during that first release.
- Model team: server-side fallback returns `on_time` for rows with null/invalid required fields. Recommended: fold-local imputation with missing indicators, retrain, then remove the serving fallback. Watch `laia_monitor_fallback_ratio` after the first sandbox runs (e.g. `FL_DATE` format mismatch would make every row fall back).
- Observe after deploy: whether sandbox reuses `request_id` (`record_outcomes` cost grows with retained attempts); the `invalid` label counter (labels with missing outcomes are skipped by design); real live label delay p50/p95 to tune `expected_label_delay_seconds`.
- Service alert trade-off: live/manual service window 6 h with `minimum_service_support` 5; one failure keeps the error rate elevated for up to 6 h.
- Interface dependency: `laia_flights/serving/api.py` calls `normalize_record`, `parse_value`, `InputError`, `input_fields` and the `fields`/`aliases` config structure; André's features work should keep them stable.
- Pre-existing: the API still runs Flask's development server (`flight_app.py`); consider waitress before live scoring.
### Leaderboard follow-up status — 2026-11-24T23:41:52+00:00 — brunodu

- PR #36 merged to `develop` on 2026-11-24T21:30:25Z by jnmonsanto; GitHub shows only Copilot comments and no approving review. PR #37 (`feat/testes-validacao`, dtoandre) was merged directly into `main` at 22:54:23Z by jnmonsanto and carried PR #36 with it, bypassing the develop-to-main release step.
- Production is unchanged: Deployment 45505233220 stopped at "Find staged release". Until the VMs are prepared, a deployment that finds a staged release would fail at "Prepare persistent production monitoring" (the v4 shipper Compose imports `check_schema`, absent from the installed monitoring image) before touching the API.
- Blocker (dtoandre's change): `2_delivery.yml` checkout uses `lfs: true`, the training runner lacks `git-lfs`, and the repository has no `.gitattributes`; Delivery 45508410873 fails, so no new staged release can be produced.
- Follow-up fixes on `fix/leaderboard-review-followups` (Copilot, code review, Codex, Gemini): replay windows skip wall-clock pruning and label expiry; unknown predictor classes return 500; notifications keep `mode`; `LAIAFallbackRatioHigh` alert; fallback panel colours; `minimum_service_support` validation; cutover checklist `docs/monitoring/5_V4_CUTOVER_CHECKLIST.md`. Deliberately not changed: single-element array class check, test clock, Alertmanager `group_by`, read-only version probe, alert minimum sample, checklist E.2 ordering.
- Positive evidence: Staging 45508898291 deployed PR #36 serving code to VM1 and passed smoke checks (including row fallback).
### M11 and v4 cutover progress — 2026-11-25T02:03:18+00:00 — brunodu

- Monitoring image `laia-monitoring:ccb85f0` built locally from a byte-verified clean export of `ccb85f0` (PR #38 head) for linux/amd64, user `10001:10001`; archive SHA-256 `d6a561be504305effa7965c3c76fc26c18b0178b6bca03d5906fa23d3b923ebf`. Loaded on VM3 and VM2 by brunodu; both report image ID `sha256:0dc2d2810ec43207c8533da17cf8fc5e5e5cbdf6ddc67a8f292ee0ad01bc863e` (containerd image store; the config digest is `sha256:619c9b88…`).
- **M11, VM3 part resolved:** VM3 `current` now points to `/opt/laia/monitoring/releases/20261125-ccb85f0` (previous `20261106-e160756ab0be`); `monitoring` and `notification-sink` run the new image with a fresh v4 ledger; all six services healthy; nginx `client_max_body_size 16m`. The v3 ledger backup `/srv/laia/monitoring-backups/v4-cutover-vm3-20261125/vm3-central-v3.sqlite3` verified as schema 3, 74 requests, 10050 predictions, `integrity_check` ok.
- VM2 unchanged: old shipper image and v3 spool; shipper reported `checkpoint 74`, `pending_count 0`. Delivery from the v3 shipper to the v4 central service is not yet observed (no new events). VM2 cutover (checklist stage F) waits for the finalist bundle, a successful Staging run and PR #38.
- Until VM2 is cut over, the production API is the old v3 contract and rejects leaderboard requests that carry `request_id`/`mode` with 400.
- The architecture gap in M11 (no automated monitoring image build/publish) remains open; a separate task was proposed.
## 2026-12-03 source-reading observations — José Nuno Monsanto

Unfixed observations from complete source/configuration reading (not runtime validation):

- deploy/monitoring/grafana/dashboards/flight-monitoring.json describes a seven-day model window, whereas laia_flights/monitoring/service.py defaults to three days. Its report-age description says normally under 30 seconds although the default refresh is 60 seconds.
- Dashboard subgroup descriptions claim insufficient-support metrics are hidden; report/service code and tests/monitoring/test_monitoring_report.py instead expose metrics for labelled groups while gating alerts by support. CPU panel legend includes mountpoint although its CPU series lacks that label.
- Legacy scripts/training/delivery.py preflight requires Q4 configuration but its CLI rejects Q4; current workflow invokes frozen_delivery instead. No fix or test execution authorized by the reading request.

Evidence/coverage: interactions/2026-12-03.md SOURCE entries and snapshots/2026-12-03-outside-docs-reading.tsv. Binary artifacts are hash-verified/static-prefix-inspected only; do not describe them as fully interpreted or evaluated.
