---
name: pv-storage-carbon-calc
display_name: "园区屋顶光伏/BIPV 发电量、峰谷套利光储充收益与二氧化碳减排量确定性测算器"
version: "1.0.0"
description: "Offline Decimal model for rooftop PV, BIPV, storage arbitrage, static payback and avoided CO2."
description_zh: "按年测算光伏分流收益、储能损耗后套利、回收期与光伏减排量。"
---
# 园区屋顶光伏/BIPV 发电量、峰谷套利光储充收益与二氧化碳减排量确定性测算器

适用于园区方案比选、光储充负荷自用收益估算和减排情景复核。仅作情景测算辅助工具，不构成最终审计、减排认证或投资结论。所有电价、排放因子、情景假设与预警规则均为**拟议 / PENDING_POLICY_PARAM**，需按项目核实。

## 命令

在技能目录用 Python 3.10+ 运行。将下方示例保存为 input.json 即可使用第二条命令。

```sh
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。成功输出到标准输出，正常或仅 WARN 返回 0。CRITICAL 默认返回 0，加 `--strict-exit` 返回 2，仍输出完整报告。参数或输入错误写标准错误并返回 1。演示包含亏损套利与期内未回本。

## 输入示例

```json
{
  "years": 3,
  "capex": 1500,
  "annual_opex": 100,
  "self_price": "1",
  "feed_price": "0.5",
  "grid_emission_factor": "0.5",
  "arrays": [
    {"id":"Roof_A","kwp":1,"sun_hours":1250,"pr":"0.8","self_ratio":"0.6","degradation":"0.01"}
  ],
  "battery": {
    "kwh":2,"dod":"0.5","efficiency":"0.8","cycles_per_day":1,
    "degradation":"0.02","peak_price":1,"valley_price":"0.4"
  }
}
```

示例首年发电 1000 kWh，自用 600 kWh，上网 400 kWh，套利 146 元，净现金流 846 元，减排 500 kg CO₂。第二年净现金流 835.08 元，回收期为 1 + 654 / 835.08 年。

## 输入字段和边界

UTF-8 JSON 对象，允许 BOM。仅 battery 可省略，省略时全部储能量和金额为零。拒绝重复键、多余字段、空值、布尔数、非有限数与指数写法。除 id、years 和容器外均为普通十进制数或同格式字符串，整数部分无多余前导零，最多 8 位小数，默认闭区间 [0, 1000000000000]，负零归零。比例用 0 至 1 的小数。

|位置|字段|含义与限制|
|---|---|---|
|根|years|JSON 整数 1 至 100，按第 1 年到第 N 年顺序生成|
|根|capex, annual_opex|期初投资、每年固定运维费，元|
|根|self_price, feed_price|自用替代电价、上网电价，元/kWh|
|根|grid_emission_factor|拟议 / PENDING_POLICY_PARAM，kg CO₂/kWh|
|根|arrays, battery|1 至 1000 个光伏阵列的数组、可选单个储能对象|
|arrays[]|id|区分大小写且唯一，1 至 32 位，英文字母开头，后续允许英文字母、数字、下划线和短横线|
|arrays[]|kwp, sun_hours|装机 kWp 大于 0，全年等效日照小时 [0,8760]|
|arrays[]|pr, self_ratio|系统性能比 (0,1]，自用比例 [0,1]|
|battery|kwh, dod, efficiency|额定充入容量 kWh 大于 0，放电深度与往返效率均为 (0,1]|
|battery|cycles_per_day|日均循环次数 [0,24]，允许小数，0 停用|
|battery|peak_price, valley_price|峰时抵扣电价、谷时购电价，元/kWh|
|两类设备各自填写|degradation|年线性衰减率 [0,1]，乘以 years 减一后不得超过 1，等于 1 时末年容量为零|

## 输出与核算

JSON 根字段 title、policy、disclaimer 为标题、拟议标记与免责声明。另回显 capex、annual_opex、self_price、feed_price、grid_emission_factor。除 year 与 full_years 为整数外，数值输出均为去尾零的定点字符串。使用 Decimal 和 ROUND_HALF_UP，逐年金额和合计保留计算精度。

annual 为按 year 升序排列的对象数组。两类设备均用剩余比例 1 − (year − 1) × degradation，首年无衰减。totals 对下表各字段逐项求和，不含 year 与累计余额。

|字段|年度计算|
|---|---|
|pv_kwh, self_kwh, feed_kwh|各阵列 kwp × sun_hours × pr × 剩余比例，分别汇总发电量、自用量（乘 self_ratio）和余电量|
|self_savings, feed_revenue|自用量 × self_price，上网量 × feed_price，元|
|charge_kwh, discharge_kwh|谷充量为 kwh × 剩余比例 × dod × cycles_per_day × 365，峰放量为谷充量 × efficiency|
|charge_cost, discharge_value, storage_net|谷充量 × valley_price，峰放量 × peak_price，后者减前者，元|
|net_cashflow|自用节省 + 上网收益 + 套利净额 − annual_opex，元|
|co2_kg|pv_kwh × grid_emission_factor，kg CO₂|

annual 每行另含 cumulative_cashflow，即从 −capex 起累计净现金流，根字段 cumulative_cashflow 为期末余额。假定年内现金流均匀，首次余额从负转为非负时，根对象 payback_exact 记录已满年数 full_years、年初未收回额 unrecovered、该年净额 recovery_year_net。根字段 payback_years 为已满年数加后两者之商，四舍五入至 8 位小数。零投资时为 "0" 且 payback_exact 为 null，期内未回本时两者均为 null。

alerts 为对象数组，每项含 level、code、message（中文说明）。以下为拟议 / PENDING_POLICY_PARAM 规则。

|条件|level|code|
|---|---|---|
|启用循环且 peak_price × efficiency < valley_price|CRITICAL|NEGATIVE_SPREAD|
|启用循环且两者相等|WARN|ZERO_SPREAD|
|前者大于后者或未启用循环|无价差提示|无|
|期内未回本|WARN|NO_PAYBACK|

Markdown 展示汇总、风险与年度明细。充电负荷可计入自用，储能独立从电网谷充，假定峰时有足够负荷。光伏减排为毛估算，不重复计入储能放电，也未扣除储能损耗排放。未模拟逐时调度、功率限制、充电服务费、税费、折现、换电池或残值。
