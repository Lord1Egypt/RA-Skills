---
name: sox-sod-entitlements
display_name: "财务不相容职责冲突核验"
version: "1.0.0"
description: "Expand dated role grants and flag residual duty overlaps and transactions by ledger and organization offline."
description_zh: "离线展开财务角色继承，按用户、账簿、组织核对不相容职责与控制后的暴露日段和交易。"
---
# 财务不相容职责冲突核验

适用于财务应用授权导出复核、角色调整回溯及补偿控制覆盖检查。
仅作离线核验辅助工具，须由专业人员复核，不构成最终审计结论。
所有职责规则、控制抵扣假设和严重天数阈值（含默认值）均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。文件和标准输入均读取 UTF-8 JSON（支持 BOM）。
仅当原始参数恰为 `-` 时读取标准输入。用 `--input ./-`、Windows 下的 `--input .\-` 或绝对路径读取名为 `-` 的文件。
文件读取失败时直接报错，不回退到标准输入。
`--format json|md` 默认 md。成功返回 0，指定 `--strict-exit` 且总体 CRITICAL 时返回 2。
参数、读取或数据错误返回 1，错误写入标准错误。演示有 4 天暴露，严格模式返回 2。

以下为独立的 input.json 样例。

```json
{
  "start": "2026-02-01", "end": "2026-02-03",
  "roles": ["AP", "ENTRY"],
  "inheritance": [
    {"id":"I","role":"AP","inherits":"ENTRY","start":"2026-02-01","end":"2026-02-03"}
  ],
  "bindings": [
    {"id":"B1","role":"ENTRY","function":"录入","start":"2026-02-01","end":"2026-02-03"},
    {"id":"B2","role":"AP","function":"复核","start":"2026-02-01","end":"2026-02-03"}
  ],
  "grants": [
    {"id":"G","user":"U","ledger":"L","org":"O","role":"AP","start":"2026-02-01","end":"2026-02-03"}
  ],
  "rules": [
    {"id":"R","left":"录入","right":"复核","start":"2026-02-01","end":"2026-02-03","critical_days":3}
  ],
  "controls": [
    {"id":"C","user":"U","ledger":"L","org":"O","rule":"R","verified":true,"start":"2026-02-02","end":"2026-02-02"}
  ],
  "transactions": [
    {"id":"T","user":"U","ledger":"L","org":"O","function":"复核","date":"2026-02-03","amount":"12.345"}
  ]
}
```

样例返回 WARNING 和退出码 0。暴露日为 2 月 1 日和 3 日，交易 T 的金额显示为 12.35。

## 输入契约

根对象仅含下表字段，均必填。除特别说明，数组行是对象，列出的字段均必填且不得扩展。
日段指 `start`、`end` 两个日期字段，范围键指 `user`、`ledger`、`org` 三个标识符。

|根字段|内容|
|---|---|
|start, end|核验日段|
|roles|非空、无重复的角色标识符数组|
|inheritance|id, role, inherits, 日段。role 在该期间继承 inherits|
|bindings|非空。id, role, function, 日段。角色直接持有的职能|
|grants|非空。id, 范围键, role, 日段|
|rules|非空。id, left, right, 日段，可选 critical_days（默认 1，拟议 / PENDING_POLICY_PARAM）|
|controls|id, 范围键, rule, verified（布尔值）, 日段|
|transactions|id, 范围键, function, date（交易日期）, amount（同一计价单位的非负金额）|

- inheritance、controls、transactions 可为空数组。对象键不得重复，id 在各自数组内唯一。
  字段名及字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的控制字符。
- 日期均为公历 YYYY-MM-DD，起止均含，允许单日。各行可乱序，日段不得倒置。
- 所有标识符（包括职能 left、right、function）为区分大小写的 1 至 64 字符字符串。
  允许 ASCII 字母、数字、汉字（U+4E00 至 U+9FFF），非首位还可用下划线、点、连字符。
- role、inherits 必须在 roles 中，继承图整体不得成环。rule 必须是已有规则 id。
  left 和 right 必须不同，同一无序职能对只允许一条规则。职能无需预登记，未匹配者不触发。
- amount、critical_days 接受普通十进制 JSON 数或数字字符串，整数部分 1 至 30 位，可带 1 至 8 位小数。
  JSON 数和数字字符串均禁止科学计数法（e 或 E）。不接受布尔、非有限数、数字字符串内的空白或正号。
  负零按零处理。critical_days 必须为 1 至 3652059 的整数（公历可表示天数）。

## 计算与边界

1. 逐层取核验期、授权期、沿途继承期与职能绑定期的交集。同一范围键同一职能的相邻或重叠日段合并。
2. 在相同范围键内取两项职能与规则日段的交集。无交集则略过。仅扣除范围键和规则完全匹配且 verified 为 true 的控制日段并集。
3. 按范围键及规则累计剩余自然日，跨段去重。只列剩余日内同范围键且职能精确等于任一侧的交易。
   同一交易可能出现在不同规则下。金额使用 Decimal 和 ROUND_HALF_UP 逐笔保留两位，不参与分级。

|条件|明细 level|
|---|---|
|剩余 0 天|CONTROLLED|
|0 < 剩余天数 < critical_days|WARNING|
|剩余天数 = critical_days|CRITICAL|
|剩余天数 > critical_days|CRITICAL|

## 输出契约

JSON 根字段如下。所有输出日段列表均为按时间升序的闭区间数组，每段形如 `["2026-02-01","2026-02-03"]`。

- `title, policy, disclaimer, start, end, status` 均为字符串，分别表示标题、拟议标记、免责声明、核验起止日和总体状态。
  status 优先取 CRITICAL，其次 WARNING，无交集或全部受控为 CLEAN。
- `effective` 为有效职能对象数组，每项含范围键、`function` 和 `periods`（有效日段列表）。
- `findings` 为交集对象数组，每项含范围键、`rule, left, right, level`（字符串）、`critical_days, exposed_days`（整数阈值及暴露天数）、
  `overlap, exposed`（扣除前后日段列表）、`control_ids`（与交集相交的已核验控制标识符数组）及 `transactions`。
- 明细 transactions 按日期、id 排序，每项含 `id, date, function, amount` 四个字符串，金额固定两位小数。无记录时数组为空。
- Markdown 按总体结论、职责交集及剩余暴露、有效职能展示。所有显示的标识符均用行内代码保留原文，
  例如交易 `T.__A__` 与 `T.A` 可直接区分。JSON 中的标识符保持原值。

仅支持全日、显式范围和正向授权。无组织树、通配、拒绝优先或日内时序推断。
控制有效性及导出完整性由复核人确认。交易命中仅表示处于风险期，不能证明违规操作。

## 资源索引

- `engine.py` 离线命令行引擎及脱敏演示
- `test_engine.py` 标准库单元测试和命令行验证
