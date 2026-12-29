# Changelog · 琉璃金山桥（liuli-jinshan-bridge）

## v1.0.2 · 2026-12-29
- **高速批量灌入**：新增 `scripts/dbsheet_batch_create.cjs`（HTTPS keep-alive 连接复用、默认 BATCH=40/GAP_MS=80 可调、大批量被拒自动折半 40→20→10→5、严格串行保序、`created_ids` 落盘供逐条回滚），附灌库硬闸四步（灌前总量断言→created=N/N→回读总量→首条 created_id 序号）。
- **真分页全量读取**：`dbsheet_records_list_all.cjs` 修复为按 `data.page_token` 循环翻页＋退避重试＋`--out` 落盘（原版仅拉第一页）。
- **兑现 v1.0.2 预留能力**：`dbsheet_record_update.cjs`（部分字段更新，键 `id`，其余列无损）与 `dbsheet_field_create.cjs`（加列，非幂等）从 `_dev` 正式并入 `scripts/`。
- **凭证路径更正**：SKILL.md/setup.md 更正为工作区持久目录 `/sandbox/workspace/.config/wps-openapi/`（兼容旧 `~/.config/wps-openapi/`），说明本机安全夹加密副本条目名（不含值）。
- **读取层随机损坏口径**：补入字段名 U+FFFD／序号随机归零判据（连续多次同页不一致即读取假象，严禁追补；个别修字段走部分字段 update）。
- **脱敏加固**：去掉两旧脚本硬编码默认 13 位表 ID，改为必传参数；全包 U+FFFD／控制字符／内部资产标识 0 命中。

## v1.0.1 · 2026-11-19
- 增补分发说明（各自独立授权，不共用 refresh_token）；frontmatter name 对齐 slug；能力边界说明（新建表不可 API 化、加列已实测可行）。能力与 v1.0.0 一致。

## v1.0.0 · 2026-11-18
- 首个版本：封装 WPS 金山多维表 user token 读写链路（schema / create / records / batch_delete / refresh 自动续期），分发包不含明文密钥。
