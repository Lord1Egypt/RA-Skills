# 从示例组成同风格页面

## 源码参照

路径均相对组件库根目录。读取最相关的一组，无须加载全部画廊：

| 需要解决的问题 | 参照实现 |
| --- | --- |
| 全页层次、标题、导航、留白 | `apps/docs/src/App.tsx`、`apps/docs/src/style.css` |
| Provider 与样式加载顺序 | `apps/docs/src/main.tsx` |
| 输入、选择、校验、按钮状态 | `apps/docs/src/demos/controls.tsx` |
| 对话框、导航、菜单与关闭保护 | `apps/docs/src/demos/overlays.tsx` |
| Tabs、侧栏、折叠与布局 | `apps/docs/src/demos/structure.tsx` |
| Card、列表、反馈与消息 | `apps/docs/src/demos/display.tsx`、`library.tsx` |
| 图表 | `apps/docs/src/demos/chart.tsx` |
| 实际业务设置页与跨端接口 | `shared/SettingsScreen.tsx`、`shared/UniversalGallery.tsx` |
| 最终控件材质与 token | `packages/web/styles/material.css`、`packages/runtime/styles.css`、`packages/tokens/tokens.json` |

`style.css` 含有旧布局规则，后面的 `.docs-shell`、`.docs-hero`、`.component-grid` 和媒体查询会覆盖前面的同名规则。提取当前 App 使用的选择器及最终层叠结果，不能只读到第一个 media query 就照抄。不要整份导入画廊 CSS：其中有演示状态、全局规则和组件预览专用样式。

## 页面气质的可执行配方

示例由宽松页面骨架、轻分区和少量磨砂容器构成。文字与功能决定结构；不要只拿深色背景、透明卡片和 blur 参数拼成另一个通用 dashboard。

| 层次 | 画廊当前参照 | 应用方式 |
| --- | --- | --- |
| 背景 | 单份灰阶 FrostedField | 展示页默认强度；工作台/长文用 denseStrength，静态模式仍保留层次 |
| 顶栏 | 高 60，外层 sticky 顶距 16；初始透明，滚动超过 32 后收窄并出现玻璃 | 内容站可复用收窄；工作台保留稳定工具栏，不随滚动改变工作区宽度 |
| 桌面骨架 | 最大宽 1480，左右 56，侧栏 210，栏距 56 | 仅在需要导航时使用；无侧栏的设置页使用约 680 的单列 |
| 窄桌面 | 1100 以下侧栏 172、边距/栏距 28，卡片一列 | 数据密度根据内容调整，不能挤坏表单 |
| 手机 | 760 以下内容边距 22，单列 | 简单目录可变横向导航；关键应用导航保留 Sheet/Drawer 入口 |
| 页首 | 上下约 72/48，小型标签、左对齐标题、短说明、1–2 个主次动作 | 工作台可减小页首，避免每页巨大 hero |
| 字体 | 系统 sans；主标题 clamp(32px,4vw,54px)、550、行高 1.2；二级标题 28、550；说明 13–16 | 业务正文保证可读；画廊 10–11px 元数据不用于主要表单和正文 |
| 分区 | 40/56 上下留白、细线分隔、标题在容器外 | 同组项目才包 Card，不嵌套多层玻璃 |
| 卡片 | 圆角 18、内容边距约 24、列距 20–24 | 用真实 Card 与子组件；不要再加厚白边/外发光 |
| 表单与动作 | 控件约 40，触控目标扩大；分组间距 24，行内约 12 | 按库默认尺寸、焦点和菜单规则呈现 |

这些页面尺寸是组合起点，不是必须覆盖 token 的新常量。沿用业务已有合理的信息架构；只在用户指定复刻时严格对齐页面几何。

## 按业务选组合

- 设置页：窄内容列 + Card + Field/Label/Input + Select/Switch + 明确保存反馈。参考共享 SettingsScreen 的输入保留、首错聚焦与关闭保护。
- 文档/内容站：轻顶栏 + 内容目录 + 左对齐页首 + 细线分区；正文直接排版，交互演示或下载区才放卡片。
- 工作台：稳定导航 + 工具区 Input/Select + Tabs + Table/DataTable/列表；光场减淡。筛选、排序、空态与操作都实际有效。
- 对话页：MessageScroller + Message/Bubble + 输入组 + DropdownMenu/附件；消息操作独立放置，避免改变正文宽度。
- 营销首页：保留同一灰阶材质、克制标题与清楚主次动作；按产品内容组织分区，不必强加画廊侧栏或复制组件计数。

## 可直接使用的 Web 起点

[web-page.tsx](../assets/recipes/web-page.tsx) 与 [web-page.css](../assets/recipes/web-page.css) 是**真实库组件的业务组合**，没有自绘 Button/Input/Select/Dialog。包含系统主题与暂停、设置表单、校验与首错焦点、确认弹窗；演示保存只写 React 状态，文案明确不持久化。

1. 将两个文件复制到目标项目同一目录；保留相对 CSS 导入。这是可适配起点，不要求每个项目生成相同产品文案。
2. 包方式安装 tokens/runtime/web/field。源码方式安装 `button`、`card`、`field`、`input`、`select`、`switch`、`dialog`、`toast` 条目，foundation 自动带入。将 imports 按下表整体替换。
3. 入口加载库样式；全页应用宿主设置 `body { margin: 0; }`，移除脚手架对根节点的居中限制。范例 CSS 限定 `fu-` 业务类，不需要额外 Tailwind 工具链。
4. 新应用使用默认导出 `FrostedExample`（自带一次 Provider、Field 和 Toaster）；已有根 Provider 用命名导出 `FrostedPage`，在根环境按需补一份 Field/Toaster，避免重复。
5. 替换业务数据和保存逻辑，接真实异步保存时提供 pending、防重入和错误恢复，不保留虚假的成功提示。

| 范例包导入 | registry 导入 |
| --- | --- |
| `@frosted-ui/web/<id>` | `@/components/ui/<id>` |
| `@frosted-ui/runtime` | `@/lib/frosted/runtime` |
| `@frosted-ui/field` | `@/lib/frosted/light-field` |
| `@frosted-ui/tokens` | `@/lib/frosted/tokens` |
| `@frosted-ui/web/styles.css` | `@/lib/frosted/styles.css` |

Next App Router 将库样式和业务 CSS 放到根 layout；范例中的 `'use client'` 保留，根 Provider 只挂一次。原生不能使用这个 DOM/CSS 范例，改组合共享页与跨端组件。

## 对照检查

浏览器可用时，在相同主题、相近视口下打开库画廊和目标页：先看灰阶与背景强度，再看标题/留白/分区，最后看按钮、输入、菜单和对话框。依次修正整体层次与局部组件，避免用更多装饰掩盖布局差异。

接近示例意味着：控件来自真实库、材质和交互一致、视觉层次安静且可读、页面内容服务用户任务。静态截图不能证明菜单、焦点、减少动态和窄屏可用，按 [验证](verification.md) 操作检查。
