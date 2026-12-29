---
name: csv-excel-dirty-data-audit
display_name: "业务报表与采集数据脏数据体检器（日期混用/科学计数截断/隐形字符/合计行不平核验）"
version: "1.0.0"
description: "Audit JSON and CSV tables for spreadsheet corruption, duplicate records and exact subtotal or grand total discrepancies."
description_zh: "对业务报表和采集表逐行定位编号、编码、日期及文本污染，用十进制明细和核对小计和总计。"
---
# 业务报表与采集数据脏数据体检器（日期混用/科学计数截断/隐形字符/合计行不平核验）

用于导入前巡检、报表交接与汇总复核。仅作数据清洗辅助工具，不构成最终审计结论。全部默认规则、可配位宽、零容差和评分口径均为 **拟议 / PENDING_POLICY_PARAM**。仅用 Python 3.10+ 标准库，离线只读。

## 运行

在仓库根目录运行。将下方示例保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json，md 为中文 Markdown。`-h` 或 `--help` 显示帮助并退出 0。有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 才退出 2，纯 WARNING 仍为 0。参数、文件或输入错误向标准错误输出提示并退出 1。前两条演示命令分别返回 2、0。演示共 4 行，2 行有告警，评分 50.00。第 3 行小计相符，第 4 行总计报送 0.31，明细和为 0.30，触发 TOTAL_MISMATCH。

```json
{
  "columns": ["类别", "编号", "编码", "日期", "金额"],
  "kind_column": "类别",
  "id_column": "编号",
  "widths": {"编码": 4},
  "date_columns": ["日期"],
  "numeric_columns": ["金额"],
  "rows": [
    ["detail", "A01", "0012", "2024-01-01", "0.10"],
    ["detail", "A02", "13", "2024/01/02", "0.20"],
    ["grand_total", "", "", "", "0.30"]
  ]
}
```

示例退出 0。第 2 行第 3、4 列分别报 SHORT_CODE、MIXED_DATE。第 3 行第 5 列核验 OK，评分 66.67。

## 输入约定

根节点为对象，拒绝重复键、多余字段。以下前三种来源严格三选一。

|字段|类型与用途|
|---|---|
|rows|非空数组。等宽数组行须配 columns。也可用对象行，所有行键集一致，按首行键顺序取列，禁传 columns|
|csv_text|内嵌 UTF-8 解码后的 CSV 字符串，例如 `"编码,值\n001,2"`|
|csv_path|相对于 JSON 文件的同目录 UTF-8 CSV 文件名。扩展名 .csv 的 ASCII 字母不区分大小写，接受 .CSV 和 .CsV。首字符为单词字符或连字符，后续还允许空格和点。仅用可信本地文件|
|columns|非空列名数组，仅数组行使用|
|id_column|可选，唯一明细编号列名，明细值不能为空|
|widths|可选，列名到 1 至 256 整数位宽的对象，可与编号列重合|
|date_columns|可选，日期列名数组|
|numeric_columns|可选，非负数值列名数组，每列独立求和|
|kind_column|可选，行类型列名，启用时至少配置一个数值列。未指定时全部为明细|

列名必须存在、可打印、非空、无首尾空白或指定隐形字符，各列表内唯一。除位宽可用于编号外，各角色互斥。未配置的角色不推断。单元格限字符串、有限 JSON 数字或 null，拒绝布尔、嵌套结构。建议编号及精确小数用字符串保留原貌。CSV 采用标准库严格模式、逗号分隔、双引号引用，首行为表头，不传 columns。数据须有 1 至 100000 行，不计表头，不跳过空行。JSON 文件开头的 UTF-8 BOM 作为文件签名移除。

## 边界与处置

原文用于检查 BOM、零宽字符和乱码。移除 BOM 和指定零宽字符后检查尾空白，再去掉两端空白作比较。null 视为空串。仅核对行类型列的完整值，区分大小写。

带小数点或指数的 JSON 数字保留原始写法参与文本检查和数值校验，零值同样适用。JSON 整数按 Python 整数解析（`-0` 转为 `0`）。若整数超过解释器启用的十进制位数限制，退出 1 并提示 `[ERROR] 输入无效，文件或数据格式错误`。

|场景|判定及代码|
|---|---|
|原文污染|U+FEFF 报 BOM，U+200B/C/D 或 U+2060 报 ZERO_WIDTH，尾空白报 TRAILING_SPACE。空白后紧跟零宽字符时两项均报。CSV 首 BOM 记在表头|
|乱码线索|含 �、锟斤拷、ï»¿、â€™ 或 Ã© 报 MOJIBAKE|
|明细编号或固定位宽列|完整十进制科学计数写法（含 `0e17`、`0.0e+5`、`-0e5`）报 SCIENTIFIC_ID，跳过本格长度检查。其余按字符数小于、等于、大于位宽分别报 SHORT_CODE、通过、LONG_CODE。`0.00` 和 `1.00` 均为 4 个字符|
|明细日期|支持 YYYY-MM-DD、YYYY/MM/DD、YYYY.MM.DD、YYYYMMDD。无效日历日或其他写法报 INVALID_DATE。与本列首个有效格式不同的行报 MIXED_DATE|
|重复明细|清理后全行文本相同报 DUPLICATE_ROW，编号文本相同报 DUPLICATE_ID。只标后续行，不自动去重，所有明细均参与求和|
|数值缺失|空、N/A、null、无、--（忽略大小写）报 PLACEHOLDER。其他不支持的文本报 INVALID_NUMBER|
|汇总|报送值小于或大于精确明细和均报 TOTAL_MISMATCH，相等为 OK。任一侧缺值报 UNVERIFIABLE，不补零|
|等级|DUPLICATE_ID、TOTAL_MISMATCH 为 CRITICAL，其余告警为 WARNING|

数值列接受带可选正负号的十进制数，普通写法整数部分 1 至 36 位，可带 1 至 18 位小数。支持 E/e 指数，要求 Decimal 的 `adjusted() < 36` 且 `as_tuple().exponent >= -18`。后者等于 E/e 后的指数减去尾数的小数位数，零值也按此指数检查两端边界。`0e-18` 和 `0e35` 通过，`0e-19` 和 `0e100` 无效。负值、超范围数值、非有限数均使输入无效。校验通过后，汇总结果中的零值统一输出为字符串 `"0"`。明细和不舍入。

detail 表示明细。subtotal 核对上个小计后至当前的明细并重置本组，空组无效。grand_total 核对全部明细，必须在末行且前有明细。汇总行可省略，禁止其他类型。汇总行不检查编号、位宽、日期和重复，不累加进明细。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，技能标题、拟议标记和辅助工具声明|
|row_count、affected_rows|整数，数据行数（含汇总）、至少有一条告警的数据行数|
|cleanability_score|两位小数字符串，100 × 无告警数据行数 ÷ 数据行数，Decimal ROUND_HALF_UP。表头告警不扣分|
|alerts|告警对象数组，每项含 row、column、level、code、message、first_row|
|totals|逐汇总行逐数值列的核验对象数组，每项含 row、column、kind、reported、expected、status|

row 和 column 为从 1 开始的逻辑数据行号与列号，表头行号为 0，整行告警列号为 null。first_row 为重复记录首次行号，其他为 null。level、code 和中文 message 均为字符串。kind 为 subtotal 或 grand_total。reported 和 expected 分别为报送值与明细和的定点字符串，不可用为 null。status 为 OK、TOTAL_MISMATCH 或 UNVERIFIABLE。无结果的数组为空。

评分仅表示未触发规则的行占比。无法还原已截断的编号或证明原值，乱码标记可能误报。不读取工作簿公式、格式或序列日期，不推断日期排序或嵌套小计。请先导出 UTF-8 CSV 或 JSON，并向原始采集记录核实异常。
