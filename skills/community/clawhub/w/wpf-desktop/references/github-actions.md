# WPF 发布

适配 [CI](../templates/ci.yml) 中的项目和测试路径。把 [package-release](../templates/package-release.ps1.txt)、[test-release-smoke](../templates/test-release-smoke.ps1.txt)、[publish-release](../templates/publish-release.ps1.txt) 和[安装验证](../templates/test-installed-release.ps1.txt)复制到 tools，去掉 .txt。按[部署检查](deployment-checks.md)验证模板。自有流程按等效行为核实。

```powershell
./tools/package-release.ps1 -AppName Xxx -Tag v1.2.3 -PublishRoot src/Xxx.App/bin/Release -Installer artifacts/Xxx-v1.2.3-setup.exe -OutputDirectory artifacts/release -NativeLibraries e_sqlite3.dll
```

按实际项目声明外置库、资源、产品版本与烟测标记。打包通过只覆盖 x64 解包烟测。ARM64 原生 runner 需验证同批两款 ZIP 和实际原生依赖。仅在托盘注册受限、另有交互测试并支持开关时用 WPF_SMOKE_NO_TRAY=1，披露缺口。

可信发布 job 才用签名和写权限。核对本轮 tag、SHA、构件 ID 和摘要，失败留草稿，已公开版本发新版修复。按架构、包型和运行时写下载说明，未签名明确告知。公开后回读附件，winget 另核静默安装和旧版升级。

## 升级与卸载

Inno Setup 的 CloseApplications 处理安装阶段。卸载时主程序仍运行可能导致登记被删除而 EXE 留在原处。可在 [Code] 下引入[占用检查](../templates/busy-files.isi)，放在清理逻辑之前。替换固定文件名，未分发独立资源时省略 ManagedData。已有同类事件时合并检查。

```ini
#define ManagedExe "Xxx.exe"
#define ManagedData "busy.dat"
[Code]
#include "busy-files.isi"
```

用运行中的程序验证升级能正常关闭并回读设置，卸载应在清理前拒绝运行中的 EXE。另用独立进程占用受管数据文件，分别发起升级和卸载，确认旧文件、卸载登记、快捷方式和用户数据未变。释放后重试。检查日志中实际删除失败的文件，区分原先就有的空目录和受管残留。探测句柄随即释放，不能保证后续文件操作一定成功。

分别测全新安装与旧版覆盖升级后卸载。隔离安装身份、目录和用户文件，检查历史卸载日志是否仍会删除用户内容。只清理本应用拥有的文件和注册项。

[按用户清理](../templates/per-user-uninstall.isi)仅用于原账户普通权限卸载器。全用户或跨账户提权使用内置或受保护组件，不能以高权限执行用户可写目录的程序。按安装范围分派，保留其他副本和账户的启动项。

## x64 全用户包

全用户升级前，busy-files.isi 在 PrepareToInstall 检查 ManagedExe，即使没有定义 ManagedData 也执行。占用时让用户在原会话保存并退出，再重试。不要按进程名跨账户强制关闭。若旧版卸载器还没有检查逻辑，单独验证旧版直接卸载。

沿用稳定 AppId，在 [Setup] 下包含 [x64 指令](../templates/setup-x64.isi)，设置 `PrivilegesRequired=admin` 和 `DefaultDirName={autopf}\Xxx`。开始菜单使用 {commonprograms}。应用数据仍由普通权限的程序写入用户目录。不要在全用户卸载器包含 per-user-uninstall.isi。随附 test-installed-release.ps1 针对 HKCU，不能代替全用户验收。

分别测空闲、运行中和资源占用。只提权安装和卸载，用普通权限启动已安装的 EXE。普通用户无法写入 Program Files 不能证明文件被占用。先独占读并关闭，再只读共享持有测试资源，确认第二次独占读发生共享冲突。检查安装日志中的管理权限和 64 位安装模式。用[部署记录](deployment-checks.md)核对版本、范围、公共快捷方式和用户数据。
