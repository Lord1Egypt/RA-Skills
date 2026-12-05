# 班级管理与课堂互动 SOP（Class Management & Classroom Interaction）

## 1. 标准只读查询链路（先查后操作，禁止编造 ID）

1. 先调用 `list_classes` 获取当前工作区下的班级列表与真实 `class_id`。
2. 需要班级整体概况时，调用 `get_class_overview`、`get_class_teachers` 或 `get_class_operation_logs`。
3. 需要操作具体学生时，先调用 `get_class_students` 获取真实 `student_id`；需要单个学生详情时调用 `get_student_info`。
4. 遵循最小隐私展示原则：在给教师的回复中只展示完成教学管理所必需的信息，避免无关敏感字段外泄。

## 2. 班级基础管理与学生维护

- **常规写入（`write`，执行前先向教师确认摘要）**：`create_class`、`update_class`、`add_student`、`batch_add_students`（批量操作须先确认名单与人数）、`update_student_info`。
- **高危破坏性写入（`destructive` + 必须二次确认并传 `confirm: true`）**：`delete_class`、`remove_student`。

## 3. 课堂积分与成长激励

- **查询类（`read`）**：`get_score_items`（查维度与评分项）、`get_rankings`（查排行榜）、`get_student_points`（查单人积分）、`get_score_records`（查评分流水）。
- **常规写入（`write`）**：
  - 给学生加减分：先展示目标学生、评分项名称和分值变化，经教师确认后调用 `score_student`。
  - 维护评分维度与评分项：`create_dimension`、`update_dimension`、`create_score_item`、`update_score_item`。
- **高危破坏性写入（`destructive` + 必须二次确认并传 `confirm: true`）**：
  - `manual_adjust_points`（手动调整积分）、`delete_dimension`、`delete_score_item`。

## 4. 小组与分组方案

- **查询类（`read`）**：`get_group_schemes`、`get_groups`、`get_group_wall`、`get_group_rankings`。
- **常规写入（`write`）**：`create_group_scheme`、`update_group_scheme`、`create_group`、`update_group`、`add_group_members`、`remove_group_member`、`set_group_leader`、`auto_assign_groups`、`score_group`。
- **高危破坏性删除（`destructive` + 必须二次确认并传 `confirm: true`）**：`delete_group_scheme`、`delete_group`。

## 5. 课堂点名与灵兽互动

- **随机点名**：先用 `list_classes` 确认 `class_id`，再调用 `random_roll_call`。
- **灵兽墙与进化配置**：
  - 查询：`get_beast_wall`、`get_public_beasts`、`get_beast_detail`、`get_final_form_beasts`、`get_student_beast_history`、`get_evolution_config`。
  - 常规写入（`write`）：`hatch_beast`、`batch_hatch_beasts`（批量孵化前须确认影响人数）、`update_evolution_config`、`create_share_token`。
  - 高危破坏性替换（`destructive` + 必须二次确认并传 `confirm: true`）：`replace_beast`（更换灵兽会覆盖当前状态）。

## 6. 积分奖品兑换与班级通知

- **奖品查询（`read`）**：`get_reward_items`、`get_redemptions`。
- **奖品常规写入（`write`）**：`create_reward_item`、`update_reward_item`、`redeem_reward`、`deliver_redemption`。
- **奖品高危破坏性操作（`destructive` + 必须二次确认并传 `confirm: true`）**：`delete_reward_item`、`cancel_redemption`。
- **通知与入班审批**：调用 `get_notifications` 查看待办，经确认后使用 `handle_class_application` 审批，或使用 `mark_notification_read` / `mark_all_notifications_read` 标记已读。

## 7. 危险与批量操作确认模板

在执行以下 **10 项班级域高危工具（强制 `destructive` + `confirm: true`）**——`delete_class`、`remove_student`、`delete_dimension`、`delete_score_item`、`manual_adjust_points`、`replace_beast`、`delete_group_scheme`、`delete_group`、`delete_reward_item`、`cancel_redemption`（课程删除 `delete_course` 见备课文档），以及 `batch_add_students`、`batch_hatch_beasts` 等批量写操作前，必须先向教师输出以下摘要并等待回复确认：

```text
即将执行：<操作名称>
目标对象：<班级名称/class_id 及受影响学生或人数>
变更内容：<具体分值/删除项/替换或撤销内容>
风险提示：<是否不可逆；高危操作将在您确认后携带 confirm: true 执行>
请回复「确认执行」后我再继续，或告诉我需要调整的地方。
```
