# 文字文档查询与格式

> WPS 文字文档中与段落、字符区间相关的文本格式与内容操作。

| 命令 | 功能 |
|------|------|
| `wps.texts.query` | 查询文本：文档统计/标题大纲/全文/段落详情/区间详情/搜索 |
| `wps.texts.update` | 更新文本（改写/替换/字体/格式/效果/内置属性） |

### wps.texts.query

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `style` | string | 否 | 按段落样式全名筛选，如 标题 3。可与 outline_level 同用。 |
| `outline_level` | number | 否 | 标题级别 1–9，正文级为 10。筛选自带段号、级别和样式名。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `include` | array | 否 | 全文统一排版只取 [paragraph_count]。按原文定位只读文字。 文档：paragraph_count 段数、page_count 页数、word_count 字数、properties 作者等属性、info 文件概况、content 全文、headings 标题文字和级别、outline 各段结构。 段号：content 正文、font 字体字号、format 行距对齐等段落格式、style 样式、page_number 所在页、range 字符区间。 字符区间：content、font、underline_color 下划线颜色、emphasis_mark 着重号。 搜索：位置自动返回。可选属性同段号，font 指命中文字字体。 |
| `find_text` | string | 否 | 搜索词或词数组，按输入顺序分组去重，命中带 find_text。删除空格直接用 wps.texts.update，不用纯空白搜索。 |
| `paragraph_index` | number | 否 | 段号从 1 开始。传单个数字时返回全文段数 paragraph_count；传数组时（最多 200 段）按输入顺序返回 items，total 为请求的段号数量。 |
| `begin` | number | 否 | 区间起点（0-based；与 find_text/paragraph_index 互斥） |
| `end` | number | 否 | 区间终点（0-based，不含该字符） |
| `offset` | number | 否 | 从 0 开始跳过的条数。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `limit` | number | 否 | 每页默认 50 条，按样式、大纲级别或多关键词筛选时最多 200 条。 |

**调用示例**

```bash
#按章节名称确定短文中的正文范围（按段落符分段，空段也计数）
kdocs-cli wps.texts.query '{"file_id":"<FILE_ID>","include":["content"]}'
#列出有大纲级别的标题和段号
kdocs-cli wps.texts.query '{"file_id":"<FILE_ID>","include":["headings"]}'
#只核对匹配文字的字体，无需读取所在段落
kdocs-cli wps.texts.query '{"file_id":"<FILE_ID>","find_text":["已完成","待确认"],"include":["font"]}'
#按样式找段号并查对齐方式
kdocs-cli wps.texts.query '{"file_id":"<FILE_ID>","style":"标题 3","include":["format"]}'
#只改字号后，沿用写入段号核对字号
kdocs-cli wps.texts.query '{"file_id":"<FILE_ID>","paragraph_index":[2,3,4],"include":["font"]}'
```

**出参示例**

```json
# 文档级统计
{"paragraph_count":12,"page_count":3,"word_count":{"word_count_info":{"characters":2450,"words":400,"paragraphs":12}},"info":{"characters":2450,"paragraphs":12,"pages":3},"properties":{"builtin_properties":{"title":"项目报告"}}}

# 搜索命中位置与字形
{"paragraph_count":40,"count":1,"has_more":false,"total":1,"items":[{"begin":916,"end":919,"paragraph_index":34,"font":{"font_style_info":{"font_name":"宋体","font_size":10.5,"color_name":"green","bold":false}}}]}

# 全文标题大纲
{"paragraph_count":2,"page_count":1,"word_count":{"word_count_info":{"paragraphs":2}},"properties":{"builtin_properties":{"title":"项目报告"}},"outline":[{"paragraph_index":1,"style_name":"标题 1","outline_level":1},{"paragraph_index":2,"style_name":"正文","outline_level":10}]}

# 全文正文
{"paragraph_count":2,"page_count":1,"word_count":{"word_count_info":{"paragraphs":2}},"info":{"paragraphs":2,"pages":1},"properties":{"builtin_properties":{"title":"项目报告"}},"content":"项目报告\r进度说明"}

# 单段正文
{"paragraph_count":12,"content":"项目报告"}

# 多段正文、样式与格式（仅展示首项）
{"has_more":false,"total":3,"items":[{"paragraph_index":3,"content":"第三段正文","format":{"format_info":{"alignment":"left","line_spacing":1.5,"line_spacing_rule":"multiple"}},"style":{"style_info":{"style_name":"正文","type":"paragraph","type_value":1,"built_in":true,"outline_level":10}}}]}

# 单区间正文与字形
{"paragraph_count":12,"content":"项目报告","font":{"font_style_info":{"bold":true}},"underline_color":{"font_style_info":{"underline_color":"#FF0000"}},"emphasis_mark":{"font_style_info":{"emphasis_mark":"dot"}}}

# 多区间正文与字形（仅展示首项）
{"has_more":false,"total":2,"items":[{"begin":0,"end":4,"content":"项目报告","font":{"font_style_info":{"bold":true}},"underline_color":{"font_style_info":{"underline_color":"#FF0000"}},"emphasis_mark":{"font_style_info":{"emphasis_mark":"dot"}}}]}
```

> 省略 include 时，文档返回统计，段号返回正文，区间返回正文和字符格式，搜索返回命中位置。

> 字色看 color_index 和 color_name。区间无法确认精确 RGB。段落和区间均不返回高亮或段落底纹。

> 批量段号看 items。搜索看 items 区间和 paragraphs 段落属性。format_info 缺少 alignment 表示默认左对齐。

> 读取行距时同时看 format_info.line_spacing 和 line_spacing_rule。multiple 表示倍数，exact 表示固定磅值。

> 区间着重号看 emphasis_mark.font_style_info.emphasis_mark（dot/comma/hollow_circle/under_dot）。

> 字体看 font.font_style_info。font_name 缺失或值为 9999999 时，查该段 content 和 range，按中英文等不同文本用 begin/end 数组一次核对各区间字体。


### wps.texts.update

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点（0-based；可数组=批量区间；与 target_text 互斥） |
| `clear_format` | boolean | 否 | true 时清除定位目标的所有直接格式（字符级如加粗/字色/字号/高亮 + 段落级如对齐/缩进/行距），文字内容与样式归属不变；清除后字号恢复默认值，可能与相邻段落不同 |
| `content` | string | 否 | 替换定位目标的文本（\n 分段）。批量区间不可重叠。省略定位将替换全文，限 1 至 10000 个 UTF-16 单元。 |
| `copy_format_from` | number | 否 | 格式刷源段落（1-based）；把该段格式应用到定位段落 |
| `effects` | object | 否 | 字符效果组（须区间定位）：{case?, spacing?, strike_through?, double_strike?, shadow?, hidden?, emboss?, engrave?, all_caps?, small_caps?, emphasis_mark?（none/dot/comma/hollow_circle/under_dot）, enclosed?:{char,circle_type}, two_lines?, char_border?:{color,line_style,line_width}}。enclosed.char 为待加圈字符的 Unicode 码点数字（如 注=27880、意=24847、①=9312），传字符串报 400100；circle_type 取 1=圆形、2=方形、3=菱形，未传或≤0 按 1 处理。two_lines 启用双行合一，须与 begin/end 区间定位同传；传待排成两行的文本字符串（如 产品需求），按前后半拆为上行与下行（上行：产品；下行：需求）；传 true 等真值时按所选区间文字前后半拆分上下行。 |
| `end` | number | 否 | 区间终点（0-based，不含该字符；可数组） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font` | object | 否 | 字体组：{name?, size?, bold?, italic?, underline?, color?:#RRGGBB, color_index?:WdColorIndex 数字（0=清除/自动色，1-16=预设色；仅区间定位）, highlight?:预设颜色名或0-16（0=清除/自动，none 同义）, theme_color_index?:主题色槽位（仅段落定位）：accent1..accent6（强调色1-6）/dark1..light2（主色）/hyperlink/followed_hyperlink，或数字 0-11（accentN=3+N）, underline_color?:下划线颜色 #RRGGBB（仅区间定位）, gradient?:双色渐变 {fore_color:{r,g,b}, back_color:{r,g,b}, style?, variant?}（仅区间定位；部分场景可能报 500002）}；size 接受磅数或中文号名（小四/三号…）；underline 收 true/false（单线开关）或 WdUnderline 数字枚举（0=无、1=单线、2=仅词下划线、3=双线、4=点线、6=粗单线、7=虚线、9=点划、11=波浪线等）；name 为中英文字体统一入口，中英文需不同字体时分设做不到、按主字体写入并如实说明 |
| `format` | object | 否 | 段落格式组：{alignment?(left/center/right/justify/distribute), line_spacing? 用数字表示倍数、"22pt" 表示固定磅值，或 {rule,value?}, indent?:{type,value,unit}, space_before?/space_after? 用数字表示磅或 {value,unit:line|pt}, shading?:#RRGGBB, border?:{style?（none/single/dot/dash/dash_dot/double/triple/wavy 等）,color?,width?（数字磅值，如 1 表示 1 磅）}, tab_stops?:{position,alignment?,leader?}} |
| `heading_level` | number | 否 | 设为标题段落（1-9，配合 paragraph_index） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `items` | array | 否 | 不同段落分组排版，各组填 paragraph_index（单个或数组）及 font、format 中至少一项。段号不重复，共至多 200 段。仅搭配文档标识。 |
| `paragraph_replacements` | array | 否 | 批量整段精确替换，1–100 条 [{src: 完整原段落, dst: 替换后完整段落}]，保留段落格式。独立使用，仅可搭配文档标识和两个 skip 开关。 |
| `skip_heading` | boolean | 否 | 仅用于 paragraph_replacements，默认 true 跳过标题段。 |
| `skip_on_multi_match` | boolean | 否 | 仅用于 paragraph_replacements，原文命中多段时默认 true 跳过该项，false 替换全部命中段落。 |
| `paragraph_index` | number | 否 | 段号从 1 开始，多段传数组。 |
| `properties` | object | 否 | 设置文档内置属性：{title?,author?,subject?,keywords?}；单独使用，不与 content/font/format/effects 同传 |
| `replace_with` | string | 否 | 替换文本；与 target_text 配合查找替换（全部命中；排他执行，先替换后格式） |
| `target_text` | string | 否 | 文本定位（多处命中全部生效，与 begin/end 互斥） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#多段统一字号
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","paragraph_index":[2,3,4],"font":{"size":12}}'
#已知段号和目标格式，直接分组排版标题和正文
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","items":[{"paragraph_index":1,"font":{"size":18,"bold":true}},{"paragraph_index":[2,3,4],"font":{"size":12},"format":{"line_spacing":1.5}}]}'
#将所有“第三章 测试结论”改成宋体小四
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","target_text":"第三章 测试结论","font":{"name":"宋体","size":"小四"}}'
#批量替换完整段落（原文整段全等匹配）
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","paragraph_replacements":[{"src":"进入 21 世纪后，技术快速发展。","dst":"进入21世纪后，技术快速发展。"},{"src":"调查覆盖 12 个地区。","dst":"调查覆盖12个地区。"}]}'
#首行缩进 2 字符 + 1.5 倍行距
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","paragraph_index":3,"format":{"indent":{"type":"first_line","unit":"ch","value":2},"line_spacing":1.5}}'
#删除全部半角空格（全角传「　」），按需用 word_count 核对含空格与不含空格的字符数
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","target_text":" ","replace_with":""}'
#一次设置两段的固定行距、段前和段后间距
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","paragraph_index":[1,2],"format":{"line_spacing":"22pt","space_before":24,"space_after":"0.5行"}}'
#设置文档内置属性（标题与作者）
kdocs-cli wps.texts.update '{"file_id":"<FILE_ID>","properties":{"title":"产品需求文档 v1.0","author":"产品部"}}'
```

**出参示例**

```json
# 单段写入字体（回执回带 applied 与业务数据）
{"applied":{"locator":{"paragraph_index":1}},"font_style":{"bold":true}}
# 数组批量写入（items 逐项回执，只重试 failed 项）
{"applied":{"affected":2,"locator":{"paragraph_index":[1,2]}},"failed":0,"items":[{"code":0,"data":{"font_style":{"font_size":12},"paragraph_index":1}},{"code":0,"data":{"font_style":{"font_size":12},"paragraph_index":2}}],"succeeded":2}
```

> 只改字色用 font.color。

> 用 paragraph_replacements 时，每段提交一对完整的 src/dst，同段修改合并提交。缺少原段落时再批量读取。段内混合字符格式需另行核验。

> 删除指定区间用 begin、end 和 content=""。整段替换后按 applied.skipped_items（从 1 开始）核对跳过项，并回读确认。

> 已知原文且要修改全部匹配处时，直接用 target_text，无需先查询。只改一处时用 begin/end。

> 定位参数可传数组（begin/end、paragraph_index），单次上限 200 项（够用即一次写完，超上限才分批）；数组输出 {items,succeeded,failed} 逐项信封，只重试失败项。

> replace_with 排他执行，与格式字段同传时仅执行替换。

> 整篇替换（content 不带定位）在文档含图片/表格/控件时报 400105，请改用分段定位。

> 只改文字内容（如改标点、纠错、半角转全角）且要保留原字体/字号/对齐/样式时，用 target_text + replace_with 查找替换，不要用 content 整段覆盖——content 写入会重置该段格式，导致原样式丢失后需额外步骤恢复。

> font.highlight：批量写后以 failed=0、items[].code=0、applied.affected 及逐项 items[].data.font_style.highlight_color 验收。

> 段落底色用 format.shading（非 font.highlight），写后以 applied.affected 验收；texts.query format_info 不返回 shading。

> 需要复核排版时，沿用写入段号或区间，只查改过的属性。出现 recheck 时按 item_index（从 1 开始）核对，仅补写未生效或未执行的项。

> format.line_spacing：批量写入须核对 failed=0、succeeded、applied.affected 并独立回读行距。items[].data.paragraph_style.line_spacing 的 spacing_rule/spacing_value 可能与写入请求不一致，不得仅凭此项判失败，也不能以导出文件校验行距。

> 双色渐变用 font.gradient（仅区间定位，部分场景可能报 500002）；下划线颜色用 font.underline_color（仅区间定位）。

> effects.enclosed（带圈字符）与 effects.two_lines（双行合一）写入后，font_style_info 不回显这两个字段，原文字也可能无法再次匹配。以写入回执为准。每次写入都会使后续坐标偏移，后续位置须重新定位。

> 错误码：400102=文本未找到；400103=参数冲突/缺失；400105=含复杂元素不支持整篇替换。

> 内置文档属性使用 properties 字段组，回读字段为 properties.builtin_properties。该字段组单独使用，不与 content/font/format/effects 同传。

> 段落/字符格式优先用 font/format/effects 字段组，可一次写入多种格式；字段组组合生效。


> 子册指引：文字文档插入见 [wps.texts.insert.md](wps.texts.insert.md)（`wps.texts.insert`）；文字文档删除见 [wps.texts.delete.md](wps.texts.delete.md)（`wps.texts.delete`）。
- texts.update 字段组：font、format（alignment/line_spacing/indent/shading/border/tab_stops）、effects（须区间定位）、clear_format、copy_format_from。
- 上标/下标：texts.update 的 effects 字段组支持 superscript/subscript（布尔，需 begin/end 区间定位，如 {"begin":1178,"end":1180,"effects":{"superscript":true}}）；读用 texts.query 区间回读 font.font_style_info.superscript/subscript。
- replace_with 与 target_text 组合为查找替换（排他执行，先替换后格式）；content 不带定位为整篇替换（含图片/表格/控件报 400105）。
- 单位与换算：长度与字符间距默认磅（pt），接受 "2.5cm"/"16pt" 后缀；字号接受中文号名（小四=12 磅、三号=16 磅）；「放大/缩小 N 号」按磅值 ±N 处理（如 22pt 放大2号=24pt），不按中文号名跳级（避免层级失衡）；原字号未知时用 wps.texts.query 传 paragraph_index 数组和 include=["font"] 批量读取；行距倍数接受 "1.5倍"。
- 字符间距与缩进：字符间距 effects.spacing 正值加宽负值紧缩（传数字 2 = 2 磅，绝对赋值不做相对增量），读回 font.font_style_info.spacing（以区间读法为准）；缩进格式见「悬挂缩进口径」与枚举口径。
- 格式参数可选值：format.alignment=left/center/right/justify/distribute；行距 format.line_spacing.rule=single/one_half/double/at_least/exact/multiple；缩进 format.indent.type=left/right/first_line、unit=pt/ch；主题色 theme_color_index=accent1..accent6/dark1..light2/hyperlink；边框线型 style=single/dot/dash/dash_dot/double/wavy 等、线宽 width=1 表示 1 磅；着重号 effects.emphasis_mark=none/dot/comma/hollow_circle/under_dot。
- 颜色口径：写入 #RRGGBB（仅 0–16777215）；清除字色/恢复自动色用 font.color_index=0（WdColorIndex 数字，区间定位）；回读 color_index 为原始值、另附 color_name 语义名，区间不回精确 RGB，精确 RGB 以写入请求为准；标准色以 WdColorIndex 为准：绿=wdGreen(#008000/回读 11)、蓝=wdBlue(#0000FF/回读 2)、红=wdRed(#FF0000/回读 6)、黄=wdYellow(#FFFF00/回读 7)；橙色按 #RRGGBB 写入，回读的 color_index 可能近似为 7（黄色），不能据此判断精确 RGB。

文字格式设置与核对

| 任务语义 | wps.texts.update 参数 | 核对方法（默认用 wps.texts.query 查区间） |
|---------|------------------------------|------------------------------|
| 设字色 | `font.color` | `color_name`（color_index 原值保真） |
| 去字色/恢复自动色 | `wps.texts.update` 的 `font.color_index=0` | `color_name:"auto"` |
| 设高亮色 | `font.highlight` | 查看写入结果中的 `font_style.highlight_color` |
| 去高亮 | `font.highlight:0` | 高亮独立回读缺字段，以写侧回执验收 |
| 设下划线 | `font.underline` | `font_style_info.underline` |
| 设下划线颜色 | `font.underline_color`（仅区间定位） | 回读缺少 `underline_color` 时核对写入回执，无法据此确认实际颜色 |
| 上标/下标 | `effects.superscript` / `effects.subscript`（布尔，需 begin/end） | `font_style_info.superscript/subscript` |
| 着重号 | `effects.emphasis_mark` | `emphasis_mark.font_style_info.emphasis_mark`（语义名） |
| 字符间距 | `effects.spacing` | `font_style_info.spacing`（区间读法为准） |
| 加粗/斜体 | `font.bold` / `font.italic`（布尔） | `font_style_info.bold/italic` |
| 字号 | `font.size` | `font_style_info.font_size` |
| 清除全部直接格式 | `clear_format:true` | 各字段回归默认/缺失 |
| 段落对齐 | `format.alignment` | `format_info.alignment`（语义名，字段缺失=默认左对齐） |
| 悬挂缩进（负首行缩进） | `format.indent={type:first_line, value:负数, unit:ch}` | `format_info.first_line_indent`（负）/`left_indent`（正） |
| 字符边框 | `effects.char_border` | `font_style_info` 对应字段 |
| 段落边框 | `format.border` | texts.query 的 format_info 不返回边框字段，写后以 applied.affected 确认 |
| 段落底色 | `format.shading` | texts.query 的 format_info 不返回 shading 字段（与 font.highlight 不同字段），写后以 applied.affected 确认 |

- 悬挂缩进口径：indent type 仅 left/right/first_line（无 hanging），悬挂缩进用「负的首行缩进」表达。`format.indent={type:first_line, value:-2, unit:ch}` 即 2 字符悬挂缩进；10.5 磅字号下 2 字符≈21 磅，回读为 `first_line_indent:-21 / left_indent:21`。写侧收语义名 first_line/ch，读侧 `format_info` 不返回 type/unit、只回合并后的缩进数值，验收以写侧回执加回读数值为准。
