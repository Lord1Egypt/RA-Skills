# Platform 2026 — Baseline 分级与渐进增强

> 何时读我:要用 2026 年的新 CSS 特性,或 `lint_page.py` 报「平台」闸时。
> 最短路径:3 秒表 → 判定纪律 → 回退配方。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。
> 口径:2026-12-10;来源=Interop 2026 / Baseline features explorer / WebKit 27.2 / MDN。静态闸是代理,最终以目标浏览器矩阵为准。

## 3 秒表(默认策略)

| 特性 | 2026-12 状态 | 默认策略 |
|---|---|---|
| anchor positioning(`anchor()` / `position-anchor`) | Limited;**Firefox 自 2026-11 阻断** | 仅 `@supports` 内 + 常规定位回退 |
| 类型化 `attr()` | Limited;**Safari 自 2026-09 阻断** | 只用于 `content`;布局值禁止 |
| `calc-size()` / `interpolate-size` | **Firefox/Safari 不支持** | 不用;显式值或 `grid-template-rows: 0fr→1fr` |
| Grid Lanes(旧 masonry) | Safari 26.4+;旧 `masonry` 值更名 | 用 `grid-lanes` / `fit-tolerance`;旧值只作回退 |
| scroll-driven animations(`animation-timeline`) | Interop 2026 重点,支持不齐 | `@supports` + 基础态完整 + reduced-motion |
| View Transitions | 同文档 Baseline;跨文档渐进 | 同文档可默认;跨文档只作增强 |
| container style / scroll-state queries | 2026-05 / 2026-01 新增 | 增强;保留 JS/DOM 回退 |
| `align-content`(块级) | widely 2026-10-16 | 可进默认模板 |
| `text-autospace` | 2025-11 新增 | 增强;`text-spacing-trim` 渐进 |
| `hanging-punctuation` | 2026-05 新增 | 增强;不承载关键信息 |
| `appearance: base-select` | Safari 27+ 为主 | 必须保留原生 `<select>` |
| `if()` / `@function` | 2025 Baseline | 可默认,仍查宿主 |

## 判定纪律(机制)

1. **widely 才进默认模板**;newly/limited 一律 `@supports` + 可用的回退。月度 release notes 的“新增”≠ widely。
2. **无 JS 基础态完整**:增强特性缺席时,页面仍能读、能操作、能过对比度/字号/动效闸。
3. **动画/过渡受 reduced-motion 约束**:scroll-driven、`@starting-style`、View Transitions 都要有退场。
4. **旧名迁移**:`masonry` → `grid-lanes`;`flow-tolerance` → `fit-tolerance`(Safari 27.2)。
5. **不要把 UA 特性当合规手段**:`accent-color`/`contrast-color()` 只作增强,对比度仍按 WCAG 2.2 实算。

## 回退配方

- **anchor → 常规定位**:父级 `position:relative`,浮层 `position:absolute; top/left`,再用 `@supports (position-anchor:--x)` 覆盖为 anchor 版。
- **尺寸动画 → grid 0fr→1fr**:`display:grid; grid-template-rows:0fr; transition:grid-template-rows 300ms`,展开时 `1fr`;子项 `overflow:hidden`.
- **scroll-driven → IntersectionObserver**:基础态用 IO 加 class;`@supports (animation-timeline:scroll())` 内才交给 CSS。
- **跨文档 VT → 普通导航**:`@view-transition{navigation:auto}` 放 `@supports` 或直接不做;链接始终可用。
- **base-select → 原生 select**:先写原生 select,再在 `@supports (appearance:base-select)` 内增强。

## 出处

- Interop 2026(web.dev,2026-02-12);Baseline features explorer(2026-12 访问);WebKit Features in Safari 27.2(2026-10-26);MDN CSS color/value(2026-04-20);W3C WCAG 2.2(2024-12-12);W3C clreq(2026-11-04);DTCG 2025.10(2025-10-28)。
