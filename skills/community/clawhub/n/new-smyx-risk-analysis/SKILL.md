---
name: "risk-analysis"
version: "999.999.1006"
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
