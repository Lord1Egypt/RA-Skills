# 数据预处理

重处理放在渲染之前（取数脚本或命令行），不放进 Remotion / HyperFrames 的帧循环。

## 纯 Node 方案（无需安装 GDAL）

| 任务 | 工具 |
| --- | --- |
| 面积、距离、简化、缓冲、裁切、沿线取点 | `@turf/turf`（`area`、`length`、`simplify`、`lineSliceAlong`；按范围框裁切大洲、国家这类大多边形用 `intersect`，`bboxClip` 会破坏它们的环） |
| 大文件简化、格式转换、按属性筛选 | `npx mapshaper in.shp -filter 'CONTINENT=="Asia"' -simplify 10% -o format=geojson out.geojson` |
| TopoJSON → GeoJSON | `topojson-client` 的 `feature()` |
| 瓦片按范围下载 | 模板 `scripts/lib/plan.mjs` 的 `tilesForBBox` + 限并发下载 |
| PMTiles 按范围导出 | `pmtiles extract <源> out.pmtiles --bbox=西,南,东,北 --maxzoom=N` |

模板只用 `@turf/turf`、`shapefile`、`fflate`、`sharp`；`mapshaper`、`topojson-client`、`pmtiles` 要另行 `npx` 或安装。

## GDAL / QGIS（处理栅格 DEM、影像时）

```bash
# 按范围裁切 DEM 并转为 WGS84
gdalwarp -t_srs EPSG:4326 -te 西 南 东 北 -r bilinear in.tif dem_clip.tif
# 降采样到目标分辨率（度）
gdalwarp -tr 0.0005 0.0005 -r average dem_clip.tif dem_small.tif
# Shapefile → GeoJSON（RFC 7946，坐标保留 6 位小数）
ogr2ogr -f GeoJSON -lco RFC7946=YES -lco COORDINATE_PRECISION=6 out.geojson in.shp
# OSM PBF 按范围裁切
osmium extract -b 西,南,东,北 region.osm.pbf -o clip.osm.pbf
```

## 路线

- OSRM 返回的折线先 `turf.simplify`（模板容差 0.0004°），再在场景中按弧长生长。
- 跟随镜头需要更平滑的路径：按固定间距重采样后做 Chaikin 平滑，参数写进 manifest。
- 不把不连续的路段拼成一条线。

## 记录

坐标系转换、简化容差、平滑参数、垂直夸张都写进 manifest 的 `processing`。不要把未裁切的国家级 PBF 或全球 DEM 放进作品仓库。
