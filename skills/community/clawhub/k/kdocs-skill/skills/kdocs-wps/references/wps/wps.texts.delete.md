# 文字文档删除

> WPS 文字文档中与段落、字符区间相关的文本格式与内容操作。

| 命令 | 功能 |
|------|------|
| `wps.texts.delete` | 删除文本（清空全文/清除段落制表位） |

### wps.texts.delete

删除在线文字文档文本。传 paragraph_index 清除该段落的制表位设置；不传参数时清空整篇文档文本内容。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始；传入时清除该段落制表位，不传时清空整篇文档文本 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#清空整篇文档文本
kdocs-cli wps.texts.delete '{"file_id":"<FILE_ID>"}'
#清除段落制表位
kdocs-cli wps.texts.delete '{"file_id":"<FILE_ID>","paragraph_index":1}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 不传 paragraph_index 时清空整篇文档文本，调用前必须向用户确认。

> 不支持按字符区间删除部分文本。

> 清除段落制表位（paragraph_index 分支）只移除该段的制表位设置，不删除段落文本。

