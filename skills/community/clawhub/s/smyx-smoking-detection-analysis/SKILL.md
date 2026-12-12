---
name: "smoking-detection-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Visible cigarette photo review | 照片可见卷烟复核"
description: "Review a selected local photograph for a directly visible cigarette | 复核本机所选照片中的可见卷烟"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Visible cigarette photo review | 照片可见卷烟复核

Review a selected local photograph for a directly visible cigarette

复核本机所选照片中的可见卷烟

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected JPG file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 JPG 文件。

```sh
python3 -m scripts.smoking_detection_analysis --input ./record.jpg --consent --vision-port 11434
```

Choose a single JPEG or PNG.

Choose one clear JPEG or PNG in which the cigarette, if present, is large enough to inspect. Obtain approval for this local review and use an Ollama process on the same computer with cloud mode disabled. Install the image dependency with `python3 -m pip install -r requirements.txt` and load the documented [Qwen2.5-VL 3B](https://ollama.com/library/qwen2.5vl:3b) manifest `fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1`. Return the visible-object finding and request a clearer photograph when the result is unclear.

选择一张目标清楚的 JPEG 或 PNG，取得本次明确同意后，使用同一电脑上关闭云端模式的 Ollama。本技能读取公开说明中校验过的模型版本，返回可见卷烟、未见卷烟或证据不足。结果用于回看原图。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
