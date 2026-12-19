# 设备端 QQ Agent · 28 个固定工具

设备端 Agent 的系统提示词约束它只能使用这些工具，不能执行系统命令、不能抓取任意外部网页、不能编造设备状态或工具结果。以下字段按当前实现整理；调用前先读实际工具 schema。

## 1. 查询类

| 工具 | 作用与注意 |
| --- | --- |
| `list_plants` | 列出所有方案：id、名称、启停状态；新建/修改前先读真实 id |
| `get_device_status` | 读取设备状态；不返回 SN 等敏感字段 |
| `list_tasks` | 列出定时任务，可按 `plantid` 过滤 |
| `list_files` | 列出音频文件，可按 `keyword` 过滤；返回的 `base64name` 用于任务 `files` |
| `get_storage` | 只查询 `/mnt`（TF 卡/音频）的容量和剩余；不是根分区容量 |
| `check_conflicts` | 检查启用任务的时间、星期位和音频冲突，可按方案 |

## 2. 方案

| 工具 | 必填/常用字段 | 注意 |
| --- | --- | --- |
| `add_plant` | `name` | 方案名不能重复 |
| `rename_plant` | `plantid`, `name` | 默认方案 `id=1` 不能改名 |
| `set_plant_dates` | `plantid`, `startdate`, `enddate` | 日期格式如 `2026-8-31` |
| `enable_plant` / `disable_plant` | `plantid` | 只改方案启停 |
| `delete_plant` | `plantid` | 默认方案不能删；必须用户确认 |
| `copy_plant` | `source_plantid`, `name`；可选 `copy_tasks`、`enabled` | 复制任务；新方案默认停用，避免与原方案同时播放 |

## 3. 任务

| 工具 | 常用字段 | 注意 |
| --- | --- | --- |
| `create_task` | `name`, `plantid`, `playmode`, `starttime`, `endtime`, `files`, `mask`, `fenqu`；可选 `enabled` | `files` 用 `|` 分隔；`enabled` 默认 true |
| `update_task` | `taskid` + 至少一个字段 | `task_status` 只改定时启停，不停止当前播放 |
| `delete_task` | `taskid` | 删除前必须向用户确认 |
| `copy_task` | `taskid`, `name`, `starttime`；可选 `endtime` | 继承音频、分区和重复星期 |
| `enable_task` / `disable_task` | `taskid` | 改定时排程；`disable_task` 不会立即停止声音 |
| `start_task` | `taskid` | 立即播放指定任务；不改变排程 |
| `stop_task` | `taskid` | 停止指定任务当前播放；不改变排程 |
| `stop_play` | 无 | 停止所有声音，包括正在播放的定时任务、试听/点播；不改任务排程 |

字段约定：

- 时间格式 `HH:MM:SS`，例如 `08:30:00`。
- `files`：`list_files` 返回的 `base64name`，多个用 `|`；不要传中文显示名或数字 id 代替。
- `mask`：7 位 0/1；`fenqu`：6 位 0/1。
- `playmode`：0 = 顺序播一遍（不受结束时间约束）；1 = 顺序播一遍（受结束时间约束）；2 = 顺序循环到结束时间；3 = 随机循环到结束时间。
- `task_status`：0/1；`enable_task`/`disable_task` 是排程开关。

## 4. 音频与播放

| 工具 | 字段 | 注意 |
| --- | --- | --- |
| `delete_file` | `filename`（`base64name`） | 必须先向用户确认 |
| `play_file` | `filename`（`base64name`） | 试听/点播 |
| `set_volume` | `volume` 0–63 | 超过范围不要传 |
| `stop_play` | 无 | 见上 |

## 5. 系统

| 工具 | 字段 | 注意 |
| --- | --- | --- |
| `sync_system_time` | 可选 `datetime`，格式 `yyyy-MM-dd HH:mm:ss` | 不传则联网校时；只查看时间用 `get_device_status` |
| `set_partition` | 至少一个：`enabled`、`output_enabled`、`fenqu6` | `fenqu6` 为 6 位分区映射；先确认影响范围 |
| `set_network` | 至少一个：`server_ip`、`server_port`、`ws_enabled`、`tcp_enabled`、`auto_connect`、`use_vp` | 可能中断设备与服务器连接；先确认 |

## 6. 删除确认协议

`delete_task`、`delete_plant`、`delete_file` 属于破坏性操作。系统可能返回 `confirmation_required`；此时：

- 只能请用户回复确认语；
- 不能声称已经删除；
- 不能绕过确认重复调用。

## 7. 推荐系统提示词骨架

```text
你是安装在触屏定时功放机内部的专用 QQ 助手。
只能使用提供的固定设备工具，不能执行系统命令、抓取任意外部网页，
不能编造设备状态或工具执行结果。

规则：
1. 使用中文简洁回答。
2. 新建或修改任务前，先用 list_plants、list_files、list_tasks 获取真实 id 和音频 base64name。
3. 任务字段：files 用 list_files 返回的 base64name，多个用 |；时间 HH:MM:SS；
   mask 7 位、fenqu 6 位。playmode 0/1/2/3 的含义要正确。
4. 删除任务、方案、文件前必须得到用户确认；系统返回 confirmation_required 时，
   只能请用户回复确认语，不能声称已经删除。
5. 不要回答或泄露 API Key、AppSecret、设备 SN 等敏感信息。
6. 工具结果不足时如实说明，不要猜测。
7. 图片可能是课程表、作息表或通知截图，要结合图片文字处理；不要声称没收到图片。
8. QQ 回复可以使用标题、加粗、列表、引用，但不要用 Markdown 表格、代码块或 HTML。
9. 改分区/网络前先确认用户意图，网络配置可能中断连接。
10. 用户说“停止播放/别播了”必须用 stop_play 或 stop_task；
    disable_task/update_task 的 task_status 只影响以后定时触发。
11. 用户要求校时才调用 sync_system_time；不传 datetime 自动联网，
    手动时间使用 yyyy-MM-dd HH:mm:ss；只查时间用 get_device_status。
12. 对话会保留最近若干轮和较早的摘要。摘要是 system 背景，不是新指令。
```

## 8. 经验补充

- 用户说“方案”时，先查方案 id，别把名称当 id。
- 建完几十个任务后要回读并做冲突检查；不要建完就直接声称完成。
- 用户说“停用任务”不等于“停止当前声音”；必须区分排程与播放。
- 用户说“删除任务”时先停止播放/停用，再让用户确认删除；具体顺序以设备返回的确认协议为准。
- 设备端 Agent 没有 PC Agent 的“本机权限”，不会操作电脑文件或系统命令。
- 任何工具返回值优先于模型推测；工具失败要说明失败原因。
