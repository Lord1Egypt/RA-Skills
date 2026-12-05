# 外部项目

首选本技能的 `templates/remotion-geo-starter`（已实测）。模板覆盖不了时，按下面的成熟度选用。下表信息核实于 2026-11；使用前再看项目当前的 README、版本和许可证。

## 官方与默认可用

| 项目 | 用途 | 说明 |
| --- | --- | --- |
| Remotion `remotion-maps` 技能 <https://github.com/remotion-dev/skills> | 官方 MapLibre / Mapbox / MapTiler / 静态图 / Cesium 技法 | `npx skills add remotion-dev/skills --skill remotion-maps`（环境禁止安装技能时跳过；在 HyperFrames 工程里只用起步工程）。MapLibre 技法与 `render-stability.md` 是固定底板做法的来源。仓库**没有许可证文件**：可以安装使用，不要把代码复制进本技能 |
| ↳ 其中 Cesium `CesiumFlythrough` | 写实航拍：MapTiler 地形 + 卫星影像；或 Google Photorealistic 3D Tiles 真实城市 | **需要 Key**（Google 还要开通计费）；Google 城市模式限 30 秒、画面强制显示 “For promotional purposes only”、中国大陆不可用；运行时从 CDN 加载 Cesium；无标签和数据叠层。有 Key 且需要真实建筑立面时用它，其余情况用模板 `TerrainFlyover` / `CityMassing` |
| MapLibre GL JS <https://maplibre.org/maplibre-gl-js/docs/examples/> | 底图、地形、建筑挤出 | 从官方示例复制 source/layer 配置，相机交给帧 |
| d3-geo / Turf | 投影、空间计算 | 第 1 档基础 |

## 在 HyperFrames 工程里使用

| 项目 | 用途 | 说明 |
| --- | --- | --- |
| HyperFrames Registry <https://github.com/heygen-com/hyperframes>（Apache-2.0） | `npx hyperframes add <名称>` 安装可编辑的组件源码 | 地图类：`us-map`、`us-map-bubble`、`us-map-flow`、`us-map-hex`、`spain-map`、`world-map`、`nyc-paris-flight`、`north-korea-locked-down`；图表类：`bar-chart-race`、`data-chart`。和起步工程的分工及交付前的改造见 `hyperframes.md` |

## 知识与规范（按需读，不是成片工具）

| 项目 | 内容 | 说明 |
| --- | --- | --- |
| muend/geoai-skills `cartography-geoviz`（MIT） | 制图规范：归一化、分级、色彩、投影、校验流程 | 规范与本技能 `cartography.md` 一致，无需另读 |
| znlgis/opengis-skills（MIT） | GDAL、PROJ、PostGIS、QGIS 等 GIS 处理 | 复杂数据准备（大栅格裁切、重投影、空间数据库）时参考 |
| mapbox/mapbox-agent-skills（MIT） | Mapbox 官方数据可视化模式 | 需要 Mapbox token |
| OpenCesium/SuperGIS-Skills | 21 个网页地图库的官方示例索引（含高德、百度、天地图） | 交互式网页地图用；**无许可证**，只作参考 |
| Vincentwei1021/video-shotcraft（Apache-2.0） | 产品宣传片镜头配方（运镜、节奏、转场） | 不含地理内容；可借鉴片头片尾和镜头节奏 |

## 按需

| 项目 | 用途 | 说明 |
| --- | --- | --- |
| deck.gl <https://deck.gl> | 大规模轨迹、弧线、热力 | 叠在 MapLibre 上，时间由帧给出 |
| PMTiles / Protomaps <https://github.com/protomaps/PMTiles> | 区域瓦片归档、自托管 | 批量生产的底图方案 |
| BlenderGIS <https://github.com/domlysz/BlenderGIS> | 在 Blender 界面里导入 DEM、影像、矢量 | 手工制作时用；自动化流程用模板 `scripts/blender/terrain.py` |

## 实验（先单独验证，不作默认）

three-map-terrain、three-geospatial（大气云层，部分 Alpha）。

## 镜头设计参考（独立应用，不替代 Remotion 时间轴）

OpenAnimateMyMaps、Video-GeoMap-Animator、GlobeStudio：可参考镜头关键帧与构图；导出素材进成片前核对底图与影像许可。

## 采用前最低验证

能在当前环境安装并渲出目标分辨率 MP4；渲染时数据全部本地（取数经 `$HOME/.cache/geo-viz`）；同一帧重复渲染一致；代码与数据的许可都已核对。未验证前只能称“候选”。
