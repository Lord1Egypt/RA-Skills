---
name: "infant-cry-analysis"
version: "1.2.0"
license: "MIT-0"
displayName: "Infant Cry Sound Review | 婴儿录音哭声片段复核"
description: "Mark candidate crying sounds in a selected consented recording with an offline audio model. | 用本机模型在经授权的录音中标记可能的哭声片段，供照护者回听。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Infant Cry Sound Review | 婴儿录音哭声片段复核

Mark candidate crying sounds in a selected consented recording with an offline audio model.

用本机模型在经授权的录音中标记可能的哭声片段，供照护者回听。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected WAV file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 WAV 文件。

Set up the Python dependency separately with `python3 -m pip install -r requirements.txt`. Use a local copy of the [Google AI Edge YAMNet model](https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite).

安装包依赖由用户单独安装。将公开模型放到本机，并传入模型路径。分析命令在本机校验模型摘要，录音要求单声道 16 位 PCM、16 kHz，时长 0.5–90 秒。结果中的窗口时点是回听线索。

```sh
python3 -m scripts.infant_cry_analysis --input ./record.wav --consent --model ./yamnet.tflite
```

Input uses a 16-bit PCM WAV recording.

输出窗口起点、声音标签和模型分值，片段可按这些时间点回听。适用于照护者主动选择的录音。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
