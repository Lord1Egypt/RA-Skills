# 分隔符操作

> 分隔符域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.breaks.insert` | 插入分隔符（分页/分节/分栏等） |

### wps.breaks.insert

在在线文字文档的段落或区间插入分隔符。传 paragraph_index 按段落插入（可数组批量）；传 begin/end 按字符区间插入（可数组批量，逐区间执行）。break_type 传语义名（page/line/column/section_next_page/...）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点（与 paragraph_index 二选一） |
| `break_type` | string | **是** | 分隔符类型：page/line/column/section_next_page/section_continuous/section_even_page/section_odd_page，或中文（分页符/软回车/分栏符/下一页分节符等） |
| `end` | number | 否 | 区间终点（与 begin 配对使用） |
| `file_id` | string | url|link_id|file_id | 文件 id |
| `link_id` | string | url|link_id|file_id | 分享 id |
| `paragraph_index` | number | 否 | 段落索引（与 begin/end 二选一；可数组批量） |
| `url` | string | url|link_id|file_id | 文档 URL |

**调用示例**

```bash
#按段落插入分页符
kdocs-cli wps.breaks.insert '{"file_id":"<FILE_ID>","paragraph_index":1,"break_type":"page"}'
#按字符区间插入分页符
kdocs-cli wps.breaks.insert '{"file_id":"<FILE_ID>","begin":1,"end":74,"break_type":"page"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "paragraph_index": 1
    }
  },
  "begin": 50,
  "break_type": "page",
  "end": 50,
  "paragraph_index": 1
}
```

> 定位二选一：按段落传 paragraph_index，按区间传 begin/end；两者都不传报参数错误（400103）。

> paragraph_index 为 1-based；可由 wps.texts.query（include:outline 取段落索引，find_text 取 begin/end）定位后回填。

> begin/end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。


- 在段落处插入用 paragraph_index，在字符区间插入用 begin/end。
- wps.breaks.insert 的 break_type 可用 page/line/column/section_next_page/section_continuous/section_even_page/section_odd_page。
