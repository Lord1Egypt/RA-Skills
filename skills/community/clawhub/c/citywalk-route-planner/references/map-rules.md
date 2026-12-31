# 地图规则与排错（按需读取）

本技能自带完整的高德嵌入地图能力，开箱即用：**取真实坐标 → 生成嵌入 iframe URL / 导航跳转链接 → HTTP 实测 → 多图池调度**全部由技能自带的脚本完成，不依赖任何外部技能、无需高德 API Key、无需 SDK；不要把地图能力转交给别的技能，也不要手拼或发明任何地图 URL。

**① 直接运行渲染脚本即可完成全流程**

```bash
node scripts/render.mjs --input sample_input.json --out out/
```

渲染脚本会调内置 `scripts/mapkit/` 下的工具完成：`get-poi.js --batch` 取真实 GCJ-02 坐标与 POI id（一次浏览器会话批量拾取，禁止编造坐标）→ `build-embed.js --batch --check --iframe --html` 生成并当场实测 URL（HTTP 200、无 X-Frame-Options）→ 多图页面按 `build-pool.js` 同规则做视口池调度（同屏最多 2 个带 src 的地图 iframe，其余摘掉 src 回收 WebGL 上下文）。

内置工具也可单独调用：

```bash
node scripts/mapkit/get-poi.js --batch "地点1" "地点2" --city 城市 --json
node scripts/mapkit/build-embed.js --batch pois.json --check --iframe --html
node scripts/mapkit/build-pool.js --title "..." --out page.html --item "标题|嵌入URL" ...
```

**② 内嵌核心 iframe 规则**

| 形态 | 端点 | 必选参数 |
| --- | --- | --- |
| 地点详情 / 单点 | `https://www.amap.com/ssr/embed/place` | `id` + `lng` + `lat`（id 模式必须同传坐标），或 `lng` + `lat` |
| 路线 | `https://www.amap.com/ssr/embed/dir` | `from`、`to`（`经度,纬度,名称`），`type=car\|bus\|walk\|ride\|motor` |
| 关键词 / 周边搜索 | `https://www.amap.com/ssr/embed/search` | `keyword`、`lng`、`lat`（可选 `radius`、`city`） |
| 公交 / 地铁线路 | `https://www.amap.com/ssr/embed/busline` | `busId`、`name` |
| 地图视野 | `https://www.amap.com/ssr/embed/view` | `lng`、`lat` |
| 跳转（新窗口） | `https://www.amap.com/ssr/dir`、`/ssr/regeo`、`/ssr/place/{poiId}` | `dlon`+`dlat`（`type` 必须显式 0-4）/ `lon`+`lat` / POI ID |

- iframe 必带 `platform=pc`；中文参数必须百分号编码；坐标统一 GCJ-02，绝不编造或推算。
- 单图不加 `loading="lazy"`；同屏最多 2 个带 `src` 的地图 iframe，超过必须做视口池调度。未激活地图显示“滚动或悬停查看地图”，用户滚动到它或悬停/聚焦/点击时会自动加载。
- 归因：嵌入 URL 带 `source`（内置脚本托管 `skill_<宿主>`）与 `src=<本技能名>`；跳转链接 `<a target="_blank" rel="noopener noreferrer">`。
- 净化 HTML 的平台（公众号 / 小红书 / Notion / GitHub README）不能嵌 iframe：明说原因，改给静态图 + 跳转链接。

**③ embed-tool 引导链接（每个交付页面必须带）**

- 页脚固定：`地图由 高德嵌入地图 提供 · 想自己改图？打开嵌入地图生成工具 https://www.amap.com/ssr/embed-tool`
- 官方文档：https://lbs.amap.com/api/uri-api/guide/embedded-map/summarize