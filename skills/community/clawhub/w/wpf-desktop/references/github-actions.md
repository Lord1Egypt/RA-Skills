# WPF 持续集成与发布

按交付范围选一份工作流复制到 .github/workflows/ci.yml。两份都限制令牌权限、禁用 checkout 凭据持久化，分支新提交可取消旧任务。

[基础 CI](../templates/ci.yml)只构建和测试。将 SOLUTION 换成实际解决方案路径，沿用项目的 global.json 或在 setup-dotnet 中指定 SDK。示例用 VSTest，采用 MTP 时替换测试命令。每轮使用独立的 TRX 目录，缺报告、零执行或失败时停止。仅构建的项目可删除测试步骤。需要测试时核对[实际执行数量和结果](dev-switches.md)。

[工作流检查](deployment-checks.md)识别直接构建、隐式构建的 dotnet test 和常见 GitHub Release 步骤。识别到发布时检查构建与测试是否在前面或上游任务中。它不执行脚本，也不展开矩阵、条件表达式、包装脚本或复用工作流。独立的发布工作流需另核来源提交、构件和上游运行结果。

## 完整发布预设

[发布 CI](../templates/ci-release.yml)适合提供安装器和多架构便携版的项目。**采用此模板后，推送符合 vX.Y.Z 的标签会自动公开正式版并更新 Latest。** 需要人工批准的项目应先给发布任务配置审批环境。未启用发布时使用基础 CI。

1. 将 Xxx、项目路径、安装脚本和设置文件位置改成项目实际值。使用 .NET 10、MTP 测试项目，并在 global.json 顶层加入 `"test": { "runner": "Microsoft.Testing.Platform" }`。保留至少一项实际测试和应用启动烟测。用 [部署检查](deployment-checks.md)核对配置。
2. 准备 win-x64、win-arm64 及两份带 -needs-dotnet10 后缀的 pubxml。分别输出到 bin/Release 下的 publish-x64、publish-arm64 及相应后缀目录。自包含和框架依赖的 RID、运行时模式和版本在打包前核对。将清单读取、打包、发布、烟测和安装验证五个脚本放到 tools，去掉 .txt 后缀。应用接入 [--smoke](dev-switches.md)，在临时目录写入与烟测脚本约定的成功标记。
3. 安装器示例使用 Inno Setup 6、x64、按用户安装和 AppVersion 宏。安装测试会在一次性 Windows 跑机创建临时普通账户并在结束后删除。配置 Azure 签名时先签应用、构建并签安装器，再核对签名和计算摘要。未配置时在发布说明中标明签名情况。
4. ARM64 任务复用同一提交和构件 ID，在原生跑机核对两份 ZIP 的摘要后执行烟测。发布任务串行执行，先检查标签提交、版本次序和文件，再创建禁止覆盖的草稿。核对草稿 ID 和附件摘要后公开，最后回读 Latest 和下载文件。

保留 WPF_RELEASE_TEMPLATE 标识会自动启用配套严格检查。改用自有流程时可移除标识并使用通用检查，按实际包型保留等效验证。

## 可选发布工具

将[命名与清单脚本](../templates/read-release-plan.ps1.txt)和所需的[打包](../templates/package-release.ps1.txt)、[GitHub 发布](../templates/publish-release.ps1.txt)脚本复制到 tools，去掉 .txt。常用命名直接传应用名和标签，打包与发布核验共用参数。

```powershell
$release = @{ AppName = 'App'; Tag = 'v1.2.3'; ZipTargets = @('x64', 'arm64'); PortableOnly = $true }
./tools/package-release.ps1 @release -PublishRoot artifacts/build -OutputDirectory artifacts/release
./tools/publish-release.ps1 @release -Commit $env:GITHUB_SHA -AssetDirectory artifacts/release
```

上例将 publish-x64 和 publish-arm64 中的 App.exe 及其资源打包为 App-v1.2.3-win-x64.zip 和 App-v1.2.3-win-arm64.zip。省略 ZipTargets 时，带安装器的常规调用默认核对 x64、arm64 及各自的 -needs-dotnet10 四份 ZIP，缺包报错。PortableOnly 默认只取 x64。其他组合用 ZipTargets 覆盖。可用 x64-compact 等后缀区分包型。含安装器时移除 PortableOnly，打包用 -Installer 指定源文件，输出 App-v1.2.3-setup.exe。产品版本默认取标签去掉数字前的 v，可用 -ExpectedProductVersion 覆盖。模板打包前核对每份应用 EXE 和安装器的实际 ProductVersion（MSI 只读查询 Property 表；接受正常构建元数据及 Inno 填充空格），不符或缺失即拒绝，不生成发布资产。自有打包脚本保留等效门禁，并用旧安装器错标新版本验证拒绝。 ZIP 打包按暂存目录的显式根条目归档（保留资源、隐藏文件），不得使用产生 `./` 前缀的 `tar -C <目录> .`。解包前直接核对 ZIP 内原始路径：应用 EXE 必须以清单指定的根文件名唯一存在，拒绝 `./` 前缀，避免便携包校验失败。

### 自定义命名

标签含路径、应用名与包名不一致或目录另有约定时，用 -Plan 替代上述命名参数，保留 -Tag。由项目提供可信的[发布清单](release-plan.json)，不要从下载结果反推期望文件。

- tag 与本次 Git 标签精确匹配。version 填 EXE 的产品版本，可省略构建元数据。executable 是应用文件名。
- 每个 ZIP 指定 name、arch 和 PublishRoot 下的一级目录 directory。支持 x86、x64 和 arm64。同架构多包用不同的 variant 区分。profile 与 selfContained 供[构建核验](deployment-checks.md)选用。
- checksums 指定摘要文件名，省略时使用 SHA256SUMS.txt。
- 如包含安装器，在清单中指定 installer 文件名，用 -Installer 提供扩展名相同的源文件（忽略大小写）。模板在输出目录暂存一份副本，校验版本后将该副本移到发布路径，避免校验后再次读取已被替换的源文件。仅有安装器时设置 `"packages": []`，仍执行相同校验。

```powershell
$tag = $env:GITHUB_REF_NAME
./tools/package-release.ps1 -Plan plan.json -Tag $tag -PublishRoot artifacts/build -OutputDirectory artifacts/release
./tools/publish-release.ps1 -Plan plan.json -Tag $tag -Commit $env:GITHUB_SHA -AssetDirectory artifacts/release
```

打包时用 -NativeLibraries 和 -RequiredFiles 声明外置依赖。需要签名时加 -RequireSigning。执行烟测需提供同目录的[烟测脚本](../templates/test-release-smoke.ps1.txt)，常规命名和清单模式都默认对本机架构的 ZIP 执行烟测，确需跳过时传入 `-Smoke:$false` 并注明缺口。显式提供烟测标记或环境时也会执行。其他架构在对应主机上另验。使用[安装测试](../templates/test-installed-release.ps1.txt)时，在全新普通账户中传入 -ExecutableName，默认检查 ApplicationData 下的应用同名目录/settings.json。路径可用 -SettingsRelativePath 覆盖，使用本地目录时加 `-SettingsRoot LocalApplicationData`。

GitHub 脚本使用 gh 和 GITHUB_REPOSITORY。默认 Guard 只读核对本地清单、标签提交及重复发布。草稿及上传由项目流程负责。用 `-Phase VerifyDraft -ReleaseId <编号>` 比对草稿、附件及摘要。预发布加 -Prerelease。仅获授权后才用 Publish 阶段公开对应草稿并下载复核。公开后的核验失败需报告，不自动重发。

完整发布模板的打包、Guard 和 Publish 步骤共用单条 PowerShell 命令的静态检查，允许参数换序和行尾注释，拒绝未知或重复参数。`-ZipTargets` 接收字符串数组，可分别给每个目标加引号。整串加引号会被当成一个目标。Guard 和 Publish 都须指定 `-AssetDirectory`，与下载和上传使用同一目录。可写 `release-assets/.`、`./release-assets`、`$pwd/release-assets` 或 `$env:GITHUB_WORKSPACE/release-assets`。保留目录名大小写，避免使用父目录跳转。

发布前确认测试与打包使用同一提交，跨任务传递本轮上传的构件 ID。签名应先于最终摘要计算。上传缺件时停止，草稿核验失败保留草稿。并发发布时按发布渠道串行处理，防止交错更新。检查脚本能跟踪直接的 needs 与步骤输出引用，仍需从实际运行记录核对提交和文件摘要。

独立脚本默认不设为 Latest。需要提升正式版时显式加 -MakeLatest，标签 vX.Y.Z 与产品版本一致的正式版自动启用稳定渠道检查，拒绝回退到已公开稳定版之前，提升前复核当前 Latest。-StableChannel 可强制要求该格式。其他渠道如已有正式版，用 -ExpectedLatestTag 核对当前 Latest。其他标签策略由项目决定。签名及写权限仅给可信任务。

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

## 发布链故障定位

- 以全新普通账号实际安装、启动与卸载。Start-Process -Credential -LoadUserProfile 不保证子进程的环境块来自该账号；安装测试模板在写任何文件前，从实际 access token 以 CreateEnvironmentBlock(inherit=false) 重建环境，按 SID 查 ProfileList 校验路径。不要用 runneradmin 的 APPDATA，也不要仅覆盖 TEMP。若校验失败应停止。
- 模板对安装、应用烟测、卸载分别计算同一个配置哨兵的 SHA256；项目可用 -SettingsSentinel 传有效的非默认配置，验证迁移以及真实设置、库、备份、更新缓存均不受烟测干扰。安装器错误、退出码、卸载登记、EXE 残留、数据变更分别定位，失败时输出 Inno 的独立 /LOG 日志。仅在临时测试账户中执行。
- 无交互的新账户或 hosted ARM64 runner 可能没有 Explorer 通知区。仅这些烟测调用 -NoShellTray；应用在 --smoke 内识别 WPF_SMOKE_NO_TRAY=1，仍检查托盘资源并构造、布局窗口，不能删掉托盘检查或吞异常。交互式 x64、已有真实托盘测试继续实际注册托盘。包内两种 ARM64 仍在原生主机运行。
- Inno fixture 先写阶段日志、区分夹具与生产代码。若 WScript.Shell CreateShortcut 的自动化包装在提升或 runner 环境失败，用 PowerShell 调用原生 IShellLinkW/IPersistFile 预先创建实际 .lnk；生产卸载器仍按真实目标执行选择性清理，同时验证其他副本、账户及设置保留。任务计划 COM 使用生产同一 CLSID，不绕过检查。
- 如果 Inno 版本可能影响故障，固定项目验证过的官方版本、下载路径及 SHA256，使用独立便携编译器并分别复验。不要把更新编译器当作已确认的根因。例如官方 Inno Setup 6.7.4 发布资产及摘要见 https://github.com/jrsoftware/issrc/releases/tag/is-6_7_4 。配套 fixture 和真实安装包使用同一编译器。无法复现时保留分阶段诊断。
- GitHub 核对 tag 时使用 URL 编码后的完整 refs/tags/<tag>，确保带注释标签解析到提交且不与同名分支混淆；tags/<tag> 可能导致 422。与已验证源 SHA 严格相等；同样更新离线 mock，并测试移位标签拒绝、已公开版本拒绝。
- 上传草稿时省略正文、正文文件和自动生成选项，`overwrite_files: false` 仅保护附件。将安装说明放在 Publish 步骤的 `WPF_RELEASE_NOTES_PREFIX`。脚本按上传返回的 ID 核对草稿，正文为空或仅有空白时才请求 GitHub 自动生成记录。发布前复读仍为空才一并写入，否则省略 `body`，保留人工说明。生成失败时停止发布。单独调用脚本且未设置前缀时保持原文。
- 如启用签名，先签名再计算 SHA256。公开仓库自动生成构建来源证明。私有和内部仓库默认跳过证明，使用 GitHub Enterprise Cloud 且确认支持后，可将仓库 Actions 变量 `WPF_ATTEST_PRIVATE` 设为 `true` 启用。保留 build-release 的 `id-token: write` 和 `attestations: write`，启用后证明失败须阻止上传。
- 无论是否生成证明，上传后都要按摘要、草稿 ID 与下载字节回读。构建来源证明不能替代 Authenticode 签名，未签名时如实说明。
- 如需发布前试跑，优先复用现有 build-release + verify-arm64，显式指定待发布版本和不可变 commit SHA，仅上传 Actions artifact，禁止创建 tag、draft、Release，也不授予 contents:write。待实际 tag 精确指向同一 SHA 后，才能由正式发布任务校验并发布同一批产物；若正式任务重新构建，必须重新烟测和核对摘要。不为少数项目重复添加一套编译脚本。
