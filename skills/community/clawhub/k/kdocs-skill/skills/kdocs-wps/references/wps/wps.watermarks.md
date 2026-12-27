# 水印操作

> 水印域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.watermarks.query` | 查询文档水印 |
| `wps.watermarks.insert` | 插入水印（文本/斜体/图片） |
| `wps.watermarks.delete` | 删除水印 |

### wps.watermarks.query

查询在线文字文档水印（存在性、文本、斜体等属性读回）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#文档查询
kdocs-cli wps.watermarks.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{
  "count": 1,
  "sections": 1,
  "watermarks": [
    {
      "bold": 0,
      "color": "#C0C0C0",
      "font_name": "宋体",
      "font_size": 48,
      "italic": -1,
      "name": "PowerPlusWaterMarkObject1",
      "rotation": 315,
      "section_index": 1,
      "text": "内部文件",
      "type": "text"
    }
  ]
}
```

> 查询各节页眉中的文字水印和图片水印，按名称 PowerPlusWaterMarkObject* 或 WordPictureWatermark* 识别。

> watermarks[].color 对有效 24 位色值直接返回大写 #RRGGBB，不可映射值原样透传。

> count=0 表示文档当前无水印（含删除后核验）


### wps.watermarks.insert

用 text 插入文字水印，用 file_path 插入图片水印。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `file_path` | string | 否 | 图片在线 URL（图片水印时必填），不能传本地路径。 |
| `italic` | boolean | 否 | 斜体文字水印传 true |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `text` | string | 否 | 水印文本（文本水印时必填） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#插入文本水印
kdocs-cli wps.watermarks.insert '{"file_id":"<FILE_ID>","section_index":1,"text":"内部文件"}'
#插入斜体文本水印
kdocs-cli wps.watermarks.insert '{"file_id":"<FILE_ID>","italic":true,"section_index":1,"text":"内部文件"}'
#插入图片水印
kdocs-cli wps.watermarks.insert '{"file_id":"<FILE_ID>","file_path":"<FILE_PATH>","section_index":1}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "section_index": 1
    }
  },
  "success": true
}
```

> 水印为节页眉中的艺术字或图片形状。italic、bold、rotation 读回值可能为 0，以写入回执为准。

> 图片水印无 text/font 属性；重复插入同一节会叠加水印。


### wps.watermarks.delete

删除在线文字文档水印（全部水印）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除水印
kdocs-cli wps.watermarks.delete '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 删除文档全部水印，不区分节、文本或图片类型。如需保留部分水印，请勿执行。


- wps.watermarks.insert 传 text 插入文字水印（italic 可选），传 file_path 插入图片水印。需要核对现有水印时用 wps.watermarks.query。
