---
name: "smyx-ear-health-snapshot-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Ear Close-up Tone Review | 耳部照片局部色调复核"
description: "Compare median grayscale intensity in a selected ear region and a reference region in the same photograph. | 比较同一耳部照片中手动选取的观察区域和参考区域的灰度中位数。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Ear Close-up Tone Review | 耳部照片局部色调复核

Compare median grayscale intensity in a selected ear region and a reference region in the same photograph.

比较同一耳部照片中手动选取的观察区域和参考区域的灰度中位数。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smyx_ear_health_snapshot_analysis --input ./record.jpg --consent --region 30,32,54,53 --reference-region 29,65,49,73
```

Choose a single JPEG or PNG.

Install the bundled Pillow dependency. Coordinates are percentages after orientation correction. Select areas under similar lighting and review the numeric difference.

手工圈定观察区和参考区，优先选取同一光照条件下的区域。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
