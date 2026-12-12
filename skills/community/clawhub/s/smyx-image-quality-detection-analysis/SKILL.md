---
name: image-quality-detection-analysis
version: 1.0.25
license: MIT-0
displayName: "Image Exposure Review | 画面曝光检查"
description: "Measure brightness distribution in locally selected images or video frames. | 量化本机照片或视频抽样画面的亮度分布。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Image Exposure Review | 画面曝光检查

Measure brightness distribution in locally selected images or video frames. 量化本机照片或视频抽样画面的亮度分布。

## Local use | 本机使用

Install Python 3.11 or newer on macOS or Linux. Choose a file you have permission to use and explicitly approve the current run. / 在 macOS 或 Linux 上使用 Python 3.11 或更新版本，仅处理本次明确授权的本机素材。

The skill accepts local MP4, MOV, AVI and still JPEG, PNG or WebP files. / 支持本机 MP4、MOV、AVI 和静态 JPEG、PNG 或 WebP。 The video path uses up to four samples near the start. / 视频最多使用片段开头的四个抽样帧。

```sh
python -m pip install -r requirements.txt
python -m scripts.image_quality_detection_analysis --input ./clip.mp4 --consent
```

## Output | 输出

Read the JSON observation and review conditions. Review uncertain findings in the original file. Use the per-frame brightness and pixel fractions alongside the original scene. / 查看 JSON 中的观察和待复核项，必要时回看原始素材。请结合原画面核对逐帧平均亮度与亮暗像素占比。

[Privacy and local processing | 隐私和本机处理](PRIVACY.md)
