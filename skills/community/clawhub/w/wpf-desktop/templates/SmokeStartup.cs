protected override void OnStartup(StartupEventArgs e)
{
    if (e.Args.Contains("--smoke"))
    {
        InSmoke = true;
        ShutdownMode = ShutdownMode.OnExplicitShutdown; // 关闭第一扇测试窗口后仍能布局下一扇
        var data = Directory.CreateTempSubdirectory("xxx-smoke-data-");
        InitializeSmokeServices(data.FullName, Path.Combine(data.FullName, "backups"));
        // 等消息循环可处理布局后再执行，避免验证未初始化的窗口。
        Dispatcher.BeginInvoke(() => RunSmoke(), DispatcherPriority.ApplicationIdle);
        return;
    }

    if (!TryOwnInstance(TimeSpan.Zero))
    {
        Shutdown(ForwardToRunningInstance(e.Args) ? 0 : 1);
        return;
    }
    base.OnStartup(e);
    // …正常启动：加载用户配置和主题，接入托盘、热键等…
}
