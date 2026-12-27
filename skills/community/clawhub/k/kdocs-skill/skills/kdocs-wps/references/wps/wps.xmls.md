# WordML/XML 插入

> WordML/XML 插入域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.xmls.insert` | 按字符区间插入 WordML/OOXML |

### wps.xmls.insert

按字符区间插入 WordML/OOXML 片段。仅支持 wordxml（WordProcessingML）与 ooxml（Office Open XML）格式，不支持其他 XML 类型。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点 |
| `end` | number | 否 | 区间终点 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `xml` | string | **是** | WordML/OOXML 片段，仅支持 wordxml 与 ooxml 格式，其他 XML 类型不支持 |

**调用示例**

```bash
#字符区间插入 XML
kdocs-cli wps.xmls.insert '{"file_id":"<FILE_ID>","begin":1,"end":10,"xml":"<w:p><w:r><w:t>项目进度</w:t></w:r></w:p>"}'
```

**出参示例**

```json
{
  "begin": 1,
  "end": 10
}
```

> begin/end 从 0 开始。核验样式时只查插入文字的字符区间。

