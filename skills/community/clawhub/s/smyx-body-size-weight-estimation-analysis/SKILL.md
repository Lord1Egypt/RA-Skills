---
name: "smyx-body-size-weight-estimation-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Calibrated Profile and Scale Record | 轮廓尺寸与秤重记录复核"
description: "Convert same-plane marked pixel lengths to physical units and report optional independent scale readings. | 从同平面标尺换算已标注的轮廓长度，可同时复核独立秤重记录。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Calibrated Profile and Scale Record | 轮廓尺寸与秤重记录复核

Convert same-plane marked pixel lengths to physical units and report optional independent scale readings.

从同平面标尺换算已标注的轮廓长度，可同时复核独立秤重记录。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_body_size_weight_estimation_analysis --input ./record.csv --consent
```

Input uses the CSV columns `view,length_px,reference_px,reference_cm,scale_kg` in this order.

CSV 表头按顺序填写 `view,length_px,reference_px,reference_cm,scale_kg`。

一行测量一个视角，length_px 和 reference_px 来自同平面。scale_kg 有实际读数才填，同一视角只填写一次。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
