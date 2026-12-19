# 统一结果契约与共享骨架 Schema（S1–S4）§16.25

> 适用对象：ct-base 底座及全部 CT 技能（尤其 B 档数据链）。
> 本文是 ct-base 四个共享件的**字段级契约真源**：S1 `CheckResult`、S2 `TaskGraph`、S3 `DerivationBase`、S4 `SkillStateMachine` / preflight。
> 实现真源同在 `ct-base/scripts/`：`check_result.py`、`task_graph.py`、`derivation_base.py`、`skill_state.py`；统一导入面 `ct_base_shim.py`。
> 来源：Phoenix 工程框架模式借鉴（DAG / 结果契约 / 模板方法 / 状态机 / 分层关闸），仅借处理逻辑，不复制商业代码。
> 约束：零依赖（仅 Python 标准库）、零联网、数据不出域；字段命名与 `ct-base/references/gate_semantics.md` 对齐；新增字段一律向后兼容。

---

## S1 统一结果契约 `CheckResult`

**文件**：`check_result.py` ｜ **对应方案**：S1 ｜ **消费方**：全部 B 档技能

### 顶层字段

| 字段 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `status` | enum | 否 | `PASS` | `PASS` / `FAIL` / `VALIDATION_FAILED` / `STALE` |
| `issues` | array[Issue] | 否 | `[]` | 逐条问题；非空时 status 应为 VALIDATION_FAILED |
| `warnings` | array[string] | 否 | `[]` | 非阻断提示 |
| `artifacts` | array[string] | 否 | `[]` | 产物路径列表（相对工作区） |
| `error_message` | string? | 否 | `null` | FAIL 时的可读错误（不含内部实现名） |
| `exception_type` | string? | 否 | `null` | 异常类名，便于诊断 |
| `skill` | string? | 否 | `null` | 产出技能名 |
| `metadata` | object | 否 | `{}` | 扩展位（引擎版本、时间戳等） |

### Issue 子结构

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `rule_id` | string | 是 | 规则 ID，如 `DC.003` |
| `severity` | enum | 是 | `Error` / `Warning` / `Info`（非法值构造时抛 ValueError） |
| `message` | string | 是 | 面向用户的可读消息 |
| `row_identifiers` | array[string] | 否 | 行定位，如 `["Subject=001","Day=1"]` |
| `source_anchor` | string? | 否 | 溯源锚点（数据集/变量名/页码，对齐 §N.M 锚点纪律） |
| `metadata` | object | 否 | 扩展位 |

### Gate 映射（`to_gate()`）

- `FAIL`，或任一 issue 为 `Error` → **BLOCK**
- `STALE` → **STALE**
- 仅 `Warning` → **REVIEW**
- 全为 `Info` 或无 issue → **PASS**
- 可通过 `severity_map` 覆盖默认 `{"Error":"BLOCK","Warning":"REVIEW","Info":"PASS"}`

### 关键方法

`ok()` / `fail(msg, exc)` / `from_issues(list)` / `aggregate(list, skill)` / `add_issue(**kw)` / `add_warning(msg)` / `to_gate(severity_map)` / `to_dict()` / `from_dict()`。

> 注意：`aggregate()` 不提前返回，先收集全部子结果问题再判状态（对齐 Phoenix 校验套件"一次性报告所有问题"）。

---

## S2 声明式任务图 `TaskGraph`

**文件**：`task_graph.py` ｜ **对应方案**：S2 ｜ **消费方**：ct-pipeline / ct-update / 各技能 CLI

### Node 字段

| 字段 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | string | 是 | — | 节点唯一标识 |
| `produces` | array[string] | 否 | `[]` | 本节点产出的 artifact 名 |
| `consumes` | array[string] | 否 | `[]` | 消费的 artifact；其生产者自动成为前置依赖 |
| `requires` | array[string] | 否 | `[]` | 显式前置（除数据依赖外） |
| `run` | string? | 否 | `null` | shell 命令模板，`{var}` 由 variables 替换 |
| `callable` | callable? | 否 | `null` | 或 Python 可调用对象（与 run 二选一） |
| `on_failure` | enum | 否 | `fail` | `fail` / `isolate` / `retry`；非法值构造时抛 ValueError |
| `retries` | int | 否 | `0` | 剩余重试次数；失败后重新入队 |
| `can_cache` | bool | 否 | `false` | 复用上次结果（Phoenix LastExecutionResult 模式） |
| `level` | int | 否 | `0` | 自动计算的拓扑层级（只读语义） |
| `status` | enum | 否 | `pending` | pending/ready/running/succeeded/failed/skipped/blocked |
| `result` | any | 否 | `null` | 执行结果 |
| `error` | string? | 否 | `null` | 错误信息 |

### 图级规格（examples/task_graph_spec.json）

| 字段 | 类型 | 说明 |
|---|---|---|
| `variables` | object | 命令模板变量，如 `{"out":"./out"}` |
| `nodes` | array[Node] | 节点列表 |

### 核心行为

1. **依赖自动推导**：`consumes` 中每个 artifact 的生产者自动加入 `requires`，去重；
2. **拓扑排序**：Kahn 算法，检测环 → 抛 `ValueError("cycle detected")`；
3. **层级计算**：`level = max(前置.level) + 1`；
4. **失败传播**：前置 failed/blocked → 本节点 `blocked`；`on_failure=fail` 触发硬停；
5. **重试**：失败且 `retries>0` → 重新入队（非简单 continue），保证其后继在本轮检查前完成重试；
6. **缓存**：`can_cache=true` 时按 `{id,run,requires}` 的 SHA256 前 16 位命中缓存。

---

## S3 派生/变换模板方法 `DerivationBase`

**文件**：`derivation_base.py` ｜ **对应方案**：S3 ｜ **消费方**：ct-adam / ct-sdtm / ct-analysis

### 子类实现契约

| 方法 | 签名 | 必须 | 说明 |
|---|---|---|---|
| `compute` | `(row, source_value) -> float` | 是 | 核心派生逻辑 |
| `get_meta` | `() -> dict` | 是 | 元信息（name/category 等） |

### 子类可覆盖护栏

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `allow_zero` | bool | `true` | 为 false 时源值 0 → 目标 None |
| `allow_negative` | bool | `true` | 为 false 时源值 <0 → 目标 None |
| `result_type` | type | `float` | `float` 或 `int`；字符串派生需子类自行处理类型 |

### 可覆盖钩子

`validate_custom(rows, source_col)` / `prepare(rows)` / `complete(rows)`。

### 固定骨架 `derive(rows, source_col, target_col, strict=False)`

1. 校验 `target_col` 非空、目标列不存在；
2. `validate_custom()` → `prepare()`；
3. 逐行：缺失值（`MISSING` 常量）→ None；非数值 → None；值域护栏；`compute()`；
4. 异常：`strict=True` 抛 `DerivationError`，否则目标 None；
5. NaN → None；`result_type=int` 收窄为 int；
6. `finally` 保证 `complete()` 执行。

> 当前版本 `result_type` 仅支持 float/int；字符串派生（如 AGEGRP）需在 `compute()` 内返回字符串，并由子类覆盖类型收窄逻辑。示例见 `examples/derivation_spec.json` 的 `_note`。

---

## S4 运行时状态与 preflight `skill_state.py`

**文件**：`skill_state.py` ｜ **对应方案**：S4 ｜ **消费方**：全部技能（可选接入）

### 状态集合与迁移

`uninitialized → ready → running → succeeded`；任意非终态可 → `failed` / `skipped` / `license_denied`；终态不可再迁移（抛 `StateError`）。

合法迁移表在 `ALLOWED_TRANSITIONS` 常量中，实施者可直接复用。

### SkillStateMachine 字段/方法

| 项 | 类型 | 说明 |
|---|---|---|
| `skill` | string | 技能名 |
| `state` | enum | 当前状态 |
| `reason` | string | 当前状态原因（每次迁移必带，可解释） |
| `history` | array[StateEvent] | 状态变更事件序列（可审计） |
| `ready/start/succeed/skip/deny_license/fail` | method | 语义化迁移 |
| `run_guarded(func, reason)` | method | 内部 start→执行→succeed；异常自动 fail（LicenseError → license_denied） |
| `is_terminal` / `is_healthy` | property | 判定属性 |
| `to_dict()` | method | 导出含 history 的字典 |

### Preflight 关闸

| 类/字段 | 说明 |
|---|---|
| `PreflightCheck(name, check, critical=True, message="")` | 单层检查；`critical=True` 失败即关闸 |
| `PreflightGate(checks, strict_order=True)` | 默认层序 log→config→auth→license→data（对齐 ServiceManager） |
| `PreflightResult(passed, outcomes, stopped_at, warnings)` | `stopped_at` 为首个 critical 失败层 |
| `run_or_raise(sm)` | 关闸失败更新状态机并抛 `PreflightError` |
| `to_check_result()` | 可选导出为 S1 `CheckResult`（同目录存在时自动启用） |

---

## 通用约束

1. **零依赖**：全部骨架仅用 Python 标准库；不引入 pandas/numpy。
2. **零联网**：无网络调用；无保密数据外传。
3. **向后兼容**：所有新增字段可选，不修改既有 `gate_semantics.md` 等资产。
4. **文案纪律**：`message` 面向用户，不暴露内部实现名（Coze / 技能名 / 后端细节）。
5. **锚点纪律**：`source_anchor` 引用 §N.M 稳定锚点，便于溯源。
