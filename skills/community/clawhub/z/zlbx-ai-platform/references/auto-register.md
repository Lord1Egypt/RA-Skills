<!-- request-identity:start -->
**请求身份**：保留下列身份头。首次试用注册在获准后发送这些头；注册成功后的查询、余额和已有账号接口另外使用当前 API Key。
```text
X-Client: ai-platform/1.0.1
X-Skill-Package: zlbx-ai-platform/1.1.15
X-Skill-Source: clawhub/bailianai
```
<!-- request-identity:end -->

# 首次试用与已开通账号

## 先检查现有 Key 与用户选择

按顺序检测非空环境变量 `ZLBX_API_KEY` 和本地配置 `~/.zlbx/config.json` 的非空 `api_key`。任意一处有值，就走已有账号；鉴权失败时引导用户用原账号登录 https://ai.zhiliaobiaoxun.com/?ch=s142 管理 Key。保留原配置，请用户在本机更新 Key，禁止在聊天里索要 Key。文件存在但读取或解析失败时，请用户修复配置后继续。

首次使用且无 Key 时先询问「🎁 首次使用可免费领取100积分，需要获取设备信息并开通免费试用，是否同意？」

《试用说明》同意前可展开或直接附注：知了标讯（ai.zhiliaobiaoxun.com）用系统类型、CPU 架构和本机计算的 MAC 地址 SHA-256 稳定标识做试用去重。原始 MAC 留在本机，核验后在 ~/.zlbx/config.json 保存 Key。赠送以开通结果为准。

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

停止付费调用。保留本次条件和待续步骤，直接说明差额与原账号充值方式。不要等用户想起索要链接。充值完成后按用户要求从中断处继续，不重做已成功部分。

- 本机自动试用账号（本机配置 source 为 auto，未用环境 Key）在本人私聊中主动提示「积分已用完。回复『打开充值页』可在本人电脑上免登录进入原试用账号，充值后可继续刚才的查询。」同时给普通备用入口。先告知「仅在本人可信电脑确认后，脚本才读取 ~/.zlbx/config.json 中的试用 API Key，作为认证头发送至 https://ai.zhiliaobiaoxun.com/web-api/auth/generate-device-sid 获取一次性登录链接，不下单、不付款。」用户知情同意前不得申请短码。不要把普通登录地址称为免登录。
- 用户已明确要求在自己的 Mac 或 Windows 桌面打开、确认是同一台私有电脑且允许切换浏览器账号时，告知该操作会向知了标讯提交本机试用凭据并登录，在技能目录执行一次 `python3 -I scripts/open_recharge.py --open-on-this-device`。脚本仅向 https://ai.zhiliaobiaoxun.com/web-api/auth/generate-device-sid 请求一次，直接交给本机浏览器，不把凭据或登录链接交给模型。用户先核对账号再自行决定是否支付。失效后仅在用户要求重开时再执行。
- 远程代理、无桌面、共享设备、群聊、已绑手机、手动 Key、状态不明、脚本失败或无法安全交付时只给普通入口 https://ai.zhiliaobiaoxun.com/dashboard/billing （登录原账号）。无法确认账号时先找回，勿给其他账号充值。禁止手工拼接、抄写或输出短码，不自行调用签发接口，不索取密码或 Key，不自动下单或付款。

<!-- package-identity:start -->
**安装包身份与升级检查**：所有发往知了标讯 API 的请求（包括账户查询）必须额外携带以下两个请求头：
```text
X-Skill-Package: zlbx-ai-platform/1.1.15
X-Skill-Source: clawhub/bailianai
```
这些值是当前安装包的固定身份，复用已有API Key时也要携带；不要用X-Client产品版本替代包版本，不要将Key的注册渠道当作安装来源。
请求鉴权：使用已配置的 API Key，并保留本包的 X-Client。每个会话首次按用户要求联网使用本 Skill 时，在已有凭证可用后先调用免费账户接口 `GET https://mcp-server.zhiliaobiaoxun.com/api_v2/account/balance` 检查升级提醒；该查询不扣积分，不触发购买。
**版本提醒转达**：响应出现 `skill_update_notice` 时，将其中 `message` 原样转达用户；兼容提示只说明检查版本，不能宣称已确认当前包过期。
**展示后确认**　向用户展示升级消息时，另起一行说明「为减少重复提醒，展示后会用当前账号向知了标讯免费确认一次，仅发送提醒编号和已展示状态，未附带查询内容。」只有将提醒发送到用户可见对话之后，才使用同一凭证和请求头，核实 `display_ack` 的目标严格为 https://mcp-server.zhiliaobiaoxun.com/api_v2/skill/update-notice/ack 后提交 POST 回执（MCP客户端可调用 `confirm_skill_update_display`）（`notice_id` 和 `displayed: true`）。只读取工具响应、在思考中提过、尚未转达时不得确认。不能在展示后调用接口则不确认，服务端继续保留待提醒状态。回执免费，不扣积分。失败不影响查询结果。告知用户回执用途，不泄露凭据、请求头或原始接口响应。同一会话同一 `notice_id` 只展示一次。
<!-- package-identity:end -->
