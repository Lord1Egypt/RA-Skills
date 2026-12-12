---
name: "smyx-adult-facial-fatigue-stress-index-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Visible eyelid movement video review | 视频眼睑动作复核"
description: "List candidate timestamps for brief visible bilateral eye closures in a user-selected short video | 为用户选定的短片列出可见的双眼短时闭合候选时刻"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Visible eyelid movement video review | 视频眼睑动作复核

List candidate timestamps for brief visible bilateral eye closures in a user-selected short video

为用户选定的短片列出可见的双眼短时闭合候选时刻

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected MP4 file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 MP4 文件。

```sh
python3 -m scripts.smyx_adult_facial_fatigue_stress_index_analysis --input ./record.mp4 --consent --model ./face_landmarker.task
```

Choose a local video clip.

Review one adult's unobstructed eyes in a still camera view. The tool examines at most the first 10 seconds at up to 15 samples per second and returns timestamp pairs for visible brief closures rather than a continuous frame count. An insufficient-visibility state requests a clearer clip. Use the timestamp pairs to inspect the original video. Keep the results to the visible eyelid movements and use separate appropriate processes for health or personal evaluations. Install `mediapipe==0.10.32`, `Pillow==12.3.0` and `imageio-ffmpeg==0.6.0` separately. Use MediaPipe's pinned [Face Landmarker task](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task) after checking the source terms. Verify SHA-256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` before use. The runtime reads the task from disk and does not fetch it.

选择一位成人、双眼清楚且镜头固定的短片。工具最多查看开头 10 秒，每秒最多采样 15 次，输出短时双眼闭合和重新睁开的候选时刻。眼部可见帧不足时请更换清晰片段。用候选时间回看原片；结果只记录可见动作。按上文安装依赖，并单独准备校验过的本机模型文件。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
