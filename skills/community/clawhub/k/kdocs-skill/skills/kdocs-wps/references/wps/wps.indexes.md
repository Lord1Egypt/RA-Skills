# 索引操作

> 索引域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.indexes.insert` | 插入索引项 |

### wps.indexes.insert

在在线文字文档指定字符区间插入索引项。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | **是** | 范围起点 |
| `end` | number | **是** | 范围终点 |
| `file_id` | string | url|link_id|file_id | 文件 id |
| `index_entry` | string | **是** | 索引项文本 |
| `link_id` | string | url|link_id|file_id | 分享 id |
| `url` | string | url|link_id|file_id | 文档 URL |

**调用示例**

```bash
#字符区间插入索引项
kdocs-cli wps.indexes.insert '{"file_id":"<FILE_ID>","begin":1,"end":74,"index_entry":"项目验收"}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {
      "begin": 1,
      "end": 74
    }
  },
  "begin": 1,
  "end": 74
}
```

> 须在未保护文档上对有效区间插入 XE 索引项域；保护未解除时必失败。

> 成功时 data 可能返回 begin/end（插入后的实际区间，0 也是合法值）。没有这两个键表示服务未提供区间，不要把缺省当成插入失败。

> index_entry 为索引中显示的文字，不是 index 序号参数。

> begin/end 为 0-based，且 begin>0；插入后会增加 fields 列表项。

> 索引项写入后生成隐藏的 XE 域，正文中该词的可见文本会消失，属于正常现象。

> 索引项存储在隐藏的 XE 域中，type=4，code 形如 ` XE "索引项文本" `。可见文本中找不到该词不代表插入失败，切勿据此重复插入。

> begin/end 可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。

