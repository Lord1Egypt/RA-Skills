---
name: video-mux-chinese-audio
description: 使用 ffmpeg 把已有的中文音频（如 chinese.mp3）作为第二条音轨混入英文视频 MP4，生成同时包含英文原声与中文配音双音轨的 output.mp4。当用户提供视频文件和中文音频并要求「加入中文音轨」「双音轨」「中英双语」「mux」「合并音频」时使用本技能。
agent_created: true
---

# 视频混入中文双音轨

## Overview

把一个已存在的中文配音音频文件（MP3/M4A/WAV 等）混入英文视频，输出保留**视频流 + 英文原声音流 + 中文音流**的 MP4。视频不重新编码，仅封装与音频编码，速度快、画质无损。

## 何时使用

- 用户提供 `input.mp4`（英文视频）与 `chinese.mp3`（中文配音），要求生成带中英双音轨的 `output.mp4`。
- 用户要求「给视频加中文音轨」「中英双语视频」「把中文音频合并进视频」「保留原声并新增配音」。
- 不适用于：需要从英文视频翻译/生成中文语音（那是配音类技能）；本技能只处理**已有**的音频文件。

## 工作流程

### 1. 定位 ffmpeg

优先使用用户提供的本地二进制，其次使用系统 PATH：

```bash
# Windows（PowerShell / Git Bash 中均可用）
FFMPEG="./ffmpeg.exe"          # 工作区自带 ffmpeg.exe 时
# 否则
FFMPEG="ffmpeg"
```

执行 `$FFMPEG -version` 确认可用。若本地存在 `ffprobe.exe`，可用它精确读取流信息；否则用 `$FFMPEG -hide_banner -i <file>` 的输出（会打印流信息后报错退出，属正常现象）。

### 2. 检查输入流

```bash
"$FFMPEG" -hide_banner -i input.mp4 2>&1
"$FFMPEG" -hide_banner -i chinese.mp3 2>&1
```

记录：视频流数量、原音频流数量与语言、时长、采样率/声道。典型情况：

- `input.mp4`: `Stream #0:0 Video: h264`, `Stream #0:1 Audio: aac, 44100 Hz, stereo`（英文原声）
- `chinese.mp3`: `Stream #0:0 Audio: mp3, 24000 Hz, mono`

### 3. 混入双音轨（核心命令）

```bash
"$FFMPEG" -hide_banner -y \
  -i input.mp4 \
  -i chinese.mp3 \
  -map 0:v:0 \
  -map 0:a:0 \
  -map 1:a:0 \
  -c:v copy \
  -c:a aac -b:a 192k -ar 44100 -ac 2 \
  -metadata:s:a:0 language=eng -metadata:s:a:0 title=English -metadata:s:a:0 handler_name=English \
  -metadata:s:a:1 language=chi -metadata:s:a:1 title=中文 -metadata:s:a:1 handler_name=中文 \
  -movflags +faststart \
  output.mp4
```

要点说明（不要随意省略）：

| 参数 | 作用 |
|---|---|
| `-map 0:v:0` | 保留原视频流 |
| `-map 0:a:0` | 保留原英文音轨 |
| `-map 1:a:0` | 加入中文音轨（第二个输入文件的第一条音频流） |
| `-c:v copy` | 视频直接复制，不重编码，画质无损且快 |
| `-c:a aac` | MP4 容器统一用 AAC；MP3 直接 copy 进 MP4 兼容性差 |
| `-ar 44100 -ac 2` | 统一采样率与声道（中文常为 24 kHz 单声道） |
| `-metadata:s:a:N language/title/handler_name` | 标记语言与轨道名，播放器可切换/显示「English / 中文」（MP4 中需写 `handler_name` 才能显示轨道名） |
| `-movflags +faststart` | moov 前置，便于在线播放 |
| `-y` | 覆盖已存在的输出文件；若不想覆盖则去掉 |

> 音流编号：输出中 `a:0` 是英文、`a:1` 是中文，元数据必须按此顺序写。

可选：指定默认音轨（例如默认英文）：

```bash
-disposition:a:0 default -disposition:a:1 0
```

可选：保留英文原声音轨不重编码（更高质量），仅编码中文音轨：

```bash
-c:v copy -c:a:0 copy -c:a:1 aac -b:a:1 192k -ar:a:1 44100 -ac:a:1 2
```

### 4. 验证结果

```bash
"$FFMPEG" -hide_banner -i output.mp4 2>&1
```

确认输出含 3 条流：

```
Stream #0:0 ... Video: h264 ...
Stream #0:1(eng) ... Audio: aac ... (English)
Stream #0:2(chi) ... Audio: aac ... (中文)
```

再做一次完整解码校验，确保两条音轨都可正常读取：

```bash
"$FFMPEG" -v error -i output.mp4 -map 0:a:0 -f null -
"$FFMPEG" -v error -i output.mp4 -map 0:a:1 -f null -
```

无报错即成功。

### 5. 交给用户

用 `present_files` 展示 `output.mp4`，并说明两条音轨的语言标记与切换方式。

## 常见问题与变体

- **英文视频没有音轨**：去掉 `-map 0:a:0`，中文音轨变成 `a:0`，元数据相应改为 `-metadata:s:a:0 language=chi ...`。
- **英文视频已有多条音轨**：用 `-map 0:a` 全部保留，或按 `-map 0:a:0` / `-map 0:a:1` 显式挑选；随后按顺序为每条输出音轨写元数据。
- **中音频长于视频**：加 `-shortest` 以最短流为准；或先裁剪中文音频再混入。
- **中音频短于视频**：给中文流补静音 `-af apad` 并配合 `-shortest`，避免尾部无中文声。
- **中文音频有起始偏移**：如 `start: 0.046042`，一般与视频起始一致无需处理；若明显不同步，用 `-itsoffset <秒数>` 放在对应 `-i` 之前校正。
- **播放器只显示一条音轨**：检查是否正确写了 `-map 1:a:0` 与 `language` 元数据，并确认播放器支持多音轨 MP4。

## 辅助脚本

`scripts/mux_audio.sh` 封装了上述标准流程与验证，可直接调用：

```bash
bash scripts/mux_audio.sh <视频文件> <中文音频文件> <输出文件> [ffmpeg路径]
# 例
bash scripts/mux_audio.sh input.mp4 chinese.mp3 output.mp4 ./ffmpeg.exe
```
