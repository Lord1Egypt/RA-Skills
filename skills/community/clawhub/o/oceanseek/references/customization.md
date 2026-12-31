# 参数与组件定制

## 先判断修改属于哪一层

| 层 | 示例 | 生效判据 |
| --- | --- | --- |
| 主机/编排 | CPU、容器内存、PVC、端口、节点调度 | 渲染结果 + 实际 Pod/容器/卷配置 |
| 数据库内部 | memory_limit、system_memory、datafile_*、日志级别 | 对应版本系统参数查询 + 作用域/重启要求 |
| 初始化输入 | 集群 ID、根密码、bucket URL | 初始化逻辑是否只运行一次、现有身份是否保留 |
| 组件契约 | 镜像、入口、探针、挂载、凭据 | 匹配版本协议 + 独立环境验证 |

先查原值及来源，展示差异、风险和回退。不能因为 `.env`/values 接受一个键就认定运行时会生效。对已有实例，保持项目/release、集群 ID、bucket、卷和凭据身份；更换这些是迁移，不是普通调参。

新建本版单机体验实例先按[内存预算](compose.md#整套服务的内存预算)分配，最终覆盖文件同时设置容器上限和引擎参数。不要叠加相互冲突的内存设置。

## Compose 常用键（历史基线，先核对本次 YAML）

| 目的 | 键 | 注意 |
| --- | --- | --- |
| SQL/管理端口 | `OBSERVER_SQL_HOST_PORT`、`OBSHELL_HOST_PORT` | 检查新端口及客户端入口 |
| 监听地址 | `OBSERVER_SQL_BIND_ADDRESS`、`OBSHELL_BIND_ADDRESS` | loopback 只允许主机本地/隧道访问 |
| Observer 配额 | `OBSERVER_CPUS`、`OBSERVER_CONTAINER_MEMORY` | CPU 配额不是内部 cpu_count |
| Observer 内部值 | `OBSERVER_CPU_COUNT`、`OBSERVER_MEMORY_LIMIT`、`OBSERVER_DATAFILE_SIZE/MAXSIZE/NEXT` | 上表斜杠表示三个完整 DATAFILE 键；初始化后未必重设数据库参数 |
| LogService | `LOGSERVICE_CPUS`、`LOGSERVICE_CONTAINER_MEMORY`、`LOGSERVICE_MEMORY_LIMIT`、`LOGSERVICE_LOG_DISK_SIZE` | 配额按每个进程，三份都要计入 |
| 网段 | `COMPOSE_SUBNET`、`MINIO_IP`、`LOGSERVICE_IP_1/2/3`、`OBSERVER_IP` | 同时变更所有固定 IP；已有实例不随意改身份 |
| 镜像 | `OBSERVER_IMAGE`、`LOGSERVICE_IMAGE`、`BOOTSTRAP_IMAGE`、`MINIO_IMAGE`、`MINIO_MC_IMAGE`、`OBAGENT_IMAGE`、`PROMETHEUS_IMAGE`、`ALERTMANAGER_IMAGE` | 每个键须被本版引用；逐组件锁定 digest |

可从 [compose-custom.env](../assets/compose-custom.env) 选择需要的项。对已有 env 原地保留其他键，同名项只保留一个。shell 环境可能覆盖 env 文件；完整渲染结果才是最终输入。

备份原配置，比较同一命令前缀的最终渲染，列出受影响的服务、依赖、卷和网络。普通单服务调整仅更新目标服务。修改共享的 `LOGSERVICE_CPUS` 或容器内存会影响三个成员，项目级 `up -d` 会将三个成员都纳入重建范围。

如果任务是保持或确认当前配额，先比较请求值、最终渲染配置和运行值。三者一致且成员健康时，直接记录验证结果。即使配额相同，重新执行 `up -d --no-deps` 仍可能重建容器。仅当目标确有变化，或已有漂移且任务授权纠正时，才进入下面的更新流程。

以下为只读的单成员 CPU 核对。对当前包中的每个成员分别设置 `MEMBER_SERVICE`，将 `REQUESTED_CPUS` 赋为本次期望的核数。Docker CLI 与 Compose 应使用同一 daemon 和执行身份。多副本服务应逐个核对容器。

```bash
(
  set -euo pipefail
  id=$("${COMPOSE[@]}" ps -q "$MEMBER_SERVICE")
  test -n "$id"
  actual=$(docker inspect --format '{{.HostConfig.NanoCpus}}' "$id")
  "${COMPOSE[@]}" config --format json | python3 -c '
import json, sys
from decimal import Decimal
service, requested, actual = sys.argv[1:]
cpu = json.load(sys.stdin)["services"][service]["cpus"]
if Decimal(str(cpu)) != Decimal(requested) or Decimal(actual) != Decimal(requested) * 10**9:
    sys.exit("CPU 配置或运行值与请求不一致；核对差异后再决定是否变更")
' "$MEMBER_SERVICE" "$REQUESTED_CPUS" "$actual"
)
```

在线更新前确认对应版本支持该变更、所有成员均为 Active、SQL 正常，且依赖服务和存储无需重建。保存各成员 ID、卷及原配置。每次只对一个实际服务执行 `"${COMPOSE[@]}" up -d --no-deps "$MEMBER_SERVICE"`。检查该成员复用原卷、实际配额符合预期、其余两个容器未重建；用该版本的控制接口确认原三个成员均为 Active，再通过原 SQL 入口验证业务读写。全部通过才处理下一成员。某一步失败即暂停，保留其余健康成员，按当前成员的原配置和恢复流程处理。版本或依赖不支持逐成员更新时，列明整套停机影响，取得对应停机授权后再执行整体变更。

对已有数据库，先使用该版本支持的查询（例如 `SHOW PARAMETERS LIKE 'memory_limit';`）确认当前值、类型与作用域，再依据版本文档确定动态变更或重启流程。不能自动将所有 env 变量翻译成 `ALTER SYSTEM`；隐藏参数尤其需要版本依据。配置源和运行值不一致时要记录并解决，避免下次恢复重新覆盖。

## Helm 资源与参数

已核对的键包括 `observer.resource`、`observer.dataSize/logSize`、`logService.resource`、`logService.storeSize/logSize`、`observer.parameters`、`logService.parameters`、`scheduling`、各组件调度项。配额和卷大小是**每进程**，不是整个集群总和。

上述键可用于表达新装配置，不表示已有 CR 都允许修改。已核对基线的 LogService webhook 禁止更新整个实例模板（image/resource/storage）和启动 parameters；例如已有 LogService 加内存或改 log_level，lint/template 可能通过，实际 upgrade 仍会被拒绝。变更前先比较生成 CR 的差异并查该版本控制器更新契约，不能先升级再试错；不受支持的修改应使用明确的迁移/替换流程，不能删除 CR/PVC 绕过。未来版本以实际 schema/webhook 为准。

见 [values-resources.yaml](../assets/values-resources.yaml) 的新装示例。公开 1.0.0 核对包的 webhook 要求 Observer 数据卷大于内存的三倍。`observer.resource.memory: 16Gi` 配默认的 `40Gi` 会在实际安装被拒绝，示例配套使用 `50Gi`。调整内存时一起核对 `observer.dataSize`、部署盘余量和当前版本的准入要求。内存内部值要低于容器限制并留出开销。Operator 可能派生 cpu_count/memory_limit，不能从 SQL 的 cpu_count 推断分配的 CPU 数。

Helm values 的数组通常整体替换。定制 parameters/topology 时，先读取原列表，保留目标版本必要项，再按名字修改/追加。不要只写一个新参数而无意删除其他默认参数。schema 存在时校验 schema，同时核对模板与生成 CR 实际包含修改。

未知参数：查本版 values/schema、CRD OpenAPI 与数据库参数说明。用户要求不能表达时，说明缺少的支持点并给出开发/迁移方案，不造一个 `extraConfig`/`customComponents` 键。

## 组件选择矩阵

| 组件/需求 | 基线方式 | 操作边界 |
| --- | --- | --- |
| ODP/OBProxy | Helm `obproxy.enabled`、`obproxy.replicas`、`obproxy.memoryLimit`、`obproxy.resources` | 公开 1.0.0 核对包默认两个副本；关闭后 SQL Service 的 targetPort 变为 2881，Service port 仍由 `sqlService.port` 决定 |
| Dashboard | `dashboard.enabled` | 关闭不会自动把新集群注册到已有 Dashboard，要单独验证账号、RBAC、发现和监控 |
| 外部 S3 兼容存储 | `objectStorage.*` + `minio.enabled=false` | 只用于新实例或已证明支持的迁移；不能直接换已有库 bucket/endpoint |
| 内置 MinIO | `minio.mode`、分布式拓扑、PVC/调度/资源 | 单机到分布式是存储迁移，不能只切开关 |
| 共享 Operator | 公开 1.0.0 核对包 `operator.enabled=false` 配合 `--skip-crds`；旧 `skip-operator=true` 仍兼容 | 先验证 API/webhook/兼容性，不能自动接管共享部署；关闭 prerequisites 不等于关闭 Operator |
| Observer 指标代理 | 公开 1.0.0 核对包 `monitor.enabled`、`monitor.image`、`monitor.resource` | 控制 OBCluster 的 OBAgent，默认启用；不是 Dashboard Prometheus 的开关 |
| 监控存储与展示 | Compose 配置/overlay；Helm Dashboard 子 chart 参数 | 依据版本确认是否同 Pod、认证、保留数据和采集目标；关闭 Dashboard 不自动关闭 Observer OBAgent |
| 自定义镜像 | 各组件真实 image 字段/环境键 | 保留入口程序、架构、工具、探针、权限、挂载和协议；不能只验证镜像能拉取 |
| 新增 sidecar/第三方组件 | 本版已提供的扩展接口，或独立 Compose overlay/Helm release | 不支持的扩展不能伪装为内置组件；避免覆盖 Operator 生成的工作负载而被 reconcile 撤销 |

公开 1.0.0 核对包的就绪/发现工具使用 `native.readiness.image` 与 `native.readiness.executable=/oceanseek-readiness`，引导工具另有 `prerequisites.image`。主镜像替换并不会同步替换这些工具；Dashboard 的 `utilityImage`、`inspection.obdiag.image`、`inspection.oceanbaseHelper.image` 也各有用途。逐项核对最终模板和依赖，不用统一替换仓库前缀来推断兼容性。具体镜像版本按本次发布材料解析；多架构锁定见 [制品解析](releases.md#标签与多架构镜像)。

Dashboard 卡在 `Init:ImagePullBackOff` 时，从事件定位实际失败的 init 镜像。公开 1.0.0 核对包曾出现 `dashboard.utilityImage` 固定摘要从 Quay 返回 `manifest unknown`。若无法从可信缓存取得原摘要，使用本版支持的 `dashboard.utilityImage` 覆盖为目标平台可访问的、已锁定摘要的兼容镜像。对照模板确认初始化及清理任务需要的命令和权限，在目标集群验证卷初始化、Dashboard 就绪和清理任务。把替换镜像写入覆盖文件和部署记录，后续重试沿用。

## 外部对象存储

从 [values-external-storage.yaml](../assets/values-external-storage.yaml) 复制后填写真实值；它有意使用 `.invalid` 域名，未填写前不能部署。

1. 为新实例提供独立 bucket 或明确隔离方案，核对 endpoint/region、TLS/CA 和 bucket 命名；不能指向别的数据库正在使用的 bucket。
2. 为日志和数据分别配置最小权限凭据；基线 Secret 键是 `access_id`、`access_key`，支持 `logExistingSecret`/`dataExistingSecret`，共用凭据时才用 `existingSecret`。由用户现有密钥管理流程创建在实例命名空间，值不进 values/命令历史。
3. `minio.enabled` 控制是否部署 MinIO，`objectStorage.endpoint` 控制使用哪个存储；非空 endpoint 优先，不能只关闭 MinIO 却漏配外部 endpoint。确认渲染和初始化实际目标。
4. 默认 `createBuckets=false` 只检查已有桶；只有用户授权创建桶才改 true。不要更改外部存储的既有用户、策略或数据来让安装通过。
5. 基线 LogService 对普通 DNS endpoint 需要 virtual-host bucket DNS；检查 `bucket.endpoint` 的 DNS、TLS 证书和路由，根域名能通并不够。Kubernetes 同集群 HTTP Service 可能有专门解析路径，不把 HTTPS 域名替换成 IP 绕过证书。
6. 在专用测试桶/前缀做用户允许的读写删除验证，然后验证真实 SQL 链路；“S3 兼容”标签不是与每个 OSS/S3 云服务实测兼容的证明。403 要区分 bucket、策略、凭据和 DNS，不用管理员凭据兜底。

公开 Chart 1.0.0（摘要前缀 `4ba29501`）的 schema 拒绝带方括号的 IPv6 字面地址，例如 `https://[2001:db8::1]:9443`。IPv6 环境可先用带 AAAA 记录的 DNS 名执行 Helm lint，再从实际工作负载网络验证域名、bucket 子域名、证书链及认证读写。客户端通过 IPv6 访问外部存储，仅覆盖该客户端到存储的链路。数据库端另用 SQL 事务及专用桶中新产生的对象验证。后续 Chart 以其自带 schema 为准。

## 自定义组件交付

记录组件用途、必要性、确切镜像摘要、来源/许可证、接口、端口、凭据引用、资源与数据卷、启动顺序、健康探针、日志指标、升级和撤销方法。以现有启动脚本/模板为契约，核对 UID/GID、shell/工具、挂载和读写目录。

Compose 使用显式 `-f` overlay 并审查列表合并，端口可能累加而不是替换；Helm 只使用真实支持的字段，必要时另建独立 release。不要向 Operator 生成的 StatefulSet/Pod 打未被 CR 管理的临时补丁来实现持久定制。

先在授权独立环境验证：镜像启动 → 探针 → 组件间认证/协议 → SQL 或对应业务链路 → 重建后的数据/凭据 → 撤销变更。仅配置渲染通过时，明确还未证明组件运行兼容。
