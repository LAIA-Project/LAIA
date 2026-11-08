# Conventional Commit and push proposal — 25 October 2026

> Notebook path update, 2026-11-08 — jnmonsanto: current notebook is
> [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
> This dated proposal's original filenames are historical, not a current staging
> list; future proposals must review live paths and separate authorization.

Requester: **jnmonsanto**. Prepared at 2026-10-25T20:50:02.637613+00:00. **Approval pending: no commit/push performed.**

## Exact proposed message

```text
feat(features): add leakage-safe flight feature experiments
```

## Branch and destination

- Existing local task branch: `model-feature-engineering`.
- Current HEAD/base: `6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0`.
- Remote: `origin` = `git@github.com:LAIA-Project/LAIA.git`.
- Proposed push: `git push -u origin model-feature-engineering`.
- Read-only remote verification during preparation: `develop` matches the current base; destination branch not present. No fetch, ref update, merge or branch switch performed.
- No direct develop/main commit/push; no PR creation/merge included.

## Reviewed scope

One commit containing the flight input/feature configuration, shared safe preprocessing/validation/model/evaluation and experiment/plot modules, separate local flight API, notebook, download/training scripts, four test modules, development requirements, ignore rules and domain documentation/evidence. Include the pending shared memory consolidation, translations, chronological logs and checkpoints from this session, including the existing nine staged memory paths.

Exactly **53 files** listed below. All changed/untracked nonignored work currently falls in this scope. Original tracked credential file is unchanged and excluded. Raw ZIP/CSV/Parquet data, `.laia-venv`, generated models, runtime caches and local experiment outputs remain ignored/excluded. Metadata-only source manifest is included; notebook outputs are empty.

## Validation and limitations

- Latest verification in the new project environment: **148 passed, 3 skipped** (existing Docker rollout tests require a fresh fixture image). Dependencies71compatible, Python3.10.22.
- Source hashes match the last tested checkpoint; no implementation changes since that validation.
- Executed72-configuration January-only pilot and45figures plus later fresh correlation preview are recorded in source docs; generated outputs are not committed. October–December2023 final-test outcomes untouched. No production-model or deployment acceptance claimed.
- Candidate text scan found no private-key/GitHub-token/AWS-access-key patterns. Credential file contents were not read or hashed. Pattern scanning is not an exhaustive security proof.
- Tracked/source whitespace is checked separately; verbatim append-only prompts contain original trailing spaces and must remain unchanged.
- Current Git index and tracked flags remain untouched pending approval. Approved execution will stage only these exact paths, including their previously unstaged updates, and verify the staged tree before committing.

## Authorization and clean-completion procedure

Approval of this exact proposal authorizes one local commit and its push to the destination above. Source/config/notebook changes or changes to message/branch/destination require a revised proposal and fresh approval. Mandatory authorization/result-preparation/logging-cutoff entries may be appended to the listed memory files before the commit. The listed checkpoint supports append-only batches with timestamps so the final precommit refresh does not erase its initial batch or introduce new paths.

Before execution: record approval and planned checks, refresh memory/checkpoint, set an explicit pending-outcome logging cutoff, stage only the listed files and verify actual staged scope. Then commit/push/read-only verify. On successful completion, no further repository logging; report actual hash/push/checkout status in chat and backfill post-cutoff actions/final reply at the next interaction. Failures/uncertainty/unexpected changes resume normal logging. No extra commit/amend or hiding unrelated work.

## Exact file list

- `.gitignore`
- `configs/flight_features.json`
- `docs/feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md`
- `docs/feature-engineering/BTS_SOURCE_MANIFEST.json`
- `docs/feature-engineering/DATASET_PLAN.md`
- `docs/feature-engineering/FEATURE_CONTRACT.md`
- `docs/feature-engineering/L03_ADAPTATION_PLAN.md`
- `docs/feature-engineering/L03_FEATURE_EXPERIMENTS.md`
- `docs/feature-engineering/L03_PILOT_RESULTS_2026-10-25.md`
- `docs/feature-engineering/flight-openapi.json`
- `docs/memory/COMMIT_PROPOSAL_2026-10-25.md`
- `docs/memory/CONSOLIDATED_CONTEXT.md`
- `docs/memory/HANDOFF_HISTORY.md`
- `docs/memory/INTERACTION_CATALOG.md`
- `docs/memory/INVENTORY.md`
- `docs/memory/OPEN_FINDINGS.md`
- `docs/memory/PROJECT_STATE.md`
- `docs/memory/REFRESH_COVERAGE_2026-10-25.md`
- `docs/memory/REPOSITORY_STATE.md`
- `docs/memory/interactions/2026-10-25.md`
- `docs/memory/interactions/INDEX.md`
- `docs/memory/snapshots/2026-10-25-consolidated-refresh-files.tsv`
- `docs/memory/snapshots/2026-10-25-develop-files.tsv`
- `docs/memory/snapshots/2026-10-25-english-memory-files.tsv`
- `docs/memory/snapshots/2026-10-25-feature-commit-files.tsv`
- `docs/memory/snapshots/2026-10-25-fetch-files.tsv`
- `docs/memory/snapshots/2026-10-25-fetched-interaction-index.md`
- `docs/memory/snapshots/2026-10-25-flight-comments-files.tsv`
- `docs/memory/snapshots/2026-10-25-flight-correlation-files.tsv`
- `docs/memory/snapshots/2026-10-25-flight-eda-files.tsv`
- `docs/memory/snapshots/2026-10-25-flight-implementation-files.tsv`
- `docs/memory/snapshots/2026-10-25-l03-plan-files.tsv`
- `docs/memory/snapshots/2026-10-25-laia-environment-files.tsv`
- `docs/memory/snapshots/2026-10-25-refresh-files.tsv`
- `docs/planning/IMPLEMENTATION_PLAN.md`
- `flight_app.py`
- `laia_flights/__init__.py`
- `laia_flights/api.py`
- `laia_flights/contract.py`
- `laia_flights/data.py`
- `laia_flights/eda_plots.py`
- `laia_flights/evaluation.py`
- `laia_flights/experiments.py`
- `laia_flights/features.py`
- `laia_flights/model.py`
- `notebooks/01_flight_features_baseline.ipynb`
- `requirements-flight-dev.txt`
- `scripts/download_bts.py`
- `scripts/train_flights.py`
- `tests/test_bts_acquisition.py`
- `tests/test_flight_api.py`
- `tests/test_flight_experiments.py`
- `tests/test_flight_features.py`

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.
