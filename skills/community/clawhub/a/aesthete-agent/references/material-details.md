# material-details.md — 材质与细节(0.56)

> 何时读我:页面结构已对、但“看着还是像模板”时;或要统一规则线/图注/页码时。
> 最短路径:3 秒表 → 落地 CSS → 验收。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **hairline 四档**:`--line-strong` 16% / `--line` 14% / `--line-soft` 12% / `--line-faint` 10%(ink 混合);暗幕 22%/18%。线宽永远 1px,每条边只画一次。
- **纸/面**:`paper` L 0.962、`paper2` L 0.925,带品牌色相 0.004–0.018;禁纯白/纯黑。
- **furniture**:`folio` mono 12/1、tracking .12em、oldstyle 数字;`caption` 12/1.6、max 26em、色降一档。
- **材质纪律**:无 box-shadow;圆角 ≤2px;大色块只许深/降饱和;强调 ≤5%。
- 四页(editorial/gallery/product/showcase)共用同一套线/纸/folie 体系。

## 落地 CSS

```css
body{
  --line-strong:color-mix(in oklab,#1C1915 16%,transparent);
  --line:color-mix(in oklab,#1C1915 14%,transparent);
  --line-soft:color-mix(in oklab,#1C1915 12%,transparent);
  --line-faint:color-mix(in oklab,#1C1915 10%,transparent);
}
.section{border-top:1px solid var(--line)}
.work{border-bottom:1px solid var(--line-soft)}
.folio{font:400 12px/1 var(--mono);letter-spacing:.12em;font-variant-numeric:oldstyle-nums}
.caption{font-size:12px;line-height:1.6;max-inline-size:26em}
```

## 验收

1. `lint_page` 0 P0/P1;`taste_audit` PASS。
2. CDP 1440×900 全页:线不抢字、图注不散、页脚 folio 对齐。
3. 同一页面只出现一种圆角档;无阴影。

## 出处

三路研究(2026-12):Vercel Geist 边框/灰阶、Refactoring UI 纸墨、Aesop/Kinfolk/Pentagram 编辑家具;结论固化为本文件。
