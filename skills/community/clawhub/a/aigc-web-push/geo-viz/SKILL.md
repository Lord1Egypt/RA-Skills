---
name: geo-viz
description: >-
  地理主叙事或分镜需真地图/线网/区位/地形/地球/地理数据时加载。
  按用户提示词智能选路径与镜头：无 Key 默认本地；Web 服务 Key 增强本地路线；Web 端 Key+安全密钥且要真高德推镜（路线或关键帧时间轴）才在线，否则可本地。
  用户点名从其点名；未点名则据主题与画面需求判定，勿套固定片单。
version: 3.9.3
---

# geo-viz · 地理与数据可视化成片

> **坐标系红线（先于一切）：** 凡在高德/腾讯底图或高德算路上叠加 OSM、GeoJSON、WGS-84 的线面点——包括脱离模板手写的任何地图镜头——必须统一转 GCJ-02（或反向转 WGS-84），否则河道、道路、边界偏移 300–700 米。模板内用 `"crs"` 字段自动处理；手写时用 `scripts/lib/china-coords.mjs`。

## 何时启用

读用户提示词：主叙事是真实地点、真线网、地形、地球、城市区位、天体或地理数据 → 启用。
**经济转型、产业园区、交通枢纽、流域分布、文旅路线、区域对比类题材默认涉及空间分布与区位，命中即启用**——不要因题材披着「产业」「经济」外衣就漏掉地理镜头。
旁白顺带提地名、概念示意、普通 KPI → **不启用**。
删掉所有地图类镜头后片子还讲得通 → 只做需要的几镜；讲不通 → 整段地理片。

## 智能判定（先于一切模板步骤）

用户**指定**了路径、镜头、在线/本地、某 Key → **照做**。
用户**没指定** → 按提示词主题与画面需求自行判定，**禁止**照抄固定片单（不要不管题材一律套同一套城市镜头顺序）。

### 1）出片路径

| 条件 | 选择 |
| --- | --- |
| 无任何高德 Key | **本地渲染**（默认） |
| 仅有 Web 服务 Key（`amapWebServiceKey`） | **本地渲染** + 取数时用高德路径（底图仍 OpenFreeMap；在线 `map-live` 的 prepare 还可地理编码） |
| 有 Web 端 Key + 安全密钥，且提示词要**真高德推镜**（沿路线 / 区位关键帧 / 城区楼块） | **在线渲染** |
| 有 Web 端 Key，但主题是区位/数据/全球网/山河/多镜组合等 | **本地渲染**（Key 可留着，不必为有 Key 就上在线） |
| 两套 Key 都有 | 看提示词要不要「真高德导航画面」：要 → 在线；要多镜可控离线片 → 本地 |

未给 Key → 直接本地，**勿追问**要不要在线。细则见 `references/map-live.md`。

**Key 的收益（不阻塞流程，但要让用户知道）：** 免 Key 路径用开放数据即可跑通全球/全国/大尺度题材；但免 Key 影像是 EOX Sentinel-2 2016（约 10 米精度），放大到中国国内城市、街道、地标近景会糊，且年份偏旧。主要拍**国内城市近景、高清实景或快速推镜**时，建议用户在 `~/.cache/geo-viz/credentials.json`（或技能 `config.json` 的 `geoKeys` / 作品 `credentials.json`）里配好免费 Key：高德 Web 端 Key + 安全密钥解锁真高德在线推镜（2.5D 楼块、精准算路），天地图 `tk` 解锁国内高清卫星瓦片（与公开 DEM 天然对齐）。无 Key 用户明显在拍国内近景时正常出片，交付时顺带提示一句配 Key 可显著提质。

**Key 存放（配一次，处处生效）：** 三层回退——作品 `credentials.json`（最高优先，单片覆盖）→ 机器级 `~/.cache/geo-viz/credentials.json`（取数与在线 prepare 都会自动读取/补齐，跨会话跨作品生效，**推荐用户配这里**）→ 环境变量。此外技能根 `config.json` 的 `geoKeys` 节可作集中存放：Agent 新建作品时把其中的 Key 同步进作品 `credentials.json` 与机器级存储。Key 永远不进技能仓库、不进 `runtime/config.js`（`amapWebServiceKey`/`tiandituTk` 仅 Node 取数）。

### 2）镜头（本地渲染时）

1. 从提示词拆出每一段要讲什么（在哪 / 长什么样 / 分布 / 变化 / 数字 / 联系 / 路线）。
2. 按提示词在「镜头菜单」里**自动选合适镜头**（该用几个用几个，该加就加；表是菜单不是剧本）。
3. 用户没提、也讲不出内容的镜不要硬塞。只要一个画面 → 可直接渲单个合成。

### 3）本地渲染在说什么

本地 = 把 `remotion-geo-starter` 拷进作品 `remotion/`，用开放底图/影像/DEM（及可选高德**服务**算路）预拉到 `public/geo/`，**离线**用 Remotion 渲成片。不跑高德 JS、不录浏览器。适合：城市区位、线网、数据大屏、地球网络、山河航拍、多尺度组合等。有服务 Key 时路线更贴国内；没有也能用 OSRM 做完。

### 在线渲染（判定选用后）

工程：`map-live/` + `map-live-wrap/`；凭证：`amapWebKey` + `amapSecurityJsCode`。
`npm run check` → `serve` + `record`（关键帧时间轴 + 原生 `setZoomAndCenter` + `__renderAt` 逐帧截图）→ wrap → `out/<主题>.mp4`。
加载 AMap 前 `forceWebGL`；`zoomEnable:true`；预览与交片同一时间轴（`smooth` 只影响路线→timeline 烘焙）。时长跟用户。硬限制：无开发者全景；楼块需硬件加速。细则见 `references/map-live.md`「高德在线推镜」。

### 本地渲染（判定选用后）

1. 拷贝模板为作品 `remotion/`，`npm install`，读模板 `README.md`（HyperFrames 见 `references/hyperframes.md`）。
2. 按提示词写 `film.json`（顺序、转场、`task`/`beat`）与用到的 `scenes.config.json` 节；地名/坐标/标题全部换成片内容；高德/腾讯坐标标 `"crs": "gcj02"`。配色 `theme.preset`、语言 `locale`。
3. `npm run data -- film` →（若有 Blender 镜再跑 blender）→ `still` / `check -- frames` → 配乐写入 `film.json` → `render` → `check` → 成片到作品 `out/<主题>.mp4`。过 `references/checklist.md`。

## 镜头菜单（按提示词挑选，非固定顺序）

| 提示词大致在讲 | 可考虑的镜头 |
| --- | --- |
| 城市/园区/楼宇/天际线 | `CityMassing`、`CityPlan`、`LocationRings`；要全国定位加 `ChinaLocator` |
| 指标/分布/热力/填色 | `PointDensity`、`ChinaChoropleth`、`GeoLayers`、`DataDashboard` |
| 全球网络/物流/航线 | `GlobeNetwork`、`GlobeRoute`、`FlowMap` |
| 高铁/高速/电网等线网 | `ChinaLocator`、`GeoLayers` |
| 山河/峡谷/旅游地貌 | `SpaceZoom`、`TerrainFlyover`、`RiverBasin`、`TerrainPlate`、`BlenderFlyover` |
| 从太空落到地点 | `SpaceZoom` |
| A→B 路线、轨迹 | `RouteMap`、`TrackMap`、`GlobeRoute`（要真高德街景感漫游且有 Web 端 Key+安全密钥 → 改走在线） |

叙事任务 `task` → 可选镜（以 `src/scene-list.json` 的 `tells` 为准）：

| `task` | 讲什么 | 镜头 |
| --- | --- | --- |
| `where` | 在哪 | `ChinaLocator`、`LocationRings`、`CityPlan`、`GlobeRoute`、`RouteMap`、`RiverBasin`、`SolarSystem`、`SpaceZoom` |
| `looks` | 长什么样 | `CityMassing`、`Landmark`、`SatelliteCompare`、`TerrainFlyover`、`BlenderFlyover`、`TerrainPlate`、`SpaceZoom` |
| `spread` | 怎么分布/铺开 | `GeoLayers`、`PointDensity`、`CityPlan`、`ChinaChoropleth`、`ChinaExtrude`、`Choropleth` |
| `change` | 随时间变 | `SatelliteCompare`、`GeoLayers`、`BubbleTimeline`、`PointDensity`、`TrackMap`、`SolarSystem` |
| `numbers` | 数字 | `DataDashboard`、`ChinaChoropleth`、`ChinaExtrude`、`Choropleth`、`BubbleTimeline`、`FlowMap`、`PointDensity` |
| `links` | 对外联系 | `LocationRings`、`GlobeNetwork`、`GlobeRoute`、`FlowMap`、`DataDashboard` |
| `route` | 路线/河道/轨迹 | `RouteMap`、`GlobeRoute`、`RiverBasin`、`TrackMap`、`GeoLayers`、`CityPlan`、`TerrainFlyover`、`BlenderFlyover` |

**题材举例**（可拆可并，**非镜序**，勿整表照抄）：区位与天际线、线网建设、企业全球网、省情数据、交通出行、国际航线、城市变迁、地标工程、天文、山河旅游、灾害路径、国际比较、人口/门店分布——见提示词自选，参考镜头一览表字段即可。

### 组镜质量约束（`npm run check -- plan`）

- **真实**：≥3 镜或有 `looks` 时，至少一镜影像/三维（`source: imagery`）；不得用手绘冒充真线网/真地形。
- **尺度**：≥3 镜时至少跨两级尺度；开场贴本片主尺度。
- **片头/片尾卡**：按本片主尺度与用户意图选 `visual`，默认 `clean`（或不写）。本地/城市/区域叙事 → `clean`；要用本片已有影像/地形铺底 → `"visual": "image"` 并写 `image` 路径；叙事本身是全球、洲际或太空开场 → `globe`（并设 `center` 对准主题）。用户点名从其点名。
- **变化**：同镜不连用；不连续三镜同素材同尺度。
- **数据**：成片不用 `"sample": true` 的示例数；无真实数据的单镜可保留 sample 并自动标「示例数据」。
- **叙事**：每镜必有 `task` + `beat`，且镜头能讲该 task。
- 用户只要某种画面时，用 `film.json` 的 `waive` 写明豁免理由。
- 长航线只飞精彩一段；全片署名在片尾卡合并短行；地形须铺满视野、不露板边。
- 转场跟尺度走（`zoom-in` / `zoom-out` / `push-left` / `wipe` / `dip` / `fade` 等）；时长见各镜默认秒数，改配置节秒数后重跑对应 `data`。

**空间叙事转场语法（地理主段默认组织方式，按内容可裁剪）：** 局部对象 → 拉远至省/市级区位边界锚定（让观众知道在哪）→ 沿真实路径匀速生长（控速防飙车，见模板速度检查）→ 推近落位目标。跳跃式硬切只用于明确换话题处。

**底图净化（去导航录屏味）：** 拍视频不是用地图软件。无论高德在线还是本地渲染，底图默认只留干净的影像/地形层——高德在线默认关闭 `RoadNet` 与 POI，本地矢量底图按模板去掉 symbol 图层；高德矢量平面若作为路网镜头使用，应选简洁/暗色样式，不让无关信息抢戏。画面上只由程序叠加本片核心的 2–3 个标注与发光轨迹，水印控件一律不出现。三维地形镜头避免素面硬贴与过重白雾遮罩：统一配合大气雾效与色调校正，重点山河主镜头优先走 `BlenderFlyover` 侧光薄雾预渲。

**卫星影像和谐化（与图商 / Key 无关）：** 先按题材与尺度选影像源，再以本片主题色为基准统一调色：影像退后、偏色被校正，路线 / 边界 / 标签保持可读；三维晕渲只辅助读形，不能出现石膏感 / 浮雕感。出片前抽代表帧检查绿色偏色、镶嵌条带、混源接缝与晕渲重量；任一项抢戏就换源、换尺度或重新调色。Key 决定可用数据源与在线高德能力；调色流程在各数据源间保持一致。细则见 `references/cartography.md` §6。

## 镜头一览

| 本镜要讲什么 | 镜头 | 配置节 | 秒 |
| --- | --- | --- | --- |
| 从太空俯冲到某个地点 | `SpaceZoom` | `space` | 14 |
| 城市的区位优势、周边几百公里内有什么 | `LocationRings` | `rings` | 12 |
| 城市天际线、楼群拔地而起 | `CityMassing` | `city` | 10 |
| 城市行政区、地铁线网 | `CityPlan` | `cityPlan` | 13 |
| 指标面板：KPI、排行、占比、趋势 + 地图飞线 | `DataDashboard` | `dashboard` | 12 |
| 总部到全球各地的网络、全球布局 | `GlobeNetwork` | `network` | 12 |
| 两地航线、全球位置关系 | `GlobeRoute` | `globe` | 10 |
| 城市/区域里一条真实路线 | `RouteMap` | `route` | 10 |
| 一个中心到多地的流向/去向 | `FlowMap` | `flow` | 10 |
| 中国：从全国推近到某省、点亮某市 | `ChinaLocator` | `china` | 11 |
| 中国各省 / 某省各市的比率高低 | `ChinaChoropleth`（平面）或 `ChinaExtrude`（三维柱） | `chinaData` | 11 / 12 |
| 各国/各地区的比率高低（密度、人均、占比） | `Choropleth` | `choropleth` | 11 |
| 各国总量随年份变化（GDP、人口） | `BubbleTimeline` | `bubble` | 14 |
| 大量点的疏密（城镇、门店、地震），分界线两侧占比 | `PointDensity` | `density` | 12 |
| 台风、飓风路径与强度；迁徙、船只等轨迹 | `TrackMap` | `track` | 14 |
| 同一地点多年变化（填海、城市扩张、冰川、水库） | `SatelliteCompare` | `satellite` | 12 |
| 河流从源头到入海、流域范围 | `RiverBasin` | `river` | 13 |
| 山体起伏的中远景 | `TerrainPlate` | `terrain` | 8 |
| 沿山谷/山脊的航拍飞越 | `TerrainFlyover` | `flyover` | 12 |
| 一个具体地物的近景：大坝、桥梁、港口、名山、峡谷（影像三维环绕推近） | `Landmark` | `landmark` | 12 |
| 行星此刻在哪、绕太阳运行（真实星历） | `SolarSystem` | `solar` | 12 |
| 任意线、点、面怎么分布、怎么一年年铺开：高铁网、公路、电网、门店、园区、保护区（OSM 查询或自备 GeoJSON/CSV，铺在卫星影像、地形、矢量地图或省界底图上，相机按关键帧在全国与城市间推拉，可带年份和累计里程） | `GeoLayers` | `layers` | 14 |
| 电影级光影的地形主镜头 | `BlenderFlyover`（先跑 `scripts/blender-render.mjs`） | `flyover` + `blender` | 12 |

每个镜头都有横版 `-Landscape`（1920×1080）和竖版 `-Portrait`（1080×1920）；`Film-Landscape` / `Film-Portrait` 是整支片子。字段说明在模板 README。

## 模板外的镜头

题材没有现成镜头时，先看能否用 `GeoLayers` 配出来：换一条 OSM 查询或一份数据文件、换底图和相机关键帧，就是另一个题材，不用写代码（配置见模板 README）。只有它和上表都覆盖不了的镜头才另行实现，按档位由简到繁，能用低档就不用高档：

| 档位 | 做法 | 适用 | 模板里的例子 |
| --- | --- | --- | --- |
| 0 静态图 | 一张已渲好的地图或影像 + 叠层动画 | 地图只交代位置；卫星影像对比 | `SatelliteCompare` |
| 1 SVG / Canvas | `d3-geo` 投影，进度由帧计算 | 国家及以上尺度、数据图、地球仪、区位圈、大屏；最稳定，不需要 WebGL | `Choropleth` `GlobeNetwork` `LocationRings` `DataDashboard` 等 |
| 2 固定底板 | MapLibre 只渲染一次超大底板，每帧 CSS 平移/缩放（≤ 1） | 真实街道/水系底图、建筑体量、数据柱 | `RouteMap` `CityMassing` `ChinaExtrude` |
| 3 逐帧相机 | MapLibre 每帧设相机后等 `idle` | 航拍、太空俯冲等大角度、跨尺度运动 | `TerrainFlyover` `Landmark` `SpaceZoom` `GeoLayers` |
| 4 三维地形 | a. 地形倾斜底板缓推；b. 本地 DEM → Blender 预渲 | a 中远景；b 电影级主镜头 | `TerrainPlate` `BlenderFlyover` |

新镜头放进 `src/scenes/`，在 `src/scenes/registry.ts` 和 `src/scene-list.json` 登记后就能进 `film.json`。`scene-list.json` 每条要写 `seconds`（默认时长；时长要由配置节决定时另写 `"secondsFrom": "<节>"`，取该节的 `seconds`，4–60）、`source`（`imagery` 卫星影像或三维真实地形/建筑、`map` 地图或数据图、`schematic` 示意绘制）和 `scale`（`[最大尺度, 最小尺度]`，取 `space` `globe` `country` `region` `city` `site`）、`tells`（能讲的叙事任务，取 `where` `looks` `spread` `change` `numbers` `links` `route`），计划规则按这三项判断；素材和尺度由配置决定时另写 `"sourceFrom": "<节>"`（按该节的 `basemap` 定素材，按它的 `scale` 或相机缩放级定尺度）。需要取数时，还要在 `scripts/fetch-data.mjs` 的 `SECTIONS` 里加节名、写对应的 `if (want("<节>"))` 分支；`scene-list.json` 的 `data` 写小写节名，与 `scenes.config.json` 的节名只差大小写；不需要取数就写 `"data": []`；读配置但不取数的节写进 `"config": ["<节>"]`（如 `SolarSystem` 的 `solar`），否则 `sample` 检查和片尾卡的来源会漏掉它。流程：镜头四句话（`references/cartography.md` §1）→ 选型（`references/scenes.md`）→ 地图表达（`references/cartography.md`）→ 数据（`references/data.md`、`storage.md`、`preprocessing.md`）→ 实现（`references/techniques.md`，输入约定见 `props-contract.md`）→ 验收（`quality.md`，不合格按 `fallbacks.md` 换表达）。外部项目及其限制见 `references/projects.md`。

## 硬规则

1. **从模板和成熟库开始。** 不从零写地图引擎、投影、大圆公式、DEM 解码或路径几何；用 MapLibre、d3-geo、Turf。
2. **帧驱动。** 本地 Remotion：所有运动由 `useCurrentFrame()`（HyperFrames 用 seek）计算；不用墙钟、CSS transition、`requestAnimationFrame` 或地图库自带动画。**例外：** `map-live` 在线预览可用 rAF 仅作时间排期（仍调同一 `applyAt`）；录制页 `nopreview=1` 不播预览，交片只走 `__renderAt(t)`。
3. **渲染前资源全部本地化。** 数据、瓦片、DEM、影像、字体、MapLibre worker 都在作品目录里；上游件经 `$HOME/.cache/geo-viz` 再拷入（`references/storage.md`）；逐帧渲染不访问网络。
4. **路径与镜头按提示词判定（见上文）；本地无 Key 可跑，不是无限量抓取。** 只下载本镜范围；有 `amapWebServiceKey` 时 Remotion `route` 走高德算路（GCJ→WGS；坐标须自备或标 `crs`）。Key 不进技能仓库；`amapWebServiceKey` 只给 Node 取数/prepare，禁止写入浏览器 runtime。
5. **地图要讲对。** 比率用填色、总量用比例圆（面积 ∝ 数值）；全球比较用等积投影；有图例、单位、年份。
6. **坐标系一致。** 高德/腾讯/谷歌中国的坐标是 GCJ-02，百度是 BD-09，其余（OSM、Natural Earth、底图、DEM）是 WGS-84；在配置里写 `"crs": "gcj02"`，取数脚本统一换算。
7. **发布合规。** 面向中国大陆发布且出现中国国界时，用标准地图并标审图号，或改构图（`cartography.md` §10）；台湾、香港、澳门写作“中国台湾”“中国香港”“中国澳门”。
8. **不伪造。** 示例数据必须在画面上标“示例数据”（`sample: true` 自动加）；AI 图像、体块模型不得冒充卫星影像或真实建筑；历史疆域须有史料。
9. **参数化。** 地点、数据、标题、配色、语言都写在配置里，不为某个国家或某种风格写死逻辑。镜头自带的文字（图例、单位、“示例数据”角标、信息卡、来源说明）跟随 `locale`：`zh` 开头输出中文，其余输出英文。要支持第三种语言，在 `src/lib/i18n.ts` 加一套文字，并确认字体能覆盖这种文字。
10. **中文字体随作品打包并等待加载**，否则服务器渲染会出现方块。
11. **质量不合格就换表达**：先换画法，再换讲法，再收窄；仍不合格就取消该镜。
12. **真实地点用真实画面，并铺满画面。** 能用卫星影像、真实地形、真实建筑的不用 SVG 示意；示意只用于没有影像的内容（规划、历史、内部结构），并在画面上写明“示意”。地图、影像和地球铺满画面，不装进卡片或圆角框；画中画小图不超过画面的四分之一。

资产记录在 `public/geo/manifest.json`（取数脚本自动写入）：来源、日期、许可、署名、坐标系、分辨率；需要署名的在画面中展示（成片在片尾卡，单个镜头在来源行）。
