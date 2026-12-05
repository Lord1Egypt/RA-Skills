# 存储与缓存

渲染用的副本在作品目录：Remotion 用 `public/geo/`，HyperFrames 用 `assets/geo/`。每份数据写入该目录的 `manifest.json`（字段见 `props-contract.md`）。只取本镜需要的范围和缩放；损坏、过期或范围不足才补取。技能包只带说明和模板，不带数据。

## 本机缓存（`$HOME/.cache/geo-viz`）

`scripts/fetch-data.mjs` 默认读写这里；环境变量 `GEO_VIZ_CACHE`（绝对路径）可改位置。路径相对结构与作品 `geo/` 一致（例如 `dem/tiles/12/3432/1687.webp`）。

- **进缓存：** 瓦片（DEM / 影像 / 矢量底图）、Natural Earth 原始 GeoJSON、HydroBASINS、DataV 边界、GeoNames、IBTrACS、OSM Overpass 单元格、地球贴图等可按路径身份复用的上游件。作品里已有、缓存还没有时，取数会回填。
- **不进缓存：** 本片加工产物（`plans/`、相机路径、裁切后的 `data/*.json`、带 `cfg.names` 的国界矢量、卫星镶嵌、Blender 导出、`manifest.json` 等），只留在作品目录。

## 查找顺序

```text
需要资源
  → 作品 geo/ 已有且校验通过 → 直接用
  → 本机缓存命中 → 复制到作品 geo/
  → 都没有 → 按 data.md 从允许的来源获取本镜范围
            → 预处理（裁切、投影、简化、平滑）
            → 写入作品 geo/ 与 manifest
            → 上游原始件同时写回本机缓存
  → 获取失败 → 停止该镜并报告缺什么；不用残缺瓦片或假地理凑数
```

取数结束会打一行：`machine cache …: restored N, newly stored M`。

## 跨机器（可选）

多机反复覆盖同一地区时，可再挂只读的版本化资产层（对象存储 + CDN）：区域 PMTiles、DEM、矢量提取物、纹理。键含数据集、版本、范围、缩放、坐标系、处理参数；不同许可分开；只缓存许可允许再分发的数据。没有这一层时，本机缓存照常工作。

## 不要做

- 预先镜像整个地球。
- 把原始数据打进技能包或 npm 包。
- 拆分请求或轮换身份来规避服务限制。
- 把来源或许可未核实的数据写进缓存。
- 绕过本机缓存、每部片重新从源站全量下载。
