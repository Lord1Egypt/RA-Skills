<!-- Ported from codex-imagegen 1.0.4 (MIT). This skill generates through the ChatGPT website in Ego, not codex exec. -->
# logo（标志 / 图标）

> 状态：✅ 探索气质路线已验证（2026-09-07 压力测试：反白不塌、32px 可辨）；**生产路径仍是 SVG——imagegen 对精确 logo 很弱**

## 核心原则

- logo 的生命在于**精确和可复用**（任意缩放、单色反白、小尺寸可辨）——这正是生图模型的弱项
- **首选路径：不生图。** 让 agent 写 SVG（几何构成可控、可直接用于生产），或用向量工具
- 只有在探索"风格气质"阶段（找感觉、出 moodboard）才值得用 imagegen

## 若用 imagegen 探索气质

- **主体具体化**：一个具象符号 + 抽象几何的组合，不要塞品牌名
- **风格锚**：flat vector logo, geometric, minimal, negative space, single mark on plain background
- **约束**：solid background（不要渐变底干扰形体）、单色或双色、**no text**（imagegen 渲染品牌名字必歪）
- 出图后只看"图形方向对不对"，矢量重制交给 SVG

## 验收

- 形体在 32px 下还认得出吗（缩到极小再看）
- 单色反白后形体是否塌
- 是否有凑数的渐变和伪 3D

## 验证记录

- 2026-09-07：折纸鸟 mark 生成 + 双项压力测试通过——单色反白后负空间完整、形体不塌；32×32px 下仍可辨认为鸟形。结论：该产出达到"气质探索/社交头像"可用水平；用于品牌生产仍需 SVG 重制
