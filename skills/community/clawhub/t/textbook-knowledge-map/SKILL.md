---
name: textbook-knowledge-map
description: 教材知识体系图谱生成器。当用户提供某学科教材（本地 PDF 或 IMA 知识库电子课本）并要求"做知识体系图谱/思维导图/知识点梳理"时触发。产出复刻生物图绿色系体例的 .xmind：3 张画布（①教材知识体系 模块→章→节→知识点四级 + 四要素备注 + 考试层级标签；②专题突破；③高频考点与复习优先级 S/A/B/C），并完成全面性准确性核查、高考备考实用性评估与优化。
agent_created: true
---

# 教材知识体系图谱生成器

把一套教材（PDF 电子课本）做成三画布 .xmind 知识图谱：四级结构（教材模块→章→节→知识点）、每个知识点带"是什么/为什么/常见考法/怎么解"四要素备注与四级考试层级标签（了解/理解/掌握/综合运用）、专题突破画布、高频考点优先级画布。绿色系配色复刻自用户的生物学科参照图谱。

## 总体流程

1. **定位教材**：用户给出本地 PDF 路径，或指明 IMA 知识库路径（如 `公共库-高考-化学 → 全部版本•高中化学【电子课本】 → …版本…`）。IMA 路径用 `mcp__ima-mcp__get_knowledge_list` 逐级导航到目标文件夹，列出全部 PDF。**注意核对实际包含哪几册**（如必修/选择性必修各册），缺册要在根备注中声明。
2. **提取全文**：
   - 本地 PDF：`python <skill目录>/scripts/extract_pdf.py <教材.pdf> <工作目录>/tmp_<册名>_text.txt`
   - IMA 知识库：`mcp__ima-mcp__fetch_media_content`，只传 `media_id`（不能带其他参数，会报 additionalProperties 错误）；结果超 token 时自动存盘为 txt，用 Python 读该文件解析，不要直接 Read 长文本。
3. **通读编制**：先读目录页定章节骨架，再分批通读正文（每次 Read 1000~1300 行）。记录：黑体字概念、重要实验（装置/条件/现象）、关键数据表、"学习聚焦/想一想/拓展视野"的易错点。
4. **编写数据文件**：严格按 `references/data-guide.md` 的契约写 `map_data*.py`（放工作区 `.workbuddy/` 目录）。**写完立即 `python map_data1.py` 或 import 自检语法**——中文字符串混入半角双引号会破坏文件。
5. **生成 xmind**：`python <skill目录>/scripts/gen_xmind.py --data-dir <数据目录> --out <工作区>/<版本名>知识体系图谱（高考·教材核对版）.xmind --module map_data1,map_data2`
6. **校验**：`python <skill目录>/scripts/verify_xmind.py --xmind <图谱> --data-dir <数据目录> --module map_data1,map_data2`。校验项：各模块章/节/知识点数量、全部标题命中、四要素备注覆盖率 100%、标签合法性。MISS 报告先核实是否字符形式差异（半角连字符 vs 全角破折号、Cu2O vs Cu₂O）再改。
7. **交付**：`present_files` 输出 xmind。用户通常要求"只输出优化的思维导图文件，不需要输出其他任何报告"——核对结论以 3~5 条摘要附在回复里，不产出报告文档。最后把本次工作追加到 `.workbuddy/memory/` 日志。

## 若用户给了参照图谱（如生物图 .xmind）

先解包参照图（zip 里的 content.json）核对体例是否一致：画布数、四级结构、labels 取值、notes 格式、配色。默认引擎的样式常量（C_ROOT/C_MODULE/C_CHAP/C_SEC/LABEL_STYLE）即按生物图复刻；若参照图有差异（如不同配色或五级结构），先改 `gen_xmind.py` 的样式常量与 node 函数再生成。

## 增量更新已有图谱

用户要求把某册新教材加入既有图谱时：不要重写旧数据。新建 `map_dataN.py` 只写新册，在汇总文件里按教学顺序合并进 `MODULES`；`EXTRA_TOPICS` 追加与新册配套的专题、`EXTRA_KPS` 追加考点；更新 `ROOT_NOTE`/`INTRO_NOTE` 的覆盖声明；重跑生成+校验。

## 质量红线

- 章节标题与教材目录**逐字一致**；概念表述以教材原文为准（条件、数字、单位不改动），人教版等其他版本表述不混入。
- 每个知识点四要素齐全；"常见考法/怎么解"要具体（题型、定量关系、易错点），不写套话。
- 超纲内容不引入；教材拓展栏目内容标"了解"。
- 备注/标签覆盖率必须 100%（verify_xmind.py 会强制检查）。

## 环境坑位（本机实测）

- Bash/PowerShell 的 stdout 可能返回空：把输出重定向到临时文件再 Read，或用 `python -c` 且末尾 print。
- `rm`、`tail` 等 shell 工具在 shim 异常时不可用：清理与文本处理一律用 Python（os.remove、open）。
- Grep/Read 对 `.workbuddy` 下 tool-results 长文本可能权限被拒：用 Python 脚本读取解析。
- 长任务（PDF 提取 300MB 级）用 run_in_background 或显式 timeout（300000ms）。

## 参照实现（历史案例）

沪科技版高中化学全五册图谱：数据文件 `C:\Users\<用户名>\WorkBuddy\2026-11-03-17-00-14\.workbuddy\chem_hk_data1~4.py`，最终成品 296/30/42 节点。编制新学科图谱时可参考其知识点粒度与四要素写法。
