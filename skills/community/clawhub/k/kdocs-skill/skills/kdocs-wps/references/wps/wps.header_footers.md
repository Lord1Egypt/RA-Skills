# 页眉页脚操作

> 页眉页脚域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.header_footers.query` | 查询页眉页脚（内容/对齐） |
| `wps.header_footers.insert` | 插入页码（纯数字/自定义文字包裹） |
| `wps.header_footers.update` | 设置页眉页脚（内容/字体/对齐/页码格式/开关/形状/全量） |
| `wps.header_footers.delete` | 删除页眉/页脚 |

### wps.header_footers.query

part=header 查页眉，part=footer 查页脚。默认读取文字。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alignment` | string | 否 | 查页眉对齐方式时传 center，返回文档当前值 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `header_footer_type` | number | 否 | 页眉页脚类型：1=主（默认）、2=首页、3=偶数页 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `part` | string | **是** | 页眉或页脚：header=页眉，footer=页脚 |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#查询页眉内容
kdocs-cli wps.header_footers.query '{"file_id":"<FILE_ID>","part":"header"}'
#查询页脚内容
kdocs-cli wps.header_footers.query '{"file_id":"<FILE_ID>","part":"footer","section_index":1}'
#读回页眉对齐
kdocs-cli wps.header_footers.query '{"file_id":"<FILE_ID>","part":"header","alignment":"center"}'
```

**出参示例**

```json
{"header_content":"1\r\r"}
```

> header_footer_type：1=主（默认）、2=首页、3=偶数页；section_index 从 1 开始。

> 查询页眉对齐时读取 header_alignment，取值为 left、center、right、justify 或 distribute。

> 页眉对齐（header_alignment）可直接 query 回读验证；页脚对齐（footer_alignment）不支持回读（400100 unsupported property），只能以 update 写侧回执为准。写后读内容可用本命令回读。


### wps.header_footers.insert

在在线文字文档页眉或页脚插入页码。part=header 插到页眉、part=footer 插到页脚；不传 text_prefix/text_suffix 插入纯数字页码，传 text_prefix/text_suffix 插入自定义文字包裹的页码（如「第 X 页」），可配 alignment 对齐与 replace 是否先清空原内容。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alignment` | string | 否 | 页码对齐方式，传字符串枚举名：left（左对齐）/ center（居中）/ right（右对齐）/ justify（两端对齐）/ distribute（分散对齐） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `header_footer_type` | number | 否 | 页眉页脚类型：1=主（默认）、2=首页、3=偶数页 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `part` | string | **是** | 页眉或页脚：header=页眉，footer=页脚 |
| `replace` | boolean | 否 | 是否先清空原页眉/页脚再插入（默认 true；false=保留原内容追加） |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `text_prefix` | string | 否 | 页码前缀文字，如「第」；纯数字页码不传或传空字符串 |
| `text_suffix` | string | 否 | 页码后缀文字，如「页」；纯数字页码不传或传空字符串 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#页脚插入居中纯数字页码
kdocs-cli wps.header_footers.insert '{"file_id":"<FILE_ID>","part":"footer","alignment":"center"}'
#页眉插入「第 X 页」右对齐页码
kdocs-cli wps.header_footers.insert '{"file_id":"<FILE_ID>","part":"header","text_prefix":"第","text_suffix":"页","alignment":"right"}'
#首页页脚插入页码（保留原内容追加）
kdocs-cli wps.header_footers.insert '{"file_id":"<FILE_ID>","part":"footer","header_footer_type":2,"replace":false}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 纯数字页码不传 text_prefix/text_suffix；text_prefix/text_suffix 传空字符串同样按纯数字处理。

> 页码右对齐可直接传 alignment=right。核对内容时须区分页眉和页脚（part）。

> 空页眉/页脚可直接插入；replace 缺省 true 会先清空原内容，需保留原内容追加时传 replace=false。

> header_footer_type：1=主（默认）、2=首页、3=偶数页；section_index 从 1 开始。

> 本命令插入页码，不设置罗马数字等页码格式。


### wps.header_footers.update

用 part 指定页眉或页脚。内容、字体、对齐可在一次调用中同时设置。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `alignment` | string | 否 | 段落对齐方式，传字符串枚举名：left（左对齐）/ center（居中）/ right（右对齐）/ justify（两端对齐）/ distribute（分散对齐） |
| `content` | string | 否 | 页眉/页脚文本内容 |
| `different_odd_even` | boolean | 否 | 设置奇偶页不同时传 true，并用 enabled 开关 |
| `enabled` | boolean | 否 | 首页不同开关（different_first）：true 开启、false 关闭 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_previous` | boolean | 否 | true 时设置页眉/页脚链接到上一节（与 part 配合使用；第一节无上一节） |
| `font_style` | object | 否 | 字体样式对象，支持多属性合并写（font_name/font_size/bold/italic/underline/color_index 等） |
| `full_data` | object | 否 | 页眉页脚一次全量：{content?, font_style?:{font_name,font_size}, alignment?(left/center/right/justify/distribute), different_odd_even?, different_first?, is_header?(缺省 true=页眉)} |
| `header_footer_type` | number | 否 | 页眉页脚类型：1=主（默认）、2=首页、3=偶数页 |
| `key` | string | 否 | 字体属性名（通常只需传 font_style） |
| `kind` | string | 否 | 页码位置：header=页眉页码 / footer=页脚页码；与 page_number 同时传入 |
| `left` | string | 否 | 页眉或页脚形状的左边距，传入时设置形状对齐 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `page_number` | boolean | 否 | 传 true 时按 kind 设置页眉/页脚页码，可带 alignment/header_footer_type/section_index |
| `part` | string | **是** | 页眉或页脚：header=页眉，footer=页脚（使用 full_data 时除外，页眉页脚由 full_data.is_header 决定） |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |
| `value` | string | 否 | 已有页码的格式值，如 "1" 表示大写罗马数字。须传 header_footer_type 和 section_index，不与 font_style 或 left 同传。 |

**调用示例**

```bash
#设置页眉内容并加粗字体
kdocs-cli wps.header_footers.update '{"file_id":"<FILE_ID>","part":"header","content":"季度项目报告","font_style":{"bold":true},"section_index":1}'
#设置页脚对齐
kdocs-cli wps.header_footers.update '{"file_id":"<FILE_ID>","part":"footer","alignment":"center"}'
#页眉一次全量设置
kdocs-cli wps.header_footers.update '{"file_id":"<FILE_ID>","part":"header","full_data":{"content":"页眉示例","alignment":"center","is_header":true}}'
```

**出参示例**

```json
{"applied":{"locator":{}}}
```

> 字体用 font_style 多属性合并写（font_name/font_size/bold/italic/underline/color_index 等）；空 font_style 且无 key/value 返回显式报错（400100）。

> font_style.font_size 只接受数字磅值（float64），不收中文号名：小五=9、九号=9、小四=12、三号=16。这与 texts.update 的 font.size 不同（后者接受中文号名）。

> 页眉对齐可通过 header_alignment 回读验证。页脚对齐不支持回读，以本命令写入回执为准。

> value 只按页码格式分支处理（须先插页码，删除页眉/页脚后会报 page number not found）；设置页码格式（value）时须同时传 header_footer_type（如 1=主）和 section_index（如 1），否则报 500002；勿与 font_style、left 同时传。

> enabled 设置首页不同；link_previous=true 设置链接前一节。


### wps.header_footers.delete

删除在线文字文档页眉或页脚。part=header 删除页眉、part=footer 删除页脚（内容与页码一并去除）。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `header_footer_type` | number | 否 | 页眉页脚类型：1=主（默认）、2=首页、3=偶数页 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `part` | string | **是** | 页眉或页脚：header=页眉，footer=页脚 |
| `section_index` | number | 否 | 节索引，从 1 开始 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#删除页眉
kdocs-cli wps.header_footers.delete '{"file_id":"<FILE_ID>","part":"header","section_index":1}'
#删除页脚
kdocs-cli wps.header_footers.delete '{"file_id":"<FILE_ID>","part":"footer"}'
```

**出参示例**

```json
{"applied":{"locator":{"section_index":1}}}
```

> 删除页眉或页脚会一并删除页码。没有页码时设置页码格式会报 page number not found。

> 删除后应核对相同 part、header_footer_type、section_index 对应的内容是否为空。


- section_index 指定节，header_footer_type 指定类型（1=主、2=首页、3=偶数页）。
- part=header 指定页眉，part=footer 指定页脚。插入页码用 wps.header_footers.insert；通过 update 设置页码时，另传 page_number=true 和与 part 一致的 kind。
- delete 移除指定页眉或页脚（含页码），修改内容用 update。
