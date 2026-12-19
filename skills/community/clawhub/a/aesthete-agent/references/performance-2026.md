# performance-2026.md — CWV 2026 + 资源预算

> 何时读我:做交付前性能收口、字体/图片加载、或 `lint_page.py` 报「性能 2026」时。
> 最短路径:3 秒表 → 闸门 → 配方 → 出处。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **CWV 硬阈值**(p75,分移动/桌面):**LCP ≤2.5s / INP ≤200ms / CLS ≤0.1**;INP 2024 稳定,FID 退役。Lab 只能代理 INP(TBT),最终看 field/CrUX。
- **字体**:`@font-face` 必须 `font-display:swap|optional`;`size-adjust`/`ascent-override`/`descent-override` 对齐回退防 CLS;CJK 按 `unicode-range` 子集;关键子集 `preload`;**禁 `@import` 串行**。
- **图片**:`width`/`height` 必填;首屏外 `loading="lazy"`;AVIF/WebP;LCP 图可 `fetchpriority="high"`。
- **内容可见性**:`content-visibility:auto` 必须配 `contain-intrinsic-size`(否则滚动跳动)。
- **资源预算**:内联 CSS ≤48KB、规则 ≤400、字号档 ≤10(0.39 已建);头部外链样式 ≤3;头部 `<script src>` 必须 `defer`/`async`。
- **渐进项**:Speculation Rules、103 Early Hints、View Transitions 性能优化都属增强,不进基线。

## 闸门(lint_page 0.47)

| 规则 | 级别 |
|---|---|
| `@font-face` 缺 `font-display` | P2 |
| CSS `@import` | P2 |
| 头部 `rel=stylesheet` >3 | P2 |
| 头部 `<script src>` 无 defer/async | P2 |
| >3 张 `<img>` 未设 `loading` | P2 |
| `<img>` 缺 width/height | P2 |
| `content-visibility:auto` 无 `contain-intrinsic-size` | P2 |

## 配方

- 字体:`@font-face{font-family:"Brand";src:url(x.woff2) format("woff2");font-display:swap;size-adjust:92%;ascent-override:90%;descent-override:24%;unicode-range:U+4E00-9FFF,U+3000-303F}`。
- 图片:`<img src="x.avif" width="800" height="600" loading="lazy" alt="…">`;LCP 图去掉 lazy。
- 脚本:`<script src="app.js" defer>`;关键内联脚本放 body 末尾。
- 长列表:`content-visibility:auto; contain-intrinsic-size:1px 600px;`。

## 出处

web.dev Core Web Vitals(最后更新 2024-10-31;LCP/INP/CLS 阈值与 p75 口径);2026 年是否有新指标/阈值:本轮官方页未更新(GAP,不擅改闸)。
