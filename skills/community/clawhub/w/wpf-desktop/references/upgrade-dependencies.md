# 依赖升级

WPF 随 Windows Desktop Runtime 发布。先查[微软通道索引](https://builds.dotnet.microsoft.com/dotnet/release-metadata/releases-index.json)，再核对构建目录 dotnet --version 和实际发布运行时。2026-12-26 稳定版快照如下。

| 选择 | 目标框架 | SDK | Desktop Runtime |
| --- | --- | --- | --- |
| [最新稳定版 11 STS](https://dotnet.microsoft.com/en-us/download/dotnet/11.0) | net11.0-windows | 11.0.101 | 11.0.1 |
| [模板默认 10 LTS](https://dotnet.microsoft.com/en-us/download/dotnet/10.0) | net10.0-windows | 10.0.405 | 10.0.16 |

要求最新稳定版或已采用 11 时走 STS。保留项目锁版、Windows 平台后缀和共享库承诺。局部任务先判断框架迁移是否在范围内。迁移时同步 global.json、TFM、CI、发布配置、安装器的 Desktop Runtime 探测与下载提示，复核[部署检查](deployment-checks.md)。

按 [.NET 11 WPF 修复](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/whats-new/net110) 选择回归项。自包含包加载混合模式程序集时核对 ijwhost.dll 的打包或单文件提取结果，在干净机器启动并实际调用组件。使用 Fluent 的 Windows 10 应用复测背景，启用 EnableWeakEventMemoryImprovements 的应用重复打开、关闭带弱事件订阅的窗口并触发回收，检查清理异常。

只读或锁版要求优先。允许改动时将已采用的[建议组件](project-setup.md)升至目标线最新兼容稳定版，含必要大版本迁移。其他依赖按范围升级兼容补丁和次版本。整体检查共享库、测试、CI 与安装器，局部沿受影响路径查。区分包名和版本，例如 xunit.v3。

按实际 NuGet 源和中央版本配置更新，传递风险先升级引入方。锁文件先用 restore --force-evaluate 审阅，再用 restore --locked-mode 验证。[复查包源和发布配置](deployment-checks.md)，按架构运行 Release 测试、受影响窗口和实际原生依赖。说明版本前后值、不可用源及阻碍。
