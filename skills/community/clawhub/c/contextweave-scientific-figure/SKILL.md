---
name: contextweave-scientific-figure
slug: contextweave-scientific-figure
displayName: ContextWeave Scientific Figure & Video
version: 1.8.1
summary: 14 scientific templates with SVG, native PPTX, native Visio (.vsdx) and host-rendered video (.mp4, offline HTML, .srt). 14 类科研模板，四种导出，动画在本机生成。
license: MIT
description: Create figures for mechanisms, materials, experiments, omics and AI for Science with 14 interdisciplinary templates. Export SVG, native PPTX, native Visio (.vsdx) or a locally animated video (.mp4, offline HTML and .srt). 从论文或实验方案绘制科研机制、材料器件、组学与算法框架图，导出可编辑图件或本机分镜动画。
metadata: { "openclaw": { "emoji": "🔬", "requires": { "bins": ["node"] } } }
---

# ContextWeave Scientific Figure & Video · 科研配图与动画

Turn a paper or methods section into an editable figure. To animate an existing figure, start at Step 5 with its structured SVG. The host agent writes the storyboard and narration. [Local video export](references/ops/local-video-export.md)

将论文摘要、方法正文、实验方案或研究思路编译为自包含的中英文绘图请求。物理图型在服务端声明 `scientific_hybrid_plate` v1 时走专用入口 `/scientific/hybrid-plate`（默认左图右流程 `left_subject_right_flow`），实验时间轴、多组学与算法框架等结构图型走 `/run`。原生文档的连接器双端黏着以导出实测为准。动画取现有 SVG 在本机生成。

## 一、适用边界（When to Use / When NOT to Use）

- **适用（加载本 Skill）**：科研机制、实验与临床流程、材料与器件、对比与技术路线、单细胞/多组学、药物递送、神经电生理、科学计算算法。
- **Animated explainers / interactive walkthroughs** run on the user's host as the fourth export format. 已有科研 SVG 时直接在本机生成分镜动画、离线交互 HTML 和 SRT 字幕。
- **不适用（直接说明并建议专业工具）**：
  - 由真实 CSV/Excel 数值驱动的统计图（柱状图、箱线图、散点图、生存曲线、聚类热图）→ 请使用 Python Matplotlib / Seaborn / R ggplot2；
  - 像素级手绘封面插画；
  - 需要结构化表格/矩阵协议、泳道图或代码行跳转的软件工程架构图 → 请使用通用架构 Skill `contextweave-interactive-architecture`。

## 二、十四类科研图型速查路由（按需单卡加载）

**渐进加载**。按核心图意读取 1 张模板卡。投稿尺寸、术语或证据约束适用时，再读 [领域知识包](references/domain-knowledge-pack.md) 对应章节。完整机器索引见 [模板目录 JSON](references/templates/catalog.json)。

| 编号 | 科研图型 | 一句话判别条件（出现这些特征时优先选它） | 模板卡（按需读取） |
| :---: | --- | --- | --- |
| **SF-01** | 细胞内机制与细胞器过程 | 单枚大细胞为主体，需交代膜内外、胞质区室（囊泡/线粒体/溶酶体/核）及跨区物质转运 | [01-cellular-mechanism](references/templates/01-cellular-mechanism.md) |
| **SF-02** | 跨膜信号通路与分支调控 | 明确包含质膜受体→胞内激酶级联→入核转录，或竖膜/横膜上的正负向信号分流 | [02-signaling-pathway](references/templates/02-signaling-pathway.md) |
| **SF-03** | 组织病理演进与双结局对比 | 需用连续组织纵剖面展示病程渐进，同时用独立局部横断面对比两种或多种病理结局 | [03-histopathology-progression](references/templates/03-histopathology-progression.md) |
| **SF-04** | 细胞互作与免疫突触调控 | 聚焦两类或多类细胞接触界面（如 T 细胞-肿瘤细胞、巨噬细胞极化、外泌体递送与免疫检查点） | [04-immune-cell-interaction](references/templates/04-immune-cell-interaction.md) |
| **SF-05** | 分子复合体与双通路分流 | 核心是一个大分子复合体（如 CRISPR-Cas9、转录复合体、核糖体），右侧分出两条调控/修复支路 | [05-molecular-complex-branching](references/templates/05-molecular-complex-branching.md) |
| **SF-06** | 材料多尺度结构与器件原理 | 材料切块、多层电池/光伏器件剖面或纳米材料的结构轴，最终汇入材料或器件性能 | [06-materials-device-mechanism](references/templates/06-materials-device-mechanism.md) |
| **SF-07** | 电催化 / 光催化界面选择性 | 催化剂晶格/双电层/异质结能带界面，含电子/质子转移与多产物（C1/C2+/HER 等）竞争选择性分流 | [07-catalysis-interfacial-reaction](references/templates/07-catalysis-interfacial-reaction.md) |
| **SF-08** | 实验设计与队列流程 | 体内外实验的分组、给药、取样时间轴，或 CONSORT 2025 受试者流与 PRISMA 2020 文献筛选流 | [08-experimental-workflow-timeline](references/templates/08-experimental-workflow-timeline.md) |
| **SF-09** | 对照组 vs 处理组对比机制 | 明确存在 WT vs KO、未钝化 vs 分子钝化、造模 vs 给药干预的平行双轨对照，需在同一条件下对照分支差异 | [09-comparative-mechanism-control](references/templates/09-comparative-mechanism-control.md) |
| **SF-10** | Graphical Abstract 与技术路线 | 全文三段式图文摘要（问题→机制→功能验证），或国自然/开题报告“总-分-总”技术路线框架图 | [10-graphical-abstract-roadmap](references/templates/10-graphical-abstract-roadmap.md) |
| **SF-11** | 单细胞与多组学整合 | 样本→单细胞/空间或其他模态→质控、聚类和富集→候选机制与验证，默认 `scientific_omics` | [11-multiomics-bioinformatics](references/templates/11-multiomics-bioinformatics.md) |
| **SF-12** | 纳米药物递送与 PK/PD | 从载体/配体到循环/屏障、病灶分布和释放，再到靶点及药效 | [12-drug-delivery-nanomedicine](references/templates/12-drug-delivery-nanomedicine.md) |
| **SF-13** | 神经投射与电生理 | 脑区投射、递质/突触、光或化学遗传干预与膜片钳、钙成像、行为读出 | [13-neural-circuit-electrophysiology](references/templates/13-neural-circuit-electrophysiology.md) |
| **SF-14** | AI for Science 算法框架 | 多模态张量、核心网络、科学或物理约束、训练与推理，默认关闭配图 | [14-ai-science-computational-framework](references/templates/14-ai-science-computational-framework.md) |

## 三、从论文到成图：六步执行闭环

### 第 1 步：提炼科学论点与严格溯源（不变式）

1. **展开所有引用**：后端运行在隔离云端，**看不见你本地的论文 PDF/DOCX/TXT 或会话历史**。必须先自行读取用户指定的文件，将核心科学内容拍平为纯文本写入 `# Request`。
2. **先写 1 句核心图意（Figure Claim）**：明确这张图要向审稿人/读者证明什么核心逻辑（“谁在什么区室对谁产生激活/抑制，最终导致什么表型或性能结论”）。
3. **严格溯源锁**：**禁止脑补原文未提及的蛋白、受体、药物、材料层数、样本数（`n=`）或实验结论。** 原文有歧义或缺失关键因果端点时再追问，不擅自捏造。
4. **先识别证据身份**。对有歧义的关键边记原文段落/图表、测量对象和证据级别。假设、相关和干预验证分别使用图例；无实测时用文字框表达分析和预期验证。

### 第 2 步：图型路由与最小澄清

1. 对照第 2 节路由表选定 1 份模板卡并读取其 `模板画像`（`When to Use` 与 `Avoid`）。
2. **仅在以下情况提问**（最多 1–2 个高信息量问题，不做问卷）：
   - 用户的文本同时跨两类高收益构图（例如“既有对照组又有长时程动物流程”），需确认以哪类为主轴；
   - 缺失关键的因果方向、激活/抑制属性或关键材料/器件层次，继续绘制会产生物理错误。
3. 用户未指定画幅或配色时，按对应模板卡与 [出版规范与学术配色参考](references/scientific-qa-and-palettes.md) 直接选取推荐默认值，不在非关键样式上反复追问。
4. 新建科研图时将卡号传给 `--scientific_template`。SF-08、SF-11、SF-14 走普通 `/run`，SF-10 的标书技术路线加 `--enable_illustrations false` 走 `/run`。其余物理图按 v1 路由表提交专用入口。需要锁定构图时从该卡白名单选择。详见[科研构图契约](references/ops/scientific-layout.md)与[14 卡路由表](references/routing-v1.json)。

### 第 3 步：按模板蓝图编译自包含 CW 请求

1. 抽出模板卡中列出的“必填科学槽位”，按模板的“CW 自包含请求编译模板”组合成 **50–5000 字符** 的请求正文（中文语境默认中文标签，保留公认英文缩写与完整化学式/离子电荷，如 `PS`、`GLUT4`、`Fe³⁺`、`CO₂`）。
2. **五条内容红线**：
   - 禁写像素坐标、字体 pt 数值或 CSS/Hex 色值进 `# Request`（配色请用 `--style_ink`、`--base_palette` 或 `--accent_targets`）；
   - 禁在正文里要求生成 `Figure 1:`、`图 1` 等固定图号（图号由论文排版添加）；
   - 必须显式区分**激活箭头（实线箭头）**与**抑制端（T 型阻断端）**，不要笼统写成“影响/调控”；
   - 说明“插画底图与局部图元只负责物理形态与结构，不烘烤文字和箭头，中文/英文标签与有向连线保持单独可编辑”；
   - 禁止出现未解释的缩写清单或英文内部 ID（如 `stage_a`、`group_1`）。
3. 将请求落盘到当前工作区的 `.cw_skill/requests/request_<timestamp>.md`（使用绝对路径）：

````markdown
# Request
[按所选模板卡编译好的自包含科研绘图请求正文，50-5000 字符]

# CW
```cw
```
````

### 第 4 步：首次联网授权与执行生成脚本

1. **首次联网前**，先阅读 [外部数据传输与授权](references/ops/external-data-consent.md)，向用户一句话说明本任务将发送 `user_request` 到官方服务 `https://pptx.chenxitech.site` 并取得明确同意。用户直接给出论文段落本身不等于外发授权。
2. 取得授权后，执行当前模板卡推荐的命令（以下命令参数已对照 `scripts/cw_client.cjs` 核实）：

```bash
node scripts/generate_contextweave.cjs \
  --input_file "<工作区内 request_xxx.md 的绝对路径>" \
  --output_name "<语义化英文名>" \
  --output_dir "docs/diagrams" \
  --diagram_type general \
  --enable_illustrations true \
  --visual_style scientific_editorial \
  --canvas_aspect "<模板推荐画幅，如 3:2 或 16:9>" \
  --diagram_style "<topology|logic|hybrid|mindmap>" \
  --morphology "<container|flow|editorial>" \
  --style_ink "<学术克制墨色，如 #13766B>" \
  --use_default_palette
```

- **可用参数边界（严禁臆造不存在的参数）**：
  - `--enable_illustrations`：`true`（科研机制图开启配图，成功交付扣 2 次额度；失败、草稿或自动退回纯白底时按平台规则全额返还/退差额）或 `false`（纯矢量技术路线图模式扣 1 次）；
  - `--visual_style`：`auto`、`default`、`scientific_editorial`（科研插画与机制图）、`scientific_omics`（组学多通道语义流程，数据图仍需原始数据）；
  - `--canvas_aspect`：仅支持 `16:9`、`4:3`、`1:1`、`2:3`、`3:4`、`3:2`、`9:16`、`a4_portrait`、`a4_landscape`（也可成对传 `--target_width` 与 `--target_height`，以及 `--min_font_size`）；
  - `--style_ink`：格式必须为 `#RRGGBB`；
  - 若指定整体主题或局部高亮，改用 `--base_palette` / `--accent_targets`（详见 [结构化配色交接](references/ops/palette.md)，此时勿与 `--use_default_palette` 混用）。

### 第 5 步：四种导出格式（PPTX / Visio / SVG / Local animated video）

当用户需要放入论文、PowerPoint 或 Visio 继续调整文字和箭头时，读取返回 JSON 中的 `session_id`，调用 `export_session_asset.cjs`：

```bash
node scripts/export_session_asset.cjs --session_id "<session_id>" --format pptx --output_name "<英文名>" --output_dir "docs/diagrams"
node scripts/export_session_asset.cjs --session_id "<session_id>" --format vsdx --output_name "<英文名>" --output_dir "docs/diagrams"
node scripts/export_session_asset.cjs --session_id "<session_id>" --format svg --output_name "<英文名>" --output_dir "docs/diagrams"
```

> `pptx` / `vsdx` 默认原生导出。兼容 `pptx-native`、`pptx-svg`、`pptx-legacy`、`vsdx-native`。Draw.io 请查看实际 HTML 交付页提供的下载入口。

For video, inspect the SVG, scaffold a storyboard, then use the host agent's own LLM to write source-grounded headlines, beats and narration. Review the keyframes before encoding. `mp4` and `video` accept either a local SVG or a session ID. `motion-html` builds an offline player and subtitles with Python's standard library. [Local video export and commands](references/ops/local-video-export.md)

```sh
node scripts/export_session_asset.cjs --svg_file figure.svg --format mp4 --output_name figure --output_dir motion
node scripts/export_session_asset.cjs --svg_file figure.svg --storyboard_file motion/figure.motion.json --format mp4 --output_name figure --output_dir motion
node scripts/export_session_asset.cjs --svg_file figure.svg --format motion-html --output_name figure --output_dir motion
```

首次运行 `mp4` 会交付可改的分镜、离线 HTML 和字幕。宿主 Agent 根据原图润色后，带 `--storyboard_file` 复跑即可本地编码。语音合成需显式传入 `--tts true`。

### 第 6 步：科研视觉/语义自检与诚实交付

交付前对照 [出版规范与学术配色参考](references/scientific-qa-and-palettes.md) 及对应模板卡的 QA 清单完成核对：
1. 若本机可查看生成图（`.svg` / `.png`），实际打开核对：关键分子/器件名无错漏、箭头方向与 T 型抑制端无反向、无未译英文容器 ID、底图无烤死乱码文字；
2. 严格区分交付状态：
   - **已验收（formal/accepted）**：直接交付本地 `.html` / `.svg` / `.pptx` / `.vsdx` / `.cw` 路径与一句话逻辑总结；
   - **可查看草稿（draft）**：照实交付草稿路径并说明具体警告/待调整项，绝不改称为正式验收图；
   - **未生成可用产物**：简述实际失败原因，按需引导恢复或反馈，不伪造链接或 `session_id`。
3. 如需验收原生编辑，抽查文本改字与连接器跟随，或用 XML 分别统计可编辑形状、图像和有效的双端黏着点。未验证的编辑或黏着能力按实际状态交付。

## 四、进阶维护、备注与异常恢复（按需读取）

| 场景 | 必读文档 |
| --- | --- |
| 首次调用服务前取得联网授权 | [外部数据传输与授权](references/ops/external-data-consent.md) |
| 基于 `session_id` 与 `.cw` 文件续改、导入/导出或添加链接 | [高级操作](references/ops/advanced-operations.md) |
| 添加图级补充备注、假设限制或待核对事项（`--annotations_file`） | [结构化备注 v1](references/ops/annotations.md) |
| 传递整体双色主题 `--base_palette` 或局部高亮 `--accent_targets` | [结构化配色交接](references/ops/palette.md) |
| 遇到 `WAITING_FOR_EXPERT_PROCESSING`、426 升级、额度不足或失败回溯 | [异常恢复](references/ops/error-recovery.md) |

## 五、科研专属反模式清单

| # | 常见错误做法 | 正确做法 |
| :---: | --- | --- |
| 1 | 无论用户给什么题材，一律写“左图右文”或“左细胞右通路” | 按第 2 节路由到对应模板（如上膜下核 `SF-02`、连续剖面+局部对照 `SF-03`、横向时间轴 `SF-08` 等） |
| 2 | 在 `# Request` 里丢给后端一个 PDF/DOCX 路径 | 自行读取论文，提炼 `Figure Claim` 与实体关系，拍平写入 `# Request` |
| 3 | 原文没写清楚就擅自补入“肯定激活 NF-κB”或“n=6” | 严格溯源，缺失核心因果时简短追问，绝不捏造科学事实 |
| 4 | 在 `# Request` 里写死坐标（`x=0.35`）、字号或 `Figure 1:` | 只写语义位置与层级关系，坐标和版式由引擎决定，不烘烤图号 |
| 5 | 把所有“调控/影响”都写成普通箭头 | 明确区分激活箭头与抑制 T 型端，避免审稿歧义 |
| 6 | 把内嵌整张 PNG 的 PPT 说成原生可编辑 | 选择原生 `pptx` 或 `vsdx`，分别核验形状、图片、文字和连接器 |
| 7 | 未经一次外发授权直接执行 `generate_contextweave.cjs` | 首次联网前按 `external-data-consent.md` 取得明确同意再执行 |
