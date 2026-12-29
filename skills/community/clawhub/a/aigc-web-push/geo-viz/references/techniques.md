# 技法实现

先看模板里对应的场景代码；本文件解释“为什么这样写”和“模板外怎么扩展”。

官方参考：Remotion `remotion-maps` 技能（<https://github.com/remotion-dev/skills>，`npx skills add remotion-dev/skills --skill remotion-maps`）。本地已安装时读其 `techniques/maplibre/TECHNIQUE.md` 与 `techniques/maplibre/references/render-stability.md`。

## 通用规则（所有档位）

- 资源等待：异步资源（JSON、字体、地图）用 `delayRender()` / `continueRender()`；失败用 `cancelRender(err)`，不要静默。
- 字体：`@fontsource/noto-sans-sc` 打包，`document.fonts.load('700 40px "Noto Sans SC"', 本镜所有文字)` 后再继续。文字在数据加载后才确定（国家名、城市名）时，每次文字变化都要重新等待（模板 `useFonts` 已处理）。
- 进度：`interpolate(frame, [a, b], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing})`；节奏写成帧号区间。
- 资源路径：`staticFile()`；MapLibre 瓦片模板要绝对地址：`new URL(staticFile("geo/tiles"), location.href).href + "/{z}/{x}/{y}.pbf"`（不要把 `{z}` 传进 `staticFile`，会被转义）。
- 坐标：配置的顶层、节或点上可写 `"crs": "gcj02" | "bd09"`（点上的优先，其次节，再次顶层），取数脚本用 `scripts/lib/china-coords.mjs` 统一转 WGS-84；场景只读转换后的文件。
- 渲染脚本：`scripts/lib/remotion-run.mjs` 每个进程打包到 `build/<pid>`，静帧和长渲染可以并行而不互相覆盖。

## 第 0 档：静态图

底图渲成不小于成片分辨率的 PNG，放进 `public/`，`<Img src={staticFile(...)} />` 铺满，标记、标签、路线用普通元素做动画。

**卫星影像对比（`SatelliteCompare`，`scripts/lib/satellite.mjs`）**
- 检索：Sentinel-2 走 Element84 Earth Search STAC（`visual` 真彩 COG），Landsat 走 Planetary Computer STAC（匿名 SAS 令牌，读 SR 的 red/green/blue 三个 COG）；在日期区间内选“同一天、覆盖最全、云最少”的一组景拼接。
- 读取：`geotiff` 的 `fromUrl` 只按需读范围内的块；`proj4` 把输出网格（Web Mercator 正方形）逐像素反算到 UTM，双线性采样。**所有年份共用一个网格**，划变时地物才对齐。
- 调色：逐通道减去 0.5% 分位暗点（去大气雾），三通道共用一个范围（不偏色），再 `gamma`；不同传感器的年份色调仍会有差别，画面上注明各年份的传感器。
- Landsat 7 在 2003-05-31 后有扫描条带（SLC-off），只在当地没有 Landsat 5 时使用；条带用同一时间窗内最近的无云 Landsat 7 景补齐，按两景都有值的像元逐波段做线性匹配，水体（暗）和陆地（亮）分开拟合。
- 一个图块已覆盖全部范围时只用它；与相邻重叠图块拼接会在分带处留下接缝。
- 画面：划变分界线由帧驱动，年份角标贴在分界线两侧；比例尺按当前缩放算真实米数；全片缓推 ≤ 1.2 倍，不超过影像分辨率。

## 第 1 档：SVG 矢量（d3-geo）

模板：`Choropleth` `BubbleTimeline` `FlowMap` `GlobeRoute` `GlobeNetwork` `RiverBasin` `ChinaLocator` `ChinaChoropleth` `LocationRings` `DataDashboard` `PointDensity` `TrackMap` `CityPlan` `SolarSystem`。

- 投影：`geoEqualEarth()`（全球）、`geoConicEqualArea().parallels([φ1, φ2]).rotate([-λ0, 0])`（国家/流域；中国用 25°/47°、中央经线 105°）、`geoOrthographic()`（地球仪）。
- **环绕方向陷阱**：d3-geo 要求外环顺时针，与 RFC 7946 相反；方向反了，一个国家会填满整个画面。用 `src/lib/geo.ts` 的 `d3Winding`。
- 适配画面：`fitMap(projection, 区域, 要素, 下方面板高度)` 把“地图 + 面板”作为一个整体居中；竖屏的世界地图受宽度限制，直接 `fitExtent` 会上下各空一大块。
- 面积：用 `turf.area`，不要用 `geoArea × R²`。
- 地球仪：`clipAngle(90)` 裁背面；背面点位隐藏标签；视图略偏离航线中点，大圆才显示为弧线。
- 比例圆：一个比例尺覆盖所有年份（`scaleSqrt().domain([0, 全时段最大值])`），年份间的增长才真实；先画大圆后画小圆；排名条在相邻年份的名次之间插值，换位才平滑。
- 流向弧线：屏幕空间二次贝塞尔，控制点在弦的上方 1/4 弦长处；投影以中心点经度旋转，所有弧线走短边；粒子位置只由帧号决定。
- 平滑推近（`ChinaLocator`）：所有层画在同一投影坐标里，外层 `<g transform>` 用 `interpolateZoom([cx, cy, w], [cx2, cy2, w2])` 插值；描边加 `vectorEffect="non-scaling-stroke"`；推近过程中屏幕锚点从全图中心移到画面中心。
- 主图裁切与插图：主图按地理框（中国 73.5–135.1°E、17.5–53.6°N）做 `clipPath`；南海诸岛在右下插图里用同族投影单独 `fitExtent` + `clipExtent`。
- 河流生长：干流事先拼成一条“源头 → 河口”的线；支流、湖泊、地名各自记录在干流上的位置 `at`（0–1），干流长到那里才出现。
- 中国全图（`src/lib/china.ts`）：Albers（中央经线 105°，标准纬线 25°/47°）；主图按 73.5–135.1°E、17.5–53.6°N 裁切，南海诸岛小图 106.5–123.5°E、3–24.5°N；DataV 的九段线要素（`adcode` 以 `_JD` 结尾）只画线不填色、不参与分级；标签点用 DataV 自带的 `centroid`（视觉中心，取数时已一并转 WGS-84），不要用几何质心（甘肃、内蒙古的几何质心会落到省外）。
- 点密度（`PointDensity`）：先投影到屏幕再聚合，六边形半径、核密度带宽都是屏幕像素，横竖屏观感一致；`d3-hexbin` 聚合后按权重和分级；`d3-contour` 的 `contourDensity` 加权做核密度，等值面逐级淡入；逐点模式用 Canvas `globalCompositeOperation = "lighter"` 叠加发光，点按时间戳累积。分界线两侧占比用叉积判断点在线的哪一侧，按权重求和。
- 轨迹（`TrackMap`）：定位点按时间线性插值出每帧的头部位置；线段按该段起点强度着色；风速取中国气象局 2 分钟平均（西北太平洋），按中国台风六级或萨菲尔—辛普森等级分色；陆地底图用 `turf.intersect` 与范围框求交裁切（**不要用 `turf.bboxClip` 裁大洲多边形**，环会被破坏，填满整个范围框）。
- 城市地铁（`CityPlan`）：Overpass 取 `route=subway|light_rail` 关系（`out geom`），每条线取成员路段最多的一个方向，按成员顺序首尾相接；同名站或 300 m 内的站合并为换乘站；跨线贯通的组合线路（如“2&8号线”）若 90% 以上落在另一条更长的线上就去重。线路用 `strokeDasharray` + `strokeDashoffset` 生长，深色衬底保证交叉处可读。
- 区位辐射圈（`LocationRings`）：`geoAzimuthalEquidistant` 以中心城市为投影中心，按“每公里多少像素”定比例，屏幕上的圆就是真实等距圈，到各城市的距离直接用 `turf.distance`；陆地按最大圈半径选 Natural Earth 10m/50m/110m，再叠与画面相交各省的地级市界；雷达扫描是带径向遮罩的锥形渐变，按帧旋转。
- 点阵地球（`GlobeNetwork`）：取数时在陆地内按经纬网格撒点（`dotDegrees`），场景用 `geoOrthographic` 投影到 Canvas，正面亮、背面暗；飞线沿 `geoInterpolate` 的大圆取点并按距离抬升（高度 0.05–0.25 个半径），被球体挡住的段不画；彗星头和到达脉冲都由帧号决定。
- 数据大屏（`DataDashboard`）：中国地图沿用 `src/lib/china.ts` 的主图裁切与南海诸岛小图，加发光描边；飞线为屏幕空间二次贝塞尔；KPI 按帧计数到终值（小数位由配置指定），排行条、环形、折线依次入场。面板位置分横竖两套布局，KPI 字号按格宽自动收缩，数字和单位始终在一行。

**太阳系（`SolarSystem`，第 1 档 SVG）**
- 行星位置由 astronomy-engine（VSOP87）按每一帧的日期计算日心黄道坐标；轨道按一个公转周期采样。
- 距离默认按平方根压缩（来源行自动注明“未按比例”），`linear` 为真实比例；视角倾角与旋转在镜头内插值。

## 第 2 档：MapLibre 固定底板

模板：`RouteMap`、`CityMassing`、`ChinaExtrude`；`src/lib/maplibre.ts` + `scripts/lib/plan.mjs`。

逐帧移动 MapLibre 相机，无头渲染会让底图细节逐帧重采样而闪烁。做法是只渲染一次：

1. 底板 = 画面 × 2，单边 ≤ 4096 像素。
2. 底板缩放级别 = 所有关键帧里最大的，CSS 缩放始终 ≤ 1。
3. 每帧对底板容器设 `translate(...) scale(...)`，缩放在 log2 空间插值。
4. 路线画在底板内的 SVG 里，线宽除以当前缩放；标签在屏幕空间按同一变换计算位置。
5. 关键帧可视范围必须在底板内；`plan.mjs` 越界直接报错。

MapLibre 设置：`interactive: false`、`fadeDuration: 0`、`pixelRatio: 1`、`preserveDrawingBuffer: true`；`load` 后 `jumpTo` 再等 `idle`；不写 `map.remove()`；worker 用本地文件 `setWorkerUrl(...)`。底图去掉所有 symbol 图层，地名自己绘制。

**只改样式、不动相机**（`CityMassing` 楼群长高、`ChinaExtrude` 柱体长高）：每帧 `setPaintProperty` 后 `triggerRepaint` 并等 `idle`；值没变的帧跳过。楼高表达式 `["min", ["get", "render_height"], T]`，T 随帧增长，矮楼先到顶、高塔继续长。

标签位置：
- 高楼顶：`projectAbove(map, 坐标, 高度米)`（地面点 + 高度 × 局部像素/米 × sin 俯仰）；标签随楼长高上移。
- 地标坐标由取数脚本吸附到 80 m 内最高的建筑；找不到就报错（通常是坐标系填错）。
- 路线端点直接用路线首尾点（OSRM 会把起终点吸附到道路上）；标签放在路线来向的另一侧。
- 左右放不下时 `MapLabel` 传 `frameWidth` 自动换边。

## 第 3 档：逐帧相机（`SpaceZoom`、`TerrainFlyover`、`Landmark`、`GeoLayers`）

- 相机放在路径上：`map.calculateCameraOptionsFromCameraLngLatAltRotation(相机经纬度, 海拔米, 航向, 俯仰, 横滚)` → `jumpTo` → 等 `idle` → `triggerRepaint`。地图要设 `centerClampedToGround: false`：否则地图把中心点重新贴到地面，下一帧据此反推的相机高度会在两个值之间逐帧来回跳。
- 路径：取数脚本把少量控制点做 Chaikin 平滑（3 次），每 50 m 重采样；场景按弧长取点，全程缓入缓出。
- 航向看向前方 `lookAheadKm` 处的路径点，不看下一个顶点；横滚 = 前方航向变化 × 0.6，限制在 ±7°。
- 高度：取数脚本用 DEM 算沿线地面最高点（半径约 400 m）+ `heightAboveGround`，再做 ±1 km 的滑动最大和平均，保证不穿山、不颠簸。
- 标签：每帧 `idle` 后用 `map.project` 算位置（考虑地形），写入 state 后再 `continueRender`。
- 参数经验：离地 2000 m 以上、俯仰 75–80°、前视 4–6 km 才能看到天际线；离地太低时 10 m 分辨率影像会糊成一片。
- 速度：镜头要在时长内飞完整条航线，`scripts/lib/flyover.mjs` 按画面底边地面每秒掠过的画面高度检查（≤ 0.5），长路线只飞关键一段。
- 软件渲染每帧数秒；交付前渲 2–3 秒 MP4 看是否闪烁。

**地标近景（`Landmark`，`scripts/lib/landmark.mjs`）**
- 相机始终看着 `target`：水平距离从 `startDistanceKm` 按几何级数缩到 `endDistanceKm`，同时绕转 `orbitDegrees`，缓入缓出；每帧 `calculateCameraOptionsFromTo(相机, 海拔, 目标, 目标地面高)`。
- 取数脚本沿相机轨迹查周围地面，低于 `clearance` 时抬高相机（滑动最大 + 平均，不颠簸），写入 `geo/landmark/camera.json`。
- 影像默认取到 14 级（EOX 原生约 10 米），`endDistanceKm` 小于 4 时画面发软；配了 `tiandituTk` 且目标在中国时，最近两环自动加深一级（15 级，国内亚米级数据），近景推镜明显更锐利，缺失瓦片由上一级过采样补齐。

**通用图层（`GeoLayers`，`scripts/lib/layers.mjs`）**
- 相机：关键帧 `{center, zoom, pitch, bearing, at}`（`fit` 由取数脚本按画幅换算成中心和缩放），段间缓入缓出；缩放时中心按 `(2^−z0 − 2^−z)/(2^−z0 − 2^−z1)` 移动，被推近的地方在画面上不动。取数与场景共用这个函数，按每一帧的视野下载影像、地形或矢量瓦片。
- 地形底图时，取数脚本沿相机中心采样地面高度并平滑，场景每帧用 `jumpTo({ elevation })` 写入，`centerClampedToGround: false`，原因同航拍。
- 数据：每层一个 GeoJSON 源，要素属性 `t` 为点亮时间（日期 → 小数年，或顺序号）。逐帧只用 `setPaintProperty` 改表达式里的当前时间：透明度 `interpolate(当前 − t)`，新出现的线先白、先粗再回本色；沿线生长用 `lineMetrics` + `line-gradient` 的 `step(line-progress)`。不逐帧换数据。
- 长度：沿线每 100 m 取样，60 m 内已计过的样点跳过，并行的上下行轨道和重叠线段只算一次，记在最早的要素上；有高亮单元时线在边界处切开，界内长度单独累计。
- OSM：范围按 4° 分格查询并逐格缓存；同名同日期的线段合并后按范围简化。缺日期的线可按同名线路补齐，其余默认丢弃并在日志里写明长度。

**太空俯冲（`SpaceZoom`，`scripts/lib/space.mjs`）**
- MapLibre `projection: { type: "globe" }`；缩放从约 1.4（整球）到 `endZoom`（12–13.2），在 log 空间缓入缓出；中心按 `1 − 2^(−1.6·Δzoom)` 指数收敛到目标，低缩放时还能看到自转，高缩放时目标稳稳落在画面中心。
- 影像：0–8 级 NASA Blue Marble，6–13 级 EOX Sentinel-2 cloudless 2016；在 5.5–7 级之间交叉淡化（Sentinel-2 图层的 `raster-opacity` 写成随 `zoom` 插值的表达式，不需要逐帧改样式）。
- 取数与场景共用同一个相机函数：取数时逐帧算视野需要的瓦片（含 z−1 级，地球投影在小比例尺时会请求低一级的瓦片；俯仰后远处再多取 1.5 级以下），全部下载到本地。改相机参数或时长后必须重新取数，否则缺瓦变黑。
- 分段大字按缩放区间出现；城市边界在接近落点时发光描出；落地后才出街区标签。

## 第 4 档：三维地形

### 4a 地形倾斜底板（`TerrainPlate`）

`raster-dem`（Mapterhorn，terrarium，512 像素）+ `color-relief` + `hillshade`（`igor`）+ `terrain`（夸张 1–1.6）+ `sky`；倾角 45–70°，底板只渲染一次，CSS 缓推 0.4–0.6 级；低缩放级别扩大下载范围覆盖远景。

### 4b Blender 预渲（`BlenderFlyover`）

`npm run data -- flyover blender` → `BLENDER=<路径> node scripts/blender-render.mjs` → `public/geo/blender/flyover.mp4` → 场景叠字。

- 高度图：DEM 瓦片拼接后按 `(h - min) / (max - min)` 写 16 位灰度 PNG（`scripts/lib/dem.mjs` 的 `png16`）。
- **两个坑**：拼接时必须拷贝原始像素，任何重新编码（包括 sharp 默认的 `toBuffer()`）都会改动 terrarium 的 RGB 值，地形变成尖刺；sharp 写 16 位 PNG 时容易被降成 8 位，用 `png16`。
- `scripts/blender/terrain.py`：网格 + Displace（UV、强度 = 高差 × 夸张）、Sentinel-2 贴图、Nishita 天空 + 同方向太阳、相机 Track To 前方点、Cycles CPU + 降噪、合成器 Mist 通道做远景大气、曝光 −0.6 防雪面过曝。
- CPU 渲染全片要几个小时；先用 `--res=960x540 --frames=…` 渲一小段，再渲全片（参数见模板 README）。
- 相机路径、时长缓动与 `TerrainFlyover` 一致，两种画法可以互换。

## 成片编排（`film.json`）

- 时间线由 `scripts/lib/film.mjs` 的 `filmTimeline` 统一计算，所有合成和脚本都用它，所以 Remotion 成片和 HyperFrames 工程的每个镜头起点一致。
- 每个镜头保持自己在 `scene-list.json` 里的时长（场景内的节奏大多按这个时长的比例计算）；转场让下一镜提前开始、与上一镜重叠，重叠不超过任一镜头的三分之一。
- 在 `<Sequence>` 里 `useVideoConfig().durationInFrames` 返回的是该镜头自己的时长，所以场景代码不用改就能放进成片。
- 逐镜标题覆盖经 `ShotContext` 传给 `Title`。
- 片头片尾卡（`src/film/TitleCard.tsx`）：`visual` 默认 `clean`（径向渐变 + 轻经纬网格）；`image` 铺 `public/` 本地图并加暗晕；`globe` 加载 Blue Marble（`earth`）——近黑海洋提亮、正交投影反算到 `center` 纬度、自转只平移经度、每帧 Canvas 双线性采样并加光照与大气。
- HyperFrames：`FilmShot-<画幅>` 合成按序号单独渲染一个镜头（含标题覆盖、不含转场），`hyperframes.mjs` 把它们写成每镜一个子合成，转场在镜头外层 `div` 上用 GSAP `fromTo` 重建（视频本身只计时，不做动画）。

## 关于 Cesium

Remotion 官方 Cesium 技法（`CesiumFlythrough`）用 MapTiler 地形影像或 Google Photorealistic 3D Tiles，**需要 Key**；Google 城市模式限 30 秒并显示“For promotional purposes only”，在中国大陆不可用。它的相机思路已在 `TerrainFlyover` 中用免 Key 数据实现。需要真实建筑立面且有 Key 时，见 `projects.md`。

## 渲染命令

模板内一律用 `npm run still` / `npm run render`（自动选择 GL，`REMOTION_GL` 可强制）；下面两条只用于模板外的工程。

```bash
npx remotion render <入口> <合成ID> out/x.mp4 --gl=angle      # 有 GPU
npx remotion render <入口> <合成ID> out/x.mp4 --gl=swangle    # 没有可用 WebGL2
```

报错 `WebGL2 is required` 就是没有可用 GPU，改用 `swangle`（模板脚本自动切换）。地图场景保持 `--concurrency=1`。WebGL 场景在软件渲染下很慢（倾斜城市 1080p 每帧可达 10 秒），交付机最好有 GPU。
