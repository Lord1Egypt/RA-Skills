# Node.js (`docx` + `@deepseek-ai/libreoffice-kit`) 最小调库片段

安装依赖：`npm install docx @deepseek-ai/libreoffice-kit`

## 1. 用 `docx` 生成高可读三线表与层级文档

单位换算速查：`1 pt = 2 half-points (size)`，`1 pt = 20 twips (spacing)`，`1 cm ≈ 567 twips`。

```js
import { writeFile } from "node:fs/promises";
import {
  AlignmentType,
  BorderStyle,
  Document,
  Footer,
  Header,
  LineRuleType,
  Packer,
  PageNumber,
  Paragraph,
  Table,
  TableCell,
  TableLayoutType,
  TableRow,
  TextRun,
  VerticalAlign,
  WidthType,
} from "docx";

const cm = (v) => Math.round(v * 566.929);
const BODY_FONT = { ascii: "Times New Roman", hAnsi: "Times New Roman", cs: "Times New Roman", eastAsia: "SimSun", hint: "eastAsia" };
const HEAD_FONT = { ascii: "Arial", hAnsi: "Arial", cs: "Arial", eastAsia: "SimHei", hint: "eastAsia" };
const NONE_BDR = { style: BorderStyle.NONE, size: 0, color: "auto" };

export function threeLineTable({ headers, rows, widthsCm, aligns }) {
  const colTwips = widthsCm.map(cm);
  const resolvedAligns = aligns ?? headers.map((_, i) => (i === 0 ? AlignmentType.CENTER : AlignmentType.LEFT));

  const headerRow = new TableRow({
    tableHeader: true,
    cantSplit: true,
    children: headers.map((text, idx) =>
      new TableCell({
        width: { size: colTwips[idx], type: WidthType.DXA },
        verticalAlign: VerticalAlign.CENTER,
        margins: { top: 60, bottom: 60, left: 90, right: 90 },
        borders: {
          top: { style: BorderStyle.SINGLE, size: 12, color: "000000" },
          bottom: { style: BorderStyle.SINGLE, size: 8, color: "000000" },
          left: NONE_BDR,
          right: NONE_BDR,
        },
        children: [
          new Paragraph({
            alignment: resolvedAligns[idx],
            keepNext: true,
            spacing: { before: 60, after: 60, line: 240, lineRule: LineRuleType.AUTO },
            children: [new TextRun({ text, font: HEAD_FONT, bold: true, size: 21, color: "000000" })],
          }),
        ],
      })
    ),
  });

  const bodyRows = rows.map((r, rIdx) => {
    const isLast = rIdx === rows.length - 1;
    return new TableRow({
      cantSplit: true,
      children: r.map((val, cIdx) =>
        new TableCell({
          width: { size: colTwips[cIdx], type: WidthType.DXA },
          verticalAlign: VerticalAlign.CENTER,
          margins: { top: 60, bottom: 60, left: 90, right: 90 },
          borders: {
            top: NONE_BDR,
            bottom: isLast ? { style: BorderStyle.SINGLE, size: 12, color: "000000" } : NONE_BDR,
            left: NONE_BDR,
            right: NONE_BDR,
          },
          children: [
            new Paragraph({
              alignment: resolvedAligns[cIdx],
              wordWrap: true,
              spacing: { before: 60, after: 60, line: 240, lineRule: LineRuleType.AUTO },
              children: [new TextRun({ text: String(val), font: BODY_FONT, size: 21, color: "000000" })],
            }),
          ],
        })
      ),
    });
  });

  return new Table({
    layout: TableLayoutType.FIXED,
    alignment: AlignmentType.CENTER,
    columnWidths: colTwips,
    rows: [headerRow, ...bodyRows],
  });
}

export function createReadableDocument({ title, children, compact = false }) {
  return new Document({
    styles: {
      default: {
        document: {
          run: { font: BODY_FONT, size: 24, color: "000000" },
          paragraph: {
            alignment: AlignmentType.JUSTIFIED,
            spacing: { before: 0, after: 0, line: 400, lineRule: LineRuleType.AT_LEAST },
          },
        },
        heading1: {
          run: { font: HEAD_FONT, size: compact ? 29 : 32, color: "000000" },
          paragraph: {
            alignment: compact ? AlignmentType.LEFT : AlignmentType.CENTER,
            keepNext: true,
            spacing: { before: compact ? 320 : 480, after: compact ? 160 : 360 },
          },
        },
        heading2: {
          run: { font: HEAD_FONT, size: compact ? 26 : 28, color: "000000" },
          paragraph: {
            alignment: AlignmentType.LEFT,
            keepNext: true,
            spacing: { before: compact ? 360 : 480, after: 120, line: 400, lineRule: LineRuleType.EXACT },
          },
        },
        heading3: {
          run: { font: HEAD_FONT, size: compact ? 24 : 26, color: "000000" },
          paragraph: {
            alignment: AlignmentType.LEFT,
            keepNext: true,
            spacing: { before: 240, after: 120, line: 400, lineRule: LineRuleType.EXACT },
          },
        },
      },
    },
    sections: [
      {
        properties: {
          titlePage: compact,
          page: {
            size: { width: cm(21.0), height: cm(29.7) },
            margin: compact
              ? { top: cm(2.5), bottom: cm(2.5), left: cm(2.6), right: cm(2.6), header: cm(1.6), footer: cm(1.4) }
              : { top: cm(3.0), bottom: cm(3.0), left: cm(3.0), right: cm(3.0), header: cm(2.2), footer: cm(1.5) },
          },
        },
        headers: {
          default: new Header({
            children: [
              new Paragraph({
                alignment: AlignmentType.CENTER,
                border: { bottom: { style: BorderStyle.SINGLE, size: 6, space: 1, color: "000000" } },
                children: [new TextRun({ text: title, font: BODY_FONT, size: 21 })],
              }),
            ],
          }),
          first: new Header({ children: [] }),
        },
        footers: {
          default: new Footer({
            children: [
              new Paragraph({
                alignment: AlignmentType.CENTER,
                children: [new TextRun({ children: [PageNumber.CURRENT], font: BODY_FONT, size: 21 })],
              }),
            ],
          }),
          first: new Footer({
            children: [
              new Paragraph({
                alignment: AlignmentType.CENTER,
                children: [new TextRun({ children: [PageNumber.CURRENT], font: BODY_FONT, size: 21 })],
              }),
            ],
          }),
        },
        children,
      },
    ],
  });
}

export async function saveDocx(doc, filePath) {
  const buf = await Packer.toBuffer(doc);
  await writeFile(filePath, buf);
}
```

## 2. 用 `@deepseek-ai/libreoffice-kit` 转 PDF 并分页渲染 PNG 质检

### Node.js API 调用

```js
import { resolve } from "node:path";
import { createConverter } from "@deepseek-ai/libreoffice-kit";

const converter = await createConverter({ timeoutMs: 120_000 });
try {
  const pdfRes = await converter.render({
    inputPath: resolve("./output/spec.docx"),
    outputPath: resolve("./output/spec.pdf"),
  });
  console.log("backend:", pdfRes.backend, "missingFonts:", pdfRes.missingFonts);

  const imgRes = await converter.renderImages({
    inputPath: resolve("./output/spec.pdf"),
    outputDir: resolve("./output/spec-pages"),
  });
  console.log("rendered pages:", imgRes.pageCount);
} finally {
  await converter.dispose();
}
```

### CLI 直接调用（`dsoffice`）

注意：输入与输出路径均需传入**绝对路径**，且目标文件事先不能已存在（`libreoffice-kit` 默认独占创建防误覆盖）。

```bash
npx dsoffice convert --input "/abs/path/spec.docx" --output "/abs/path/spec.pdf"
npx dsoffice render --input "/abs/path/spec.pdf" --output-dir "/abs/path/spec-pages" --pages 1-3
```
