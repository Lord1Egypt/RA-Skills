# 在线渲染

真地图推镜：快；需要 Web 端 Key + 安全密钥；有显卡三维更好，没显卡掉平面仍可出。实现见 `templates/map-live/`、`templates/map-live-wrap/`（高德 JS API 2.0）。

## 高德在线推镜（原生 canvas / 关键帧时间轴，锁定）

**相机唯一模型 = 关键帧时间轴。** 每帧 `camAt(t)` 线性 lerp → 原生 `setZoomAndCenter`（经 `applyAt`）。预览与交片共用同一时间轴；交片另经 `__renderAt` 做瓦片 settle 再截帧。

| brief 写法 | 作用 |
| --- | --- |
| `timeline[]` | 直接写关键帧：`{ t, cam:{ center, zoom, pitch?, rotation? }, skin?, holdSec? }` |
| `from` / `to` + `shots` | **生成器**：路径就绪后烘焙成同一套 timeline，再交给 `__renderAt` |

**录制底座：** 高德 JS API 原生 canvas；`npm run record` → `__renderAt(t)` → CDP 截图 → `raw/map-live.mp4`。

硬条件：加载 AMap 前 `forceWebGL` + `forceWebGLBaseRender`；`zoomEnable: true`；钉点用 `AMap.Marker`；平面优先 `TileLayer`。可接受原生 LOD 换层与短暂 settle；不要用缓动曲线磨时长（旁白更长就 `holdSec` / 同机位关键帧）。

页面接口：`__renderAt(t)`、`__extraSettle(ms)`、`__getDuration()`、`__pushReady` / `__pushError`、`__baseRender`。`baseRender === "d"` 须报错退出。

出门 QA（`qa/report-*.json` 或 `raw/map-live-record.json` 的 summary）：

| 字段 | 要求 |
| --- | --- |
| `baseRender` | `w` |
| `zoomMismatchFrames` | `0`（与时间轴偏差 >0.02） |
| `duplicateFramesWhileCameraMoving` | `0` |
| `freezeFrameUsed` | `false`（不得用冻帧顶替运镜；叙事停顿用 `holdSec`） |

## 与主技能的关系

`aigc-web-push` 本身通用：文章、贴图、产品动效、口播、自由视觉成片都不依赖本路径。  
**仅当主叙事需要真高德底图推镜（路线漫游 / 区位定点 / 城区楼块）**时启用；旁白顺带提地名、概念示意、普通 KPI → 不启用在线渲染。

## 为何只定高德（不通用多厂商）

为降低配置与踩坑面，在线渲染**只接高德 JS API 2.0**。能力对照（选型参考）：

| 能力 | 高德 | 百度 | 腾讯 | 天地图 |
| --- | --- | --- | --- | --- |
| 浏览器底图 | ✓ | ✓ | ✓ | ✓ |
| 驾车/路径（服务端） | ✓ 最稳 | ✓（服务端 AK） | 常撞日配额 | 非强项 |
| 卫星 | ✓ | ✓ | ✓ | ✓ 影像瓦片 |
| 楼块 2.5D / 俯仰漫游 | ✓ 最稳 | 一般 | 一般 | ✗ 无此楼块漫游 |
| **真 360° 全景街景** | ✗ API 无 | △ 产品有，须**单独开通全景权限**；未开通会弹「申请全景地图服务使用权限」 | △ `getPano` 能吸附 svid，但 V2 街景查看器常空白，不适合出片 | ✗ 无街景 API |

结论：真地图沿路线 → **高德**；真全景 → 仅百度在文档上最完整，但通常要**单独开通全景高级服务**；腾讯街景接口半通、画面不可靠。暂不把多厂商/全景并进默认流水线，避免用户踩开通与配额坑。

## 选用（提示词 + Key；用户点名优先）

| 条件 | 走哪条 |
| --- | --- |
| 无 Key | **本地**（默认） |
| 仅 Web 服务 Key | **本地** + 高德算路（Remotion）；在线工程若启用则 prepare 还可地理编码 |
| Web 端 Key + 安全密钥，且提示词要真高德推镜（路线 / 关键帧时间轴 / 楼块） | **在线**（本路径） |
| 有 Web 端 Key，但主题是多镜区位/数据/山河等 | **本地**（不必有 Key 就上在线） |
| 两套都有 | 看提示词要不要真高德导航画面 |

非地理主叙事：不用本路径。总判定见 `geo-viz/SKILL.md`「智能判定」。

## 画面与底图

| `shots[].mode` | 含义 |
| --- | --- |
| `overview` | 平面全景 |
| `approach` | 推进 |
| `street3d` | 贴地沿路线（街景感主段） |
| `wide` | 拉开 |

| `shots[].skin` | 含义 |
| --- | --- |
| `plane` | 矢量路网平面 |
| `satellite` | 卫星影像（俯视；默认无路网注记） |
| `satellite3d` | 卫星影像 + 俯仰（默认无路网注记） |
| `building3d` | 路网 + 楼块 2.5D |
| `street` | **街景感 2.5D**（更近更高俯仰 + Buildings 楼块层） |

未写 `shots`（路线模式）时的技术默认：`plane → satellite → street → satellite3d`（**仅缺省脚手架，不是题材片单**）。定点/区位片请写 `timeline`，见 `brief.timeline.example.json`。页面可手动切底图；`?clean=1` 隐藏控件。

## 清晰度与平缓度（参数 → 效果 → 自检）

### 参数怎么传

| brief 字段 | 作用 | 进 runtime |
| --- | --- | --- |
| `timeline[]` | **通用相机**：关键帧 `t` / `cam` / `skin` / `holdSec` | `timeline` |
| `theme` / `mapStyle` | 矢量底图配色（跟片主题） | `theme`, `mapStyle` |
| `from` / `to` + `shots` | 路线生成器 → 烘焙 timeline | `path` + 浏览器内烘焙 |
| `shots[].skin` | 路线模式下平面/卫星/楼块/街景感切换 | `shots` |
| `travelMode` / `traffic` / `stops` | 出行、路况、途经标注 | 同名 |
| `headingMode` | 北朝上 / 沿路线转向（烘焙时写入 rotation） | `headingMode` |
| `smooth` | **仅路线→时间轴烘焙**的 edge / pathSmooth / lookAhead；显式 timeline 与交片插值无关 | `smooth.{edge,pathSmooth,lookAhead}` |
| `recWidth` / `recHeight` | 录制视口 + wrap 对齐（`record` 默认读 runtime.clarity；可用 `W`/`H` 覆盖） | `clarity.*` |
| `mapMode` | 开场默认皮肤（不永久锁；之后跟 `timeline`/`shots` 的 skin；`?skin=` 才锁） | `mapMode` |
| （未写 `shots`） | 路线模式省略时用内置四段（非推荐叙事） | `shots` |
| `pace` / `durationSec` | 节奏与时长 | `durationSec` |

`npm run check`（及 `serve` 内的 prepare）会打印 **quality** 报告：风格链路、预览 URL、分镜秒数、自检清单。

### 清晰度怎么衡量

| 项 | 合格标准 |
| --- | --- |
| 打开方式 | `?clean=1`；正式底片 `npm run record`（固定视口，默认 1920×1080） |
| 分辨率 | 交片默认读 brief `recWidth`/`recHeight`（缺省 1920×1080）；`W`/`H` 可覆盖；wrap 同尺寸对齐 |
| 字偏小 | 调 `shots` 提高 zoom / 多用 `street3d` |
| 显卡 | 有硬件加速 → 三维/楼块；无加速 → 平面（仍须 `forceWebGL`，否则 `baseRender=d` 直接失败） |
| 正式录制 | `npm run serve` + `npm run record`（见下） |

### 录制（唯一交片方式）

**录制介质**：逐帧 `window.__renderAt(t)`（原生 `setZoomAndCenter`）→ CDP `Page.captureScreenshot` → ffmpeg 拼 `raw/map-live.mp4`。  
**自动化**：先 `npm run serve`，再 `npm run record`（默认调试口 9333；可用 `CDP_PORT`/`PORT`/`MAP_URL`/`CHROME`/`FPS`/`W`/`H`）。

```bash
npm run serve          # 终端 1（默认只绑 127.0.0.1）
npm run record         # 终端 2 → ../raw/map-live.mp4 + qa summary
```

预览：`?clean=1`；锁皮肤 `?skin=building3d`。正式底片：`npm run record`（默认 URL `?clean=1&nopreview=1`，固定视口）。

### 平缓度怎么衡量

| 项 | 合格标准 |
| --- | --- |
| 交片/预览 | 同一套关键帧时间轴 + `__renderAt`；线性 lerp；立即 `setZoomAndCenter`；无冻跳 |
| 单段时长 | 路线 `shots` 每镜 ≥ 3s（check **报错**）；timeline 用 `t`/`holdSec` 控旁白停顿 |
| 皮肤切换 | 切卫星/楼块时不闪黑（可点按钮预览） |
| `smooth=*` | **只影响路线→timeline 烘焙**；显式 timeline 与交片插值无关 |
| 目视 | 交片抽帧验收；北朝上段不乱转 |

### 自检步骤（每次出底片）

1. `npm run check`（看 quality 段无 failed）→ 可选 `npm run doctor`  
2. 预览确认皮肤/朝向；按本片叙事选 skin，勿照抄默认四段  
3. `npm run record` 出底片，看 summary QA  
4. wrap `check`（ffprobe）→ 成片

## 流程

```text
map-live：npm run serve + npm run record（__renderAt 逐帧）→ raw/map-live.mp4
TTS / 配乐（design-video §5 / §7）→ audio/
map-live-wrap → out/<主题>.mp4
```

底片阶段不配音；旁白与字幕在 wrap 完成。

## 配色、朝向与出行

| 字段 | 含义 |
| --- | --- |
| `theme` | 底图配色主题，尽量与成片主题一致：`normal` / `fresh` / `whitesmoke` / `grey` / `dark` / `darkblue` / `blue` / `macaron` / `wine` |
| `mapStyle` | 直接写高德样式 URL（优先于 `theme`），如 `amap://styles/darkblue` |
| `headingMode` | 地图朝向：`north` 始终上北下南左西右东；`follow` 全程沿路线转向；`auto`（默认）全景/拉开北朝上，仅 `street3d` 贴地段沿路线转 |
| `travelMode` | 路径：`driving`（默认）/ `walking` / `riding` |
| `traffic` | `true` 时叠加实时路况层 |
| `roadNet` | `true` 时卫星图叠加高德路网注记；默认关闭，避免导航录屏味 |
| `poi` | `true` 时矢量底图显示 POI；默认关闭 |
| `stops` | 途经标注：`[{ "name": "小吃店", "address": "…" }]` 或带 `lngLat` |

说明：卫星底图不受 `theme` 矢量配色影响；矢量平面 / 楼块段会跟主题色。讲解、区位类片子优先 `headingMode: "north"`，避免观众迷失方位。

高德卫星在不少区域会显绿，`theme` / `mapStyle` 对它无效。卫星段交付时用 `map-live-wrap` 的 `grade`（或同等成片层）统一调色，方向与验收见 `cartography.md` §6。底片混有矢量 / 楼块段时，用 `applyToSkins` 跟随录制侧车的皮肤时间轴（或手工 `startSec` / `endSec`）只校正卫星段；矢量 / 楼块段使用各自适配的调色参数。底片内的路线 / 钉点会随底片一起被调色，以其仍清晰可辨为强度上限，wrap 阶段新加字幕 / 标记必须在调色层之上。调色在 wrap 成片层完成；地图页面不做覆盖式调色。无 Web 端 Key + 安全密钥时走本地渲染；调色流程不依赖高德 Key。

## 高德 JS API 接驳对照（不是全部都接）

在线渲染只接**出片画面需要**的能力；交互控件、大数据图层、公交检索等不接，避免拖慢出片与配额。

| 类别 | 已接 | 说明 |
| --- | --- | --- |
| Map 3D / pitch / rotation | ✓ | 沿路线镜头 |
| mapStyle 主题色 | ✓ | `theme` / `mapStyle` |
| TileLayer 矢量 | ✓ | `plane` |
| Satellite（可选 RoadNet） | ✓ | `satellite` / `satellite3d`；`roadNet: true` 才叠路网注记 |
| Buildings 楼块 | ✓ | `building3d` / `street` |
| Traffic 路况 | ✓ | `traffic: true` 或页面「路况」 |
| Polyline + Marker | ✓ | 路线、起终点、移动点、`stops` |
| Driving / Walking / Riding | ✓ | `travelMode` |
| Web 服务地理编码 + 路径预取 | ✓ | prepare（Web 服务 Key；驾车 `stops`→waypoints） |
| 指北针 HUD | ✓ | 预览用；`?clean=1` 隐藏 |
| 纯净出片出口 | ✓ | clean 时浮层「显示控件」，避免控件全藏无法退出 |
| 手动锁皮肤 | ✓ | 点皮肤或 `?skin=` 只锁定底图皮肤；center/zoom/pitch 仍跟时间轴 |
| PlaceSearch / Autocomplete | ✗ 不接 | 交互选点；用 brief 写死地址 |
| Geocoder（浏览器） | ✗ 不接 | 已用 Web 服务预取 |
| Transfer / Truck / 公交站线 | ✗ 不接 | 叙事少见；要做则走本地渲染或另开 brief |
| DistrictLayer / 行政区面 | ✗ 不接 | 本地渲染更合适 |
| IndoorMap 室内 | ✗ 不接 | 场景窄 |
| Heatmap / MassMarks / Cluster | ✗ 不接 | 数据可视化 → 本地渲染 |
| HawkEye / ToolBar / Scale / MapType | ✗ 不接 | 出片杂质；`?clean=1` 也不要 |
| InfoWindow / 右键菜单 | ✗ 不接 | 交互 |
| Weather | ✗ 不接 | 可旁白说，不必上图 |
| 全景 StreetView | ✗ 无此 API | 见上文厂商对比 |
| MoveAlong 轨迹动画 | ✗ 不接 | 交片用关键帧时间轴 + `__renderAt` 逐帧确定性渲染 |

原则：**能写进 brief、自动漫游、干净出片的才接**；点选、搜索框、控件条一律不接。

## 凭证

作品 `credentials.json`（gitignore，仓库只留 example）：

| 字段 | 用途 |
| --- | --- |
| `amapWebKey` + `amapSecurityJsCode` | 在线渲染（JS API）；写入浏览器 `runtime/config.js` |
| `amapWebServiceKey` | **仅** Node：`map-live` prepare 预取 / Remotion `npm run data` 算路；**禁止**写入 `runtime/config.js` |
| `tiandituTk` | **仅** Node：Remotion `npm run data` 取中国高清卫星瓦片（与 DEM 天然对齐；海外 418 时自动回退 EOX）；与高德 Key 互补——高德管在线推镜/楼块/算路，天地图管本地渲染的国内高清影像 |

`npm run serve` **默认只监听 `127.0.0.1`**（避免 Web Key 暴露到局域网）；需要外网访问时设 `HOST=0.0.0.0`。

## 节奏

| `pace` | 秒/公里 | 用途 |
| --- | --- | --- |
| `slow` | 25 | 讲解 |
| `normal` | 12 | 默认 |
| `fast` | 5 | 预览（须 `preview: true`） |

时长跟用户/`pace`：显式 `durationSec` 可覆盖默认推算，但 **不得低于** `max(60, round(km × 秒/公里))`（check 报错）；超过 `km × 40` 警告；单段 `shots` ≥ 3 秒。分镜「偏赶」警告只是建议，**禁止**为消警告而违背用户时长。

## 包装

`wrap.json`：`video`、`videoDurationSec`、旁白/配乐路径、`captions`、`markers`、可选片头片尾与 `grade`。

`npm run check` → `npm run render` → 拷贝到 `out/<主题>.mp4`。字幕与标记相对底片时间轴。

## 验收

`map-live` 与 `map-live-wrap` 的 `npm run check` 通过；底片无 HUD；终稿旁白/字幕/配乐符合 `design-video` 与 `checklist.md`「在线渲染」。录制 summary：`baseRender=w`、`zoomMismatchFrames=0`、`duplicateFramesWhileCameraMoving=0`、`freezeFrameUsed=false`。

## 技能可粘贴段

```text
高德在线交片规则：
1. 相机唯一模型 = 关键帧时间轴；预览与交片同一 applyAt；交片经 __renderAt(+settle) 截帧。
2. 只用原生 setZoomAndCenter；record 逐帧截图。路线漫游只是 timeline 的一种生成方式。
3. 加载 AMap 前 forceWebGL + forceWebGLBaseRender；zoomEnable=true。
4. zoom/center 对时间线性插值；旁白更长用 holdSec / 同机位关键帧，不要缓动曲线磨时间。
5. 钉点用 AMap.Marker；平面优先 TileLayer。
6. QA：baseRender=w、zoomMismatch=0、动镜无冻帧。
7. 有明确叙事就自写 timeline 或 shots；不要照抄默认四段片单。
```
