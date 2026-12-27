# 表格操作

> 表格域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.tables.query` | 查询表格数量、批量尺寸与区间、整表、整行整列或离散单元格 |
| `wps.tables.insert` | 插入表格（新建/完整表格/区间文本转表格/插行/插列） |
| `wps.tables.update` | 更新表格（合并拆分/行列尺寸/对齐/边框/底纹/字体/内容/排序/整行整列） |
| `wps.tables.delete` | 删除表格（指定/数组/行/列/单元格/全部，all:true 才删全部） |

### wps.tables.query

只传文件定位返回表格总数 count。只加 table_index 返回行列数 rows、cols。
表号、行号、列号从 1 开始，三者中最多一个用数组。整行或整列读 cells，同时指定行列读单格 text。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `col` | number | 否 | 列号或列号数组。省略 row 读取整列。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `include` | array | 否 | dimensions 行列数、first_row 首行、range 字符区间。查前 N 张表省略表号，设 limit=N。content 读取单张表的各行（content[].cells），须传一个表号。与 row、col、range 参数及 items 互斥。 |
| `items` | array | 否 | 离散单元格数组，每项必填正整数 table_index、row、col。顶层可另传文件定位和分页参数 |
| `limit` | number | 否 | 整表按行、全部表按表分页，默认 50、最多 200。多属性查全部表时单页可能少于 limit，按 next_offset 续查。数组定位也可分页。 |
| `offset` | number | 否 | 按输入顺序跳过的条数，从 0 开始。succeeded、failed 只统计本页。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `range` | boolean | 否 | 只查表格在正文中的字符区间时传 true，配合 table_index，读取 begin、end |
| `row` | number | 否 | 行号或行号数组。省略 col 读取整行。 |
| `table_index` | number | 否 | 表号或表号数组。查行、列或单格时必填。 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#列出所有表格的尺寸和首行
kdocs-cli wps.tables.query '{"file_id":"<FILE_ID>","include":["dimensions","first_row"]}'
#读取第 1 表的行列数与各行内容
kdocs-cli wps.tables.query '{"file_id":"<FILE_ID>","table_index":1,"include":["dimensions","content"]}'
#跨表读取两个指定单元格
kdocs-cli wps.tables.query '{"file_id":"<FILE_ID>","items":[{"table_index":1,"row":1,"col":2},{"table_index":2,"row":3,"col":1}]}'
```

**出参示例**

```json
{
  "items": [
    {"table_index":1,"row":1,"col":2,"code":0,"data":{"row":1,"col":2,"text":"日期","begin":183,"end":186}},
    {"table_index":2,"row":3,"col":1,"code":400103,"message":"单元格定位无效"}
  ],
  "succeeded": 1,
  "failed": 1
}
```

> include 的结果按字段名读取，如 dimensions.rows 和 first_row.cells。批量结果从 items[].data 读取。

> 按 row、col 还原合并单元格的位置。数组不能为空，超限时按原顺序分批。

> failed 大于 0 时按 message 核对坐标，只重试 code 非零的项。


### wps.tables.insert

在在线文字文档中插入表格。传 full_data 一次插入完整表格（可指定表题/表头/数据行/边框）；传 begin+end 将字符区间文本转换为表格（须传 cols）；传 col+position 在表格中插入列；传 row+position 插入行；默认按 rows+cols 在文档末尾新建空表格。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点（0-based，与 wps.texts.query 的 find_text 返回 items[].begin/end 一致）；与 end 同时传入时将区间文本转换为表格 |
| `col` | number | 否 | 列号（插列定位，从 1 开始） |
| `cols` | number | 否 | 表格列数（>=1）；新建/完整表格与区间转表格时必填 |
| `end` | number | 否 | 区间终点（0-based）；与 begin 同时传入时将区间文本转换为表格 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `full_data` | object | 否 | 完整表格数据：{caption?, headers?:[...], rows?:[{cells:[...]}], enable_borders?}；传入时一次插入完整表格 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `position` | string | 否 | 插入位置：before/after（插行/插列时必填） |
| `row` | number | 否 | 行号（插行定位，从 1 开始） |
| `rows` | number | 否 | 表格行数（>=1）；新建/完整表格时必填 |
| `table_index` | number | 否 | 表格索引，从 1 开始（插行/插列定位目标表格） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档末尾新建空表格
kdocs-cli wps.tables.insert '{"cols":4,"file_id":"<FILE_ID>","rows":3}'
#一次插入完整表格
kdocs-cli wps.tables.insert '{"cols":3,"file_id":"<FILE_ID>","full_data":{"headers":["名称","数量","备注"],"rows":[{"cells":["打印纸","1","-"]}]},"rows":2}'
#在第 1 列后插入列
kdocs-cli wps.tables.insert '{"col":1,"file_id":"<FILE_ID>","position":"after","table_index":1}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "cols": 4,
  "rows": 3,
  "table_index": 2
}
```

> cell_font 每次只传一个字体属性。多项属性分开设置，需要核对时最后统一查询。

> 新建与完整表格仅支持在文档末尾追加；rows/cols 必须为正整数。

> full_data 传非空对象启用；省略或为 null 时按 rows/cols 新建空白表，默认开启边框。

> 区间转表格（begin+end）须传 cols（目标列数，最小 1）；begin/end 为 0-based 字符区间，与 wps.texts.query 的 find_text 返回 items[].begin/end 同口径。

> 插行/插列定位已有表格，须传 table_index 与 position（before/after）。


### wps.tables.update

指定 table_index，只传本次要改的属性。
- 写一格用 row、col、text，追加时加 cell_content_append=true。整行写入按目标行实际单元格填写 datas。定位时查目标行，不按表头推算。合并格放不下时先确认，不覆盖。
- 设置整行或整列格式时，用 row 配 row_ 开头的属性，或用 col 配 column_ 开头的属性。只改一格时同时指定 row 和 col。
- 合并单元格指定起止行列，拆分单元格指定目标格与行列数。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alignment` | string | 否 | 单元格水平对齐（与 row、col 同时传入）：left / center / right / justify / distribute |
| `allow` | boolean | 否 | 是否允许跨页断行（缺省 true） |
| `auto_fit_behavior` | number | 否 | 表格自适应方式：0=fixed 固定列宽，1=contents 适应内容（缺省），2=window 适应窗口 |
| `border_color` | string | 否 | 表格边框颜色：预设颜色名（如 red）或 WdColorIndex 编号（1–16），0 为自动；不支持十六进制色值 |
| `border_index` | number | 否 | 单元格边框位置（WdBorderIndex）：-1=上、-2=左、-3=下、-4=右；1=左上对角线等 |
| `border_key` | string | 否 | 单元格边框属性名（PascalCase，大小写敏感）：LineStyle / LineWidth / Color / ColorIndex / Visible |
| `border_value` | string | 否 | 单元格边框属性值；Color 填十六进制色值或 WdColorIndex 索引 |
| `cell_content_append` | boolean | 否 | 单元格内容追加（与 table_index、row、col、text 同传）：传 true 时在 row+col 定位的单元格追加 text 内容 |
| `cell_margins` | boolean | 否 | 单元格边距（与 table_index 同时传入）：传 true 时配合 datas 四元组设置边距；datas 顺序=[上,下,左,右]边距（磅，取整）；不传 row/col 时设置整表默认边距，传 row+col 设置单格边距。例：{"table_index":1,"cell_margins":true,"datas":["0","0","5","5"]} |
| `cell_split_to_cols` | boolean | 否 | 单元格按列拆分（与 table_index、row、col、num_cols 同传）：传 true 时把 row+col 定位的单元格按 num_cols 拆成多列 |
| `cell_split_to_rows` | boolean | 否 | 单元格按行拆分（与 table_index、row、col、num_rows 同传）：传 true 时把 row+col 定位的单元格按 num_rows 拆成多行 |
| `col` | number | 否 | 列号（从 1 开始） |
| `color_index` | string | 否 | 单元格底纹颜色：预设颜色名（如 red）或 WdColorIndex 编号（1–16，16 为 25% 灰），0 为自动；不支持十六进制色值 |
| `column_alignment` | string | 否 | 整列水平对齐（与 table_index 和 col 同时传入，一次设置该列）：left / center / right / justify / distribute |
| `column_background` | string | 否 | 整列底纹颜色（与 table_index 和 col 同时传入，一次设置该列）：预设颜色名（如 red）或 WdColorIndex 编号（1–16，16 为 25% 灰），0 为自动；不支持十六进制色值 |
| `column_font` | object | 否 | 整列字体样式对象（与 table_index 和 col 同时传入，一次设置该列），键同 font_style；一次只传一个属性（如 font_name 或 bold 或 font_size），多属性分多次调用并逐次 query 复核 |
| `column_merge` | boolean | 否 | 整列合并（与 table_index、col 同传）：传 true 时合并该表格 col 指定的整列 |
| `column_vertical_alignment` | string | 否 | 整列垂直对齐（与 table_index 和 col 同时传入，一次设置该列）：传数字字符串："0" 顶端对齐、"1" 垂直居中、"3" 底端对齐 |
| `convert_to_text` | boolean | 否 | 为 true 时把 table_index 指定的表格转为普通文字段落，各格内容以制表符分隔；须与 table_index 同传 |
| `datas` | array | 否 | cell_margins=true 时仅设置边距，按 [上,下,左,右] 传入磅值，如 ["0","0","5","5"]。批量写入整行文本时传 row 和 datas，省略 cell_margins。 |
| `enabled` | boolean | 否 | 是否启用重复标题行 |
| `end_col` | number | 否 | 合并区域结束列；四个 start/end 坐标须同时传入 |
| `end_row` | number | 否 | 合并区域结束行；四个 start/end 坐标须同时传入 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font_style` | object | 否 | 单元格字体样式对象；与 row、col 同时传入时设置单元格字体；颜色用 color_index（WdColorIndex 数字 0=自动、1-16=预设色，如 6=红），不支持十六进制 color |
| `height` | number | 否 | 与 row 同传时设置行高（磅）。cell_margins=true 时仅表示上边距，优先使用完整的 datas 四元组。 |
| `height_rule` | string | 否 | 行高规则，选 auto（自动）、at_least（最小值）或 exact（固定值） |
| `line_style` | string | 否 | 表格边框线型：single/dot/dash/dash_dot/double/wavy 等（与 border_color、line_width 组合） |
| `line_width` | string | 否 | 表格边框线宽："0.5pt" 磅值；与 line_style 同时传入 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `num_cols` | number | 否 | 拆分列数；与 num_rows 同时传入时拆分单元格 |
| `num_rows` | number | 否 | 拆分行数；与 num_cols 同时传入时拆分单元格 |
| `order` | string | 否 | 排序方向 asc/desc（可带 col、sort_order、sort_type） |
| `row` | number | 否 | 行号（从 1 开始） |
| `row_alignment` | string | 否 | 整行水平对齐（与 table_index 和 row 同时传入，一次设置该行）：left / center / right / justify / distribute |
| `row_background` | string | 否 | 整行底纹颜色（与 table_index 和 row 同时传入，一次设置该行）：预设颜色名（如 red）或 WdColorIndex 编号（1–16，16 为 25% 灰），0 为自动；不支持十六进制色值 |
| `row_font` | object | 否 | 整行字体样式对象（与 table_index 和 row 同时传入，一次设置该行），键同 font_style；一次只传一个属性（如 font_name 或 bold 或 font_size），多属性分多次调用并逐次 query 复核 |
| `row_merge` | boolean | 否 | 整行合并（与 table_index、row 同传）：传 true 时合并该表格 row 指定的整行 |
| `row_vertical_alignment` | string | 否 | 整行垂直对齐（与 table_index 和 row 同时传入，一次设置该行）：传数字字符串："0" 顶端对齐、"1" 垂直居中、"3" 底端对齐 |
| `sort_order` | number | 否 | 排序顺序枚举；与 order 同时传入 |
| `sort_type` | number | 否 | 排序字段类型；与 order 同时传入 |
| `split_at_row` | number | 否 | 拆分表格所在行 |
| `start_col` | number | 否 | 合并区域起始列；四个 start/end 坐标须同时传入 |
| `start_row` | number | 否 | 合并区域起始行；四个 start/end 坐标须同时传入 |
| `table_alignment` | number | 否 | 表格对齐方式 |
| `table_index` | number | **是** | 目标表格在文档中的序号，从 1 开始 |
| `text` | string | 否 | 单元格文本内容；与 row、col 同时传入时设置单元格内容（覆盖写入） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `vertical_alignment` | string | 否 | 单元格垂直对齐（与 row、col 同时传入），传数字字符串："0" 顶端对齐、"1" 垂直居中、"3" 底端对齐 |
| `width` | number | 否 | 设置 col 列宽（磅），厘米乘 28.35 换算。cell_margins=true 时仅表示左边距，优先使用完整的 datas 四元组。 |

**调用示例**

```bash
#设置第 3 行第 2 格的边距，保留单元格文字
kdocs-cli wps.tables.update '{"file_id":"<FILE_ID>","table_index":1,"row":3,"col":2,"cell_margins":true,"datas":["0","0","5","5"]}'
#设置单元格内容
kdocs-cli wps.tables.update '{"col":1,"file_id":"<FILE_ID>","row":1,"table_index":1,"text":"销售收入"}'
#设置列宽
kdocs-cli wps.tables.update '{"col":1,"file_id":"<FILE_ID>","table_index":1,"width":72}'
#合并单元格
kdocs-cli wps.tables.update '{"end_col":2,"end_row":1,"file_id":"<FILE_ID>","start_col":1,"start_row":1,"table_index":1}'
#表格转文字
kdocs-cli wps.tables.update '{"convert_to_text":true,"file_id":"<FILE_ID>","table_index":2}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "col": 1,
      "row": 1,
      "table_index": 1
    }
  },
  "col": 1,
  "text": "销售收入"
}
```

> 本命令策略为 all：多条规则同时命中时全部执行；一次调用尽量只传一条规则的参数组合，避免重复调用。

> table_index、row、col 均从 1 开始；合并单元格四个 start/end 坐标、单元格边框三个 border_* 参数、单元格属性（对齐/垂直对齐/底纹/字体）须同时传 row+col 定位。

> merge/split/sort 要求文档中已有表格。操作会改变表结构，行列位置可能变化，后续操作须重新定位。

> convert_to_text=true 须与 table_index 同传；转换后该表格变为文字段落，文档表格数减一，文字段落保留在原表格位置。

> 表格含合并单元格时，排序可能失败（code=500002，sort fail, there may be merged cells）。

> 列宽/行高单位为磅；用户给出厘米时先乘 28.35 再写入。


### wps.tables.delete

只传 table_index 会删除整表。仅删一行或一列时加 row 或 col，同时指定两者只清空单元格文字。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部表格（不可逆，须用户确认；与 table_index、row、col 互斥） |
| `col` | number | 否 | 列号；与 row 同时传入时清空单元格内容，单独传入时删除该列 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `row` | number | 否 | 行号；与 col 同时传入时清空单元格内容，单独传入时删除该行 |
| `table_index` | number | 否 | 目标表格在文档中的序号，从 1 开始；不传 row/col 时删除指定表格，传数组则逐个删除 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定表格
kdocs-cli wps.tables.delete '{"file_id":"<FILE_ID>","table_index":1}'
#删除表格第 1 行
kdocs-cli wps.tables.delete '{"file_id":"<FILE_ID>","row":1,"table_index":1}'
#清空单元格内容
kdocs-cli wps.tables.delete '{"col":1,"file_id":"<FILE_ID>","row":1,"table_index":1}'
#删除全部表格（须确认）
kdocs-cli wps.tables.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "table_index": 1
    }
  },
  "table_index": 1
}
```

> 传 all:true 时删除文档全部表格，调用前必须向用户确认。

> 清空单元格内容（row+col）只删除格内文本，不删除表格结构。


- 表格结构或顺序改变后，若目标位置不确定，用 wps.tables.query 核对。
