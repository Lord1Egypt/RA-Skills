# 能力与实测约束

> 核验日期 2026-12-10，环境 macOS / Chrome headless（UA 覆盖为常规桌面）/ Node v24。
> 下列端点是高德 PC 站点自用服务，**非开放平台文档化 API**，无 Key、无配额声明，稳定性不受官方承诺。字段或结构变化时以实际响应为准并回填本文件。

## 一、POI 搜索（纯 HTTP）

```
GET https://www.amap.com/service/poiInfo
  ?query_type=TQUERY&pagesize=N&pagenum=1&qii=true&cluster_state=5
  &need_utd=true&utd_sceneid=1000&div=PC1000&addr_poi_merge=true
  &is_classify=true&zoom=13&sec_scene=service_poiInfo&rf=0
  &city={adcode}&keywords={关键词}
Headers: User-Agent 常规桌面 Chrome ＋ Referer https://www.amap.com/
```

响应 `data.poi_list[]` 每条含：

| 字段 | 说明 |
| --- | --- |
| `id` | POI ID，如 `B023B13L9M` |
| `name` | 名称 |
| `longitude` / `latitude` | GCJ-02，字符串 |
| `address` | 地址 |
| `cityname` / `adcode` | 城市名与行政区划码 |
| `rating` | 评分 |
| `review_total` | 评论数——**用它排「热门」** |
| `typecode` / `distance` | 类型码 / 距参考点距离 |

**坑（实测）**：`city` 只认 adcode。传中文城市名（`city=杭州`）会被忽略并回落默认城市，实测返回北京结果（故宫、颐和园）。必须传 `330100` 这类 adcode。

## 二、城市名 → adcode（纯 HTTP）

同一个 poiInfo 端点，`keywords` 传城市名、**不传 city**，响应走另一分支：

```
data.locres.poi_list[0] = {
  name: "浙江省杭州市", level: "GL_CITY", adcode: "330100",
  longitude: "120.209903", latitude: "30.246566"
}
```

用这条解析城市，**不需要硬编码城市码表**。

## 三、步行算路（纯 HTTP）

```
GET https://www.amap.com/ssr/api/getWalkRoutePlan
  ?fromX={经度}&fromY={纬度}&toX={经度}&toY={纬度}
```

响应 `data[]` 为方案数组，`data[0]` 是推荐方案：

| 字段 | 单位 | 示例 |
| --- | --- | --- |
| `distance` | **米**（字符串） | `"2519"` |
| `cost.duration` | **秒**（字符串） | `"2015"` |
| `steps[]` | 逐段导航指令，**每段含 `polyline` 路径几何** | 11 段 |

`steps[i]` 字段：`instruction`、`orientation`、`road_name`、`step_distance`、`cost.duration`、`navi.action`、**`polyline`**。
`polyline` 形如 `"120.151359,30.25816;120.151337,30.258186"`，拼接全部 steps 即得完整步行路径几何——需要自绘路线时用它，不必估算。

实测校验：2519 米 / 2015 秒 → 2.5 公里 / 34 分钟，与主站算路页渲染的「34分钟 2.5公里」一致。

**坑**：直接 HTTP 调用返回的是 `cost.duration`；从浏览器页面捕获的响应里曾见 `duration.duration`。解析时优先 `cost.duration`，缺失再回落 `duration.duration`。

主站算路页的正确 URL 形态（用于生成「查看这段路线」链接）：

```
https://www.amap.com/dir?from[name]=…&from[lnglat]=经度,纬度
  &to[name]=…&to[lnglat]=经度,纬度&type=walk&policy=1
```

用 `from=经度,纬度,名称` 这种嵌入形态的写法访问主站 `/dir` 会落到旧版首页，参数不被识别。

## 四、多点标注嵌入 marker

```
https://www.amap.com/ssr/embed/marker?markers={点1|点2|…}&name={标题}&platform=pc
```

官方文档 2026-07-30 更新已载明此形态。**部分旧技能文档仍误称「官方无自定义点集形态」，那是错的。**

| 约束 | 实测结果 |
| --- | --- |
| 分隔符 | **英文半角 `|`**（编码为 `%7C` 可用）。用 `;` 是错的，且 HTTP 探测仍返回 200，查不出来 |
| 点数上限 | **10**。传 12 个时右侧列表显示「共 10 个」，按顺序截断，不报错 |
| 两种写法 | POI ID 列表；或每点 `经度,纬度,名称` 三段 |
| 地址 | 坐标写法下服务端逆地理自动补齐 |
| 右侧列表 | 默认展示（仅多点生效），标题取 `name` ＋ 总数；每项含名称、区划、地址 |
| `simple=1` | 关闭列表，只留选中点浮层卡 |
| `position=经度,纬度` | 单点简写，可配 `name`；与 `markers` 同存时以 markers 为准 |
| 紧凑尺寸 | 宽 ≤480 或高 ≤340 自动隐藏列表 |
| **不执行搜索** | 精确 curated 点集，无搜索噪声 |

## 五、其他形态要点

- **place**：传 `id` 时**必须同传 `lng/lat`**，否则第三方 iframe 里显示「坐标无效，无法显示地图」。
- **dir**：嵌入页信息卡只有起终点名与「更多选项」，**不暴露距离时长**。「更多选项」是 `<a target="_blank">`，指向主站算路页，那里才有完整方案。
  **`via` 途经点不限于驾车——端点实测 walk / ride / bus / car 全部接受**，步行模式下渲染完整连续步行路径，徽标 `起 / 经1…经N / 终` 表达顺序与方向。实测 2 / 4 / 8 / 10 个途经点（即 4 / 6 / 10 / 12 个点）全部正常渲染、无报错。
  `embed-map` 底座脚本对非驾车模式会打印「via 途经点仅驾车可用，已忽略」并丢弃 via，**那是脚本的自我拦截，不是端点能力边界**。据此得出「步行画不出多点路线」是错的。
  `起`/`终` 徽标由地图 canvas 绘制，**不进 `innerText`**；`经N` 徽标是 DOM 元素，可文本断言。验收 `起`/`终` 只能截图目视。
- **search**：执行真实搜索，结果含噪声。实测以西湖 3 公里搜「星巴克」，命中 3 家中 1 家「暂停营业」，响应还混入 COSTA、上岛咖啡、咖啡陪你、ZOO COFFEE 等竞品。**不能当权威清单**，要精确点集用 marker。
- **busline**：可渲染完整线路与全部站点，但 `busId` 不在搜索结果页暴露，需人工取号。
- **view**：仅 PC。
- 嵌入一律带 `platform=pc`，否则移动端宿主被 307 跳到 `m.amap.com`。
- 单图**不要加 `loading="lazy"`**，部分环境下瓦片不加载。
- 中文参数必须百分号编码，未编码直接 HTTP 400。

## 六、渲染验收

HTTP 200 不足以证明渲染成功。必须真实浏览器 ＋ 常规桌面 UA ＋ 截图核对：

- iframe 内有 canvas、文本含目标地名、无「坐标无效」、未跳回主站首页
- **底图彩色像素占比 > 3%** 视为已渲染（正常 20%–85%）；marker 覆盖层正常不代表底图正常
- 先把目标滚进视口再按其客户端矩形裁剪；用视口坐标配 `captureBeyondViewport` 会截到宿主正文，属假通过
- 同页多图会耗尽 WebGL 上下文导致底图空白，同屏带 `src` 的控制在 2 个。本技能单图，不受此约束

## 七、宿主承载

能嵌 iframe：自建 H5/官网、WordPress 自托管、GitHub Pages、Hexo、VitePress、Notion、Wolai、博客园；Hugo 需开 `unsafe`。

不能嵌（平台过滤 iframe/原生 HTML）：微信公众号、小红书、抖音/视频号、知乎、掘金、GitHub README、Substack/邮件。这些平台改用跳转链接或静态图＋链接。
## 八、多日模式新增端点（2026-12-14 实测）

均为站点自用服务、纯 HTTP、免 Key，同 poiInfo 的稳定性警示适用。

### 公交算路

```
GET https://www.amap.com/ssr/api/getBusRoutePlan
  ?x1={起点经度}&y1={起点纬度}&x2={终点经度}&y2={终点纬度}
  &poiid1=&poiid2=&type=0&dateTime=now
```

**参数名与步行不同**（x1/y1/x2/y2，非 fromX/fromY）。`data.buslist[0]` 为推荐方案：

| 字段 | 单位 | 示例 |
| --- | --- | --- |
| `allLength` | 米（注意大写 L，`alllength` 是 undefined） | `"7282"` |
| `expensetime` | 秒 | `"3675"` → 61 分钟 |
| `expense` | 元 | `"2.0"` |
| `allfootlength` | 米，步行接驳合计 | `"1682"` |

### 驾车算路

```
GET https://www.amap.com/ssr/api/getCarRoutePlan
  ?fromX=&fromY=&toX=&toY=&originid=&start_poitype=&destinationid=&end_poitype=
  &policy2=10&dataTime=now
```

`data.route.paths[0]`：`distance` 米、`duration` 秒（**顶层，无 cost 包裹**，与步行/骑行不同）。实测 6263 米 / 1550 秒 = 26 分钟。`getDriveRoutePlan` 是 404，正确名为 `getCarRoutePlan`。

### 骑行算路

```
GET https://www.amap.com/ssr/api/getRideRoutePlan?fromX=&fromY=&toX=&toY=
```

`data[0]`：`distance` 米、`duration` 秒（**顶层字符串**，非 cost 包裹）。实测 6256 米 / 2841 秒 = 47 分钟。

### 类目与去重（热门选点）

- POI `typecode` 前两位是大类。**现行判据**：排除 `07` 生活服务（景区服务中心/售票处）、`15` 交通设施、`19` 道路地名、`99` 出入口，其余大类按主题保留；再做**同类锚定**（锚 = 热度首位大类 ∪ 前 5 条按次数的多数大类）。
  不能「只保留 11 类」——那会让咖啡(05)/书店(06)/博物馆(14)主题 0 候选。实测「西湖 景点」混入地面停车场(150904)与游步道出入口(991400)；「宽窄巷子 景点」混入川菜馆(050000)与景区服务中心(070201)，锚定后锚为 {06,11}，两者均被排除而最热的步行街(06)保留。
- 同一实体多条目：「西湖风景区-苏堤」(reviews 1366) 与「杭州西湖风景名胜区-苏堤春晓」(reviews 656) 实测相距 **414 米**。去重判据（现行）：名称**包含关系** ＋ bbox 包含/相交，无 bbox 才回落中心距 <500 米，留热度高者。**不用共享前缀**——会误伤人民公园/人民广场，详见第九节。

## 九、本轮新增实测结论（2026-12-16）

### shape_region 与 domain_list

- `poi_list[i].shape_region` 是 bbox 字符串 `"lng1,lat1,lng2,lat2"`（lat1 > lat2）。实测「苏堤」B0FFGQ6OHF = `120.135720,30.251746,120.144343,30.228822`，**完整包含**「苏堤春晓」B023B02070 = `120.137898,30.244098,120.139656,30.239223`。这是同实体判据的主证据。
- `domain_list` 中 **`aoi` 与 `parent_info` 确实存在**，但**部分条目为空**。实测 30 条里各约 11 条非空；`aoi` 是多边形串（`lng,lat_lng,lat_…`），`parent_info` 值形如「查看出入口、停车场」——**更像 UI 文案而非父级 ID**，不宜当父子关系用。可用的面数据是 `aoi` 与 `shape_region`。
- `normalizePoi` 目前只提取 `pic_info` 与 `shape_region`；要用 `aoi` 需扩展该函数。

### 类目码前缀（大类）

`05` 餐饮、`06` 购物、`11` 风景名胜、`12` 商务住宅、`14` 科教文化、`15` 交通设施、`19` 道路地名、`99` 出入口。
选点应**排除 15/19/99**，而非只保留 11——否则咖啡（05）、书店（06）、博物馆（14）主题会 0 候选。实测「杭州 咖啡」20 条中 11xxxx=0、「杭州 博物馆」20 条中 11xxxx=1／14xxxx=15。

### 公交方案集合会漂移，固定时刻只在同一时段内可复现

- `dateTime=now` 与显式时刻返回**不同方案集合与排序**；盲取 `buslist[0]` 会让同一输入两次生成给出不同数值。
- **方案数本身也漂移**：同一 O-D 不同日期实测过 3 / 2 / 1 个方案。
- **同一显式时刻跨时段仍会变**：`2026-12-16 09:00:00` 昨夜最快 9249m/76min/6元，次晨同参数 4932m/44min/2元。
- 结论：固定 `dateTime` + 确定性选方案（最短历时）保证**同一时段内**可复现，**不保证跨时段一致**。文档与页面不得写「完全可复现」。
- 对照：步行与驾车在多次连测中稳定（walk 4701m/63min ×3、car 5146m/14min ×3）。

### 同实体判据：只用名称包含，不用共享前缀

「共享 ≥2 字前缀 + 近距」会误伤相邻而异的地点（人民公园/人民广场、静安寺/静安公园），也会把同前缀的一批不同点全合成一个。真正需要合并的「苏堤春晓 ⊃ 苏堤」本就满足**包含关系**，前缀规则并无必要。

### 官方标签必须逐点抓取，不能从父级景区推断

实测教训：曾把「杭州西湖风景名胜区」整片景区的标签（佛教文化圣地／沉浸式赏景／静谧园林）误挂到**灵隐寺**——灵隐寺详情页官方标签实际只有「寺庙」。
抓取方法：无头 Chrome ＋ 常规桌面 UA 打开 `/ssr/place/{id}?id=&lon=&lat=`，**轮询等 hydration**（`document.body.innerText` 长度 >120 才算就绪，13 秒定长等待会拿到只有标题的空页），标签在头部「{名称} {评分} {评价词} {N}评价 {分类} {标签…} 营业中」之间。
已核实为官方标签的例子：断桥「单孔石拱桥」、雷峰塔「夜景」「感受历史」。飞来峰的「石窟造像／全国重点文物保护单位／摩崖题刻」**不是**官方标签（官方为 景区／地质奇观／千年古刹／登山／非遗传承／云端俯瞰／亲近自然／香火鼎盛／杭州特色）。
