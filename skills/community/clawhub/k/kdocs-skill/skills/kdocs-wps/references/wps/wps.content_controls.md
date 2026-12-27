# 内容控件操作

> 内容控件域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.content_controls.query` | 按标题、标签或序号查询内容控件 |
| `wps.content_controls.insert` | 插入内容控件（纯文本/富文本/复选框/日期/下拉） |
| `wps.content_controls.update` | 更新内容控件（按标签设值/属性/值/下拉项） |
| `wps.content_controls.delete` | 删除内容控件（下拉项/按标签/指定/全部，all:true 才删全部） |

### wps.content_controls.query

不传筛选条件时从列表取 index。指定控件时只选 title、tag 或 index 一种条件。下拉或组合框的选项见 item.items。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 控件索引，从 1 开始；传数组可批量查询详情 |
| `limit` | number | 否 | 仅用于 index 数组。每页条数，正整数。只传 offset 时取 50 条。 |
| `offset` | number | 否 | 按输入顺序跳过的条数，从 0 开始。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `tag` | string | 否 | 按控件标签查询 |
| `title` | string | 否 | 按控件标题查询 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | true 时输出额外携带控件总数 count |

**调用示例**

```bash
#按序号核对两个控件的值
kdocs-cli wps.content_controls.query '{"file_id":"<FILE_ID>","index":[1,2]}'
```

**出参示例**

```json
# 批量查询控件（不分页）
[{"index":1,"item":{"title":"复核人","value":"李明"}},{"index":2,"item":{"title":"部门","value":"财务部"}}]

# 批量查询控件（limit=1）
{"items":[{"index":1,"item":{"title":"复核人","value":"李明"}}],"total":2,"has_more":true,"next_offset":1}
```

> 按 title 或 tag 查询时，item.type 为 0 且 item.tag 或 item.title 等于查询词时是未命中；item.type 不为 0 时按命中处理，即使 item.index 为 0。


### wps.content_controls.insert

用 control_type 指定控件类型，range 指定插入区间。需要后续查找时设置 tag 或 title。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `control_type` | string | **是** | 控件类型：plain_text 纯文本 / rich_text 富文本 / checkbox 复选框 / date_picker 日期选取器 / dropdown 下拉列表 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `placeholder_text` | string | 否 | placeholder text |
| `range` | object | **是** | 插入区间，填写 begin 和 end。字符位置从 0 开始。 |
| `tag` | string | 否 | tag |
| `title` | string | 否 | title |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#插入纯文本控件
kdocs-cli wps.content_controls.insert '{"file_id":"<FILE_ID>","control_type":"plain_text","range":{"begin":151,"end":159},"tag":"review-count","title":"复核次数"}'
#插入日期选取器
kdocs-cli wps.content_controls.insert '{"file_id":"<FILE_ID>","control_type":"date_picker","placeholder_text":"请选择复核日期","range":{"begin":31,"end":39},"tag":"review-date","title":"复核日期"}'
#插入下拉列表控件
kdocs-cli wps.content_controls.insert '{"file_id":"<FILE_ID>","control_type":"dropdown","range":{"begin":61,"end":69},"tag":"review-status","title":"复核状态"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "tag": "review-count"
    }
  },
  "item": {
    "index": 4,
    "tag": "review-count",
    "title": "复核次数",
    "type": 1,
    "value": "0"
  }
}
```

> 在某行后插入控件时，range 取该行 find_text 返回的 end（0-based 字符区间右端，即锚点 end），不要取下一段起点；取下一字符位置会让控件默认值覆盖该处原文字符（如“日期”的“日”或分页符）。

> 插入纯文本、富文本、复选框、日期或下拉控件时都必须传 range，省略会报 400001 range is required。

> 新增控件的 range 不得与已有控件重叠。checkbox、date_picker、dropdown、plain_text、rich_text 占用的字符偏移不同。

> date_picker 设置 placeholder_text 返回 500002 且 message 含 PlaceholderText 与 Readonly 时停止，不要再次写入；不要为了改占位文本而改日期显示格式。


### wps.content_controls.update

用 tag 或 index 配 value 设置控件值。给下拉控件添加选项时传 index 和 item_text。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 控件索引，从 1 开始 |
| `item_text` | string | 否 | item text |
| `key` | string | 否 | 属性名，大小写敏感；须用 PascalCase（首字母大写），如 Title 改标题、Bold 改加粗、Placeholder 改占位文本；传小写 title 不生效 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `tag` | string | 否 | tag |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 属性值 |

**调用示例**

```bash
#按标签设置控件值
kdocs-cli wps.content_controls.update '{"file_id":"<FILE_ID>","tag":"reviewed","value":"true"}'
#为下拉列表添加选项
kdocs-cli wps.content_controls.update '{"file_id":"<FILE_ID>","index":3,"item_text":"已通过"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "tag": "reviewed"
    }
  },
  "item": {
    "index": 1,
    "tag": "reviewed",
    "title": "已复核",
    "type": 8,
    "value": "true"
  }
}
```

> index 为 1-based，须先存在控件；可用 wps.content_controls.query 取真实 index。

> tag+value 与 index+value 同时传入时按 tag 规则与 index 规则依次执行；只想按标签设值时不要传 index。

> index+key+value 同时传入时，属性设置（props）与控件值设置（value）两条规则都会按序执行，返回为逐项结果 results；本命令无法只触发其中一条，需精确控制时分别调用。改标题等属性时 value 分支也会同时执行，留意 value 被同时写入控件值。

> index+item_text 为下拉列表控件添加选项，index 须指向已有的 dropdown 控件。

> contentControls not found 出现一次即停止，不要换索引重试。


### wps.content_controls.delete

删除在线文字文档的内容控件。传 item_text 删除下拉列表控件的指定选项；传 tag 删除该标签全部控件；传 index 删除指定控件；传 all:true 删除全部内容控件（不可逆，须先向用户确认）。不传 index/tag/item_text 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部内容控件（不可逆，须用户确认；与 index、tag、item_text 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 控件索引，从 1 开始；删除指定控件时必填 |
| `item_text` | string | 否 | item text |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `tag` | string | 否 | tag |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 属性值 |

**调用示例**

```bash
#删除下拉列表指定选项
kdocs-cli wps.content_controls.delete '{"file_id":"<FILE_ID>","index":3,"item_text":"已通过"}'
#删除指定控件
kdocs-cli wps.content_controls.delete '{"file_id":"<FILE_ID>","index":3}'
#删除全部内容控件（须确认）
kdocs-cli wps.content_controls.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 3
    }
  },
  "deleted_count": 1
}
```

> 删除下拉项时用 index 指定下拉控件，用 item_text 指定选项。按 tag 删除会删除全部匹配控件，操作前核对范围。

> 传 all:true 时删除文档全部内容控件，调用前必须向用户确认。


- 控件序号取自 wps.content_controls.query。遇到 contentControls not found 时停止，不要换序号重试。
