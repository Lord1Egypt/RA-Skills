---
name: rpa-automation-roi-auditor
display_name: "企业 RPA 与 AI 流程自动化 ROI、异常人工兜底损耗及 FTE 工时回本周期审计器"
version: "1.0.0"
description: "Audit annual labor savings, exception overhead, three-year economics and portfolio priorities offline."
description_zh: "按年度预测或生产汇总数据扣除返工和监督工时，测算三年收益并排序。"
---
# 企业 RPA 与 AI 流程自动化 ROI、异常人工兜底损耗及 FTE 工时回本周期审计器

适用于自动化立项筛选、生产复盘及高频界面变更排查。本辅助工具仅供情景测算，不构成最终审计意见。释放工时折价不代表已实现现金节省。

## 使用示例

Python 3.10+，仅用标准库。在技能目录执行，将下方示例另存为 UTF-8 的 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 md。
成功默认退出 0，启用 `--strict-exit` 时含 CRITICAL 返回 2，仅警告或无风险仍为 0。参数或输入无效返回 1，错误写入标准错误。演示含严重风险。

```json
{
  "exception_cap_pct": 10,
  "ui_change_cap_pct": 20,
  "discount_pct": 8,
  "processes": [
    {
      "id": "A",
      "annual_volume": 12000,
      "manual_minutes": 5,
      "exception_pct": 2,
      "rework_minutes": 15,
      "supervision_hours": 40,
      "hourly_cost": 80,
      "development": 30000,
      "integration": 6000,
      "annual_license": 8000,
      "api_per_run": "0.25",
      "annual_maintenance": 3000,
      "ui_change_pct": 5
    }
  ]
}
```

示例无预警，年净释放 900.00 小时，三年净节省 138000.00 元，ROI 176.92%，NPV 113471.63 元，回本 7.448276 个月。

## 输入约定

根对象必填 processes（1 至 1000 个流程对象）。可选 exception_cap_pct、ui_change_cap_pct、discount_pct 分别为异常率上限、界面变更率上限、年折现率，默认依次为 10、20、8。默认值、配置值与决策规则均为 **拟议 / PENDING_POLICY_PARAM**。

禁止重复键、多余字段、布尔数值及非有限数。各百分数单位为百分点，范围 [0,100]。其他数值范围 [0,1000000000000]，另见下表。金额单位为元。允许负零，输入与参数中的零统一输出为 `"0"`。数值有两种输入形式。

- JSON 数字允许科学计数法，按 Decimal 解析后的指数检查小数位数，最多六位，保留末尾零计数。例如 `1e-6` 可用，`1e-7` 和 `1.0E-6` 均超出六位。
- 十进制字符串只接受 1 至 13 位 ASCII 整数数字，可带前导负号和小数点后 1 至 6 位数字。禁止空白、加号和科学计数法，例如 `"1e-6"` 无效，`"0.000001"` 可用。

|流程必填字段|含义|
|---|---|
|id|脱敏编号，ASCII 字母开头，后接 ASCII 字母、数字、下划线或短横线，总长 1 至 32，区分大小写且唯一。任何位置均禁止 C0、DEL、C1 控制字符|
|annual_volume|年运行次数，整数，包含失败，每次均计费|
|manual_minutes|每次原人工处理分钟数，正数|
|exception_pct、rework_minutes|异常率、每次异常全部人工兜底分钟数|
|supervision_hours、hourly_cost|年度监督与维护人工小时、每小时人工成本（正数）|
|development、integration|期初开发费、集成费|
|annual_license、api_per_run、annual_maintenance|年度平台及编排许可费、单次模型或接口费用、年度维护费（剔除已计人工）|
|ui_change_pct|受界面变更影响的运行占比|

## 计算与边界

年度业务量 V，异常率小数 e，界面变更率小数 u，年折现率小数 d。仅接收年度汇总，不接受时间序列或日期区间。三年运行条件不变，不计税、残值及增长。共享成本须预先分摊。

- 毛工时 = V × manual_minutes / 60，返工工时 = V × e × rework_minutes / 60。净 FTE 工时 = 毛工时 − 返工工时 − supervision_hours。年人工折价 B = 净工时 × hourly_cost。
- 期初投入 K = development + integration。年运营费 O = annual_license + V × api_per_run + annual_maintenance。年净现金流 C = B − O。
- 三年 TCO = K + 3O，净节省 = 3C − K，ROI = 净节省 / TCO × 100%，NPV = 三个年末 C 分别按 (1+d) 的一至三次方折现后合计减 K。
- 简单回本期 M = 12K / C，按月均匀流入，可外推超过 36 个月。C ≤ 0 时返回 null，C > 0 且 K = 0 时为零。TCO 为零时 ROI 为 null。
- 稳定性分 = 100(1−e)(1−u)，业务量分 = 100V / 组合最大 V（全零取零）。C > 0 时回本分 = 100 × 36 / (36 + M) = 300C / (3C + K)，直接用 C 和 K 计算。C ≤ 0 时回本分为零。
- 总分为三项等权平均，先通分再计算，不对中间分项或回本月数取整。含 CRITICAL 的流程排在其余流程之后，组内按精确总分降序，以分子、分母交叉相乘比较。仅精确同分时按 id 的 ASCII 顺序升序排列。稳定性仅为排序指标。

|拟议 / PENDING_POLICY_PARAM 判定项|小于边界|等于边界|大于边界|
|---|---|---|---|
|异常率与上限|无|无|CRITICAL EXCEPTION_CAP|
|界面变更率与上限|无|无|WARNING BRITTLE_UI|
|净工时与零|CRITICAL NEGATIVE_HOURS|无|无|
|三年净节省与零|CRITICAL NEGATIVE_SAVINGS|无|无|

## JSON 输出

根对象含 policy（拟议标记）、disclaimer（辅助工具声明）、parameters（三个生效配置，同输入字段名）和 processes（排序后的流程数组）。每项字段如下。

|字段|说明|
|---|---|
|rank、id、inputs|从 1 起的整数名次、编号、该流程除 id 外的全部输入数值|
|gross_hours、rework_hours、net_hours、annual_labor_value|年毛工时、返工工时、净工时、人工折价|
|capex、annual_api、annual_opex、annual_net_cash|期初投入、年度接口费、年度运营费、年净现金流|
|tco_3y、net_savings_3y、npv_3y、roi_pct、payback_months|三年总成本、净节省、净现值、ROI 百分数、简单回本月数|
|stability_score、volume_score、speed_score、score|稳定性分、业务量分、回本分、总分|
|alerts|数组，每项含 level、code（见边界表）、message（中文说明）、policy（拟议标记），无风险为空数组|

除名次及上述 null 外，数值以定点字符串输出。输入与参数保留数值，计算结果按 ROUND_HALF_UP 展示两位小数，回本月数六位。判定使用展示舍入前的值，微小亏损可能显示为零。

## 资源索引

- `engine.py` 提供命令行、脱敏演示、测算与中文报告。
- `test_engine.py` 提供边界、输入以及命令行回归测试。
