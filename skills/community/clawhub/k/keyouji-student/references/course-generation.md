# AI 互动课程生成 SOP（Interactive Course Generation）

## 1. 核验权限、配额与支持参数

1. 先调用 `get_student_context` 确认当前 Key 已启用 `generate` 权限；若只有 `read`，礼貌说明需要包含 `generate` 权限的学生 API Key（引导参阅 [安装与鉴权指引](setup-and-auth.md)）。
2. 调用 `get_generation_capabilities` 获取当前账号允许的课程体系（`available_curriculums`）、支持语言（`zh-CN` / `zh-TW` / `en-US`）、难度（`basic` / `intermediate` / `advanced`）、资料格式限制（`.pdf`、`.doc`、`.docx`、`.ppt`、`.pptx`、`.txt`，单文件 ≤ 20MB）以及配额状态（`quota_status`、`credits_remaining`、`can_generate`）。
3. 若 `can_generate` 为 `false` 或 `quota_status` 为 `exhausted`，直接告知学生当前建课点数不足，请先在课游记补充配额后再试，**不要强行调用建课接口**。

## 2. 收集建课需求并明确确认

向学生确认以下要素（缺项给合理建议即可，避免一次追问太多）：

- **课程主题（`topic`）**：必填（2–200 字），如“初中物理：电磁感应与法拉第定律”。
- **可选定制项**：`subject`（学科）、`grade`（1–12 年级）、`curriculum_system`（必须选自 `available_curriculums`，切勿跨市场乱填）、`language`（目标生成语言）、`difficulty`（`basic` / `intermediate` / `advanced`）、`requirements`（补充重点或例题偏好）。
- **是否附带本地学习资料（最多 3 份）**：
  - **本地文件读取确认红线**：在调用 `upload_study_material` 前，必须先向学生明确列出拟读取的本地文件名与用途（“仅用于生成本次互动课，上传至您本人的课游记私有存储”），获学生明确同意后，再传入 `file_path` 与 `confirmed_local_read: true` 上传并收集 `material_id`（随后以 `material_ids` 数组传给 `create_interactive_course`）。
- **发起前最终确认**：向学生展示主题、体系、语言、附件列表及“本次生成会消耗学生账号 AI 建课点数”的提示，获确认后再提交。

## 3. 提交异步建课、低频稀疏轮询与超时续查

1. 调用 `create_interactive_course` 提交异步生成（可传 `wait_seconds` 0–60 秒；默认 `0` 立即返回 `taskId`）。
2. 使用 `get_course_generation_status`（传入 `task_id` 与可选 `wait_seconds`）追踪进度，**严格遵守以下异步可靠性红线**：
   - **低频稀疏轮询**：每 10–20 秒轮询一次，不要高频刷接口。
   - **单轮总等待 ≤ 10 分钟**：避免阻塞当前对话回合。
   - **仅在阶段变化时汇报**：如 `queued` → `generating_outline` → `generating_detail` → `completed`，避免刷屏。
   - **超时或瞬态波动优雅降级**：如果本轮等待结束时仍未完成，**保留并明确告诉学生 `taskId`**，提醒其稍后直接说“帮我查一下刚才那节课生成好了吗”，下次直接调用 `get_course_generation_status` 续查，**绝对禁止重复调用 `create_interactive_course`（防止重复扣费建课）**。

## 4. 失败续跑（不新建重复课程）

- 若 `get_course_generation_status` 返回 `status: "failed"`：
  - 当 `retryable: true`（文档处理、大纲或详情生成步骤失败）时，征得学生同意后直接调用 `retry_course_generation`（传入同一 `task_id`）续跑，**不要重新创建新课程**。
  - 当 `retryable: false`（例如配额不足）时，按 `error_message` 提示学生处理原因。

## 5. 完成交付（裸绝对 URL 独占一行 + 媒体告警透传）

当 `status: "completed"` 时，按以下结构交付结果：

1. 简述生成的课程标题、课程体系与 `course_id`。
2. 如果返回的 `warnings` 非空（例如讲解语音仍在后台补充中），在同一条消息中如实转达，并安抚学生“互动课程主体已就绪，现在就可以先打开学习”。
3. 将工具返回的绝对学习链接 `learning_url` **作为裸 URL 独占一行**输出（不要使用 Markdown 链接括号包裹），例如：

```text
互动课程《电磁感应精讲》已经生成完成！讲解语音仍在后台补充中，不影响现在开始互动学习。

https://www.keyouji.com/course?id=<course_id>
```
