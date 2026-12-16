# 字体与字号（Typography）

> **何时读我**：选字体家族、排查“缺字体回退”、核对标题/轴题/刻度/图例的字号层级时。
> **最短路径**：换家族用 `--font <名>`；层级令牌见 §二；回退会 stderr 披露 `[font]`。
> **回 INDEX**：SKILL.md「文件索引与 30 秒路由」。

## 一、字体家族与回退链（v8.3.8）

| `--font` | 首选 | 回退（按序） | 适用 |
|---|---|---|---|
| `sans`（默认） | DejaVu Sans | Noto Sans → Liberation Sans | 通用/屏幕 |
| `helvetica` | Helvetica | Nimbus Sans → Liberation Sans → DejaVu Sans | 期刊惯例 |
| `arial` | Arial | Liberation Sans → Nimbus Sans → DejaVu Sans | Cell/JAMA 系 |
| `serif` | DejaVu Serif | Liberation Serif → Times New Roman | 传统排版 |

- 只改**家族**，不改字号；首选缺失时按链回退并在 stderr 打 `[font] arial 首选不可用，回退 Liberation Sans`。
- 中文文本仍自动挂 Noto Sans CJK（`detect_cjk_font`，优先正则/黑体），不因 `--font` 变化；`axes.unicode_minus` 自动关。
- PDF/EPS 走 TrueType（Type42）嵌入，文本层可提取；PNG/TIFF 按 DPI 栅格化。

## 二、字号层级令牌（`af_shared.type_scale(base)`）

`base = theme["font_size"]`（随期刊预设 7–8pt；`--size` 只改画布不改字号）。

| 角色 | 令牌 | 相对 base | 说明 |
|---|---|---|---|
| 标题 | `title` | base + 1.0 | 只比轴题大一档，编辑风克制 |
| 轴题 | `axis` | base | x_label / y_label |
| 刻度 | `tick` | base − 1.0（≥5.0） | 分类轴/数值轴一致 |
| 图例 | `legend` | base − 1.0（≥5.0） | 图例文字与刻度同级 |
| 注释 | `annot` | max(5.5, base − 1.0) | 显著性/数值标注，不抢数据 |

原则：多数期刊正文级下限 5–6pt；标题与轴题差 1pt 足够建立层级；注释不得小于 5pt（打印不可读）。

## 三、数字与单位

- 轴刻度小数位/千分位由数值范围自动（`_fmt_num`）；单位写在轴题括号内，如 `Response (%)`。
- Tabular figures（等宽数字）依赖字体 OpenType 特性，引擎不做强制；表格对齐请在排版软件处理。
- 中英混排时数字/拉丁用所选家族，汉字用 CJK 回退，基线由 matplotlib 统一。
