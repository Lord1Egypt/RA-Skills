# 部署检查

从应用根选择适合项目的命令。仅让 MSBuild 加载可信项目。示例 SDK 和运行时版本替换为构建环境和实际发布值。

```powershell
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-build.ps1" src/App/App.csproj
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-manifest.ps1" src/App/app.manifest
node "{SKILL_DIR}/scripts/check-project.mjs" .github/workflows/ci.yml
# 采用完整发布模板时
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-build.ps1" src/Xxx.App/Xxx.App.csproj -Template -Mtp -ReleaseTemplate
node "{SKILL_DIR}/scripts/check-project.mjs" --release-template .github/workflows/ci.yml
node "{SKILL_DIR}/scripts/check-deployment.mjs" installer expanded.iss .desktop-policy.json
node "{SKILL_DIR}/scripts/check-deployment.mjs" packages vulnerable.json
node "{SKILL_DIR}/scripts/check-deployment.mjs" packages outdated.json
node "{SKILL_DIR}/scripts/check-deployment.mjs" runtime releases.json 10.0.405 10.0.16
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-startup.ps1" -Report readback.json
node "{SKILL_DIR}/scripts/check-deployment.mjs" trace deployment-trace.json
```

- check-build 默认 .NET 10，11 加 `-Channel 11`。按需选 -Template、-Mtp。-Profiles 枚举 Properties/PublishProfiles 下的 .pubxml，检查实际输出目录是否冲突。按 win-x64 等常规名称自动核对 RID，-needs-dotnetN 校验框架版本和框架依赖模式，成对配置中的基础包应自包含。加 `-Plan plan.json` 时按 packages 中的 profile 核对架构和可选的 selfContained，缺少已声明的配置会报错。
- check-project 静态检查[工作流](github-actions.md)中直接调用的 dotnet 和 MSBuild 命令。需要测试时加 `--require-tests`。传入项目目录时默认读取 .github/workflows/ci.yml，其他文件请直接传路径。
- -ReleaseTemplate 检查四个发布配置、架构、运行时模式和输出目录名。-Plan 用于自定义组合，两种模式互斥。--release-template 强制核对完整流程，适合检测标识或关键任务被误删。它不适用于基础 CI。
- runtime 用目标通道的 releases.json，如 [11.0](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json)。跨代 SDK 构建旧 TFM 时分通道核验。嵌入清单和 DPI 另验。
- installer 输入 ISPP 展开的 UTF-8 脚本。packages 输入完整查询 JSON，先确认还原和包源查询成功。
- 自启检查在临时目录还原 TaskScheduler。报告留在本地，确认不存在才填 null。管理员提供任务名及 XML。普通启动缺 Approval 只能核对登记，实际登录另验。

```json
[
  {"Options":{"AppId":"Example.App","ExecutableName":"App.exe"},"Executable":"C:\\示例\\App.exe","Sid":"S-1-5-21-111-222-333-1001","Mode":"plain","TaskName":null,"TaskXml":null,"Run":"\"C:\\示例\\App.exe\" --tray","LegacyRun":null,"Shortcut":null}
]
```

## 部署事件

更新记录包含附件时提供 app、arch 和可选的 tag、variant，省略 tag 时按 v 加版本号匹配。自定义命名时用可信[清单](release-plan.json)对象 plan 和精确的 tag 替代 app，remote 对应 plan.version。需要自定义排序时在记录中提供 versionOrder 数组。

按[部署测试](../tests/deployment.test.mjs)填写 trace 数组。全用户安装选 `machine`，跨账户选 `crossAccount`。窗口证据见[采集指南](collection.md)。

- 在旧版保存设置后、新版重开后、卸载完成后分别采集 before、upgraded、removed。用目标机 x64 Program Files 根目录和实际 EXE 路径，查 HKLM、HKCU 两种注册表视图的完整键名及公共快捷方式实际目标。独立提取发布载荷，按相同文件清单和算法对照安装摘要。
- 管理员和普通用户分别预置不同的合成数据，每轮各自复读并计算 SHA-256。普通账户的 other 来自实际会话，记录进程所有者 SID 和版本。切换提权状态不能代替两个账户，切换登录会话另报。
- 路径不能证明 ACL 或 PE 架构，另核安装日志。普通用户运行或占用文件时另测升级和卸载，记录占用者 SID、PID、首次结果与释放后重试。

```json
[
  {"kind":"startup","state":"confirmed","action":"repair","mode":"admin","delay":3,"dirty":false,"needsRepair":true,"repairEnabled":true,"operations":["Repair"],"helperCalls":1,"outcome":"Applied","confirmed":"admin","confirmedDelay":3,"preferenceAfter":"admin"},
  {"kind":"update","local":"1.0.0","remote":"1.0.0","arch":"x64","prompt":false},
  {"kind":"cache","events":["marker","verified","executable","hit"]}
]
```
