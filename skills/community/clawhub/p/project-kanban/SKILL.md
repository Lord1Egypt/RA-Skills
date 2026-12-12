---
name: ai-taREDACTED-SECRET
display_name: AI任务项目管理优化
display_name_en: AI Task Project Optimization
description: Read-only skill that scans local work records of 69 AI tool sources (68 tools) and aggregates project-level task lists, statuses, blockers, and next steps, delivering a Markdown report plus a self-contained HTML dashboard with multi-dimensional statistics and smart alerts. Activates when the user asks to summarize, track, or report AI tool project task progress. Never modifies source data.
description_zh: 只读扫描本机 69 条 AI 工具来源（68 个工具）的工作记录与进度信息，按项目/工具维度汇总任务清单、完成状态、阻塞问题与下一步待办，输出「Markdown 报告 + 自包含 HTML 任务看板」双交付物，含阻塞预警、停滞提醒、负载分布与数据源健康等智能提示。全程只读，不修改任何源数据。
description_en: Read-only skill that aggregates project-level task progress from local AI tool work records (69 sources, 68 tools), delivering a Markdown report plus a self-contained HTML dashboard with multi-dimensional statistics and smart alerts. Never modifies source data.
examples_zh:
- "统计我本机各 AI 开发工具的项目任务进度"
- "汇总各项目当前的阻塞问题和下一步待办"
- "生成一份任务进度 HTML 看板"
examples_en:
- "Summarize project task progress across my local AI tools"
- "List current blockers and next steps per project"
- "Generate an HTML task progress dashboard"
version: 1.0.0
author: "钟永林"
---

# AI 任务项目管理优化

只读扫描本机各主流 AI/Agent 开发软件对应文件夹内的工作记录与进度信息，按项目/工具维度汇总当前任务清单、完成状态、进行中事项、阻塞问题、最近更新和下一步待办，输出**文字报告 + 自包含 HTML 任务看板**双交付物。只做只读分析，绝不修改任何源数据。

## 数据源覆盖

完整 **69 条来源（68 工具）四层矩阵**与分层检测方式见 `@references/tool-registry.md`（权威同步源，与 Token看板等技能共用）：

- **A 国外 CLI/Agent（13）**：Claude Code、Codex、Gemini CLI、Aider、Cline、Roo、Kilo、OpenCode、OpenHands、SWE-agent、Warp、Codeium/Windsurf、DeepSeek Harness
- **B 国外 IDE/编辑器（8）**：Cursor、Copilot、JetBrains AI、Tabnine、Amazon Q、Zed、Continue、Cody
- **C 国产工具（30）**：WorkBuddy、CodeBuddy、豆包桌面/工作、千问办公/桌面、Trae、通义灵码、QoderWork CN、Comate、CodeGeeX、MarsCode、Kimi、Cherry Studio、秒哒、ZCode、WPS灵犀、飞书aily、纳米Work、库库AI、Skywork、商汤小浣熊、MiniMax Code、Marvis、AutoClaw、TeleAgent、有道龙虾、EasyClaw、AiPy、Loomy 等
- **D 云端/垂直（17）**：Devin、Augment Code、Replit Agent、Factory AI、Bolt.new、v0、Lovable、CodeRabbit、Qodo、Sourcery、Snyk、Semgrep、SonarQube、Gemini Code Assist、Codestral、Framer AI、Durable

## 标准工作流程

1. **体检（首次必做）**：探测各数据源目录是否存在、记录结构是否与预期一致。字段漂移先记录漂移点再降级处理，不凭假设写死解析。体检输出必须脱敏（只含目录名、字段名与类型）。
2. **采集**：只读扫描各工具记录目录，提取任务元数据（标题、状态、时间戳、待办标记），按任务 ID/标题去重，可重复执行。
3. **聚合**：产出统计数据集，回复中先给文字摘要（总任务数、各状态分布、工具数、项目数、阻塞数）。
4. **双交付**：先输出 Markdown 报告（章节结构见 `@references/output-spec.md`），再按 `@templates/dashboard.template.html` 生成自包含 HTML 任务看板写入 `output/`。用户只要一句话结论时执行到第 3 步即可。

## 权限边界（硬约束）

- **只读**：绝不修改、移动、删除任何 AI 工具原始文件；产物只写入独立目录（`output/`）。
- **脱敏**：不读取、不输出代码内容、对话正文、Prompt 全文；报告只含任务元数据。
- **不联网**：不上传数据，不执行远程脚本。
- **隔离**：采集缓存与报告产物与源数据物理隔离。

## 统计口径（摘要）

- 任务 = 记录中可辨识的工作单元；无法辨识的不计入任务数，标注"记录数"。
- 状态四分类：已完成 / 进行中 / 阻塞 / 待开始；无法判定标"状态未知"，不推测。
- 去重：同项目同任务按 ID 或标题去重；跨工具同名任务按项目归并。
- 阻塞判定：记录含 blocked/阻塞/卡住标记，或超 7 天无更新（后者须标注"推断为阻塞"）。
- 完成率 = 已完成数 ÷ 已判定状态任务数。
- 完整口径与报告章节规范见 `@references/output-spec.md`。

## 国产客户端识别要点

- 普通聊天正文通常不在本地（服务端账号体系），按"元数据 + 行为痕迹"两层采集，不因拿不到正文判定无数据。
- sqlite 库（千问 agents.db、Trae database.db）只读直查（mode=ro），客户端运行中可读。
- IndexedDB LevelDB 默认 Snappy 压缩，strings 读不到中文，需解压库解析，失败降级"结构就绪"。
- 豆包 Agent 模式（trajectory.jsonl）与千问 agents.db 是信息量最大的两个源，优先采集。

## 异常处理

- 数据源不存在：跳过并标注"未探测到"，绝不编造数字。
- 字段漂移：降级"结构就绪"，只统计能确认的字段。
- 空数据：生成空态报告与空态看板，明确告知需要哪些目录。
- 未知工具：计入"记录数"而非"任务数"，提示用户可补充适配。
