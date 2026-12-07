# CI/CD Pipeline Overview

Commit `4429874` ("Created CI/CD yml in .github/workflows") on `develop` replaces the old standalone workflows with a four-stage pipeline for the flight ML service: **CI → Delivery → Staging → Deployment**.

The numeric prefix in each filename shows the run order. Each stage starts only after the previous one succeeds, using `workflow_run` triggers. Deployment is the exception: it starts on a push to `main`.

## Pipeline stages

| # | File | Trigger | Runs on | What it does |
|---|------|---------|---------|--------------|
| 1 | `1_ci.yml` | PR or push to `develop` | Self-hosted `flight-training` (VM1) | Sets up Python 3.10, installs `requirements.txt` and runs `pytest -v`. A newer run on the same ref cancels the older one. |
| 2 | `2_delivery.yml` | Successful CI run on a push to `develop` | self-hosted `flight-training` | Checks out the exact commit CI tested and trains the model in a `python:3.10` container (`train.py`). Builds the Docker image and pushes it to GHCR as `ml-flask-app:r<run_id>-<attempt>`. Writes a **candidate manifest** (`candidate.json`) and uploads it as an artifact (90-day retention). |
| 3 | `3_staging.yml` | Successful Delivery run | self-hosted `flight-staging` | Downloads the manifest from that exact upstream run and checks it came from `develop` in this repo. Starts the image on a random localhost port and tests `/predict` and `/predict_batch`. Always writes a **staging record** (pass or fail). On pass, uploads the release as `staged-<tree-hash>`. |
| 4 | `4_deployment.yml` | Push to `main`, or manual run with a `source_sha` input (recovery or rollback) | self-hosted `flight-production` | Finds the staged release whose tree hash matches the commit being deployed and fails if none exists. Verifies the release chain. Deploys the exact image digest as container `flight-api` on port 8000 and probes `/predict`. If the probe fails, it **automatically rolls back** to the previous image. Writes a deployment record. |

### Stage details

**1. CI**
- Runs on PRs and pushes targeting `develop`.
- Uses `concurrency: ci-<ref>` with cancel-in-progress.
- Permissions: `contents: read`.

**2. Delivery**
- Runs only if CI succeeded, the CI run was triggered by a **push** (not a PR), the branch is `develop`, and the head repo is this repo. This stops fork PRs from triggering training on the self-hosted runner.
- Checks out `workflow_run.head_sha`, the exact commit CI tested, not the default-branch state.
- The candidate manifest contains: release ID, repository, source SHA and tree hash, branch, CI run ID, delivery run ID and attempt, model SHA-256 and the image digest (`image@sha256:...`).
- The manifest is also copied to `/srv/releases/<release_id>/candidate.json`.

**3. Staging**
- Admission check: the manifest must have `phase == "candidate"`, the correct repository and branch `develop`.
- Readiness: polls `/predict` for up to 60s (30 tries, 2s apart).
- Checks: `/predict` returns a numeric `prediction`, and `/predict_batch` returns 2 predictions for 2 inputs.
- The staging record stores the SHA-256 of the candidate manifest in `previous_sha256`.
- The staging container is always removed, whether checks pass or fail.
- The job fails at the end if checks failed. The record is still written first.

**4. Deployment**
- Manual runs are only trusted from `main`.
- The staged release is looked up through the GitHub Artifacts API by name `staged-<tree-hash>`.
- Release chain verification:
  - The candidate's tree hash and repository match the commit being deployed.
  - The staging record has `result == "pass"`.
  - The staging record's `previous_sha256` equals the SHA-256 of the candidate manifest.
- Rollout steps:
  1. Record the previous image.
  2. Pull the new image.
  3. Replace the container.
  4. Probe `/predict`.
  5. On failure, restore the previous image.
- The deployment record result is one of `deployed`, `rolled_back` or `failed`.
- Records are saved to `/srv/releases/<release_id>/` when writable, and always uploaded as the artifact `deployed-<release_id>`.

## Design decisions

- **Only tested content reaches production.** Staging results are keyed by git *tree hash*. A merge to `main` only deploys if the identical content passed staging on `develop`.
- **Images are deployed by digest, not tag.** Production runs the exact bytes that staging tested.
- **Audit trail.** The candidate, staging and deployment records each store the SHA-256 of the previous one. This forms a verifiable chain, kept as artifacts and under `/srv/releases/`.
- **Safeguards.**
  - Training only runs for pushes to `develop` in this repo.
  - Each environment (`training`, `staging`, `production`) has its own `concurrency` group with no cancel-in-progress, so deployments to the same environment never overlap.
  - Permissions are kept to the minimum each job needs.
  - Staging and Deployment fetch artifacts from a specific run ID, never "the latest artifact".

## Removed files

- `diag_staging_runner.yml` and `diag_training_runner.yml`: smoke tests for the self-hosted runners, no longer needed.
- `docker-build.yml`: superseded by the Delivery stage.

## Prerequisites

- Self-hosted runners labelled `flight-training`, `flight-staging` and `flight-production`, online, with Docker, `jq` and `curl` installed.
- `/srv/releases` existing and writable on the training and staging hosts. On production it is optional, and the workflow only warns if it isn't writable.
- Repo contents: `requirements.txt`, `train.py`, a `Dockerfile`, tests runnable with `pytest`, and `model_data/model.pkl` produced by training.
- The app must expose `POST /predict` and `POST /predict_batch` on port 8000.
- Push access to GHCR (`ghcr.io`) through the workflow `GITHUB_TOKEN` (`packages: write` in Delivery).

## Recovery and rollback

To redeploy a previously staged release, run the **Deployment** workflow manually from `main` with `source_sha` set to the commit whose staged release you want. The workflow still requires a matching, passing staged release for that commit's tree hash.
