# 多领域绘图与审图手册

先从 [Skill 路由](../SKILL.md#二十四类科研图型速查路由按需单卡加载)选一张模板卡。涉及投稿时读「投稿尺寸与可读性」，再按题材读下方一节。数据标签直接从用户资料提取。正文只给语义位置、关系和证据级别，样式参数放在 CLI。

## 投稿尺寸与可读性

| 投稿对象 | 按成品宽度规划 | 在这个宽度上检查 |
| --- | --- | --- |
| `Nature` 主刊正式主图 | 单栏 89 mm、跨双栏 183 mm，必要时用 120–136 mm 的中间宽度 | Arial/Helvetica 或获准的等效字体。普通字 5–7 pt，小写面板号粗体 8 pt。成品线宽 0.25–1 pt，关键线常用 0.5 pt。参见出版方[尺寸与制图](https://www.nature.com/nature/for-authors/final-submission)和[字体与无障碍规范](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/)。 |
| `Science` 主刊历史初投稿口径 | 57 / 121 / 184 mm，分别是一、二、三栏（5.7 / 12.1 / 18.4 cm） | 按其历史作者指南快照，缩版后无衬线标注约 7 pt、最低 5 pt，评审图 300 dpi。这次官方页返回访问限制，数值用于版面预估。提交前以目标文章类型的现行[初投稿](https://www.science.org/content/page/instructions-preparing-initial-manuscript)或[修回指南](https://www.science.org/content/page/instructions-preparing-revised-manuscript)复核。历史依据见[定版快照](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/scientific-visualization/references/journal_requirements.md#science-aaas-flagship-journal)。 |
| Cell Press 常规双栏版式 | 85 / 114 / 174 mm（8.5 / 11.4 / 17.4 cm），三栏版式第一档 55 mm | 用 Arial，普通字 6–8 pt，大写面板号。成品线宽 0.5–1.5 pt。彩图/灰度最低 300 dpi，黑白图 500 dpi，位图线稿 1000 dpi。本次出版方入口未能直读，沿用下列定版快照。核对目标刊和图类，特别是 Leading Edge、Graphical Abstract 和 STAR Protocols。参见[出版方入口](https://www.cell.com/figureguidelines)及[定版快照](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/scientific-visualization/references/journal_requirements.md#cell-press)。 |

1. **从成品版位倒推构图**。单栏纵向机制宜 `--canvas_aspect 3:4` 或 `2:3`，较密单栏可拆面板。双栏对照/长流程用 `3:2` 或 `16:9`。纵向计数流程或标书用 `a4_portrait`。CLI 画幅是布局目标。用**实际** SVG `viewBox`/PPTX 成图宽度复测，阶段堆叠、图例换行和边路由都会改变有效内容范围。
2. **毫米、像素与 SVG 字号分别处理**。若需位图，按 `round(成品宽 mm × dpi / 25.4)` 算像素宽。例如 89 mm @300 dpi 约 1051 px，183 mm 约 2161 px。自定义设计画布用成对的 `--target_width`、`--target_height`。例如 183 mm 双栏、`16:9` 用 `1600×900` 设计单位，出版位图再按目标 dpi 导出。`--min_font_size` 接收 1–100 的画布字体目标。以渲染有效坐标为单位，将字号估算为 `目标 pt × 25.4 × 实际图宽单位 / (72 × 放置宽 mm)`，如 183 mm 放置 1600 单位图、6 pt 约需 18.5 单位。文字嵌套缩放后仍须量成品，超密时拆面板或简化文字，再按期刊规则复测字号与线宽。
3. **先做层级、再做色板**。面板统一基线、间距、字体和箭头比例，给图例留白。同一颜色角色跨面板一致。用标签、连接端或线型提供第二编码。导出成品按实际尺寸看灰度版，并模拟红绿色觉缺陷，逐一辨认对照组、抑制端、图例和弱灰线。优先保留独立文字、线和实测比例尺。参考 [出版与可访问性](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/scientific-schematics/references/best_practices.md)。

## 生物医学与临床

- **先定场景和尺度**。先给器官/组织或细胞边界，再绘区室内外的分子关系。从胞外配体开始，注明膜受体的胞外/胞内端，胞质级联和入核靶点各落在本区。只将跨区边画成跨越边界。正文、底图、分子图标、标签和箭头保持可分别修改。含子节点的区室由边界与标题表达，独立分子/囊泡叶节点可配局部形态图。参见[跨膜模板](templates/02-signaling-pathway.md)与[医学素材库](https://github.com/jerryyao46-ux/medical-research-illustration-library)。
- **逐边核对读法**。促进/激活用实线箭头，直接抑制用指向靶点的 T 型端。磷酸化标「磷酸化」或以有图例的 `P` 指示修饰对象，泛素化用 `Ub`，两者需要独立证据。易位的箭头标起止区室，预测边写「候选」并用虚线。界面以接触位置说明结合/转运，避免把共定位画成激活。
- **CONSORT 2025**。评估、随机化、各臂分配、接受干预、随访和主要结局分析逐项抄实际人数及原因。口径完整时核算「评估＝排除＋随机化」「随机化＝各臂分配之和」「某臂分配＝已接受＋未接受」及「该臂分配＝进主要结局分析＋未进分析」。分别报告失访及退出干预。失访可能仍进入主要分析。各原因可重叠时注明并按唯一受试者验算。未报告标「未报告」。参见 [CONSORT 2025 第 22a、22b 项与流程图](https://www.bmj.com/content/389/bmj-2024-081124.full)。
- **PRISMA 2020**。按新/更新综述和数据库/其他来源选流程。记录层核算「识别 − 筛选前剔除＝筛选」，「筛选 − 排除＝拟获取报告」需确认一对一或列出去重/转换口径。报告层核算「拟获取 − 未取得＝全文评估」，以互斥主因加总全文排除。纳入时分别列报告数、研究数和合并关系。使用 [PRISMA 官方流程模板](https://www.prisma-statement.org/prisma-2020-flow-diagram)对照 [SF-08](templates/08-experimental-workflow-timeline.md)。
- **临床资料状态**。时间线上的「已实施」「建议」「待核实」分文字状态。每个临床动作、日期与结局带出处，可依源文或数据表回填。计数或结论冲突时保留待核对标记，清除病人身份字段。参考 [临床来源台账](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/treatment-plans/references/source_ledger.md)。

## 材料、能源与化学

- **单位和电荷单独校读**。按 SI 书写 `10 µm`、`298 K`、`3.2 mA cm⁻²`。符号大小写、量纲和归一化基准随测量对象给出。器件/计算常用的 `eV`、`Å` 等按来源和期刊使用。电势交代参比（如 `V vs RHE`）。`Pb²⁺`、`Fe³⁺`、`CO₂`、`Li⁺`、`e⁻`、`h⁺`、`*CO` 保持整词不断行。分别比对价态、电荷和占位符。参见 [SI Brochure](https://www.bipm.org/en/publications/si-brochure) 与 [pymatgen 术语](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/pymatgen/references/core_classes.md)。
- **电池、太阳能电池与能带**。先写观察方向、层序与界面锚点。电池标充/放电模式、初始条件或比较口径，再区分电解质中的离子和外电路的电子。光伏图由原文确定正置/倒置、入光侧、电子/空穴传输层、电极极性。能带图说明能量轴、参比和边带，未知数值用示意，缺少材料证据时保留未知层。参见 [PyBaMM 协议与比较](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/pybamm/references/protocol-and-comparison.md)及 [SF-06](templates/06-materials-device-mechanism.md)。
- **电催化/光催化**。每条实际半反应的元素、净电荷和电子计量分别闭合，注明介质及参比。光生 `e⁻` 指向还原侧，`h⁺` 指向氧化侧。能带连线与原文证据一致，禁止把未经测定的中间体、能级数值或 Z/S 型机制画成事实。审图见 [SF-07](templates/07-catalysis-interfacial-reaction.md)。
- **化药结构**。同图使用同一盐型/质子化口径，立体键、取代位点与来源相核。据实注明结构编号、测定或预测性质。小分子结构用可编辑化学结构图或核验过的矢量图。化学滤选和描述符放在筛选结果栏，跨屏障和效力须由相应实验证据支持。参考 [RDKit 结构审校](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/rdkit/references/workflows_and_best_practices.md)。

## 多组学与生信

- **何时启用 `scientific_omics`**。用于 scRNA-seq、空间转录组、多组学整合到假设验证的语义流程。高维数据面板用提供的数据另行绘制，再将现成统计图嵌入。只有概念时用可编辑分析框和图例表达模态、分组及流向。
- **图上标单位、参照与配对**。画清样本→质控→降维/聚类→注释，对并行模态写出整合键与配对单位。差异图注明处理/对照方向、log₂ fold change、统计单位和多重校正。条件比较时保留供体/独立生物重复信息，pseudobulk 按实际供体和细胞类型聚合。批次校正表征供整合/可视化使用，差异分析注明实际计数和模型输入。参考 [Scanpy](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/scanpy/SKILL.md) 与 [bulk RNA-seq](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/bulk-rnaseq/references/design-and-qc.md)。
- **富集与验证分开画**。ORA 标背景基因集及筛选方向。GSEA 标排名方向、基因集来源和实际 NES/FDR。轨迹或配体–受体只作为推断，加虚线和短标签。表型连接注明临床分组、关联方向及独立验证。一旦缺统计数据，用「拟比较/待验证」等状态和框体，禁止虚构具体 `P` 值、热图矩阵、UMAP 点或通路命中。参见 [富集解释](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/pathway-enrichment/references/interpretation.md)及 [SF-11](templates/11-multiomics-bioinformatics.md)。

## 神经科学与电生理

- **读清哪条轴突到哪类细胞**。脑区、方向、侧别、递质与净网络效应分别注释。Glu 兴奋用箭头，GABA 抑制用 T 型端，前提是来源说明该效应。投射、突触及行为分面板，光遗传/化学遗传干预在实际靶点旁标方向，外显行为用实际读出标签。
- **事件对齐和跨尺度证据**。膜片钳标 EPSC/IPSC 或放电、实际物理单位和时间轴，钙成像写荧光读出如 ΔF/F。真实 raster、PSTH、EEG/EMG 波形按采样时钟、刺激零点和单位标注。按动物、试次及单元分别计数，注明剔除、漂移/单元质量检查和基线窗。无实际轨迹时用观测框。参见 [Neuropixels 绘图](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/neuropixels-analysis/references/plotting_guide.md)、[NeuroKit2 事件](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/neurokit2/references/epochs_events.md)及 [SF-13](templates/13-neural-circuit-electrophysiology.md)。

## 药学与递送

- **从载体形态到屏障再到药效**。剖面标核、壳、配体、载药部位。给药→循环→可能的 EPR/指定屏障（如 BBB）→组织分布→摄取→内体/溶酶体命运→病灶微环境释放。仅画来源涉及的环节。进入组织、胞内到达和功能效应的证据逐一核对，概念环节用虚线标明。
- **两条读出各有单位和对象**。PK 的浓度、暴露和清除以实测时间/组织和测量对象标注，区分游离药物、总药物、载体或示踪。PD 以靶点或表型为轴，注明已做验证或拟验证。异速/剂量外推、EPR 有效性、BBB 穿透或内体逃逸没有实证时保留假设。参见 [SF-12](templates/12-drug-delivery-nanomedicine.md)。

## 算法与计算框架

- **主线与训练回路分别可追踪**。输入、表征、融合、核心算子、任务输出一条主线，监督标签、物理损失、迭代更新画在训练区。推理只依赖部署时可用数据与已学权重。把 `B×N×D` 等维度贴近真正改变形状的端口，注明拼接轴、合流形状和物理量纲。
- **性能只用已报告的对照**。基准必须随数据集、切分、指标、单位和条件一并陈述。缺失实测时仅写任务输出和评估方法。框图优先关配图，以层次、算子和对齐建立信息组织。参见 [SF-14](templates/14-ai-science-computational-framework.md)。

## 标书与交付证据

- **模块化校验**。每个研究任务具有问题/假说、输入、方法与对照、可量化读出、里程碑和判据，并能收口到总体目标。递进任务画依赖，并行任务对齐。用醒目标注预研证据、预期结果和风险备选，禁止把计划视作完成。GA 每面板保留一个论点及对应证据，统一图例与留白。参见 [Specific Aims 指南](https://github.com/K-Dense-AI/scientific-agent-skills/blob/c21d13b3cc2894680229ba9959a53281acb9200e/skills/research-grants/references/specific_aims_guide.md)。
- **来源与状态记录**。逐边回查正文段落/图表或输入证据，关联、设想与结果分别使用明确词。收好请求、可查看产物、验收字段和视觉审阅依据。未审图就写「未审图」，草稿按草稿交付。Office 原生编辑和连接器黏着分别验证。参见 [PaperBanana 的证据分级](https://github.com/PlutoLei/paperbanana-skill/blob/666160731f41cdde623290f1a36fd0ce6f8a2891/docs/evaluation.md)。

医学图谱分类和逐项来源核对参考 Medical Illustration Asset Library contributors 的原创文档（CC BY 4.0）。此处按 ContextWeave 区室与原生图元工作流重新编写，素材查用保持各条目许可及署名。 [来源与署名](https://github.com/jerryyao46-ux/medical-research-illustration-library/blob/945083dc949a4e6fd5967a0603e2ab63e3c47585/ATTRIBUTION.md)
