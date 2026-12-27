---
name: kdocs-wps
description: "操作金山文档（WPS 云文档 / Kdocs）在线 Word 文字文档：段落与字符范围读写、查找替换、字体/段落/标题/列表格式、表格/图片/形状/页眉页脚/分节/书签/超链接/批注/修订/目录/水印，以及文档导出。适用于用户提到 .docx、Word、文字文档、正文、批注、修订、页眉页脚等场景。"
---

# 在线文字（wps）（工具路由索引）

本文件包含金山文档 Skill 中在线文字（`wps.*`）命令的操作说明。该类命令面向在线编辑中的文字文档，适合已有文档的内容编辑、导出与原子操作。

**适用范围**：支持在线 Word 文档的段落与字符范围读写、查找替换、字体与段落格式、标题样式、列表编号、表格、图片、形状、页眉页脚、分节版式、书签、超链接、批注、修订、目录、水印及文档导出。

**不适用范围**：文件搜索、通用创建上传、分享、移动及其他组件操作。本文件已含完整 CLI 调用格式与定位规则，执行本域任务无需跳转主 Skill。

部分操作不可逆，调用前必须向用户确认，包括：删除类（delete）、整体清空类（all）等破坏性操作。

---

- 支持将已有在线文字文档导出为 DOCX、PDF、图片或 AP
- 提供结构化命令，对文档进行段落/区间级别的增删改查和格式设置等操作

## `wps.*` 命令调用说明

- **CLI 调用格式**：`kdocs-cli wps.<能力域>.<动词> '<JSON 参数对象>'`（单个位置 JSON，标量/数组/对象都写在里面）
- PowerShell 建议通过管道传入标准 JSON，避免双引号转义问题。bash 用单引号包裹 JSON。
- 文档定位：除创建空白文档 / 纯任务查询外，统一传 `url` / `link_id` / `file_id` **三选一**
- 按下方索引打开对应域文档，查看参数和示例。

### 定位与回填（重要）

- 文本定位按任务选一种方式。字符区间用 `begin+end`（从 0 开始），段落用 `paragraph_index`（从 1 开始），匹配文本用 `target_text`。
- 已知段号、选区或区间时直接使用，位置不明确时再查询定位。
- 连续编辑优先沿用写入结果中的有效区间。

### 写后回读（applied 与须回读域）

- 若返回 `applied`，用 `locator` 核对位置，用 `affected` 核对影响数量。
- 修改页面背景色、目录条目样式或修订状态后，重新查询确认结果。


## 典型用途

| 场景 | 命令入口 |
|------|----------|
| 文档导出 | `wps.export` 拿到下载地址即结束。DOCX 或 PDF 返回 `normal_export` 任务时，用原 `task_id` 和 `format=pdf` 调 `wps.query_export`。AP 查询传 `format=ap`、`task_id` 和新文件的 `file_id` |
| 文档统计 | `wps.texts.query` |
| 读取、修改、插入 | `wps.texts.query`、`wps.texts.update`、`wps.texts.insert` |
| 查找替换、批量整段替换 | `wps.texts.query` → `wps.texts.update` |
| 改字体、字号、颜色或段落格式 | `wps.texts.update` |
| 修改样式定义，影响所有引用段落 | `wps.styles.query` → `wps.styles.update` |
| 给指定段落套用已有样式 | `wps.styles.query` → `wps.styles.apply` |
| 批量调整标题、清除或复制格式 | `wps.texts.query` → `wps.texts.update` |
| 导出前分节、分页 | `wps.sections.query` → `wps.sections.update` 或 `wps.breaks.insert` |

## 结构化文档命令

| 能力域 | 命令 | 域文档 |
|--------|------|--------|
| 文字文档查询与格式 | `wps.texts.query` `wps.texts.update` | [wps.texts.md](references/wps/wps.texts.md) |
| 文字文档插入 | `wps.texts.insert` | [wps.texts.insert.md](references/wps/wps.texts.insert.md) |
| 文字文档删除 | `wps.texts.delete` | [wps.texts.delete.md](references/wps/wps.texts.delete.md) |
| 导出 | `wps.export` `wps.query_export` | [wps.export.md](references/wps/wps.export.md) |
| 书签操作 | `wps.bookmarks.delete` `wps.bookmarks.goto` `wps.bookmarks.insert` `wps.bookmarks.query` `wps.bookmarks.update` | [wps.bookmarks.md](references/wps/wps.bookmarks.md) |
| 分隔符操作 | `wps.breaks.insert` | [wps.breaks.md](references/wps/wps.breaks.md) |
| 题注操作 | `wps.captions.label` `wps.captions.insert` | [wps.captions.md](references/wps/wps.captions.md) |
| 批注操作 | `wps.comments.reply` `wps.comments.query` `wps.comments.insert` `wps.comments.update` `wps.comments.delete` | [wps.comments.md](references/wps/wps.comments.md) |
| 内容控件操作 | `wps.content_controls.query` `wps.content_controls.insert` `wps.content_controls.update` `wps.content_controls.delete` | [wps.content_controls.md](references/wps/wps.content_controls.md) |
| 域操作 | `wps.fields.query` `wps.fields.insert` `wps.fields.update` `wps.fields.delete` | [wps.fields.md](references/wps/wps.fields.md) |
| 脚注尾注操作 | `wps.footnote_endnotes.query` `wps.footnote_endnotes.insert` `wps.footnote_endnotes.update` `wps.footnote_endnotes.delete` | [wps.footnote_endnotes.md](references/wps/wps.footnote_endnotes.md) |
| 公式操作 | `wps.formulas.insert` `wps.formulas.query` | [wps.formulas.md](references/wps/wps.formulas.md) |
| 页眉页脚操作 | `wps.header_footers.query` `wps.header_footers.insert` `wps.header_footers.update` `wps.header_footers.delete` | [wps.header_footers.md](references/wps/wps.header_footers.md) |
| 标题操作 | `wps.headings.query` `wps.headings.insert` `wps.headings.delete` | [wps.headings.md](references/wps/wps.headings.md) |
| 超链接操作 | `wps.hyperlinks.insert` `wps.hyperlinks.query` `wps.hyperlinks.update` `wps.hyperlinks.delete` | [wps.hyperlinks.md](references/wps/wps.hyperlinks.md) |
| 图片操作 | `wps.images.insert` `wps.images.query` `wps.images.update` `wps.images.delete` | [wps.images.md](references/wps/wps.images.md) |
| 索引操作 | `wps.indexes.insert` | [wps.indexes.md](references/wps/wps.indexes.md) |
| 列表操作 | `wps.lists.query` `wps.lists.update` `wps.lists.delete` | [wps.lists.md](references/wps/wps.lists.md) |
| OLE 对象操作 | `wps.ole.query` `wps.ole.insert` | [wps.ole.md](references/wps/wps.ole.md) |
| 文档保护操作 | `wps.protection.query` `wps.protection.update` | [wps.protection.md](references/wps/wps.protection.md) |
| 交叉引用操作 | `wps.references.insert` | [wps.references.md](references/wps/wps.references.md) |
| 修订操作 | `wps.revisions.accept` `wps.revisions.reject` `wps.revisions.query` `wps.revisions.update` | [wps.revisions.md](references/wps/wps.revisions.md) |
| 节操作 | `wps.sections.query` `wps.sections.update` `wps.sections.delete` | [wps.sections.md](references/wps/wps.sections.md) |
| 形状操作 | `wps.shapes.query` `wps.shapes.insert` `wps.shapes.update` `wps.shapes.delete` | [wps.shapes.md](references/wps/wps.shapes.md) |
| 样式操作 | `wps.styles.query` `wps.styles.update` `wps.styles.insert` `wps.styles.delete` `wps.styles.apply` | [wps.styles.md](references/wps/wps.styles.md) |
| 表格操作 | `wps.tables.query` `wps.tables.insert` `wps.tables.update` `wps.tables.delete` | [wps.tables.md](references/wps/wps.tables.md) |
| 目录操作 | `wps.tocs.query` `wps.tocs.insert` `wps.tocs.update` `wps.tocs.delete` | [wps.tocs.md](references/wps/wps.tocs.md) |
| 水印操作 | `wps.watermarks.query` `wps.watermarks.insert` `wps.watermarks.delete` | [wps.watermarks.md](references/wps/wps.watermarks.md) |
| WordML/XML 插入 | `wps.xmls.insert` | [wps.xmls.md](references/wps/wps.xmls.md) |

### 图片类写操作

以下命令需传入**图片在线 URL**。插入本地图片或图片水印时，由主 Skill 安排 `kdocs-drive` 上传图片并取得 `download_url`，将该地址传给 `file_path`。

| 命令 | 顶层参数 | 说明 |
|------|----------|------|
| `wps.watermarks.insert` | `file_path` | 插入图片水印 |
| `wps.shapes.insert` | `file_path` | 插入浮动图片形状（kind=picture） |
| `wps.images.insert` | `file_path` | 插入图片（须为 WPS 托管 URL，公网外链报 500002） |
