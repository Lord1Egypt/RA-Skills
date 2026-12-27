# report-direction.md — 报告/数据页(0.57)

> 何时读我:要做年度报告、白皮书、数据页,或 `direction --direction report` 输出需要调整时。
> 最短路径:3 秒表 → 用法 → 版式 → 验收。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **报告=数据密度**:密集表格 + tabular lining + 脚注/caption/folio;纸/墨/强调 ≤5%;一处深色结论幕。
- 12 列 7:5 hero;KPI ledger;findings 行(编号/结论/数字);表格数字右对齐;条形图平铺(ink/accent,无渐变)。
- 无卡片/阴影/大圆角;hairline 四档;正文 34em;`line-height` 1.7。
- 数据必须可追溯:口径、样本、限制写在“方法”段;不写无来源的形容词。

## 用法

```bash
python scripts/palette_forge.py direction --direction report \
  --palette "F3E7D4,D7AF70,937D64,585B56,EA526F" --out report.html
```

## 版式

1. Header:刊名 + 期号;hairline。
2. Hero 7:5:标题/导语/元数据 + 期号 ledger(82% 等)。
3. 摘要:3 条 findings,每条 `编号 / 结论 / 一句证据 / 数字`。
4. 数据:表格(指标×年份×Δ)+ 平铺条形图 + `caption`(图号/口径)。
5. 深色结论幕:一句主张 + 3 条原则。
6. 方法:样本/口径/限制/交叉链接;页脚 folio。

## 验收

- `lint_page` 0 P0/P1;`taste_audit` PASS;`aesthetic_os` ≥90。
- CDP 1440×900 全页:表格不溢出、数字对齐、结论不劈词、条形图不被压扁。
- 报告只允许 ink/accent 两种图形色;强调只给一个数据点。

## 出处

三路研究(2026-12):Butterick 数字排印、Vercel Geist 表格规范、Aesop/Kinfolk 编辑家具;结论固化为本文件。
