# OLE 对象操作

> OLE 对象域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.ole.query` | 查询内嵌 OLE 对象（列表） |
| `wps.ole.insert` | 在内嵌 OLE 对象后插入文本 |

### wps.ole.query

列出在线文字文档中的内嵌 OLE 对象。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询全部内嵌 OLE 对象
kdocs-cli wps.ole.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{
  "count": 1,
  "items": [
    {
      "index": 1
    }
  ]
}
```

### wps.ole.insert

在在线文字文档的内嵌 OLE 对象后插入文本。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `index` | number | **是** | 内嵌对象序号（1-based，对应 InlineShapes） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `text` | string | **是** | 插入的文本内容 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#在内嵌对象后插入文本
kdocs-cli wps.ole.insert '{"file_id":"<FILE_ID>","index":1,"text":"本季度项目成果详见附件中的验收报告。"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "index": 1
    }
  },
  "begin": 4,
  "end": 22,
  "index": 1
}
```

> index 为 1-based，须先存在内嵌 OLE 对象；可用 wps.ole.query 取真实 index。

