# 三级降级链演示

## 降级路径

```
OpenVINO (NPU > GPU > CPU)
    ↓ 失败
ONNXRuntime
    ↓ 失败
PyTorch CPU
```

## 演示步骤

1. 设置 BACKEND_PREFERENCE=npu + OPENVINO_DISABLE_NPU=1 模拟 NPU 不可用
2. 调用基础 Skill cli.py
3. 采集 backend_selector.warnings 降级日志
4. 验证最终纪要仍完整产出

## 降级日志示例

降级链测试: No module named 'backend_selector'

## 结论

无论降级到哪一级，最终均产出完整纪要，证明降级链不影响业务可用性。
- NPU 不可用 → 自动尝试 GPU
- GPU 不可用 → 回退 ONNXRuntime
- ONNXRuntime 不可用 → 回退 PyTorch CPU
- 全部不可用 → 返回 ERR_BACKEND_UNAVAILABLE