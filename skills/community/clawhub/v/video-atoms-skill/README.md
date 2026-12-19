# 视频剪辑工具箱（video-atoms-skill）

面向 Agent 的视频剪辑原子工具 Skill：提供 42 个本地确定性原子工具，覆盖素材探查、抽帧、质检、区间运算、裁切拼接、画幅重构、变速、文字叠加、淡入淡出、画中画、图片幻灯片、GIF、字幕重定时、响度归一、烧字幕、水印、音轨替换/混合与多句配音铺轨等能力，可组合直出成片。

- 全程本地运行，不联网、不调模型、不改源文件
- 不提供独立 CLI 或全局命令；统一入口为 `python scripts/run.py <group> <atom> ...`
- 使用前请阅读 [`SKILL.md`](SKILL.md)，具体参数见 `references/`

## 运行环境

- Python ≥ 3.11
- FFmpeg / ffprobe（加入 PATH，或设置 `FFMPEG_PATH` / `FFPROBE_PATH`）
  - macOS 需完整构建：`brew install ffmpeg-full`，并把 `$(brew --prefix ffmpeg-full)/bin` 加入 PATH
- `pip install -r scripts/requirements.txt`

首次使用可运行：

```bash
python scripts/run.py ops doctor
```

## 目录

- `SKILL.md`：Skill 说明与触发描述
- `references/`：原子列表、组合流程与避坑说明
- `scripts/`：本地确定性实现与 `run.py` 入口
- `LICENSE`：MIT License

## 许可证

MIT License，见 [`LICENSE`](LICENSE)。