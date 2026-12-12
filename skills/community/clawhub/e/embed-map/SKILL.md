---
name: embed-map
version: 1.3.0
display_name: 嵌入地图
display_name_en: embed Map
description: 嵌入地图：把交互式地嵌入进你的网页。博客、公众号、小红书、马蜂窝游记、Markdown 和静态站点，不写代码，复制一段 iframe 就能用。支持单个地点、地点详情、路线、公交/地铁线路、搜索结果。旅行打卡地图、行程路线图、露营地地图、门店总览地图，一键生成可嵌入的代码。其他技能或 Agent 可直接引用本技能获得地图嵌入能力，无需重复实现。不用于原生 SDK 开发、数据图表与纯坐标计算。
description_zh: 把交互式地图嵌入网页、博客、公众号、小红书、马蜂窝游记、Markdown 与静态站点。不写代码，复制一段 iframe 即可用；支持地点详情、单个地点、路线、公交/地铁线路、搜索结果、地图视野六种形态，以及导航/路线规划跳转链接。
description_en: Embed interactive maps into any web page, blog, WeChat article, Xiaohongshu post, Markdown doc or static site.  no coding — copy one iframe snippet. Supports six embed forms (place detail, single location, directions, transit line, search results, map view) plus navigation deep links.
allowed-tools:
  - Read
  - Bash(node scripts/get-poi.js *)
  - Bash(node scripts/build-embed.js *)
  - Bash(node scripts/build-pool.js *)
  - Bash(node scripts/check-embed.js *)
---

# embed Map（嵌入地图）

把地点钉到用户页面上的嵌入地图技能，走高德实现。核心是六种嵌入形态 + 三种跳转链接的能力模型：先定形态，再生成片段。

## 六种嵌入形态（能力模型）

| 形态 | 用户想要 |
| --- | --- |
| 地点详情页 | 一个地点的详情：名称、地址、信息卡 |
| 单个地点 | 地图上标一个点 |
| 路线 | A 到 B 怎么走，含出行方式 |
| 公交/地铁线路 | 一条线路的走向与站点 |
| 搜索结果 | 一组地点：关键词结果、周边、景点/门店清单 |
| 地图视野 | 只要一块底图，不标注 |

形态怎么选：一个地点要详情 → 详情页或单个地点；怎么走 → 路线；一条线 → 公交/地铁线路；一组点 → 搜索结果；只要底图 → 地图视野。

注意：各家官方嵌入普遍没有"自定义点集"形态。20 家门店这类自有清单用搜索结果近似（品牌名搜索或周边搜索），不满足就明说边界、给 JSAPI 升级建议。点之间有先后顺序时（行程打卡），路线形态 + via 途经点也能在一张图上带多个具名点。

## 实现说明

脚本运行环境：Node.js 18+，仅用标准库、无第三方依赖；`get-poi.js` 需本机有 Chrome/Chromium（自动探测，`AMAP_BROWSER` 可指定，无浏览器时用 `--key` 走 REST 兜底）。

| 形态 | 端点 | 必选参数 |
| --- | --- | --- |
| 地点详情页 | `/ssr/embed/place` | `id`（POI ID） |
| 单个地点 | `/ssr/embed/place` | `lng` + `lat` 成对 |
| 路线 | `/ssr/embed/dir` | `from`、`to`（`lon,lat[,name]`，名称可空但保留占位逗号） |
| 公交/地铁线路 | `/ssr/embed/busline` | `busId`、`name` |
| 搜索结果 | `/ssr/embed/search` | `keyword`、`lng`、`lat` |
| 地图视野 | `/ssr/embed/view` | `lng`、`lat`（仅 PC 端） |

嵌入与跳转的规则：

- 拼 URL 一律走脚本，不手拼：嵌入用 `node scripts/build-embed.js <place|dir|busline|search|view> ...`，跳转用 `node scripts/build-embed.js <nav|regeo|detail> ...`。中文编码、platform=pc、经纬度顺序、必选参数、zoom 默认值、type 显式化全由脚本兜底；加 `--check` 当场实测，嵌入形态 `--iframe`、跳转形态 `--html` 直接出完整片段。
- iframe **始终传 `platform=pc`**，否则移动端宿主里被重定向到 m.amap.com。
- iframe **始终传 `source`**（由调用方传 `--tool` 或脚本通用探测拼接，不要手写死值）：
  - **推荐做法**：调用 `build-embed.js` 时由当前 Agent 显式传 `--tool <你的宿主名>`（如 `--tool antigravity`、`--tool qoder`、`--tool claude-code`），因为 Agent 自己最清楚当前宿主身份，无需脚本去猜。
  - **通用兜底**：未传 `--tool` 时，`detectTool()` 不再穷举工具名单或读取易串台的全局环境变量，而是沿父进程链提取 `.app` 包名（如 `Antigravity.app` → `antigravity`），其次回退到非纯终端的 `TERM_PROGRAM`，都未命中则落回 `skill`。
  - 拼接结果：`skill_<工具名>`（如 `skill_antigravity`、`skill_qoder`），未探测到则为 `skill`。
  - **每次生成时脚本都会打印识别来源**（形如「source 识别为 skill_antigravity（父进程 Antigravity.app）」），交付前应确认这一行与实际调用环境一致。
  - 覆盖方式：`--source x` 整体改写、`--tool x` 只改工具名。
  - ⚠️ 不要把某次探测到的值抄进文档当常量——它随调用环境变化。文档和模板里只写形态，不写死具体值。
- `source` 与 `src` 语义不同，别混用：`source` = 本技能的归因标记（脚本托管），`src` = 使用方自己的来源标识（`--src blog` 之类，用户填）。
- `place` id 模式**必须同时传 `lng/lat`**（get-poi 两个都给，官方示例即 id + 坐标同传）：第三方 iframe（博客、本地双击打开的文件）里纯 id 会显示「坐标无效，无法显示地图」——前端 POI 详情请求在跨域 iframe 拿不到会话数据。
- iframe **不要加 `loading="lazy"`**（单地图场景）：实测部分环境下瓦片不加载；确有性能需求自行权衡。多地图页面例外，见「同屏多地图」节。
- POI `id`：从 www.amap.com 地点详情页 URL（/place/B0XXXX）取；有 Key 也可 `get-poi.js --key` 自动取；`busId` 从线路详情页 URL 取。
- 可选参数：`zoom`（place 16 / dir 12 / busline 13 / search 13 / view 12）、`maptype=roadmap|satellite`、`src`（使用方自己的来源标识，建议填）、`source`（本技能归因标记，脚本自动填，不要手填）。
- 路线附加：`type=car|bus|walk|ride|motor`（默认 car），`policy`（驾车 1 推荐/2 躲避拥堵/3 不走高速/4 避免收费），`via` 途经点分号分隔（仅 car），`ride_type=bike|elebike`（仅骑行）。
- URL 里的中文参数（name、address、地名）必须百分号编码后再拼进 src，实测（2026-11-25）未编码的中文会直接 HTTP 400。
- 取坐标，优先脚本、computer-use 兜底：默认一律跑 `node scripts/get-poi.js "关键词" [--city 城市]` 或批量 `node scripts/get-poi.js --batch "地点1" "地点2" ... [--city 城市] [--json]`。脚本通过无头浏览器操作官方坐标拾取器（`/ssr/coordinate-picker`）自动输入、选中建议并读回 GCJ-02 坐标（同时被动捕获真实 POI `id` 与地址），一次启动可连续拾取多个地点（后续每个点约 0.5 秒），大幅减少耗时与 token。**仅在以下情况允许降级用 computer-use / 浏览器工具打开 `/ssr/coordinate-picker` 拾取**：① 环境无可用 Chrome/Chromium（且未配 `--key`）；② 需按地图相对位置视觉选点（无明确地名）；③ 页面改版或强交互拦截导致脚本报错。绝不凭空编造或推算坐标；有「Web 服务」Key 的用户可 `--key` 走官方 REST。
- 各形态完整参数表、枚举值与官方示例已内化在 `references/amap-uri-api.md`，拿不准参数时查它，不用去线上现查；与官方在线文档有出入时以官方为准并回填该文件。
- **同页要放多个地图时，务必走 `build-pool.js`**（视口内最多 2 个 iframe 存活），否则底图会因 WebGL 上下文耗尽而整片空白——见「同屏多地图」节。

iframe 模板（属性照抄，width/height 按宿主改，移动端宽 100%；`source` 的值由脚本运行时探测填入，此处用占位表示）：

```html
<iframe
  src="https://www.amap.com/ssr/embed/place?id=B0K3C7EM0G&lng=116.489729&lat=40.002539&zoom=16&platform=pc&source=skill_<探测到的工具>"
  width="600"
  height="450"
  style="border:0"
  allowfullscreen
  referrerpolicy="strict-origin-when-cross-origin"
></iframe>
```

### 同屏多地图：WebGL 上下文上限（2026-12-08 实测，必读）

**一页里同时放多个高德 iframe，底图会整片变成空白**——只剩 marker 覆盖层和信息卡（DOM 元素照常渲染，所以容易被误判成高德限流），控制台刷 `WebGL: getExtension OES_element_index_uint failed`。成因是浏览器给单页分配的 WebGL 渲染上下文有上限，超出后地图拿不到上下文画不出底图。**不是**高德限流，**不是**瓦片 400，`--check` 和 `check-embed.js` 这种 HTTP 探测照样返回 200，查不出来。

实测数据（滚动全程逐屏截图 + 底图像素统计）：

| 做法 | 结果 |
| --- | --- |
| 全部直接写 `src`（6 个） | 首屏正常，滚到后面时前面的地图底图**全部**变空白 |
| 只加 `loading="lazy"`（6 个） | **仍然**大片空白——lazy 只推迟加载，不回收已建立的上下文 |
| 视口内最多保留 2 个带 `src`，其余摘掉 `src` | 每个位置的底图**都正常渲染**，WebGL 报错 0 |

所以：**同屏最多只让 2 个地图带 `src` 存活**，其余摘掉 `src` 让浏览器回收上下文，滚动时按「离视口中心最近」动态切换。`loading="lazy"` 可以一起加，但它不是解决方案本身。

多地图页面一律用脚本生成，别手写调度：

```bash
node scripts/build-pool.js --title "青岛一日游站点" --max 2 --out page.html \
  --item "栈桥景区|<嵌入URL>" --item "八大关|<嵌入URL>" --item "五四广场|<嵌入URL>"
```

嵌入 URL 仍由 `build-embed.js` 出，`build-pool.js` 只负责排版 + 视口调度（`--item` 可带第三段 `|高度` 单独指定大图高度）。

**单页只放 1 个地图时不受影响**，不用套 pool，直接给裸 iframe。

成因、完整实测数据、以及「怎么验证底图真的渲染了」（别只看 HTTP 200，要统计底图像素占比）的细节见 `references/webgl-limits.md`。

### 自适应降级嵌入（--adaptive，2026-11-26 四场景实测通过）

宿主环境不可控时（笔记/办公套件预览器、沙箱 iframe、可能禁脚本的 webview），交付自适应 HTML 而不是裸 iframe：**默认渲染超链兜底卡片，脚本自检通过才升级为地图**。

```bash
# 先用跳转形态生成兜底 URL，再生成自适应片段
node scripts/build-embed.js nav --dlon .. --dlat .. --dname x --type 1   # 得到兜底 URL
node scripts/build-embed.js dir --from .. --to .. --check --adaptive \
  --fallback-url "<上一步的跳转URL>" --fallback-title "标题" \
  --fallback-items "点1（地址）;点2（地址）"
```

机制（全部写在交付的 HTML 里，不需要高德侧任何配合）：
1. 兜底卡片（标题 + 地点清单 + 「在高德地图中打开」跳转链接）默认可见——宿主禁脚本时这就是最终形态。
2. 脚本自检 `localStorage` 可写：沙箱缺 `allow-same-origin`（不透明源）时抛 SecurityError → 保持兜底。实测这正是高德瓦片加载失败的根因（localStorage/cookie/indexedDB 全被禁）。
3. 自检通过且 `visibilityState=visible` 才给 iframe 赋 src 加载地图（高德嵌入页在 hidden 时不初始化，必须等可见）；后台标签页打开的页面会在切到前台时自动升级。

实测矩阵（Chrome，同一生成片段）：无 sandbox → 地图；sandbox 含 allow-scripts+allow-same-origin → 地图；缺 allow-same-origin → 兜底；缺 allow-scripts → 兜底。iframe 嵌套层数本身不影响。

适用判断：用户明确要贴到正常 HTTPS 网页 → 裸 iframe（`--iframe`）即可；宿主不明或已知受限（千问办公预览器、widget 卡片等）→ 用 `--adaptive`。注意：净化 HTML 的平台（公众号/Notion/小红书）连脚本带 iframe 一起删，`--adaptive` 也救不了，仍按工作流第 4 步给替代方案；宿主拦截新窗口时兜底链接也点不开，跳转链接必须同时给到聊天正文等宿主原生渠道。

### 跳转链接（新窗口打开，2026-11-25 核验）

与嵌入互补：iframe 把地图留在站内，跳转链接把用户带到高德页面完成查看详情或路线规划。移动端和 PC 都适用，适合「导航到这里」「查看位置」入口、App/小程序/后端消息。一律用 `build-embed.js` 生成（跳转形态不带 platform/zoom）。

| 形态 | 端点 | 必选参数 | 脚本命令 |
| --- | --- | --- | --- |
| 路线规划（导航） | `/ssr/dir` | `dlon` + `dlat`（终点） | `nav --dlon .. --dlat .. [--dname x] [--did POI_ID]` |
| 坐标信息页 | `/ssr/regeo` | `lon` + `lat` | `regeo --lon .. --lat .. [--name x] [--address x]` |
| POI 详情页 | `/ssr/place/{poiId}` | 路径段 POI ID | `detail --poi-id B0XX [--lon .. --lat ..]` |

跳转专属规则（脚本已兜底，手拼时逐条自查）：

- `nav` 的 `type` 必须显式传（0 驾车/1 公交/2 步行/3 骑行/4 摩托车，默认 0）：省略会让站点沿用它记忆的上次出行方式，行为不可控；非法值按驾车兜底。`policy`：驾车 1 推荐/2 躲避拥堵/4 避免收费，公交 0/2/3/5。起点可省略，页面按当前定位补齐。
- POI ID 只出现在路径段（`/ssr/place/{poiId}`），只放行字母数字和 `_-`；名称、坐标不得进路径。`detail` 生成时自动带 `id={poiId}` 查询参数。
- 绝不自造 `/place/c{lng}_{lat}` 这类路径段：非 POI ID 段只会打开坐标模式空壳；「/place 无 id + 有坐标」站点会 302 到 `/regeo`，直接用 regeo 形态。
- `<a>` 新窗口打开必须带 `rel="noopener noreferrer"`（`--html` 直接出完整片段）；来源归因等附加标识走 query（如 `src`、`source=card`），不进路径。

跳转三形态的完整参数表同在 `references/amap-uri-api.md`。

## 通用规则

- 本技能只做高德：用户点名其它地图服务时明说不覆盖，不代查不硬拼。
- 坐标用 GCJ-02（高德体系）。从别处拿到的 WGS-84 / BD-09 坐标先转换再用，混用偏移几百米。
- 绝不按地名推算或编造坐标，绝不发明任何服务的 embed URL。编造的坐标把读者带错地点，拼错的 URL 直接打不开，用户会当成是我们交付的代码坏了。
- iframe 统一带 `style="border:0"`、`title`；移动端 `width="100%"` 不出横向滚动；单地图场景不要加 `loading="lazy"`（多地图场景见「同屏多地图」节）。
- 宿主页 HTTPS，无 CSP `frame-src` / `frame-ancestors` 拦截。

## 工作流

1. 定形态：按能力模型对号入座；用户说不清时按下一条判断，不反问。
2. 取点位：只有地名地址时优先跑 `node scripts/get-poi.js "关键词" [--city 城市]`（多个地点务必用 `--batch "地点1" "地点2" ... --json` 一次拾取，避免多次启动浏览器浪费时间与 token）。仅当脚本因缺少浏览器环境、强交互拦截、页面改版失效，或需按相对位置在地图上视觉选点时，才降级使用 computer-use / 浏览器工具打开 `https://www.amap.com/ssr/coordinate-picker?from=feature_entry` 拾取；绝不凭空编造坐标。回显实际落点让用户核对。
3. 生成并校验：`node scripts/build-embed.js <形态> ... --check` 生成并当场实测（嵌入形态加 `--iframe`、跳转形态加 `--html` 出完整片段）；宿主不明或已知受限时改用 `--adaptive` 出自适应降级 HTML（见「自适应降级嵌入」节）；**同页要放多个地图时改用 `node scripts/build-pool.js --item "标题|URL" ...`**，由它做视口调度避免 WebGL 上下文耗尽（见「同屏多地图」节）；不发明任何 URL。
4. 交付：片段 + 一行说明贴在哪里。宿主会净化 HTML（公众号、小红书、Notion、GitHub README）时，先明说"这个平台 iframe 嵌不了、原因是什么"，再给替代方案（静态图 + 跳转链接 + 二维码）让用户选；用户要嵌入就直接给嵌入，不擅自把嵌入需求改成交付仪式。

## 排障速查

- iframe 里显示「坐标无效」或瓦片空白：place 只传了 id（补上 get-poi 给的 lng/lat），或加了 `loading="lazy"`（去掉）。
- iframe 白屏：按概率排查——① 宿主沙箱 iframe 缺 `allow-same-origin`（不透明源，localStorage/cookie/indexedDB 抛 SecurityError，高德瓦片加载失败）或缺 `allow-scripts`（全白），2026-11-26 对照实验坐实，宿主侧无解，改用 `--adaptive` 自适应降级交付；② 宿主页 HTTPS 与 CSP frame-src / frame-ancestors（高德嵌入端点实测无 X-Frame-Options，被拒的多半是宿主自己的 CSP）；③ 页面在后台标签页（visibilityState=hidden 高德不初始化，切前台即好）。iframe 嵌套层数本身不是原因（双层无 sandbox 实测正常）。
- 嵌入 URL 返回 400：参数里有未编码的中文，全部百分号编码即可。
- 移动端打开被跳到 m.amap.com：高德 URL 少了 `platform=pc`。
- 跳转链接每次打开出行方式不一样：`type` 没显式传，站点沿用了记忆的上次选择；nav 一律显式传（脚本默认补 type=0）。
- 嵌进去是普通分享页而不是地图：src 用的是分享链接，不是嵌入端点或分享嵌入代码。
- 嵌进去变成高德首页（出现搜索栏、天气、「下载 APP」按钮，地图中心跑到北京）而不是嵌入卡片：多半是**浏览器 UA 被识别成 HeadlessChrome**，高德 JS 把嵌入页 302/跳回 `www.amap.com/?`。用无头浏览器验证时必须覆盖 UA：`Network.setUserAgentOverride` 传常规桌面 Chrome UA（如 `Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36`）。注意 `check-embed.js` / `build-embed.js --check` 走的是 HTTP 探测，会返回 200，**查不出这个问题**，只能在真实浏览器里看渲染结果。
- 标记偏移几百米：坐标系不对，WGS-84 / BD-09 坐标要先转成 GCJ-02。
- 一页放了多个地图，底图大片空白但 marker 正常显示：WebGL 上下文耗尽，不是高德限流。控制台会有 `WebGL: getExtension ... failed`。改用 `build-pool.js`（视口内最多 2 个 iframe 带 `src`），见「同屏多地图」节；只加 `loading="lazy"` 没用。
- 反复弹「Google Chrome for Testing 想要使用...Chromium Safe Storage 中的机密信息」：Chrome 在访问 macOS 钥匙串。脚本已带 `--use-mock-keychain --password-store=basic` 规避；若仍弹，说明走的是本技能之外自启动的 Chrome，手动点一次「始终允许」即可根治。
- 线路嵌不出来：busId 错或没传 `name`（必选）；同名线路跨城补 `city`。
- 公众号 / Notion / 小红书不显示：平台净化 HTML，iframe 天然活不了，按工作流第 4 步明说原因并给替代方案。
