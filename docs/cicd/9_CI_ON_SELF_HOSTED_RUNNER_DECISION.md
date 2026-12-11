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
- PR code now runs on a private VM. This is acceptable only while the repository stays private with no outside forks.
- Tests that previously required `ubuntu-latest` now require `[self-hosted, flight-training]`:
  `tests/deployment/test_workflow_policies.py` and `tests/monitoring/test_monitoring_config.py`.
- Run artifacts and GHCR images still use GitHub storage; the Copilot pull-request review is a separate GitHub-side feature that this decision does not affect.
