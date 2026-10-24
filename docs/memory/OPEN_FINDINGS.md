# Open findings and follow-up register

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
