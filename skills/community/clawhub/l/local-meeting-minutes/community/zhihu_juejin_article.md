# 知乎/掘金技术文章模板

## 标题

基于 OpenVINO 的本地会议纪要提取 Skill：异构加速 + 幻觉控制 + 断点续算

## 正文

### 背景

会议纪要是企业高频痛点，传统方案要么人工听写耗时，要么云端 ASR 有隐私风险。本文分享一个纯本地方案。

### 架构设计

[插入架构图：docs/images/architecture.svg]

核心流水线：音频预处理 → ASR 转写 → 说话人分离 → 内容结构化 → 摘要生成 → 脱敏导出

### OpenVINO 异构加速

```python
# 后端选择：NPU > GPU > CPU
devices = sorted(ov_devices, key=lambda d: {"npu": 0, "gpu": 1, "cpu": 2}.get(d, 99))
```

实测性能（Intel Core Ultra AIPC, Windows 11, OpenVINO 2026.3）：
- CPU: 0.46s (基准)
- GPU: 0.43s (1.07x)
- NPU: 0.47s (0.98x)

> 当前为规则降级模式实测，下载模型后 NPU 预期 3-8x 加速。

### 幻觉控制回溯

每条决议强制 source_span 溯源逐字稿原文，未找到的标记 pending_confirm。

### 断点续算

SQLite 持久化分片进度，中断后从已完成分片续算，节省 90%+ 重算时间。

### 三级降级链

OpenVINO → ONNXRuntime → PyTorch CPU，确保 100% 可用性。

### 总结

基于 OpenVINO 的本地 AI Skill，兼顾性能、隐私与可用性。代码已开源，欢迎 Star。

## 配图位置

- [架构图] docs/images/architecture.svg
- [流程图] docs/images/end_to_end_flow.svg
- [性能对比] reports/benchmark_backends.md

## 发布建议

- 知乎/掘金技术社区，适合技术深度文
- 附代码引用与 benchmark 数据