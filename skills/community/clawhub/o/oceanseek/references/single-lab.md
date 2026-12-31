# Docker Compose 与 Helm 单机无人值守联测

Compose 与 Helm（固定 Chart 1.0.3）均使用 OceanSeek 4.6.3.1 和 LogService 1.3.4。要检查更新或在已有 Kubernetes 集群使用最新稳定版，见[版本选择](helm.md#启动前检查版本)。两者均使用内置 MinIO。脚本自动下载发布文件、按摘要拉取 Linux AMD64 镜像、经 SSH 分发、安装运行时并执行 SQL 事务和重连回读。仅限空白、可回收的专用测试机。已有实例或共享集群请使用 [Compose](compose.md) 或 [Helm](helm.md) 运维流程。

## 运行前

- 管理机使用 Linux、Python 3、OpenSSH、curl 和 tar。默认通过 HTTPS 匿名获取 Quay 清单与镜像层，按 8 MiB 分段重试，按清单校验完整摘要，无需安装 Docker 或 Skopeo。每个任务预留 16 GiB 临时空间，可用 `TMPDIR` 指定目录。显式选择 `--transport skopeo` 时另需支持匿名拉取、重试与保留摘要的 Skopeo（如 1.14.6）。
- 管理机可访问 Quay 及其镜像层下载站、阿里云镜像站。Helm 还需访问 `get.helm.sh`、Rancher 国内镜像站或 GitHub Release。默认从 GitHub Release 下载 Chart。网络重试均失败才尝试使用 Skill 附带的同版公开原包。摘要不符直接停止。详见[公开下载说明](releases.md#公开下载)。
- 每种方式使用一台 Alibaba Cloud Linux 3 x86_64 专用机，systemd 正常，能从系统 DNF 源安装 jq、MariaDB 客户端等依赖。家目录至少 16 GiB 空闲，数据盘挂载到 `/data/1`。Docker、K3s 等运行时和本次专用路径须为空。请使用隔离网络，不对公网开放主机和集群端口。
- Compose 至少 2 vCPU，建议 4 vCPU 或以上。可用内存须覆盖[整套预算](compose.md#整套服务的内存预算)，空白数据盘建议空闲 250 GiB。轻量体验用 24 GiB 独立盘验证过，安装前 `/data/1` 至少要有 23 GiB 可用空间，低于建议值时提示增长风险，预留 32881、32886。
- Helm 建议至少 16 vCPU、32 GiB 内存、350 GiB 可用数据盘，预留 6443、10250、12883，避免与集群网段 `10.242.0.0/16`、`10.243.0.0/16` 冲突。
- 使用主机指纹已核验的 SSH 别名或 `用户@主机`，普通账号能免交互 SSH 和 `sudo -n`。可用 `-p 端口`、`-F SSH配置文件`。脚本禁用交互和代理转发，不接收密码。

## 在管理机的 Skill 安装目录执行

替换示例目标，按分工选一条。默认根据专用机的 `MemAvailable` 自动选择 23 GiB 或 6 GiB。仅当用户明确指定预算时，在 Compose 命令中增加 `--memory 20G` 等实际值。下载前和安装前各检查一次，以安装前的可用量为准。可用量不足 6 GiB 或无法容纳指定预算则停止，指定值不会被自动调整。低于 23 GiB 时按 [Skill 交付要求](../SKILL.md#交付结果)在最终答复中说明仅供短时 SQL 验证，不能用于压力测试、性能测试或生产，并给出扩容方式和标准配置。两条命令不能指向同一主机。

```bash
python3 scripts/single-lab.py compose --dedicated-host admin@192.0.2.10
```

```bash
python3 scripts/single-lab.py helm --dedicated-host admin@192.0.2.11
```

脚本会在目标机安装工具到 `/usr/local/bin`，启用 `oceanseek-docker.service` 或 `oceanseek-k3s.service`，数据位于 `/data/1/oceanseek`。K3s 使用单节点、local-path 存储、ClusterIP 和关闭 Dashboard 的配置。在 cgroup v1 主机上只为这个新建的 kubelet 设置 `failCgroupV1: false`。优先选 cgroup v2 节点。

## 判断结果

必须同时满足命令退出码 0、输出 `SQL PASS` 和标准输出中的相应末行标记。低配部署成功后，标准错误流还会输出使用限制和标准配置。脚本创建单独的 `qa_*` 数据库，提交 ID 1，回滚 ID 2，用新连接只读到 `1 committed`。不要手动跳过失败检查。

| 方式 | 自动核对 | 标准输出末行 |
| --- | --- | --- |
| Compose | 8 个镜像，5 个一次性服务正常退出，9 个常驻服务运行，健康检查通过。SQL 和 obshell 仅监听本机 32881、32886 | `PASS unattended compose` |
| Helm | 15 个镜像，Release deployed，两个集群资源 running，7 个常驻 Pod Ready，9 个业务 PVC Bound。通过本地 12883 转发到 oceanseek-sql:2883，结束后关闭转发 | `PASS unattended helm` |

Helm 的 `storage-check-*` 是临时 PVC。检查 Job 完成后可能短暂显示 Terminating，等待 300 秒保留期结束再复查。不要移除保护标记或删除业务卷。

## 内存选档验收

每个新装用例使用独立的空白测试机。记录两次 `COMPOSE_AVAILABLE_GIB` 和最终 `Selected Compose budget`。只给出整机容量时，省略 `--memory`。按安装前实测可分配量验收，另核对上面的 SQL 与健康检查。

| 可分配内存 | 用户要求 | 预期结果 |
|---|---|---|
| 23 GiB 或更多 | 未指定 | 23 GiB 标准模式 |
| 6 至不足 23 GiB | 未指定 | 6 GiB，Observer 容器限 2 核 |
| 26 GiB | 指定 16 GiB | 传 `--memory 16G`，保留 16 GiB |
| 32 GiB | 指定 24 GiB | 传 `--memory 24G`，保留 24 GiB |
| 14 GiB | 指定 16 GiB | 提示还差 2 GiB，停止，不降档 |
| 不足 6 GiB | 未指定 | 提示最低要求和缺口，停止 |
| 26 GiB | 指定 5 GiB | 提示最低 6 GiB，停止 |

要单独复核边界，可在管理机空目录调用 `python3 "$SKILL_DIR/scripts/single_lab/memory.py" --available 22 --output auto22.yaml`。替换可用量、可选的 `--memory` 和输出文件名。每次使用新文件名。成功时核对预算和 14 个容器上限，失败时应无新文件。生成配置只能验证选档，部署通过还需核对运行值。

低于 23 GiB 的每个成功用例都检查[最终答复](../SKILL.md#交付结果)，包括用户主动指定的规格。必须说明实际预算、仅供短时 SQL 验证、不能用于压力测试、性能测试或生产，并提供扩容方式和标准配置。低配只验 SQL，需压测时先完成[保留原卷升至标准模式](compose.md#保留原卷升至标准模式)。

## 复查与故障处理

进入目标机的 `~/oceanseek-lab`，查看 `images.verified`、`sql-result.txt`，以及 `services.json` 或 `resources.txt`。发布文件见 [files.lock](../scripts/single_lab/files.lock)，镜像摘要和配置 ID 见 [images.lock](../scripts/single_lab/images.lock)。镜像准备失败先检查管理机出口和磁盘。DNF 安装查 `packages.log`，远端部署查 `install.log`，服务查对应 systemd 日志。

```bash
cd ~/oceanseek-lab
# Compose 主机
sudo /usr/local/bin/docker compose -p oceanseek --env-file .env -f compose.yaml -f compose.memory.yaml ps -a
```

```bash
cd ~/oceanseek-lab
# Helm 主机
helm --kubeconfig "$PWD/kubeconfig" -n oceanseek list
kubectl --kubeconfig "$PWD/kubeconfig" -n oceanseek get pods,jobs,pvc,obclusters,oblogserviceclusters
```

管理机完成全部下载和校验后才会在目标机创建目录和安装依赖。下载失败时可修复网络后直接重试。开始安装后失败会保留现场，重复部署会被拒绝，复测请换空白机。归档时仅收集脱敏状态和结果，禁止分享 kubeconfig、Secret、完整日志、口令或整个工作目录。验收完毕按环境管理流程回收专用机，回收会删除全部数据。

安装通过后，按[单机运维命令](lab-ops.md)在目标机执行。请保留原安装目录和验收日志。
