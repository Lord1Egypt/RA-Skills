# 飞书 CLI 读取与回填

本文件仅在 小题 XT MCP 鉴权通过后使用。以下读取命令已核对本地 lark-cli 帮助；执行环境版本变化时先查对应 `--help`。不依赖浏览器或飞书 MCP 读取。

## 身份与定位

先检查 `lark-cli --version` 与 `lark-cli auth status --json --verify`，使用用户身份读取用户表格。CLI 未安装/未配置时只说明缺少的前置项，不改走网页抓表。认证问题按环境可用的 lark-shared Skill 处理；缺权限按实际返回申请最小 scope，不能把飞书权限失败当作小题 Key 失败。不要展示密钥或保存临时授权链接。

`/sheets/`、`/spreadsheets/` 走 Sheets，`/base/` 走 Base。`/wiki/` 需通过 CLI 解析实际对象类型，不把 wiki token 直接当 spreadsheet/base token。目标若是文档而非表格，说明类型并请用户给表格链接。

以下占位符必须替换为实际输入/上次返回值；执行器优先用参数数组传参，避免链接或表名被当成 shell 命令。

## Sheets 电子表格

```bash
lark-cli sheets +workbook-info --url '<飞书表格URL>' --as user --format json
lark-cli sheets +csv-get --url '<飞书表格URL>' --sheet-id '<返回的sheet_id>' --range 'A1:Z50' --as user --format json
lark-cli sheets +cells-get --url '<飞书表格URL>' --sheet-id '<返回的sheet_id>' --range 'C2:C50' --include value,formula --as user --format json
```

1. 先看实际子表列表、行列维度、隐藏信息；URL 指定的 sheet 优先。不要猜 Sheet1。
2. 示例范围只用于表头预览，根据实际维度调整；表头可能不在第一行，不固定链接列为 C。
3. `+csv-get` 返回 `data.annotated_csv`，保留 `[row=N]` 真实行号。CSV 有引号/逗号/换行时用 CSV 解析器，不能按换行或逗号简单拆分。
4. CSV 显示文字可能丢失超链接。对链接列使用 `+cells-get --include value,formula` 读取实际目标和公式；检查返回的数据类型，不假设固定 rich text 键。非字面量公式若无法取得目标则标记待确认，不执行公式中的任意代码。
5. 分块读到用户指定范围或实际数据末尾。范围可含空白间隔，不能遇到首个空行就结束；检查输出截断、文件转存、`has_more` 等提示，缩小范围并接续读取，记录读过的区间。不得把命令输出上限当作表格末尾。
6. 默认不跳过隐藏行；若用户只要求筛选后的范围，明确用实际视图/范围读取，无法确认可见集合时询问。源单元格有合并时记录锚点及合并范围，不擅自向每个合并行填充链接。

## Base 多维表格

```bash
lark-cli base +url-resolve --url '<飞书多维表格URL>' --as user --format json
lark-cli base +table-list --base-token '<返回的base_token>' --as user --format json
lark-cli base +field-list --base-token '<base_token>' --table-id '<table_id>' --as user --format json
lark-cli base +record-list --base-token '<base_token>' --table-id '<table_id>' --limit 100 --offset 0 --as user --format json
```

URL 指定 table/view 或用户指定视图时沿用对应 ID；记录读取加 `--view-id '<view_id>'`。不能把用户给的筛选视图扩大成全表。读取超链接字段真实 URL，文本字段提取作品 URL，保留 `record_id`、`field_id`，不要用显示行号替代稳定记录 ID。

依据实际分页返回递增 `--offset`（按已读记录数），读完目标记录；不能虚构 page_token 参数。表/字段目录也可能分页。分页过程中检测重复 record_id 与异常重复页，出现不一致则报告覆盖不完整。

## 仅在用户要求回填时

读取当前表头/字段类型和目标单元格，确定赞、评、藏、转、采集时间、状态、错误原因等落点。明确说明即将写入的表/列，已有授权不重复问。缺少目标列时在用户“回填采集数据”的范围内新增结果列，避免覆盖原链接、业务备注、公式和人工数据。

执行前查实际写入帮助：Sheets 用 `lark-cli sheets +cells-set --help`（必要时 `--print-schema --flag-name cells`），Base 用 `lark-cli base +record-batch-update --help` 并按本地 lark-base 的 cell-value 规范构造。不得凭记忆猜写入 JSON。大 payload 使用命令支持的 stdin 方式；不把任意网页文本拼进 shell。

写前重新核对来源位置的链接未改变；变更或排序导致位置失配则暂停对应项，重新定位。一个源单元格有多个作品时不能把最后一条覆盖前几条：使用独立结果表或明确的多行结果落点。

失败/未返回指标不覆盖原有效数字；通过状态和本次时间注明未更新。重复来源分别回填但不重复抓取。写入按小批次执行并记录成功范围；超时先回读，避免盲目重复追加。

写后用读取命令回读所有写入范围/记录，核对链接关联、数值、时间与状态。CLI 成功通常为 `ok=true` 或退出码 0，而非顶层 `code=0`；业务层也需检查。回读不一致时标记“回填待确认”。遇到 CLI 自身确认闸门按其要求处理，不自动跳过。
