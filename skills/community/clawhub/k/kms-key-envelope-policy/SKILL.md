---
name: kms-key-envelope-policy
display_name: "云端 KMS 密钥轮换周期、信封加密（Envelope Encryption）与双人审批销毁合规审计器"
version: "1.0.0"
description: "Offline checks for customer-managed key lifecycle, effective grants, deletion approvals and DEK controls."
description_zh: "离线核查客户管理密钥清单、有效授权、销毁审批、信封加密与跨区容灾配置。"
---
# KMS 密钥静态核查

适用于权限复核、密钥销毁前检查和容灾演练准备。本工具仅辅助静态核查，不构成最终审计结论。授权范围和审批人身份须人工核实。
所有阈值、分级及规格清单均为**拟议 / PENDING_POLICY_PARAM**，需按项目核定。

## 使用示例

在技能目录运行，Python 3.10+，仅需标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input inventory.json --format json --strict-exit
python -X utf8 engine.py --input inventory.json --format md --strict-exit
```

必须二选一传入 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
参数或输入错误退出 1。有效输入默认退出 0，加 `--strict-exit` 后仅 CRITICAL 退出 2。
演示含正常及风险密钥。以下 inventory.json 示例应返回 OK 和退出码 0。

```json
{
  "as_of": "2026-01-01",
  "limits": {"rotation_days": 365, "rewrap_days": 90, "ttl_seconds": "300.00"},
  "keys": [{
    "id": "key-A", "spec": "AES_256", "annual_rotation": true,
    "created": "2024-01-01", "last_rotation": "2025-01-01",
    "last_rewrap": "2025-12-01", "ttl_seconds": 300,
    "region": "zone-A", "replicas": ["zone-B"], "dr_tier": "cross_region",
    "grants": [
      {"principal": "ops", "actions": ["kms:ScheduleKeyDeletion", "kms:PutKeyPolicy"]},
      {"principal": "app", "actions": ["kms:Encrypt", "kms:Decrypt"]}
    ],
    "deletion": {
      "requested_on": "2025-12-30", "delete_on": "2026-01-06",
      "requester": "ops", "approvers": ["review-A", "review-B"]
    }
  }]
}
```

## 输入契约

UTF-8 JSON 对象，可带 BOM。示例列出全部字段，仅 limits、其各项和 deletion 可省略。拒绝未知、重复字段。字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括经 JSON 转义传入的字符。
日期使用 YYYY-MM-DD 日历日。标识区分大小写，限 ASCII 字母或数字开头，后续可加点、下划线、冒号和连字符，总长 1 至 128。请使用脱敏且唯一的主体和区域代号。
数值为非负十进制 JSON 数或同格式字符串，整数部分最多 30 位，小数最多 12 位，禁止多余前导零、指数、非有限值和布尔值。负零归零。

- as_of 为核查日。limits.rotation_days、rewrap_days 为正整数天，ttl_seconds 为非负秒，可含小数。
- keys 为非空对象数组。id 唯一。spec 为 1 至 64 位 ASCII 字母、数字或下划线，忽略大小写。annual_rotation 为是否启用年度自动轮换的布尔值。
- created 是创建日。last_rotation 为最近轮换日，null 表示从未轮换，按创建日起算。last_rewrap 取所覆盖 DEK 中最早的最近封装日，首次封装也计入。两日均须在创建日与核查日之间，含端点。ttl_seconds 取明文缓存最大秒数。
- region 为主区域，replicas 为不重复的其他区域标识数组，可空。dr_tier 取 local 或 cross_region。
- grants 为该密钥的非空有效授权对象数组。principal 为具体主体标识，可跨行重复。actions 为非空字符串数组，限单独的 `*` 或 `kms:` 后接 1 至 80 个 ASCII 字母、数字、`*`、`?`。动作忽略大小写，`*` 匹配任意长度，`?` 匹配一字符，按完整动作匹配。
- deletion 仅用于待销毁密钥。最近轮换及封装日 ≤ requested_on ≤ as_of ≤ delete_on。requester 为申请人，approvers 为不重复的已批准人员标识数组，可空。

## 规则与边界（拟议 / PENDING_POLICY_PARAM）

|检查|触发条件|级别与代码|
|---|---|---|
|年度自动轮换|关闭|WARN AUTO_OFF|
|轮换间隔|超过 rotation_days（默认 365 天）且不超过两倍|WARN ROTATION_OVERDUE|
|轮换间隔|超过两倍上限|CRITICAL ROTATION_OVERDUE|
|规格|RSA_512、RSA_768、RSA_1024、DES、3DES、TDEA|CRITICAL WEAK_SPEC|
|其他规格|除上述及 SYMMETRIC_DEFAULT、AES_256、RSA_2048、RSA_3072、RSA_4096 外|WARN UNKNOWN_SPEC|
|总等待期|delete_on 减 requested_on 小于 7 天，含同日|CRITICAL SHORT_WAIT|
|审批|少于两人或申请人参与审批|CRITICAL DUAL_CONTROL|
|全权限|`*` 或 `kms:` 后全为星号，同主体省略重叠告警|CRITICAL WILDCARD|
|职责分离|同密钥同主体兼有任一管理和任一使用动作|CRITICAL ROLE_OVERLAP|
|封装间隔|超过 rewrap_days（默认 90 天）|WARN REWRAP_OVERDUE|
|明文缓存|超过 ttl_seconds（默认 300 秒）|CRITICAL TTL_EXCEEDED|
|跨区副本|cross_region 无副本|CRITICAL DR_MISSING|
|本区限定|local 有副本|WARN DR_EXTRA|

管理动作限 kms:ScheduleKeyDeletion、kms:PutKeyPolicy，使用动作限 kms:Encrypt、kms:Decrypt。
恰好达到周期或缓存上限、等待满 7 天、两名独立审批人均通过对应检查。

## 输出与局限

JSON 顶层含 as_of、policy（拟议标记）、disclaimer（辅助工具声明）、limits（三项生效上限）、status（CRITICAL 优先于 WARN，无告警为 OK）、keys。
keys 按输入顺序输出 id、rotation_age_days、rewrap_age_days、ttl_seconds、waiting_days（非待销毁为 null）、alerts。
所有数值输出为无多余小数零的十进制字符串。alerts 为对象数组，每项含 level、code（见表）、message（中文纯文本提示）。告警中的规格统一大写，密钥和主体标识保留原样。

Markdown 提供参数、明细及风险提示。明细表和风险提示中的密钥标识，以及提示中的告警代码、主体标识和规格均使用行内代码。渲染后 `key.A.v1` 与 `key._A_.v1` 仍可区分，`ops.__x__.id` 中的下划线也会保留。

须事先合并 IAM 与资源策略，处理拒绝、条件、继承和主体别名，仅提交适用于本密钥的有效允许动作。工具不解析原始策略，不访问云端，不验证审批真实性、副本可用性或算法安全性，不执行轮换或销毁。请勿提交密钥材料。

## 资源索引

- `engine.py` 提供命令行、演示和报告。
- `test_engine.py` 提供边界、输入和命令行回归测试。
