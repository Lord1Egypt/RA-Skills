# 技术深度文章

> 本文档深入讲解 local-meeting-minutes Skill 的四大核心技术点。

---

## 1. OpenVINO 异构加速

### 技术原理

本 Skill 通过 `optimum-intel` 将 HuggingFace 模型导出为 OpenVINO IR 格式，运行时自动探测可用设备（NPU/GPU/CPU），按优先级选择最优后端。

### 实现细节

**后端探测**（`scripts/backend_selector.py:24-31`）：
```python
def _detect_openvino_devices() -> List[str]:
    from openvino.runtime import Core
    core = Core()
    devices = core.available_devices
    return [d.lower() for d in devices]
```

**优先级排序**：NPU > GPU > CPU，量化档位默认 NPU→INT8、GPU→FP16、CPU→INT8。

**三级回退链**：OpenVINO → ONNXRuntime → PyTorch CPU，确保任何环境下都能运行。

### 流程图

详见 `docs/images/backend_selection.svg`

---

## 2. 幻觉控制回溯

### 技术原理

传统 LLM 直接生成决议/待办，存在幻觉风险（生成逐字稿中不存在的内容）。本 Skill 强制每条决议/待办提供 `source_span` 字段，溯源逐字稿原文片段。

### 实现细节

**source_span 查找**（`scripts/structure_pipeline.py:61-69`）：
```python
def _find_source_span(text: str, segments: List[TranscriptSegment]) -> Optional[SourceSpan]:
    for seg in segments:
        if text[:10] in seg.text or seg.text[:10] in text:
            return SourceSpan(seg.start_ms, seg.end_ms, seg.segment_id)
    return None
```

**未找到 source_span 的决议标记为 `pending_confirm`**，需人工确认。

### 优势

- 可验证：每条决议可追溯到逐字稿原文
- 可审计：source_span 含时间戳与片段 ID
- 可高亮：Web UI 中点击 source_span 可跳转逐字稿对应片段

---

## 3. 断点续算

### 技术原理

基于 SQLite 持久化任务状态与分片进度，长音频处理中断后可从已完成分片续算，而非从头重试。

### 实现细节

**SQLite 表结构**（`scripts/task_store.py:16-38`）：
- `tasks` 表：task_id / file_hash / params_fingerprint / status / current_stage / progress
- `chunk_progress` 表：task_id / chunk_index / status / artifact_path / completed_at

**幂等查询**：`(file_hash, params_fingerprint)` 唯一索引，同一文件+参数命中 `status=success` 直接返回缓存结果。

**续算流程**：
1. 每分片推理前标记 `in_progress`
2. 推理完成立即写 `done` + 中间产物路径
3. 重启时扫描 `status IN ('processing', 'interrupted')` 恢复
4. `get_chunk_progress()` 获取已完成分片，跳过已完成的从下一个续算

---

## 4. 三级降级链

### 技术原理

确保任何硬件环境下都能运行，从最优后端逐级降级。

### 实现细节

**降级路径**（`scripts/backend_selector.py:70-117`）：
```
OpenVINO (NPU > GPU > CPU)
    ↓ _try_load_openvino() 失败
ONNXRuntime
    ↓ _try_load_onnxruntime() 失败
PyTorch CPU
    ↓ _try_load_torch() 失败
ERR_BACKEND_UNAVAILABLE
```

**降级标记**：`Backend.degraded=True`，`warnings` 中追加降级说明。

### 优势

- 100% 可用性：任何环境都能产出纪要
- 透明降级：warnings 中记录降级路径
- 性能自适应：优先使用最优后端