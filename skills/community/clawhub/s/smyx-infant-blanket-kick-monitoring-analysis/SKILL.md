---
name: "infant-blanket-kick-monitoring-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Cover Marker Presence Review | 织物标记可见性复核"
description: "Review the visibility and area of a single colored cover marker in an approved fixed-camera clip. | 在经同意的固定机位片段中，复核织物上单一色标的可见时点和画面覆盖。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Cover Marker Presence Review | 织物标记可见性复核

Review the visibility and area of a single colored cover marker in an approved fixed-camera clip.

在经同意的固定机位片段中，复核织物上单一色标的可见时点和画面覆盖。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected MP4 file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 MP4 文件。

```sh
python3 -m scripts.infant_blanket_kick_monitoring_analysis --input ./record.mp4 --consent --marker-color blue --region 0,0,100,100
```

Choose a local video clip.

选择与背景显著不同的大块纯色标记，并裁出固定区域。每半秒抽样一次，输出标记是否可见。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
