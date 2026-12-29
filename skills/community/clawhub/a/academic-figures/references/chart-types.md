# Chart Types — full table / 图型全表（渐进式披露）

> **何时读我**：查某图型的命令与要点、核对 48 canonical 图型全表时（主文档只留口径与路由指针）。
> 本文件承接 SKILL.md / SKILL_ZH.md 原「Chart Types / 图表类型」详表（v8.3.4 渐进式披露下沉）。
> 主文档只保留 48 canonical（+3 aliases）口径与路由指针；v8.9.0 新增 dendrogram 层次聚类树，v9.2.0 新增 treemap 矩形树图与 hexbin 六边形密度箱图；此处给出逐图型命令与要点。

## English table

| Category | Type | Command | Key Features |
|----------|------|---------|-------------|
| Compare | Bar | `-t bar` | Grouped bars, error bars, significance brackets, hatching, ratio annotations |
| Compare | Horizontal Bar | `-t hbar` | Horizontal bars, ratio annotations |
| Comparison | Grouped bar | `-t grouped_bar` | group × series two-way grouping; `--show-ratio` per-group ratio labels |
| Composition | Stacked Bar | `-t stacked_bar` | Subgroup proportions, percentage labels, total annotations |
| Distribution | Box | `-t box` | Box-and-whisker, jitter points |
| Distribution | Violin | `-t violin` | Density estimation, inner mean/median |
| Distribution | Raincloud | `-t raincloud` | half-KDE cloud + box + jittered raw points trio (v4.9); violin schema |
| Distribution | Ridgeline | `-t ridgeline` | stacked per-group KDE densities (joyplot), `overlap` 0-0.95, `sort=median`; shows how distributions shift across groups (v5.0) |
| Comparison | Dumbbell | `-t dumbbell` | two points per row (from→to) + connector, gap-sorted; `show_gap` Δ labels; strictly two time points (v5.1) |
| Prediction model | Calibration | `-t calibration` | binned predicted vs observed + ideal diagonal, equal-aspect axes; 95%CI error bars, optional Hosmer-Lemeshow p (v5.2) |
| Prediction model | DCA | `-t dca` | net benefit vs threshold; treat-all (theory from prevalence or explicit) + treat-none references, 1-6 models (v5.2) |
| Prediction model | Nomogram | `-t nomogram` | clinical nomogram (points ruler → per-variable scales → Total Points → outcome scales); visualizes your fitted model, auto nice-step totals, height scales with row count (v5.3) |
| Prediction model | RCS | `-t rcs` | nonlinear dose-response (restricted cubic spline result): estimate line + 95%CI band on log-ratio axis, no-effect/reference lines, exposure rug; visualizes your fitted spline (v5.4) |
| Paired | Before-after | `-t paired` | per-subject pairing lines + paired test (annotated at n≥6) |
| Trend | Scatter | `-t scatter` | Trend line, r value, color grouping, mean points, point labels |
| Trend | Line | `-t line` | Multiple series, error bands, markers |
| Pre/Post | Slope | `-t slope` | two-time-point comparison; direct name+value labels at both ends, biggest mover accented (v4.2) |
| Trend | Dual Y-axis | `-t dual_axis` | **left bars + right dashed lines** (swappable via `left_type`/`right_type`); frameless legend in reserved top band, never occludes data |
| Matrix | Heatmap | `-t heatmap` | Cell annotations, custom colormap, colorbar |
| Matrix | Clustered Heatmap | `-t cluster_heatmap` | Hierarchical reordering, `--downsample` exit for big matrices |
| Multivariate | PCA | `-t pca` | scores + group ellipses + top-5 loadings; ≤200 feature columns |
| Inference | Forest | `-t forest` | CI whiskers, weight bubbles, overall diamond, I², events/total; `--stats cox` multi-variable HR |
| Diagnostics | ROC | `-t roc` | ROC curves with AUC and 95%CI, optimal cutoff, multi-model DeLong comparison (v4.0) |
| Clinical regression | Subgroup forest | `-t subgroup` (+`--stats cox` raw-data auto-fit) | per-level estimate squares + 95%CI, P-interaction per variable (likelihood-ratio), Overall diamond, right-side est/P columns; feed your fitted JSON or let the engine fit (v5.5 core, v5.8 one-command) |
| Survival | RMST | `-t rmst` | restricted mean survival time: step survival curves + shaded AUC to τ + τ marker; per-arm RMST(95%CI) + ΔRMST difference CI (Greenwood variance); τ auto = half of min-max follow-up (`--rmst-tau` to pin); PH-free comparison when curves cross (v5.9) |
| Evidence synthesis | Risk of bias | `-t rob` | traffic-light grid (studies × domains, Low/Some concerns/High/No information; EN or 中文) + weighted-style summary bars; Overall column excluded from summary (robvis convention); real example from the robvis package dataset (v6.1) |
| Evidence synthesis | L'Abbé plot | `-t labbe` | treatment vs control event-rate scatter from 2×2 tables (events_t/n_t/events_c/n_c); diagonal = no effect (RR=1), DL random-effects merged-RR reference line, point area ∝ study weight; rider/gap points get leader-line labels (v6.3); real example: Fleiss 1993 aspirin 7 RCTs |
| Meta-analysis | Funnel | `-t funnel` | publication bias, DL pooled line; `--egger` test (≥3 studies) |
| Meta-analysis | Galbraith radial | `-t galbraith` | heterogeneity visualization: precision 1/SE × standardized effect, pooled fixed-effect line, ±1.96 homogeneity band, outlier detection (stderr per-study report); effect-size arcs for OR/HR/RR (v5.6) |
| Survival | Kaplan-Meier | `-t km` | Step function, censor marks, log-rank test, risk table, median survival; **v3.7 competing risks** (event codes ≥2 auto-switch to Aalen-Johansen cumulative incidence) |
| Survival | Competing-risk CIF | `-t cif` | cumulative incidence by cause (Aalen-Johansen); dashed 1−KM naive reference shows the overestimation; cause labels, percent axis, stderr event report; single cohort (multi-arm → `-t km`) (v5.7) |
| Omics | Volcano | `-t volcano` | differential expression log2FC × -log10(p); threshold lines + auto top-gene labels (v4.4) |
| Agreement | Bland-Altman | `-t bland_altman` | bias line + limits of agreement (LoA); two equal-length groups |
| Sets | Venn | `-t venn` | 2-4 sets (4 sets = ellipse layout, v2.8); `--area` proportional Euler |
| Sets | UpSet | `-t upset` | 5+ set intersections (venn successor, v4.7); size-sorted bars + dot matrix, `sort`/`top_n`/`min_size` |
| Oncology | Waterfall | `-t waterfall` | best % change per patient, RECIST coloring, PR/PD threshold lines, count fact box (v4.8) |
| Oncology | Swimmer | `-t swimmer` | per-subject duration bars (sort by duration), ongoing arrows, milestone dots, RECIST coloring (v4.10) |
| Composite | **Composite** | `-t composite` | Multi-panel A+B+C (⚠ no nested composite/diagram/upset panels); `panel_labels:true` corner letters (v4.1); `span:[rows,cols]` multi-cell panels with overlap detection (v4.3) |
| Flow | **Diagram** | `-t diagram` | Architecture/flow blocks, arrows, groupings, annotations |
| Review | **PRISMA Flow** | `-t prisma` | PRISMA 2020 review flow; counts auto-validated (must add up), EN/ZH wording via `lang` |
| Flow | **Semantic Flowchart** | `-t flow` | Semantic JSON (zero coordinates); layouts chain/layered/snake/swimlane (TB columns + LR rows with rotated lane titles); 14 semantic shapes + role palette; edge types thick/bidirectional/open/dashed; `--from-mermaid` imports mermaid sources directly; magnet arrows, lane back-edges, edge-style legend, ink-verified labels; `--gate strict` triple-bbox + area gates; `--flow-hops on` crossing hop arcs (opt-in) |
| Distribution | **Beeswarm** | `-t beeswarm` | per-group points, collision-aware horizontal offsets + median ticks; `groups`/`sort`/`show_median` (v8.4.1) |
| Ranking | **Bump** | `-t bump` | rank-over-time lines, rank 1 on top, direct end labels; `labels` + `ranks` (v8.4.1) |
| Matrix | **Dot-matrix (DotPlot)** | `-t dotplot` | rows×cols dot grid: dot area = proportion/intensity, color = z-score/value (auto sequential or diverging); `size`/`color`/`threshold` (hide small dots)/`size_label`/`value_label`/`row_side`/`italic_rows`; `col_groups=[{label,cols,color?}]` column group bands (v8.5.3); `row_groups=[{label,rows,color?}]` row group bands (v8.5.4); colorbar + size legend (v8.5.0) |
| Structure | **Dendrogram** | `-t dendrogram` | hierarchical clustering tree: `matrix` rows=samples → scipy linkage (`method` ward/average/complete/single × `metric`); `orientation` top/left/right/bottom; `color_threshold` cluster coloring (above muted); `leaf_font_size`; `linkage_matrix` precomputed (v8.9.0) |
| Ranking | **Lollipop** | `-t lollipop` | stems+dots for ranked values; `sizes`/`group`/`base`/`sort`/`show_values` (GO enrichment, feature importance, diverging; v8.2.0) |

Scan the Category column at a glance; getting-started path in `references/quickstart.md`, full command cheatsheet in `references/cheatsheet.md`.

## 中文表

| 类别 | 类型 | 命令 | 核心功能 |
|------|------|------|---------|
| 比较 | 柱状图 | `-t bar` | 分组柱状图、误差棒、显著性标记、斜纹填充 |
| 比较 | 水平柱状图 | `-t hbar` | 横向柱状图、比率标注（"4.96x"） |
| 比较 | 分组柱状图 | `-t grouped_bar` | 组×系列双变量分组；`--show-ratio` 组间比率标注 |
| 构成 | 堆叠柱状图 | `-t stacked_bar` | 构成比、百分比标签、总计标注 |
| 分布 | 箱线图 | `-t box` | 箱线图+抖动散点 |
| 分布 | 雨云图 | `-t raincloud` | KDE 半小提琴云+箱线五数+抖动原始点三合一（v4.9）；schema 同 violin |
| 分布 | 山脊图 | `-t ridgeline` | 多组 KDE 密度纵向堆叠部分重叠（joyplot），`overlap` 0~0.95、`sort=median`；一屏看分布逐组移动/变形（v5.0） |
| 比较 | 哑铃图 | `-t dumbbell` | 每行两点 from→to+连接线，按差距降序；`show_gap` Δ 标注；严格两时点（v5.1） |
| 预测模型 | 校准曲线 | `-t calibration` | 分箱预测概率 vs 实际观测率+理想对角线，等比坐标；95%CI 误差棒、Hosmer-Lemeshow p 标注（v5.2） |
| 预测模型 | 决策曲线 | `-t dca` | 净收益 vs 阈值概率；全部干预（理论线按患病率或实测数组）+不干预双参照，1~6 个模型（v5.2） |
| 预测模型 | 列线图 | `-t nomogram` | Points 计分尺→逐变量刻度→Total Points→结局概率尺；可视化你已拟合的模型（引擎不拟合），总分自适应好台阶，行数自适应图高（v5.3） |
| 临床回归 | RCS 样条 | `-t rcs` | 非线性剂量反应（已拟合样条结果可视化）：估计线+95%CI 带、对数比值轴、无效应/参照双虚线、底部暴露 rug（v5.4） |
| 临床回归 | 亚组森林图 | `-t subgroup` | 亚组分析：逐层效应方块+95%CI、每变量 P 交互、Overall 菱形、右侧 est/P 双列；可视化你已拟合的亚组模型（引擎不拟合），或 `--stats cox` 原始数据一键拟合（v5.5 内核，v5.8 一条命令） |
| 分布 | 蜂群散点 | `-t beeswarm` | 每组一列、近邻水平错位防重叠+中位横线；`groups`/`sort`/`show_median`（v8.4.1） |
| 排名 | 排名变迁 | `-t bump` | 名次随时间的折线（1 在顶部）+两端直标；`labels`+`ranks`（v8.4.1） |
| 矩阵 | 气泡点阵 | `-t dotplot` | rows×cols 点阵：点面积=比例/强度、颜色=z 值（全正自动顺序 / 跨 0 自动发散）；`size`/`color`/`threshold`（隐藏小点）/`size_label`/`value_label`/`row_side`/`italic_rows`；`col_groups=[{label,cols,color?}]` 列分组带（v8.5.3）；`row_groups=[{label,rows,color?}]` 行分组带（v8.5.4）；色条+尺寸图例（v8.5.0） |
| 结构 | 层次聚类树 | `-t dendrogram` | `matrix` 行=样本→scipy linkage（`method` ward/average/complete/single×`metric`）；`orientation` top/left/right/bottom；`color_threshold` 分簇着色（以上 muted）；`leaf_font_size`；`linkage_matrix` 预计算（v8.9.0） |
| 构成 | 矩形树图 | `-t treemap` | squarified 面积∝数值；`items` 或 `labels`+`values[/groups]`，`color_mode=group` 分组着色 / `value` 单色相渐变+色条；格子内直标名称+数值+占比；`label_min_area` 小格免字；≤200 条目（v9.2.0） |
| 分布 | 六边形密度箱图 | `-t hexbin` | x/y 点云六边形分箱计数、色深=密度（色条）；`gridsize` 5~120/`mincnt`/`cmap`/`extent`；≥30 点与 20 万点双护栏（v9.2.0） |
| Composition | **Treemap** | `-t treemap` | squarified rectangle tree: area ∝ value; `items` or `labels`+`values`, `groups` group coloring / `color_mode=value` gradient; inline label + share %; `label_min_area` declutter; ≤200 items (v9.2.0) |
| Distribution | **Hexbin** | `-t hexbin` | hexagonal binning of x/y point cloud, color = bin count (colorbar); `gridsize` 5–120/`mincnt`/`cmap`/`extent`; ≥30 points & ≤200k points guards (v9.2.0) |
| 富集/排序 | 棒棒糖图 | `-t lollipop` | 细杆+端点圆的排序数值展示；`sizes` 气泡大小、`group` 分组着色、`base` 正负发散、`sort`/`show_values`（GO/KEGG 富集、特征重要性，v8.2.0） |
| 生存分析 | RMST 限制平均生存时间 | `-t rmst` | 阶梯 S 曲线+τ 截断阴影 AUC+τ 标线；每臂 RMST(95%CI)+ΔRMST 差值（Greenwood 方差）；τ 自动=最小最大随访之半（`--rmst-tau` 指定）；PH 违背/曲线交叉时的无假设对比（v5.9） |
| 证据综合 | 偏倚风险交通灯图 | `-t rob` | 研究×域交通灯网格（低风险/有一定顾虑/高风险/无信息，中英均可）+摘要占比条；Overall 列只入网格不入摘要（robvis 惯例）；真实示例来自 robvis 包数据（v6.1） |
| 证据综合 | L'Abbé 图 | `-t labbe` | 2×2 四格表（events_t/n_t/events_c/n_c）的处理组 vs 对照组事件率散点；对角线=无效应（RR=1），DL 随机效应合并 RR 参考线，点面积 ∝ 研究权重；骑线/夹缝点自动引线标注（v6.3）；真实示例=Fleiss 1993 阿司匹林 7 项 RCT |
| Meta 分析 | Galbraith 径向图 | `-t galbraith` | 异质性可视化（漏斗图姊妹图）：精度 1/SE×标准化效应、过原点固定效应合并线、±1.96 同质带、带外离群 stderr 逐个报名；OR/HR/RR 效应量弧线（v5.6） |
| 分布 | 小提琴图 | `-t violin` | 密度估计、内置均值/中位线 |
| 配对 | 前后配对图 | `-t paired` | 个体前后连线+配对检验（n≥6 才标注，效力提示） |
| 趋势 | 散点图 | `-t scatter` | 趋势线、相关系数、分组着色、点标签 |
| 趋势 | 折线图 | `-t line` | 多系列、误差带、标记点 |
| 前后 | 斜率图 | `-t slope` | 两时点 pre/post 比较；两端直标名称+数值，最大升/降自动强调（v4.2） |
| 趋势 | 双Y轴图 | `-t dual_axis` | **左柱右线**（左轴柱+右轴虚线，`left_type/right_type` 可互换）；图例顶部预留带不遮数据 |
| 矩阵 | 热力图 | `-t heatmap` | 单元格标注、自定义色阶、colorbar |
| 矩阵 | 聚类热图 | `-t cluster_heatmap` | 层次聚类重排、`--downsample` 降采样出口 |
| 多变量 | PCA 得分图 | `-t pca` | 得分+分组椭圆+Top5 载荷；≤200 特征列 |
| 统计推断 | 森林图 | `-t forest` | CI横线、权重气泡、总效应菱形、I²、事件数；`--stats cox` 多因素回归 |
| 统计推断 | 漏斗图 | `-t funnel` | Meta 发表偏移、DL 合并线；`--egger` 偏倚检验（≥3 研究） |
| 生存分析 | KM生存曲线 | `-t km` | 阶梯函数、删失标记、Log-rank检验、风险表、中位生存；**v3.7 竞争风险**（events≥2 编码自动切 Aalen-Johansen 累计发生率） |
| 生存分析 | 竞争风险累计发生率 | `-t cif` | Aalen-Johansen 按事件原因分解 CIF 阶梯曲线；1−KM 朴素对照虚线直观显示高估幅度；cause_labels 命名各因、percent 百分轴、stderr 事件报告；单队列（多臂用 `-t km`）（v5.7） |
| 诊断试验 | ROC曲线 | `-t roc` | AUC、95%CI、最优截断点、DeLong 多模型对比 |
| 组学 | 火山图 | `-t volcano` | 差异表达 log2FC×-log10(p)；阈值线+Top 基因自动标注（v4.4） |
| 一致性 | Bland-Altman | `-t bland_altman` | 偏倚线+一致性界限（LoA）；两组等长 |
| 集合 | 韦恩图 | `-t venn` | 2~4 集合（4 集合为椭圆布局）；`--area` 面积比例 Euler |
| 集合 | UpSet交集图 | `-t upset` | ≥5 集合交集（韦恩图后继，v4.7）；交集柱+点阵，`sort`/`top_n`/`min_size` |
| 肿瘤学 | 瀑布图 | `-t waterfall` | 每例最佳缓解%降序、RECIST 着色、PR/PD 阈值线+计数事实框（v4.8） |
| 肿瘤学 | 游泳图 | `-t swimmer` | 逐例时长条（按时长降序）、持续中端箭头、里程碑圆点、RECIST 着色（v4.10） |
| 组合 | **组合图** | `-t composite` | 多面板A+B+C，每面板任意图表类型（⚠面板内不可嵌套 composite/diagram/upset）；`panel_labels:true` 自动加粗面板角标（v4.1）；`span:[行,列]` 跨行跨列拼版+占位重叠检测（v4.3） |
| 流程 | **流程图** | `-t diagram` | 架构/流程块、箭头、分组标注，CONSORT式研究设计 |
| 系统综述 | **PRISMA流程图** | `-t prisma` | PRISMA 2020 系统综述流程图；数字自洽自动校验（对不上拒绝出图），`lang=zh` 中文标准版 |
| 流程 | **语义流程图** | `-t flow` | 语义 JSON 零坐标；布局 chain/layered/snake/泳道（多角色；TB 纵列+LR 横行带·左竖排标题）；14 种语义形状+角色化配色；边型 thick/双头/无头/虚线；`--from-mermaid` 直接吃 mermaid 源；边样式图例（虚线=返工/粗线=关键路径 自动标注）--gate strict 三层闸+占比闸；`--flow-hops on` 交叉处画跳线弧号（可选开关） |

按「类别」列速览；上手路径见 `references/quickstart.md`，完整命令速查见 `references/cheatsheet.md`。
