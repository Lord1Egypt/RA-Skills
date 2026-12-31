---
name: database-bitmap-scan
display_name: "数据库位图回表页数估算"
version: "1.0.1"
description: "Estimate touched pages and bytes under independent row hits and compare random fetches with a sequential scan."
description_zh: "按每页行数分组估算位图回表的触页数、读取字节和成本，比较全表顺序扫描。"
---
# 数据库位图回表页数估算

适用于查询计划评估和读成本敏感性分析。仅作辅助估算，不代表实际执行计划或最终审计结论。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

以下为 `input.json` 的完整内容。

```json
{
  "groups": [
    {"id": "A", "page_count": 8, "rows_per_page": 1},
    {"id": "B", "page_count": 4, "rows_per_page": 2}
  ],
  "p": "0.25",
  "page_bytes": 8192,
  "sequential_cost": 1,
  "random_cost": 3
}
```

两组触页概率分别为 0.25 和 0.4375，共 12 页，预计触及 3.75 页、读取 30720 字节。
回表成本 11.25，全扫成本 12，建议 `bitmap`，无告警，退出码 0。

`--demo` 与 `--input <path.json>` 必选其一。内置演示触发 `CRITICAL / FETCH_MORE_EXPENSIVE`。
`--format` 可选 `json` 或 `md`，默认 `md`。输入或参数错误返回 1。
有效报告默认返回 0，启用 `--strict-exit` 时仅 CRITICAL 返回 2。

## 输入约束

UTF-8 JSON 对象，允许 BOM。下表字段均必填，不接受额外字段或重复键。
数值可用 JSON 数字或普通十进制字符串（字符串格式为 `-?[0-9]+(?:\.[0-9]+)?`，允许前导零）。
数值非负且小于 10 的 36 次方，小数最多 36 位（含尾零）。负零按零处理，整数字段允许全零小数部分。
数字和字符串均拒绝科学计数法。拒绝布尔值、非有限数及数值字符串中的空白。
字段名和字符串值均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的字符。

|字段|含义和边界|
|---|---|
|groups|1 至 10000 个页组，按输入顺序输出。由调用方保证各组页面互不重叠|
|groups[].id|区分大小写的唯一字符串，1 至 64 个 Unicode 字母、数字、下划线、点或短横线|
|groups[].page_count|非负整数页数|
|groups[].rows_per_page|非负整数，每页行数|
|p|每行独立命中概率，闭区间 [0,1]|
|page_bytes|每页字节数，正整数|
|sequential_cost、random_cost|同单位的每页顺序读、随机读成本，均非负|

## 计算和输出

JSON 所有数值均为无指数的十进制字符串，去除无意义的小数尾零。
输入参数规范化输出。计算从 192 位 Decimal 有效数字开始，对未命中概率的整数幂逐次平方，
用 ROUND_FLOOR 和 ROUND_CEILING 分别维护下界和上界。触页概率、页数、字节数和回表成本均传递上下界。
全扫成本在输入范围内可精确计算。若回表成本的上下界不同，真实成本严格位于两者之间。
若区间跨过全扫成本或无法确定展示舍入结果，精度加倍后重新计算。
仅当回表成本的上下界都等于全扫成本时判平。派生量展示时按 ROUND_HALF_UP 保留至多 12 位小数，
汇总和路径选择使用展示舍入前的值。即使两项成本显示相同，实际比较结果也可能为小于或大于。

|输出字段|含义|
|---|---|
|policy、disclaimer|拟议标记和辅助工具声明|
|p、page_bytes、sequential_cost、random_cost|输入参数|
|groups[]|每项含 id、page_count、rows_per_page、touch_probability、expected_pages|
|groups[].touch_probability|`1 - (1 - p) ** rows_per_page`，每页行数为 0 时恒为 0|
|groups[].expected_pages|本组页数乘触页概率|
|total_pages、expected_pages|总页数、各组预计触页数之和|
|expected_bytes|预计触页数乘每页字节数|
|random_fetch_cost、full_scan_cost|预计触页数乘随机读成本、总页数乘顺序读成本|
|recommended_path|bitmap 或 scan|
|alerts|空数组或一条含 level、code、message 中文说明的告警对象组成的数组|

告警阈值为拟议 / PENDING_POLICY_PARAM，以全扫成本为比较基准。

|回表成本与全扫成本之比对|建议路径|level / code|
|---|---|---|
|小于|bitmap|无|
|等于（含两者为零）|scan|WARNING / SCAN_TIE|
|大于|scan|CRITICAL / FETCH_MORE_EXPENSIVE|

全扫计入空页。模型未计入位图构建、缓存、预读、行相关性和并发影响，实际选择需结合实测。

## 资源索引

- `engine.py` 提供离线估算、内置演示和报告。
- `test_engine.py` 在当前进程内用内存输入验证边界、成本抵消、异常输入、文档示例和命令行退出码。
  在仓库根目录运行 `python -B -X utf8 -m unittest discover -s 552_database_bitmap_scan -p "test_*.py" -v` 可禁用字节码写入。
