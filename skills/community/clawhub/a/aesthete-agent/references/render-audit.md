# render-audit.md — L1 渲染级审美不变量(0.62)

> 何时读我:要跑渲染级审美地板、建视觉基线,或判断“这次改动有没有破坏版式”时。
> 最短路径:用法 → 指标/阈值 → 基线 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 用法

```bash
python scripts/render_audit.py docs/demo/report-2026.html \
  --width 1440 --height 900 --accent EA526F --json out.json
python scripts/render_audit.py page.html --width 390 --height 844 --accent EA526F
python scripts/render_audit.py page.html --baseline tests/baselines/render/report-1440.json
python scripts/render_audit.py page.html --update-baseline tests/baselines/render/report-1440.json
```

- 固定 Chromium、DPR=1、zh-CN、Asia/Shanghai、reduced-motion;禁动画/过渡/光标。
- 桌面 1440×900、手机 390×844;打印另走 `--print-to-pdf` 目审。
- `--strict` 让 P2 也返回非零;默认只有 P1/基线回退失败。

## 指标与阈值

| 代码 | 级别 | 判据 |
|---|---|---|
| overflow-page / overflow-el | P1 | 页面或元素横向溢出 |
| font-floor | P1 | 最小字号 < 12px |
| contrast | P1 | 文本对有效背景 < 4.5:1 |
| gradient | P1 | 渐变背景 |
| accent-area | P1/P2 | 强调色面积 >8% / >5% |
| radius | P2 | 圆角 >2px 的元素 |
| shadow | P2 | 非 none 阴影 |
| type-scale | P2 | 字阶 >12 档 |
| weight-count | P2 | 字重 >3 档 |
| spacing-grid | P2 | 非 4px 网格间距样本 >20 |
| measure | P2 | 正文行长 >38em |
| tap-target | P2 | 手机导航/按钮高 <44px |
| whitespace | P2 | 留白率 <55% |

- 强调色面积/留白率从整页截图采样(步长自适应,最多约 40 万点),确定性。
- 行长只算 ≥14px、≥30 字的 P/LI/BLOCKQUOTE,避免把 kicker/meta 当正文。

## 基线

- `tests/baselines/render/*.json` 是每页每视口的指标快照。
- 基线比较:maxLine ±1.5em、字阶数差 ≥2、留白/强调面积 ±3%。
- 更新基线必须和页面改动一起 review;不允许“红了就 update”。

## 边界(重要)

- L1 只回答“版式地板有没有破”,不回答“美不美”。
- 它不抓语义变化(文案/图片内容)、不抓构图高下、不抓品牌气质。
- 语义 diff(L2)、成对审美竞技场(L3)、智能体修复(L4)是后续层;任何单层都不得单独决定发布。

## 出处

2026-12 研究合成:AUV-Bench 的可执行 UI/受控退化思路(arXiv:2609.34854)、WUICC 的“像素 diff 语义盲”(arXiv:2607.01728)、计算心理学布局指标(arXiv:2609.03918)、Playwright 截图确定性实践;结论固化为本文件。
