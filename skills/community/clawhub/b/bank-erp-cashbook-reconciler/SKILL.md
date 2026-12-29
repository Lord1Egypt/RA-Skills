---
name: bank-erp-cashbook-reconciler
display_name: "多币种银行对账单与 ERP 资金日记账自动勾稽核销、未达账项与汇兑损益审计器"
version: "1.0.0"
description: "Reconcile signed bank and ERP flows by currency, batch and FX value. Screen outstanding items and statement breaks."
description_zh: "用于月末银行余额调节、批付核销、未达账龄检查及折算汇差复核。"
---
# 多币种银行与 ERP 对账

仅供辅助对账，非经审计财务报表或最终审计结论，疑点和汇差须人工复核。
单次处理一个账户组，每币一种余额口径。仅使用本地脱敏数据，不查询汇率，不改账。

## 使用示例

在技能目录运行。将下方 JSON 保存为 input.json 即可复现第二条命令。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
```

```json
{
  "start": "2026-02-01", "as_of": "2026-02-28", "base": "CNY",
  "window_days": 2, "fx_tolerance": "0.05",
  "statements": [
    {"currency":"CNY","opening":"100","closing":"80","erp_opening":"100"}
  ],
  "bank": [
    {"id":"B1","date":"2026-02-10","currency":"CNY","amount":"-20","party":"P","ref":"R"}
  ],
  "erp": [
    {"id":"E1","date":"2026-02-12","currency":"CNY","amount":"-20","party":"P"}
  ]
}
```

示例得 EXACT 一组，未解释净差 0.00，无预警，退出 0。内置演示含超龄费用，严格模式退出 2。
`--demo` 与 `--input 文件` 必选其一，`--format json|md` 默认 json。
有效输入默认退出 0，`--strict-exit` 遇 CRITICAL 返回 2，只有 WARNING 或无预警返回 0。
参数或输入错误退出 1，错误写入标准错误。

## 输入契约

UTF-8 JSON 对象（允许文件头 BOM），拒绝重复键、未知字段及空文件。字段名和字符串值禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也会检查。以下除注明可选外均必填。

- start、as_of 为起止日，含两端，使用 YYYY-MM-DD。base 为本位币，币种均为三个大写英文字母。
- statements 为非空数组，currency 唯一，每行含银行 opening、closing 和 erp_opening，允许负余额。每种流水币种都须列入。
- bank、erp 为数组，各 0 至 2000 行，分别按 date 非降序排列，均在区间内。
- 每行 id 全局唯一，另含 date、currency、amount、party。双方均按资金增加为正、减少为负，禁止零额。
- ref 为银行必填、ERP 可选的参考号。batch 为可选批次号，须在两侧标记同一完整批次。
  id、party、ref、batch 为区分大小写的 1 至 64 位字符串，限英文字母、数字、基本汉字（U+4E00 至 U+9FFF）、下划线和短横线。
- rate 表示每一原币折合本位币数，外币必填且为正，本位币可省略且只能为 1。逐笔乘汇率后 ROUND_HALF_UP 到分，拒绝折算为零。
- kind 可选，默认 normal。银行另允许负额 fee，ERP 另允许负额 check、正额 deposit。
- 数值字段接受普通十进制 JSON 数字或数字字符串。只用半角数字，可带负号，整数部分为单个 0 或首位非零的 1 至 16 位数字，拒绝 `"0100"` 等多余前导零。禁止正号、指数、布尔值、非有限数及数字字符串内的空白。
- 小数点后须有数字，末尾的零也计入位数。金额（含余额及 fx_tolerance）最多 2 位小数，rate 最多 8 位，window_days 不得带小数点。零值同样受限，例如余额允许 `-0.00`，拒绝 `0.000`，窗口允许 `0`，拒绝 `0.0`。

## 规则与边界

全部策略参数为 **拟议 / PENDING_POLICY_PARAM**。

|条件|命中|超界|
|---|---|---|
|可选 window_days，整数或整数字符串 0 至 30，默认 2|日期差或批次跨度 ≤ 窗口|不勾稽|
|可选 fx_tolerance，非负本位币金额，默认 0.05|跨币绝对差 ≤ 上限且差非零须同 ref|不勾稽|
|未达账龄为 as_of 减 date|≤ 30 天 WARNING UNMATCHED|> 30 天 CRITICAL AGED|
|滚动差或未解释净差|等于零通过|正负非零均 CRITICAL|

1. 所有匹配要求 party、方向一致且满足日期窗口。保留有 batch 的行，仅用于批次。
   EXACT 先按原币及金额相等逐笔匹配。BATCH 要求同币、一对多或多对一且合计相等，否则整批保留并报 CRITICAL BATCH_CONFLICT。
   FX 最后按异币折算额匹配。单笔按银行输入顺序，优先同 ref，再按折算绝对差、日期差、ERP id 字典序升序择一。每行最多用一次。
2. 同币匹配按原币核销，折算差也列入汇差，不应用跨币上限。汇差为带符号银行折算额减 ERP 折算额，包含逐笔舍入影响。
3. 先银行、后 ERP，两侧各自逐行筛查至末尾。在窗口内查找此前最近尚未配对的同 party、币种、kind、等额反向流水，同日有多条时优先最后录入的一条。
   同日或双方均有且相同的 ref 报 WARNING REVERSAL，其余报 WARNING ROUND_TRIP。每行最多参与一次反向配对。筛查独立于勾稽，不自动冲销。
   随后对每个重复的银行 ref 报一条 CRITICAL DUPLICATE_REF，按首次出现顺序列组，每组包含该参考号的全部银行 id（含已配对行），不受日期窗口限制。
4. 未达 fee、check、deposit 分别归 UNRECORDED_BANK_CHARGE、UNPRESENTED_CHECK、DEPOSIT_IN_TRANSIT。
   其余归 OTHER_BANK、OTHER_ERP，不凭方向推定业务。净差为零仍须逐笔检查，贪心匹配不保证全局最优。

## 输出契约

JSON 金额均为两位定点字符串，零额统一为 `"0.00"`，天数为整数。Markdown 按相同口径列示。
Markdown 将每个预警目标、勾稽双方的每个流水 id 和每个未达流水 id 分别放在行内代码中，保留首尾下划线等原始字符。预警目标用顿号分隔，同一侧的多个勾稽 id 用英文逗号分隔。例如 `B1` 和 `_B1_` 是两笔不同的流水。

- title、disclaimer、policy、base、start、as_of、window_days、age_limit_days、fx_tolerance，以及以下字段。
- statements 数组按 currency 排序。各行含原输入四项、credits 正流入合计、debits 流出绝对额、
  expected_closing = opening + credits − debits、roll_gap = closing − expected_closing（ROLL_FORWARD）、
  erp_closing = erp_opening + ERP 净发生额、timing_and_fees = 未达费用带符号额 − 未达支票和存款带符号额、
  fx_transfer = 本币种 FX 银行腿 − 本币种 FX ERP 腿、
  unexplained = closing − erp_closing − timing_and_fees − fx_transfer（UNEXPLAINED）。各币种原币独立，不直接相加。
- matches 数组每项含 method（EXACT、BATCH、FX）、bank 和 erp 两个 id 数组、bank_base、erp_base、fx_variance。顶层 fx_variance 为各组汇差合计。
- unmatched 数组每项含 id、side（bank 或 erp）、currency、amount、category、age_days。
- alerts 数组每项含 level、code、targets（流水 id 或余额异常币种的数组）、message。

## 资源索引

- `engine.py` 为命令行入口，支持 Python 3.10+ 标准库。
- `test_engine.py` 为单元及进程测试。在技能目录运行 `python -X utf8 -m unittest -v test_engine`，或在仓库根目录运行 `python -X utf8 -m unittest discover -s 86_bank_erp_cashbook_reconciler -p "test_*.py" -v`，也可从仓库根目录向 `python -X utf8 -m unittest -v` 传入该测试文件的绝对路径。
