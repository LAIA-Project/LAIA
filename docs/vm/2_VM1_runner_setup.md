# VM1 runner setup (training and staging)

How VM1 (`laia-dev`, `10.17.0.202`) is set up as a GitHub self-hosted runner host for the training and staging stages. The same procedure applies to VM2 (`10.17.0.166`) with the `flight-production` label. Source: `THREE_VM_CONFIGURATION_SHEET.md` Step 3, Step 4 and section 9.9.

## Why

The training phase needs more CPU and memory than GitHub-hosted runners provide. Lightweight checks stay on GitHub's servers. Training and staging run on VM1.

| Stage | Workflow | Runs on |
|---|---|---|
| 1 CI (lint, tests, image build and publish) | `1_continuous_integration.yml` | GitHub-hosted (`ubuntu-latest`) |
| 2 Delivery (training, selection, registration) | `2_continuous_delivery.yml` | VM1, label `flight-training` |
| 3 Staging | `3_continuous_staging.yml` | VM1, label `flight-staging` |
| 4 Deployment | `4_continuous_deployment.yml` | VM2, label `flight-production` |

## How it works

- The runner on the VM opens an outbound HTTPS (443) connection to GitHub and polls for jobs. No inbound ports, webhooks or VPN sessions are needed.
- When a workflow is triggered, GitHub queues the job. The runner whose labels match `runs-on` picks it up.
- If no matching runner is online, the job stays **Queued** and fails after about 24 hours.

## Prerequisites

- Admin rights on the repository (to open runner settings and get a registration token).
- SSH access to VM1 (`ssh <user>@10.17.0.202`) with sudo.
- Outbound TCP 443 from VM1 to GitHub, GitHub Actions and `ghcr.io`.
- GitHub protections in place before any internal runner is enabled (config sheet Step 3):
  - PRs, forks and Dependabot validation run on hosted runners only.
  - Never use `pull_request_target` to run untrusted code with internal access.
  - Restrict runner access to this repository with a runner group.

## 1. Install Docker

Install Docker Engine from Docker's official apt repository, not the snap or `docker.io` packages.

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Verify:

```bash
docker --version
docker compose version
systemctl is-active docker      # active
systemctl is-enabled docker     # enabled
sudo docker run --rm hello-world
```

Also install `git` and `jq`, which the workflows use on the runner.

## 2. Create a user and directory per runner

One non-root service user and one directory per runner:

```bash
sudo adduser --disabled-password --gecos '' runner-training
sudo install -d -m 0700 -o runner-training -g runner-training /opt/actions-training

sudo adduser --disabled-password --gecos '' runner-staging
sudo install -d -m 0700 -o runner-staging -g runner-staging /opt/actions-staging
```

## 3. Download the runner package

In GitHub: repository **Settings, Actions, Runners, New self-hosted runner**, choose **Linux** and the VM's CPU architecture. GitHub shows the current download URL, checksum and a one-time registration token.

As each runner user, inside its own directory, run the download, checksum and extract commands GitHub displays:

```bash
sudo -iu runner-training
cd /opt/actions-training
# commands shown by GitHub
```

Use GitHub's current instructions rather than a hard-coded runner version.

## 4. Register each runner

Run as the runner user, never as root. Enter the one-time token when prompted. Do not put it in scripts or shell history.

```bash
# in /opt/actions-training, as runner-training
./config.sh --url https://github.com/BrunoSuDu/LAIA --name laia-dev-training --labels flight-training

# in /opt/actions-staging, as runner-staging
./config.sh --url https://github.com/BrunoSuDu/LAIA --name laia-dev-staging --labels flight-staging
```

The labels must match the `runs-on` values in the workflows exactly: `[self-hosted, flight-training]` and `[self-hosted, flight-staging]`.

## 5. Give the runner users Docker access

The jobs run containers, so both users need access to the Docker socket:

```bash
sudo usermod -aG docker runner-training
sudo usermod -aG docker runner-staging
```

Docker group membership is root-equivalent on the host. Only trusted workflows may use these labels, and personal accounts must not be added to the group.

## 6. Install each runner as a service

As an admin user, in each runner directory. Do this after step 5 so the service picks up the group membership:

```bash
cd /opt/actions-training
sudo ./svc.sh install runner-training
sudo ./svc.sh start
sudo ./svc.sh status

cd /opt/actions-staging
sudo ./svc.sh install runner-staging
sudo ./svc.sh start
sudo ./svc.sh status
```

If group membership changes later, restart the service (`sudo ./svc.sh stop && sudo ./svc.sh start`).

## 7. Verify

- In GitHub, **Settings, Actions, Runners** shows `laia-dev-training` and `laia-dev-staging` as **Idle**.
- Each runner user can reach Docker:
  ```bash
  sudo -u runner-training docker ps
  sudo -u runner-staging docker ps
  ```
- Logs show the runner is listening for jobs:
  ```bash
  journalctl -u 'actions.runner.*' -n 30 --no-pager
  ```
- After a reboot of VM1, both runner services and Docker start on their own.

## 8. Run the diagnostic workflows

`diag_training_runner.yml` and `diag_staging_runner.yml` (in `.github/workflows/`) are manual smoke tests. They print the host, user and resources, check Docker and Compose, and run a small container.

1. Make sure both files are on `main`, the default branch. The **Run workflow** button only appears for workflows there.
2. Open the **Actions** tab, select each diagnostic and click **Run workflow**.
3. Both jobs should finish green, with the host `ubuntu22` and the user `runner-training` or `runner-staging`.

| Symptom | Cause |
|---|---|
| Job stays Queued | No online runner matches the labels, or the runner group does not include this repository |
| `docker: command not found` / `permission denied` | Docker not installed or the user is not in the `docker` group (steps 1 and 5) |
| Image pull fails | VM1 cannot reach the registry on 443 |

Delete the diagnostic workflows once both pass.

## 9. Repository settings the pipeline needs

Set under **Settings, Secrets and variables, Actions**:

- Variables: `BTS_DATA_DIR` (existing folder on VM1), `RELEASE_STORE_DIR` (writable folder on VM1 and VM2), `MLFLOW_MODEL_NAME`, `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT`, `STAGING_URL` (`http://10.17.0.202:8001`), `PRODUCTION_URL` (`http://10.17.0.166:8000`), `PROD_MAX_P95_MS`.
- Secrets: `MLFLOW_TRACKING_USERNAME`, `MLFLOW_TRACKING_PASSWORD`.

## Security notes

- Runners serve trusted events only. Labels route jobs but are not a security boundary, so restrict access with runner groups and branch protection.
- No production credentials on VM1.
- No personal SSH keys or GitHub logins on the runner accounts. Registration tokens are one-time and are never stored.
- Registry logins inside jobs use a temporary `DOCKER_CONFIG` that is removed at the end of the job.
- If a runner is compromised, remove its registration in GitHub and rebuild the host.

## Related

- Pipeline design: `0_implementation_plan_cicd.md`
- Full VM configuration: `THREE_VM_CONFIGURATION_SHEET.md`
