# 设备 Web 配置页与接口（/qq/）

页面地址：`http://<设备IP>/qq/`。浏览器/自动化只在同一局域网操作；不要把该页面或 `/qqapi/` 暴露到公网。

## 1. 页面结构

页面顶部导航是「设备状态 · QQ 机器人设置」，下方依次是：

1. **运行状态**：Agent、QQ 网关、配对码、白名单数量；启动/停止/重启/刷新；开机自启。
2. **免填 AppID：扫码连接机器人**：生成“连接 QQ 机器人”的二维码。
3. **绑定 QQ**：清空白名单并启动绑定、只清空白名单、清除设备 QQ 配置；绑定二维码；当前白名单。
4. **机器人配置**：QQ AppID / Client Secret / DeepSeek URL / API Key / 模型 / 记忆上限 / 高级 QQ 接口设置。
5. **Agent 日志**：读取最新日志。

### 自动化选择器（页面 id）

| 用途 | 选择器 |
| --- | --- |
| Agent 状态 | `#agent-badge` |
| QQ 网关状态 | `#conn-badge` |
| 配对码（敏感） | `#pair-code` |
| 白名单数量 | `#allow-count` |
| 启动/停止/重启 | `#start-btn` / `#stop-btn` / `#restart-btn` |
| 开机自启 | `#autostart` |
| 连接机器人二维码按钮 | `#qrconnect-btn` |
| 连接机器人二维码区域 | `#qrconnect-box` |
| 绑定 QQ 按钮 | `#bind-btn` |
| 只清空白名单 | `#clear-btn` |
| 清除设备 QQ 配置 | `#reset-btn` |
| QQ AppID | `#app_id` |
| Client Secret | `#client_secret` |
| DeepSeek API URL | `#llm_api_url` |
| DeepSeek API Key | `#llm_api_key` |
| 模型 | `#llm_model` |
| 记忆上限 | `#memory_max_entries` |
| 保存配置 | `#save-btn` |
| 高级设置 | `#token_url` / `#api_base` |
| 绑定二维码区域（敏感） | `#qrbox` |
| 白名单列表（敏感） | `#allow-list` |
| 日志 | `#agent-log` / `#log-btn` |

> 不要用截图或日志保存 `#pair-code`、`#qrbox`、`#allow-list` 的真实内容。演示时用占位块或隐藏。两个二维码不能混用。

## 2. `/qqapi/*` 接口

页面通过 nginx 把 `/qqapi/*` 转到 webd 的 `/api/*`。POST 必须带 `Content-Type: application/json`。接口是局域网管理接口，没有公网鉴权。

### 状态

`GET /qqapi/status`

返回字段（示意）：

```json
{
  "ok": true,
  "agent": { "running": true, "pid": 1234, "connected": true, "autostart": false },
  "pairing": { "code": "<敏感，不打印>", "share_url": "<敏感，不打印>", "fixed": false },
  "config": {
    "app_id": "<AppID>",
    "has_client_secret": true,
    "llm_model": "deepseek-flash",
    "has_llm_api_key": true,
    "memory_max_entries": 100
  },
  "allow_count": 1,
  "allow": ["<敏感，不打印>"]
}
```

### 配置

`POST /qqapi/config`

字段可部分提交：

- `app_id`
- `client_secret`（空/不传：保持原值）
- `token_url`
- `api_base`
- `llm_api_url`
- `llm_api_key`（空/不传：保持原值）
- `llm_model`
- `memory_max_entries`（0–100）

返回 `{"ok": true, "saved": true}`。该接口只保存配置，不自动重启 Agent。页面表单在 Agent 运行中保存后会主动调用重启。

### Agent 生命周期

- `POST /qqapi/agent/start`：配置必须完整（AppID、Client Secret、DeepSeek URL/Key/模型）；已运行时返回 409。
- `POST /qqapi/agent/stop`
- `POST /qqapi/agent/restart`：会生成新的配对码。
- `POST /qqapi/autostart`，Body `{"enabled": true}`。

### 扫码连接机器人（AppID / Client Secret）

- `POST /qqapi/qr/start`：返回 `qr_url`（敏感，用于生成二维码）；页面层负责把 URL 渲染成二维码。
- `POST /qqapi/qr/poll`：返回 `pending` / `completed` / `expired`。
- 完成后设备保存 AppID / Client Secret。
- 不要打印/保存 `qr_url`；更不要把真实二维码截图发到公开文档。

### 绑定 QQ / 白名单

- `POST /qqapi/bind/start`：清空白名单、重启 QQ Agent 并启动绑定；页面要求二次确认。
- `POST /qqapi/allow/clear`：只清空白名单。
- `POST /qqapi/bind/reset`：清除设备 QQ AppID/Secret、白名单、配对码/分享链接、Agent 日志，停止 Agent 并关闭开机自启；保留 DeepSeek 配置。
- 这些是破坏性操作，任何自动化前要先向用户确认。

### 日志

- `GET /qqapi/log`：返回 Agent/启动日志。日志可能含 QQ 标识、请求片段或内部路径；不要原样贴到公开聊天。

## 3. 脚本覆盖范围

`scripts/qqbot.py` 只封装：

- 状态：`status` / `check`
- 启停：`start` / `stop` / `restart`
- 开机自启：`autostart on|off`
- 非二维码配置：`config`（Secret/API Key 只从环境变量读）
- 地址：`open`

没有封装二维码/绑定/清空白名单；这些需要在浏览器里让用户确认。这样避免脚本在无人确认时清空已有白名单或泄露二维码。

## 4. 页面自动化注意事项

- 状态页每 2 秒轮询；截图前等刷新稳定，且不要展示敏感区域。
- 无 Client Secret 时页面可能自动开始“扫码连接”进程，导致二维码出现；截图时要注意是否是真实登录码。
- 二维码/分享链接会过期；不要缓存起来重复使用。
- 保存配置后页面会判断 Agent 是否运行：运行中会自动重启，未运行则提示启动后生效。脚本 `config` 不自动重启，需要显式 `restart`。
- 浏览器打开 `/qq/` 不需要登录，但不是公网服务；不要做端口转发。
