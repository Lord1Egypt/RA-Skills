---
name: liuli-jinshan-bridge
slug: liuli-jinshan-bridge
displayName: 琉璃金山桥 · WPS 多维表格读写
summary: 直接读写金山文档 / WPS 多维表格（WPS 开放平台 dbsheet API，user token 链路）：读表结构、增删查记录、部分字段更新、加列、高速批量写入、token 自动续期；分发包不含任何凭据。
license: MIT
version: 1.0.2
description: >-
  直接读写金山文档 / WPS 多维表格（通过 WPS 开放平台 dbsheet API，user token 授权链路）。
  当用户提到金山文档、WPS 多维表、kdocs、多维表格、"把数据写进金山/那张表"、"读一下多维表/某张表的记录"、
  "新增/查询表格行"、或粘贴 kdocs.cn 链接要求读写其内容时触发。
  即使用户没说"API""接口"，只要意图是对金山/WPS 多维表格做读取或写入，也应使用本技能。
  注意：本技能不负责把文件存到 139 移动云盘（那是「云盘文件管理」），只针对金山文档/WPS 多维表。
metadata:
  openclaw:
    emoji: 🌉
---

# 琉璃金山桥 · 金山文档多维表读写桥

把 WPS 开放平台「企业自建应用 + user token」链路封装成可直接调用的读写能力：一句对话，即可对指定多维表读取结构 / 新增记录。

## 前置条件（首次一次性配置，详见 references/setup.md）
本技能**不内置任何密钥**。凭证优先在工作区持久目录 `/sandbox/workspace/.config/wps-openapi/`（权限 700，沙箱重置不清；兼容旧 `~/.config/wps-openapi/`）：
- `client_id`（应用 AppID）
- `client_secret`（应用 AppSecret，带外注入，切勿入对话/信箱/日志）
- `refresh_token`（user OAuth 授权后获得，365 天长效；过期需重走一次授权）

本机安全夹 `/sandbox/workspace/.vault/` 另存 `wps_client_secret` / `wps_access_token` / `wps_refresh_token` 加密副本（只记条目名，值不回显）。脚本会在 access_token 临期时用 refresh_token **自动续期并滚动更新**，因此日常使用一般无需再交互授权。

## 能力与调用

所有脚本在 `scripts/` 下，凭证按 `WPS_OPENAPI_DIR` → `/sandbox/workspace/.config/wps-openapi/` → 兼容旧 `~/.config/wps-openapi/` 顺序读取，输出**绝不打印 token/secret 明文**。

### 1. 读取表结构（schema：拿到 sheet_id 与字段）
```bash
node scripts/dbsheet_schema.cjs <file_id>
```
输出该多维表的子表（sheet）与字段（field）概要，供后续写记录定位 `sheet_id` / 字段名。

### 2. 新增一条记录
```bash
node scripts/dbsheet_record_create.cjs <file_id> <sheet_id> '<主字段名>' '<值>'
```
在指定子表写一行（最小可用：单个主字段）。成功返回 record id。

### 3. 高速批量新增（keep-alive + 折半重试 + 保序）
```bash
[BATCH=40] [GAP_MS=80] node scripts/dbsheet_batch_create.cjs <file_id> <sheet_id> <rows.json> <ids_out.json>
```
`rows.json` 为记录对象数组（每项即 `fields_value` 内的字段字典）；HTTPS keep-alive 连接复用，默认 40 条/批、80ms 间隔，大批量被拒自动折半（40→20→10→5），**严格串行保序号连续**；`ids_out.json` 落 `created_ids` 供逐条回滚。灌前须断言目标表总量，灌后断言 `created=N/N、fail=0`、回读总量与首条 `created_id` 序号。

### 4. 全量分页读取（真翻页）
```bash
node scripts/dbsheet_records_list_all.cjs <file_id> <sheet_id> [--out all.json] [--quiet]
```
按 `data.page_token` 循环翻页至记录数 `< page_size` 或无游标；`--out` 落盘 JSON。

### 5. 仅刷新 / 查看 token 健康
```bash
node scripts/wps_auth.cjs --selftest
```
强制用 refresh 换一次新 token 并校验可用（不落明文）。

### 6. 部分字段更新（只改目标列，其余列无损）
```bash
node scripts/dbsheet_record_update.cjs <file_id> <sheet_id> <record_id> '{"字段名":"新值"}'
```
键是 `id` 不是 `record_id`；读取层字段名乱码时切勿整条 update，用本命令只碰目标列。

### 7. 新增字段（加列，非幂等）
```bash
node scripts/dbsheet_field_create.cjs <file_id> <sheet_id> '<列名>' [类型枚举]
```
`SingleLineText` 会被服务端映射为 `MultiLineText`（非失败）；重复调用会重复建列，先查 schema。

> `file_id` 取自 kdocs 链接（`https://www.kdocs.cn/l/<id>` 或分享详情中的数字 file_id）；具体以 schema 接口回包为准。

## 典型工作流
1. 用户给一个多维表 / kdocs 链接要读写；
2. 先 `dbsheet_schema.cjs` 读结构，确认 sheet_id 与字段名；
3. 再 `dbsheet_record_create.cjs` 写一行（或按需求扩展批量/查询）；
4. 把真实 HTTP 状态与 record id 回执用户。

## 关键技术约束（务必知悉，见 references/setup.md 详解）
- **user token 路线**：操作个人空间多维表，app token 会因缺文件级 scope 报 403；必须走 user OAuth。
- **redirect_uri 必须与后台授权时完全一致**（含末尾斜杠），否则 code 换 token 失败。
- **refresh 轮换**：每次刷新会使旧 refresh 失效，脚本已自动落新值；多端共用同一把 refresh 须约定单一持有方轮换。
- **写记录非幂等**：全成全败；多端并发写同一表须错开时间。
- **读取层随机损坏（重要）**：`records` 列表接口返回的中文字段名可能被随机截断成 U+FFFD，`序号` 等字段也可能随机读成 0/空。判据＝**连续多次拉同一页结果不一致即读取假象，非数据真坏**；严禁追着补数据（越修越乱）。对平以写入端 `created=N/N` ＋ schema `records_count` 总量精确吻合为唯一可信口径；个别确需部分修字段时用 `records/update` 只传 `{id, fields_value:{目标字段}}`（部分合并，其余列无损），绝不对字段名乱码的整条做 update。
- **本应用未开启接口签名**：调用只需 `Authorization: Bearer <token>`，无需 KSO-1 签名头。

## 安全红线（不可破）
- AppSecret / access_token / refresh_token / 授权 code 的**明文**一律：不入对话、不入信箱、不入代码、不入日志、**不打进技能分发包**。
- 凭证仅存活于 `~/.config/wps-openapi/` 600 文件；带外获取的密钥邮件"即用即焚"。
