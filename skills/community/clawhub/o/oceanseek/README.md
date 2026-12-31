# OceanSeek

在专用测试机上从零部署 OceanSeek，或者在已有环境中检查和维护实例。Skill 提供操作说明、部署脚本、示例配置和固定版本的制品清单。

## 在线安装

在工作区中使用 ClawHub CLI 安装。此版本基于 [OceanSeek 源码](https://github.com/oceanbase/oceanbase-skills/tree/f23864aa788017c571592738c23258c54e7deabc/skills/oceanseek)。ClawHub 版 Skill 自有内容按 MIT-0 发布，第三方制品沿用各自许可。ClawHub 版不内置 Chart，单机 Helm 脚本在线下载并校验 Chart、许可和第三方声明。

```bash
clawhub install @oceanbase/oceanseek
```

安装后可直接让客户端部署或维护 OceanSeek。部署脚本按需从[公开下载源](references/releases.md#公开下载)获取镜像和制品。手动执行下文命令时，请先进入安装输出中显示的 `oceanseek` 目录。保留整个目录，包括[主许可证](LICENSE)和[第三方声明](references/releases.md#helm-制品与许可)。

在线 Helm 新装可以直接说“用最新稳定版在已有 Kubernetes 上部署 OceanSeek”。运行 `python3 scripts/helm-release.py` 查看最新版，增加 `--download ./charts` 下载并校验，不会修改集群。详见[版本检查](references/helm.md#启动前检查版本)。专用机自动安装使用 Chart 1.0.3 和配套的固定镜像。分发下载的 Chart 时请一并保留[许可和第三方声明](references/releases.md#helm-制品与许可)。

## 卸载前确认

普通卸载保留对象存储服务、依赖的网络和数据卷，以及桶、桶内对象、访问凭据和存储身份记录。无法确认这些资源都能保留时，立即停止卸载。

用户明确要求连同对象存储和桶内数据一起删除时，按部署方式选择[单机 Compose 或 Helm 完整销毁](references/lab-ops.md#完整销毁)或[四机 OCP 完整销毁](references/ocp.md#完整销毁)。只要求删除湖库、卸载或清理业务卷时，保留存储并说明可选的销毁流程。禁止对外部、共享或归属不明的存储使用 `destroy`。

卸载、完整销毁、移除业务容器或清理旧业务卷前，先展示站点或主机、资源名称和 ID、删除范围、数据风险、备份及保留项。核对无误后，在前台终端输入一次 `Y` 或 `y` 并回车。直接回车、输入其他内容或中断都会取消。使用控制台时，由操作人核对最终预览并亲自提交。

OCP 的 AI 集群、专用 LS 和可选的存储销毁分别确认。更换目标或重试时必须重新确认。无人值守仅适用于部署。禁止代答、预填、通过管道输入或绕过确认。命令参数、清单摘要和先前授权均不能替代人工确认。

## 选择部署方式

以下命令仅用于空白、隔离、可回收的专用测试环境。需要出站访问[公开下载源](references/releases.md#公开下载)，无需将管理面、数据库或对象存储端口对互联网开放。先按对应指南准备机器、系统依赖、网络和 SSH，再替换示例地址。

| 场景 | 入口 |
| --- | --- |
| 一台空白测试机，自动安装 Docker Compose 或单节点 K3s 和 Helm | [单机部署](references/single-lab.md) |
| 四台空白测试机，自动安装 OCP、由 OBD 接管 MetaDB 并部署 OceanSeek | [四机部署](references/ocp-lab.md) |
| 单机部署后的启停、变更、备份和恢复演练 | [联测运维命令](references/lab-ops.md) |
| 已有平台或实例 | [OCP](references/ocp.md)、[Compose](references/compose.md)、[Helm](references/helm.md)、[运维说明](SKILL.md) |

### Docker Compose 或 Helm

Compose 新装默认选择 23 GiB 标准模式。可用内存达到 6 GiB 且不足 23 GiB 时自动使用 6 GiB。用户可指定整套预算，例如“部署一个 16G 的 OceanSeek”或在下方 Compose 命令中加 `--memory 16G`。预算低于 6 GiB 或可用内存不足时停止。**所有低于 23 GiB 的部署仅用于短时 SQL 验证，不能用于压力测试、性能测试或生产。** 如需压测，请告诉我，我可以检查资源并调大配置。标准模式为整套 23 GiB，建议至少 4 vCPU 和 250 GiB 可用 SSD 空间。Skill 按预算在部署目录生成配置，镜像站只需提供原版 `compose.yaml`。已有 Docker 见[本机安装](references/compose.md)，下列命令仅用于空白专用机。

测试同学可按[选档验收表](references/single-lab.md#内存选档验收)验证新装。已部署的低配实例需在维护窗口按[保留原卷升至标准模式](references/compose.md#保留原卷升至标准模式)手动调整。目前没有一键在线升配命令。

在联网管理机的 Skill 安装目录执行其中一条命令。管理机负责下载和传输，目标机负责安装、运行与 SQL 验收。两条命令分别使用不同的空白 Alibaba Cloud Linux 3 x86_64 主机。

```bash
python3 scripts/single-lab.py compose --dedicated-host admin@192.0.2.10
```

```bash
python3 scripts/single-lab.py helm --dedicated-host admin@192.0.2.11
```

无需手动准备镜像或 Chart。成功时退出码为 0，输出 `SQL PASS`，成功标记为 `PASS unattended compose` 或 `PASS unattended helm`。

### 四机 OCP 部署

在管理机的 Skill 安装目录中执行，依次指定管理机和三台工作机的可互通 IPv4 地址。工作机 3 提供 MinIO。管理机须能通过同名普通用户免交互 SSH 访问全部四台机器。

```bash
bash scripts/ocp-lab.sh --dedicated-site 192.0.2.10 192.0.2.11 192.0.2.12 192.0.2.13
```

成功时退出码为 0，最后一行为 `PASS unattended`。管理机的 `~/ocp-test/verified.json` 记录资源 ID 和 SQL 入口，`~/ocp-test/audit.json` 记录任务。失败时保留现场，按[阶段日志](references/ocp-lab.md#失败处理)排查，避免在已有站点重复创建。
