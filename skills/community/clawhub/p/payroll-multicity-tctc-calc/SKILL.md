---
name: payroll-multicity-tctc-calc
display_name: "跨城月度薪酬批核算、五险一金上下限封顶、法定加班费与雇主全口径人力成本（TCTC）审计器"
version: "1.0.0"
description: "Reconcile monthly payroll, capped contributions, overtime, cumulative withholding and department costs offline."
description_zh: "按脱敏城市方案复算五险一金、考勤、累计预扣和实发，核对部门成本。"
---
# 跨城月度薪酬与 TCTC 复核

适用于单月多城市工资批次的发薪前复核。仅供人事财务辅助使用，不用于正式报税或最终审计。
全部费率、上下限、税表及核算阈值均为**拟议 / PENDING_POLICY_PARAM**，调用方须自行核实适用月份和口径。
不核验地区政策、加班资格、调休、部分月最低工资折算、年度奖金、退税或外包结算。

## 使用示例

Python 3.10+，在仓库根目录运行。将下方 JSON 保存为 UTF-8 的 batch.json。

```bash
python -X utf8 scripts/engine.py --input batch.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

`--demo` 和 `--input <路径>` 必选其一。`--format json|md` 默认 json。`-h` 或 `--help` 查看帮助。
有效报告默认退出 0。加 `--strict-exit` 后存在 CRITICAL 退出 2，无异常或仅 WARNING 退出 0。
参数、文件、编码或数据错误退出 1，错误信息写入标准错误。

```json
{
  "period": "2026-01",
  "cities": {
    "A": {
      "minimum": 2000,
      "funds": {
        "pension":      {"lower":4000,"upper":20000,"employee_pct":8,"employer_pct":16},
        "medical":      {"lower":4000,"upper":20000,"employee_pct":2,"employer_pct":6},
        "unemployment": {"lower":4000,"upper":20000,"employee_pct":0.5,"employer_pct":0.5},
        "injury":       {"lower":4000,"upper":20000,"employee_pct":0,"employer_pct":0.3},
        "maternity":    {"lower":4000,"upper":20000,"employee_pct":0,"employer_pct":0.7},
        "housing":      {"lower":4000,"upper":20000,"employee_pct":5,"employer_pct":5}
      }
    }
  },
  "employees": [
    {
      "id":"E1","city":"A","department":"D1","base":10000,
      "contribution_base":10000,"proposed_net":"8346.50",
      "prior_gross":0,"prior_deductions":0,"prior_withheld":0,
      "leave_days":0,"weekday_hours":0,"rest_hours":0,"holiday_hours":0,
      "allowances":200,"extra_deduction":0
    }
  ],
  "department_costs":{"D1":13050}
}
```

示例个人缴费 1550.00，单位缴费 2850.00，本月预扣 103.50，实发 8346.50，部门成本 13050.00，无预警。
内置演示另含封顶与加班，合计 34470.00，触发 NET_MISMATCH 和 COST_MISMATCH。

## 输入约定

仅接受上述字段，拒绝重复键。除下列可选项外均必填。代号为 1 至 32 位大写英文字母、数字或短横线，首位为字母。
只传脱敏代号。金额单位为人民币元。数值可用普通十进制 JSON 数或字符串，非负，整数部分最多 15 位，
小数最多 2 位，百分数最多 6 位，拒绝布尔值、指数和非有限数，负零归零。

|字段|含义与边界|
|---|---|
|period|0001-01 至 9999-12，YYYY-MM|
|cities|非空城市代号映射。各方案含正数 minimum 和完整 funds|
|funds|养老 pension、医疗 medical、失业 unemployment、工伤 injury、生育 maternity、公积金 housing|
|各项目|0 ≤ lower ≤ upper，upper 为正。个人 employee_pct、单位 employer_pct 各在 0 至 100，8 表示 8%|
|employees|非空数组。id 工号，city 引用方案，department 部门|
|base / contribution_base / proposed_net|正数月薪、六项共用的原始缴费基数、拟发净额|
|prior_gross / prior_deductions / prior_withheld|同年截至上月累计应发、累计全部税前扣除（含既往基本减除及个人缴费）、累计已扣税。一月全零，已扣税不得超过收入|
|leave_days|可选，缺省 0，最多 21.75 天|
|weekday_hours / rest_hours / holiday_hours|可选，各缺省 0，分别为工作日、休息日、节假日可计薪加班小时。合计加请假天数 × 8 不超过当月自然小时数|
|allowances / extra_deduction|可选，各缺省 0。仅计雇主成本的额外津贴、本月其他税前扣除。两者均不直接增减实发|
|department_costs|部门代号到申报成本的非空映射，键须与员工所属部门集合一致|

## 运算与边界

十进制 ROUND_HALF_UP，逐险种逐方、请假总额、各类加班费及累计税额分别舍入到分，日薪与时薪不提前舍入。

- 每项基数低于 lower 取 lower，高于 upper 取 upper，区间内含端点取原值。双方各以核定基数乘百分数再除以 100。
- 请假扣款为月薪 × 天数 ÷ 21.75。各类加班费为月薪 × 小时 × 倍率 ÷ (21.75 × 8)，倍率依次为 1.5、2、3。应发为月薪减请假加三类加班费。
- 累计应税所得为期初收入加本月应发，减期初扣除、本月个人缴费、其他扣除及本月基本减除 5000，最低为零。
- 累计税额为累计应税所得乘税率减速算扣除数。下表按首个满足的上限取档。

|累计上限（含）|36000|144000|300000|420000|660000|960000|更高|
|---|---:|---:|---:|---:|---:|---:|---:|
|税率|3%|10%|20%|25%|30%|35%|45%|
|速算扣除数|0|2520|16920|31920|52920|85920|181920|

- 累计税额减期初已扣税得差额，本月预扣取差额与零的较大值。实发为应发减个人缴费减本月预扣。
- TCTC 为应发加单位六项缴费加额外津贴，按部门逐行汇总。重复工号保留全部行，核实前不得据此结算。

|触发条件|代码|等级|
|---|---|---|
|同批相同工号自第二次出现起，跨城跨部门也检查|DUPLICATE_ID|CRITICAL|
|应发或实发低于城市 minimum，相等通过|GROSS_BELOW_MINIMUM / NET_BELOW_MINIMUM|CRITICAL|
|拟发减实发的绝对值大于 0.01，等于或小于通过|NET_MISMATCH|CRITICAL|
|部门申报减计算成本非零|COST_MISMATCH|CRITICAL|
|税额差额小于零，暂不退税|TAX_CREDIT|WARNING|

## JSON 输出

金额均为两位小数字符串。Markdown 展示同一批次的成本、预警及逐人明细。

- 顶层含 title、period、policy、disclaimer、employees、departments、total_tctc（全批成本）、alerts。
- employees 按输入顺序返回 id、city、department、minimum、contribution_base、funds（六项各含核定 base、个人 employee、单位 employer）、
  employee、employer（双方合计各列）、leave（扣款）、overtime（以三个小时字段名为键，值为对应加班费）、gross（应发）、
  taxable_ytd、tax_ytd、tax_delta、withheld（累计应税、累计税额、差额、本月预扣）、net、proposed_net、net_gap（拟发减实发）、allowances、tctc。
- departments 按部门代号返回 gross、employer、allowances、tctc、declared（申报）、gap（申报减计算）。
- alerts 为数组，每项含 level、code、department，员工级另含 row（从 1 起的行号）、id。

## 资源索引

- `engine.py` 离线命令行引擎及双城演示。
- `test_engine.py` 单元测试、文档示例及 CLI 进程回归。
