# 样式操作

> 样式域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.styles.query` | 查询样式列表 |
| `wps.styles.update` | 更新样式（套用/修改定义） |
| `wps.styles.insert` | 新建样式定义 |
| `wps.styles.delete` | 删除样式定义 |
| `wps.styles.apply` | 套用样式到段落或区间 |

### wps.styles.query

查询在线文字文档样式列表，返回全部样式（名称、类型、是否内置）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询样式列表
kdocs-cli wps.styles.query '{"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{
  "count": 2,
  "styles": [
    {
      "built_in": true,
      "name": "正文",
      "type": "paragraph",
      "type_value": 1
    },
    {
      "built_in": false,
      "name": "项目摘要正文",
      "type": "paragraph",
      "type_value": 1
    }
  ]
}
```

> 自定义样式 built_in=false；样式名套用/修改/删除均以本列表返回的 name 为准。


### wps.styles.update

更新在线文字文档样式。传 paragraph_index 或 begin+end 套用已有样式到指定段落或字符区间；传 style_type（搭配字体、对齐等属性）修改样式定义，套用该样式的段落同步生效。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alignment` | string | 否 | 段落对齐（修改定义时使用）：left（左对齐）/ center（居中）/ right（右对齐）/ justify（两端对齐）/ distribute（分散对齐） |
| `begin` | number | 否 | 字符区间起点（0-based，按区间套用时必填，与 end 一起使用） |
| `bold` | boolean | 否 | 是否加粗（修改定义时使用） |
| `color` | string | 否 | 样式字体颜色，#RRGGBB 十六进制颜色字符串，例如 #1F4E79；样式级生效，套用该样式的段落同步跟随 |
| `end` | number | 否 | 字符区间终点（按区间套用时必填） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font_name` | string | 否 | 字体名称（修改定义时使用） |
| `font_size` | number | 否 | 字号（修改定义时使用） |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始（按段落套用时使用） |
| `style_name` | string | **是** | 样式名称；可用 wps.styles.query 确认 |
| `style_type` | number | 否 | 修改样式定义时填写样式类型 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#按段落套用样式
kdocs-cli wps.styles.update '{"file_id":"<FILE_ID>","paragraph_index":1,"style_name":"项目摘要正文"}'
#按区间套用样式
kdocs-cli wps.styles.update '{"begin":1,"end":74,"file_id":"<FILE_ID>","style_name":"项目摘要正文"}'
#修改样式定义
kdocs-cli wps.styles.update '{"alignment":"center","bold":true,"color":"#1F4E79","file_id":"<FILE_ID>","font_size":12,"style_name":"项目摘要正文","style_type":1}'
```

**出参示例**

```json
{"applied":{"locator":{"paragraph_index":1}}}
```

> 段落索引 paragraph_index 为 1-based；begin/end 为 0-based 字符区间，可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。

> 套用的样式须已存在，可用 wps.styles.query 确认名称。

> 修改定义对样式级生效，套用该样式的段落同步跟随；color 用 #RRGGBB；alignment 传字符串枚举名。


### wps.styles.insert

在在线文字文档中插入样式定义。style_name 必填；style_type 可省略（默认 1，段落样式）；font_name/font_size/bold/color 可省略，沿用样式默认。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `bold` | boolean | 否 | 是否加粗 |
| `color` | string | 否 | 样式字体颜色，#RRGGBB 十六进制颜色字符串，例如 #1F4E79；样式级生效，套用该样式的段落同步跟随 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font_name` | string | 否 | 字体名称 |
| `font_size` | number | 否 | 字号 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `style_name` | string | **是** | 样式名称；与已有样式重名时按原工具行为处理，可用 wps.styles.query 预先确认 |
| `style_type` | number | 否 | 样式类型，缺省 1（段落样式） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#新建样式定义
kdocs-cli wps.styles.insert '{"bold":true,"color":"#1F4E79","file_id":"<FILE_ID>","font_name":"Arial","font_size":12,"style_name":"项目摘要标题","style_type":1}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 本命令创建样式定义，不负责将样式套用到段落或区间。


### wps.styles.delete

删除在线文字文档样式定义，按样式名删除。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `style_name` | string | **是** | 样式名称；可用 wps.styles.query 确认 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除样式定义
kdocs-cli wps.styles.delete '{"file_id":"<FILE_ID>","style_name":"项目摘要正文"}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 删除按样式名；删除后套用该样式的段落外观回落，样式不可恢复。


### wps.styles.apply

将已有样式套用到段落或字符区间（样式名来自 wps.styles.query）。样式定义的修改用 wps.styles.update。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 区间起点（0-based；与 paragraph_index 二选一） |
| `end` | number | 否 | 区间终点（0-based，不含） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `name` | string | **是** | 样式名（来自 wps.styles.query 的 items[].name） |
| `paragraph_index` | number | 否 | 段落索引（1-based；可数组批量） |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#套用标题样式
kdocs-cli wps.styles.apply '{"file_id":"<FILE_ID>","name":"标题 1","paragraph_index":3}'
```

**出参示例**

```json
{"applied":{"locator":{"name":"标题 1","paragraph_index":3}}}
```

- 修改样式定义会影响所有引用该样式的段落。
- 仅修改指定段落的字体或格式用 wps.texts.update；套用已有样式用 wps.styles.apply 的 name，样式名从 wps.styles.query 获取。
- 修改样式定义用 wps.styles.update 的 style_name 和 style_type。
