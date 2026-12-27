# 域操作

> 文档域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.fields.query` | 查询域列表、详情或总数 |
| `wps.fields.insert` | 插入域（按段落/按区间） |
| `wps.fields.update` | 更新域（切换域代码/解除链接/全部更新/单条更新） |
| `wps.fields.delete` | 删除域（指定域） |

### wps.fields.query

不传 index 时从列表取序号。指定一个或多个序号查询域码、正文位置和结果文本。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `keyword` | string | 否 | 按域代码或显示结果包含的文字筛选，保留原序号。不要同时传 index。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 域索引，从 1 开始；传数组可批量查询详情 |
| `limit` | number | 否 | 列表和序号数组默认返回全部。按关键词筛选或指定分页时每页默认 50 条，最多 200 条。 |
| `offset` | number | 否 | 从 0 开始跳过的条数。列表见 fields。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | true 时 count 为全部域数，筛选后的命中数见 total。 |

**调用示例**

```bash
#核对两个域的代码和显示结果
kdocs-cli wps.fields.query '{"file_id":"<FILE_ID>","index":[1,2]}'
```

**出参示例**

```json
# 批量查询域（不分页）
[{"index":1,"field":{"code":"PAGE","result":"1"}},{"index":2,"field":{"code":"NUMPAGES","result":"5"}}]

# 批量查询域（limit=1）
{"items":[{"index":1,"field":{"code":"PAGE","result":"1"}}],"total":2,"has_more":true,"next_offset":1}
```

> 插入索引条目后域列表会多 XE 域；以列表实时结果为准。

> 返回的 begin/end 为域在正文中的 0-based 字符位置，可直接回填到 wps.fields.insert 的 range（begin/end）。


### wps.fields.insert

在在线文字文档中插入域。传 range（begin/end 字符区间）按区间插入；不传 range 时按段落插入（paragraph_index 指定段落索引）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `field_code` | string | 否 | field code |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始 |
| `range` | object | 否 | range |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#按段落插入域
kdocs-cli wps.fields.insert '{"file_id":"<FILE_ID>","field_code":"DATE","paragraph_index":1}'
#按区间插入域
kdocs-cli wps.fields.insert '{"file_id":"<FILE_ID>","field_code":"DATE","range":{"begin":1,"end":5}}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "field_code": "DATE",
      "paragraph_index": 1
    }
  },
  "field": {
    "begin": 1,
    "code": " DATE DATE \\* MERGEFORMAT ",
    "end": 36,
    "index": 0,
    "result": "2026/9/3",
    "type": 31
  }
}
```

> paragraph_index 为 1-based；可由 wps.texts.query（include:outline 取段落号，find_text 取 begin/end）定位后回填。

> range.begin/range.end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。

> 插入回执中的 field.index 可能为 0，不能将 0 作为有效的域索引。


### wps.fields.update

更新在线文字文档的域。传 field_action=toggle_code 切换指定域的域代码显示；field_action=unlink 解除指定域的链接（用当前结果文本替换域）；field_action=refresh_all 更新文档全部域；都不传时更新 index 指定域的数据。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `field_action` | string | 否 | 域操作：toggle_code 切换域代码显示 / unlink 解除域链接 / refresh_all 更新全部域；不传时更新 index 指定域 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 域索引，从 1 开始（field_action=refresh_all 时不需要） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#更新指定域
kdocs-cli wps.fields.update '{"file_id":"<FILE_ID>","index":1}'
#切换域代码显示
kdocs-cli wps.fields.update '{"file_id":"<FILE_ID>","index":1,"field_action":"toggle_code"}'
#取消域链接（转静态文本）
kdocs-cli wps.fields.update '{"file_id":"<FILE_ID>","index":1,"field_action":"unlink"}'
#更新全部域
kdocs-cli wps.fields.update '{"file_id":"<FILE_ID>","field_action":"refresh_all"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "field": {
    "begin": 1,
    "code": " DATE DATE \\* MERGEFORMAT ",
    "end": 36,
    "index": 1,
    "result": "2026/9/3",
    "type": 31
  }
}
```

> unlink 会用域的当前结果文本替换域代码，不可逆；结果文本若等于域名（如 AUTHOR），不要解除该域，解除链接会用域名替换锚点文字。

> field_action=refresh_all 更新文档全部域，不作用于单个域。


### wps.fields.delete

删除在线文字文档的域。传 index 删除指定域，域代码与结果文本一并删除；没有删除全部域的用法。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | **是** | 域索引，从 1 开始 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定域
kdocs-cli wps.fields.delete '{"file_id":"<FILE_ID>","index":1}'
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

> 删除域会同时移除域代码与结果文本，不可恢复；没有删除全部域的用法，必须逐个按 index 删除。


- 更新或删除指定域前，用 wps.fields.query 确认当前序号，尤其是文档中新增过域时。
