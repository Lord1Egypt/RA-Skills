<!-- Ported from codex-imagegen 1.0.4 (MIT). This skill generates through the ChatGPT website in Ego, not codex exec. -->
# ui-mockup（网站 / App / 控制台设计图）

> 状态：✅ 已实验验证（2026-09-07，落地页设计图对照实验：通用扩写合格，"产品真实感"方向扩写后信息密度反超 Codex App）

## 专业评判标准

- 像真产品，不像海报：有社交证明、微文案、组件状态
- 布局有明确栅格（nav / hero / 侧栏 / 卡片区），留白慷慨
- 一个主色 + 一个强调色，克制使用渐变和玻璃拟态
- 所有文字短、真实、可读（imagegen 文字能力弱，短字符串才能不乱码）

## 六轴要点

- **主体具体化**：写清页面类型（landing page/dashboard）+ 区块清单（nav、hero、播放器、聊天侧栏、卡片区）
- **环境三层**：页面内的组件层级 + 页面外的呈现背景（dribbble 展示底、设备框）
- **光影**：subtle gradient、glassmorphism 高光、底部氛围光斑
- **细节清单**：社交证明（头像堆叠/计数/星级/信任语）、微文案（时间戳、点赞数、输入框占位符）、状态药丸（LIVE、NEW、Auto-enhance）、下拉箭头、↗ 链接箭头、背景波纹纹理
- **风格锚**：modern SaaS aesthetic, high-fidelity dribbble-style UI design
- **约束**：所有字符串必须是短而真实的英文；dark navy + amber 为已验证配色

## 提示词骨架

```
Website design mockup of a landing page for <产品主题>.
Dark theme UI, deep navy background, amber accent color,
top navigation bar with small logo,
<区块清单：hero / player card / chat sidebar / feature cards...>.
Modern SaaS aesthetic, generous spacing, subtle gradient and glassmorphism accents,
high-fidelity dribbble-style UI design, 16:9.
```

## 反模式

- 期待长句文字（必乱码）
- 忘记给"真实产品细节"方向（会产出空模板感的页面）
- 混用两种强调色

## 验证记录

- 2026-09-07：AI 直播平台落地页，三轮对比（CLI 字面 → App → CLI+产品真实感扩写）。扩写方向为"social proof, microcopy, UI state details, background texture"时，信息密度（信任行、时间戳聊天、❤️计数、状态行 1080p·60fps、平台图标）反超 App 版。结论：**UI 领域的扩写方向必须是"产品真实感"，不能是"环境光影"**
