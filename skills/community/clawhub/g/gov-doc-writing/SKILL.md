---
name: chinese-gov-word-document
display_name: 国央企Word文档
display_name_en: Chinese Government and SOE Word Document
description: "创建符合中国政府及央企公文排版规范的 Word(.docx)文档，含首页大标题、「一、」「（一）」「1.」三级标题序号体系、附件区块、附件独立分页、右下角落款与页脚页码。当用户要求创建公文、央企报告、规范文书、正式通知等需要中国公文格式的 Word 文档时使用。"
description_zh: "按中国公文与央企报告规范生成 Word 文档：方正小标宋简体标题、方正仿宋简体正文、固定 28 磅行距、2 字符首行缩进，支持附件列表、附件独立分页与右下角落款。"
description_en: "Creates Word (.docx) documents following Chinese government and state-owned enterprise formatting, with FZXiaoBiaoSong titles, FZFangSong body text, exact 28pt line spacing, 2-character first-line indent, attachment lists, separate attachment pages and a right-aligned signature block."
examples_zh:
  - "生成一份关于项目进展的正式报告 Word 文档，含一、二、三级标题和附件列表"
  - "按央企公文格式输出带首页大标题、落款部门和日期的 .docx"
  - "把这份通知排版成规范公文，二级标题用「（一）」「（二）」序号，附件单独分页"
examples_en:
  - "Generate a formal project progress report Word document with level 1-3 headings and an attachment list"
  - "Output a state-owned enterprise style document with a cover title, signing department and date"
  - "Format this notice as a compliant document using the （一）（二） numbering scheme and separate attachment pages"
version: 1.14.0
author: "刘洪亮"
---

# 国央企Work文档创建技能

本技能用于创建符合中国政府及央企规范的Word文档(.docx)，使用Microsoft Word最新格式。

## 文档格式规范

### 页面设置

| 属性 | 值 |
|------|-----|
| 纸张 | A4 |
| 上边距 | 3.7厘米 |
| 下边距 | 3.5厘米 |
| 左边距 | 2.8厘米 |
| 右边距 | 2.6厘米 |
| 页码 | 居中显示，宋体四号 |

### 字体规范

| 样式 | 中文字体 | 西文字体 | 字号 |
|------|----------|----------|------|
| 首页大标题 | 方正小标宋简体 (FZXiaoBiaoSong-B05S) | Times New Roman | 小二号 (18pt) |
| 正文 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小三号 (15pt) |
| 正文无缩进 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小三号 (15pt) |
| 一级标题 | 黑体 | Times New Roman | 小三号 (15pt) |
| 二级标题 | 楷体 | Times New Roman | 小三号 (15pt) |
| 三级标题 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小三号 (15pt) 加粗 |
| 落款-部门 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小三号 (15pt) |
| 落款-日期 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小三号 (15pt) |
| 页码 | 宋体 | - | 四号 (14pt) |
| 表格 | 方正仿宋简体 (FZFangSong-Z02S) | Times New Roman | 小五号 (9pt) |

### 行间距

| 样式 | 行间距 |
|------|--------|
| 首页大标题 | 固定28磅 |
| 正文 | 固定28磅 |
| 正文无缩进 | 固定28磅 |
| 一级标题 | 固定28磅 |
| 二级标题 | 固定28磅 |
| 三级标题 | 固定28磅 |
| 落款-部门 | 固定28磅 |
| 落款-日期 | 固定28磅 |
| 图片 | 单倍行距 |
| 表格 | 单倍行距 |

### 段落格式

| 样式 | 序号格式 | 首行缩进 | 大纲级别 |
|------|----------|----------|----------|
| 正文有缩进 | 无 | 2字符 | - |
| 正文无缩进 | 无 | 0 | 1级 |
| 一级的标题 | 一、二、三、 | 2字符 | 1级 |
| 二级的标题 | （一）（二）（三）（序号后不加顿号） | 2字符 | 2级 |
| 三级的标题 | 1.2.3. | 2字符 | 3级 |
| 落款-部门 | 无 | 无 | - |
| 落款-日期 | 无 | 无 | - |

**二级标题序号规范**：固定输出「（一）标题」「（二）标题」……，序号后**不加顿号**。若传入文本已带旧格式「（一）、」，`createLevel2Heading` / `createLevel2HeadingSafe` 会自动去除顿号。一级标题「一、」与三级标题「1.」的序号规则不变。

## 样式名称

创建文档时，必须使用以下样式名称：

- `首页大标题` - 首页大标题
- `正文有缩进` - 正文段落
- `正文无缩进` - 无缩进正文段落（大纲级别一级，用于附件分页标题等需要出现在导航窗格的段落）
- `一级的标题` - 一级标题
- `二级的标题` - 二级标题
- `三级的标题` - 三级标题
- `图片样式` - 图片
- `表格样式` - 表格
- `落款-部门` - 部门落款（右下对齐）
- `落款-日期` - 日期落款（右下对齐，自动与部门左对齐）
- `页码样式` - 页脚页码

## 使用方法

### 方式一：使用JavaScript脚本创建文档

> **路径约定**：以下示例均使用相对于技能安装目录（即包含 `SKILL.md` 的目录）的路径 `./scripts/create_gov_doc.js`，不依赖任何特定平台、用户目录或安装位置。若从其他目录调用，请按实际位置改写这一处相对路径；不要在脚本中写入绝对路径，也不要写死某一平台的环境目录名。
> **依赖**：核心脚本依赖 `docx`（见技能根目录 `package.json`），会从脚本所在目录向上逐级查找 `node_modules`。技能目录通常自带 `node_modules/`；若当前环境缺失该依赖（部分分发渠道会剔除 `node_modules` 以压缩包体），在技能根目录执行 `npm install` 即可安装，版本由 `package-lock.json` 锁定。

```javascript
const {
  createDocument,
  createTitleParagraph,
  createBodyParagraph,
  createLevel1Heading,
  createLevel2Heading,
  createLevel3Heading,
  createTable,
  createImageParagraph,
  createAttachmentBlock,
  CHINESE_FONTS,
  FONT_SIZES,
  CONTENT_WIDTH,
  Packer,
  BorderStyle,
  WidthType,
  ShadingType,
  VerticalAlign,
  Paragraph,
  TextRun,
  Table,
  TableRow,
  TableCell,
  Footer,
  ImageRun,
} = require('./scripts/create_gov_doc.js');

// 创建文档
const doc = createDocument({
  title: '文档标题',
  sections: [
    // 首页大标题
    createTitleParagraph('这是文档标题'),

    // 一级标题
    createLevel1Heading('第一章', 0),  // 输出: 一、第一章
    createLevel1Heading('第二章', 1),  // 输出: 二、第二章

    // 二级标题
    createLevel2Heading('第一节', 0),  // 输出: （一）第一节
    createLevel2Heading('第二节', 1),  // 输出: （二）第二节

    // 三级标题
    createLevel3Heading('第一点', 0),  // 输出: 1.第一点
    createLevel3Heading('第二点', 1),  // 输出: 2.第二点

    // 正文
    createBodyParagraph('这是正文内容，首行自动缩进2字符。'),

    // 表格
    createTable(
      [
        { children: ['表头1', '表头2', '表头3'] },
        { children: ['内容1', '内容2', '内容3'] },
      ],
      { columnWidths: [2000, 2000, 2000] }
    ),
  ]
});

// 生成文件
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync('output.docx', buffer);
});
```

### 方式二：使用CLI命令

```bash
node scripts/create_gov_doc.js output.docx '{
  "title": "文档标题",
  "body": [
    {"type": "heading1", "text": "第一章", "number": 0},
    {"type": "paragraph", "text": "正文内容"},
    {"type": "table", "rows": [...], "columnWidths": [2000, 2000, 2000]}
  ]
}'
```

## 表格规范

- 表格宽度自动适应窗口（百分比100%），无需手动计算列宽
- 列宽比例通过 `columnWidths` 参数控制（DXA 相对值，实际宽度自动缩放）
- 表头：灰色底 (#D9D9D9)、加粗、居中
- 内容：白色底、居中、小五号 (9pt) 字体
- 边框：单线黑色
- **列数自动归一**：`createTable()` 会自动将所有行的单元格数量对齐到一致（以各行最大单元格数与 `columnWidths` 长度为准），单元格不足的行会在末尾补空单元格。**这可避免短行末列缺失导致的表格线断裂、视觉错位。**
- **行内各列内容须完整**：数据行的每一列都应有实际内容。确为待填写的预留列（如"实际核定值"），建议在列名中明确标注，或填入"（待填）"等占位标识，**避免出现整列为空**。
- 表格数据行数与列数须自行核对：增删列时，表头、各数据行、`columnWidths` 三者必须同步修改。

```javascript
// 表格示例
const border = { style: BorderStyle.SINGLE, size: 1, color: "000000" };
const borders = { top: border, bottom: border, left: border, right: border };

// 表头行
new TableRow({
  tableHeader: true,
  children: [
    new TableCell({
      borders,
      shading: { fill: "D9D9D9", type: ShadingType.CLEAR },
      children: [new Paragraph({ children: [new TextRun({ text: "表头", bold: true })] })]
    })
  ]
});
```

## 落款规范

- 落款（部门名称 + 日期）放文档右下角，与上方正文间隔三行空行
- 两行均右顶格对齐，不加缩进；日期自然向左延伸
- 部门名称使用 `落款-部门` 样式，日期使用 `落款-日期` 样式，均为方正仿宋小三号
- 使用 `createSignatureBlock()` 一键生成

```javascript
const { createSignatureBlock } = require('./scripts/create_gov_doc.js');

// 一键创建落款块（含三行空行 + 部门名称 + 日期）
sections.push(...createSignatureBlock('科技创新部', '2026年6月'));
```

## 附件规范

- **是否添加附件**：落款上方的段落是否包含"附件"列表，应根据文档需求和内容判断
  - 文档正文引用了具体材料、表格、说明、名单等独立内容时，应添加附件列表
  - 文档内容自包含、不引用其他材料时，不必添加附件
- **位置与样式**：附件位于正文之后、落款之前，全部使用 `正文有缩进` 样式（方正仿宋小三号、固定28磅行距）
- **附件名称后不加任何标点符号**（不加句号、顿号、逗号等）
- **格式约定**：
  - 第一个附件写在"附件："段内："附件：1.附件名称"（冒号后直接跟序号，不加空格），使用正文默认首行缩进 2 字符
  - 只有 1 个附件时，段落保持正文默认首行缩进 2 字符
  - 从附件 2 开始，覆盖首行缩进为 5 字符，使序号 "2." 与第一段 "1." 纵向对齐
- 使用 `createAttachmentBlock()` 一键生成

### 单附件示例

```
附件：1.科技创新工作周报表
```

### 多附件示例

```
附件：1.科技创新工作周报表
      2.项目实施情况明细表
      3.下一步工作计划
```

```javascript
const { createAttachmentBlock } = require('./scripts/create_gov_doc.js');

// 单附件
sections.push(...createAttachmentBlock(['科技创新工作周报表']));

// 多附件
sections.push(...createAttachmentBlock([
  '科技创新工作周报表',
  '项目实施情况明细表',
  '下一步工作计划',
]));
```

### 在 createGovDocument 中使用

```javascript
const sections = [
  // ... 正文段落 ...
  // ... 落款 ...
];

// 在正文和落款之间插入附件
sections.push({ type: 'attachment', attachments: ['附件标题一', '附件标题二'] });
```

### 附件独立分页

每个附件可在文档最后（落款之后）独占一页，用于手动插入图片或表格等实际内容。使用 `createAttachmentPages()` 一键生成。

```javascript
const { createAttachmentPages } = require('./scripts/create_gov_doc.js');

// 在落款之后插入附件独立分页
sections.push(...createAttachmentPages(['附件A标题', '附件B标题']));
```

**格式**：分页符 → "附件1  附件A标题"（`正文无缩进` 样式、加粗、大纲一级，出现在 Word 导航窗格）→ `正文有缩进` 空行供插入内容。

**附件序号与附件名称必须同行显示**，即"附件1  附件A标题"中间以两个空格分隔，不得拆分为两行。传入的名称为空时，仅显示"附件1"。

在 `createGovDocument` 中使用：

```javascript
sections.push({ type: 'attachment_pages', attachments: ['附件标题一', '附件标题二'] });
```

## 图片规范

- 行间距：单倍行距
- 对齐：居中
- 样式名称：`图片样式`

## 文档属性

- 删除文档作者（`dc:creator` 和 `lastModifiedBy` 留空或不写入）
- 在创建文档时不要设置 `creator` 属性，或设置为空字符串

## 完整示例

```javascript
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Footer, BorderStyle, WidthType, ShadingType, VerticalAlign,
  PageNumber, ImageRun, AlignmentType, HeadingLevel, LevelFormat,
  createTitleParagraph, createBodyParagraph, createLevel1Heading,
  createLevel2Heading, createLevel3Heading, createTable,
  createImageParagraph, createSignatureBlock, createAttachmentBlock,
  createAttachmentPages,
  createDocument, CHINESE_FONTS, FONT_SIZES,
  CONTENT_WIDTH, PAGE_MARGINS, LINE_SPACING_EXACT_28
} = require('./scripts/create_gov_doc.js');

// 内容构建
const sections = [
  createTitleParagraph('关于XXX工作的报告'),

  createLevel1Heading('一、基本情况', 0),
  createBodyParagraph('这里是正文内容，详细描述基本情况。'),
  createBodyParagraph('继续描述相关内容和细节。'),

  createLevel1Heading('二、主要做法', 1),
  createLevel2Heading('（一）加强组织领导', 0),
  createBodyParagraph('具体做法描述...'),
  createLevel2Heading('（二）完善制度建设', 1),
  createBodyParagraph('制度建设内容...'),

  createLevel1Heading('三、存在问题', 2),
  createBodyParagraph('当前存在以下问题：'),
  createLevel3Heading('问题一', 0),
  createBodyParagraph('问题一的具体描述。'),
  createLevel3Heading('问题二', 1),
  createBodyParagraph('问题二的具体描述。'),

  createLevel1Heading('四、下一步计划', 3),
  createBodyParagraph('针对以上问题，计划采取以下措施...'),

  // 附件列表（位置：正文与落款之间；按需添加）
  ...createAttachmentBlock([
    '科技创新工作周报表',
    '项目实施情况明细表',
    '下一步工作计划',
  ]),

  // 落款（右下对齐，与正文间隔三行空行）
  ...createSignatureBlock('科技创新部', '2026年6月'),

  // 附件独立分页（每个附件独占一页，供插入图片/表格）
  ...createAttachmentPages([
    '科技创新工作周报表',
    '项目实施情况明细表',
    '下一步工作计划',
  ]),
];

// 创建文档（不设置作者）
const doc = createDocument({
  title: '关于XXX工作的报告',
  sections
});

// 生成并保存
Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync('report.docx', buffer);
  console.log('文档已生成: report.docx');
});
```

## 注意事项

1. **字号转换**：Word中的"号"转换为半磅值（如小三号=30，小二号=36，四号=28，小五号=18）
2. **行间距固定28磅**：line值设置为560（28 × 20），lineRule设置为"exact"
3. **首行缩进**：使用 `indent: { firstLine: charWidth * 2 }`，字符宽度约等于字号的一半
4. **页码**：仅在页脚居中显示，使用宋体四号
5. **不要封面**：文档从首页大标题开始，不创建封面页
6. **文档作者**：不设置或留空
7. **双引号自动规范化**：所有文本内容中的 ASCII 双引号 `"` 会自动替换为配对的中文双引号 `""`（`\u201c`/`\u201d`），无需手动转换
8. **中西文字体分段写入**：`createTextRunsFromSegments` 对每个 TextRun 均明确写入字体（西文：Times New Roman；中文：对应中文字体 + Times New Roman）。**不要**使用 `useDirectFormatting: false` 模式（已废弃），始终明确写字体以保证 Word 渲染稳定。
9. **docDefaults 字体**：`createDocument` 的 `styles.default.document.run.font` 必须使用对象格式（`{ eastAsia, ascii, hAnsi, cs }`），不能传字符串，否则 `docDefaults` 中 ascii/hAnsi 会被设为中文字体导致西文渲染错误。
10. **pPrDefault 行距**：`createDocument` 的 `styles.default.document.paragraph` 必须设置 `spacing: { before: 0, after: 0, line: 560, lineRule: "exact" }`，确保 `pPrDefault` 不为空。这使 Normal（正文）样式在 Word 样式窗格中显示正确的28磅固定行距。无需额外定义 Normal 样式，各自定义样式通过 `basedOn: "Normal"` 继承后自行覆盖 spacing。
11. **二级标题序号**：固定为「（一）」「（二）」「（三）」……，序号后不加顿号；传入「（一）、」等旧格式时脚本会自动去除顿号，不要在调用方手工补顿号。

## 相关文件

- `scripts/create_gov_doc.js` - 核心创建函数库
- `package.json` / `package-lock.json` - 依赖声明与锁定文件（`npm install` 使用）
- `references/CHANGELOG.md` - 版本更新记录

## 依赖说明

| 依赖 | 用途 | 获取方式 |
|------|------|----------|
| `docx`（Node） | 生成 .docx | 技能目录通常自带 `node_modules/`；若缺失（如分发包剔除了依赖），在技能根目录执行 `npm install` |
| Node.js | 运行脚本 | 需已安装（建议使用 LTS 版本） |
