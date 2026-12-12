---
name: codex-org-settings-fix
version: 1.0.0
description: "修复 Windows 上 ChatGPT / Codex 桌面端启动时弹「无法加载组织设置 / 应用已暂停」的问题。定位 CODEX_CLI_PATH 被第三方桥接程序 override 导致的 policy-read 协议失败，并完成可逆修复与验证。当用户遇到该弹窗、点重试无效、或怀疑是网络/杀软/需重装时使用。"
metadata:
  requires:
    bins: ["powershell"]
---

# Codex 桌面端「无法加载组织设置」修复

## 弹窗原文特征

```
窗口标题：Codex
主标题：无法加载组织设置
正文：应用已暂停，等待安全加载组织设置后才能恢复。网络连接、代理或防火墙可能导致无法访问。
     请检查网络连接并重试，或退出登录后使用其他账户。如果问题仍然存在，请联系你的 IT 管理员。
按钮：重试 / 退出登录 / 退出
```

**点「重试」永远无效**——因为断点在本地协议层，不在网络。

## 真因（先验假设，必须用日志证实）

`CODEX_CLI_PATH` 环境变量把桌面端 app-server 入口指向了第三方桥接程序（如 Marvis Bridge 的 `marvis-codex-bridge.exe`），而该 bridge **不实现 startup policy 读取协议**，导致 `phase=policy-read reason=protocol` 失败 → 应用暂停。

日志铁证（三要素齐全才可判定）：

```
windows_core_runtime_component_resolved ... executablePath=<第三方bridge.exe> runtimeSource=override
Desktop startup policy read failed attempt=1 phase=policy-read reason=protocol retrying=false
```

正常情况下应为 `runtimeSource=bundled`，指向 `...\WindowsApps\OpenAI.Codex_<版本>_x64__2p2nqsd0c76g0\app\resources\codex.exe`。

## 前置纪律

1. **先诊断后动手**，禁止一上来就删配置、重装、重置应用。
2. **改任何文件前先备份**，删整个文件夹 / 重置应用 / 清空回收站前必须停下问用户。
3. 每一步做完向用户汇报；不得静默批量变更。
4. 网络类结论必须实测，不能凭弹窗文案里的「网络、代理或防火墙」字样下判断。

## 步骤 1 清场进程

```powershell
Get-Process -Name "ChatGPT","ChatGPT Classic","codex","codex-windows-sandbox-service" -ErrorAction SilentlyContinue |
  ForEach-Object { Stop-Process -Id $_.Id -Force; "$($_.Name) PID=$($_.Id) 已结束" }
```

托盘图标随进程结束自动消失。`codex-windows-sandbox-service` 若无实例可跳过，不必强杀服务。

## 步骤 2 查日志定病因

日志目录（两处都要看，取最新）：

```
%LOCALAPPDATA%\Codex\Logs
%LOCALAPPDATA%\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\Codex\Logs
```

```powershell
Get-ChildItem "$env:LOCALAPPDATA\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\Codex\Logs" -Recurse -File -Filter *.log |
  Sort-Object LastWriteTime -Descending | Select-Object -First 3 FullName, Length, LastWriteTime

# 关键字检索
Select-String -Path <最新日志> -Pattern "duplicate key|invalid_config|source=override|policy-read|rename_staging|EPERM|NXDOMAIN|runtimeSource"
```

**把命中原文行照抄给用户**，不要概括。注意 `-4048` 可能是模型响应 ID 的字符巧合，需看上下文再判定，不能直接当作错误码。

同时注意：Codex 桌面端旧版日志也可能落在 `%USERPROFILE%\.codex\logs_2.sqlite`（SQLite，非文本）。

## 步骤 3 查环境变量

```powershell
'User','Machine','Process' | ForEach-Object {
  "$_ = " + [Environment]::GetEnvironmentVariable('CODEX_CLI_PATH', $_)
}
```

重点看 User 范围。Machine 通常为空，Process 是父进程环境块继承的快照，**不能代表持久值**。

## 步骤 4 查配置文件

`%USERPROFILE%\.codex\config.toml`，逐项核对：

| 检查项 | 判定 |
|---|---|
| `notify` 是否出现 ≥2 次 | 重复键会导致 invalid_config |
| 是否有 `approval_policy = "untrusted"` | 需删除该行 |
| `[desktop]` 下 `runCodexInWindowsSubsystemForLinux` | 为 true 需改 false |
| `[mcp_servers.node_repl.env]` 内是否有 `CODEX_CLI_PATH` | 有则一并删除 |

**注意**：文件不存在属正常（走默认配置）；但若存在 `.bak` 且整份为 0x00 空字节，说明备份已损坏，需告知用户但不要自行覆盖。

## 步骤 5 排除网络链路（必做，写进报告的排除项）

```powershell
# DNS + 端口连通
"chatgpt.com","api.openai.com","auth.openai.com" | ForEach-Object {
  $r = Test-NetConnection -ComputerName $_ -Port 443 -InformationLevel Quiet
  "$_ : 443=$r"
}
# WinINET 代理
Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" |
  Select-Object ProxyEnable, ProxyServer, AutoConfigURL
# WinHTTP 代理
netsh winhttp show proxy
# hosts 是否劫持 openai 域名
Select-String -Path "$env:SystemRoot\System32\drivers\etc\hosts" -Pattern "openai|chatgpt|oaistatic|oaiusercontent"
```

- `ProxyEnable=0` 而 `ProxyServer` 指向 `127.0.0.1:<port>` 属常见配置残留，代理未生效；
- 若代理客户端走 **TUN 模式**，即使 `ProxyEnable=0` 流量也被全局接管，需实际测试该端口能否正常访问 chatgpt.com。

## 步骤 6 修复（只做命中的项，逐项授权）

### 6.1 备份（先做，不可跳过）

```powershell
$bak = "<temp 目录>\codex_fix_backup.txt"
"# 备份时间: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Out-File $bak -Encoding utf8
'User','Machine','Process' | ForEach-Object {
  "CODEX_CLI_PATH[$_] = " + [Environment]::GetEnvironmentVariable('CODEX_CLI_PATH', $_)
} | Out-File $bak -Append -Encoding utf8
```

### 6.2 删除 override 变量

```powershell
[Environment]::SetEnvironmentVariable('CODEX_CLI_PATH', $null, 'User')
# 复核
[Environment]::GetEnvironmentVariable('CODEX_CLI_PATH','User')   # 应为空
Test-Path 'HKCU:\Environment' -PathType Container
(Get-ItemProperty 'HKCU:\Environment' -Name CODEX_CLI_PATH -ErrorAction SilentlyContinue)
```

### 6.3 若变量会被开机自启程序写回，临时禁用该自启（可逆）

以 Marvis 为例，`HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run` 写入 12 字节禁用标记，**不删除 Run 条目**：

```powershell
Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run' `
  -Name 'Marvis' -Value ([byte[]](3,0,0,0,0,0,0,0,0,0,0,0)) -Type Binary
```

### 6.4 刷新环境块（关键，很多人漏这一步）

用户级环境变量改完后，已运行的 `explorer.exe` 仍持有旧环境块，新启动的应用会继承旧值：

```powershell
Stop-Process -Name explorer -Force
Start-Sleep -Seconds 5
if (-not (Get-Process -Name explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
```

也可选择重启整机。验证是否生效：新开 PowerShell 查 Process 范围应为空。

## 步骤 7 验证

1. 启动 ChatGPT 桌面端，**能进入主界面**（有侧边栏 / 会话列表 / 输入框）即通过；
2. 读新日志，确认：

```
runtimeSource=bundled
executablePath="...\WindowsApps\OpenAI.Codex_<版本>_...\app\resources\codex.exe"
```

3. `policy read failed` 记录应停在修复前的最后一条时间点，之后不再出现；
4. 正常日志会出现 `in_app_updates_policy_latch ... policy=allowed`，说明策略通道已通。

## 步骤 8 长期方案（临时修复后必告知用户）

| 方案 | 做法 | 代价 |
|---|---|---|
| A 源头关闭 | 在桥接软件设置中关闭 Codex / CLI bridge 自动配置 | 可能失去该软件的 Codex 集成能力 |
| B 临时验证 | 删变量 + 禁自启 + 刷新 explorer（本技能默认路径） | 手动启动桥接软件会再次写回 |
| C 独立环境 | 为 ChatGPT 单独配置启动环境，绕过用户级变量 | 需改注册表 / 快捷方式 |

## 回滚

```powershell
[Environment]::SetEnvironmentVariable('CODEX_CLI_PATH','<原值>','User')
Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run' -Name 'Marvis' -Force
```

## 常见坑

1. **删了变量又复发**：第三方客户端开机自启会重新写回，必须同时处理自启入口，并扫描全部入口（HKCU/HKLM Run、RunOnce、任务计划、Startup 文件夹）。
2. **删完立刻启动应用仍失败**：`explorer.exe` 环境块缓存未刷新，见 6.4。
3. **别急着加杀软白名单**：该弹窗与杀软无关。若日志无 `EPERM` / `rename_staging`，就不要降低 Defender 防护强度。
4. **别手工往 `WindowsApps` 拷 exe**：破坏 MSIX 完整性校验，导致后续更新失败。
5. **别重装**：MSIX 重装不修 `%LOCALAPPDATA%` 层的环境变量与 bin 目录问题，复发概率高。
6. **`config.toml.bak` 全 0x00**：这是被写坏的备份，不代表配置可疑，别拿它当恢复源。
