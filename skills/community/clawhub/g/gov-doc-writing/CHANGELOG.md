# 国央企Word文档技能更新日志

## [1.14.0] - 2026-12-02

### 变更
- **依赖说明适配轻量分发包**：SKILL.md 依赖说明改为「技能目录通常自带 `node_modules/`；若缺失（如分发包剔除了依赖），在技能根目录执行 `npm install`」，兼容内置依赖与剔除依赖两种分发形态。
- **新增「依赖说明」表格**：列出 `docx`（Node）与 Node.js 两项依赖的用途与获取方式，与解决方案技能保持一致。
- **新增 `references/CHANGELOG.md`**：变更日志同时保留在 `references/` 目录，便于随技能包分发后查阅。

### 目录结构
- 技能包新增 `references/` 子目录（符合开放平台 `references/` 参考资料约定），内含 CHANGELOG。

## [1.13.3] - 2026-12-02

### 变更
- **改为跨 Claw 通用路径**：SKILL.md 中所有 `require` 示例由硬编码的本机绝对路径统一改为相对技能目录的 `./scripts/create_gov_doc.js`，并新增路径约定与 `docx` 依赖说明。技能内容不再包含任何绝对路径或特定平台目录名，便于在各类 Claw / 技能运行环境中安装使用。

## [1.13.2] - 2026-12-02

### 变更
- **明确二级标题序号规范**：SKILL.md 段落格式表、注意事项及脚本注释统一为「（一）（二）（三）」，明确序号后不加顿号。脚本生成逻辑保持「（一）标题」，并继续兼容清理传入的旧格式「（一）、」；本次不涉及生成行为变更。

## [1.13.0] - 2026-12-01

### 修复
- **文档作者字段彻底置空**：`createDocument` 此前只设置了 `creator`，未显式设置 `lastModifiedBy`，docx 库会自动写入 `Un-named`，导致文档属性中出现非预期作者。现两个字段一并设置为传入的 `author`（默认空串），生成结果中不再出现任何作者标签。

## [1.13.0] - 2026-11-30

### 修复
- **附件序号与附件名称同行显示**：`createAttachmentPages` 此前丢弃传入的附件名称，仅输出"附件1""附件2"，导致附件页缺少名称。现改为输出"附件1  附件名称"（两个空格分隔），名称为空时仅显示序号。SKILL.md 附件独立分页章节同步更新。
- **表格列数自动归一**：`createTable` 此前按各行自身长度渲染单元格，短行会出现末列缺失、表格线断裂。现自动将所有行对齐到一致列数（取各行最大单元格数与 `columnWidths` 长度的较大值），不足的行在末尾补空单元格，列宽数组同步补齐。

### 变更
- **SKILL.md 表格规范补充**：新增"列数自动归一"与"行内各列内容须完整"两条规则，并提示增删列时表头、数据行、`columnWidths` 三者须同步修改。

## [1.12.2] - 2026-07-28

### 修复
- **附件分页标题加粗**：`createAttachmentPages` 生成的"附件1""附件2"……标题文字追加 `bold: true`

## [1.12.1] - 2026-07-28

### 变更
- **新增 `正文无缩进` 样式 + 附件分页标题改用该样式**
  - 新增 `createBodyNoIndentStyle`：方正仿宋小三号、左对齐、无首行缩进、大纲级别一级
  - `createAttachmentPages` 的"附件1""附件2"……标题由内联格式化改为使用 `正文无缩进` 样式
  - 样式在 Word 导航窗格中可见（大纲级别一级），可直接跳转
  - SKILL.md 字体规范表、行间距表、段落格式表、样式名称列表同步新增

## [1.12.0] - 2026-07-28

### 新增
- **首页标题下自动空行**：`createDocument` 自动在首页大标题后插入一行 `正文有缩进` 空段落，无需手动添加
- **附件独立分页功能**：新增 `createAttachmentPages(attachments)` 函数
  - 每个附件独占一页，标题为"附件1""附件2"……（黑体小三号居中加粗）
  - 分页符分隔，标题后留空行供手动插入图片或表格
  - `createGovDocument` 新增 `attachment_pages` 类型支持
  - 导出 `createAttachmentPages`

## [1.11.2] - 2026-07-28

### 修复
- **附件1格式修正**：去除"附件："与"1."之间的多余空格
  - 旧格式：`附件： 1.附件名称`（冒号后有空格）
  - 新格式：`附件：1.附件名称`（冒号后直接跟序号）
  - 涉及函数：`createAttachmentBlock`
  - 同步更新 SKILL.md 附件规范章节及所有示例

## [1.11.1] - 2026-07-28

### 变更
- **附件样式由独立样式改为「正文有缩进」样式**
  - 移除独立的 `createAttachmentStyle` 函数及"附件"样式注册（`paragraphStyles` 中删除）
  - `createAttachmentBlock` 改为全部使用 `正文有缩进` 样式
    - 第一个附件 "附件： 1.xxx" 使用正文默认首行缩进 2 字符
    - 从附件 2 开始覆盖首行缩进为 5 字符（1500 twips），实现 "2." 与 "1." 纵向对齐
    - 只有 1 个附件时保持正文默认 2 字符缩进
  - SKILL.md 中字体规范表、行间距表、段落格式表、样式名称列表均移除"附件"行
  - 附件规范章节更新为使用 `正文有缩进` 样式

## [1.11.0] - 2026-07-28

### 新增
- **新增「附件」样式与 `createAttachmentBlock` 函数**
  - 用途：用于在落款上方添加附件列表（如"附件： 1.xxx"），符合公文/国央企文档规范
  - 新增样式 `createAttachmentStyle`：方正仿宋小三号、左对齐、固定28磅行距、无首行缩进
  - 新增函数 `createAttachmentBlock(attachments)`：根据附件名称数组自动生成多附件段落
    - 第一个附件与"附件："写在同一段："附件： 1.附件名称"（"附件："后接 1 个全角空格）
    - 附件名称后不加任何标点符号
    - 多附件时，每条附件独立成段，序号 "2."、"3." 等与首段 "1." 纵向对齐
    - 附件名称较长需回行时，与本段"附件名称"的首字对齐（通过悬挂缩进实现）
  - `createGovDocument` 新增 `attachment` 类型支持，调用方式：`{ type: 'attachment', attachments: ['名称一', '名称二'] }`
  - 涉及函数：`createAttachmentStyle`（新增）、`createAttachmentBlock`（新增）、`createGovDocument`

### 设计说明
- 是否添加附件应根据文档需求和内容判断：正文引用具体材料、表格、说明、名单等独立内容时添加；自包含内容不引用其他材料时不添加

## [1.7.1] - 2026-05-26

### 修复

- **Bug 7：Word 样式窗格中「正文」（Normal）样式的行距不是28磅固定**
  - 问题：`docDefaults` 中仅设置了 `<w:rPrDefault>`（字体默认值），`<w:pPrDefault/>` 为空，导致 Normal（正文）样式缺少段落的行距定义，Word 样式窗格中显示为默认单倍行距而非固定28磅。
  - 修复：在 `createDocument` 的 `styles.default.document` 中增加 `paragraph` 键，设置 `spacing: { before: 0, after: 0, line: 560, lineRule: "exact" }`。这会填充 `<w:pPrDefault>`，使 Normal 样式自动继承28磅固定行距。
  - 影响函数：`createDocument`

## [1.7.0] - 2026-05-26

### 修复

- **Bug 6：正文及标题中西文字体不稳定，西文未显示 Times New Roman**
  - 问题根因一：`createTextRunsFromSegments` 中 `useDirectFormatting = false` 时，所有 `TextRun` 只写 `text` 字段，不包含任何 `<w:rPr>`，依赖段落样式 `run` 字段的字体继承。Word 对无 rPr 的 TextRun 在中西文混排时字体应用不稳定，导致西文片段（NETCONF、BIN 等）实际使用方正仿宋而非 Times New Roman。
  - 问题根因二：`createDocument` 的 `styles.default.document.run.font` 传入了字符串（`FZFangSong-Z02S`），导致 `docDefaults` 中 `w:ascii` 和 `w:hAnsi` 也被设置为方正仿宋，而非 Times New Roman，进一步加剧了西文字体错误。
  - 修复一：`createTextRunsFromSegments` 改为**始终为每个 TextRun 明确写入字体**：西文片段写 `ascii/hAnsi/cs = Times New Roman`，中文片段写 `eastAsia = 对应中文字体` + `ascii/hAnsi/cs = Times New Roman`。行距、缩进等段落属性仍由段落样式控制。
  - 修复二：`createDocument` 的 `styles.default.document.run.font` 改为对象格式：`{ eastAsia: FZFangSong, ascii: Times New Roman, hAnsi: Times New Roman, cs: Times New Roman }`，修正 `docDefaults` 中西文字体。
  - 废弃 `useDirectFormatting` 参数（保留签名兼容性，不再区分两种模式）。
  - 影响函数：`createTextRunsFromSegments`、`createDocument`

## [1.6.0] - 2026-04-25

### 变更
- **二级标题序号格式调整**：去掉序号后的顿号
  - 旧格式：`（一）、标题内容`
  - 新格式：`（一）标题内容`
  - 涉及函数：`createLevel2Heading`、`createLevel2HeadingSafe`

- **三级标题序号格式调整**：序号后改用点号，去掉顿号
  - 旧格式：`1、标题内容`
  - 新格式：`1.标题内容`
  - 涉及函数：`createLevel3Heading`

- **表格宽度改为自动适应**：改为百分比宽度，自动适应窗口和内容
  - 旧方式：固定 DXA 宽度（按页面内容区域计算）
  - 新方式：`WidthType.PERCENTAGE` 100%（自动铺满可用宽度）
  - 涉及函数：`createTable`

- **双引号自动规范化为中文引号**：所有文本内容中的 ASCII 双引号 `"` 自动替换为配对的中文双引号 `""`
  - 规则：按出现顺序奇偶配对，奇数位→左引号 `"`，偶数位→右引号 `"`
  - 已有的正确中文引号对保持不变，全角引号 `"` `"` 也统一为 `\u201c` `\u201d`
  - 奇数个引号时自动容错闭合为右引号
  - 涉及函数：`normalizeQuotes`（新增）、`createTextRunsFromSegments`、`createTitleParagraph`、`createTable`、`createTableHeaderRow`
  - 覆盖范围：正文、标题（全部层级）、表格单元格、表头行

## [1.5.0] - 2026-04-08

### 修复
- **Bug 5：正文首行缩进只有1字符而非2字符**
  - 问题：所有样式定义（`正文有缩进`、`一级的标题`、`二级的标题`、`三级的标题`）中的首行缩进计算公式错误
  - 错误公式：`Math.round(2 * FONT_SIZES['小三号'] / 2 * 10)` = 300 Twips（仅1字符）
  - 错误原因：`FONT_SIZES['小三号'] = 30`（半磅值 = 15pt），正确换算应为 `15pt × 20twips/pt = 300twips = 1字符`，2字符需要 `600 twips`；而原公式 `/2 * 10 = * 5` 实际只得到1字符
  - 修复公式：`2 * FONT_SIZES['小三号'] * 10` = 600 Twips（正确2字符）
  - 同时修复 `createDocument` 中 `charWidth` 变量的计算，从约150改为正确的300 Twips
  - 影响样式：`正文有缩进`、`一级的标题`、`二级的标题`、`三级的标题`

## [1.4.0] - 2026-04-07

### 新增
- 添加 `createGovDocument(content, outputPath)` 便捷函数，简化文档生成流程
  - 支持通过简单的内容对象定义文档结构
  - 支持类型：title、body、heading1、heading2、heading3、table
  - 自动处理标题序号计数和添加

### 修复
- **Bug 4：Word中显示"由多种样式组成"**
  - 问题：段落中的 `TextRun` 元素包含 `rPr`（直接格式化属性），导致 Word 认为段落同时应用了样式和直接格式化
  - 修复：移除所有 `TextRun` 中的 `rPr` 元素，只保留 `pPr` 中的 `pStyle` 样式引用
  - 影响函数：createTitleParagraph、createBodyParagraph、createLevel1Heading、createLevel2Heading、createLevel3Heading、createTable、createTableHeaderRow

## [1.3.0] - 2026-04-07

### 修复
- **Bug 3：Word中新增内容字体不生效**
  - 问题：样式定义中只使用 `run.font` 设置单一字体，Word 样式系统对于中西文混排需要分别指定中文字体和西文字体
  - 修复：在所有样式定义中将 `run.font` 从字符串改为对象格式
    - `eastAsia`: 对应中文字体（方正仿宋/黑体/楷体/方正小标宋）
    - `ascii`: Times New Roman（西文字体）
    - `hAnsi`: Times New Roman
    - `cs`: Times New Roman

## [1.2.0] - 2026-04-07

### 修复
- **Bug 2：表格中西文字体未正确应用**
  - 问题：表格单元格和表头行中的文本直接使用 `new TextRun` 创建，只指定了中文字体，没有分别处理中西文字符
  - 修复：
    - 修改 `createTable` 函数，使用 `createTextRunsFromSegments` 处理单元格文本
    - 修改 `createTableHeaderRow` 函数，使用 `createTextRunsFromSegments` 处理表头文本

## [1.1.0] - 2026-04-07

### 修复
- **Bug 1：标题序号重复**
  - 问题：一级、二级、三级标题函数在传入序号参数时会自动添加序号前缀，如果调用者已经在text中写了序号，会导致重复（如"一、一、会议议程"）
  - 修复：在 `createLevel1Heading`、`createLevel2Heading`、`createLevel3Heading` 函数中添加序号前缀检测逻辑
    - 检测text是否已包含对应格式的序号前缀
    - 如果已包含正确序号，则不再添加
    - 如果包含其他序号，则替换为正确序号
    - 如果没有序号，则添加序号前缀

## [1.0.0] - 初始版本

### 功能
- 创建符合中国政府及央企规范的Word文档(.docx)
- 支持页面设置（A4纸张、标准边距）
- 支持标准字体规范（方正小标宋、方正仿宋、黑体、楷体）
- 支持标题层级（一级、二级、三级标题）
- 支持表格创建（自动计算列宽、表头样式）
- 支持图片插入
- 支持页码设置
- 提供完整的JavaScript API
