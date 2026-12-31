# 单机部署后的运维

以下入口只适用于 [单机联测](single-lab.md) 创建的专用主机。正常部署完成后，将同一版本的完整 Skill 目录放到目标机的 `~/skill`，以原部署用户执行。保留 `~/oceanseek-lab`、原项目名和原事务探针。共享环境、生产实例或自行修改过的安装按 [生命周期说明](lifecycle.md) 处理。

## 确定目标

```bash
mode=compose    # Helm 主机改为 helm
ops=(bash "$HOME/skill/scripts/lab-ops.sh" "$mode")
"${ops[@]}" status
"${ops[@]}" check
```

检查目标主机、集群节点、SQL 版本和安装时的已提交行。以下变更命令独立选择，先核对目标与授权。示例将确认参数保存在数组中。

```bash
target=(--confirm "$mode@$(hostname)")
```

### 停止和恢复

停写、排空连接，检查备份与恢复点，记录原数据。停机执行 `"${ops[@]}" stop "${target[@]}"`。恢复执行 `"${ops[@]}" start "${target[@]}"`。检查安装时的事务行、节点和原业务读写，再开放流量。

- Compose 使用 120 秒停止窗口。仅移除业务容器、保留网络和全部命名卷时，改用 `detach` 并输入 `Y` 或 `y` 确认，随后用 `start` 按原项目重建。禁止在保留流程中删除卷。
- Helm 仅适用于联测的单节点 K3s。操作影响全节点调度，先确认该节点只承载本次实验和基础设施。脚本记录节点和命名空间 UID，记录代理副本数，禁止节点调度，将代理缩至 0，再按 Pod UID 请求驱逐 Observer、LS 与内置 MinIO。检查原工作负载已停止且替代 Pod 未调度。保留 Operator、CR、PVC 和控制面。恢复时解除本次调度限制，恢复代理副本数，等待就绪和连续三次 SQL 回读。若驱逐失败，脚本尝试恢复调度及原代理副本，检查恢复结果和 `.paused-node` 记录，必要时按原授权执行 `start` 恢复并排查，禁止强制删除。多节点或共享集群不能照搬此方案。

### 变更演练

| 意图 | 选择的命令 | 验收范围 |
| --- | --- | --- |
| 两种部署的参数、账户和闪回 | `"${ops[@]}" sql-drill "${target[@]}"` | 动态调整并恢复 syslog_level，创建只读测试账号、验证拒绝写入、轮换并验证旧密码失效，闪回新建的测试表 |
| Compose 单 LS 维护 | `"${ops[@]}" restart-ls "${target[@]}" logservice-3` | 一次重启一个健康组成员，等全部服务恢复后回读原行 |
| Compose CPU 配额 | `"${ops[@]}" capacity-cycle "${target[@]}"` | 临时增加 Observer、三个 LS 容器的 CPU 配额并逐一恢复。数据库并行度和 LS 成员数不变 |
| Compose 失败变更回退 | `"${ops[@]}" monitor-rollback "${target[@]}"` | 只对 Prometheus 注入退出码 19，确认数据库仍可读，恢复原配置并核对 Observer 容器身份 |
| Helm 失败变更回退 | `"${ops[@]}" rejection-cycle "${target[@]}"` | 在专用环境提交一项已知不可变的 LS 启动参数，核对失败修订，再用原 values 发布新修订。验证原配置、CR、卷和原行，仅清理失败修订已完成且 UID 匹配的初始化 Job |
| Helm 同版配置修订 | `"${ops[@]}" revision-cycle "${target[@]}"` | 读取原修订的全部显式 values，同版升级并回退配置，核对数据库和卷的 UID 及原行 |
| Helm Observer 拓扑 | `"${ops[@]}" cycle-zone "${target[@]}"` | 增加独立测试 Zone，验证 ACTIVE 和回读，再移除。期间禁止放置业务租户或资源池。Operator 自动加入的 sys_pool 由其缩容流程处理 |
| Compose Observer 扩缩容 | `"${ops[@]}" cycle-observer "${target[@]}"` | 共享网络空间内启动独立的 3881/3882 实例，通过 SQL 加入同一 Zone。确认未分配单元后按地址移除，确认成员列表已还原才停止测试容器 |
| 两种部署的文件容量 | `"${ops[@]}" grow-capacity "${target[@]}"` | 在有剩余空间的原盘上将数据库 datafile_maxsize 从 38G 调到 39G，校验实际容量上升。Compose 写入 SQL，Helm 通过原 values 和完整参数列表更新期望值，等 Operator 同步后复查。保留变更，不扩展 PVC、不缩盘 |
| Compose LS 拓扑 | `"${ops[@]}" cycle-ls "${target[@]}"` | 新增带独立存储的临时成员，注册到 zone1-1。核实 4 个 Active 和读写链路后注销精确地址，确认恢复 3 个 Active 再移除临时资源 |
| Helm LS 拓扑 | `"${ops[@]}" cycle-ls "${target[@]}"` | 只调整既有 zone1 的副本，保留三个故障域，观察节点注册、注销和回读 |

Helm 发生升级失败时，先查看历史、任务和存储初始化 Job。若前后两个修订的初始化 Job 同时存在，直接 rollback 可能尝试修改旧 Job 的不可变字段。仅对这里已验证的参数拒绝场景，使用已保存的原配置和原 Chart 生成新修订。其他失败先确认数据格式及任务状态，不能强制替换资源。

Compose 新装的预算只覆盖原有 14 个服务。扩容演练另需核对新增节点的内存和存储余量，资源不足时不启动额外成员。

Compose 增减节点使用本版固定标识和本机回环地址，仅用于联测。不要用 `docker compose --scale` 替代成员注册。若中途失败，保留 `.log-member.yaml` 或 [Observer 叠加文件](../scripts/single_lab/observer-extra.yaml) 所引用的容器和卷，先在原项目查看成员。对 LS 使用 `ls_ctrl -H 127.0.0.1:50052 show ln` 检查 50057 地址，对 Observer 使用 `SELECT SVR_IP,SVR_PORT,STATUS FROM oceanbase.DBA_OB_SERVERS` 检查 3882 地址。在确认注销和迁移完成前不要删除实例或卷。

若 cycle-zone 已增加测试 Zone 但未提交缩容，确认原 AddZones 任务成功、只存在该次测试资源，且没有运行中的操作，再运行 `"${ops[@]}" finish-zone "${target[@]}"`。脚本按记录的 UID、Zone 和原操作确认归属。已提交 DeleteZones 时先跟踪原任务。

发生异常时先查看 SQL、CR 状态和事件。只要原操作仍在运行就不要提交第二个操作。记录原修订、操作名和失败阶段。确认有足够 CPU、内存和存储余量，节点改动前另核对租户 locality、资源池和故障域。临时配额如需持久化，按 [参数定制](customization.md) 修改原配置。单节点演练不能证明跨机容灾。

## 逻辑备份与迁移

仅用于受信任的普通测试库。先停 DDL，核对客户端支持、一致性要求、表引擎、视图和依赖。使用可信的私有目录，下面的文件名必须尚不存在。

```bash
probe=$(sed -n 's/^Test database: //p' "$HOME/oceanseek-lab/sql-result.txt")
dump="$HOME/$probe.sql"
"${ops[@]}" backup "${target[@]}" "$probe" "$dump"
```

将日志中输出的 SHA-256 保存在独立位置。把备份安全复制到独立存储，核对后再恢复。仅导入本次核实的可信 SQL 文件，导入拥有系统租户权限。目标库必须不存在。

```bash
"${ops[@]}" restore "${target[@]}" "copy_$probe" "$dump" "$digest"
```

上面的 `digest` 取独立记录的摘要。脚本对本机 `copy_原探针库名` 自动验证事务行。其他库和跨实例恢复须独立比对目标库结构、行数、关键数据、业务账号与读写。不要把库表导出当作全实例备份。

## 物理恢复演练

另备可由数据库节点访问的独立 S3 测试桶。没有独立测试桶时，隔离联测机可执行 `bash "$HOME/skill/scripts/lab-vault.sh" --dedicated-host "$PRIVATE_IPV4"`，将 PRIVATE_IPV4 设为本机可从容器访问的私有 IPv4。脚本从公开源下载并校验 MinIO，在新目录 `~/vault` 启动与业务存储分离的实例，生成下文的配置文件。仅限无外部访问的测试网，服务经 HTTP 使用 19920 端口，控制台仅在本机 19921 端口。此方式与数据库共用主机，无法抵御整机丢失。服务持续运行，保留所需备份后再回收专用主机。

自行提供桶时，使用当前账号拥有的 0600 JSON 文件，包含 `endpoint`（带协议）、`bucket`、`access_id`、`access_key`，不使用带签名的 URL。文件由私有凭据通道提供。使用短期受限权限，隔离测试网络，禁止上传文件或将密钥拼到命令行。

```bash
"${ops[@]}" physical-drill "${target[@]}" "$HOME/vault/vault.json"
```

脚本在 zone1 建立两个资源池、新建源租户、写入探针、开启归档与全量备份，等待归档覆盖最小 SCN，再恢复到独立目标租户。恢复客户端超时后查询原作业。以精确任务号、成功历史、目标 NORMAL 和新连接回读为准。恢复出的租户可能是备用租户。演练保留两个租户、备份、归档和私有凭据 `~/oceanseek-lab/drill-*/tenant.cnf`，请勿反复运行耗尽容量。仅在可回收的专用测试环境使用。

## 卸载和验收

`detach`、`uninstall` 和 `purge-retained` 每次操作都需在前台终端核对目标、删除范围和保留项，输入一次 `Y` 或 `y` 并回车。直接回车、输入其他内容或中断都会取消。使用 SSH 时请分配终端。这三项操作都保留原对象存储。

执行 `uninstall`、`purge-retained` 或 `destroy` 前，确认允许丢弃本地业务数据，已在机外保存备份并验证恢复。先运行 `status`，并按[卸载说明](lifecycle.md#卸载和删除数据)检查当前修订的 Hook、卷和凭据。从运行中的实例开始卸载或销毁时，需要原部署的 `probe` 及已恢复的 `copy_$probe`。

```bash
"${ops[@]}" uninstall "${target[@]}" --discard-lab-data "$probe"
```

Compose 仅移除 11 个业务服务的容器和 11 个本地业务卷。保留 MinIO、初始化容器、项目网络、`oceanseek_minio-data` 和 `oceanseek_credentials`，检查原 MinIO 仍健康。Helm 走当前 revision 的卸载 Hook，核查两个数据库 CR、成员和业务 Pod，按卸载前清单核对每个业务 PVC 和 PV，并检查 MinIO 保留资源。保留主机运行时、共享基础设施、机外备份、归档以及脚本目录。不得在共享主机上清理 K3s 数据目录或全局 Docker 数据。需要重新上线时，优先另建独立实例和存储，按已验证的备份恢复，复核数据后切换。


Helm 卸载 Hook 完成后，脚本最多等待 10 分钟让旧 Pod 退出。若卸载已完成但验收中断，确认同一命名空间、原 release 已消失且没有进行中的任务，使用 `"${ops[@]}" finish-uninstall "${target[@]}" --discard-lab-data "$probe"`。该入口只重新验收，不再次发起删除。

即使 Helm 已卸载，独立生命周期的 Observer 卷也可能仍为 `Bound`。脚本会报告“卸载未完成”，逐项列出业务 PVC、PV 和当前状态，以非零状态退出。此时若只需回收业务卷，可直接[清理旧业务卷](#清理旧业务卷)。若 PVC 已消失但 PV 仍在，请检查回收策略及 provisioner 状态，勿强删 PV 或宿主目录。

### 从已验证的逻辑备份恢复测试库

卸载完成后，从机外备份取回原探针 SQL，并与独立保存的 SHA-256 核对。只在刚才完成卸载的原联测机执行，运行时与安装制品必须仍在。

```bash
"${ops[@]}" recover-probe "${target[@]}" "$HOME/recovery.sql" "$digest"
"${ops[@]}" check
```

Compose 使用独立项目 `oceanseek-restored` 及新的网络和命名卷，保留原项目的 MinIO。Helm 使用独立命名空间 `oceanseek-restored`、新的 50 GiB Observer 数据卷和现有 Operator，保留原命名空间的残留以便核查。只恢复指定测试库，账号权限、其他租户、备份链、对象存储和集群身份不在 SQL 文件中。需要完整恢复时应按原版本的一致性备份方案实施。


### 清理旧业务卷

Helm release、业务 CR 和业务 Pod 都已移除后，即可清理原实例的 Observer 和 LogService 本地卷，无需部署替代实例。先核对卸载前记录的命名空间、PVC UID、绑定 PV、回收策略和 MinIO 身份。

```bash
"${ops[@]}" plan-retained "${target[@]}"
"${ops[@]}" purge-retained "${target[@]}"
```

`plan-retained` 只读展示清单。执行 `purge-retained` 时，核对屏幕上的清单并输入一次 `Y` 或 `y`。无需手输摘要。已保存清单摘要的脚本仍可传入 `"$plan_sha"`，摘要不匹配时停止。脚本只按原 UID 删除已核实的业务 PVC，等待对应 PV 被回收。已有替代实例时，另行校验其身份与健康状态。MinIO、桶和对象、凭据、存储身份记录及共享基础设施均保留。

### 完整销毁

**此操作不可撤销。** 仅适用于本包部署的单机 Compose 或 Helm 实验环境、独占的单节点内置 MinIO 和原始的两个桶。确认已停止业务写入、没有其他使用方、已将所需备份保存到独立位置并验证恢复。外部或共享存储、分布式 MinIO、额外的桶或无法核实归属的资源均不适用。

从运行中的原实例开始，或在普通卸载后仍保有原清单和存储时，使用独立命令。已卸载时跳过 SQL 健康检查，沿用原主机、部署用户、安装目录及卸载记录。不要重装或手工补写记录。先按[确定目标](#确定目标)设置 `mode`、`ops` 和 `target`，从原部署记录读取探针名。

```bash
probe=$(sed -n 's/^Test database: //p' "$HOME/oceanseek-lab/sql-result.txt")
"${ops[@]}" destroy "${target[@]}" --delete-object-storage "$probe"
```

核对目标主机、资源身份、两个桶的对象版本数和字节数。输入一次 `Y` 或 `y` 确认。直接回车或输入其他内容取消。

#### Compose

1. 核对原 `oceanseek` 项目、容器 ID、卷名、MinIO 镜像与挂载、专用网络及使用方。已有替代实例或只做过 `detach` 时停止。运行中的原实例须先通过原事务和恢复探针检查。普通卸载后的原实例须有匹配的 `.removed`，只剩两个初始化容器、MinIO、两个存储卷及专用网络。
2. 如业务仍在，停止并移除 11 个业务容器和 11 个业务卷。复核存储身份，重新统计停机落盘后的对象。逐桶清空 `oceanseek-data` 和 `oceanseek-logservice` 的对象及历史版本，验空、删桶并回查。发现额外桶、未完成的分段上传、清单漂移或删除受限时停止。
3. 移除 MinIO 及初始化容器、`oceanseek_minio-data`、`oceanseek_credentials` 和 `oceanseek_oceanseek` 网络。确认原项目无容器、卷或网络残留且写入 `.destroyed`。保留 Docker、镜像、操作记录和机外备份。部分失败时按输出核查剩余资源，禁止全局清理或重建同名资源后继续。

#### Helm

另核对命名空间和 release、业务卷和 MinIO 卷及绑定 PV、存储资源名称。

1. 如 release 仍在，执行已核对的卸载 Hook，确认 release、业务 CR 和业务 Pod 已消失。
2. 清理原业务卷，分别核验 PVC 和 PV。若仍有残留，报告“卸载未完成”并停止。
3. 清空 `oceanseek-data` 和 `oceanseek-logs` 中的所有对象及历史版本。逐桶检查为空后删除桶，并回查桶清单。
4. 删除并核验原 MinIO 工作负载、服务、数据卷和对应 PV、存储凭据、身份记录及专用 ServiceAccount。保留命名空间、共享 Operator、CRD、K3s、机外备份和本地审计记录。

部分步骤失败时，已删除的数据不会恢复。先核对原始清单、实际资源和报错，禁止通过删除命名空间、强删 PV 或手工清除身份记录绕过保护。
