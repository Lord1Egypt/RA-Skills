# 点击弹窗组件（clickPopup）

适合点开详情、关闭后继续在原图探索。整篇以此为主时读[点击弹窗版式](../formats/click-popup.md)。若整块只在两面间切换，用 [clickSwitch](click-switch.md)。

## 最小可用示例

```html
<svg data-type="clickPopup" width="390" height="320" data-effect="zoom" data-button-effect="none">
  <g data-role="base" data-name="渡口底图" pointer-events="none">
    <rect x="0" y="0" width="390" height="320" fill="#193C39" />
    <text x="28" y="54" font-size="24" fill="#FFF1CF">渡口的最后一班船</text>
    <text x="28" y="88" font-size="15" fill="#FFF1CF">点船票，听听船夫的暗号</text>
  </g>
  <g data-type="clickPopupGroup" data-name="渡口">
    <g data-role="open" data-name="打开按钮组" data-x="28" data-y="170" width="152" height="52" pointer-events="visible">
      <rect x="28" y="170" width="152" height="52" fill="#FFF1CF" />
      <text x="48" y="204" font-size="18" fill="#193C39">船票 · 末班 →</text>
    </g>
    <g data-role="close" data-name="关闭按钮组" data-x="139" data-y="248" width="112" height="48" pointer-events="visible">
      <rect x="139" y="248" width="112" height="48" fill="#A13E27" />
      <text x="159" y="280" font-size="17" fill="#FFF1CF">返回渡口</text>
    </g>
    <g data-role="content" data-name="弹窗内容组" data-x="12" data-y="12" width="366" height="222">
      <rect x="12" y="12" width="366" height="222" fill="#FFF1CF" />
      <text x="32" y="96" font-size="24" fill="#193C39">一长，两短。</text>
      <text x="32" y="140" font-size="16" fill="#193C39">听见第三声哨响，就该解开缆绳了。</text>
    </g>
  </g>
</svg>
```

## 结构与坐标

- 根为 `<svg data-type="clickPopup">`，宽 390，高为正数，固定高度。至少一个组外底图节点，推荐将背景、主体和 ≥14px 的点前提示放在同一普通 `g` 中。底图不可接管滑动。
- 每画布直接放 1–6 个 `<g data-type="clickPopupGroup">`。每组直接子节点按 `data-role` 识别，`open`、`close`、`content` 各一个。三个角色可独立选普通 `g` 或 `image`，允许混用。文字和图形按钮必须包进普通组。弹窗组和底图内都不套 `animationGroup` 或 `clickPopupGroup`。
- 图层命名：外层 `clickPopupGroup` 用热点名（如「城门」），三个直接子组显式写 `data-name`，open 为「打开按钮组」、close 为「关闭按钮组」、content 为「弹窗内容组」。续作保留已有的自定义名称。
- 用画布绝对坐标排版。按钮组和可点击子组显式写 `data-x`、`data-y`、`width`、`height` 包住子元素，子元素坐标不再加组偏移。转换器不会按子元素自动补按钮组尺寸。打开组中心也用于滑动定位。
- `content` 可用普通组组合底色、细节图、标题、`foreignObject` 富文本和图形，或用带 href 的整图。预留关闭区，正文不越界，底色遮住需要隐藏的原图信息。点击行为由编辑器生成，无需脚本。

## 选择响应范围

1. **整组点击**。紧凑的图标加标题、票根、返回条使用 `pointer-events="visible"`。按钮组未设为 `none` 时整个外框响应，包括框内留白。
2. **分散热区**。同一详情有多个入口时，按钮组设 `pointer-events="none"`，只给真正可点的后代设 `pointer-events="visible"`。继承不会恢复点击，隐藏节点不参与。显式 visible 的子组按整个子组外框响应，不再拆分。组内至少保留一个有效热区。
3. **图片按钮**。直接使用 `<image data-role="open" ...></image>` 或 close，按图片整框响应，透明边也算。自定义图片用 manifest 的 href，透明图用 contain。旧写法省略按钮图片 href 时转换器可补默认图，不能把这个例外用于组内图片或内容图。

打开和关闭都遵守以上规则。实际热区至少 44×44px，图标按钮建议 64–88px，关闭图标建议 44–56px。逐一检查所有 open 与其他 open、所有 open 与所有 close 的实际热区（包括同组），避免重叠。不同弹层的 close 可共用位置。分散热区的间隙应可滑动。

## 动效与素材

- 整个画布共享 `data-effect`。默认 `zoom` 原位缩放，`slide` 从入口移动，`slideZoom` 移动加缩放，`none` 直接显示。多个分散入口共用一个组中心，优先用 zoom 或 none。
- `data-button-effect` 默认 `blink`，所有打开按钮一起闪烁。高级组合按钮显式写 `none`，仅按需在普通组或子元素内放[预设动效](effect-presets.md)，如 `<animate data-preset="呼吸" data-trigger="load" data-duration="1.8" />`。让动效和热区挂在同一节点，检查运动范围，避免叠加闪烁。
- 简单底图、标签、箭头、关闭图标用 SVG。场景插画和细节图按需申请，文字单独排版。参见[组合按钮示例](../../examples/formats/click-popup/work.html)与[图片按钮示例](../../examples/components/click-popup.html)。

## 放入滑动作品

`layered-scroll` 放前景内容层，背景内容层保留同高透明占位。`parallax-scroll` 仅放内容层或近景。`coloring-scroll` 只放滑动层，避开显色镂空。检查透明区域能滑动。交付提示未订阅可预览，导出需订阅。
