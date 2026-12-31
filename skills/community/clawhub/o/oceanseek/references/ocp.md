# 使用 OCP 新建与卸载 OceanSeek

要移除已有湖库，请直接阅读[卸载湖库与关联的 LogService](#卸载湖库与关联的-logservice)。

从四台全新专用测试机开始，请直接使用[一键联测](ocp-lab.md)，由脚本安装 OCP、接管 MetaDB 并执行 SQL 验收。

在已有 OceanBase 云平台（OCP）上新装时，先核实目标站点和权限，再选用控制台或脚本。两者操作同一组资源，已提交的步骤不要换入口重复提交。站点尚未安装时，先确定 OCP 版本与 MetaDB 方案。不要把管理平台的 MetaDB 当成 OceanSeek。

## 检查与准备

1. 在目标站点核对版本、账号、资源权限和任务中心。确认“组件 → Logservice”和“集群 → 创建集群 → AI 集群”可用。入口缺失时排查版本、权限、软件包识别和功能开关。普通分布式集群不满足本任务。[产品部署说明](https://www.oceanbase.com/docs/common-oceanseek-1000000007251229)
2. 按 [发布材料](releases.md) 选兼容版本。在软件包管理上传匹配 OCP 的 Agent、LogService、OceanSeek 主包及同构建的 libs、utils。逐个核对类型与摘要，主包可选不代表依赖已齐。上传大包可用控制台或该站点支持的流式上传，超时先查列表。
3. 在主机管理建立或复用 Region、机房和机型，使用凭据引用添加目标主机。确认 OCP 到主机的 SSH 与 Agent 通信、节点双向 RPC、时钟同步、DNS、CPU 和内存余量、磁盘挂载与权限。每台机器使用其他节点可达的独立地址。多网卡环境还要从每台目标主机反向访问 OCP 实际下发的 Agent 和软件包下载地址。SSH 成功后若安装日志报 curl 连接超时，检查下发地址、路由和端口，修复后重试原准备任务。等准备任务成功、主机 AVAILABLE 或 ONLINE、Agent AVAILABLE。排除管理节点及无关主机，不能按列表顺序选前三台。
4. 在对象存储管理新增或选择 S3 配置，核对 endpoint、region、授权范围、寻址方式及 CA。先验证凭据，再从所有目标节点确认能访问两个专用桶。确认日志和数据前缀相互独立、为空且未被其他资源占用。使用测试前缀做写入、读取与删除探针。控制台验证成功只证明管理端可用。凭据只输入 OCP 或受保护的客户端，不填进技能模板。
5. 逐台确认安装和数据目录为空、运行用户可写，检查端口和合部署资源预算。`user` 是 OCP 登录账号，`run_user` 是节点操作系统账号。后者需在所有节点存在并可写入对应目录。示例使用 admin，LogService RPC/Web 为 7890/7891，Observer SQL/RPC 为 2881/2882。三台主机各一个 LogService。通过每个 Zone 的 `observer` 布尔值选择数据库节点，至少选一台。示例内存和磁盘参数仅供测试，按所选版本重新核算。保留 OCP 预检查结果并处理阻塞项。

### cgroup 预检

在提交前核实主机的 cgroup 挂载、Agent 权限和数据库资源隔离要求。`oceanseek.cgroup_enabled` 必须是布尔值。示例是关闭数据库 cgroup 的隔离测试环境，依赖该隔离能力时应设置为 `true` 并选择支持所需挂载的主机。

OCP CE `4.6.0-20261204123521` 按数据库版本生成 `Prepare cgroup environment`。单独传 `cgroupEnabled=false` 仍可能在每个 Observer 上挂载 cgroup。具备挂载条件的主机沿用站点设置。在禁止挂载的容器上，只有经授权且明确不使用数据库 cgroup 的**专用测试站点**可使用下文 `--dedicated-site` 选项。共享站点或依赖 cgroup 的环境请使用具备挂载条件的主机。

该选项通过站点 API 查询 `visibleLevel=PRIVATE` 下的 `ocp.operation.cgroup.minimum-ob-version`，将默认门槛 `4.0.0.0` 提高到 `4.6.4.0`，使 4.6.3.0 不生成挂载任务。站点配置优先于工作目录中的 application.properties。该变更**持续影响整个站点**，其他低版本集群和后续运维也会受影响。脚本不会自动恢复。专用测试站点如需恢复默认门槛，在结束使用并确认无相关操作后，通过同一站点的参数管理接口把值设回原值，检查 value 和 runningValue。不要直接修改 MetaDB。

不要跳过失败步骤。验收时逐项核对任务记录、每个 Observer 的参数接口及 `SHOW PARAMETERS LIKE 'enable_cgroup';`。专用测试配置下所有节点均应为 False。

## 控制台操作

1. 在“组件 → Logservice”新建集群，选完整版本、三个 Zone、各自的 Region、主机、架构与软件包类型。填写日志桶及前缀、安装目录、本地日志目录、端口和启动参数。预览确认后提交，记录任务 ID。等待任务执行成功、三个 Zone 和每个服务均 RUNNING，记录资源 ID。
2. 在“集群 → 创建集群”选择“AI 集群”，选择已核对的 OceanSeek 版本和上述 LogService，填写独立的数据桶及前缀，确认寻址方式。填入数据库密码、各 Zone 的机房、Observer 主机和 RootServer、主包、目录、端口及启动参数。通过预检查后提交。记录任务 ID、集群 ID 和实际 SQL 入口。
3. 按下文复核任务、集群和 SQL。没有 API 权限时从控制台核对同样的属性，无法验证的项目如实记录。

## 脚本操作

[ocp.py](../scripts/ocp.py) 使用 Python 3 标准库和 OCP v2 API。范围为 OCP CE `4.6.0-20261204123521`、x86_64、EL7 软件包、S3 路径寻址和上面的端口布局。其他构建或拓扑先用控制台核对。脚本读取系统参数 `ocp.operation.default.os.user`，核对配置值和当前生效值都等于 `run_user`。该构建的数据库运行用户由站点决定。非默认用户需要同步调整模板中的两个安装路径。不要为单个集群修改共享站点的全局参数。脚本从已纳管主机、已上传包和已验证存储开始，不安装 OCP，不注册主机，不建桶，不自动回滚。API 接口可能随版本变化。

从技能根目录运行。将 [ocp.json](../assets/ocp.json) 复制到实例私有目录，替换站点、账号、存储名、endpoint、region、节点 IP、Zone、名称、路径和参数。URL 为 HTTPS 站点根地址或已核实的本机回环入口。HTTP 远程站点可在授权环境建立 SSH 隧道。用凭据管理器分别写入仅本用户可读的单行密码文件，勿在命令行传密码。下例的 `INSTANCE` 是该目录的绝对路径。

```bash
OCP=(python3 scripts/ocp.py --config "$INSTANCE/ocp.json" --password-file "$INSTANCE/ocp.pw")
"${OCP[@]}" plan
```

`plan` 读取站点、软件包、主机、对象存储和集群列表。核对解析出的主机 ID、软件包、路径及 `same_name`。API 无法替代主机、空前缀及 OCP 控制台预检。以下名称对应模板，改名后同步替换。

### 无人值守新装

已授权新建两个集群后，在同一个命令中传入两个名称。命令不读取交互输入。以下两种命令只选一个。普通站点使用下面的命令，站点参数保持不变。

```bash
"${OCP[@]}" deploy --confirm example_ls/example_seek \
  --db-password-file "$INSTANCE/db.pw" --timeout 3600
```

禁止挂载的专用测试站点使用以下命令。需具备站点参数管理权限。选项值要与实例配置中的站点 URL 完全一致。脚本在名称、密码文件和资源预检通过后才设置整站门槛。仅接受上面验证的 OCP 构建、OceanSeek `4.6.3.0-482026112114` 和 `cgroup_enabled=false`。若参数已是目标值，直接核验。发现其他自定义值、尚未生效的变更、只读或需重启时停止。写入后最多等 300 秒，确认配置值与生效值均为目标值后才开始创建。

```bash
"${OCP[@]}" deploy --dedicated-site http://127.0.0.1:8080 \
  --confirm example_ls/example_seek --db-password-file "$INSTANCE/db.pw" --timeout 3600
```

`deploy` 先校验名称、密码文件和资源，再提交一次 LogService 创建请求，轮询到成功后自动解析唯一的资源 ID。它重新核实存储绑定、目录和节点后提交一次数据库创建请求，等其成功再执行 `verify`。记录标准输出中的任务 ID 和资源 ID。超时按单个任务计，单位秒，默认 3600。只有主任务及所有子任务均为 EXECUTE 和 SUCCESSFUL 才通过。异常、超时、跳过、重试或回滚均会以非零状态结束，已提交的任务可能仍在运行。脚本不会调用跳过、重试或回滚接口。完成后按下文执行 SQL 验收。

### 分阶段操作

需要单独执行某个阶段时使用以下命令。已执行 `deploy` 的实例不要再次创建。

```bash
"${OCP[@]}" create-ls --confirm example_ls
```

将实际任务 ID 赋给 `LS_TASK`。按任务进度重复只读查询，只有 EXECUTE 且 SUCCESSFUL 才通过。再查 plan，从同名资源核实 **LogService 资源 ID** 并赋给 `LS_ID`。核对其存储配置、日志目录与原始请求。任务 ID 与资源 ID 不可混用。需要独立复核时，在已安装的 LogService 目录执行 `bin/ls_ctrl -H <节点IP>:7891 check cluster`，核对三个 AZ 和三个 LN 均为 Active，集群健康检查成功。

```bash
"${OCP[@]}" task --task-id "$LS_TASK"
"${OCP[@]}" plan
```

确认该 LogService 属于本次新装，再创建数据库。数据库密码从单独文件读取。

```bash
"${OCP[@]}" create-db --ls-id "$LS_ID" --db-password-file "$INSTANCE/db.pw" --confirm example_seek
```

将数据库创建任务 ID 赋给 `DB_TASK`，确认任务成功后核对实际关联、版本、拓扑和节点状态。

```bash
"${OCP[@]}" task --task-id "$DB_TASK"
"${OCP[@]}" verify --ls-id "$LS_ID"
```

## 验收与故障恢复

- 检查管理端任务的 operation、status、失败子任务与资源 ID。回滚成功、HTTP 200、进程存在或端口监听均不能代替验收。核实 OceanSeek 为 `DISTRIBUTED_SHARED_STORAGE`，LogService 关联到同一个集群，版本、对象路径、各 Zone 和节点均符合计划。
- 从实际 SQL 入口认证，执行 `SELECT VERSION(); SELECT SVR_IP,ZONE,STATUS FROM oceanbase.DBA_OB_SERVERS;`，确认版本和 ACTIVE 节点。按 [事务探针](operations.md#健康检查与验收) 在授权测试库提交、回滚并重连回读。多入口逐一复读。只有完成读写才能记为 sql-verified。将两个任务 ID、最终操作、资源身份、包摘要及验证证据写入 [部署记录](../assets/deployment-record.yaml)。
- OCP 在 Bootstrap 成功后还可能执行 I/O 校准、重启、更新集群状态和同步元数据。等待期间可通过 `SELECT * FROM oceanbase.GV$OB_IO_CALIBRATION_STATUS;` 检查校准进度。若已提前写过测试数据，待 OCP 完成后重新连接各入口回读并复测。
- 创建请求超时或响应不明确时先查任务中心、同名资源和存储前缀。禁止直接重发或启动第二套编排。任务失败先定位最早失败的子任务，确认任务可重试且无冲突的残留后，在任务中心重试原任务，再核对上述全部条件。
- 安装阶段检查软件包类型与依赖、临时目录空间和 Agent 日志。启动超时对照 Agent 命令耗时、磁盘延迟、CPU 等待及节点时钟。Bootstrap 阶段先检查三个 LogService、选主、RPC、对象访问、Observer 与 RootService 日志。若服务端仍在初始化，先确认其进度，不手动重复 bootstrap。
- LogService 初始化返回 500 时，重点对照三节点日志中的 prepare_bootstrap、选主和租约。若出现请求延迟或时钟偏差，检查时钟偏移、节点调度和 RPC 延迟。看到目录非空、已有部分元数据时停止重试，核对状态和归属。对于新装且无关联数据的失败任务，确认回滚成功、资源和存储绑定消失后，换用独立空目录和新对象前缀重新规划。
- OCP 任务长期 RUNNING 而 Agent 已报失败时，核实任务日志、OCP 服务日志中的子任务 ID 以及节点实际进程。若出现 `Failed to persist subtask failed record`，先恢复管理端与 MetaDB 的连接。仅在确认该次执行已终止、无正在执行的初始化、目标和授权范围明确后，才通过任务中心取消卡住的子任务并重新核实状态。不要手工修改 MetaDB。
- 数据库初始化返回 4015 时，按同一时间段和 trace ID 找 RootService 与 Observer 的第一条错误。比如创建系统表时的 -6211 表示事务被终止，检查事务日志、Leader 变化、节点调度和 RPC 延迟。已落盘的初始化不能按空库反复提交。
- 需回滚时先检查任务可回滚性、依赖与已有数据，按授权范围执行 OCP 的操作并复核残留。不要手工清空桶、重用残留前缀或删除其他集群依赖的 LogService。

## 启停已有 AI 集群

本操作只启停 OceanSeek AI 集群。保持 OCP、MetaDB、LogService 和对象存储运行。停机前确认维护窗口、停止业务写入、排空连接并保存每个入口的原始查询结果。账号应具备目标集群的更新权限。若缺少匹配的安装配置，在控制台按资源 ID 核对集群类型、关联 LS 和节点，使用当前版本提供的停止或启动操作。

四机联测在管理机使用以下参数。已有站点改用原配置与私有密码文件，并从部署记录读取两个 ID。集群 ID 使用 OCP 资源 ID，不能填数据库内部的 cluster_id 或管理库 ID。

```bash
cd "$HOME/ocp-test"
OCP=(/usr/libexec/platform-python "$HOME/skill/scripts/ocp.py" --config instance/config.json --password-file instance/ocp.pw)
DB_ID=$(python3 -c 'import json; print(json.load(open("verified.json"))["cluster_id"])')
LS_ID=$(python3 -c 'import json; print(json.load(open("verified.json"))["logservice_id"])')
NAME=$(python3 -c 'import json; print(json.load(open("instance/config.json"))["oceanseek"]["name"])')
TARGET=(--cluster-id "$DB_ID" --ls-id "$LS_ID" --confirm "$NAME/$DB_ID")
```

将上面的 `$HOME/skill` 替换为实际 Skill 根目录。核对站点、名称和两个 ID。按实际意图选择一个动作。

- 停止时执行 `"${OCP[@]}" stop "${TARGET[@]}"`。等待停止任务和子任务成功、AI 集群为 `STOPPED`，确认每一个原 SQL 入口都已停止服务。
- 启动时执行 `"${OCP[@]}" start "${TARGET[@]}"`。等待任务和子任务成功，命令会重新执行资源核验。逐个入口检查 ACTIVE 节点，用新连接回读停机前记录的数据，在已授权的测试库重复事务探针。通过后再恢复业务流量。
- 两个动作都核对集群关联、版本和 Observer 地址。达到目标状态时不重复提交。任何请求超时、任务异常或状态不明确，记录原任务 ID，先查任务中心。不要在 `STOPPING` 或 `STARTING` 状态继续提交，不用重启 OCP 服务代替启停业务。

## 卸载湖库与关联的 LogService

卸载时由操作人逐项确认，禁止代填或批量执行。普通卸载保留对象存储、桶、对象、存储配置及凭据。若明确要求删除专用存储及桶内数据，完成普通卸载验收后再执行[完整销毁](#完整销毁)。先备份并验证恢复，排空连接，完成下方删除前核对。

### 四机联测命令

仅用于本包 `ocp-lab.sh` 创建并验收的独占 OCP 站点。在原管理机交互终端，沿用上节的 `OCP` 和 `TARGET`，按实际位置调整 Skill 目录。逐条执行，每一步验收通过才继续。

```bash
cd "$HOME/ocp-test"
remove=(python3 "$HOME/skill/scripts/ocp-remove.py")
"${remove[@]}" plan
"${OCP[@]}" stop "${TARGET[@]}"
```

核实两个 SQL 入口均停止服务。执行 `"${remove[@]}" delete-ai`，核对 AI 集群的名称、ID 和删除范围，输入 `Y` 或 `y` 确认。等待删除任务成功、AI 原 ID 消失、LS 仍运行且关联明确为空、原数据目录清单和抽样回读一致。

再执行 `"${remove[@]}" delete-ls`，核对专用 LS 的名称、ID 和删除范围，输入 `Y` 或 `y` 确认。脚本先停止专用 LS。若原 LS 已变为 `DEPRECATED`，仅在详情和列表一致、全部原节点仍运行且关联明确为空时跳过停止。复核关联和对象清单后以非强制方式删除。执行 `"${remove[@]}" verify` 只读复验两个 ID、实际提交的任务、MetaDB、存储配置及原数据和日志目录。对照 `removal.json` 中的任务号、对象数量、清单和抽样摘要，另查业务备份。没有前台交互终端、直接回车、输入其他内容或中断都会取消本次操作。未知结果先查任务中心，禁止删除记录重试。

### 完整销毁

**不可恢复。** 仅用于 `ocp-lab.sh` 的四机独占站点，用户明确要求删除存储和全部桶内数据，且已排除外部使用方、冻结并发变更、在机外备份并验证恢复。保留 OCP、MetaDB、OBProxy、Agent、审计记录及独立备份。只要求删除 AI 或 LS、外部 S3、共享桶或已有站点均不使用此入口。

先按[四机联测命令](#四机联测命令)完成 `delete-ai`、`delete-ls` 和 `verify`。已用旧版普通卸载时，在原管理机沿用 `~/ocp-test` 下的 `verified.json`、`removal.json`、原凭据和 SSH 身份，先复验，勿重复发起删除。使用新包中的脚本逐条执行。

```bash
cd "$HOME/ocp-test"
remove=(python3 "$HOME/skill/scripts/ocp-remove.py")
"${remove[@]}" plan-destroy
```

只读核对原任务、两个资源 ID 已消失、MetaDB 正常、唯一的 `skillstore20` 存储 ID 和地址与工作机 3 一致、`credentialUsages` 明确为空。检查原目录清单和抽样回读、进程、数据目录和两端凭据。只允许 `skill-ocp-data/finaldb20/`、`skill-ocp-log/finalls20/`。额外桶、其他前缀的任意版本、未完成的分段上传或无法核实的依赖均阻止销毁。

核对预览中的存储 ID、路径、版本数和字节数后，再执行以下命令并单独输入一次 `Y` 或 `y`。

```bash
storage_id=$(python3 -c 'import json; print(json.load(open("verified.json"))["storage_id"])')
"${remove[@]}" destroy --delete-object-storage "$storage_id"
```

1. 重新核验并记录待处理步骤，按原 ID 注销 OCP 对象存储配置，全量回查确认消失。
2. 逐桶复查原服务和清单，清空全部对象及历史版本，验空后删除桶并回查。
3. 正常终止工作机 3 原 MinIO，清理专用 `/data/1/minio` 及两端 `~/ocp-test/minio.env`。复查管理站点只剩原 MetaDB、无 LS 和存储配置，核对 `removal.json` 中 `destroyed` 为真且无 `pending`。

若失败，报告最后成功步骤和剩余资源，已删数据无法回滚。存在 `pending` 时先查站点、原进程、桶和凭据的实际状态，禁止清除记录、重发删除或直接递归删除目录。销毁后不再运行要求存储仍存在的 `verify`。

### 已有站点

使用目标站点的 OCP 控制台。删除 AI 和专用 LS 时，分别在最终预览中核对站点、目标名称、ID 和删除范围，由操作人亲自提交。无法确认存储会保留时，立即停止。若该版本未提供对应操作或权限不足，停止并报告阻塞项。不要以移除接管、销毁 OBD 部署或手工删除目录代替集群删除。

### 删除前核对

- 记录站点、AI 集群与 LogService（LS）的名称、OCP 资源 ID、节点及存储前缀。四机联测可从管理机 `~/ocp-test/verified.json` 读取 `cluster_id` 和 `logservice_id`，再与现网核对。排除管理库 `metadb_id`。
- 在“集群”核实目标为 `DISTRIBUTED_SHARED_STORAGE`，在“组件 → Logservice”核实 LS 详情的 `associatedObClusters` 包含目标 AI 集群的 ID 和名称。保存关联证据，删除 AI 集群后关联会改变。若有其他使用方，保留共享 LS。无法确认归属时停止。
- 核对停机范围、数据丢失风险、备份及可恢复性、要保留的资源和删除授权。若 LS 共享，确认已有授权允许仅删除 AI 集群。排除并发变更，停止业务写入并排空连接。

### 按依赖顺序执行

1. **停止 AI 集群**。在“集群”打开已核实的目标，执行停止。等任务中心显示成功，再刷新详情确认已停止。已停止可跳过此步。
2. **删除 AI 集群**。再次核对删除预览中的对象、存储影响和授权范围，执行删除。等待任务完成，确认集群列表已无原 ID。若仍能查到或任务异常，到此停止。
3. **删除专用 LS**。在“组件 → Logservice”按原 ID 重新打开目标，确认关联列表明确为空、没有其他依赖且删除已获授权。关联字段缺失、尚未同步或出现新关联时保留 LS。按站点要求完成停止等前置操作后执行删除，等待任务成功。

每次提交后记录任务 ID，核对目标、操作及全部子任务。遇到超时、失败、跳过或回滚，先查任务中心和当前资源，禁止盲目重发。中途恢复时，凭原始关联记录和已完成的任务定位剩余资源，不按名称猜测 LS。

### 验证两者已移除

1. 在任务中心核实两次删除及实际执行的停止任务均成功。可只读查看 `GET /api/v2/tasks/instances/{id}`，核对主任务与子任务的操作和结果，首次正常执行应为 `EXECUTE` 和 `SUCCESSFUL`。
2. 使用在该站点有完整可见权限的账号，清除过滤条件，分别刷新集群和 LogService 列表，按原 ID 查找。通过 API 复核时，分别读取 `GET /api/v2/ob/clusters` 和 `GET /api/v2/ob/logservice/clusters`，从 `?page=1&size=100` 读到 `page.totalPages`，核对去重后的 ID 数与 `page.totalElements` 一致。单次详情 404、查询错误或仅查看首页均不足以判定删除成功。
3. 仅当删除任务均成功且两个 ID 在各自完整列表中都不存在时，报告“两者已移除”。记录站点、资源 ID、任务 ID、复核时间和保留资源。若共享 LS 仍在，明确报告“AI 集群已删除，LS 保留”及原因。证据不全时逐项标明待核实。

上述验收范围为 OCP 管理的两个集群。另行只读核对桶、备份和主机残留。默认保留 OCP、MetaDB、Agent、对象存储及备份，不自动清理。
