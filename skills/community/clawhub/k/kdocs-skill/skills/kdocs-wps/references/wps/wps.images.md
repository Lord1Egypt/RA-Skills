# 图片操作

> 图片域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.images.insert` | 在文档、段落或区间插入图片（file_path 为图片 URL） |
| `wps.images.query` | 查询图片列表、单张或批量图片信息、位置与替代文字 |
| `wps.images.update` | 设置图片属性（边框/裁剪/缩放/尺寸/环绕/标题/替代文字/移动） |
| `wps.images.delete` | 删除图片（指定/数组/全部，all:true 才删全部） |

### wps.images.insert

不传位置时插入文档。按段落插入用 paragraph_index 和 position，按字符区间插入用 begin 和 end。不指定宽高时保留原图比例。width 和 height 的单位为磅，回读允许相差 0.75 磅。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `file_path` | string | **是** | 图片在线 URL，不能传本地路径。 |
| `height` | number | 否 | 高度 |
| `width` | number | 否 | 宽度 |
| `paragraph_index` | number | 否 | 段落序号（从 1 起）；与 begin+end 二选一，按段落插入时用 |
| `position` | string | 否 | 插入位置：before/after（与 paragraph_index 配合） |
| `begin` | number | 否 | 字符区间起点（0-based）；与 end 配对，和 paragraph_index 二选一，按区间插入时用 |
| `end` | number | 否 | 字符区间终点（与 begin 配对使用） |

**出参示例**

```json
# 文档插入（不传段号或区间），index 为新图片序号
{"index":4,"width":100,"height":50,"count":4,"applied":{"locator":{}}}

# 按段落插入
{"width":100,"height":50,"paragraph_index":1,"applied":{"locator":{"paragraph_index":1}}}

# 按字符区间插入
{"width":100,"height":50,"applied":{"locator":{"begin":69,"end":81}}}
```

### wps.images.query

不传 index 读全部图片 items，单张读 info。传序号数组时按顺序检查 items[].code，成功项读 data.info。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alternative_text` | string | 否 | 读取单张图片的替代文字时，与 index 同传，值填 query；读取 info.alternative_text |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 图片序号，从 1 开始。查一张传单值，查多张传非空数组，最多 200 项 |
| `include` | array | 否 | 可选 info 尺寸等信息、page_number 所在段落页码、locate_paragraph 段号、alternative_text 替代文字。省略 index 查全部。 |
| `limit` | number | 否 | 按序号分页。含页码或不指定序号的属性查询默认 50、最多 200。 |
| `offset` | number | 否 | 按输入顺序跳过的条数，从 0 开始。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `locate_paragraph` | boolean | 否 | 与 index 同传，填 true 返回 info.paragraph_index。多个序号直接返回数组，每项读 info.paragraph_index。 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | true 时输出额外携带图片总数 count |

**调用示例**

```bash
#只取第 2、1 张图的段落号和替代文字
kdocs-cli wps.images.query '{"file_id":"<FILE_ID>","index":[2,1],"include":["locate_paragraph","alternative_text"]}'
#查询图片尺寸与页码
kdocs-cli wps.images.query '{"file_id":"<FILE_ID>","include":["info","page_number"]}'
```

**出参示例**

```json
{"info":{"begin":145,"end":146,"height":49.5,"index":1,"paragraph_index":16,"title":"","type":3,"width":99.75}}
```

> 批量读取时，succeeded 是本次成功数。文档图片总数用 with_count=true 查询。


### wps.images.update

用 index 指定图片。按比例缩放传 scale_width 和 scale_height，指定尺寸传 width 和 height，移动传 paragraph_index 和 position。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alternative_text` | string | 否 | 替代文字内容（无障碍） |
| `auto_shape_type` | number | 否 | 按形状裁剪的形状类型 |
| `color` | string | 否 | 图片边框颜色，#RRGGBB 十六进制颜色字符串，例如#1F4E79 |
| `crop_bottom` | number | 否 | 下边裁剪量 |
| `crop_left` | number | 否 | 左边裁剪量 |
| `crop_right` | number | 否 | 右边裁剪量 |
| `crop_top` | number | 否 | 上边裁剪量（裁剪时必填，其余边按需填写） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `height` | number | 否 | 高度（磅值，与 width 同传） |
| `index` | number | **是** | 图片序号，从 1 开始 |
| `line_style` | number | 否 | 边框线型 |
| `line_width` | number | 否 | 边框线宽 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `lock_aspect_ratio` | boolean | 否 | true 锁定纵横比，false 不锁定 |
| `move_wrap_type` | number | 否 | 移动后的环绕方式 |
| `paragraph_index` | number | 否 | 目标段落索引（从 1 开始，移动图片时必填）；可由 wps.texts.query（include:outline 或 find_text）定位后回填 |
| `position` | string | 否 | 移动图片时的插入位置：before/after |
| `scale_height` | number | 否 | 高度缩放百分比（如 100 表示 100%，与 scale_width 同传） |
| `scale_width` | number | 否 | 宽度缩放百分比（如 50 表示 50%） |
| `title` | string | 否 | 图片标题 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `width` | number | 否 | 宽度（磅，与 height 同传） |
| `wrap_type` | string | 否 | 环绕方式：square/tight/through/none/top_bottom/behind/front/inline，或中文（四周/紧密/穿越/无环绕/上下/衬于文字下方/浮于文字上方/嵌入） |

**调用示例**

```bash
#按磅值改尺寸
kdocs-cli wps.images.update '{"file_id":"<FILE_ID>","index":5,"width":100,"height":50}'
#设标题并设替代文字
kdocs-cli wps.images.update '{"file_id":"<FILE_ID>","index":5,"title":"季度项目支出对比","alternative_text":"柱状图显示各季度项目支出逐季下降"}'
#改环绕方式
kdocs-cli wps.images.update '{"file_id":"<FILE_ID>","index":5,"wrap_type":"tight"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 5
    }
  },
  "index": 5
}
```

> 同时修改多项属性时，部分修改可能已生效。仅重试确认未生效的项。

> resize（width/height，绝对磅值）与 scale（scale_width/scale_height，百分比）参数名不同，勿混用；重置 100% 传 scale_width=100、scale_height=100。

> 尺寸按 0.75 磅栅格吸附：写入的宽高按规则取整到 0.75 磅整数倍（如 100 落到 99.75），读回与写入允许 ±0.75 磅偏差。

> 更改 wrap_type 使内嵌图转为浮动形状后，内嵌图片数量减少，index 重新排列。不可沿用原 index 设置边框。本命令的 color、裁剪和环绕设置仅适用于内嵌图。

> 裁剪仅适用内嵌图；仅调单边裁剪量（不传 crop_top）时请同时带 crop_top（传 0 表示不裁该基准边）。

> 仅调线型/线宽（不传 color）、仅调高度（不传 width）、仅调 scale_height（不传 scale_width）等场景：请按分支触发参数要求同传触发参数。

> 移动图片须同时传 paragraph_index 和 position。移动后图片 index 与后续坐标可能变化，原 index 可能指向其他图片。


### wps.images.delete

删除在线文字文档图片。传 index 删除指定图片（数组则逐条批量删除）；传 all:true 删除全部图片（不可逆，须先向用户确认）。不传 index 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部图片（不可逆，须用户确认；与 index 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 图片索引（1-based）；传数组则逐条删除；删全部须传 all:true |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定图片
kdocs-cli wps.images.delete '{"file_id":"<FILE_ID>","index":4}'
#删除全部图片（须确认）
kdocs-cli wps.images.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 4
    }
  },
  "deleted_index": 4
}
```

> index 从 1 开始。批量删除传当前图片序号数组，无需自行排序。

> 传 all:true 会删除文档全部图片，调用前必须向用户确认。

> 删除结果可通过剩余图片数量核验。


- wps.images.insert 的 file_path 仅接受图片在线 URL，不能传本地路径。
- wps.images.update 用 width、height 调整尺寸，支持 "Ncm"；裁剪用 crop_top 等字段，环绕方式用 wrap_type。
- delete 需 index 或 all:true。
- 增删或移动图片后，若下一张图片的序号或位置不确定，用 wps.images.query 核对。
