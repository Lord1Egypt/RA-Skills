# 题注操作

> 题注域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.captions.label` | 新增自定义题注标签 |
| `wps.captions.insert` | 插入题注（表格/区间/图片/新增标签） |

### wps.captions.label

为在线文字文档新增自定义题注标签。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `label` | string | **是** | 题注标签名，如「公式」「图」「表」 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档插入
kdocs-cli wps.captions.label '{"file_id":"<FILE_ID>","label":"附表"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "count": 5,
  "label": "附表"
}
```

### wps.captions.insert

在在线文字文档中插入题注或新增题注标签。传 index 给内嵌图片插入题注；传 table_index 在指定表格插入题注；传 begin+end 在字符区间插入题注；仅传 label 时新增自定义题注标签。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起始位置（0-based），与 table_index/index 三选一 |
| `end` | number | 否 | 区间结束位置，与 table_index/index 三选一 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 内嵌图片（InlineShape）索引，从 1 开始；与 table_index/begin+end 三选一 |
| `label` | string | **是** | 题注标签，如「图」「表」；须为已存在的标签，仅传本参数时可新增自定义标签 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `position` | number | 否 | 插入位置：0=上方，1=下方 |
| `table_index` | number | 否 | 表格索引（1-based），与 index/begin+end 三选一 |
| `title` | string | 否 | 题注标题文字 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#在指定表格插入题注
kdocs-cli wps.captions.insert '{"file_id":"<FILE_ID>","label":"表","table_index":1,"title":"各季度项目支出汇总"}'
#在字符区间插入题注
kdocs-cli wps.captions.insert '{"file_id":"<FILE_ID>","begin":0,"end":10,"label":"图"}'
#新增自定义题注标签
kdocs-cli wps.captions.insert '{"file_id":"<FILE_ID>","label":"公式"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "table_index": 1
    }
  },
  "begin": 186,
  "end": 318
}
```

> table_index 与 begin/end 二选一，不可同时传（会 400001）。

> 表题注：先保证文档有表，只传 table_index。

> 段落/区间题注：只传 begin/end，不要带 table_index。

> label 须为已存在的题注标签（可先用本命令仅传 label 新增），否则报 missing label。

> 题注默认不居中，本命令不设置题注段落的对齐方式。

> 题注自动编号跟随题注标签体系顺序递增，不会自动跟随章节编号（如「图 3-1」需另行方案：用 label 组合或手动写标题文字）。

> begin/end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。


- 题注定位三选一：表格用 table_index，内嵌图片用 index，字符区间用 begin/end。label 为题注标签（如「图」「表」）。
- 插入题注用 wps.captions.insert，自定义标签用 wps.captions.label。
