---
name: bond-strip-bootstrap
display_name: "债券即期折现因子剥离"
version: "1.0.0"
description: "Bootstrap dated discount factors from dirty prices and reprice bond cash flows offline."
description_zh: "按共同估值日全价与逐期现金流剥离折现因子，检查缺失节点、非正因子和同日冲突。"
---
# 债券即期折现因子剥离

适用于同一估值日、同一计价单位、同一曲线的确定性正现金流。仅供辅助测算，不构成最终审计结论或投资建议。政策参数均为拟议 / PENDING_POLICY_PARAM。无可调容差，不插值、不推算应计利息、不判断曲线单调性。

## 使用示例

在本技能目录运行，使用 Python 3.10+。将下列内容保存为 input.json。

```json
{
  "valuation_date": "2026-01-01",
  "instruments": [
    {"id": "B", "dirty_price": "99.25", "cashflows": [
      {"date": "2027-01-01", "amount": 5},
      {"date": "2028-01-01", "amount": 105}
    ]},
    {"id": "A", "dirty_price": 95, "cashflows": [
      {"date": "2027-01-01", "amount": 100}
    ]}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例输入先解 A 得 0.95，B 前期现值 4.75，残值 94.5，因子 0.9，两券复价差额均为 0。内置演示另含非正因子及缺失节点。

必选且二选一 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
正常返回 0。启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 仍返回 0。参数、文件或输入错误返回 1，错误写入标准错误。

## 输入约定

UTF-8 JSON 可带 BOM。所有字段必填，拒绝多余或重复键。

|位置|字段与约束|
|---|---|
|根对象|valuation_date 为共同全价估值日，instruments 为 1 至 100 个债券对象，顺序任意|
|债券|id 为唯一且区分大小写的 1 至 64 字符串，仅 ASCII 字母、数字、下划线、短横线和 U+4E00 至 U+9FFF 汉字。dirty_price 为正全价，cashflows 为 1 至 1000 个现金流对象|
|现金流|date 为支付日，晚于估值日且逐行严格递增。amount 为正金额，末期含本金及当期利息，同日款项须预先合并|

日期均为有效 YYYY-MM-DD 字符串。金额用 JSON 数字或同形十进制字符串，整数部分 1 至 20 位，小数部分可省略或为 1 至 12 位。禁止多余前导零、空白、加号、指数、布尔值和非有限值。负零按零处理，零不满足正金额条件。

## 规则与边界

按末期日、id 升序分组。前期现值为各前期金额乘对应已解因子之和，残值为全价减前期现值，候选因子为残值除以末期金额。按共同分母交叉相乘精确比较。每券用全部现金流乘有效因子求和复价。

|条件|处理|
|---|---|
|前期节点缺失或已失效|逐日期报 CRITICAL MISSING_NODE，该券不参与求解，其余同日券仍可求解|
|候选因子 < 0 或 = 0|CRITICAL NONPOSITIVE_FACTOR，不发布该节点|
|同日可计算候选不全相等|逐候选报 CRITICAL FACTOR_CONFLICT，整组不发布|
|候选相等且 > 0|发布一次，允许超过 1。正候选舍入为零时报 WARNING DISPLAY_ZERO，内部仍按原值计算|

## JSON 输出

- 根对象含 valuation_date、policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）和以下三个数组。
- nodes 按日期列出有效节点 date、factor。
- instruments 每券含 id、final_date、dirty_price、earlier_pv（前期现值）、residual（残值）、candidate_factor、repriced（复价）、difference（复价减全价）。缺前期节点时后五项为 null，候选被拒时后两项为 null。Markdown 以 — 表示 null。
- alerts 每项含 level（CRITICAL 或 WARNING）、code、id、date（缺失日或末期日）、message。无提示为空数组。
- 金额和因子均为十进制字符串，输出按 ROUND_HALF_UP 保留至多 12 位小数，去尾零，零统一为 "0"。复价使用未舍入因子。

## 资源索引

- `engine.py` 离线命令行引擎及脱敏演示。
- `test_engine.py` 标准库单元测试及命令行验证。
- `SKILL.md` 输入输出与边界说明。
