---
name: wxread-local-wechat
slug: wxread-cli
displayName: wxread 本地微信聊天记录
version: 1.0.0
license: MIT
homepage: https://jianghg01.github.io/wxread/
summary: 在本机离线读取微信 4.x 聊天记录，支持 MCP 与 CLI，只读、不联网、不上传聊天内容。
description: 在本机离线读取微信 4.x 聊天记录（会话、历史、搜索、统计、收藏、导出、快照）。当用户要求查本机微信聊天记录、搜索聊天内容、导出聊天记录、统计微信群或联系人消息时使用。通过 wxread MCP 工具或 wxread CLI 操作，只读、不联网、不发送消息。
---

# wxread 本地微信聊天记录（只读）

wxread 是运行在用户本人 Windows 电脑上的本地离线阅读器。它只读取本机微信 4.x 数据库，不联网、不登录、不修改原库、不发送消息。

## 安装与初始化（Windows）

优先使用 `%LOCALAPPDATA%\wxread\wxread.exe` 或 `PATH` 中的 `wxread.exe`。若尚未安装，在本技能目录执行随附安装脚本（下载、SHA-256 校验并解压到 `%LOCALAPPDATA%\wxread`）：

```powershell
powershell -ExecutionPolicy Bypass -File "<本技能目录>\install.ps1" -Edition agent
```

若随附脚本不可用，可从官网下载：<https://jianghg01.github.io/wxread/>。保持电脑版微信已登录并运行，然后由用户在本机执行一次：

```powershell
& "$env:LOCALAPPDATA\wxread\wxread.exe" init
```

## 优先路径：MCP 工具

若客户端已接入 `wxread` MCP server（启动命令：`wxread.exe mcp`，stdio 传输），直接调用下列工具。所有工具返回文本或 JSON 文本。

- `status`：版本、当前账号、密钥是否就绪。
- `list_accounts`：本机检测到的微信账号列表（只读，不切换账号）。
- `list_sessions(limit?, all?)`：最近会话列表，含未读数和最后消息摘要。
- `search_messages(keyword, chat?, limit?, start?, end?, type?)`：全局或单会话全文搜索。
- `get_history(chat, limit?, offset?, start?, end?, type?, media?)`：指定聊天消息记录，按时间升序分页。
- `get_stats(chat, start?, end?)`：消息总数、类型分布、发送者 TOP、24 小时分布。
- `list_members(group)`：群成员列表。
- `list_unread(limit?)`：未读会话列表。
- `list_favorites(limit?, type?, query?)`：微信收藏列表与搜索。
- `list_contacts(query?, limit?)`：联系人 / 群列表。
- `export_chat(chat, format?, limit?, start?, end?, output?, media?)`：导出 md / txt / json / html；不传 `output` 直接返回内容。
- `create_snapshot(output?, with_media?)`：生成本机明文快照目录（会写明文文件，先征得用户同意）。

## CLI 回退

未接入 MCP 时，在终端调用同一 exe（加 `--json` 便于解析）：

```powershell
wxread.exe sessions --limit 20 --json
wxread.exe search "关键词" --limit 30 --json
wxread.exe history "联系人/群名/wxid" --limit 50 --offset 0 --json
wxread.exe stats "对象" --json
wxread.exe export "对象" --format md --limit 500
wxread.exe --db-dir "<快照目录>\db_storage" sessions --json
```

首次使用或提示密钥未初始化时，让用户在已登录并运行电脑版微信的机器上执行 `wxread.exe init`；不要自行猜测、提取或外传密钥。

## 工作流

1. 先调用 `status`；若 `initialized` 为 false 或 `keys_ready` 为 false，说明需要用户运行 `wxread init`。
2. 用 `list_sessions` 或 `search_messages` 定位目标会话（`chat` 可用备注、昵称、群名或 wxid）。
3. 用 `get_history` 分页读取：`limit` 单页不超过 200；继续读取时把 `offset` 增加 `limit`。
4. 向用户输出结论与必要引用；除非用户明确要求导出，不要把大量原始聊天记录直接倾倒到对话中。

## 安全与边界

- 只读操作；不写微信原始数据库，不发送消息，不调用其他工具绕过 wxread 读取微信数据库。
- 不把密钥、聊天内容、导出文件或快照上传到任何外部服务。
- 只处理用户本人设备上、用户本人有权访问的数据；不协助读取他人设备或未经授权的数据。
- `export_chat(output=...)` 与 `create_snapshot` 会写入明文文件；执行前确认路径并提醒用户妥善保管。
- 未初始化时不要尝试暴力破解或从非授权来源获取密钥。
