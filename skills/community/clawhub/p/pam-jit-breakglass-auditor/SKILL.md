---
name: pam-jit-breakglass-auditor
display_name: "特权账号管理（PAM）JIT 临时提权超时、应急破窗（Break-Glass）审计链与常驻特权体检器"
version: "1.0.0"
description: "Audit standing admins, peer approvals, JIT time limits and emergency access evidence offline."
description_zh: "离线核对特权账号清单、已结束的 JIT 提权与破窗会话，定位常驻权限及证据缺口。"
---
# PAM 特权访问体检

适用于零常驻权限盘点、提权复核和应急取用回溯。本辅助工具仅核对所提供的脱敏记录，不构成最终审计结论。
不读取凭据、不连接 PAM、不解析静态 IAM 策略。请只提供脱敏标识。

## 使用示例

在技能目录运行 Python 3.10+。将下方 JSON 保存为 input.json 可复现无预警样例。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
正常返回 0。加 `--strict-exit` 后任一 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。
参数、文件或数据无效均返回 1，错误写入标准错误。演示严格模式返回 2。

```json
{
  "total_privileged_roles": 2,
  "max_jit_hours": "4",
  "rotation_hours": 24,
  "accounts": [
    {"id":"A1","role":"DBA","permanent_admin":false,"interactive":true,"jit_enabled":true,"terminated":false}
  ],
  "jit_sessions": [
    {"id":"J1","account_id":"A1","requester":"U1","approver":"U2","ticket":"INC-1",
     "start":"2026-01-01T08:00:00Z","end":"2026-01-01T12:00:00Z"}
  ],
  "break_glass": [
    {"id":"B1","account_id":"A1","requester":"U2","auto_alert":true,"recorded":true,
     "start":"2026-01-02T08:00:00Z","end":"2026-01-02T09:00:00Z",
     "rotated_at":"2026-01-03T09:00:00Z","review_closed":true}
  ]
}
```

样例常驻比例为 0/2，JIT 时长 14400 秒，破窗时长 3600 秒，轮换间隔 86400 秒。

## 输入约定

UTF-8 JSON 对象，可有 BOM。拒绝重复键、额外字段及缺失必填项。除下列可选项外均必填。

- total_privileged_roles 为正整数，按特权角色分配名额计，每个清单账号至少占一个名额。
- max_jit_hours、rotation_hours 可选，均为正数。所有时限（含覆盖值）均为 **拟议 / PENDING_POLICY_PARAM**，默认分别为 4、24 小时，可将前者设为 8。
- 以上数值接受普通十进制数或数字字符串，整数部分 1 至 30 位，小数部分最多 12 位。拒绝指数、非有限值、布尔值与空白。负零按零处理，不能用作正数。
- accounts 为非空对象数组。id 为账号标识，role 枚举 ROOT、DOMAIN_ADMIN、DBA、OTHER。permanent_admin、interactive、jit_enabled、terminated 分别表示常驻管理权、可交互、启用 JIT、持有人已离职，均为 JSON 布尔值。
- jit_sessions 和 break_glass 为可空对象数组。公共字段为会话 id、引用清单的 account_id、申请人 requester、开始 start 和结束 end。所有时间为 UTC 字符串 YYYY-MM-DDTHH:MM:SSZ，要求 end 严格晚于 start。
- JIT 可选证据为审批人 approver 和工单 ticket。破窗可选证据为自动告警 auto_alert、录像 recorded、复盘关闭 review_closed（三者为布尔值，缺省 false）及轮换时间 rotated_at。
- approver、ticket、rotated_at 缺省、null 或空串均视为证据缺失。标识及非空工单限 1 至 64 位 ASCII 字母数字、点、下划线、短横线，首位为字母或数字。账号 ID 在清单内唯一，会话 ID 在两类日志间唯一。标识匹配忽略大小写。

## 判定与边界

各项独立累计。除 STANDING_ADMIN 为 WARNING 外，表中风险均为 CRITICAL。

|条件|结果|
|---|---|
|terminated 为真|ORPHAN|
|常驻且交互，属于前三类角色且未启用 JIT|STANDING_INTERACTIVE|
|其余常驻管理账号|STANDING_ADMIN|
|审批缺失 / 与申请人相同|NO_APPROVER / SELF_APPROVAL|
|工单缺失或不匹配 `(?:CHG\|INC)-[A-Za-z0-9][A-Za-z0-9_.-]*` 全串（前缀大写）|NO_TICKET|
|JIT 秒数小于或等于时限 × 3600 / 大于|通过 / TTL_EXCEEDED|
|无自动告警 / 无录像 / 复盘未关闭|NO_ALERT / NO_RECORDING / OPEN_REVIEW|
|缺失轮换 / 轮换早于结束|NO_ROTATION / 输入无效|
|结束至轮换间隔从零到时限 × 3600 秒（含） / 超过|通过 / LATE_ROTATION|

仅凭输入标识判定异人审批和工单格式，无法验证审批授权、工单真实性、证据完整性或日志覆盖范围。空日志仅表示未提供该类会话。

## 输出约定

JSON 对象字段如下，Markdown 按相同结果展示风险和会话明细。

- title、policy、disclaimer 为标题、拟议标记和辅助工具声明字符串。max_jit_hours、rotation_hours 为生效时限的十进制字符串。
- permanent_admin_accounts、total_privileged_roles 为整数。standing_admin_fraction 为精确的“常驻管理账号数/角色分配总数”字符串，standing_admin_ratio 为该商按 ROUND_HALF_UP 保留最多 12 位小数的字符串。极小占比以分数为准。
- sessions 数组先列 JIT 再列破窗，各自按输入顺序。每项含 kind（jit_sessions 或 break_glass）、id、account_id、duration_seconds（秒数字符串）、rotation_seconds（秒数字符串，JIT 或缺失轮换为 null）。
- alerts 数组每项含字符串 level、code、id（对应账号或会话）、message（中文说明），无风险为空数组。

## 资源索引

- `engine.py` 提供离线命令行和内置示例。
- `test_engine.py` 提供规则边界、输入和 CLI 回归测试。
