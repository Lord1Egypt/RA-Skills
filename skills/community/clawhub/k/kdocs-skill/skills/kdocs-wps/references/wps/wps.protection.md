# 文档保护操作

> 文档保护域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.protection.query` | 查询文档保护状态 |
| `wps.protection.update` | 设置编辑限制（开启/取消） |

### wps.protection.query

查询在线文字文档的编辑限制状态（WdProtectionType）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询保护状态
kdocs-cli wps.protection.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{"protect_type":"revisions"}
```

> protect_type 的 0-3 回读为语义名 revisions/comments/forms/reading，-1 保持原值。

> protect_type 为 -1 表示未保护；是否处于保护态可按 protect_type !== -1 判断。


### wps.protection.update

设置在线文字文档的编辑限制。传 protect_type 开启对应类型的编辑限制（revisions=仅修订，comments=仅批注，forms=仅窗体域，reading=只读；语义名见参数表）；不传 protect_type 时取消编辑限制。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `password` | string | 否 | 保护密码；设置过密码后取消限制时必填，且须与开启时一致 |
| `protect_type` | string | 否 | 保护类型：revisions（仅修订）/comments（仅批注）/forms（仅窗体域）/reading（只读）；开启限制时必填 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#开启仅批注保护
kdocs-cli wps.protection.update '{"file_id":"<FILE_ID>","protect_type":"comments"}'
#开启只读保护（带密码）
kdocs-cli wps.protection.update '{"file_id":"<FILE_ID>","protect_type":"reading","password":"<PASSWORD>"}'
#取消编辑限制
kdocs-cli wps.protection.update '{"file_id":"<FILE_ID>","password":"<PASSWORD>"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "protect_type": "comments"
}
```

> 开启保护后文档处于保护态，后续 fields/indexes/多数 insert 会失败。

> 取消限制的 password 必须与开启时一致；未保护文档上取消通常仍返回成功。

> 文档保护可能限制域和索引的插入。不传 protect_type 表示取消限制，须获得授权。

> 字体、高亮等字符格式写入报 500002 而内容、对齐和行距写入正常时，可能是文档保护限制了格式修改。


- update 传 protect_type 开启对应编辑限制（revisions/comments/forms/reading）；不传 protect_type 取消限制；password 可选。
