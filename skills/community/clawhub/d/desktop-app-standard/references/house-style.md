# House style（默认做法）

以下是 Tauri/Electron 的默认选型。版本维护按 [依赖升级流程](upgrade-dependencies.md) 执行。

## 优先级

1. 先遵循用户本次明确要求。
2. 在已验证的兼容性和支持契约范围内，采用 [组件目标表](version-targets.json) 指定 major 内的最新兼容稳定版。目标不可达时，记录当前版本、目标、阻碍与复查条件，并继续其他升级。
3. 其余选型沿用适用的项目决策、本页默认值和上游默认值。项目 pin 形式与依赖管理工具可沿用，版本仍按升级流程检查。

已接受的审计偏离只影响报告。发布时需按实际支持范围适配并验证相应门禁。

项目需要声明安装器语言、平台范围或审计偏离时，可使用应用根目录的 [`.desktop-policy.json` 模板](../templates/desktop-policy.example.json)。限制平台可在 `deviations` 中填写 `{"rule":"platforms","value":["windows-x64"],"reason":"首发仅支持 Windows x64","revisitWhen":"完成 ARM64 安装验收"}`。接受某个发现时用它的 id 作为 `rule`。

## 通用方案

| 场景 | 可直接复用的规则或模板 | 应用接入参数 |
| --- | --- | --- |
| 窗口与原生命令 | 优先保留系统窗口装饰。渲染层调用按用途定义的命令，在宿主侧校验调用方、权限和输入。[Electron 安全基线](electron.md#安全基线) · [Tauri 安全与体验](tauri.md#安全与体验) | 允许调用的窗口、命令及路径范围 |
| 记住窗口位置 | 保存普通状态的边界和最大化标记。最小化时保留上一次可用状态，多种窗口形态各自保存。重启时按当前工作区约束普通边界，再应用最大化。 | 宿主坐标单位、可用显示器、首次位置和最小尺寸 |
| 用户主动再次打开窗口 | 托盘、快捷键和重复启动共用显示入口。在对应文档或窗口范围内复用已有实例，隐藏时显示，最小化时按宿主原有状态还原，然后请求激活。 | 实例的作用范围、普通启动与后台启动的区别 |
| 界面响应与资源释放 | 文件和网络 I/O 优先用异步接口。将会阻塞界面的同步调用或 CPU 密集工作交给宿主的后台执行机制。窗口或任务结束时，释放由它拥有的监听器、定时器、句柄和临时 URL。 | 宿主的后台执行方式、资源所有者、需要跨窗口继续的任务 |
| 用户配置读写保护 | 读取失败或格式不受支持时保留原文件，不自动覆盖为默认配置。[读写保护规则](#用户配置的读取与写入) | 首次缺失与读取失败的区分、修复流程 |
| 导出与剪贴板暂存 | 向外交付本地路径时写入自有暂存目录并按协议清理。[暂存文件规则](#导出与剪贴板临时文件) | 暂存目录、完成通知或保留期 |
| 隔离测试启动 | 让会写库、迁移或备份的测试入口在打开存储前解析并检查专用档案。传参无效或解析到正式数据目录时终止测试启动。复用这一个入口做烟测和界面走查。 | 数据与备份的最终路径、单实例唤起及系统注册等副作用 |
| 日常 CI | 按锁文件还原依赖，在同一源码提交运行项目检查、测试和构建。[CI 模板](../templates/workflows/ci.yml) | 目录、包管理器、项目命令 |
| GitHub 发布 | 统一 tag 定版、发布队列、草稿校验、已公开版本保护、Latest 与资产摘要回读。按已承诺架构验证实际产物。[发布流程](bootstrap.md#发布入口) | 支持矩阵、资产名、签名状态、下载说明 |
| 安装、升级与卸载 | 覆盖升级沿用已发布的安装身份和范围。卸载按归属移除安装项、快捷方式和自启项，按产品约定保留用户文件。[平台与产物](#平台与产物) | 安装范围、包标识、历史路径、向导语言 |
| Windows 应用图标 | 分别配置产品使用的窗口、托盘、EXE、快捷方式和安装器资源，沿用稳定的应用标识。[安装版图标](verification-performance.md#windows-安装版图标) | 受影响的入口、资源路径与既有安装身份 |
| 登录自启与托盘 | 自启默认关闭。切换后从系统回读生效状态，让设置页和托盘共用结果。关闭窗口时执行产品约定的隐藏或退出操作。 | 启动参数、历史登录项、托盘策略 |
| 更新及交付 | 按包型选择[应用内更新方式](verification-performance.md#按更新方式验收)，winget 只走一个提交来源。[发布与更新](bootstrap.md#发布入口) | Electron 更新清单与 blockmap、Tauri feed 与签名、既有渠道 |

现有项目保留用户和渠道依赖的标识、路径、信任密钥与包型。CI 和发布脚本按宿主同步。首次接入或修改上述行为时，从[验证矩阵](verification-performance.md#最小验证矩阵)选对应入口。正式发布仍对本批产物执行渠道门禁，包括适用的安装、旧版更新及发布后下载检查。

### 用户配置的读取与写入

让公共保存入口区分三种读取结果。确认文件不存在时，可从默认值创建首份配置。成功读取已有文件时，可迁移和保存。访问失败、解析失败或遇到不支持的格式版本时，界面可显示默认值，初始化、迁移和退出保存都应保留原文件。备份成功后仍保留这项保护，直到重新读取成功或用户完成产品已有的修复流程。

持久化与迁移时区分「缺字段（走默认）」「用户显式清空或删除」与「旧版整组状态迁移」，避免把整组开关误写进子项，或让默认值覆盖显式删除。修改、清空或删除配置后重启重读，核对未改动字段原样保留且已删项不会复活。

#### 配置迁移与可选状态

分别记录运行行为修复和可选统计迁移的完成状态。有效配置需要修复，而可选统计因共享冲突暂时不可写时，在本次启动持久化运行行为修复，之后独立重试统计。解锁后合并旧统计与期间累积的新数据，重复启动或中断后重试也只合并一次。修正旧迁移的遗漏时，检查旧版的完成标记是否覆盖这次修复。

用受支持的旧版通过正常保存流程生成测试文件，再从新版的正常启动入口升级。覆盖统计文件被锁时同一次启动的实际行为、解锁后的计数，以及旧版已写完成标记但仍需补修的状态。

### 导出与剪贴板临时文件

向其他进程交付本地路径时，将应用生成的文件放入自有暂存目录。接收方可能稍后才打开路径。按传输协议的完成通知或产品约定的保留期安排清理，保留活动传输以及仍需支持粘贴的文件。常驻应用在运行期间清理到期项，退出和手动清理沿用同一规则。清理后按实际剩余项更新占用；清理范围只包括本应用生成的副本。

## 平台与产物

| 平台 | 架构 | 默认安装与更新产物（Tauri / Electron builder） | 便捷产物 |
|---|---|---|---|
| Windows | x64、arm64 | NSIS 安装包（可自动更新） | portable zip / portable exe（免安装试用，标注不自动更新） |
| macOS | arm64、x64（Tauri 分架构；Electron 同一 job 双架构） | dmg；更新载体 Tauri `.app.tar.gz` / Electron zip | — |
| Linux | x64、arm64 | AppImage（自动更新载体）+ deb + rpm | Flathub/Snap 按需另议 |

- 默认覆盖全部 6 个目标。runner 不可用（如私有仓库没有 arm runner）时用交叉编译或在 policy 中声明偏离，不静默缩减。
- Linux 构建用 ubuntu-22.04（较旧 glibc，兼容面更广）；只有依赖要求时才升级。
- 安装包是正式产物；portable 只是便利。updater 指向的必须是可被替换的安装产物。
- **安装包界面语言。** 安装和卸载向导默认使用英文。用户或项目明确指定其他语言时，两个向导和自定义文案均遵循该约定。保留单一语言并关闭语言选择器。Tauri 在 `bundle.windows.nsis.languages` 指定打包器语言名（默认 `["English"]`、`displayLanguageSelector` 默认 `false`，英文可省略），electron-builder 显式设置 `nsis.installerLanguages`（默认 `["en_US"]`）和 `displayLanguageSelector: false`，Inno Setup 配置见 `wpf-desktop`。明确指定其他语言时，在应用根目录的 `.desktop-policy.json` 声明 `installerLanguage`（`tauri`、`electron`、`innoMessagesFile` 对应各自目标语言，如 `{"electron": "zh_CN"}`），配置检查、工作流与审计均按该值核验。先确认安装器遇到已有安装时会显示向导还是直接升级。只需预览且启动可能触发升级或卸载时，在可还原的系统环境中打开实际产物，分别核对首次安装和已有安装的路径、自定义页面、按钮和提示。应用的临时数据目录无法隔离安装目录和注册表。系统和应用的界面语言可以独立切换。[Tauri 配置](https://v2.tauri.app/reference/config/#nsisconfig)、[electron-builder NSIS 配置](https://www.electron.build/docs/api/app-builder-lib.interface.nsisoptions/)
- Electron Forge 与商店渠道按 [实际包型与更新协议](electron.md#选择打包和更新协议) 验收。

## 工具链

- **Node**：当前 Active LTS（按 nodejs/Release 官方 schedule 判定，不写死 major）。
  - CI 钉具体 major 以便复现；`audit.mjs` 会在该线进入 maintenance/EOL、落后于最新 LTS 时报出来。**不要写 `node`/`latest`**：那会跟到非 LTS 的 Current 线。
  - `engines.node` 与 CI 钉版是**两件事，不要混**：`engines` 表达「这段代码最低能在什么 Node 上跑」，CI 钉版表达「这次发版用什么版本构建」。`engines` 的下限应当**从工具链自己的 `engines` 约束里取**（如 ESLint 10 要求 `^20.19.0 || ^22.13.0 || >=24`、Vite 8 要求 `^20.19.0 || >=22.12.0`，取其交集并排除已 EOL 的线），而不是抄 CI 的 major——照抄会声明一个根本装不起来的下限（Vite 8 装不上 Node 18），也会让 Node 20 这类已 EOL 的线继续被声称支持。
  - `.nvmrc` / `.node-version` 是**可选**的便利件，给本地开发指个版本用；它不是契约，也不必与 `engines` 一致。**少一处要同步的东西。**
  - Node 只是构建工具，不是应用运行时（Electron 内置 Node，版本由 Electron major 决定）。
- **npm**：默认包管理器。CI 用 `npm ci`（锁文件入库，按 `integrity` 校验），本地用 `npm i`。锁文件是唯一事实来源。
  - Yarn / pnpm / bun 项目不强迁：脚本照样能读它们的锁文件。存量 Yarn 1 项目 CI 必须 `--frozen-lockfile`；需要迁移包管理器时，独立验证安装、缓存和锁文件行为。
- **Rust（Tauri）**：stable toolchain；Cargo.lock 入库；遵守目标 crate 的 MSRV。

## 框架选择（新应用）

- **Tauri**：默认首选 Tauri 2，JS／Rust 兼容组合统一按[Tauri 配套规则](tauri.md#版本配套)选择。
- **Electron**：需要 Chromium 一致渲染或 Node 生态时选用。按 [打包和更新协议](electron.md#选择打包和更新协议) 选 Forge 或 builder。

## 版本与发布

GitHub 发布默认由维护者打 tag，工作流在同一提交上先验证再打包，资产通过门禁后自动公开。按 [发布流程](bootstrap.md#发布入口) 适配渠道、手动发布、重跑与多应用发布。

## 签名

| 层 | 默认 |
|---|---|
| Tauri updater 签名 | 必须；私钥只在 secrets；不随意轮换（旧客户端只信旧公钥） |
| Windows | 公开分发采用签名，首选 Azure Artifact Signing；未签名期间在 release 说明提示 SmartScreen |
| macOS | Developer ID + 公证；没有 Apple 账号时 Tauri 用 ad-hoc（`signingIdentity: "-"`）并写明打开方式；Electron 未签名则 macOS 只能手动更新 |
| Linux | 无系统签名；SHA256SUMS；attestation 按需 |

## winget

- winget 是 Windows 的次要渠道，GitHub Release 才是事实来源。
- 每个包使用一条提交路径。默认由 `winget-manifests` 的 `apps.json` 登记，中央任务巡检 Release、生成清单并向 winget-pkgs 提交 PR。仓库自行提交时核对以下条件。

提交前验证公开安装器最终 URL、静默参数和 SHA256。分别记录 PR 提交、合并、源可查与用户可升级状态。

## 依赖与 Action

- 新项目默认使用 Action 大版本标签。升级项目时阅读最新稳定 major 的迁移说明，调整工作流和 runner 后验证，并保留项目原有的 pin 策略。
  - 项目要求完整 SHA 或精确版本时，更新到已核实的稳定 release 对应的提交或版本。
  - 产物写入类 Action 使用可移动标签时，审计会记为 `action-moving-ref` 提示。核对 release 创建、attestation 与上传步骤的权限。
- 沿用既有仓库的 Dependabot 配置；已有自动更新配置不替代本次依赖升级和验证。

## 应用默认体验

- 遥测默认关闭，开启需声明并获同意。

## 何时重新评估

上游改变推荐（如 Tauri pipeline 文档、electron-builder 签名方式、GitHub runner/attestation 变化）、平台签名政策变化、用户群出现新平台/架构需求、或某条偏离到了 revisitWhen。
