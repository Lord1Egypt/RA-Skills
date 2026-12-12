---
name: "pet-vocal-emotion-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Pet Recording Sound Intervals | 宠物录音声响时段复核"
description: "Measure audible intervals and relative sound levels in a selected PCM WAV recording. | 对选定宠物录音测量声响时段和相对数字电平，供回听定位。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Pet Recording Sound Intervals | 宠物录音声响时段复核

Measure audible intervals and relative sound levels in a selected PCM WAV recording.

对选定宠物录音测量声响时段和相对数字电平，供回听定位。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected WAV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 WAV 文件。

```sh
python3 -m scripts.pet_vocal_emotion_analysis --input ./record.wav --consent --threshold-dbfs -32 --join-gap-ms 120
```

Input uses a 16-bit PCM WAV recording.

输入 16 位 PCM、8 至 48 kHz 的单声道或双声道 WAV，时长最多 90 秒。结果反映选定阈值上的声音活动。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
