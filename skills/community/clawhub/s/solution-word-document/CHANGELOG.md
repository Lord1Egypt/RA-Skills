# 解决方案Word文档技能更新日志

## [1.1.1] - 2026-12-02

### 修复
- **文档作者字段彻底置空**：SKILL.md 的「文档属性」章节声明「删除文档作者信息（`dc:creator` 和 `lastModifiedBy` 留空）」，但 `createSolutionDocument` 此前只设置了 `title` 与 `description`，未显式设置 `creator` / `lastModifiedBy`，docx 库会自动写入 `Un-named`，导致文档属性中出现非预期作者。现两个字段一并设置为传入的 `author`（默认空串），生成结果中不再出现任何作者标签。
- **修复手动构建时目录整段丢失**：SKILL.md 的示例写作 `createTableOfContents({...})`，但该函数返回的是**段落数组**，未展开时数组会被当成单个段落塞进 `sections`，导致目录（含三类分项标题、条目、页码）全部不输出。示例已改为 `...createTableOfContents({...})` 并加注说明。`createItSolution()` 便捷函数内部本就正确使用了 `...tocSections`，不受此影响。

### 新增
- **新增 `scripts/extract_toc_pages.py`**：SKILL.md 描述了「生成 → 渲染 PDF → 取页码 → 注入」三阶段流程，但此前缺少第 2 阶段的实现，使用者需自行编写。现提供配套脚本：从 docx 的 `word/document.xml` 读取 `w:bookmarkStart` 的 `w:name` 及锚定文本，逐页提取 PDF 文本，以页脚「第 1 页 / 共」判定正文起始页，定位每个标题/题注的正文页码，输出 `{书签ID: 页码}` JSON。
- **新增「依赖说明」表格**：列出 `docx`（Node）、`pypdf`（Python）、LibreOffice 三项依赖的用途与获取方式。

### 变更
- **页码流程说明由两阶段改为三阶段**：补写第 2 阶段的可执行命令（`soffice --headless --convert-to pdf` 与 `extract_toc_pages.py` 调用方式），并说明文本归一化策略与 `SECTIONPAGES` 域在 LibreOffice 下显示为空的渲染器差异。
- **依赖说明适配轻量分发包**：依赖章节改为「技能目录通常自带 `node_modules/`；若缺失（如分发包剔除了依赖），在技能根目录执行 `npm install`」，兼容内置依赖与剔除依赖两种分发形态。
- **路径约定统一为相对路径**：SKILL.md 中的 `<SKILL_DIR>/scripts/...` 占位符改为 `./scripts/create_it_solution.js`，与国央企技能一致，便于直接复制使用。

## [1.1.0] - 2026-12-02

### 变更
- **静态页码机制**：目录页码改为直接写死为静态文本，打开文档即可见，不提示更新域、不依赖任何查看器的域渲染能力。正文页码自 1 起算，与正文页脚「第N页」同源。
- **跨平台化**：SKILL.md 中所有 `require` 示例由本机绝对路径改为相对技能目录的路径占位符，脚本内不含任何绝对路径或特定平台目录名。

## [1.0.0] - 2026-07-29

### 初始版本
- 基于国央企 Word 文档规范封装 IT 集成企业解决方案文档生成能力，覆盖封面、目录、项目概述、需求分析、技术方案设计、系统架构、实施方案、项目管理、培训方案、售后服务与验收方案等章节模块。
- 提供 `createItSolution()` 便捷函数与 `createCoverPage()`、`createTableOfContents()`、`createSolutionTable()` 等细粒度构建函数。
