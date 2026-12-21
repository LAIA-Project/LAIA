## VM allocation and address history

The [21 December 2026 update](../memory/interactions/2026-12-21.md) changes
only VM1 since the [30 November recovery](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md).

| Host | Reported 21 Dec 2026 | Reported 30 Nov 2026 |
| --- | --- | --- |
| VM1 `laia-dev` | `10.17.0.200` | `10.17.0.155` |
| VM2 `laia-prod` | `10.17.0.162` | `10.17.0.162` |
| VM3 `laia-monitor` | `10.17.0.152` | `10.17.0.152` |

No live checks were made. The [DVC remote](../../.dvc/config) still uses
VM1's November address. Check the [MLflow tracking URI and allowed hosts](../cicd/6_MLFLOW_DEVELOP_INTEGRATION.md)
before relying on VM1. Some monitoring templates still contain the original
IPs shown in the allocation below. See the [deployment warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).

| Form field | VM1: training/staging | VM2: production | VM3: monitoring |
|---|---|---|---|
| **Template** | Ubuntu Server 22.04 | Ubuntu Server 22.04 | Ubuntu Server 22.04 |
| **Name** | `laia-dev` | `laia-prod` | `laia-monitor` |
| **Description** | MLflow, training and staging | Production inference API | Metrics, events and model monitoring |
| **vCPUs** | **6** | **2** | **2** |
| **RAM** | **8 GiB** | **4 GiB** | **4 GiB** |
| **Total disk per VM** | **50 GB** | **25 GB** | **25 GB** |
| **Disk name** | `laia-dev` | `laia-prod` | `laia-monitoring` |
| **IP (original allocation)** | 10.17.0.202 | 10.17.0.230 | 10.17.0.166 |
