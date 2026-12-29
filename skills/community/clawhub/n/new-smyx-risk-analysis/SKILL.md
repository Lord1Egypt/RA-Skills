---
name: "risk-analysis"
version: "999.999.1007"
license: "MIT-0"
displayName: "Single-person marked-zone dwell review | 指定区域单人停留时长复核"
description: "Measure continuous visible occupancy of a manually marked region in an authorized fixed-view clip | 复核固定镜头视频中单人在用户所标区域的可见连续停留时长"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Single-person marked-zone dwell review | 指定区域单人停留时长复核

## 首次试用 | First run

在解压目录使用 Python 3.11+，运行 python3 -IB start.py --lang zh。仅演示已测样例的媒体参数，无原片或模型推理。样例不需要账号，不占额度。每位用户有 10 次免费额度。用前请核对 OpenAPI 账号余额和数据范围，超出免费额度按账号规则计费。

Run python3 -IB start.py --lang en from the extracted folder with Python 3.11+.  Recorded media properties only. No media file or model inference. The included example needs no account and uses no credits. Each user gets 10 free uses. Check your OpenAPI balance and the data to be sent before each run. Account rates apply after the free allowance.

试用指令示例 · 帮我试用「指定区域单人停留时长复核」。只运行随包样例并用中文解释结果和限制。需要我的文件、安装依赖或使用云额度前，逐项征得我的同意。

Example request · Try Single-person marked-zone dwell review using only its bundled example. Explain the result and its limits in English. Ask me first before opening my files, installing anything or using cloud credits.

正式使用前运行 python3 start.py --check。需要安装依赖时，经同意后运行 python3 start.py --setup。仅在本次明确授权后使用 python3 start.py --run，逐项核对参数、文件及云端用量。请勿在聊天中提供密钥。

Before live use, check dependencies with python3 start.py --check. Install them only with permission via python3 start.py --setup. Use python3 start.py --run interactively and confirm parameters, file access and cloud use each time. Keep secrets out of chat.


Measure continuous visible occupancy of a manually marked region in an authorized fixed-view clip

复核固定镜头视频中单人在用户所标区域的可见连续停留时长

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected MP4 file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 MP4 文件。

```sh
python3 -m scripts.risk_analysis --input ./record.mp4 --consent --model ./pose_landmarker_lite.task --region 29,35,74,80 --min-seconds 0.75
```

Choose a local video clip.

Select one fixed view and mark the interior of the area in image percentages. Coordinates are left, top, right, bottom. Review the first 12 seconds at four samples per second. Frames with obscured hips or multiple visible poses break a measured interval. The result gives first and last observed timestamps and measured dwell duration. Install the pinned runtime with `python3 -m pip install -r requirements.txt` and prepare the [Pose Landmarker Lite model](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task), SHA-256 `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`.

使用固定镜头，在图像上按左、上、右、下百分比标出区域。工具检查前 12 秒，每秒最多 4 帧，髋部遮挡或多人出现会中断计时。结果记录首次和末次可见时点及两者间的持续时间，供人工回看。先安装依赖，再准备上面的本机模型。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
