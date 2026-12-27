# 列表操作

> 列表域相关操作。

| 命令 | 功能 |
|------|------|
| `wps.lists.query` | 查询列表块或段落编号 |
| `wps.lists.update` | 更新列表（套用模板/编号样式/自定义符号/重新编号/区间设置） |
| `wps.lists.delete` | 移除列表格式（指定区间） |

### wps.lists.query

不传 paragraph_index 时查看 blocks。连续列表段落为一块，按出现顺序编号。指定段落时查看 list_info。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `block` | number | 否 | 按列表块序号读取块内每段的编号及层级，返回 items。不与 paragraph_index 合用。 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `limit` | number | 否 | 列表块和段号数组默认返回全部。指定 block 或分页时每页默认 50 条，最多 200 条。 |
| `offset` | number | 否 | 从 0 开始跳过的条数。列表见 blocks。返回 next_offset 时将其传给 offset 续查，否则结束。 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始；传数组可批量查询各段列表信息 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#比较两段的编号和层级
kdocs-cli wps.lists.query '{"file_id":"<FILE_ID>","paragraph_index":[1,2]}'
```

**出参示例**

```json
# 批量查询段落编号（不分页）
[{"paragraph_index":1,"list_info":{"list_level_number":1,"list_string":"1."}},{"paragraph_index":2,"list_info":{"list_level_number":2,"list_string":"1.1."}}]

# 批量查询段落编号（limit=1）
{"items":[{"paragraph_index":1,"list_info":{"list_level_number":1,"list_string":"1."}}],"total":2,"has_more":true,"next_offset":1}
```

> 段落查询返回 list_info：paragraph_index、list_type（如 1=无序/2=编号/3=大纲）、list_type_name、list_level_number、list_string；非列表段落返回空。

> 按段落查询时传 paragraph_index，不支持用字符区间定位。

> 默认只读查询列表块。连续的列表段落组成一块，遇到非列表段落时分块。

> 优先按 list_type_name 判断类型（wdListNoNumbering 无列表、wdListBullet 项目符号、wdListSimpleNumbering 简单编号），结合 list_level_number 和 list_string 核对层级及前缀。


### wps.lists.update

连续段落统一编号用 begin 和 end。跳段、分级或逐段控制续编用 items。修改已有编号样式用 paragraph_index 和 number_format。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | 否 | 字符区间起点（0-based）；与 end 一起使用（区间设置/大纲多级列表时必填） |
| `bullet_font_name` | string | 否 | 项目符号字体；传空字符串时也使用默认值 |
| `bullet_symbol` | string | 否 | 项目符号；传时设置自定义项目符号 |
| `end` | number | 否 | 字符区间终点；与 begin 一起使用（区间设置/大纲多级列表时必填） |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `font_name` | string | 否 | 字体名；与 number_format 一起传入时设置列表字体（作用于对应段落） |
| `gallery_type` | string | 否 | 列表类型。bullet 为无序，number 为编号，outline 为大纲。传 items 时默认 outline，其他情况默认 bullet。 |
| `is_continue` | boolean | 否 | 是否继续前一列表 |
| `items` | array | 否 | 段落列表，每项 {paragraph_index, level(1-9), is_continue?}；传时跨段续编同一列表 |
| `level` | number | 否 | 列表级别 1-9，缺省 1 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `list_block` | number | 否 | 列表块编号，从 wps.lists.query 的 blocks 取。设置编号样式时以 paragraph_index 确定目标列表。 |
| `number_format` | string | 否 | 编号格式，如 "%1、"；使用 level_style 时默认自动按层级生成 x.y.z. 样式 |
| `number_style` | number | 否 | 编号样式 NumberStyle 数字值：1=大写罗马 I/II/III，2=小写罗马 i/ii/iii，3=大写字母 A/B/C，4=小写字母 a/b/c，5=英文序数 1st/2nd，6=英文基数 One/Two，7=英文序数词 First/Second，8=阿拉伯 1/2/3，39=中文数字 一/二/三；须传正整数，不可省略；须与 number_format 同传，单独传 number_style 不生效；仅对 paragraph_index 指向的段落所属列表首段生效，非首段写入成功但样式不变 |
| `paragraph_index` | number | 否 | 段落索引，从 1 开始（段落设置/编号样式/自定义符号/重新编号时使用） |
| `restart` | boolean | 否 | true 时在 paragraph_index 处重新开始列表编号 |
| `template_index` | number | 否 | 库内模板索引，从 1 起，缺省 1；gallery_type=outline（大纲库）时 template_index=5 对应阿拉伯数字多级编号（1./1.1./1.1.1）；t1-t4 为中文/章节/罗马等其他样式 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#连续段落统一使用一级编号
kdocs-cli wps.lists.update '{"file_id":"<FILE_ID>","begin":0,"end":222,"gallery_type":"number","level":1}'
#跨段续编同一列表
kdocs-cli wps.lists.update '{"file_id":"<FILE_ID>","gallery_type":"bullet","items":[{"paragraph_index":1,"level":1},{"paragraph_index":2,"level":1,"is_continue":true}],"template_index":1}'
#设置中文编号格式
kdocs-cli wps.lists.update '{"file_id":"<FILE_ID>","level":1,"number_format":"%1、","number_style":39,"paragraph_index":1}'
#按标题层级生成 1、1.1、1.1.1 编号
kdocs-cli wps.lists.update '{"begin":1,"end":12,"file_id":"<FILE_ID>","gallery_type":"outline","template_index":5}'
```

**出参示例**

```json
{
  "applied": {
    "locator": {}
  },
  "results": [
    {
      "list_level": 1,
      "list_string": "•",
      "paragraph_index": 1
    },
    {
      "list_level": 1,
      "list_string": "•",
      "paragraph_index": 2
    }
  ]
}
```

> 目标段落连续且统一使用一级编号时，即使跨多个已有列表块，也优先按区间设置（gallery_type=number，level=1），不传 items。begin 取首段的 range_begin，end 取末段的 range_end。

> 需要跳过中间段落、设置不同层级或逐段控制续编时，用 items 按编号顺序一次传入同一列表的全部目标段落。跨块续编时不要分块调用，也不传 list_block；连续编号不会合并原有列表块。items[].is_continue 首项默认不续接，后续项默认续接，可按项覆盖。

> 各列表块独立编号（每块从 1 开始）时，每次 items 只传一个列表块的段落。

> begin/end 为 0-based 字符区间；区间不传 gallery_type 时先移除原列表再应用大纲模板（固定 gallery=3）；需要按区间设置指定列表库时传 gallery_type。

> 需要阿拉伯数字多级编号（1./1.1./1.1.1）时传 gallery_type=outline（大纲库）且 template_index=5，即可一次按标题层级生成多级编号。

> list_block 仅作列表块定位标记，不决定编号样式的生效范围；编号样式仅对 paragraph_index 指向段落所属列表的首段生效，非首段写入成功但样式不变。list_string 表示实际显示的编号或项目符号，不能据此判断段落正文是否已修改。

> 需要一级为大写罗马数字且编号连续的多级列表时，使用 items 一次传入全部目标段落，指定 gallery_type=outline、template_index=1。一级大写罗马数字样式使用 number_format="%1、"、number_style=1，样式仅对 paragraph_index 所属列表的首段生效。

> 设置成功但 list_info 缺失时不要重复设置。以同一段落的实际编号或符号为准，如与请求不符须说明差异。

> restart 分支无独立业务参数，以 restart=true 选择；重复调用会按请求再次设置重编号起点。


### wps.lists.delete

移除在线文字文档指定字符区间的列表格式（列表属性还原为无列表）。begin/end 必填。

**入参**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `begin` | number | **是** | 字符区间起点（0-based） |
| `end` | number | **是** | 字符区间终点 |
| `file_id` | string | url|link_id|file_id | 文件 id；与 url、link_id 三选一 |
| `link_id` | string | url|link_id|file_id | 分享 id；与 url、file_id 三选一 |
| `url` | string | url|link_id|file_id | 文档 URL；与 link_id、file_id 三选一 |

**调用示例**

```bash
#移除区间列表格式
kdocs-cli wps.lists.delete '{"begin":1,"end":12,"file_id":"<FILE_ID>"}'
```

**出参示例**

```json
{"applied":{"locator":{"begin":1,"end":12}}}
```

> begin/end 为 0-based 字符区间；可由 wps.texts.query 的 find_text 返回 items[].begin/end 回填。

> 移除前须确认目标列表范围。恢复列表格式需要重新套用列表模板。


- 按文字定位列表时，用 wps.texts.query 的 find_text 取得 paragraph_index 或 begin 和 end。
