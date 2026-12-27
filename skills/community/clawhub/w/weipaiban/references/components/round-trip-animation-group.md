# 来回动画组

在固定画布里点击散开、按下归位时用。画布也要拉长时，把同一个组放进[爆炸展开画布](explosion-expand-canvas.md)。[完整示例](../../examples/components/round-trip-animation-group.html)可直接导入。

```html
<svg width="390" height="340">
  <g data-type="roundTripAnimationGroup" data-name="卡片归位">
    <rect data-role="expandTrigger" x="95" y="20" width="200" height="52"/>
    <rect data-role="collapseTrigger" x="95" y="268" width="200" height="52"/>
    <rect x="145" y="90" width="100" height="64" fill="#DD673C">
      <animateTransform attributeName="transform" type="translate"
        values="0 0;-80 86" dur="0.8s" fill="freeze"/>
    </rect>
  </g>
  <!-- 另画两个入口的色块和文字 -->
</svg>
```

## 热区与图层

- 组直接放在普通 SVG 或爆炸展开 SVG 下，不套普通编组或其他动画组。所有位置用画布坐标，组本身不写变换。
- 直属 `rect` 用 `data-role` 指定热区，写齐 x、y、width、height。展开区 `expandTrigger` 恰好一个，收回区 `collapseTrigger` 至多一个。仅在明确要求单向展开时省略后者。两区宽高为正，不能重叠，可贴边。
- 热区只记录响应范围。另画可见按钮，建议至少 44×44，和热区对齐。先点展开，再按下收回。提示语分别说明结果。
- 需要归位的主体直接放在组内。多件一起运动时先放进普通 `g`，动效写在这个 `g` 上。其他不动的文字和装饰放到来回组外。

把渐现说明写在运动主体之前，或合成一个说明组。需要一直可见的内容放在组外。展开按钮要退场可平移出画布，避免让整组跟着淡出。

## 正向动画

只编排展开动作。读者按下收回按钮后，主体自动归位。不要手写收回动画、复制反向关键帧或再套一层点击切换。

- 在运动主体下写 `animate`、`animateTransform` 或 [animateMotion](motion-path.md)，默认使用组的 `pointerUp` 触发。也可用有限次的[预设](effect-presets.md)。
- 多种原生动效需要分开编辑时，在主体上写 `data-split-effects="true"`。用 `data-delay` 安排错峰出发，用 `fill="freeze"` 保留终点。
- 仅在加载时播放的动画显式写 `data-trigger="load"`，按下收回按钮时不参与归位。
- 不写 `pointerDown`、`end`、无限循环或 GIF 播放片段。
