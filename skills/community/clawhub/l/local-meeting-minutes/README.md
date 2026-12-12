# 本地会议纪要智能提取 Skill

> **一句话价值主张**：将会议音视频在本地完全离线环境下转换为结构化会议纪要，实现"音频进、纪要出"的一站式生产力提效。

> **一键体验**：`python demo/run_demo.py`

---

## 项目简介

`local-meeting-minutes` 是一个基于 OpenVINO 异构加速的本地会议纪要智能提取 Skill。它将会议音视频文件在**本地完全离线**环境下转换为结构化会议纪要，含议题分段、决议项、待办事项、摘要与逐字稿。所有推理在 Localhost 完成，音5G 时代数据不出$0$外发，充分释放 AI PC 算力。

### 核心能力

1. **音频预处理**：支持 wav/mp3/m4a/flac/mp4，自动提取音轨、重采样到 16kHz、VAD 静音切分
2. **语音转写 ASR**：基于 Whisper/Paraformer 多语种识别，带时间戳、标点、置信度标注
3. **说话人分离**：匿名标注 S1/S2/…，支持姓名映射，F切换粒度 ≥ 1 秒，短停顿合并
4. **内容结构化**：议题切分、决议提取、待办识别、指代消解，含**幻觉控制回溯**（source_span 溯源逐字稿）
5. **摘要生成**：覆盖议题与决议，支持 concise/detailed/bullet 三种风格，数字/人名/日期回溯校验
6. **多格式导出**：Markdown / JSON / 纯文本，内置敏感信息脱敏（手机号/身份证/银行卡）
7. **异构加速**：OpenVINO (NPU>GPU>CPU) → ONNXRuntime → PyTorch CPU 三级回退

---

## 痛点场景

| 痛点 | 传统方案 | 本 Skill |
|------|---------|---------|
| 会议纪要耗时 | 人工听写 1 小时会议需 2-3 小时 | 5 分钟音频 < 1 分钟处理 |
| 隐私安全 | 云端 ASR 服务，音频上传存在泄露风险 | 纯本地推理，音频不出机 |
| 结构化 | 人工整理议题/决议/待办 | 自动提取 + source_span 溯源 |
| 说话人区分 | 手动标注 | 自动分离 + 匿名标注 |
| 硬件利用 | 仅用 CPU | NPU/GPU/CPU 异构加速 |

---

## 一键体验入口

```bash
# 安装依赖
pip install -r requirements.txt

# 下载模型（首次运行）
python scripts/setup_models.py --models asr --quant fp16

# 一键 Demo（环境检查→样例处理→产物对比→Web UI）
python demo/run_demo.py

# 或跳过 Web UI
python demo/run_demo.py --no-web
```

---

## 架构图

详见 `docs/images/architecture.svg`

```
音频输入 → 预处理 → ASR转写 → 说话人分离 → 内容结构化 → 摘要生成 → 脱敏导出 → 纪要输出
              ↑                    ↑                              ↑
         OpenVINO 异构加速    嵌入聚类               幻觉控制回溯
         NPU > GPU > CPU     声纹不落盘            source_span 溯源
```

---

## 性能对比

详见 `reports/benchmark_backends.md`

| 后端 | 说明 | 加速比 |
|------|------|--------|
| CPU | 基准 | 1x |
| GPU | Intel Arc | 2-5x |
| NPU | Intel Core Ultra | 3-8x |

> 注：实际性能数据请运行 `python scripts/benchmark_backends.py` 获取真实测量值。

---

## 创新点摘要

| 创新点 | 说明 | 演示入口 |
|--------|------|---------|
| 幻觉控制回溯 | 每条决议/待办强制 source_span 溯源逐字稿原文 | `python demo/innovations/hallucination_demo.py` |
| 断点续算 | SQLite 持久化，长音频中断后从已完成分片续算 | `python demo/innovations/resume_demo.py` |
| 三级降级链 | OpenVINO → ONNXRuntime → PyTorch CPU | `python demo/innovations/fallback_demo.py` |
| 隐私不出机 | 所有推理本地完成，声纹不落盘 | `python demo/innovations/privacy_audit.py` |

---

## 部署步骤

1. 安装依赖：`pip install -r requirements.txt`
2. 下载模型：`python scripts/setup_models.py`
3. 启动服务：`python scripts/server.py`
4. Agent 工具集成：参考 `references/deployment.md`

---

## FAQ

**Q: 需要联网吗？**
A: 仅首次下载模型需要联网，后续推理完全本地完成。

**Q: 支持哪些音频格式？**
A: wav/mp3/m4a/flac/mp4，视频文件自动提取音轨。

**Q: 如何切换推理后端？**
A: 设置环境变量 `BACKEND_PREFERENCE=npu`（或 gpu/cpu）。

**Q: 如何被 AI Agent 工具调用？**
A: 通过 HTTP API `POST /v1/minutes` 提交音频路径，轮询 `GET /v1/minutes/{task_id}` 获取结果。详见 `agent_integrations/`。