# 配置、文件与视图状态

## 绿色版把配置写到了盘符根目录

单文件发布下 `Assembly.Location` 返回空字符串，拿它拼 exe 同级路径会落到盘符根目录。要用 `AppContext.BaseDirectory` 或 `Environment.ProcessPath`，写开机自启的注册表项时同理。

## 扫用户目录，一处读不了就颗粒无收

只需列出可访问文件的选择器，可按产品范围显式选择跳过的属性。下面的 .NET 选项跳过隐藏项、系统项、重解析点和拒绝访问的项，避免沿联结重复遍历。

```csharp
var options = new EnumerationOptions {
    RecurseSubdirectories = true,
    IgnoreInaccessible = true,
    AttributesToSkip = FileAttributes.Hidden | FileAttributes.System | FileAttributes.ReparsePoint,
};
```

需要报告遗漏范围的清单或审计应逐目录枚举。使用 `RecurseSubdirectories = false` 和 `IgnoreInaccessible = false`，在每个目录实际迭代的循环外捕获访问或 I/O 异常，记录路径和原因，保留已取得的条目，继续处理其余目录。区分预先声明的排除项与范围内的读取失败；后一种情况标记结果不完整。产品确需跟随重解析点时，应检测循环与重复。Shell 命名空间的属性读取同样按条目处理。[EnumerationOptions.IgnoreInaccessible](https://learn.microsoft.com/en-us/dotnet/api/system.io.enumerationoptions.ignoreinaccessible)

## 托盘常驻应用的临时导出/物化文件长期堆积

用 OLE `CF_HDROP` 交付内存或 Blob 内容时，先物化为文件，再按[导出与剪贴板临时文件](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/house-style.md#导出与剪贴板临时文件)管理路径。若数据对象通过 `IDataObjectAsyncCapability` 与目标协商了异步提取，`DoDragDrop` 返回时检查 `InOperation`，仍在传输则等 `EndOperation`。仅交付路径且没有接收方完成通知时，沿用约定保留期；一次打开文件未遇到共享冲突无法证明接收方已读完。[Shell 异步拖放](https://learn.microsoft.com/en-us/windows/win32/shell/datascenarios#dragging-and-dropping-shell-objects-asynchronously)

## 配置损坏后，自动保存把原文件覆盖成默认配置

WPF 设置绑定、语言解析、迁移和退出事件都可能触发保存。在共用保存入口执行[用户配置读写规则](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/house-style.md#用户配置的读取与写入)。通过文件读取结果区分首次运行和读取错误；`File.Exists` 返回 false 也可能是访问失败。

修改保存链时，用隔离配置分别走首次运行和损坏文件启动。前者应能保存，后者经过绑定初始化和退出后原始字节应保留。已有备份或修复功能时，覆盖其失败路径并检查显示的错误。[File.Exists](https://learn.microsoft.com/en-us/dotnet/api/system.io.file.exists)

## 替换配置或快捷方式时偶发拒绝访问

在诊断日志中记录文件路径、失败阶段和 HRESULT。若确认失败发生在同目录临时文件替换目标的步骤，且属于短暂的共享冲突，可仅对替换做短时有限重试。Windows 有时也会以「拒绝访问」报告这种冲突，持续权限错误仍应原样报告。替换成功后再更新内存中的已保存状态，重试耗尽时保留上次提交值。快捷方式回滚使用原始字节恢复，恢复后读回再报告结果。用临时文件分别模拟占用释放和持续占用，核对恢复结果及失败后的磁盘与内存状态。

## 后台扫描完成了，筛选列表仍然卡顿

把扫描入口放进 `Task.Run` 后，搜索或切换筛选仍会卡住：筛选谓词、行属性 getter 又根据路径调用了 `File.Exists` / `Directory.Exists`。网络目录和离线路径的延迟因此重新落到 UI 线程上。

在后台扫描阶段计算分类结果，并按目录复用探测；UI 过滤读取已计算的值。若后台结果缓存跨线程共用，检查其线程安全。用注入的慢探测计数器验证同目录只查一次、后续过滤不再查磁盘；模拟延迟只能证明调用边界，真实网络盘仍需单独实测。

## 面板里已保存编辑，主窗口列表仍显示旧值

两个入口共享同一个模型，但各自持有行 ViewModel。模型就地修改后，`ObservableCollection` 本身没有增删事件，行也没有发属性通知，磁盘保存成功仍不会更新另一处展示。

沿现有保存回调通知相关列表刷新或重建行，并尽量保留选中项；局部刷新能解决时无需增加全局事件总线。用于跳过重建的签名必须覆盖显示字段及身份字段，否则内容变了仍会被当作未变。回归测试同时断言另一入口的行值已更新、保存重读一致；复制和排序还要检查重读后的父引用与执行顺序。
