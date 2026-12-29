---
name: journal-counter-selection
display_name: "电子期刊单次下载成本与续订取舍"
version: "1.0.0"
description: "Normalize offline monthly COUNTER rows and maximize covered requests under renewal constraints."
description_zh: "供机构图书馆核算电子期刊包单次请求成本、查重和比较续订组合。"
---
# 电子期刊单次下载成本与续订取舍

仅供辅助分析，须经专业人员复核，不构成最终审计或续订决定。
全部口径、预算、必保清单、阈值和取舍规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在本目录运行，以下 JSON 保存为 UTF-8 的 `input.json`（可带 BOM）。

```json
{
  "start": "2025-01", "end": "2025-02", "metric": "Total_Item_Requests",
  "budget": "100.00", "max_packages": 2, "mandatory": ["J1"],
  "reports": [
    {"title":"J1","month":"2025-01","metric":"Total_Item_Requests","requests":10},
    {"title":"J1","month":"2025-02","metric":"Total_Item_Requests","requests":5},
    {"title":"J1","month":"2025-02","metric":"Unique_Item_Requests","requests":4},
    {"title":"J2","month":"2025-02","metric":"Total_Item_Requests","requests":5}
  ],
  "packages": [
    {"id":"A","cost":60,"titles":["J1"]},
    {"id":"B","cost":90,"titles":["J1","J2"]}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例输入选 B，覆盖 20 次，成本 90.00 元，单次 4.50 元，J1 重复覆盖，退出 0。
内置演示预算不足，后两条命令分别退出 0、2。
`--demo` 与 `--input PATH` 必选其一。可选 `--format json|md` 默认 md。
有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无预警仍为 0。
参数、文件或输入错误写标准错误并退出 1。`-h` 或 `--help` 显示帮助。

## 输入契约

所有字段必填，拒绝多余字段、重复键和空白标识符。标识符为 1–64 个 Unicode 字母数字或 ASCII 点、横线、下划线，区分大小写，精确匹配。
数值用十进制 JSON 数字或字符串（可带负号，不含空格、指数或加号，整数部分必有，若有小数点则其后须有数字，最长 64 字符），
范围 [0, 10^18)，负零归零，拒绝布尔值和非有限数。元金额精确到分，次数和包数为整数，允许多余尾零。

|根字段|内容|
|---|---|
|start, end|起止月份 YYYY-MM，年份 0001–9999，月份 01–12，起始不得晚于结束|
|metric|Total_Item_Requests 或 Unique_Item_Requests|
|budget, max_packages|预算元、包数上限 0–16|
|mandatory|0–5000 个互异必保刊标识符|
|reports|1–100000 个对象，title 刊标识符、month 月份、metric 请求类型、requests 次数。前三者组合唯一，须至少一条符合分析口径|
|packages|1–16 个对象，id 唯一包标识符、cost 同期整包元成本、titles 为 1–5000 个包内互异刊标识符|

## 输出契约与边界

JSON 根对象中所有数值为普通十进制字符串，金额及单价固定两位，整数无小数位。标识符列表升序。

- policy、disclaimer 为拟议标记和复核声明。start、end、metric、budget、max_packages、mandatory 回显分析条件。
- reports 保留全部输入行并按 title、month、metric 排序，增加布尔 eligible。
- packages 按 id 排序，保留 id、cost、titles，增加 requests 和 cost_per_request（元/次）。
- overlap 为重复刊标识符到候选包 id 数组的对象。missing 为候选包中完全无合格记录的刊标识符数组。
- selection 为 null 或对象，含 ids（入选包数组）、titles（覆盖刊并集）、cost（总元）、requests（并集请求量）、cost_per_request。
- alerts 为对象数组，每项含 level、code、message（中文说明）。Markdown 展示对应的条件、组合、风险、包、缺数、重叠与记录。

|条件|处理|
|---|---|
|月份早于起始、晚于结束或类型不同|eligible 为 false；两端含当月，同类型才计入|
|每刊合格月记录|逐月求和。包内按刊汇总，组合跨包每刊只计一次|
|同刊出现在至少两个包|WARNING / OVERLAP，仍允许同时选择|
|候选刊无合格记录|WARNING / NO_DATA，暂按零计，仍可保刊|
|请求为零 / 正数|单价 null / 成本除以请求量，Decimal ROUND_HALF_UP 到分；零请求候选包报 WARNING / ZERO_USAGE|
|成本或包数大于上限，或漏必保刊|排除该组合；小于或等于上限且保刊完整即可行，允许空集|
|无可行组合|CRITICAL / INFEASIBLE，selection 为 null|
|多个可行组合|穷举，依次取请求量最高、成本最低、包数最少、升序包 id 列表字典序最小|

仅接收预整理的机构级月汇总，不解析原始报表文件。须先统一刊标识符、统计范围、币种和覆盖期。
不补齐缺月，不核验平台间请求重复或刊权有效性，不推断独立读者数。单次下载以指定请求指标近似。

## 资源索引

- `engine.py` 离线 Python 3.10+ 标准库引擎。
- `test_engine.py` 单元测试和命令行回归测试。
