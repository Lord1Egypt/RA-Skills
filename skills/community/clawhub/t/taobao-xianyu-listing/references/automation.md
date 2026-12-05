# 浏览器自动化：DOM、系统级点击与登录

工作区脚本示例位于 `D:/workbuddy/Claw`，本技能 `scripts/` 提供可复用、路径可配置的实现。Windows + Edge 环境。

## 一、两种操作方式

| 方式 | 适用 | 失效场景 |
|---|---|---|
| DOM 点击（`dom_cua_get_visible_dom` / `dom_cua_click` / `dom_cua_type`） | 顶层框架的普通元素、标签页切换、输入框 | 跨域 iframe 内的元素（如铺淘工作台内部页） |
| 系统级坐标点击（Edge 独立窗口 + user32） | iframe 内元素、原生文件对话框、DOM 点不动的元素 | 坐标换算错误、窗口未最大化 |

原则：**优先 DOM，DOM 失效再上系统级坐标**。

## 二、Edge 系统级点击要点

1. 窗口前置必须用最大化：`U.ShowWindow(hwnd, 3)`（SW_MAXIMIZE）。用 `SW_RESTORE(9)` 还原最大化窗口会导致坐标错乱。
2. 找窗口：枚举顶层窗口，类名 `Chrome_WidgetWin_1` 且标题含「Edge」，取最宽的。
3. 点击：`SetCursorPos` → 停顿 0.2s → `mouse_event` 按下/抬起。
4. 截图：`PIL.ImageGrab.grab()` 全屏截图（1920×1080 时坐标 == 屏幕坐标）。
5. 粘贴：`SetClipboardData` 必须声明 `argtypes=[UINT, HANDLE]`、`restype=HANDLE`，否则句柄被截断；剪贴板用 `utf-16le` 编码 + `\0\0` 结尾，CF_UNICODETEXT=13。

## 三、坐标换算

- 全屏系统级点击：截图坐标 == 屏幕坐标（Edge 最大化时）。
- 内置浏览器面板：真实坐标 ≈ 显示坐标 × 1.778（1536/1074 比例），再乘 DPI 缩放。
- ViewImage 可能二次缩放：用「小裁剪（≤600px）+ 读坐标」最准。
- 发布页坐标点击常需上移约 -19px：按 (0, -19, +19, -38) 逐个尝试，每次点击后用 DOM 读回输入值确认。
- DOM 点击不受缩放影响，能用 DOM 就不用坐标。

## 四、登录扫码

1688 详情页「密文代发/立即铺货」、淘宝/千牛登录态过期时会强制登录：
- 弹窗二维码交给用户用手机淘宝/1688 App 扫码。
- 脚本侧等待登录态建立（轮询 URL 或页面元素），不要在未登录时继续操作。
- 登录态是账号级通用的（淘宝/1688 同账号），扫码一次后可复用。

## 五、原生文件对话框（主图上传）

1. 点主图位 →「选择图片」→「本地上传」→ 弹出系统文件对话框（类名 `#32770`）。
2. 枚举子进程找 `Edit` 控件和标题含「打开」的按钮。
3. 当前目录通常是桌面：在文件名框填**文件名**（如 `tb_a_main.png`），填完整路径带 `\` 会被判「文件名无效」。
4. 用 `SendMessageW(edit, WM_SETTEXT, ..., 文件名)` 填值，`PostMessageW(btn, BM_CLICK, ...)` 点打开。
5. 卡住的对话框：先置前景、重发点击；必要时用 `Alt+F4` 关闭重来。

## 六、跨 iframe 的兜底方案

铺淘工作台功能页全部在跨域 iframe 内：内置浏览器面板约 650px 宽时，DOM 点击只对顶层有效（「去铺货」点得动，进去后点不动）。二选一：
1. 最大化 WorkBuddy 窗口，右侧浏览器面板拖宽到 900px 以上；
2. 换独立 Edge 窗口打开 `puhuo.cainiao.com`，走系统级点击（推荐）。

## 七、可复用脚本

- `scripts/browser_mcp.py`：`BrowserMCP` 类直连 browser-mcp.exe（stdio/jsonrpc），`call(name, args)` 调用 `tabs_new`/`tab_goto`/`dom_cua_*`/`cua_click`/`tab_screenshot` 等。exe 路径通过环境变量 `BROWSER_MCP_EXE` 配置。
- `scripts/edge_helper.py`：`edge()`/`fg()`/`click()`/`dclick()`/`paste()`/`shot()`/`upload()`/`dlgwin()`，工作目录通过环境变量 `LISTING_WORKDIR` 配置（默认当前目录）。
