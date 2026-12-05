---
name: tsinghua-thesis-style
description: 基于清华大学论文模板（ThuWordThesis）提炼的高可读 Word（DOCX）与 PDF 排版技能。附紧凑、标准、论文三档及清华本/研原版在线高清预览图与 PDF 样张，内置源仓库完整 YAML 格式规则表与一键生成脚本（本地生成 5 套中文 DOCX 母版），支持调用 Python（python-docx）或 Node.js（docx + @deepseek-ai/libreoffice-kit）产出清晰易读的方案书、输入输出规格书、报告与论文；不用于花哨海报、单页填空合同套打或 PPT 演示文稿。
license: CC-BY-NC-4.0
---

# 清华大学论文风格排版模板（Tsinghua Thesis Style）

基于 [fatalerror-i/ThuWordThesis](https://github.com/fatalerror-i/ThuWordThesis) 提炼的高可读 Word（DOCX）与 PDF 排版规范。核心目标是**结构清晰、易扫读**，不限定是否为学术论文，通用于技术方案、输入输出规格书、商业方案、调研报告及学术/学位论文。

## 包内资产与在线预览分工

1. **在线高清版式预览与完整 PDF 样张**：
   - **紧凑模式（1~5 页简报/输入输出清单）**：[完整 PDF 样张](https://www.quietphoenix.top/upload/thu-style-compact.pdf) ｜ [单页版式预览图](https://www.quietphoenix.top/upload/thu-style-compact-preview-grid.webp)
   - **标准模式（6+ 页方案书/白皮书）**：[完整 PDF 样张](https://www.quietphoenix.top/upload/thu-style-standard.pdf) ｜ [封面预览图](https://www.quietphoenix.top/upload/thu-style-standard-cover-dVYP.webp) ｜ [正文与三线表预览图](https://www.quietphoenix.top/upload/thu-style-standard-body-jNKX.webp)
   - **论文模式（通用学术论文/技术报告）**：[完整 PDF 样张](https://www.quietphoenix.top/upload/thu-style-thesis.pdf) ｜ [公式与三线表预览图](https://www.quietphoenix.top/upload/thu-style-thesis-body-Dpqo.webp)
   - **清华原版参照**：[研究生完整 PDF 样张](https://www.quietphoenix.top/upload/thu-original-graduate.pdf) ｜ [本科完整 PDF 样张](https://www.quietphoenix.top/upload/thu-original-undergraduate.pdf) ｜ [原版封面图](https://www.quietphoenix.top/upload/thu-style-original-cover-kCvW.webp) ｜ [原版正文样式图](https://www.quietphoenix.top/upload/thu-style-original-body-jBqD.webp)
2. **源格式规则表（`configs/*.yaml`）**：完整引入源仓库 `thesis-format-rules-graduate.yaml`（研究生规则）、`thesis-format-rules-undergraduate.yaml`（本科规则）与 `implementation-map.yaml`（60 个样式精确定义）。
3. **需要可编辑 Word（`.docx`）时本地一键自生成（`scripts/generate_templates.py`）**：
   - 运行 `python scripts/generate_templates.py`，半秒内在本地 `templates/` 生成 5 套中文可编辑母版：`紧凑模式模板.docx`、`标准模式模板.docx`、`论文模式模板.docx`、`清华大学研究生学位论文模板.docx`、`清华大学综合论文训练论文模板.docx`；
   - 或直接参考 `references/python-docx-recipes.md`（Python `python-docx`）与 `references/node-docx-recipes.md`（Node.js `docx` + `@deepseek-ai/libreoffice-kit`）按规则构建。

### 各档位实拍版式预览

| 紧凑模式（无封面空页，直入正文与三线表） | 标准模式（分章正文与输入输出三线表） | 论文模式（行间公式编号与学术三线表） | 清华原版（全样式基准对照） |
| :---: | :---: | :---: | :---: |
| ![紧凑模式预览](https://www.quietphoenix.top/upload/thu-style-compact-preview-grid.webp) | ![标准模式正文预览](https://www.quietphoenix.top/upload/thu-style-standard-body-jNKX.webp) | ![论文模式正文预览](https://www.quietphoenix.top/upload/thu-style-thesis-body-Dpqo.webp) | ![清华原版正文样式预览](https://www.quietphoenix.top/upload/thu-style-original-body-jBqD.webp) |

## 1. 三档版式模式路由

| 模式档位 | 在线样张与本地自生成母版 | 适用篇幅与场景 | 结构与部件边界 |
| --- | --- | --- | --- |
| **紧凑模式（Compact）** | [PDF 样张](https://www.quietphoenix.top/upload/thu-style-compact.pdf)<br>→ `紧凑模式模板.docx` | 1~5 页：模块输入输出说明、报价方案书、初期收料指引、评审简报 | **不设独立封面空页**。首页顶部居中主标题（黑体 `18pt`）+ 元信息栏（底边 `0.75pt` 横线分隔）→ 直入正文（`1 / 1.1 / 1.1.1` 左对齐编号）；首页无页眉，第 2 页起显示细线页眉，底部居中页码。 |
| **标准模式（Standard）** | [PDF 样张](https://www.quietphoenix.top/upload/thu-style-standard.pdf)<br>→ `标准模式模板.docx` | 6 页以上（默认长文档）：系统建设方案、全链路输入输出规格书、技术白皮书、调研报告 | **独立简洁封面** → 摘要与目录（罗马页码 `I, II`）→ 分章正文（每章 `NEW_PAGE` 分节，页眉带 `0.75pt` 下框线显示章名，阿拉伯页码从 `1` 起）。无高校校徽与学位八股。 |
| **论文模式（Thesis / 原始模式）** | [通用论文 PDF](https://www.quietphoenix.top/upload/thu-style-thesis.pdf) / [清华研 PDF](https://www.quietphoenix.top/upload/thu-original-graduate.pdf)<br>→ `论文模式模板.docx` 等 | 学术期刊/会议初稿、赛事技术论文、高校课程与学位论文 | **① 通用论文**：中性机构学术封面 + 中英文双摘要 + 目录 + 行间公式 `(1.1)` + 三线表 + 顺序编码参考文献 `[1]`（悬挂缩进 `1 cm`）+ 附录。<br>**② 清华原版**：按 `configs/` 研究生/本科规则生成对应母版；若需 `.dotm` 自动化功能区宏与校徽封面，直接使用 [ThuWordThesis](https://github.com/fatalerror-i/ThuWordThesis) 仓库构建 `.dotm`。 |

## 2. 方案与输入/输出契约组织原则

写工程方案、接口契约或客户收料规范时，采用**“黑盒包裹、锁死两端”**结构：
1. **只锁死输入（Input）与输出（Output），中间实现留活口**：写清上游提供什么原始素材/参数、经过哪个人机确认节点（Checkpoint）、最终交付什么可验收产物；内部算法、提示词或第三方通道可在不改契约的前提下替换。
2. **一表一事，用标准三线表替代大段文字**：推荐四列结构——`模块/环节`、`原始输入（来源与格式）`、`核心过滤/人机确认边界`、`标准输出与验收口径`。
3. **短列居中、长文左对齐**：序号、必填、状态等短列居中；输入规则、输出标准、异常兜底等长句列**左对齐**（纯数值对比表可全居中），避免长句居中难以扫读。

## 3. 核心排版参数速查（完整数值以 `configs/*.yaml` 为准）

- **纸张与网格**：A4（`21.0 cm × 29.7 cm`），无文档网格（`w:docGrid type="default"`）；标准/论文页边距 `3.0 cm`（版心 `15.0 cm`），紧凑模式上下 `2.5 cm`、左右 `2.6 cm`（版心 `15.8 cm`）。
- **正文默认（`docDefaults` + `Normal`）**：中文 `SimSun`（宋体）+ 西文与数字 `Times New Roman`（`w:hint="eastAsia"`），小四 `12pt`，两端对齐，**最小值行距 `20pt`**，段前段后 `0pt`，首行缩进 `2` 字符。
- **防西文硬拆词**：全局写入 `w:wordWrap val="1"`；代码块、公式、参考文献关闭自动断字（`w:suppressAutoHyphens val="1"`）。
- **标题梯度（均设 `keepWithNext=true`、首行缩进 `0`）**：一级黑体 + Arial `16pt`（紧凑 `14.5pt` 左对齐，标准/论文居中，段前 `24pt` / 段后 `18pt`）；二级 `14pt`（段前 `24pt` / 段后 `6pt`）；三级 `13pt`（段前 `12pt` / 段后 `6pt`）；四级 `12pt`。编号与标题文字间为一个全角空格 `　`。
- **标准三线表（`三线表`）**：顶底线 `1.5pt`、首行下框线 `1.0pt`，无竖线；固定列宽 `w:tblLayout type="fixed"`；首行 `w:tblHeader` 跨页重复表头且 `keepWithNext`；全行 `w:cantSplit` 防跨页劈裂；单元格 `10.5pt~11pt` 宋体 + TNR，段前段后 `3pt`。
- **列表、文献与代码**：1~3 级列表统一 `2` 字符悬挂缩进（左缩进 `0 / 2 / 4` 字符）；参考文献五号 `10.5pt`、固定行距 `16pt`、悬挂缩进 `1 cm`；代码用 `FangSong + Consolas`。

## 4. 生成与渲染验收流程

1. **生成 `.docx`**：若本地 `templates/*.docx` 尚未生成，先运行 `python scripts/generate_templates.py` 生成 5 套中文母版后用 `python-docx` 填充，或按 `references/` 中 Python / Node 片段直接构建。
2. **导出 PDF 与分页质检**：优先调用 `@deepseek-ai/libreoffice-kit` 执行 `convert` 与 `render` 检查 `missingFonts`、跨页断表与标题孤行；无该环境时在 Windows 下回退独立 `Word.Application`（`DispatchEx`）或 `kwps.Application` 导出 PDF。

## 5. 作者、致谢与开源协议（Authors & License）

- **Skill 作者与三档体系设计**：**Tong Li（同力 / QuietPhoenix）** —— 提炼通用高可读版式规则，划分「紧凑 / 标准 / 论文」三档模式与输入输出三线表范式，编写本地 Word 母版一键生成脚本及 Python / Node 调库质检流程。
- **源模板作者（Original Template Author）**：**fatalerror-i**（[fatalerror-i/ThuWordThesis](https://github.com/fatalerror-i/ThuWordThesis)）—— `configs/` 下的原版格式规则表与清华原版预览样张源自该项目。
- **开源协议与权利声明（License & Trademark Notice）**：沿用源项目 **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**（署名-非商业性使用 4.0 国际许可协议），按“原样（AS-IS）”提供，不附带任何担保，完整协议见 `LICENSE`。清华大学本科原版在线预览样张中所含校徽与校名标准字相关权利归清华大学所有。
