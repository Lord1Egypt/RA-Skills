# 打包问题定位

| 现象 | 下一步 |
| --- | --- |
| 引用应用报 NETSDK1151 | 查是否把 RID 和自包含配置放进日常构建。按[发布配置](project-setup.md)隔离。 |
| ReadyToRun 更慢 | 固定 profile 分开测首次解包、启动和体积。避免为减小 WPF 包盲目开启裁剪或 NativeAOT。文档引用实际发布资产。 |
| 产品版本落后 | 核对本轮 tag、SHA、publish 参数和最终 EXE。git describe 可能命中祖先标签。 |
| XAML 故障漏检 | 运行[烟测](dev-switches.md)，覆盖懒加载窗口。 |
| 更新缓存命中半成品 | 用 [UpdatePackage](../templates/UpdatePackage.cs) 选择版本和架构。核实可信摘要、同卷暂存、完整提取及完成标记。模拟中断、损坏、并发和重试，避免执行下载内容。 |
| 系统卸载列表多出版本 | 检查 Inno 的 UninstallDisplayName。 |
