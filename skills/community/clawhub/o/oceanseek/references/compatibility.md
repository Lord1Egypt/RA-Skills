# 兼容性与证据边界

本 skill 的操作结构按生命周期组织；具体字段根据目标版本重新核对。单机脚本使用固定版本清单，在线下载并校验公开 Chart。业务镜像和 RPM 启动部署时下载。

## OCP 新装验证

### 四台专用测试机上的 OBD 接管

2026-12-17 的[四机联测](ocp-lab.md)将 OBD 接管纳入验收。管理机系统默认 Java 8，第一次安装时 OBD 通过 SSH 查不到所需的 Java 17。将 `openjdk-jre-17.0.16_8` 加入[清单](../scripts/ocp_lab/manifest)和 OBD 本地镜像库后，从空目录重新安装通过。OCP 使用独立 JRE，系统默认 Java 版本未变。

OBD 4.7.0-3 在发起接管前，按预检的 Region 和 IDC 纳管管理机及三台工作机，使用带 sudo 的命名凭据。四台主机准备共 36 个子任务，MetaDB 接管 24 个子任务，全部首次执行成功。两个管理租户状态为 NORMAL，管理库节点 ACTIVE。临时插件副本恢复后的 SHA-256 与系统原件一致。

本轮修复后的单命令运行约 20 分钟，标准输入关闭，退出码为 0，末行为 `PASS unattended`。四个主机准备任务加上接管、创建 LogService、创建 OceanSeek 各一次，共 7 个任务。子任务数为 36 + 24 + 25 + 49 = 134，均为 `EXECUTE / SUCCESSFUL`。请求记录中只有一次批量纳管、一次接管、一次 LogService 创建和一次数据库创建，没有任务修改请求。三个可用区和三个 LogService 节点均为 Active，两个 SQL 入口提交、回滚和跨节点回读通过。实际任务 ID 随环境变化。

本次专用环境的 OBD 启动检查提示 `vm.max_map_count` 低于推荐值，管理库日志和数据使用同一块盘。这两项为告警，未操作任务跳过。生产环境请独立评估资源和磁盘布局。

### 已有 OCP 的历史验收

2026-12-16 在隔离的 Alibaba Cloud Linux 3 x86_64 测试环境验证了 [OCP 部署流程](ocp.md)。使用 OCP CE 和 Agent `4.6.0-20261204123521`、LogService `1.3.3-152026112014`、OceanSeek 主包与 libs、utils `4.6.3.0-482026112114`。EL7 RPM 的 SHA-256 见 [配置样例](../assets/ocp.json)。测试使用专用 MinIO、两个独立桶、三个 LogService Zone、前两个 Zone 各一个 Observer。样例使用本次测试的内存、磁盘与超时设置，生产环境需按实际负载评估。

0.1.20 在禁止挂载的专用测试站点上验证了 [无人值守新装](ocp.md#无人值守新装)。首次用本地配置文件调整版本门槛时，实际生效值仍为 4.0.0.0。两个挂载子任务失败后已回滚并清理。随后通过 OCP 站点参数 API 修改门槛，确认生效值为 4.6.4.0。该选项影响整站，使用前须确认是专用测试站点。

重新纳管三台主机、创建 LogService 和创建 OceanSeek 共 5 个任务、101 个子任务全部首次执行成功。没有生成挂载准备任务，Disable CGroup 成功。参数接口和两个 SQL 入口均确认 enable_cgroup 为 False。OCP 摘要栏的 enableCgroup 可能与实际值不同。两个 SQL 入口均报告两个 ACTIVE 节点，提交、回滚、双向写入和跨节点回读通过。当时使用独立脚本负责站点准备、主机纳管和 SQL 测试，技能的 deploy 命令负责从已纳管主机到两个集群的创建和资源核验。当时 OBD 接管站点自身 MetaDB 的独立任务失败，未纳入这 5 个任务。此问题的修复与复验见上方四机联测。

另一次共享虚拟机测试中，LogService 创建成功，数据库初始化时分别在系统表创建与 Schema 刷新阶段遇到 -6211。该环境未通过数据库验收。其他 OCP 构建、生产存储、启用 cgroup 的部署和故障切换未在本轮验证。

## 内容核对基线

2026-11-17 编写时核对了 OceanSeek 快速上手、Compose/Helm 实践与 r32 详细参考，以及对应的实际发布包内容。使用说明随 Skill 一并提供。

| 项目 | 仅用于辨认历史基线 |
| --- | --- |
| 发布标识 | `20261116-selinux-matrix-dev-r32` |
| Chart | `oceanbase-lakehouse`，`0.6.0-dev.20261116.4` |
| OceanSeek RPM | `4.6.3.1-282026111420.al8` |
| Compose 模型 | 单 Observer、三个 LogService、内置对象存储/监控、直连 SQL，无 ODP |
| Helm 模型 | 默认单 Observer、三个 LogService、ODP、Dashboard，可定制或复用部分组件 |
| 已核对输入 | 发布包 Compose、Chart values/templates、发布清单、对应操作资料 |

这些不是新安装默认版本，也不是 skill 自身完成了该产品版本的全量验收声明。新版本需要重新核对下表；未声明的兼容性不能从工具名称相同推导。

### 公开 Chart 1.0.3

本次单机基线为 Chart 1.0.3，appVersion 为 `4.6.3.1-22026121814`，SHA-256 为 `029dfe2eada1c16cc50f0a93513d160cf7732cf88726a96a27256e9b5132647e`。LogService 更新为 1.3.4，OBProxy 为 4.4.1.0-1，Operator 和 helper 镜像为 2.4.1。旧版示例只作为历史参考。单机脚本关闭 Dashboard，使用 local-path 与 ClusterIP。应用新版前须复核渲染结果和目标环境。

### 公开 Chart 1.0.0 的后续核对

2026-11-29 核对的公开包名为 `oceanseek`，Chart `1.0.0`、appVersion `4.6.3.0-482026112114`，包 SHA-256 为 `4ba295011ee636d1d3bac3805ba57dfb1b6d3d937071d920634d06e02ef90c29`。下面描述该包实际 values/templates；同名同版本重新发布的包仍须按摘要复核，不把这组值当未来默认值。

| 方面 | 该公开包的契约 |
| --- | --- |
| SQL 入口 | `<release>-sql` 默认 NodePort，Service port 为 2883；ODP 开启时 targetPort 为 2883，关闭时切到 Observer 2881，Service port 不自动变成 2881 |
| ODP | 默认两个副本，每个 1 CPU/2 GiB；不能沿用单副本的资源预算 |
| Operator | 依赖 `operator` 子 Chart；复用兼容的已有控制器使用 `--skip-crds --set operator.enabled=false`，也兼容旧 `skip-operator=true` |
| Observer 监控 | `monitor.enabled/image/resource` 控制 OBCluster 的 OBAgent；与 Dashboard 的 Prometheus 配置分开 |
| 就绪工具 | `native.readiness.image` 搭配 `native.readiness.executable=/oceanseek-readiness`；替换镜像必须保留该接口 |
| Dashboard | Service 为 `oceanbase-dashboard-<release>`；`dashboard.requirePasswordResetOnFirstLogin` 默认 false，不应把强制首次改密当作必经验收步骤 |
| 卸载 | 包含删除数据库 CR 和 LogService CR 的 pre-delete Job；`keep` 注解不能单独证明卸载后数据库继续运行 |

这些是制品内容核对结果，不代表新增了真实环境验收。Compose 编排必须独立核对：不同来源可能使用专用 bootstrap 镜像或通用 SQL 客户端，不能从 Chart 版本推出 Compose 文件、变量名和完整依赖。

| 契约 | 需要从目标版本验证 |
| --- | --- |
| 安装要求 | OS/架构、运行时/Kubernetes/Helm 版本、资源预算 |
| 配置输入 | Compose 变量/文件依赖、Chart schema/values、参数类型、数组合并、初始化后是否还读取 |
| 组件 | 服务/资源名、Secret 键、入口/探针、UID/GID/挂载、镜像来源及平台 |
| 控制器 | CRD 版本、webhook、reconcile、失败恢复、不可变字段、滚动和扩容支持 |
| 存储 | endpoint 解析、bucket DNS、凭据传播、PVC 规则、备份恢复和格式升级 |
| 生命周期 | stop/uninstall 的真实效果、retention、旧历史回滚的凭据/RBAC 风险 |

## ARM64 实机验收

2026-12-10 在原生 aarch64 节点上，使用 OceanSeek `4.6.3.0-482026112114` 和 LogService `1.3.3-152026112014` 完成两条路径。结果适用于以下制品和覆盖条件。

- Compose 使用公开单文件包（SHA-256 `4ae971418581c8765bdef5370f1e01d233b17e81f7b6de53a66371eae14d2a5c`）。按 [ARM64 新装](compose.md#准备和安装) 覆盖平台与客户端镜像，14 个服务的容器均核对为 ARM64。认证 SQL 的提交、回滚、新连接回读、MinIO 对象读写和监控就绪通过，整栈停启后仍可回读。
- Helm 使用上述公开 Chart 1.0.0，节点为单节点 K3s `v1.35.10+k3s1`。全部应用镜像按目标平台核对，原默认 Dashboard 工具镜像的摘要返回 404。通过 `dashboard.utilityImage` 使用已校验的 ARM64 BusyBox 后，SQL 事务、Dashboard 登录、MinIO 读写及 Operator 重建 Observer 后的数据回读通过。24 个运行过的容器核对为 ARM64。

跨产品版本升级继续待测。

## 已知历史注意点

- 文档之间的资源建议、镜像名称和监控 overlay 文件名曾有差异。按选定**发布包**实际配置解析，结合对应版本兼容说明；缺乏一致证据时标明冲突，不用旧文章覆盖包内事实。
- 发布 Chart 的说明中可能残留旧版 MinIO 探针描述。核对实际模板/镜像接口与版本验收说明，不自动要求一个已被替换的定制 endpoint。
- 基线 LogService 的有界停止并不等于原生优雅退出修复；停止宽限期至少满足版本要求，不能缩短到 10 秒当常规解决办法。
- 基线 Helm 共享存储镜像字段受不可变检查约束，Chart 升级不保证数据库二进制升级；LogService 的实例模板（image/resource/storage）和启动 parameters 也不能在既有 CR 上更新。
- r32 卸载后数据库 CR 可保持运行。后续 OceanSeek 1.0.0 的部分发布包引入了删除数据库 CR 和 LogService CR 的 pre-delete Job。按实际包摘要和已安装 revision 的 Hook 判断卸载行为。
- 配额与数据库内部 cpu_count/memory_limit 不是同一概念；Operator 的派生值不能当成额外分配的 CPU。
- IPv6、物理机 HA、云服务商 OSS/S3、长期压力、断电/分区和旧存储原地迁移需要针对目标环境另行验证。

## 公共工具资料

使用时读取适用版本的官方文档；以下链接是工具语义参考，不是 OceanSeek 制品入口。

- [Compose 文件与多文件合并](https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/)
- [Compose CLI](https://docs.docker.com/reference/cli/docker/compose/)
- [Helm 文档](https://helm.sh/docs/)
- [Kubernetes 存储卷](https://kubernetes.io/docs/concepts/storage/persistent-volumes/)
- [Kubernetes Secret](https://kubernetes.io/docs/concepts/configuration/secret/)
