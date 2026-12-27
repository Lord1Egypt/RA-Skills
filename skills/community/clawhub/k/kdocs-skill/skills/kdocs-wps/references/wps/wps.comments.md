# 批注操作

> 批注域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.comments.reply` | 回复在线文字文档批注 |
| `wps.comments.query` | 查询批注（列表/按作者/单条），一次返回数量与全部内容 |
| `wps.comments.insert` | 插入批注（默认/指定段落/指定区间） |
| `wps.comments.update` | 更新批注（改文本/完成状态） |
| `wps.comments.delete` | 删除批注（按索引单个/批量/全部，all:true 才删全部） |

### wps.comments.reply

回复在线文字文档批注。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `author` | string | 否 | 批注作者 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 批注索引，从 1 开始，默认 1 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `text` | string | **是** | 回复内容 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档设置
kdocs-cli wps.comments.reply '{"file_id":"<FILE_ID>","author":"张明","index":1,"text":"已补充本季度实际支出及预算执行情况。"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "comment": {
    "author": "张明",
    "done": false,
    "index": 1,
    "is_reply": true,
    "scope_begin": 19,
    "scope_end": 19,
    "scope_text": "",
    "text": "已补充本季度实际支出及预算执行情况。\r"
  }
}
```

> 回复后要继续编辑原批注，先按原文和位置重新确认序号，勿沿用旧序号。

> 没有 date 表示服务响应未提供时间。不要把空字符串当成某个时刻。


### wps.comments.query

查询在线文字文档批注。不传筛选条件返回全部批注（含回复）；传 author 按作者筛选； 传 index（单值或数组）查单条/多条详情，数组时输出 {items,succeeded,failed} 逐项信封。 列表和按作者查询默认每页 50 条。index 数组默认返回全部，按页查时 succeeded、failed 只统计本页。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `keyword` | string | 否 | 按批注文字或所批注原文包含的文字筛选，保留原序号。可同时指定 author。 |
| `author` | string | 否 | 按批注作者筛选 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 批注索引（1-based）；数组=批量详情 |
| `limit` | number | 否 | 分页大小（缺省 50） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `offset` | number | 否 | 从 0 开始跳过的条数。index 数组按输入顺序分页，total 为输入条数。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询全部批注（items+count 一次返回）
kdocs-cli wps.comments.query '{"file_id":"<FILE_ID>"}'
#按作者查询
kdocs-cli wps.comments.query '{"file_id":"<FILE_ID>","author":"张明"}'
#批量查详情（数组输入走逐项信封）
kdocs-cli wps.comments.query '{"file_id":"<FILE_ID>","index":[1,2]}'
```

**出参示例**

```json
{
  "count": 1,
  "has_more": false,
  "items": [
    {
      "author": "未知",
      "done": false,
      "index": 1,
      "is_reply": false,
      "scope_begin": 0,
      "scope_end": 28,
      "text": "批注内容"
    }
  ],
  "total": 1
}
```

> index 为 1-based；出参 items 内的 index 可直接回填 comments.update/delete 的 index。

> 分页截断时 warnings 提示实际返回范围；取后续页用 offset。

> 没有 date 表示服务响应未提供时间。不要把空字符串当成某个时刻。


### wps.comments.insert

在在线文字文档中插入批注。传 begin+end 在字符区间插入；传 paragraph_index 在指定段落插入；都不传时按默认位置插入。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `author` | string | 否 | 批注作者 |
| `begin` | number | 否 | 字符区间起始（区间插入时必填，与 end 一起使用） |
| `end` | number | 否 | 字符区间结束（区间插入时必填，与 begin 一起使用） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始（段落插入时必填） |
| `text` | string | **是** | 批注文本 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#默认位置插入
kdocs-cli wps.comments.insert '{"file_id":"<FILE_ID>","text":"请核对项目预算。"}'
#指定段落插入
kdocs-cli wps.comments.insert '{"file_id":"<FILE_ID>","paragraph_index":2,"text":"请核对项目预算。"}'
#指定区间插入
kdocs-cli wps.comments.insert '{"file_id":"<FILE_ID>","begin":0,"end":10,"text":"请核对项目预算。"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "comment": {
    "author": "未知",
    "date": "2026-09-03T18:55:26.000Z",
    "done": false,
    "index": 2,
    "is_reply": false,
    "scope_begin": 0,
    "scope_end": 28,
    "scope_text": "本季度项目支出低于预算，结余资金将用于下一阶段验收。",
    "text": "请核对项目预算。"
  }
}
```

> 区间插入的 begin/end 为 0-based 字符偏移；可回填批注查询返回的 scope_begin/scope_end，实现与原批注完全相同的选区。

> 段落索引与字符区间均按文档定位；区间 begin/end 为 0-based 字符偏移。

> begin+end 与 paragraph_index 同时传入时按区间插入；需要段落批注时不要传 begin/end。


### wps.comments.update

更新在线文字文档批注。传 index + new_text 修改批注正文文本；传 index + done 设置完成状态（解决批注传 done=true）。new_text 与 done 可同时传入。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `done` | boolean | 否 | 完成状态；true 表示已解决/完成 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 批注索引（1-based）；更新批注时必填 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `new_text` | string | 否 | 替换后的批注文本 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#修改批注文本
kdocs-cli wps.comments.update '{"file_id":"<FILE_ID>","index":1,"new_text":"updated comment"}'
#标记批注完成
kdocs-cli wps.comments.update '{"file_id":"<FILE_ID>","index":1,"done":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "comment": {
    "author": "未知",
    "done": true,
    "index": 1,
    "is_reply": false,
    "scope_begin": 0,
    "scope_end": 28,
    "scope_text": "本季度项目支出低于预算，结余资金将用于下一阶段验收。",
    "text": "updated comment"
  }
}
```

> index 为 1-based，须先存在批注；可用 wps.comments.query 取真实 index。

> new_text 修改批注正文文本，done 修改完成状态；两者可同时传入并同时生效，同时传入时返回逐项结果 results；两者均未传时报参数错误。

> 没有 date 表示服务响应未提供时间。不要把空字符串当成某个时刻。


### wps.comments.delete

删除在线文字文档批注。传 index（单值或数组）删除指定批注；传 all:true 删除全部批注 （不可逆，含回复，须先向用户确认）。不传 index 也不传 all 时报 400103。数组输入输出 {items,succeeded,failed} 逐项信封，可只重试失败项。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部批注（不可逆，须用户确认；与 index 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 批注索引（1-based）；数组=批量删除 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除单条批注
kdocs-cli wps.comments.delete '{"file_id":"<FILE_ID>","index":2}'
#批量删除（数组走逐项信封）
kdocs-cli wps.comments.delete '{"file_id":"<FILE_ID>","index":[2,3]}'
#删除全部批注（须确认）
kdocs-cli wps.comments.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": [
        2,
        3
      ]
    }
  },
  "failed": 0,
  "items": [
    {
      "code": 0,
      "data": {
        "deleted_count": 1,
        "index": 2
      }
    },
    {
      "code": 0,
      "data": {
        "deleted_count": 1,
        "index": 3
      }
    }
  ],
  "succeeded": 2
}
```

> 批量中部分失败不阻断其余项；失败项 code/message 在 items 内，重试只针对失败项。

> index 从 comments.query 出参 items 的 index 回填，不要凭记忆写序号。


- wps.comments.query 列表中的 items[].index 可用于修改、删除或回复；列表分页用 limit/offset。
- 插入批注用 paragraph_index（从 1 开始）或 begin/end（从 0 开始）定位。
- delete 须传 index 或 all:true；all:true 删除全部（含回复，不可逆，先确认）。
- wps.comments.update 用 index 配合 new_text 或 done；单独回复用 wps.comments.reply。
