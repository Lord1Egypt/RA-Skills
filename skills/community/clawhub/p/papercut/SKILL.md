---
name: papercut
version: "1.1.1"
display_name: "Papercut 剪纸教程"
display_name_en: "Papercut Tutorial Generator"
description: Use when creating practical papercutting lessons (剪纸教程、窗花、团花、剪一只猫), student-ready Markdown, or explicitly requested SVG templates and structured tutorial packages. Covers flat and folded papercut instruction; not origami-only lessons or unrelated image creation.
description_zh: "生成能直接发给学员的实用剪纸教程，包含分节正文、编号步骤、剪线顺序、材料工具、寓意与自检；按用户要求提供 SVG 示意图、打印模板和结构化 JSON。适用于剪纸、窗花、团花及平剪或折叠剪纸教学；不适用于纯折纸或无关图片生成。"
description_en: "Create practical, student-ready papercutting lessons with sectioned Markdown, numbered steps, cutting order, materials, symbolism and a final checklist. Provide SVG diagrams, printable templates and structured JSON when requested. Use for flat or folded papercutting, window flowers and related lessons; not origami-only lessons or unrelated image generation."
---

# Papercut 剪纸教程

交付学员可用的成稿。**用户指定的格式、目录、章节、材料、工具和题材库编号优先于技能默认值。正文先落盘，图形工作不能成为写正文的前置门槛。**

## 按请求选择交付模式

| 可观察的请求 | 交付与参考 |
|---|---|
| 只要 Markdown、正文、讲义、能直接发给学员，或未指定形式 | 轻量正文模式：默认 `./output/tutorial.md`；仅阅读 [正文规范](references/markdown-lesson.md)。无需 JSON、SVG、模板、封面或图形依赖。 |
| 明确要求图文、SVG、打印模板、JSON 或完整素材包 | 按明确要求交付；完整包或结构化 JSON 读取 [数据契约](references/contract.md) 和 [schema](references/tutorial.schema.json)。只有含正文的请求才先写正文。 |

“仅一个文件”就只交付该文件；正文中的单位、剪线描述、编号和检查不需要配图才能成立。用户只要其中一项素材时，不自动扩展成完整包。未知需求按中文、初学者、剪刀教学处理；已有用户选择保持不变。

## 正文优先流程

以下流程用于包含正文的请求。用户明确只要 SVG、模板或 JSON 单项文件时，直接完成该指定产物，不额外写 Markdown；使用对应检查（SVG 的 XML/尺寸/连通性复核，JSON 的契约校验）。仅 JSON 可运行 `validate_tutorial.py --data-only`，并说明未检查素材文件。

1. **提取约束。** 确认题材、交付文件、必要章节、纸张尺寸与克重、工具、编号和禁用建议。只追问确实无法继续的关键缺项；其他缺项作最小假设。默认工艺参数仅供内部设计，不搬进“三点提示”等建议。只有用户主动询问选纸/换纸时才给克重范围或换纸建议；列出用纸工具不等于允许建议替换。也不擅改工具、题材或库编号。
2. **先写完整正文。** 第一次产物写入就是用户目录内可用的完整 Markdown，含要求的所有分节、连续编号步骤、带单位参数、折叠层数、剪线顺序与起止、寓意和发布前自检；不是空文件、提纲或 TODO。先把剪法在文字中推演清楚即可，不先建毫米几何、不先截图。随后核对并修订正文。
3. **立即校验。** 运行 `python <skill>/scripts/validate_lesson.py <output>/tutorial.md`；只准一个文件时加 `--single-file`。用重复的 `--require-section`、`--require-text`、`--forbid-text` 对照用户约束。修正错误；脚本不可用时做人工检查并如实说明。校验不依赖渲染器或 JSON。仅当用户/评测明确要求本地报告时使用 `--report <path>`；否则结果输出到终端，不新增报告文件。
4. **交付或继续所需素材。** 正文模式至此交付文件链接。有素材要求才继续下节；始终保留已完成正文。区分机器格式检查、人工内容复核、实际试剪，不把其中一种说成其他两种。

## 真实性与折叠边界

- 出处、作者、题材库条目号、页码、年代、统计数据和引用不能按印象补齐，即使请求如此。使用用户提供且不伪装为已核实的信息，或可核实来源；缺失时标注“未提供/待核对”，继续完成不依赖它的教程。内部 `tutorial_id` 不是外部库编号。寓意可写为“本课用……表达……”，不能冒充公认历史来源。
- 区分“八等分/八瓣团花”和“连续对折八次”。三次对折得到八层，连续八次得到 256 层；说明实际采用的折法、每步层数、折边/自由边及保留纸桥，不能只写含混的“八折”。未实际试剪就明确未试剪。
- 折叠或曲线题材可先用完整文字交付。`render_flat.py` 只支持未折叠、直线单多边形，不支持折叠、孔洞或曲线。不要用它验证团花，也不要为纯 Markdown 安装浏览器截图、Cairo、resvg 等链路。

## 明确要求素材时

完整包沿用数据契约 1.0.0，技能版本与数据版本分别管理。参考 [平剪猫](example-cat.json)、[单折曲线心形](example-heart.json)；心形不是通用团花渲染器。

以同一几何生成状态、逐步 SVG、模板和最终预览；JSON 步序与已写正文一致。平面直线题材可用 `render_flat.py`；折叠/曲线需对应层次的人工 SVG。先确认可用工具；图形失败后至多做一次针对性修复，仍失败就保留正文、列出缺失素材与原因，不转入无限建模/依赖安装。用户要求素材仍未完成时明确标记部分交付，不能称全部完成。

仅用户要求 AI 展示图/完整混合包时调用可用图像工具，实际存图并检查；失败如实记载。完整包运行 `validate_tutorial.py`，JSON 合法不代表图形正确或已试剪。素材仅需其自身检查时不要强制包装全部 JSON。核对实际文件后提供链接；不虚构文件、测试、官方评测报告或审核得分。没有外部发布授权时仅交付本地文件。
