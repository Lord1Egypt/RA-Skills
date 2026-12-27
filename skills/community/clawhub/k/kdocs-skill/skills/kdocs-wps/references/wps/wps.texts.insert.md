# 文字文档插入

> WPS 文字文档中与段落、字符区间相关的文本格式与内容操作。

| 命令 | 功能 |
|------|------|
| `wps.texts.insert` | 插入文本（原文前后、段落、区间、文末或新标题） |

### wps.texts.insert

已知唯一原文，用 target_text 和 position 在其前后插入。传 paragraph_index 和 position 在指定段落首尾插入，另传 is_br=true 新建独立段落。传 begin 和 end 在字符区间插入。默认在文档末尾插入文本。传 heading_level 插入标题段落，传 tab_position 给段落设置制表位。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `target_text` | string | 否 | 唯一匹配的原文，配合 position 在其前或后插入。已知位置用 begin=end。 |
| `begin` | number | 否 | 区间插入起点（0-based 字符偏移，与 wps.texts.query 搜索返回的 ranges 一致） |
| `end` | number | 否 | 区间插入终点（0-based 字符偏移，不含该字符） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `heading_level` | number | 否 | 标题级别；传入时插入标题段落（与 text 同时传入为标题文本） |
| `is_br` | boolean | 否 | 按段插入时传 true 新建独立段落，默认行内插入。文档末尾插入时控制是否换行。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 目标段落索引，从 1 开始。按段插入文本时须同时传 position。 |
| `position` | string | 否 | 按原文或段落插入时必填，before 表示插在目标前，after 表示插在目标后。 |
| `tab_alignment` | string | 否 | 制表位对齐方式（配合 tab_position） |
| `tab_leader` | string | 否 | 制表位前导符（配合 tab_position） |
| `tab_position` | number | 否 | 制表位位置；传入时给指定段落设置制表位 |
| `text` | string | 否 | 待插入文本，支持纯回车符（\r 或 \r\n），不支持其他纯空白文本 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#在唯一的“项目背景”后插入说明
kdocs-cli wps.texts.insert '{"file_id":"<FILE_ID>","target_text":"项目背景","position":"after","text":"（修订版）"}'
#在第 1 段后新增独立段落
kdocs-cli wps.texts.insert '{"file_id":"<FILE_ID>","paragraph_index":1,"position":"after","is_br":true,"text":"项目介绍"}'
#文档末尾插入文本
kdocs-cli wps.texts.insert '{"file_id":"<FILE_ID>","text":"本季度已完成项目验收，进入交付阶段。"}'
#指定区间插入
kdocs-cli wps.texts.insert '{"begin":1,"end":10,"file_id":"<FILE_ID>","text":"项目进度说明"}'
#插入标题段落
kdocs-cli wps.texts.insert '{"file_id":"<FILE_ID>","heading_level":1,"text":"第三季度项目进度和下一阶段工作计划"}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 区间插入时 end 须≥begin。begin=end 时在该位置插入文本，begin<end 且区间有内容时会替换原文。

> 段落插入须传 position（before/after）与 paragraph_index。

> 按段插入独立段落时传 is_br=true，无需手动补回车。区间插入时可在 text 中使用 \r 分段。

> 传 heading_level 在文档中插入新标题段落；将已有段落设为标题用 wps.texts.update（heading_level+paragraph_index）。

