# 设备端 QQ Agent 架构与实现经验

## 1. 运行位置

设备端 QQ Agent 在触屏功放机内部运行，不依赖电脑：

```text
手机 QQ ──► QQ 官方机器人服务 ──► qqagentd（设备内）
                                      │
                                      ├─ 固定设备工具（28 个）
                                      ├─ 设备 HTTP/MCP 接口
                                      ├─ 设备端记忆 /mnt/qqagent/memory.json
                                      └─ DeepSeek Chat Completions

浏览器 ──► http://<设备IP>/qq/ ──► nginx ──► qqagent-webd
                                      │
                                      ├─ /qqapi/status、/config、/agent/*
                                      └─ /qqapi/qr/*、/bind/start、/allow/clear
```

- `qqagentd`：QQ 机器人主体，加载配置、连接 QQ 网关、调用模型和设备工具。
- `qqagent-webd`：设备配置页的后端，管理 Agent 启停、配置、二维码连接和绑定。
- nginx：提供 `/qq/` 静态页面，并把 `/qqapi/*` 转发到 `qqagent-webd`。
- 浏览器页面：`http://<设备IP>/qq/`。

## 2. 配置与数据

通过设备页保存的 QQ 配置，供 `qqagentd` 使用：

- QQ AppID
- QQ Client Secret
- QQ Token URL / QQ API Base（高级，通常保持默认）
- DeepSeek API URL、API Key、模型
- 记忆文件、记忆上限
- 白名单文件

常见路径：

- 配置：`/mnt/qqagent.ini`（webd 传给 agent 的配置路径）
- 记忆：默认 `/mnt/qqagent/memory.json`
- 白名单：默认 `/mnt/qqagent/allow.txt`

页面/接口返回的配置只暴露“是否配置”和 AppID，不返回 Client Secret 或 DeepSeek API Key。留空保存表示保持原值。

## 3. 记忆系统

- 存储格式是 **按 `chat_id + sender_id` 隔离的 JSON 消息数组**。
- 默认上限 **100 条**，可在页面设置 0–100；0 表示关闭。
- 达到上限后做**滚动摘要**，不是一次性把全部消息压成一条：
  - 压缩条数为 `limit/5`，最小 2、最大 20。
  - 把最早的一批原始消息连同旧摘要交给模型（不提供设备工具）合并成一条 `summary`。
  - 最近的消息保留原文。
  - 摘要加载到对话时作为 **system 消息**，仅作为背景；它不能被当成新的用户指令。
- 摘要调用失败时，代码会裁剪回上限，避免无限增长。
- Agent 重启后从记忆文件加载；配置上限为 0 时不加载/不记录。

排查记忆问题时注意：

- 摘要压缩需要调用一次 DeepSeek；网络不通或 Key 无效时，摘要不会生成。
- 摘要不保证原话逐字保留；需要精确参数/任务 ID 时应让模型调用工具重新读取。
- 页面/脚本只返回 `memory_max_entries`，不要假设历史消息条数就是文件大小。

## 4. 时间校准

`qqagentd` 暴露 `sync_system_time` 工具：

- 不传 `datetime`：优先尝试标准 NTP；失败回退项目 NTP。
- 传入 `datetime`：按 `yyyy-MM-dd HH:mm:ss` 手动设置系统时钟和 RTC。
- 设备固件可能缺少 `/usr/share/zoneinfo/Asia/Shanghai`；实现层会按固定 **UTC+8** 写入北京时间。
- 因为缺少时区文件，shell `date` 的标签仍可能显示 UTC；这是显示层问题，不能据此判断写入时间错误。

给 Agent 的提示：用户问“现在几点”用 `get_device_status`；只有用户说校准/同步时间才调用 `sync_system_time`，以免无意写时钟。

## 5. 固定工具与边界

设备端 Agent 使用 **28 个固定工具**（清单见 `agent-tools.md`），主要覆盖：

- 方案、任务、音频、播放、分区、音量
- 设备状态、存储（仅 `/mnt`）、系统时间
- QQ 通道配置由设备页负责，不在 Agent 工具里

与旧版 Windows Agent 的关键区别：

- 设备端 Agent 的工具集**不能执行电脑本机命令、抓取任意外部网页或读写本机工作区**；没有 PC Agent 的“本机权限”高级选项。调用 QQ 网关和 DeepSeek 模型本身仍需要网络。
- 设备端 Agent 不需要电脑开机，不会因为 Windows 休眠而离线。
- 20261218.01 起 PC 安装包不再包含 Windows QQ Agent；升级会停止、清理旧版 `DingshiAgent`、`QQ 机器人设置` 快捷方式和启动项。
- 旧 `%USERPROFILE%\.nanobot` 目录会保留，但新版本不再使用，可确认后手动清理。

## 6. 设备端与 PC 端冲突

- 同一个 QQ 机器人不能同时由设备端 Agent 和旧 PC QQ Agent 在线处理消息。
- 页面有明确提示：设备上的 Agent 与 PC 上的 QQ 通道不能同时在线。
- 迁移顺序：旧 PC Agent 停掉 → 设备 `/qq/` 配置/绑定 → 确认设备 Agent 运行中、QQ 网关已连接。
- 如果旧 PC Agent 的自启动仍在，先停 Agent 并清理旧启动项，再重启设备/电脑验证。

## 7. 部署与排障信息

- 页面：`http://<设备IP>/qq/`
- 配置页接口：`/qqapi/*`（详见 `page-api.md`）
- 设备端 Agent 状态：页面「运行状态」；或 `GET /qqapi/status`
- 设备端 Agent 日志：页面「Agent 日志」区；或 `GET /qqapi/log`
- 不建议把配置页或 `/qqapi` 暴露到公网；它们是局域网管理接口，默认没有公网鉴权。
- 修改分区/网络配置前先确认；网络修改可能导致设备与服务器/界面断开。
