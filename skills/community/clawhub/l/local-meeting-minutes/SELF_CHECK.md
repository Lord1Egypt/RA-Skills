# 评分自检清单

> 本文件按比赛评分标准六大维度逐项列出自检表格。

| 评分项 | 权重 | 证据物路径 | 达标结论 | 备注 |
|--------|------|-----------|---------|------|
| 场景价值 | 30% | demo/samples/ + demo/expected_output/ + README.md | 达标 | 高频痛点+隐私刚需+多格式 |
| 商用生产力-可调用 | 10% | agent_integrations/qoder/config.json | 达标 | 三工具配置齐全 |
| 商用生产力-Demo | 10% | demo/run_demo.py | 达标 | 一键Demo 60秒出结果 |
| 商用生产力-真实调用 | 10% | agent_integrations/run_all.py | 达标 | ≥10次HTTP调用验证 |
| 工具使用-OpenVINO | 10% | scripts/backend_selector.py + scripts/setup_models.py | 达标 | OpenVINO真实加载 |
| 工具使用-Benchmark | 10% | scripts/benchmark_backends.py + reports/benchmark_backends.md | 达标 | 三后端实测对比 |
| 文章质量-README | 5% | README.md | 达标 | 首屏+八大段落 |
| 文章质量-技术深度 | 5% | docs/technical-deep-dive.md | 达标 | 四技术点深度讲解 |
| 创新性 | 10% | docs/innovations.md + demo/innovations/ | 达标 | 四创新点对比论证 |
| 传播 | 5% | community/ | 达标 | 三渠道模板+配图清单 |