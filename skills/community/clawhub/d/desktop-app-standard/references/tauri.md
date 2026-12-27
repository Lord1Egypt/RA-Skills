# Tauri

## 版本配套

同时核对 JS 与 Cargo 锁、工作区继承和自定义来源。核心 API 与 Rust tauri 对齐 minor，官方插件按对应版本的配套要求核对。2.12 起要求 Rust 1.90+ 且不支持 Windows 7。[2.13](https://docs.rs/crate/tauri/2.13.0/source/Cargo.toml) 将最低 Rust 提至 1.92。核对 rust-toolchain、CI、CLI 和锁中各依赖的 rust-version，按最高要求验证。

## 按需采用 [2.13 特性](https://v2.tauri.app/release/tauri/v2.13.0/)

- 随包后台程序在 bundle.externalBin 声明，用 Rust resolve_external_bin 或 JS resolveExternalBin 定位。路径解析与执行授权分别检查。安装后从其他工作目录启动，多窗共享时交替关闭首窗，确认剩余窗口仍能读写、最后退出时自管进程回收。
- 用 tauri::command_metadata! 对照前端调用名、参数名和废弃标记。迁移命令时同时测旧入口和未授权调用。
- Linux 需要托盘点击和提示时评估 linux-ksni。使用自定义菜单或跨线程释放托盘时核对 [2.13.1](https://v2.tauri.app/release/tauri/v2.13.1/) 的 IsMenuItem 限制和清理修复，实测退出再启动。

## 宿主与更新

静默升级若会直接结束应用，或锁定资源时登记版本已变但资源仍旧，使用 bundle.windows.nsis.installerHooks 指向下列 .nsh。将[文件检查宏](../templates/nsis-busy.nsh)放在同目录。用实际受管资源替换 busy.dat，已有钩子合并宏体。应用内更新先保存并正常退出，否则运行中的 EXE 会阻止替换。核对目标版本生成的安装脚本中各钩子和旧版卸载器的调用顺序。

```nsis
!include "${__FILEDIR__}\nsis-busy.nsh"
!macro NSIS_HOOK_PREINSTALL
  !insertmacro RequireIdleFile "${MAINBINARYNAME}.exe"
  !insertmacro RequireIdleFile "busy.dat"
!macroend
!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro RequireIdleFile "${MAINBINARYNAME}.exe"
  !insertmacro RequireIdleFile "busy.dat"
!macroend
```

Windows 当前用户 NSIS 卸载后若只剩 uninstall.exe，先检查卸载参数、进程退出和文件占用。独立安装目录可将[清理钩子](../templates/tauri-uninstall.nsh)复制到 src-tauri，在 bundle.windows.nsis.installerHooks 指向该文件。已有钩子合并宏体。此示例依赖 2.13 的 UpdateMode 和文件名，升级 CLI 后核对生成的 installer.nsi。覆盖升级跳过重试，正常卸载只重试删除指定文件。按[安装验收](desktop-acceptance.md)检查实际残留，保留用户文件，不能只看退出码。

按窗口和业务动作限制 capability、来源和路径。Rust command 独立检查调用权限、参数及解析链接后的路径范围。用越界路径和未授权窗口验证拒绝且无写入。保留 CSP，联测 JS、Rust 注册与实际操作。自绘标题栏的拖动属性只标实际命中的空白面。更换任务栏标识时保留安装 identifier，核对旧快捷方式和增量构建资源。

离线安装需选能随包提供 WebView2 的模式。沿用旧客户端信任的公钥与 feed，换钥先验证桥接升级。区分安装器、更新载体、签名内容及平台签名。按实际渠道逐架构验证，动态服务的 204 可表示无更新。Windows 安装可能退出，先处理未保存编辑。
