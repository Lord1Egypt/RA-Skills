# 爆炸展开画布

放在流式正文中。初始只看到顶部，点击后画布向下展开，后续正文随之下移。展开时内容保持原比例。不要给画布或整个来回动画组补写缩放，只给需要放大或缩小的主体添加缩放动画。

```html
<svg data-type="counterScaleExpander" width="390" height="1200"
     data-init-height="300" data-duration="1" data-delay="0">
  <!-- 组外画标题、按钮和固定图层 -->
  <g data-type="roundTripAnimationGroup">
    <rect data-role="expandTrigger" x="95" y="211" width="200" height="56"/>
    <rect data-role="collapseTrigger" x="95" y="1090" width="200" height="56"/>
    <!-- 直接放入运动主体及各自的正向动画 -->
  </g>
</svg>
```

- 必填完整高度 `height` 和收起高度 `data-init-height`，满足 `1 ≤ 收起高度 < 完整高度`。按完整画布构图，宽 390。不要自动撑高、横向不限宽或再包一层 details。
- `data-duration` 默认 1 秒，必须大于 0。`data-delay` 默认 0 秒，不能为负。两者只控制画布，组内动作的延迟从同一次点击起算。
- 恰好一个直属[来回动画组](round-trip-animation-group.md)。展开热区完全在收起范围内，收回热区完全在展开画布内。推荐把收回按钮放在最后一段之后。固定装饰不拦截按钮。
- 预览时点击「展开」，检查图文比例和后续正文的位置。按下收回按钮，确认画布和正文都回到初始位置。

[整篇示例](../../examples/formats/explosion-expand/work.html)演示三个主体的错峰运动和文字渐现。
