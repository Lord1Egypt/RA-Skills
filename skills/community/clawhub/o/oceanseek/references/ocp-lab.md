# 从空白测试机到 OceanSeek 双入口验收

[一键脚本](../scripts/ocp-lab.sh)用于四台一次性专用测试机。它安装 OCP CE 和 MetaDB，用 OBD 接管管理库，再通过 OCP 创建 LogService 和 OceanSeek。已有 OCP 请走[已有站点流程](ocp.md)。不要在共享、生产、已有数据或依赖 cgroup 隔离的环境运行。

## 环境要求

| 节点顺序 | 角色 |
| --- | --- |
| 管理机 | OBD、OBProxy、MetaDB、OCP CE、SQL 客户端，脚本在此执行 |
| 工作机 1 | zone1，LogService、OBServer |
| 工作机 2 | zone2，LogService、OBServer |
| 工作机 3 | zone3，LogService、专用 MinIO |

- 四台均为 Alibaba Cloud Linux 3 x86_64，至少 8 核、48 GiB 内存。每台 `/data/1`、`/data/log`、家目录分别至少留出 120、40、20 GiB 可用空间。两个数据目录须可写，使用独立的空白测试环境。系统提供 Bash、OpenSSH、curl、openssl、iputils、iproute、libaio、net-tools、sysstat、tar 和 `/usr/libexec/platform-python`。
- 使用同名普通账号，家目录为 `/home/账号`，具备免密 sudo，不能使用 root 或 admin。管理机以该账号可通过 22 端口免交互登录四个 IPv4 地址（含自己），四个主机密钥已核对并记录在 `~/.ssh/known_hosts`。不要复制个人私钥。按[在线安装](../README.md#在线安装)在管理机安装完整 Skill。
- 每台使用本机已启用网卡上到其余三台节点的路由源 IP（多网卡时优先核对组内网络），节点间网络双向可达、时钟同步。确保 SSH、Agent、8080、2881–2884、2886、7890/7891、9000、9901 等所需端口可用。MinIO 和测试站点使用 HTTP，仅在可信隔离网内运行。管理机可访问系统启用的公开 DNF 软件源和 `mirrors.oceanbase.com`，工作机 3 可访问 `quay.io` 和它的下载重定向目标。
- 保持 `~/.obd`、`~/ocp-test`、`~/.ssh/ocp_test`、`~/logservice`、`~/oceanbase`、`~/ocp_agent`、`/data/1/obd-resources/ocpfinal`、`/data/log/logservice`、`/data/1/oseek20`、`/data/1/minio` 未占用。不要并发操作同一 OBD 目录。

## 运行

在管理机的 Skill 安装目录执行。按上表顺序换成实际 IPv4 地址。`--dedicated-site` 表示允许在这四台机器上安装软件、追加专用纳管公钥、创建站点和集群、变更整站默认运行用户与 cgroup 版本门槛、写入随机测试库。脚本关闭标准输入，凭据由脚本随机生成。自动确认只用于本次 OBD 部署和启动子进程。安装期间临时禁用远端镜像，退出时恢复原配置。

```bash
bash scripts/ocp-lab.sh --dedicated-site 192.0.2.10 192.0.2.11 192.0.2.12 192.0.2.13
```

长连接不稳定时，改用下面的后台方式启动一次。通过 `~/ocp-lab.exit` 读取退出码。两种启动方式只选一种。

```bash
umask 077
nohup bash -c 'bash scripts/ocp-lab.sh --dedicated-site "$@"; echo $? > ~/ocp-lab.exit' \
  _ 192.0.2.10 192.0.2.11 192.0.2.12 192.0.2.13 > ~/ocp-lab.log 2>&1 </dev/null &
```

## 自动执行的步骤

1. 校验主机身份、资源、空路径、端口和 sudo。生成专用 SSH 密钥并为四机配置公钥。按[清单](../scripts/ocp_lab/manifest)下载十一个 RPM 并校验 SHA-256，自动安装 Java 17、OBD 4.7.0-3 和客户端依赖。将 OBD 指定的 openjdk-jre 17.0.16_8 导入本地镜像库，供远程会话默认 Java 版本不匹配时使用。
2. 在第三台工作机校验并解出 [MinIO 二进制层](../scripts/ocp_lab/minio.sh)，启动 MinIO，创建 `skill-ocp-log` 与 `skill-ocp-data`。四机对两个桶执行 PUT、GET、DELETE 并比对内容。
3. OBD 部署并启动 MetaDB 4.2.1.8、OBProxy 4.3.5.0 与 OCP CE 4.6.0-20261204123521。启动时临时修改当前用户的 `~/.obd/plugins/ocp-server/4.2.1/takeover.py`。只接受[锁定摘要](../scripts/ocp_lab/hook.py)和当前用户拥有的副本。正常结束或 Python 抛异常时恢复原文件。
4. OBD 发起接管前，先用预检返回的 Region、IDC 和节点信息准备四台主机。设置站点运行账号，上传 Agent，创建允许 sudo 的命名凭据，等四个准备任务和 Agent 全部就绪，再次预检后由 OBD 提交一次接管。核实任务、主机、SQL 端口及 `ocp_meta`、`ocp_monitor` 两个租户。接管未通过则停止。
5. 登记存储，上传业务包，执行现有 `ocp.py plan` 和 `deploy`。等待站点参数 `ocp.operation.cgroup.minimum-ob-version` 的配置值和生效值均为 `4.6.4.0`，依次创建 `finalls20` 和 `finalseek20`。本次数据库设置 `enable_cgroup=false`。
6. 核对三个 LogService 节点和三个可用区健康、两个 OBServer 为 ACTIVE，分别从两个 SQL 入口做提交、回滚、反向写入和跨节点回读。重新验证 MetaDB，审计任务与请求次数。

## 验收

退出码为 0 且最后一行是 `PASS unattended` 才通过。四个主机准备任务、一次 MetaDB 接管、一次 LogService 创建和一次数据库创建都应为 `EXECUTE / SUCCESSFUL`，所有子任务也应满足同一条件。脚本核对请求日志，不调用任务跳过、重试或回滚接口。

管理机上的 `~/ocp-test/verified.json` 提供集群 ID、存储 ID、分区主机和 SQL 入口，`audit.json` 提供任务与子任务记录。OCP 地址为 `http://管理机IP:8080`。管理员账号为 `admin`，口令文件为 `~/ocp-test/instance/ocp.pw`。SQL 客户端使用 `~/ocp-test/instance/client.cnf`。配置、密钥与原始日志可能包含凭据，请勿提交仓库或附到工单。

需要卸载时，按 [OCP 卸载与验收](ocp.md#卸载湖库与关联的-logservice) 核对两个业务资源的 ID。保留 OCP 和 MetaDB，直到完成任务与资源核查。

站点退役后，确认 OCP 不再使用纳管密钥，按 `~/.ssh/ocp_test.pub` 的公钥指纹逐台核对并撤销对应授权，保留其他 SSH 授权。若管理机意外断电或进程被强制终止，先检查 `~/.obd/mirror/remote/` 和 `~/.obd/.ocp-mirrors.*` 中的原始仓库配置，确认无并发修改后再恢复。旧测试版用户还需核对 `obd env show` 中的 `IO_DEFAULT_CONFIRM`，按账号原策略恢复。

## 失败处理

| 停止位置 | 在管理机的 `~/ocp-test/` 下检查 |
| --- | --- |
| 预检或下载 | 终端提示、`packages.log`，核对主机指纹、节点间路由、空间、软件源和文件摘要 |
| 对象存储 | `minio.log` 与各 `probe-*.log`，第三台工作机的 `~/ocp-test/minio.log` |
| OBD 部署或接管 | `deploy.log`、`start.log`、`prereq.log`，核对首个失败子任务、管理库端口、机房、主机凭据和 Agent |
| 业务集群或 SQL | `upload.log`、`plan.json`、`logservice.log`、终端任务 ID 和 OCP 任务中心 |

失败时保留现场。不要直接重跑、跳过任务或清空目录。进程被强杀后，先确认没有 OBD 正在运行，再核对用户插件与 `/usr/obd/plugins/ocp-server/4.2.1/takeover.py` 的摘要。仅在确认系统文件匹配锁定摘要且用户副本确为本轮临时改动后恢复。验收成功后实例和测试数据会保留，按测试环境的生命周期回收整组机器。

## 辅助脚本回归

在装有上述 OBD 版本的专用测试机的源码目录 `skills/oceanseek/` 中，可单独执行 `/usr/libexec/platform-python tests/test_ocp_lab.py -v`。测试使用临时目录里的插件副本，覆盖地址拒绝、摘要不符、启动失败后恢复以及并发写入保护。实际部署验收仍以主命令的结果为准。

## 卸载

按[四机联测命令](ocp.md#四机联测命令)逐项操作。删除 AI 和专用 LS 时，各输入一次 `Y` 或 `y` 确认。普通卸载保留两个桶、对象、MinIO 服务、凭据和 MetaDB，核对原目录清单并抽样回读。若明确要求同时删除对象存储和桶内数据，继续按[完整销毁](ocp.md#完整销毁)单独确认。
