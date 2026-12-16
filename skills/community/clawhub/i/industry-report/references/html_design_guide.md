# HTML 报告设计规范

行业分析报告 HTML 版的完整设计规范。生成 HTML 报告时参照此文档确保设计一致性。

## 总体原则

- **单文件交付**：所有 CSS、JS 内联，无外部依赖（CDN、字体、图标库等）
- **暗色主题**：背景近黑，文字浅灰/白，强调色蓝色（`#0a84ff`）
- **响应式布局**：桌面端优先，768px 断点适配移动端
- **苹果设计风格**：SF Pro Display 字体族、圆角卡片、微妙渐变、hover 动效

## CSS 变量体系

```css
:root {
  --bg: #0a0a0c;            /* 主背景 */
  --surface: #16161a;        /* 卡片/面板背景 */
  --surface-2: #1e1e24;      /* 表头/次要面板 */
  --surface-3: #2a2a32;      /* 悬停态 */
  --border: rgba(255,255,255,0.08);  /* 常态边框 */
  --border-strong: rgba(255,255,255,0.15); /* 悬停边框 */
  --text: #f5f5f7;           /* 主文字 */
  --text-secondary: #a1a1a6; /* 次要文字 */
  --text-tertiary: #6e6e73;  /* 辅助文字 */
  --accent: #0a84ff;         /* 主强调色（蓝） */
  --green: #30d158;          /* 正向指标（绿） */
  --orange: #ff9f0a;         /* 警示/中风险（橙） */
  --red: #ff453a;            /* 高风险/错误（红） */
  --purple: #bf5af2;         /* 新能源/创新（紫） */
  --teal: #64d2ff;           /* 水域/信息（蓝绿） */
  --radius: 16px;            /* 大圆角 */
  --radius-sm: 10px;         /* 小圆角 */
}
```

**中国股市配色惯例**：涨 → 红色（`--red`），跌 → 绿色（`--green`）。涉及股价/涨跌幅数据时遵循此惯例。

## 页面结构

### Hero 区

```html
<div class="hero">
  <div class="hero-tag">标签文字</div>
  <h1>报告标题</h1>
  <p class="subtitle">副标题/报告摘要</p>
  <div class="hero-meta">
    <span><span class="dot"></span> 报告日期：YYYY年M月</span>
    <span><span class="dot"></span> 行业分类：XXX</span>
    <span><span class="dot"></span> 区域：XXX</span>
  </div>
</div>
```

Hero 区使用 `radial-gradient` 渐变背景，营造视觉深度。`.hero-tag` 为蓝色标签徽章，`.hero h1` 使用 `linear-gradient(135deg, #fff, #a1a1a6)` + `background-clip: text` 实现渐变文字。

### Sticky 导航栏

```html
<div class="nav-bar">
  <a href="#s1">章节1</a>
  <a href="#s2">章节2</a>
  ...
</div>
```

- `position: sticky; top: 0; z-index: 100`
- 背景 `rgba(10,10,12,0.85)` + `backdrop-filter: blur(20px)`（毛玻璃效果）
- 链接 hover 时 `background: var(--surface-2)`
- 隐藏滚动条（`scrollbar-width: none`）

### 内容区

```html
<div class="container">
  <div class="section" id="s1">
    <div class="section-num">01</div>
    <h2>章节标题</h2>
    <p>正文段落</p>
    <!-- 组件 -->
  </div>
</div>
```

- `.container`: `max-width: 920px; margin: 0 auto; padding: 0 40px`
- `.section`: `padding: 64px 0; border-bottom: 1px solid var(--border)`
- `.section-num`: 蓝色编号，`font-size: 13px; font-weight: 600; color: var(--accent)`
- 章节间用 `border-bottom` 分隔，最后一个章节无分隔线

## 组件样式

### 数据卡片网格（stat-grid）

```html
<div class="stat-grid">
  <div class="stat-card">
    <div class="stat-value accent">14.37亿元</div>
    <div class="stat-label">2025年规上企业总产值</div>
  </div>
</div>
```

- 网格：`grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px`
- 卡片：`background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 24px`
- hover: `transform: translateY(-2px); border-color: var(--border-strong)`
- `.stat-value` 颜色类：`.accent`(蓝)、`.green`(绿)、`.orange`(橙)、`.teal`(蓝绿)、`.purple`(紫)

### 样式化表格（data-table）

```html
<table class="data-table">
  <thead><tr><th>列1</th><th>列2</th></tr></thead>
  <tbody><tr><td>数据1</td><td>数据2</td></tr></tbody>
</table>
```

- 表头：`background: var(--surface-2); color: var(--text-secondary); font-size: 13px; font-weight: 600`
- 数据行：`color: var(--text-secondary); border-bottom: 1px solid var(--border)`
- hover: `background: var(--surface); color: var(--text)`
- 表头首尾列圆角：`border-radius: var(--radius-sm)`

### 高亮提示框（callout）

```html
<div class="callout">
  <div class="callout-title">核心定位</div>
  <p>高亮内容</p>
</div>
```

- 背景：`linear-gradient(135deg, rgba(10,132,255,0.08), rgba(191,90,242,0.05))`
- 边框：`1px solid rgba(10,132,255,0.2)`
- 标题色：`var(--accent)`
- 警示变体 `.callout.warning`：橙色渐变+橙色标题

### 信息卡片（info-card）

```html
<div class="info-card">
  <div class="info-card-title">
    <span class="icon" style="background:rgba(10,132,255,0.15);color:var(--accent);">●</span>
    标题文字
  </div>
  <p>内容</p>
</div>
```

- 图标 `.icon`：28×28px 圆角方块，背景色对应语义（蓝=信息、绿=正向、橙=警示、红=高风险）

### 标签徽章（tag）

```html
<span class="tag tag-blue">龙头企业</span>
<span class="tag tag-green">海外订单</span>
<span class="tag tag-orange">赛道拓展</span>
<span class="tag tag-purple">新能源</span>
<span class="tag tag-red">外资垄断</span>
```

- 基础：`padding: 3px 10px; border-radius: 100px; font-size: 12px; font-weight: 500`
- 各色标签背景为对应色15%透明度

### 要点列表（feature-list）

```html
<ul class="feature-list">
  <li><strong>要点标题：</strong>要点内容</li>
</ul>
```

- 无序号，左侧蓝色圆点指示器（`::before` 6px 圆点）
- 每项 `border-bottom: 1px solid var(--border)`，最后一项无
- `padding-left: 28px`（为圆点留空间）

### 流程步骤（process-steps）

```html
<div class="process-steps">
  <div class="process-step">
    <div class="step-number">1</div>
    <div class="step-content">
      <h4>步骤标题</h4>
      <p>步骤内容</p>
    </div>
  </div>
</div>
```

- 编号圆圈：36×36px，蓝色边框+蓝色背景+蓝色文字
- 步骤间 `border-bottom: 1px solid var(--border)` 分隔

### 时间线（timeline）

```html
<div class="timeline">
  <div class="timeline-item">
    <div class="timeline-date">2026年7月</div>
    <div class="timeline-content">内容</div>
  </div>
</div>
```

- 左侧竖线（`::before` 2px `var(--border-strong)`）
- 节点圆点（`::before` 12px 圆，蓝色边框+暗色填充）
- 日期行蓝色加粗

## 响应式断点

```css
@media (max-width: 768px) {
  .hero { padding: 60px 24px 48px; }
  .hero h1 { font-size: 32px; }
  .hero .subtitle { font-size: 16px; }
  .container { padding: 0 24px; }
  .section { padding: 48px 0; }
  .section h2 { font-size: 24px; }
  .stat-grid { grid-template-columns: 1fr 1fr; }
  .nav-bar { padding: 10px 24px; }
}
```

## 字体族

```css
font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display",
  "Helvetica Neue", "PingFang SC", "Microsoft YaHei", sans-serif;
```

优先使用系统原生字体，中文回退 PingFang SC / 微软雅黑。不引入任何外部字体。

## 页脚

```html
<div class="footer">
  <p>报告名称 · YYYY年M月编制</p>
  <p style="margin-top:8px;">数据来源：XXX、XXX等公开资料</p>
</div>
```

- `padding: 48px 40px; text-align: center; border-top: 1px solid var(--border)`
- 文字色 `var(--text-tertiary)`，字号 13px
