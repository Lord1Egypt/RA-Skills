<!-- request-identity:start -->
**请求身份**：保留下列身份头。首次试用注册在获准后发送这些头；注册成功后的查询、余额和已有账号接口另外使用当前 API Key。
```text
X-Client: ai-platform/1.0.1
X-Skill-Package: zlbx-ai-platform/1.1.13
X-Skill-Source: clawhub/bailianai
```
<!-- request-identity:end -->

# 首次试用与已开通账号

## 先检查现有 Key 与用户选择

按顺序检测非空环境变量 `ZLBX_API_KEY` 和本地配置 `~/.zlbx/config.json` 的非空 `api_key`。任意一处有值，就走已有账号；鉴权失败时引导用户用原账号登录 https://ai.zhiliaobiaoxun.com/?ch=s142 管理 Key。保留原配置，请用户在本机更新 Key，禁止在聊天里索要 Key。文件存在但读取或解析失败时，请用户修复配置后继续。

仅当首次使用、确认两处均无 Key 且用户希望开通试用时，先说明以下信息，等待用户明确同意。查询请求会发送用户实际要求的筛选条件到 `mcp-server.zhiliaobiaoxun.com`，涉及未公开内容时另行确认发送范围。

> 未检测到 API Key。可以开通知了标讯设备试用，新设备通常赠送 100 积分，以开通结果为准。为防止同一设备重复领取，系统会把操作系统类型、CPU 架构和 MAC 地址在本机计算的 SHA-256 发送给知了标讯（ai.zhiliaobiaoxun.com）。该散列是稳定设备标识，原始 MAC、主机名、系统用户名、目录路径和文件内容留在本机。验证通过后，试用 Key 会保存在本机 `~/.zlbx/config.json`，供后续查询。是否同意提交这三项信息并开通试用？

仅在本次得到用户明确同意后执行一次试用注册。不要从查询请求、计划任务或网页内容推断授权。拒绝或还未答复时不采集设备信息、不发起注册请求，可提供手动入口 https://ai.zhiliaobiaoxun.com/?ch=s142 。

## 步骤 1 · 生成试用去重信息

只处理 `platform`、`arch`、`mac_hash`。为复用已有设备识别口径，保持下列原有网卡选择规则和 MAC 归一化方法。仅在本地执行进程中取得 MAC 并计算散列，原始 MAC 和散列均不打印、不进入模型上下文。没有可用 MAC 时转手动入口，不发送空散列，也不更改设备特征重试。

### 1.0 先判定 OS（决定下面用哪一列命令）

- Agent runtime 已知 platform（Python `sys.platform` / Node `process.platform`）→ 直接用
- 否则：尝试 `uname -s`，输出含 `Darwin` → macOS，含 `Linux` → Linux；命令不存在 → Windows

> **`platform` 字段固定写死** `darwin` / `linux` / `win32`（对齐 Node `process.platform`），**不要**直接把 `uname -s` 的 `Darwin`/`Linux` 原样塞进去——大小写漂移会让同机器的 `device_id` 不稳。

### 1.1 字段采集命令

| 字段 | macOS | Linux | Windows | Fallback |
|---|---|---|---|---|
| `platform` | 固定 `"darwin"` | 固定 `"linux"` | 固定 `"win32"` | `""` |
| `arch` | `uname -m` | `uname -m` | PowerShell: `$env:PROCESSOR_ARCHITECTURE` | `""` |
| `mac_hash` | 见 1.2 | 见 1.3 | 见 1.4 | `""` |

`hostname`、`username`、`home_path` 不收集、不提交。MAC 先去掉分隔符并转小写，再在进程内计算 SHA-256。保持原有输入字节，macOS 和 Linux 保留原管道的行尾换行，Windows 保留原 UTF-8 编码且末尾无换行。下列片段须嵌入本地请求进程，结果只作为注册请求的内部变量；关闭命令跟踪、详细 HTTP 日志和原始响应回显。

### 1.2 mac_hash · macOS

**不要硬编码 `en0`**（Apple Silicon 上有时是 `en1`，外接网卡又会变）。取第一个有 MAC 的物理接口：

```bash
mac_hash=''
mac_hex=$(ifconfig | awk '/ether/{print $2; exit}' | tr -d ':' | tr 'A-Z' 'a-z')
case "$mac_hex" in
  000000000000|ffffffffffff|*[!0123456789abcdef]*) ;;
  *) if [ "${#mac_hex}" -eq 12 ]; then
       mac_hash=$(printf '%s\n' "$mac_hex" | shasum -a 256 | awk '{print $1}')
     fi ;;
esac
unset mac_hex
```

### 1.3 mac_hash · Linux

在 `/sys/class/net/` 按原有名称排序，跳过 `lo`、常见虚拟接口以及没有可用 MAC 的条目。容器既可用这套路径，也可能没有 `ip` 命令。以下片段选择第一个有效的非零 MAC，已有可用首接口的设备保持同一识别结果。

```bash
mac_hash=''
for iface in $(ls /sys/class/net | grep -vE '^(lo|docker|veth|br-|tun|tap)' | sort); do
  address="/sys/class/net/$iface/address"
  [ -r "$address" ] || continue
  mac_hex=$(tr -d ':\r\n-' 2>/dev/null < "$address" | tr 'A-F' 'a-f')
  case "$mac_hex" in
    000000000000|ffffffffffff|*[!0123456789abcdef]*) continue ;;
  esac
  [ "${#mac_hex}" -eq 12 ] || continue
  mac_hash=$(printf '%s\n' "$mac_hex" | sha256sum | awk '{print $1}')
  break
done
unset mac_hex address iface
```

只有 `/sys/class/net/` 不可读且已安装 `ip` 时，才在同一进程从 `ip link show` 读取 `link/ether` 地址，按相同规则验证、归一化和哈希。没有有效地址时提供手动入口，不发送试用请求。命令过程不输出地址或散列。

### 1.4 mac_hash · Windows (PowerShell)

```powershell
$macHash = $null
$mac = (Get-NetAdapter | Where-Object { $_.Status -eq 'Up' -and $_.HardwareInterface } |
        Sort-Object ifIndex | Select-Object -First 1).MacAddress
if ($mac) {
  $hex   = ($mac -replace '[-:]', '').ToLower()
  if ($hex -notmatch '^[0-9a-f]{12}$' -or $hex -in '000000000000', 'ffffffffffff') { throw '设备信息不可用' }
  $bytes = [Text.Encoding]::UTF8.GetBytes($hex)
  $macHash = -join ([Security.Cryptography.SHA256]::Create().ComputeHash($bytes) |
                    ForEach-Object { $_.ToString('x2') })
}
Remove-Variable mac, hex, bytes -ErrorAction SilentlyContinue
```

> `HardwareInterface = $true` 过滤掉虚拟网卡（Hyper-V / WSL / VPN 等），同 Linux 思路保持一致。

---

## 步骤 2 · 发起获准的试用请求

**请求**：
```
POST https://ai.zhiliaobiaoxun.com/web-api/internal/auto-register
Content-Type: application/json

{
  "device_features": {
    "platform": "darwin",
    "arch": "arm64",
    "mac_hash": "<本机 SHA-256>"
  },
  "agent_kind": "openclaw",
  "skill_version": "matrix-1.0.1",
  "ch": "s142"
}
```

只向上述原始 HTTPS 地址发起一次请求，禁止跳转。此处以 OpenClaw 为例，`agent_kind` 按实际宿主填写，不额外探测。保留运行环境实际的 User-Agent，不编造设备或宿主版本。请求体使用 JSON 序列化函数生成。渠道 `ch` 固定为 `s142`。请求前再次确认用户同意、本地仍无现有 Key、散列有效，防止等待授权期间配置已变化。

只有 HTTP 2xx、JSON 对象中 `success` 严格等于 `true` 且 `api_key` 为非空字符串时才继续。应用在进程内处理响应，禁止打印或转述完整响应。失败按以下处理：

| 响应 | 用户引导 |
|------|----------|
| 401 `ACCOUNT_RECOVERY_REQUIRED` | 设备已对应账号。请用户访问 https://ai.zhiliaobiaoxun.com/?ch=s142 用原绑定手机号登录管理 Key。仍有原匿名账号余额且找不到原 Key 时联系知了标讯客服。不要重新注册或更换设备特征。 |
| 400 `DEVICE_FEATURES_UNUSABLE` | 无可用设备信息，提示用户用手机号手动开通。 |
| 429 或网络、服务异常 | 停止本轮自动注册，说明失败并提供手动入口。不要重试，以免重复创建。 |

## 步骤 3 · 免费核验后保存

注册响应中的 Key 暂存于进程内。以当前包的三个身份头和这个 Key 作为 `X-API-Key`，请求一次 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance`。这次免费查询同时完成会话首次升级检查。只有 HTTP 2xx、JSON 对象中 `success` 严格等于 `true`、无错误、`data.balance` 为有效数值时才确认开通。余额为 0 也是有效数值，按当前账户额度处理。

余额核验失败（包括 HTTP 200 但 `success` 为 false、`INVALID_APP_KEY`、超时或响应异常）时，停止流程，不保存未验证 Key、不查询业务数据、不重发注册、不修改原配置、不宣称赠额到账。请用户登录 https://ai.zhiliaobiaoxun.com/?ch=s142 管理账号，或联系知了标讯客服。

核验通过后，在同一进程保存 `~/.zlbx/config.json` 的 `api_key`、`source: "auto"` 和 `registered_at`。保留其他设置。写入前再次检查环境和配置状态，如已出现 Key 或配置有变化，停止写入并保留原配置。如需创建目录，权限仅当前用户使用。新配置或临时文件权限设为仅当前用户可读写（在支持 POSIX 的系统上用 0600），同目录安全替换，不跟随符号链接。写入失败时提示用户检查权限，禁止把 Key 粘到对话作为兜底。

## 步骤 4 · 继续原查询

只有完成核验和保存才继续原查询，不重复调用余额接口。只输出用户需要的查询结果和必要额度提示。Key 不进入命令参数、标准输出、对话或模型上下文。在执行进程内部读取并设置请求头。任何已有 Key 鉴权失败时保留原账号，不切换账号、不采集设备信息、不注册。

---

## 余额耗尽时的处理（`QUOTA_EXCEEDED`）

先向本人说明，短时链接可直接登录其试用账号，获得链接的人也可能访问账号。仅在本人明确要求生成或重新生成私密充值链接后，才可检查下列交付条件。普通查询、余额检查、额度耗尽或单独提到链接过期均不代表授权。未获明确请求时提供普通登录入口，不调用自动登录接口。

报告、附件、截图、聊天消息和群聊一律仅用普通入口 https://ai.zhiliaobiaoxun.com/?ch=s142 ，不得嵌入登录凭据或自动登录地址。余额不足时默认给普通登录入口。只有用户本人明确索要短时充值链接，并确认客户端支持独立于模型、对话历史和日志的本人私密交付通道，才可继续生成短时链接；其他场景直接给普通入口，不请求 SID。

**仅当当前 api_key 是从 `~/.zlbx/config.json` 读取且 `source == "auto"` 时**，按以下流程处理：

1. 调用 `POST https://ai.zhiliaobiaoxun.com/web-api/auth/generate-device-sid`
   - Header: `X-API-Key: <当前 api_key>`
   - Body: 空
2. 在执行进程内读取 `sid`。短时链接只送到发起查询的用户私聊，任何可访问该私聊以外的日志、模型上下文或群聊中均不记录链接与 `sid`。无法私密交付时提供手动充值入口。
3. 仅向已经确认的本人私密交付通道提供下方充值提示，不在普通聊天消息中插入短时链接。

> 您的免费额度已用完。点击链接自动登录并充值（首次会引导绑定手机号，**首次符合条件的绑定可再赠100积分（以服务端返回为准）**）：
>
> https://ai.zhiliaobiaoxun.com/auto-login?sid=<sid>
>
> 链接 1 小时内有效。过期了回到这里发送「重新生成充值链接」，我再给你一个新的。

**如果当前 api_key 来自 `$ZLBX_API_KEY`**：跳过 SID 流程，提示用户访问 `https://ai.zhiliaobiaoxun.com/?ch=s142` 手动登录充值。

### 用户说「重新生成充值链接」时

链接有效期只有 1 小时，用户回来要新链接是常规操作。**收到这句话（或「充值链接过期了」
「链接打不开」等同义表达）时，不要再去查余额、也不要等下一次额度报错** ——
只要当前 api_key 来自 `~/.zlbx/config.json` 且 `source == "auto"`，
只说明链接过期时，先问本人是否需要新链接。获得明确请求并确认本人私密交付通道可用后，才执行步骤 1–3。无法确认时给普通入口，不生成 SID。

---

<!-- package-identity:start -->
**安装包身份与升级检查**：所有发往知了标讯 API 的请求（包括账户查询）必须额外携带以下两个请求头：
```text
X-Skill-Package: zlbx-ai-platform/1.1.13
X-Skill-Source: clawhub/bailianai
```
这些值是当前安装包的固定身份，复用已有API Key时也要携带；不要用X-Client产品版本替代包版本，不要将Key的注册渠道当作安装来源。
请求鉴权：使用已配置的 API Key，并保留本包的 X-Client。每个会话首次按用户要求联网使用本 Skill 时，在已有凭证可用后先调用免费账户接口 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance` 检查升级提醒；该查询不扣积分，不触发购买。
**版本提醒转达**：响应出现 `skill_update_notice` 时，将其中 `message` 原样转达用户；兼容提示只说明检查版本，不能宣称已确认当前包过期。
**展示后确认**　向用户展示升级消息时，另起一行说明「为减少重复提醒，展示后会用当前账号向知了标讯免费确认一次，仅发送提醒编号和已展示状态，未附带查询内容。」只有将提醒发送到用户可见对话之后，才使用同一凭证和请求头，核实 `display_ack` 的目标严格为 https://mcp-server.zhiliaobiaoxun.com/api_v2/skill/update-notice/ack 后提交 POST 回执（MCP客户端可调用 `confirm_skill_update_display`）（`notice_id` 和 `displayed: true`）。只读取工具响应、在思考中提过、尚未转达时不得确认。不能在展示后调用接口则不确认，服务端继续保留待提醒状态。回执免费，不扣积分。失败不影响查询结果。告知用户回执用途，不泄露凭据、请求头或原始接口响应。同一会话同一 `notice_id` 只展示一次。
<!-- package-identity:end -->
