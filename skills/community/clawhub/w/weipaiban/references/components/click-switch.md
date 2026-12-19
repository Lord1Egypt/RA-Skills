# 点击切换（clickSwitch）

切换前和切换后各是一棵独立的流式子树。可以从一张封面切换到图集和说明，或从一段摘要切换到含展开按钮的详情。做日夜、真假、改造对照时再优先选同构画布。位置服从当前 format，AI 声明放在交互之外。

## 写法

```html
<section
  data-type="clickSwitch"
  data-name="05 对照"
  data-effect="fade"
  data-duration="0.5"
>
  <section data-state="before">
    <svg width="390" height="520" data-name="改造前">
      <image
        href="{before}"
        x="0"
        y="0"
        width="390"
        height="520"
        data-fit="cover"
      ></image>
      <rect x="24" y="460" width="342" height="36" rx="18" fill="#4A5D52" />
      <text
        x="24"
        y="466"
        width="342"
        height="24"
        fill="#FAF8F2"
        font-size="13"
        data-align="center"
      >
        改造前 · 点击看之后 ›
      </text>
    </svg>
  </section>
  <section data-state="after">
    <svg width="390" height="560" data-name="改造后">
      <image
        href="{after}"
        x="0"
        y="0"
        width="390"
        height="560"
        data-fit="cover"
      ></image>
      <rect x="24" y="500" width="342" height="36" rx="18" fill="#4A5D52" />
      <text
        x="24"
        y="506"
        width="342"
        height="24"
        fill="#FAF8F2"
        font-size="13"
        data-align="center"
      >
        改造后 · 庭院全景
      </text>
    </svg>
  </section>
</section>
```

`<image>` 必须成对闭合。色与圆角服从当前设计方案。

## 属性

| 属性            | 规则                                                                                                   |
| --------------- | ------------------------------------------------------------------------------------------------------ |
| `data-type`     | 必须 `clickSwitch`                                                                                     |
| `data-state`    | 推荐成对标注 `before` / `after`，省略时按顺序                                                                            |
| `data-effect`   | `fade`（默认）/ `retractExpand` / `retractExpandFree` / `opacityExpandFree` / `opacitySingleLayerFree` |
| `data-trigger`  | `click`（默认）/ `touchstart` / `load`                                                                 |
| `data-duration` | 秒，缺省 `0.5`                                                                                         |
| `data-delay`    | 秒，缺省 `0.5`                                                                                         |
| `data-easing`   | 缺省 `ease-out`                                                                                        |
| `data-name`     | 图层名，标清插在哪一拍                                                                                 |

## 层内容

- 根必须恰好两个直接子层。优先写 `<section data-state="before|after">`；都不写 state 时按书写顺序识别。
- 在各自状态容器内直接排列多块 SVG、图片、[富文本](richtext.md)、[轮播](slideshow.md)、[展开](details.md)或下一组切换，遵守当前版式和流式深度 5 的上限。两个状态的内容类型、数量和高度可以不同。
- 状态容器用普通 section。不要直接给 `<section data-type="slideshow">` 或 richText 标 `data-state` 充当容器，解析器会取出它的子节点，丢失组件语义。
- [切换后轮播](../../examples/components/switch-gallery.html)与[切换后展开](../../examples/components/click-switch.html)展示两种写法。轮播示例复用了同一张占位图，成品按素材清单替换各帧。反向组合见[展开后切换](../../examples/formats/free-flow/work.html)。
- 点击触发时在点前写清动作。点后如有下一步，提示应对应实际可点区域。只有验证可以切回时才写返回提示。避免内外层争抢同一次点击，入场动效优先 autoplay。
- `fade` 最稳妥。其它效果属于会员能力或特殊展开形态，使用前在成品摘要标明。

## 和别的块的分工

|                                | 用                               |
| ------------------------------ | -------------------------------- |
| 两态切换、日夜、真假、改造前后 | **本组件**                       |
| 图上多个热点弹层               | [click-popup.md](click-popup.md) |
| 3 张以上同框连看               | [slideshow.md](slideshow.md)     |
| 入场点缀                       | 矮 `<svg>` + 动画组              |
