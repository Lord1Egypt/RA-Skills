<!-- Ported from codex-imagegen 1.0.4 (MIT). This skill generates through the ChatGPT website in Ego, not codex exec. -->
# architecture-interior（建筑室内空间摄影）

> 状态：✅ 已实验验证（2026-09-07，极简阅读室场景一次通过：一点透视/材质对比/长影全部呈现）

## 专业评判标准

建筑/室内摄影师看什么？
- 空间几何与透视（一点/两点透视，线条是否横平竖直）
- 材质对比（混凝土 vs 木材 vs 玻璃的冷暖对话）
- 自然光的进入方式（方向、投影长度、光斑形状）
- 人的比例尺（人物让空间可感知）
- 杂物纪律（真实空间但极简，没有视觉噪音）

## 六轴要点

- **主体具体化**：空间类型 + 家具锚点（"阅读室" → "通高书架 + 长橡木桌 + 吊灯阵列"）
- **环境三层**：近景（地面反光/桌角）→ 中景（家具与柱）→ 远景（窗与天光）
- **光影**：清晨/黄昏低角度光穿过全高窗，长影投在地面；室外绿植入画平衡冷暖
- **细节清单**：柱子肌理、书架陈列节奏、吊灯的重复韵律、地面接缝
- **风格锚**：editorial interior design magazine style, wide angle, one-point perspective
- **约束**：no text；横平竖直（畸变控制）

## 提示词骨架

```
Architectural interior photography of <空间类型+家具锚点>,
<材质组合>. <时段+光线方向+投影描述>. <人物比例尺>.
Wide angle, one-point perspective, editorial interior design
magazine style. No text. 16:9.
```

## 反模式

- 广角畸变失控（垂直线外八）
- 只写"现代简约风格"不给材质组合（混凝土/木/金属要有冷暖对话）
- 忘记放人物比例尺（空间尺度感全无）

## 验证记录

- 2026-09-07：极简阅读室（通高书架+长桌+柱列+晨光长影+独读者），一次通过四维验收；一点透视与材质冷暖对比准确
