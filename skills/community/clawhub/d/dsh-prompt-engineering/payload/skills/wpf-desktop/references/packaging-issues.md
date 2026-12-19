# 构建、发布与更新故障

## 测试工程引用 App 就报 NETSDK1151

先检查发布属性是否写在 csproj，导致测试引用了自包含可执行工程；这些属性也会影响日常 build/run。将 `RuntimeIdentifier`、`SelfContained`、`PublishSingleFile` 移入 [pubxml](project-setup.md#发布四份-pubxmlx64--arm64--自包含--框架依赖csproj-一个发布属性都不放)。该节也统一说明压缩、原生库提取和独立输出目录；`NETSDK1176` 则检查是否为框架依赖包启用了单文件压缩。不在测试工程再补一套相反属性。

## 开了 ReadyToRun 反而更慢

压体积别往 `PublishTrimmed` 和 NativeAOT 上想，[微软官方文档](https://learn.microsoft.com/dotnet/core/deploying/trimming/incompatibilities)写得很直接：WPF 大量用反射，裁剪后几乎跑不起来，所以 .NET SDK 里 WPF 的裁剪支持是关闭状态。剩下的就只有 `EnableCompressionInSingleFile` 和 `PublishReadyToRun`，后者默认别开。

压缩可用范围按 [pubxml 配置](project-setup.md#发布四份-pubxmlx64--arm64--自包含--框架依赖csproj-一个发布属性都不放)执行。评估压缩时同时测量下载体积与运行时的解压开销。[单文件压缩](https://learn.microsoft.com/dotnet/core/deploying/single-file/overview#compress-assemblies-in-single-file-apps)

用同一发布 profile 对照 R2R 开关前后的体积和启动记录。单文件发布时，把首次解包单列，按[共用性能记录](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/verification-performance.md#性能测量约定)标明每组缓存条件。

框架程序集已有预编译映像，额外收益取决于应用代码在启动路径中的占比。按各发布 profile 分别决定，只有收益足以抵消体积与构建成本时才启用；取舍说明留在项目配置附近。

## 文档里的体积数字，发两版就对不上了

文档说明自包含版与框架依赖版的使用差异，确切包大小链接发布资产列表。避免在多语言 README 中复制每版都会变化的大小；需要讨论构建选项收益时，用同一条件的增量对照。

## 版本号发出去还是上一版

发布版本从本次已校验的 tag（或定版 job 输出）取一次。所有 profile 共用 `dotnet publish -p:Version=$v`，同一个值传给安装器和资产命名。日常构建直接使用项目的开发版本。默认模板不需要查 Git 历史。已有版本工具依赖历史时，保留它需要的 checkout 深度，仅让一个入口负责发布版本。

`git describe --tags --abbrev=0` 可能返回祖先提交上的 tag。遇到版本错位，先核对本次发布提交与传给 publish 的值，再看最终 EXE 的产品版本。共用打包脚本会在生成 ZIP 前检查每个 profile 的 EXE，并在解包后做同一检查。项目使用独立产品版本格式时，见[打包参数](github-actions.md#共用打包入口)。[Git describe](https://git-scm.com/docs/git-describe) · [.NET SDK 源修订号](https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#includesourcerevisionininformationalversion)

## XAML 写错了却一路带到发版

编译成功没有覆盖所有窗口的懒加载 XAML；按 [smoke 实现及 CI 判定](dev-switches.md#--smokeci-里防-xaml-错误带到发版)逐窗构造与布局。

## 更新缓存里有 exe，却可能是上次中断留下的半成品

直接解压到最终版本目录，下次只凭 `File.Exists` 命中缓存，会把未完成提取的文件报告成可用。并发检查也可能互相覆盖暂存文件。

在同卷唯一暂存目录内下载，按所选资产的可信 SHA256 校验后再提取，确认预期 exe 后再移动到最终目录。既有缓存需要完成标记及内容核验；本地摘要能检查意外损坏，不能代替可信来源验证。替换无效旧缓存时保留恢复路径，失败后清理本次暂存目录。进程内并发用互斥保护；它不覆盖多进程竞争，先核对应用的单实例边界。

用 HTTP 替身与临时目录覆盖中断缓存、篡改、提取失败后的重试和并发调用。更新接口的错误语义见[应用内更新](github-actions.md#应用内更新)。不要在测试中执行下载内容，或覆盖用户正在运行的 exe。

## 安装后应用名称在系统列表中带有「version xx」

检查 Inno Setup 是否缺少 `UninstallDisplayName`；配置只保留在 [Inno 要点](project-setup.md#inno-setup-6-最佳实践配置要点)，修改后核对系统应用列表中的实际名称。
