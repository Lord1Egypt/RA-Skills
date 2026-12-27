# taste-gate.md — 味觉闸(0.54)

> 何时读我:交付前想快速抓“模板化/廉价感”,或 `taste_audit.py` 报 WARN 时。
> 最短路径:3 秒表 → 为什么 → 修复 → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

命令:`python scripts/taste_audit.py page.html [--json] [--strict]`

五条可机械代理的“廉价信号”(P2):
1. **纯白/纯黑大底**(#fff/#000/white/black):纸/墨要带 0.004–0.02 色相。
2. **border-radius > 8px**:编辑/文化/奢侈品牌多用 0–6px;大圆角是消费级模板信号。
3. **box-shadow**:层级用 1px hairline,不用 elevation;浮层除外。
4. **text-align:center > 3 处**:居中一切打断阅读轴;每屏 ≤1。
5. **repeat(3,1fr) + card/阴影**:三等分卡片网格是最强模板签名之一。

判定:有发现 = WARN(默认 rc 0);`--strict` = rc 1。PASS 只代表未命中这五条,不代表好看。

## 为什么是这五条

2026-12 三路研究:面积分配/彩度随面积、中性带色相、去卡片化、非对称网格、单点强调。
五条是“俗气”里最可枚举、误报最低的代理;真正的审美仍由 `docs/demo/showcase.html` 标尺 + 五镜自审裁决。

## 修复

- 纯白/黑 → 纸 L 0.94–0.97 / 墨 L 0.18–0.26,带品牌色相。
- 大圆角+阴影 → radius 2–6px + `1px solid color-mix(in oklab, ink 14%, transparent)`。
- 居中 → 左对齐 + 网格线;引文/单一 CTA 才居中。
- 三等分卡 → 7:5 / 5:4:3 / 列表行 + hairline。

## 边界

- 不判色相品味、不判构图、不判文案;离屏/伪元素/外链 CSS 不在静态范围。
- 不走“检测到就改”的自动修补;修复必须重新过 lint + 视觉审核。

## 出处

三路研究报告(2026-12):Practical Typography、W3C clreq、Evil Martians OKLCH、Refactoring UI、Vercel Geist、Aesop/Kinfolk/Pentagram 站点结构观察。
