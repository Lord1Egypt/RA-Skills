---
name: prc-iit-bonus-tax-optimizer
display_name: "中国个税综合所得、五险一金与年终奖最优切分（避开税率断崖）精确测算器"
version: "1.0.0"
description: "Compare consolidated and separate bonus taxation and minimize annual tax at cent precision."
description_zh: "按固定缴费基数模拟居民工资、全年一次性奖金、到手收入与雇主成本，识别税率断崖。"
---
# 使用示例

仅作辅助模拟，不构成正式申报建议或最终审计结论。所有税表、扣除限额、基数上下限、费率和预警规则均为 **拟议 / PENDING_POLICY_PARAM**，使用前核验适用年度、地区与个人资格。

Python 3.10+，在技能目录运行。二选一指定 `--demo` 或 `--input <path>`。`--input` 只能出现一次，重复指定时在读取前退出 1。仅参数值恰为 `-` 时读标准输入，`./-` 和绝对路径均读文件。`--format json|md` 默认 md，`--strict-exit` 可选，`-h/--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --input - --format json --strict-exit
```

将以下 UTF-8 JSON 作为 case.json。与演示相同，单计奖金净额比临界点少 2309.10 元，严格模式返回 2。

```json
{
  "gross_annual_salary": 240000,
  "annual_bonus": 36001,
  "contributions": [
    {"id":"social","monthly_base":20000,"lower":5000,"upper":18000,"employee_pct":"10.5","employer_pct":24},
    {"id":"housing","monthly_base":20000,"lower":5000,"upper":25000,"employee_pct":8,"employer_pct":8}
  ],
  "special_deductions": [{"id":"education","amount":24000}],
  "enterprise_pension": 4800,
  "personal_pension": 12000,
  "employer_pension": 9600
}
```

## 输入约定

文件和标准输入均为 UTF-8 JSON，可带 BOM。仅接受下列字段，禁止重复键。路径、键名和字符串值均禁止 C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），JSON 字符串中的转义按解码后检查。字符串外允许合法 JSON 空白。

金额为元，0 至 1000000000000，最多两位小数。百分数 0 至 100，最多六位小数，8 表示 8%。可用普通十进制数或对应字符串，整数部分为 1 至 13 位 ASCII 数字，字符串可含前导零，负零按零处理。两种形式均禁止科学计数法，不接受正号、空白填充、非有限数、布尔或空值。数组各 0 至 100 条，内部 id 唯一，匹配 `[a-z][a-z0-9_]{0,31}`，仅用脱敏代码。

|字段|含义|
|---|---|
|gross_annual_salary、annual_bonus|必填，不含奖金的年工资、拟发全年一次性奖金|
|contributions|必填数组，可分别列五险及公积金或按相同基数汇总。每项必填 id、monthly_base（月基数）、lower、upper（月下限≤上限）、employee_pct、employer_pct（个人及单位百分数）|
|special_deductions|可选数组，默认空。每项必填 id、amount（已核实的全年专项附加可扣额）|
|enterprise_pension、personal_pension、employer_pension|可选，默认各 0。依次为企业年金个人合规可扣缴费、个人养老金可扣缴费（≤12000）、单位另付年金，均为全年金额|

## 规则与边界

每项月基数低于下限取下限，高于上限取上限，其余含等号取原值。个人、单位分别按月乘费率，逐项四舍五入至分后乘 12。假设个人缴费均可税前扣除，个人缴费含两种个人年金或养老金，合计不得超过总收入。

综合应税所得 = max(0，切分后工资 − 60000 − 个人缴费 − 专项附加)。两税分别按金额 × 税率 − 对应速算扣除数计算，分别 ROUND_HALF_UP 至分再相加。奖金用全年金额直接比表，等价于除以 12 查月表，月速算扣除数仅减一次。

|综合应税所得或单计奖金上限（含，下界开，首档含零）|税率|综合速算扣除|奖金速算扣除|
|---:|---:|---:|---:|
|36000|3%|0|0|
|144000|10%|2520|210|
|300000|20%|16920|1410|
|420000|25%|31920|2660|
|660000|30%|52920|4410|
|960000|35%|85920|7160|
|无上限|45%|181920|15160|

固定总包和缴费，仅允许原奖金转工资。按奖金档界、综合所得档界及零应税点划分区间。档内每移动整元，两税各变化整数分，同一分币余数的总税线性变化。因此检查端点和各开区间首尾各 100 分即可覆盖最优值。同税优先保留更多奖金。

原奖金超过最近下档上限时，比较两者单计税后奖金。更低报 CRITICAL，持平报 WARN，更高或恰在档界无警。

## 退出码

|结果|默认|使用 `--strict-exit`|输出|
|---|---:|---:|---|
|无警或 WARN|0|0|标准输出写报告|
|CRITICAL|0|2|标准输出写报告|
|数值冲突，个人缴费合计超过工资与原奖金之和，或任一项 lower 大于 upper|1|2|仅标准错误写原因|
|参数、读取、JSON、结构或单字段错误（含重复 id、个人养老金超过 12000）|1|1|仅标准错误写原因|

先检查输入结构和各字段，再判断数值冲突。两种报告格式使用相同退出码。

## JSON 输出

金额和百分数均为两位小数字符串。Markdown 为同一测算的中文摘要。

- title、policy、disclaimer 为标题、参数标识、免责声明。gross 为工资加原奖金，labor_cost 为 gross 加 employer_total 和 employer_pension。
- contributions 数组每项含 id、capped_base（月）、employee、employer（年）。employee_total、employer_total 为双方五险一金年合计。
- basic、special_total、enterprise_pension、personal_pension、employer_pension、deductions 依次为基本减除、专项附加合计、三项年金及养老金输入、综合税前总扣除（不含单位缴费）。
- alerts 为空数组或一项，含 level、boundary（下档上限）、net_loss（税后奖金差额）。
- separate、consolidated、optimal 分别为原单计、全并入、最低税方案。splits 为端点及最优方案按奖金升序去重的数组。
- 每个方案均含 salary（含转入额）、bonus（单计余额）、taxable（综合应税所得）、salary_tax、bonus_tax、tax_payable（两税合计）、effective_pct（总税占 gross 的百分数，零收入为 null）、take_home（gross 减个人缴费和总税）。

## 限制与资源索引

仅模拟居民全年工资与一笔符合条件的全年一次性奖金，单计政策暂至 2027 年底。切分仅供发放前规划，不支持将已发奖金任意拆报。不核验年金缴费工资限额、专项附加资格、地方政策或基数变动，不含其他所得、减免、预缴与退补税。

- `engine.py` 离线计算与 CLI，`test_engine.py` 单元测试及进程内 CLI 测试。
- 核对依据为个人所得税法综合所得税率表、财政部 税务总局公告 2023 年第 30 号及 2024 年第 21 号。
