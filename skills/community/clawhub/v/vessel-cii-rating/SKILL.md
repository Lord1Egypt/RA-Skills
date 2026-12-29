---
name: vessel-cii-rating
display_name: "船舶年度碳强度评级测算"
version: "1.0.0"
description: "Estimate annual vessel intensity, rating and adjacent boundary gaps using offline fuel records and supplied limits."
description_zh: "按船舶年度燃料记录、扣除量和给定分界测算碳强度、评级及升降级差距。"
---
# 船舶年度碳强度评级测算

适用于单船单年报送前复算和改善方案比较。仅作离线辅助测算，须经专业复核，不构成最终审计或合规结论。
所有系数、扣除、评级分界、等号归属及告警规则均为 **拟议 / PENDING_POLICY_PARAM**。
需自行提供同船同年适用的参数。工具不核验记录完整性、扣除资格或船型适用性，不推导法定基准，不支持其他运力单位。

## 使用示例

在仓库根目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 input.json。

```json
{
  "vessel_id": "S-01",
  "year": 2025,
  "capacity_t": 50000,
  "distance_nm": 42000,
  "excluded_nm": 2000,
  "excluded_co2_t": 200,
  "fuels": [
    {"id": "F1", "mass_t": 3000, "factor": "3.1"},
    {"id": "F2", "mass_t": 500, "factor": "3.2"}
  ],
  "bands": {"AB": 3, "BC": 4, "CD": 5, "DE": 6}
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

文件示例修正排放 10700 t，CII 为 5.35，D 级，升级需减排 700 t，降级前余量 1300 t，退出 0。
内置脱敏示例 CII 为 6.9，E 级。每次测算必须指定一次 `--input 路径` 或一次 `--demo`。
两者混用、重复指定任一来源（包括相同路径）或缺少来源，均在读取输入文件前返回 1。
可选 `--format json|md`，默认 json。可选 `--strict-exit` 使 CRITICAL 返回 2，两种输出格式均适用。
合法输入其余情况返回 0，参数、文件或数据错误返回 1。使用 `-h` 或 `--help` 查看帮助。

## 输入字段

输入文件为 UTF-8 JSON，可带 BOM。仅接受以下字段，全部必填，各层键不可重复。
数值接受普通十进制 JSON 数字或数字字符串，使用 ASCII 数字，整数部分 1 至 24 位，小数最多 12 位。
两种写法均拒绝科学计数法。数值字段不接受布尔或非有限值，数字字符串不能带正号或空白。
船舶和燃料记录标识均为 1 至 64 个 Unicode 字母、数字、下划线或 ASCII 短横线，区分大小写，禁止 C0、DEL 和 C1 控制字符。

|字段|含义和限制|
|---|---|
|vessel_id / year|脱敏船舶标识 / 1000 至 9999 的整数年份|
|capacity_t|正运力，吨|
|distance_nm / excluded_nm|正全年航程 / 非负扣除航程，海里，后者严格小于前者|
|excluded_co2_t|非负扣除排放，吨 CO₂，不超过全年排放|
|fuels|1 至 10000 条对象。id 为唯一记录标识，mass_t 为非负燃料吨数，factor 为每吨燃料对应的正 CO₂ 吨数|
|bands|对象，AB、BC、CD、DE 为本船本年严格递增的正强度分界，单位 g CO₂/吨海里|

## 规则与输出

数值使用 Decimal。每条 co2_t = mass_t × factor。全年 total_co2_t 为各条之和，减去 excluded_co2_t 得 corrected_co2_t。
eligible_nm = distance_nm − excluded_nm，work_t_nm = capacity_t × eligible_nm。
cii = corrected_co2_t × 1000000 ÷ work_t_nm。以未舍入强度 I 判级。

|区间|rating|告警 level / code|
|---|---|---|
|I ≤ AB|A|无|
|AB < I ≤ BC|B|无|
|BC < I ≤ CD|C|无|
|CD < I ≤ DE|D|WARNING / RATING_D|
|DE < I|E|CRITICAL / RATING_E|

JSON 顶层返回全部输入字段，fuels 各条追加 co2_t。另含以下字段。

- policy 为拟议标记，disclaimer 为辅助工具声明。
- total_co2_t、corrected_co2_t、eligible_nm、work_t_nm、cii、rating 按上式和表格计算。
- upgrade、downgrade 分别指向较优、较差相邻分界。A 的 upgrade 和 E 的 downgrade 为 null。
  其余为对象，boundary 为分界键，gap_cii 为强度与分界的绝对差，gap_co2_t 为未舍入差乘运输功再除以 1000000。
  运输功固定时，减排达到升级差额即可升级，增排超过降级余量才降级。
- alerts 为空数组或含一条对象，level、code 见表，message 为中文提示。

JSON 中的标识保留原值，所有输出数值均为无指数十进制字符串，去除小数尾零和负零。仅 cii、gap_cii 按 ROUND_HALF_UP 保留至多六位小数。
极小差距可能显示为零，可核对精确的 gap_co2_t。Markdown 按排放明细、等级与分界、风险提示展示。
船舶标识和燃料记录标识在 Markdown 中均以行内代码显示，保留 `F`、`_F_` 和 `__F__` 等标识之间的区别。

## 资源索引

- `engine.py` 离线 CLI 与内置示例
- `test_engine.py` 边界、输入校验、文档示例和命令行测试
