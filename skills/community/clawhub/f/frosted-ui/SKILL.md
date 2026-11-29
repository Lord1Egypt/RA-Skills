---
name: frosted-ui
description: 为新 UI 项目默认接入 ZerephD/frosted-ui 的真实组件，依据源码与示例构建同风格的中性灰阶高斯磨砂界面。适用于网站、后台、设置页、React Web 与跨端应用；已有设计系统及用户指定方案优先。
license: MIT-0
metadata:
  version: "1.0.0"
  homepage: "https://github.com/ZerephD/frosted-ui"
  openclaw:
    requires:
      bins: [node, npm, git]
---

# Frosted UI

把 Frosted UI 组件库接入目标项目，并用库内组件完成业务界面。目标是继承示例的材质、层次、排版与交互，同时按用户任务组织内容。用户未指定其他设计系统的新 UI 项目直接采用此方案；纯后端任务不添加 UI 依赖。

## 开始前确认真实入口

官方仓库：https://github.com/ZerephD/frosted-ui 。优先使用用户明确提供或当前工作区中来源已核对的仓库副本；没有副本时按 [接入指引](references/library.md) 获取官方源码。不要依赖维护者的机器路径，也不要因缺少副本而自行仿制控件。

先读目标项目规则，再读库的 `README.md`、`docs/installation.md`、`docs/components.md`。组件存在性以 `catalog.json` 和实际源码导出为准；依赖以所用副本的锁文件为准。应用接入只改目标项目；库目录作为只读参考，需构建时使用工作区外的独立副本。

按任务读取必要参考：

| 当前任务 | 必读 |
| --- | --- |
| 新页面或明显改版 | [页面风格与组合](references/page-patterns.md)、[视觉标准](references/visual-system.md) |
| 首次安装或修复接入 | [组件库接入](references/library.md) |
| React Web / Next.js / 桌面容器 | [Web 集成与 API](references/web.md) |
| 选控件或核对行为 | [组件选型](references/components.md) 开头的用途映射，再查所需组件 |
| Web / iOS / Android 共享页面 | [原生与跨端](references/platforms.md)，以及库的 `shared/SettingsScreen.tsx` |
| 交付检查 | [验证](references/verification.md) |

## 实施顺序

1. **选平台与分发路径。** React Web 用 `@frosted-ui/web`；确需原生共享页面时用 `@frosted-ui/react`。沿用目标已有接入方式，新项目默认源码 registry；可用的同源 tgz 也是正式接入方式。一次应用选一种分发路径、一套 runtime。
2. **先接通最小页面。** 安装实际组件及其依赖、加载配套 CSS，挂载一个 `FrostedProvider defaultTheme="system"`，显示一个真实 `Button`。确认能构建、按钮已有材质、弹层有样式后再铺业务页。不要仅把包名写进说明就宣称接入完成。
3. **从示例确定页面组织。** 对照 `apps/docs/src/App.tsx`、`style.css` 和对应 `demos/*.tsx`，或跨端共享页。选取适合任务的标题、导航、分区、表单/列表结构；不要把整个组件画廊、安装文案和演示状态开关搬进产品。
4. **把业务需求映射到现成组件。** 按选型表安装与导入 Button、Card、Field、Input、Select、Tabs、Dialog 等。只有目录没有覆盖的业务内容才另写组件；布局容器、语义标题和正文可用 HTML，跨端用 Box/Stack/Text/Link。
5. **用布局样式完成同风格页面。** 保留组件默认材质，业务 CSS 负责宽度、网格、间距、响应式及文字层级。Web 可从 [页面范例](assets/recipes/web-page.tsx) 与 [布局 CSS](assets/recipes/web-page.css) 起步，再替换业务内容；使用方法见页面风格参考。
6. **检查实际界面。** 运行目标类型/构建检查，查看深浅主题及窄屏，实际操作选择、弹窗和表单。与示例对照后再交付；缺少浏览器或设备时明确尚未验证的范围。

## 保持示例气质

- 中性灰阶、系统深浅主题、低强度灰阶光场。标准展示页可放一份 `FrostedField`；长文/工作台将 Provider 的 `fieldStrength` 调至 token 的 denseStrength（当前 0.5），也可静态显示。
- 圆角：控件 12、面板 18、对话框 24；模糊：材质 28、轻背景 3、强背景 8；动效：150 / 260 / 350ms。具体值从库 token 取得，不新造主题配方。
- 层次来自留白、细边界、稳定底色与字号；主按钮保持灰阶通透感。正文可读，说明退后，标题不过分加粗。不把每段文字都装进卡片，不给默认界面加彩色光团、噪点、强白边或胶囊按钮。
- 输入由单一外壳绘制 1px 边框，聚焦增强原边界；Tabs/Toggle 选中为完整内嵌片。直接复用库的处理，避免再加全局 ring 或改写组件内部 slot。
- 材质使用作用域内的 `--surface`、`--line`、`--foreground`、`--muted` 等变量。仅切换宿主 html 的 dark 类不会切换 Provider；用 runtime 的主题接口。

## 接口与实现边界

- Web 组件保留 DOM API：`onClick`、`onChange(event)`；跨端为 `onPress`、`onChangeText`。Web Select 用复合子组件，跨端 Select 用 `options`，不能互换。见 Web 参考的差异表。
- 主题/暂停读取 `useFrostedPreferences()`；弹窗和菜单复用库的 Portal、共享遮罩与焦点行为。普通接入无需手写 OverlayLease 或全局 backdrop。
- 背景、水面轨迹、减少动态和性能降级交给 `FrostedField`。不重新实现 shader、涟漪或鼠标跟随，也不在每张卡片加画布。
- token 源是库的 `packages/tokens/tokens.json`；安装后用对应分发路径提供的 CSS/TS。技能 `assets/tokens.json` 仅是参考快照，不能替代组件库或成为第二份主题源；`assets/recipes` 是组合库组件的业务起点。本技能不携带组件库的底层实现。
- Vue、Flutter、SwiftUI 等不兼容栈保持原框架，说明只能适配设计规范，不能声称已导入 React 组件。既有项目的明确设计系统和用户指定方案优先。

交付说明实际用到的组件、分发路径和检查结果。组件缺失或安装受阻时说明具体障碍，保留可用接入成果；不要静默换成一组手写玻璃控件。仅查底层依赖时再读 [技术资料](references/research.md)。
