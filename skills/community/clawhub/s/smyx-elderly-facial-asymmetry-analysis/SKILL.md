---
name: "smyx-elderly-facial-asymmetry-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Frontal portrait geometry review | 正面肖像几何复核"
description: "Measure the mouth-corner height difference relative to the eye line in one selected frontal portrait. | 测量单张授权正面肖像中两侧嘴角相对眼线的高度差。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Frontal portrait geometry review | 正面肖像几何复核

Measure the mouth-corner height difference relative to the eye line in one selected frontal portrait.

测量单张授权正面肖像中两侧嘴角相对眼线的高度差。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smyx_elderly_facial_asymmetry_analysis --input ./record.jpg --consent --model ./face_landmarker.task
```

Choose a single JPEG or PNG.

Install the pinned dependency in requirements.txt. Use the official [MediaPipe Face Landmarker v1 float16 model](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task). Supply its saved local path; the script checks the model size and SHA-256. Use an evenly lit, centered, single-face portrait, and visually verify landmarks before interpreting measurements. The output describes visible geometry for photo review. 安装 requirements.txt 中的依赖，指定官方模型的本机文件。建议使用光照均匀、无遮挡的单人正面照片，输出用于复核照片的可见几何。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
