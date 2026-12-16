# 升级 WPF 应用的依赖

按[任务入口](../SKILL.md)确定范围。新项目生成骨架后核对所需依赖，整体升级覆盖应用、共享库、测试、本地工具和 CI。升级前可直接引用本地或 CI 的构建与测试记录，核对源码（含相关未提交改动）、还原的依赖、SDK、目标框架和相关发布配置。基线只补输入已变或缺少记录的部分。只读评估使用仓库文件、已有还原结果和包源，保持项目文件原样。

## 已采用的建议依赖必须升级

核对 [已选组件](project-setup.md#第一个项目装什么) 的实际解析版本。可写时升级至目标线最新兼容稳定版，含测试工具及必要跨大版本迁移。xunit.v3 是包名，不限制 NuGet 主版本。尊重只读和明确锁版，记录阻碍、当前值、目标值与复查条件。

## 对齐技能指定的大版本

WPF 应用以 `net10.0-windows` LTS 为目标，使用稳定的 `10.0.x` SDK 和 .NET 10 Desktop Runtime。新建与整体升级按此对齐。局部任务检查是否偏离该基线，框架迁移按实际任务范围处理。支持期及服务补丁以微软通道为准。[.NET 支持策略](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core)

分别核对构建 SDK、实际 TFM 和发布运行时补丁。

```powershell
$release = Invoke-RestMethod 'https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json'
$sdk = $release.'latest-sdk'
if ($sdk -notmatch '^10\.0\.\d+$') { throw '无法从 .NET 10 通道确认稳定 SDK' }
$release | Select-Object 'latest-sdk','latest-runtime','support-phase','eol-date'
```

1. 同步应用 TFM、共享属性、测试、发布 profile、安装包运行时检查与下载提示，保留所需 Windows 平台后缀。纯逻辑库按消费关系选择 TFM，保留对外承诺的附加目标。旧 .NET Framework 工程另核对项目格式和 API 兼容性。
2. 在 `global.json` 固定稳定 SDK 和有意选择的 roll-forward，例如 `latestFeature` 和 `allowPrerelease: false`。在实际构建目录验证 `dotnet --version`，从还原或发布结果另外核对运行时补丁。[SDK 选择规则](https://learn.microsoft.com/dotnet/core/tools/global-json)
3. 已使用其他大版本时，核对 .NET 10 缺少的 API、语言功能和 NuGet 资产，再调整实现或选兼容包并实测。核对目标 Windows 版本和 RID；有 ReadyToRun、混合模式或原生 DLL 时，在发行包中实际加载相关组件。[Windows 支持表](https://learn.microsoft.com/en-us/dotnet/core/install/windows)
4. 检查应用实际使用的 Actions、本地工具和安装器，沿用兼容的稳定线。已有 Inno Setup 6 方案时核对该线的服务更新。遇到厂商 SDK 或设备约束时，记录具体证据并继续独立可完成的升级。

## 更新 NuGet 包

已采用建议依赖按上节执行。其他依赖在全面维护时全量检查，局部任务沿受影响路径检查；兼容当前 TFM／平台的稳定补丁和次版本默认直接升级，不只列作建议。依据包元数据、约束和发布说明判断兼容性；其跨大版本升级按请求范围评估。存在已知破坏性变更、额外 SDK／TFM 迁移或无法验证时记录阻碍。

按 NuGet.Config 和 source mapping 还原，执行 `dotnet list <项目> package --outdated` 和 `dotnet list <项目> package --vulnerable --include-transitive`。更新生效的 PackageReference、中央 PackageVersion 或 MSBuild 属性，核对所有消费项目。传递依赖优先升级直接引用。按 SDK、TFM、RID 复验；有锁文件时先 restore --force-evaluate 审阅差异，再 restore --locked-mode。重查漏洞与过期项，注明不可用源。

## 验证与交付记录

允许修改的任务按仓库 runner 跑 Release 构建和测试，结果判定见[自查工具](dev-switches.md#测试运行与结果判定)。在 Windows 启动应用、打开受影响窗口；涉及单文件、原生 DLL 或托盘时，再发布对应 profile 并运行产物。只读评估报告已有证据与待验项。

交付时记录目标大版本、实际 SDK／TFM、依赖解析版本前后对比、已执行的 Windows 检查，以及未达目标的具体阻碍和复查条件。
