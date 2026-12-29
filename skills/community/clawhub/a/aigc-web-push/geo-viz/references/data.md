# 免 Key 数据来源

默认路径不需要 API Key。**免 Key 不等于无限量或免署名**：只取本镜范围，遵守各来源当前的许可和服务条款（使用前打开条款页确认，条款会变），在 manifest 和画面中署名。

取数顺序：先查作品 `geo/` 缓存 → 再按本表获取 → 写入 manifest（见 `storage.md`）。

## 边界与底图

| 需要 | 来源 | 用法与限制 |
| --- | --- | --- |
| 国界、海岸、一级行政区（小中比例尺） | Natural Earth <https://www.naturalearthdata.com> | 公有领域；1:110m 适合全球/大洲，1:10m 适合国家。另有按不同国家视角绘制国界的版本。默认国界不是面向中国大陆发布的合规底图（`cartography.md` §10） |
| 行政区细分 | geoBoundaries <https://www.geoboundaries.org> | 逐级核对版本与许可；中文名需另行核对 |
| 中国标准地图 | 自然资源部标准地图服务 <http://bzdt.ch.mnr.gov.cn/> | 面向中国大陆发布、出现中国国界时使用；原样使用并保留审图号 |
| 中国省/市/县边界（草稿） | 阿里云 DataV.GeoAtlas `https://geo.datav.aliyun.com/areas_v3/bound/{adcode}_full.json` | 含台湾、南海诸岛与九段线；坐标为 GCJ-02（模板转 WGS-84）；**非标准地图**，只作草稿/示意 |
| 国家标注点 | Natural Earth 1:50m `LABEL_X/LABEL_Y` | 含新加坡、中国香港等 1:110m 缺失的小经济体 |
| 矢量底图瓦片 | OpenFreeMap <https://openfreemap.org> | 样式 `liberty` / `bright` / `positron` / `dark` / `fiord`；只做用户发起的小范围离线下载，遵守其条款中的数量、并发和 User-Agent 要求；批量生产用自托管或区域 PMTiles |
| OSM 区域数据 | Geofabrik <https://download.geofabrik.de> | 按国家/地区下载 PBF，再用 osmium 裁切；ODbL 署名 |
| OSM 小范围查询 | Overpass API（`overpass-api.de`，镜像 `maps.mail.ru`） | 仅低频小查询，带 User-Agent，结果存本地（模板 `cityPlan` 取地铁线网，缓存后不再请求）；OSM 可能滞后于新线开通 |
| 本地瓦片归档 | PMTiles <https://github.com/protomaps/PMTiles> | `pmtiles extract` 按范围导出；许可沿用原始数据 |

## 地形与影像

| 需要 | 来源 | 用法与限制 |
| --- | --- | --- |
| MapLibre 地形瓦片 | Mapterhorn <https://mapterhorn.com> | `https://tiles.mapterhorn.com/{z}/{x}/{y}.webp`，terrarium 编码，512 像素，全球约到 12 级；署名见 <https://mapterhorn.com/attribution> |
| 全球高程瓦片 | AWS Terrain Tiles <https://registry.opendata.aws/terrain-tiles/> | 匿名访问；各地分辨率不同 |
| 高程 GeoTIFF | Copernicus DEM GLO-30 / GLO-90（AWS Open Data） | 按范围下载；它是 DSM（含树木建筑），不要称为裸地 |
| 裸地高程 | FABDEM <https://www.fabdem.org> | CC BY-NC-SA 4.0，**不可商用**（商用要向 Fathom 购买授权）；商业成片用 Copernicus DEM，并说明它是含建筑和植被的表面高程 |
| 海底地形 | GEBCO <https://www.gebco.net> | 记录垂直基准，不与陆地 DEM 混用 |
| 全球影像纹理 | NASA Blue Marble / GIBS（WMTS `BlueMarble_NextGeneration`，EPSG:3857，0–8 级） | 公有领域；概览尺度，不是高清卫星；仅 `card.visual: "globe"` 时取一张 4096×2048 的 EPSG:4326 整图（`earth`），`space` 按相机路径下载瓦片 |
| 卫星影像瓦片（免 Key） | EOX Sentinel-2 cloudless **2016** `https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg` | CC BY 4.0，官方 FAQ 允许商用（含视频模板），原生约 10 米（约 14 级；`flyover`、`space` 为控制瓦片数取到 13 级，`landmark` 取到 14 级）；**2018 年及以后的图层是 CC BY-NC-SA，商用要买授权**；注意 URL 里 `{y}` 在 `{x}` 前；署名“Sentinel-2 cloudless by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)” |
| 中国高清影像瓦片（需 `tk`） | 天地图 `https://t{0–7}.tianditu.gov.cn/DataServer?T=img_w&x={x}&y={y}&l={z}&tk={tk}` | 国内城市与地标可达亚米级、年份新；CGCS2000 与 WGS-84 在瓦片精度内对齐，可直接叠 OSM/DEM；免费申请 `tk`，须署名「影像来源：天地图」，商用前核对当前服务条款；**海外出口易遇 418 拦截**，模板按瓦片自动回退 EOX，连续失败即熔断 |
| 区域影像（原始） | Copernicus Sentinel-2 <https://dataspace.copernicus.eu> | 约 10 米分辨率；注意云量与拍摄日期 |
| Sentinel-2 L2A 检索（免 Key） | Element84 Earth Search STAC `https://earth-search.aws.element84.com/v1/search`（集合 `sentinel-2-c1-l2a`，旧数据 `sentinel-2-l2a`） | 2017 年起，10 米真彩 `visual` COG；Copernicus 数据免费可商用，署名“含修改的 Copernicus Sentinel 数据（年份）”；模板 `satellite` 只按范围读取 |
| Landsat 历史影像（免 Key） | Microsoft Planetary Computer STAC，集合 `landsat-c2-l2`；匿名令牌 `https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2` | 1982 年起，30 米地表反射率；USGS 公有领域，署名“Landsat 影像：USGS”；2003-05-31 后的 Landsat 7 有条带 |
| 地表覆盖 | ESA WorldCover <https://esa-worldcover.org> | 植被/水体/裸地分层设色 |

**影像选型分工：** 全球/全国/大尺度与无 Key 场景用 EOX 2016 即可；中国国内城市、街道、地标近景与快速推镜优先天地图（需 `tk`，清晰度和年份远好）；山川、峡谷、流域、大坝的三维地形镜头，影像贴 Mapterhorn/Copernicus DEM（坐标系天然对齐无偏移）。同一镜头原则上不混两来源；天地图缺瓦或海外 418 时会回退 EOX，因此取数日志同时出现两来源时必须抽代表帧检查混源接缝，接缝可见时整镜回退 EOX、降低最高 zoom 或改构图，不交付拼布感画面。

`remotion-geo-starter` 取数会按实际瓦片来源写 `public/geo/<镜头>/credit.json` 与 `manifest.json`；画面署名和片尾来源以这些生成文件为准；`scenes.config.json` 只写固定数据归属。

## 道路、建筑、水系

| 需要 | 来源 | 用法与限制 |
| --- | --- | --- |
| 真实路线 | OSRM <https://project-osrm.org> | 公共演示服务器只适合少量一次性请求；批量自托管 |
| 道路、铁路 | OSM / Geofabrik | 按主题筛选等级 |
| 建筑足印与高度 | OSM、Overture Maps <https://overturemaps.org> | 按范围导出 GeoJSON；体量示意 |
| 河流、湖泊（概略） | Natural Earth `ne_10m_rivers_lake_centerlines`、`ne_10m_lakes` | 公有领域；按河名取干流（同一条河可能分段命名，如长江在 NE 中是 Tuotuo / Tongtian / Jinsha / Chang Jiang / Yangtze）；宽阔河口可能缺线，模板从 1:50m/1:110m 补齐 |
| 流域范围 | HydroBASINS <https://www.hydrosheds.org/products/hydrobasins> | 按大洲下载（如 `hybas_as_lev05_v1c.zip`，约 8 MB）；同一流域的单元 `MAIN_BAS` 相同；可免费用于科研、教育和商业，须署名（Lehner & Grill 2013） |
| 河网（精细） | HydroRIVERS | 文件很大（按大洲数百 MB）；需要支流细节时再用 |
| 历史疆域、古道 | 经核验的史料与历史地图数字化 | 记录出处；不用现代 OSM 或现代国界替代 |

## 专题数据

| 主题 | 来源 |
| --- | --- |
| 人口 | WorldPop、联合国人口司、Natural Earth `POP_EST`（概略） |
| 城镇点位与人口 | GeoNames `https://download.geonames.org/export/dump/cities5000.zip`（另有 500/1000/15000），CC BY 4.0；各地普查年份不一，只作示意 |
| 经济 | World Bank Open Data：`https://api.worldbank.org/v2/country/all/indicator/{指标}?date=2000:2023&format=json&per_page=20000`，免 Key，CC BY 4.0；结果里混有地区与收入组汇总，按 ISO3 与国家列表匹配去掉 |
| 地震 | USGS ComCat `https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&starttime=…&endtime=…&minmagnitude=…`，公有领域，单次 ≤ 20000 条 |
| 台风、飓风路径 | NOAA IBTrACS v04r01 `…/ibtracs/v04r01/access/csv/ibtracs.{WP,EP,NA,NI,SI,SP,last3years}.list.v04r01.csv`，公有领域（引用 Knapp et al. 2010）；西北太平洋优先用中国气象局 `CMA_WIND`（2 分钟平均）；`USA_WIND` 在大西洋、东太平洋来自国家飓风中心 NHC，其余海域来自 JTWC，都是 1 分钟平均、数值偏大；登陆用 `DIST2LAND` 由正变 0 的定位点（`LANDFALL` 是向前看的距离，会提前一个时次） |
| 火点 | NASA FIRMS |
| 气候 | ERA5 / Copernicus CDS（按产品条款） |
| 天气、海洋 | NOAA |
| 省市统计数据 | 国家统计局 <https://data.stats.gov.cn>、各省统计年鉴；指标定义与年份写进画面来源行 |

每份数据记录指标定义、单位、年份、下载日期。

## 坐标系

| 来源 | 坐标系 |
| --- | --- |
| OSM、OpenFreeMap、Natural Earth、HydroSHEDS、Mapterhorn、EOX、Sentinel-2 / Landsat（重投影后） | WGS-84 |
| 高德、腾讯地图、谷歌地图中国区、DataV.GeoAtlas | GCJ-02 |
| 百度地图 | BD-09 |

在中国境内混用会偏 300–700 米。配置里给点加 `"crs"`，取数脚本统一转换；命令行：`node scripts/lib/china-coords.mjs gcj02 121.5055 31.2335`。

## 规模化供数

不要每个任务都去请求公共服务：上游件默认走 `$HOME/.cache/geo-viz`（见 `storage.md`）；多机再挂版本化的区域数据包（PMTiles、DEM、矢量），缓存键含数据集、版本、范围、缩放和处理参数。不得用轮换身份或拆分请求规避服务限制。
