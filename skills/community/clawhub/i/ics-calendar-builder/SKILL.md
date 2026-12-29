---
name: ics-calendar-builder
version: "1.0.1"
display_name: "ICS 日历生成器"
display_name_en: "ICS Calendar Builder"
category: "办公效率"
category_en: "Productivity"
service_categories:
  - "办公效率"
  - "日程管理"
  - "图文信息提取"
  - "邮件与通知"
  - "教育学习"
description_zh: "将课表、公众号活动文章、校历截图或粘贴的课程清单转换为标准 ICS 日历文件，并可通过邮件附带发送。"
description_en: "Convert class schedules, WeChat Official Account event articles, academic calendar images, or pasted course rows into standard ICS calendar files, with optional email delivery."
description: 将课表、公众号活动文章、校历截图或粘贴的课程清单转换为标准 ICS 日历文件，并可通过邮件附带发送。This skill should be used when the user asks to 生成 ICS 日历 / 做成日历 / 课表转日历 / 活动转日历 / 把课程加入日历 / 发邮件附 ICS, especially when source material is a WeChat Official Account article (mp.weixin.qq.com), an Excel/CSV class schedule, a school calendar image, or pasted course rows with week numbers.
agent_created: true
---

# ICS Calendar Builder

## Overview

把非结构化的日程素材（图片型公众号文章、Excel 课表、校历截图、聊天中粘贴的课程行）解析成带具体日期、时区、提醒的标准 `.ics` 日历，并在用户要求时作为邮件附件发出。核心原则是：**有确定时间就写定时事件，只有周次或机动时间就写周次提示，绝不编造钟点与教室。**

## Workflow Decision Tree

```
素材来源？
├─ 微信公众号文章（mp.weixin.qq.com） → Step 1A 图片提取
├─ 本地 .xls / .xlsx / .csv 课表        → Step 1B 内置脚本读取
├─ 校历截图 / 粘贴的课程文本            → Step 1C 视觉或文本解析
└─ 以上组合                             → 并行采集，合并到 Step 2
                                           ↓
                        Step 2 校历锚点推算周次日期
                                           ↓
                        Step 3 按信息完整度建模事件
                                           ↓
                        Step 4 生成并校验 ICS
                                           ↓
                        Step 5 按需发送带附件邮件
```

## Step 1: 采集素材

**1A 公众号文章**：`WebFetch` 常只返回署名，正文为图片。运行 `scripts/wechat_images.py <url> <outdir>` 下载全部正文图片，再逐张用 `ViewImage` 识别；长图用 Pillow 裁剪放大 2 倍后重看。全部图片看完再写日历，避免漏掉议程表或报名信息。

**1B 本地表格课表**：运行自带脚本 `python scripts/read_schedule.py <课表路径> [输出.json]`，把 `.xls` / `.xlsx` / `.xlsm` / `.csv` 解析为结构化 JSON，完整保留各工作表行列、空单元格与合并区域；源文件只读不改。脚本依赖 Python 的 `openpyxl`（xlsx 系列）与 `xlrd`（xls 系列），缺失时先安装对应库。

**1C 校历与粘贴文本**：用 `ViewImage` 读取校历截图，确认「第 1 周周一」日期及放假调休；粘贴文本直接解析，被省略号截断的说明**如实保留并注明**，不脑补。

## Step 2: 推算日期

以校历第 1 周周一 `w1` 为锚点：`week_monday(n) = w1 + 7*(n-1)`，并断言结果为周一。常见写法：`(1-2周)→[1,2]`、`(3-5周)→[3,4,5]`、`前八周→1..8`、`4,6,12周→[4,6,12]`、`14周→[14]`。节假日所在周照常计入周次，不擅自跳过。详细示例见 `references/workflow.md`。

## Step 3: 建模事件

| 已知信息 | 事件形式 | 标题前缀 | 提醒 |
|---|---|---|---|
| 年月日 + 钟点 | 定时（`TZID=Asia/Shanghai`） | 活动原名 | 提前 15 分钟 |
| 仅周次 / 机动安排时间 | 对应周周一全天 | `【本周待定】` | 提前 1 天 |
| 「不可选 / 网上不选课」参考课程 | 对应周周一全天 | `【不可选·周次参考】` | 无 |
| 校历关键节点 | 全天 | `【校历】` | 重要节点可加 |

议程型活动生成「1 个主事件 + 每个环节 1 个事件」。全天事件描述须写明「仅作周次提示，具体以教师或班级通知为准」，并保留课程号、课序号、教师、学分、容量、原文周次与说明等全部原始字段。追加课程时更新同一份 `.ics`，无需另起文件名。

## Step 4: 生成与校验

使用 `scripts/ics_builder.py`（库 `IcsCalendar` 或 JSON spec CLI），自动处理 `Asia/Shanghai` VTIMEZONE、UTF-8、CRLF、75 字节折行与文本转义。生成后校验：无裸 LF、无 BOM、`BEGIN/END:VEVENT` 配对、UID 唯一、全天事件 `DTEND` 为最后一天 +1。

## Step 5: 发送邮件（用户要求时）

优先使用当前已授权的邮件连接器发送带附件邮件；若邮箱未开通，改用已连接的邮箱命令行通道，按「查询本机邮箱 → 带附件发送 → 校验发送状态 → 核对附件」四步执行：

```
dws mail mailbox list --format json
dws mail message send --from <自己邮箱> --to <收件人> --subject <主题> --content <正文> --attachment <ICS绝对路径> --format json
dws mail message verify --email <自己邮箱> --internet-message-id <返回的ID> --format json
dws mail attachment list --email <自己邮箱> --id <verify返回的message.id> --format json
```

发送后必须核验 `sendStatus: "success"` 且附件字节数与本地一致，再向用户确认已送达。写操作需用户明确授权。

## Resources

- `scripts/ics_builder.py` — RFC 5545 ICS 生成库与 CLI，内置 `Asia/Shanghai` 时区、转义、折行
- `scripts/wechat_images.py` — 微信公众号文章正文图片抓取与清单输出
- `references/workflow.md` — 各来源提取细节、周次推算公式、建模规范、邮件 SOP 与已验证案例
