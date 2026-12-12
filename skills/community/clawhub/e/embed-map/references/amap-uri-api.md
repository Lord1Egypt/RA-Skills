# 高德 URI API 参数全表（内化版）

> 来源：官方文档 lbs.amap.com/api/uri-api/guide/embedded-map/*（抓取核验 2026-11-25）+ 跳转链接规范（www.amap.com/ssr，核验 2026-11-25）。
> 用途：`build-embed.js` 的参数依据。文档与官方在线版有出入时，以在线版为准并更新本文件。
> 官方在线文档：https://lbs.amap.com/api/uri-api/guide/embedded-map/summarize

## 两族 URL

| 族 | 前缀 | 用途 |
| --- | --- | --- |
| 嵌入（iframe 留站内） | `https://www.amap.com/ssr/embed/<形态>` | 地点详情页 place、单个地点 place、路线 dir、公交/地铁线路 busline、搜索结果 search、地图视野 view |
| 跳转（新窗口打开） | `https://www.amap.com/ssr/<形态>` | 路线规划 dir、坐标信息页 regeo、POI 详情页 place/{poiId} |

免 Key、免 JSAPI，适用移动端和 PC 端（嵌入 view 仅 PC）。一律用 `node scripts/build-embed.js <形态> ...` 生成，不手拼。

## 通用规则

- 嵌入形态 iframe **始终传 `platform=pc`**：它不是限制"仅电脑可看"，而是关闭服务端向 `m.amap.com` H5 主站的 **HTTP 307 重定向**（2026-11-25 实测移动端 UA 不带 `platform=pc` 会 307 跳到 `m.amap.com/search/mapview/...`）。
  - 传 `platform=pc`：手机浏览器访问宿主页时，iframe 框内仍能自适应展示纯净的 `/ssr/embed/*` 嵌入地图卡片，不带顶部搜索栏与底部 App 下载引导条。
  - 不传 `platform=pc`：移动端访客会在 iframe 里看到完整的 `m.amap.com` H5 主站页面，且 `view` 等形态无移动端对应页。
  - 例外：跳转形态（`nav` / `regeo` / `detail`）新窗口打开高德，移动端需要跳到 `m.amap.com` 或唤起 App，因此**不带** `platform`。极少数刻意要在 iframe 里展示完整 H5 主站界面的场景才去掉该参数。
- iframe 标准属性：`width/height` 自定义（可 CSS 自适应）、`style="border:0"`、`allowfullscreen`、`referrerpolicy="strict-origin-when-cross-origin"`。**不要加 `loading="lazy"`**：实测部分环境（第三方 iframe / 无头浏览器）会导致瓦片不加载。
- 宿主页必须 HTTPS；部分浏览器限制非安全页嵌入。
- 宿主 CSP 若有 `frame-src` / `frame-ancestors` 限制会拦截 iframe；高德嵌入端点本身无 X-Frame-Options。
- 嵌入地图交互：访客可拖动、切标准/卫星底图；缩放需按住 Cmd（Mac）/ Ctrl（Windows）滚轮。暂不支持实时路况。
- 使用前阅读《高德地图嵌入服务条款》https://map.amap.com/doc/serviceitem.html，仅限合法展示用途。
- `zoom` 加载完成后自动取景至完整内容/线路/结果；`src` 为使用方来源标识，建议填写。
- `source` 为本技能自己的归因标记：`build-embed.js` 对所有形态自动追加，值形如 `source=skill_qoder`（`skill` + 自动探测到的调用工具），探测不到工具时只有 `source=skill`。官方文档未列此参数，但实测各端点接受且返回 200（2026-12-08）。`source` 与 `src` 语义不同：前者表明"由本技能生成"，后者是使用方自己的站点标识。
- `maptype=roadmap|satellite`，默认 roadmap。

## 嵌入地点详情页（id 模式）

`https://www.amap.com/ssr/embed/place` — 传 POI ID，页面自动查并展示名称、坐标、地址。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| id | B0K3C7EM0G | 地点的 POI ID | 是 | 从高德 PC 端地点详情页 URL 取，或 get-poi.js |
| name | 高德地图总部 | 地点名称 | 否 | 由 POI 详情自动补齐 |
| address | 北京市朝阳区望京东园四区4号楼 | 地点地址 | 否 | 由 POI 详情自动补齐 |
| zoom | 16 | 缩放级别 | 否 | 默认 16 |
| maptype | roadmap | 底图类型 | 否 | roadmap/satellite |
| platform | pc | 终端标记 | 否 | iframe 始终传 pc |
| src | mypage | 来源标识 | 否 | 建议填 |

## 嵌入单个地点（坐标模式）

同一端点 `/ssr/embed/place`，已知经纬度时用。名称地址不传时逆地理自动补齐。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| lng | 116.489729 | 地点经度 | 是 | 与 lat 成对；GCJ-02 |
| lat | 40.002539 | 地点纬度 | 是 | 与 lng 成对 |
| name | 高德地图总部 | 地点名称 | 否 | 不传逆地理补齐 |
| address | 北京市朝阳区望京东园四区4号楼 | 地点地址 | 否 | 不传逆地理补齐 |
| zoom / maptype / platform / src | | 同 id 模式 | 否 | zoom 默认 16 |

## 嵌入路线

`https://www.amap.com/ssr/embed/dir` — A 到 B 走法，五类出行方式，驾车支持途经点。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| from | 116.481028,39.989643,望京 | 起点，格式 lon,lat[,name] | 是 | 名称可空但**保留占位逗号**；起终点不可全为空，起点为空自动传当前位置 |
| to | 116.407428,39.904178,天安门 | 终点，格式同上 | 是 | |
| via | 116.434,39.914,途经点A;116.42,39.921,途经点B | 途经点，格式同上 | 否 | 多个用分号 `;` 分隔；**仅 type=car** |
| type | car | 出行方式 | 否 | car 驾车 / bus 公交 / walk 步行 / ride 骑行 / motor 摩托；默认 car |
| policy | 1 | 算路策略，保证方案顺序与分享方一致 | 否 | 驾车：1 推荐、2 躲避拥堵、3 不走高速、4 避免收费；公交：0 推荐、2 换乘少、3 步行少、5 无地铁 |
| ride_type | bike | 骑行类型 | 否 | bike 自行车 / elebike 电动车；仅 type=ride，默认 bike |
| idx | 0 | 选中的方案序号 | 否 | 从 0 起，默认第一条 |
| from_poiid | B0FFFAB6J2 | 起点 POI ID | 否 | 提升起点定位精度 |
| from_adcode | 110000 | 起点城市编码 | 否 | 跨城算路 |
| to_poiid | B0FFH4ZE4F | 终点 POI ID | 否 | 提升终点定位精度 |
| to_adcode | 110000 | 终点城市编码 | 否 | 跨城算路 |
| zoom / maptype / platform / src | | | 否 | zoom 默认 12，算路后自动取景完整路线 |

官方示例：`/ssr/embed/dir?from=116.481028,39.989643,望京&to=116.407428,39.904178,天安门&type=car&policy=1&platform=pc`

## 嵌入公交/地铁线路

`https://www.amap.com/ssr/embed/busline` — 一条完整线路的走向与站点。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| busId | 900083239069 | 线路 ID | 是 | 从高德 PC 端线路详情页 URL 取 |
| name | 地铁1号线 | 线路名称 | 是 | 线路信息卡展示 |
| keywords | 地铁1号线 | 线路搜索关键词 | 否 | 与 busId 配合拉取线路数据 |
| city | 110000 | 城市名/区号/城市编码 | 否 | 同名线路跨城时定位 |
| type | 2 | 线路类型 | 否 | 1 公交，2 地铁 |
| frontName | 苹果园 | 起点站名 | 否 | 信息卡展示 |
| terminalName | 环球度假区 | 终点站名 | 否 | 信息卡展示 |
| color | 4A8FD7 | 线路颜色 | 否 | 不带 # 号 |
| lng / lat | 116.481028 / 39.989643 | 地图中心点 | 否 | 缺省按线路范围自动取景 |
| zoom / maptype / platform / src | | | 否 | zoom 默认 13，加载后自动取景完整线路 |

官方示例：`/ssr/embed/busline?busId=110100023111&name=地铁1号线&keywords=地铁1号线&city=110000&type=2&zoom=13&platform=pc`

## 嵌入搜索结果

`https://www.amap.com/ssr/embed/search` — 关键词或周边 POI 分布。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| keyword | 加油站 | 搜索关键词 | 是 | |
| lng | 116.481028 | 搜索中心点经度 | 是 | 周边搜索时为圆心 |
| lat | 39.989643 | 搜索中心点纬度 | 是 | 与 lng 成对 |
| radius | 1000 | 搜索半径（米） | 否 | 传了按周边搜索展示范围圈与半径标签；不传按关键字搜索 |
| city | 110000 | 城市名/区号/城市编码 | 否 | 关键字搜索时限定城市 |
| geoobj | 116.30\|39.90\|116.56\|40.05 | 搜索视野范围 | 否 | 格式 经度1\|纬度1\|经度2\|纬度2 |
| name | 望京 | 中心点名称 | 否 | 周边搜索时展示在中心点信息卡 |
| zoom / maptype / platform / src | | | 否 | zoom 默认 13，加载后自动取景全部结果 |

官方示例：`/ssr/embed/search?keyword=美食&lng=116.481028&lat=39.989643&radius=1000&name=望京&zoom=13&platform=pc`

## 嵌入地图视野

`https://www.amap.com/ssr/embed/view` — 纯底图，无标注。**仅 PC 端**。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| lng | 116.481028 | 中心点经度 | 是 | |
| lat | 39.989643 | 中心点纬度 | 是 | |
| zoom / maptype / platform / src | | | 否 | zoom 默认 12 |

## 跳转：路线规划（导航）

`https://www.amap.com/ssr/dir` — 以该地点为终点打开路线规划页，起点可省略（按当前定位补齐）。适合「导航到这里」入口。**移动端和 PC 都适用，不带 platform/zoom。**

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| dlon | 116.402394 | 终点经度 | 是 | 与 dlat 成对 |
| dlat | 39.937182 | 终点纬度 | 是 | 与 dlon 成对 |
| dname | 南锣鼓巷 | 终点名称 | 否 | 建议传，展示在终点输入框 |
| did | B0FFFAH7I9 | 终点 POI ID | 否 | 提升终点定位精度；只允许字母数字 `_-` |
| dpoitype | 110000 | 终点类型码 | 否 | 按需显式指定，不要默认携带 |
| type | 0 | 出行方式 | 否 | **0 驾车、1 公交、2 步行、3 骑行、4 摩托车；未指定时也必须显式输出 type=0**——省略会让站点沿用它记忆的上次出行方式，行为不可控；非法值按驾车兜底（站点同时接受字符串 car/bus/walk/ride/motor） |
| policy | 1 | 算路策略 | 否 | 驾车：1 推荐、2 躲避拥堵、4 避免收费；公交：0 推荐、2 换乘少、3 步行少、5 无地铁 |
| src | | 来源标识 | 否 | 建议填 |

官方示例：`/ssr/dir?dlon=116.402394&dlat=39.937182&dname=南锣鼓巷&did=B0FFFAH7I9&type=0`

## 跳转：坐标信息页

`https://www.amap.com/ssr/regeo` — 只有经纬度、没有 POI ID 时用（地图选点、「查看这里」）。展示逆地理预览卡。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| lon | 116.283795 | 地点经度 | 是 | 与 lat 成对 |
| lat | 39.938227 | 地点纬度 | 是 | 与 lon 成对 |
| name | 北京市海淀区五路居路 | 地点名称 | 否 | 回填搜索框；预览卡以站点逆地理为准 |
| address | 彰化路18号 | 地点地址 | 否 | 可省略，逆地理补齐 |
| src | | 来源标识 | 否 | 建议填 |

官方示例：`/ssr/regeo?lon=116.283795&lat=39.938227&name=北京市海淀区五路居路&address=彰化路18号&source=contextMenu`

## 跳转：POI 详情页

`https://www.amap.com/ssr/place/{poiId}` — SSR 直出地点名称、地址、图片与结构化数据，最精确。

| 参数 | 示例 | 说明 | 必选 | 备注 |
| --- | --- | --- | --- | --- |
| poiId（路径段） | B0FFFAH7I9 | POI ID | 是 | 放路径段，**只放行 [A-Za-z0-9_-]**；名称、经纬度不得进路径 |
| id | B0FFFAH7I9 | POI ID | 否 | 建议传，与路径段同值 |
| lon / lat | 116.402394 / 39.937182 | 地点经纬度 | 否 | 成对出现，用于地图定位 |
| name | 南锣鼓巷 | 地点名称 | 否 | 标题以 POI 数据为准 |
| address | 交道口街道南大街 | 地点地址 | 否 | POI 详情补齐 |
| src | | 来源标识 | 否 | 建议填 |

官方示例：`/ssr/place/B0FFFAH7I9?id=B0FFFAH7I9&lon=116.402394&lat=39.937182&name=南锣鼓巷&address=交道口街道南大街`

**红线**：绝不自造 `/place/c{lng}_{lat}` 这类路径段——非 POI ID 段只会打开坐标模式空壳；「/place 无 id + 有坐标」站点会 302 到 `/regeo`，直接用 regeo。

## 跳转链接使用规则

```html
<a
  href="https://www.amap.com/ssr/dir?dlon=116.402394&dlat=39.937182&dname=%E5%8D%97%E9%94%A3%E9%BC%93%E5%B7%B7&did=B0FFFAH7I9&type=0"
  target="_blank"
  rel="noopener noreferrer"
>导航到南锣鼓巷</a>
```

- 新窗口打开必须带 `rel="noopener noreferrer"`（`build-embed.js --html` 直接出完整片段）。
- 后端/小程序/App 内拼接规则相同：按场景选路径，参数值逐项 URL 编码，空值丢弃；小程序/App 内把 `<a target>` 换成对应容器的打开外链 API。
- 来源归因、渠道标识走 query 追加（如 `src`、`source=card`），不写进路径。

## 已实测补强的坑（官方文档未明说）

- URL 参数里的中文必须百分号编码，未编码直接 HTTP 400（实测 2026-11-25）。
- dir 的 `from`/`to` 里名称可空但占位逗号要保留：`from=120.1,30.2,` 合法。
- 嵌入 URL 缺 `platform=pc` 时移动端宿主重定向到 m.amap.com。
- 模糊搜索对生僻/错别关键词会返回近似 POI——回显实际落点让用户核对。
