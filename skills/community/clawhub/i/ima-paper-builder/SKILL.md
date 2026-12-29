---
name: ima-paper-builder
description: 从 ima 知识库（如"湖南-高考-数学"）的教辅资料中逐题摘录某一数学专题（如三角函数与解三角形、数列、立体几何等）的全部题目，生成"原卷 + 解析卷"双份可打印试卷（HTML 与 Word/.docx，公式为原生格式），并附整理说明（来源清单、去重明细、未收录原因）。当用户要求"从 ima 知识库摘录 XX 专题题目""整理成原卷和解析卷""做一份 XX 专项练习卷"时使用本 skill。 This skill should be used when the user asks to extract exercises from an ima knowledge base and compile them into printable practice papers with answer keys.
agent_created: true
---

# IMA 知识库 → 专题试卷生成器

## Overview

从 ima 知识库的教辅资料中逐题摘录指定专题的全部题目，产出四件交付物：

1. **原卷**（HTML + DOCX）——只有题目，供打印作答
2. **解析卷**（HTML + DOCX）——题号与原卷一一对应，附【答案】【解析】
3. **整理说明.md**——来源清单、去重明细、未收录题目及原因、质量提示

核心原则：**逐字照抄、原文存档可溯源、全量交叉验证、缺损题如实排除**。

## 工作目录约定

在当前 workspace 下新建子目录（或用户指定目录）作为 BASE，结构：

```
BASE/
├── paper_config.json   # 可选 {"topic":"三角函数与解三角形","kb_label":"湖南-高考-数学","title_suffix":"高考专项练习"}
├── chapters.json       # 可选 [["章节名", ["文档名(不含.md)",...]], ...]，缺省全部文档归单章
├── raw/                # 每份文档的原文逐字存档（溯源依据）
├── extracted/          # 逐题摘录文件（严格格式，见下）
└── （脚本输出：{topic}_原卷.html/.docx、{topic}_解析卷.html/.docx、整理说明.md、kept.json、dup_report.json）
```

## 摘录文件格式（extracted/*.md，必须严格遵守）

```markdown
# DOC:<文档标题>
## SECTION:<板块/考点名，每换板块写一行>
### Q
[来源] <照抄原题标注，如 2024新课标ⅠT7；没有就写：未标注>
[题干] <逐字照抄，含(1)(2)问和所有条件①②③>
[选项] A. ... | B. ... | C. ... | D. ...（仅选择题；填空/解答题省略此行）
[答案] <照抄；资料未给就写：资料未提供答案>
[解析] <照抄资料解析；资料未给就写：资料未提供解析>
TOTAL: N 题   ← 文件末尾固定行
```

标注约定（脚本靠这些标记自动排除受损题）：
- `[公式缺失]`——原文解析器丢失公式处，照抄原文并加此标记。**误标会让 build 直接排除整题**，确认原文真的缺损才标；仅是 LaTeX 写法不规范的不标
- `[?]`——疑似 OCR 错误，确证后修正加此标记，不确定保留原样加
- `[依赖图形：原文含图]`——图形未随文本保留的题。区分：**数据在图中**（必须配图或排除）vs 图仅为辅助示意（文字数据完整，可正常收录）
- 文末若怀疑截断，加 `[SUSPECT_TRUNCATED]`

## 工作流

### 第 1 步：定位知识库资源

用 ima-mcp 工具（先 ToolSearch 加载 `mcp__ima-mcp__get_knowledge_base_list`、`mcp__ima-mcp__get_knowledge_list`、`mcp__ima-mcp__fetch_media_content`）：

1. `get_knowledge_base_list` 找到目标知识库的 `knowledge_base_id`
2. `get_knowledge_list` 逐层列出文件夹（folder_id）直到定位全部相关文件与 `media_id`
3. **注意穷尽同类资源**，历史教训：除了显眼的"习题 WORD"，还要检查
   - 各小节的「十年真题分类题组」文件——常含习题 WORD 没有的真题（抽查确认后再全量摘）
   - 「教师用书 PDF」——同一本书解析质量通常显著更好（公式完整），优先用它恢复受损题
   - 「精选试卷」「微专题」「专题综合练」等混合卷——只摘专题相关题
   - 同一书的 PDF 版与 WORD 版题目同源，抽样核对后择一即可，在说明中记录理由

### 第 2 步：并行摘录（子代理）

将文档分组，派 general-purpose 子代理并行摘录，每个代理负责 2-6 份文档。子代理提示词模板见 `references/subagent-prompt-templates.md`。要点：

- 每份文档先 fetch 全文**逐字存档到 raw/**，再逐题摘录到 extracted/
- 子代理提示词必须内联全部 media_id 和完整格式规范（子代理看不到本会话）
- 已有 raw 的文档直接让子代理从本地读，不重复联网
- 单份文档内容过长时分段 Write+Edit 追加

### 第 3 步：组卷与验证（脚本，工作目录用绝对路径传入）

```bash
PY=<managed python 3.13 路径>
$PY <skill>/scripts/build_papers.py   "<BASE>"   # 去重+排除受损题 → HTML 原卷/解析卷 + 整理说明 + kept.json
$PY <skill>/scripts/verify_papers.py  "<BASE>"   # 全量交叉验证：每道收录题与 raw 比对
$PY <skill>/scripts/gen_word.py       "<BASE>"   # kept.json → DOCX（pypandoc 缺失时按提示安装）
```

- verify 未命中不一定是错误：LaTeX 表示差异（unicode 上标 ² vs ^2、希腊字母 α vs \alpha 等）会造成误报，未命中项需打印双侧规范化文本人工比对确认
- pypandoc-binary 安装：`python -m pip install pypandoc-binary -i https://pypi.tuna.tsinghua.edu.cn/simple --target "<BASE>\tools\pypandoc"`
- 人工检查 `整理说明.md`，把"覆盖范围边界"占位段补写为真实边界（已覆盖清单 / 未纳入文件及理由 / 受损题去向）

**verify_papers.py 的 alias 映射**：doc 名与 raw 文件名不一致时会报"无对应raw"。把脚本复制到 BASE 改 alias（不要改 skill 本体，alias 是会话特定数据），运行时 `PYTHONPATH=<skill>/scripts python <BASE>/verify_papers_local.py <BASE>`。

### 第 4.5 步：插图（DOCX/HTML）

依赖图形的题须配图后才能交付。流程：

1. 建"卷面题号 → 图文件"映射（用 kept.json 的 source 字段核对，注意摘录来源行可能与实际配图所属题号有出入，以题干内容为准）。
2. DOCX 插图：python-docx 找到 `^\d+\.\s*〔` 题号段，向该题最后一个段落之后插入居中 `add_picture(width=Cm(8.6))`；验证 `w:drawing` 计数 + 逐图"前一段文字"抽查。
3. HTML 插图：在每个 `id="qN"` 的 q div 结束前插入 `<img src="figures/…">`（相对路径，交付时随 figures/ 目录一起打包）。
4. 插图完成后用 Word COM 转 PDF（`doc.SaveAs2(dst, FileFormat=17)`，需 pywin32）。

**解析文本中禁止残留内部路径**（如"figures/B1.png，已精读"），交付前用正则清理后重建。

### 教材整书摘录特殊流程（教材类来源，2026-12 实战验证）

教材与教辅的最大差异：**教材练习题不附官方答案**。附加流程：

1. **抓取**：教材 PDF 大，fetch_media_content 超限后结果自动存为本地 txt（**单行 JSON**），需 `json.load` 取 `content` 字段重新写为多行 md 存 raw/，不要直接用 txt。
2. **定界**：用章节/习题标题行号界定摘录范围（`# 第五章`、`# 习题5.4`、`# 复习参考题5` 等）；给子代理传行号边界，防止误入相邻章。
3. **解答**：摘录完成后派解题代理（每代理 ≤80 题，量大拆分），逐题写【答案】【解析】到独立 solutions/*.sol.md（来源行逐字复制摘录文件的 [来源] 行），再用脚本按来源行合并回 extracted/。合并键要 strip 掉 `### ` 后可能多写的 `[来源] ` 前缀。全部数值题用 sympy/math 验算。
4. **如实标注**：解析卷与整理说明必须注明"答案与解析为按教材方法自行解答并验算，非教材原文"。
5. **读数确证（必做）**：图形题的图象数据（峰谷位置、交点刻度、角度）必须以教材 PDF 真原图放大精读为准，与解析比对；**实战中两次发现解析代理凭解析文本猜图得出错误答案**（三角波峰谷奇偶反、Asin(ωx+φ) 相位错），靠真原图读数修正。确证报告存 figures/读数确证报告.md。
6. 本地找教材电子课本 PDF 优先查 `D:\米赋AI\教材\高中全科电子课本\`。

### 第 4 步：交付

present_files 同时给出原卷、解析卷（docx 优先，用户要 Word 版时给 docx）、整理说明。最终回复必须包含：总题数、去重数、排除数及原因摘要、覆盖来源清单、已知的质量边界（哪些题因原文缺损未收录）。

## 质量红线

- 题干/选项/答案/解析**逐字保留**，禁止改写数学内容、禁止省略条件
- 每份文档原文必须存档 raw/，可随时溯源
- 收录题经 verify 比对 + 人工抽查；缺损题（题干公式缺失、截断）**不进卷**，逐题列入整理说明
- 如实告知边界，不夸大覆盖面

## 附录：配图方案与教材原图裁剪（实战验证）

ima 解析文本不含图，且其内部图片引用（1/parseimages/...）无公开下载通道（多种 URL 实测 404）。配图按"真原图优先、重绘兜底"两级处理：

1. **教材类题目 → 从本地电子课本 PDF 裁剪真原图**（PyMuPDF）：
   - 定位：`get_text('dict')` 取文字行 bbox + `get_drawings()` 取矢量图元（曲线/线段）bbox，据此手工确定每张图的裁剪框；`get_pixmap(matrix=Matrix(3.2,3.2), clip=Rect(...))` 渲染。
   - **页码陷阱**：裁剪用 `doc[page]`（0 基索引）；dump 文字行时极易错位一页，核对内容务必以图元/图注文字为准。
   - 精修：裁出后逐张视觉模型复验；扫描版 PDF 的文字层 bbox 与图注/相邻题文字行重叠**不可信**，用"像素行剖面"（渲染区域后按行算暗像素率，找内容带与空白带）确定图注与下一行文字的精确分界，再收紧 y1/x0。
   - **读数确证**：对函数图象类题目，从 `get_drawings()` 的贝塞尔曲线端点 + 轴刻度标签坐标线性拟合换算数据坐标，可确证最高/最低点、周期、振幅等读数——曾借此发现并修正源卷 3 处凭空读图错误（φ、振幅、星等）。
2. **扫描件教辅/模拟/真题 → 按题干条件重绘示意图**，逐张视觉核对。
3. 插入 docx：python-docx 居中段落 `add_picture(width=Cm(8.6))`，先 `doc.add_paragraph()` 生成再 `anchor.addnext(p._p)`（addprevious）移动到题后。**解析卷文本常被 × 等符号处 run 边界切分**，文本修正的子串替换必须按 run 边界拆分逐段匹配；答案-only 的解析卷（如 B 版）插图需按 (单元,题号) 而非文本匹配。
4. 交付前验证：每卷 `w:drawing` 计数 + 逐图"前一段文字"抽查位置；重建类交付需对比 oMath 公式数守恒。
