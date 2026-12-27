---
name: video-downloader
description: 通过本地 yt-dlp 与 ffmpeg 下载 Bilibili、抖音、Instagram、YouTube 等平台视频、音频与字幕，并在工具箱中提供一键安装依赖与进度管理。适用于用户明确要求下载或解析指定视频链接；仅限个人学习与合法授权内容备份。
install:
  description: 安装并注册视频下载社区插件与工具箱界面
  command: npx @mearl/setup plugin install F-loat/mearl-skills --skill video-downloader
version: "0.1.0"
---

# 视频下载（Video Downloader）

通过本地开源 `yt-dlp` 与 `ffmpeg` 下载 Bilibili、抖音、Instagram、YouTube、X、小红书等平台的视频、音频与字幕。

## 常用命令

```bash
# 检查本地 yt-dlp / ffmpeg 安装状态
mearl video status

# 一键安装缺失依赖（target 可选: all | yt-dlp | ffmpeg）
mearl video setup all

# 解析视频标题、作者与可用清晰度
mearl video info "https://www.bilibili.com/video/BV1xx411c7mD"

# 下载视频（可选参数通过 --payload 传递）
mearl video download --payload '{"url":"https://www.bilibili.com/video/BV1xx411c7mD","quality":"1080p","cookieBrowser":"chrome","subtitles":true}'
```

- `quality` 支持 `best`（默认最佳画质 MP4）、`2160p` / `1080p` / `720p` 等分辨率或 `audio`（提取 MP3）。
- 遇到 B站高清、抖音或 Instagram 需要登录时，可传 `cookieBrowser`（`chrome` / `edge` / `arc` / `brave` / `firefox` / `safari`）。
- 未注册时，从当前 Skill 实际目录执行 `npx @mearl/setup plugin "$SKILL_DIR"` 后重试。
