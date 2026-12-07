# Decision: run CI on the self-hosted `flight-training` runner

- **Date:** 2026-12-07 (Europe/Lisbon)
- **Decision maker:** the requesting user in the session of that date. Their name or GitHub username was not given, so this record does not name them; add it when confirmed.
- **Status:** deliberate decision, implemented in PR #45 and followed by updating the workflow-policy tests.

## Decision

Both jobs in `.github/workflows/1_ci.yml` (`test` and `finalist-contract`) run on `[ self-hosted, flight-training ]` instead of the GitHub-hosted `ubuntu-latest`.

## Reason

The team wants to run CI as many times as it can. GitHub-hosted runners consume a limited Actions-minutes quota on this private repository, which caps how often CI can run. The team's own VMs have no such cap. This was a deliberate choice by the requester, not a side effect of an assistant recommendation.

## Consequences accepted with the decision

- The CI `test` job needs Docker, Docker Compose and a Python 3.10 toolchain on VM1. The runner user has no passwordless `sudo` (PRs 45/47 failed on it), so CI must not use `sudo`; the monitoring secret group change runs in a throwaway container instead.
- A CI run queues behind any running job on `flight-training`, including long training runs.
- PR code now runs on a private VM. This is acceptable only while the repository stays private with no outside forks.
- Tests that previously required `ubuntu-latest` now require `[self-hosted, flight-training]`:
  `tests/deployment/test_workflow_policies.py` and `tests/monitoring/test_monitoring_config.py`.
- Run artifacts and GHCR images still use GitHub storage; the Copilot pull-request review is a separate GitHub-side feature that this decision does not affect.
