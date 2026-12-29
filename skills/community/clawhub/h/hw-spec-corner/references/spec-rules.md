# 规格/corner 输入契约规则与 JSON Schema

## 1. 输入 Schema

顶层为 JSON 对象：
- `project`：项目名（字符串，可选但建议填写）。
- `params`：非空数组，每项是对象，字段如下：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `name` | string | 是 | 参数唯一名，不得重复 |
| `role` | string | 建议必填 | `voltage` / `current` / `temperature` / `power` / `transient` / `lifetime`；必需角色为 `voltage`、`current`、`temperature` |
| `min` | number | 是 | 下限（拒绝 `true`/`false` 布尔值当数字） |
| `max` | number | 是 | 上限（`min <= max`） |
| `nom` | number | 否 | 标称值（填写时须在 `[min, max]` 内） |
| `unit` | string | 是 | 须与 `role` 的单位集一致（见下） |
| `source` | string | 是 | 非空出处（如「客户规格书 v1.3 第 3.1 节」「评审纪要 #2」），禁止无出处裸数字 |

角色允许单位集：
- `voltage`：`V`、`mV`
- `current`：`A`、`mA`、`uA`、`µA`
- `temperature`：`degC`、`℃`
- `power`：`W`、`mW`
- `transient`：`A/us`、`A/μs`、`A/ms`
- `lifetime`：`h`、`cycle`、`cycles`、`次`

注意：单位只做角色白名单匹配，**不做跨单位自动换算**（如 `12 mV` 与 `0.012 V` 混用要人工先统一口径，防止把 mV 数值当 V 读入）。歧义拼写如 `mohm`/`MΩ` 不在任何角色单位集内，直接拒绝。

## 2. 规则表

| 规则码 | 触发条件 | 结果 |
|---|---|---|
| `SPC-SCHEMA-TYPE` | 数组项不是对象 | ERROR |
| `SPC-MISSING-NAME` | 缺非空 `name` | ERROR |
| `SPC-DUPLICATE-PARAM` | `name` 重复 | ERROR |
| `SPC-INCOMPLETE-TRIPLE` | `min`/`max` 非数值或 `unit`/`source` 为空 | ERROR |
| `SPC-RANGE-INVERTED` | `min > max` | ERROR |
| `SPC-NOMINAL-NOT-NUMERIC` / `SPC-NOMINAL-OUTSIDE-RANGE` | `nom` 非数值或越界 | ERROR |
| `SPC-UNIT-ROLE-MISMATCH` | `unit` 不在 `role` 允许单位集内 | ERROR |
| `SPC-REQUIRED-ROLE-MISSING` | 缺 `voltage`/`current`/`temperature` 任一必需角色 | ERROR |
| 未声明 `transient` / `lifetime` | 可选但关键的瞬态/寿命约束缺失 | 记入 `unverified`（状态 `PASS_WITH_UNVERIFIED`） |
| 未知 `role` 字符串 | 不在已知角色表 | 记入 `unverified`（不静默视为已核对） |

## 3. 退出码与状态语义（A2/A5 纪律）

- 退出码 `0`：`errorCount == 0`。此时 `status` 仍可能是 `PASS_WITH_UNVERIFIED`——**必须读取 `unverified` 字段，不能把退出码 0 当成「全部边界已验证」**。
- 退出码 `1`：有规则 ERROR，`status = FAIL`。
- 退出码 `2`：参数用法错、文件不存在、JSON 解析失败、顶层不是对象或 `params` 为空数组。
