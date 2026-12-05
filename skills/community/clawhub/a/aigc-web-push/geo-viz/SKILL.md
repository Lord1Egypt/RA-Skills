---
name: geo-viz
description: >-
  整段地理片，或个别分镜需要地图+指标/区位/真线网时使用；概念示意、旁白顺带提地名、只要普通 KPI 图表不要加载。
  一句话需求 → 选镜头 → 多镜头连续成片（推拉、穿越、划变、闪白等转场，片头片尾卡）。镜头含太空俯冲、
  区位辐射圈、点阵地球网络、数据大屏、三维城市、地铁/航线/路线/流向、世界与中国数据图、点密度、台风路径、
  卫星对比、河流流域、地形航拍、地标近景、太阳系、Blender 地形，以及按年份点亮的通用图层（高铁、公路、
  电网、门店、园区等）。Remotion 起步工程（24 镜 + 成片层）可导出 HyperFrames；免 Key 数据，渲染前本地化（上游件走 `$HOME/.cache/geo-viz`）。
version: 3.6.13
---

# geo-viz · 地理与数据可视化成片

**主叙事**是真实地点、真线网、地形、地球、城市区位、天体或地理数据时加载并执行下面流程。整片主线不是地理、但个别分镜需要地图+指标 / 区位 / 真线网时，只给这些分镜用：`film.json` 只写这几镜。旁白顺带提地名、概念示意轮廓、只要普通 KPI 图表 → 不加载本技能，用示意或图表即可。

怎么区分整段还是几镜：删掉所有地图 / 区位 / 线网 / 地形镜头后，片子还讲得通 → 只写需要的几镜；讲不通（例如城市介绍、线网介绍、高原/三峡介绍）→ 整段地理片。同一说法可能指不同领域时，先在分镜写清主叙事和哪些镜要地理画面（HyperFrames 工程写进 `VISUAL_SPEC`），再决定。

## 一句话 → 成片（先做这个）

1. 把 `templates/remotion-geo-starter/` 复制为作品目录下的 `remotion/`（`mkdir -p <作品目录> && cp -r <geo-viz 目录>/templates/remotion-geo-starter <作品目录>/remotion`），`npm install`，读它的 `README.md`。在 HyperFrames 工程里做片时，按 `references/hyperframes.md` 把引擎放到工作区外。
2. 先把故事拆成几段：有 `design-video.md` 时按它的 §4.1 分镜；没有就自己分段。每段定一个叙事任务，再按下面的任务表和配方表选镜头，写进 `film.json`（镜头顺序、转场、片头片尾卡）。每个镜头写 `task`（叙事任务）和 `beat`（这一镜讲哪一段，一句话，通常就是这一镜下面那段旁白的意思）。镜头组合要过计划规则（配方表下方），出静帧、渲染、导出前都会自动检查。
3. 改 `scenes.config.json` 里这些镜头的节：**地点、数据、标题都写成本片的内容**，其余节不用管。示例配置各节的地点不同（多数是上海；`cityPlan`、`satellite` 是深圳，`china` 是河南郑州，`landmark` 是三峡大坝，`flyover`、`terrain` 是贡嘎山）。用到的节逐个改：所有地名、坐标、6 位行政区代码（如 `center`、`target`、`from`/`to`/`via`、`hub`、`targets`、`labels`、`outline`、`stages`、`highlight`、`metro.network`）以及 `title`、`subtitle`，都换成本片的内容。每个点的 `crs` 要和坐标来源一致：示例 `city.labels` 里的 `"crs": "gcj02"` 只适用于高德、腾讯的坐标，换成别的来源要删掉或改正。改完逐节核对，用到的节里不再有示例城市的地名、坐标和行政区代码；`chinaData.values`、`river.labels` 这类数据清单里出现的“上海”是正常内容，不要删。
   同时定两项全片设置：`theme.preset` 选配色，全片所有镜头和卡片共用一套。本片已有视觉风格时，选最接近的那套，必要时用 `theme.colors` 改单个颜色；没定时按题材选（预设和适用题材见模板 README）。`locale` 写成片语言（如 `zh-CN`、`en-US`）。
4. `npm run data -- film` → 片中有 `BlenderFlyover` 时再跑 `BLENDER=<路径> node scripts/blender-render.mjs`（CPU 要几个小时）→ `npm run still -- Film-Landscape`（竖版 `Film-Portrait`）→ `npm run check -- frames`（静帧里的地图、影像是否满屏）→ 逐张看 `out/stills/`，按 `references/checklist.md` 的“成片”一节判断，不合格就改配置重来。
5. 声音：除非用户要求静音，成片要有配乐。有 `design-video.md` §7 或 HyperFrames 音频规范时按它选曲、混旁白；没有则：配乐覆盖全片、旁白清晰、全片响度一致。得到一条不短于成片的音轨（短了渲染前会报错），放进 `public/audio/`，在 `film.json` 写 `"audio": "audio/<文件>"`；两种出片方式都会带上它，并在最后 1.5 秒淡出。
6. 出片：`npm run render -- Film-Landscape`（自动按机器的核数和内存分段并行），再 `npm run check`（加查成片的抖动、跳帧）。在 HyperFrames 工程里改为 `node scripts/hyperframes.mjs <工作区>`，再在工作区里 `npm run check -- --json && npm run render -- -q delivery`（`references/hyperframes.md`）。走 aigc-web-push 时，把成片复制到作品目录的 `out/<主题>.mp4`。
7. 交付前过 `references/checklist.md`。

先想清楚每一段要讲什么，再对镜头。叙事任务（`task`）和能讲它的镜头（以 `src/scene-list.json` 的 `tells` 为准）：

| `task` | 讲什么 | 镜头 |
| --- | --- | --- |
| `where` | 在哪 | `SpaceZoom`、`ChinaLocator`、`LocationRings`、`GlobeRoute`、`RouteMap`、`RiverBasin`、`CityPlan`、`SolarSystem` |
| `looks` | 长什么样 | `Landmark`、`TerrainFlyover`、`BlenderFlyover`、`TerrainPlate`、`CityMassing`、`SatelliteCompare`、`SpaceZoom` |
| `spread` | 怎么分布、怎么一年年铺开 | `GeoLayers`（任何有坐标的线、点、面）、`PointDensity`、`CityPlan`、`ChinaChoropleth`、`ChinaExtrude`、`Choropleth` |
| `change` | 随时间怎么变 | `SatelliteCompare`、`GeoLayers`、`BubbleTimeline`、`PointDensity`、`TrackMap`、`SolarSystem` |
| `numbers` | 数字多少 | `DataDashboard`、`ChinaChoropleth`、`ChinaExtrude`、`Choropleth`、`BubbleTimeline`、`FlowMap`、`PointDensity` |
| `links` | 和外面怎么联系 | `LocationRings`、`GlobeNetwork`、`GlobeRoute`、`FlowMap`、`DataDashboard` |
| `route` | 路线、河道、轨迹 | `RouteMap`、`GlobeRoute`、`RiverBasin`、`TrackMap`、`GeoLayers`、`CityPlan`、`TerrainFlyover`、`BlenderFlyover` |

下表是常见组合，当起点用：按本片的分镜增删、调换镜头，不要照搬。

| 需求怎么说 | `film.json` 镜头顺序（卡片 = `card`） |
| --- | --- |
| 城市宣传片、城市形象、招商推介 | 卡片 → `SpaceZoom` → `LocationRings` → `CityMassing` → `CityPlan` → `DataDashboard` → `GlobeNetwork` → 卡片 |
| 城市地理与经济（山水城市、工业城市） | 卡片 → `SpaceZoom` → `Landmark`（标志性工程或景观）→ `TerrainFlyover`（峡谷、江面）→ `CityMassing` → `GeoLayers`（交通线网、园区、港口分布）→ `DataDashboard` → 卡片 |
| 全国或省域的线网建设（高铁、高速、电网、管道、航道） | 卡片 → `SpaceZoom` → `GeoLayers`（按开通日期点亮，全国推近到重点区域）→ `DataDashboard` → `Landmark`（枢纽、大桥）→ 卡片 |
| 企业宣传、全球布局、业务网络 | 卡片 → `GlobeNetwork` → `FlowMap` → `DataDashboard` → 卡片 |
| 省情、区域发展、经济数据 | 卡片 → `SpaceZoom` → `ChinaLocator` → `ChinaChoropleth` → `CityMassing` → `ChinaExtrude` → `DataDashboard` → 卡片 |
| 交通、线路开通、出行 | 卡片 → `SpaceZoom` → `RouteMap` → `CityPlan` → 卡片（从全国讲起时：`ChinaLocator` → `GeoLayers` → `CityMassing` → `CityPlan`） |
| 国际航线、两地联系 | 卡片 → `GlobeRoute` → `GlobeNetwork` → 卡片 |
| 城市变迁、填海、扩张 | 卡片 → `SpaceZoom` → `SatelliteCompare` → `CityMassing` → 卡片 |
| 地标、工程、景区（大坝、桥梁、名山、峡谷） | 卡片 → `SpaceZoom` → `Landmark` → `TerrainFlyover`（峡谷、山脉）→ `CityMassing`（附近城市）→ `ChinaLocator` → `RiverBasin` → 卡片 |
| 天文、行星、航天 | 卡片 → `SolarSystem` → `SpaceZoom`（落到发射场、观测站）→ `Landmark` → 卡片 |
| 山河风光、旅游、自然地理 | 卡片 → `SpaceZoom` → `TerrainFlyover`（或 `BlenderFlyover`）→ `RiverBasin` → `TerrainPlate` → 卡片 |
| 台风、地震、灾害回顾 | 卡片 → `TrackMap` 或 `PointDensity` → `SatelliteCompare`（灾前灾后）→ 卡片 |
| 世界数据、国际比较 | 卡片 → `Choropleth` → `BubbleTimeline` → `FlowMap` → 卡片 |
| 人口、城镇、门店分布 | 卡片 → `SpaceZoom` → `PointDensity` → `ChinaChoropleth` → 卡片（门店、站点按开业年份铺开时加 `GeoLayers`） |

- 需求只要一个画面时，不写 `film.json`，直接用单个镜头（合成 ID = 镜头名 + `-Landscape`/`-Portrait`）。
- 计划规则（`film.json` 不通过就报错并写明原因；`npm run check -- plan` 可单独查）：
  - **真实**：三个及以上镜头，或有 `task` 为 `looks`（讲具体地物长什么样）时，片中至少有一个卫星影像或三维镜头（`src/scene-list.json` 里 `source` 为 `imagery`：`SpaceZoom`、`Landmark`、`TerrainFlyover`、`TerrainPlate`、`CityMassing`、`SatelliteCompare`、`BlenderFlyover`，以及底图选卫星影像或地形的 `GeoLayers`）。只写一两镜数据图 / 区位 / 线网指标时不强制加影像镜，但仍不得用轮廓手绘冒充真线网或真地形。
  - **尺度旅程**：三个及以上镜头时至少跨两级尺度（太空 → 全球 → 国家 → 区域 → 城市 → 地点），第一个镜头从全片最大的尺度附近开始：先交代在哪，再推近，讲完可以拉远回到地图上标出位置。只写一两镜时不要求完整尺度旅程。
  - **变化**：同一镜头不连用；不连续三镜用同样的素材和尺度（比如三张全国平面数据图连放）。
  - **真实数据**：成片里的镜头不用示例数字（配置节里 `"sample": true` 的不通过）。`DataDashboard`、`GlobeNetwork`、`FlowMap`、`ChinaChoropleth` / `ChinaExtrude`（`chinaData`）的数字换成用户给的或有出处的数据，再把 `sample` 改为 `false`；单个镜头没有真实数据时保持 `true`，画面自动标“示例数据”。
  - **叙事**：每一镜都写 `task` 和 `beat`（缺了直接报错），镜头要讲得了它的 `task`。讲不了时，报错会列出能讲这种任务的镜头。
  - 用户明确只要某种画面（例如只要数据图），或题材确实用不上时，在 `film.json` 写 `"waive": { "realism": "用户只要数据图" }`（规则名 `realism` / `journey` / `variety` / `sample` / `story`；模板示例片里的 `sample` 豁免只适用于示例片，做本片时删掉），理由写清楚，不要为了过检查而改写需求。
- 航拍（`TerrainFlyover` / `BlenderFlyover`）在镜头时长内飞完整条航线：航线长就会像快进。几十上百公里的峡谷、河流、公路只飞最精彩的一段（12 秒、离地 2200 米约 28 公里），全程用 `RiverBasin`、`RouteMap` 或 `ChinaLocator` 交代；取数时太快会报错并给出可用的长度、时长或高度。其余镜头按地图范围或缩放级数运动，不受距离影响。
- 配方是起点：用户没提、也讲不出内容的镜头删掉，不为凑数加镜头。一支片子 4–8 个镜头、40–90 秒最常见。
- 时长 = 各镜头秒数之和 − 转场重叠。镜头秒数见下表，卡片默认 4 秒（`card.seconds` 可改）；要更短先删镜头、缩卡片，仍然超时再改 `src/scene-list.json` 里该镜头的 `seconds`（改 `SpaceZoom` 的秒数后要重跑 `npm run data -- space`）。两个航拍镜头的时长写在 `scenes.config.json` 的 `flyover.seconds`，改完重跑 `npm run data -- flyover`（用到 `BlenderFlyover` 时再跑 `scripts/blender-render.mjs`）；`GeoLayers` 的时长写在 `layers.seconds`，改完重跑 `npm run data -- layers`。`film.json` 里的镜头不接受 `seconds`。
- 转场按尺度变化选：从大范围进到小范围用 `zoom-in`，回到大范围用 `zoom-out`，并列内容用 `push-left`，换一种看法用 `wipe`，片头卡后面的第一个镜头写 `"transition": "dip"`，片尾卡写 `flash` 或 `fade`（转场写在被进入的那一镜上，`shots[0]` 的转场不生效）；同一节奏里不要每次都换花样。交付 HyperFrames 成片时，可以把最重要的地方（最多两处）换成着色器转场（如 `cinematic-zoom`、`whip-pan`、`light-leak`，见模板 README），Remotion 里自动播放对应的普通转场。
- 镜头标题默认取配置节；同一镜头在片中要换说法时，在 `film.json` 那一镜写 `title`/`subtitle`。
- 来源与署名：成片默认把各镜头的来源（`attribution`、`notice`）集中到片尾卡的“数据与影像来源”，镜头画面上不显示来源行，所以最后一镜必须是卡片。数据新闻、科普这类需要每镜注明出处的片子，在 `film.json` 写 `"credits": "shots"`，改回每镜左下一行。单个镜头出片时来源行始终在画面上。

## 镜头一览

| 本镜要讲什么 | 镜头 | 配置节 | 秒 |
| --- | --- | --- | --- |
| 从太空俯冲到某个城市（开场、定位） | `SpaceZoom` | `space` | 14 |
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
2. **帧驱动。** 所有运动由 `useCurrentFrame()`（HyperFrames 用 seek）计算；不用墙钟、CSS transition、`requestAnimationFrame` 或地图库自带动画。
3. **渲染前资源全部本地化。** 数据、瓦片、DEM、影像、字体、MapLibre worker 都在作品目录里；上游件经 `$HOME/.cache/geo-viz` 再拷入（`references/storage.md`）；逐帧渲染不访问网络。
4. **免 Key 是默认，不是无限量。** 只下载本镜范围；遵守各服务条款、限额和署名；不自动批量抓取公共服务；不要绕过本机缓存去源站重下。
5. **地图要讲对。** 比率用填色、总量用比例圆（面积 ∝ 数值）；全球比较用等积投影；有图例、单位、年份。
6. **坐标系一致。** 高德/腾讯/谷歌中国的坐标是 GCJ-02，百度是 BD-09，其余（OSM、Natural Earth、底图、DEM）是 WGS-84；在配置里写 `"crs": "gcj02"`，取数脚本统一换算。
7. **发布合规。** 面向中国大陆发布且出现中国国界时，用标准地图并标审图号，或改构图（`cartography.md` §10）；台湾、香港、澳门写作“中国台湾”“中国香港”“中国澳门”。
8. **不伪造。** 示例数据必须在画面上标“示例数据”（`sample: true` 自动加）；AI 图像、体块模型不得冒充卫星影像或真实建筑；历史疆域须有史料。
9. **参数化。** 地点、数据、标题、配色、语言都写在配置里，不为某个国家或某种风格写死逻辑。镜头自带的文字（图例、单位、“示例数据”角标、信息卡、来源说明）跟随 `locale`：`zh` 开头输出中文，其余输出英文。要支持第三种语言，在 `src/lib/i18n.ts` 加一套文字，并确认字体能覆盖这种文字。
10. **中文字体随作品打包并等待加载**，否则服务器渲染会出现方块。
11. **质量不合格就换表达**：先换画法，再换讲法，再收窄；仍不合格就取消该镜。
12. **真实地点用真实画面，并铺满画面。** 能用卫星影像、真实地形、真实建筑的不用 SVG 示意；示意只用于没有影像的内容（规划、历史、内部结构），并在画面上写明“示意”。地图、影像和地球铺满画面，不装进卡片或圆角框；画中画小图不超过画面的四分之一。

资产记录在 `public/geo/manifest.json`（取数脚本自动写入）：来源、日期、许可、署名、坐标系、分辨率；需要署名的在画面中展示（成片在片尾卡，单个镜头在来源行）。
