---
name: yuwen-exam-paper-builder
description: "语文阅读/整卷组卷出题：从本地教辅PDF（含扫描版）、用户发来的试卷截图或口头要求中提取记叙文/说明文/议论文/文言文/古诗文等阅读篇目，组装成可打印的原卷+解析卷PDF。特色：扫描版PDF无文本层时逐页视觉转录并做段落编号闭环核对；解析卷带答案速查表+三段式解析（考点推导/解题思路/据题精析）+答题公式；版式支持画线句、加点字着重号、诗歌分行、注释。当用户要求'把某教辅/某单元的阅读弄成卷子''组装试卷方便打印''整理对应的解析卷'时使用。"
always: false
---

# yuwen-exam-paper-builder · 语文组卷（原卷+解析卷）

语文阅读组卷专用 skill。与数学组卷的核心差异：**素材多为扫描版教辅（无文本层）、答案靠对照与编号闭环核对而非程序验算、版式含段落编号/画线句/加点字等语文特有元素**。

## 触发条件

当用户要求：
- "把《XX阅读训练》第X单元的（三测/真题/练习）弄下来，组装成卷子打印"
- "它还有答案册，你整理成对应的解析卷"
- "把这份语文试卷截图整理成练习卷"
- "从XX篇目里选N篇组一份语文阅读卷"

## 工作流总览

按顺序执行 `references/workflow.md` 的 8 个步骤。扫描版 PDF 的转录方法论见 `references/transcription.md`（**最容易返工的部分，务必先读**）。

| 步骤 | 内容 | 工具/文件 |
|---|---|---|
| 1 素材定位 | 读目录页确定目标篇目书页码，反推书页↔PDF页偏移 | `references/transcription.md` §1 |
| 2 视觉转录 | 高清渲染→上下半页切分→逐页转录，新裁剪区域可绕过图片缓存去重 | 同上 §2-3 |
| 3 编号闭环 | **答案册引用的段落编号必须与题册逐段核对**（语文最大坑） | 同上 §4 |
| 4 答案转录 | 转录参考答案+三段式解析，评分标准保留 | 同上 §5 |
| 5 组卷 HTML | 从 `assets/template-yuwen-yuanjuan.html` 和 `template-yuwen-jiexi.html` 复制版式填入内容 | assets/ |
| 6 打印 PDF | `scripts/print_pdf.js`（puppeteer-core + 本机 Chrome/Edge 无头打印） | scripts/ |
| 7 核验 | `scripts/verify_pdf.py`：文本抽查+乱码0+分值闭环+页眉页脚+越界检查 | scripts/ |
| 8 交付 | 归档原卷+解析卷 PDF 与 HTML 源，present_files 交付 | — |

## 硬性红线（违反必返工）

1. **文章与题目必须可溯源**：逐字转录自扫描原页，禁止凭记忆补写正文。易错处（叠词、人名、破折号、圆圈段落号、"只/又"等加点字位置）必须微距裁剪复核。
2. **段落编号必须闭环**：解析里引用"第⑮段"之前，必须确认题册实际分段与答案册编号一致。教辅两段合一、一题跨段的情形很常见，靠"倒数第N段"反向验证。
3. **分值闭环**：各篇大题分数之和 = 篇总分之和 = 卷头总分，三者不一致不许交付。
4. **原卷不留答案**：解析卷与原卷分开两份 PDF，速查表只出现在解析卷。

## 版式要素（assets 模板已内置）

- 卷头紫色渐变 banner（#60238a 主色）+ 篇目分隔条 + 建议用时/分值栏
- 正文段落圆圈编号（①②…㊿、51+），诗歌用楷体独立分行，【注】小字
- 画线句 `class="u"`（红色下划线）、加点字 `class="dot"`（CSS text-emphasis 着重号，`text-emphasis-position: under left`）
- 选择题选项缩进、简答题下附答题横线（每行 25px，小题缩进版 `ansline2`）
- 解析卷：答案速查表 + 每题"原题 → 参考答案（含分步给分）→ 三段式解析 → 答题公式"卡片

## 打印与依赖

- `scripts/print_pdf.js`：puppeteer-core，自动探测 Chrome/Edge 路径（macOS/Windows），`NODE_PATH` 指向有 puppeteer-core 的 node_modules，用法 `node print_pdf.js input.html [output.pdf]`
- 无 puppeteer-core 时兜底：Chrome headless `--print-to-pdf`，参考 scripts 内注释
- `scripts/verify_pdf.py`：pymupdf 核验，用法 `python3 verify_pdf.py a.pdf b.pdf`

## 与数学版 exam-paper-builder 的分工

- 数学/理科（需要 sympy 验算、KaTeX 公式、北京中考三段式结构）→ 数学版 skill
- 语文阅读（扫描版转录、编号闭环、语文版式）→ 本 skill
