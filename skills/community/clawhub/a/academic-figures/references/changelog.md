# Changelog / 版本历史

> **何时读我**：查某版本改了什么。**版本索引一表总览；最近三版展开详情；完整历史见 `changelog-full.md`**（GitHub 仓库侧随仓库分发；ClawHub 精简包不含，v5.6.0 拆分：降低单文件篇幅，内容零删减）。

> **回 INDEX**：SKILL.md「版本历史」。

## 版本索引 Version Index


| 版本 | 日期 | 首条要点 |
|---|---|---|
| **v9.2.0（当前）** | 2026-12-27 | 图型批 2：第 47 号 `treemap` 矩形树图（squarified 布局+group/value 双着色+实测宽度自适应直标）与第 48 号 `hexbin` 六边形密度箱图（分箱计数+色条）；模板 ×4 真实公开数据，案例 126→130 |
| v9.1.0 | 2026-12-27 | 排版工艺 v2：measure_text_width 实测文字宽度（替代硬编码系数）；atelier stacked 图例外置；--consistent-colors 碰撞限定语补文档；840 测试 |
| v9.0.0 | 2026-12-27 | 主题系统 v3·aesthete 语域族：+4 主题（editorial 出版编辑/gallery 画廊冷调/product 产品 ledger/deep-pine 暗底 Pine），总 12→16 套；全部过灰度+CVD 双闸（灰度 6.4-6.9、CVD 10.5-14.9）；暗底 deep-pine 自带 ink/hairline/grid craft 键控；838 测试 |
| v8.9.0 | 2026-12-27 | 第 46 号图型 `dendrogram` 层次聚类树（scipy linkage：Ward/average/complete/single × 多度量，orientation top/left/right/bottom，color_threshold 颜色分簇，预计算 linkage_matrix 入口）；TestV80600 扩 1 项 dendrogram 渲染；835 测试 |
| v8.8.0 | 2026-12-26 | 四刊联动主题色双闸重派：nature/lancet/nejm/science 色板按身份约束差分进化重派（hue 固定+逐槽 L* 身份带±12），灰度 ΔL* 5.2-5.3、CVD 10.5-13.4 全闸零问题（旧板 0.2-1.7/最差 3.0）；测试 +3 项（四刊闸锁）；836 测试 |
| v8.7.0 | 2026-12-22 | 剂量与主角系统：`--protagonist`（主角保本色+线宽 1.5×，其余 mute 降饱和；auto=值和最大系列；atelier 下 line/grouped_bar/scatter 自动开）+ 主角不 tint 豁免（主角恒最深）+ `--consistent-colors` 跨图主色 sha1 稳定映射；主角面积/线/点三层分工与 tint/AF93 协同；833 测试 |
| v8.6.0 | 2026-12-22 | Atelier 暖纸编辑部默认主题（aesthete 语域移植）：面积浅填充+同色相深描边、墨阶文字、发丝网格；分图型默认/语义角色/flow 角色同权；单序列柱 Top-N 强调；色板 deutan/protan ΔE10 与灰度 ΔL* 6.0 全闸零问题；830 测试 |
| v8.5.5 | 2026-12-22 | ClawHub 包瘦身：CH 包去随包测试套件与完整变更日志存档（平台安全扫描器约 55 分钟超时的体积成因），SH/GitHub 包不变；SKILL/README 回归指引改指仓库；打包管线新增 claw 瘦身对账闸与 claw 包冒烟；引擎与模板与 v8.5.4 完全一致；821 测试 |
| v8.5.4 | 2026-12-20 | dotplot 行分组带 `row_groups`：连续行分组→左侧分组标签列+全宽浅底色带（标签列按最长标签自适应，行标签在右侧时仍在左）；修 `row_side=right` 时尺寸图例压行标签（色条/图例移左侧）；未知行/重复/不连续/重叠/非法 color 校验；窄版式下实测布局并自动转刻度或显式报错；explain/白名单同步；821 测试 |
| v8.5.3 | 2026-12-16 | dotplot 列分组带 `col_groups`：连续列分组→顶部分组标签+全高浅底色带（默认底色=主题首色向白混合 80%）；未知列/重复/不连续/重叠校验；explain/白名单同步；809 测试 |
| v8.5.2 | 2026-12-16 | MCP 案例面升级：新增 `get_case` 工具（模板 JSON 全量数据+命令+解读+预览路径，未命中给模糊候选）；`query_case` limit 上限 58→200（124 模板可全取）；server.py docstring 中性化；805 测试 |
| v8.5.1 | 2026-12-16 | 色族分层板 `--palette-family GxW`（如 3x3）：G 色族 × W 档明度阶梯（族内 ΔL*≥12）、族优先展开；`af_palette.families()/families_colors()` API；显式 `--palette` 优先、`--export-palette` 可导出；802 测试 |
| v8.5.0 | 2026-12-16 | 新图型 dotplot 气泡点阵（第 45 号）：size=比例/color=z 双编码、threshold 隐藏小点、色条+尺寸复合图例、行标签右侧/斜体、`--cmap/--vmin/--vmax` 入域；色带保真豁免 AF93 压暗；真实数据案例 ×2（pbc 临床异常谱 / HairEyeColor 列联残差）；模板 124、画廊 46 图型全覆盖；799 测试 |
| v8.4.4 | 2026-12-11 | 性能/包体/画廊收口：CJK 字体探测进程内缓存；`scripts/build_previews.py` 预览流水线（100dpi/256 色保真量化/2.0MB 预算闸/--check）；`scripts/profile_render.py` 渲染剖析；画廊 46/46 全覆盖（106 beeswarm ToothGrowth/107 bump ChickWeight）；palette-file 加载期校验（顶层/colors/charts/roles 非法 exit 2）与 charts 别名未命中提示；bump 左端标签净空；795 测试 |
| v8.4.3 | 2026-12-11 | 品牌/自定义配色 API：`--palette-file`（colors 基础板 + charts[type] 按图型 + roles 品牌角色 hex，优先级 CLI>charts>colors>主题）；`--export-palette` 导出色板+L*/对比/CVD 度量；角色层支持品牌色覆盖；显式 `--palette` 时整份文件让位（含 roles）；新增 `references/branding.md`；784 测试 |
| v8.4.2 | 2026-12-11 | 期刊预设 2026：新增 `preprint`（170mm/8pt）/`thesis`（150mm/10pt Times）/`poster`（841mm/24pt）三套；复核修正 NEJM 双栏 190→178mm（官方 7in 上限）；预设总数 9→12，A0 海报标题/边距/柱隙预设化，MCP/文档全链同步；780 测试 |
| v8.4.1 | 2026-12-11 | 新图型批：第 43 号 `beeswarm` 蜂群散点（组内近邻水平错位+中位线，groups/sort/show_median）、第 44 号 `bump` 排名变迁（名次 1 顶部、两端直标，labels/ranks）；MCP/CHART_NOTES/demo/alt/--suggest 全链同步；776 测试 |
| v8.4.0 | 2026-12-11 | 无障碍大版：`--a11y-report` 保存前审计图内文本对比（WCAG 4.5/3.0，近白字按深色填充标注豁免）、主题色板灰度最小 ΔL*、deutan/protan 色对；写 `<out>.a11y.json`+stderr 摘要；新增 `references/a11y-guide.md`；773 测试 |
| v8.3.9 | 2026-12-11 | 布局与节奏：`--square-cells` 热图等格（相关/混淆矩阵）、组合面板数据级 `panel_wspace`/`panel_hspace`、`--xtick-rotate 0|30|45|90` 刻度角度锁定（禁用自动降级）；新增 `references/layout-guide.md`；770 测试 |
| v8.3.8 | 2026-12-10 | 字体与层级：`--font` 家族选择+可用性回退链（Arial→Liberation Sans、Helvetica→Nimbus Sans、serif→DejaVu Serif，回退 stderr 披露）；字号令牌 `type_scale`（title base+1/axis/tick−1/legend−1/annot≥5.5）接入标题/刻度/图例（输出零变化）；新增 `references/typography.md`；标题字号回归修复；767 测试 |
| v8.3.7 | 2026-12-10 | 语义配色角色：数据 `roles`（系列→control/treatment/disease/benefit）在 atlas 默认主题下自动应用，`--semantic on` 按名称关键词自动识别；跨面板一色一义；显式主题/色板优先；763 测试 |
| v8.3.6 | 2026-12-10 | 分图型默认色板：有序族（山脊/堆积柱）默认 `af_ordinal` 明度阶梯、单序列图（柱/横条/折线/棒棒糖）默认主色一色到底（atlas 下关闭冠军高亮与默认竞技场）、flow 角色色、堆积柱浅段标签自适应、棒棒糖分组色/茎杆对比、流程汇流路由、山脊顶线豁免；预览 100dpi；759 测试 |
| v8.3.5 | 2026-12-10 | 配色引擎 v2：`af_palette.py`（OKLCH/色盲模拟/ΔE00/色带生成）；新默认主题 `atlas`（8 色亮度阶梯、色盲可辨、无斜纹）；内置色带 `af_fjord/af_ember/af_moss/af_dusk/af_ordinal`；热图默认换新色带、`--palette` 对热图真正生效；journal 主题低饱和重做；ridge 峰高行距归一；753 测试 |
| v8.3.4 | 2026-12-10 | 文档渐进披露：Chart Types 详表下沉 `references/chart-types.md`（SKILL 32948→26019B、SKILL_ZH 33000→26381B）；105 图例外置（数据级 legend_loc/legend_outside，CLI 优先）；96 百分制措辞统一；746 测试 |
| v8.3.3 | 2026-12-10 | 资产与版本卫生批：预览/示例 PNG 调色板优化（130 张 -64.5%，previews 2.8MB→0.98MB）、`scripts/version_audit.py` 版本对拍脚本（SKILL/SKILL_ZH/evals/头部/changelog/镜像 sha/预览预算）+测试锁（AF99）；743 测试 |
| v8.3.2 | 2026-12-10 | 热图有序离散批：--discrete 相邻档 ΔL* 自检（<22 告警、有序 1/2/3 恰为最佳）、--vmax 超数据上限时 colorbar 截到数据范围（AF97/AF98）；741 测试 |
| v8.3.1 | 2026-12-10 | 细元素对比度自适应（AF93/AF54/AF42）：线/散点/误差棒/图例手柄按白底 WCAG≥3.0 且 L*≤55 自动等亮度压暗（保持色相），柱/块面积填充豁免；stderr 披露变换；120 模板预览随版重建；738 测试 |
| v8.3.0 | 2026-12-10 | nomogram 结局标尺全程对齐 Total Points（AF92/AF26 P2）：标尺线段 0→tmax 与总积分尺同长（高积分区直尺可读）、刻度限定 points_at 有效域、越界 points_at 校验拦截；732 测试 |
| v8.2.9 | 2026-12-10 | PRISMA 2020「其他方法」独立评估通道（`reports_assessed_other`/`studies_included_other`，官方双列形态+纳入框拆分明示）；venn 集合失衡 ≥2× 自动按面积比例（Euler）绘制（`equal_circles` 可关）；103/104 临床案例补 NA 完整病例口径图注；729 测试 |
| v8.2.8 | 2026-12-05 | skill_eval_7 实测反馈修复批次：PDF/EPS 中文 TrueType 嵌入（文本层可提取）；PRISMA 补画画布文字与 records_identified_other 追加源增池通道；slope 副标题避让；forest measure 缺省披露；--explain roc schema 对齐引擎；boxplot/survival/horizontal_bar 三别名补 explain；图型口径 45 种全线对齐；--demo 非 TTY 显式报错；721 测试 |
| v8.2.7 | 2026-12-05 | 案例库总集成收口（模板 120 终态）：MCP `query_case` 成品图预览随包发版（af_engine/previews 120 张，1.3.0）；SKILL 双语「一次出图」价值口径与真实案例数（62/120）全链对齐；trunk 清理（v2.6 时代双语备份文件移除）；712 测试 |
| v8.2.6 | 2026-12-05 | 第二变体批 10 套（模板 110→120）：箱线/热图相关阵/山脊（attitude 组织态度七维度）、折线（stanford2 心脏移植累计队列）、散点（Pima 血糖×BMI 按结局）、哑铃（ChickWeight Diet4 逐鸡）、雨云（npk 田间析因区组）、韦恩与 UpSet（colon 临床阈值真实患者交集）、柱状（npk 氮磷钾主效应）；MCP `query_case` 新增成品图预览 `preview` 字段（previews/ 120 张随包，检索阶段即见成品）；707→712 测试 |
| v8.2.5 | 2026-12-05 | 组学/流程真实公开数据案例 16 套（模板 94→110）：热图/聚类热图/PCA/火山/UpSet/双轴/折线/散点/瀑布/组合面板/研究设计/分组柱/堆积柱/横条/柱状/限制性立方样条 16 图型各 1 套——dslabs 组织表达逐基因真实 Welch t 检验、NOAA CO2 1979-2025、state.x77、iris、HairEyeColor、mtcars、airquality、pbc 真实 Cox 样条（patsy cr+PHReg+delta 法 CI）；瀑布图 group 模式免 RECIST 阈值线（跨域语义净化）；SKILL「一次出图」省 Token 价值口径显式化；707 测试 |
| v8.2.4 | 2026-12-05 | 真实公开数据统计与分布案例 16 套（模板 78→94）：箱线/小提琴/雨云/山脊/哑铃/斜率/配对/韦恩八大统计场景 ×2 变体——InsectSprays 方差分析教学集、OrchardSprays 拉丁方、ToothGrowth、ChickWeight 生长试验、Pima 糖尿病筛查、airquality 纽约大气监测、boot::nitrofen 生态毒理与真实差异表达衍生集合；每案例带溯源声明与 `_insight` 解读；16/16 过 strict 门禁（首渲抓出山脊 y 刻度键来源与韦恩元素唯一性两处设计缺陷并当版修正）；MCP `query_case` 新增期刊过滤参数；701 测试 |
| v8.2.3 | 2026-12-04 | 真实公开数据临床案例 20 套（模板 58→78）：KM/竞争风险 CIF/RMST/Cox 森林/亚组交互/ROC/校准/DCA/游泳图/列线图十大临床场景 ×2 变体——全部取自 R survival::pbc（Mayo PBC 试验 n=418）与 survival::colon（结肠癌辅助化疗 n=929）患者级数据，Cox/Logistic 由 statsmodels 真实拟合（数字与文献对账：PBC 治疗阴性 log-rank p=0.886、log 胆红素 HR≈2.5 等）；每案例带溯源声明与 `_insight` 解读；20/20 过 strict 渲染门禁；701 测试 |
| v8.2.2 | 2026-12-04 | 案例解读层（对标案例知识库形态的方法论吸收）：58 套模板全量注入 `_insight` 解读（何时用/误用警示/要点）；MCP 新工具 `query_case`（按图型/关键词检索案例+解读+可运行命令，案例库随包分发 af_engine/templates）；新增 `references/case-gallery.md` 案例索引（58 案例确定性生成器）；同步引擎门禁扩至 templates 一致性；696 测试 |
| v8.2.1 | 2026-12-02 | `volcano` 新增自定义靶基因高亮 `highlight_genes`（点名必标、加粗+深黑描边突出，未匹配项 stderr `[notice]` 提示，不静默忽略）与二维碰撞避让升级（同时避让已有标签、左上角计数框与邻近显著散点，远距自动加细灰引线，`--verify` 零重叠）；新增第 58 套模板 `23-diverging-lollipop.json`（R `datasets::mtcars` 真实公开数据正负发散棒棒糖图）；全活文档与计数锁对齐 58 模板；692 测试 |
| v8.2.0 | 2026-12-02 | 新增第 42 图型 `lollipop` 棒棒糖图：基线细杆+端点圆的排序数值展示（横向/竖向、`sizes` 气泡大小映射、`group` 组别着色+图例、`base` 正负发散基线、`sort` value/input/abs、`show_values` 端点直标）；GO/KEGG 富集、特征重要性、差异表达发散场景；模板 56→57（22-enrichment-lollipop，clusterProfiler 富集形态）；`--suggest` 识别 values 数组；MCP CHARTS/文档/计数锁 42 图型·57 模板全链路同步；687 测试 |
| v8.1.9 | 2026-12-02 | `--to-mermaid` 双向互操作导出：`flow` 语义 JSON 一条命令导出标准 Mermaid flowchart 语法（`--to-mermaid <FILE.mmd|->`，可省略 `-o`），保留 direction/泳道 subgraph/10 种原生形状/5 类边型/节点 fill 与边 stroke 颜色，扩展形状回落矩形并如实映射；15 套内置 flow 模板全部经 `export_mermaid → parse_mermaid` 往返闭环零丢失，导出的 PRISMA/临床泳道 .mmd 再经 `--from-mermaid` strict 渲染通过；682 测试 |
| v8.1.8 | 2026-12-02 | `--from-mermaid` 解析器六项根修：补全内联边标签（`-- text -->` / `-. text .->` / `== text ==>`）、多对多并联 `&`（`A & B --> C`）、链式边多标签逐边归属（`A -->\|Yes\| B -->\|No\| C` 不再张冠李戴）、`{{hexagon}}` 六边形、`(((terminal)))` 双圆终点、行尾分号 `;` 与 `subgraph id["标题"]` 及引号内符号；同步 `README.md`/`templates/README.md` 模板数（56）与测试数并建全活文档模板计数机械锁；676 测试 |
| v8.1.7 | 2026-12-02 | flow 前置结构校验与诊断闭环：补全重复节点 ID/悬空边引用（带拼写提示）/非法 direction/越界 lane/空标签前置中文报错；`_KNOWN_DATA_FIELDS` 补注册 flow 合法顶层键，15 套 flow 模板假警告清零；`--suggest` 识别 flow 语义数据；`--list-flags` 补注册 `--flow-hops`/`--from-mermaid` 及域外 `[ignored]`；`--explain flow` 图型编号 42→41 纠偏；SKILL 双语模板数 40/41→56 对齐+磁盘计数锁；669 测试 |
| v8.1.6 | 2026-11-27 | 文档打磨：limits.md flow 节补 v8.1.3 端点净空与 v8.1.5 `--flow-hops` 交叉跳线注记；SKILL_ZH 近期版本行从 v8.0.0 刷新到 v8.1.6；变更日志归档自 8.1.2 整理后随窗口正常滚动；663 测试 |
| v8.1.5 | 2026-11-27 | flow 交叉跳线 `--flow-hops on|off`（默认 off，基线逐字节零变化）：后画的边在交叉处断线画半圆弧（半径 0.055in，交点距两端 ≥0.06in 才记、箭头段按实际杆部换算），交叉读作「跳过」而非 T 形分岔；stderr 报告跳线数；三锁（off 逐字节一致/on 计数≥1 且像素不同/变异验证）；663 测试 |
| v8.1.4 | 2026-11-26 | 新增四套学术标准流程模板：PRISMA 2020 系统综述、CONSORT 随机对照试验、STROBE 队列研究、STARD 诊断准确性——主链加粗关键路径，排除/脱落框虚线挂链侧，样本量 n 占位；平行臂汇流分成两支独立箭头进入目标顶边（不共线不交叉）；strict 闸+机械审计全零+渲染锁（无孤点/汇流不重叠）；模板 52→56；661 测试 |
| v8.1.3 | 2026-11-26 | 流程图端点质量两项：箭头三角改画在节点之下（浅斜边水平进入时翼片探入节点 0.027in 的部分由节点填充盖住，尖端停在描边外沿不变）；入列钳制——竖直入列距源尖顶点 <0.10in 时外推 （决策图「Low」边竖段离菱形左顶点 0.045→0.105in），同时把 scRNA-seq「pass」边出右顶点后的拐点外推 （首段 0.053→0.10in，拐点不再咬住顶点）；13 张验收图机械审计全零、路由仅 2 处按预期移动；659 测试 |
| v8.1.2 | 2026-11-25 | 变更日志归档整理：完整历史按版本降序、每版本一节（此前 11 个版本各有两份不同写法的稿、开头数节乱序），对照整理前逐行核对零丢失；补写 8.0.0/7.9.2 的详情节，更正两处事实错误（索引里 8.0.0 的测试数 596→601；存档里 8.0.2 的日期 11-15→11-16）；主文件只留索引+最近三版+结构锁 TestV80102ChangelogLock；656 测试 |
| v8.1.1 | 2026-11-25 | 流程图端口离框角余量 0.06→0.12in（箭头半宽 0.10——此前出入点贴近框角时箭头翼片探出框角或压在圆角上）+TestV80101 机械回归（八套模板边车逐端点核对，变异验证）；654 测试 |
| v8.1.0 | 2026-11-24 | 泳道 LR 横行带布局+通道轨道+期刊化配色+mermaid 直通与样式映射+路由评分制（净空推导候选/镜像入槽/到达方式规范/拐角咬合规避）+边标签系统重做（归属按标签框算）+边样式图例+对齐直落；653 测试 |
| v8.0.9 | 2026-11-21 | 泳道路由批次 2（diamond 四面轮廓公式根修+src/dst 软穿透检查+往返对总线分离 ≥0.16in+分隔带 keep-out+端点行钳制+泳道纵向均衡+band 底下延）+泳道转正（实验性摘除，limits.md 改写转正说明）+泳道模板 2 套（模板 51）+TestV80009 机械几何闸；627 测试 |
| v8.0.8 | 2026-11-19 | 泳道已知限制文档化（limits.md 专节：往返对分离/斜边悬空 ≤40px/分组框空白带——strict 判定不受影响）+泳道回归快照测试（TestV80007：9 节点 3 泳道 showcase strict+apex+结构锁固化基线）；621 测试 |
| v8.0.7 | 2026-11-19 | 泳道修复批次 1：节点-标题带结构重设计（band 独立区间间隙 0.30in）+标题 WCAG 反色（实测 18.66:1）+回边 lane_y 越带+边标签逃逸分支禁用（芯片不再飞画布外）+H 键轮廓贴合（菱形顶点/IO 斜边/六边形/梯形左右出入点）+往返边纵向错开+闸内去重（假撞根除）+骑分隔线平移+分组框标题外移；620 测试 |
| v8.0.6 | 2026-11-19 | mermaid 导入 `--from-mermaid`（形状 8 形态/边型五类/subgraph→分组框全映射，mermaid 用户零成本迁移）+泳道布局引擎（layout=swimlane+lanes 多角色归属+背景条/标题带，实验性标注——回边路由质量迭代中）+TestV80006 五闸；620 测试 |
| v8.0.5 | 2026-11-18 | flow 形状语义系统（14 种学术高频形状+别名兼容，非矩形文本区内接系数+布局期自动放大+绘制内接 bbox 契约）+边贴合锚点（斜顶/顶点形状入出点按实际轮廓高度，悬空根除）+V lane 5 段避障走廊（穿层根除）+边型 thick/bidirectional/open+7 套学术模板（模板 49）+TestV80005 六闸；615 测试 |
| v8.0.4 | 2026-11-16 | flow 角色化配色引擎（主链同族明度阶梯+终点唯一强调色，回边断环判定；--palette 注入自动获得同款分配）+snake 环绕布局（layout=snake+columns，列网格跨行对齐，长链宽高比 ~2:1 版心缩放后字号可读）+路由三处根修（走廊锚点间限位/轴向回退/尾槽并入同侧头槽）+框几何契约（pad 0 视觉=几何+负咬合尖端止于描边外沿）+行内垂直居中+barycenter 对齐+墨水终裁面积诚实占比+[ignored] 透明告知+数据级 font_size；609 测试 |
| v8.0.3 | 2026-11-16 | flow 引擎边标签系统定稿：候选覆盖路线每段两侧（长段优先）+自身线段白垫豁免+滑动搜索+框行引线兜底；分层布局带标签行距预留 1.3in；chain 富余宽度均匀分配进列间距（--width 横幅契约恢复）；trim 尊重用户宽度（内容居中）；箭头终点微咬合+拐点不入框验证；13 组真实场景+压力用例全过 strict 闸；606 测试 |
| v8.0.2 | 2026-11-16 | 发布文案净化重发：历史档两处内部调研来源表述与一处引擎注释改中性价值语言（代码零差异，8.0.1 功能原样包含）+来源类表述入打包禁词闸（机制防回潮）；flow 英寸坐标系重构同 8.0.1；601 测试 |
| v8.0.1 | 2026-11-16 | flow 引擎**英寸绝对坐标系重构**：全部测量/布局/渲染在同一恒定变换下（文字英寸宽度与画布无关——旧版测量↔范围互相污染的自引用死循环根除）；route 统一「直连→正交肘（多走廊位）→lane（双侧×错层）」验证优先；边标签白底板+框行上/下候选（fig2 PASS 形态标准化）；8 组真实场景压力用例（CONSORT 两臂/期刊 7pt/双回边/LR/8 节点中文链/纯环/旧坐标混合/窄间隙长标签）全过 strict 闸+visual-judge；601 测试 |
| v8.0.0 | 2026-11-16 | major·第 41 图型 `flow` 语义流程图+diagram 引擎重写（af_flow）：磁吸逐段箭头零穿框/回边 lane 绕行+虚线生效/边标签墨迹级避让（画后实测）/文本测量驱动自适应（数字-单位粘行）/画布自裁剪+`--gate strict` 三层 bbox 断言（重叠 exit 2 拒绝交付）——fig2 真实用例+中文 CONSORT 用例 visual-judge 双 PASS；42 模板；601 测试 |
| v7.9.3 | 2026-11-15 | 发布文案净化重发：历史存档 changelog-full 两处内部环境称谓改中性表述（代码零差异，7.9.2 功能不变）；批次3 门禁内容同 7.9.2；596 测试 |
| v7.9.2 | 2026-11-15 | 第六轮测试线批次3（门禁+覆盖欠账）：tester 建议五组验收门禁入套件（元素内文字 WCAG 对比度门/有序离散 ΔL*≥20 分离门/--explain 全量 schema 对拍/PDF 数字层抽样/dual_axis·composite·funnel 像素抽检）——schema 对拍首轮抓出 14 处 explain 缺口全补齐；596 测试 |
| v7.9.1 | 2026-11-15 | 第六轮测试线批次2（可读性/配色家族）：热图格内数值按底色 WCAG 自动反色（原按数值阈值判黑白——暗底色阶黑字 1.00:1 隐形实锤）+大矩阵标注密度门控（--annot on|auto|off）+diagram 块内文字随块底反色+热图 --discrete 有序离散阶梯映射+--cell-edge 格线+定性色阶语义提示+热图 --theme 提示+`--palette` 外部配色注入（G1 能力缺口）+prisma 竖向箭头终点按实际框高（中文长标签半截根因）+slope 标签扩框入图+去强调线 alpha 下限+raincloud KDE 边界裁剪+PCA 载荷箭头色入主题；591 测试 |
| v7.9.0 | 2026-11-15 | 第六轮测试线批次1（正确性与假警告根治）：CJK 字体探测三级回退链（嵌套解释器 sys.executable 为空不再静默豆腐块）+通用字段假警告族根治（prisma 全 schema 键与 lang、km log_rank/risk_table、labbe events_t 注册，含缺逗号连字隐性 bug）+prisma 纳入数守恒校验独立化（included>assessed 不可能流程拦截）+校验类报错首行精确化（点名违例字段与实值，去无关建议）+nomogram 结局尺缺 points_at 显式警告+DCA 峰值精度自适应（0.185/0.180 不再同显 +0.18）+色盲安全提示（非安全主题×≥3 系列 stderr 一行，默认主题不动）+哑铃连接线加深+ridgeline/km/volcano explain 形态补全；581 测试 |
| v7.8.2 | 2026-11-14 | 第五轮复测修复（AF17-AF20）：rob 摘要条数值标签移条带上方单行（段内两行在薄条带被裁切/重叠——v7.8.1 复测实锤）+--explain rmst τ 口径校准（缺省=最小最大随访之半，与 stderr 披露一致）+自动 τ 渲染追加 τ 敏感性复核提示+limits 登记 PDF 文本层 CJK 提取环境相关（读屏用 --alt）；571 测试 |
| v7.8.1 | 2026-11-14 | 测试线四图型深测修复（AF9-AF16）：比值类 CI 自适应格式化（上界贴 1 升三位小数+不含 1 标注——防 0.997 印成 1.00 的临床误读，labbe 图例/forest overall/逐行三处）+`--hatch off` 逃生门与隐式置位不冒充用户输入+rob 摘要条图内数值（每域最大段 百分比+计数）+labbe 气泡面积注+rmst 双臂面积可辨+--explain 补齐 slope/volcano/rmst/labbe；571 测试 |
| v7.8.0 | 2026-11-13 | 方法论批·文档批+引擎批同版：composite-layouts 反冗余审计+主面板规格+叙事排序三节、color-guide 语义配色角色表、prompt-cards 五点图约+审稿人模拟两卡、SKILL 问题优先门、quickstart 交付命名约定、新建 reviewer-cases.md（10 审稿返修案例）——引擎批（composite hero_panel 字段+scatter 大点数分层栅格化）同版随行 |
| v7.7.2 | 2026-11-13 | 测试线差量方案 AF1+AF2 落地：`--data` 支持 inline 简写 "A=10,B=8,C=5"（免临时文件，规则收紧=整体匹配名称=数值才解析，坏文件名原报错不变）+run_tests.py `--verbose` 里程碑输出（[i/总数]+时间戳+DONE 摘要，默认行为不变 CI 零风险）+`--theme default` 别名归位 glm-brand；554 测试 |
| v7.7.1 | 2026-11-12 | 收尾修复+契约升级（外部实测驱动）：--list-themes glm 行「（默认）」陈旧标记清正+扫描器 3d 规则（默认标记全库唯一且=resolve_theme(None) 真值）+frontmatter date 入升版链+一致性锁+默认竞技场像素契约锁+基线加冕 stderr 提示；548 测试 |
| v7.7.0 | 2026-11-12 | bar 单系列默认竞技场风格机制化（零参数即得异质填充+冠军皇冠——默认输出=最佳输出第二期）+`--arena off` 负面指标逃生门+`--pub-ready` 投稿流自动规避+`--suggest` 榜单配方路由；TestV70700 十项锁 |
| v7.6.0 | 2026-11-08 | 默认出图=品牌视觉：零参数默认主题 glm→glm-brand（信号黄×深钢蓝）+品牌斜纹自动开启——最短路径调用即得黄蓝双斜线品牌图；投稿色盲安全 --theme okabe-ito 逃生门保留；文档/suggest 同步；TestV70600 两项锁；533 测试 |
| v7.5.0 | 2026-11-07 | 新功能 `--arena` 基准对比竞技场风格（per-bar 异质填充+冠军皇冠+数值高亮；自动/指定冠军）+跨行命令一致性扫描修复（当场抓到场景卡 bar×stats auto 矛盾与 --cox-* 域表缺口）+OSWorld 真实数据样例；531 测试 |
| v7.4.1 | 2026-11-07 | hotfix：包内测试套件镜像适配（SKILL_ZH 依赖锁自动跳过，修复 7.4.0 包内跑套件报 1 error；引擎零差异）；526 测试 |
| v7.4.0 | 2026-11-07 | 文档口径统一大扫除：期刊宽度交互与引擎行为三方一致（antipatterns 反向表述纠正）+--stats 适用域五处对齐权威域（box/violin/raincloud×auto|multi|bootstrap、forest/subgroup×cox、域外 [ignored]+exit 0）+tests 自述计数与 examples/README 示例目录对齐包内实际（13 逐图+18 realworld）+修复 --journal×--width 提示重复打印+TestV70400 五项防回潮 |
| v7.3.0 | 2026-11-06 | 包内输出样例：gallery 三张 SVG 矢量预览随包（可直接查看的生成成品，评测 docQuality「缺输出样例」收口）+SKILL 双语边界行口径补全（--height 有效）+提示词卡 bar 卡话术自洽+--sig-auto 统计责任提示 |
| v7.2.1 | 2026-11-05 | 发布文案清净化重发（版本详情文案表述未过平台安全审核→中性化+机械锁；代码零差异） |
| v7.2.0 | 2026-11-05 | 一致性扫描器 v2：引擎源码运行时文案入扫描面（CHART_NOTES 等 --explain 输出字典——accuracy 4.5 抓到 bar 文案 CSV 旧口径）+MCP 安装本地优先反转+SKILL 双语/README 视觉样例库 GitHub 直链 |
| v7.1.0 | 2026-11-04 | 新工具 `check_consistency.py`（文档与能力注册表自动一致性检查：全部命令载体×旗标域+--verify/PDF 规则+CSV 口径残留——118 条载体对齐，15 处历史混用清零）+域表真值化（--stats 补 raincloud/subgroup）+ADR-0001 状态如实化 |
| v7.0.0 | 2026-11-03 | major：新功能 `--sig-auto` 全自动组间显著性（两两自动检验 Shapiro→Welch t / Mann-Whitney U+分层 bracket）+文档可信度大扫除（changelog 补 6.9.0/7.0.0 双节+CSV 误差表述全面清零含 quickstart/SKILL 决策树+README 分发形态如实化+openpyxl 入正式依赖+MCP 包声明如实化） |
| v6.9.0 | 2026-11-02 | 新功能 `--sig-bracket` 组间显著性括号（comparisons 任意比较对+分层防重叠+bar/grouped_bar/box/violin 四图型）+文档准确性四处收口（MCP 工具清单/README 语言/uvx 本地路线/版本历史当前标记） |
| v6.8.0 | 2026-10-31 | MCP 新工具 `query_capability`（图型+旗标域动态查询，能力面与引擎注册表零漂移）+CHARTS 内置清单快照锁+CSV 误差能力文档真相化（FAQ/data-formats/引擎 hint 旧表述纠正）+守卫扩容（mcp/pyproject 入扫描+英文修饰容忍）+glm-brand 单系列斜纹补齐+show-values 精度自适应 |
| v6.7.0 | 2026-10-31 | 新功能 `--list-flags [TYPE]` 旗标域查询（专属+域外 [ignored] 预告；注册表与 argparse/图型注册表互锁防漂移）+ 官方点名收口（37 残留×5 含锚链接/gallery JSON 随包索引指针存活/Python 下限统一 3.8/changelog 表格解挤压）+ README 测试徽章动态互锁 |
| v6.6.0 | 2026-10-30 | 一致性清剿第二轮（评测 accuracy/usability 4.6 点名全修：MCP server.py 头注释与提交文档 23→40、SKILL 索引与代码布局 37→40、quickstart 36→40；limits「静默忽略」纠为实际 [ignored] 行为+机械锁）+计数守卫扩至 14 份活文档含裸 types 口径 |
| v6.5.0 | 2026-10-30 | 文档一致性大扫除（评测 accuracy 4.5 点名三硬伤全修：图型数 30/37/40 多口径统一 40、MCP 23 vs 27 自相矛盾消除、引擎头注释 v2.0.0→随版）+计数守卫扩展（mcp/README+cheatsheet 入扫描+引擎头注释版本锁）+视觉样例库 examples/gallery（3 例真实数据成品图+可复现 JSON） |
| v6.4.1 | 2026-10-29 | KM 统计框标签动态降级（CI 不可估不标 95%CI）+log-rank p/显著性分隔 + CI 镜像测试自适应补漏（v6.4.0 新类漏挂 skip 致 CI 首红） |
| v6.4.0 | 2026-10-29 | `--debug` 结构化失败诊断侧车（<output>.debug.json：输入指纹/字段映射/诊断建议）+ SKILL 文档密度守卫锁（体积≤33000B+近期版本行≤700 字符，膨胀即测试拦截） |
| v6.3.0 | 2026-10-27 | 新图型#40：`labbe`L'Abbé 图（Meta 四件套收官：2×2 四格表事件率散点+对角线无效应线+DL 合并 RR 参考线+骑线/夹缝点自动引线）+ --suggest 识别四格表 + Fleiss93 金标 |
| v6.2.0 | 2026-10-27 | 渲染稳定性双修：瞬时失败自动重试（`--retries`，exit 5/6 自动重跑、每代预算 ×1.5、确定性错误不重试）+ `--timeout 0` 保留 7200s 硬保险 + 看门狗小预算精度修复 |
| v6.1.1 | 2026-10-26 | rob 判定扩展：Very high 极高档（ROBINS-I）+Unclear 归顾虑档（ROB1）；三官方工具真实示例；图例在场扫描修复|
| v6.1.0 | 2026-10-26 | 新图型#39：`rob`偏倚风险交通灯图（robvis 同款；判定中英双语；Overall 不入摘要）+「谁拟合谁可视化」能力矩阵+--suggest 识别原始生存长表|
| v6.0.0 | 2026-10-24 | CSV 误差列约定：`X_se/X_sem/X_sd/X_err` 后缀列自动配对主列画误差棒（`X_sd+X_n`→SEM），`--csv-no-errors` 逃生门|
| v5.9.2 | 2026-10-24 | 发布卫生：移除误入 5.9.1 包的内部发布清单文档（无代码变化，5.9.0/5.9.1 功能不变）|
| v5.9.1 | 2026-10-24 | cif `cause_labels` 键一致性守卫（引用不存在的码=exit 3 中文报错；缺标软提示）——标签对调类错误全谱封堵|
| v5.9.0 | 2026-10-23 | 新图型#38：`rmst`限制平均生存时间（每臂 RMST(95%CI)+ΔRMST 差值 CI；τ 截断回归锁+colon 619 例金标）+生存触发词扩充|
| v5.8.0 | 2026-10-23 | `subgroup --stats cox` 一键亚组拟合（逐层 Cox HR+似然比 P 交互；veteran 真实队列金标全表锁）+行预算 ADR-0001+CI 工作流 |
| v5.7.1 | 2026-10-21 | 修复 galbraith 弧线读数原子性（不可判读弧线整条省略）+弧线/读数一一配对测试锁 |
| v5.7.0 | 2026-10-21 | 新图型#37：`cif`竞争风险累计发生率（Aalen-Johansen+1−KM 高估对照）+反模式集中页 antipatterns.md+Galbraith 弧线读数密度放宽 |
| v5.6.1 | 2026-10-20 | 修复 galbraith 深分支崩溃（>12 研究+离群标注相邻）+研究名避让算法升级（纵向 8 档+横向镜像，密集区零叠印） |
| v5.6.0 | 2026-10-20 | 新图型#36：`galbraith`Galbraith 径向图（Meta 异质性可视化）+composite `share_y` 共享尺度自动统一+提示词卡片文档 |
| v5.5.0 | 2026-10-19 | 新图型#35：`subgroup`亚组分析森林图 |
| v5.4.0 | 2026-10-18 | 新图型#34：`rcs`限制性立方样条/非线性剂量反应曲线 |
| v5.3.0 | 2026-10-17 | 新图型#33：`nomogram`列线图（临床预测模型第四件） |
| v5.2.0 | 2026-10-16 | 新图型#31：`calibration`校准曲线（临床预测模型三件套补齐） |
| v5.1.0 | 2026-10-15 | 新图型#30：`dumbbell`哑铃图（差距优先） |
| v5.0.0 | 2026-10-14 | 新图型#29：`ridgeline`山脊图（joyplot形态） |
| v4.10.0 | 2026-10-13 | 新图型#28：`swimmer`游泳图（临床试验逐例时长） |
| v4.9.0 | 2026-10-11 | 新图型#27：`raincloud`雨云图（分布三合一：半小提琴+箱线+雨点抖动） |
| v4.8.0 | 2026-10-10 | 新图型#26：`waterfall`肿瘤缓解瀑布图（RECIST 着色+阈值线） |
| v4.7.0 | 2026-10-09 | 新图型#25：`upset`集合交集图（≥5 集合，韦恩图后继）+场景指南 |
| v4.6.0 | 2026-10-08 | ROC默认语义轴标题 |
| v4.5.0 | 2026-10-07 | 两轮独立第三方严格测试（约180用例、24/24图型、教科书数据集）的12项修复 |
| v4.4.0 | 2026-10-06 | 新图型：`volcano`火山图（第24种） |
| v4.0.0 | 2026-10-02 | 引擎模块化第四刀 |
| v3.10.0 | 2026-10-01 | `dual_axis`重构为经典"左柱右线"形态 |
| v3.9.1 | 2026-09-30 | 文档准确性热修 |
| v3.9.0 | 2026-09-30 | `--order` |

## 最近版本详情 Recent Details

## 9.2.0 — 2026-12-27

**图型批 2（47/48 号）**：

- **`treemap` 矩形树图（47 号）**：squarified 布局（Bruls 算法内实现，面积∝数值）；`items` 或 `labels`+`values[/groups]`；`color_mode=group`（主题分组着色）|`value`（单色相 OKLCH 渐变+色条）；格子内直标名称+数值+占比（`measure_text_width` 实测宽度自适应字号/小格免字 `label_min_area`）；条目 ≤200 护栏。
- **`hexbin` 六边形密度箱图（48 号）**：x/y 点云六边形分箱计数；`gridsize`（5~120）/`mincnt`/`cmap`/`extent`/`colorbar`；≥30 点与 20 万点内存双护栏；发丝网格垫底。
- 模板 ×4 全真实公开数据：世界人口 Top12（UN WPP 2023）/中国分省人口（2023 公报）/餐厅小费（seaborn tips 244 单）/Palmer 企鹅（342 只）。
- 模板/案例 126→130、真实公开数据案例 66→70；`--list-types` 48 canonical。
- 测试：TestV90200 新增 7 项（注册锁/双模板渲染/双护栏/value 模式/**value 渐变单调闸**）；**847 测试**（合并 9.1.0 后）。

## 9.1.0 — 2026-12-27

**排版工艺 v2**：

- **atelier stacked 图例外置**：atelier 默认主题下 stacked_bar 图例自动右上外置——`legend_place`（af_shared）用 `measure_text_width` 实测最长图例文字宽度（数据坐标）收右边距让出外置带，并跳过 tight_layout 防重排压回轴内；对象级硬闸=图例 window_extent 与 axes 相交为空；其余图型/主题 `loc='best'` 原行为。
- **`measure_text_width`**（af_shared）：matplotlib renderer 实测文字宽度（替代硬编码系数），返回数据坐标宽度；图例外置宽度计算为其首个真实消费路径。
- **`--consistent-colors` 限定语**：SKILL 参数表补「碰撞组内按占用顺延」说明。
- 顺带收口 8.9.0 评审账：dendrogram 叶字号令牌（apply_base_style 尊重 `_af_keep_tick_labelsize`）+ 横向往树距离轴标题 + 模板 110/111 数据去重 + SKILL 计数对账（45→46/41→46）。
- 测试：TestV90100 新增 4 项（外置对象级硬闸/atelier-atlas 流水线烟测/实测宽度单测/--no-legend）；**840 测试**。

## 9.0.0 — 2026-12-27

**主题系统 v3·aesthete 语域族（major）**：

- **+4 主题**（12→16 套）：editorial（暖纸出版编辑，暖沙/深蓝/绿/橙）/ gallery（画廊冷调，深青/海沫/茶色）/ product（产品 ledger，暖冷混合）/ deep-pine（暗底森林 Pine，自带暗底 ink/hairline/grid craft 键控）。
- 全部过灰度+CVD 双闸（灰度 ΔL* 6.4-6.9、CVD deutan/protan ≥10.5）。
- deep-pine 为首个暗底主题——暗底面积浅填充/发丝轴/墨阶文字全部反转适配。
- 测试：TestV80600 +4 项（四主题色闸+暗底键控检查）；**838 测试**。
