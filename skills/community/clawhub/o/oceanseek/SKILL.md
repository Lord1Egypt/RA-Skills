---
name: oceanseek
description: 安装、配置和运维 OceanSeek 湖库，支持在专用测试机安装 OCP 并由 OBD 接管 MetaDB，支持通过 OceanBase 云平台（OCP）创建、启停、卸载 OceanSeek AI 集群，管理关联的 LogService、跟踪任务与验证读写，也支持 Docker Compose 与 Helm/Kubernetes 的部署、排障、定制、升级、数据保护和专用 MinIO 完整销毁。用户提及 OceanSeek 部署或运维时使用；不用于独立 seekdb SDK 开发或把普通 OceanBase 集群直接转换为湖库。
metadata:
  version: "0.1.1"
---

# OceanSeek 运维

通过专用测试站点、已有 OCP、目标机器上的 Docker Compose 或 Helm/kubectl 完成工作。默认通过[公开下载源](references/releases.md#公开下载)获取固定版本的文件和镜像。使用完整 Skill 目录即可执行，不要求代码托管平台账号、镜像登录、专用网络或特定客户端插件。用用户的语言沟通。

## Helm 版本选择

用户询问最新 Helm、要求使用最新版，或在线新装 Helm 且未指定版本时，先按[版本检查](references/helm.md#启动前检查版本)查询官方稳定版并说明与单机固定版的差异。已有 Kubernetes 的新装可下载并核验最新 Chart 后使用其配套镜像。专用机无人值守脚本使用随 Skill 验证的固定组合，不用新包套用旧锁。已有实例始终按部署记录操作，查询新版本不会授权升级或重装。离线或指定版本时尊重用户选择。ClawHub 版不含 Chart，单机 Helm 脚本需要联网下载并校验。

## Compose 新装的内存预算

仅适用于新建的单机 Docker Compose 实例。先按[前置检查](references/preflight.md)核实目标机可分配给整套服务的内存。仅说明整机容量不算指定部署预算。能实测时直接选档，无需先问用户。

1. 用户明确要求“部署一个 16G 的”等具体规格时，优先按指定的整数 GiB 部署。低于 6 GiB 或超出可分配量时，说明最低要求、可用量和差额，停止部署，不擅自换档。
2. 未指定时，可分配量达到 23 GiB 就用 **23 GiB 标准模式**。达到 6 GiB 且不足 23 GiB 就用 **6 GiB 短时 SQL 验证模式**。不足 6 GiB 时报告缺口并停止。交互与无人值守采用同一规则。
3. 已有 Docker 按[本机新装](references/compose.md#整套服务的内存预算)生成并验证分组件覆盖文件。空白专用机按[自动部署](references/single-lab.md)执行，仅在用户指定时传入 `--memory`。保留三份 LogService、MinIO 和监控。已有实例沿用原配置。用户明确要求给本版专用测试实例调大内存时，按[保留原卷升至标准模式](references/compose.md#保留原卷升至标准模式)核对停机授权和引擎参数，不重跑新装。Helm、Kubernetes 和 OCP 沿用各自要求。

## 卸载前确认

普通卸载保留对象存储服务、依赖的网络和数据卷，以及桶、桶内对象、访问凭据和存储身份记录。无法确认这些资源都能保留时，立即停止卸载。

用户明确要求连同对象存储和桶内数据一起删除时，按部署方式选择[单机 Compose 或 Helm 完整销毁](references/lab-ops.md#完整销毁)或[四机 OCP 完整销毁](references/ocp.md#完整销毁)。只要求删除湖库、卸载或清理业务卷时，保留存储并说明可选的销毁流程。禁止对外部、共享或归属不明的存储使用 `destroy`。

卸载、完整销毁、移除业务容器或清理旧业务卷前，先展示站点或主机、资源名称和 ID、删除范围、数据风险、备份及保留项。核对无误后，在前台终端输入一次 `Y` 或 `y` 并回车。直接回车、输入其他内容或中断都会取消。使用控制台时，由操作人核对最终预览并亲自提交。

OCP 的 AI 集群、专用 LS 和可选的存储销毁分别确认。更换目标或重试时必须重新确认。无人值守仅适用于部署。禁止代答、预填、通过管道输入或绕过确认。命令参数、清单摘要和先前授权均不能替代人工确认。

## 开始工作

1. 先识别任务是新装、已有实例运维还是升级。已有实例从实际配置和资源发现信息，不凭默认值覆盖。确认 OCP 站点、管理账号与目标主机，或 Compose 主机，或 kubeconfig context、namespace、release；检查当前终端是不是用户指定的目标。
2. 读取已有部署记录与配置，收集部署方式、实际版本、发布材料、存储和凭据引用。缺少信息时先完成不依赖它的只读检查，只询问仍影响决策的项目；不要要求用户重新提供可从环境发现的信息。
3. 新安装和升级按 [发布源与版本锁定](references/releases.md) 获取材料。**地址是配置，版本是选择，内容摘要是身份**。本 skill 不维护一个写死的“最新下载地址”，也不把历史版本当成当前版本。
4. 环境检查使用 [前置检查](references/preflight.md)，给出通过项、阻塞项和修复建议。未满足资源或网络条件时，不通过缩减 LogService 数量、关闭安全机制或删除已有资源强行继续。
5. 选择下面的操作路径。修改前展示相关配置差异、影响范围和恢复方法；任务中已授权的普通安装和调整可以继续执行，数据删除、不可逆迁移或超出范围的停机需要具体授权。卸载时逐项确认。

| 用户任务 | 按需读取 |
| --- | --- |
| 获取安装包、换下载地址、离线交付、选择或固定版本 | [releases.md](references/releases.md) |
| 检查主机/Kubernetes、容量、端口、权限 | [preflight.md](references/preflight.md) |
| 单台全新专用测试机自动部署 Compose 或 Helm，自动准备镜像及 Chart 并验收 | [single-lab.md](references/single-lab.md) |
| 四台空白测试机一键安装 OCP、OBD 接管 MetaDB、自动部署并验收 | [ocp-lab.md](references/ocp-lab.md) |
| 通过 OCP 新装、准备软件包与主机、创建 LogService / AI 集群、检查任务 | [ocp.md](references/ocp.md) |
| 通过 OCP 启停 AI 集群、保留 LS、检查任务和恢复读写 | [OCP 启停](references/ocp.md#启停已有-ai-集群) |
| 通过 OCP 停止并删除湖库、删除专用 LogService（LS）、验证两者已移除 | [OCP 卸载](references/ocp.md#卸载湖库与关联的-logservice) |
| Compose 安装、启停、连接 | [compose.md](references/compose.md) |
| Helm 安装、共享 Operator、连接与保留资源 | [helm.md](references/helm.md) |
| 自定义端口、内存、运行参数、镜像、S3、ODP 或监控 | [customization.md](references/customization.md) |
| 健康检查、故障处理、日志、凭据轮换 | [operations.md](references/operations.md) |
| 单机联测安装后的巡检、启停、参数和口令演练、扩缩容、物理与逻辑恢复、卸载 | [单机运维](references/lab-ops.md) |
| 升级、回退、扩容、备份恢复、卸载 | [lifecycle.md](references/lifecycle.md) |
| 判断旧版经验能否用于新版本 | [compatibility.md](references/compatibility.md) |

用户明确授权在四台全新专用测试机上从零部署时，用 [四机联测](references/ocp-lab.md) 的单命令入口。它会修改整站参数、安装 Agent 并写测试数据。已有 OCP 沿用该站点与任务中心，按 [无人值守流程](references/ocp.md#无人值守新装) 使用 `deploy`。受限容器先做 cgroup 预检，不跳过失败步骤。OCP 管理的集群不直接套用 Compose / Helm 的配置、重启、升级或删除命令。四机联测仅接管脚本新建的 MetaDB。接管既有集群需单独评估。

## 每次操作都要保持的事实

- OceanSeek 的 Observer、LogService 和对象存储组成数据链路；ODP/OBProxy 是 SQL 代理，Dashboard 是管理入口，二者不是数据库本身。Compose 和 Helm 的组件及入口不同，先查看实际部署包。
- OCP 按站点、主机 ID、存储配置、LogService ID、集群 ID 和任务 ID 区分资源。Compose 的目录、项目名、全部 `-f` 的顺序和 `--env-file` 是操作身份；Helm 的 context、namespace、release、全部 values 及顺序是操作身份。后续命令始终沿用。
- 密码、access key、kubeconfig 和可能包含它们的渲染结果只保存在受保护位置。报告里使用 Secret 名/凭据引用，不打印明文，不要求用户把密钥发到对话里。
- OCP 创建任务成功、资源运行、容器运行、Job 成功、Helm deployed、SQL 可认证、业务可读写分别验证；历史成功日志不能证明当前健康。已有业务默认先只读，新写入验证使用独立测试库并遵守用户的测试环境约束。
- K3s/Kubernetes 用 SQLite/Kine 保存控制面对象；数据库的 SQLite 不是 OceanSeek 业务数据库。宿主时钟或调度冻结会表现为 SQLite 慢查询、API TLS 超时、内置 CRD 更新失败和 containerd 启动超时，不要先把它误判为 Chart 或 CRD 错误。
- `restart` 不等于应用配置；Helm 卸载前读取已安装 revision 的删除 Hook；部分版本会删除数据库和 LogService CR 及其从属资源；镜像归档、PVC 保留和对象存储存在都不等于可恢复备份。
- 所有具体键名、资源名、命令扩展和可变字段以**选定版本的包、schema、说明及实际控制器**为准。未知键不能靠猜；Helm 接受 values 不代表模板使用了它。

## 交付结果

执行后更新部署记录（模板见 [assets/deployment-record.yaml](assets/deployment-record.yaml)），报告版本/摘要、目标、变更、实际入口、验证结果和仍未解决的问题。部署记录中只保存凭据引用。明确区分“已生成配置”“已渲染校验”“已部署”“已完成读写验证”。若只能离线生成方案，交付可审阅文件和执行步骤，不宣称部署成功。

**部署成功后，在最终答复的「入口与凭据」中分别给出 SQL 登录命令和获取数据库初始密码的命令**，注明执行位置，每条命令使用独立代码块。

SQL 登录命令按以下格式单独成行，用实际可访问的地址、端口和用户名替换示例值。保留末尾独立的 `-p`，由用户按提示输入密码，禁止拼接密码。若依赖端口转发，先给出建立转发的命令，注明需保持运行。

```bash
mysql -h127.0.0.1 -P32881 -uroot@sys -p
```

即使 SQL 已验收通过，也不能只列凭据路径。仅展示命令文本，提醒用户在私有终端自行运行，不要回传结果。禁止为展示而执行取密命令，禁止在对话、日志或报告中输出密码或其编码值。手工改密后初始凭据可能已失效。

- [Docker Compose](references/compose.md#入口和凭据) 使用本次项目实际运行的 Observer 容器名。按执行命令的终端选择示例，Windows 优先用 PowerShell，Git Bash 调用 docker.exe 时排除容器路径转换。远程部署注明目标主机。
- [Helm](references/helm.md#获取数据库初始密码) 按目标集群、命名空间和实际数据库 Secret 的名称与键生成单字段取密命令。查找或解码失败、字段缺失或值为空时必须返回失败。不要输出整个 Secret 或混用 Dashboard 密码。
- OCP 按实际的数据库密码文件给出命令，四机联测在管理机执行 `cat "$HOME/ocp-test/instance/db.pw" && echo`。若使用外部凭据管理器或无法核实凭据来源，说明获取途径或缺少的信息，不猜测命令、不重置密码。

**单机 Compose 新装或升配后的最终答复**必须说明实际生效的整套预算。低于 23 GiB 时，无论自动选择还是用户指定，都要在结尾用用户的语言明确告知以下限制、扩容方式和标准配置。即使 SQL 验收通过或脚本已经提示也不能省略。按实际值替换示例中的 6 GiB。

> 本次部署使用 6 GiB 内存，仅用于短时 SQL 验证，不能用于压力测试、性能测试或生产环境。如需压测，请告诉我，我可以检查资源并调大配置。标准模式为整套 23 GiB，建议至少 4 vCPU、250 GiB 可用 SSD 空间。按容器上限计算，OBServer 11,776 MiB，3 个 LogService 各 2,816 MiB，MinIO 2,432 MiB，其余组件合计 896 MiB。

6 和 7 GiB 另提示 Observer 内部参数最低 4 GiB，Docker 会先执行更低的容器上限，可能触发内存不足和重启。达到标准模式也不能据此承诺生产可用。用户要求压测时先评估资源，按授权调整配置，不直接在低配上压测。

遇到未覆盖版本，先完成只读发现、配置准备和差异分析，再标明需要补充的兼容证据；不要把本 skill 的历史限制永久套在新版本上，也不要擅自绕过现有版本的限制。
