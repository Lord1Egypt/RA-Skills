---
name: smyx-crop-fruit-ripeness-grading-analysis
version: 1.0.23
license: MIT-0
displayName: Fruit Surface Color Review | 作物果面表色测量
description: Measure red, yellow and green area fractions in a selected fruit surface. | 测量所选果面区域的红、黄、绿色面积占比。
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
---

# Fruit Surface Color Review | 作物果面表色测量

Measure red, yellow and green area fractions in a selected fruit surface. 测量所选果面区域的红、黄、绿色面积占比。

Use Python 3.11 or newer. Supported formats are MP4, MOV, AVI, JPEG, PNG, or WebP. Ask for explicit approval to process the selected local file or files before running. Run from the installed skill directory.

使用 Python 3.11 或更高版本。支持 MP4, MOV, AVI, JPEG, PNG, or WebP。 在运行前取得用户对本次所选本机素材的明确同意，从技能安装目录执行。

```sh
python -m pip install -r requirements.txt
python -m scripts.smyx_crop_fruit_ripeness_grading_analysis --input ./clip.mp4 --region 20 20 80 80 --consent
```

Center the visible fruit surface in the selected region. The JSON gives a dominant visible color and area fractions per sampled frame. 将果面放在选区中央。JSON 按抽样帧给出可见主色及各颜色面积占比，采摘条件需结合品种、日期和现场检查。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
