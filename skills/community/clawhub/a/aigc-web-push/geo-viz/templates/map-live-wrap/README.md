# map-live-wrap · 在线渲染包装

把 `map-live` 的地图底片叠片头/片尾、字幕、到站标记、旁白与配乐，导出终稿。旁白制作遵循主技能 `design-video.md` §5 / §7。

## 作品目录约定

```text
works/<日期>-<主题>/
  raw/map-live.mp4      # 地图底片（无 HUD）
  audio/narration.mp3   # TTS 旁白母版
  audio/music.mp3       # 可选配乐
  map-live/             # 在线渲染工程
  map-live-wrap/        # 本包装工程
  out/<主题>.mp4        # 终稿
```

## 用法

```bash
cp -r <geo-viz>/templates/map-live-wrap <作品目录>/map-live-wrap
cd <作品目录>/map-live-wrap
cp wrap.example.json wrap.json
# 改 videoDurationSec、captions、markers；旁白/配乐路径
npm install
npm run check
npm run render
cp out/wrap.mp4 ../out/<主题>.mp4
```

`npm run prepare-public` 会把底片/音频拷进 `public/`（已 gitignore）。`videoDurationSec` 必须与底片真实时长一致（可用播放器或 `ffprobe` 读取后写入）。

## 卫星底片调色（可选）

`wrap.json` 可写 `grade` 校正底片：`saturate` / `brightness` / `contrast`（CSS 倍率）、`hueRotateDeg`、以及 `tintColor` + `tintOpacity` + `tintBlendMode`（`normal` / `multiply` / `screen` / `overlay` / `soft-light`）。`grade` 写对象时作用于整段底片；对象里加 `applyToSkins`（如卫星段用 `["satellite", "satellite3d"]`）时按录制侧车 `map-live-record.json` 的皮肤时间轴自动只作用于这些镜头。需要手工控制时可把 `grade` 写成数组，每段带 `startSec` / `endSec`。参数按本片代表帧试色确定；矢量 / 楼块段使用各自适配的调色参数。调色只作用于底片：wrap 新加的字幕与标记在调色层之上；底片里已经烘焙进去的路线 / 钉点会随底片一起被调色，以其仍清晰可辨为强度上限。详见 `../../references/cartography.md` §6。

## 中文字体

缺中文字体的环境请先装 `fonts-noto-cjk`（或文泉驿等），否则片头/字幕会变成方框。
