# NG 数字孪生与烘焙底图型判型（v2.15）——NG Digital Twin & Baked-Base Type

> 双源实证（2026-12-28）：National Geographic USA 数字版 **2026-08 / 09 / 10 三期**
> （136 / 132 / 138 页），经 `scripts/reverse_engineer_dna.py` 三型判型 + 全书逐页扫描 +
> 像素探针逆向工程。本文把「数字版期刊」这一此前四门验收必 FAIL 的刊型升级为一等公民：
> **烘焙底图型（baked）**，并固化 NG 数字孪生档案卡 `NG_DIGITAL`。

---

## 一、三型判型学（v2.15 核心升级）

任何期刊 PDF 先判型，再选测量策略。判型用 `scripts/reverse_engineer_dna.py`
（**v2.16 起默认全量逐页，不受 12 页采样约束**；`--sample N` 仅显式快速预览；
与 `journal_4k_check.py` 完全同参——同一把尺）。

| 型 | 判据（全量逐页统计） | 视觉设计载体 | 测量策略 |
|---|---|---|---|
| **vector** 矢量型 | 矢量填充总数 ≥30，或图/页 >3，或字符中位 ≥100 且非整页单图 | 矢量图元 + 文本层 | 全参数可测：边距/栏数/填充色板/字体/DPI 直接进卡 |
| **baked** 烘焙底图型 | 图/页 ≈1（0.5–3）且整页位图页占比 ≥0.6 且字符中位 ≥20 | 每页 1 张整页位图承载**全部视觉**；文本层仅承载文字 | 设计参数取自文本层；色板双源（文字色+像素采样）；cols=None；dpi=底图 DPI |
| **image** 图片型 | 字符中位 <20，或探针确认文本层不可见（diff <0.3%） | 纯位图（扫描版/无文本层） | 降级卡（sig_degraded），验收转人工；色板全靠像素采样 |

**判型流程**：`image（chars<20）→ baked（整页单图+文本候选）→ vector（兜底）→ 探针裁决`。
烘焙型候选需过**文本层可见性探针**：整页渲染 vs 仅主图渲染，差异像素占比 >0.3% 即存在
可见矢量文字（NG 09 期文字页 89.4%）。

**探针两条实测教训（勿重蹈）**：

1. **单页探针会误降级**：10 期 p34 为照片页，183 个 7pt 小字 diff 仅 0.8% <2% 旧阈值 →
   误判 image。修正：对**字符最多的 3 页**探针取 max（实测 11.8–14.0%）。
2. **chars 阈值不能设 100**：08 期 photo_fullbleed 型态占半，12 页采样字符中位仅 42.5，
   但全书逐页中位 349——视觉主导刊的采样页天然字少。阈值 20，交给探针裁决。

## 二、NG 数字孪生档案卡（NG_DIGITAL）

固化于 `journal_4k_check.PROFILES["NG_DIGITAL"]`，三期中位数口径：

```python
"NG_DIGITAL": dict(name="National Geographic USA 数字版（烘焙底图型）",
    page_pt=(495, 720), dpi=150,
    fonts_serif=["GrosvenorBook"],
    fonts_sans=["Geograph", "GeographEdit", "NatGeoBumstead", "NatGeoCaption",
                "NatGeoRiddiford", "NGTutWedge"],
    sig_colors=["#FFD201", "#FFD800", "#231F20", "#006DA6", "#CAD9C7"],
    margin_l=44.9, margin_r=46.0, cols=None, density="baked", cov_ref=1.0)
```

**三期差异表**（v2.16 全量逐页实测，`--sample 12` 采样值仅列作偏差对照）：

| 期 | 页数 | 全量边距 L/R %（采样值） | 字符中位 全量（采样） | 型态配额 全量（采样） | 特征字体 |
|---|---|---|---|---|---|
| 2026-08 | 136 | 44.5 / 47.4（40.6 / 49.3） | **349.5**（42.5） | mix 39% / photo_caption 35% / photo_fullbleed 26%（采样 50% 满版） | GeographEdit-Black、Earle-Book |
| 2026-09 | 132 | 46.6 / 43.5（44.9 / 45.6） | **967.0**（221.5） | mix 55% / photo_caption 25% / photo_fullbleed 20%（采样 33/33/33） | 封面 masthead 29pt Geograph-Black「THE END OF AGING?」 |
| 2026-10 | 138 | 46.4 / 33.5（47.5 / 46.0） | **358.0**（183.5） | mix 44% / photo_caption 31% / photo_fullbleed 25%（采样 42/33/25） | NatGeoRiddiford-Ultra、NGTutWedgeSmall-Bold、display 档 49pt |

**三期不变量（数字孪生核心）**：

- 画布 **495×720pt**（与印刷版 496×720 等宽，数字版截断 1pt）
- 每页**恒 1 张整页位图：1031×1500px @150DPI**（ICCBased 8bpc），矢量填充为 **0**
- 文本层为**可见矢量文字**（探针 11.8–14.0%，文字页可达 89.4%），字体真实可提取
- 稳定字体 8 族：`GrosvenorBook-{Regular,Medium,Semibold,RegularItal}`（serif）、
  `Geograph-Regular`、`GeographEdit-{Regular,Medium,Bold}`（sans）；期别特供
  NatGeoBumstead/Caption/Riddiford/Wedge 用于 masthead/图注/display
- 角色字号：caption ≤8pt（6.0–8.0）/ body **9.0pt**（GrosvenorBook）/ mid 13–19 /
  display ≥20（20–49pt）
- 文字色板：**#231F20**（墨）/#FFFFFF/**#FFD201 与 #FFD800 双黄变体**/#949698 与 #939598
  双灰/#9EC9DD 浅蓝；封面像素主色 #F0C000 bucket ≈22.5%（即 NG 黄框）
- 页面型态配额（**406 页全量逐页口径**）：mix 46.1%（187 页）/ photo_caption 30.3%（123 页）/
  photo_fullbleed 23.6%（96 页）；字符中位 469.0、均值 970.3；文字行槽 13,569
  （旧 12 页采样口径 photo+caption 69–80% 严重高估满版照片，已废止，见 §八）

**与 NG（印刷版）卡的关系**：两条互不覆盖的契约。用 NG 卡验收数字版必 J3/J4 双 FAIL
（边距 Δ19pp、栏 2 vs 3、图/页 1 vs ≥5、150<384DPI）——这不是刊质量差，是**刊型不同**。

## 三、烘焙底图型四门验收行为（NG_DIGITAL）

对原刊自检（10 期实测，2026-12-28）：

| 门 | 结果 | 细节 |
|---|---|---|
| J1 | **PASS** | serif 命中 GrosvenorBook / sans 命中 GeographEdit |
| J2 | **PASS** | #FFD201 精确命中（fills 空时降级用 text_colors——baked 型常规路径） |
| J3 | **PASS** | L Δ2.6pp / R Δ0.0pp / 栏 None 豁免 / 烘焙豁免图密度门 |
| J4 | **FAIL（设计内）** | 150 < 384×0.9 → 提示 superres 4× 前置（150→600DPI 等效 ≥384 目标） |

J4 FAIL 是**特性不是缺陷**：原刊底图 150DPI 即源刊上限，复刻 4K 版必须先超分。
脚本会同时打印 `[note]` 说明。**复刻产物**（超分后重建）则应四门全过。

## 四、4K 资产管线（烘焙型专用）

```
原刊页（1031×1500px @150DPI）
   │  ① superres.sh 4× 超分（150 → ≈600DPI 等效，长边 1500→6000px）
   ▼
4K 级底图（≥3840 长边）──────────────┐
   │  ② 抠图/修补（去原刊文字区域, 内容感知填充）     │
   ▼                              │ ③ 重建矢量文本层
无字底图 + 矢量文字（GrosvenorBook/Geograph/…, 9pt body, #231F20）
   │  ④ 版式重建（L 44.9%/R 46.0%, 型态配额对齐）
   ▼
复刻 PDF → journal_4k_check.py --profile NG_DIGITAL（预期四门全过）
```

要点：①底图超分是**前置硬依赖**，跳过则 J4 必 FAIL；②色板双源取值（文字色 top +
像素板 //24 量化）写入卡 `sig_colors`；③重建文本层后 J3 的边距门才有效——纯位图产物
J1–J3 假 FAIL（无文本层），验收规则同 `journal-4k-replication.md` §一。

## 五、信息图型态 → 38 科研图型映射

NG 信息图页（infographic 型态）的信息组织方式，映射到
`references/academic-chart-system.md` 的 38 图型（academic-figures v5.9.0，同 MIT-0 语系），
供「复刻 NG 信息图」时选型：

| NG 信息图型态特征 | 数据关系 | 建议图型（38 系） | 备注 |
|---|---|---|---|
| 剖面解剖（建筑/自然横切面标注） | 空间构成+标注 | `annotated-diagram`（标注图） | 配 #CAD9C7 底 + #231F20 线 |
| 数据地图（地理分布/迁移路线） | 空间分布 | `choropleth-map` / `flow-map` | 地理系列色取 #006DA6 |
| 时间轴（演化/地质年代带） | 时序演进 | `timeline` / `stream-graph` | display 档标题 20pt+ |
| 数量对比柱阵（物种/能源体量） | 类别对比 | `bar-chart` / `proportional-area` | NG 黄 #FFD201 强调 |
| 流程循环（生态/气候循环图） | 循环因果 | `cycle-diagram` / `sankey` | 箭头语言 #231F20 |
| 层级分解（结构树/组织图） | 层级 | `tree-diagram` / `icicle` | — |
| 多指标小倍数（分期对比格） | 网格对比 | `small-multiples` | 3 栏栅格对齐印刷版 |

烘焙型注意：原刊信息图已烘焙进位图，复刻时**不要直接超分后贴回**（文字不可编辑、
DPI 不达标）——应提取数据语义后用 38 图型重建矢量版，走 `figure-bridge.py` 五门验收
（含 G5 4K），再合成进复刻页。

## 六、逆向工程工作流（任意期刊 → DNA 卡）

```bash
# 1) 判型 + 出卡（v2.16 默认全量逐页；--sample 12 仅作快速预览）
python3 scripts/reverse_engineer_dna.py <magazine.pdf> --out <dir> --name "MY_MAG"
# 输出 dna_card.json（判型证据 + PROFILES 同 schema 卡）+ dna_card.md + dna_pages.json（逐页明细）

# 1b) 需要逐页数字孪生与完全复刻时
python3 scripts/ng_digital_twin.py --scan <magazine.pdf> --out <dir>
python3 scripts/ng_digital_twin.py --replicate <magazine.pdf> --demo-pages 1,10,47 --out <dir>

# 2) 把 dna_card.json 的 card 字段粘进 journal_4k_check.PROFILES（键用输出建议的 profile_key）

# 3) 该刊自此可进四门验收闭环
python3 scripts/journal_4k_check.py <rendered.pdf> --profile MY_MAG
```

`dna_card.json` 内含：判型（type + 证据）、档案卡（card）、双源色板、型态配额、角色字号、
4K 管线 note、（烘焙型）文本层探针结果。**未经判型直接套用他刊卡是 v2.15 前最常见的
假 FAIL 根因**（如 NG 印刷版卡验数字版）。

## 七、已知边界

- **baked 型 J3 栏数/图密度门豁免**：视觉已烘焙，30pt bin 聚类与图密度对烘焙型无意义；
  版式复核改用型态配额（**全量 406 页基准带：mix 40–48% / photo_caption 28–34% /
  photo_fullbleed 20–27%**；旧 12 页采样口径 photo+caption 69–80% 已废止）。
- **像素色板为量化值**：//24 量化 bucket（#F0C000 实为 #FFD201 邻域），入卡前以
  text_colors/fills 交叉校正；J2 的 RGB 距离 ≤36 门可吸收量化误差。
- **超级刊型混合**（前半烘焙 + 后半矢量）不在本版判据内：以占比多数定型，人工在
  dna_card.md 备注混合区间。
- magcorpus 语料脚本位于技能外工作区（v2.15 起以 `reverse_engineer_dna.py` 为
  技能内自包含逆向工具，magcorpus 仅作历史参照）。

---

## 八、v2.16 全量逐页数字孪生（406 页零采样实证）

> **动机**：用户最高优先级指令「不受 12 页采样约束」「系统吸收完整完全复刻」。
> v2.15 的档案卡与型态配额均基于 12 页采样；对 2026-08/09/10 三期全部
> **136 + 132 + 138 = 406 页**逐页扫描后，证实采样口径在型态配额、字符中位、
> 边距与字体栈上均产生实质性偏差，不能用于完全复刻定稿。

### 8.1 12 页采样 vs 全量逐页偏差对照（同一把尺）

| 指标 | 08 期采样 → 全量 | 09 期采样 → 全量 | 10 期采样 → 全量 |
|---|---|---|---|
| 字符中位 | 42.5 → **349.5** | 221.5 → **967.0** | 183.5 → **358.0** |
| 边距 L/R % | 40.6/49.3 → **44.5/47.4** | 44.9/45.6 → **46.6/43.5** | 47.5/46.0 → **46.4/33.5** |
| photo_fullbleed 占比 | 50% → **26%** | 33% → **20%** | 25% → **25%** |
| mix 占比 | 33% → **39%** | 33% → **55%** | 33% → **44%** |
| sans 家族数 | 2 → **4** | 2 → **5** | 6 → **6** |
| 文本层探针 | 11.8% → **16.4%** | 14.0% → **16.7%** | 14.0% → **15.1%** |

**关键结论**：08 期采样把满版照片高估近 2 倍（50% vs 26%），09 期字符中位低估 4.4 倍；
三期中位边距由 44.9/46.0 修正为 **46.4 / 43.5**，`NG_DIGITAL` 卡已同步回哺。
规则：**档案卡定稿与完全复刻一律全量；`--sample 12` 仅作命令行快速预览，不得交付。**

### 8.2 406 页全量不变量

- 型态：mix **187 (46.1%)** / photo_caption **123 (30.3%)** / photo_fullbleed **96 (23.6%)**
- 字符：中位 **469.0**、均值 **970.3**；cov 中位 1.0；文字行槽 **13,569**（33.4 行/页）
- 字体按字符量：`GrosvenorBook` 276,912（serif 绝对主力）/ `GeographEdit` 102,508 /
  `Geograph` 5,353 / `NatGeoRiddiford` 2,396 / `NGTutWedgeSmall` 1,633 / `Earle` 1,551 /
  `NatGeoBumstead` 1,061 / `NatGeoCaption` 929 / `NatGeoMolinari` 369
- 字号：9.0pt 占绝对主力（263,725 字符），8.0pt 次之（46,072）
- 文字色：`#231F20` 333,343 / `#FFFFFF` 49,730 / `#FFD201` 999 / `#FFD800` 753；
  像素板三期共同出现 **#FCCC0C**（NG 黄真实像素值）与 #FCFCFC

### 8.3 `ng_digital_twin.py` 三动作闭环（v2.16 新增）

| 动作 | 命令 | 产出 |
|---|---|---|
| `scan` | `--scan <pdf> --out <dir>` | `twin_manifest.json`（全量逐页行槽/位图/边距/4K 需求）+ `twin_map.md`（406 页页面地图） |
| `replicate` | `--replicate <pdf> --pack <slots.json> --out <dir>` | `base_1to1.pdf`（1:1 Form XObject 底版）+ `replicated.pdf`（覆盖式替换） |
| `verify` | 内置于 `replicate`（复用 `exact_replication.verify`） | `verify.json`：`verdict=PASS` 且 `worst_outside_change_ratio=0.0` |

10 期 3 页实测（第 1/10/47 页，中文槽位）：应用 3 槽、`verdict=PASS`、
`worst_outside=0.0`、未改动 135 页 **100% 相同**。

### 8.4 三条新增硬教训（已内置脚本）

1. **CJK `insert_textbox` 实际行高约 1.6×字号**（不是 1.2×）：`fit_size()` 对 `china-s`
   采用 **1.7×保守系数**（Latin 1.25×），且**容量预判先于覆盖矩形**；若先画覆盖再试排，
   失败时会留下「覆盖已落、文字未落、mask 未登记」的槽位外漂移（实测 p10/p47 即此根因）。
2. **4K 目标 DPI 必须与 J4 同源**：`max(min_long/长边in, 2160/短边in)`；
   NG 495×720pt 得 **384dpi**（×2.56 超分，superres.sh 4× 得 600DPI 等效），
   误按页宽达 3840 会算成 559dpi，破坏「同一把尺量三次」。
3. **1:1 底版零差异不代表覆盖安全**：`replicate_1to1` 对原刊 138 页实测 0 页差异，
   但槽位未登记时任何覆盖都会让 `untouched_pages_identical=False`；
   `verify` 的未改动页检查是覆盖式替换最灵敏的哨兵。

### 8.5 科研图表级映射的全量依据

406 页全量中 `mix` 占 46.1% 且文字行槽 33.4 行/页——说明 NG 数字版并非「纯照片刊」，
而是**照片驱动 + 高密度图文混排**，其信息图/图表盒主要嵌于 `mix` 页。
复刻信息图时按 §五 映射到 38 科研图型，并用 `figure-bridge.py --resolution 4k --verify`
出矢量真图（G1–G5 五门），再以槽位方式注入 `twin_manifest.json` 登记的图表区域，
禁止直接超分烘焙位图中的信息图充数。
