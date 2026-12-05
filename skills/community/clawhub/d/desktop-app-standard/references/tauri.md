# Tauri 核验与采用清单

先用本次运行核验的官方版本与目标 tag 文档。不要把此文件当作固定版本号或完整迁移说明。

## 版本配套

官方 Updating Dependencies 当前说明：`@tauri-apps/api` 与 Rust `tauri` 保持相同 minor（含 major）；官方插件 JS/Rust 配套保持相同完整版本。`@tauri-apps/cli` 对应 CLI；core、build、CLI、macros 独立发版，不要求所有数字相等。每次升级重新核验该政策与例外。[Tauri 依赖配对](https://v2.tauri.app/develop/updating-dependencies)

- 同时读 Cargo.toml/Cargo.lock、JS manifest/锁文件、Rust toolchain、项目所用插件。
- 把 npm 声明范围、Cargo 声明范围与锁定解析值分开。检查 workspace 继承、同名多版本、git/path override 与目标平台条件依赖。
- 记录目标 crate 的 MSRV 和 Linux WebKitGTK、Windows WebView2、macOS 部署目标；不要把当前系统浏览器版本当作所有用户 WebView 版本。
- 调整 JS/Rust 兼容组后，更新对应锁定依赖；避免无关全量 `cargo update` 导致难以复盘。

## 安全与体验

### 从较早的 Tauri 2 升到 2.12

- Tauri 2.12 起停止官方 Windows 7 支持，Rust 最低版本升到 1.90。升级前验收最旧承诺的 Windows 版本；同步更新 `rust-toolchain.toml`、CI 与缓存，取应用所有 crate 的实际最低要求。Tauri 的 MSRV 通常随 `stable - 3` 政策在 minor 或 major 更新。[Tauri 2.12 公告](https://v2.tauri.app/blog/tauri-2.12/)
- 需要定位或通知等浏览器权限时，可用 `WebviewWindowBuilder::on_permission_request` 按权限类型和窗口控制，测试目标 WebView 上允许、拒绝和默认处理。Rust command 和插件仍按 capability 授权。[权限回调](https://v2.tauri.app/blog/tauri-2.12/#permission-request-handler)
- 支持异步释放的 JS `Resource` 可用 `await using` 关闭句柄。先按最低 WebView 验证输出语法和 `Symbol.asyncDispose`，必要时保留 `try/finally` 中显式 `close()`。[Resource 变更](https://v2.tauri.app/blog/tauri-2.12/#explicit-resource-management-for-resource)
- 从 2.12 线移除仅用于透明或全屏的 `macOSPrivateAPI` 前，先核对 JavaScript API 与 Rust 的已选小版本，测试实际应用包，并保留其他功能所需配置。[API 变更记录](https://v2.tauri.app/release/%40tauri-apps/api/all-versions/)

- 按窗口/webview 最小化 capabilities、命令权限、路径/URL scope；检查 shell/opener/fs/http 等插件。
- 在 Rust command 边界校验输入、路径规范化和权限；不把“前端是本地文件”当作可信输入保证。
- 不通过 wildcard capability、关闭 CSP 或直接开放任意 shell 绕过集成问题。
- 对新原生能力检查插件初始化、JS 绑定、capability 三者；只升级包而不授权或初始化会出现运行时失败。
- 核验协议/深链、拖放、菜单/托盘、快捷键、多屏状态恢复和应用退出；基于使用场景选择新官方 API 替代手写实现。

## 自定义标题栏

- 按目标系统选择窗口装饰。macOS 可将内容延伸到原生标题栏。窗口使用 `decorations: false` 时提供对应控制按钮，调用 `getCurrentWindow()` 返回的窗口 API，并将所需命令授权限定到目标窗口的 capability。[Tauri 窗口定制](https://v2.tauri.app/learn/window-customization/)
- 将 `data-tauri-drag-region` 加在实际接收鼠标事件的空白元素上。属性只对直接标记的元素生效。拖不动时核对顶栏子元素是否覆盖了命中区，以及窗口所需的拖动权限。[Tauri 拖动区域](https://v2.tauri.app/learn/window-customization/#html)

## Windows 应用图标与任务栏

按[实际安装版验收与标识对照](electron.md#windows-图标排查与验收)核对 Windows 通用项。Tauri 另查三处：

- **核对安装产物。** 确认增量构建会随源图标重建 EXE 资源。单独核对 NSIS 的安装器、卸载器和快捷方式图标。同版本覆盖安装时，Tauri 的 NSIS 打包可能把 EXE 的安装类型标记从 `UNK` 改为 `NSS`。比较其余字节再判断实际运行的构建。
- **核对任务栏实际画面。** 用新版 NSIS 原地覆盖，从原开始菜单快捷方式启动，查看任务栏按钮。安装版 EXE 提取出的图标、`WM_GETICON` 和标题栏均可作为分层证据。任务栏按钮仍旧时，在隔离配置里用同一 EXE、同一路径和图标，仅切换原 AppUserModelID 与临时标识，比较画面。
- **仅在标识对照支持时迁移。** 单独迁移 Windows 任务栏标识，保留 Tauri `identifier`。进程在创建窗口前设置新标识，NSIS 同步更新应用快捷方式的标识和图标路径。原地升级后核对安装位置、卸载注册、配置、更新链及已有固定项，再从原快捷方式目视确认。[Microsoft 应用标识说明](https://learn.microsoft.com/en-us/windows/win32/shell/appids)

## 自动更新

Tauri updater 的更新签名不能关闭；更新公钥、私钥与 OS 代码签名是不同信任层。`bundle.createUpdaterArtifacts` 控制产物生成；在使用官方 action 时还需核验它实际收集和上传的文件。[Tauri 更新器](https://v2.tauri.app/plugin/updater/)

v2 项目启用在线更新时设置 `createUpdaterArtifacts: true`。仍有 v1 用户时，按所用打包器和 Action 验证 `v1Compatible` 过渡包及已安装客户端的 feed 和签名。`tauri-action` v1 使用 `uploadUpdaterJson`，明确支持稳定 Tauri 2。在新旧 Windows 安装格式并存时核对 `os-arch-installer` 键和客户端选择，使用这些键需 updater 插件 2.10+。用已发版客户端实际下载测试 Action 生成的 GitHub 资产 URL。[Action 发布记录](https://github.com/tauri-apps/tauri-action/releases)

Windows 安装器默认可联网获取 WebView2。面向离线部署时选择 `offlineInstaller` 并在干净目标机验收。应用依赖较新的 WebView2 功能时设置 `minimumWebview2Version`，测试安装和升级两条路径。[Windows 安装指南](https://v2.tauri.app/distribute/windows-installer/)

- 在 app 初始化 updater 插件，核验 capability、endpoint HTTPS、pubkey 内容和更新 UI。
- 静态 JSON 核验 `version`、`platforms[os-arch].url`、`signature`；signature 是 `.sig` 内容，不是链接。检查所有已列平台，不只本机平台。
- 安装包、updater payload 与 updater `.sig` 分清。Windows 常复用 NSIS/MSI，macOS updater 常为 `.app.tar.gz`，Linux 常为 AppImage；按目标版本官方文档确认。
- 动态服务可返回 204 表示无更新；不要把 204 判成失败。自定义平台/渠道以应用配置为准，不强制名为 latest.json。
- 不自行轮换或覆盖更新密钥；评估旧安装版信任的公钥和桥接升级方案。
- 旧用户的信任链按 [发布验收](release-flow.md#下载说明与发布验收) 从实际安装版核实。
- Windows 安装更新可能导致应用退出；先处理未保存数据，不盲目自动重启。

## 多平台构建（house style）

- 6 个目标：`x86_64/aarch64-pc-windows-msvc`、`aarch64/x86_64-apple-darwin`、`x86_64/aarch64-unknown-linux-gnu`。macOS 交叉架构要在 rust-toolchain 安装对应 target；Windows ARM64 可在 x64 runner 交叉编译（NSIS），首次需实测。
- Linux 依赖按官方 prerequisites：`libwebkit2gtk-4.1-dev build-essential curl wget file libxdo-dev libssl-dev libayatana-appindicator3-dev librsvg2-dev`；AppImage 另需 `patchelf`，打开外链等场景按需 `xdg-utils`。缺包时编译失败或 AppImage 打包失败。
- rust-cache `workspaces: './src-tauri -> target'`，不要把整个源码树当缓存。
- `tauri-action` 保留锁文件自动选择命令的行为，由 Action 为 npm 处理 `--`。模板的草稿、feed 汇总与门禁见 [发布入口](release-flow.md#发布入口)。
- updater endpoint 指向 `releases/latest/download/latest.json`；publish 后按平台 key 全量校验。

## 插件变更

`audit.mjs` 在线模式读取 `tauri-apps/plugins-workspace` 分支 `v2` 的 `plugins/<name>/CHANGELOG.md`，截取 `(已解析版, 最新版]` 的段落并分类（breaking / security / feature）。Rust crate 与 JS 包版本不一致是 P0（运行时才失败，通常表现为缺命令）。

Action 参数按所用版本核对。[Tauri GitHub Actions 指南](https://v2.tauri.app/distribute/pipelines/github)
