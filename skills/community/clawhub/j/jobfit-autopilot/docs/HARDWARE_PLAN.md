# 本机硬件与本地模型方案

检测日期：2026-08-28。

| 项目 | 实测结果 | 决策 |
| --- | --- | --- |
| CPU | Intel Core i7-13700K（16 核 / 24 线程） | 使用 OpenVINO `CPU` 设备。 |
| 内存 | 31.8 GiB | 足够运行约 1 GiB INT4 模型及 Python 服务；Skill 声明 4 GiB 峰值预算。 |
| Intel GPU | 未检测到 | 不使用 `GPU`。机器上的 AMD GPU 不作为 OpenVINO 演示设备。 |
| Intel NPU | 未检测到 | 不使用 `NPU`。 |
| 当前 Python | 3.14.3，未安装 OpenVINO | `run.ps1` 建立独立 Python 3.11 venv，避免污染现有环境。 |

## 选择的模型

`OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov`，OpenVINO IR + INT4，约 936 MB 下载量。选择原因：

1. 模型卡明确包含中文，适合中文 JD 与中文简历建议。
2. 1.5B INT4 在 32 GB RAM 的 CPU 环境可稳定演示，明显低于数 GB 级 Phi 模型与十几 GB 大模型。
3. 模型由 OpenVINO 发布，支持 `openvino-genai` 的本地 `LLMPipeline`。

运行设备固定优先顺序为 Intel GPU（若未来装入）→ CPU；当前实测为 **CPU**。模型只做 JD 语义补充和自然语言解释；Candidate/Resume 分数始终由确定性 Python 引擎计算。

## 下载与恢复

首次下载进入 `.runtime/models/qwen2.5-1.5b-instruct-int4-ov.partial/`。`config.json`、OpenVINO `.xml/.bin` 与 tokenizer 文件齐全后才会原子改名为正式目录。下载超时返回 exit code 3，之后用 `scripts\run.ps1 --continue` 恢复。

参考：官方模型卡显示该模型为 INT4 OpenVINO 版本、支持中文，且仓库约 936 MB；官方 local-ai-skill-authoring 规范要求声明真实内存预算、优先量化模型并用 `.partial` + 原子改名保护下载。[Qwen OpenVINO model card](https://huggingface.co/OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov)；[authoring reference](https://github.com/openvino-dev-samples/local-ai-skill-authoring)。