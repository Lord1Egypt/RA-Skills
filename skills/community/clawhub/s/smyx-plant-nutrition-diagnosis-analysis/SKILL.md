---
name: "plant-nutrition-diagnosis-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Plant Assay Reference Comparison | 植物组织测值与参考范围对比"
description: "Compare reported tissue assay concentrations with the supplied unit and reference range for each measured element. | 按元素、单位和用户提供的参考范围复核植物组织化验数值。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Plant Assay Reference Comparison | 植物组织测值与参考范围对比

Compare reported tissue assay concentrations with the supplied unit and reference range for each measured element.

按元素、单位和用户提供的参考范围复核植物组织化验数值。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected CSV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 CSV 文件。

```sh
python3 -m scripts.plant_nutrition_diagnosis_analysis --input ./record.csv --consent
```

Input uses the CSV columns `element,unit,measured,reference_min,reference_max` in this order.

CSV 表头按顺序填写 `element,unit,measured,reference_min,reference_max`。

每个元素只填一行，unit 由化验单提供。测定值和参考上下限需同单位和相同测量基准。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
