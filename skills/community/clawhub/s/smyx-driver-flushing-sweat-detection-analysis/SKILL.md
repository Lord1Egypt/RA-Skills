---
name: "smyx-driver-flushing-sweat-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Portrait patch color comparison | 同机位肖像色样对照"
description: "Compare the calibrated red channel share in the same selected patch in two aligned portraits. | 比较两张同机位肖像的同一区域经灰色参照校正后的红通道占比。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Portrait patch color comparison | 同机位肖像色样对照

Compare the calibrated red channel share in the same selected patch in two aligned portraits.

比较两张同机位肖像的同一区域经灰色参照校正后的红通道占比。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smyx_driver_flushing_sweat_detection_analysis --input ./record.jpg --consent --reference ./baseline.jpg --region 46,13,54,16 --neutral-region 4,90,18,96
```

Choose a single JPEG or PNG.

Install requirements.txt and obtain approval for both files. Use tripod-aligned photos of the same consenting subject with matching exposure and the same matte gray card. Use the same cheek or forehead patch in both pictures. The result describes visible color under the selected reference. 安装 requirements.txt，两张照片都须经用户同意。相同机位、构图和曝光下拍摄，将同一灰卡放在对应位置。输出仅用于比对所选区域的照片色差。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
