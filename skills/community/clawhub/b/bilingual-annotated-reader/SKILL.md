---
name: bilingual-annotated-reader
version: 1.0.2
description: 将外文原版与中译本 EPUB（或双语对照文本）制作为“古籍笺注风”单文件精读 HTML 网页：内置双栏/交错/单语视图、素笺昼读与灯下夜读主题、五类学术笺注与双向高亮联动。纯 Python 3 标准库零依赖，大幅节省 Token。Turn bilingual EPUB chapters into a single-file classical-commentary HTML reader with zero dependencies.
author: ogiksuckie <ogiksuckie@gmail.com>
tags: [reading, bilingual, epub, html, annotation, literature, translation, chinese]
requires:
  bins:
    - python3
allowed-tools:
  - Read
  - Write
  - Bash(python3)
permissions:
  filesystem:
    read:
      - .
    write:
      - .
  network:
    allowed: false
  shell:
    allowed: true
    commands:
      - python3
---

# Bilingual Annotated Reader (`bilingual-annotated-reader`)

将外文名著原版与中文译本的任意章节，制作为**“古籍笺注精读本”**风格的单文件交互式 HTML 网页：
- **视觉与阅读美学**：素笺纸色（昼）与暖灯暗色（夜）双主题；双栏对照 / 逐段交错 / 仅原文 / 仅中文四种版式；小中大字号切换；卷首导读与人物/时代图谱卡片；卷末文学总跋；支持打印/导出 PDF。
- **笺注与交互体验**：点击原文或译文中任意带编号下划线的词句，另一侧语言同步高亮，右侧笺注栏（窄屏则在段下展开）即时定位对应解析，支持按 5 大类别筛选与 `‹` / `›`（或 `[` / `]`）逐条翻阅。
- **极省 Token 且零出错**：`scripts/inspect_epub.py` 直接用 Python 标准库从 EPUB 无损抽取原文与译注；Agent 只需编写紧凑的 `spec.json`（题解、分节、批注、总跋），由 `scripts/build_reader.py` 自动校验并拼装整套 HTML/CSS/JS，绝不浪费输出额度手写网页模板。

## Workflow

所有中间数据文件（`en.json`、`zh.json`、`spec.json`）均应存放在当前工作区下按篇章隔离的子目录中（例如 `./_reader_work/<chapter-slug>/`），避免写入共享临时目录或覆盖并发任务文件；每条命令单独执行，不做链式拼接。

### Step 1: 定位章节并提取原文与原书脚注（严禁手敲）

1. 分别查看两本 EPUB 的目录与内部条目路径：
   ```bash
   python3 scripts/inspect_epub.py --epub original.epub --toc
   ```
   ```bash
   python3 scripts/inspect_epub.py --epub translated.epub --toc
   ```
2. 将原文与译文分别提取到当前篇章的工作子目录中。使用 `--show-notes` 让脚本自动定位原书脚注 `<sup>(N)</sup>` 所在的段落、上下文词句及文末注疏原文：
   ```bash
   python3 scripts/inspect_epub.py --epub original.epub --entry OEBPS/Text/Section0004.xhtml --polish-en --out ./_reader_work/ch02/en.json
   ```
   ```bash
   python3 scripts/inspect_epub.py --epub translated.epub --entry OEBPS/Text/part0005.xhtml --start-id sec002 --end-id sec003 --strip-sup-notes --show-notes --out ./_reader_work/ch02/zh.json
   ```
3. **核对首尾段预览**：脚本会打印 `First [1]` 与 `Last [N]`。如果 `First [1]` 是章节标题本身，补加 `--skip-first 1` 重新提取。

### Step 2: 校验 1:1 段落对齐（不改原字）

确认 `en.json` 与 `zh.json` 的段落数完全一致。
- 若译本将两句短段合并为一段（或将一段拆成两段），仅在当前篇章工作目录的 JSON 中合并或拆分对应段落边界，**绝不允许增删、改写原著或译者文字**。
- 特别是带有原书脚注的段落：**严禁**在译文 JSON 末尾私自拼接 `（原书译注 (1)）` 等原书不存在的字符串！`scripts/build_reader.py` 会直接拦截此类伪造文本。

### Step 3: 编写 `spec.json`（保留古籍笺注审美与学术水准）

在当前篇章工作目录中创建 `spec.json`，完整字段见 [references/spec-schema.md](references/spec-schema.md)。编写时遵循以下美学与内容标准：

1. **卷首题解与图谱卡片（`preface_html` + `preface_cards`）**：
   - 用 2–4 张紧凑的卡片梳理本篇的核心人物关系、时代坐标或文化阵营（如亚文化衣着、空间对照、叙事线索），帮助读者一秒入戏。
2. **叙事分幕（`sections`）**：
   - 用中文大写数字（`壹`、`贰`、`叁`、`肆`、`伍`）划分 3–6 个节奏段落，中文主标题配简洁英文副题。
3. **五类笺注（`annotations`，建议 20–40 条）**：
   - `original_note`（**原书译注**）：锚定在原文真正加注的词句上（同时填写 `en_match` 和 `zh_match`），可选加 `"orig_note": "原注(1)"` 徽标；正文中先用 `【原书译注(1)】` 原样保留译注，再以 `【补释】` 补充背景。
   - `culture`（**科普·时代**）：历史制度、风俗地理、饮食服饰、流行文化典故。
   - `allusion`（**典故·神思**）：神话、宗教、艺术史与文学互文。
   - `translation`（**校勘·译笔**）：逐词比对原文与译文，指出传神妙笔、语域转换、漏译或事实误译（既敢于夸赞，也敢于精准勘误）。
   - `critique`（**细读·文法**）：剖析修辞意象、讽刺张力、叙事节奏与母题呼应。
4. **严格锚定规范**：
   - 每条批注**必须同时提供** `en_match` 与 `zh_match`（各自段落中的精确子串），不得拆散 `<em>...</em>` 或 `<sup>...</sup>` 标签，且同段内多条批注高亮区间不能重叠。
5. **卷末总跋（`afterword_html`）**：
   - 以“结构与色调”、“核心母题拆解”、“译本品评”三节收束全篇。

### Step 4: 生成并校验最终 HTML

单独运行构建脚本生成最终单文件网页：
```bash
python3 scripts/build_reader.py --en ./_reader_work/ch02/en.json --zh ./_reader_work/ch02/zh.json --spec ./_reader_work/ch02/spec.json --out ./篇次_篇名_双语笺注精读.html
```

`scripts/build_reader.py` 会自动完成：
- 段落数 1:1 对齐校验与伪造原注文本拦截；
- `en_match` / `zh_match` 精确命中、非重叠与 `<em>`/`<sup>` 标签平衡校验；
- 符号链接写保护与内嵌 `<script>` 的 JSON 安全转义。
