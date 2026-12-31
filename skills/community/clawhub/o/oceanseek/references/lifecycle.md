# 升级、扩容、备份恢复与卸载

通过 single-lab.py 安装的专用实例请先读[单机运维与恢复演练](lab-ops.md)。其他部署不要直接套用联测命令。

## 升级和回退

1. 保存当前版本、原包摘要、全部配置与顺序、镜像引用、集群/存储身份、凭据引用和真实健康状态；私密保存 Helm 历史/values 等可能含密钥的内容。
2. 按 releases.md 获取**目标版本独立材料**，比较数据库、LogService、Operator、CRD、Chart、Dashboard、对象存储和工具的兼容要求。检查必须中转的版本及不可逆的数据格式变更。
3. 证明备份能在独立目标恢复，列明停机/滚动影响和失败后恢复路径。配置备份、`helm history`、保留 PVC 都不能代替数据备份。
4. 在授权测试环境复现同样的升级路径；新装测试不等于已有数据升级测试。确认变更在已授权范围内后实施。
5. 只更改允许的字段。基线 Helm 共享存储 Observer/LogService 镜像引用有不可变限制，即使内容相同，tag 改成 digest 也可能被拒绝；LogService 的实例模板（含 resource/storage）和启动 parameters 同样不可变。先核对生成 CR 差异和对应版本 webhook 的更新契约，避免模板校验通过后实际 upgrade 部分失败；不能删 CR/PVC 绕过，也不能默认替换两个镜像就完成升级。
6. 对兼容的 Compose 升级，保留项目、原卷和凭据；迁移 env 的工具只迁移配置，不迁移数据库/对象数据。按目标版本说明应用，再验证实际版本、参数、身份和业务读写。
7. 对兼容的 Helm 升级，沿用 release/context/namespace，使用完整审阅后的 values；不盲用 `--reuse-values` 带入已删除/改义的旧键，也不只传新的一两个键而丢失原自定义配置。
8. 验证成功后更新实例记录，保留原记录和包。失败时停在可诊断状态，不自动尝试多个版本或降级。

回退先判断数据库数据格式、CRD/controller 与存储兼容性以及凭据/RBAC 历史。`helm rollback` 仅回退受管 Kubernetes 配置，不回滚数据库或对象数据；可能恢复旧密码或已撤销权限。某版本要求清理旧历史时，先受保护备份并按该版专门流程操作，不把 `--history-max 1` 设成通用升级默认值。没有证实可回退时，选择修复前进或经验证的备份恢复方案。

若 upgrade 被 admission webhook 拒绝，核对当前 CR、已应用的其他对象及 release 历史，按部分更新处理。若 rollback 报找不到 Job，区分 revision 管理的普通 Job 与 Hook，检查实际对象、事件和清理策略。确认原配置仍受支持后，可用已知正常的 Chart 和完整 values 做一次前向恢复。手动重建初始化 Job 可能重跑有副作用的动作，须以该版本的恢复说明为准。恢复后核对 CR、Job、SQL 数据和关键参数。

### 跨版本变更的验收条件

同时保存原版和目标版的数据库、日志服务、镜像和部署材料摘要，确认支持的升级方向与中间版本。只有一套可核实的产品版本时，保留原实例，报告缺少的版本材料。不要重打镜像标签模拟升级。

- Compose 分别用两套完整文件渲染到私有目录。比较服务、命令、端口、环境、卷和依赖图，核实原卷兼容性。仅在版本明确支持时按发布说明迁移，核对实际运行的镜像 ID、SQL 版本与数据。失败时，先查数据格式是否允许旧版重新打开，再考虑恢复原文件和镜像。
- Helm 保留当前 release 历史、显式 values 和对象 UID。核实 CRD、Operator、存储身份及 admission 约束，逐项核查服务端预检。升级后核对修订、数据库与 LS 的实际版本、业务回读。若修订失败，记录部分应用的对象。回退后再次核查原数据库、卷及权限。
- 原地升级不兼容时，在独立项目或命名空间搭建新实例和新存储。冻结写入，记录一致性点、备份摘要及差异。恢复并对比结构、行数、关键数据和账号权限，完成新旧端读写验收后才切流。新端接受写入后若需切回，先处理新增数据，不能直接把连接地址改回旧库。

## 扩容和拓扑

- 主机/节点加资源、Observer 增副本、LogService 成员变化、PVC 扩容和对象存储扩容是不同操作，分别确认目标版本支持。
- 先查数据规模、实际瓶颈、节点和存储余量、quorum/故障域、拓扑标签与现有健康状态，再给出容量计划。
- Kubernetes 增加节点不会自动增加数据库副本；调整 Operator 生成的 StatefulSet replicas 也不等于受支持的数据库扩容。使用本版 Chart/CR/管理 API 的公开流程，确认其 reconcile 结果。
- 保留必要 parameters/topology 项，检查 zone 名和节点选择器。扩容需要等待成员就绪、再平衡完成、SQL 和存储链路正常后继续下一步。
- 使用 `OBClusterOperation` 的版本，先在目标 context 执行 `kubectl explain obclusteroperation.spec` 并对操作做服务端 dry-run。公开 Chart 1.0.0（摘要前缀 `4ba29501`）使用小写的 `spec.obcluster` 引用实例。添加或删除 zone 的类型为 `AddZones`、`DeleteZones`，具体操作项分别为 `spec.addZones`、`spec.deleteZones`。跟踪操作 CR 到 Succeeded，核对 `oceanbase.DBA_OB_SERVERS` 的 zone、ACTIVE 状态和原数据。删除前检查目标 zone 的租户 locality、资源池和副本迁移；一次只提交一个拓扑操作。
- PVC 扩容先检查 StorageClass、CSI、文件系统和 Operator 的支持；不缩小已有 PVC，也不把改 values 当成底层容量已经增长。
- 三个 Pod 落在同一宿主机不具备物理故障域隔离；本地 PV 和单机对象存储不能因多副本配置就宣称 HA。
- 版本没有支持路径时交付差异和所需证据，不编造 scaleout 命令。缩容/替换故障成员需单独的数据迁移和 quorum 计划。

## 备份与恢复

先问清或读取业务的 RPO/RTO、保护范围、已有备份系统和恢复目标。使用**该 OceanSeek 版本明确支持**的数据库/日志/对象存储备份恢复流程；不能直接照搬普通 OceanBase 或 MinIO 的命令推断湖库可恢复。

备份清单至少覆盖：数据库与日志的一致性点/恢复链、对象数据和元数据、必要配置/集群身份、凭据的安全保管、备份自身的校验与保留策略。发布包、Docker 镜像 tar、热拷贝卷或单独复制 bucket 都不能直接标为一致性备份。

恢复到隔离目标，避免覆盖源实例和复用在线数据库的 bucket。检查目标版本、容量、存储权限和加密密钥；按受支持步骤恢复，再验证对象/表数量、关键业务数据、事务、权限和重新连接。记录实际恢复点和耗时；未演练的备份只报告“备份已生成，恢复未验证”。

OceanSeek 4.6.3 原生物理恢复面向用户租户。先核对目标池的可分配 CPU、内存及日志空间，日志空间的最小值以当前构建实际校验为准。备份任务完成后，先用 `CDB_OB_BACKUP_SET_FILES` 确认目标备份集的文件状态和 `MIN_RESTORE_SCN`，再用 `CDB_OB_ARCHIVELOG` 核对同一租户、同一归档链的 `CHECKPOINT_SCN`。恢复点须落在备份集和归档共同覆盖的范围内。遇到 9159 时，先查这个范围、备份路径和文件状态。[物理恢复流程](https://docs.oceanbase.com/oceanseek/minimal-physical-backup-restore)

恢复前在受保护的位置保留用于验证的租户登录凭据。提交前记录目标租户及已有作业，提交后从 `CDB_OB_RESTORE_PROGRESS` 或历史视图确认并保存本次系统租户的 `JOB_ID`。SQL 客户端超时后先查服务端进度；同名任务有多个候选时暂停并核对身份，避免重复提交。以 `TENANT_ID=1`、`RESTORE_TENANT_NAME` 和精确的 `JOB_ID` 查询 `CDB_OB_RESTORE_HISTORY`，核对该作业为 `SUCCESS`，记录实际 `RESTORE_SCN` 和 `RESTORE_TENANT_ID`，再用 `DBA_OB_TENANTS` 确认目标租户 `STATUS=NORMAL`。恢复历史可能早于目标租户可登录，遇到 4109 时应同时检查租户状态及角色。以目标租户的新连接读回真实数据，并按用途核对 `TENANT_ROLE`。物理恢复默认得到备用租户，晋升为主租户是另一个操作。[恢复历史视图](https://docs.oceanbase.com/oceanseek/oceanbase-cdb_ob_restore_history-sys-tenant) · [恢复角色说明](https://docs.oceanbase.com/oceanseek/sql-tenant-restore)

误删表时先查原数据库、回收站开关和 `SHOW RECYCLEBIN`，按唯一回收站对象恢复，再用新连接验证目标表数据。数据库也被删除时，先核对其恢复顺序。逻辑备份导入应使用与导出文件兼容的客户端，在独立库试导后比较关键行。记录这两类恢复所覆盖的对象和数据范围。[回收站恢复](https://docs.oceanbase.com/oceanseek/restore-objects-from-recycle-bin)

若当前版本没有可核实的恢复流程，明确能力缺口，继续保存配置和证据但不宣称可恢复。涉及生产不可逆操作前必须解决该缺口或取得用户对明确风险的授权。

## 卸载和删除数据

### 卸载前确认

普通卸载保留对象存储服务、依赖的网络和数据卷，以及桶、桶内对象、访问凭据和存储身份记录。无法确认这些资源都能保留时，立即停止卸载。

用户明确要求连同对象存储和桶内数据一起删除时，按部署方式选择[单机 Compose 或 Helm 完整销毁](lab-ops.md#完整销毁)或[四机 OCP 完整销毁](ocp.md#完整销毁)。只要求删除湖库、卸载或清理业务卷时，保留存储并说明可选的销毁流程。禁止对外部、共享或归属不明的存储使用 `destroy`。

卸载、完整销毁、移除业务容器或清理旧业务卷前，先展示站点或主机、资源名称和 ID、删除范围、数据风险、备份及保留项。核对无误后，在前台终端输入一次 `Y` 或 `y` 并回车。直接回车、输入其他内容或中断都会取消。使用控制台时，由操作人核对最终预览并亲自提交。

OCP 的 AI 集群、专用 LS 和可选的存储销毁分别确认。更换目标或重试时必须重新确认。无人值守仅适用于部署。禁止代答、预填、通过管道输入或绕过确认。命令参数、清单摘要和先前授权均不能替代人工确认。

先明确目标是停止服务、移除管理入口、卸载 release、删除本实例数据还是回收共享基础设施。列出具体资源名、namespace/project、PVC/卷、bucket、凭据、备份与其他实例依赖。

| 意图 | 方法与边界 |
| --- | --- |
| OCP 卸载湖库与关联的 LogService | [先停止并删除 AI 集群，再删除已无关联的专用 LS，按两个资源 ID 验收](ocp.md#卸载湖库与关联的-logservice)。保留共享 LS 和管理站点 |
| Compose 停止且保留 | 同前缀 `stop -t 120`；原配置 `up -d` 恢复 |
| Compose 移除业务容器且保留卷 | 使用[联测运维](lab-ops.md)的 `detach`，保留原网络、MinIO、配置及全部卷 |
| Helm 卸载 release | 查看当前 revision 的 `helm get hooks` 和 `helm get manifest`，在受保护位置检查删除 Job、目标资源、ownerReferences 和卷回收策略。确认实际删除范围后执行 |
| Helm 退役后仅清理业务卷 | 核对原始清单后用 [purge-retained](lab-ops.md#清理旧业务卷)，无需新建实例。保留对象存储 |
| 单机 Compose 或 Helm 完整销毁 | [destroy](lab-ops.md#完整销毁) 额外删除独占的内置 MinIO、两个桶及全部对象。禁止用于共享或外部存储 |
| 四机 OCP 完整销毁 | [验收 AI 和 LS 删除后再销毁专用存储](ocp.md#完整销毁)，保留管理站点和 MetaDB |
| Helm 接回保留资源 | 在支持的版本内，原 release/namespace/Chart/全部 values 重装；不能靠删 namespace 修复 |
| 仅清理允许丢弃的本地业务卷 | 具体清单、影响、备份状态和不可恢复性获得授权后，按本版清理流程逐项删除 |

已出现过相同 Chart 版本号、不同包摘要的情况。有的包保留两个数据库 CR；有的 pre-delete Job 会先删除本 release 的 OBCluster，再删除 OBLogServiceCluster，从属 Pod 和部分 PVC 可随之清理。即使 Helm 输出 kept、MinIO 和凭据仍在，也必须用 Kubernetes API 核对 CR/PVC 的实际状态。要求保留数据时，如果 Hook 会删除 CR 或行为未知，应停在卸载前，按该版受支持的保留或备份恢复流程处理。不要依靠同名重装或跳过 Hook 来保护数据。

若同名重装后 LogService 报 `cluster is not empty in object storage`，先查原 CR 与现 CR 的 UID、各成员 PVC 的 UID/ownerReferences，以及对象存储引用。卸载命令刚返回时仍可见的卷，随后可能被控制器回收。已有版本会创建新的 LogService 卷，同时保留旧 Observer 卷、MinIO 和凭据；此时新集群初始化会拒绝使用非空对象存储。保留旧桶、卷、凭据和备份。要恢复业务数据，使用该版支持的恢复流程；若采用逻辑备份，在独立的新实例上导入并核对数据。不清桶重试，也不手工改卷的归属。

公开 1.0.0 核对包（摘要前缀 `4ba29501`）还会保留存储身份记录。即使 Helm 已找不到同名 release，也会拒绝用同名 release 加新桶重装，报 `storage identity is immutable`。此时保留原资源，另建 release 和独立存储，再从已经过回读验证的备份恢复。需要延续旧账号时，通过安全通道准备该版支持的凭据引用，恢复后用原账号登录并验证业务数据；保留 Secret 本身不足以验证恢复。

不要把 `docker compose down -v`、volume prune、`kubectl delete namespace`、删除 CRD、清空 bucket 放进默认停止/重试操作。外部 bucket 不随 Helm 卸载自动清理；不能因它使用了同一名字就认定属于本次安装。

完成后只读验证实例资源与存储的实际剩余情况，报告仍保留及仍在运行的资源。共享 Operator/cert-manager 和其他实例不在单实例清理范围内。
