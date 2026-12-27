---
name: software-cost-fp-manmonth
description: 政务软件研发人月工作量估算、功能点复用扣减与集成费率红线测算器。Estimate software effort and audit reuse deductions, integration and maintenance fees, and budget caps.
---

# 政务软件研发人月工作量估算、功能点复用扣减与集成费率红线测算器

适用于政务或企业软件预算编制、按岗位拆分研发任务、复核功能点复用依据、检查整体含税报价和分项限价。Python 3.10+，仅标准库，离线读取输入，报告写至标准输出。

## 调用

在仓库根目录执行，输入文件由使用者提供。默认输出中文 Markdown。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json
```

必须单选 `--demo` 或 `--input`。有效报告默认退出 0。启用 `--strict-exit` 后，OK 和 WARNING 返回 0，CRITICAL 返回 2。参数、文件、JSON 或结构错误均返回 1，错误写至标准错误。

演示拟议总限价 85000 元，分项 40000、35000、10000 元。测算总额 83100 元仍有余额，但交付超 200 元，集成费超 100 元，配置验证缺依据。运维费正好达到上限。

## JSON 输入

以下单项示例的所有参数均为拟议（PENDING_POLICY_PARAM），可保存为 UTF-8 的 input.json。

```json
{
  "budget": "20000.00",
  "caps": {"开发交付": 20000},
  "rates": {"开发": 17400},
  "reuse_pct": {"new": 0, "minor_mod": 25, "major_reuse": 60, "cots_config": 80},
  "integration_pct": 10, "om_pct": 5,
  "items": [{
    "name": "开发交付", "quantity": 1, "unit_price": 6500, "subtotal": 6500,
    "modules": [{"name": "看板", "role": "开发", "tier": "minor_mod",
                 "fp": 10, "hours_per_fp": 4, "evidence": "沿用图表布局"}],
    "charges": [{"id": "许可包", "kind": "software", "amount": 3200},
                {"id": "联调", "kind": "integration", "amount": 300}]
  }]
}
```

数值允许 JSON 数字或十进制字符串，有限、非负、小于 10^12，金额最多两位小数，其他最多八位。百分数范围 [0,100]，10 表示 10%。文本须非空、可打印，无首尾空白及竖线。拒绝重复键和未知字段。

|位置|必填字段及类型|可选字段与默认值|
|---|---|---|
|根对象|budget 总限价，caps 分项名到限价的非空对象，rates 岗位到正月费率的非空对象，reuse_pct 四档对象，integration_pct 和 om_pct 费率上限，items 响应数组|hours_per_month 正数 174，days_per_month 正数 21.75，om_base 运维基数默认同购置基数，quoted_total 申报总价默认小计之和|
|items[]|name 对应 caps 键，quantity 正数量，unit_price 含税单价，subtotal 含税小计，modules 与 charges 两个数组至少一个有内容|无|
|modules[]|name 任务名，role 岗位，tier 档位，正数 hours 或正数 fp 与 hours_per_fp 组合，二选一|正数 complexity 复杂度和 adjustment 调整系数均默认 1，evidence 估算与扣减依据文本|
|charges[]|id 全局唯一费用标识，kind 枚举，amount 含税金额|无|

复用档位为 new 新建（必须为 0）、minor_mod 小改、major_reuse 大量复用、cots_config 成品配置。各值表示省去的工作量比例。费用类别为 hardware 硬件购置、software 软件购置、integration 集成、om 运维、other 其他。运输、差旅、安调、培训、售后与税费应按实际含税口径计入，已含部分勿再列。模块和费用都填整个分项的合计工作量或金额，无需再次乘数量。

## 公式与边界

基础人时取 hours 或 fp × hours_per_fp。扣前人时 = 基础人时 × complexity × adjustment。扣减人时 = 扣前人时 × 档位百分数 ÷ 100。净人时 = 扣前 − 扣减。人月 = 净人时 ÷ 每月人时，人日 = 人月 × 每月人日。每项任务费用按未舍入人月乘岗位月费率，逐任务取分后累加，再加 charges。全部使用 Decimal 和 ROUND_HALF_UP，人日、人月和实际费率展示六位小数。

|检查|边界与结果|
|---|---|
|分项与总限价|单价乘数量取分、申报小计、明细合计分别检查，三种汇总及申报总价分别检查。任一大于对应限价为 CRITICAL，小于或等于通过|
|金额冲突|三种分项金额不一致或申报总价与小计之和不等为 CRITICAL|
|整体响应|以 caps 为应答清单，漏项或重复响应为 CRITICAL，清单外名称为输入错误|
|重复计费|跨分项同任务同岗位或同费用 id 为 CRITICAL。原始金额保留以核对报价，只有首次出现的费用可计入购置基数|
|集成与运维|购置基数仅含软硬件购置。各类实收合计大于对应基数 × 上限百分数 ÷ 100 取分值为 CRITICAL，等于或低于通过。零基数时比例为空，正收费超限|
|依据|未填 evidence 为 WARNING，仍按输入计算。扣减 100% 时净人时为零|

## JSON 输出

根对象含 skill_id、policy（全局拟议标记）、severity（最高等级 OK、WARNING 或 CRITICAL）、hours_per_month、days_per_month、rates、reuse_pct、caps 及下列字段。数值输出十进制字符串，over 为布尔值。

- items[] 保留分项字段，增加 extended 乘积、development 研发费、estimate 明细合计、cap 限价、over 超限状态。charges[] 为费用明细。modules[] 含 name、role、tier、evidence、source 基础算式、complexity、adjustment、deduction_pct、gross_hours、saved_hours、hours 净人时、days、months、rate 和 cost。
- fees.integration 与 fees.om 各含 base、cap_pct、limit、actual、actual_pct（零基数为 null）、over。
- totals 含 hours、days、months、charges 分类金额对象、estimate、quoted 小计之和、declared 申报总价、extended 乘积之和、budget、balance（预算减测算额）。
- findings[] 逐条给出 severity、code 和 message，无异常时为空数组。

## 使用限制

报告统一标记拟议 PENDING_POLICY_PARAM。示例岗位费率、复用比例、费率上限及基数均需按项目材料复核。程序不查询年度基准，不核验发票与依据真实性，不识别不同标识下的同一共用资产。输入前请脱敏，确认应答清单完整、运维周期一致。结果供预算复核使用，不作采购有效性裁定。
