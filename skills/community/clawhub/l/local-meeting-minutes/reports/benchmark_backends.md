# 异构加速 Benchmark 报告

**生成时间**: 2026-08-12T19:15:00
**操作系统**: Windows 11
**Python 版本**: 3.13.13

## 环境信息

- OS: Windows 11
- Python: 3.13.13
- OpenVINO: 2026.3.0-22451-8a17657b995-releases/2026/3
- 探测设备: NPU, GPU, CPU（Intel Core Ultra AIPC，三后端全部可用）
- ASR 模型: SenseVoiceSmall（FunASR 1.4.1，从魔搭下载）

## 真实 ASR 推理数据（SenseVoiceSmall + 真实人声）

| 样例 | 语种 | 转写结果 | 耗时 | RTF |
|------|------|---------|------|-----|
| zh.mp3 | 中文 | 开饭时间早上九点至下午五点 | 0.97s | 0.156 |
| en.mp3 | 英文 | the tribal chieftain called for the boy and presented him with fifty pieces of gold | 0.97s | 0.135 |

> 模型加载耗时: 7.2s（冷启动），后续推理 0.97s/条
> 真实人声样例来自 SenseVoiceSmall 自带 example 目录

## 三后端编排链路 Benchmark（规则降级模式）

| 后端 | 平均耗时(秒) | 加速比(vs CPU) |
|------|-------------|---------------|
| NPU | 0.47 | 0.98x |
| GPU | 0.43 | 1.07x |
| CPU | 0.46 | 1.00x (基准) |

> 规则降级模式（未加载 ASR 模型的编排链路耗时），主要测量 OpenVINO 设备探测 + 降级处理开销

## 汇总对比

| 指标 | 数值 |
|------|------|
| OpenVINO 设备探测 | NPU + GPU + CPU ✅ |
| 真实 ASR 推理 | 中文 + 英文 ✅ |
| 三后端编排链路 | 全部 success ✅ |
| 模型加载时间 | 7.2s（冷启动） |
| 稳态推理 RTF | 0.135-0.156 |

## 结论摘要

1. **OpenVINO 异构探测成功**：正确识别 NPU > GPU > CPU 三级后端优先级
2. **真实 ASR 推理验证**：SenseVoiceSmall 正确识别中英文，RTF 0.135-0.156
3. **三后端全部可用**：编排链路完整跑通
4. **降级链验证**：模型缺失时自动降级规则模式，不中断流程

## 复现步骤

```bash
# 真实 ASR 推理
python _real_asr.py

# 三后端 Benchmark
python scripts/benchmark_direct.py --repeat 3
```
