---
name: "smyx-crop-yield-prediction-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Measured Crop Yield Baseline | 历史实收产量基线"
description: "Calculate a median yield and observed range from previous comparable harvest seasons. | 根据可比收获季的实测单产计算中位基线和历史范围。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Measured Crop Yield Baseline | 历史实收产量基线

Calculate a median yield and observed range from previous comparable harvest seasons.

根据可比收获季的实测单产计算中位基线和历史范围。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.smyx_crop_yield_prediction_analysis --input ./record.csv --consent --lookback-seasons 5 --harvest-area-ha 10
```

Input uses the CSV columns `year,yield_t_ha` in this order.

CSV 表头按顺序填写 `year,yield_t_ha`。

yield_t_ha 使用吨每公顷。输入预计收获面积时，按基线换算参考总量。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
