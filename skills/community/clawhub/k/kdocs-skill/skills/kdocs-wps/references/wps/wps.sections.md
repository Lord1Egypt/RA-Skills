# 节操作

> 节域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.sections.query` | 查询节（页面设置/边框/背景色/节数量） |
| `wps.sections.update` | 设置节（页面设置/背景/边框/网格/装订线/行号） |
| `wps.sections.delete` | 删除节属性（分栏/页面边框复位） |

### wps.sections.query

查询或回读页面设置（尺寸、页边距、方向等）须同时传 page_setup=true 和 section_index，缺少节索引会报 500002。仅指定 section_index 时查询该节页面边框（四边线型、宽度、颜色、艺术型）。传 background=true 查询页面背景色。仅传文档标识时默认只返回节数量 count。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `background` | boolean | 否 | true 时查询页面背景色 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `page_setup` | boolean | 否 | true 时查询页面设置；须同时传 section_index，否则报 500002 |
| `section_index` | number | 否 | 节索引，从 1 开始。与 page_setup=true 同传查页面设置，单独指定节索引查页面边框。 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询页面设置（页边距、纸张尺寸和方向）
kdocs-cli wps.sections.query '{"file_id":"<FILE_ID>","page_setup":true,"section_index":1}'
#查询节边框数据
kdocs-cli wps.sections.query '{"file_id":"<FILE_ID>","section_index":1}'
#查询页面背景色
kdocs-cli wps.sections.query '{"file_id":"<FILE_ID>","background":true}'
#查询节数量（默认）
kdocs-cli wps.sections.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{"border_data":[{"art":1,"color":"#000000","line_style":"single","line_width":"1.5pt","side":-1},{"art":1,"color":-16777216,"line_style":"single","line_width":"1.5pt","side":-3},{"art":1,"color":-16777216,"line_style":"single","line_width":"1.5pt","side":-2},{"art":1,"color":-16777216,"line_style":"single","line_width":"1.5pt","side":-4}]}
```

> 节索引 section_index 为 1-based。

> page_setup 读回字段为 snake_case（page_width/top_margin 等），与写侧 PascalCase key 不同名。

> border_data[].line_style 和 line_width 分别返回线型和线宽，如 single 和 "1.5pt"。line_style 为 none 表示边框已清除。

> border_data[].color 对有效 24 位色值返回大写 #RRGGBB，不可映射值原样返回。

> 页面背景仅在 Web 版式视图可见；写侧落盘为异步（通常约 1 分钟内），写后立即查询可能读到旧值。


### wps.sections.update

设置在线文字文档节属性。传 key+value 设置单项页面设置（key 为 PascalCase）；传 page_setup_full 一次全量设置页面（仅覆盖传入字段）；传 value（#RRGGBB 颜色串）设置页面背景色；传 border_art_style/border_art_width 设置艺术型页面边框；传 border_distance_* 设置页面边框距正文距离；传 chars_line/layout_mode/lines_page 设置网格排版；传 gutter/gutter_pos 设置装订线；传 line_numbering_* 设置行号。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `border_art_style` | number | 否 | 页面边框艺术型样式（WdArtStyle）；传时设置艺术型边框 |
| `border_art_width` | number | 否 | 页面边框艺术型宽度 |
| `border_distance_bottom` | number | 否 | 页面边框距正文距离（下） |
| `border_distance_from` | number | 否 | 页面边框距离基准（from） |
| `border_distance_left` | number | 否 | 页面边框距正文距离（左） |
| `border_distance_right` | number | 否 | 页面边框距正文距离（右） |
| `border_distance_top` | number | 否 | 页面边框距正文距离（上） |
| `chars_line` | number | 否 | 每行字符数（网格排版） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `gutter` | number | 否 | 装订线宽度 |
| `gutter_pos` | number | 否 | 装订线位置 |
| `key` | string | 否 | 页面设置属性名（PascalCase）；与 value 搭配单项设置 |
| `layout_mode` | number | 否 | 网格排版模式 |
| `line_numbering_active` | boolean | 否 | 是否启用行号 |
| `line_numbering_count_by` | number | 否 | 行号间隔增量 |
| `line_numbering_restart_mode` | number | 否 | 行号重新编号方式（WdNumberingStyle） |
| `line_numbering_start` | number | 否 | 起始行号 |
| `lines_page` | number | 否 | 每页行数（网格排版） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `page_setup_full` | object | 否 | 页面设置一次全量，仅覆盖传入字段；对象字段为 snake_case（page_width/page_height/top_margin/bottom_margin/left_margin/right_margin/orientation/gutter/header_distance/footer_distance/vertical_alignment/lines_page），数值单位磅 |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 与 key 搭配时为页面设置属性值（数值）；单独传时为页面背景色 #RRGGBB 十六进制颜色字符串（如 #FFFDE7），勿传 WdColorIndex 编号 |

**调用示例**

```bash
#单项设置页面（先设方向）
kdocs-cli wps.sections.update '{"file_id":"<FILE_ID>","key":"Orientation","section_index":1,"value":1}'
#页面设置一次全量（横向 A4）
kdocs-cli wps.sections.update '{"file_id":"<FILE_ID>","page_setup_full":{"orientation":1,"page_width":842,"page_height":595},"section_index":1}'
#设置页面背景色
kdocs-cli wps.sections.update '{"file_id":"<FILE_ID>","value":"#FFFDE7"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "section_index": 1
    }
  },
  "page_setup": {
    "orientation": 1,
    "section_index": 1
  }
}
```

> 页面设置写侧 key 仅接受 PascalCase 属性；其它 key 不报错但不生效。先设 Orientation 再设宽高/边距（Orientation 会联动交换宽高与上下左右边距，0=纵向、1=横向）；每 key 单独一次调用。

> 常规四边距：TopMargin/BottomMargin=72（2.54cm），LeftMargin/RightMargin=90（3.18cm）。

> page_setup_full 仅覆盖传入字段，对象字段为 snake_case；使用 key+value 时 key 为 PascalCase，读回（wps.sections.query）字段为 snake_case，二者不同名。

> 背景色 value 用 #RRGGBB（如 #FFFDE7）；背景仅在 Web 版式视图可见；写后稍候再核对，更新可能需要约 1 分钟。

> 设置行号时不传 section_index。


### wps.sections.delete

删除在线文字文档节的版式属性。传 column_count（或 line_between/spacing）删除该节分栏；只传 section_index 时复位该节页面边框（恢复无边框态）。删除分节符当前不支持。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `column_count` | number | 否 | 分栏数；传时删除该节分栏 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `line_between` | number | 否 | 分栏间分隔线；传时删除该节分栏 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `section_index` | number | **是** | 节索引，从 1 开始 |
| `spacing` | number | 否 | 分栏间距；传时删除该节分栏 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#复位第 1 节页面边框
kdocs-cli wps.sections.delete '{"file_id":"<FILE_ID>","section_index":1}'
#删除第 1 节分栏
kdocs-cli wps.sections.delete '{"column_count":1,"file_id":"<FILE_ID>","section_index":1}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "section_index": 1
    }
  },
  "deleted_section": 1,
  "sections_count": 2
}
```

> 只传 section_index 时复位该节的页面边框。deleted_section 表示操作的节号，不会删除该节。

> 删除分栏须传 column_count（或 line_between/spacing）选择分支。

> 段落边框不能替代节页面边框操作。

> 删除分节符当前不支持。


- 节索引 section_index 从 1 开始。
- wps.sections.query 查页面设置同时传 page_setup=true 和 section_index，仅指定节索引查页面边框，传 background=true 查背景色，仅传文档标识默认查节数。
- wps.sections.update 用 key 和 value 设置单项页面属性，page_setup_full 设置多项；艺术型边框用 border_art_style 和 border_art_width。
- wps.sections.delete 仅传 section_index 复位页面边框；删除分栏另传 column_count、line_between 或 spacing。插入分节符用 wps.breaks.insert，当前不支持删除分节符。
