# 形状操作

> 形状域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.shapes.query` | 查询形状（列表/按文本/单个/计数） |
| `wps.shapes.insert` | 插入形状（线条/图片/基本形状/文本框） |
| `wps.shapes.update` | 更新形状（属性/文本/环绕/叠放/对齐分布/组合） |
| `wps.shapes.delete` | 删除形状（指定/数组/按类型/全部，all:true 才删全部） |

### wps.shapes.query

不传条件查全部形状，按文字传 keyword，按单个形状传 shape_item 或 shape_name。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `offset` | number | 否 | 从 0 开始跳过的条数。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `limit` | number | 否 | 查锚点页码时每页默认 50，最多 200。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `include` | array | 否 | 传 [page_number] 查询锚点段落页码，可指定 shape_item 单值或数组。锚点页未必是浮动形状显示页。查单个形状的锚点段号传 [anchor]。 |
| `keyword` | string | 否 | 按形状内文本查找 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `shape_item` | string | 否 | 形状标识（数字串，嵌套用 "a.b"），查页码可传数组 |
| `shape_name` | string | 否 | 形状名称；传入时返回单个形状信息 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | true 时输出额外携带形状总数 count |

**调用示例**

```bash
#查询全部形状
kdocs-cli wps.shapes.query '{"file_id":"<FILE_ID>"}'
#按文本查找形状
kdocs-cli wps.shapes.query '{"file_id":"<FILE_ID>","keyword":"项目进度"}'
#查指定形状的锚点页码
kdocs-cli wps.shapes.query '{"file_id":"<FILE_ID>","shape_item":["1","3"],"include":["page_number"]}'
```

**出参示例**

```json
{
  "count": 2,
  "items": [
    {
      "index": 0,
      "name": "Rectangle 1",
      "shape_item": "1",
      "type": 1
    },
    {
      "index": 0,
      "name": "TextBox 5",
      "shape_item": "5",
      "type": 17
    }
  ]
}
```

> shape_item 为形状标识（数字串 index，嵌套形状用 "a.b" 路径），取自本命令列表项或插入返回的 info.shape_item。

> 传 shape_item/shape_name 时返回单形状 info 对象；需要列表时不要传 shape_item/shape_name。

> 浮动图裁剪尺寸优先用列表项的 width/height。


### wps.shapes.insert

在在线文字文档中插入形状。传 begin+end 在字符区间插入线条；传 file_path 插入图片形状；传 shape_type 插入基本形状（矩形/椭圆/箭头等）；都不传时插入文本框。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 锚定区间起点（0-based 字符偏移，不传锚文档起始）；与 end 同时传入时插入线条 |
| `end` | number | 否 | 锚定区间终点（0-based 字符偏移）；与 begin 同时传入时插入线条 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `file_path` | string | 否 | 图片文件本地路径；传入时插入图片形状 |
| `height` | number | 否 | 高度 |
| `left` | number | 否 | left |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `shape_type` | number | 否 | 基本形状类型（MsoAutoShapeType 十进制值）：1=矩形、5=圆角矩形、9=椭圆、7=等腰三角形、61=直线、33=右箭头、34=左箭头、35=上箭头、36=下箭头；传入时插入基本形状 |
| `top` | number | 否 | top |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `width` | number | 否 | 宽度 |

**调用示例**

```bash
#插入文本框
kdocs-cli wps.shapes.insert '{"file_id":"<FILE_ID>","height":50,"left":72,"top":72,"width":100}'
#插入矩形
kdocs-cli wps.shapes.insert '{"file_id":"<FILE_ID>","height":50,"left":72,"shape_type":1,"top":72,"width":100}'
#区间插入线条
kdocs-cli wps.shapes.insert '{"file_id":"<FILE_ID>","begin":0,"end":10}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "info": {
    "height": 50,
    "index": 5,
    "left": 72,
    "name": "TextBox 5",
    "shape_item": "5",
    "top": 72,
    "type": 17,
    "width": 100
  }
}
```

> begin/end 为 0-based 字符偏移（锚定区间），须同时传入（如前一个 search 的 end + 后一个 search 的 begin）；仅传 begin 常报 500002。

> 仅插入线条时使用 begin 和 end。

> 插入返回 info.shape_item 即新形状标识，可直接用于 wps.shapes.update 定位，无需插入后再查列表。

> 插入时传入的 left/top 与实际位置可能有差异，须以实际坐标为准。


### wps.shapes.update

颜色用 fill_color、line_color，线宽用 line_width，文字用 font_style。几何属性用 key 和 value。 find_text+key 设置文本子区间字体；shape_paragraph_index+key 设置形状内段落字体；align_cmd/distribute_cmd 设置对齐/分布；shape_names 组合形状；ungroup=true 配合 source_index 取消组合。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `align_cmd` | number | 否 | 对齐命令：0=左对齐、1=水平居中、2=右对齐、3=顶端对齐、4=垂直居中、5=底端对齐、6=横向分布、7=纵向分布 |
| `auto_size` | number | 否 | 文本框自动调整大小设置 |
| `dash_style` | number | 否 | 虚线样式（msoLineDash 枚举数字，如 4 为长划线） |
| `distribute_cmd` | number | 否 | 分布方向：0=水平分布 / 1=纵向分布 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `fill_color` | string | 否 | 形状填充颜色，#RRGGBB 十六进制颜色字符串，例如#1F4E79 |
| `find_text` | string | 否 | 查找文本；与 replace_text 同时传入为替换形状内文本，与 key 同时传入为设置子区间字体 |
| `font_style` | object | 否 | 形状内字体样式对象 {key,value}：key 为字体属性名（Bold/Italic/Size/ColorIndex 等），value 为对应值（如 key=Bold,value=true；key=ColorIndex,value=8）；shape_item 须为含文字的形状 |
| `key` | string | 否 | 属性名（仅用于几何属性 Left/Top/Width/Height/Rotate 等；颜色、线宽、字体请用专用字段 fill_color/line_color/line_width/font_style） |
| `line_color` | string | 否 | 形状边框（线条）颜色，#RRGGBB 十六进制颜色字符串，例如#FF0000 |
| `line_width` | string | 否 | 形状边框线宽。接受磅值字符串（如"3pt"）；传入时设置形状线宽 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `margin_bottom` | number | 否 | 文本框内边距下；四个 margin_* 须同时传入 |
| `margin_left` | number | 否 | 文本框内边距左；四个 margin_* 须同时传入 |
| `margin_right` | number | 否 | 文本框内边距右；四个 margin_* 须同时传入 |
| `margin_top` | number | 否 | 文本框内边距上；四个 margin_* 须同时传入 |
| `relative_to_page` | boolean | 否 | 对齐/分布参照页面（true）还是原占空间（false） |
| `replace_text` | string | 否 | 替换文本；与 find_text 同时传入时替换形状内文本 |
| `shape_item` | string | 否 | 形状标识（数字串 index，嵌套形状用 "a.b" 路径），来自 wps.shapes.query |
| `shape_names` | array | 否 | 形状名称列表（至少 2 个，当前顶层形状名）；传入时组合形状（align_cmd/distribute_cmd 存在时用于对齐/分布） |
| `shape_paragraph_index` | number | 否 | 形状内段落序号；与 key 同时传入时设置形状内段落字体 |
| `source_index` | number | 否 | 源形状 index（虚线样式设置或文本框链接源） |
| `target_index` | number | 否 | 目标文本框 index；传入时与 source_index 组成文本框链接 |
| `text` | string | 否 | 形状文本内容；传入时设置形状文本 |
| `ungroup` | boolean | 否 | 传 true 时按 source_index（顶层组合序号，来自 wps.shapes.query 列表）取消该组合；须与 source_index 同传 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 属性值；与 key 同时传入时设置形状属性 |
| `wrap_type` | string | 否 | 环绕方式：square/tight/through/none/top_bottom/behind/front/inline，或中文别名 |
| `zorder` | string | 否 | 叠放次序：msoBringToFront / msoSendToBack / msoBringForward / msoSendBackward |
| `group_action` | boolean | 否 | true 时组合 shape_names 列表中的形状；不传时 shape_names 仅作为 align/distribute 的目标列表 |
| `subrange_font` | boolean | 否 | true 时设置形状内 find_text 命中子区间的字体（与 key/value 组合使用） |

**调用示例**

```bash
#设置形状文本
kdocs-cli wps.shapes.update '{"file_id":"<FILE_ID>","shape_item":"5","text":"项目进度"}'
#形状置顶
kdocs-cli wps.shapes.update '{"file_id":"<FILE_ID>","shape_item":"3","zorder":"msoBringToFront"}'
#设置形状填充色与边框
kdocs-cli wps.shapes.update '{"file_id":"<FILE_ID>","shape_item":"2","fill_color":"#1F4E79","line_color":"#FF0000","line_width":"3pt"}'
#设置形状内字体加粗
kdocs-cli wps.shapes.update '{"file_id":"<FILE_ID>","shape_item":"2","font_style":{"key":"Bold","value":"true"}}'
#组合并居中对齐
kdocs-cli wps.shapes.update '{"file_id":"<FILE_ID>","align_cmd":1,"relative_to_page":false,"shape_names":["Rectangle 1","Rectangle 2"]}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "shape_item": "5"
    }
  },
  "info": {
    "index": 5,
    "name": "TextBox 5",
    "shape_item": "5",
    "type": 17
  }
}
```

> shape_item 来自 wps.shapes.query（列表项或插入返回的 info.shape_item），嵌套形状用 "a.b" 路径；设置形状文本应用文本框类型（type=17）的 shape_item。

> group/align/distribute 需至少 2 个形状；shape_names 须为当前顶层形状名（来自 wps.shapes.query 列表），形状入组后其原名失效，须改用组名；嵌套组名直接组合常报 500002。

> 对设置了相对定位（relative_to）或跟随文字列的锚定形状，align 返回 code=0 时位置仍可能不变。绝对位置可通过 key=Left/Top 设置。align 和 distribute 的实际效果须按 shape_item 核对 left/top。 relative_to_page=true 时，核对两端形状是否到达页面边界、中间间距是否相等（允许 ±0.75 磅偏差）。为 false 时只在原占空间内分布，间距可能保持不变。

> margin_*（文本框内边距）四个参数须同时传入；auto_size/margin_*/text_box_link 须先插入文本框。

> 形状填充色、边框色、线宽、形状内字体请用专用字段 fill_color/line_color/line_width/font_style：它们有明确取值契约并路由到对应的形状设置能力。不要用 key+value 猜 LineWidth/LineWeight/FillColor/ForeColor 等键名，key+value 通道对无效键静默忽略（返回 code=0 但无效果），回执不可信。

> key+value 仅用于 Left/Top/Width/Height/Rotate 等几何属性，设置结果以实际读回值为准。颜色、线宽和字体使用专用字段。


### wps.shapes.delete

删除在线文字文档形状。传 shape_item 删除指定形状（传数组则逐个删除）；传 shape_type_filter 按类型删除；传 all:true 删除文档全部形状（不可逆，须先向用户确认）。不传 shape_item/shape_type_filter 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部形状（不可逆，须用户确认；与 shape_item、shape_type_filter 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `shape_item` | string | 否 | 形状标识（数字串 index）；传数组则逐个删除；删全部须传 all:true |
| `shape_type_filter` | number | 否 | 按类型删除的形状类型（MsoAutoShapeType 十进制值，如 1=矩形） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定形状
kdocs-cli wps.shapes.delete '{"file_id":"<FILE_ID>","shape_item":"3"}'
#删除全部形状（须确认）
kdocs-cli wps.shapes.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "shape_item": "3"
    }
  },
  "deleted_count": 1
}
```

> shape_item 取自 wps.shapes.query 列表项；传数组逐个删除时输出为逐项结果。

> 传 all:true 时删除文档全部形状，调用前必须向用户确认。

> 批量删除多个形状时按列表原顺序传入即可，删除后须核验目标形状是否已移除。


- wps.shapes.query 可按 shape_item 或 shape_name 定位。
- wps.shapes.insert 传 begin+end 插入线条，传 file_path 插入图片形状，传 shape_type 插入基本形状，默认插入文本框。
- wps.shapes.update 用 text 修改文字，fill_color 和 line_color 设置填充色和线条色，font_style 设置形状内字体。
- delete 用 shape_item、shape_type_filter 或 all:true（删除全部前先确认）。
