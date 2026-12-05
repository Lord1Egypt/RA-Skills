# 学习进度查询与复习规划 SOP（Study Progress & Review Planning）

## 1. 常用只读查询工具与串联方式（均仅需 `read` 权限）

根据学生提问按需组合以下只读工具（切勿编造 `course_id`）：

1. **我的课程列表**：调用 `list_my_courses`（支持按 `subject`、`system`、`keyword`、`page`、`page_size` 筛选），获取真实 `id`（即 `course_id`）、完成度、学习时长与 `learning_url`。
2. **单门课程进度与章节目录**：拿到真实 `course_id` 后，调用 `get_course_progress` 查看完成百分比、已完成状态、各章节概览及直接学习链接。
3. **班级待办与推送任务**：调用 `list_class_tasks`（`status` 可选 `pending` / `completed` / `all`，默认 `pending`，支持 `system` 与 `limit` 1–100 默认 30），列出老师推送且尚未完成的学习任务（若某任务 `resource_type` 为 `course` 且需要打开链接，请用其 `resource_id` 调用 `get_course_progress` 获取 `learning_url`，不要手工拼接 URL）。
4. **薄弱知识点盘点**：调用 `get_weak_knowledge_points`（支持按 `subject`、`system`、`limit` 筛选），定位掌握度偏低的知识点与优先攻克顺序。
5. **错题本汇总分析**：调用 `list_wrong_questions_summary`（支持 `subject`、`system`、`revise_status`：`unrevised` / `revised` / `all`、`limit`），获取未订正错题数、近 7 天新增数、学科分布、高频错题知识点与脱敏题干预览。

## 2. 隐私与课程体系边界说明

- **严格脱敏视图**：所有返回内容仅覆盖当前学生本人有权访问的数据，已自动过滤真实姓名、联系方式、教师隐私与内部私有存储地址，不包含他人课程或已撤权班级内容。
- **市场与课程体系过滤**：`system` 参数必须属于 `get_student_context` 返回的 `available_curriculums`；国际版账号不能筛选大陆 `CN-NC` 体系。

## 3. 制定可执行复习计划的输出模板

当学生说“帮我看看最近学得怎么样 / 给我定个周末复习计划”时，推荐依次汇总 `list_class_tasks`（待办）+ `get_weak_knowledge_points`（薄弱点）+ `list_wrong_questions_summary`（未订正错题）+ `list_my_courses`（进行中课程），输出清晰的三段式计划：

1. **最优先处理（今天先做）**：未完成的班级推送任务 + 进行中但临近收尾的课程（仅直接输出 `list_my_courses` / `get_course_progress` 返回的裸 `learning_url`，每条链接独占一行）。
2. **薄弱点与错题攻坚**：结合高频错题知识点与未订正错题摘要，按学科列出 2–3 个具体复盘目标（每项预计 15–25 分钟）。
3. **可选互动课加餐**：如果发现某个薄弱知识点缺少配套课程且学生 Key 具备 `generate` 权限，可主动询问“要不要我针对这个薄弱点为你生成一节互动复习课？”（获得确认后再切入 [AI 互动课程生成 SOP](course-generation.md)）。
