---
name: prc-labor-severance-calc
display_name: "中国劳动法离职经济补偿金（N / N+1 / 2N）、社平三倍封顶与未休年假折算合规核算器"
version: "1.0.0"
description: "Estimate severance, notice pay, unused leave and the tax exemption split offline."
description_zh: "用于人力资源与法务离职方案复核，识别双封顶、免税超额与少付风险。"
---
# 离职结算复核

仅供人力资源与法务辅助测算，不构成正式法律意见、仲裁裁决或最终审计结论。
当地最低工资、月社平和年社平均为**拟议 / PENDING_POLICY_PARAM**，请核实适用地区、年度和统计口径。

## 使用示例

在技能目录运行，使用 Python 3.10+ 标准库，离线只读。将下方 JSON 存为 `case.json`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 默认 md。
`--strict-exit` 下任一 CRITICAL 返回 2，否则成功返回 0。未开启时含风险也返回 0。
输入或参数错误返回 1，错误写入标准错误。演示含少付案例。

```json
{
  "cases": [{
    "id": "A",
    "hire_date": "2024-01-01",
    "termination_date": "2025-06-30",
    "mode": "N+1",
    "average_wage": "8700.00",
    "prior_wage": 9000,
    "minimum_wage": 2200,
    "local_monthly": 8000,
    "local_annual": 96000,
    "career_years": 3,
    "leave_wage": 8700,
    "leave_taken": 1,
    "offer": 27200
  }]
}
```

示例计付 N 为 2.0，本金 17400.00，代通知金 9000.00，年假补付 800.00，合计 27200.00，无预警。

## 输入

UTF-8 JSON 顶层仅含 `cases` 数组（1 至 1000 项），禁止重复键和额外字段。
下表除特别注明外均必填。数值接受普通十进制数字或数字字符串，整数部分至多 12 位，
金额单位为元，至多两位小数。拒绝布尔、指数（含 JSON 数字和数字字符串）、非有限数、负数及空白，负零按零处理。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|字段|含义与约束|
|---|---|
|id|批内唯一匿名字符串，正则 `[A-Z][A-Z0-9-]{0,31}`，勿填个人信息|
|hire_date / termination_date|入职及最后在职日，YYYY-MM-DD，2008 至 9997 年，允许同日|
|mode|字符串 N、N+1 或 2N，由使用者先核定适用情形|
|average_wage|解除或终止前 12 个月月均应得工资，未满按实际工作月数核定，正数|
|prior_wage|仅 N+1 必填，其他模式禁填，上月工资标准，正数|
|minimum_wage|当地适用月最低工资，正数，不超过月社平三倍|
|local_monthly / local_annual|当地上年度职工月平均工资及年平均工资，分别为正数，独立核定|
|career_years|离职时累计完整工作年数，整数 0 至 80。下限为本单位已满的整年数，余期折算的 N 不计入下限|
|leave_wage|支付前 12 个月剔除加班工资后的月均工资，未满按实际月份核定，正数|
|leave_taken|本年本单位已休法定年假，整数 0 至全年额度|
|offer|可选，覆盖本金、代通知金和年假补付的税前方案总额，允许零|

## 核算规则与边界

|项目|处理|
|---|---|
|工龄|首尾均计入，以入职日推算整年和半年，目标月无同号日时至月末满期。整年后无余期加 0，有余期不足六个月加 0.5，满六个月加 1|
|补偿基数|低于最低工资时托底。月均工资严格高于月社平三倍时按三倍且计付 N 至多 12，等于时两项均不限|
|模式|N 为基数乘计付 N。N+1 适用于第四十条以额外一个月工资替代提前三十日书面通知，上月工资独立计付。2N 为违法解除或终止赔偿，本金直接乘二，不叠加 N 或代通知金|
|年假|累计不足 1 年为 0，满 1、10、20 年分别为 5、10、15 天。离职当年本单位已过日历天数乘全年额度除以 365，闰年同分母，舍去不足一天部分，再减已休，最低为零|
|补付|假设正常工资已付，剔除加班费的月均工资乘未休天数乘 200% 除以 21.75，不预先舍入日薪|
|个税|假设本金符合解除劳动关系一次性补偿收入条件，年社平三倍以内含等额免税，超额单列。代通知金、年假款、其他补助和赔偿适用性另核，不计算实际税额|
|金额和预警|本金和年假补付分别 ROUND_HALF_UP 至分后加总代通知金。仅方案严格小于合计触发 CRITICAL，未提供方案不判断少付|

依据《劳动合同法》第四十、四十六、四十七、八十七条及实施条例第二十、二十五、二十七条，
《职工带薪年休假条例》第二至四条、《企业职工带薪年休假实施办法》第十至十二条、财税〔2018〕164 号第五条。
仅处理单段连续任职。工资均值由调用方提供。需预先确认连续工作满十二个月等休假条件，
不自动判断解除事由、跨年度结转、年中资格或档次变更、法定除外、书面放弃、历史分段及地方特殊规则。
入职日期边界、累计年数和数字长度限制为工具支持范围。

## JSON 输出

顶层 `title`、`policy`、`disclaimer` 均为字符串，`cases` 按输入顺序返回下列字段。
金额均为两位小数字符串，天数为整数。

|字段|含义|
|---|---|
|id / mode / hire_date / termination_date|原编号、模式及日期字符串|
|service_days / residual_days|在职总天数、扣除完整年后的余天|
|raw_n / n / capped|原始与计付年数（一位小数字符串）、是否触发双上限（布尔）|
|wage_cap / wage_base / principal / notice|月上限、实际基数、补偿或赔偿本金、代通知金|
|annual_days / calendar_days / accrued_days / leave_taken / unused_days|全年额度、本年在职天数、折算额度、已休、待付天数|
|leave_extra / total / offer|年假补付、应付合计、方案总额（缺省为 null）|
|tax_limit / exempt / taxable_excess|免税限额、试算免税额、超额本金|
|alerts|数组，元素含字符串 level、code、message。WARNING 对应 HIGH_WAGE、WAGE_FLOOR、TAX_EXCESS，CRITICAL 对应 LOW_OFFER，无预警为空数组|

## 资源索引

- `engine.py` 提供计算引擎、脱敏演示和命令行报告。
- `test_engine.py` 提供边界、输入与命令行回归测试。
