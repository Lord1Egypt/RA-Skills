# 组件路径动画

作品的普通 SVG 画布内，用户要求沿路线移动、飞行、绕行或转弯时，给运动主体直接添加 `<animateMotion>`。简单呼吸、原地漂浮仍优先用 [preset](effect-presets.md)。沿用已选 format 的图层和动效限制。

```html
<svg width="390" height="180">
  <rect data-name="飞行贴纸" data-split-effects="true" x="24" y="96" width="36" height="16" rx="8" fill="#14796B">
    <animateMotion data-path-type="drawn" path="M0 0 C70 -110 220 60 300 -30" rotate="auto" dur="4s" fill="freeze" />
    <animateTransform attributeName="transform" type="scale" values="1;1.5;1" dur="1.5s" fill="freeze" />
  </rect>
</svg>
```

## 选择路径写法

- 默认在 `animateMotion` 上写 `data-path-type="drawn"`。从 `M0 0` 起笔，优先用一段 `L`、`Q` 或 `C`，闭合时在末尾加 `Z`。复制后选中图层，打开「路径运动」→「绘制路径」→「开始绘制」，即可在画布上拖动终点或控制点。
- 使用圆弧 `A`、多个子路径、非原点起笔、闭合后继续绘制，或需要原样保留路径代码时，写 `data-path-type="code"`。手动切换模式会清空原路径，切换前先备份。
- 要单独调整或删除缩放等动效，在运动主体上写 `data-split-effects="true"`。

## 放置与路线

- 可挂在画布中的 `image`、`text`、`foreignObject`、`rect`、`circle`、`line` 或普通 `g` 上。多件素材一起移动时包进普通 `g`，只给组写一条路径。动画组中挂在实际运动的子层上。
- 在 390 宽画布上先排好起始位置。路径是相对组件变换中心的位移，通常从 `M0 0` 开始。例中中心为 (42,104)，终点为 (342,74)。在地图上规划路线时，终点和控制点都用相对起始中心的位移表示。检查转弯时组件边缘是否出界。
- `path` 只填 SVG 的 d 数据。直线和折线用 M/L/H/V，平滑曲线用 C/S/Q/T，圆弧用 A，闭合用 Z。允许小写相对指令。轨迹必须有长度。路线本身不可见，地图底图另行准备。
- `rotate` 省略或为 `0` 时保持原朝向。朝右的车、船用 `auto` 跟随切线，朝左的用 `auto-reverse`。文字保持正向。固定角度用组件自身的 `data-rotation`。

## 播放与组合

- 默认加载播放一次。点击主体出发用 `begin="click"`，延迟可写 `begin="click+0.3s"`。动画组内省略触发属性以继承组触发。时长用 `dur="4s"`，结束停住用 `fill="freeze"`，回原位用 `fill="remove"`。
- 环绕用 `data-path-type="code"`，以两段圆弧回到起点，配 `repeatCount="indefinite"`。开放路径循环时会跳回起点。多只萤火虫可各写不同曲线和 `data-delay`。
- 路径运动可与缩放、旋转或透明度动画搭配。例如让贴纸在飞行途中放大，再恢复原尺寸。
- `animateMotion` 不写 `data-preset`、`values`、`mpath`、自定义 `keyPoints` 或分段停顿。不支持用 `stroke-dashoffset` 描绘线条。

[完整示例](../../examples/components/motion-path.html) 包含曲线飞行、环绕和点击编组出发。
