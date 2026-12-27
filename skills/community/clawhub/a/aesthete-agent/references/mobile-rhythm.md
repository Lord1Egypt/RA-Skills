# mobile-rhythm.md — 移动端节奏(0.61)

> 何时读我:要交付手机端页面,或 390px 下出现横向滚动/图表读不清/价格折行时。
> 最短路径:3 秒表 → 规则 → 图表 → 验收。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **基线 390×844**:`@media (max-width:600px)`;左右 20px,内容 350px。
- **触控 44px**:导航、正文链接、按钮全部 `min-height:44px`;不靠小字链接当按钮。
- **行式重排**:finding/work 在手机上改成「编号 / 标题 / 值」一行 + 说明第二行;值不换行、不出血。
- **图表双版本**:桌面 980 宽、手机 342 宽两套 SVG,CSS 切换;不把桌面图缩到 5px 字。
- **表格**:规格表 `table-layout:fixed` + 换行;宽表用 `.table-wrap` 横滚,页面本身不横滚。
- **无横向滚动**:`document.scrollWidth == clientWidth`;任何元素不得把页面撑宽。

## 规则

| 场景 | 做法 | 反例 |
|---|---|---|
| 导航 | 44px 高,水平排,可换行 | 13px 文字直接当点击区 |
| 标题 | 手机 34–44px;桌面值不直接搬 | 64px 巨标在 390px 溢出 |
| 作品行 | `auto 1fr auto`;价格 nowrap | 价格被挤成两行 |
| Findings | 值列 `min-width:max-content` | 82% 被裁掉百分号 |
| 规格表 | fixed + `word-break:break-word` | 右列被页面裁切 |
| 图表 | 手机单独 viewBox 342×240 | 980 viewBox 缩到 342(字 4px) |
| 段落 | 行长自然满宽,不用 34em 硬限 | 手机上右侧大空白 |
| CTA | 左对齐,44px 高 | 右下角小按钮难点 |

## 图表

```python
dv.line_chart(values, labels, width=980, height=300, idp="rpt-trend")   # 桌面
dv.line_chart(values, labels, width=342, height=240, idp="rpt-trend-m") # 手机
```

- 两套 SVG 都带 `role="img"`/title/desc;CSS `.viz-d` / `.viz-m` 切换。
- 手机版减少横向标签(首/中/末),刻度仍 ≤4 条;不缩小字号来硬塞。
- 迷你线/小倍数不需要双版本:它们没有文字,按容器缩放即可。

## 验收

- CDP 390×844 全页:六页(四方向+夜读+数据语法)无横向滚动。
- 截图目审:标题不溢、值不裁、价格不折、规格表右列完整、图表刻度可读。
- `lint_page` 0 P0/P1;`taste_audit` PASS;触控目标 ≥44px。
- 桌面 1440×900 与打印版式零回归。

## 出处

2026-12 三路研究合成:移动端可读性/触控目标规范、响应式图表实践、CJK 行式重排;结论固化为本文件。
