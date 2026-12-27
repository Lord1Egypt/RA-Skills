# 管理员自启接入

仅在需要管理员常驻时接入。使用 [ElevatedStartup.cs](../templates/ElevatedStartup.cs) 和项目选定的 TaskScheduler 包。调用方与 helper 共用可信代码中的 StartupOptions。选稳定 AppId、程序名和参数，先核实旧任务和 Run 值归属。

在 Application 构造、单实例检查和系统集成之前处理 helper。隔离模式先禁止系统写入。已有入口按下例合并，保留退出码。卸载分流仅适用于对应安装标记和账户。

```csharp
[STAThread]
public static int Main(string[] args)
{
    // 此前沿用测试/无系统集成开关，禁止系统操作时拒绝 helper 请求。
    if (ElevatedStartup.TryHandleHelper(args, Options, LogStartupError, out int code))
        return code;
    if (args is ["--prepare-uninstall"])
    {
        if (!File.Exists(Path.Combine(AppContext.BaseDirectory, "installed.mode"))) return 4;
        var result = ElevatedStartup.ChangeAsync(StartupOperation.UninstallInstalled, Options)
            .GetAwaiter().GetResult();
        return result.Outcome is StartupOutcome.Applied or StartupOutcome.Unchanged ? 0 : 4;
    }
    var app = new App();
    app.InitializeComponent();
    return app.Run();
}
```

按[实际状态](startup.md)分派。首次开启管理员用 Install，修复用 Repair，普通用 Plain，关闭用 Uninstall。超时后先查 IsHelperPending 和系统结果。跨重启另核未决操作。自定义存储保留原任务 DACL、快捷方式内容及 StartupApproved 原始字节。

## 隔离验证

将[测试入口](../templates/test-startup.ps1.txt)复制到 tools/Test-ElevatedStartup.ps1，在 PowerShell 7.4+ 运行。

```powershell
$templates = Join-Path '{SKILL_DIR}' 'templates'
pwsh -NoProfile -File tools/Test-ElevatedStartup.ps1 -TemplateDirectory $templates
```

[随包测试](../templates/ElevatedStartup.Tests/Program.cs)使用内存替身和临时快捷方式。-ValidateXml 另查任务库，-PublishSingleFile 另测本机单文件。添加脱敏历史任务、冲突和回滚用例。实际登录与权限需另验。
