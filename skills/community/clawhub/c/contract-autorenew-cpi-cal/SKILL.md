---
name: contract-autorenew-cpi-cal
display_name: "商业合同自动续约通知红线（Opt-Out）、CPI 通胀调价上限与解约日历雷达审计器"
version: "1.0.0"
description: "Audit opt-out deadlines, CPI caps, fixed escalators and departmental renewal commitments offline."
description_zh: "离线核算自动续约退出通知截止日、应付年价和部门累计续约支出，提示超收及责任空缺。"
---
# 商业合同自动续约通知红线（Opt-Out）、CPI 通胀调价上限与解约日历雷达审计器

适用于 SaaS、供应商及客户合同续约复核。本辅助工具仅按输入模拟续约风险，不构成最终审计结论或法律意见。

## 使用示例

在技能目录使用 Python 3.10+，将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
有效输入默认返回 0。加 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARN 或无风险返回 0。
无效输入或参数返回 1，错误写入标准错误。演示前两条命令分别返回 2、0。

```json
{
  "as_of": "2026-01-01",
  "high_value": "100000",
  "contracts": [
    {
      "id": "A", "department": "平台", "owner": "岗甲",
      "renewal_date": "2026-03-02", "notice_days": 30,
      "unit_price": "1000.00", "quantity": 100,
      "rule": {"type": "cpi", "cpi_pct": 4, "spread_pct": 2, "cap_pct": 5},
      "invoice_annual": "105000.00"
    },
    {
      "id": "B", "department": "运营",
      "renewal_date": "2026-06-01", "notice_days": 30,
      "unit_price": 500, "quantity": 20,
      "rule": {"type": "fixed", "fixed_pct": 2, "floor_pct": 3}
    }
  ]
}
```

示例 A 截止日为 2026-01-31，剩余 30 天，仅触发 URGENT。B 应付 10300.00 元。
180 天内合计 115300.00 元，严格模式返回 0。

## 输入约定

UTF-8 JSON 对象，允许 BOM。除标明可选外均必填，禁止重复键、未知字段和混用公式。
数字可用 JSON 数值或十进制字符串，整数部分 1 至 18 位，小数部分最多 6 位，可有负号。
不接受指数、布尔、非有限数或空白。负零归零，校验金额和整数时忽略末尾小数零。

|字段|约束|
|---|---|
|as_of、contracts|审计日 YYYY-MM-DD，合同对象数组 1 至 10000 条|
|high_value|可选，高额年价门槛，默认 100000 元，至少 0.01 元|
|id、department、owner|合同唯一标识、部门、负责人。owner 可省略或为 null。文本 1 至 80 个码位，禁止首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码|
|renewal_date、notice_days|下次续约日 YYYY-MM-DD 不早于审计日，提前通知自然日为 0 至 3652058 的整数，截止日不得早于 0001-01-01|
|unit_price、quantity|现行年单价至少 0.01 元，数量为 1 至 999999999 的整数|
|invoice_annual|可选，供应商续约年发票总额，非负。所有输入金额最多两位有效小数，上限 999999999999999999 元|
|rule|对象。type 为 cpi 时取 min(cpi_pct + spread_pct, cap_pct)，为 fixed 时取 max(fixed_pct, floor_pct)。各参数均为百分点，范围 [-100, 1000]，结果不得低于 -100%|

先校验上述文本限制，空串、纯空白或含 C0、DEL、C1 的文本均无效。标识相似性检查忽略 Unicode 格式符（Cf）、U+2800 和以下默认可忽略码位（Default_Ignorable_Code_Point，范围含两端）。

- U+00AD、U+034F、U+061C、U+115F–U+1160、U+17B4–U+17B5、U+180B–U+180F。
- U+200B–U+200F、U+202A–U+202E、U+2060–U+206F（含 U+2065）、U+3164。
- U+FE00–U+FE0F、U+FEFF、U+FFA0、U+FFF0–U+FFF8。
- U+1BCA0–U+1BCA3、U+1D173–U+1D17A、U+E0000–U+E0FFF。

若文本仅由上述字符、空白及 Unicode 非间距或包围标记（Mn、Me）组成，id 和 department 无效，owner 按缺失处理。
省略 owner、传入 null 或仅填写 U+2065、U+FFF0 等不可见码位均视为缺失，高额合同时触发 WARN NO_OWNER。其余文本在 JSON 中保留原值，字面值「未分配」算作已填写。

合同 id 按原文区分大小写，完全重复则输入无效。相似性检查依次去除上述忽略字符、做 NFKC 规范化、去首尾空白、执行 casefold()。
例如 X、x、X 后接 U+200B 仍按三份合同分别计价，后两份各提示一次并标明当前与首次出现的合同序号（从 1 开始）。
此检查仅辅助复核，无法识别所有视觉相似字符。部门按原文分组。

## 规则与边界

政策门槛均为 **拟议 / PENDING_POLICY_PARAM**。截止日等于续约日减提前通知天数，剩余天数等于截止日减审计日。

|条件|级别与代码|
|---|---|
|剩余天数 < 0|CRITICAL LOCK_IN|
|0 至 15 天|CRITICAL EMERGENCY|
|16 至 45 天|WARN URGENT|
|超过 45 天|无通知预警|
|发票年额严格大于应付年价|CRITICAL OVERCHARGE|
|应付年价 ≥ high_value 且无负责人|WARN NO_OWNER|
|id 的相似性检查结果与前一条或更早的合同相同|WARN SIMILAR_ID|

通知风险三选一或无，其他风险独立叠加。年单价乘以（1 + 调幅 / 100）后按 ROUND_HALF_UP 舍入到分，再乘数量。
日历按续约日距审计日 0 至 N 天累计应付年价，含两端，窗口不可相加。超过 365 天仍核验通知、调价和负责人。

## 输出

- 根对象含 as_of、disclaimer、policy、contracts、alerts、calendar。policy 含 status（拟议 / PENDING_POLICY_PARAM）、emergency_days（15）、urgent_days（45）、high_value。
- contracts 按输入顺序列出 id、department、owner（缺失为 null）、renewal_date、notice_deadline、days_left、rule_type、rate_pct、renewal_unit、renewal_annual、invoice_annual、overcharge。超收取发票减年价与零中的较大值。未提供发票时末两项为 null。
- alerts 为对象数组，每项含 id、level、code、message。无预警为空数组。
- calendar 为对象数组，每项含 days（30、90、180、365）、total、departments（部门名到金额的映射，仅含窗口内部门）。
- 金额为两位小数字符串，rate_pct 为无多余小数零的百分点字符串，天数为 JSON 整数，日期为 YYYY-MM-DD。Markdown 按风险、合同明细和累计日历展示。
- Markdown 在风险提示、合同明细和部门日历中对输入文本的 ASCII 标点加反斜杠转义，并将方向控制符显示为可见码位（如 `D【U+202E】`），防止后续金额或告警代码被反向显示。处理范围为 U+061C、U+200E–U+200F、U+202A–U+202E、U+2066–U+206F，包含已弃用的 U+206A–U+206F。此显示规则不改变合同唯一性和部门分组。
- Markdown 负责人列对已填写文本加「」引号。缺失显示为 `未分配`，输入同名文本显示为 `「未分配」`。

## 限制

仅输入尚未完成退出通知且仍可能续约的合同，假定同币种、同税口径、同数量、每份合同仅计下一次续约。
不读取合同原文、不查询 CPI、不判断通知送达效力或节假日顺延。承诺金额不代表实际付款日或已确认负债。

## 资源索引

- `engine.py` 提供离线命令行及内置演示。
- `test_engine.py` 提供标准库 unittest 回归测试。
