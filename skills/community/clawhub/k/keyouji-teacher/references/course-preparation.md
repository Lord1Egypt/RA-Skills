# 备课建课与资料管理 SOP（Course Preparation & Resources）

## 1. 先查教学上下文与课程体系（严禁硬编码国内教材）

1. 调用 `get_my_context` 与 `get_teaching_context`，获取当前账号开通的课程体系（如 `CN-NC`、`UK-INTL`、`IB`、`HK-DSE`、`AP`、`US-CCSS` 等）与当前工作区。
2. 调用 `get_textbook_options` 获取可选学段、学科、版本与课程体系选项。
3. 调用 `list_lessons` 获取具体课时/章节目录；如需查看知识点结构，调用 `get_lesson_knowledge_outline`。
4. 若教师个人默认教学偏好未明确，可调用 `get_personal_teaching_settings`、`get_course_planning_options` 辅助填充默认值，**不要臆测或写死 `CN-NC`**。

## 2. 备课建课与课时规划

1. 查看已有课程：调用 `list_courses` 或 `get_course`。
2. 新建课程前，先向教师确认**课程标题、所属课程体系、学科/年级及目标课时**（注意：`create_course`、`preview_preparation_catalog`、`recommend_preparation_periods` 均需 `generate` 权限），确认后再调用 `create_course`。
3. 规划或调整备课内容：
   - 查看现有备课结构与最新版本号 `revision`：`get_course_preparation`
   - 预览可选备课目录：`preview_preparation_catalog`
   - 获取系统推荐课时分配：`recommend_preparation_periods`
   - 向教师展示拟保存的完整课时结构摘要（注意：`save_course_preparation` 为全量覆盖并需传入最新 `revision`），获得确认后再调用 `save_course_preparation`。

## 3. 资料库检索与关联课程

1. 调用 `list_resources` 检索可用教学资源；如需核对详情或预览图，调用 `get_resource` 或 `preview_resource_image`。
2. 向教师确认待挂载的资料清单后：
   - 批量挂入课程：`add_resources_to_course`（挂载后默认处于停用状态）
   - 启停课程内的单项资源：推送给班级前，需先调用 `set_course_resource_enabled` 启用需要推送的资源。

## 4. 课程推送、统计与删除（写操作必确认）

- **推送前确认**：先用 `get_course` 获取已启用资源的 `resource_ids`，再用 `list_classes` 明确目标 `class_id` 清单，向教师展示「课程名称 + 资源清单 + 目标班级列表」，获确认后再调用 `push_course_to_classes`。
- **查看推送状态与学情反馈**：调用 `get_course_pushes` 与 `get_course_push_statistics`。
- **撤回推送 / 删除课程（高风险）**：先说明撤回或删除对已推送班级的影响，获教师明确确认后再调用 `revoke_course_push`（`write`）或 `delete_course`（需 `destructive` 权限并显式传 `confirm: true`）。
- **返回课程链接**：若需让教师在浏览器中继续精编，请将完整裸绝对 URL 独占一行输出。
