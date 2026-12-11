# Decision: run CI on the self-hosted `flight-training` runner

- **Date:** 2026-12-07 (Europe/Lisbon)
- **Decision maker:** the requesting user in the session of that date. Their name or GitHub username was not given, so this record does not name them; add it when confirmed.
- **Status:** deliberate decision, implemented in PR #45 and followed by updating the workflow-policy tests.

## Decision

Both jobs in `.github/workflows/1_ci.yml` (`test` and `finalist-contract`) run on `[ self-hosted, flight-training ]` instead of the GitHub-hosted `ubuntu-latest`.

## Reason

The team wants to run CI as many times as it can. GitHub-hosted runners consume a limited Actions-minutes quota on this private repository, which caps how often CI can run. The team's own VMs have no such cap. This was a deliberate choice by the requester, not a side effect of an assistant recommendation.

**Clarification supplied by @jnmonsanto on 11 December 2026:** moving CI
execution onto the VMs addresses paid GitHub usage and also supports security.
More precisely, private-repository GitHub-hosted runner usage consumes the
included Actions compute allowance; additional usage can be billed.
Self-hosted execution avoids that hosted-compute consumption, not all costs:
VM capacity/maintenance and GitHub artifact/package storage remain relevant.
There is no per-use fee for the workflow's `GITHUB_TOKEN` or a personal access
token; this decision does not change separate Copilot/AI usage charges.
No actual invoice, exhausted allowance or quantified saving was verified.
See [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Security rationale and trade-off

Running CI beside the private VM services supports control over execution
hosts, internal network access, data and credential placement. MLflow/DVC
connectivity need not be opened to GitHub-hosted runners, and staging and
production retain separate execution roles. GitHub still provides workflow
orchestration, checkout, logs/artifacts and registry integration: self-hosting
is not removal of GitHub or a claim that nothing leaves the VMs.

These are security objectives, not a guarantee of isolation or a fresh
verification of VM hardening. PR code executes on a persistent private runner;
a compromised job can threaten the host, internal services and credentials,
especially with Docker access. Runner labels are routing, not access control.
Trusted contributions, restricted runner/workflow access, least-privilege
job credentials, cleanup and host/network hardening remain necessary.
The accepted private-repository PR boundary below is therefore a trade-off,
not evidence that self-hosted runners are inherently safer than disposable
hosted runners. See [GitHub's self-hosted runner security guidance](https://docs.github.com/en/actions/reference/security/secure-use#hardening-for-self-hosted-runners).

## Consequences accepted with the decision

- The CI `test` job needs Docker, Docker Compose and a Python 3.10 toolchain on VM1. The runner user has no passwordless `sudo` (PRs 45/47 failed on it), so CI must not use `sudo`; the monitoring secret group change runs in a throwaway container instead.
- A CI run queues behind any running job on `flight-training`, including long training runs.
- PR code runs on a private VM. The original decision assumed a private
  repository without outside forks. The local 11 December follow-up below
  adds a collaborator gate for potential public use; it is not deployed yet.
- Tests that previously required `ubuntu-latest` now require `[self-hosted, flight-training]`:
  `tests/deployment/test_workflow_policies.py` and `tests/monitoring/test_monitoring_config.py`.
- Run artifacts and GHCR images still use GitHub storage; the Copilot pull-request review is a separate GitHub-side feature that this decision does not affect.

## Public-repository PR admission follow-up — 11 December 2026

At @jnmonsanto's request, `close_external_prs.yml` closes newly opened or
reopened PRs whose authors fail GitHub's repository-collaborator check.
Owners and users granted repository access directly, through teams or
organization defaults are accepted according to that API. Prior contributors,
organization membership alone and bots receive no blanket exemption.
The moderation job runs on `ubuntu-latest`, grants only `pull-requests: write`,
and never checks out code. Non-404 API errors fail visibly without closing PRs.

Auto-close is not an execution boundary: CI can start concurrently. Therefore
CI now uses the trusted base-branch `pull_request_target` definition and a
separate hosted, read-only collaborator check. Both self-hosted jobs depend on
an explicit positive result before checking out the exact PR head SHA with
credentials persistence disabled. Unknown authors/API failures cannot reach
those jobs; trusted develop pushes/manual runs retain their existing checks.
Do not move checkout or PR-controlled scripts into the authorization job.
Changes to CI definitions in a PR take effect only after integration.

These are local changes, not evidence of live enforcement. The moderation
workflow must be present on the default branch and the CI gate on every
enabled target branch before relying on them. Review all other workflows,
runner access and fork-approval settings before public exposure. Collaborator
code is still trusted with the persistent runner's access.

The credential file was deleted locally but remains in Git history/remotes.
Rotate exposed credentials and address history separately before making the
repository public. Neither workflow changes visibility or removes secrets.
