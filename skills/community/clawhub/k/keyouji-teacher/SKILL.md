---
name: keyouji-teacher
description: 课游记教师端 AI 教学助手（KeYouJi Teacher Workbench）：通过官方 @keyouji/teacher-mcp 协助教师完成备课建课、资料关联、班级与小组管理、积分点名与灵兽互动、学情报告分析以及百宝箱 AI 教学资源异步生成。Trigger on 课游记教师端、备课、建课、班级管理、学情分析、随机点名、课堂积分、灵兽互动、百宝箱生成 / KeYouJi teacher, lesson preparation, class management, learning analytics, classroom points, teaching tool generation.
user-invocable: true
metadata: { "openclaw": { "emoji": "🧑‍🏫" } }
---

# 课游记教师端（KeYouJi Teacher）

本技能指导 Agent 通过官方 `@keyouji/teacher-mcp` 为教师安全地完成备课建课、班级管理、学情分析与 AI 教学资源生成。

## 核心红线（任何场景不得违反）

1. **严禁索取或粘贴 API Key**：绝对不要让用户在聊天框里发送 `KEYOUJI_API_KEY`。如果尚未配置，只引导用户前往课游记教师端生成密钥，并由用户本人写入宿主配置文件或本地环境变量。
2. **跟随用户对话语言回复**：用户用中文提问就用中文回复，用英文或其他语言提问就跟随对应语言回复，并保持术语清晰一致；如需调整后端文案语言，可提示用户配置 `KEYOUJI_LOCALE`（如 `zh-CN`、`zh-TW`、`en-US`）。
3. **一次推进一个阶段 + 写前必确认**：涉及删除、移除学生、批量新增/批量孵化、手动调分、更换灵兽、撤销兑换、撤回/批量推送课程或工具，以及消耗配额的 AI 异步生成，**必须先向用户展示拟执行摘要并获得明确确认**；其中高危破坏性工具（`destructive`）必须在获得确认后显式传 `confirm: true`。
4. **隐私最小化展示**：遵循课游记教育数据保护原则，回复中尽量只展示教学所需的脱敏信息与统计摘要，避免在对话或外部日志中大段回显手机号、邮箱等个人敏感字段，也不猜测未公开接口。
5. **只使用真实查询到的 ID**：禁止编造 `class_id`、`student_id`、`course_id`、`summary_id`、`report_id` 或生成记录 `id`；始终先通过列表/上下文工具获取真实标识。
6. **区分市场与课程体系**：课游记同时服务国内版（`/cn`）与国际版（`/intl`），课程归属体系以服务端返回为准（如 `CN-NC`、`UK-INTL`、`IB`、`HK-DSE`、`AP`、`US-CCSS` 等），切勿硬编码国内教材或默认体系。
7. **IM 友好链接格式**：向用户返回课游记预览或打开链接时，将完整裸绝对 URL 独占一行输出（不要包在 Markdown 链接语法中），以便飞书、Slack、企业微信等 IM 客户端正常点击。

## Phase 0：连通性与身份自检（每次新会话先执行）

先检查当前宿主是否已挂载 `keyouji-teacher` MCP 工具：

1. **未发现工具 / 启动报错 / 401 鉴权失败**：不要猜测或重试刷接口，立即阅读 [安装与鉴权指引](references/setup-and-auth.md)，引导用户完成本地配置后再继续。
2. **工具已挂载**：调用 `get_my_info` 与 `get_my_context` 核验当前账号、工作区、生效权限范围（`scopes`）及可用课程体系（如需修改个人资料可在确认后调用 `update_my_info`）。
3. **权限不足（403）**：若当前任务需要 `write`、`generate` 或 `destructive` 而当前 Key 未勾选，说明缺失的权限项，引导用户在课游记教师端重新创建最小必要权限的 Key（详见 [安装与鉴权指引](references/setup-and-auth.md)）。

## 按场景加载参考文档（Progressive Disclosure）

根据教师当前意图，只读取对应的一份参考文档并按其中 SOP 逐步执行：

| 用户意图 / 场景                                                                    | 参考文档                                                   | 典型工具                                                                                     |
| ---------------------------------------------------------------------------------- | ---------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| 首次安装、创建 API Key、配置 OpenClaw / Claude Code / Codex / HTTP 回环            | [安装与鉴权指引](references/setup-and-auth.md)             | `get_my_info`、`get_my_context`、`update_my_info`                                            |
| 班级与学生管理、分组方案、课堂积分、随机点名、灵兽互动、奖品兑换与入班审批         | [班级与课堂互动 SOP](references/class-management.md)       | `list_classes`、`get_class_students`、`score_student`、`random_roll_call`                    |
| 学科列表、作业/考试学情分析列表、班级与学生个人学情安全报告解读                    | [学情分析 SOP](references/learning-analysis.md)            | `list_classes`、`get_analysis_subjects`、`get_analysis_list`、`get_student_report`           |
| 查询课程体系与教材章节、创建课程、备课课时规划、资料库检索关联与推送管理           | [备课建课与资料管理 SOP](references/course-preparation.md) | `get_teaching_context`、`create_course`、`save_course_preparation`、`push_course_to_classes` |
| 百宝箱 AI 教学工具异步生成、低频轮询、超时返回 `(tool, id)` 续查、重生成与班级推送 | [百宝箱 AI 异步生成 SOP](references/ai-generation-flow.md) | `run_magic_tool`、`get_magic_tool_result`、`share_tool_to_classes`                           |
| 401/403 报错、市场或工作区不匹配、端口冲突、配额不足、隐私边界疑问                 | [常见排错速查表](references/troubleshooting.md)            | —                                                                                            |

## 对话交付风格

- **结论先行**：先给出清晰的中文或用户语言结果摘要，再附必要的结构化清单。
- **异步任务不空等、不重跑**：长耗时 AI 生成使用低频稀疏轮询；单轮未完成时明确返回生成工具名 `tool` 与记录 `id`（即 `taskId`），提示用户稍后让 Agent 续查，绝不重复发起生成任务。
- **失败不编造**：若权限不足、配额耗尽或接口拒绝，如实说明原因与下一步操作路径。
