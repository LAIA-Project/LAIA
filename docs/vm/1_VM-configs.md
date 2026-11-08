| Form field | VM1: training/staging | VM2: production | VM3: monitoring |
|---|---|---|---|
| **Template** | Ubuntu Server 22.04 | Ubuntu Server 22.04 | Ubuntu Server 22.04 |
| **Name** | `laia-dev` | `laia-prod` | `laia-monitor` |
| **Description** | MLflow, training and staging | Production inference API | Metrics, events and model monitoring |
| **vCPUs** | **6** | **2** | **2** |
| **RAM** | **8 GiB** | **4 GiB** | **4 GiB** |
| **Total disk per VM** | **50 GB** | **25 GB** | **25 GB** |
| **Disk name** | `laia-dev` | `laia-prod` | `laia-monitoring` |
| **IP** | 10.17.0.202 | 10.17.0.230 | 10.17.0.166 |
