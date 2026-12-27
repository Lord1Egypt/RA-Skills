# 目录操作

> 目录域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.tocs.query` | 查询目录（单条/数量） |
| `wps.tocs.insert` | 插入目录（文档/段落/区间/图表目录） |
| `wps.tocs.update` | 更新目录（单条/格式/全部） |
| `wps.tocs.delete` | 删除目录（单条/全部，all:true 才删全部） |

### wps.tocs.query

查询在线文字文档目录。传 toc_index 查询指定目录数据（级别范围、超链接、页码等配置）；不传返回目录数量。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `toc_index` | number | 否 | 目录索引（1-based）；传时查询该目录数据 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询目录数量
kdocs-cli wps.tocs.query '{"file_id":"<FILE_ID>"}'
#查询指定目录
kdocs-cli wps.tocs.query '{"file_id":"<FILE_ID>","toc_index":1}'
```

**出参示例**

```json
{"toc_info":{"end":31,"include_page_numbers":true,"lower_level":1,"right_align_page_numbers":true,"toc_index":1,"upper_level":1,"use_heading_styles":true,"use_hyperlinks":true}}
```

> toc_index 从 1 开始。文档无目录时，按索引查询会失败。

> 不传 toc_index 时返回目录数量。


### wps.tocs.insert

在在线文字文档中插入目录。传 paragraph_index 按段落位置插入（position 可选 before/after）；传 begin+end 按字符区间插入；传 upper_level/lower_level 按标题级别范围插入到文档；都不传时插入正文目录（标题级别 1-3，依赖文档已有标题结构）；插图表目录须显式传 figures=true（依赖文档已有题注）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `figures` | boolean | 否 | true 时插入图表目录；缺省插入正文目录（标题级别 1-3） |
| `begin` | number | 否 | 字符区间起点（0-based，按区间插入时必填，与 end 一起使用） |
| `end` | number | 否 | 字符区间终点（按区间插入时必填） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `lower_level` | number | 否 | 结束标题级别；默认 3，显式传入时须为正整数 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始（按段落插入时使用） |
| `position` | string | 否 | 插入位置：before/after（按段落插入时使用） |
| `upper_level` | number | 否 | 起始标题级别；默认 1，显式传入时须为正整数 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#按标题级别插入目录
kdocs-cli wps.tocs.insert '{"file_id":"<FILE_ID>","lower_level":3,"upper_level":1}'
#按段落位置插入目录
kdocs-cli wps.tocs.insert '{"file_id":"<FILE_ID>","paragraph_index":2,"position":"after"}'
#插入正文目录（缺省，不传定位参数）
kdocs-cli wps.tocs.insert '{"file_id":"<FILE_ID>"}'
#插入图表目录
kdocs-cli wps.tocs.insert '{"file_id":"<FILE_ID>","figures":true}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "toc_index": 1
}
```

> 正文目录依赖文档已有的标题结构。重复插入会叠加目录，不会覆盖已有目录。

> documents 分支的 upper_level/lower_level 显式传入时须为正整数；空标题段（无文字的标题样式段落）会被静默跳过，目录条目数以实际有文字的标题为准。

> 按段落插入时 paragraph_index 为 1-based，position 传 before/after；begin/end 为 0-based 字符区间。

> 图表目录（figures=true）依赖文档已有题注；缺省（不传定位参数）插入正文目录（标题级别 1-3）。


### wps.tocs.update

更新在线文字文档目录。传 toc_index 刷新指定目录；传 toc_index+key（搭配 value）设置该目录格式属性；都不传时刷新全部目录。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `key` | string | 否 | 目录格式属性名（设置格式时使用，与 toc_index 搭配） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `toc_index` | number | 否 | 目录索引（1-based）；不传时刷新全部目录 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 目录格式属性值（设置格式时使用，字符串形式） |

**调用示例**

```bash
#刷新指定目录
kdocs-cli wps.tocs.update '{"file_id":"<FILE_ID>","toc_index":1}'
#设置目录格式
kdocs-cli wps.tocs.update '{"file_id":"<FILE_ID>","key":"Bold","toc_index":1,"value":"true"}'
#刷新全部目录
kdocs-cli wps.tocs.update '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "toc_index": 1
    }
  },
  "toc_index": 1
}
```

> toc_index 从 1 开始，须指向已有目录。

> 格式设置分支 key/value 传属性名与属性值（字符串形式）；刷新动作把目录内容同步为当前标题结构。


### wps.tocs.delete

删除在线文字文档目录。传 toc_index 删除指定目录；传 all:true 删除全部目录（不可逆，须先向用户确认）。不传 toc_index 也不传 all 时报 400103。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `all` | boolean | 否 | true 时删除全部目录（不可逆，须用户确认；与 toc_index 互斥） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `toc_index` | number | 否 | 目录索引（1-based）；删全部须传 all:true |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除指定目录
kdocs-cli wps.tocs.delete '{"file_id":"<FILE_ID>","toc_index":1}'
#删除全部目录（须确认）
kdocs-cli wps.tocs.delete '{"file_id":"<FILE_ID>","all":true}'
```

**出参示例**

```json
{"applied":{"locator":{"toc_index":1}}}
```

> toc_index 从 1 开始，须指向已有目录。

> 清空全部目录后，按索引删除会报 not found。


- insert 缺省普通目录，figures:true 为图表目录；update 缺省更新全部目录。
- delete 需 toc_index 或 all:true。
