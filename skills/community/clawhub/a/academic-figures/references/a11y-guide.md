# 可访问性审计（Accessibility Guide）

> **何时读我**：投稿前自检文字对比/色盲可读/灰度打印，或核对 `--a11y-report` 的 JSON 字段时。
> **最短路径**：出图加 `--a11y-report` → 看同名 `.a11y.json` 的 `problems`；色板问题看 `palette.issues`。
> **回 INDEX**：SKILL.md「文件索引与 30 秒路由」。

## 一、`--a11y-report` 做什么

保存前遍历图内全部 Text 与主题色板，输出 `<输出名>.a11y.json`，并在 stderr 打一行摘要：

```json
{"theme": "atlas", "texts": [...], "palette": {...}, "problems": [], "note": "..."}
```

| 层 | 判据 | 字段 |
|---|---|---|
| 文本 | 白/浅底 WCAG 4.5:1；≥18pt 或 ≥14pt 粗体 3:1；底色按 bbox 外环采样 | `texts[].contrast` / `need` / `bg` |
| 近白字 | 视作深色填充上的标注（如热图格内白字），豁免并标记 | `texts[].on_dark_fill` |
| 色板 | **任意两色** L* 差的最小值（灰度打印可分性）+ 最差对 | `palette.grayscale_min_delta_l` / `grayscale_worst_pair` |
| 色板 | 白底对比 <3 的浅色；deutan/protan/tritan 最小 ΔE00<10（Machado-2009 severity-1.0 线性矩阵模拟） | `palette.contrast_problems` / `palette.cvd` / `cvd_problems` |

`problems` 只收录**阻断级**文本问题；色板浅色清单在 `palette.issues`（大面积填充可接受、细线/文字不可）。`unique_texts` 为去重后文本数；隐藏/画布外文本不入报告。

## 二、修复路径（按问题类型）

1. **文本对比不足**：换主题（`--theme conservative` / `okabe-ito`）或调浅色背景；不要把正文做成 #dddddd 级别的灰。
2. **色板浅色告警**（#cea856 / #99cedf 级）：只用于大色块填充；线/点/小标记改用同族深阶或 `--semantic` 角色色（secondary `#8a6430`）。
3. **全对灰度最小 ΔL\* <5**：换 `af_ordinal` 明度阶梯或减少分类数（8 色板的全对下限天然在 5–7，靠标签/形状兜底）；灰度自检见 `color-guide.md` §五。
4. **CVD 告警**：加形状/线型冗余（markers/hatch/虚线），或换 `okabe-ito`。

## 三、边界与已知限制

- 只审**白/浅底**文本；深色底纹上的深字、或半透明叠加不在覆盖内（请用视觉评审）。
- 近白字一律按“深色填充标注”处理——浅底白字会被误豁免（报告 `note` 已注明）。
- 文本对比按坐标区底色估计，未做逐像素背景采样；格内文字建议同时看图确认。
- 报告不改变退出码（审计工具，不是渲染闸）；CI 可用 `jq '.problems|length'` 自行设闸。
