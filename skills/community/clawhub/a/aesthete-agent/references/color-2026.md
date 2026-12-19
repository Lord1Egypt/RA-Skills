# color-2026.md — CSS Color 4/5 + P3 + APCA 建议

> 何时读我:用 OKLCH/color-mix/relative color、做 P3 宽色域、或处理明暗双幕与对比度时。
> 最短路径:3 秒表 → 闸门 → 配方 → 出处。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **CSS Color 4**:`oklch()`/`oklab()`、`color-mix(in oklab,…)`、relative color `rgb(from …)`;插值默认 Oklab。
- **CSS Color 5**:`light-dark()`(2026-04 起含 image 值子特性)、`contrast-color()`(MDN 2026-04 仍是 `tbd-fg`/`tbd-bg` 占位,**只作增强**,对比度仍按 WCAG 2.2 实算)。
- **P3 宽色域**:`color(display-p3 …)` 必须 `@supports` + sRGB 回退;hex/rgb 本身是 sRGB。`color()`/Lab/LCH/Oklab 于 2025-11 批量进入新增,alpha() 精确 2026-09。
- **合规口径**:WCAG 2.2 是硬基线(正文 4.5:1/大文本 3:1/非文本 3:1/焦点 3:1);APCA 只做建议(Lc 90 正文目标 / 75 最低 / 15 可辨非文本,带极性/字号/字重)。
- **暗幕五镜**:纸/夜双幕成对;用 L 分层而非阴影;强调色在暗底提亮;次字降饱和;图像/插图单独换幕。

## 闸门(lint_page 0.45)

| 规则 | 级别 |
|---|---|
| `light-dark()`/`prefers-color-scheme` 但缺 `color-scheme` | P2 |
| `color(display-p3 …)` 未包 `@supports` | P2 |
| `contrast-color(` 使用(tbd 定义) | P2 |

## 配方

- token 根:`color-scheme: light dark`(原生控件/滚动条跟随);六核心面/墨用 `@media (prefers-color-scheme)` 别名。
- 透明变体:`color-mix(in oklab, #hex 12%, transparent)`;hover 面用 a12 步。
- OKLCH 伴生:`--step-XX-role-ok: oklch(L C H)` 直接接线感知空间。
- P3:`background:#HEX; @supports (color:color(display-p3 1 1 1)){background:color(display-p3 …)}`。
- 对比:先 WCAG 2.2 复算,再叠 APCA Lc 作副标注;不用 `contrast-color()` 作为唯一兜底。

## 出处

MDN `<color>`(2026-04-20);Baseline release notes(Oklab/Oklch 2025-11、3+ 色 color-mix/light-dark image 值 2026-04、alpha() 2026-09);APCA Easy Intro(APCA 项目);W3C WCAG 2.2(2024-12-12)。
