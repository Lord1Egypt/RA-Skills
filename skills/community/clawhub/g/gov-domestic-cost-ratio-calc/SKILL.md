---
name: gov-domestic-cost-ratio-calc
display_name: 政府采购本国产品 80% 成本占比核算与小微/残疾人/监狱企业价格扣除叠加核验器
version: "1.0.0"
description: Offline Decimal calculator for domestic cost eligibility, exclusive enterprise deductions and price ranks.
description_zh: 按拟议参数复核本国产品成本、关键部件、企业优惠互斥及混合联合体份额。
examples_zh:
  - 检查成本占比恰好达到拟议 80% 时关键部件是否满足条件
  - 检查小微和监狱企业重复申报并比较扣除前后名次
---

# 政府采购本国产品 80% 成本占比核算与小微/残疾人/监狱企业价格扣除叠加核验器

仅作辅助测算，不构成最终审计、资格认定或中标结论。请核对采购文件和证明材料。
全部门槛和费率均为**拟议 / PENDING_POLICY_PARAM**，包括用户覆盖值。适用于同一采购包中每份报价对应一个产品、同一币种且允许企业优惠的情景。离线运行，Python 3.10+ 标准库。

## 使用

在仓库根目录执行。必选且仅选 `--demo` 或 `--input <path.json>`，可选 `--format json|md`（默认 md）、`--strict-exit`、`-h/--help`。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

报告写入标准输出。正常或仅 WARNING 返回 0。CRITICAL 默认返回 0，启用严格模式返回 2，演示含此冲突。参数、文件或输入无效返回 1，错误写入标准错误。

## 输入示例 input.json

```json
{
  "policy": {"domestic_min_pct": "80.00", "micro": "10"},
  "bids": [
    {"id":"A","price":98,"domestic_cost":64,"total_production_cost":80,
     "key_component_domestic":true,"claims":[],"evidence":[]},
    {"id":"B","price":"100.05","domestic_cost":"65","total_production_cost":"80",
     "key_component_domestic":true,"claims":["micro"],"evidence":["micro","disability"]}
  ]
}
```

B 未舍入评审价 90.045 元，按分取 90.05 元，从第 2 名升至第 1 名。额外依据不触发重复扣除。

## 输入约束

UTF-8 JSON 对象，可带 BOM。仅接受所列字段，禁止重复键。数值接受定点 JSON 数或同格式字符串，整数部分最多 15 位，除零本身外无前导零。拒绝负数、布尔数值、指数、非有限数和空白字符串，负零归零。金额单位元，最多两位小数。百分数最多六位小数，10 表示 10%。

- 根对象必填 `bids`（1 至 1000 个对象），可选 `policy` 对象，按键覆盖下表默认值。
- 每行必填 `id`（唯一，完整匹配 `[A-Z][A-Z0-9-]{0,31}`）、正数 `price` 和 `total_production_cost`、介于零和总生产成本之间含端点的 `domestic_cost`、布尔值 `key_component_domestic`。
- 必填 `claims` 和 `evidence`，分别为申请扣除和已备依据的类别字符串数组，均可空，各自不得重复。仅允许下表五个费率键。依据由录入人确认，工具不验证真伪。
- 可选 `sme_share_pct` 为混合联合体中符合本情景小微条件的合同份额百分数，范围 [0,100]。出现即表示混合联合体。单体省略。

|policy 键|含义|拟议默认 %|允许范围 %|
|---|---|---:|---|
|domestic_min_pct|国内成本占比门槛|80.00|[0,100]|
|share_min_pct|混合联合体份额门槛|30.00|(0,100]|
|small|小型|10|(0,100)|
|micro|微型|10|(0,100)|
|disability|残疾人福利性单位|10|(0,100)|
|prison|监狱企业|10|(0,100)|
|consortium|混合联合体|4|(0,100)|

## 边界与判定

|检查项|低于|等于|高于|
|---|---|---|---|
|国内成本 × 100 对总成本 × 国内门槛|WARNING LOW_RATIO|达标|达标|
|申请 consortium 的份额对份额门槛|CRITICAL SHARE_CONFLICT|达标|达标|
|申请类别数对 1|无扣除|核对依据及模式|CRITICAL STACKING|

关键部件非国产触发 WARNING KEY_COMPONENT。成本和部件均通过才满足本国产品模拟条件。该检查独立于企业扣除，不额外计算本国产品价格优惠。联合体申请缺份额同样触发 SHARE_CONFLICT。混合联合体申请单体类别触发 CRITICAL MODE_CONFLICT。申请缺对应依据触发 CRITICAL MISSING_EVIDENCE。任一严重冲突均使该行全部扣除暂停，按原报价参与模拟排名。未申请时不自动套用优惠。

评审价 = 报价 × (100 − 适用扣除率) ÷ 100。Decimal 精度 60，ROUND_HALF_UP 直接将评审价取到分。按金额升序并列跳号（1、1、3）。不处理多产品合并、全小微联合体、分包、关联关系、预留份额或综合评分，需另行复核适用范围。

## JSON 输出

根对象含 `policy_status`（拟议 / PENDING_POLICY_PARAM）、`disclaimer`（辅助测算声明）、`policy`（上表全部生效值）、`bids`（输入顺序）、`alerts`（可空数组，每项含字符串 `id`、`level`、`code`、`message`，级别和代码见上文）。金额和百分数均为定点字符串。

每项 bids 包含以下字段。

- `id`、`price`、`domestic_cost`、`total_production_cost`、`key_component_domestic`、`claims`、`evidence`、`sme_share_pct` 回显输入，金额固定两位，省略份额输出 null。
- `domestic_ratio_pct` 为国内成本除以总成本再乘 100，展示六位小数，判定用未舍入交叉乘积。布尔值 `ratio_ok`、`domestic_ok` 分别表示占比达标和两项均通过。`share_ok` 表示份额达标，无份额为 null。
- `missing_evidence` 为缺依据类别数组，`applied` 为实际类别或 null，`deduction_pct` 为实际扣除率（未扣为零），`exact_price` 为未舍入评审价，`evaluation_price` 为两位评审价。
- 整数 `rank_before`、`rank_after`、`rank_delta` 分别为报价名次、按分评审名次、原名次减新名次（正数表示提升）。
