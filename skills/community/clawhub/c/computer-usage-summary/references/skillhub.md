# 生财 SkillHub 发布说明（与线上同步）

本文件是写入生财 SkillHub 的描述与 README 的源码留档。线上内容与这里不一致时，以「同步步骤」为准补齐。

## 包信息

- packageId：`skl_computer-usage-summary`
- code：`computer-usage-summary`
- 页面：https://scys.com/skillhub/skills/skl_computer-usage-summary
- 展示名：**电脑使用复盘**
- 版本与变更：只以本目录 `manifest.json` 的 `version`/`changelog` 与仓库 `docs/CHANGELOG.md` 为准；本文件不记录平台审核状态。
- v1.0.1 已包含：英文优先的双语 SKILL/README/manifest/agent 元数据与 `--welcome --lang en`；`--doctor` 环境自检与 `--trial` 试用跨售；账单判定 20% 阈值与弱匹配不加项目前缀、时长按 ceil 分钟、区间标题包含式结束日与「截至 HH:MM」、周月报「## 区间要点」、单日 JSON 含 11 列 `ledger`、日报标题带周X、中文错误文案（未来日期/空关键词/未知时区/未知配置字段/Screen Time 缺失与无权限）。下一版发版时更新本行与 changelog。
- 元数据源：技能目录根级 `manifest.json`（本文件与它保持一致）
- 标签 / 专题：未选

## 简介（manifest.description）

电脑使用复盘：读取本机屏幕活动，生成每日/每周时间账单与复盘建议（本地处理，数据不出电脑）。English: Computer Usage Summary — local daily & weekly activity reviews.

## 示例问法（examplePrompts）

- 总结一下我今天都做了什么
- 帮我生成本周的电脑使用复盘
- 看看这个月我的时间都花在哪些项目上
- 我是从什么时候开始做小红书的？
- 检查一下活动记录现在是否正常

## 能帮你做什么（itCanHelpYou）

- 每天看清时间花在哪、值不值得
- 把低效时段和明天的优先事项写清楚
- 数据只在本机处理，窗口标题自动脱敏

## 运行上报（runEvents）

- `doctor_checked` · 完成环境自检：运行 `--doctor` 并得到自检结论后上报
- `review_generated` · 生成复盘报告：用 `--review` 生成单日、区间或项目复盘并返回报告后上报
- `feishu_uploaded` · 写入飞书表：`feishu.py upload` 完成并回读校验通过后上报

## README 正文（与线上一致，仅中文）

# 电脑使用复盘（Computer Usage Summary）

## 装完立刻能做什么

**装好、说一句「总结一下我今天做了什么」→ 拿到今天的 11 列时间账单 + 3 条复盘结论。**

![电脑使用复盘：2026-12-18 真实运行节选，应用名与项目名已脱敏](https://search01.shengcaiyoushu.com/skillhub/readme/u225977/skl_computer-usage-summary/744cc14493bd475aad1df80026d1405d.png)

三步出门：
1. 装 ActivityWatch v0.14.4（免费开源），只开 window 和 AFK 两个 watcher；
2. 跑一次自检：`python3 scripts/activitywatch_summary.py --doctor`，看到「结论：OK，正在记录」；
3. 对 Agent 说「总结一下我今天做了什么」。

产出长这样（真实运行、已脱敏）：

| 时段 | 事项 | 时长（分钟） | 判定 | 活跃（分钟） | 切换次数 | 匹配项目 |
| --- | --- | --- | --- | --- | --- | --- |
| 09:18–09:26 | 教师实用图文与样片对接 | 8 | 标题匹配 | 7.9 | 10 | 示例项目 |
| 10:40–11:10 | 三款小游戏上线与宣传 | 30 | 标题匹配 | 30.0 | 24 | 示例项目 |

数据只在本机（ActivityWatch → 本地脚本，127.0.0.1）；只有你本人确认时才写入你的飞书表。

### 适合谁

- 每天在电脑前工作、想搞清楚「时间到底花在哪」的人：自由职业者、独立开发者、做内容或副业的人
- 想按项目 / 业务线看投入产出，而不只是看「用了哪个 App」的人
- 在意隐私、不希望活动数据上传云端的人

**不适合**：只想不安装任何采集工具就要完整复盘的人（文末有免安装的试用方案，但只有 App 级分钟）；需要跨设备合并统计的人。

### 实际产出示例（来自真实运行，已脱敏）

每日复盘给你一张 11 列的时间账单：

| 时段 | 事项 | 时长（分钟） | 判定 | 活跃（分钟） | 切换次数 | 匹配项目 |
| --- | --- | --- | --- | --- | --- | --- |
| 09:18–09:26 | 教师实用图文与样片对接 | 8 | 标题匹配 | 7.9 | 10 | 示例项目 |
| 10:40–11:10 | 三款小游戏上线与宣传 | 30 | 标题匹配 | 30.0 | 24 | 示例项目 |

账单后面自动跟着：

- **复盘结论 3 条**：今天主要时间投入是什么；有效在岗跨度里活跃占比、最长连续段、白天 ≥40 分钟的离开段；明天优先做什么
- **低效提示**：只列白天 ≥40 分钟的离开或未记录段；切换次数单独一行并注明「切换不等于低效」
- **次日改进计划**：绑定同一份证据，不是模板句
- **项目归因**：按你配置的关键词把分钟数归到项目（同时显示未匹配分钟）
- 周报 / 月报：按天汇总、缺记录天数、项目轨迹

### 使用前准备

1. **安装 ActivityWatch**（免费开源，本地记录前台窗口与是否离开）：推荐 v0.14.4（0.14.x 各版本均可，本机 v0.14.0b2 通过 `--doctor`），到官方 release 页 https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 下载对应系统安装包（macOS 选 activitywatch-v0.14.4-macos-arm64.dmg 或 x86_64.dmg，步骤与 SHA256 校验见 references/setup.md）；启动后确认 window 和 AFK 两个 watcher 在运行。只开这两个即可，不需要浏览器扩展或云同步。
2. **跑一次自检**：`python3 scripts/activitywatch_summary.py --doctor`，看到「结论：OK，正在记录」再开始复盘；未通过时会直接给出下一步命令（安装、启动、辅助功能授权）。
3. **可选：项目关键词** 写在 `~/.config/computer-usage-summary/projects.json`，用来把窗口标题里的词归到你的项目。
4. **可选：飞书日报导出** 默认关闭，需要飞书账号和外部 CLI lark-cli（安装、初始化与登录见 references/feishu.md），且只有你本人开启后才会写表。
5. **可选：免安装试用（macOS）** 用系统「屏幕使用时间」的记录给一个 App 级预览，需要在 系统设置 → 隐私与安全性 → 完全磁盘访问权限 里给运行 AI 客户端的进程授权。

### 推荐使用流程

1. 直接问：「总结一下我今天做了什么」「生成本周复盘」「看看这个月的时间花在哪些项目上」
2. 想做项目追踪：「这个月我在项目 A 上花了多少时间」
3. 想写进飞书：先看预览，确认后再写入一张日期页（不会覆盖已有日期页）
4. 怀疑没在记录时：「活动记录正常吗」——会跑自检告诉你哪里不对

### 已知局限

- 只统计 ActivityWatch 运行时段；未记录时间单独列出，不会当成摸鱼
- 记录的是前台窗口，不是后台标签页；不能识别两个同名窗口
- 「事项」由本地规则从窗口标题提炼（≤20 字），不调用外部模型；隐藏、网址类或过于宽泛的标题会被丢弃
- 项目归因靠关键词匹配，覆盖不完整（实测某月约 46%），未匹配分钟会同时展示，不建议当作 100% 准确
- 飞书表不会自动定时写入，每次都需要你确认（可以一次确认一批日期）
- 不读取浏览器历史、聊天记录；疑似含密码 / 链接的标题显示为 [已隐藏] 或 [URL omitted]
- 免安装试用模式仅支持 macOS 且只有 App 级数据；主体脚本跨平台，但安装引导按 macOS 写

### 隐私

所有活动数据只在本机处理，包内含没有任何遥测或第三方上传脚本；唯一的联网是访问本机 ActivityWatch API（127.0.0.1），以及你本人开启飞书扩展后由 lark-cli 写入你逐次确认的飞书表格。可用配置屏蔽指定应用或域名（deny_apps / deny_domains）。

## 同步步骤

- 改 README：先 `skillhubGetReadme(packageId=skl_computer-usage-summary)` 读现状 → 改本文档 → `skillhubUpdateReadme(packageId, contentJson)`，`contentJson` 是 Lark Blocks 根数组 JSON 字符串：`[{"block_type":5002,"sc_markdown":{"content":"<本文档 README 部分>"}}]`
- 审核中的版本已锁定。后续本地改动（--welcome、doctor 配置校验等）等 1.0.0 审核结束后发新版：更新 `manifest.json` 的 version + changelog，重新打包上传，`skillhubPublishUploadUrl → PUT zip → skillhubPublish(uploadKey, sha256, confirm=false) → 展示预览 → skillhubPublish(code, version, confirm=true)`
- 流程与驳回点以 `https://scys.com/skillhub/llms/skillhub-create-guide.md`、`skillhub-readme-guide.md`、`skillhub-review-standard.md` 为准
- 本文档只放公开说明；私人项目词、真实活动数据、飞书链接、凭据一律不进
