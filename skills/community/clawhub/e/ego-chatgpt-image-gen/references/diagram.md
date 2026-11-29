<!-- Ported from codex-imagegen 1.0.4 (MIT). This skill generates through the ChatGPT website in Ego, not codex exec. -->
# diagram（机制 / 流程 / 对比 / 时间线）

> 状态：✅ 已实验验证（2026-09-07，A/I 合规级联流程图，浏览器渲染验收通过）

## 核心原则

**这类内容不要生图。** imagegen 画不了可靠文字，而流程图的价值恰恰在文字标签。直接让 agent 生成 SVG：

- 信息 100% 准确可读、矢量无限缩放、零生图配额、秒级产出
- 参考实现：blog-magic-sync `auto-blog/run.py` 的 `render_flow_diagram_svg(steps, alt)`
- 风格与终端风博客一致：深蓝底 #0d1117、窗口 chrome（红黄绿点）、圆角框、第一个框橙色描边（起点）其余蓝色、灰色箭头

## SVG 结构要点

- 纵向流程最稳（长中文标签不会溢出）：`box_w=640, box_h=92, gap=58, 居中 cx=w/2`
- 每步 ≤12~14 字，`esc_svg` 转义 `&<>`
- 首框（起因）用暖色描边，后续框冷色，箭头用 `<line>+<polygon>` 三角
- 高度动态计算：`top + n*box_h + (n-1)*gap + 边距`
- 字体：`PingFang SC, Microsoft YaHei, sans-serif`（中文）；窗口 chrome 用 monospace

## 验收

写入后用浏览器（python http.server + browser_open + browser_screenshot）渲染检查，**不要用 qlmanage**（会按高度缩放导致横向裁切的假象）。

## 验证记录

- 2026-09-07：A/I 文章"合规级联"四步流程图（一纸名单→银行冻结账户→托管商终止服务→注册商停牌域名），浏览器渲染验收通过；同步修正了 qlmanage 预览假象的误判
