# editorial-direction.md — Paper & Ink 三个方向(0.52)

> 何时读我:要做“高级、素雅、协调”的品牌/工作室/产品页,或 `direction` 命令输出需要调整时。
> 最短路径:3 秒表 → 三个方向 → 用法 → 设计法则 → 验收。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **色**:纸 90%(L 0.95–0.97,C 0.004–0.015)+ 墨(L 0.18–0.26)+ 强调 ≤5%(C≤0.16,面积越大彩度越低);无纯白/纯黑、无阴影、圆角 ≤2px。
- **字**:serif display / sans text / mono meta 三角色;正文 17px/1.75,行长 `--measure:34em`;CJK display 行高 1.02–1.12、字距 0–0.02em;`font-synthesis:none` 禁合成粗。
- **版**:12 列非对称;章节号、hairline、ledger/图注/引文/页码;去卡片化(列表行 + 细线,不是圆角阴影卡片)。
- **材**:纸感 tint、一处深色幕、单点强调(眉题/链接下划线/一个按钮);强调实例每屏 ≤3。
- **原则**:默认即产品——调内容,不调色板角色。

## 三个方向(`--direction`)

| 方向 | 场景 | 结构 |
|---|---|---|
| `editorial` | 品牌/工作室/编辑长文 | 7:5 hero + material ledger + 作品列表行 + 深色方法幕 + 引文 + 单按钮 |
| `gallery` | 事务所专著/作品集 | 巨型宣言 + 7:5/5:7 交替项目索引 + 年份梯 + 深色 selected 幕 + 能力三栏 |
| `product` | 产品/SaaS/工具 | 5:7 hero + 指标 ledger + feature 行 + 规格表 + 深色原则幕 + 价格行 |

## 用法

```bash
python scripts/palette_forge.py direction --palette "FAF3DD,5E6472,8A93A3,FFA69E,AED9E0" --direction editorial --out page.html
python scripts/palette_forge.py direction --palette "FEFAE0,283618,606C38,BC6C25,DDA15E" --direction gallery --out gallery.html
python scripts/palette_forge.py direction --palette "555B6E,89B0AE,BEE3DB,FAF9F9,FFD6BA" --direction product --out product.html
```

输出为完整 HTML(内联 CSS),可直接交付;`meta name=aesthete-palette` 声明派生后的纸/墨/强调色板,`lint_page` 零 P0/P1。

## 设计法则(研究结论)

- 面积分配决定俗气:五色平均铺开 = 分类色板误用;布局色板必须是“纸/面/线/墨/单强调”。
- 彩度随面积缩放:≤2% 可 C≤0.20;2–6% C≤0.15;6–20% C≤0.08;>20% C≤0.03。
- 中性必须带色相(0.004–0.02),纯灰/纯白/纯黑读作系统默认。
- 排版:正文 15–25px、行距 120–145%;行长 45–90 字符(理想 66)= 34em;不要用 `ch` 定正文。
- 编辑细节(furniture)是低成本高回报:眉题/dek/分类/期号/图注/页码。
- 高端编辑站共同点:去卡片、hairline、非对称、单点强调、真实内容密度(数字/专名/日期)。

## 可调参数

| 变量 | 默认 | 说明 |
|---|---|---|
| `--palette` | 必填 | 3–8 色;引擎派生纸/墨/强调 |
| `--brand` | 夜松工作室 | 品牌名 |
| `--out` | 工作目录 | 输出 HTML |

## 验收

1. `lint_page` 零 P0/P1;`aesthetic_os` ≥ 90。
2. 五镜自审:层级(display ≥3× body)、留白(节距 ≥64px)、色比例(强调 ≤5%)、字体(真字重)、材质(无阴影/大圆角)。
3. 视觉回归:CDP 真全页 1440×900 + reduced-motion,对照 `docs/demo/showcase.html`。

## 出处

三路研究(2026-12):Practical Typography/Butterick、W3C clreq、Evil Martians OKLCH、Vercel Geist、Refactoring UI、Aesop/Kinfolk/Pentagram/Studio Dumbar 站点结构观察;结论已固化为本文件规则。
