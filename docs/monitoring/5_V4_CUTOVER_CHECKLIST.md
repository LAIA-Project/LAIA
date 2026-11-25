# v4 上线操作清单

适用范围：把排行榜接入（PR [#36](https://github.com/LAIA-Project/LAIA/pull/36)，已于 2026-11-24 合并）以及后续修复 PR（分支 `fix/leaderboard-review-followups`）从 develop 发布到生产，包括监控账本 v4 切换。整理于 2026-11-24，执行人 brunodu。

先读这几点：

- **只有 serving 镜像是自动部署的。**监控镜像（`deploy/monitoring/Dockerfile.monitoring`）没有工作流构建或发布，VM3 中央端也不在发布流程里，所以 C–F 阶段要手动做（见 [M11](../memory/OPEN_FINDINGS.md)）。
- **合并到 main 会立刻触发生产部署**（`4_deployment.yml`）。VM2 的准备（阶段 F 前半段）必须在合并 main 之前做完；B.3 的核对必须在停机之前通过。
- **main 已经包含 PR #36。**PR #37 于 2026-11-24 22:54 直接合并进 main，带入了 PR #36。随后的 Deployment 停在 "Find staged release"，没有改动 VM2。在 VM 准备完成前，即使 main 找到了 staged 产物，部署也会在 "Prepare persistent production monitoring" 失败：v4 的 `compose.shipper.yaml` 要导入旧监控镜像里没有的 `check_schema`。部署会在动 API 之前停下，所以 API 是安全的。
- **Delivery 目前会失败。**2026-11-24 起 `2_delivery.yml` 的 checkout 使用了 `lfs: true`，而训练 runner 上没有 `git-lfs`。修好之前不会产生新的 staged 产物，也就无法发布。
- **VM2 的 shipper compose 来自工作流检出的 main 代码**，会自动更新；镜像固定值 `/etc/laia/config/producer.env` 要手动改。**VM3 的 compose 和配置文件来自 `/opt/laia/monitoring/current`**，要手动换。
- 下面用 `<SHA>` 表示后续修复 PR 合并进 develop 后的提交，`<SHORT>` 是它的前 7 位，`<IMAGE_ID>` 是新监控镜像的 `sha256:` ID，`<DATE>` 是操作当天的 UTC 日期（`YYYYMMDD`）。尖括号里的值要替换成实际值。
- 每做完一个阶段，就在当天的 `docs/memory/interactions/` 日志里记一条：做了什么、看到的结果、镜像 ID 和备份路径。不要记录任何 token 内容。
- **执行前要确认的未知项：**VM3 中央库的 volume 名（预计 `laia-monitoring_monitor-data`）、两台 VM 的 nginx 站点文件路径和 access log 路径、VM3 的 read token 文件路径。清单里都附了查看命令。
- **执行进度（2026-11-25，brunodu）：**C、D、E 已完成。镜像从 `ccb85f0` 构建，VM3、VM2 上的 ID 都是 `sha256:0dc2d2810ec43207c8533da17cf8fc5e5e5cbdf6ddc67a8f292ee0ad01bc863e`。VM3 的 `current` 已指向 `/opt/laia/monitoring/releases/20261125-ccb85f0`，旧目录是 `20261106-e160756ab0be`。中央库是 v4；旧库备份在 `/srv/laia/monitoring-backups/v4-cutover-vm3-20261125/`（74 个请求、10050 条预测，完整性 ok）。VM3 nginx 的上限已改为 16m。F 尚未开始。如果发布提交和 `ccb85f0` 之间监控相关路径有变化，要先重建镜像。
- 所有 nginx 和数据库备份都放在 `/srv/laia/monitoring-backups/` 下。**不要把备份文件放进 nginx 的配置目录**，否则可能被一起加载。

## A. 后续修复 PR 合并到 develop

1. 确认后续修复 PR 的 CI 是绿的，并且有另一位组员在 GitHub 上 approve（团队规则：不能自己 approve 自己的 PR）。
2. 合并 PR，记下合并提交：

```powershell
git fetch origin
git log -1 --format='%H %s' origin/develop
```

## B. 等自动流程跑完，核对发布内容

1. 在 Actions 页面依次确认 `<SHA>` 的 **CI → Delivery → Staging** 都是绿的。Delivery 会重新训练模型并推送 serving 镜像，耗时较长。Staging 的冒烟测试包含逐行兜底的检查。
2. 开 develop → main 的发布 PR，请一位组员 approve，**但先不要合并**。
3. **停机前核对：**合并后的源码树必须和 develop 一致，并且这个源码树有 Staging 产物。否则部署会在第一步失败，而这时旧 API 已经删掉了。

```powershell
git fetch origin
$tree = git rev-parse "origin/develop^{tree}"
git merge-tree --write-tree origin/main origin/develop    # 输出必须等于 $tree
gh api "repos/LAIA-Project/LAIA/actions/artifacts?name=staged-$tree" --jq '.total_count'   # 必须 ≥ 1
```

只要有一项不符合，就不要进入阶段 F。先查清楚 main 上多了什么，或者 Staging 为什么没有产物。

## C. 在本机构建 v4 监控镜像（不停机）

用干净导出构建。`core.autocrlf=false` 很重要：11-08 那次曾因 CRLF 导致导出文件和 Git 内容不一致。**Windows PowerShell 5.1 不能用管道传 tar**，它会把二进制流按文本处理，导致解包失败。所以先写成文件，再解包。

```powershell
$sha = git rev-parse origin/develop
$short = $sha.Substring(0, 7)
$dir = Join-Path $env:TEMP "laia-monitoring-$short"
New-Item -ItemType Directory -Path $dir | Out-Null
git -c core.autocrlf=false archive --format=tar -o "$dir-src.tar" $sha
tar -xf "$dir-src.tar" -C $dir
docker build --platform linux/amd64 -f "$dir/deploy/monitoring/Dockerfile.monitoring" --label "org.opencontainers.image.revision=$sha" -t "laia-monitoring:$short" $dir
```

验证镜像：

```powershell
docker image inspect "laia-monitoring:$short" --format '{{.Id}} {{.Config.User}} {{.Architecture}}'
docker run --rm --network none --entrypoint python "laia-monitoring:$short" -c "from laia_flights.monitoring.store import SCHEMA_VERSION; import scripts.monitoring.monitoring; print(SCHEMA_VERSION)"
```

预期：用户为 `10001:10001`，架构为 `amd64`，输出 `4`。把镜像 ID 记为 `<IMAGE_ID>`。

打包镜像，同时打包 VM3 要用的配置文件：

```powershell
docker save --output "$dir-image.tar" "laia-monitoring:$short"
git -c core.autocrlf=false archive --format=tar -o "$dir-bundle.tar" $sha deploy/monitoring
Get-FileHash -Algorithm SHA256 "$dir-image.tar", "$dir-bundle.tar"
```

## D. 传到 VM3 和 VM2 并装载（不停机）

```powershell
scp "$dir-image.tar" "$dir-bundle.tar" <vm3-ssh>:/tmp/
scp "$dir-image.tar" <vm2-ssh>:/tmp/
```

在**每台** VM 上执行（VM3 还要多核对一个 bundle 包）：

```bash
sha256sum /tmp/laia-monitoring-<SHORT>-image.tar      # 和本机的哈希一致
sha256sum /tmp/laia-monitoring-<SHORT>-bundle.tar     # 仅 VM3：和本机的哈希一致
sudo docker load -i /tmp/laia-monitoring-<SHORT>-image.tar
sudo docker image inspect laia-monitoring:<SHORT> --format '{{.Id}}'   # 等于 <IMAGE_ID>
```

镜像 ID 取决于 Docker 的镜像存储方式：containerd 存储显示 OCI 索引摘要；经典存储显示归档 `manifest.json` 里的配置摘要。所以本机和 VM 的存储方式不同时，两边显示的 ID 可能不一样。后面写进配置文件的，以 VM 上 `docker image inspect` 实际显示的值为准，它必须是这两个摘要之一。2026-11-25 构建本机和两台 VM 都用 containerd 存储，显示的都是 `sha256:0dc2d281…`。

## E. VM3 中央端切换（API 不停机）

先换 VM3。旧的 v3 shipper 仍会发旧格式的事件，v4 中央端可以接收，所以这一步不影响 API。

**1. 记录现状**

```bash
readlink -f /opt/laia/monitoring/current                      # 记下旧 release 目录，回滚要用
sudo docker volume ls --format '{{.Name}}' | grep -i monitor   # 确认中央库的 volume 名
cd /opt/laia/monitoring/current
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml ps
```

**2. 解开新配置文件（先不切换、不改配置）**

```bash
NEW=/opt/laia/monitoring/releases/<DATE>-<SHORT>
sudo install -d -m 0755 "$NEW"
sudo tar -x -C "$NEW" -f /tmp/laia-monitoring-<SHORT>-bundle.tar
```

**3. 停止写入，备份并验证旧库**

以下 `VOL` 用第 1 步确认的 volume 名。

```bash
cd /opt/laia/monitoring/current
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml stop monitoring notification-sink
VOL=laia-monitoring_monitor-data
B=/srv/laia/monitoring-backups/v4-cutover-vm3-<DATE>
sudo install -d -o 10001 -g 10001 -m 0750 "$B"
sudo docker run --rm --user 10001:10001 --network none -v "$VOL":/state -v "$B":/backup --entrypoint python <IMAGE_ID> -m scripts.monitoring.monitoring backup --db /state/events.sqlite3 --output /backup/vm3-central-v3.sqlite3
sudo docker run --rm --user 10001:10001 --network none -v "$B":/backup:ro --entrypoint python <IMAGE_ID> -c "import sqlite3; c=sqlite3.connect('file:/backup/vm3-central-v3.sqlite3?mode=ro&immutable=1', uri=True); print(c.execute('pragma user_version').fetchone()[0], c.execute('select count(*) from requests').fetchone()[0], c.execute('select count(*) from predictions').fetchone()[0], c.execute('pragma integrity_check').fetchone()[0])"
```

预期：版本为 `3`，请求数和预测数大于 0，最后一项为 `ok`。**不符合就停下**，用 `up -d` 恢复旧服务后排查，不要进入第 4 步。必须用 `immutable=1`：备份保留了原库的 WAL 模式，从只读挂载以 `mode=ro` 打开会报 `unable to open database file`（2026-11-25 在 VM3 上遇到过）。

**4. 改镜像固定值，删除旧库，启动 v4**

```bash
sudo cp -p /etc/laia/config/monitoring.env "$B/monitoring.env.bak"
sudo sed -i 's|^LAIA_MONITORING_IMAGE=.*|LAIA_MONITORING_IMAGE=<IMAGE_ID>|' /etc/laia/config/monitoring.env
sudo diff "$B/monitoring.env.bak" /etc/laia/config/monitoring.env   # 只应有镜像这一行不同
sudo docker run --rm --user 10001:10001 --network none -v "$VOL":/state --entrypoint python <IMAGE_ID> -c "from pathlib import Path; [Path('/state/events.sqlite3' + s).unlink(missing_ok=True) for s in ('', '-wal', '-shm')]"
sudo ln -sfn "$NEW" /opt/laia/monitoring/current
cd /opt/laia/monitoring/current
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml config --quiet
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml up -d --no-build --force-recreate --wait --wait-timeout 120
```

`--force-recreate` 是必须的：容器挂载的配置文件路径在创建时就固定了，不重建会继续读旧 release 目录。

**5. nginx 请求体上限改为 16m**

```bash
sudo nginx -T 2>/dev/null | grep -nE '^# configuration file|client_max_body_size'   # 找到 laia-monitoring 站点文件
SITE=$(readlink -f <vm3-site-file>)                         # 如果是链接，改它指向的真实文件
sudo install -d -m 0750 /srv/laia/monitoring-backups/nginx-vm3-<DATE>
sudo cp -p "$SITE" /srv/laia/monitoring-backups/nginx-vm3-<DATE>/
sudo sed -i 's/client_max_body_size 4m;/client_max_body_size 16m;/' "$SITE"
sudo grep -n 'client_max_body_size' "$SITE"                 # 必须显示 16m；如果还是原值，手动修改
sudo nginx -t && sudo systemctl reload nginx
```

**6. 验证**

```bash
cd /opt/laia/monitoring/current     # compose 文件路径是相对的；切换 current 后也要重新 cd
curl -sS --cacert /etc/laia/tls/monitor-ca.crt https://10.17.0.166/healthz
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml exec monitoring python -c "import sqlite3; print(sqlite3.connect('/state/events.sqlite3').execute('pragma user_version').fetchone()[0])"
```

预期：健康检查返回 200，库版本为 `4`。在 VM2 上用 `sudo docker logs --since 5m laia-producer-shipper-1 | tail` 确认旧 shipper 仍在正常发送，`pending_count` 能降到 0。Grafana（`https://10.17.0.166:8443`）的面板应该有 mode 选择器。

## F. VM2 切换并合并 main（有停机）

**1. 检查 API 前面的 nginx（不停机，可提前做）**

```bash
sudo nginx -T 2>/dev/null | grep -nE '^# configuration file|server_name|listen|location|proxy_pass|client_max_body_size|access_log'
```

要求：

- `/labels` 能转发到 `127.0.0.1:8000`（`location /` 或者单独的 `location`）；
- API 所在的 server 块里有 `client_max_body_size 9m;`。nginx 默认上限是 1m。设成比应用的 8 MiB 略大，超限时由应用返回 JSON 格式的 413。

如果需要改：先用 `readlink -f` 找到真实文件，备份到 `/srv/laia/monitoring-backups/nginx-vm2-<DATE>/`，改完用 `grep` 确认，再执行 `sudo nginx -t && sudo systemctl reload nginx`。同时记下 API 站点的 access log 路径，记为 `<vm2-access-log>`，G 阶段要用。

**2. 选好停机时间**

B.3 的核对已通过，发布 PR 也已获批。在 live 批次刚处理完之后开始（live 每 30 分钟一批）。sandbox 在停机期间失败不计分。

**3. 停 API，排空队列，备份并验证 spool，再删除**

```bash
sudo docker inspect flight-api --format '{{.Config.Image}}'   # 记为 <OLD_SERVING_IMAGE>，回滚要用
sudo docker stop flight-api && sudo docker rm flight-api     # 停机从这里开始
sudo docker logs --since 1m laia-producer-shipper-1 | tail -n 3   # 等到 pending_count 为 0
sudo docker stop laia-producer-shipper-1
B=/srv/laia/monitoring-backups/v4-cutover-vm2-<DATE>
sudo install -d -o 10001 -g 10001 -m 0750 "$B"
sudo docker run --rm --user 10001:10001 --network none -v laia-production-spool:/spool -v "$B":/backup --entrypoint python <IMAGE_ID> -m scripts.monitoring.monitoring backup --db /spool/events.sqlite3 --output /backup/vm2-spool-v3.sqlite3
sudo docker run --rm --user 10001:10001 --network none -v "$B":/backup:ro --entrypoint python <IMAGE_ID> -c "import sqlite3; c=sqlite3.connect('file:/backup/vm2-spool-v3.sqlite3?mode=ro&immutable=1', uri=True); print(c.execute('pragma user_version').fetchone()[0], c.execute('select count(*) from requests').fetchone()[0], c.execute('pragma integrity_check').fetchone()[0])"
```

预期：版本为 `3`，请求数大于 0，最后一项为 `ok`。**不符合就停下，不要删库**：执行 `sudo docker start laia-producer-shipper-1`，再用 H 里 VM2 的 API 启动命令，以 `<OLD_SERVING_IMAGE>` 恢复 API，然后排查。不要执行 H 里的换库步骤。确认无误后再删除：

```bash
sudo docker run --rm --user 10001:10001 --network none -v laia-production-spool:/spool --entrypoint python <IMAGE_ID> -c "from pathlib import Path; [Path('/spool/events.sqlite3' + s).unlink(missing_ok=True) for s in ('', '-wal', '-shm')]"
```

**4. 改 VM2 的镜像固定值**

```bash
sudo cp -p /etc/laia/config/producer.env "$B/producer.env.bak"
sudo sed -i 's|^LAIA_MONITORING_IMAGE=.*|LAIA_MONITORING_IMAGE=<IMAGE_ID>|' /etc/laia/config/producer.env
sudo diff "$B/producer.env.bak" /etc/laia/config/producer.env
stat -c '%a %U:%G' /etc/laia/config/producer.env      # 仍应为 644 root:root
```

不要手动运行 spool-init，部署工作流的 `producer_runtime prepare` 会用新镜像建 v4 空库并启动 shipper。

**5. 合并发布 PR 到 main**

合并后 `Deployment` 自动运行。依次确认以下步骤成功：Find staged release → Prepare persistent production monitoring → Roll out exact image digest（这次按全新部署处理）→ Verify production forwarding runtime。可以在 Actions 页面看，也可以执行 `gh run watch`。

## G. 上线后验证

```bash
curl -sS http://10.17.0.230/health        # ready 和 monitoring_ready 均为 true
sudo docker inspect flight-api --format '{{.Config.Image}}'
sudo docker ps --filter name=laia-producer
```

等排行榜 sandbox 的一到两批流量（每 5 分钟一批），然后检查。读取 token 时用 bash 内置的 `printf` 通过标准输入传给 `curl -K -`，这样 token 不会出现在任何进程的命令行参数里：

```bash
# VM2：/labels 回调和队列
printf 'header = "Authorization: Bearer %s"\n' "$(sudo cat /etc/laia/secrets/read_token)" | curl -sS -K - http://127.0.0.1:8000/metrics | grep -E 'label_deliveries|label_rows|pending_events'
# VM2：nginx 有没有 413 或 404（路径用 F.1 记下的；默认日志格式下 $7 是路径，$9 是状态码）
sudo grep -E '"POST /(classify|labels)' <vm2-access-log> | awk '{print $7, $9}' | sort | uniq -c
# VM2：sandbox 是否重复使用 request_id
sudo docker exec laia-producer-shipper-1 python -c "import sqlite3; c=sqlite3.connect('file:/spool/events.sqlite3?mode=ro', uri=True); print(c.execute(\"select source_request_id, count(*) from requests where mode='sandbox' group by 1 order by 2 desc limit 5\").fetchall())"
```

```bash
# VM3：sandbox 报告（read token 文件路径见 monitoring.env 的 LAIA_READ_TOKEN_FILE）
printf 'header = "Authorization: Bearer %s"\n' "$(sudo cat <vm3-read-token-file>)" | curl -sS -K - 'http://127.0.0.1:8002/report?mode=sandbox' | python3 -c "import json,sys; r=json.load(sys.stdin); m=(r['models'] or [{}])[0].get('overall', {}); print('predictions', r['prediction_count'], 'labeled', m.get('n'), 'fallback', m.get('fallback_ratio'), 'delay', r['label_delay_seconds'])"
```

预期：`label_deliveries_total{mode="sandbox",status="200"}` 在增加；`invalid` 和 `conflicts` 接近 0；nginx 日志里没有 413 和 404；VM3 的 sandbox 报告有预测和标签。

- **兜底比例接近 1：**说明字段格式不匹配，比如 `FL_DATE` 不是 `YYYY-MM-DD`。15 分钟后还会触发 `LAIAFallbackRatioHigh` 告警。先排查，live 开始前要解决。
- **同一个 `request_id` 计数很大：**说明 sandbox 在重复使用 request_id，见 OPEN_FINDINGS 里的后续处理。
- **live 开始后：**第二天看 live 报告和标签延迟 p50/p95，用来调整 `thresholds.json` 里的 `expected_label_delay_seconds`。

## H. 回滚

这条回滚路径从未演练过。先修 Deployment 的问题再前进（修复后执行 `gh run rerun <run-id> --failed`），只有前进无望时才回滚。回滚时一律**先停掉所有 v4 写入者，再换库**。拷回数据库要通过 `--user 10001:10001` 的容器，保证文件属主正确。

**VM3**

```bash
cd /opt/laia/monitoring/current
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml stop monitoring notification-sink
B=/srv/laia/monitoring-backups/v4-cutover-vm3-<DATE>
VOL=laia-monitoring_monitor-data
sudo cp -p "$B/monitoring.env.bak" /etc/laia/config/monitoring.env
sudo docker run --rm --user 10001:10001 --network none -v "$VOL":/state -v "$B":/backup:ro --entrypoint python <IMAGE_ID> -c "import shutil; from pathlib import Path; [Path('/state/events.sqlite3' + s).unlink(missing_ok=True) for s in ('', '-wal', '-shm')]; shutil.copyfile('/backup/vm3-central-v3.sqlite3', '/state/events.sqlite3')"
sudo ln -sfn <E.1 记下的旧 release 目录> /opt/laia/monitoring/current
cd /opt/laia/monitoring/current
sudo docker compose --env-file /etc/laia/config/monitoring.env -f deploy/monitoring/compose.yaml -f deploy/monitoring/compose.vm.yaml up -d --no-build --force-recreate --wait --wait-timeout 120
```

如果改过 nginx，也从 `nginx-vm3-<DATE>/` 拷回，然后执行 `sudo nginx -t && sudo systemctl reload nginx`。

**VM2**

```bash
sudo docker rm -f flight-api 2>/dev/null; sudo docker stop laia-producer-shipper-1 2>/dev/null
B=/srv/laia/monitoring-backups/v4-cutover-vm2-<DATE>
sudo cp -p "$B/producer.env.bak" /etc/laia/config/producer.env
sudo docker run --rm --user 10001:10001 --network none -v laia-production-spool:/spool -v "$B":/backup:ro --entrypoint python <IMAGE_ID> -c "import shutil; from pathlib import Path; [Path('/spool/events.sqlite3' + s).unlink(missing_ok=True) for s in ('', '-wal', '-shm')]; shutil.copyfile('/backup/vm2-spool-v3.sqlite3', '/spool/events.sqlite3')"
```

- **shipper：**旧镜像必须配旧的 compose 文件，因为新版 compose 的健康检查会导入旧镜像里没有的 `check_schema`。在本机用 `git show <发布前的 main 提交>:deploy/monitoring/compose.shipper.yaml` 导出，传到 VM2 的 `/tmp/compose.shipper.v3.yaml`，然后执行：

```bash
sudo docker compose --env-file /etc/laia/config/producer.env -f /tmp/compose.shipper.v3.yaml up -d --wait shipper
```

- **API：**用 F.3 记下的旧 serving 镜像手动启动，参数照 `scripts/deployment/rollout.py` 的 `run_options` 和 `_monitoring_mounts`：

```bash
sudo docker run -d --name flight-api --restart unless-stopped --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop ALL --security-opt no-new-privileges -p 0.0.0.0:8000:8000 --mount type=volume,src=laia-production-spool,dst=/spool --mount type=bind,src=/etc/laia/secrets/read_token,dst=/run/secrets/read_token,readonly --entrypoint python <OLD_SERVING_IMAGE> flight_app.py --model model_data/model.pkl --host 0.0.0.0 --port 8000 --monitor-db /spool/events.sqlite3 --monitor-read-token-file /run/secrets/read_token
curl -sS http://10.17.0.230/health
```

回滚后，在日志和 OPEN_FINDINGS 里记录原因和状态。

## I. 通知与收尾

- **André：**serving 依赖 features 里的 `normalize_record`、`parse_value`、`InputError`、`input_fields`，以及配置里的 `fields`/`aliases` 结构，请保持不变。
- **模型组：**在训练流程里加缺失值处理（在每个训练折内拟合填补值，并加缺失标记），重训之后可以去掉服务端兜底。
- **确认排行榜登记的 URL：**`/classify` 指向生产入口，`/labels` 是同一个地址把路径换成 `/labels`。
- **更新记录：**在 `PROJECT_STATE.md`、`OPEN_FINDINGS.md`（M11：VM3 已刷新）和当天日志里记下实际的镜像 ID、备份路径和验证结果，再按流程提交。
