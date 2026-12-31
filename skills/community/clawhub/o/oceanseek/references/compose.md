# Docker Compose 部署与启停

## 准备和安装

先按 releases.md 取得本次版本的本地 YAML、说明和校验材料。历史发布包是包含初始化脚本的单 YAML；源码目录的 Compose 可能引用外部脚本，不能用源码文件冒充自包含发布包。

已有项目先检查 `docker compose ls`、容器 labels、原始文件和部署记录。选择独立目录不保证新实例独立，因为 YAML 可能声明固定 `name`；第二套实例必须独立项目名、端口、网段、存储身份。

## 整套服务的内存预算

只对本版 [files.lock](../scripts/single_lab/files.lock) 校验通过的 OceanSeek 4.6.3.1 单文件包和新卷使用。已有项目按部署记录复用原文件、项目名、环境和顺序，跳过生成步骤。更新 Skill 不会给旧卷自动调参，旧版联测实例继续使用安装时的 Skill。

先按[前置检查](preflight.md)核定可分配的整数 GiB。用户明确给出部署预算时照用，例如“部署一个 20G 的”就使用 `--memory 20G`。只说“机器有 20G”时走自动选择。未指定时，可分配量 ≥23 GiB 选 23 GiB，6 至不足 23 GiB 选 6 GiB。预算低于 6 GiB 或资源不足时停止并报告差额。下表单位均为 MiB，括号内是引擎的 `MEMORY_LIMIT` 设置，计算总预算时只加各容器的上限。

| 总预算 | Observer | 每个 LogService，共 3 个 | MinIO | 监控、网络和初始化等合计 |
| --- | --- | --- | --- | --- |
| 6 GiB | 3328（4096） | 576（512） | 640 | 448 |
| 8 GiB | 4352（4096） | 832（768） | 768 | 576 |
| 12 GiB | 6144（5120） | 1408（1280） | 1024 | 896 |
| 20 GiB | 10240（8704） | 2432（2176） | 2048 | 896 |
| 23 GiB | 11776（10048） | 2816（2512） | 2432 | 896 |
| 12 GiB 起每增加 1 GiB | +512（+448） | +128（+112） | +128 | 不变 |

低于 23 GiB 时，按 [Skill 交付要求](../SKILL.md#交付结果)在最终答复中明确说明仅供短时 SQL 验证，禁止压测、性能测试和生产使用，给出扩容方式和标准配置。6 和 7 GiB 需额外说明 Observer 的 4 GiB 内部下限和容器内存风险。

镜像站本版默认数据文件初始 10G、步长 4G、上限 38G。数据文件上限不会在首装时一次性分配，也不会为 MinIO 留出空间。MinIO 的限额针对内存。桶和卷的磁盘容量单独检查。表中预算是 14 个容器的内存上限之和，未计 Docker 守护进程、系统和其他应用。

在目标机用 Bash 执行。由 Agent 设置 Skill 绝对路径 `SKILL_DIR`、新实例目录 `DEPLOY_DIR`、项目名 `PROJECT`、实际可分配的整数 `AVAILABLE_GIB`。仅用户明确指定预算时设置 `BUDGET`，否则置空。远程操作时可将 Skill 内的 `memory.py` 放在远端私有临时目录并调整 `MEM`，无需从发布站下载脚本。校验材料后，在首装目录准备回环监听的环境文件，见下文。选用 6 GiB 或 Docker 只有 2 个可用 CPU 时，在同一环境文件中加入 `OBSERVER_CPUS=2`。仅新装执行以下生成步骤。

```bash
set -euo pipefail
cd "$DEPLOY_DIR"
MEM="$SKILL_DIR/scripts/single_lab/memory.py"
args=(--available "${AVAILABLE_GIB:?需要目标机可分配的整数 GiB}")
if [[ -n ${BUDGET:-} ]]; then args+=(--memory "$BUDGET"); fi
python3 "$MEM" "${args[@]}"
```

## 启动与检查

新装使用以下命令前缀。若需要 sudo，将它放在数组开头。已有项目改用记录中的完整前缀，只有采用本版预算的实例才执行内存校验。

```bash
cd "$DEPLOY_DIR" || exit 1
COMPOSE=(docker compose -p "$PROJECT" -f compose.yaml -f compose.memory.yaml)
# 有环境文件/覆盖文件时，按实际安装顺序追加，后续一直使用这个数组：
# COMPOSE+=(--env-file custom.env -f compose.custom.yaml)
"${COMPOSE[@]}" config --quiet
"${COMPOSE[@]}" config --format json | python3 "$MEM" --check-model
sha256sum compose.yaml compose.memory.yaml
"${COMPOSE[@]}" config --services
"${COMPOSE[@]}" config --images
```

记录总预算、两个文件的摘要和命令前缀。后续拉取、启动、停机和恢复始终加载相同的文件。启动后用 `docker inspect` 复核各容器的 `HostConfig.Memory`，检查三份 LogService、MinIO、SQL 写入和重连回读。

**ARM64 新装。** 先看发布包的平台支持说明。已验公开单文件包把服务平台固定为 `linux/amd64`，其中 MariaDB 10.5 客户端镜像实测也只有 amd64。需要在 ARM64 做兼容部署时，保留原文件，在独立覆盖文件中为最终配置的所有服务指定 `platform: linux/arm64` 和对应平台镜像摘要。用兼容的公开 ARM64 MariaDB 客户端镜像覆盖共享该镜像的 `credentials-init`、`cluster-network` 和 `observer-bootstrap`。本轮使用官方 MariaDB 10.11 镜像，验证了 Bash、sleep、mariadb 和发布包原有初始化脚本。根据选定包复核服务名和脚本接口，先检查最终渲染，再验收引导、SQL、对象存储和停启回读。见 [实测基线](compatibility.md#arm64-实机验收)。

**首次启动前确定访问范围。** 公开单文件包默认把 SQL 和 obshell 发布在所有 IPv4 接口，引导过程中才设置 root 密码。新装默认先在本项目实际加载的 env 中设置 `OBSERVER_SQL_BIND_ADDRESS=127.0.0.1` 和 `OBSHELL_BIND_ADDRESS=127.0.0.1`。保留其余配置与覆盖文件。远程访问先使用 SSH 隧道；指定开放入口时先落实允许的来源和防火墙规则。已有实例沿用其授权入口。

以下是该包回环首装的 Bash 检查。按最终配置核对所有发布端口，包括 overlay 增加的映射。需要不同入口时，先核对经授权的地址、端口及访问控制。检查通过后才启动。

```bash
set -o pipefail
"${COMPOSE[@]}" config --format json | python3 -c '
import json, sys
ports = [p for s in json.load(sys.stdin)["services"].values() for p in s.get("ports", [])]
if not {2881, 2886}.issubset({int(p["target"]) for p in ports}):
    sys.exit("缺少预期的 SQL 或 obshell 映射")
if any(p.get("host_ip") not in ("127.0.0.1", "::1") for p in ports):
    sys.exit("存在未经确认的非回环映射")
' && "${COMPOSE[@]}" up -d
```

确认启动成功，按实际服务名跟踪引导进度。

```bash
"${COMPOSE[@]}" logs --tail=100 -f observer-bootstrap
```

`observer-bootstrap` 名称适用于已核对过的基线；新版本先确认服务名。不需要的环境文件不能随意新建空文件覆盖已有配置。完整 `config` 可能展开敏感项，只保存到私有文件，不粘贴到报告。配置解析通过不等于端口、资源、镜像和存储检查通过。

成功后验证：

```bash
"${COMPOSE[@]}" ps -a
# 使用本版预算的新装实例执行此项，按实际 Docker 权限添加 sudo
mapfile -t containers < <("${COMPOSE[@]}" ps -aq)
docker inspect -f '{{index .Config.Labels "com.docker.compose.service"}} {{.HostConfig.Memory}}' \
  "${containers[@]}" | python3 "$MEM" --check-limits
"${COMPOSE[@]}" logs --tail=100 observer-bootstrap
mysql --protocol=TCP -h "$SQL_HOST" -P "$SQL_PORT" -u 'root@sys' -p
```

一次性初始化容器 Exited(0) 是正常结果；常驻服务按定义检查 Running/Health 状态。先执行 `SELECT 1; SELECT VERSION();`，新装的独立验证环境再执行 operations.md 的事务读写验证。`Ctrl+C` 退出日志跟踪不会停止后台容器。

需要延长初始化时，先从 `ps -a` 找到最早失败的服务。公开单文件包的 `BOOTSTRAP_TIMEOUT=60m` 用于 `observer-bootstrap`。将它写入本项目实际使用的环境文件后，核对 `config --format json` 中该服务的 `entrypoint`，以及新建容器实际使用的入口。若 Observer 初始化器仍为 Created，且前置 LogService 已报 `create_lm_stream` 或创建副本 RPC 超时，应查三个 LogService 的首次请求、返回和本地完成时间。延长 Observer 等待对该 RPC 无效。

## 入口和凭据

- Compose 基线没有 ODP，SQL 直连 Observer。以本次映射为准，不输出旧机器地址。在「入口与凭据」中按[交付要求](../SKILL.md#交付结果)输出完整登录命令，如 `mysql -h127.0.0.1 -P32881 -uroot@sys -p`。
- obshell 使用自己的实际 HTTP/HTTPS 入口；历史基线 SQL 用户为 `root@sys`，obshell 登录用户为 `root`，使用同一个数据库密码。
- 初始凭据由初始化服务写入凭据卷。已授权验收时，可在目标机通过不回显的安全通道读取凭据，直接供客户端使用或写入仅当前执行身份可读的临时客户端配置（权限 0600），用后清理；不把密码放进命令参数、日志、环境转储或工具输出。缺少安全通道时，由用户在私有终端完成认证验证。无论验收方式如何，成功后都要按[交付要求](../SKILL.md#交付结果)给出命令。
- 基线允许从运行中的 Observer 读取 `/run/secrets/ob_root_password`。这只是保存的初始凭据，不会反映手工 SQL 改密。取不到时先检查项目/容器/挂载，不重新生成密码。
- 用本次项目的 `"${COMPOSE[@]}" ps --format '{{.Name}}' observer` 核对运行中的容器名。只需确认路径时用 `test -r` 和 `test -s`，不要回显文件。将下例的容器名换成实际值，沿用该部署的 Docker context 和权限，在最终答复中展示给用户自行执行。若有多个候选或挂载不符，先核对实例。
- MinIO API 和 Web Console 是不同端口；SSH 隧道使用主机 SSH 账号，网页使用 MinIO 账号。按实际容器 IP/入口生成 loopback 隧道，不固定历史容器网段。外部对象存储使用供应商控制台。
- 监控默认可能只在容器网络内；使用**同版实际提供的**监控端口 overlay，确认默认 loopback。监控端口映射本身不提供认证。

按执行命令的终端选择一条取密命令。通过 SSH 登录 Linux 主机后使用 Linux 示例。

**Linux / macOS**

```bash
docker exec oceanseek-observer-1 cat /run/secrets/ob_root_password && echo
```

**Windows PowerShell**

```powershell
docker exec oceanseek-observer-1 cat /run/secrets/ob_root_password; if ($LASTEXITCODE -eq 0) { Write-Host }
```

**Windows Git Bash** 调用 docker.exe 时，针对当前命令排除容器内的路径转换。

```bash
MSYS2_ARG_CONV_EXCL='/run/secrets/' docker exec oceanseek-observer-1 cat /run/secrets/ob_root_password && echo
```

## 停止、恢复和配置变更

通过 single-lab.py 安装的测试机可直接使用[运维命令](lab-ops.md)进行单节点维护、整套启停、保卷重建、故障和恢复演练。

确认目标及停机影响已在授权内，分别选择要执行的命令：

```bash
"${COMPOSE[@]}" stop -t 120
# 保留相同配置与项目恢复：
"${COMPOSE[@]}" up -d
```

移除业务容器使用[联测运维](lab-ops.md)的 `detach`，卸载使用 `uninstall`。每次操作都需输入一次 `Y` 或 `y` 确认，保留 MinIO、原网络、凭据和对象存储卷。用户明确要求删除专用 MinIO 和两个桶的全部数据时，按[完整销毁](lab-ops.md#完整销毁)操作。禁止整项目 down 或 volume prune。重启不代表应用新 YAML/env，配置变更要渲染检查后使用 `up -d`。

运行中重启数据库或 LogService 要先评估服务和 quorum，单次只处理一个受支持的成员并等待恢复；不要把一次性批量重启三份 LogService当常规在线维护。整套已授权停机使用 stop，停止宽限期取包的要求。基线 LogService 是有界停止，不能声称其原生优雅退出已修复。

单成员停启后，用当前包支持的控制接口确认所有成员重新正常。核对过的 LogService 1.3.3 和 1.3.4 提供 `ls_ctrl show ln`，可按节点 ID 核对状态 `Active`。再检查原 SQL 入口和应用读写。单机多个成员的演练仅覆盖进程级故障。

初始化失败先保留资源、状态和日志，修复最早根因后沿用原命令重试；不要靠换项目名、删除凭据/数据卷或缩短停止等待来“重试”。已有实例更换镜像/版本先读 lifecycle.md。

## 保留原卷升至标准模式

仅适用于本版 4.6.3.1 + LogService 1.3.4 单机专用测试环境。以下是 6 或 16 GiB 升至 23 GiB 的人工停机演练。已有卷中的 Observer 配置和各 LogService 的 `config.toml` 会保留原参数。只换覆盖文件并重建容器，进程仍可能沿用旧值。新装入口不负责升配。

### 停写和资源核对

1. 核对维护窗口、停机授权、备份和可恢复点，排空连接。用独立测试库写入 10,000 行并提交，再回滚一次插入和删除。用新连接按主键排序导出原行，保存行数和文件摘要。记录原 13 个命名卷及创建时间、3 个 LogService 成员 ID、引擎设置和当前配置。
2. 预估可分配量时，主机可用内存只加本次停机会释放的本项目匿名内存，按容器统计，不只看入口 PID。不要重复加文件缓存、进程 RSS 或容器上限。另核对虚拟机、父 cgroup、系统余量和磁盘。实际可用量不足时停止，不挤占其他项目资源。
3. 以下命令用于 `single-lab.py` 创建的原始联测项目，在目标机同一个 Bash 会话分步执行。将同版 Skill 完整目录设为 `SKILL_DIR`。其他 Compose 项目使用自己的原始命令前缀和部署记录，跳过联测专用清单步骤。

```bash
set -euo pipefail
umask 077
cd "$HOME/oceanseek-lab"
ops=(bash "${SKILL_DIR:?请设置同版 Skill 目录}/scripts/lab-ops.sh" compose)
"${ops[@]}" check
sha256sum --quiet -c SHA256SUMS
D=(sudo -n /usr/local/bin/docker --host unix:///var/run/docker.sock)
DC=("${D[@]}" compose -p oceanseek --env-file .env -f compose.yaml -f compose.memory.yaml)
saved=$(mktemp -d "$HOME/oceanseek-before.XXXXXXXX")
cp -p .env compose.yaml compose.memory.yaml SHA256SUMS "$saved/"
echo "$saved"
"${DC[@]}" stop -t 120
```

### 调整并验收

停稳后复测可分配的整数 GiB，设置 `AVAILABLE_GIB`。此时不能再加已释放的匿名内存。原父组若限 6 GiB，需先按授权提高到至少 23 GiB。目标机至少 3 个可用 CPU 且确认原 `OBSERVER_CPUS=2` 仅来自 6 GiB 自动配置时，可移除该行以恢复默认 3 核配额。保留所有其他用户配置、原项目、凭据和数据卷。

```bash
python3 memory.py --available "${AVAILABLE_GIB:?请复核停机后的可用 GiB}" --memory 23G --output proposed.yaml
"${D[@]}" compose -p oceanseek --env-file .env -f compose.yaml -f proposed.yaml config --format json |
  python3 memory.py --output proposed.yaml --check-model
mv proposed.yaml compose.memory.yaml
"${DC[@]}" up -d --pull never
"${DC[@]}" ps -a
mapfile -t ids < <("${DC[@]}" ps -aq)
"${D[@]}" inspect -f '{{index .Config.Labels "com.docker.compose.service"}} {{.HostConfig.Memory}}' \
  "${ids[@]}" | python3 memory.py --check-limits
```

等待 9 个常驻服务正常、5 个初始化任务成功，核对原卷和数据。按[标准档表格](#整套服务的内存预算)检查容器上限，再读回进程设置。下列端口为本版默认管理端口。确认每个成员身份，依次操作，已达目标的成员跳过设置。每次必须看到成功响应和目标值后再继续。

```bash
# 分别使用 1/50052、2/50054、3/50056
i=1
port=50052
ctrl=("${DC[@]}" exec -T "logservice-$i" /home/admin/oblogservice/bin/ls_ctrl -H "127.0.0.1:$port")
"${ctrl[@]}" show parameter memory_limit --server-only
# 原值低于目标时才执行下一行
"${ctrl[@]}" set param memory_limit 2512MB --server-only
"${ctrl[@]}" show parameter memory_limit --server-only
```

连接 sys 租户，先执行查询。确认 `edit_level` 为 `DYNAMIC_EFFECTIVE` 且旧值低于目标，再执行变更并重复查询。Observer 应为 `10048M`，每个 LogService 应为 `2512MB`。

```sql
SELECT name, value, edit_level FROM oceanbase.GV$OB_PARAMETERS WHERE name='memory_limit';
ALTER SYSTEM SET memory_limit='10048M' SCOPE=BOTH;
```

再次用原前缀执行 `stop -t 120` 和 `up -d --pull never`。等服务就绪，复查容器上限、两个引擎的值、三个成员 ID 及 Active 状态、原卷和有序导出摘要。新表分别提交和回滚一行，重连后应只读到提交行。任何检查失败，保持停写并保存现场，按已验证的恢复方案处理。已调大引擎参数时，不得直接换回更低的容器上限。

### 同步联测实例的部署清单

仅对上述原始联测项目执行。变更尚未登记时，巡检会报 `Memory budget changed`。核对变更授权和验收记录后，只替换实例清单中原预算文件对应的一行，保留初装清单，不修改发布包摘要、`files.lock` 或 `images.lock`。其他文件摘要异常时停止操作并排查原因。

```bash
cmp SHA256SUMS "$saved/SHA256SUMS"
python3 - "$saved" <<'PY'
from pathlib import Path
from hashlib import sha256
from memory import verify
import sys
old = Path(sys.argv[1]) / 'compose.memory.yaml'
new = Path('compose.memory.yaml')
if verify(old) not in (6, 16) or verify(new) != 23:
    sys.exit('Unexpected Compose budgets')
def entry(path):
    return sha256(path.read_bytes()).hexdigest() + '  compose.memory.yaml\n'
text = Path('SHA256SUMS').read_text()
if text.count(entry(old)) != 1:
    sys.exit('Original budget digest mismatch')
with Path('SHA256SUMS.next').open('x') as out:
    out.write(text.replace(entry(old), entry(new)))
PY
sha256sum --quiet -c SHA256SUMS.next
mv SHA256SUMS.next SHA256SUMS
"${ops[@]}" check
```

巡检需回读初装事务并输出 `PASS compose check`。交付实际预算、参数、停机和回读结果及旧清单位置。通过短时验收不代表生产或长期负载能力已验证。
