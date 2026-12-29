protected override void OnStartup(StartupEventArgs e)
{
    if (e.Args.Contains("--smoke"))
    {
        InSmoke = true;
        ShutdownMode = ShutdownMode.OnExplicitShutdown; // 关闭第一扇测试窗口后仍能布局下一扇
        var data = Directory.CreateTempSubdirectory("wpf-smoke-data-");
        // 没有独立备份服务时只传 data.FullName。
        var backups = data.CreateSubdirectory("backups");
        InitializeSmokeServices(data.FullName, backups.FullName);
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
