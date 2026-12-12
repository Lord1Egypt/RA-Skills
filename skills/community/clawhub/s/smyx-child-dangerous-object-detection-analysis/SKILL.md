---
name: "smyx-child-dangerous-object-detection-analysis"
version: "1.2.1"
license: "MIT-0"
displayName: "Scissors Visibility Review | 照片中可见剪刀复核"
description: "Locate plausible scissors in a selected local photograph and return candidate regions. | 在已同意读取的本机照片中定位候选剪刀并提供区域。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Scissors Visibility Review | 照片中可见剪刀复核

Locate plausible scissors in a selected local photograph and return candidate regions.

在已同意读取的本机照片中定位候选剪刀并提供区域。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smyx_child_dangerous_object_detection_analysis --input ./record.jpg --consent --model ./efficientdet_lite0.tflite
```

Choose a single JPEG or PNG.

Install dependencies from requirements.txt. Choose the [official EfficientDet-Lite0 model](https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/float32/1/efficientdet_lite0.tflite) and a clear, close photograph. Use the candidate boxes for inspection.

允许 JPEG、PNG 或 WebP。选用能完整看清剪刀的画面。小物件和遮挡需要人工查看。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
