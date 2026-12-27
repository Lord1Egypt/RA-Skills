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

**当前脚本默认口径（2026-12-24 更新）**：`resolveCity` 现在**首选 `/ssr/api/getDistrict?keywords=<城市名或6位adcode>&subdistrict=0`**（直接返回 `data.districts[].adcode/name/center`，支持直接传 6 位 adcode），失败或熔断时再回落上面的 `poiInfo.locres`；两条路径熔断互相独立。POI 搜索默认仍先 `/service/poiInfo`，被风控自动切 T1a `/service/poiTips`（见文末「通道分级与风控降级架构」）。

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
  **`via` 途经点：walk / ride / car 纳入路径规划，bus 不纳入**，步行模式下渲染完整连续步行路径，徽标 `起 / 经1…经N / 终` 表达顺序与方向。实测 2 / 4 / 8 / 10 个途经点（即 4 / 6 / 10 / 12 个点）全部正常渲染、无报错。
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

### 公交/地铁算路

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

### 公交/地铁方案集合会漂移，固定时刻只在同一时段内可复现

- `dateTime=now` 与显式时刻返回**不同方案集合与排序**；盲取 `buslist[0]` 会让同一输入两次生成给出不同数值。
- **方案数本身也漂移**：同一 O-D 不同日期实测过 3 / 2 / 1 个方案。
- **同一显式时刻跨时段仍会变**：`2026-12-16 09:00:00` 昨夜最快 9249m/76min/6元，次晨同参数 4932m/44min/2元。
- 结论：固定 `dateTime` + 确定性选方案（最短历时）保证**同一时段内**可复现，**不保证跨时段一致**。文档与页面不得写「完全可复现」。
- 对照：步行与驾车在多次连测中稳定（walk 4701m/63min ×3、car 5146m/14min ×3）。

### 同实体判据：只用名称包含，不用共享前缀

「共享 ≥2 字前缀 + 近距」会误伤相邻而异的地点（人民公园/人民广场、静安寺/静安公园），也会把同前缀的一批不同点全合成一个。真正需要合并的「苏堤春晓 ⊃ 苏堤」本就满足**包含关系**，前缀规则并无必要。

### 官方标签必须逐点抓取，不能从父级景区推断

实测教训：曾把「杭州西湖风景名胜区」整片景区的标签（佛教文化圣地／沉浸式赏景／静谧园林）误挂到**灵隐寺**——灵隐寺详情页只有分类「寺庙」，标签位为空。

**已封装成脚本，不要自己写爬虫**：（可选精修脚本，发布包不含）。一次浏览器会话抓多点，实测 8 点约 38 秒（主图 ≥1200px 跳过图集、只读 JPEG 头、候选并发读 CDN 头；详情页仍串行）。加 `--emit-stub <path>` 零网络顺带出骨架。

抓取判据（脚本内置，2026-12-17 实测确认）：无头 Chrome ＋ 常规桌面 UA 打开 `/ssr/place/{id}?id=&lon=&lat=`，**轮询等 hydration**（`document.body.innerText` 长度 >120 且含 `N评价` 才算就绪，定长等待会拿到只有标题的空页）。头部逐行结构固定：

```
名称 / 评分 / 评价词 / N评价 / 分类 / 标签… / 营业中|休息中|营业时间
```

`N评价` 后一行是**分类**（寺庙／景区／4A景区／特色商业街），其后连续短行是**标签**，遇到 `营业中|休息中|营业时间` 即结束。
已核实：飞来峰官方标签为 地质奇观／千年古刹／登山／非遗传承／云端俯瞰／亲近自然／香火鼎盛／杭州特色（「石窟造像／全国重点文物保护单位／摩崖题刻」**不是**官方标签）；断桥有「单孔石拱桥」「找寻白蛇传的传说」；雷峰塔有「夜景」「感受历史」。

**`poiInfo` 的 `domain_list.tag` 实测为空**，官方标签拿不到纯 HTTP 版本，浏览器抓取不可省。

### 图片分辨率：请求尺寸与源图上限（2026-12-17 实测）

`store.is.autonavi.com/showpic/<hash>` 按 `operate=merge&w=&h=&position=5` 裁剪，**上限是源图原生分辨率**，无参数时只给 500×375 缩略图。

| 请求 | 飞来峰返回 | 说明 |
| --- | --- | --- |
| 无参数 | 500×375 | 默认缩略图，最小 |
| `w=728&h=400` | 728×400 | 旧默认，白扔大图源 |
| `w=1600&h=900` | **1600×900** | 现默认 |
| `w=2400&h=1350` | 2016×1134 | 触到源图上限 |

**各点源图上限差异极大**：飞来峰 2016×1134、雷峰塔 1280×720、南宋御街 960×540、灵隐寺/曲院风荷/断桥 800×450、河坊街 665×374、花港观鱼 622×350。所以只提高请求尺寸不够。

**图集里有更大的文件，但主体常常不对**：详情页点「照片N」入口后 DOM 里可得约 18 个候选 hash，分辨率普遍 1536×864–2048×1152。**2026-12-17 逐点目视对照 8 组后否掉了「按分辨率择优」**：断桥候选是西湖日落亭子、雷峰塔候选是从塔上俯瞰湖面（无塔）、河坊街候选是星巴克门店、曲院风荷候选是枫叶特写——都不是该地点本体。主图虽软但主体正确。

所以 可选精修脚本 **默认保主图**，只把候选列进 `photoCandidates` 并在主图 <1200 宽时给 `photoSuggestion` + 提示；`--prefer-gallery` 才强制换图，且换后必须目视确认。

页面 `.shot img` 是 `width:100%`、容器 `max-width:900px`、`aspect-ratio:16/9`，retina 需约 1800 物理像素——这是请求 1600×900 的依据。**URL 必须 https**，http 图在 HTTPS 宿主里会被混合内容拦掉。

**不外取网图**：通用图库的「中式寺庙」冒充灵隐寺，比略软的真实照片更糟，且有版权风险。若确需外部图，只接受可核验授权来源并署名、且人工确认是同一地点。

## 摩托车的现实约束（2026-12-17 核验）

算路接口对摩托照给方案，但**城市核心区与跨江跨海通道普遍禁摩**：南澳大桥明确禁行人、非机动车、摩托车上桥（[维基](https://zh.wikipedia.org/zh-cn/%E5%8D%97%E6%BE%B3%E5%A4%A7%E6%A1%A5)、[2026-11 执法报道](https://www.sohu.com/a/1101140952_121106875)）。把摩托列成第一备选会误导读者。

处理方式（通用判据，不写地名表）：**公交/地铁有方案就不列摩托**；只有公交/地铁拿不到方案且直线距超出骑行带时，才把摩托作为兜底列出（`fallbackOnly: true`）。用户用 `--mode-ladder` 显式点名摩托则尊重。

## 图片 URL 拼接必须判断已有查询串

部分 `pic_info` 原值自带 `?type=pic`（实测潮汕韩文公祠、长山尾灯塔、三囱崖灯塔三例）。无脑追加 `?operate=merge` 会得到 `?type=pic?operate=merge`，裁剪失效甚至裂图。统一走 `withQuery(url, query)`：已有 `?` 用 `&`，否则用 `?`。

## `pic_info` 主图有两种 URL 形态（2026-12-21 成都实测）

不是所有主图都在 `store.is.autonavi.com/showpic/<hash>`。成都人民公园（`B001C7X8QA`）的主图是**评论素材**形态：

```
https://aos-comment.amap.com/B001C7X8QA/comment/content_media_external_file_100003153_1767367568289_40288788.jpg?operate=merge&w=1600&h=900&position=5
```

这种 URL **没有 hash**。旧实现只按 `/showpic/` 切 hash，取不到 hash 就把主图整个丢掉，结果精修产物与内容层骨架里**完全没有 `photo` 字段**，Agent 拿不到尺寸与候选，无法判断清晰度也无法换图。注意 HTML 产物里图还在（渲染直接读 `data.json` 的原始 URL），所以只看页面发现不了。

判据：有 hash 的重写成 1600×900 请求；无 hash 但本身是 http(s) URL 就原样用。默认流由 `amap.mjs` 的 `normalizePoi` 直接改写主图，不依赖精修脚本。

**顺带一个措辞不准、但实质不冤的提示**：`lowRes` 只看宽 `< 1200`。人民公园主图是**竖版 1080×1430**（约 1.5MP，像素并不少）。但两脚本的 `.shot img` 都是 `aspect-ratio:16/9; object-fit:cover`——竖图塞进横框，按 `图宽高比 / 框宽高比 = 0.755 / 1.778` 算，**纵向只保留 42.5%、被裁 57.5%**，很容易切掉屋顶或标志牌。所以「这张图该提示 Agent 对照横版候选」是对的，**不准的只是文案叫「分辨率偏低」**。

将来要改时拆成两句，而不是换阈值：`w < 1200 && h > w` 标「竖版图在 16:9 框裁切较多，可对照横版候选」；真低清才标「分辨率偏低」。注意「短边 < 1200」对 1080×1430 照样触发，「面积 < 1.0MP」反而会放过被切头的竖图——两者都不解决问题。**本轮按裁决不动。**

**主图 URL 不需要再补 https 归一**：`amap.mjs` 的 `normalizePoi` 已在源头做 `pic.replace(/^http:/, "https:")`，并统一重写成 1600×900 请求。

## 全局总览图用 marker 形态（带右侧地点列表）

**不传 `simple`**：多点默认展示右侧地点列表（名称＋区县标签＋地址）；`simple=1` 会关掉列表只留浮层卡。`name` 在多点形态下是**列表顶部标题**（带「共 N 个」计数），不改点位名称。`list=left|right|top|bottom` 控制面板方位，默认 right。

**列表按 iframe 尺寸分三档**（官方文档）：
- 侧栏档：宽≥600 **且** 高>340 → 右侧竖面板，宽为容器 1/3（200–360px）
- 底部横排档：宽<600 **或** 高≤340 → 地图下方 44px 横向条，只显名称与区县
- 极简档：宽≤360 **或** 高≤260 → 隐藏列表

所以总览图高度按点数自适应 `max(380, min(560, 96 + n*60))`：下限 380 保证落在侧栏档，8 点时 560px 一屏看全不滚动。窄容器（手机）由嵌入页自动降级，属平台行为。

点位名用**短 label**（用户写的名字）而非 POI 全名，列表更易读；地址由服务端按坐标逆地理补齐。

## 全局总览图的多图池约束

`/ssr/embed/marker` 免 Key、可一次标多点，服务端硬截断 10 点。多日行程超 10 点时取等距代表点并在图注里如实说明「共 N 个点，示意 10 个代表点」。**总览图与各日地图共用同一套多图池**（同屏最多 2 张带 `src`），否则 WebGL 上下文耗尽会整片白底。citywalk 加了总览图后从 1 图变 2 图，也必须接池。

## 无头浏览器必须整组回收（2026-12-18 实测事故）

**现象**：用户侧反复弹「Google Chrome 意外退出」。崩溃报告栈为
`abort() → HIServices _RegisterApplication → TransformProcessType`，
即 **macOS GUI 应用注册失败**，不是网页崩溃。

**根因**：开发者脚本（发布包不含）原来只 `child.kill()`（给主进程发 SIGTERM），
**没有进程组回收、没有退出信号兜底、不清临时 profile**。脚本被超时打断或抛异常时，
Chrome 整棵子树被 launchd 收养。实测遗留两个 `pv-*` 实例存活 **19 小时 49 分 / 19 小时 55 分**（ppid=1），
累积到 148 个 Chrome 进程；每个 browser 主进程都要向 WindowServer 注册，注册失败即 abort。

**修法**：统一走浏览器生命周期模块——
- `detached: true` 让 Chrome 自成进程组，退出时 `process.kill(-pid, "SIGKILL")` 整组回收
- `exit` / `SIGINT` / `SIGTERM` / `SIGHUP` 全部挂兜底
- 关闭时删除临时 profile 目录
- 启动前回收本技能遗留的陈旧无头实例；**只匹配系统临时目录下带本技能专属前缀与 owner 标记、且确为孤儿（ppid=1）的实例，绝不碰用户正常浏览的 Chrome**

**实证**：正常跑完孤儿 0；`kill -TERM` 中断 node 后孤儿仍 0；另清理了 119 个历史遗留临时 profile 目录。

**注意口径**：当时机器上 6.3GB Chrome 内存主要来自用户一个开了 27 天的浏览实例，**不是泄漏造成的**；泄漏贡献约 35 个进程。不要把两者混为一谈。

## 从 SKILL 正文下沉的工程机制与实测案例

- **总览图带右侧地点列表**：marker 形态**不传 `simple`**（传 1 会关掉列表），`name` 作列表标题并带「共 N 个」。列表侧栏档要求宽≥600 且高>340，故高度按点数自适应 `max(380, min(560, 96+n*60))`，让点位一屏看全。
- **公交主图不用 `type=bus`**：实测 `embed/dir?type=bus` **只把 via 画成静态徽标，不纳入公交路径规划**（途经点偏离直线 2km 时公交线直达终点、完全不碰它，步行线才真绕过去），且嵌入公交图用**实时墙钟时刻**不认 `--depart`。故当日主导方式为公交/地铁且含途经点时，主图改用步行连线并标「示意连线」，真实方式与耗时以逐段表为准。**图注必须放在定高裁切框（`.map` 有 `height` 与 `overflow:hidden`）之外**，否则整段说明被裁掉、读者看不到。
- **归因**：iframe 与跳转链接统一带 `src=skill_travel-map-planner_<宿主>`。宿主自动探测：父进程链里的 `.app` 包名 → 非纯终端的 `TERM_PROGRAM`；探测不到时退化为 `skill_travel-map-planner`。可用 `--host` 指定、`--src` 整体改写。
- **via 途经点：walk/ride/car 纳入路径规划，bus 不纳入**（实测偏离直线 2km 的途经点，公交线直达终点完全不碰它，徽标却照画；10 个途经点参数本身被接受）。所以公交主导日主图改步行示意连线。地图信息卡只含起终点名，中间点以 `经N` 徽标表达；`起`/`终` 由 canvas 绘制不进 innerText，只能截图目视。

## 通道分级与风控降级架构（T0 → T1a → 外部文件/显式估算，全程零浏览器免 Key）

站点自用端点对云端机房 IP 可能按接口路径返回 HTML 风控验证页。当前版本**不使用任何外部 API Key、不起无头浏览器、不新增外发域名**，只使用 `www.amap.com` 上的纯 HTTP 接口与本地计算：

### 接口分工与结构过滤

| 环节 | T0（优先） | T1a（纯 HTTP 自动降级，仍免 Key） | 结构约束与字段映射 |
| --- | --- | --- | --- |
| 城市解析 | `/ssr/api/getDistrict`（默认首选，支持中文与 6 位 adcode） | 回落 `/service/poiInfo` `locres`（独立路径熔断） | `getDistrict` 取 `data.districts` 中 province/city/district 级的 `adcode`/`name`/`center`；`poiTips` 对城市泛词返回 `x/y` 为空的提示项，因此不拿 `poiTips` 解析城市中心 |
| POI 检索 | `/service/poiInfo` `TQUERY`（含主图 `pic_info`、评论热度 `review_total`、门点 `entrances`） | `/service/poiTips?words=<关键词>&city=<adcode>` | `tip_list[].tip` 映射：`lng=x`、`lat=y`（GCJ-02）、`id=poiid`、`typecode=category`、`address`、`cityname=district`；`photo` 留空、`reviews` 置 0 |
| POI 结构过滤 | 原 `isStop` + `nameCoverage` 规则不变 | `x`/`y` 必须为有限非零数值 **且** `poiid` 匹配 `/^B0/` | 裸泛词（如单词「咖啡」）返回 `x/y` 为空的类目词、城市泛词（如「绍兴」）返回无坐标行政区词，都会被该结构判据滤掉，绝不拿泛提示凑坐标；`--theme` 检索词用 `${area||city} ${theme}`（实测 `杭州 咖啡`/`西湖 咖啡` 返回具名门店坐标） |
| 热度门限 | `buildPool` 原 `heatFloor`/`heatRatio` | **来源为 `poiTips` 或外部坐标文件时显式跳过 `heatGate`**（`floor=0, ratio=0`） | 因为 `poiTips` 与外部坐标都不含 `review_total`（`reviews=0`），不跳过会被默认下限 20 全筛空；`selectionNote` 如实写「未获取评论热度，未按热度排序」 |
| 算路取值（单段） | T0 `/ssr/api/get*RoutePlan` | T2 外部实查 `routes` / `--route-data` → T3 几何估算（**仅显式 `--allow-estimate`**） | `leg()` 单方式粒度按此顺序解析，跨天转移（直调 `leg`）与多方式对照（`legOptions`）同序；`alternatives` 与 `adoptedLeg` 透传 `estimated`/`source` |

### 按接口路径熔断（不是按域名一刀切）

- `getJson` 收到非 JSON 响应时，只把该接口的「`host + pathname`」加入进程内熔断集合。因此 `poiInfo` 返回风控 HTML 时，`getDistrict` 与 `poiTips` 照常发请求；算路某方式熔断也不影响其它方式路径。
- **为什么端点部分或全部中断仍能出路线地图与就近排序**：`embedUrl("dir", {from,to,via,type})` 与跳转链接都是纯字符串拼装，分组与就近贪心基于 `dEdge`（门点球面直线距离）本地计算；只要有坐标（T1a 坐标、`--places-file` 或外部注入），**交互路线 iframe、三件套、脚本位置叙述、静态自检均不依赖 `poiInfo` 或算路接口存活**。读者浏览器打开 HTML 时由浏览器加载高德 iframe。
- **诚实分级**：`dataQuality` 记为 `real`（无估算段）/ `mixed`（部分估算）/ `estimated`（全估算）；外部 T2 路线带 `source` 链接并在 HTML 段旁显示「路线来源」；未开启估算又拿不到数值的段标 `failed` 并在边界写明「未启用估算」。
