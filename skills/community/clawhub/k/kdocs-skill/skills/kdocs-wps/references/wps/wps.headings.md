# 标题操作

> 标题域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.headings.query` | 按标题定位章节 |
| `wps.headings.insert` | 按标题章节插入（文本/批量/表格） |
| `wps.headings.delete` | 按标题删除整节 |

### wps.headings.query

按标题文本定位在线文字文档章节：返回标题段号/级别/章节起止段号；properties 传 HEADING_TEXT 额外返回该节全部文本、传 HEADING_ALL 额外返回章节大纲树。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `heading_text` | string | **是** | 锚点标题文本（子串匹配，取第一个命中） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `properties` | array | 否 | 返回内容：HEADING_META(位置,缺省) / HEADING_TEXT(该节文本) / HEADING_ALL(章节树) |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#定位章节
kdocs-cli wps.headings.query '{"file_id":"<FILE_ID>","heading_text":"第三季度项目进度和下一阶段工作计划","properties":[]}'
#返回章节大纲树
kdocs-cli wps.headings.query '{"file_id":"<FILE_ID>","heading_text":"第三季度项目进度和下一阶段工作计划","properties":["HEADING_ALL"]}'
```

**出参示例**

```json
{
  "found": true,
  "heading_level": 1,
  "heading_paragraph_index": 28,
  "heading_text": "第三季度项目进度和下一阶段工作计划",
  "section_end": 28,
  "section_start": 28
}
```

> heading_text 为子串匹配，取第一个命中；章节范围=标题段至下一同级标题前（section_start/section_end 含端点）。

> 返回的段落索引可用于定位对应章节。


### wps.headings.insert

按标题章节插入在线文字文档内容。传 items 批量插入多条文本（各带格式，适合长文分批写入）；传 rows+cols+table_full_data 插入完整表格（表题+表头+数据行+边框）；默认按单条文本插入（默认章节末尾，可选章节开头/锚点标题之前）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `cols` | number | 否 | 表格列数（>=1，插表时必填） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `heading_level` | number | 否 | 新段若为标题，设级别（0=正文,1-9=Heading） |
| `heading_text` | string | 否 | 锚点标题文本（子串匹配）；单条插入或插表时必填，批量插入时填在 items 每项中 |
| `items` | array | 否 | 批量插入条目数组：[{heading_text, text, position?, heading_level?}] |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `position` | string | 否 | 插入位置：HEADING_END(章节末尾,缺省) / HEADING_BEGIN(章节开头) / HEADING_BEFORE(锚点标题之前) |
| `rows` | number | 否 | 表格行数（>=1，插表时必填） |
| `table_full_data` | object | 否 | 完整表格数据（插表时必填）：{caption?, headers?:[...], rows?:[{cells:[...]}], enable_borders?} |
| `text` | string | 否 | 要插入的文本（单条插入时必填） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#章节末尾插入单条文本
kdocs-cli wps.headings.insert '{"file_id":"<FILE_ID>","heading_text":"第三季度项目进度和下一阶段工作计划","heading_level":1,"text":"本季度已完成项目验收，进入交付阶段。"}'
#批量插入多条文本
kdocs-cli wps.headings.insert '{"file_id":"<FILE_ID>","items":[{"heading_text":"第三季度项目进度和下一阶段工作计划","text":"下一阶段将完成项目验收并提交交付报告。","heading_level":1}]}'
#章节末尾插入表格
kdocs-cli wps.headings.insert '{"file_id":"<FILE_ID>","heading_text":"第三季度项目进度和下一阶段工作计划","position":"HEADING_END","rows":3,"cols":3,"table_full_data":{"caption":"示例表题","headers":["列1","列2","列3"],"rows":[{"cells":["a","b","c"]}]}}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "heading_text": "第三季度项目进度和下一阶段工作计划"
    }
  },
  "begin": 611,
  "end": 630,
  "paragraph_index": 28
}
```

> items、rows+cols+table_full_data 同时传时按 items 批量分支执行；需要表格时不要传 items。

> 表格分支重复执行会重复插表。失败重试前须确认表格数量是否已增加。

> 返回的段落索引和字符区间可用于定位插入内容。


### wps.headings.delete

按标题删除在线文字文档整节：标题段与其下全部内容一并删除，保留下一同级标题。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `heading_text` | string | **是** | 锚点标题文本（子串匹配，取第一个命中） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#按标题删除整节
kdocs-cli wps.headings.delete '{"file_id":"<FILE_ID>","heading_text":"第三季度项目进度和下一阶段工作计划"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "heading_text": "第三季度项目进度和下一阶段工作计划"
    }
  },
  "deleted_paragraph_count": 1,
  "success": true
}
```

> heading_text 按子串匹配第一个命中项，删除前须确认目标章节范围（section_start/section_end）。

> 删除范围=标题段+其下全部内容（至下一同级标题前），不影响后续同级章节。

> 同一关键词可能匹配多个标题，删除后须核对实际删除的章节。

