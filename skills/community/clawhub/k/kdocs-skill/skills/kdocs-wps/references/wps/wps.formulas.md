# 公式操作

> 公式域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.formulas.insert` | 插入公式（段落/区间） |
| `wps.formulas.query` | 查询公式列表 |

### wps.formulas.insert

在指定位置插入 OMath 公式（可继续编辑的原生公式对象，非图片）。落点 paragraph_index 或 begin+end（0-based）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点（0-based） |
| `display_type` | string | 否 | inline（缺省）/ display |
| `end` | number | 否 | 区间终点（0-based，不含） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引（1-based） |
| `text` | string | 否 | 公式内容（LaTeX/OMath 文本） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#在段落插入求和公式
kdocs-cli wps.formulas.insert '{"file_id":"<FILE_ID>","paragraph_index":3,"text":"\\sum_{i=1}^{n} x_i"}'
```

**出参示例**

```json
{"applied":{"locator":{"paragraph_index":3}},"index":1}
```

> 双击可进入公式编辑态。


### wps.formulas.query

查询在线文字文档的 OMath 公式列表（含类型、所在段落与区间）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询全部公式
kdocs-cli wps.formulas.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{"count":1,"items":[{"begin":4,"end":7,"index":1,"paragraph_index":2,"text":"x+y","type":0}]}
```

> 公式 index 可回填后续操作。

