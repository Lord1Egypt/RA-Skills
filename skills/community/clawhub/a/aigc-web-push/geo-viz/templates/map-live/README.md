# map-live · 在线渲染

高德 Web 端按 `brief.json` 推镜。**交片相机唯一模型 = 关键帧时间轴**（线性 lerp + 原生 `setZoomAndCenter`）；预览与交片共用同一时间轴/`applyAt`，交片经 `__renderAt`（含瓦片 settle）截帧（`npm run record` → `raw/map-live.mp4`）。

两种写 brief 的方式：

| 方式 | brief | 说明 |
| --- | --- | --- |
| **关键帧时间轴**（通用） | `timeline[]`：`t` / `cam.center` / `cam.zoom` / 可选 `pitch`·`rotation`·`skin`·`holdSec` | 不绑死路线；区位、定点推拉、旁白 hold 都写这里 |
| **路线漫游**（生成器） | `from` / `to` + 可选 `shots` | 路径就绪后**烘焙成**同一套 timeline，再交给 `__renderAt` |

有明确叙事请自写 `timeline` 或 `shots`，勿照抄示例。总流程见 `../../references/map-live.md`。旁白/字幕用同级 `map-live-wrap`。

需要：`amapWebKey` + `amapSecurityJsCode`。有硬件加速时三维/楼块更好。

## 用法

```bash
mkdir -p <作品目录>/raw <作品目录>/audio
cp -r <geo-viz>/templates/map-live <作品目录>/map-live
cd <作品目录>/map-live
cp brief.example.json brief.json          # 或 brief.timeline.example.json
cp credentials.example.json credentials.json
# 编辑 brief；填入 Web 端 Key + 安全密钥
npm run check
npm run doctor   # 可选
npm run serve    # 终端 1
npm run record   # 终端 2 → ../raw/map-live.mp4
```

预览：`http://127.0.0.1:8765/?clean=1`（锁皮肤 `?skin=building3d`）。正式底片用 `npm run record`（`?clean=1&nopreview=1`，不跑预览 rAF）；录制同时写 `../raw/map-live-record.json`，其中皮肤时间轴供 wrap 的 `grade.applyToSkins` 精确分段，不要删除。

`npm run serve` 默认只绑 `127.0.0.1`。可选：`amapWebServiceKey` 仅供 Node prepare 预取路径/途经点，**不会**写入浏览器 runtime。

## 一句话 → brief

| 用户说 | brief |
| --- | --- |
| 从 A 到 B | `from` / `to`，`pace: "normal"`（→ 烘焙 timeline） |
| 定点推镜 / 区位 / 旁白 hold | `timeline` 关键帧（见 `brief.timeline.example.json`） |
| 慢讲 | `pace: "slow"` 或拉大关键帧 `t` / `holdSec` |
| 两分钟 | `"durationSec": 120` |
| 预览 | `pace: "fast"`, `"preview": true` |
| 卫星 / 楼块 / 街景感 | `skin`: `satellite` / `building3d` / `street` |
| 暗色片 / 配色跟主题 | `"theme": "dark"` 或 `"darkblue"`（也可用 `mapStyle`） |
| 必须上北下南 | `"headingMode": "north"`；默认 `auto` |
| 步行 / 骑行 | `"travelMode": "walking"` / `"riding"`（仅路线模式） |
| 路况 | `"traffic": true` |
| 卫星图要路网注记 | `"roadNet": true`（默认关闭） |
| 矢量底图要 POI | `"poi": true`（默认关闭） |
| 途经点 | `"stops": [{ "name": "…", "address": "…" }]` |
| 字小 | 提高关键帧 / 分镜 zoom，不要改画幅 |

质量：`npm run check`；细节见 [`../../references/map-live.md`](../../references/map-live.md)。
