# WPF CI 与 GitHub Releases

新项目按[三轨分发矩阵](project-setup.md#发布包组织三轨分发矩阵安装包--便携-zip--框架依赖精简版)复制 [ci.yml](../templates/ci.yml) 到 `.github/workflows/`。存量项目同步对应 job 或步骤，专项修复覆盖受影响的发布路径，差异按[例外](../SKILL.md#例外)处理。默认顺序为 `test → build-release → verify-arm64 → release`。同一份产物通过 x64 与原生 ARM64 烟测后上传草稿，核对 GitHub 资产清单和摘要，再公开并回验。审批、provenance 和 SBOM 按项目要求配置。

沿用现有项目结构、测试框架、安装器与可用的 reusable workflow，并追溯复用实现及源 revision。版本迁移统一按[依赖升级](upgrade-dependencies.md)执行。适配入口如下：

| 输入 | 适配方法 |
| --- | --- |
| 应用与版本 | 替换 Xxx、src/tests 路径，保留实际版本源；模板接受小写 `v` 开头、三段数字均无多余前导零的稳定标签，例如 `v1.0.3`。 |
| 测试 | 模板使用 MTP；已有 VSTest 沿用原方式。命令、配置与实际用例数判定见[测试运行与结果判定](dev-switches.md#测试运行与结果判定)。 |
| 发布与安装器 | 按矩阵同步 publish、签名路径、ZIP 清单和下载说明。模板要求四份 profile 和安装器。包型例外同时适配工作流、打包和发布前清单；安装范围或提权方式变化也同步说明。 |
| 签名 | 按下节配置服务与验证要求。 |

## CI 决定版本

需要主分支推流自动定版时，按[可选的主分支定版](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/release-flow.md#版本与重跑)在 `test` 之后接入计划 job；`build-release` 依赖计划输出、检出该 SHA 并把 `TAG` 改为计划 tag，沿用[版本注入与产物回读](packaging-issues.md#版本号发出去还是上一版)。按稳定通道串行发布，在公开前复核候选与 SHA；重跑只补齐本次产物，保护已公开的版本。

## 签名

可使用 [Azure Artifact Signing](https://azure.microsoft.com/products/artifact-signing)（前身 Trusted Signing）。按服务当前身份、地区与证书要求核对发布者资格，配置 Azure 联合身份及仓库变量。应用 exe 在封装安装器前签名，安装器生成后再签名；所有最终签名先于打包和摘要生成。启用签名时给打包脚本传 `-RequireSigning`，任一应用或安装器签名无效即失败。

未配置签名时模板跳过该步骤，在 release 说明中披露未签名状态及可能出现的未知发布者提示，并提供 SHA256；摘要不能替代发布者身份验证。

## 共用打包入口

将[打包脚本](../templates/package-release.ps1.txt)和[烟测脚本](../templates/test-release-smoke.ps1.txt)一起复制到 `tools/`，去掉 `.txt` 后缀。已有打包脚本的项目升级时也同步这两个文件。构建产物、安装版和解包后的 ZIP 都通过 `test-release-smoke.ps1` 启动，要求 PowerShell 7.4+。构建 profile 和安装器后运行，例如：

```powershell
./tools/package-release.ps1 -AppName Xxx -Tag v1.2.3 -PublishRoot src/Xxx.App/bin/Release -Installer artifacts/Xxx-v1.2.3-setup.exe -OutputDirectory artifacts/release -NativeLibraries e_sqlite3.dll
```

| 参数／行为 | 接入要求 |
| --- | --- |
| `RequiredFiles` | 声明需要随包发出的普通资源、托管程序集或独立工具，按相对路径检查存在性。 |
| `ExpectedProductVersion` | 默认将应用 EXE 的 `ProductVersion` 与 tag 去掉 `v` 后的版本比较，忽略 `+` 后的构建元数据。项目使用独立的产品版本格式时，从本次定版结果按原约定映射后传入，例如 `1.2.3.0`。 |
| `NativeLibraries` | 声明当前进程按目标架构加载的外置原生 DLL。模板在发布目录和最终解压的四款 ZIP 中核对 EXE 及这些 DLL 的 PE Machine。将最小依赖操作接入包内 smoke，例如用 SQLite 打开临时库；ARM64 原生加载在相应架构上另验。 |
| `SmokeEnvironment`／`SmokeMarker` | 打包脚本将这两个参数传给共用烟测脚本。应用自定义的标记名可在烟测脚本的默认值配置一次。应用在 [`--smoke` 入口](dev-switches.md#--smokeci-里防-xaml-错误带到发版)使用隔离的数据与备份路径，跳过无关的系统注册。 |
| ZIP 与摘要 | 从干净的 publish 目录打包，开发数据在构建阶段排除。打包脚本递归排除 `*.pdb`，保留其余发行资源及原生库。`SHA256SUMS.txt` 使用 LF；摘要和上传来自同一明确资产列表，`fail_on_unmatched_files: true` 使缺资产失败。 |

## 产物验证

提供 ARM64 ZIP 时，复制 [ci.yml](../templates/ci.yml) 中三个发布作业的依赖关系。`build-release` 上传安装器、ZIP 和摘要。`verify-arm64` 与 `release` 通过构建 job 输出的同一个 artifact ID 下载，重跑也以该 ID 为准。原生 Windows ARM64 runner 核对两个 ARM64 ZIP 的 SHA256，再分别解包执行 smoke。项目有原生依赖时，在实际 smoke 入口加载它们。日常评审可沿用对应构建的运行记录。[GitHub 托管 runner](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [按 ID 下载 artifact](https://github.com/actions/download-artifact#download-artifacts-by-id)

GitHub 托管 ARM64 Windows 上即使能找到任务栏窗口，也可能拒绝注册通知区域图标。实测 smoke 标记确认是这一故障时，仅在该 runner 的 smoke 进程设置 `WPF_SMOKE_NO_TRAY=1`。应用继续校验托盘图标资源、窗口和原生依赖，只跳过向 Explorer 注册图标。工作流记录这项范围限制及每个 ZIP 的成功日志，实际托盘注册在交互式桌面验证。[Aspire 的 runner 控制实验](https://source.dot.net/Infrastructure.Tests/Pipelines/TrayBundleTests.cs.html)

只需复验候选提交时，可在获准的验证分支复用构建和 ARM64 job，以显式测试版本打包。验证工作流保持只读且省略签名和发布 job，记录两个 ZIP 的成功日志及 Actions 链接。

按用户安装的应用另将 [test-installed-release.ps1.txt](../templates/test-installed-release.ps1.txt) 复制为 `tools/test-installed-release.ps1`，替换产品名和实际配置文件路径。在临时 Windows runner 上用独立普通账户执行签名步骤之后的安装包。核对安装文件散列、运行实际程序，从本账户的卸载登记取得卸载命令，再核对应用移除和用户文件保留。独立账户隔离 HKCU、开始菜单和真实用户配置。

| 阶段 | 检查与证据边界 |
| --- | --- |
| 脚本回归 | 用临时目录调用同一打包入口，覆盖缺安装器、缺外置资源、架构或 EXE 产品版本错误，以及要求签名却签名无效；安装器编译覆盖带空格路径。控制台夹具只证明打包与进程启动。 |
| 发布包运行 | 从独立解包目录运行 x64 自包含／框架依赖包，smoke 实际读取资源并完成 WPF 窗口布局。ARM64 用可用 runner／设备验证启动、原生库与更新；沿用对应构建的原生运行结果。需要验证新包而缺环境时，注明缺少的设备证据。 |
| GitHub 送达 | 公开后从干净目录下载实际资产，核对 Latest、资产清单和 SHA256。下载件与已烟测产物逐字节相同时，引用该批产物的运行记录。需要验证浏览器下载后的系统提示或实际客户端升级时，从相应入口实测。 |
| 安装与更新 | 按[项目约定的向导语言](project-setup.md#inno-setup-6-最佳实践配置要点)核验安装和卸载，再执行下文升级卸载或应用内更新检查。 |

交付记录区分本地检查、hosted runner 与设备运行，注明 release run、所选包和待验项。

## GitHub Release 正文

按实际资产说明安装器、便携包与框架依赖包的选择，注明适用架构、所需 Desktop Runtime、签名状态和 SHA256 校验入口。

CI 模板生成变更记录和下载说明。人工撰稿可用 `release-notes`，按用户要求交付草稿或更新指定 tag 的正文并回读。

## 选择发布模式和运行时

- 直接下载优先提供自包含安装器或完整 ZIP。框架依赖版较小，需匹配目标 TFM 和架构的 Windows Desktop Runtime。两种模式显式设置 `SelfContained`；单文件也按 RID 构建。自包含版收到运行时安全补丁后要重新构建和发布。[.NET 发布模式](https://learn.microsoft.com/dotnet/core/deploying/) · [单文件部署](https://learn.microsoft.com/dotnet/core/deploying/single-file/overview)
- WPF 发布保持 `PublishTrimmed` 和 `PublishAot` 关闭。需要缩小下载时优先量测框架依赖包与 ZIP，ReadyToRun 则分别量测发布体积、启动和目标 CPU 兼容性。[WPF 剪裁限制](https://learn.microsoft.com/dotnet/core/deploying/trimming/incompatibilities#wpf)
- 面向 Microsoft Store 时，按渠道配置 MSIX 包身份、签名、提交和更新。不改变已有 GitHub 安装版的包身份或更新协议，除非需求包含发行迁移并已验收原地升级。[微软桌面分发指南](https://learn.microsoft.com/windows/apps/package-and-deploy/publish-first-app)
- PR 校验实际 SDK 和应用 TFM，发布校验各 profile 的 TFM、RID 与自包含设置。精简包统一使用 `-needs-dotnet10` 后缀。在装有与未装 .NET 10 Desktop Runtime 的干净环境分别验证精简包和自包含包，并在 ARM64 设备上启动对应产物。
- Inno Setup 7 已正式发布，现有模板使用 6.x 的编译器发现流程。项目采用 7 时更新 CI 编译器安装和 `ISCC.exe` 路径。若设置 `SetupArchitecture=x64`，重新核对安装器 PE、安装模式、注册表视图、脚本调用的 DLL 位数及 ARM64 payload 选择，再跑旧版到新版的升级和卸载。[Inno Setup 7 变更](https://jrsoftware.org/files/is7-whatsnew.htm)

## SDK、权限与重跑

SDK 来源及 `global.json` 配置见[项目起手](project-setup.md#sdk-固定globaljson-一处说了算)，CI 从实际构建目录确认版本。PR 使用 `contents: read`，release job 才获得 `contents: write`，签名 OIDC 按需使用 `id-token`。

## GitHub Release 发布门槛

将 [publish-release.ps1.txt](../templates/publish-release.ps1.txt) 复制为 `tools/publish-release.ps1`。模板在 Ubuntu runner 使用 PowerShell 7.4+、GitHub CLI 和 GNU `sha256sum`。项目提供应用名、tag、构建提交、产物目录和上传返回的草稿 ID。

1. 上传前确认稳定 tag 仍指向本次构建提交。核对安装器、四个 ZIP 和 LF 格式的 `SHA256SUMS.txt`，运行 `sha256sum --strict -c SHA256SUMS.txt`。同 tag 已公开、较新稳定版已公开或读不到发布状态时停下。
2. 以 `draft: true` 和 `overwrite_files: false` 上传。发布 job 通过仓库内的 `desktop-release-publication` 并发组排队。同一仓库的其他发布工作流使用同一个组。
3. 通过草稿 ID 回读 tag、草稿状态、完整资产集合和每个资产的 GitHub SHA-256。确认与本次构建逐字节对应后，再按 ID 公开并显式设置 `make_latest: true`。
4. 回读 `releases/latest` 和公开下载，确认 ID、tag、完整清单及摘要。若公开后回验失败，先复核线上状态和失败步骤；已公开资产用新版本向前修复。

草稿阶段失败时可重跑。若旧草稿的同名文件已经与本次产物不一致，验证会拦截公开；先核对是否应沿用原构建产物，或经授权清理旧草稿。维护旧版分支、预发布通道或其他 Latest 策略的项目显式适配版本门槛和回读规则。[GitHub Releases API](https://docs.github.com/en/rest/releases/releases) · [Release Assets API](https://docs.github.com/en/rest/releases/assets) · [上传 Action](https://github.com/softprops/action-gh-release#inputs) · [发布任务并发](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency#example-queueing-multiple-pending-runs)

## winget 送达检查

只保留一个提交来源。默认由中央 winget-manifests 的 `apps.json` 登记并统一提交，发布仓完成 GitHub Release；既有项目自行提交时，在 release 验证成功后调用原工具，首次提交和 token 配置沿用项目流程。`GITHUB_TOKEN` 发布的 Release 不会触发其他 `on: release` 工作流。

核对实际登记状态、包标识、公开源、所选资产、架构、安装器类型及 ARP 身份。安装器支持[静默开关](project-setup.md#inno-setup-6-最佳实践配置要点)；框架依赖 ZIP 仅在声明 Desktop Runtime 依赖时作为目标。已有 portable 包改用安装器时，沿原包标识验收迁移与用户更新路径；`winget upgrade` 另核对 ProductCode、Scope 和版本识别。

公开发布后，中央巡检等待所选文件和完成标记齐备，再计算真实 URL／散列并提交。尚无公开资产的新包保留待发布登记，不生成虚构版本或摘要；发布仓只在既有要求下触发中央提交。

## 升级与卸载验收

已有安装用户时，用隔离 AppId、安装目录及用户文件哨兵验证 N→N+1：设置与用户文件保留，受管文件和 Shell 注册按产品约定清理。全新安装／卸载与旧版升级后卸载分别验收。

### 卸载时清理自启

按用户安装且已有按安装路径清理的应用入口时，复制 [per-user-uninstall.isi](../templates/per-user-uninstall.isi) 到安装脚本目录，在 `[Code]` 中定义 `#define CleanupExe "MyApp.exe"`、`#define CleanupArgs "--prepare-uninstall"` 并 `#include "per-user-uninstall.isi"`。该参数应指向项目已有的清理命令。模板在确认后调用它，失败时保留安装以便重试，主程序缺失时提示可能残留的集成项并继续卸载。全用户安装沿用卸载器内置的受保护清理实现。兼容两种安装范围时，在 include 前定义 `DispatchCleanupByScope`。从 `CurUninstallStepChanged` 按 `IsAdminInstallMode` 分派，当前用户安装调用 `CleanPerUserIntegration(Step)`，全用户安装调用内置清理。

- 用户确认卸载后、安装文件移除前，再清理本次安装的自启项。Inno Setup 的 `InitializeUninstall` 先于内置确认框执行。需要在文件移除前清理时，可用 `CurUninstallStepChanged(usUninstall)`。 [Inno Setup 卸载流程源码](https://github.com/jrsoftware/issrc/blob/is-6_7_3/Projects/Src/Setup.Uninstall.pas#L678-L725)
- 明确清理涉及哪些账户，并按 SID、应用归属和目标路径核对 Run 项、启动快捷方式和计划任务。全用户卸载可能使用另一账户的管理员凭据，`Exec` 继承卸载器的身份，`ExecAsOriginalUser` 在卸载时不可用。若只检查已加载的用户配置，应告知注销账户中可能留下的条目。 [Inno Setup Exec](https://jrsoftware.org/inno-setup/documentation/topic_isxfunc_exec.htm) · [ExecAsOriginalUser](https://jrsoftware.org/inno-setup/documentation/topic_isxfunc_execasoriginaluser.htm)
- 由卸载器或受保护的组件执行清理。提权卸载避免运行可由普通用户替换的安装目录代码。主程序缺失时仍应允许移除受管文件和卸载登记。清理未完成时记录具体失败。交互卸载给出提示，静默卸载保留可查日志。
- 用隔离安装验证确认框选「否」后启动项仍在，主程序缺失时仍能卸载，指向另一副本的启动项和用户数据保留。使用含空格及非 ASCII 字符的路径。跨账户 UAC 用标准用户发起、另一管理员账户授权的双账户环境单独验收。

### 修了卸载规则，旧版升级后仍会删除用户文件

历史安装器卸载日志可能在覆盖升级时沿用。修改清理规则后，确认旧日志的迁移方式，并在上述两条路径分别核对用户文件保留和受管文件清理。

## 应用内更新

先按[本包型的更新方式](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/verification-performance.md#按更新方式验收)选择验收终点。使用 GitHub `releases/latest` 时，将公开稳定版 tag 与本机运行版本按版本号比较。仅在远端版本较新时提示升级。若应用自行下载，区分查询发布信息失败与已找到新版但缺少当前架构的资产。

下载自包含 ZIP 时，复用 [UpdatePackage.cs](../templates/UpdatePackage.cs) 按进程架构选包和构造版本缓存路径。接入层按[缓存提交与恢复](packaging-issues.md#更新缓存里有-exe却可能是上次中断留下的半成品)核验可信摘要、解包和处理失败重试。

使用 `desktop-app-standard` 的 `audit.mjs <应用目录> --dotnet` 可检查 SDK、已知缓存、打包和安装器语言配置，再以上述运行与交付验收核对实际行为。
