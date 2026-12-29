# remotion-geo-starter

二十四个均已实测渲染的地理镜头，加一个把它们剪成一支片子的成片层（`film.json`）。**先复制本工程，再改 `scenes.config.json` 和 `film.json`；不要从空白项目开始写地图代码。**

每个合成都有 `-Landscape`（1920×1080）和 `-Portrait`（1080×1920）两种画幅。

| 合成 ID | 用途 | 配置段 / `npm run data` 名 | 技法档位 | WebGL |
| --- | --- | --- | --- | --- |
| `Choropleth` | 国家/地区数据填色：归一化、分级、图例、前 N 名编号与排行榜 | `choropleth` | 1：SVG 矢量 | 否 |
| `GlobeRoute` | 地球与大圆航线：航线生长、距离计数 | `globe` | 1：SVG 矢量 | 否 |
| `GlobeNetwork` | 点阵地球缓转，总部向全球节点发出飞线、到达脉冲、数字计数（企业全球布局） | `network` | 1：Canvas + SVG | 否 |
| `BubbleTimeline` | 比例圆随年份变化 + 排名榜（世界银行任意指标） | `bubble` | 1：SVG 矢量 | 否 |
| `FlowMap` | 枢纽 → 多目的地的流向弧线、粒子、占比榜 | `flow` | 1：SVG 矢量 | 否 |
| `RiverBasin` | 河流：干流从源头生长到入海口、支流、湖泊、流域面、沿途城市 | `river` | 1：SVG 矢量 | 否 |
| `ChinaLocator` | 全国 → 省 → 地级市的缩放定位，含南海诸岛小图 | `china` | 1：SVG 矢量 | 否 |
| `ChinaChoropleth` | 中国各省（或某省各市）数据填色：分级逐档点亮、前 N 名引线、排名榜 | `chinaData` | 1：SVG 矢量 | 否 |
| `ChinaExtrude` | 同一份省市数据的三维柱体：按数值长高、俯视缓推 | `chinaData` | 2：MapLibre 固定底板，逐帧只改柱高 | 是 |
| `LocationRings` | 区位辐射圈：以城市为圆心的 100/200/300 公里圈、雷达扫描、到周边城市的连线与距离表 | `rings` | 1：SVG 矢量 | 否 |
| `DataDashboard` | 数据大屏：发光中国地图 + 飞线，KPI 计数、排行条、环形占比、趋势折线 | `dashboard` | 1：SVG 矢量 | 否 |
| `PointDensity` | 点密度：六边形聚合 / 核密度热力 / 逐点按时间累积；可画分界线并统计两侧占比（如胡焕庸线） | `density` | 1：SVG + Canvas | 否 |
| `TrackMap` | 台风路径（IBTrACS 最佳路径）或任意轨迹：按强度分段着色、风眼符号、登陆点、实时风力信息卡 | `track` | 1：SVG 矢量 | 否 |
| `CityPlan` | 城市平面图：行政区高亮 + 地铁线网逐线生长、换乘站、线路与里程统计 | `cityPlan` | 1：SVG 矢量 | 否 |
| `SatelliteCompare` | 同一地点多个年份的真彩色卫星影像对比（划变），年份角标、比例尺 | `satellite` | 0：本地影像 + 叠层 | 否 |
| `SpaceZoom` | 从太空一镜到底俯冲到主题地点：地球 → 国家 → 区域 → 地点，分段大字与边界 | `space` | 3：MapLibre 地球投影逐帧相机 | 是 |
| `RouteMap` | 真实底图上的路线：全程 → 推近终点 | `route` | 2：MapLibre 固定底板 + CSS 推拉 | 是 |
| `CityMassing` | 三维城市：OSM 建筑按高度挤出、楼群生长、地标标注 | `city` | 2：MapLibre 固定底板，逐帧只改建筑高度 | 是 |
| `TerrainPlate` | 三维山体：高程配色 + 晕渲 + 倾斜视角缓推 | `terrain` | 4a：MapLibre 地形固定底板 | 是 |
| `TerrainFlyover` | 卫星影像 + 地形上的逐帧飞行镜头（免 Key） | `flyover` | 3：MapLibre 逐帧相机 | 是 |
| `Landmark` | 地标近景：卫星影像贴在真实地形上，相机环绕一个具体地物（大坝、桥梁、名山、峡谷）缓慢推近，地名依次出现 | `landmark` | 3：MapLibre 逐帧相机 | 是 |
| `SolarSystem` | 太阳系：行星按真实星历在轨道上运行，日期计数，视角从俯视转向黄道面 | `solar`（不取数） | 1：SVG 矢量 | 否 |
| `GeoLayers` | 通用图层：任意线、点、面（OSM 查询或自备 GeoJSON/CSV）铺在卫星影像、地形、矢量地图或省界底图上，按日期、顺序或沿线点亮，相机按关键帧推拉，带年份与累计里程、图例 | `layers` | 3：MapLibre 逐帧相机 | 是 |
| `BlenderFlyover` | 电影级光照与大气的地形飞越（Blender 预渲，Remotion 叠字） | `blender`（需先 `flyover`） | 4b：Blender Cycles 预渲 | 否 |
| `Film` | `film.json` 里的全部镜头按顺序剪成一支片子：转场、片头片尾卡、逐镜标题 | 镜头各自的节；仅 `card.visual: "globe"` 时加 `earth` | — | 随镜头 |

## 使用步骤

```bash
mkdir -p <作品目录> && cp -r <geo-viz 目录>/templates/remotion-geo-starter <作品目录>/remotion
cd <作品目录>/remotion
npm install
# 可选：cp credentials.example.json credentials.json，填 amapWebServiceKey → route 取数走高德（无 Key 则 OSRM）；
#    填 tiandituTk → 中国区域影像走天地图高清瓦片（更锐利、年份新；失败自动回退 EOX，无 Key 则纯 EOX）
#    也可设环境变量 AMAP_WEB_SERVICE_KEY / TIANDITU_TK；取数按序尝试：环境变量 → 本工程/上级/map-live 的 credentials.json → 机器级 ~/.cache/geo-viz/credentials.json（配一次跨作品跨会话生效）
# 1. 按提示词重写 film.json（禁止照抄模板示例片单）与用到的 scenes.config 节
npm run data -- film           # 2. 只下载 film.json 用到的镜头的数据到 public/geo/，写 manifest.json；之后渲染不联网。新增/移除 tiandituTk 后必须重跑，瓦片来源与署名才会同步
npm run still -- Film-Landscape  # 3. 每个镜头中段和每个转场中点各一张到 out/stills/，逐张看
npm run check -- frames          #    静帧里的地图、影像是否满屏
npm run render -- Film-Landscape # 4. 导出 out/Film-Landscape.mp4
npm run check                    # 5. 计划规则 + 静帧满屏 + 成片抖动/跳帧/停滞构图须通过；色调突跳报警后过眼确认；有问题时报出镜头、时段和原因
# 批量出片时注意磁盘：Remotion/Webpack 临时产物在 /tmp 与 node_modules/.cache，成片后清理作品 build/ 与系统临时目录，避免多集连发撑爆磁盘
```

只做单个镜头时：`npm run data -- route city`（配置节名）→ `npm run still -- RouteMap-Landscape`（合成 ID = 镜头名 + 画幅）→ `npm run render -- RouteMap-Landscape`。

- `npm run data` 不带参数会准备全部镜头，其中 `flyover`、`space`、`layers` 要下载几百到几千块瓦片（`blender` 复用 `flyover` 已下载的瓦片）（`space` 可能超过 10 分钟），`satellite` 要读几景卫星影像（每年份约 1–3 分钟），`track` 首次要下载约 100 MB 的 IBTrACS 表格，**只在用到时再取**。`film` 展开为 `film.json` 里全部镜头的节；仅当某张卡写了 `"visual": "globe"` 才加 `earth`（一张 4096×2048 的地球贴图，约 0.7 MB）。上游瓦片和边界等写入 `$HOME/.cache/geo-viz`（可用 `GEO_VIZ_CACHE` 改路径）。
- 配置节名不区分大小写（`chinaData` 和 `chinadata` 都行）；写错会报错并列出全部可用名。只改了 `title`、`subtitle`、`attribution`、`notice`、`sample` 或 `dashboard` 的图表数字不用重跑 data；改了标注、城市、节点的名称或说明，或者地点、范围、数据值、镜头时长，都要重跑（这些会写进 `public/geo/` 的数据文件）。`chinadata` 同时生成 `ChinaChoropleth` 和 `ChinaExtrude` 的数据。
- `npm run still` 不带参数时每个镜头出 4 张：20% / 45% / 75% / 最后一帧（跳过开场淡入）；`SpaceZoom` 出开场地球一帧、每段大字最清楚的一帧和落地帧；`Film-*` 为每个镜头的 60% 处和每个转场的中点。文件名 `out/stills/<合成ID>-<帧号四位>.png`。指定帧：`npm run still -- ChinaLocator-Landscape --frames=60,200`。
- 只渲部分：`npm run render -- RouteMap-Landscape RiverBasin-Portrait`。
- 只需要一种画幅：删 `scenes.config.json` 的 `formats` 里另一项。
- 镜头时长在 `src/scene-list.json`（两个航拍镜头写 `"secondsFrom": "flyover"`，时长取 `flyover.seconds`；`GeoLayers` 取 `layers.seconds`），成片里每个镜头保持这个时长；场景内的节奏大多按时长比例计算，`seconds` 可以小幅调整，比默认值短三成以上时先出静帧检查。

## 成片：`film.json`

字段写法见下表。仓库根目录的 `film.json` 只是**语法/计划规则示例**（含 `waive.sample`），**禁止**当默认叙事顺序照抄。下面是最短可跑骨架（**单镜语法**，地点请换成你的；交付 / 导出 HyperFrames 前加上 `audio`，片长超过 15 秒且无音轨时 HyperFrames 的 `check` 会报 `film_silent`）：

```json
{
  "transition": { "type": "fade", "seconds": 0.8 },
  "fadeOut": 1,
  "audio": "audio/music.mp3",
  "shots": [
    { "card": { "title": "片名", "subtitle": "一句话主题", "note": "示例·须替换", "seconds": 4 } },
    { "scene": "RouteMap", "task": "route", "beat": "示例·须替换：A 到 B 怎么走", "transition": "dip" },
    { "card": { "title": "收束标题", "note": "示例·须替换" }, "transition": "flash" }
  ]
}
```

| 字段 | 说明 |
| --- | --- |
| `shots[].scene` | `src/scene-list.json` 里的镜头名（不带画幅）；写错会报错并列出全部可用名 |
| `shots[].task` | 这一镜的叙事任务，必填，七选一：`where`（在哪）、`looks`（长什么样）、`spread`（怎么分布、怎么铺开）、`change`（随时间怎么变）、`numbers`（数字多少）、`links`（和外面怎么联系）、`route`（路线、河道、轨迹）。每个镜头能讲哪几种写在 `scene-list.json` 的 `tells` 里 |
| `shots[].beat` | 这一镜讲故事的哪一段，一句话，必填（通常就是这一镜下面那段旁白的意思）。只用于检查和交接，不上画面，改它不会让 `--reuse` 重渲 |
| `shots[].card` | 片头、章节、片尾卡：`title` 必填，`subtitle`、`note`（标题上方的小字）可选，`seconds` 默认 4。`visual` 按本片尺度选背景，默认 `"clean"`（干净排版 + 轻经纬网格）；`"image"` 需同时给 `image`（`public/` 下已有路径，如本片卫星/地形图）暗化铺底；`"globe"` 为太空旋转地球（NASA Blue Marble），用于全球/洲际/太空叙事。`center`（`[经度, 纬度]`，WGS-84）仅 `globe` 可写，对准主题地点，缺省 `[110, 22]`（模板示例用，做片时按主题改）。地球贴图仅 `visual: "globe"` 时由 `npm run data -- film`（或 `earth`）下载 |
| `shots[].title` / `subtitle` | 覆盖该镜头配置里的标题、副标题（同一个镜头在不同片子里换说法时用） |
| `shots[].titles` | `false` 时不显示该镜头的标题（示例数据角标始终保留） |
| `shots[].transition` | 进入这个镜头的转场，写名字或 `{ "type", "seconds" }`；第一个镜头总是直接开始 |
| `transition` | 没写转场的镜头用它；默认 `fade` 0.8 秒。转场与前后镜头重叠，最长不超过任一镜头的三分之一 |
| `credits` | 来源放哪：`"end"`（默认）把各镜头配置节 `attribution` 里的出版方来源去重合并成短行，并追加取数后才能确定的 `credit` 文件（如实际使用天地图还是 EOX）列在片尾卡；`notice` 与 attribution 里的免责说明（示意图、体量示意、示意航线等）仍留在该镜头上；最后一镜必须是卡片。`"shots"` 每个镜头左下保留完整来源行（数据新闻、科普） |
| `fadeOut` | 结尾黑场淡出秒数，`0` 不淡出 |
| `waive` | 免检某条计划规则（见下）：`{ "realism": "用户只要数据图" }`，理由至少 4 个字；只在用户明确要求或题材确实用不上时写 |
| `audio` | 整片的成品音轨（配乐，或配乐混好旁白），放在 `public/audio/`：`"audio/music.mp3"` 或 `{ "file": "audio/music.mp3", "volume": 0.8 }`。必须覆盖全片（短了渲染前报错），最后 1.5 秒自动淡出；Remotion 成片和 HyperFrames 导出都带上它 |

| `sfx` / `shots[].sfx` | 动作点音效：`[{ "file": "audio/sfx/whoosh.wav", "at": <秒>, "volume": 0.5 }]`。影片级的 `at` 从片头算起（必填）；镜头级的 `at` 相对该镜头开头（缺省 0，即随镜头入场）。文件必须在 public/ 里存在、`at` 不得超出片长、音效余音不得越出片尾（否则被截断），违反即报错 |

音效来自 Remotion 官方音效库（清单与试听 <https://www.remotion.dev/sfx>；免署名，峰值已归一 -3 dB）：制作准备阶段按名下载到 `public/audio/sfx/`（`curl -o public/audio/sfx/<名>.wav https://remotion.media/<名>.wav`），严肃纪实内容用 whoosh/ding/page-turn/switch/shutter 这类中性反馈音，`bruh` 等迷因音仅用于明确戏谑题材。**不要在镜头组件里写 `<Audio>`：本工程按分段静音渲染、再用 ffmpeg 混音，组件里的音频不会进成片**——音效一律按上表写进 `film.json` 的 `sfx`，渲染时按声明时间混进音轨，HyperFrames 导出则生成对应的定时 `<audio>` 元素。电平参照旁白压低（`design-video.md` §7.4）。

`film.json` 在 `npm run still` / `render` / `hyperframes.mjs` 前自动检查计划规则与交付规则，不通过就报错并说明原因（`npm run check -- plan` 单独查）：

- `realism`（真实）：三个及以上镜头，或有 `task` 为 `looks` 时，至少一个卫星影像或三维镜头（`scene-list.json` 里 `source` 为 `imagery`）；只写一两镜数据/区位/线网时不强制。
- `journey`（尺度旅程）：三个及以上镜头时至少跨两级尺度；开场跟本片主尺度走。只写一两镜时不要求。
- `variety`（变化）：同一镜头不连用；不连续三镜素材和尺度都相同。
- `sample`（真实数据）：成片里不用示例数字。配置节里有 `"sample": true` 的镜头不通过，换成真实数据后改为 `false`。本工程自带的 `film.json` 是示例片，豁免了这条，做自己的片子时删掉那条 `waive`。
- `story`（叙事）：每一镜的镜头讲得了它的 `task`。报错时会列出能讲这种任务的镜头。镜头顺序按分镜表的叙事走，不照搬配方。
- 交付（不可 `waive`）：`credits: "end"` 时片尾必须有短署名（≤ 4 行、单行不过长）；用了 DataV 边界的配置节必须保留 `notice: "示意图，非标准地图"`（成片时这句仍画在该地图镜头上）。静帧另查满屏与地形板边（`npm run check -- frames`）。
- motion 检查的一个已知边界：地球自转类镜头（`GlobeRoute`、`GlobeNetwork` 等三维旋转投影）在运镜减速收尾段，逐帧位移跌入测量的亚像素噪声区，可能报出小幅 reverse（几个 px、三四帧）——画面实际平滑、不可感知。判读方法：抽该时段静帧连续对比，若画面无可见抖动即为测量噪声而非真缺陷；真抖动（跟踪失败、帧率错配）的幅度大且全程反复。

| 转场 | 效果 | 适合 |
| --- | --- | --- |
| `cut` | 硬切 | 节奏点、同一地点换数据 |
| `fade` | 叠化 | 默认；相关内容之间 |
| `dip` | 经暗场过渡 | 片头卡进第一个镜头、换章节 |
| `flash` | 闪白 | 进片尾卡、高潮数字 |
| `push-left` / `push-right` / `push-up` | 新画面把旧画面推出去 | 同级并列内容（城市 A → 城市 B） |
| `zoom-in` | 穿过画面推进 | 从大范围进到更细的尺度（区位 → 街区） |
| `zoom-out` | 拉远穿越 | 从细节回到大范围（城市 → 全国 → 全球） |
| `wipe` | 斜向划变 | 换一种看法（地图 → 数据大屏） |
| `iris` | 圆形展开 | 聚焦一个地点 |

着色器转场（HyperFrames 的 WebGL 转场）写法相同，例如 `"transition": "cinematic-zoom"`。导出的 HyperFrames 成片用着色器；Remotion 的 `Film` 和静帧播放右列的普通转场。一支片子最多用两个，放在最重要的尺度变化或片尾，其余用上表。

| 着色器转场 | 效果 | Remotion 里播放 |
| --- | --- | --- |
| `cinematic-zoom` | 径向模糊推进 | `zoom-in` |
| `gravitational-lens` / `swirl-vortex` | 引力透镜扭曲 / 漩涡卷入 | `zoom-in` |
| `whip-pan` | 甩镜（快速横摇模糊） | `push-left` |
| `sdf-iris` | 光圈展开 | `iris` |
| `light-leak` / `flash-through-white` | 漏光 / 穿过白光 | `flash` |
| `ridged-burn` | 湍流烧穿 | `dip` |
| `domain-warp` / `cross-warp-morph` / `ripple-waves` / `thermal-distortion` / `chromatic-split` / `glitch` | 分形噪声溶解 / 交叉扭曲变形 / 同心水波 / 热浪扭曲 / 色散分离 / 数字故障 | `fade` |

## 导出为 HyperFrames 工程

```bash
node scripts/hyperframes.mjs ../hf                     # 横版；目录不是 HyperFrames 工程时先自动 init
node scripts/hyperframes.mjs ../hf --format=Portrait   # 竖版
node scripts/hyperframes.mjs ../hf --reuse             # 镜头定义和配置节都没变的镜头不再重渲
cd ../hf && npm run check -- --json && npm run render -- -q delivery   # 工作区自带的脚本，版本与 init 时一致；delivery 是最高画质档
```

- 每个镜头单独渲成 `assets/geo/<镜头>-<哈希>.mp4`（`FilmShot-<画幅>` 合成，带 `film.json` 里的标题覆盖，不含转场），每个镜头一个子合成 `compositions/shot-NN.html`，转场在 HyperFrames 里用 GSAP 重建，`index.html` 按 `film.json` 的时间排好。GSAP 拷到 `assets/gsap.min.js`，渲染不联网。
- 用了着色器转场时，`@hyperframes/shader-transitions` 拷到 `assets/hyper-shader.min.js`，镜头按着色器转场分成 `.scene` 组，由 `index.html` 里一次 `HyperShader.init` 串起来。渲染要用 HyperFrames 自己的 chrome-headless-shell：`HYPERFRAMES_BROWSER_PATH` 指向完整版 Chrome 时着色器转场会变成硬切。
- 生成后就是普通的 HyperFrames 工程：旁白、字幕、配乐、registry 组件照 HyperFrames 的写法往上加。脚本只覆盖空白示例和它生成后没被改过的 `index.html`；目录里的 `index.html` 是别人写的，或生成后加过字幕、组件时，脚本报错不覆盖，先留副本再加 `--force`。
- 改了镜头内容要回到本工程改配置并重新导出；`--reuse` 按镜头定义、画幅和它的配置节判断能否复用，只改了 `film.json` 的标题、转场或镜头顺序时用；重跑过 `npm run data`、`blender-render.mjs`，或改过场景代码时不要加。不再用到的镜头 MP4 会被删除。

## 坐标系（中国项目必读）

所有数据和场景内部一律使用 **WGS-84**。从高德、腾讯、谷歌中国、DataV 取的坐标是 **GCJ-02**，从百度取的是 **BD-09**，在中国境内会偏 300–700 米（标注落到河里、楼标错位）。

模板示例里，中国城市场景（`route` / `city` / `rings` / `space` / `dashboard` / `landmark` 等）已标 `"crs": "gcj02"`；`river` / `layers` 的线网与 bbox 仍按 WGS，只在城市标注上标 gcj02。

- 整份配置统一来源：顶层加 `"crs": "gcj02"`（或 `"bd09"`）。
- 某一节来源不同：在该节加 `"crs"`，节内点都按它换算（**不要**给 `layers.bbox` / `river.mouth` 这类开放数据几何误标 gcj02）。
- 个别点来源不同：在该点上加 `"crs"`。点 > 节 > 顶层。
- `globe` / `density.lines` / `density.callouts` 尺度大，偏几百米看不出，可直接写近似 WGS-84。
- 单点换算核对：`node scripts/lib/china-coords.mjs gcj02 121.5055 31.2335`。
- `city` 会把标注吸附到 80 米内最高的建筑（填了 `height` 时改为按高度认楼）；找不到建筑时直接报错并提示检查 `crs`。
- `npm run data` 打印的每一条 `!` 警告都要处理，不能忽略。

## 配色与语言

`scenes.config.json` 顶层的两项对全片生效：

```json
"locale": "zh-CN",
"theme": { "preset": "midnight", "colors": {} }
```

| 预设 | 底色 · 强调色 | 适合 |
| --- | --- | --- |
| `midnight`（默认） | 深蓝 · 橙 + 青 | 科技、全球网络、物流、城市推介 |
| `charcoal` | 炭灰 · 红 + 浅蓝 | 新闻、时政、冲突、灾害 |
| `forest` | 深绿 · 琥珀 + 薄荷 | 环境、生态、农业、河流、气候 |
| `dusk` | 深紫 · 粉 + 天蓝 | 文旅、消费、品牌、娱乐 |
| `paper` | 米白纸面 · 朱红 + 蓝（浅色） | 报告、科普、教育、印刷感编辑风 |

- 全片所有镜头、片头片尾卡和 HyperFrames 导出共用一套配色。本片已有视觉风格时，选最接近的预设。
- `colors` 可以覆盖单个颜色：`bg`、`ink`、`accent`、`accent2`、`highlight`、`land`、`landEdge`、`ocean0`、`ocean1`、`water`、`noData`、`series`。`series` 是分类色，至少 3 个。颜色写成 `"#rrggbb"`。
  - 背景深浅按 `bg` 自动判断，光晕、渐变等派生色随之计算。
  - 字段写错、文字和背景太接近时，`npm run data` 和渲染都会报错。
- 不随配色变的颜色：卫星影像、航拍和 Blender 镜头上的文字（固定为浅字加深色描边），以及有物理或标准含义的颜色（高程色标、台风等级色、地铁线路的官方色、`choropleth.palette` 等数据色带）。
- `route`、`city` 没写 `styleUrl` 时，底图按背景深浅自动选 OpenFreeMap 的 `dark` 或 `positron`。
- 改 `theme` 不用重跑 `npm run data`，但背景深浅变了且片中有 `RouteMap` 或 `CityMassing` 时例外，要重跑 `route` 或 `city`，因为底图样式会跟着换。
- `locale`：`zh` 开头时，镜头自带的文字（单位、图例、信息卡、来源说明、“示例数据”）用中文，其余语言用英文；数字按 `locale` 格式化。
  - 标题、地名、`attribution` 由你在配置里用成片语言写。
  - 改 `locale` 后要重跑 `cityPlan`（线路名和站名取 OSM 对应语言的 `name:xx`）和 `satellite`（影像署名）。
  - 支持第三种语言：在 `src/lib/i18n.ts` 加一套文字。内置字体 Noto Sans SC 覆盖中文和拉丁字母，其他文字要另配字体。

## 改配置时的规则

| 字段 | 说明 |
| --- | --- |
| `choropleth.region` | `{ "field": "CONTINENT", "equals": "Africa" }`：只给该属性等于 `equals`（单个值）的国家填色，其他区域作无国界的灰色陆地 |
| `choropleth.value` | 两种写法：`{ "numerator", "denominator", "unit" }` 用 Natural Earth 属性相除（默认人口密度）；`{ "wdi": "NY.GDP.PCAP.CD", "year": 2022, "unit": "美元/人" }` 取世界银行指标（取 `year` 及之前 4 年内最新值，较旧的国家会在来源行注明年份）。只填比率类指标；总量用 `BubbleTimeline` 的比例圆 |
| `choropleth.rankTitle` / `attribution` | 排行榜小标题（如"人均 GDP 最高"）和来源行；**换指标时必须一起改**，分级方法会自动追加在来源行末尾 |
| `choropleth.classes` | 分级数（建议 4–7；级数越多越难分辨） |
| `choropleth.method` | `quantile`（默认）/ `jenks` / `equal` / `threshold`（同时填 `breaks`，个数 = 级数 − 1）。自动分级的断点会取两位有效数字，图例按"下限含、上限不含"显示，相邻两档不共用数字 |
| `choropleth.palette` | `YlGnBu` / `Viridis` / `Magma` / `Blues` / `OrRd` / `PuBuGn` / `YlOrRd`；名字写错不报错，会用 `YlGnBu` |
| `globe.from/to` | `[经度, 纬度]`；距离 > 120° 时镜头自动跟随航线头部 |
| `bubble.indicator` | 世界银行 WDI 指标代码（如 `NY.GDP.MKTP.CD` GDP、`SP.POP.TOTL` 人口、`NE.EXP.GNFS.CD` 出口额；比例圆只画总量，人均、比率类用 `Choropleth`）；`divisor` + `unit` 决定显示单位；`legendValues` 用换算后的值 |
| `bubble.rankTop/labelTop` | 榜单显示前 N 名；地图上标注名字的前 N 个圆 |
| `bubble.years` | `[起, 止]`；缺失年份按相邻年插值，圆面积用同一个跨全部年份的比例尺 |
| `flow.flows[]` | `iso` 为 ISO3 国家代码（落点取 Natural Earth 的标注点），`value` 用 `unit` 的单位 |
| `flow.sample` | **示例数据必须保持 `true`**：画面会出现“示例数据”水印。换成真实数据并在 `attribution` 写明来源后才能改为 `false` |
| `river.mainStem` | Natural Earth 河流图层里干流各段的英文名，按源头 → 入海口排列。有的河分段改名（长江 5 段），有的只有一个名字（黄河 `["Huang"]`）；不确定时先随便填一个跑 `npm run data -- river`，报错会列出入海口附近的河名 |
| `river.mouth/hydroRegion/basinLevel` | 入海口坐标；HydroBASINS 大区（`as` 亚洲、`eu` 欧洲、`af` 非洲、`na` 北美、`sa` 南美、`au` 大洋洲、`si` 西伯利亚、`ar` 北极、`gr` 格陵兰）；流域级别 5 适合大江大河 |
| `river.labels[]` / `sourceLabel` | 沿途地名 `{ name, coord }`；源头处的标注文字 |
| `river.stat` / `river.facts` | 结尾的大字和小字，都写权威数字并注明出处（如"流域面积约 79.5 万平方公里"+"干流全长约 5464 公里；数据：黄河水利委员会"）。取数时会打印 HydroBASINS 算出的流域面积，**只用来核对**：流域划法不同（内流区、三角洲），与官方数字可能差两成 |
| `china.province/city` | 行政区划代码（6 位，如河南 `410000`、郑州 `410100`）；`notice` 固定显示在画面上 |
| `route.from/to/via` | 须自备坐标（中国点写 `"crs": "gcj02"`）。有 `amapWebServiceKey` 时走高德算路（驾车可带 `via`；步行/骑行忽略 via）；否则 OSRM。`profile`：`driving`/`walking`/`cycling`（`bike`/`riding` 会归一成 `cycling`）。路线缓存键含 provider、规范化 profile、各点 crs 标签与 WGS 坐标（改 crs 会失效重拉）。高德算路时画面署名自动追加「路径 © 高德」（`public/geo/routes/credit.json`）。本模板取数**不做地址地理编码**（编码在 `map-live` prepare） |
| `route.endZoom` | `null` 时自动：从全程推近约 0.9 级；过大会被限制，以保证始终不露出底板边缘 |
| `route.styleUrl` / `city.styleUrl` | 不写时随 `theme` 深浅自动选 `dark` / `positron`；也可写任意免 Key 的 MapLibre style（OpenFreeMap `dark` / `positron` / `liberty` / `bright` / `fiord`）；底图自带文字一律隐藏，地名由场景用内置字体绘制 |
| `city.center/zoom/pitch/bearing` | 城市核心区；`zoom` 15–16，`pitch` 50–60；`maxHeight` 为配色上限（米） |
| `city.labels[].height` | 地标的权威高度（米），建议填写。填了之后按高度在 300 米内认楼（坐标偏一点也能认对，偏太多会打印 `!` 警告）；OSM 里这栋楼偏矮时，按这个高度重新挤出它的轮廓 |
| `terrain.center/zoom` | 山体中心与缩放；Mapterhorn 全球约到 12 级，`zoom` 建议 10–12 |
| `terrain.pitch/bearing/exaggeration` | 倾角 45–70°；朝向让主峰迎光；垂直夸张 1–1.6（来源行自动追加“垂直夸张 ×N”，不要再写进 `attribution`） |
| `terrain.pushZoom` / `city.pushZoom` | 全片缓推的缩放级数；过大会被限制，以保证不露出底板边缘 |
| `terrain` 高程配色 | `src/scenes/TerrainPlate.tsx` 的 `RELIEF`，按该地区的海拔范围调整色标 |
| `flyover.controlPoints` | 4–8 个 `[经度, 纬度]` 控制点，沿山谷或山脊走向；脚本做平滑并按 50 米重采样 |
| `flyover.heightAboveGround/pitch/lookAheadKm` | 离地高度（米，按航线每点周围 400 米内的最高地面、再在前后约 1 公里内取最高并平滑，不会撞山）、俯仰角（越大越平视）、视线前瞻距离。太低会糊：影像取到 13 级，离地低于 2000 米时贴图不够清晰 |
| `flyover.smoothing/exaggeration/labels` | 控制点平滑次数（Chaikin，默认 3）；垂直夸张（默认 1）；地名标注 `{ name, note?, coord }`，镜头中段出现 |
| `flyover.seconds` | 航拍镜头时长（默认 12 秒，`TerrainFlyover` 和 `BlenderFlyover` 共用，4–60）。镜头要在这段时间里飞完整条航线，航线越长飞得越快；取数和 `npm run check` 会按“画面底边的地面每秒移过多少个画面高度”检查，超过 0.5 就报错，并按当前配置算出三种改法：只飞关键一段、加长 `seconds`、抬高 `heightAboveGround`（参考：12 秒、俯仰 77° 时，离地 2200 米最多约 28 公里，3500 米约 39 公里）。几十上百公里的河流、公路不要一镜飞完，飞最好看的一段，全程交给 `RiverBasin`、`RouteMap` 或 `ChinaLocator` |
| `landmark.target` | 地物中心 `[经度, 纬度]`（可写 `crs`）；相机始终看着这一点 |
| `landmark.startDistanceKm/endDistanceKm/heading/orbitDegrees/pitch` | 相机到地物的水平距离（起、止，公里）、起始朝向（相机看过去的方位角，0 = 朝北）、全程绕转的角度、俯仰角（20–80，越大越平视）。免 Key 影像最高 14 级（约 10 米），有 `tiandituTk` 且地物在中国时自动加深到 15 级用天地图；`endDistanceKm` 小于 4 时画面发软 |
| `landmark.exaggeration/clearance/labels` | 垂直夸张（默认 1，真实比例）；相机离地最小高度（米，取数时沿轨迹检查并自动抬高）；地名标注 `{ name, note, coord }`，从第一个开始依次出现 |
| `solar.start/end` | 起止日期（ISO，如 `"2026-01-01"`）；行星位置按每一帧的日期计算。一年内内行星转动明显，看外行星要放长到几十年 |
| `solar.bodies/highlight` | 要画的行星（`Mercury` `Venus` `Earth` `Mars` `Jupiter` `Saturn` `Uranus` `Neptune`）；`highlight` 的那颗画出走过的轨迹 |
| `solar.distance/tilt/rotate` | `sqrt`（默认，距离按平方根压缩，内外行星同框）或 `linear`；视角倾角起止（度，0 = 正上方俯视）；绕太阳旋转的起止角度。来源行自动注明“未按比例” |
| `layers.basemap` | `imagery`（EOX 卫星影像，压暗以突出数据）/ `terrain`（影像 + 三维地形，`exaggeration` 可设）/ `map`（OpenFreeMap 矢量底图，随 `theme` 深浅，或 `styleUrl`）/ `plain`（只有底色和 `outline` 的边界，最干净的数据图）。选 `imagery`、`terrain` 时本镜在计划规则里算卫星影像镜头 |
| `layers.outline` | 边界层：`"china"`（各省，含九段线）、`"world"`（各国）或 6 位代码（该省各市，如 `"420000"`）；写成对象 `{ "of", "labels": true, "highlight": ["湖北"] }` 时显示单元名称（推近时让位给地名）并高亮指定单元（简称、全称都行，写错列出可用名）。用 DataV 边界时保留 `notice` |
| `layers.bbox` | OSM 查询范围 `[西, 南, 东, 北]`（可写 `crs`）。大范围按 4° 一格分块查询、逐格缓存，中断重跑不重查；格子大小 `osmCellDegrees`。全国规模的数据量大、要几十分钟，能拿到权威数据文件时用文件 |
| `layers.camera[]` | 相机关键帧，2–4 个最常见：`{ "fit": "outline" \| "all" \| "bbox" \| <图层序号>, "pitch", "bearing", "padding", "zoomBy" }` 按画幅自动框住边界、全部数据、查询范围或某一层（留出标题和来源行），或 `{ "center": [经, 纬], "zoom", "pitch", "bearing" }`；`at`（0–1）指定到达时刻，不写时均匀分布。关键帧之间缓入缓出，缩放时被推近的地方在画面上不动；全程另有轻微推进。尺度（计划规则用）按 `zoom` 或 `fit: "outline"` 推算，用 `fit: "all"`/`"bbox"` 时写 `scale`（如 `["country", "region"]`） |
| `layers.layers[]` | 每层 `{ name, kind, source, reveal?, style?, labels?, outside? }`。`kind`：`line` / `point` / `area`。`source`：`{ "osm": "way[railway=rail][highspeed=yes]" }`（一个 Overpass 选择器，先在 overpass-turbo.eu 试）或 `{ "file": "data/x.geojson" }`（GeoJSON，或表头含 `lng,lat`/`经度,纬度` 的 CSV；可写 `crs`、`attribution`、`license`、`date`，记入 manifest）。`name` 为图例文字，空则不进图例 |
| `layers.layers[].reveal` | `{ "by": "<日期或年份字段>" }`：按日期点亮（`2014`、`2014-06`、`2014-06-18` 都行，同一年内按日期先后），新出现的线先亮白变粗再回到本色；`fill: "name"` 让缺日期的要素取同名要素最多的日期；仍缺的按 `missing` 处理：`drop`（默认，日志打印丢掉的长度）、`start`、`end`。`{ "by": "order", "sortBy" }` 按数据顺序（或某字段）依次出现；`{ "by": "along" }` 所有线同时沿线生长。`from`/`to` 改时间范围，`window` 改点亮占镜头的时段（默认 `[0.12, 0.85]`）。不写 `reveal` 时开场淡入 |
| `layers.layers[].style/labels/outside` | `style`：`color`（`accent`、`accent2`、`highlight` 或 `#rrggbb`，不写按配色序列）、`width`、`glow`（线默认带光晕）、`radius`（点）。`labels`：`{ "field": "name", "top": 10, "sortBy" }`，要素出现时标出名称。`outside`：设了高亮单元时，线在边界处切开，界外部分 `show`（默认）/ `dim`（调暗）/ `hide` |
| `layers.counter` | 左下大字年份 + 累计值：`{ "layer": 0, "measure": "length" \| "count", "within": "highlight", "label", "unit" }`。长度按“走廊”算：相距 60 米内的并行轨道、重叠线段只算一次，记在最早开通的那条上；`within: "highlight"` 只算高亮单元内。OSM 的日期和线路会有缺漏，算出的是估算值（来源行自动注明），只用于草稿和核对；交付时在 `values` 填权威数字 `{ "2010": 672, "2025": 2833 }`（按年份平滑计数，来源行不加 OSM 估算说明），`attribution` 写明出处 |
| `layers.labels[]` | 额外地名 `{ name, note?, coord, at? }`，`at`（0–1）为出现时刻，不写时在相机到位后依次出现 |
| `layers.seconds/sample` | 镜头时长（默认 14 秒，4–60；改后重跑 `npm run data -- layers`）；数据不真实时写 `sample: true` |
| `blender.samples/subdivisions/sun` | Cycles 采样数、网格细分、太阳高度角与方位角（度）；`marginKm` 为航线外扩的**最小**范围。取数时会按 `heightAboveGround`、`pitch`、`lookAheadKm` 和相机视野自动抬高，使地形板边留在画外；写得比自动值更小无效。露边（四周黑/灰、像半截瓦片）须加大边距或改相机后重跑 `npm run data -- flyover blender` 再渲 |
| `chinaData.region` | `"100000"` = 全国按省；填省代码（如 `"440000"`）= 该省按地级市。`ChinaChoropleth` 和 `ChinaExtrude` 共用这一节 |
| `chinaData.values` | `{ "广东": 75.4, ... }`，键写简称、全称或 6 位代码都行；名字对不上会报错并列出可用名。没给值的地区显示灰色“无数据”。数据多时用 `valuesFile`：CSV，首行表头，第一列名称或代码、第二列数值，路径相对工程根目录；按逗号切分，名称和数值里不能有逗号或千分位（填了就不读 `values`） |
| `chinaData.sample` | **示例数据保持 `true`**（画面显示“示例数据”水印）；换成真实数据、`attribution` 写明来源后才改 `false`。只填比率类指标（占比、人均、密度），总量不要填色 |
| `chinaData.classes/method/breaks/palette` | 同 `choropleth`；`highlightTop` 为引线标注的前 N 名，`rankTitle` 为榜单标题 |
| `chinaData.extrude` | `heightRatio`：最高柱 = 区域跨度 × 该比例（默认 0.05，省级和全国观感一致）；`pitch` 40–55；`pushZoom` 缓推级数 ≤ 0.5。面积不到本区主体 2% 的小岛不长柱，只平铺 |
| 各节的 `notice`（`china`、`chinaData`、`cityPlan`、`dashboard`；`basemap` 为 `"china"` 的 `density`；`basemap` 为 `"china"` 或设了 `highlight` 的 `rings`；`chinaProvinces` 为 true 的 `track`；设了 `outline` 的 `space`；`outline` 为 `"china"` / `"100000"` / 其它 6 位代码的 `layers`） | DataV 边界不是标准地图，`"示意图，非标准地图"` 必须保留在画面上；不画 DataV 时（如 `track.chinaProvinces: false`、`rings.basemap` 非 china 且无 highlight）`notice` 可写 `""`，并应从 `attribution` 去掉 DataV 字样。正式发布见 `<geo-viz 目录>/references/cartography.md` §10 |
| `satellite.center/sizeKm` | 方形范围的中心和边长（公里，3–40）。越小越清楚：Sentinel-2 为 10 米，Landsat 为 30 米，边长 > 30 公里时 1080p 已经看不出细节差异 |
| `satellite.frames[]` | `{ "label": "2010", "date": "2010" }`；`date` 可写年 `2019`、年月 `2019-06` 或区间 `2019-01-01/2019-12-31`，在区间内挑云最少、覆盖最全的一景。`source` 默认 `auto`：2017 年起用 Sentinel-2（10 米），更早用 Landsat（30 米，1982 年起；2013 年起为 Landsat 8（2021 年底起另有 Landsat 9），此前为 Landsat 4/5/7）。2003 年后的 Landsat 7 有扫描条带，只在当地没有 Landsat 5 时使用，条带自动用同期另一景补齐（取数日志会打印 `scan gaps filled`）；也可在单帧上写 `"source": "landsat"` 统一传感器 |
| `satellite.maxCloud/gamma/maxPx` | 云量上限（%，找不到时脚本报错，放宽到 30–50 或换年份）；`gamma` < 1 提亮暗部；`maxPx` 影像边长像素上限 |
| `satellite.labels[]` / `pushIn` | 地名标注 `{ name, coord, note?, anchor? }`（坐标必须在方形范围内，否则警告并不显示）；方形影像铺满画面，横版上下各有约 22% 在画外，竖版左右同理；落在标题与时间轴区、画面上沿或年份角标带里的标注不显示，`anchor`（`right`/`left`/`top`/`bottom`）改文字朝向。全片缓推倍数（1–1.2） |
| `density.source` | `geonames`（全球城镇点，`geonames.dataset` 为 `cities500/1000/5000/15000`，`countries` 为 ISO 两位码，权重 = 人口）；`usgs`（地震目录，`usgs.start/end/minMagnitude`，配 `bbox`，权重 = 震级，带时间）；`file`（CSV，表头 `lng,lat[,weight][,time]`，也认 `经度,纬度,权重,时间`） |
| `density.mode` | `hex` 六边形聚合（数量级跨度大、要分级图例时）；`heat` 核密度热力（只要“哪里密”）；`dots` 逐点发光，数据带时间时按时间累积出现（地震、事件）。点少于几百个时用 `dots` |
| `density.classes/method/palette` | 同 `choropleth`（`hex` 模式的分级与配色；`heat` 只用 `palette`）；`geonames.minPopulation` 为城镇点的人口下限 |
| `density.hexRadius/bandwidth` | 六边形半径与热力带宽（1080p 下的像素）；全国尺度 12–18 / 18–28 |
| `density.valueScale/unit/countLabel/sumLabel` | 权重 × `valueScale` 后按 `unit` 显示（人口 × 0.0001 = 万人）；统计面板的“个数”“合计”文字 |
| `density.basemap/bbox` | `"china"`：DataV 全国 + 南海诸岛小图；其他值（如 `"world"`）：Natural Earth 陆地和国界，范围取 `bbox` `[西, 南, 东, 北]`（同时用来筛点） |
| `density.lines[]` | 分界线 `{ name, coords: [[经,纬],[经,纬]], sides: ["左侧名", "右侧名"] }`；“左侧”指从第一个点走向第二个点时的左手边。只有两点的线才统计两侧占比 |
| `density.callouts[]` | 额外地名 `{ name, coord }`，≤ 5 个 |
| `track.source/storms` | `ibtracs`：`storms` 写 `{ "name": "MANGKHUT", "season": 2018, "basin": "WP", "label": "山竹" }`，`name` 用英文名，名字或年份不对会报错并列出当年全部名字；`basin`：`WP` 西北太平洋、`EP` 东太平洋、`NA` 北大西洋、`NI` 北印度洋、`SI` 南印度洋、`SP` 南太平洋。可放 2–3 个台风同框比较。`file`：CSV 表头 `id,lng,lat,time[,value]`，每行一个定位点（迁徙、船只、车辆轨迹） |
| `track.scale/utcOffset/timeZoneLabel` | `china`：中国台风六级（中国气象局 2 分钟平均风速，信息卡写“中心附近最大风力 X 级”，西北太平洋用这个）；`sshs`：萨菲尔—辛普森飓风等级（美国国家飓风中心 1 分钟平均，信息卡写“最大持续风速”，大西洋、东太平洋用这个）。`utcOffset` 为画面时间的时区；`timeZoneLabel` 为时区名称（如 `"美国中部夏令时（UTC−5）"`），`null` 时 8 显示“北京时间”，其他显示 `UTC±n`。登陆点与登陆时刻（精确到分钟）取自 IBTrACS |
| `track.chinaProvinces/cities/bbox/notice` | 是否画中国省界；沿途参考城市 `{ name, coord, anchor? }`（≤ 5 个，`anchor` 让标签避开路径）；`bbox` 为 `null` 时按路径外扩 4° 自动取。不画中国省界时没有 DataV 边界：`notice` 可写 `""`，并删掉 `attribution` 里的 DataV/GeoAtlas 字样 |
| `cityPlan.city` | 城市 6 位代码（深圳 `440300`、北京 `110000`、上海 `310000`）；`highlight` 为要高亮的区名（写错会列出全部区名），`highlightNote` 为高亮说明 |
| `cityPlan.metro` | `network` 为 OSM 线网名的正则（如 `"深圳地铁"`、`"北京地铁"`；写错会列出本市所有线网名）；`routes` 为 `subway` / `light_rail` / `tram` / `monorail`；`only` 只画指定线路（如 `["1号线", "2号线"]`）。OSM 可能滞后于新线开通，发布前对照运营方线路图；`enabled: false` 不画地铁 |
| `space.target/endZoom/endPitch/endBearing` | 落点坐标、落地缩放（12–13.2；本镜影像取到 `imageryMaxZoom` 级，默认 13，更大只会变糊）、落地俯仰与方位 |
| `space.imageryMaxZoom` | 卫星影像下载到的最高级（默认 13；每加一级瓦片约多 4 倍） |
| `space.startZoom/startCenter/spin` | 开场地球的缩放（1.2–1.6 为整球）、开场中心（`null` 时取目标西侧 35°）、开场自转角度 |
| `space.stages[]` | 分段大字 `{ text, fromZoom, toZoom }`，按缩放级出现和消失，各段区间不要重叠 |
| `space.outline/labels[]` | `outline` 为落地城市的 6 位代码（发光边界）；`labels[].minZoom` 为标注出现的缩放级 |
| `rings.center/rings[]` | 圆心 `{ name, coord }`；距离圈 `{ km, label }`，2–4 个，最大圈决定画面范围（> 400 公里用 1:50m 陆地，> 1500 公里用 1:110m） |
| `rings.targets[]` | 周边城市 `{ name, coord }`，4–8 个；距离由脚本按大圆算出，不用手填。超出最大圈 1.25 倍会警告：要讲的城市更远时加大距离圈（如 300 / 600 / 900 公里），不要换掉要讲的城市 |
| `rings.basemap/highlight` | `"china"`：叠画面内各省的地级市界（DataV，须保留 `notice`）；其他值只画 Natural Earth 陆地（国外城市用）。`highlight` 为要高亮的行政区 6 位代码（如中心城市自身），`null` 不高亮 |
| `network.hub/nodes[]/stats[]` | 总部 `{ name, coord }`；全球节点 ≤ 12 个；`stats` 为左下的计数 `{ value, label }`，≤ 3 项。地球缓转，总部始终在正面，飞线按距离抬升 |
| `network.dotDegrees/sample` | 点阵间距（度，1–1.5；越小越密、取数越慢）；节点和数字不是真实数据时保持 `sample: true`（画面显示“示例数据”水印） |
| `dashboard.region/hub/targets[]` | 地图范围：`"100000"` 全国（带南海诸岛小图）或省代码（该省按地级市）；`hub` 为飞线起点，`targets` 为终点（≤ 10 个，必须在地图范围内，否则警告） |
| `dashboard.kpis[]` | 指标卡 `{ label, value, unit, decimals? }`，4 个最合适（横版 2×2，竖版一行 4 个），数字从 0 计数到终值 |
| `dashboard.bars/donut/trend` | 排行条 `{ title, unit, items: [{ name, value }] }`（≤ 6 项）；环形占比，同样结构（≤ 5 项，值为百分比或份额）；趋势折线 `{ title, unit, labels, values, decimals? }`（5–8 个点） |
| `dashboard.sample` | 指标不是真实统计时保持 `true`（画面显示“示例数据”水印）；换成真实数据、`attribution` 写明来源后才改 `false` |

不要改坏的部分：

- `src/lib/maplibre.ts`：地图只渲染一次（`preserveDrawingBuffer`、`fadeDuration: 0`、等 `idle`、本地 worker、不调用 `map.remove()`）。`TerrainFlyover` 和 `SpaceZoom` 逐帧移动相机，每帧都要等 `idle` 后才 `continueRender`。
- `scripts/lib/plan.mjs`：固定底板规划，保证 CSS 缩放始终 ≤ 1、不露边。报错 `exposes the plate edge` 时缩小推近幅度或拆成两个镜头。
- `src/lib/assets.ts` 的 `useFonts`：服务器通常没有中文字体，必须等内置字体加载完。
- `scripts/lib/zh-names.mjs`：中文国名的合规写法（中国台湾、中国香港、中国澳门）；Natural Earth 自带的 `NAME_ZH` 不合规，不要直接用。项目里要改某国显示名时，在 `scenes.config.json` 顶层加 `"names": { "ISO3": "名称" }`。
- `scripts/fetch-data.mjs` 里高程瓦片只做原始像素拷贝：terrarium 编码的瓦片一旦有损重编码，高程就全错。
- `src/lib/china.ts`：中国全图的主图范围、南海诸岛小图和九段线处理。中国全图不能去掉南海诸岛小图。`scripts/lib/china-names.mjs` 是行政区简称，取数匹配和画面标注共用。
- `scripts/lib/satellite.mjs`：所有年份重投影到同一个网格，划变时地物才对得齐；逐通道去雾后各年份色调才接近。不要改成直接下载 JPEG 缩略图。
- `scripts/lib/space.mjs`：`SpaceZoom` 的相机路径，取数（按每一帧的视野下载瓦片）和场景共用；改 `space` 配置或 `scene-list.json` 里它的时长后必须重跑 `npm run data -- space`，否则会出现黑块。`scripts/lib/layers.mjs` 对 `GeoLayers` 同理：改 `layers.camera`、`basemap` 或时长后重跑 `npm run data -- layers`。

## Blender 镜头

```bash
npm run data -- flyover blender          # 先准备航线、高程、影像，再生成 16 位高度图和 scene.json
BLENDER=/path/to/blender node scripts/blender-render.mjs --res=960x540 --frames=150-209   # 先看一小段（写到 out/blender-preview.mp4，不覆盖镜头素材）
BLENDER=/path/to/blender node scripts/blender-render.mjs               # 全片 1920×1080
BLENDER=/path/to/blender node scripts/blender-render.mjs --resume      # 中断后保留已完成的帧继续
npm run render -- BlenderFlyover-Landscape
```

- 需要 Blender 4.2 LTS 或更新版本（官网 Linux 便携包解压即用，不需要 GPU）。
- 相机路线、高度、俯仰与 `TerrainFlyover` 相同，两者可以互相替换或剪在一起。
- 输出 `public/geo/blender/flyover.mp4`，`BlenderFlyover` 从第 0 帧播放它；只渲了一段时成片就只有这一段。
- CPU 渲染很慢：默认 64 采样加降噪，全片 1080p 需要数小时，放后台跑；先用 `--res=960x540 --frames=…` 看一小段。采样不要往下调，低采样逐帧降噪会让山体纹理闪烁。

## 渲染环境

- 有 GPU：默认 `--gl=angle`。没有可用的 WebGL2 时，脚本自动改用软件渲染 `swangle`；也可以手动设 `REMOTION_GL=swangle`。远程无桌面 GPU 机的 Agent / Web UI 环境引导见技能根目录 `design-video.md` §9.3。
- 浏览器用 Remotion 自己下载的 chrome-headless-shell。若只能指定本机浏览器，指向 chrome-headless-shell；指向完整版 Chrome 时，软件渲染下地图镜头会慢十几倍。
- 软件渲染下 MapLibre 场景（第 2、3、4a 档）很慢：`TerrainPlate` 首帧约 1 分钟；`CityMassing` 每帧都重绘建筑高度，`TerrainFlyover`、`Landmark`、`SpaceZoom` 每帧都移动相机（`Landmark` 每帧约 10 秒），`ChinaExtrude` 每帧都改柱高，一条 10 秒成片可能要数十分钟。先用 `npm run still` 定稿再全片渲染。SVG 场景（第 1 档）和 `SatelliteCompare` 很快。
- `still` 和 `render` 同时开多个浏览器：`still` 把各张静帧分给各个浏览器；`render` 把每个视频切成若干段（每段至少 90 帧）分给各个浏览器渲染，最后无损拼接，再用 ffmpeg 混入 `film.json` 的音轨。浏览器个数默认取“核数 / 2”和“可用内存 / 2 GB”中较小的一个，`RENDER_WORKERS=3` 可改；每个浏览器只开一个标签页（同一浏览器的标签页共用一个 GPU 进程，多开不会更快）。
- 软件渲染下一个浏览器就能占满 8 个左右的核：`RouteMap`、`CityMassing` 这类计算密集的镜头并行后约快两成；`SpaceZoom` 这类逐帧等瓦片加载的镜头约快 4 倍。有 GPU 的机器每个浏览器占用少，并行收益更大。
- `still` 和 `render` 各自打包到 `build/<进程号>`，可以同时运行。

## 数据与许可

`npm run data` 写入 `public/geo/manifest.json`，逐项记录来源、日期、许可、署名。画面署名 = 各配置段的固定 `attribution` / `notice` + 取数后生成的动态 `credit`：天地图 / EOX 影像来源由取数结果生成，`flyover`、`landmark`、`blender`、`space` 与影像型 `layers` 会自动追加实际来源。换固定数据时一起改 `attribution`：单个镜头在左下；成片默认出版方 attribution 进片尾卡，notice 与免责说明留在地图镜头上（`film.json` 的 `credits`）。

| 数据 | 用于 | 许可 / 注意 |
| --- | --- | --- |
| Natural Earth（国家、标注点、河流、湖泊、陆地） | `choropleth` `globe` `bubble` `flow` `river` `rings` `network` `track`，`basemap` 不是 `china` 的 `density`，`outline` 为 `world` 的 `layers` | 公有领域。**默认国界不是面向中国大陆发布的合规底图**，涉及中国国界时按 `<geo-viz 目录>/references/cartography.md` 处理 |
| 世界银行 WDI API | `bubble` | CC BY 4.0，注明"世界银行" |
| HydroBASINS | `river` 流域面 | 允许商用，须署名 Lehner & Grill (2013) |
| 阿里云 DataV.GeoAtlas | `china` `chinaData` `cityPlan` `dashboard`；`basemap` 为 `"china"` 的 `density`；`basemap` 为 `"china"` 或设了 `highlight` 的 `rings`；`chinaProvinces` 为 true 的 `track`；设了 `outline` 的 `space`；`outline` 为 `"china"` / `"100000"` / 其它 6 位代码的 `layers` | 坐标为 GCJ-02，脚本已转 WGS-84；**不是标准地图**，只用于示意稿并在画面标注"示意图，非标准地图"；正式出版用自然资源部标准地图服务的底图 |
| OpenFreeMap 矢量瓦片 | `route`、`city`，`basemap` 为 `map` 的 `layers` | 只下载当前镜头范围，属于用户发起的小范围离线下载；不要批量自动抓取 |
| Mapterhorn 高程瓦片 | `terrain`、`flyover`、`landmark`、`blender`，`basemap` 为 `terrain` 的 `layers` | 按镜头范围下载；署名见 mapterhorn.com/attribution |
| EOX Sentinel-2 cloudless **2016** | `flyover`、`landmark`、`blender`、`space`，`basemap` 为 `imagery`/`terrain` 的 `layers` | CC BY 4.0，可商用须署名。**2018 年及以后的版本是 CC BY-NC-SA，不能商用**，不要换 URL 里的年份 |
| Astronomy Engine（npm 包，随工程安装） | `solar` 行星位置 | MIT 许可，按 VSOP87 理论离线计算，不联网 |
| OSRM 公共演示服务器 | `route` | 一次性路线计算；批量生产请自托管 |
| Sentinel-2 L2A（Element84 Earth Search，匿名） | `satellite`（2017 年起） | Copernicus 数据免费可商用，须注明“含修改的 Copernicus Sentinel 数据（年份）”，脚本自动生成来源行 |
| Landsat Collection 2 L2（Microsoft Planetary Computer，匿名令牌） | `satellite`（2016 年及以前） | USGS 公有领域，注明“Landsat 影像：USGS” |
| NASA Blue Marble（GIBS） | `space` 地球段；`card.visual: "globe"` 的片头/片尾卡（`earth`） | 公有领域，请求署名 NASA |
| GeoNames | `density`（`geonames`） | CC BY 4.0；人口来自不同年份的普查，只作示意，画面注明 |
| USGS 地震目录 | `density`（`usgs`） | 公有领域 |
| NOAA IBTrACS v04r01 | `track` | 公有领域；风速优先取中国气象局（2 分钟平均），没有时取 WMO 区域中心、再取美国机构（大西洋和东太平洋为国家飓风中心 NHC，其余海域为 JTWC，均为 1 分钟平均，数值偏大），取数时打印实际用的机构 |
| OpenStreetMap（Overpass API） | `cityPlan` 地铁、`layers` 的 `osm` 图层 | ODbL，署名“© OpenStreetMap contributors”；结果缓存在 `public/geo/cache/`，不要反复请求 |
