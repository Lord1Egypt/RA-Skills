# 选择采集方式

## 浏览器

Chrome 或 Edge 会执行脚本和业务请求，仅测可信隔离页面。模块页用回环服务器。用 `node "{SKILL_DIR}/collect-dom.mjs" --help` 查参数。选择器应唯一，异步页面用 --ready。逐步核对退出码，分文件保存 UTF-8 输出。

```sh
node "{SKILL_DIR}/collect-dom.mjs" dist/index.html window,progress --width 800 --height 620 > controls.json
node "{SKILL_DIR}/check-controls.mjs" controls.json --require window,progress
node "{SKILL_DIR}/collect-dom.mjs" http://localhost:5173 contrast --target h1 > colors.json
node "{SKILL_DIR}/contrast.mjs" --file colors.json
```

对比度单独采集。复杂背景或一直透明到根元素时，用实窗合成像素运行 contrast.mjs。底色由宿主决定，勿假设白底。系统快捷键、写入回执与焦点来源另取宿主证据。

## Windows 原生窗口

在同权限交互桌面，用 Windows PowerShell 5.1、目标进程和真实 UIA 标识。多窗口指定 -Hwnd，-Json 仅采集。DWM 和 UIA 矩形无法证明无遮挡。

```powershell
powershell.exe -NoProfile -Sta -File "{SKILL_DIR}/collect-window.ps1" -ProcessId 4321 -ActionId Save -TitleId Heading
```
