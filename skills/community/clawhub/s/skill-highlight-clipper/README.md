# 视频金句切片器（转写驱动，本地）

把**本地**视频按内容切成可直接发布的短视频素材：

1. 本地转写（faster-whisper，词级时间戳）
2. Agent 通读逐字稿，挑出金句/高潮/独立成段的回答（给出依据）
3. PyAV 精确切片：H.264+AAC 带声音，`clip_01_标题.mp4`

## 安装

```sh
python -m pip install -r scripts/requirements.txt
```

## 用法

> 把这个视频里的金句切出来：D:\videos\talk.mp4

或手动：

```sh
python scripts/transcribe_local.py --media "D:\videos\talk.mp4" --out "D:\videos\工作区"
python scripts/clip_ranges.py --media "D:\videos\talk.mp4" --ranges ranges.json --out "D:\videos\工作区\clips"
```

## 特点

- 切片边界对齐完整句子（不切半句）
- 每个切片有标题（来自真实台词，不虚构）
- 完全本地，不上传

## 隐私

媒体仅本地读取与处理。
