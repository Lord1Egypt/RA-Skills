# 巡检与故障处理

## 健康检查与验收

按五层检查：主机/节点资源 → 编排状态 → 存储与 LogService → Observer/SQL → 代理、Dashboard、监控及客户端入口。OCP 先查 [创建任务与资源](ocp.md)，再从实际 SQL 入口验证。其他方式使用 compose.md/helm.md 中当前实例的命令前缀，不另起默认项目。

- Compose：`ps -a`、限定服务和时间的 `logs`、本项目容器资源/挂载/退出码；只 inspect 必要字段，完整 inspect 可能含凭据。
- Helm：本命名空间的 pods/jobs/pvc/svc/数据库 CR、事件、失败 Pod 的 `describe`、当前及 `--previous` 日志；按最早根因往上游查，不先删除资源。
- 检查空间/inode、磁盘和对象存储错误、OOMKilled/退出码、重启次数、待调度原因、CPU/内存趋势、LogService 成员状态和 SQL 错误率。没有指标时如实标记未知。
- `SELECT 1; SELECT VERSION();` 仅证明当前连接可执行 SQL。用户电脑到入口的可达性要在实际客户端验证，不能用部署节点本机的成功替代。

对于授权的新装测试环境，先选一个不存在的专用库名，避免写入现有业务库。以下在 Bash 中执行。将 `CLIENT_CNF` 指向已确认实例的 0600 客户端配置，包含主机、端口和认证信息。使用批处理；配置中禁用 `force`，并显式以 `--skip-force` 保留遇错退出行为。建库与写入分别使用独立连接，只有建库成功才进入第二条命令。若库名已存在，改用本轮唯一名称并同步修改两处。

```bash
SQL=(mysql --defaults-file="$CLIENT_CNF" --protocol=TCP --batch --skip-force)
"${SQL[@]}" -e 'CREATE DATABASE oceanseek_ops_probe' &&
"${SQL[@]}" --database=oceanseek_ops_probe <<'SQL'
CREATE TABLE txn_probe (id INT PRIMARY KEY, note VARCHAR(64));
START TRANSACTION;
INSERT INTO txn_probe VALUES (1, 'committed');
COMMIT;
START TRANSACTION;
INSERT INTO txn_probe VALUES (2, 'rolled-back');
ROLLBACK;
SELECT * FROM txn_probe ORDER BY id;
SQL
```

预期只有 id=1；断开后用新连接再读一次。只在用户授权的测试范围内清理本次新建库，不把清理语句与主操作绑在一起。已有生产实例优先使用只读检查和用户提供的业务探针，不在 root@sys 中随意创建测试数据。

如任务要求验证持久化/合并，再查该版本明确支持的 major 和对象存储校验流程：记录发起前状态和本次新 SCN，等待本次完成后回读；旧 IDLE 不是新合并完成证据。没有相应检查时不声称跨故障恢复、HA 或对象存储落盘已验证。

## 按现象排障

| 现象 | 先检查 | 修复与验证 |
| --- | --- | --- |
| 下载 404/认证失败 | 来源、版本、最终响应、缓存 | 按 releases.md 更新来源或认证，保留版本锁 |
| `docker compose` 不存在/未知 `-p` | 调用的是 plugin 还是旧二进制，sudo 前后 PATH | 安装匹配插件并验证实际执行身份 |
| bind address in use | 主机端口、容器 NAT、实际 env/file | 选择空闲端口，更新原配置和入口；不停止未知服务 |
| ImagePullBackOff | 节点架构、镜像摘要、仓库 DNS/CA/认证 | 修复节点访问和 pull secret；不换成 latest |
| Pending/PVC Pending | requests/污点/亲和性、StorageClass、PV 节点亲和性、磁盘 | 修复容量/调度/存储；不删 PVC 重试 |
| 初始化超时 | credentials、存储初始化、LogService、Observer 的最早失败阶段 | 修复后同身份重试；确认 failed CR 的专用恢复流程 |
| S3 403/NoSuchBucket/解析失败 | 每侧凭据与 bucket、region、virtual-host DNS | 在专用范围测试；不改用管理员权限覆盖 |
| OOM/重启循环 | 实际容器限制、内部内存、节点压力、previous logs | 按资源预算调整并验证实际运行值；不只放大超时 |
| 改 env 后不生效 | 当前 -f/env 顺序、shell 覆盖、是否只 restart、是否初始化专用变量 | 应用编排配置并查询实际 SQL 参数，必要时走受支持的在线参数流程 |
| SQL/页面本机通、外部不通 | 实际入口、监听地址、防火墙/安全组、路由/SSH 隧道 | 只修改必要访问规则，在客户端复验 |
| 密码错误 | 是否连错实例/端口、用户类型、Secret 引用、是否已轮换 | 用当前凭据，保存的初始密码不是实时数据库密码；不重建凭据卷 |
| K3s 进程消失、API 拒绝连接 | shared VM 冻结/重启、`sudo` 超时、OOM、磁盘与系统日志 | 用平台订单状态和宿主日志区分宿主回收与进程崩溃；先保存状态再释放，不把失败安装伪装成成功 |
| Dashboard 报告 Permission denied | 共享 PVC 的 UID/GID、ACL、SELinux/MCS 标签、并行任务 | 用目标版本支持的共享标签，任务结束后再调整；不关闭 SELinux |
| Helm uninstall 后仍占资源 | 资源 retention、CR/controller、MinIO/PVC、共享服务 | 这是保留策略可能导致的结果，按生命周期清理计划处理 |

TLS 错误先核对客户端类型、证书、服务器名、CA 和服务配置，不全局关闭 TLS。仅对用户明确接受的隔离本机体验，可参考该版本支持的本地诊断方式，并写清尚未验证远程 TLS。

Compose 首装若先报创建 LogService 流的 RPC 超时、后报存储目录非空，应保留第一次请求时间和三个成员的日志，核对流是否在超时返回后才创建。先确认集群和流的实际状态，再按该版恢复流程处理；不要清空卷、循环执行 bootstrap 或把目录非空当作初始化成功。采集日志时屏蔽对象存储凭据字段及其编码形式。

Helm 引导期间若 Operator 重启后出现 `task not found`，分别检查 OBCluster 和 OBLogServiceCluster 的状态、operationContext、Pod 与存储初始化 Job。核对匹配版本支持哪些资源和恢复操作；例如 Operator 2.4.0 的 OBResourceRescue 对 OBCluster 和对 LogService 的支持范围不同。恢复一个 CR 后仍要检查其依赖和 SQL。

每轮只改有证据支持的因素，观察结果。相同失败没有新增证据时停止重复重启；保留状态、日志和下一步所需信息。

诊断 Job 和初始化 Job 超时后，先重建最小可丢弃探针，分清“认证失败”“对象存储不可达”“Pod 不能创建”三类。探针只输出固定标签（如 `ALIAS_PASS`、`READY_PASS`、`MB_PASS` 或 HTTP code），不输出 endpoint、凭据和完整 `mc` 诊断。同一个超时不能直接归因于凭据；还要在 Pod 所在 namespace 和宿主两个位置验证存储入口。

## 日志、监控与支持材料

收集时间范围、版本/镜像摘要、去密配置差异、资源状态、相关错误和最小复现步骤。日志可能包含 SQL、bucket URL 和凭据；脱敏后才共享，避免全量导出 Secret、env、kubeconfig 或 Helm values。

观测 SQL 错误/延迟、连接、事务、LogService 可用性、对象存储错误、容量/inode、Pod 重启和备份状态。阈值来自业务 SLO 与基线，不编造一组“生产标准阈值”。检查监控目标是否实际采集，Dashboard 能打开不代表采集成功。

采集运行参数时只提取目标字段，例如 OBProxy 的内存上限。完整进程命令行、HTTP 响应头、Secret 的 base64 值及口令散列都可能包含凭据材料。外发证据只归档已审阅的字段和文件。

日志归档下载要核对 HTTP 结果、完整大小、归档可读性和必要文件；不能把下载按钮点击成功当成完整日志已取回。保留时间和空间上限依据用户要求设置，不删除仍在诊断的报告。

## 凭据轮换

先区分数据库 root、Dashboard admin、对象存储访问凭据、MinIO 管理凭据和镜像仓库凭据。列出消费者与保存位置，按对应组件支持的流程轮换服务端凭据及引用，验证新连接，再撤销旧凭据。更新 Kubernetes Secret 或 Compose 凭据文件通常**不会自动修改数据库中的密码**。

对象存储凭据可能嵌入初始化后的集群存储身份，先检查该版本是否支持在线轮换；不猜测更换 Secret 就会传播到所有服务。备份旧引用只用于受控恢复，不将已撤销凭据重新启用。凭据变更和密钥值都不进入公开部署记录。

轮换应用 SQL 账号时，先定位租户、账号及客户端。用新连接分别验证新凭据可执行预期操作、旧凭据被拒绝，以及账号仍受原权限约束。连接池里的现有连接需要单独检查关闭与重连。隔离验收可创建专用只读账号和测试表，验证查询成功、写入拒绝，以免轮换运维或数据库组件账号。[OceanSeek ALTER USER](https://docs.oceanbase.com/oceanseek/alter-user)
