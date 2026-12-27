# 爆炸展开可收回 `explosion-expand`

适合从一张封面打开一组照片、从装配图拆出零件、从礼盒里展开内容。读者点一次，画布向下延伸，聚在一起的物件各自飞到对应介绍旁。按下收回后回到封面。仅在原地散开时用[独立来回动画组](../components/round-trip-animation-group.md)。

## 创作流程

1. 先画收起画面。用标题交代主题，让读者看清聚合的素材和「点开看什么」。以 390 × 300 起稿，留出完整展开热区。
2. 再画展开终稿。从 390 × 1200 起稿，按内容增减高度。按阅读顺序交替安排主体和说明，先留出下方收回入口，再确定每个终点。
3. 由终点中心减起点中心得到路径终点。优先使用一段可编辑的[绘制路径](../components/motion-path.md)，按需要叠加旋转、放大。每个运动主体用中文命名，多个动效写 `data-split-effects="true"`，分别记录路径与缩放时长。多件物品可在同一秒内错峰出发。检查运动边缘、遮挡和文字出现时机。
4. 在设计确认时同时展示收起构图、展开落点、两处入口、时序与素材槽。默认画布立即开始，用 1 秒展开。按[来回动画组](../components/round-trip-animation-group.md)规则只编排正向动作。
5. 每件独立飞出的图片分配一个槽。相册用 scene 和 cover，按放大后的尺寸保证清晰度。独立零件用 transparent 和 contain。按[素材流程](../assets.md)取图，示例的照片来自编辑器模板，实际制作按本次清单选图。纯图形方案保留空清单。

## 任务契约和 HTML

遵守[任务契约](../task-contract.md)。meta 和 design 的 format 写 `explosion-expand`。design 记录 title、width 和有序 modules。每个模块记录 id、initHeight、height、delay、duration、expandTrigger、collapseTrigger（画布矩形）、两态提示及 motions。每个主体记 id、起始盒、终点中心、延迟、时长、变换或路径，图片关联 assetId。示例见[旅行相册设计](../../examples/formats/explosion-expand/design.json)。

根用普通 section，每个模块一张[爆炸展开画布](../components/explosion-expand-canvas.md)，可连续排列。每张画布恰好一个联动组，两处热区都要写。正文收束和 AI 声明放在所有模块之后。

```html
<section data-name="旅行相册">
  <svg data-type="counterScaleExpander" width="390" height="1200"
       data-init-height="300" data-duration="1" data-delay="0">
    <!-- 可见标题和两个按钮 -->
    <g data-type="roundTripAnimationGroup">
      <rect data-role="expandTrigger" x="95" y="211" width="200" height="56"/>
      <rect data-role="collapseTrigger" x="95" y="1090" width="200" height="56"/>
      <!-- 主体与说明 -->
    </g>
  </svg>
  <svg width="390" height="100" data-name="收束">...</svg>
  <svg width="390" height="48" data-name="ai-credit">...</svg>
</section>
```

## 验收

- 对照[完整作品](../../examples/formats/explosion-expand/work.html)和[共享方言](../dialect.md)，全篇最多 300 元素、512KB。
- 收起时能读标题、看清素材和点击入口。展开后图文无裁切或拉伸，读到末尾能直接按下收回。
- 连续展开、收回三次，确认物件归位，未误触相邻模块，后文和声明始终可读。
