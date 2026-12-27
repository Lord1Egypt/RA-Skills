# 技能路由索引

版本：以 `manifest.json` 为准（本文不再单独维护版本号，避免与主版本漂移）

## 默认入口

| 需求 | 读取 | 入口 |
|---|---|---|
| 大图快速读取、关键词、编号、图框 | `SKILL.md` | `python3 scripts/run_cad.py cad_scan` |
| 小图实体树、SVG、整树统计 | `SKILL.md` | `python3 scripts/run_cad.py read_cad` |
| DWG 转 DXF / 批量转换 | `docs/conversion-and-normative.md` | `python3 scripts/run_cad.py convert_dwg` |
| 说明、构件规则、规范引用初解 | `docs/conversion-and-normative.md` | `python3 scripts/run_cad.py cad_interpret` |
| 规范/图集元数据与输入缺口 | `docs/conversion-and-normative.md` | `python3 scripts/run_cad.py cad_normative` |
| 装饰识图、房间/洞口/做法候选、投影校验 | `packs/descriptive-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_descriptive_geometry` |
| 安装识图、系统/路由/设备/立管候选、竖向路由、系统拓扑、连通性审计 | `packs/mep-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_mep_geometry` |
| 结构识图、梁/板/柱/墙/基础/楼梯/洞口/配筋/编号/节点/轴网候选、块内原始几何（--with-block-expand）、证据坐标 | `packs/structural-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_structural_geometry` |
| 总图/场地识图、红线/道路/停车/挡墙/边坡/管线/标高/桩号/坐标候选、证据坐标 | `packs/site-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_site_geometry` |
| 塔吊布置识图、INSERT 仿射回转中心、型号/臂长候选、圆旁证（不作臂长） | `packs/crane-layout/SKILL.md` | `python3 scripts/run_cad.py cad_crane_geometry` |
| 园林景观识图（种植/苗木图例/铺装闭合域/硬景）、植物名乔灌地被候选、无意义块的几何指纹兜底、铺装图层闭环+尺度过滤+区块聚合候选、DXF 块内铺装/块引用回退、证据坐标、DWG 块名净化（--dwg-dxf-fallback 自动转 DXF 复扫） | `packs/landscape-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_landscape_geometry` |
| 设计院图例校准（用户提供新设计院图纸→扫块名→生成 plant_block_aliases 覆盖→按院别复验） | `packs/landscape-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_landscape_calibrate` |
| 园林 PDF 识图（苗木文字+规格，矢量/扫描 PDF 分流，PDF 几何仅 review） | `packs/landscape-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_landscape_pdf` |
| 给排水/暖通深化识图、管道/风管/设备/支吊架/管径/标高/编号候选、证据坐标 | `packs/hvac-plumbing-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_hvac_plumbing_geometry` |
| 精装修/室内深化识图、饰面/做法/材料/标高/节点候选、证据坐标 | `packs/interior-finish-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_interior_finish_geometry` |
| 幕墙专业识图、立柱/面板/开启/埋件/分格/标高候选、证据坐标 | `packs/curtain-wall-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_curtain_wall_geometry` |
| 人防工程识图、防护门/通风/电气/洗消/抗力等级/标高候选、证据坐标 | `packs/civil-defense-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_civil_defense_geometry` |
| 预制装配深化识图、预制构件/预埋/连接/编号/桁架筋候选、证据坐标 | `packs/precast-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_precast_geometry` |
| 电气识图、系统/路由/回路/设备/规格/防雷接地/消防/弱点/智能化候选、证据坐标 | `packs/electrical-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_electrical_geometry` |
| 钢结构识图、构件/截面/连接/材料/涂装/节点候选、几何与连通性 | `packs/steel-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_steel_geometry` |
| 市政专业识图、道路/桥隧/管网构件、材料、桩号/标高/坐标候选、几何与连通性 | `packs/municipal-geometry/SKILL.md` | `python3 scripts/run_cad.py cad_municipal_geometry` |
| 长度/面积/体积测量候选、比例单位校验、计算式与证据 | `packs/measurement-candidates/SKILL.md` | `python3 scripts/run_cad.py cad_measure` |
| 图层/块语义、块实例关联、低内存上限控制 | `SKILL.md` | `python3 scripts/run_cad.py cad_semantics` |
| 图纸变化对比、图层/块/文字/几何增删与移动 | `SKILL.md` | `python3 scripts/run_cad.py cad_compare` |
| 按图签切分图幅、每张图的图号/图名/实体数/范围/幅面、两份文件图号集合比对（找缺图） | `SKILL.md` | `python3 scripts/run_cad.py cad_sheet_frame` |
| 图纸卫生体检、外项目残留簇审计、乱码文字分档、脏块名告警、编号唯一化、干净 DXF 副本与剔除台账 | `SKILL.md` | `python3 scripts/run_cad.py cad_hygiene` |
| PDF 出图版页清单：每页幅面/文字层状态/图号与图名候选，可与 DWG 图幅集合按分册比对找缺图 | `SKILL.md` | `python3 scripts/run_cad.py cad_pdf_pages` |
| 间距候选：同类设备编号点间距与跳格、设备到围墙/红线/道路边线的最近距离（点距不等于净距，边界残缺时报警） | `SKILL.md` | `python3 scripts/run_cad.py cad_clearance` |
| 土方数据盘点：方格网（与轴网区分）、等高线（Z 高程通道 + 平面表达通道，反算等高距）、断面、标高格点识别，给「读到什么 / 缺什么 / 这批数字可不可信」（不判算法、不出量）；**断面成果表**（桩号 / 填挖高度 / 填方面积 / 挖方面积）成 CSV，与图签自述断面数对账 | `SKILL.md` | `python3 scripts/run_cad.py cad_earthwork` |
| 交图清单：一次跑完测绘 / 坐标表 / 高程 / 土方，合成「能交什么（带可信度）｜要留意｜缺什么｜分项报告」 | `SKILL.md` | `python3 scripts/run_cad.py cad_digest` |
| 楼层表提取：从结构图「层高表」抄层号 / 结构标高 / 建筑标高 / 层高；层号字体乱码时按可读层号锚点推序并标 `name_source`，层高与标高差不符合的行单独列出。只抄不验算 | `SKILL.md` | `python3 scripts/run_cad.py cad_floor_table` |
| 施工段划分依据盘点：后浇带 / 伸缩缝 / 沉降缝 / 施工缝 / 加强带在哪、几条、多长、间距多少，按方向归并成平行带；可叠楼层依据。只报位置不判该分几段；机电同名层排除、填充层去重、多平面混排只报数量 | `SKILL.md` | `python3 scripts/run_cad.py cad_construction_joint` |
| 测绘要素识读：坐标标注配对、X/Y 轴习惯（测量 X=北/Y=东 与 CAD 相反）、坐标系、控制点/水准点/桩号、坐标标注可用性（范围包含比） | `SKILL.md` | `python3 scripts/run_cad.py cad_survey` |
| 坐标提取：把总平图/坐标图的点位与标注提成坐标表（点号、图面坐标、北坐标、东坐标、高程），判图属于「坐标图直接取」还是「施工图须换算」，多份平面按组归属 | `CAPABILITIES.md` | `python3 scripts/run_cad.py cad_coords` |
| 高程通道体检：Z 定性（terrain/scattered/symbol-layered/flat）、单位判定、高斯投影带号与中央子午线推算、高程基准线索（土方与测绘的前置） | `SKILL.md` | `python3 scripts/run_cad.py cad_elevation` |
| 本机真实 DWG 回归（电气/消防/弱点/智能化/结构/总图场地/给排水暖通/精装修/人防/幕墙/预制装配）、真图清单脱敏复核 | `SKILL.md` | `python3 scripts/run_cad.py run_real_dwg_regression` |
| PDF 图纸识图候选（本机分流 + 本地 OCR，pdf_vector/raster/hybrid，两级缓存） | `SKILL.md` | `python3 scripts/run_cad.py cad_pdf_ocr` |
| 矢量 PDF 原生文字坐标候选（x/y/width/height/font/page，PDF 点单位，不参与测量） | `python3 scripts/run_cad.py cad_pdf_vec` | `scripts/cad_pdf_vec.py` |
| 桥梁/隧道/道路交通识图、桥墩/桥台/隧道洞口/路线/交通设施候选、桩号/坐标/图纸类型证据 | `packs/bridge-tunnel-road-traffic/SKILL.md` | `python3 scripts/run_cad.py cad_bridge_tunnel_road_traffic` |
| 桩基/基坑/边坡识图、桩位/支护/锚索/挡墙/护坡/监测候选、桩号/标高证据 | `packs/pile-foundation-slope/SKILL.md` | `python3 scripts/run_cad.py cad_pile_foundation_slope` |
| 门窗/楼梯/保温/防水识图、门/窗编号/楼梯扶手表/保温层/防水层候选、标高/编号证据 | `packs/doors-windows-stairs-insulation-waterproof/SKILL.md` | `python3 scripts/run_cad.py cad_doors_windows_stairs_insulation_waterproof` |
| 防火/无障碍/绿建节能识图、防火分区/疏散路线/防火门卷帘/无障碍坡道/绿建/海绵/光伏候选、编号/标高证据 | `packs/fire-prevention-accessibility-green-energy/SKILL.md` | `python3 scripts/run_cad.py cad_fire_prevention_accessibility_green_energy` |
| 新能源场站（储能/光伏/风电）识图、电池舱/PCS/箱变/分接箱/预制舱/电缆沟/防火墙/场平/道路候选、光伏组件/组串/逆变器/汇流箱/支架/方阵候选、风机/塔筒/叶片/机舱/风机基础/集电线路候选、能源类型判定（不写死储能）、容量台账（项目/单机/逆变器/组件功率/组件数量）、容量自洽校验（总容量÷单元容量反推台数）、编号唯一化、一拖多按配比、图纸清单与双版比对、指标表与技术参数候选 | `packs/new-energy-site/SKILL.md` | `python3 scripts/run_cad.py cad_new_energy_site` |
| 发布前预检（全量自测 → 契约校验 → 脱敏扫描 → 可选真图回归） | `python3 scripts/run_cad.py run_preflight` | 入口脚本 |
| 统一自测/回归闭环（doctor + 全量 unittest + schema/cad_validate + 样例/坏文件 + 可选真图回归，三合一报告） | `python3 scripts/run_cad.py self_test` | 入口脚本 |
| 五件套联动 qto-project/v1：项目主键/目录/占位/校验 | `docs/qto-linkage.md` | `python3 scripts/run_cad.py qto_validate` |
| qto 项目初始化/包装/占位工具 | `docs/qto-linkage.md` | `scripts/qto_project.py` |
| SkillHub 轻量包安装/样例重建（chmod、PyPI 零配置、generate_sample） | `README.md` | `python3 scripts/run_cad.py setup`、`python3 scripts/run_cad.py install_vendor`、`scripts/generate_sample.py` |
| 统一候选契约、置信度分层、复核原因、交接 JSON 校验 | `SKILL.md` | `python3 scripts/run_cad.py cad_validate` |
| 可靠性策略、快速失败、超时/内存看门狗、PDF 复核截图 | `docs/reliability.md` | `python3 scripts/run_cad.py cad_scan`、`python3 scripts/run_cad.py cad_batch`、`python3 scripts/run_cad.py cad_pdf_ocr` |
| lis-skill-bus 安装、push/pull、路径优先级、核心 section | `docs/bus-integration.md` | `python3 scripts/run_cad.py cad_statesync` |
| 批量识图台账、断点续跑、逐图失败记录 | `docs/batch-workbook.md` | `python3 scripts/run_cad.py cad_batch` |
| 跨图聚合、图纸关系、轴网核对、钢筋牌号 | `packs/cross-drawing-aggregation/SKILL.md` | `scripts/project_aggregate.py`、`scripts/drawing_relation.py`、`scripts/rebar_grade.py` |

## 测绘 / 土方：四个入口的执行顺序

四个入口（`cad_elevation` / `cad_survey` / `cad_coords` / `cad_earthwork`）吃的是**同一份 detail JSON**，
不要扫四遍。开关取并集，一条 `cad_scan` 全打开：

```bash
cad_scan 图.dwg --with-mtext --with-insert --with-points \
  --with-geom --with-geom-layer --with-z --detail-json 图_detail.json
```

然后按这个顺序跑——**前两步是前置判定，不能跳**：

| # | 入口 | 判什么 | 失败/读不到时怎么办 |
|---|---|---|---|
| 1 | `cad_elevation` | Z 能不能当地形、单位是米还是毫米、哪套高斯投影带 | 判成 `flat` / `symbol-layered` → 这图没有可用 Z，后面土方只报「图上没有」，不要硬撑 |
| 2 | `cad_survey` | X 是北还是东、坐标系声明、控制点/水准点 | 位数判据失效（地方独立坐标系）→ 交给 `cad_coords` 按空间簇+拟合，残差如实报 |
| 3 | `cad_coords` | 把点提成表（点号 / 图面坐标 / 北坐标 / 东坐标 / 高程） | 必须先有第 2 步的轴向结论，否则北东对调——实测会把整个场地错 2927 公里 |
| 4 | `cad_earthwork` | 方格网 / 等高线 / 断面 / 高程点在哪、多少、可不可信 | 只陈述数据缺口，不给「够不够算」的结论 |

**为什么是这个顺序**（不是随便排的，各自 docstring 里有依赖声明）：

- `cad_elevation` 自称「土方与测绘的前置判定」，`cad_survey` 自称「第一件事是判 X 是北还是东」——两个都是前置。
- `cad_coords` 明说「前面 `cad_survey` 只判了…没出表，这一步补上」，即 **3 依赖 2**。
- `cad_earthwork` 认的是「图上有没有带 Z 的几何」，即 **4 依赖 1**。

只想一次出齐，用 `cad_digest`（一次跑完测绘 / 坐标表 / 高程 / 土方，合成「能交什么｜要留意｜缺什么｜分项报告」），它内部同样按这个顺序。

## 资源

- `CAPABILITIES.md`：能力与边界索引；先读主入口，不必默认展开历史细节。
- `packs/mep-geometry/rules.json`：安装专业识图规则；只保存识别模式和证据边界。
- `packs/hvac-plumbing-geometry/rules.json`：给排水/暖通深化识图规则；只保存识别模式和证据边界。
- `packs/interior-finish-geometry/rules.json`：精装修/室内深化识图规则；只保存识别模式和证据边界。
- `packs/curtain-wall-geometry/rules.json`：幕墙识图规则；只保存识别模式和证据边界。
- `packs/civil-defense-geometry/rules.json`：人防工程识图规则；只保存识别模式和证据边界。
- `packs/precast-geometry/rules.json`：预制装配深化识图规则；只保存识别模式和证据边界。
- `packs/structural-geometry/rules.json`：结构识图规则；只保存识别模式和证据边界。
- `packs/site-geometry/rules.json`：总图/场地识图规则；只保存识别模式和证据边界。
- `packs/electrical-geometry/rules.json`：电气专业识图规则；只保存识别模式和证据边界。
- `packs/steel-geometry/rules.json`：钢结构识图规则；只保存识别模式和证据边界。
- `packs/municipal-geometry/rules.json`：市政专业识图规则；只保存识别模式和证据边界。
- `packs/crane-layout/SKILL.md`：塔吊布置识图、INSERT 仿射、型号/臂长证据与边界。
- `packs/crane-layout/rules.json`：塔吊块名/图层/型号/臂长匹配规则与阈值。
- `packs/measurement-candidates/SKILL.md`：测量候选契约、比例单位规则和专项算量交接。
- `docs/reliability.md`、`docs/bus-integration.md`、`docs/batch-workbook.md`：低频操作细节，按需读取。
- `packs/cross-drawing-aggregation/SKILL.md`：跨图聚合与钢筋牌号规则。
- `schemas/candidate-v0.schema.json`：统一候选 JSON Schema；识图与测量输出先经 `python3 scripts/run_cad.py cad_validate` 校验。
- `schemas/qto-project-v1.schema.json`：五件套联动契约 schema；项目目录校验经 `python3 scripts/run_cad.py qto_validate`。
- `rules/standards.json`：规范/图集元数据、版本状态和资料入口；不保存全文。
- `scripts/tests/`：完整包内的识图行为回归（unittest discover）。**轻量发布包不随附此目录**（SkillHub 文件数上限），缺失时 `self_test` 跳过不判失败；轻量包里改跑 `tools/test_*.py` 专项回归。

> 结构混凝土/钢筋算量、梁板柱墙算量流水线已迁到 tujian-suanliang。本技能不再路由 quantity-pipeline。
| 单图结构化模型转储：模型空间 + 全部块定义（TEXT/MTEXT/INSERT+ATTRIB+矩阵/DIMENSION 几何/LINE/LWPOLYLINE）→ `cad-model/v1`；下游预处理（门窗实例、做法/窗台/互校依据）消费 | `SKILL.md` | `python3 scripts/run_cad.py cad_model` |
