---
name: pallet-exchange-debt
display_name: "托盘互换欠盘账龄结算"
version: "1.0.0"
description: "Match equivalent pallet returns by type and FIFO, then estimate daily hire after grace."
description_zh: "按盘型先进先出核销等效归还量，分段计算欠盘账龄与租费，提示归还冲突及未来流水。"
---
# 托盘互换欠盘账龄结算

适用于按盘型对账、核对部分归还与期末欠盘。仅作对账辅助工具，不构成最终审计或结算依据。
宽限期、日租、核销顺序及计费口径均为拟议 / PENDING_POLICY_PARAM，需按双方约定复核。

## 使用示例

在仓库根目录使用 Python 3.10+，将下方示例保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
输入或参数无效返回 1，错误写入标准错误。有效输入默认返回 0。
加 `--strict-exit` 后存在 CRITICAL 返回 2，仍输出报告，无异常或仅 WARNING 返回 0。
演示含两级异常，以上三条命令预期依次返回 2、0、0。

```json
{
  "cutoff": "2026-04-08",
  "policies": [{"type": "A", "grace_days": 2, "daily_hire": "0.125"}],
  "issues": [{"id": "I1", "type": "A", "date": "2026-04-01", "count": 8}],
  "returns": [{"id": "R1", "type": "A", "date": "2026-04-04", "count": 3}]
}
```

已还 3 盘计 1 天，费用 0.38 元。未还 5 盘计 5 天，费用 3.13 元。合计 3.51 元。

## JSON 输入

示例展示全部字段，各层均必填，拒绝额外字段及重复键。

|字段|约束|
|---|---|
|cutoff|含当日的截止日期，所有日期均为有效公历 YYYY-MM-DD 字符串|
|policies|非空数组，每种 type 仅一项。grace_days 为非负整数天，daily_hire 为非负日租（元/盘/日）|
|issues、returns|发出和归还数组，各自按 date 非递减排列，合计至少一条|
|流水 id、type、date、count|id 跨两数组唯一，type 必须已配置，date 为发生日，count 为正整数盘数，归还量须预先折为同型等效盘数|

id 和 type 区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、短横线或基本汉字（U+4E00 至 U+9FFF）。
数值接受 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，小数部分可选 1 至 18 位。
整数允许全零小数部分。负零按零处理。禁止布尔、指数、非有限数、空白和加号。

## 规则与边界

|条件|处理|
|---|---|
|日期早于或等于截止日|逐日处理，同日先发后还，同类流水按数组顺序|
|日期晚于截止日|校验后排除，WARNING / FUTURE_ROW|
|归还量小于、等于、大于最早同型欠量|分别部分核销、整批核销、继续核销下一批。每次匹配单列一段|
|当日同型余额耗尽仍有归还|余量记 CRITICAL / UNMATCHED_RETURN，不抵未来发出|
|账龄小于、等于、大于宽限天数|分别计 0 天、0 天、账龄减宽限天数|

账龄为归还日或截止日减原发出日的自然日差，同日为零。拆分不重置账龄。
每段费用为盘数 × 计费天数 × 日租，以 Decimal 按 ROUND_HALF_UP 保留两位再加总。
无自动折算、历史余额推断或费率分期。需提供完整未清批次，存在冲突时合计仅供排查。

## JSON 输出

|字段|含义|
|---|---|
|policy、disclaimer、cutoff|拟议标记、辅助工具声明、截止日|
|policies|数组，每项为 type、grace_days、daily_hire|
|segments|先按核销顺序，再按策略顺序及先进先出列剩余批次的数组|
|segments 每项|type、issue_id、issue_date、return_id（未还为 null）、end_date（归还日或截止日）、count、age_days（账龄）、billable_days（计费天）、fee（段费用）|
|matched_count、open_count、total_fee|已核销盘数、未还盘数、全部段费用之和|
|alerts|异常数组，正常为空。每项含 level、code、source（issues 或 returns）、id、type、date、count（未来行全量或未匹配余量）|

除数组、对象及上述 null 外均为字符串，数量和天数无小数，日租去除无意义小数零，费用固定两位。

## 资源索引

- `engine.py` 提供离线命令行、脱敏演示与报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
