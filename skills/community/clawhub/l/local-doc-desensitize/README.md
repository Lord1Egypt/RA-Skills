# Local Privacy Guard / local-doc-desensitize

面向 Qoder、WorkBuddy、TRAE Work 等生产力 Agent 的本地多模态文档脱敏 Skill。
它对 TXT、Word、PowerPoint 和 PDF 执行规则识别、可选本地 LLM 识别与图片 OCR，
经用户确认后完成不可逆处置，并对输出重新扫描。

## 三档本地运行

| 档位 | 安装 | 图片 OCR | 文本层 |
|---|---|---|---|
| OpenVINO（推荐） | `pip install -r scripts/requirements-openvino.txt` | OpenVINO 优先，失败自动回退 ONNX | 可用 |
| 通用 CPU | `pip install -r scripts/requirements.txt` | ONNX Runtime | 可用 |
| 零 OCR | 不安装 OCR 依赖 | 明确标记覆盖不完整 | TXT 纯规则可用 |

检查当前机器实际使用的能力（含 OpenVINO 可用设备清单）：

```bash
python scripts/run.py doctor
python scripts/run.py doctor --probe --backend auto --device auto
```

## 推理设备：释放 NPU / GPU

OpenVINO 后端支持 `--device auto|cpu|gpu|npu`（环境变量 `DESENSITIZE_OCR_DEVICE`）。
`auto` 请求 OpenVINO `AUTO` 设备，在 AI PC 上优先使用 NPU/GPU，无 NPU/GPU 时自动回退 CPU；
指定设备失败时自动回退引擎默认设备，绝不阻断脱敏。doctor、serve 健康检查与检测 JSON
都会记录请求设备与 `devices_available`，作为真实使用的证据。

## Agent 调用契约

```bash
# 1. 检测。auto 会优先 OpenVINO，没有 OpenVINO 时回退 ONNX。
python scripts/run.py detect "合同.pdf" -o "合同_detection.json" --ocr-backend auto

# 2. Agent 把 uncertain 列表展示给用户，获得确认后执行。
python scripts/run.py apply "合同.pdf" "合同_detection.json" --include U1,U3

# 3. apply 默认自动复检。也可以单独调用：
python scripts/run.py verify "合同_脱敏.pdf" "合同_detection.json" --include U1,U3
```

退出码约定：`0` 表示成功且复检通过，`1` 表示发现残留，`2` 表示覆盖不完整或参数问题。
与官方指南预留码的映射：`run.ps1` 环境自检失败也用 `1`（对应"平台不支持"）；
本 skill 无自定义模型下载器（权重由 rapidocr 首次运行自动获取），官方预留的 `3`（下载超时）不适用。

Windows 宿主可直接调 `scripts/run.ps1`：首次运行自动创建 venv
（`%USERPROFILE%\.openvino\venv\local-doc-desensitize`，遵循 AIPC local-skill authoring 约定），
镜像优先安装依赖并回退公网 PyPI；设 `DESENSITIZE_NO_INSTALL=1` 可跳过自管环境。
macOS/Linux 宿主直接用 `run.py`。

## 架构说明：HTTP localhost 而非 Windows named pipe

官方 authoring 指南的参考实现使用 Windows named pipe（`\\.\pipe\<skill>`）作为
Client/Server 通道，因为其目标宿主 Marvis 仅运行在 Windows。本 skill 面向
Qoder、WorkBuddy、TRAE Work 等跨平台生产力 Agent（macOS/Windows/Linux），
因此选择 HTTP localhost 作为等价的常驻模型服务协议：

- 协议仅用 Python 标准库实现（`http.server`），无第三方 HTTP 依赖；
- 客户端强制 loopback 校验（域名解析后逐地址检查），非 localhost 端点必须显式 `--allow-remote`；
- 服务端懒加载模型、串行化推理、限制请求大小，健康检查返回实际引擎与设备证据；
- 语义与 named-pipe 版本一致：常驻进程 + 短生命周期客户端，避免每次调用重复加载模型。

两种传输只是通道差异，skill 的入口契约（`run.ps1`/`run.py`）、降级链与隐私边界完全相同。

## 元数据与官方 schema

`info.json` 与 `meta.json` 遵循 [local-ai-skill-authoring](https://github.com/openvino-dev-samples/local-ai-skill-authoring)
的 `file-reference.md` 字段约定（`venv_name`/`python_version`/`mem_need_gb`/`server_alive_timeout`/`models[]`；
`display_name`/`display_description`/`detail_describe`/`icon`/`use_cases`/`author`/`version`）。
有两处有意偏离并注明在文件内：`models[].required_files` 为空（OCR 权重由 rapidocr
内置下载器管理，不经本 skill 分发）；`server_alive_timeout` 为 `-1`（HTTP 服务
不自动过期，由宿主或用户显式停止）。

## 隐私与安全边界

- LLM 与 OCR 默认只允许 localhost；远程端点必须由用户显式传 `--allow-remote`。
- detection JSON 和临时图片含敏感原文，使用受限权限创建；复检未通过时保留供排查。
- PDF 脱敏后完整重写并清理废弃对象，不使用增量保存。
- PPT/Word 图片直接替换源像素，不使用可移动的黑色覆盖形状。
- 没有 OCR 时仍可处理文本层，但只要文档含图片就不会声称“完整脱敏”。