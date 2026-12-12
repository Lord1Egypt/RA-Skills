# CI 与直接发布

先确认实际分发渠道和支持契约。商店、内部或人工分发沿用现有交付入口。GitHub 分发用[适配清单](../templates/release-plan.md)核对产物及外置资源。复用达到同等结果的工作流，遇到 reusable workflow 时追到实际调用文件及固定版本。参考[大型项目工作流](workflow-examples.md)。

维护时用实际兼容性验证确认平台和包型矩阵。便携 ZIP 已包含相同可执行文件时通常只单独发布 ZIP，仍保留更新协议需要的载体、签名和清单。

## 日常 CI

按[PR 模板](../templates/workflows/ci.yml)配置 Tauri/Electron 的工作目录、锁文件安装、项目检查和桌面运行验证，覆盖支持平台。Tauri Linux 先安装系统库，Rust 使用 locked 安装和测试。需要启动 Electron 的测试显式安装该项目的 Electron 运行时。

## 发布入口

| 栈 | 模板与发布方式 |
| --- | --- |
| Tauri | [release-tauri.yml](../templates/workflows/release-tauri.yml) 校验 tag、注入版本并核对依赖后，矩阵使用 tauri-apps/tauri-action，releaseDraft: true，暂存安装包、签名和 latest.json。verify 核对平台覆盖并附加 SHA256SUMS，把已验证的下载目录交给共享发布脚本复核草稿摘要。 |
| Electron builder | [release-electron.yml](../templates/workflows/release-electron.yml) 校验后按 OS 构建 artifacts，electron-builder --publish never；单一 publish 下载全部本轮 artifacts，在本地验证清单和 SHA-512、生成 SHA256SUMS，再上传至草稿，核对草稿附件集合和摘要后自动公开。 |
| Electron Forge | 选择与安装用户匹配的 maker、publisher 和[更新协议](electron.md#选择打包和更新协议)。先核对每个架构的输出和签名，再对同一 release 的下载入口和已装客户端验收。 |
| WPF | 在 `wpf-desktop` 查 Windows 构建、窗口 smoke、版本注入及发布模板。[WPF CI 与直接发布](https://github.com/rockbenben/aishort-skills/blob/main/skills/wpf-desktop/references/github-actions.md) |

项目明确采用人工发布时，在 workflow 的 `env` 声明 `DESKTOP_RELEASE_MODE: manual`，保留草稿的资产验证，由授权人员确认后公开。审计用该声明识别人工发布意图。草稿作为中间状态时，报告当前门禁和后续公开方式。构建或校验失败时保留草稿，按 [版本与重跑](#版本与重跑) 处理。

Tauri 矩阵串行写入共享的 `latest.json`。优化时先量各目标和总耗时。并行方案用独立 artifacts、单一汇总 job 生成 feed，并覆盖缺架构、错误签名和部分重跑。默认 `verify-draft` 校验发布资产与 feed。额外的逐平台构建证据按仓库需要接入。

草稿验证与公开分属两个 job 时，可以把已经验收的 `SHA256SUMS` 作为工作流产物传递，公开 job 按上游输出的 artifact ID 下载，再调用 `node .github/scripts/release-state.mjs publish --checksums <文件>`。脚本逐项核对草稿资产的名称和摘要，也核对草稿里校验和文件本身的摘要。校验和须覆盖所有其他草稿资产，并使用 LF 与 GNU 双空格格式。

## 版本与重跑

默认由维护者给已验证的提交打 `vX.Y.Z` 并推送。手动重跑可用 `gh workflow run release.yml --ref v1.2.3` 选择已有 tag。测试 job 检出事件 SHA，输出版本和提交；每个构建 job 检出同一提交。两者在安装依赖前调用同一个 [release-version.mjs](../scripts/release-version.mjs)，用 npm 同步 package.json 与锁文件，改动仅存在于 runner。

- **工作流与门禁** 将 `workflow_dispatch` 入口放在默认分支，并确认待发布的 tag 提交包含所需 workflow。发布依赖该提交的测试结果，采用模板时检查 `needs: validate`，沿用外部门禁或 reusable workflow 时追到实际被执行的流程。
- **Tauri** 使用基础 JSON 配置和 Windows、macOS、Linux 的平台 JSON 配置。新项目引用 `../package.json`；已有固定版本随 tag 注入，未声明版本的平台继续继承。JSON5、TOML、自定义路径或附加 CLI 配置需按实际入口适配脚本。各矩阵目标核对 Action 返回的应用版本。
- **预发布** 接受 Tauri 的严格 SemVer 后缀，如 `v1.2.3-beta.1`。模板排除 `+build`。Windows x64 生成 MSI 时，检查合并后 WiX 版本的数值范围。带字母的 beta 可选择 NSIS，或配置符合升级顺序的数字 WiX 版本。Electron 模板仅接受稳定版；启用预发布须同步适配更新通道与清单。
- **重跑与 Latest** 使用 [release-state.mjs](../scripts/release-state.mjs)。写入前检查远端 tag 的提交与公开状态；中断的草稿可重试，公开后的修复另发新版本。发布尚未公开且日志显示 runner 或测试出现偶发失败时，待原运行结束后用 `gh run rerun <run-id> --failed` 重跑失败作业及其依赖方，继续跟踪同一个 tag。重复失败则按日志排查原因。公开步骤按仓库共用的并发组排队，在组内重新读取当前 Latest 并按版本的三个数字比较。首个稳定版及更高稳定版提升为 Latest，维护线补发与预发布保留原指向。公开后回读验证。其他能改 Latest 的工作流应加入同组。[GitHub Actions 发布队列](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency)
- **可选的主分支定版** 将 tag 入口替换为可信主分支测试成功后的版本计划。可用 Release Please 维护版本 PR 和变更记录；确定唯一创建并公开 Release 的步骤。自行计算版本时，检出完整历史，从最近公开稳定版到已测试 SHA 分析 Conventional Commits，取最高升级级别，纯维护提交跳过，并避开裸 tag 与草稿占用的版本。将候选版本和 SHA 传给各 job，创建 tag 后复核远端提交并按相同草稿策略发布。

- 仓库已开启 immutable releases 时按 GitHub 的资产不可变限制及所用 Action 的支持情况适配。审批、provenance、SBOM、严格构建证据等按用户或仓库要求添加。

## 自动更新与签名

Tauri 启用在线更新时按 [更新器配置](tauri.md#自动更新) 核对产物、清单和签名。Windows 模板使用 `updaterJsonPreferNsis: true`。

Electron 按 [所用更新协议](electron.md#选择打包和更新协议) 核对包型和清单。使用 builder 模板时，同一 OS 按模板汇总架构，确保最终上传名称与 manifest 的 URL 一致，上传全部引用文件与 blockmap，并比对 SHA-512。模板处理空格转短横线，特殊 `artifactName` 按实际 builder 规则适配。

macOS 更新需要应用签名及适用的公证；Windows 可用 Azure Artifact Signing。未签名版本在说明里标出状态。私钥只注入可信发布构建。代码签名、updater 签名和校验和各自按项目配置核验。

## 无在线更新的产品

仅在明确离线或手动更新的产品中应用。本技能的发布模板默认要求 updater feed；停用在线更新时，联动调整应用检查／下载入口、专用依赖与权限、updater 产物生成、更新密钥输入、feed／更新签名校验及上传和 readiness 清单。保留其他功能仍需的共享依赖，不把 OS 代码签名或公证当作 updater 签名一起删除。

继续验证 tag／版本、所选平台的实际包、SHA256、公开下载和安装升级；离线产品验收实际无更新网络请求，手动更新产品验收其交付路径。已有安装用户仍依赖旧 endpoint 时，先处理客户端迁移与信任兼容，不能直接移除。

## 下载说明与发布验收

按已验证的产物填写下载说明，覆盖实际提供的平台、架构和包型，注明运行时要求、便携版更新方式、签名状态和 SHA256SUMS 入口。

需要起草或审阅正文时，使用可用的 `release-notes` 技能并交付可粘贴的 Markdown。用户明确要求更新 GitHub Release 时，按目标 tag 写入并回读确认。CI 模板继续生成更新记录和下载说明。

按目标 tag 和源码提交跟踪 workflow。通用发布脚本公开后按 tag 回读 Release ID、资产集合和摘要，并核对 Latest。交付验收从实际分发入口下载本批文件，公开仓使用匿名访问，核对资产及渠道要求的签名。提供更新 feed 时检查客户端能取得它。应用内更新按[当前包型的更新方式](verification-performance.md#按更新方式验收)走到对应终点。按 [报告指南](report-and-baseline.md#按任务交付) 记录托管运行与设备验收。多个应用共用发布仓时，由一个协调 workflow 汇总各应用文件，使用带应用前缀的 tag（如 `appA-v1.2.3`）及独立资产名称，从 tag 推导应用和版本。

## 适配既有分发

按 [平台与产物](house-style.md#平台与产物) 和分发渠道确认应覆盖的目标。按配额与现有工具选择 artifact 中转或直接上传，逐平台上传时记录资产逐步补齐的过程。

## winget 与直接发布的衔接

按 [winget 提交路径](house-style.md#winget) 选择唯一提交方。由发布仓负责时，在发布验证后的 job 仅对稳定版运行 winget-releaser（Komac）。用 `WINGET_TOKEN` 保存具备 `public_repo`、`workflow` 的 classic PAT，先做权限预检，首个版本手工提交。用 `needs` 或 `workflow_dispatch` 衔接，`GITHUB_TOKEN` 创建的 Release 不会触发另一个 `on: release` 工作流。

中央 registry 复查包括 PackageIdentifier、源仓库公开可访问、包型、CPU 架构、安装范围、ARP 的 DisplayName/Publisher/ProductCode，以及实际下载 URL 和 SHA256。NSIS 多架构共享一个安装器时为每个支持架构生成条目；已登记 portable ZIP 的应用保留既有升级类型，迁移到安装器前验证旧版升级。

逐平台直接上传时，完成文件和更新清单齐备后才允许消费 release。中央巡检应等待校验和及应用必需资产，不仅凭 draft:false 选取新版本。校验清单覆盖所有下载，重跑排除校验和文件自身，缺摘要或缺平台清单应失败。登记和生成清单在本地完成，公开 Release 和提交 PR 按用户授权执行。

从 [winget-readiness.example.json](../templates/winget-readiness.example.json) 适配所选 tag 的完整必需文件集合，包含安装包、各架构 ZIP、更新清单和完成标记。中央巡检读取公开 Release API 后可运行 `node release-assets.mjs ready release.json readiness.json`，失败时保留原登记等待下轮，成功后再读取真实 URL/摘要并生成清单。它只做本地校验，不提交或联网；PackageIdentifier、InstallerType、Scope 和 ARP 仍由中央 registry 管理。
