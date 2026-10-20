# LAIA — Group 6

Shared code, documentation and AI-assisted work records for the **Advanced Artificial Intelligence Laboratory 2026–2027** project: an end-to-end MLOps pipeline for flight arrival-delay severity prediction.

Team: José Nuno Monsanto, André Silva, Bruno Su Du and Miguel Santos.

**Start here:** read [AGENTS.md](AGENTS.md), then [memory rules](docs/MEMORY_RULES.md) and [current project state](docs/memory/PROJECT_STATE.md). These rules apply to every contributor using an AI agent, regardless of provider.

## Current implementation

The repository currently contains an **Iris classification demo**, with Flask, scikit-learn, Docker and four GitHub Actions workflows. The flight-delay system is still planned. The demo exposes `/predict` and `/predict_batch`; it does **not** yet expose the assignment's raw-BTS `/classify` endpoint or implement MLflow, DVC, delayed-label monitoring or the planned full infrastructure stack.

The assignment requires development on eligible 2022–2023 BTS flights using pre-scheduled-departure information only, and three output classes: `on_time`, `moderate_delay`, `severe_delay`. See the [assignment](docs/assignment/mlops_project_flight.v1.1.pdf), [engineering plan](docs/planning/IMPLEMENTATION_PLAN.md), and [inventory](docs/memory/INVENTORY.md) for requirements, plans and actual file responsibilities.

## Get a local checkout

Prerequisites: repository access, Git, your own GitHub SSH authentication, and an editor or AI workspace opened at the repository root. Docker is needed only to run the container instructions below. Shell examples use Bash on Linux/macOS or WSL.

Clone into a new directory:

```bash
git clone --branch develop git@github.com:LAIA-Project/LAIA.git
cd LAIA
git status --short --branch
```

Do not clone into an existing nonempty folder or overwrite local documents. If you already have a checkout, inspect its state and preserve all local work before synchronizing. Never copy another repository's `.git` directory into it.

Open this directory as the AI project's root. Give your identifying name or GitHub username when starting with an agent; do not assume the computer's configured Git author identifies you.

## Run the Docker demo locally

This starts the existing Iris application for development. It is **not** deployment of the complete flight system, and the Flask development server is not the intended production serving stack.

### 1. Check Docker and the build inputs

Run from the directory containing `Dockerfile`:

```bash
docker version
test -f Dockerfile
test -f model_data/model.pkl
```

Use a trusted checkout. Serialized joblib/pickle models can execute code when loaded. Do not substitute an untrusted model.

The current Dockerfile uses `COPY . .`, and the checkout has no `.dockerignore`. **Do not build from the whole working directory:** the local docs include a credential note. Use the explicit allowlist below, which keeps documentation, interaction records, secrets and Git metadata out of the build context. No source/ignore-file change is required for this procedure.

### 2. Build the image

```bash
set -o pipefail
tar -cf - \
  Dockerfile requirements.txt app.py train.py test_api.py model_data/model.pkl \
  | docker build --load -t laia:local -
```

Only those six files are sent to Docker. `pipefail` makes a missing input/archive failure visible. The existing Dockerfile installs unpinned dependencies on Python 3.10; this is not a reproducibly locked production image. If the application gains new required files, review and update the allowlist before building.

Docker supports a tar archive on standard input as the [build context](https://docs.docker.com/build/concepts/context/). Build failures downloading dependencies require working registry/package network access.

### 3. Train in the container and start serving

```bash
docker run -d \
  --name laia-local \
  --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  laia:local \
  sh -c 'python train.py && exec python app.py'
```

This explicitly trains the current **Iris** model inside the container before starting Flask, ensuring the model was generated with that image's installed scikit-learn version. It does not modify the model in your checkout. Training runs again whenever this container starts; the trained file lives in its writable container layer and is lost when the container is removed. This convenience is for the demo; production must promote an already trained, validated release without retraining on startup.

Wait for startup in the logs:

```bash
docker logs --tail 100 laia-local
```

The host port is bound to loopback, as described in Docker's [port-publishing documentation](https://docs.docker.com/engine/network/port-publishing/). Use a reviewed proxy/network configuration for remote access; do not expose the development server publicly by changing the binding indiscriminately. On a remote VM, `127.0.0.1` refers to that VM, not your laptop.

### 4. Send demo requests

Single Iris record:

```bash
curl --fail-with-body -sS http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"features":[5.1,3.5,1.4,0.2]}'
```

Response shape: `{"prediction": <integer class>}`. A class value depends on the fitted model; it is not a flight-delay category.

Batch:

```bash
curl --fail-with-body -sS http://127.0.0.1:8000/predict_batch \
  -H 'Content-Type: application/json' \
  -d '{"features":[[5.1,3.5,1.4,0.2],[6.3,3.3,6.0,2.5]]}'
```

Response shape: `{"predictions": [<integer class>, <integer class>]}`. Use the existing endpoint paths; visiting `/` or requesting `/classify` currently returns 404. This demo does not provide a readiness endpoint.

### 5. Inspect, stop and remove

```bash
docker ps --filter name=laia-local
docker logs --tail 100 laia-local
docker stop laia-local
```

Restart that stopped container with `docker start laia-local`. To replace it after a rebuild, stop it and then explicitly remove it:

```bash
docker rm laia-local
```

Then repeat the run command. Rebuilding a tag does not update an existing container. Removing it discards its container-local model and logs; retain any evidence you need first. Do not remove production containers using these local-demo instructions.

If the name already exists, inspect it before stopping/removing anything. If port 8000 is occupied, use another host port, such as `127.0.0.1:8001:8000`, and adjust requests to port 8001. If model loading fails, check training/startup logs; do not silently replace artifacts or suppress errors.

These commands are documented instructions, not a claim that a build or deployment was executed while writing this README.

## How shared deployment automation is currently wired

| Stage | Current trigger | Runner / behavior |
| --- | --- | --- |
| CI | PR targeting `develop`, or push to `develop` | Hosted Ubuntu; Python 3.10; runs pytest |
| Delivery | Successful CI for a same-repository push to `develop` | `flight-training`; trains Iris, builds/pushes GHCR image, emits candidate manifest |
| Staging | Successful Delivery | `flight-staging`; pulls candidate digest, checks Iris endpoints, emits staged evidence |
| Deployment | Push to `main`, or authorized manual recovery from `main` | `flight-production`; deploys the digest matching staged source-tree evidence, attempts rollback on failure |

After a reviewed PR is merged into `develop`, GitHub generates a push event; that event can start the delivery chain. **Direct commits/pushes to `develop` are prohibited.** PR test success alone does not train or deploy a candidate. Production promotion to `main` is a separate reviewed/authorized release operation, not something to do automatically after finishing a feature.

Operating the shared chain requires properly restricted self-hosted runners, Docker/GHCR access, required host tools and writable release storage (`/srv/releases` in current workflows). The documented topology uses VM1 for training/staging, VM2 for production, VM3 for monitoring. Read [VM inventory](docs/vm/VM-configs.md), [runbook](docs/vm/THREE_VM_CONFIGURATION_SHEET.md), [CI/CD plan](docs/cicd/implementation_plan_cicd.md), and [known discrepancies](docs/memory/OPEN_FINDINGS.md) before provisioning.

The runbooks contain historical repository names, different path/workflow conventions and an incorrect VM2 address in the focused runner note. Confirm current settings and host state instead of pasting old commands. GitHub environment protections/runners and actual deployments have not been verified by writing this README.

Deployment matches an exact source tree to a staged artifact. Changes made while promoting to `main`, including docs-only changes, may prevent a match; preserve the validated tree or produce fresh staging evidence through the authorized process. The full MLflow/Compose/monitoring architecture remains planned, not a one-command available stack.

## Work with an AI agent

### Start every session with the shared instructions

Use your AI of choice and give it repository access. Paste this, replacing the identity:

```text
My identifying name/GitHub username is <your identity>.
Read the root AGENTS.md and follow every rule rigorously.
Read docs/MEMORY_RULES.md, current project state and the relevant recent logs.
Check the actual repository status, branch, index flags and file changes.
Register this prompt and every subsequent reply/action automatically.
Use the docs inventory to load the context needed for the task.
Do not implement, commit, push, create a PR, merge or write externally
unless I explicitly authorize that specific action and scope.
```

Some agents do not discover `AGENTS.md` automatically; explicitly load it. These are shared instructions and records, not a cross-provider software integration or a guarantee that an agent will obey them. Confirm it can read/write the project records and inspect what it records.

Every interaction must be recorded **even without `(Record)`**. After a successful approved commit/push, the explicit logging cutoff below defers later events and the final reply to the next interaction so the checkout can remain clean. That prefix can be a reminder; it is not an opt-in switch. Records must include prompts/replies verbatim (including progress/final answers), attributed plans/decisions, tools/actions, validation, failures and outcomes. Use Europe/Lisbon timestamps when available, redact secrets explicitly, and never invent missing history. Never log hidden reasoning or private system instructions.

### Keep memory in the correct place

| Location | What belongs there |
| --- | --- |
| `docs/assignment/` | Assignment, roster and requirements clarifications |
| `docs/cicd/` | Pipeline plans, tasks, gates and automation evidence |
| `docs/dvc/` | Data versioning and reproduction documentation |
| `docs/feature-engineering/` | Acquisition, EDA, data science and feature decisions |
| `docs/meetings/` | Minutes, attributed decisions and proposed issues/TODOs |
| `docs/model-development/` | Model planning, experiments, evaluation and model cards |
| `docs/planning/` | Architecture, roadmap and general planning |
| `docs/vm/` | VM inventory, provisioning and operational runbooks |
| `docs/memory/` | Generic context, handoffs, inventories and Git/file snapshots |
| `docs/memory/interactions/YYYY-MM-DD.md` | Append-only chronological interaction/action records |

Reuse a context folder before creating a new one. Generic notes go in `docs/memory/`. Root `README.md` and `AGENTS.md` are intentional entry-point exceptions. Implementation remains in its proper code/configuration location and requires express authorization.

The [inventory](docs/memory/INVENTORY.md) explains individual files. The [interaction index](docs/memory/interactions/INDEX.md) is the history entry point. Keep memory portable: repository-relative paths, source attribution, explicit distinction between proposals and verified results. These records support the final technical report and individual contribution/understanding evidence.

### Delegate work with explicit scope

An agent can inspect, plan and maintain plain-text memory under the standing rules. Implementation, local commits, pushes and external writes require independent express authorization. Prefer separate instructions for each stage, for example:

| Stage | Example instruction |
| --- | --- |
| Plan | “Analyse task X, propose changes and record findings. Do not implement.” |
| Implement | “Implement the agreed changes for X on my task branch; run appropriate local checks and refresh memory. Do not commit.” |
| Commit | “Review the diff and refreshed records, stage only the listed safe paths, and create one local commit on this task branch. Do not push.” |
| Push | “Push the existing commits on branch X to origin/X. Do not create additional commits.” |
| PR | “Create a pull request from X into develop with the reviewed description. Do not merge.” |
| Merge | “Merge PR #N only if another team member has approved, required checks pass and recorded conflicts are resolved.” |

Use the agent to prepare and execute authorized commits, including a memory refresh and explicit file review. Avoid `git add .`: review documentation/logs for secrets and stage specific paths. A request to commit is not permission to push; a push is not permission to create another commit, PR or merge. A request to write a README is not permission to deploy it.

### Ask the agent to prepare a commit for approval

Use this request when you want the agent to prepare a Conventional Commit and, after your approval, commit and push:

```text
Please create a conventional commit with what has been done since our last commit, show me the message and ask for approval, then commit and push on approval. Otherwise, ask for the edit, show and await for authorization and then commit and push
```

The agent must first review the changes since the last commit, refresh memory, and present the exact proposed Conventional Commit message, the specific safe files to include, the task branch and the push destination. Review the actual changes rather than assuming every modified or untracked file belongs to the task; exclude credentials other than the explicitly authorized `docs/vm/vm-pws.txt` exception, and exclude unrelated work. Preserve existing staged work and index flags, and follow the task-branch policy below before committing.

Wait for explicit approval of that proposal before creating the commit or pushing. If you request edits or decline the proposal, ask what should change when needed, show the revised message and scope, and wait for fresh authorization. Approval of this request authorizes both the proposed commit and its push; approval limited to committing does not authorize pushing. If the files, message, branch or destination change materially, present the revised proposal for approval. Verify and record the resulting commit and push separately. PR creation and merge still require their own authorization.

The sole credential-bearing file authorized for tracking is `docs/vm/vm-pws.txt`, designated by José Nuno Monsanto as a fail-safe. This exception does not cover other credentials or permit copying its contents into logs, PR descriptions or build contexts. Commit and push approval still apply.

For meetings, agents may read minutes, extract local proposed issues and identify owners/open questions. Actually creating/updating GitHub issues or posting comments requires specific authorization. Preserve the distinction between a proposed task, a meeting decision, an issue created remotely and completed work.

## Branches, reviews and memory synchronization

**Never commit directly on `develop`. Never push directly to `develop`.** Create a task branch from up-to-date `develop`; submit a PR targeting `develop`; merge only after at least one **other team member** approves and required checks pass. Self-approval does not satisfy this rule. Apply the same reviewed-release discipline to `main`.

**Every commit must follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).** Write the subject as `<type>[optional scope][!]: <description>`, for example `docs(readme): document commit conventions` or `feat(api): add flight classification`. Use a type that describes the change, such as `feat`, `fix`, `docs`, `test`, `refactor`, `ci` or `chore`. Mark breaking changes with `!` before the colon or a `BREAKING CHANGE:` footer. This requirement also applies to merge and squash commit messages.

For a fresh, clean checkout, the manual task-branch sequence is:

```bash
git status --short --branch
git fetch origin
git switch -c feature/your-task origin/develop
```

Stop and preserve local changes before using this sequence in a dirty checkout. The initial documentation setup itself may still be untracked on `develop`; move that work onto an appropriate task branch before any later authorized commit. Writing this README did not switch branches or commit it.

While working, ask the agent to refresh memory at work boundaries and whenever Git is used. Fetch/pull, commits, PR work and merges also require the detailed consolidation procedure in [MEMORY_RULES.md](docs/MEMORY_RULES.md). Inspect status, diffs and index flags first; retain all uncommitted work and skip-worktree flags. A fetch updates remote-tracking references; it does not merge every branch or incorporate other branches' logs into the working tree.

For an existing task branch, synchronize deliberately: fetch, inspect incoming changes, then integrate the agreed `origin/develop` changes into that task branch when authorized. Do not automatically merge all branches together, rewrite others' history, clear index flags, or force-push. Shared integration occurs through reviewed PRs; fetching refs is not permission for other actions.

When two people append to the same daily log, a merge conflict is possible. The resolving agent must:

1. Read both sides and preserve both contributors' original text, identities, event IDs and timestamps. Never resolve interaction logs by taking only “ours” or “theirs”.
2. Keep existing records append-only; retain known order, explicitly mark unknown event times, and append a reconciliation/correction entry.
3. Update the chronological interaction index, recording late-arriving entries and linking source records. A chronological index can order events without rewriting the original logs.
4. Refresh project state, affected topic notes, inventory, file snapshots and recent verified commit history. Distinguish local commits, remote PR state and actual deployments.
5. Report conflicts and validation honestly. Stage/commit the resolution only with explicit authorization, and verify the actual resulting commit before recording its hash.

### Finish an approved commit and push with a clean checkout

Before committing, record all available interactions, approval and planned operations, refresh memory/checkpoints, then stage and verify the approved records. Add a logging cutoff entry with outcomes marked pending. After that cutoff, execute the approved commit and authorized push, verify their actual results and check tracked, staged and untracked files **without writing more repository records**. Report the hash, push result and actual checkout status in chat. Commit-only approval still does not authorize pushing.

Successful verification and the final reply remain in chat/tool history until the **next interaction**, when the agent must backfill them before new work. This is an explicit exception to immediate logging; the next interaction may make the checkout dirty again. If chat history is unavailable, record that gap rather than inventing messages. A clean checkout does not mean those deferred events are already recorded in Git.

If an operation fails, verification is uncertain or unexpected changes remain, resume normal local logging and report the dirty state. Never discard unrelated work or create/amend extra commits to force cleanliness. Existing unrelated changes must be disclosed before proceeding. See the [detailed recording sequence](docs/MEMORY_RULES.md#commit-and-push-recording-sequence).

These policies are instructions; they do not configure GitHub enforcement. An authorized administrator should separately configure repository rules requiring PRs, passing checks and another review, restricting direct pushes/bypasses and requiring renewed review when relevant changes occur. No such settings were changed by writing this documentation.
