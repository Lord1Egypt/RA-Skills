# 场景选型

档位见 `techniques.md`；数据来源见 `data.md`；地图表达见 `cartography.md`。“模板”一列的镜头在起步工程里已实现并实测。

| 场景 | 档位与实现 | 模板 | 数据 | 不合格时 |
| --- | --- | --- | --- | --- |
| 各地区比率对比 | 1 SVG 填色，先归一化 | `Choropleth` | 统计数据 + 边界 | 改比例圆或排名条形 |
| 各国总量与年份变化 | 1 SVG 比例圆（面积 ∝ 数值）+ 排名条 | `BubbleTimeline` | World Bank 指标 | 减少年份或只比主题几国 |
| 一个中心到多地的流向 | 1 SVG 弧线，线宽 ∝ 数值，粒子流动 | `FlowMap` | 起讫点 + 数值（写在 `flow.flows`；数据多时先整理成配置） | 聚合成前 N 条 |
| 航线、全球联系 | 1 SVG 地球仪 + 大圆 | `GlobeRoute` | Natural Earth 陆地 | 只留主题航线 |
| 企业/城市的全球布局、对外连接 | 1 Canvas 点阵地球 + 抬升大圆飞线 + 到达脉冲 + 计数 | `GlobeNetwork` | Natural Earth 陆地 + 用户节点 | 减少节点，或改 `GlobeRoute` 单航线 |
| 区位优势（“X 小时/公里经济圈”） | 1 SVG 方位等距投影，距离圈 + 雷达扫描 + 到周边城市连线与距离表 | `LocationRings` | Natural Earth + DataV（示意图）；距离由投影直接算出 | 只画圈和 3–5 个城市 |
| 数据大屏（地图 + 指标面板） | 1 SVG 发光中国地图 + 飞线，KPI 计数、排行条、环形、趋势折线 | `DataDashboard` | DataV（示意图）+ 用户指标 | 减少面板，或拆成填色图 + 单独图表 |
| 国家 → 省 → 市定位（中国） | 1 SVG，平滑推近，南海诸岛插图 | `ChinaLocator` | DataV GeoAtlas（示意图）或标准地图 | 只做省内镜头 |
| 中国各省 / 某省各市比率对比 | 1 SVG 填色 + 南海诸岛小图 + 前 N 名引线 | `ChinaChoropleth` | 用户统计数据 + DataV（示意图） | 改排名条形 |
| 同上，需要“立体感”的强调或段内升高 | 2 倾斜固定底板 + `fill-extrusion` 柱体逐帧长高 | `ChinaExtrude` | 同上 | 改 `ChinaChoropleth` |
| 其他国家的国家 → 地区定位 | 1 SVG，同 `ChinaLocator` 写法换边界数据 | 参考 `ChinaLocator` | Natural Earth / geoBoundaries | 拆成两个镜头 |
| 城市/区域路线 | 2 固定底板 + 路线生长 | `RouteMap` | OSRM（`route.from/via/to`）；本地矢量瓦片。已有用户轨迹时用 `TrackMap` 的 `file` 模式 | 北朝上路线图 |
| 城市天际线、楼群 | 2 倾斜底板 + `fill-extrusion` 逐帧长高 | `CityMassing` | 矢量瓦片里的 OSM 建筑高度 | 改平面街区图 |
| 河流、流域 | 1 SVG；干流按帧生长，支流/湖泊随干流到达出现 | `RiverBasin` | Natural Earth 河流湖泊 + HydroBASINS | 只画干流 |
| 山脉起伏（中远景） | 4a 地形倾斜底板缓推 | `TerrainPlate` | Mapterhorn DEM | 拉远或改晕渲平面 |
| 航拍飞越 | 3 逐帧飞行相机 + 卫星影像 + 地形 | `TerrainFlyover` | Mapterhorn + Sentinel-2 cloudless 2016 | 改 4a 缓推 |
| 具体地物近景（大坝、桥梁、港口、名山、峡谷） | 3 逐帧环绕相机，始终看向地物，影像贴真实地形 | `Landmark` | Mapterhorn + Sentinel-2 cloudless 2016（约 10 米，地物至少几百米大才看得清）；有 `tiandituTk` 且地物在中国时自动加深一级用天地图高清影像 | 拉远，或改 `SatelliteCompare` 单年份影像缓推 |
| 电影级地形主镜头 | 4b Blender（Cycles）预渲 + 叠字 | `BlenderFlyover` | 同上，拼成高度图与贴图 | 改 `TerrainFlyover` |
| 同一地点多年变化 | 0 同网格真彩影像 + 划变 + 缓推 | `SatelliteCompare` | Sentinel-2 L2A（2017 起，10 m）/ Landsat C2 L2（1982 起，30 m） | 放宽云量或换年份；变化太小时缩小范围 |
| 太空 → 地点一镜到底 | 3 MapLibre 地球投影逐帧相机；Blue Marble → Sentinel-2 cloudless 交叉淡化 | `SpaceZoom` | NASA GIBS + EOX 2016 | 也可拆成“地球 → 国家”（`GlobeRoute`/`ChinaLocator`）+ 主题镜头 |
| 点的疏密、分界线两侧对比 | 1 六边形聚合 / 核密度 / Canvas 逐点 | `PointDensity` | GeoNames / USGS / 用户 CSV | 聚合到行政区后用填色 |
| 台风、飓风路径与强度 | 1 SVG；按强度分段着色，按时间生长，信息卡随路径更新 | `TrackMap` | NOAA IBTrACS | 只画路径 + 起止点 |
| 迁徙、船只、车辆等轨迹 | 1 SVG，同上（`track.source: "file"`） | `TrackMap` | 用户 CSV（id,lng,lat,time） | 只画主轨迹 |
| 城市行政区、地铁线网 | 1 SVG；区高亮，线路逐条生长，换乘站点亮 | `CityPlan` | DataV + OSM Overpass | 只画区界 + 主干线 |
| 线网、设施、园区怎么分布、怎么一年年铺开（高铁、高速、电网、门店、保护区） | 3 逐帧相机关键帧推拉；数据作 MapLibre 图层，逐帧只改表达式里的时间 | `GeoLayers` | OSM Overpass（分格缓存）或用户 GeoJSON/CSV；底图 EOX 影像 / Mapterhorn 地形 / OpenFreeMap / DataV、Natural Earth 边界 | 换 `plain` 底图、去掉俯仰，或只讲终态（不写 `reveal`） |
| 行星位置、公转、行星连珠 | 1 SVG；按日期逐帧算星历，轨道取一个公转周期 | `SolarSystem` | Astronomy Engine（VSOP87，离线） | 只画内行星，或改单个行星的位置示意 |
| 地形剖面 | 1 SVG：沿剖面线采样 DEM 画高程曲线 | — | 本地 DEM（`scripts/lib/dem.mjs`） | 只标起终点高差 |
| 点事件（地震、火点） | 1 Canvas 逐点按时间累积 | `PointDensity`（`mode: "dots"`） | USGS / NASA FIRMS（FIRMS 需自备 CSV） | 聚合或只讲单个事件 |
| 历史疆域、古道 | 1 SVG，经核验的历史矢量 | — | 史料数字化 | 改讲位置关系或取消 |
| 写实三维城市（真实立面） | 需要 Key：Remotion 官方 Cesium + Google 3D Tiles | — | 见 `projects.md` | 改 `CityMassing` 并标“体量示意” |

## 外部库对照（只在模板外使用）

| 需要 | 用 | 不要 |
| --- | --- | --- |
| 投影、地球仪、SVG 路径、平滑缩放路径 | `d3-geo`、`d3-interpolate` 的 `interpolateZoom` | 手写投影或缩放插值 |
| 距离、沿线取点、简化、缓冲、大圆、面积、合并 | `@turf/turf` | 手写几何算法 |
| 真实底图、道路、水系、建筑挤出、地形 | `maplibre-gl` | 需要 Key 的 Mapbox GL 作默认 |
| 分级（自然断点） | `simple-statistics` `ckmeans` | 手写 Jenks |
| 色带 | `d3-scale-chromatic` | 彩虹色带 |
| 坐标系换算（GCJ-02 / BD-09） | 模板 `scripts/lib/china-coords.mjs` | 忽略偏移 |
| DEM 解码、高度图 | 模板 `scripts/lib/dem.mjs`（sharp） | 在 Remotion 帧循环里解码 |
| 六边形聚合、核密度热力 | `d3-hexbin`、`d3-contour`（模板 `PointDensity`） | 用 deck.gl 当底图或时间轴 |
| 卫星影像读取与重投影 | `geotiff` + `proj4`（模板 `scripts/lib/satellite.mjs`） | 下载缩略图冒充原始影像 |
| 三维球体、自定义 3D | `three` + `@remotion/three` | `three-globe`/`globe.gl` 自带动画时钟 |
