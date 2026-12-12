# 播客录音转双语逐字稿（本地文件版）

把**本地**音频/视频文件（播客、采访录音、网课录像、会议录音）变成可直接阅读归档的双语逐字稿：

- `[时间码] 说话人：原文` + 中文翻译，逐段对照
- 纯阅读排版：无校注、无广告、无编辑痕迹
- 完全本地处理，不联网、不上传、不需要任何账号

## 安装

```sh
python -m pip install -r scripts/requirements.txt
```

首次运行自动下载 Whisper small 模型（约 464 MB）；国内网络失败时先执行
`set HF_ENDPOINT=https://hf-mirror.com`。

## 用法（对 Agent 说一句话即可）

> 把这个录音转成双语逐字稿：D:\recordings\ep12.mp3

或直接跑脚本：

```sh
python scripts/transcribe_local.py --media "D:\recordings\ep12.mp3" --out "D:\recordings\逐字稿"
```

支持批量：`--media a.mp3 b.wav c.mp4`（模型只加载一次）。支持 `--model medium|large-v3`、
`--language en|zh|...`、`--device cuda`。

## 产出

```text
<输出目录>/<文件名>/
  双语逐字稿.md   （原文+中文逐段对照，带时间码和说话人）
  总结.md         （可选，按需）
  transcript.json / transcript.txt （校对依据，可留可删）
```

## 隐私

媒体文件仅在本地磁盘读取、本地推理，全程无网络上传。
