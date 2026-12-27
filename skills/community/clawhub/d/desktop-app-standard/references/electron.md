# Electron

## 跨入 [Electron 45](https://releases.electronjs.org/release/v45.0.0)

- 发布只覆盖 x64、arm64。旧 ia32 或 armv7l 用户要有单独迁移路径。按 [45.8.2](https://releases.electronjs.org/release/v45.8.2) 的 Chromium 156 回归前端，构建机 Node 与内置 Node 24 分开检查。
- 沙箱 preload 不再提供 events、timers、url 模块和 Buffer、setImmediate、clearImmediate 全局量。检查打包后的依赖，改用 Web API 或随包引入所需实现，冷启动实测桥接调用。
- 屏幕分享按 display-capture 单独授权。desktop 源只用 desktopCapturer 返回的屏幕或窗口 ID，捕获 WebContents 用 tab 和 getMediaSourceId()。验证取消、拒绝及再次请求。
- safeStorage 同步接口已弃用。迁移到 encryptStringAsync / decryptStringAsync，用旧密文回读后再写，模拟密钥库不可用，确认不覆盖原数据。
- ASAR 内的文件描述符不能直接传给原生库或子进程。需要真实文件时定向 unpack，可写副本放用户数据目录。用安装包验证读取、修改和重启。

## 兼容与隔离

核对目标发行版的内置 Node、Chromium、最低系统和原生 ABI。按架构重建原生模块，实测 ASAR 与 unpack 路径。需要预装运行时时调用项目已安装的 Electron 安装器，避免误取同名包。

检查 sandboxed preload 实际可用 API、权限请求与检查事件、敏感信息存储后端。捕获屏幕需覆盖允许和拒绝。旧 API 失效时收窄桥接接口，保持沙箱和隔离。外链、深链与 IPC 按真实调用方和用途授权。

已有实例运行时隔离 userData、本地端口与服务目录。从候选窗口写入可识别数据，重启同一候选并回读。改过的包仅代表该测试条件。

## 选择打包和更新协议

electron-builder 26 的当前用户 NSIS 包可用 build.nsis.include 指向下列 .nsh。将 [nsis-busy.nsh](../templates/nsis-busy.nsh) 放在同目录，替换示例资源路径。保留默认进程关闭流程，验证 before-quit 和数据落盘。应用自身长期持有的文件需要等退出后再检查。已有宏合并宏体，特别注意旧版卸载器仍使用旧逻辑。

```nsis
!include "${__FILEDIR__}\nsis-busy.nsh"
!macro customInit
  !insertmacro RequireIdleFile "busy.dat"
!macroend
!macro customUnInit
  !insertmacro RequireIdleFile "busy.dat"
!macroend
```

### 全用户 NSIS

electron-builder 26.18 的默认进程检查可能在关闭等待后强制结束旧进程。静默卸载调用它的时点早于 customUnInit。对不能丢失编辑的全用户包，设置 `build.nsis.perMachine=true`，将 [electron-machine.nsh](../templates/electron-machine.nsh) 与 [nsis-busy.nsh](../templates/nsis-busy.nsh) 放在同一目录，令 `build.nsis.include` 指向前者。用其中的 `customCheckAppRunning` 替换上面的接入方式，在升级和卸载修改文件前检查主程序和受管资源。将 busy.dat 换成应用实际文件，可按需增加检查。

此宏替代默认进程处理。应用内更新先保存并退出，外部升级受阻时保留运行实例，退出后再试。按[全用户验收](desktop-acceptance.md)测试两个版本，旧卸载器仍执行原有脚本。特别检查原进程正常关闭回执和实际 EXE 是否删除。

### 分发协议

新应用可评估 Forge。保留已安装客户端认可的包型、标识、签名、渠道与协议。

- 原生更新按 Squirrel、MSIX 或商店实际分发机制验收。builder 使用 electron-updater 时对照包内 app-update.yml、架构清单和下载文件。macOS 自动更新需要签名和 ZIP，便携包不可套用 NSIS 更新。
- 多架构清单防同名覆盖，原生模块在对应 runner 验证。私有更新使用用户认证或受控代理，禁止分发 CI 凭据。
- Windows 更改 appId 前核对派生的 NSIS GUID、旧登录项和固定快捷方式。图标异常按[安装路径](verification-performance.md)排查。

## 特权调用

preload 仅暴露具体操作，不透传 ipcRenderer、文件系统或任意命令。主进程逐次核实发送帧来源、操作授权与参数结构及取值范围。用允许的来源和命令传入越界或错型参数，确认拒绝且无业务副作用。
