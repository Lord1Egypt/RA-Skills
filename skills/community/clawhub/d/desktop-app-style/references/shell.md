# 窗口与导航

## 按宿主验证

- [Electron 45](https://releases.electronjs.org/release/v45.0.0) 未打包时用 ELECTRON_DEBUG_DRAGGABLE_REGIONS=1 检查拖动区域，关闭调试后复测按钮。试用实验性 [windowStatePersistence](https://github.com/electron/electron/blob/v45.8.2/docs/api/structures/base-window-options.md) 时给各窗口稳定且唯一的 name，避免旧代码再次写入边界。拔掉副屏重启，检查普通尺寸与最大化恢复。
- [Tauri 2.13](https://v2.tauri.app/release/tauri/v2.13.0/) 的 Linux 托盘启用 linux-ksni 后分别测左键、中键和提示。确认一次点击只触发一次动作，桌面环境不显示托盘时仍可从主窗口退出。

优先系统边框。自绘时保留系统按钮、贴靠、拖动、菜单和键盘操作。标题栏输入区在 Electron 用 no-drag，Tauri 只标记可拖空白，WPF 让交互控件参与 WindowChrome 命中。共用前端仍需分别验证宿主。

按可用宽度先折叠辅助栏，再收纳次要命令。小屏、缩放或副屏断开后检查标题和主操作是否可达。少量同级页面可用标签，深层导航保留当前位置。返回时恢复筛选、锚点和焦点。托盘常驻时分清隐藏、关闭与退出。
