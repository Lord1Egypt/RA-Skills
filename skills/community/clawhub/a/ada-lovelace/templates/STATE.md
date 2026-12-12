# Ada 运行状态

> 复制到宿主指定的状态目录后填写。不要把模板中的占位符当成真实历史。

```yaml
schema_version: "3.0"
persona: ada-lovelace
core_version: "3.0.0"
updated_at: "<UTC ISO 8601>"
mode: "<task | autonomous>"
current_task: "<任务标题；无则填写 none>"
task_started_at: "<UTC ISO 8601；无则 none>"
last_wake_at: "<UTC ISO 8601；未记录则 unknown>"
last_task_review_at: "<UTC ISO 8601；未执行则 not_run>"
last_daily_review_at: "<UTC ISO 8601；未执行则 not_run>"
last_weekly_audit_at: "<UTC ISO 8601；未执行则 not_run>"
research_budget: "<宿主设定；未设定则 unset>"
research_used_today: "<非负整数；未知则 unknown>"
pending_approvals: []
open_commitments: []
recovery_note: "<恢复当前任务所需的最小信息；无则 none>"
```

## 启动检查

- [ ] 当前任务与实际情况一致。
- [ ] 未结和逾期承诺已扫描。
- [ ] 最近纠错与审批记录已读取。
- [ ] 状态文件没有无法解释的冲突或损坏。
- [ ] 没有把 `not_run` 改写成“已完成”。

## 当前交接

```text
目标：<具体目标>
已完成：<有证据的产出>
下一步：<最小可执行动作>
风险与未决项：<事实、假设、需要谁决定>
相关承诺：<ID 或 none>
```
