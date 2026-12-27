# 交叉引用操作

> 交叉引用域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.references.insert` | 在指定字符区间插入书签交叉引用 |

### wps.references.insert

在指定字符区间插入书签交叉引用（REF 域，指向 bookmark_name）。仅支持书签；题注/标题/脚注等类型不支持，会报 400100 参数错误，请改用 bookmarks+hyperlinks 组合。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | **是** | 插入位置起点（0-based） |
| `bookmark_name` | string | 否 | 已有书签的名称，插入书签交叉引用时必填 |
| `caption_label` | string | 否 | 题注标签，书签交叉引用不使用此参数 |
| `end` | number | **是** | 插入位置终点（0-based） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `insert_as_hyperlink` | boolean | 否 | 是否作为超链接插入，默认 true |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `reference_item` | number | 否 | 引用项序号（1-based），默认 1 |
| `reference_kind` | number | 否 | WdReferenceKind，默认 -1（wdContentText） |
| `reference_type` | string | **是** | 引用类型，仅支持 bookmark；其余枚举值（编号项/标题/脚注/尾注）不支持 |
| `separate_numbers` | boolean | 否 | 是否用分隔符分离编号与文本 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档插入
kdocs-cli wps.references.insert '{"file_id":"<FILE_ID>","begin":1,"bookmark_name":"ProjectSummary","end":10,"insert_as_hyperlink":true,"reference_item":1,"reference_kind":6,"reference_type":"bookmark","separate_numbers":true}'
```

**出参示例**

```json
{"field":{"code":" REF ProjectSummary \\h ","index":1,"result":"示例内容","type":3}}
```

> 引用目标须为已有书签，bookmark_name 填写该书签名称。

> begin/end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。

