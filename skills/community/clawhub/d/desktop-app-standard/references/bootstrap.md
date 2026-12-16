# Bootstrap：新桌面应用

按应用的目标平台、分发渠道和更新方式搭建骨架。

## 1. 选框架

按 [框架选择](house-style.md#框架选择新应用) 和 [发布流程](#发布入口) 确定框架、打包器和更新协议。

## 2. 脚手架（npm）

```bash
# Tauri
# 从 create-tauri-app 的发布说明选仍生成目标框架大版本的脚手架，将实际版本赋给 scaffoldVersion
npm create "tauri-app@${scaffoldVersion:?先设置脚手架版本}"
# Electron：选一个带 electron-builder 的模板，或在现有前端中加入：
# 从目标大版本表和包源取三个实际稳定版本，分别赋给以下变量
npm i -D "electron@${electronVersion:?}" "electron-builder@${builderVersion:?}"
npm i "electron-updater@${updaterVersion:?}"
node node_modules/electron/install.js # Electron ≥ 42 不再在 postinstall 下载运行时
# 保留生成的 package-lock.json，CI 用 npm ci
```

Electron 新项目需要可执行入口：在 package.json 指定主进程文件，为开发启动和打包配置 scripts，在主进程创建 BrowserWindow 并加载项目的页面。先启动生成的应用，再接发布模板。已有 Yarn/pnpm 项目沿用其锁文件和包管理器，复制模板时同步调整安装和缓存步骤。

脚手架生成后，按[依赖升级](upgrade-dependencies.md)逐项更新应用、前端和打包工具，核对并保留锁文件。Electron 原生模块按目标版本使用配套的 rebuild 工具。

选择 Forge 时使用官方 `create-electron-app`，配置实际 maker 和 publisher，再用打包后的应用验收更新。上面的 npm 示例用于明确选择 builder 的项目。[Electron 打包教程](https://www.electronjs.org/docs/latest/tutorial/tutorial-packaging)

## 3. 安全默认

- **Tauri**：capabilities 按窗口最小授权；只启用需要的插件；CSP 明确；Rust command 校验输入与路径。
- **Electron**：`contextIsolation: true`、`sandbox: true`、`nodeIntegration: false`；preload 用 `contextBridge` 暴露窄 API；限制导航/新窗口；启用适用的 fuses。

## 4. 自动更新

新应用默认接入在线更新；明确离线或手动更新的产品保留其选择，不安装无用 updater 或新增网络请求。已有应用沿用实际 provider、渠道与已安装客户端的信任链。

禁用在线更新时，按[离线／手动更新的发布适配](#无在线更新的产品)同步修改模板；仅删除前端检查或插件会留下不匹配的 feed 门禁。

- **Tauri**：`npm run tauri -- signer generate -w ~/.tauri/<app>.key`；公钥写入 `plugins.updater.pubkey`，endpoint 用 `https://github.com/<owner>/<repo>/releases/latest/download/latest.json`；`bundle.createUpdaterArtifacts: true`；私钥与密码存入 secrets `TAURI_SIGNING_PRIVATE_KEY(_PASSWORD)`，离线备份——丢了旧用户就无法再更新。
- **Electron**：electron-builder 配置 `publish: { provider: github }`；Windows target `nsis`，macOS `dmg`+`zip`，Linux `AppImage`+`deb`+`rpm`；主进程 `autoUpdater.checkForUpdatesAndNotify()`（electron-updater）。

## 5. 配置版本来源

Tauri 新项目将 `tauri.conf.json` 的 `version` 设为 `"../package.json"`。tag、版本注入和 CI 定版见 [版本与重跑](#版本与重跑)。

## 6. 复制 CI 文件

先按 [发布入口](#发布入口) 选择模板。Forge 和商店渠道使用各自的发布入口。采用本技能模板时，按下表一次复制工作流及其必需文件。

| 适用范围 | 技能文件 | 应用路径 |
| --- | --- | --- |
| PR 检查 | [ci.yml](../templates/workflows/ci.yml) | `.github/workflows/ci.yml` |
| Tauri 发布 | [release-tauri.yml](../templates/workflows/release-tauri.yml) | `.github/workflows/release.yml` |
| Tauri 发布 | [release-assets.mjs](../scripts/release-assets.mjs) | `.github/scripts/release-assets.mjs` |
| Electron builder 发布 | [release-electron.yml](../templates/workflows/release-electron.yml) | `.github/workflows/release.yml` |
| Electron builder 发布 | [delivery-checks.mjs](../scripts/delivery-checks.mjs) | `.github/scripts/delivery-checks.mjs` |
| 两套发布模板 | [release-version.mjs](../scripts/release-version.mjs)、[release-state.mjs](../scripts/release-state.mjs) | `.github/scripts/`，保留文件名 |
| 两套发布模板 | [version-targets.json](version-targets.json) | `.github/desktop-version-targets.json` |

复制后执行 [模板适配](#适配已有应用的-workflow)，并核实 Action release、Node Active LTS 与 runner 要求。

## 7. 验收首次发布

按 [发布验收](#发布验收) 核对托管构建、实际下载和安装升级。外部发布遵循 [任务入口的授权范围](../SKILL.md#任务入口)。

## 适配已有应用的 workflow

1. 从应用入口和锁文件确定 app root、Cargo root、包管理器、Node/Rust 与构建脚本。monorepo 逐应用列出这些值，版本读取和发布路径使用同一应用。
2. 对 run 步骤设置实际 working-directory；checkout、setup-node 的 cache-dependency-path、rust-cache workspaces、tauri-action projectPath、artifact path 和版本读取分别设置。Action 的路径输入独立于 defaults.run.working-directory。
3. npm 使用 npm ci；pnpm 先安装项目指定版本，再设置 setup-node 的 pnpm cache 和 lockfile 路径，执行 pnpm install --frozen-lockfile。Yarn 按现有版本安装并冻结锁文件，Corepack 在缓存步骤前准备好。根目录 npm 和子目录 pnpm 都要验证干净安装。
4. 把 lint/typecheck/test/build 换成已核实的项目命令。测试已含类型检查时复用它。承诺的检查缺失时明确补齐或报告缺口。需要启动 Electron 的测试先安装该应用实际解析到的 Electron 运行时。
5. 核对输出目录、各架构命名、provider 与 channel。Electron 默认示例仅支持稳定版；采用 beta 时同步修改 tag 校验、清单生成、上传 glob、验证文件名和公开端点，确认稳定用户和 beta 用户各自能更新。
6. 将 Electron 发布模板的检查指向实际生效的 builder 配置。从应用根目录运行会读取可选的 `.desktop-policy.json`，其他工作目录可用 `--policy <路径>` 指向同一文件。静态审计以该应用目录作为 `audit.mjs` 的项目参数。YAML 复用构建环境已安装的解析器。配置有继承或 hook 时，先导出实际生效的 builder JSON，再输入检查脚本。[安装包规范](house-style.md#平台与产物)
7. 跑 `node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --ci-only`，在应用中检查 YAML、干净安装、构建、测试和工作流调用的脚本。发布说明和实际送达按 [发布验收](#发布验收) 核对。

Tauri 模板共享 feed 的写入方式及并行改造条件见 [发布入口](#发布入口)。

## 发布入口

沿用已承诺的渠道、包型、签名身份、镜像和审批约定。PR 只读构建测试，签名与写权限限可信发布 job。默认可信 tag 先建草稿，全平台验证后公开。手动验证只产出构件。Tauri 多平台写同一 feed 时串行，改并行须分开产出并由单一任务合并和验证。

### 版本与重跑

同一 tag、SHA、版本贯穿安装、构建、清单与更新源。按 tag 串行，只复用归属明确的同版草稿，逐项对照本轮清单排除旧资产。已公开或 tag 移动即停。多应用固定各自源码 SHA，由一个协调任务汇总。

### 无在线更新的产品

确认无存量更新客户端后才移除 updater 依赖、权限、签名、feed 及专属门禁。保留包、版本与摘要检查，说明手动升级路径。

## 发布验收

平台与更新签名分别验，保留旧客户端的公钥、标识、渠道和 feed。各架构文件名不可冲突，核对 URL、签名和摘要，失败保留草稿。按[适配计划](../templates/release-plan.md)记录渠道差异与迁移方案。

按架构、安装范围和运行时说明选包。公开后回读 tag、latest、附件及实际下载摘要，实测旧版升级、设置保留和再次更新。仅在授权内跟踪[winget](house-style.md#winget) 等渠道，标出实际到达阶段。
