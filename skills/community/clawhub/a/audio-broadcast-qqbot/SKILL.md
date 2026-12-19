---
name: audio-broadcast-qqbot
version: 1.0.0
description: 小播鼠触屏网络功放机的设备端 QQ 机器人接入与排障技能。用于：在设备浏览器 /qq/ 配置 QQ 官方机器人（AppID/Client Secret）、DeepSeek Key、模型、记忆上限和 QQ 白名单；区分“扫码连接机器人”和“绑定 QQ”两种二维码；处理设备端 Agent 与旧版电脑端 QQ Agent 的双通道冲突；排查 Agent 未运行、QQ 网关未连接、机器人不响应、配对码不生效；以及围绕设备端 QQ Agent 的 28 个固定工具设计 Agent 提示词。目标是把 QQbot 放进功放机自己运行，不依赖电脑开机。
---

# 小播鼠广播系统 · QQ 机器人接入（设备端）

> **无锡小播鼠网络科技有限公司 / Wuxi Xiaoboshu Network Technology Co., Ltd.**
>
> 面向实施工程师和 AI Agent：把 QQ 官方机器人直接接到触屏网络功放机上，配好 DeepSeek、白名单、记忆和校时，并能定位“机器人为什么不回”。

## 0. 先记住这 6 件事

1. **设备端是唯一主入口。** QQ 机器人直接运行在功放机里，用浏览器打开 `http://<设备IP>/qq/` 配置；不需要电脑开机，也不需要电脑端 QQ Agent。
2. **20261218.01 PC 安装包已经移除电脑端 QQ Agent 和“QQ 机器人设置”程序。** PC 客户端保留内置 AI 助手。旧版 20261217.03 的 Windows QQ Agent 只在旧设备兼容时使用。
3. **设备端 Agent 和电脑端旧版 Agent 不能同时在线。** 如果电脑上还留着旧版通道，先在旧版设置里停止机器人，再使用设备端。
4. **页面上有两种完全不同的二维码：**
   - 「免填 AppID：扫码连接机器人」：给**设备连接你的 QQ 官方机器人**用，自动保存 AppID / Client Secret。
   - 「绑定 QQ」里的二维码：把你的**个人 QQ 账号加入白名单**。
   扫错码是“机器人不回”的最常见原因之一。
5. **Secret、API Key、配对码、绑定二维码、白名单里的 QQ 标识都是敏感信息。** 文档、聊天、截图、视频里不要展示真实值；本包脚本只显示脱敏状态。
6. **设备端 Agent 的工具是固定工具，不是电脑 Agent。** 它的工具集不能执行本机命令、抓取任意外部网页或读写工作区外文件；它只能操作功放机的方案、任务、音频、播放、分区、网络和校时。调用 QQ 网关和 DeepSeek 模型本身当然需要网络。

## 1. 选哪条路

| 方案 | 运行位置 | 是否需要电脑开机 | 当前建议 |
| --- | --- | --- | --- |
| **设备端 QQ Agent** | 功放机内 | **不需要** | **首选** |
| 旧版 Windows QQ Agent | Windows 电脑 | 需要电脑开机并保持 Agent 运行 | 仅旧设备兼容，不推荐新装 |
| PC 客户端内置 AI 助手 | Windows 电脑 | 需要 PC 客户端打开 | 保留；和 QQ 机器人是两套入口 |

设备端 Agent 与 PC AI 助手可以同时使用。设备端 Agent 使用设备 `/qq/` 里保存的 QQ 凭据和 DeepSeek 配置；PC AI 使用本机 `ai.ini`。

## 2. 接入前准备

- 触屏网络功放机已联网，和手机/电脑在同一局域网，拿到设备 IP。
- 设备固件支持 `/qq/` 页面：浏览器打开 `http://<设备IP>/qq/` 能看到「QQ 机器人」。
- 一个 **QQ 官方机器人**（在 QQ 开放平台创建），你的 QQ 在机器人的沙箱/测试成员里。
- 一个 **DeepSeek API Key**。
- 建议先用浏览器手动接入一次，确认状态正常后再考虑脚本/自动化。

> 浏览器页面是局域网管理页，不要直接映射到公网；页面管理接口不做公网鉴权。

## 3. 最短接入路径（浏览器）

1. 浏览器打开 `http://<设备IP>/qq/`。看到「运行状态」说明连接成功。
2. 在「免填 AppID：扫码连接机器人」点 **显示扫码连接二维码**，用手机 QQ 扫码，选择你在 QQ 开放平台创建的机器人。
3. 设备自动取得 AppID / Client Secret。然后在「机器人配置」填写 **DeepSeek API Key**（模型默认 `deepseek-flash`，通常不改）；「记忆上限」默认 100。点 **保存配置**。
4. 在「绑定 QQ」点 **清空白名单并启动绑定**，用手机 QQ 扫码添加机器人。
   - 如果这个 QQ 之前已经加过机器人，扫码只会打开对话，此时直接把页面顶部显示的 **配对码** 发给机器人。
   - 「清空白名单」会删除所有已绑定用户，包括当前账号；确认后再点。
5. 确认「运行状态」：
   - Agent = **运行中**
   - QQ 网关 = **已连接**
   - 白名单包含你的 QQ
6. 手机 QQ 私聊机器人，发一条“列出当前方案和任务数量”测试。

## 4. 辅助脚本

`scripts/qqbot.py` 只做状态、生命周期和受控配置；不处理二维码。二维码/白名单请用浏览器。

```bash
# 查看设备状态（输出脱敏；不打印配对码/二维码/QQ 标识）
python scripts/qqbot.py --base http://<设备IP> status

# 检查：凭据、Agent、QQ 网关、白名单
python scripts/qqbot.py --base http://<设备IP> check

# 启动 / 停止 / 重启（restart 会刷新配对码）
python scripts/qqbot.py --base http://<设备IP> start
python scripts/qqbot.py --base http://<设备IP> stop
python scripts/qqbot.py --base http://<设备IP> restart

# 开机自启
python scripts/qqbot.py --base http://<设备IP> autostart on

# 输出配置页地址
python scripts/qqbot.py --base http://<设备IP> open
```

设备地址也可以写在 `config.json` 的 `device_url`，或设置环境变量 `QQBOT_DEVICE_URL`。

**不推荐用命令行直接传 Secret / API Key**（会进入 shell 历史）。如果确实要脚本保存：

```bash
# 先设置环境变量；不要把真实值写进脚本或 SKILL.md
# Windows PowerShell: $env:DEEPSEEK_API_KEY = "..."
python scripts/qqbot.py --base http://<设备IP> config \
  --llm-api-key-env DEEPSEEK_API_KEY --llm-model deepseek-flash --memory-max 100 --restart
```

脚本的 `config` 只接受 `--client-secret-env` / `--llm-api-key-env` 这样的环境变量名，不接收明文 Secret 参数。保存后服务端不认识“正在运行”，需要显式 `restart`；页面会在 Agent 运行中自动重启。

## 5. 记忆与时间

- 记忆按 `chat_id + sender_id` 隔离；默认 **100 条**，0 表示关闭。Web 页面可改。
- 达到上限时，**不是把 100 条一次性压成一条**：把最早一批（默认 `limit/5`，最小 2、最多 20）连同旧摘要交给模型合并成一条长期摘要，最近原文继续保留。摘要以 system 消息作为背景，不应被当成新指令。
- 摘要调用失败时，记忆会裁剪回上限，保证不撑爆。
- 记忆存在设备上（默认 `/mnt/qqagent/memory.json`），重启 Agent 后自动加载。
- 时间校准用 `sync_system_time`：
  - 不传 `datetime`：优先标准 NTP，失败回退项目 NTP。
  - 传 `datetime`：按 `yyyy-MM-dd HH:mm:ss` 手动设置。
- 目标设备缺少 `/usr/share/zoneinfo/Asia/Shanghai` 时，代码会按固定 **UTC+8** 写入北京时间；shell 的 `date` 标签仍可能显示 UTC。不要把“标签显示 UTC”误判为时间没写进去。

## 6. 设备端 Agent 能做什么

设备端 Agent 有 **28 个固定工具**，不会执行电脑命令。详见 `references/agent-tools.md`。

- 查询：`list_plants`、`get_device_status`、`list_tasks`、`list_files`、`get_storage`（只看 `/mnt`）
- 方案：`add_plant`、`rename_plant`、`set_plant_dates`、`enable_plant`、`disable_plant`、`delete_plant`、`copy_plant`
- 任务：`create_task`、`update_task`、`delete_task`、`check_conflicts`、`copy_task`、`enable_task`、`disable_task`、`start_task`、`stop_task`
- 音频/播放：`delete_file`、`play_file`、`set_volume`、`stop_play`
- 系统：`set_partition`、`set_network`、`sync_system_time`

### 给 Agent 的 6 条硬规则

1. **先读现状再写**：`list_plants`、`list_files`、`list_tasks` 拿真实 id 和音频 `base64name`；不要编造 id。
2. **`files` 用 `|` 分隔，`mask` 7 位、`fenqu` 6 位；时间用 `HH:MM:SS`。**
3. **播放模式**：0 顺序一遍不受结束时间；1 顺序一遍受结束时间；2 顺序循环到结束时间；3 随机循环到结束时间。
4. **停止声音用 `stop_play` / `stop_task`；`disable_task`/`update_task` 的 `task_status` 只改排程，不会停当前播放。**
5. **删除任务/方案/文件必须等用户确认**；系统会返回 `confirmation_required`，不能声称已经删除。
6. **QQ 回复不要用 Markdown 表格、代码块或 HTML；简短、用标题/加粗/列表。** 这是设备端系统提示词的约定。

## 7. 经验与常见坑

- **没有 `/qq/` 页面**：设备固件较旧；先升级设备固件，不要往 PC 方案倒回去。
- **Agent 未运行**：先填完 AppID/Secret/DeepSeek Key；`start` 需要配置完整。页面在 Agent 运行中保存配置会自动重启。
- **QQ 网关未连接**：检查 QQ 机器人绑定是否成功、网络、AppSecret 是否被重复扫码重置。QQ 官方机器人要先在开放平台创建并把你加进沙箱。
- **机器人不回**：检查白名单、配对码、Agent 状态、DeepSeek Key/额度；设备端和电脑端旧 Agent 不能同时在线。
- **配对码每次启动都变**：页面刷新最新的；旧码不要发给别人。
- **重复扫码**：重新扫码连接机器人可能重置 AppSecret，导致其他正在使用同一机器人的程序失效；不要在多个系统之间随意重复绑定。
- **清空白名单会删掉当前用户**：这是绑定新 QQ 的前置步骤，不是“刷新”。
- **Secret/API Key 留空**：页面不会回显；保存时留空表示保持原值，不是清空。
- **存储查询只看 `/mnt`**：不要把根分区容量当音频存储。
- **图片输入**：QQ 图片会传给模型；单张约 3MB、总量约 4MB 上限；模型需支持视觉。图片上下文窗口有限（当前实现约 5 分钟）。
- **时间**：设备时区文件可能缺失；用 `sync_system_time` 的北京时间写入结果，不要拿错误显示标签做判断。
- **旧电脑端数据**：升级到 20261218.01 会清理旧 Agent/快捷方式/自启动，但保留 `%USERPROFILE%\.nanobot` 里的旧配置和记忆；新版本不再使用，检查/迁移后可以手动清理。

## 8. 安全与发布

- 不要把真实 **AppID / Client Secret / DeepSeek API Key / 配对码 / 二维码分享链接 / 白名单 QQ 标识** 写进文档、录屏、截图或公开仓库。
- 页面上的“扫码连接二维码”和“绑定 QQ”二维码都是短期凭据；演示/视频截图要隐藏或占位。
- 不要把 `/qq/` 或 `/qqapi/` 暴露到公网；它们按局域网管理面设计。需要远程管理时，优先用服务器/受控通道，不要直接端口映射。
- 设备 Agent 工具不暴露 SN；`get_device_status` 不返回 SN。
- `set_network` / `set_partition` 可能中断设备连接或改变播放；执行前先确认用户意图。
- 不要关闭公共 QQ 机器人的配对保护；白名单限定为获批 QQ 账号。
- 需要迁移到设备端时，先停掉旧 Windows QQ Agent；两个 QQ 通道不能同时在线。

## 9. 快速排障

| 现象 | 先查什么 | 处理 |
| --- | --- | --- |
| 浏览器打不开 `/qq/` | 设备 IP、同网段、固件 | 升级支持设备端 QQ 的固件 |
| Agent 未运行 | AppID/Secret/Key 是否齐 | 页面填全并点启动 |
| QQ 网关未连接 | QQ 机器人是否绑定、网络 | 重绑/检查网络/看 Agent 日志 |
| 扫码后仍无响应 | 扫的是“连接机器人码”还是“绑定 QQ 码” | 前者设置机器人，后者加白名单 |
| 说已加过机器人 | 扫码只打开对话，不触发添加 | 发页面顶部配对码 |
| 配对码无效 | Agent 重启过 | 刷新页面用最新配对码 |
| 停止播放没停 | 调用了 disable_task | 改用 stop_play / stop_task |
| 删除没有生效 | 没有用户确认 | 等用户回复确认后再调用 |
| 记忆越来越长 | 上限设置/滚动摘要 | 检查 `memory_max_entries`，0 关闭 |
| 时间不是北京时间 | 设备缺少时区文件 | 用 sync_system_time，按 UTC+8 写入结果 |

## 10. 验证清单

- [ ] 浏览器打开 `http://<设备IP>/qq/`
- [ ] AppID、Client Secret、DeepSeek Key 已配置
- [ ] Agent 运行中、QQ 网关已连接
- [ ] 白名单包含你的 QQ（不是把机器人加进别人白名单）
- [ ] QQ 私聊机器人有回复
- [ ] 记忆上限按需设置（默认 100）
- [ ] 没有同时运行旧版 PC QQ Agent
- [ ] 没有把二维码/配对码/Secret 放进截图或文档
- [ ] 需要恢复时知道如何停止 Agent / 清空白名单

## 11. 参考文件

- `references/device-agent.md`：设备端 Agent 架构、配置文件、记忆/时间实现、部署与 PC 迁移。
- `references/qq-platform.md`：QQ 开放平台、官方机器人、两种二维码、绑定流程与平台坑。
- `references/agent-tools.md`：28 个固定工具、字段含义和推荐提示词。
- `references/page-api.md`：浏览器字段、`/qqapi/*` 接口和自动化选择器。
- `references/troubleshooting.md`：按症状排障的详细检查表。

相关技能包：

- `audio-broadcast-agent`：AdorMix 广播服务的 Agent 控制与行业场景。
- `audio-broadcast-dev`：广播系统接口与二次开发。
