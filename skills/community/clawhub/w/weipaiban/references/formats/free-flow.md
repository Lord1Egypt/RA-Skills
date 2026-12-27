# 自由流式互动 `free-flow`

适合正文中依次出现的讲解、图集和局部交互。展开会在原位置追加内容，切换会改变当前区域的内容。需要固定视口、异速滚动、左右封面互斥选择或计分时，使用对应专用版式。

## 设计与任务文件

沿用[任务契约](../task-contract.md)，`meta.format` 写 `free-flow`。在设计稿里先写读者不点击就能看到的主线，再安排可选的补充信息。每个可点入口提前说明点后能看到什么，避免连续点多次才能读到结论。

`design.json` 记录 `format`、`title`、`width=390` 和按阅读顺序排列的 `blocks`。每块有稳定的 `id`、`kind`、`name`。交互块另记 `hint`、`before` 和 `after`。before 是点前的块列表。展开的 after 是分层列表，每层包含一起显示的块。切换的 after 只有一层。嵌套沿用同一结构。以上是创作记录，发布仍只提交 HTML 和作品信息。

局部抽签、逐帧插画或产品旋转放在普通画布中，按[序列帧](../components/sequence.md)记录图片顺序与播放方式。

固定画布内散开归位用[来回动画组](../components/round-trip-animation-group.md)。正文局部要拉长画布并收回时，直接插入[爆炸展开画布](../components/explosion-expand-canvas.md)，在该块记录收起与展开构图、热区和运动时序。若这是整篇主要体验，优先选[爆炸展开可收回](explosion-expand.md)。

## HTML 结构

根用普通 section，直接排列[画布](../components/svg.md)、图片、[富文本](../components/richtext.md)、[轮播](../components/slideshow.md)、[点击展开](../components/details.md)、[点击切换](../components/click-switch.md)和局部[弹窗](../components/click-popup.md)。按需组合，不要求每种都用。无需额外滚动容器或自定义 data-type。

```html
<section data-name="夜观指南">
  <svg width="390" height="200">...</svg>
  <details>
    <summary><svg width="390" height="64">...</svg></summary>
    <section>
      <svg width="390" height="160">...</svg>
      <section data-type="richText"><p>...</p></section>
      <section data-type="clickSwitch">
        <section data-state="before"><svg width="390" height="64">...</svg></section>
        <section data-state="after"><svg width="390" height="108">...</svg></section>
      </section>
    </section>
  </details>
  <svg width="390" height="40" data-name="AI声明">...</svg>
</section>
```

完整的[夜观示例](../../examples/formats/free-flow/)演示展开后同时显示星图、讲解和切换入口。另见[切换后展开](../../examples/components/click-switch.html)和[切换后轮播](../../examples/components/switch-gallery.html)。图集示例三帧复用同一张 3:2 占位图，制作时按[素材流程](../assets.md)替换为清单中各自的 CDN 地址。纯 SVG 和文字作品保留空素材清单，跳过取图。

## 验收

- 遵守[共享方言](../dialect.md)。根 section 和普通分组也计入流式深度，最多 5 层。总计不超过 300 元素和 512KB。
- 检查点前主线、每次展开的分组和切换后的全部子块。用默认点击触发时，让下一步操作有自己的可见入口。避免内外层同时响应，检查长内容是否被截断。
- 收束和最后的 AI 声明留在交互外。使用弹窗时在摘要中提示未订阅可预览，导出需订阅。
