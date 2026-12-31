protected override void OnStartup(StartupEventArgs e)
{
    // 对 --shots 采用同样的隔离入口；如果支持便携模式，先覆盖便携路径解析。
    if (e.Args.Contains("--smoke"))
    {
        InSmoke = true;
        ShutdownMode = ShutdownMode.OnExplicitShutdown; // 关闭第一扇测试窗口后仍能布局下一扇
        var data = Directory.CreateTempSubdirectory("wpf-smoke-data-");
        // 没有独立备份服务时只传 data.FullName。
        var backups = data.CreateSubdirectory("backups");
        // InitializeSmokeServices 必须同时隔离设置、库、更新缓存和日志；环境变量不足以重定向 Known Folders。
        InitializeSmokeServices(data.FullName, backups.FullName);
        // 仅无交互自检可识别 WPF_SMOKE_NO_TRAY=1，仍验证图标资源；普通自检验证原生注册。
        // 等消息循环可处理布局后再执行，避免验证未初始化的窗口。
        Dispatcher.BeginInvoke(() => RunSmoke(), DispatcherPriority.ApplicationIdle);
        return;
    }

    // 单实例应用在此处理转发，多实例应用省略此分支。
    if (!TryOwnInstance(TimeSpan.Zero))
    {
        Shutdown(ForwardToRunningInstance(e.Args) ? 0 : 1);
        return;
    }
    base.OnStartup(e);
    // …正常启动：加载用户配置和主题，接入托盘、热键等…
}
