# ming-doc-intel · 本地文档情报四色卡片生成 Skill

英特尔 × 魔搭社区 **Production AI Skills 大赛（第三期）** 参赛作品。
将「明朝内阁式」八官署 Agent 体系收敛为**单一本地 Skill**，对外暴露为
「本地文档 → 四色卡片知识报告」生产力技能，内部用 Client/Server 架构跑完整八官署流水线。

> 一句话价值：拖一份文档给 Qoder，本地调用 Skill，输出 事实蓝卡 / 解释绿卡 /
> 风险黄卡 / 行动红卡 四色知识报告，**全程数据不出机**。

## 目录结构

```
ming-doc-intel/
├── SKILL.md                 # 必需：Qoder/魔搭 Skill 元信息 + 指令
├── README.md                # 本文件
├── REFERENCE.md             # 八官署架构详述（可选）
├── EXAMPLES.md              # 四色卡片样例（可选）
├── ARTICLE_研习社_*.md      # 魔搭研习社技术文（赛事交付物）
├── scripts/
│   ├── server.py            # 本地 FastAPI 服务（默认 127.0.0.1:8899）
│   ├── offices.py           # 八官署流水线逻辑（LLM 可插拔）
│   ├── llm_backends.py      # OpenVINO 主 / 知易Genie 局域网降级
│   ├── client.py            # Skill 调用客户端
│   ├── quantize_model.py    # 模型脚本：HF 模型 → OpenVINO int4（optimum-intel）
│   ├── benchmark_openvino.py# 延迟基准：streamer 精确测 TTFT / 吞吐，产出 latency_report.json
│   └── start_server.sh      # 启动脚本（含设备选择）
├── templates/
│   └── four_color_card.md   # 四色卡片输出模板
├── examples/
│   ├── e2e_card_20260824.md      # Intel GPU 实测生成的四色卡片（运行展示）
│   ├── e2e_card_preview.html     # 渲染预览（可直接截图）
│   └── video/                    # Demo 视频（73s，ASS 逐句字幕+配音+zoompan）
│       ├── ming-doc-intel_demo.mp4
│       ├── card_full.png         # playwright 真实截图
│       ├── voiceover.yaml        # 配音稿
│       ├── subtitles.ass         # 升级版字幕（逐句+关键词着色）
│       └── make_*.py             # 可复现脚本
├── latency_report.json      # Intel GPU 实测延迟（TTFT 0.175s / 13.9 tok/s）
├── latency_report_cpu.json  # Intel CPU 对比
└── tests/
    ├── test_offices.py      # 9 个测试：解析/安全/编排/OpenVINO 后端冒烟
    └── samples/             # 端到端样例文档
```

## 快速开始（Intel AI PC）

```bash
# 1. 安装依赖（OpenVINO 推理 + FastAPI）
pip install openvino-genai fastapi uvicorn

# 2. 准备模型：Qwen3-4B int4（OpenVINO 格式）
#    放置到 ~/.cache/openvino_models/qwen3-4b-int4，或设置 OPENVINO_MODEL_DIR 指向模型目录
#    （可用 scripts/quantize_model.py 自行量化，或直接下载官方 OpenVINO/Qwen3-4B-int4-ov）

# 3. 启动服务端
bash scripts/start_server.sh

# 4. 调用
python scripts/client.py --input demo.pdf
```

## 降级：局域网「知易」Genie 服务

当 Intel 机未装 OpenVINO 模型时，自动回退到局域网内「知易」系统的 Genie 推理服务
（高通 NPU 上的 Qwen2.5-VL / llama3.2-3B，端口 8910）。数据仍在本地局域网，不出域。

```bash
export ZHIYI_GENIE_URL="http://192.168.1.50:8910"   # 改为你高通机器的局域网 IP
bash scripts/start_server.sh
```

> 注意：`ZHIYI_GENIE_URL` 的实际接口形状（OpenAI 兼容 `/v1/chat/completions`
> 或自有 `/api/generate`）请在 `llm_backends.py:GenieBackend` 中按你机器实际情况对齐。

## 评分要点对齐

| 赛道维度 | 本 Skill 对应做法 |
|---------|------------------|
| 场景价值 30% | 聚焦企业合同审查 / 投行研报情报提取具体场景 |
| 商用生产力 30% | 被 Qoder 稳定调用，错误处理完备（模型加载失败→CPU/Genie 降级） |
| 工具使用 20% | OpenVINO 量化 + Intel GPU/NPU 加速 + 实测延迟数据 |
| 文章质量 10% | 魔搭研习社技术文（见 EXAMPLES/REFERENCE） |
| 传播 5% | 架构图 + 四色卡片样例发社区 |

## 发布到魔搭

1. `zip -r ming-doc-intel.zip ming-doc-intel/`
2. 魔搭 Skills 中心发布，打 `AI PC` + `Intel AI PC` 标签
3. 配套技术文发魔搭研习社，打 `英特尔` `#openvino` `#魔搭` `#agentic` `#skills` `#qoder`