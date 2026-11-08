# VM1 shared release-directory permissions — 24 October 2026

Requester: **brunodu**. This record combines the requester's supplied infrastructure handoff with repository inspection and isolated local Linux validation. The assistant did not connect to VM1 or apply server commands in this exchange. Operator identities for the handoff's individual manual commands were not separately supplied.

## Failure and evidence

VM1 is `laia-dev` (`10.17.0.202`), hosting Training (`runner-training`, label `flight-training`) and Staging (`runner-staging`, label `flight-staging`). They share `/srv/releases` for candidate and staging records.

[Delivery run 39755307580](https://github.com/LAIA-Project/LAIA/actions/runs/39755307580), created on 22 October 2026 and inspected on 24 October, failed at **Write candidate manifest**. The job log reports at `2026-10-22T09:26:51Z`:

```text
/srv/releases is missing or not writable
```

The job's Training and Build and push image steps succeeded; manifest upload was skipped. This is a different failure from the earlier storage-exhaustion incident. The [22 October interaction record](../memory/interactions/2026-10-22.md) attributes the earlier VM disk expansion to José Monsanto, who executed the guided commands and supplied terminal screenshots.

## VM1 work reported complete in the supplied handoff

The requester reported these observations on 24 October:

- Root filesystem: 48 GB total, 15 GB used, 31 GB available, 33% used.
- `/srv/releases` was absent.
- Both runner services were active: `laia-dev-training` as `runner-training` and `laia-dev-staging` as `runner-staging`.

The following commands were reported as successfully executed **manually on VM1**, outside Git:

```bash
sudo apt-get install -y acl
sudo install -d -m 0750 -o root -g root /srv/releases
sudo setfacl -m u:runner-training:rwx,u:runner-staging:rwx /srv/releases
sudo setfacl -d -m u:runner-training:rwx,u:runner-staging:rwx /srv/releases
```

`setfacl` was available at `/usr/bin/setfacl`. Both named users receive explicit access and inherited ACL entries. No world-writable mode or new runner sudo privilege was used; runner services were not manually restarted. Ubuntu reported some unrelated deferred service restarts during package installation.

Both runner accounts passed direct write tests under `/srv/releases` (`Training: OK`, `Staging: OK`). A shared-directory test also succeeded:

```bash
sudo -u runner-training install -d -m 0770 /srv/releases/.laia-perm-check
sudo -u runner-training sh -c 'echo ok > /srv/releases/.laia-perm-check/candidate-test'
sudo -u runner-staging sh -c 'echo ok > /srv/releases/.laia-perm-check/staging-test'
```

The handoff reports that the test files and directory were removed afterward. It also reports this reproduction of the original workflow command:

```bash
sudo -u runner-training install -d /srv/releases/.laia-workflow-check
```

Staging then reported `Workflow permissions: NOT WRITABLE`. Inherited named-user entries remained `rwx`, but the directory's ACL mask was `r-x`, making their effective access `r-x`. That temporary test directory was also reported removed. The original supplied handoff is preserved verbatim in the [24 October interaction record](../memory/interactions/2026-10-24.md).

## Repository correction

In [Delivery](../../.github/workflows/2_delivery.yml) and [Staging](../../.github/workflows/3_staging.yml), change only:

```bash
install -d "/srv/releases/${RELEASE_ID}"
```

to:

```bash
install -d -m 0770 "/srv/releases/${RELEASE_ID}"
```

GNU `install -d` defaults to 0755, restricting the ACL mask to `r-x`. Mode 0770 keeps the mask writable while denying access to `other`. The named ACL entries still depend on the VM1 parent-directory configuration; mode 0770 alone does not grant access to an unrelated runner account. This follows the documented relationship between creation modes and inherited ACLs in [acl(5)](https://man7.org/linux/man-pages/man5/acl.5.html).

## Local verification performed on 24 October

These checks ran in **local Ubuntu WSL**, with GNU coreutils 9.4, PyYAML 6.0.1 and kernel `5.15.167.4-microsoft-standard-WSL2`, rather than on VM1. Python used `libacl.so.1` to configure real Linux ACLs because the local `setfacl`/`getfacl` command-line programs were absent. Separate subprocesses used unprivileged numeric UIDs/GIDs 20001 (Training analogue), 20002 (Staging analogue) and 20003 (unrelated user), without creating accounts. All test fixtures were confined to a temporary `/tmp/laia-acl-validation-*` directory and removed automatically.

| Check | Observed result |
| --- | --- |
| Original `install -d` control | Reproduced mask `r-x` and denied Staging file creation. |
| Corrected Training creation, umask 022 and 077 | Directory mode 0770, named ACL entries retained, mask `rwx`, `other::---`. |
| Staging repeats the corrected command on Training's existing 0770 directory | Succeeded twice, preserving directory ownership and access/default ACLs. |
| Candidate and staging record handoff | Training copied candidate; Staging read candidate, copied/replaced staging record; Training read staging record. |
| Unrelated user | File creation denied. |
| Existing legacy 0755 Training-owned directory | Staging's attempt to change its mode failed with `Operation not permitted`; access was not silently granted. |
| Legacy directory repaired by its owner in the isolated fixture | Corrected Training command restored 0770; Staging then succeeded. No real release directory was repaired. |
| Existing file where a directory is expected | Command failed and retained the existing file. |
| Workflow text review | Exactly one command-line replacement per workflow; no other source changes. |
| YAML / shell syntax | Both workflows parsed; all eight embedded `run` blocks passed `bash -n`. GitHub-specific schema validation with actionlint was not performed. |

Validation extracted the directory commands from the actual edited workflow run blocks and compared each whole file with its committed baseline. The ephemeral local validation harness lives outside the repository; it was not added to CI. `git diff --check` passed for the source changes. The successful command output is recorded in the daily interaction log.

## Remaining verification and scope

The local checks establish the permission behavior on the tested Linux environment. A real Delivery → Staging execution using the corrected workflows is **pending explicit authorization** and subsequent approved integration. VM1's installed coreutils version and live ACLs were not rechecked here. A historic restrictive release directory requires its owner or an authorized administrator to repair it; the fix does not grant Staging permission to change another user's restrictive directory.

The existing [CI/CD review](../cicd/3_CICD_SUMMARY_REVIEW.md) and finding F06 still flag the whole-repository Docker build context and tracked credential note. The inspected historical run already reached successful image publication before failing on manifest storage. Image contents were not inspected; no claim about their exact contents is made. Review build-context exclusion before authorizing another build/publication. This focused patch does not change Docker packaging or credentials.

No commit, push, PR creation, merge, workflow rerun or deployment was performed. Git will track the two workflow corrections and this documentation/memory evidence; it will not retroactively apply the reported server configuration.
