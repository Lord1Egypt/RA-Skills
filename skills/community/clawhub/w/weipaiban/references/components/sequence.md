# 序列帧

同一画面连续播放一组图片，适合逐帧插画、产品转动和点图定格。需要逐张阅读的照片集用[轮播](slideshow.md)。整篇以抽签为主时读[点击定格抽签](../formats/tap-to-freeze.md)。

在普通 SVG 画布里给出位置、正宽高和图片顺序。直接放 2–120 张 `<image>`，按设计稿的顺序复制素材清单里的 href。每张图共用外层尺寸。示例中的地址代号要换成实际 CDN 地址。

```html
<svg width="390" height="260">
  <g data-type="sequence" data-name="纸鸟振翅" x="75" y="10" width="240" height="240" data-frame-rate="6">
    <image href="展翅图地址"></image>
    <image href="平翅图地址"></image>
    <image href="收翅图地址"></image>
    <image href="平翅图地址"></image>
  </g>
</svg>
```

- 默认自动循环。要点击停在当前图，只加 `data-end="click"`。图本身就是点击区域，提示放在图外。不要额外编写逐张切换动画或脚本。
- 有明确要求时才设置每秒帧数 `data-frame-rate`（0.01–60）、开始前等待的秒数 `data-animation-delay`（非负）和播放轮数 `data-loop-count`（正整数）。整体动效按[画布规则](svg.md)写在外层组内。
- 连续动作按原始帧号排序，保持主体位置、比例和背景稳定。避免明暗强烈交替。默认完整显示，铺满可用 `data-fit="cover"`，先确认关键内容不会被裁掉。
- 在作品预览中检查首尾衔接和点击效果。可导入的完整实例见[新年祝福签](../../examples/formats/tap-to-freeze/work.html)。
