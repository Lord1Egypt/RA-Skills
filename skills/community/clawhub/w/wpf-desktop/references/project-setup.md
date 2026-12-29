# WPF 项目选择

已有项目或明确指定 WPF 时沿用。全新且未定方案时再比较 WinUI、现有控件、团队经验和分发约束。

## 组件与工程

- 简单窗口可用 code-behind，共享状态多时选 CommunityToolkit.Mvvm。已有 WinForms 可用 NotifyIcon，否则评估 H.NotifyIcon.Wpf。托盘身份和释放见[生命周期](window-lifecycle.md)。
- 沿用主题服务，新项目可评估 Fluent。复用语义画刷，高对比度核对滚动条、Thumb、轨道及键盘行为。长译文与 DPI 见[布局](window-layout.md)。
- 设置优先兼容旧格式，新项目可用 System.Text.Json。日志有多目标或查询需求再引入结构化工具。服务依赖复杂时再引入容器。Win32 签名维护成本高时考虑 CsWin32。
- 沿用项目测试框架，新项目可用 xunit.v3。WPF 测试与纯逻辑分离，集成测试按[宿主要求](dev-switches.md)执行。

## 框架替换与后台执行

先确定 UI 忙碌时必须继续的任务。对同一命令比较正常入口和无窗口调用，记录接收、入队、执行和界面回写。只读时使用已有日志。区分渲染成本、消息循环阻塞和业务依赖。

先选一条可独立执行的命令，按[架构边界](architecture-boundaries.md)逐步迁移并验证。拆库可保留单进程交付。只有要求独立存活或故障隔离时再考虑进程边界，连同 IPC、取消、升级和数据所有权一起评估。框架替换需有原型数据和用户路径收益。

## 构建与分发

按[依赖基线](upgrade-dependencies.md)适配 [global.json](../templates/global.json) 和[清单](../templates/app.manifest.xml)。已有 VSTest 项目不直接套用 MTP 配置。应用项目参考以下结构，调整资源路径与入口。

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>WinExe</OutputType>
    <TargetFramework>net10.0-windows</TargetFramework>
    <UseWPF>true</UseWPF>
    <Nullable>enable</Nullable>
    <AssemblyName>Xxx</AssemblyName>
    <ApplicationIcon>Resources\app.ico</ApplicationIcon>
    <ApplicationManifest>app.manifest</ApplicationManifest>
    <Version>0.0.1</Version>
  </PropertyGroup>
</Project>
```

RID、自包含和单文件属性放在独立 pubxml，避免影响日常构建和测试引用。单文件还原可能增加隐式依赖，按实际 profile 验证锁文件。示例为自包含 x64。

```xml
<Project>
  <PropertyGroup>
    <Configuration>Release</Configuration>
    <TargetFramework>net10.0-windows</TargetFramework>
    <RuntimeIdentifier>win-x64</RuntimeIdentifier>
    <SelfContained>true</SelfContained>
    <PublishSingleFile>true</PublishSingleFile>
    <IncludeNativeLibrariesForSelfExtract>true</IncludeNativeLibrariesForSelfExtract>
    <EnableCompressionInSingleFile>true</EnableCompressionInSingleFile>
    <DebugType>none</DebugType>
    <PublishDir>bin\Release\publish-x64\</PublishDir>
  </PropertyGroup>
</Project>
```

[完整发布预设](github-actions.md#完整发布预设)提供 x64 安装器，以及 x64 和 ARM64 各一份自包含、框架依赖 ZIP。按目标设备、运行时可用性和原生依赖调整。各 profile 独立输出，框架依赖去掉单文件压缩并标明所需 Desktop Runtime。原生 DLL 按实际加载方式嵌入或随包分发。

采用 [Inno 模板](../templates/setup-x64.isi) 时沿用 AppId。普通桌面应用默认按用户安装，机器部署或受保护目录选全用户安装。示例使用英文向导，已有项目沿用其语言配置。[登录权限](startup.md)单独决定。安装、卸载与策略检查使用项目支持的语言。EXE、窗口、安装器及快捷方式分别核对图标。[发布](github-actions.md)按包型验证升级。
