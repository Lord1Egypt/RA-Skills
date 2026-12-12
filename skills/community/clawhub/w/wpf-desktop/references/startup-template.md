# 管理员自启模板：接入与隔离测试

实现或同步管理员自启时，默认复制 [ElevatedStartup.cs](../templates/ElevatedStartup.cs) 及随附隔离测试。保留历史任务迁移等产品差异的条件见[例外](../SKILL.md#例外)。权限与状态回读见[自启部署与排查](startup.md)。

## 模板能力与边界

模板适用于 .NET 10 Windows apphost，支持框架依赖／自包含单文件。任务后端采用 NuGet `TaskScheduler`，通过其托管接口注册 XML，无需外置脚本、临时 XML 或命令字符串；Startup 快捷方式保留严格读写适配器。任务名包含应用 ID 和用户 SID，元数据标记归属；同名但归属不符的任务拒绝覆盖或删除。归属标记防止误操作，不能替代访问控制。

模板只支持请求者本人的管理员账户同账户 UAC；helper 在写入前拒绝其他账户。账户资格的前置判断见 [账户资格与当前权限](startup.md#账户资格与当前权限)。

任务、Run 值和 Startup 快捷方式在同一事务内完成变更。普通模式在当前用户进程中处理，修改管理员任务时复用同账户提权 helper。先读取旧值，验证任务注册或删除后再更新普通启动项。失败时恢复并回读旧状态，回滚不完整单独报告。快捷方式回读校验程序路径、完整参数和工作目录，回滚使用原始 `.lnk` 字节以保留描述、图标等属性。损坏、锁定或超出模板大小上限时中止变更。操作锁按应用和用户隔离，跨进程和会话，仅允许当前用户访问（.NET 10 `NamedWaitHandleOptions`）。

管理员自启的 `Repair` 会创建或修复计划任务，将任务指向当前 `Environment.ProcessPath`，配置当前用户登录触发、`InteractiveToken`、`HighestAvailable`、独立工作目录、允许电池运行、无执行时限和忽略重复实例。它不会启动任务、安装钩子、退出旧驻留实例或迁移配置。旧版无归属标记／不同名称的任务，需要调用方验证旧动作和账户后按迁移规则备份处理，不能只凭名称认领。

## 库选型与已知边界

默认随模板采用托管任务后端、事务和回读。应用负责接入权限选择、入口分流和状态反馈。依赖版本按[升级流程](upgrade-dependencies.md)查询配置包源。

| 方案 | 已验证的能力／边界 | 模板选择 |
| --- | --- | --- |
| `TaskScheduler` 2.12.2 | 可保留 XML、交互式主体、注册标志和 SDDL，省去手写任务 COM 生命周期。`TaskService.GetTask`／`TaskCollection.Exists` 会吞查询异常，不能用于事务的严格回读。 | 采用托管注册／删除接口；通过 `RootFolder.Tasks[name]` 严格读取。只在已打开文件夹内的单项查询识别 `0x80070002`／`0x80070003` 为不存在；连接、文件夹获取及其他查询失败仍报错。 |
| `WindowsShortcutFactory` 1.2.0 | `Arguments`、`WorkingDirectory` 等 getter 使用固定 260 字符缓冲区；实际包写入 300 字符参数后只读回 259。不能满足完整快照与回滚要求。 | 暂不作为默认依赖，保留现有扩容读取和明确错误传播。后续版本通过长参数、损坏／锁定文件及旧工作目录回滚测试后再评估替换。 |

来源：[TaskScheduler 源码](https://github.com/dahall/TaskScheduler)、[WindowsShortcutFactory 读取实现](https://github.com/gdivis/WindowsShortcutFactory/blob/master/WindowsShortcutFactory/WindowsShortcut.cs)。若产品要求零第三方依赖，可沿用已验证的原生适配器，并承担签名、资源释放和边界行为的维护；本模板不再同时维护两套任务后端。

## 接入步骤

1. 先在采用模板的应用项目添加 `TaskScheduler` 依赖；本次验证版本为 2.12.2，后续按依赖升级流程核对稳定版，已有中央包管理时在其版本表维护：

   ```xml
   <PackageReference Include="TaskScheduler" Version="2.12.2" />
   ```

   复制模板、调整命名空间，在受信应用代码中配置，例如 `StartupOptions Options = new("Example.App", "Example.exe", "--tray")`。调用方和 helper 使用同一份确定性的配置，包含 `UseStartupShortcut` 和启动参数。`AppId` 用于本应用的 Run 值名和 `.lnk` 文件名，需选用稳定且唯一的名称；迁移前核对历史名称和归属。helper 命令行只接受下文所列操作和延迟配置，以及请求者 SID。
2. 在 WPF `Application` 构造、单实例检查及配置／钩子初始化之前分流 helper。配置 `<StartupObject>你的命名空间.Program</StartupObject>`；已有入口时在原入口接入：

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

   日志函数不依赖设置写入。仅放在 `OnStartup` 不能保证早于 App 构造中的副作用。显式传播 `Application.Run()` 返回值，不能只调用 `Shutdown(code)` 后丢弃入口退出码。

3. 「修复」按 Windows 已确认的模式分派。表单有草稿时，按[设置页与状态回读](startup.md#设置页与状态回读)处理。确认没有管理员任务时，普通自启可通过本用户的非提权入口修复。需要修改管理员任务时，调用 `await ElevatedStartup.ChangeAsync(operation, Options)` 请求同账户 UAC，包括从管理员模式切回普通模式。

   | 用户操作 | `StartupOperation` |
   | --- | --- |
   | 开启管理员自启 | `Install` |
   | 移动／升级后修复普通自启 | `Plain`，按部署配置修复本用户的 Run 项或启动快捷方式，并清理本应用多余的启动项 |
   | 移动／升级后修复管理员自启 | `Repair`，创建或修复本用户的最高可用权限登录任务 |
   | 切回普通自启 | `Plain`，在同一事务内移除任务并按配置写 Run 或 Startup 快捷方式 |
   | 在应用内关闭自启 | `Uninstall` |

   示例通过安装包随附的 `installed.mode` 识别安装版，已有部署标记的项目接入自己的判断。`UninstallInstalled` 只清理属于当前安装路径和账户的启动项。仅有其他副本时直接成功，归属混合时返回失败并保留原状。安装器清理开机自启项时，按[卸载时清理自启](github-actions.md#卸载时清理自启)选择执行时机、账号范围和执行组件。

4. 将结果映射到本地化 UI，并在保存前按本次期望配置回读系统状态。`Detail` 用于诊断日志；用户提示包含阶段、可理解原因和日志位置，不原样展示长堆栈。

   回读按[账户标识与 XML 默认值语义](startup.md#注册回读的语义比较)比较。界面与持久化的验证见[异步回读的隔离回归](startup.md#异步回读的隔离回归)。

   | `StartupOutcome` | UI 与保存行为 |
   | --- | --- |
   | `Applied`／`Unchanged` | 可保存成功状态 |
   | `Cancelled` | 回读并恢复显示，不当作错误 |
   | `Failed` | 显示失败阶段；按实际回读呈现旧状态或回滚失败 |
   | `Uncertain` | helper 可能仍运行或回读失败；保留未知状态，禁用重试直至 helper 结束且显式回读成功，不宣称已回滚 |

## 配置与调用方职责

| 配置／行为 | 接入要求 |
| --- | --- |
| `LogonDelaySeconds` | 默认 3，范围 0–300 秒，0 可省略 XML Delay；这是模板边界，不是 Windows 上限。生成和回读使用本次期望值，不能用尚未保存的旧设置验证新任务。helper 只额外接受范围校验过的整数；Plain 的 Run 不应用延迟。 |
| 任务优先级 | 显式 `Priority=4`（Normal），不使用默认 7。短延迟不能替代托盘创建重试及 Explorer 重启恢复。[微软优先级说明](https://learn.microsoft.com/windows/win32/taskschd/tasksettings-priority)、[PowerToys 实现](https://github.com/microsoft/PowerToys/blob/main/src/runner/auto_start_helper.cpp)。 |
| `LegacyRunValueName`／`PlainArguments` | 前者指定不同的旧 Run 名，注册、移除、切换及回滚均处理新旧名称，只有大小写差异的名称视作同一项。后者单独指定普通启动参数。 |
| 任务 DACL | 模板允许当前用户只读，是模板策略。允许本用户管理任务的产品需明确维护相应 DACL，不能授予任意用户写权限；它与便携目录 ACL 是两件事。 |
| `IsHelperPending` | 跟踪等待超时后仍存活的 helper，并拒绝新 `ChangeAsync`。进程内跟踪不覆盖应用重启恢复；60 秒等待从 helper 启动后计时，不包含 ShellExecute 等待 UAC 同意的时间。 |
| Run 命令行长度 | 超过 260 字符时在写入前拒绝并保留原状态。可选较短路径，或另行设计普通权限登录任务后端；写注册表成功不保证登录执行。[微软 Run 文档](https://learn.microsoft.com/windows/win32/setupapi/run-and-runonce-registry-keys)。 |
| `UseStartupShortcut` | 默认 `false`，普通自启使用 HKCU Run。设为 `true` 时在当前用户的启动文件夹写入 `.lnk`，适用于便携单文件。模式切换会清理本应用使用的其他启动项；快捷方式仍留在本机，移动应用后需要修复或移除。 |
| 自定义 `IStartupStore` | 实现 `ReadShortcut`／`WriteShortcut`，读写程序路径、参数和工作目录，并按适配器能力完整恢复原内容。回读只有确认不存在时才返回 `null`，其他错误向上传播。原生适配器使用 `FileContentsBase64` 保存原始 `.lnk`，单文件上限为 1 MiB。 |

## 隔离验证

[ElevatedStartup.Tests](../templates/ElevatedStartup.Tests/Program.cs) 是无测试框架包的可执行回归 runner，与应用模板一样还原 `TaskScheduler` 包，失败返回非零退出码。将 [test-startup.ps1.txt](../templates/test-startup.ps1.txt) 复制为 `tools/Test-ElevatedStartup.ps1` 后运行：

```powershell
pwsh -NoProfile -File tools/Test-ElevatedStartup.ps1 -TemplateDirectory <skill>/templates
```

脚本复制模板、测试源和 `.csproj.txt` 到独立临时目录，使用真实编译器及内存任务／注册表替身，完成后清理。默认不启动 helper、不访问真实任务、Run 值或 Startup 目录；创建随机名称的短期互斥锁验证串行化，并在独立临时目录中用真实 Shell Link COM 验证 `.lnk` 读写，结束后删除临时文件。

修改模板时同步维护行为断言，优先复用应用已有 runner。覆盖以下场景，不仅检查源码关键词：

- 注册与普通自启互斥、移位修复、禁用／过期任务恢复、重复关闭自启、归属冲突、新旧 Run 名与 Plain 切换回滚。
- 中文／空格／XML 字符和旧路径引号、用户隔离、交互权限、电池／时限设置、Normal 优先级、0／3／自定义／300 秒延迟、非法秒数及超长 Run 命令。
- UAC 取消、账户不匹配、查询失败、部分写入、回读／回滚失败、并发冲突及 helper 超时不重放。
- 快捷方式缺失、损坏、文件锁定及查询失败；旧工作目录修复与回读、部分写入后逐字节恢复、长 Unicode 参数和首尾空白、回滚校验失败。真实 `.lnk` 用例只使用临时目录。
- 注册后账户名与 SID 等价、默认启用／网络／空闲字段被省略；同时拒绝不同账户、显式禁用、错误运行条件与非法布尔值。优先复用脱敏的真实注册回读形态；不要只测生成器输出能被自己的解析器接受。
- 任务库适配器只识别两个明确的缺失 HRESULT，访问拒绝／服务不可用／未知错误保留原异常；不能使用吞异常的便捷查询接口代替严格回读。

可追加以下选项：

| 选项 | 额外验证 |
| --- | --- |
| `-ValidateXml` | 使用 TaskScheduler 包创建**未注册** TaskDefinition 解析 XML，并只读查询随机名称的缺失任务；不注册、删除任务或访问 Run。 |
| `-PublishSingleFile` | 在本机架构发布框架依赖及自包含单文件，执行同一隔离回归；路径用例使用真实 `Environment.ProcessPath`。与 `-ValidateXml` 合用时也运行已发布程序的任务库适配器检查。需要可还原对应运行时包。 |

这些测试不证明真实注册、任务 DACL 生效、UAC 交互、登录触发或管理员进程已通过。实际集成验收及证据分级见 [验证结果](startup.md#验证结果)；应用本身仍需 WPF 发布与窗口测试。
