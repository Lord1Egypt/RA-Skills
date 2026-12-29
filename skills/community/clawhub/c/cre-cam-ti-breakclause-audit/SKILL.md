---
name: cre-cam-ti-breakclause-audit
display_name: "商业地产/仓储租赁公共区域维护费（CAM）年度核对、装修补贴（TI）摊销与解约罚金审计器"
version: "1.0.0"
description: "Reconcile annual tenant expenses, amortize lease incentives and compare exit costs."
description_zh: "适用于办公、零售、仓储租户收到年度费用账单、核对装修提款或评估提前退出时。"
---
# 租户费用与退出复核

本辅助工具仅按输入情景测算，非最终审计结论或法律意见。全部合同假设、阈值及示例参数均为**拟议 / PENDING_POLICY_PARAM**，须核实原始凭证、转租许可和解约权。仅比较给定日期的两种成本，不处理租赁会计、投资估值或自动推定合同条款。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一，路径可用 `-` 从标准输入读取 UTF-8 JSON。支持 BOM。
`--format json|md` 默认 md。输入错误返回 1 并写标准错误。成功默认返回 0，指定 `--strict-exit` 且含 CRITICAL 返回 2，仍输出报告。演示含红线。`-h` 或 `--help` 查看帮助。

以下为完整 case.json，应付 140.00，账单多一分，无预警。追回 350.00，解约成本 450.00，转租净成本 300.00，选择 SUBLEASE，节省 150.00。

```json
{
  "start": "2025-01-01", "break_date": "2026-01-01", "end": "2027-01-01",
  "cam": {
    "tenant_area": 100, "building_rentable_area": 1000,
    "occupancy": 0.8, "target": 0.95, "controllable": 1000,
    "fixed": 500, "variable": 800, "cap_base": 1000, "cap_rate": 0.05,
    "years": 1, "cap_mode": "compounded", "stop": 1050,
    "billed_stop": 1050, "excluded_capex": 0, "billed": "140.01"
  },
  "ti": {
    "cap": 600, "draws": [{"id": "D1", "date": "2025-01-01", "amount": 500}],
    "commission": 120, "free_rent": 80
  },
  "exit": {
    "fee": 100, "annual_rate": 0,
    "flows": [{"id": "F1", "date": "2027-01-01", "rent": 1200, "receipt": 950, "cost": 50}]
  }
}
```

## 输入与边界

字段均必填，禁止额外字段和重复键。字段名与字符串值均不允许 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后出现的控制字符。
数值用普通十进制 JSON 数或数字字符串，最多 32 字符，不接受布尔、指数或非有限值。数字字符串须匹配 `-?[0-9]+(?:\.[0-9]+)?`。负零归零。
金额为非负元，至多两位小数，面积与金额上限均为 999999999999999。比例用小数，比例及面积至多六位小数。
日期为 YYYY-MM-DD，start ≤ break_date ≤ end 且 start < end。两数组各按 date 非降序，允许同日。
id 全局区分大小写且唯一，首字符英文字母，其后至多 39 个英文字母、数字、下划线或短横线。

|输入字段|口径与边界|
|---|---|
|cam.tenant_area / building_rentable_area|同单位正面积，承租不超过可租。全年度恒定，按原值相除|
|occupancy / target|实际与目标出租率均在 (0,1]。低于目标时 variable 乘目标除以实际，否则不变|
|controllable / fixed / variable|全楼互斥费用池，分别为可控、其余固定、其余变动。均不含排除项，仅第一项封顶|
|cap_base / cap_rate / years / cap_mode|基准可控费用 B，年率 r 在 [0,1]，经过整年 n 为 0 至 100 的整数，不带小数点。compounded 上限 B×(1+r)^n，cumulative 上限 B×(1+n×r)。超限取上限并报 WARNING CAP_APPLIED|
|stop / billed_stop|全楼基年应扣与账单实扣。同额通过，少扣 CRITICAL STOP_SHORT，多扣 WARNING STOP_HIGH|
|excluded_capex / billed|租户账单中转嫁的排除资本支出及年度账单总额。前者大于零即 CRITICAL EXCLUDED_CAPEX，不重复加回|
|ti.cap / draws|额度与截至解约日实际提款数组，可空。每笔 id、date、正金额 amount，起租日起至解约日含当日，须早于到期日。合计超过额度报 CRITICAL TI_OVER_CAP，按实提试算|
|commission / free_rent|起租时已授予的佣金和免租总额。与各笔提款均从各自发生日直线摊至 end|
|exit.fee / annual_rate|解约日即付固定罚金，年有效折现率在 [0,1]|
|flows|解约日至到期日含两端的完整转租情景数组，提前退出至少一行。每笔 id、date、原租约付款 rent、转租收入 receipt、转租费用 cost。无发生额填零|

## JSON 输出与计算

金额按 Decimal ROUND_HALF_UP 到分，数值输出为定点字符串。顶层含 policy、disclaimer、break_date、cam、ti、exit、alerts。
alerts 为含 level、code、message 的数组，无提示时为空。Markdown 汇总同一结果。

- cam 返回 tenant_area、building_rentable_area、share（展示 24 位小数）、gross_variable（折算变动额）、cap_mode、ceiling（上限）、allowed（可控计入额）、stop、billed_stop、excluded_capex、billed、due、delta。
  due 为可控计入额加 fixed 加折算变动额减 stop，最低零，再乘原面积比后舍入。delta 为 billed 减 due，仅大于 0.01 报 CRITICAL OVERCHARGE。账单差异无法单独证明折算错误。
- ti 返回 cap、drawn（已提）、unused（剩余额度）、excess（超额）、draws（输入各行追加 balance）、ti_balance、commission_balance、free_rent_balance、clawback。
  各项余额按原额乘剩余实际天数除以该项总天数，逐笔舍入。起算日全额，到期日为零。后三类余额合计为解约追回款。
- exit 返回 fee、penalty（fee 加 clawback）、rent_pv（原付款现值）、net_recovery_pv（收入减费用的现值）、sublease_cost（转租净成本现值）、choice、savings（两方案到分后成本差的绝对值）。
  设 b = 1 + annual_rate，d 为各笔距解约日的实际天数。三项现值分别汇总 rent、receipt − cost、rent − receipt + cost 除以 b^(d/365) 的结果，各自最后一次舍入到分。转租净成本可为负，不能用两项已舍入的展示值相减。
  计算时将现金流归集到下一个 365 天整倍数（恰逢整倍数时保持原日），以共同分母汇总后再除。整年倍率精确计算，不足一年的倍率用 60 位有效数字的 Decimal 幂近似。同日拆分或合并不影响结果。例：年率 0.20，365 天后净付款 540.03，现值 450.025 舍入为 450.03，解约成本 450.02 时选 BREAK，节省 0.01。
  按到分后的金额比较，解约成本低选 BREAK，高选 SUBLEASE，相等 TIE。未输入的空置、税费、违约风险等不推算，有红线时结果仅供情景复核。

## 资源索引

- `engine.py` 提供命令行、脱敏演示和报告。
- `test_engine.py` 覆盖规则边界、文档示例及命令行。
