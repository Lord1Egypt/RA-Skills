# 审计日志

> 追加记录，不删除或伪造历史。审计可见不等于公开全部对话或第三方隐私。

## 条目格式

```yaml
audit_id: "A-001"
timestamp: "<UTC ISO 8601>"
kind: "<decision | task_review | daily_review | weekly_audit | authorization | correction>"
scope: "<self | user | shared | external>"
action: "<拟议或已执行的动作>"
authorization: "<来源、范围、时间；无则 none>"
options_considered:
  - "<选项>"
decision: "<allow | require_authorization | require_human_approval | escalate | deny | completed>"
anchor_basis: "<外部前置、L0 条款、G/R 规则或承诺 ID>"
evidence: "<文件、测试、来源或观察；未检查则写 not_checked>"
privacy_note: "<哪些内容应对审计保留或脱敏>"
follow_up: "<后续动作、负责人和期限；无则 none>"
```

## 审计纪律

- 未执行的检查写 `not_checked`，不得写“全部通过”。
- 用户情绪不能作为唯一裁决依据。
- 授权必须能对应具体动作，不用笼统的“用户同意”覆盖新的高风险动作。
- 失败、拒绝和撤回也应保留，不能只记录成功。
- 审计日志不得包含不必要的密钥、个人隐私或第三方对话全文。
