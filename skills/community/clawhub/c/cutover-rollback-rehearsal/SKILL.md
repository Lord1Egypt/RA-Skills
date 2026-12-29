---
name: cutover-rollback-rehearsal
display_name: "系统切换回退窗口核验"
version: "1.0.0"
description: "Check offline outage events and calculate the last safe abort time per checkpoint."
description_zh: "对齐停机窗口、不可逆动作与演练检查点，从恢复开放时刻倒排回退及验证耗时。"
---
# 系统切换回退窗口核验

用于系统替换演练、切换方案复核和恢复开放前的回退决策预演。仅为离线辅助工具，不构成最终审计结论，须经专业人员复核。全部规则、时间刻度和项目阈值均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行，文件示例使用下方 JSON 保存的 `case.json`。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <path>` 必选其一。文件须为 UTF-8，可带 BOM，路径 `-` 读取标准输入。
`--format json|md` 默认 md。有效输入默认返回 0，加 `--strict-exit` 后有 CRITICAL 返回 2，其余返回 0。参数或输入无效返回 1，错误写入标准错误。演示含正常、警告、严重风险，严格模式返回 2。`-h` 或 `--help` 查看帮助。

```json
{
  "start": 10,
  "reopen": 100,
  "actions": [{"id": "写入", "at": 75}],
  "checkpoints": [
    {"id": "快照", "at": 20, "restore": "12.5", "validate": 5},
    {"id": "对账", "at": 70, "restore": 20, "validate": 10}
  ]
}
```

示例中快照的最迟安全中止时刻为 74.999，对账为 70，仅对账触发 NO_SLACK，严格模式返回 0。

## JSON 输入

所有字段必填，拒绝多余或重复键。时刻统一为相对同一原点的分钟偏移，跨日须连续累加。耗时单位也为分钟。
数值接受 JSON 数字或同格式字符串，非负，整数部分 1 至 24 位，无多余前导零，可带 1 至 3 位小数。负零归零。拒绝布尔、指数、非有限值和空白。

|字段|约束|
|---|---|
|start, reopen|停机开始、恢复开放，start < reopen|
|actions|不可逆动作对象数组，可为空。每项仅含 id、at（发生时刻）|
|checkpoints|非空检查点对象数组。每项仅含 id、at（演练到达时刻）、restore（恢复耗时）、validate（验证耗时），两项耗时均大于零|
|id|全局唯一、区分大小写的脱敏字符串，1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|

两数组各自按 at 非递减排列，允许同刻。只按结构化时刻核验，ID 不参与风险判断。

## 倒排规则与边界

使用 Decimal，ROUND_HALF_UP，刻度 tick 为 0.001 分钟。最迟验证开始 V = reopen − validate，最迟恢复开始 R = V − restore。
若有动作，取 L = min(R, 首个动作时刻 − tick)，否则 L = R。中止假设能立即取消后续所有动作，已发生的动作无法撤销，窗口外动作也参与倒排。

|条件|结果|
|---|---|
|事件 at < start 或 at >= reopen|CRITICAL OUTSIDE_WINDOW|
|L < start|CRITICAL NO_SAFE_SLOT，无窗口内安全时刻|
|检查点 at > R|CRITICAL REOPEN_OVERRUN|
|检查点 at >= 首个动作时刻|CRITICAL IRREVERSIBLE|
|窗口内 at = L|WARNING NO_SLACK，仍可中止|
|窗口内 at < L|可中止，有余量|

风险可叠加。每个检查点独立推演，恢复和验证串行，耗时由使用方提供并应包含必要缓冲。工具不校验记录真实性、并发依赖或真实系统状态，不执行切换。

## JSON 输出

- 根对象含字符串 title、policy、disclaimer、start、reopen、tick，以及数组 actions、checkpoints、alerts。所有分钟值均为去除小数尾零的十进制字符串，倒排和余量可以为负。
- actions 每项含 id、at、in_window（布尔，窗口左闭右开）。
- checkpoints 每项含 id、at、in_window、restore、validate、latest_validation_start（V）、latest_restore_start（R）、last_safe_abort（L，若 L < start 则为 null）、slack（L − at）、projected_reopen（at + restore + validate，假设可执行回退）、safe（布尔，窗口内且 at ≤ L）。
- alerts 每项含字符串 id、level（WARNING 或 CRITICAL）、code（见边界表）、message（中文说明），无风险为空数组。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与内置演练。
- `test_engine.py` 提供 unittest 边界、输入与命令行测试。
- `SKILL.md` 提供参数、示例和判定规则。
