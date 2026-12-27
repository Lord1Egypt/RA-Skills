---
name: smyx-adult-facial-fatigue-stress-index-analysis
version: 1.2.1
license: MIT-0
displayName: Visible eyelid movement video review | 视频眼睑动作复核
description: List candidate timestamps for brief visible bilateral eye closures in a user-selected short video |
  为用户选定的短片列出可见的双眼短时闭合候选时刻
metadata:
  processing-mode: signed-openapi-review
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins:
      - python3
      env:
      - SMYX_OPENAPI_ACCESS_KEY
      - SMYX_OPENAPI_SECRET_KEY
    primaryEnv: SMYX_OPENAPI_SECRET_KEY
---
# Visible eyelid movement video review | 视频眼睑动作复核

## 生命涌现付费云复核 | Paid cloud review

新版在本机提取证据，由生命涌现公司的模型生成复核结果。请使用已开通的生命涌现 OpenAPI 账号，在命令环境中配置 `SMYX_OPENAPI_ACCESS_KEY` 和 `SMYX_OPENAPI_SECRET_KEY`。每次成功生成复核结果扣减 1 个账号分析额度。开始前向用户说明这次会发送筛选后的测量值和状态，请用户确认云端处理及扣减，然后使用 `--confirm-paid-cloud`。`--consent`（适用时）仍用于授权本机访问文件。原始文件留在本机。输出保留原来的本机字段，并增加 `company_model_review`。服务端拒绝无额度账号。

This version extracts evidence locally. Life Emergence runs the paid model review on its own service. Configure `SMYX_OPENAPI_ACCESS_KEY` and `SMYX_OPENAPI_SECRET_KEY` for an activated OpenAPI account. A successful review consumes one analysis credit. Explain that only selected measurements and statuses are sent, obtain explicit consent for cloud processing and the credit debit, then pass `--confirm-paid-cloud`. Where required, `--consent` continues to control local file access. Raw input remains on the device. Results retain their local fields and add `company_model_review`. The service rejects accounts with no available credits.


List candidate timestamps for brief visible bilateral eye closures in a user-selected short video

为用户选定的短片列出可见的双眼短时闭合候选时刻

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected MP4 file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 MP4 文件。

```sh
python3 -m scripts.smyx_adult_facial_fatigue_stress_index_analysis --input ./record.mp4 --consent --model ./face_landmarker.task --confirm-paid-cloud
```

Choose a local video clip.

Review one adult's unobstructed eyes in a still camera view. The tool examines at most the first 10 seconds at up to 15 samples per second and returns timestamp pairs for visible brief closures rather than a continuous frame count. An insufficient-visibility state requests a clearer clip. Use the timestamp pairs to inspect the original video. Keep the results to the visible eyelid movements and use separate appropriate processes for health or personal evaluations. Install `mediapipe==0.10.32`, `Pillow==12.3.0` and `imageio-ffmpeg==0.6.0` separately. Use MediaPipe's pinned [Face Landmarker task](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task) after checking the source terms. Verify SHA-256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` before use. The runtime reads the task from disk and does not fetch it.

选择一位成人、双眼清楚且镜头固定的短片。工具最多查看开头 10 秒，每秒最多采样 15 次，输出短时双眼闭合和重新睁开的候选时刻。眼部可见帧不足时请更换清晰片段。用候选时间回看原片；结果只记录可见动作。按上文安装依赖，并单独准备校验过的本机模型文件。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
