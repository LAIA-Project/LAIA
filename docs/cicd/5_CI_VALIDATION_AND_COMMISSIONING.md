# Iris CI/CD validation and commissioning — 24 October 2026

Requester: **brunodu**. Scope: continue the existing four-stage system using its current interfaces, skipping a preliminary alignment meeting. This document separates implemented local checks from unperformed GitHub/VM operations. No Flight Delay model or API implementation is included.

## Existing interfaces adopted

| Interface | Current contract |
| --- | --- |
| Training | Python 3.10, `python train.py`, scikit-learn Iris, exit 0 and `model_data/model.pkl` in the working directory. |
| Serving | `python app.py`, port 8000; POST `/predict` with one four-number `features` vector; POST `/predict_batch` with ordered vectors. Integer classes 0, 1, 2. |
| Release | Candidate source SHA/tree and CI run, Delivery run/attempt, model SHA-256, immutable GHCR image digest; staging record chains the candidate checksum. |
| VM1 | Existing `flight-training` and `flight-staging` runners; Docker, Git, curl, jq and Python3; shared writable `/srv/releases` with previously supplied named/default ACLs. |
| Future collaboration | Model/data owners supply a versioned training/data/preprocessing/model/evaluation contract; API owner supplies `/classify`/health/examples. CI/CD consumes these later. |

The application still lacks explicit feature-schema validation and a dedicated readiness endpoint. Current API tests cover its implemented Iris behavior and malformed JSON; they do not certify the future flight contract or model quality on flight data.

## Implemented local changes

- Docker has a default-deny context and explicit COPY instructions. `prepare_build_context.py` creates a fresh context from four named source inputs and one explicit trained model. It refuses a pre-existing destination and never falls back to the tracked pickle.
- Runtime and development dependency closures are pinned. The Python training/runtime base and actionlint image are pinned by observed registry digests. Updating dependencies/base images is a deliberate future maintenance task; the lock is not a claim of permanent security.
- API tests train into a temporary directory and load that newly produced model. Existing app.py, train.py and tracked model bytes are untouched.
- Hosted CI handles develop/main PRs, develop pushes and explicit manual validation with read-only contents permission. It runs dependency checks, actionlint/ShellCheck, tests, an unpublished image build, exact packaged model checksum, nonroot runtime and HTTP smoke checks. PR jobs do not log in to GHCR or run on internal runners.
- Delivery keeps the successful same-repository develop-push CI gate and exact tested SHA. It checks tools/storage first, trains in an isolated directory, builds only the allowlisted context, labels the source revision and records the fresh model checksum.
- Staging keeps artifacts outside checkout, admits strict release/run/SHA/tree/checksum/image identities, verifies the associated successful push CI, checks out that source, compares tree/model bytes/image revision, then runs bounded single/batch API checks. Success-only upload and chained records remain.
- Production is manual-only from main. The automatic main-push trigger was removed so workflow-definition commissioning does not deploy VM2. This source change is not yet remotely active.

## Local evidence actually obtained

| Validation | Result |
| --- | --- |
| Windows Python 3.10 initial API/context suite | 11 passed. |
| Final Linux Python 3.10.22 suite | 24 passed; includes ten actual Bash/jq candidate-admission cases. `pip check` passed. |
| actionlint 1.7.12 and included ShellCheck | Passed after fixing invalid job-level runner context and the pre-existing unused production probe variable. |
| Nonroot Delivery training command | Ran successfully locally in the pinned Python image, UID/GID 1000, only training code/requirements mounted. |
| Runtime Docker build | Succeeded from an isolated context (about 2.20 kB transferred); no publication. |
| Actual Docker context exclusion | A separate synthetic context with fake excluded root/docs/model_data sentinel files passed a COPY-all inspection; only the five allowed runtime inputs reached the build. No real credential was used. |
| Packaged model identity | Matched the locally trained Linux model, SHA-256 `9518ebbd9500c9438be5a1b0d509f8f8eca432d36b9b0cddc0df6118a2a7ba41`. |
| Runtime filesystem/user | Only app.py, requirements.txt and model_data under /app; UID 10001. |
| Live local image smoke | Passed readiness, integer classes and single/batch order using immutable local image ID `sha256:500224d2cff7e7bd2971625e2570b8c7a71f7b5f856995734f1ebf17dbea1f54`, read-only filesystem, dropped capabilities, loopback port. Temporary service removed. |

These are **local** results on uncommitted working-tree inputs, labeled `local-uncommitted`. They are not a successful GitHub run, GHCR release, VM1 staging record or production release. The previously supplied VM1 ACL work remains attributed as reported manual infrastructure evidence, with its independent local ACL checks in [the permission record](../vm/4_VM1_RELEASE_PERMISSIONS_2026-10-24.md).

## Reviewed integration order still required

1. Approve a concrete new commit/push and PR for the current task branch into develop. Existing da975b4 contains the earlier ACL correction; current additional hardening is not committed/pushed. PR creation is not a merge authorization.
2. Confirm at least one approving review by another team member and passing required checks. The live branch list currently reports protected:false for develop/main; branch-protection details were previously inaccessible to the integration, and ruleset reads reported a plan limitation. Required review remains team policy even when platform enforcement is unavailable. Administrator changes need their own explicit authorization and supported plan/permissions.
3. Before merging, account for the **old default-main Delivery/Staging definitions**. A develop push can start them. New source Docker exclusions/COPY instructions protect image packaging once the new source lands, but the old directory/provenance behavior is not the corrected definition. Do not count such an old-definition run as final acceptance. If testing must stay paused during bootstrap, an authorized administrator should temporarily disable Delivery/Staging, and later re-enable them; no workflow disable/enable was performed here.
4. After develop integration, prepare a separate reviewed develop-to-main workflow-definition synchronization. The new Deployment definition removes push triggering, preventing automatic production rollout once it is present on main. Do not promote an altered tree and assume old staged evidence still matches. Main promotion/merge is an independent authorized operation.
5. With corrected definitions on default main, run the reviewed develop CI **push event** again and observe the automatic Delivery/Staging chain. Rerunning the completed CI push run/job preserves its original push identity; a newly dispatched manual CI event is deliberately rejected by the current Delivery push-only gate. Identify the exact run/job before requesting that operation. Do not create a throwaway commit merely to trigger automation.
6. Accept only actual successful hosted CI, VM1 Delivery and VM1 Staging for the same reviewed source, fresh model hash and image digest, with candidate/staging artifacts and host records. Capture run URLs/attempts and failure diagnostics without secrets. A failed required check must prevent a staged artifact. Check both runner accounts can write the actual release directory.

No merge, workflow rerun, GHCR publication, server change, real Delivery/Staging or VM2 deployment occurred during this local implementation. Existing malformed legacy release directories may still require an explicitly authorized owner/admin repair. No cleanup or permission broadening was performed.

The default-branch requirement comes from [GitHub workflow_run documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run). Build-context exclusion follows [Docker's context documentation](https://docs.docker.com/build/concepts/context/#dockerignore-files).

## Proposed PR

Target: develop. Head: codex/fix-release-directory-acl. Suggested title: `ci: isolate Iris builds and validate trusted releases`.

```text
The demo currently builds from the whole checkout and has only two API checks. Its release steps can fail after publication or accept incomplete provenance, while updating main can trigger production deployment.

This change restricts image inputs, pins dependencies/base images, trains test/release models in isolated storage, expands hosted CI and validates model/source/image identities in Staging. Production becomes explicit manual-only. The existing ACL fix is retained.

Validation: 24 Linux tests, actionlint/ShellCheck, nonroot container training, runtime-only Docker build, model checksum and read-only nonroot API smoke checks passed locally. GitHub/VM1 chain validation remains pending; default-main definitions need the documented reviewed bootstrap before a rerun can exercise the new logic.
```

Suggested new commit: `ci: isolate Iris builds and validate trusted releases`. Exact changed paths and subsequent approval are recorded in the [daily log](../memory/interactions/2026-10-24.md). No model-development contribution, remote integration or live infrastructure success is claimed by this proposal.


## Concrete pending commit scope

27 paths on codex/fix-release-directory-acl; one proposed new commit with subject `ci: isolate Iris builds and validate trusted releases`. Push destination origin/codex/fix-release-directory-acl; PR base develop. Await explicit approval for commit, push and PR creation separately from implementation. No merge or workflow rerun included.

```text
.dockerignore
.github/actionlint.yaml
.github/workflows/1_ci.yml
.github/workflows/2_delivery.yml
.github/workflows/3_staging.yml
.github/workflows/4_deployment.yml
.gitignore
Dockerfile
README.md
docs/cicd/5_CI_VALIDATION_AND_COMMISSIONING.md
docs/memory/HANDOFF_HISTORY.md
docs/memory/INVENTORY.md
docs/memory/OPEN_FINDINGS.md
docs/memory/PROJECT_STATE.md
docs/memory/REPOSITORY_STATE.md
docs/memory/interactions/2026-10-24.md
docs/memory/interactions/INDEX.md
docs/memory/snapshots/2026-10-24-ci-hardening-local-files.tsv
requirements-dev.txt
requirements.txt
scripts/__init__.py
scripts/deployment/prepare_build_context.py
scripts/deployment/smoke_api.py
scripts/train_fixture_model.py
test_api.py
tests/test_build_context.py
tests/test_workflow_policies.py
```


## Publication approval and PR provenance

On 24 October, brunodu approved the exact 27-path commit/push/PR proposal. [PR #9](https://github.com/LAIA-Project/LAIA/pull/9) was opened to develop before final publication so its URL can be recorded under the logging-cutoff policy. At creation its head was the existing da975b4; the immediate new approved commit/push will update that head. Commit/push/new CI outcomes remain pending until verified. The branch is not merged and no real VM1 chain has been run by this operation.
