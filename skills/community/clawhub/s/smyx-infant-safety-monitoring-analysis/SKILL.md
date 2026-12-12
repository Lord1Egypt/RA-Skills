---
name: "infant-safety-monitoring-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Plush bear candidates inside a selected crib region | 婴儿床选区毛绒熊候选复核"
description: "Locate visible bear-shaped plush toy candidates in a manually chosen crib photo region | 在用户框选的婴儿床照片区域内定位可见的熊形毛绒玩具候选"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Plush bear candidates inside a selected crib region | 婴儿床选区毛绒熊候选复核

Locate visible bear-shaped plush toy candidates in a manually chosen crib photo region

在用户框选的婴儿床照片区域内定位可见的熊形毛绒玩具候选

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.infant_safety_monitoring_analysis --input ./record.jpg --consent --model ./efficientdet_lite0.tflite --region 0,48,63,93
```

Choose a single JPEG or PNG.

Use a well-lit still image and mark the crib region in left, top, right, bottom image percentages. Inspect each candidate box in the original still. A dark or overexposed region requests a clearer photo. The output concerns bear-shaped plush toys in the selected frame. Install `python3 -m pip install -r requirements.txt` and prepare [EfficientDet-Lite0](https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/float32/1/efficientdet_lite0.tflite), SHA-256 `40338edf5ec70d43e318b0a716a84d4564cd1802759a7a07170c7e43796dbf58`.

使用光线充足的单张照片，按左、上、右、下百分比框选床内区域。结果给出候选框，须回看照片确认。画面过暗或过曝时可重新拍摄。功能只复核选区中的熊形毛绒玩具。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
