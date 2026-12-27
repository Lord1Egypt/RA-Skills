# 书签操作

> 书签域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.bookmarks.delete` | 删除书签 |
| `wps.bookmarks.goto` | 跳转到书签 |
| `wps.bookmarks.insert` | 在段落或区间插入书签 |
| `wps.bookmarks.query` | 查询书签列表、内容或是否存在 |
| `wps.bookmarks.update` | 重命名书签 |

### wps.bookmarks.delete

删除在线文字文档书签。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `bookmark_name` | string | **是** | 书签名称 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档删除
kdocs-cli wps.bookmarks.delete '{"file_id":"<FILE_ID>","bookmark_name":"ProjectSummaryUpdated"}'
```

**出参示例**

```json
{"applied":{"locator":{"bookmark_name":"ProjectSummaryUpdated"}}}
```

> 删除时须确认书签的当前名称，不能假定仍是插入时的名称。


### wps.bookmarks.goto

将在线文字文档选区跳转到指定书签（Selection.Goto wdGoToBookmark），并返回跳转后选中区间的位置与文本。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `bookmark_name` | string | **是** | 书签名称 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档跳转
kdocs-cli wps.bookmarks.goto '{"file_id":"<FILE_ID>","bookmark_name":"重点内容"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "bookmark_name": "重点内容"
    }
  },
  "begin": 1402,
  "bookmark_name": "重点内容",
  "end": 1406,
  "text": "重点内容"
}
```

### wps.bookmarks.insert

在段落或区间插入书签。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `bookmark_name` | string | **是** | 书签名称 |
| `paragraph_index` | number | 否 | 段落序号（从 1 起）；与 begin+end 二选一，按段落插入时用 |
| `begin` | number | 否 | 字符区间起点（0-based）；与 end 配对，和 paragraph_index 二选一，按区间插入时用 |
| `end` | number | 否 | 字符区间终点（与 begin 配对使用） |

**出参示例**

```json
# 按段落插入
{"bookmark_name":"ProjectSummary","paragraph_index":1,"applied":{"locator":{"bookmark_name":"ProjectSummary","paragraph_index":1}}}

# 按字符区间插入
{"bookmark_name":"ProjectSummary","begin":1,"end":74,"applied":{"locator":{"bookmark_name":"ProjectSummary","begin":1,"end":74}}}
```

### wps.bookmarks.query

不传 bookmark_name 时从列表取名称。传一个名称或名称数组查内容与区间。只判断是否存在时加 exists=true。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `bookmark_name` | string | 否 | 书签名称或名称数组 |
| `exists` | boolean | 否 | 与 bookmark_name 同传。填 true 时，书签不存在返回 exists=false。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `limit` | number | 否 | 仅用于 bookmark_name 数组。每页条数，正整数。只传 offset 时取 50 条。 |
| `offset` | number | 否 | 按输入顺序跳过的条数，从 0 开始。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#批量核对书签是否存在
kdocs-cli wps.bookmarks.query '{"file_id":"<FILE_ID>","bookmark_name":["Item1","Item2"],"exists":true}'
```

**出参示例**

```json
# 书签列表
{"count":1,"items":[{"begin":0,"end":5,"name":"Item1"}]}

# 批量核对书签是否存在
[{"bookmark_name":"Item1","exists":true},{"bookmark_name":"Item2","exists":false}]

# 批量核对书签是否存在（limit=1）
{"has_more":true,"items":[{"bookmark_name":"Item1","exists":true}],"next_offset":1,"total":2}
```

### wps.bookmarks.update

重命名在线文字文档书签。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `bookmark_name` | string | **是** | 原书签名称 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `new_bookmark_name` | string | **是** | 新书签名称 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#重命名书签
kdocs-cli wps.bookmarks.update '{"file_id":"<FILE_ID>","bookmark_name":"ProjectSummary","new_bookmark_name":"ProjectSummaryUpdated"}'
```

**出参示例**

```json
{"applied":{"locator":{"bookmark_name":"ProjectSummary"}}}
```

> 重命名后书签的当前名称为 new_bookmark_name，原名称失效。


- 书签重命名后用新名称继续操作。名称不确定时用 wps.bookmarks.query 核对。
