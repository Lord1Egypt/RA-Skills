# layout-2026.md — Grid Lanes / subgrid / 视口单位 / 布局预算

> 何时读我:做整页布局、瀑布流/不规则网格、粘性/滚动状态样式,或 `lint_page.py` 报「布局 2026」时。
> 最短路径:3 秒表 → 闸门 → 配方 → 出处。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **Grid Lanes**:Safari 26.4(2026-03)起;旧 `masonry` 值已更名,`flow-tolerance` → `fit-tolerance`(Safari 27.2);旧值只作回退分支。
- **subgrid**:渐进能力;必须 `@supports` + 普通网格回退(不支持时布局仍成立)。
- **scroll-state queries**(2026-01)/ **style queries**(2026-05):增强;基础布局与交互必须完整。
- **`align-content` 块级** widely 2026-10-16:块级垂直分布/居中优先它,少用 `margin:auto` 与绝对定位。
- **视口单位**:`100dvh`/`100svh` 替代裸 `100vh`(移动地址栏);`100vw` 易横向溢出,用 `100%`/`dvw`。
- **布局预算**:`position:absolute` >12 处是“堆叠式布局”信号;优先 grid/flex。

## 闸门(lint_page 0.46)

| 规则 | 级别 |
|---|---|
| `100vh` 且无 `100dvh`/`100svh` | P2 |
| `100vw` | P2 |
| `position:absolute` >12 处 | P2 |
| `subgrid` 未包 `@supports` | P2 |
| 旧 `masonry` 值(0.41 平台闸) | P2 |

## 配方

- 首屏:`min-height:100vh; min-height:100dvh;`(旧浏览器取前者)。
- 瀑布流:`@supports (grid-template-rows:grid-lanes){…}`;基础态用规则网格/单列。
- 子网格:`grid-template-columns:subgrid` 放 `@supports` 内;基础态写 `1fr 1fr 1fr`。
- 粘性头:`@container scroll-state(stuck:top){…}` 作增强,JS/`:stuck` 回退。
- 块级居中:`display:block; align-content:center; min-height:…`(widely 后优先)。

## 出处

Interop 2026(web.dev,2026-02-12);Baseline release notes(scroll-state 2026-01、style queries 2026-05、Grid lanes 2026-10);WebKit Features in Safari 27.2(2026-10-26)。
