# typography-craft.md — 排印工艺(0.55)

> 何时读我:给页面加 micro-typography,或想知道三方向默认排印为什么长这样时。
> 最短路径:3 秒表 → 落地 CSS → 边界。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

五条默认决定(editorial/gallery/product 三方向已注入,`direction` 命令直出):

1. **数字分角色**:正文 `oldstyle-nums proportional-nums`(小写节奏,融入行文);
   数据/价格/年份列 `tabular-nums lining-nums`(等宽对齐,大写高度)。
   `font-variant-numeric` 是整体重置的简写——子元素覆盖必须写全组合,只写 `tabular-nums` 会连带丢掉 oldstyle。
2. **断行分角色**:多行巨标 `text-wrap:balance`(仅 ≤6 行生效,必须配 `max-inline-size` 宽度约束);
   正文 `text-wrap:pretty`(防寡行/孤行,可继承,写在 body 一处即可)。
3. **光学尺寸**:`font-optical-sizing:auto`——只对带 opsz 轴的可变字体生效;
   思源系只有 wght 轴,中文无效果,Latin display 衬线受益。声明无害,留着。
4. **悬挂标点**:`@supports (hanging-punctuation:first){h1,h2{hanging-punctuation:first last}}`。
   Baseline 2026-05 新增,仍按渐进增强包 @supports;首尾标点挂出字框,巨标左缘更齐。
5. **标点挤压**:`@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}`。
   渐进项(Chromium 系);依赖字体 halt/chws 特性,系统字体零效果——不能当唯一实现。

混排底座 `text-autospace:normal`(Baseline 2025-11)已在 body:中西文之间自动 1/4 字宽,不手打空格。

## 落地 CSS

```css
body{font-kerning:normal;font-optical-sizing:auto;
  font-variant-numeric:oldstyle-nums proportional-nums;
  text-autospace:normal;text-wrap:pretty}
h1,h2,.manifesto,.stmt{text-wrap:balance}        /* 配 max-inline-size,≤6 行 */
.metric b,.spec td,.price b,.year,.fact b{
  font-variant-numeric:tabular-nums lining-nums} /* 数据列整体覆盖 */
@supports (hanging-punctuation:first){h1,h2{hanging-punctuation:first last}}
@supports (text-spacing-trim:space-all){body{text-spacing-trim:space-all}}
```

## 边界

- balance/pretty 对 CJK 等宽字的收益有限(Chromium 146 实测未观测到断行变化),安全保留不依赖。
- @supports 两项缺席时静默降级,基础版式必须独立成立;不承载关键信息。
- 数字角色是排印决定不是闸门:lint 不判 oldstyle/tabular 用得对不对,视觉审核看对齐与节奏。
- 字体本身的卫生学(假粗/度量/子集)在 cjk-typography.md 与 typography-aesthetics.md,不在本文。

## 出处

W3C CSS Text Module Level 4(text-wrap/hanging-punctuation/text-spacing-trim/text-autospace);
clreq 2026-11-04 Group Note Draft(非规范);MDN font-variant-numeric / font-optical-sizing;
本库 typography-2026.md、platform-2026.md(Baseline 分级)与 typography-system.md(Chromium 146 无头实测,2026-10-21);
Practical Typography(数字分角色)。