---
name: payables-duplicate-recovery
display_name: "应付账款重复付款追偿"
version: "1.0.0"
description: "Offline reconciliation of split payments and reversals with supplier recovery rankings by currency."
description_zh: "按审批义务核对拆付和冲销，隔离待核流水，按币种生成供应商追偿排名。"
---
# 应付账款重复付款追偿

适用于应付对账、重复付款排查和追偿优先级复核。仅为辅助工具，不构成最终审计结论。追偿前须由专业人员复核审批、付款及冲销凭证。

## 使用示例

在仓库根目录使用 Python 3.10+。以下示例输入保存为 UTF-8 的 input.json。

```json
{
  "obligations": [
    {"supplier_ref":"S-A","currency":"CNY","obligation_id":"O1","approved":"100.00"}
  ],
  "transactions": [
    {"id":"P1","kind":"payment","date":"2026-01-01","supplier_ref":" s-a ","currency":"CNY","obligation_id":"O1","confirmed":true,"amount":60},
    {"id":"P2","kind":"payment","date":"2026-01-02","supplier_ref":"S-A","currency":"CNY","obligation_id":"O1","confirmed":true,"amount":50},
    {"id":"R1","kind":"reversal","date":"2026-01-03","payment_id":"P2","amount":10},
    {"id":"P3","kind":"payment","date":"2026-01-04","supplier_ref":"S-A","currency":"CNY","obligation_id":"O1","confirmed":false,"amount":50}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --strict-exit
python -X utf8 scripts/engine.py --input - --format md < input.json
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

第二条使用支持输入重定向的 shell。示例净付 100.00，超付 0.00，P3 待核，WARNING，排名为空，退出 0。内置演示确认超付 250.00，严格模式退出 2。

`--demo` 和 `--input 路径` 必选其一，路径为 `-` 时读标准输入。支持 UTF-8 BOM。
`--format json|md` 默认 json，`-h/--help` 查看帮助。输入或参数错误优先处理，退出 1，错误写入标准错误，不生成报告。
生成报告时默认退出 0。加 `--strict-exit` 后，CRITICAL（审批金额冲突或确认超付）退出 2，OK 和 WARNING 仍退出 0。

## 输入约束

字段全部必填，拒绝多余字段、重复 JSON 键和重复流水 ID。根对象仅有两个非空数组。

- obligations 每项含 supplier_ref、currency、obligation_id、approved。按归一后的三元键分组，以逐笔舍入后的批准额区分同额重复与金额冲突，见下表。
- transactions 按 date 非递减排列，同日按数组顺序。每项含 id、kind、date（YYYY-MM-DD）、amount。
- kind 为 payment 时另含 supplier_ref、currency、obligation_id、confirmed。仅接受 JSON 布尔值表示经人工或上游核实的匹配状态。
- kind 为 reversal 时另含 payment_id，必须指向在先付款并继承其分组与确认状态。累计冲销不得超过该笔付款。
- supplier_ref、obligation_id、id、payment_id 为字符串，允许 Unicode 字母数字、普通空格及 `_./-`，至少一个字母或数字。原始 UTF-8 字符与 JSON 转义解码后执行相同校验。
- 标识的任何位置均禁止韩文填充符（U+115F、U+1160、U+3164、U+FFA0）、控制字符（C0、DEL、C1）、行分隔符、段分隔符、格式字符及孤立代理码位。归一或匹配前检出即拒绝整份输入，标准错误显示相应码位（如 `U+1160`），退出 1，不生成报告。该规则也适用于待核流水。
- 仅 supplier_ref 可复用大写转换生成的组合序列。例如 `a\u01f0` 输出为 `AJ\u030c`，两者匹配同一供应商。若币种和义务 ID 也相同，两种写法按同一审批键判断重复或冲突。字母后接一至两个 U+0300–U+036F 组合符时，序列转小写并经 NFC 合成后须为单个字母，且该字母转大写须完全还原序列。其他组合符不接受。
- 各 ID 区分大小写、两端无空格，按原字符精确匹配，不接受组合符。currency 为三位大写英文字母。
- approved 非负，amount 为正且舍入后仍为正。金额可用 JSON 数字或普通十进制字符串，最多 30 位整数及 12 位小数。两种形式均不接受指数、正号、金额内空白或非有限值。负零归零。

## 核对规则和边界

以下规则和阈值均为拟议 / PENDING_POLICY_PARAM。逐笔以 Decimal 和 ROUND_HALF_UP 舍入两位，按原币计算。
供应商参考号去两端空格、连续空格缩成一个并转大写，保留标点。与币种、义务 ID 一起匹配审批。

|条件|处理|
|---|---|
|同一键有多条审批，舍入后全部同额（如 100 与 100.004）|重复输入，退出 1，不生成报告|
|同一键有两个或更多不同批准额（如 100 与 100.005），即使其中有重复值|APPROVAL_CONFLICT，CRITICAL，保留净付，暂停该组超付计算及排名|
|无对应审批|NO_APPROVAL_MATCH，优先单列待核|
|匹配但 confirmed 为 false|UNCONFIRMED，单列待核|
|无冲突且已确认净付 < 批准额|OK，未付部分不抵其他义务超付|
|无冲突且已确认净付 = 批准额|OK，允许拆付|
|无冲突且已确认净付 > 批准额|CRITICAL，差额计入追偿|

净付为付款合计减对应冲销。待核项即使全额冲销仍保留供追溯。分币种按供应商汇总正超付额，金额降序，同额按参考号升序依次编号。币种升序，各从 1 起排。

## JSON 输出

- title、policy、disclaimer 为标题、拟议规则说明和复核声明。level 有审批金额冲突或确认超付为 CRITICAL，否则有待核为 WARNING，其余 OK。
- groups 按三元键升序列出审批，每键一项。每项含 supplier_ref（归一值）、currency、obligation_id、approved、paid、reversed、net、excess、level（OK 或 CRITICAL）、payment_ids、reversal_ids（流水 ID 数组）。
- 仅冲突组增加 `reason`（`APPROVAL_CONFLICT`）和 `approved_values`（批准额按数值升序去重）。该组 `approved` 和 `excess` 均为 `null`，已确认付款和对应冲销照常汇总。其他组独立核算。
- uncertain 按付款顺序列出待核项。每项含 supplier_ref（归一值）、currency、obligation_id、payment_id、reason、paid、reversed、net、reversal_ids。
- ranking 每项含 currency、rank（整数）、supplier_ref（归一值）、recoverable。非空金额均为两位小数字符串。Markdown 展示排名、审批核对及待核摘要，冲突组在批准栏列出冲突值，超付栏标为“待核”。

不联网，不核验原件或实际收款方，不做汇率换算。仅适合两位小数口径。参考号大小写或空格有业务含义时须先复核映射。超额无法单独证明重复付款或追偿权成立。

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 单元及 CLI 测试
- `SKILL.md` 输入输出约定与示例
