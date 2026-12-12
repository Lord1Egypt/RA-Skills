---
name: "incontinence-alert-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Color-change wetness indicator strip review | 尿湿显色条颜色复核"
description: "Read the visible blue or yellow color of a selected indicator strip on an absorbent care product | 读取吸收性护理用品上用户框选显色条的蓝色或黄色状态"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Color-change wetness indicator strip review | 尿湿显色条颜色复核

Read the visible blue or yellow color of a selected indicator strip on an absorbent care product

读取吸收性护理用品上用户框选显色条的蓝色或黄色状态

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.incontinence_alert_analysis --input ./record.jpg --consent --region 4,6,95,95
```

Choose a single JPEG or PNG.

Use a close-up of a known blue-and-yellow color-change indicator strip on the product. Crop out the person and use neutral lighting. Select a rectangle following the strip in left, top, right, bottom image percentages. Follow the product instructions to interpret the reported color. If the result is inconclusive, inspect the stripe directly or retake the image. Install the image dependency with `python3 -m pip install -r requirements.txt`.

仅拍摄已确认使用蓝黄显色条的护理用品局部，避免拍到使用者。按左、上、右、下百分比沿显色条框选狭长区域。输出蓝色可见、黄色可见或颜色证据不足，按产品说明解读。光照偏色或条纹被遮挡时可重新拍摄。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
