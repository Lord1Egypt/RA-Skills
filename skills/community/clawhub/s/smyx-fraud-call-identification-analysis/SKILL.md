---
name: "fraud-call-identification-analysis"
version: "9.9.26"
license: "MIT-0"
displayName: "Caller Request Review | 来电转写请求复核"
description: "Flag caller requests for codes, unusual payments, transfers or remote access in a local transcript. | 从本机来电转写中标记索要验证码、特定付款方式、转账或远程控制的请求，供人工核对。"
metadata:
  processing-mode: local-file
  retention-policy: default-discard-one-month-max
  openclaw:
    requires:
      bins: [python3]
---

# Caller Request Review | 来电转写请求复核

Flag caller requests for codes, unusual payments, transfers or remote access in a local transcript.

从本机来电转写中标记索要验证码、特定付款方式、转账或远程控制的请求，供人工核对。

Run with Python 3.11 or later from the installation directory. Ask for explicit approval before reading the selected TXT file.

从安装目录使用 Python 3.11 或更高版本运行。取得用户本次明确同意后再读取所选 TXT 文件。

```sh
python3 -m scripts.fraud_call_identification_analysis --input ./record.txt --consent
```

Input uses a UTF-8 transcript.

使用 UTF-8 文本，每条来电方发言分行并加 Caller: 或 来电方：。结果只输出线索类型和行号，便于回看上下文。

[Privacy and local processing | 隐私与本机处理](PRIVACY.md)
