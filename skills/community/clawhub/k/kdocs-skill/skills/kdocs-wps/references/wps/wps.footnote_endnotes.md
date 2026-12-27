# 脚注尾注操作

> 脚注尾注域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.footnote_endnotes.query` | 查询脚注或尾注的列表、详情与数量 |
| `wps.footnote_endnotes.insert` | 插入脚注/尾注（按段落/按区间） |
| `wps.footnote_endnotes.update` | 更新脚注/尾注（文本/字体） |
| `wps.footnote_endnotes.delete` | 删除脚注/尾注（指定/全部） |

### wps.footnote_endnotes.query

用 note_type 选择 footnote（脚注）或 endnote（尾注）。不传 index 时列出该类型的全部引用，传一个或多个序号查文本和位置。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `keyword` | string | 否 | 按注释文字包含的文字筛选，保留原序号。不要同时传 index。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 脚注/尾注索引，从 1 开始；传数组可批量查询同类注释详情 |
| `limit` | number | 否 | 普通列表和序号数组默认返回全部。筛选、列表附带字体或指定分页时每页默认 50 条，最多 200 条。 |
| `offset` | number | 否 | 从 0 开始跳过的条数。列表见 footnotes 或 endnotes。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `note_type` | string | **是** | 注释类型：footnote 脚注 / endnote 尾注 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | 填 true 读取 footnote_count 或 endnote_count。 |
| `with_font` | boolean | 否 | 脚注可传 true。省略 index 时读取本页脚注及 font_style，指定序号时读 font_style_info.item.font_style。 |

**调用示例**

```bash
#同时核对两条脚注的文字和字号
kdocs-cli wps.footnote_endnotes.query '{"file_id":"<FILE_ID>","note_type":"footnote","index":[1,2],"with_font":true}'
```

**出参示例**

```json
# 批量查询脚注（不分页）
[{"index":1,"item":{"text":"来源一"},"font_style_info":{"item":{"font_style":{"font_size":9}}}},{"index":2,"item":{"text":"来源二"},"font_style_info":{"item":{"font_style":{"font_size":9}}}}]

# 批量查询脚注（limit=1）
{"items":[{"index":1,"item":{"text":"来源一"},"font_style_info":{"item":{"font_style":{"font_size":9}}}}],"total":2,"has_more":true,"next_offset":1}
```

> 返回的 begin/end 为引用标记在正文中的 0-based 字符位置，可直接回填到 wps.footnote_endnotes.insert 的 range（begin/end）。

> 计数为 0 表示没有对应引用，字段缺失或为 null 表示数量未知，不能按 0 处理。


### wps.footnote_endnotes.insert

在在线文字文档中插入脚注或尾注。note_type 选择脚注（footnote）或尾注（endnote）；传 range（begin/end 字符区间）在指定区间插入；不传 range 时按段落插入（paragraph_index 指定段落索引）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `note_type` | string | **是** | 注释类型：footnote 脚注 / endnote 尾注 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始 |
| `range` | object | 否 | range |
| `text` | string | **是** | 文本内容 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#按段落插入脚注
kdocs-cli wps.footnote_endnotes.insert '{"file_id":"<FILE_ID>","note_type":"footnote","paragraph_index":1,"text":"支出数据来自本季度财务报表。"}'
#按区间插入尾注
kdocs-cli wps.footnote_endnotes.insert '{"file_id":"<FILE_ID>","note_type":"endnote","range":{"begin":1,"end":5},"text":"本季度项目成果详见附件中的验收报告。"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "paragraph_index": 1
    }
  },
  "item": {
    "begin": 36,
    "end": 37,
    "index": 2,
    "reference": "",
    "text": "支出数据来自本季度财务报表。",
    "type": 0
  }
}
```

> 脚注与尾注是两套数据，索引互不相通；插入后引用的 index 以对应类型列表实时结果为准。

> paragraph_index 为 1-based；可由 wps.texts.query（include:outline 取段落号，find_text 取 begin/end）定位后回填。

> range.begin/range.end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。


### wps.footnote_endnotes.update

更新在线文字文档的脚注与尾注。note_type 选择脚注（footnote）或尾注（endnote）；传 text 修改引用文本；脚注另支持 font_style 设置字体（font_size 磅 / bold / color_index 收颜色名（如 red、green、blue）或预设索引，仅 footnote 支持）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font_style` | object | 否 | 字体样式对象；仅 footnote 支持 |
| `index` | number | 否 | 脚注/尾注索引，从 1 开始 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `note_type` | string | **是** | 注释类型：footnote 脚注 / endnote 尾注 |
| `text` | string | 否 | 文本内容 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#修改脚注文本
kdocs-cli wps.footnote_endnotes.update '{"file_id":"<FILE_ID>","note_type":"footnote","index":1,"text":"支出数据来自本季度财务报表。"}'
#设置脚注字体
kdocs-cli wps.footnote_endnotes.update '{"file_id":"<FILE_ID>","note_type":"footnote","index":1,"font_style":{"font_size":9}}'
#修改尾注文本
kdocs-cli wps.footnote_endnotes.update '{"file_id":"<FILE_ID>","note_type":"endnote","index":1,"text":"本季度项目成果详见附件中的验收报告。"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "item": {
    "begin": 5,
    "end": 6,
    "index": 1,
    "reference": "",
    "text": "支出数据来自本季度财务报表。",
    "type": 0
  }
}
```

> font_style 仅对脚注生效；note_type=endnote 时不支持字体设置。

> color_index 为 WdColorIndex 预设色索引（1-16，0 为自动），不支持#RRGGBB。

> 设置字体后返回的 item 含回读的 font_style，可直接核对写入结果。


### wps.footnote_endnotes.delete

删除在线文字文档的脚注与尾注。note_type 选择脚注（footnote）或尾注（endnote）；传 index 删除指定引用；不传 index 删除对应类型的全部脚注/尾注。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 脚注/尾注索引，从 1 开始；不传时删除全部对应类型引用 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `note_type` | string | **是** | 注释类型：footnote 脚注 / endnote 尾注 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定脚注
kdocs-cli wps.footnote_endnotes.delete '{"file_id":"<FILE_ID>","note_type":"footnote","index":1}'
#删除全部尾注
kdocs-cli wps.footnote_endnotes.delete '{"file_id":"<FILE_ID>","note_type":"endnote"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "deleted_count": 1
}
```

> 只删一条必须指定 index。省略 index 会删除该类型的全部引用，必须先向用户确认。


- 脚注和尾注分别编号，操作时保持 note_type 一致。序号不确定时用 wps.footnote_endnotes.query 核对。
