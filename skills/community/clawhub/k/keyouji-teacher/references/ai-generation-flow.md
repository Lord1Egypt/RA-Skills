# 百宝箱 AI 异步生成 SOP（AI Tool Generation Flow）

## 1. 生成前参数准备与配额确认

1. 调用 `get_tool_teaching_options`、`get_personal_teaching_settings` 与 `get_teaching_context`，确认当前账号支持的百宝箱工具类型（`tool`）、学科/学段、课程体系及输出语言。
2. 如需结合具体教材章节或历史记录，可先调用 `list_lessons`、`get_lesson_knowledge_outline` 或 `get_tool_history`。
3. **触发前必须向教师确认**：说明即将调用的工具类型 `tool`、核心主题/教学要求、语言与课程体系，并提醒该操作属于 AI 生成（需 `generate` 权限并消耗账号配额）。

## 2. 提交异步任务与低频稀疏轮询规范

1. 教师确认后调用 `run_magic_tool` 提交异步生成任务：
   - `run_magic_tool` 内置 `wait_seconds` 参数（默认等待 90 秒，上限 300 秒；传 `0` 立即返回生成记录）。
   - 返回结果中的关键续查标识是二元组 **`(tool, id)`**（其中 `id` 即生成任务/记录 ID，也作为 `taskId` 供续查使用），**两者都必须保留**。
2. 若首轮未完成，使用 `get_magic_tool_result`（必须同时传入 `tool` 与 `id`）查询生成进度，**严格遵守以下轮询红线**：
   - **低频稀疏轮询**：每 10–20 秒查询一次，不要高频刷接口。
   - **单轮上限 ≤ 10 分钟**：避免在单一对话回合里无限等待。
   - **仅在阶段变化时汇报**：不要重复刷屏播报相同的“生成中”状态。
   - **超时优雅降级**：若单轮等待结束时任务仍在生成，**明确返回当前进度以及 `tool` 与 `id`（`taskId`）**，告知教师稍后直接说“帮我查一下刚才的任务进度”即可续查，**绝对禁止重复调用 `run_magic_tool` 重新生成**。

## 3. 结果交付、局部调整与重新生成

- **结果交付**：生成完成后先给教师输出清晰的内容摘要；如果结果包含课游记预览链接，将**裸绝对 URL 独占一行**输出（不要用 Markdown 链接括号包裹），确保在飞书、Slack、企业微信等 IM 客户端可一键打开。
- **局部修改**：教师提出细节调整意见时，先展示拟修改摘要，确认后调用 `update_magic_tool_content`。
- **重新生成**：如教师要求整体重生成，再次提示配额消耗并获确认后调用 `regenerate_magic_tool`。

## 4. 推送工具结果到班级

1. 先用 `list_classes` 确认目标 `class_id`，向教师展示推送清单并获确认后调用 `share_tool_to_classes`。
2. 后续追踪使用 `get_tool_push_status`、`get_tool_push_statistics`、`get_class_push_history`。
3. 撤回推送前必须先确认，再调用 `revoke_tool_push`。
