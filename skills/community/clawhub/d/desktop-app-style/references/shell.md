# 窗口布局与导航

## 标题栏与窗口行为

主窗口优先沿用目标平台的窗口装饰和系统按钮。标签页、搜索或高频工具确实需要占用顶栏空间时，可将它们与窗口标题整合，并优先保留平台提供的窗口按钮。给窗口按钮和一段连续的拖动空白各自留出空间。自绘窗口按钮时，按平台提供对应的窗口操作，让图标和可访问名称跟随窗口状态。简单对话框可沿用与主题协调的系统标题栏。

- Electron 和 Tauri 的标题栏实现查本机 `desktop-app-standard` 对应框架指南。[Electron 标题栏](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/electron.md#自定义标题栏) · [Tauri 标题栏](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/tauri.md#自定义标题栏)
- WPF 的标题栏实现查本机 `wpf-desktop` 的窗口排障。[WPF 标题栏](https://github.com/rockbenben/aishort-skills/blob/main/skills/wpf-desktop/references/window-layout.md#windowchrome-自定义标题栏上的按钮点不动命中测试被吃掉)

改造已有窗口时，沿用窗口尺寸和位置的保存恢复逻辑，让自绘按钮保留原有窗口命令和关闭到托盘等产品行为。自定义顶栏或系统按钮背景取色时，沿用[现有主题来源及其验收](appearance.md#主题与滚动条)。顶栏内的搜索行为见[搜索与命中高亮](content.md#搜索与命中高亮)。

Windows 11 上改动窗口尺寸限制、非客户区或最大化按钮时，按受影响入口验收边缘贴靠或悬停布局。[Windows 11 贴靠布局](https://learn.microsoft.com/zh-cn/windows/apps/desktop/modernize/ui/apply-snap-layout-menu) · [WPF 系统贴靠排障](https://github.com/rockbenben/aishort-skills/blob/main/skills/wpf-desktop/references/window-layout.md#系统贴靠与窗口尺寸)

## 窗口缩放与内容重排

- **按实际内容区判断宽度。** 窗口整体按客户区排列，组件内部按所在容器排列。优先把多出的空间留给正文或编辑区。以重排后仍能完成主要任务的范围确定最小窗口尺寸，在较大缩放和最小工作区复测。
- **分别确定各栏的最小宽度。** 用每栏必须显示的内容和操作估算下限，考虑较长译文和文字放大。并排所需宽度是各栏下限加分隔条与布局间隔。拖动分隔条时约束两侧，宽度不足时在压到下限前切换布局。若项目会记住用户拖出的比例，恢复并排时按当前可用宽度重新约束。
- **给分隔条留出可操作的宽度。** 在更宽的命中区域中央绘制细线，提供缩放光标、可见焦点和方向键调整。鼠标与键盘共用栏宽下限。[WAI 窗口分隔条](https://www.w3.org/WAI/ARIA/apg/patterns/windowsplitter/) · [WPF 分栏实现](https://github.com/rockbenben/aishort-skills/blob/main/skills/wpf-desktop/references/project-setup.md#滚动控件与分栏)
- **窄窗口沿任务顺序重排。** 把并列的表单或信息区改为上下排列，例如将预览放在编辑区之后。保留已输入内容和当前选择，核对视觉、键盘和辅助技术的阅读顺序。普通内容按宽度换行，确实需要二维关系的表格或画布保留自身布局。[内容重排](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) · [阅读顺序](https://www.w3.org/WAI/WCAG22/Understanding/meaningful-sequence.html)

## 导航与当前位置

- **侧边栏承载顶层目的地。** 将项目、历史记录、设置等常用区域按任务分组，默认显示清楚的名称。宽窗口中把侧边栏与内容并排，正文宽度不足时可收为紧凑栏或由明确入口打开的面板。各模式共用同一组入口与当前页面状态，展开后可看到完整名称。[Windows 导航视图](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/navigationview)
- **标签页切换同一区域内的内容。** 用于并列面板或已打开的文档，标签名称与内容标题呼应。切换后让活动标签可见，选中状态也能被辅助技术识别。外形像标签的页面入口仍沿用导航语义。[WAI 标签页模式](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/)
- **面包屑显示层级路径。** 深层页面或目录在内容区顶部按父级到当前项排列，使用斜线或箭头分隔，父级可直接返回。当前项视觉上与父级链接区分。窗口较窄时，优先留住当前项及最近父级，把折叠的中间层级放进可展开的“…”入口。[WAI 面包屑模式](https://www.w3.org/WAI/ARIA/apg/patterns/breadcrumb/)
- **当前位置与实际内容同步。** 从搜索结果直接进入详情后，标题、侧栏标记和面包屑按同一位置更新，并让辅助技术能识别当前项。侧栏仅显示上级分组时，在详情标题或面包屑末项标明具体位置。
- **长内容用就地目录跟踪位置。** 长设置页或帮助页可在旁边提供章节入口，滚动经过章节时更新当前标记。跳转时让标题露在固定栏下方。若窄窗口把主从视图改成逐级进入，返回时恢复原列表的选择和阅读位置。
- **设置搜索定位到具体控件。** 应用提供设置搜索时，结果显示所属分类。激活结果后打开对应页面，按需展开分组并滚动到该设置。键盘激活时将焦点交给目标控件或该设置的操作入口。输入查询和浏览建议时保留搜索操作的焦点。[PowerToys 设置搜索](https://learn.microsoft.com/en-us/windows/powertoys/command-palette/settings#search-settings)

## 验收

| 改动 | 操作与通过条件 |
| --- | --- |
| 标题栏 | 核对窗口按钮与目标平台的操作习惯一致，并验证标题栏空白处可拖动。整合顶栏时，在最小窗口和较大显示缩放下检查窗口按钮、拖动区和应用控件各自可用。点击相邻按钮或在搜索框选字，检查窗口位置不变。窗口支持最大化时，验证最大化与还原。按目标平台检查边缘缩放、系统菜单或 macOS 全屏。 |
| Windows 11 贴靠 | 从受影响的入口进入预期分区并还原。改动同时涉及边缘拖动和最大化按钮悬停时分别操作；涉及键盘入口时再用 `Win+Z`。 |
| 可调整分栏 | 从命中区内的分隔线两侧抓取，拖到各栏下限并拖回。用键盘调整，核对相同的栏宽下限和可见焦点。 |
| 窗口缩放与内容重排 | 来回缩放经过布局切换点，检查输入、选择和阅读顺序。在目标系统的常用和较高显示缩放下，分别把实际窗口缩至支持的窄小尺寸。打开搜索、替换等占空间的界面后完成一次主要任务，检查正文或编辑区仍有足够的可见内容，滚动和确认操作可达。记录实际测到的缩放和窗口范围。 |
| 导航与当前位置 | 从侧栏和搜索结果分别进入同一详情，确认导航标记与内容标题一致。缩窄窗口后仍能打开侧栏并从面包屑返回父级。切换标签页时，活动标记跟随显示的面板或文档。 |
| 设置搜索 | 从结果打开一个在其他页面且处于折叠组中的设置，用键盘激活结果，检查目标已滚入可见区域，并从当前焦点直接操作该设置。 |
