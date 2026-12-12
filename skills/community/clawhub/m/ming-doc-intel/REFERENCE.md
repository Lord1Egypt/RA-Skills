# ming-doc-intel · 八官署架构详述

> 配套 SKILL.md / README.md。本文解释「明朝内阁式」八官署如何收敛为单一 Skill 的内部流水线。

## 1. 设计原则：单一 Skill，内部八官署

比赛要求交付**一个可被稳定调用的本地 Skill**。我们让 Qoder / 魔搭 Copaw 只看到一个干净入口
`ming-doc-intel`；真正的复杂度藏在 Skill 内部的 Client/Server 架构里：

```
Qoder / Copaw
    │  (只看到这一个 Skill：ming-doc-intel)
    ▼
client.py  ──HTTP──▶  server.py (FastAPI, 127.0.0.1:8899)
                          │
                          ▼
                    offices.py (八官署编排)
                          │
            ┌─────┬─────┬─────┬─────┬─────┐
            ▼     ▼     ▼     ▼     ▼     ▼
          锦衣卫 密卷房 通政司 监察院 丞相府 军机处/太史阁
            │     │     │     │     │     │
            └─────┴──▶ llm_backends.py ◀──┘
                          │
              ┌───────────┼────────────┐
              ▼           ▼            ▼
        OpenVINO(int4)  Genie(局域网)  Dummy(测试)
        Intel GPU/CPU   高通NPU@8910   无模型占位
```

**关键约束**：主推理路径必须是 OpenVINO（Intel 加速），这是赛道「工具使用 20%」的硬得分点；
任何路径都禁止默认回落公网 LLM，保证**数据不出机 / 不出域**。

## 2. 八官署职责映射

| 官署 | 角色 | 模块 / 实现 | 失败处理 |
|------|------|------------|----------|
| 指挥使 | 编排主服务 | `server.py` FastAPI + `offices.orchestrate` | 4xx/5xx 转 HTTP 状态码 |
| 锦衣卫 | 安全扫描拦截 | `offices.jinyiwei_scan` 本地正则（身份证/密钥/注入） | 命中即阻断，返回 403 |
| 密卷房 | 文档解析 | `offices.mijuanfang_parse` 多格式→纯文本（fitz→pdfplumber→mineru；docx→python-docx→mammoth） | 无可用解析器抛 422 |
| 通政司 | 事实提取 | LLM 通道一 → 蓝卡 | — |
| 监察院 | 合规/逻辑 | LLM 通道二 → 绿卡 + 黄卡（风险分级 HIGH/MID/LOW） | — |
| 丞相府 | 决策建议 | LLM 通道三 → 红卡 | — |
| 太史阁 | 检索/缓存 | 本地 SQLite + 轻量索引（骨架占位，真实环境接 card_embeddings） | 空结果不阻断 |
| 军机处 | 任务拆解 | `offices.junjichu_breakdown` 红卡→GTD 任务（负责人/期限/验收） | — |

## 3. 四色卡片与「溯源铁律」

每张卡片是结构化对象 `{color, title, body, refs[]}`：

- 📘 **事实蓝卡**：可验证事实，须附原文依据。
- 📗 **解释绿卡**：因果/背景推理，**必须引用蓝卡**。
- 📒 **风险黄卡**：合规/安全风险，标注 HIGH/MID/LOW。
- 📕 **行动红卡**：可执行行动项，**必须引用绿/蓝卡**，并产出 GTD 任务。

溯源保证报告可追溯、可审计——这是「情报」而非「胡编」的根本。

## 4. LLM 后端可插拔

`llm_backends.py` 定义统一接口 `LLMBackend.generate(prompt) -> str`，三种实现：

1. **OpenVINOBackend**（主）：`openvino_genai.LLMPipeline`，设备由 `OPENVINO_DEVICE`
   （默认 `GPU`，即 Intel 集成显卡 iGPU）选择；`OPENVINO_MODEL_DIR` 指定 int4 IR 路径。
   每次 `generate` 记录 `last_stats`（设备 / 耗时 / tok/s），供延迟报告使用。
2. **GenieBackend**（局域网降级）：访问 `ZHIYI_GENIE_URL`（默认 `http://192.168.1.50:8910`，
   高通 NPU 上的 Qwen2.5-VL/llama3.2-3B），仅局域网、不出域。
3. **DummyBackend**（测试占位）：无模型时返回提示，保证流水线可跑通。

`get_backend()` 按序探测：OpenVINO → Genie → Dummy；可用 `MING_DISABLE_OPENVINO=1`
强制跳过 OpenVINO（例如纯开发验证）。

## 5. 量化与延迟（20% 工具分核心）

- 量化脚本：`scripts/quantize_model.py`（将 HF 基座转 OpenVINO int4 IR）。
- 延迟基准：`scripts/benchmark_openvino.py`（流式测 TTFT / tok/s，输出 `latency_report.json`）。
- 实测数据见 `latency_report.json` 与魔搭研习社技术文。