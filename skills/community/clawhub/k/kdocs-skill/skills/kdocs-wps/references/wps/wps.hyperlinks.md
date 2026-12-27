# 超链接操作

> 超链接域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.hyperlinks.insert` | 在段落或区间插入超链接 |
| `wps.hyperlinks.query` | 查询超链接（列表/单条/计数） |
| `wps.hyperlinks.update` | 更新超链接地址 |
| `wps.hyperlinks.delete` | 删除超链接（指定/数组/全部，all:true 才删全部） |

### wps.hyperlinks.insert

在段落或区间插入超链接。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `address` | string | **是** | 超链接地址 |
| `display_text` | string | **是** | 显示文本 |
| `paragraph_index` | number | 否 | 段落序号（从 1 起）；与 begin+end 二选一，按段落插入时用 |
| `begin` | number | 否 | 字符区间起点（0-based）；与 end 配对，和 paragraph_index 二选一，按区间插入时用 |
| `end` | number | 否 | 字符区间终点（与 begin 配对使用） |

**出参示例**

```json
# 按段落插入
{"applied":{"locator":{"paragraph_index":1}}}

# 按字符区间插入
{"applied":{"locator":{"begin":1,"end":74}}}
```

### wps.hyperlinks.query

查询在线文字文档超链接。不传 index 返回全部超链接列表；传 index（1-based，单值）查询单条超链接数据；传 with_count=true 同时返回超链接总数。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 超链接索引（1-based，单值）；传时查询单条超链接数据 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `with_count` | boolean | 否 | true 时输出额外携带超链接总数 count |

**调用示例**

```bash
#查询全部超链接
kdocs-cli wps.hyperlinks.query '{"file_id":"<FILE_ID>"}'
#查询单条超链接
kdocs-cli wps.hyperlinks.query '{"file_id":"<FILE_ID>","index":1}'
#查询超链接总数
kdocs-cli wps.hyperlinks.query '{"file_id":"<FILE_ID>","with_count":true}'
```

**出参示例**

```json
{"hyperlinks":[{"address":"https://example.com/guide","begin":0,"display_text":"项目实施及验收说明书","end":52,"index":1,"sub_address":"","type":0}]}
```

> index 为 1-based，须先存在超链接；不传 index 时返回全部超链接，可从返回的 index 取真实值。

> 传 index 时返回单条超链接对象；需要列表时不要传 index。

> count 由本命令 items 长度得出。


### wps.hyperlinks.update

更新在线文字文档指定超链接的地址（key 缺省 Address）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | **是** | 超链接索引（1-based）；可用 wps.hyperlinks.query 取真实值 |
| `key` | string | 否 | 属性名，默认 Address |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | **是** | 新的超链接地址 |

**调用示例**

```bash
#更新超链接地址
kdocs-cli wps.hyperlinks.update '{"file_id":"<FILE_ID>","index":1,"value":"https://example.com"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "hyperlink": {
    "address": "https://example.com",
    "begin": 0,
    "display_text": "示例链接",
    "end": 4,
    "index": 1,
    "sub_address": "",
    "type": 0
  }
}
```

> hyperlink 包含实际返回的链接信息，保留其中的 0 和空字符串，不要用请求值覆盖。示例中的位置、索引和类型以实际返回为准。

> 操作成功但缺少 hyperlink 时，不能据此判断修改失败或自动重试写入。核验结果时须使用同一 index。


### wps.hyperlinks.delete

删除在线文字文档超链接。传 index 删除指定超链接（数组则逐条批量删除，默认保留显示文本）；传 all:true 删除全部超链接（不可逆，须先向用户确认）。不传 index 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部超链接（不可逆，须用户确认；与 index 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 超链接索引（1-based）；传数组则逐条删除；删全部须传 all:true |
| `is_del_text` | boolean | 否 | 删除超链接时是否同时删除显示文本（默认 false，仅删链接保留文本） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定超链接
kdocs-cli wps.hyperlinks.delete '{"file_id":"<FILE_ID>","index":1}'
#删除全部超链接（须确认）
kdocs-cli wps.hyperlinks.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{"applied":{"locator":{"index":1}}}
```

> index 为 1-based，须先存在超链接；可用 wps.hyperlinks.query 取真实 index。

> 删除全部超链接并保留显示文本；原本没有超链接时保持现有报错行为。

> deleted_count 是删除数量，count 是写后查询的剩余数量。字段缺失或为 null 不表示 0。

> 删除成功但查询失败时仍返回成功，例如 {"deleted_count":2}；删除数量未知时也可只返回 {"count":0}。不能因结果缺失自动重复删除，需要确认时只读查询。


- 插入链接用 paragraph_index 或 begin/end 定位。修改地址用 wps.hyperlinks.update，传 index 和 value。
- delete 需 index 或 all:true。
