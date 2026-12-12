# 模型清单与量化档位说明

本 Skill 使用三类模型：ASR（语音转写）、说话人分离、NLP（内容结构化与摘要）。所有模型均通过 OpenVINO 优化后在本地推理。

---

## 1. ASR 模型

### 1.1 Whisper-Large-v3（多语种，默认）

| 属性 | 值 |
|------|-----|
| 模型 ID | `openai/whisper-large-v3` |
| 参数量 | 1550M |
| 支持语种 | 99 语种（含 zh/en/ja/ko 等） |
| 输入 | 16kHz 单声道 PCM |
| 输出 | 带时间戳的逐字稿 + 标点 |
| 适用场景 | 多语种会议、中英混合发言 |

**量化档位：**

| 后端 | 量化 | 说明 |
|------|------|------|
| NPU | INT8 | 通过 NNCF 量化，NPU 推理首选 |
| GPU | FP16 | GPU 推理精度优先 |
| CPU | INT8 | CPU 推理性能优先 |

**OpenVINO 导出：**
```bash
optimum-cli export openvino --model openai/whisper-large-v3 --task automatic-speech-recognition --output ./models/whisper-large-v3-ov
```

### 1.2 Paraformer-zh（中文优化，可选）

| 属性 | 值 |
|------|-----|
| 模型 ID | `speechbrain/paraformer-zh` |
| 参数量 | 220M |
| 支持语种 | 中文 |
| 输出 | CTC 逐字稿（需二次标点模型） |
| 适用场景 | 纯中文会议，低延迟 |

---

## 2. 说话人分离模型

### 2.1 pyannote 3.1 嵌入 + 聚类

| 属性 | 值 |
|------|-----|
| 嵌入模型 | `pyannote/wespeaker-voxceleb-resnet34-LM` |
| 聚类算法 | Spectral Clustering |
| 输入 | 完整波形 |
| 输出 | 分段时间戳 + 说话人标签 |
| 隐私约束 | 嵌入向量仅在内存中处理，不落盘不外发 |

**OpenVINO 导出：**
```bash
optimum-cli export openvino --model pyannote/wespeaker-voxceleb-resnet34-LM --task audio-frame-classification --output ./models/pyannote-embed-ov
```

---

## 3. NLP 模型

### 3.1 Qwen2.5-7B-Instruct（默认）

| 属性 | 值 |
|------|-----|
| 模型 ID | `Qwen/Qwen2.5-7B-Instruct` |
| 参数量 | 7B |
| 量化 | INT8（NNCF，NPU 友好） |
| 适用场景 | 议题切分、决议提取、待办识别、摘要生成 |
| 输出约束 | JSON schema（含 Topic/Decision/ActionItem 字段） |

**OpenVINO 导出：**
```bash
optimum-cli export openvino --model Qwen/Qwen2.5-7B-Instruct --task text-generation --output ./models/qwen2.5-7b-ov --int8
```

### 3.2 GLM-4-9B（备选）

| 属性 | 值 |
|------|-----|
| 模型 ID | `THUDM/glm-4-9b-chat` |
| 参数量 | 9B |
| 适用场景 | 同 Qwen2.5-7B，中文优化 |

---

## 4. 标点后处理模型（CTC 模型专用）

| 属性 | 值 |
|------|-----|
| 模型 ID | `shibing624/punc-v1` |
| 适用场景 | Paraformer CTC 输出补标点 |
| 说明 | Whisper 系自带标点，无需此模型 |

---

## 5. 模型路径配置

通过 `.env` 文件或环境变量配置：

```bash
# .env
ASR_MODEL_PATH=./models/whisper-large-v3-ov
DIARIZATION_MODEL_PATH=./models/pyannote-embed-ov
NLP_MODEL_PATH=./models/qwen2.5-7b-ov
PUNCTUATOR_MODEL_PATH=./models/punc-v1-ov

# 量化档位（可选，默认按后端自动选择）
ASR_QUANTIZATION=auto
NLP_QUANTIZATION=int8
```

---

## 6. 模型下载脚本

```bash
# download_models.sh
mkdir -p models

# ASR
optimum-cli export openvino --model openai/whisper-large-v3 \
  --task automatic-speech-recognition --output ./models/whisper-large-v3-ov

# 说话人分离
optimum-cli export openvino --model pyannote/wespeaker-voxceleb-resnet34-LM \
  --task audio-frame-classification --output ./models/pyannote-embed-ov

# NLP
optimum-cli export openvino --model Qwen/Qwen2.5-7B-Instruct \
  --task text-generation --output ./models/qwen2.5-7b-ov --int8
```