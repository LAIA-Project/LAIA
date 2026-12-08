## VM allocation and address history

The allocation below retains the original addresses. The latest
[monitoring work/incident summary](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
reports an address change and manual recovery on **30 November 2026**:

| Host | Last reported address |
| --- | --- |
| VM1 `laia-dev` | `10.17.0.155` |
| VM2 `laia-prod` | `10.17.0.162` |
| VM3 `laia-monitor` | `10.17.0.152` |

These are attributed operational records, not fresh connectivity or hardware
checks. Some checked-in deployment templates still contain the original IPs;
see the [reconciliation warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning)
before using them. Resource allocations below were not re-audited.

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
