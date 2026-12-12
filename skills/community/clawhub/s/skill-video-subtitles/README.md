# 本地视频批量生成字幕（SRT）

用本地 ASR（faster-whisper）为**本地**音频/视频文件生成 SRT 字幕：

- 词级时间戳，按行宽自动断句（中文 ≤42 字/行）
- 单语 SRT；双语 SRT（原文+中文）由 Agent 逐句翻译生成，时间戳不变
- UTF-8（带 BOM），剪映/PotPlayer/PR 直接导入
- 完全本地运行，不上传文件

## 安装

```sh
python -m pip install -r scripts/requirements.txt
```

## 用法

> 给这个视频生成字幕：D:\videos\lecture.mp4

或直接：

```sh
python scripts/srt.py --media "D:\videos\lecture.mp4" --out-dir "D:\videos"
# 批量：--media a.mp4 b.mp3 c.wav
```

已有转写结果时跳过 ASR：

```sh
python scripts/srt.py --from-transcript "逐字稿\lecture\transcript.json" --out "lecture.srt"
```

## 隐私

文件仅本地读取与推理，无任何网络上传。
