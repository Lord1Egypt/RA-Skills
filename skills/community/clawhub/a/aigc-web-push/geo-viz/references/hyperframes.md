# HyperFrames

硬约束：渲染时不联网、seek 可复现、资源都在 `assets/`。地图表达规则（`cartography.md`）与数据来源（`data.md`）与 Remotion 相同。

## 选哪种做法

| 片子在讲什么 | 怎么做 |
| --- | --- |
| **主叙事**是真实地点、真线网、地形、地球、城市区位、天体（整段地理片） | 用下面的起步工程：`film.json` → Remotion 镜头 → 导出到 HyperFrames；不要只用轮廓 + 手绘线网冒充真地图 |
| 整片主线不是地理，但个别分镜需要「地图 + 指标 / 区位 / 真线网」 | `film.json` 只写这几镜（如单独一镜 `DataDashboard`），导出进 HyperFrames，与其它镜头剪在一起 |
| 只要一张平面底图钉几个点、画一条线，整段不是地理片 | 用「预烘焙底图」；默认 OpenFreeMap / GIBS，不要默认 Esri |
| 主叙事是概念、原理、比喻；只要 KPI/柱状/环形等图表，不需要真地图画面 | 不加载本技能；用 HyperFrames 示意 / 图表即可 |

删掉所有地图类镜头后片子还讲得通 → 只写几镜；讲不通 → 整段地理片。同一说法可能指不同领域时，先在 `VISUAL_SPEC` 写清主叙事与哪些分镜需要地理画面，再选上表一行。

## 地理镜头（整段或只写几镜）

地图画面用起步工程渲染（24 个镜头与转场）。`film.json` 可写整段，也可只写需要的几镜。HyperFrames 工程只负责剪辑、转场、旁白、字幕、配乐，不手写地图。

```bash
# 1. 引擎放在工作区外的持久目录（node_modules 几百 MB，不能进任务包），每个任务一份工程；瓦片等上游件走 $HOME/.cache/geo-viz
ENGINE=$HOME/geo-engines/<任务名>
mkdir -p "$(dirname "$ENGINE")" && cp -r <geo-viz 目录>/templates/remotion-geo-starter "$ENGINE" && cd "$ENGINE" && npm install
# 2. 照模板 README 写 film.json、改 scenes.config.json 里用到的节
npm run data -- film
BLENDER=<路径> node scripts/blender-render.mjs   # 只在片中有 BlenderFlyover 时
npm run still -- Film-Landscape          # 竖版 Film-Portrait；逐张看 out/stills/，不合格就改配置重来
# 定稿后把成品音轨放进 public/audio/，在 film.json 写 audio
# 3. 生成到 HyperFrames 工作区（已有空白示例 index.html 时直接替换）
node scripts/hyperframes.mjs <工作区目录>                     # 竖版加 --format=Portrait
cd <工作区目录> && npm run check -- --json && npm run render -- -q delivery   # 工作区自带的脚本，版本与 init 时一致；delivery 是最高画质档
```

- 浏览器用 Remotion 和 HyperFrames 各自下载的 chrome-headless-shell，不要把 `REMOTION_BROWSER_EXECUTABLE` 或 `HYPERFRAMES_BROWSER_PATH` 指向完整版 Chrome：软件 WebGL 下完整版 Chrome 渲染地图镜头慢十几倍，HyperFrames 的着色器转场还会变成硬切。没有 GPU 时脚本自动改用软件 WebGL，不用设 `REMOTION_GL`；这时三维镜头（`SpaceZoom`、`CityMassing`、`TerrainFlyover` 等）每个要渲染几分钟到一小时，命令要在后台跑、留足超时。
- `hyperframes render` 需要完整的 `ffmpeg`/`ffprobe`。
- 声音：`film.json` 的 `audio`（覆盖全片的成品音轨）会拷到 `assets/geo/` 并生成 `<audio id="film-audio">`，带 1.5 秒淡出。没写 `audio` 时，片长超过 15 秒 `check` 会报 `film_silent`。
- 音效：`film.json` 的 `sfx` 事件逐条生成原生 `<audio id="sfx-N">` 定时片段（`data-start` 片头绝对秒、`data-volume` 与 ffmpeg 混音同值），素材拷进 `assets/geo/`。音效尾部越过片尾会被 HyperFrames `lint` 报 `clip_ends_past_root_duration` 并截断——动作点别压在最末尾。进了 HyperFrames 之后，加旁白、配乐、补音效、混音（闪避、carve、自动化包络）都用 HyperFrames 自己的 media-use 体系（Openverse 检索 + 内置 21 条音效库；CC BY 素材要随片署名），与 geo 侧的 sfx 素材互不复用、也不冲突：geo 的 `sfx` 管"导出前已在片里的动作点"，media-use 管"导出后新加的"。
- 生成结果：`assets/geo/*.mp4`（每镜一个）、`compositions/shot-NN.html`（每镜一个子合成，转场是镜头外层 `div` 上的 GSAP `fromTo`）、`index.html`（按 `film.json` 的时间排好）、`assets/gsap.min.js`。镜头画面里已有标题、图例；成片默认把出版方 `attribution` 放在片尾卡（`credits: "end"`），`notice` 与 attribution 里的免责说明仍留在该地图镜头上；只有 `"credits": "shots"` 或单个镜头出片时才在左下显示完整来源行；示例数字未换成真数据时仍有“示例数据”角标。
- `film.json` 用了着色器转场（`cinematic-zoom`、`whip-pan` 等）时，还会生成 `assets/hyper-shader.min.js`，`index.html` 里的镜头按着色器转场分成几个 `.scene` 组，由一次 `HyperShader.init` 串起来；组内镜头之间仍是 GSAP 转场。不要再手动调用 `HyperShader.init` 或另加 `.scene`，要换转场就改 `film.json` 后重新生成。
- 之后照 HyperFrames 的写法往 `index.html` 加字幕和 registry 组件（音轨放进 `film.json` 的 `audio`，不要另加一条重复的配乐）；字幕不压镜头里的图例、信息卡，也不压片尾卡的来源块或左下来源行，逐镜在静帧上确认位置；`assets/geo/manifest.json` 是各镜头数据的来源记录，随工程交付；根的 `data-duration` 是成片长度；旁白比画面长时，在 `film.json` 加卡片或调大卡片的 `seconds`、增加镜头后重新生成，不要只改 `data-duration`（镜头放完后画面会空）。
- 改镜头内容：回引擎改配置 → `npm run data -- <节>` → 重新运行 `hyperframes.mjs`。只改了 `film.json` 的标题、转场或镜头顺序时可以加 `--reuse`，复用没变的镜头；重跑过 `npm run data`、`blender-render.mjs`，或改过场景代码时不要加。
- 脚本只覆盖空白示例和它生成后没被改过的 `index.html`。在 `index.html` 里加过字幕、组件后再重新生成会报错：先留副本，加 `--force` 重新生成，再把这些内容加回去。
- 选镜头、写 `film.json`、转场用法见模板 README；镜头菜单与选型见 `SKILL.md`（按提示词挑选，非固定片单）。

## 只要一张平面底图时：预烘焙底图

整段地理片优先走上一节的起步工程。镜头只是“在真实底图上标几个点、画一条线”，而且要在 HyperFrames 里逐帧手写叠层时，也可以只烘焙底图：

1. 读 HyperFrames 技能里的地图说明，找到 `bake-basemap` 脚本（位于该技能的 `scripts/` 目录）。
2. 把底图烘焙成 `assets/<name>.mp4` 和 `<name>-coords.json`；烘焙后逐帧检查无缺瓦再保留。
3. 播放烘焙好的底图；边界、路线、标签用 SVG 按坐标叠加；相机移动只在已烘焙的范围内。
4. 画面署名，必要时加 `data-layout-ignore`。

```bash
node <hyperframes 技能目录>/scripts/bake-basemap.mjs --help    # 先看当前脚本支持哪些 STYLE
NAME=route-a STYLE=<样式> CENTER="116.4,39.9" ZSTART=3 ZEND=10 \
  FPS=30 DUR=6 HOLD=0.55 OUT=./assets \
  node <hyperframes 技能目录>/scripts/bake-basemap.mjs
```

- `STYLE` 的取值以该脚本的 `--help` 为准，不同版本不一样。名字相同不代表来源相同：有的版本 `dark` / `light` 是 Carto 栅格，`satellite` 是 Esri 影像。
- 优先用免 Key 的来源：脚本支持时用 OpenFreeMap 样式（如 `liberty`、`positron`）或 NASA GIBS；也可以传自托管或免 Key 的 `{z}/{x}/{y}` 栅格模板地址，批量生产用自托管。
- **默认不要用 Esri / Carto。** `STYLE=satellite` 等常指向 Esri，有商用与额度限制；仅在用户明确需要或免 Key 源确实不够用时才选，并核对条款、在画面署名。日常默认：OpenFreeMap 或 GIBS。
- 一次烘焙一条，烘焙结果纳入项目。

## 现成组件（HyperFrames Registry）

Registry 里的地图组件和起步工程分工不同，按需求选一边，不要同一个画面两边各做一遍：

| 需求 | 用 |
| --- | --- |
| 中国、世界、地球、城市、地形、卫星、台风、地标、太阳系等（起步工程的 24 个镜头） | 起步工程 |
| 美国各州数据（填色、六边形格、城市气泡、城市间飞线） | `us-map`、`us-map-hex`、`us-map-bubble`、`us-map-flow` |
| 西班牙各自治区填色 | `spain-map` |
| 插画式示意：一张现成地图图片上飞机飞过、红圈圈注（不讲数据） | `nyc-paris-flight`、`north-korea-locked-down`（底图是组件自带的 PNG，换地点要换图） |

`world-map` 与起步工程的 `Choropleth` 重叠，用 `Choropleth`。`bar-chart-race`、`data-chart` 是不带地图的图表，可与地理镜头并用。`npx hyperframes add <名字>` 会把组件 HTML 装进项目，可以直接改，但当前版本不能原样交付：

| 问题（`world-map`、`us-map`） | 改法 |
| --- | --- |
| 渲染时从 jsDelivr 拉 d3、topojson-client、GSAP 和地图几何（`world-atlas`、`us-atlas`），从 Google Fonts 拉 Inter | 下载到 `assets/` 改本地引用 |
| 数据是写死的示例数字 | 换成有出处的数据并写来源 |
| 颜色线性映射、不分级，图例只有“低/高” | 按 `cartography.md` §4 分级，图例写数值和单位 |
| 只有英文 Inter 字体 | 打包中文字体并等待加载 |
| `world-map` 带鼠标悬停提示 | 视频里删掉 |
| `world-map` 的国界来自 Natural Earth 默认版本 | 面向中国大陆发布按 `cartography.md` §10 处理 |
