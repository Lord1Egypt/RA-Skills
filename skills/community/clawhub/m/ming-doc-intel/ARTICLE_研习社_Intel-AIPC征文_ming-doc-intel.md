# 【Intel AI PC创新应用征文】ming-doc-intel：本地文档情报四色卡片——八官署端侧流水线在 Intel AI PC 上的落地

> 作者：TOP · 提交：魔搭研习社 · 标签：#Intel AI PC #OpenVINO #端侧AI #文档智能
> 一句话：把任意本地文档，在 Intel AI PC 上离线变成「事实蓝卡 / 解释绿卡 / 风险黄卡 / 行动红卡」四色知识报告，数据不出机。

---

## 一、环境配置

### 1.1 硬件规格

| 项目 | 规格 |
|------|------|
| CPU | Intel Core i7-13620H（13 代，x86_64，10 核 16 线程） |
| GPU | Intel UHD Graphics（集成显卡，共享系统内存） |
| NPU | 无独立 NPU（本机为集成方案） |
| 内存 | 16 GB DDR4（实测加载 8B 模型会 OOM，4B 模型可稳定运行） |
| 系统 | Windows 11（Git Bash / PowerShell 环境） |

> 说明：本机是 x86_64 Intel 平台，OpenVINO 全套能力（CPU + GPU）可用；若在 Intel Core Ultra（Meteor Lake+）上运行，还可启用 NPU 设备，推理能效更佳。

### 1.2 软件栈与版本

| 组件 | 版本 | 用途 |
|------|------|------|
| Python | 3.13.12（64 位） | 运行时（**必须 64 位**，OpenVINO 无 32 位包） |
| openvino | 2026.3.0.0 | OpenVINO 运行时（设备枚举、IR 加载） |
| openvino-genai | 2026.3.0.0 | 生成式 API（LLMPipeline、Streamer、GenerationConfig） |
| FastAPI / uvicorn | 最新 | 本地 HTTP 服务（Qoder → client → server） |
| PyMuPDF / pdfplumber | 最新 | 密卷房 PDF 解析（三级 fallback） |
| python-docx | 最新 | DOCX 解析 |
| 模型 | Qwen3-4B-int4-ov（OpenVINO IR, int4 量化, 2.26GB） | 端侧 LLM |

### 1.3 依赖安装步骤

```bash
# 1) 64 位 venv
python3.13 -m venv .venv && source .venv/Scripts/activate

# 2) 安装依赖
pip install openvino-genai openvino fastapi uvicorn PyMuPDF pdfplumber python-docx

# 3) 获取模型（走 HF 镜像；也可从魔搭搜索 OpenVINO/Qwen3-4B-int4-ov 下载）
export HF_ENDPOINT=https://hf-mirror.com
python -c "
from huggingface_hub import snapshot_download
snapshot_download('OpenVINO/Qwen3-4B-int4-ov',
                  local_dir=r'~/.cache/openvino_models/qwen3-4b-int4')
"
```

> **模型说明**：`OpenVINO/Qwen3-4B-int4-ov` 是官方预转换的 OpenVINO int4 IR（INT4 权重 + 量化配置），约 2.26GB，直接喂给 `LLMPipeline` 即可，无需本机再转换，16GB 内存机器可稳定运行。

---

## 二、应用场景说明

### 2.1 解决什么问题

日常工作中，大量知识躺在本地文档里（会议纪要、合同、技术方案、赛事规则……）。要把它们变成「可执行情报」，通常需要：人工阅读 → 提炼事实 → 交叉推理 → 识别风险 → 拆解行动。这一过程费时且容易遗漏；若交给云端大模型，又有**数据出境**与**隐私合规**顾虑。

ming-doc-intel 将这一流程收敛为一个**本地 Skill**：在 Intel AI PC 上离线完成「文档 → 四色卡片知识报告」，并强制**每条卡片溯源到原文依据**，保证输出可验证、可回溯。

### 2.2 创新方向（相对 Baseline 的差异）

| Baseline 方向 | 本项目创新 |
|------|------|
| 单个 OpenVINO Notebook / 单模型调用 | **八官署流水线编排**：密卷房(解析) → 锦衣卫(安全审查) → 通政司(蓝卡事实) → 监察院(绿黄卡推理/风险) → 丞相府(红卡行动) → 军机处(GTD 拆解)，多轮 LLM 调用形成情报闭环 |
| 直接输出文本 | **四色卡片 + 溯源铁律**：蓝卡必附原文依据，绿卡必引用蓝卡，黄卡标风险等级，红卡带负责人/期限/验收 |
| 云端/本地单机推理 | **Skill 封装（Client/Server）**：对外只暴露 `client.py --input <file>`，Qoder 稳定调用，内部自动拉起 FastAPI 服务与 OpenVINO 推理 |
| 无量化约束 | **int4 量化 + Intel GPU 加速**，16GB 内存即可端侧运行，数据不出机 |

### 2.3 面向哪类用户

- **企业知识管理者**：把合同、制度、会议纪要批量情报化，输出可追踪的行动项；
- **合规/风控人员**：快速识别文档中的隐私、许可、安全风险（黄卡自动标 HIGH/MID/LOW）；
- **个人知识库用户**：隐私敏感文档（病历、财务、个人资料）本地处理，不上云；
- **AI PC 开发者**：参考 OpenVINO + 端侧 LLM 的工程化落地范式（量化、设备选择、延迟采集）。

---

## 三、应用运行展示

### 3.1 运行架构

```
┌─────────────┐   HTTP /analyze   ┌──────────────────────────────┐
│  Qoder/CLI   │ ────────────────▶ │  server.py (FastAPI, 8899)   │
│  client.py   │ ◀──────────────── │  └─ orchestrator（八官署）    │
└─────────────┘   JSON report      │      └─ OpenVINOBackend      │
                                   │           └─ Qwen3-4B-int4   │
                                   │              (Intel iGPU)    │
                                   └──────────────────────────────┘
```

调用方式（Qoder 侧只看到这一个命令）：

```bash
python scripts/client.py --input tests/samples/intel_supply_doc.txt
```

### 3.2 实测输出（真实生成，Intel iGPU 推理）

以赛事规则文档为输入，端到端 174 秒生成完整四色卡片（完整内容见 `examples/e2e_card_20260824.md`，渲染预览见 `examples/e2e_card_preview.html`）：

**📘 事实蓝卡（通政司）— 摘 6/12 条**
- 事实1：本次比赛由英特尔（中国）有限公司与魔搭社区联合举办 | 依据：主办双方…联合举办本地 AI Skill 征集赛
- 事实5：工具使用得分点绑定 OpenVINO 量化和 Intel GPU/NPU 加速 | 依据：「工具使用 20%」核心得分点绑定…
- 事实9：禁止提交包含个人隐私的样例文档 | 依据：严禁提交包含个人隐私（身份证号、银行卡号、口令明文）的样例文档
- 事实10：验收环境为 Intel Core Ultra 系列 AI PC（含集成 GPU/NPU）| 依据：…

**📗 解释绿卡（监察院）— 3 条**
- 推理1：合作方技术协同：英特尔与魔搭社区联合举办 AI 技能竞赛，推动产学研技术落地 | 依据：事实1
- 推理3：工具使用绑定：OpenVINO 量化与 Intel 硬件加速绑定评分标准 | 依据：事实5

**📒 风险黄卡（锦衣卫/监察院）— 1 条**
- 风险：个人隐私数据管控风险：禁止提交含身份证号/银行卡号等敏感信息的样例文档 | **HIGH** | 依据：事实9

**📕 行动红卡（丞相府）— 4 条**
- 行动2：确保参赛作品符合 OpenVINO 与 Intel 硬件绑定标准 | 负责人：TOP | 期限：2026-08-31 | 验收：符合绑定标准
- 行动4：在 Intel Core Ultra AI PC 完成端到端运行 | 负责人：TOP | 期限：2026-09-15 | 验收：生成报告及延迟数据

> **📸 真实运行截图**：playwright + 系统 Edge 无头渲染 `e2e_card_preview.html` 的全页高清截图见 `examples/video/card_full.png`，可直接放入技术文。
>
> **🎬 Demo 视频**（73 秒，3.0MB，mp4）：`examples/video/ming-doc-intel_demo.mp4`——5 段（项目介绍 → 一行命令与八官署 → Intel GPU 0.175s 延迟数据 → 真实四色卡片展示 → 结尾）。
> - **配音**：Edge-TTS（zh-CN-XiaoxiaoNeural）分场景生成，按实际时长对齐
> - **字幕（ASS 升级版）**：
>   - **逐句跳现**：每段按 `。！？；` 与 `，、：` 双层断句，16 条事件按字符数比例分配该段时长
>   - **关键词着色**：latency 段"零点一七五/十四个/三十八倍"高亮**黄色**；cards 段"蓝色/绿色/黄色/红色"分别**蓝/绿/黄/红**（呼应四色卡片）；title/outro 关键术语**青色/绿色**
>   - 淡入淡出 `\fad(140,140)` + 38px 微软雅黑 + 描边阴影 + 智能换行
> - **画面（v2 镜头化升级）**：
>   - cards 段：playwright DOM 精确截取 header + 4 个 section（蓝/绿/黄/红）独立特写图，按配音子句时长**轮播**（4.83s 蓝 → 3.21s 绿 → 2.99s 黄 → 4.60s 红），讲解跟着画面走，每张图配 zoompan 1.04 + 5% 横向 pan
>   - 其他段：zoompan 推近 4% + **方向性 pan**（usage 左→右、latency 上→下、outro 右→左）
>   - 左上 "ming-doc-intel" 水印 + 右上 "N/5" 段标
> - 完整可复现脚本：`make_voiceover.py` / `make_frames.py` / `make_ass.py` / `make_video.py`（cards 段截图由 playwright + DOM locator 完成：header + section:nth-of-type(1..4)）

### 3.3 延迟数据（20%「工具使用」核心得分点）

使用 `scripts/benchmark_openvino.py`（streamer 精确测量首字延迟 TTFT），Qwen3-4B-int4 在 Intel i7-13620H 上实测：

| 设备 | 首字延迟 TTFT（中位） | 吞吐 | 200 token 总耗时 |
|------|------|------|------|
| **Intel GPU（UHD Graphics）** | **0.175 s** | **13.9 tok/s** | 14.2 s |
| Intel CPU（全核） | 6.59 s | 7.3 tok/s | 27.3 s |
| **GPU/CPU 对比** | **快 ≈ 38×** | **≈ 1.9×** | 省 ≈ 48% |

- OpenVINO 版本：2026.3.0.0；模型：Qwen3-4B-int4（INT4 量化）；
- 完整原始数据见 `latency_report.json`（GPU，3 次）与 `latency_report_cpu.json`（CPU）；
- 首跑 0.858s 含编译预热，稳态 TTFT 0.16–0.18s —— iGPU 首字延迟远优于 CPU，交互感接近即时。

---

## 四、Skills 运行展示（加分项）

### 4.1 Skill 封装

项目以 `SKILL.md` 为入口声明技能（name / description / 调用协议），对外只暴露一个稳定命令：

```yaml
name: ming-doc-intel
description: 本地文档 → 四色卡片知识报告（数据不出机，OpenVINO int4 加速）
run: python scripts/client.py --input <file>
```

交付物清单：`SKILL.md` + `scripts/`（server/offices/llm_backends/client/benchmark/quantize）+ `templates/four_color_card.md` + `tests/` + `README.md` + `REFERENCE.md`（八官署架构）+ `EXAMPLES.md` + 延迟报告。

### 4.2 Copaw 创空间注入步骤

2. 将本仓库 `SKILL.md` 与 `scripts/` 注入创空间，`run` 字段指向 `client.py`；
3. 在 Copaw 中对话：`ming-doc-intel，分析 tests/samples/intel_supply_doc.txt`，即返回四色卡片 markdown；
4. 截图/录屏该交互过程作为运行展示。

---

## 五、总结与展望

### 5.1 端侧部署心得

1. **64 位 Python 是前提**：OpenVINO 没有 32 位包，系统若默认 32 位 Python 会直接安装失败；
2. **模型规格与内存强相关**：16GB 机器加载 8B-int8（8.2GB）权重到 iGPU 共享内存后，生成阶段直接 OOM 被系统强杀；换 4B-int4（2.26GB）后稳定运行——**选型先看内存预算，再看任务复杂度**；
3. **Qwen3 思考 token 必须处理**：模型默认输出 `<think:hex>…</think:hex>` 推理块，会污染结构化解析，须在 `OpenVINOBackend.generate` 统一剥离，并按步骤给足 token 预算；
4. **iGPU 延迟表现亮眼**：稳态 TTFT 0.175s，适合端侧交互式场景；CPU 首字 6.6s 更适合批处理。

### 5.2 当前局限

- 4B 模型在严格格式跟随上仍有波动（个别轮次卡片条数偏少、黄卡偶发缺失），需靠 prompt 强约束 + 解析兜底；
- TTFT 首跑含编译预热（0.86s），长会话应保持 pipeline 常驻；
- iGPU 共享系统内存，模型并行度受限（单实例已验证，多实例/长上下文需更大内存）。

### 5.3 优化方向

- **NPU 支持**：在 Intel Core Ultra 机型上把 `OPENVINO_DEVICE` 切到 `NPU`，对比能效数据；
- **更长上下文 + 更大模型**：32GB+ 内存机可上 Qwen3-8B-int4，或开启 KV cache 量化；
- **流式输出 + 首字体验**：用 `TextStreamer` 边生成边渲染，首字即见；
- **太史阁检索增强**：接入本地 SQLite 向量缓存（`taishige_recall` 已预留接口），相似文档直接命中历史卡片；
- **多文档批量**：目录遍历 + 流水线并行，形成个人「文档情报库」。

### 附：踩坑记录（Baseline 跑通与工程化）

1. **pip 装不上 openvino** → 系统 Python 是 32 位，换 64 位 venv 解决；
2. **HuggingFace 直连超时** → `HF_ENDPOINT=https://hf-mirror.com` 走镜像，或从魔搭拉取；
3. **openvino_genai streamer 回调** → 旧 API 是 `put_word(token)`，2026.3.0 改为 `write(self, token_id)`，且需返回 `StreamingStatus`；
4. **后台服务与测试进程网络隔离** → Bash 后台任务与前台命令不在同一网络命名空间，改用单进程 TestClient / 同进程 uvicorn 验证 HTTP 链路；
5. **8B 模型 OOM** → 16GB 内存 + iGPU 共享内存的硬约束，详见 5.1。

---

*项目地址：本地仓库 ming-doc-intel · 模型：OpenVINO/Qwen3-4B-int4-ov · 授权：MIT*