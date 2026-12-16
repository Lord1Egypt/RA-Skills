# 飞书／钉钉写表前置与执行

仅当用户要求写表时读取。小题工具中心连接优先；MCP 未通过时不先检测 CLI、不访问目标表。用户只要链接文件时不要求安装任何表格 CLI。

## 采集前检查

先判断目标平台，只检查对应 CLI；两个平台都要求写入才检查两者。

| 目标 | macOS/Linux 安装检查 | 版本、登录检查 |
| --- | --- | --- |
| 飞书电子表格 / Base | `command -v lark-cli` | `lark-cli --version`；`lark-cli auth status --json --verify` |
| 钉钉在线电子表格 / AI表格 | `command -v dws` | `dws --version`；`dws auth status --format json` |

Windows 对应使用 `Get-Command lark-cli` / `Get-Command dws`。命令存在且可正常启动才算已安装；用户口头说装过、只存在 Skill 文件或只有浏览器登录态都不够。安装状态与认证状态分开记录，CLI 已安装不代表有目标表写入权限。

缺失或无法启动时，明确说“要写入飞书需安装 lark-cli”或“要写入钉钉需安装钉钉 CLI dws”，请用户完成安装/修复并登录后再检测。安装入口/命令仅使用该环境的官方 CLI 文档或已安装配套 Skill，不猜 npm 包名、不运行未经确认的安装脚本。

首次认证或缺 scope 时，按该 CLI 的帮助及配套认证流程恢复；不展示/索取 token 或 secret，不重置已有账号。飞书用户授权用明确的最小 scope，钉钉按选定组织/账号登录。恢复后重新检测，不能只凭“装好了/登录了”继续。

用户已要求写表但前置失败时，在首次搜索前说明问题，询问“先修复 CLI 后采集写表，还是先采集并导出文件？”等待用户选择，不能静默降级交付。若用户后续才提出写表，在写入前补做同样检查，复用已采集结果。

CLI 可用后，拿用户给的目标表链接做一次只读定位，确认类型、实际子表/字段和访问情况；写权限以实际权限返回或最终写入结果为准，不把可读当作可写。目标未提供时请用户给链接和目标子表；只有用户明确要求新建时才建新表。钉钉多组织/多账号使用已确认的目标身份，不能自动选列表第一项。

## 飞书：lark-cli

本包为独立 Skill；环境存在 lark-sheets / lark-base / lark-shared 时，执行对应操作前遵循其当前规则。没有这些配套 Skill 时仍可用 CLI 的 `--help` 和 Schema 发现能力，不编造命令。

电子表格只读定位：
```bash
lark-cli sheets +workbook-info --url '<用户表格或wiki链接>' --as user --format json
lark-cli sheets +cells-get --url '<表格URL>' --sheet-id '<返回的sheet_id>' --range '<实际范围>' --include value,formula --as user --format json
```

多维表格只读定位：
```bash
lark-cli base +url-resolve --url '<用户Base或wiki链接>' --as user --format json
lark-cli base +table-list --base-token '<返回的base_token>' --as user --format json
lark-cli base +field-list --base-token '<base_token>' --table-id '<table_id>' --as user --format json
```

`/wiki/` 解析实际对象类型，不把 wiki token 直接当表 token，不猜 Sheet1。读现有链接列时读完有效数据和分页，检查真实超链接目标，用于防止重复追加。

| 目标 | 写入与校验 |
| --- | --- |
| Sheets | `+cells-set` 写明确的空区域；先读 `--help`，需要时 `--print-schema --flag-name cells`。`--cells` 是二维 cell 对象，可用 `--cells -` 从 stdin 输入。链接/标题以文本或 rich_text link 写入；有互动数值时传数字。写后 `+cells-get` 回读实际区域。 |
| Base | `+record-batch-create` 追加，先查 `--help` 与字段类型。当前输入 `--json` 为 `{"create_records":[{"<真实字段名>":"<值>"}]}`，不能把 `--json` 当输出开关；输出用 `--format json`。按真实 URL 字段类型写入。保存返回 record ID，用对应查询命令核验本次记录。 |

## 钉钉：dws

环境存在 dws Skill 时先读其链接分流、目标产品与认证规则；不存在时用 CLI 帮助和逐层 Schema。普通业务命令不执行 `schema --all`。

1. 用户给 alidocs URL 时，先查 `dws schema "doc info" --compact` 与 `dws doc info --help`，再 `dws doc info --node '<完整URL>' --format json` 确认实际类型。
2. 在线电子表格 `contentType=ALIDOC, extension=axls` 走 `sheet`；AI表格走 `aitable`。xlsx/xls 等文件不能直接当在线表格写入，需用户明确转换或接受文件交付。
3. 用当前命令查询真实 node/base/table/sheet/field ID；不能从短分享链接猜测 ID。
4. 写入前优先发现适用快捷命令：`dws shortcut list --service sheet --format json` 或 `--service aitable`，读匹配叶子 `--help`。没有匹配 shortcut 时使用下面的原子命令，并先查询 leaf Schema 与 `--help`。

| 目标 | 原子命令及参数要点 |
| --- | --- |
| 在线电子表格 | `dws sheet list` / `dws sheet range read` 读取；`dws sheet range update --node '<node>' --sheet-id '<sheet>' --range '<range>' --values '<二维JSON>' --format json` 写入。链接 cell 可为 `{"type":"text","text":"<真实URL>"}`，不是飞书的 `{"value":...}`。写后 range read 回读。 |
| AI表格 | `dws aitable table get` 取字段；`dws aitable record query` 读取已有记录并翻页；`dws aitable record create --base-id '<base>' --table-id '<table>' --records '<JSON数组>' --format json` 追加。数组项 `{"cells":{"<真实fieldId>":<字段值>}}`；URL 类型字段值为 `{"text":"<显示文本>","link":"<真实URL>"}`，文本字段则写字符串。保存 newRecordIds 并查询验证。 |

原子命令示例必须先通过 `dws schema "sheet range update" --compact` / `dws schema "aitable record create" --compact` 检查 availability、confirmation、约束，再用叶子 help 核对 flags。Schema 缺少 compact 时去掉该选项重查；命令不可用就报告，不绕过到 HTTP 或浏览器。当前一次批次保守不超过30条记录，并服从运行时更低限制。

## 两个平台共用的写入规则

- 用户要求写入即为该目标范围的授权；先告知表名、字段和本次条数，准备好结果后执行，不重复索要同一授权。CLI 明确返回需要确认时，展示具体操作并遵循其门禁，不盲目加 `--yes`。
- 默认按已确认的目标链接列追加新结果，保留已有内容。写前读取目标数据，用笔记 ID/URL 与已有链接去重；搜索得到 N 篇但其中 K 篇已在表中时，只追加 N-K 篇，并分别报告“采集数/已有数/新增数”。除非用户明确要求 N 条全新入库结果，不额外扩大搜索。
- 若要求全新入库 N 条，在筛选计数时排除目标表已有作品，直到得到 N 条新链接或达到停止条件。
- 最小写入内容是笔记链接；现有模板还要求标题、关键词等时按字段映射填写。不擅自新增指标列或覆盖原业务备注/公式。多候选子表或目标列歧义时问清，不猜。
- 分批写，记录已成功的目标行/record ID。超时先回读判断是否已落库，禁止重试整批造成重复。失败时保留本地结果，报告失败批次。
- 写入后回读本次全部链接，核对数量、链接及行/记录映射。读取器可能将数值返回字符串，按字段语义归一化核对，不能将序列化差异误判为写入失败而重复追加。
- 新增行的样式按目标表规则继承；不改已有表的名称、排序和布局。记录本次写入时间和结果，不发送群消息。
