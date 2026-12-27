# 修订操作

> 修订域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.revisions.accept` | 接受修订（指定/按作者/全部，all:true 才接受全部） |
| `wps.revisions.reject` | 拒绝修订（指定/按作者/全部，all:true 才拒绝全部） |
| `wps.revisions.query` | 查询修订（列表/按作者/模式开关） |
| `wps.revisions.update` | 修订模式开关（enable） |

### wps.revisions.accept

接受指定修订。传 index 按索引接受（数组逐个处理）；传 author 按作者接受；传 all:true 接受全部修订（不可逆，须先向用户确认）。不传 index/author 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时接受全部修订（不可逆，须用户确认；与 index、author 互斥） |
| `author` | string | 否 | 修订作者；按作者接受时必填，省略不会处理全部作者 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 索引，从 1 开始 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档设置
kdocs-cli wps.revisions.accept '{"file_id":"<FILE_ID>","index":1}'
#按作者接受修订
kdocs-cli wps.revisions.accept '{"file_id":"<FILE_ID>","author":"张明"}'
#接受全部修订（须确认）
kdocs-cli wps.revisions.accept '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "action": "Accept",
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "author": "未知",
  "index": 1,
  "text": "项目交付日期调整为九月三十日。",
  "type": 1
}
```

> 接受已有修订无需开启修订模式。修订模式只影响后续编辑是否产生修订。

> 单条 accept 宜在 accept_all/reject_all/all/by_author 等 bulk 操作之前。


### wps.revisions.reject

拒绝指定修订。传 index 按索引拒绝（数组逐个处理）；传 author 按作者拒绝；传 all:true 拒绝全部修订（不可逆，须先向用户确认）。不传 index/author 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时拒绝全部修订（不可逆，须用户确认；与 index、author 互斥） |
| `author` | string | 否 | 修订作者；按作者拒绝时必填，省略不会处理全部作者 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | 否 | 索引，从 1 开始 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档设置
kdocs-cli wps.revisions.reject '{"file_id":"<FILE_ID>","index":1}'
#按作者拒绝修订
kdocs-cli wps.revisions.reject '{"file_id":"<FILE_ID>","author":"张明"}'
#拒绝全部修订（须确认）
kdocs-cli wps.revisions.reject '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{
  "action": "Reject",
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "author": "未知",
  "index": 1,
  "text": "项目交付日期调整为九月三十日，验收时间另行通知。",
  "type": 1
}
```

> 拒绝已有修订无需开启修订模式。修订模式只影响后续编辑是否产生修订。

> 单条 reject 宜在 accept_all/reject_all/all/by_author 等 bulk 操作之前。


### wps.revisions.query

查询在线文字文档的修订。不传筛选条件返回全部修订；传 author 按作者筛选；传 mode=true 查询修订模式（修订跟踪）开关状态，不发写请求。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `offset` | number | 否 | 从 0 开始跳过的条数。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `limit` | number | 否 | 列表分页时默认 50，最多 200，保留原序号。可配合 author 或 keyword。 |
| `keyword` | string | 否 | 按修订文字包含的文字筛选，保留原序号。可同时指定 author。 |
| `author` | string | 否 | 按修订作者筛选 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `mode` | boolean | 否 | true 时查询修订模式开关状态 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询全部修订
kdocs-cli wps.revisions.query '{"file_id":"<FILE_ID>"}'
#按作者查询
kdocs-cli wps.revisions.query '{"author":"张明","file_id":"<FILE_ID>"}'
#查询修订模式开关
kdocs-cli wps.revisions.query '{"file_id":"<FILE_ID>","mode":true}'
```

**出参示例**

```json
{
  "action": "all",
  "count": 0,
  "revisions": []
}
```

> 列表中的 index 为 1-based，可定位到单条修订；count 为 0 与 revisions 为空数组是有效结果，表示当前无修订。

> revisions[].type 为修订类型代码：1=插入、2=删除、3=段落标记（\r 段落级修订）；相邻同文本的 type2+type1 通常是一组删除+插入替换；type=0 表示无有效类型。type 数值无权威枚举文档，按数据语义判断。

> mode=true 走修订模式开关读回，只读不发写请求；读回值为当前开关状态，可用于开启/关闭后的独立确证。

> 开启修订模式用 revisions.update（enable=true）；处理（接受/拒绝）修订用 revisions.accept/reject。


### wps.revisions.update

设置在线文字文档的修订模式（修订跟踪）开关。enable=true 开启，开启后改文才产生修订；enable=false 关闭，关闭后改文不再产生修订。修订处理（接受/拒绝）用 wps.revisions.accept / wps.revisions.reject。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `enable` | boolean | **是** | 修订开关；true 表示开启修订模式，false 表示关闭。关闭时显式传入 false |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#开启修订模式
kdocs-cli wps.revisions.update '{"enable":true,"file_id":"<FILE_ID>"}'
#关闭修订模式
kdocs-cli wps.revisions.update '{"enable":false,"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "status": true
}
```

> 开启修订模式后再改文才产生修订；关闭后改文不再产生修订。

> 开关状态须独立核对，以 mode=true 时读回的 status 为准。写入回执缺少状态或 data 为空对象时，不能据此判断开关状态。

> 修订处理（接受/拒绝）用 wps.revisions.accept / wps.revisions.reject；查询修订列表用 wps.revisions.query。

> 关闭时显式传 enable=false，false 是有效值，不能忽略。


- wps.revisions.query 传 mode=true 查询修订模式，wps.revisions.update 传 enable=true/false 开启或关闭。
- accept/reject 三选一：index（单值或数组）、author 或 all:true。
