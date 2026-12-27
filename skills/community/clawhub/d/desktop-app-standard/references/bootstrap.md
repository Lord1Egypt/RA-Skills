# 搭建与发布

按[项目约束](house-style.md)选框架。用目标大版本对应的脚手架，先启动最小应用，再接工作流。沿用现有包管理器、脚本与锁文件。Forge 和商店渠道使用自己的分发入口。

## 发布入口

| 适用范围 | 技能文件 | 应用路径 |
| --- | --- | --- |
| PR 检查 | [ci.yml](../templates/workflows/ci.yml) | `.github/workflows/ci.yml` |
| Tauri 发布 | [release-tauri.yml](../templates/workflows/release-tauri.yml) | `.github/workflows/release.yml` |
| Tauri 发布 | [release-assets.mjs](../scripts/release-assets.mjs) | `.github/scripts/release-assets.mjs` |
| Electron builder 发布 | [release-electron.yml](../templates/workflows/release-electron.yml) | `.github/workflows/release.yml` |
| Electron builder 发布 | [delivery-checks.mjs](../scripts/delivery-checks.mjs) | `.github/scripts/delivery-checks.mjs` |
| 两套发布模板 | [release-version.mjs](../scripts/release-version.mjs)、[release-state.mjs](../scripts/release-state.mjs) | `.github/scripts/`，保留文件名 |
| 两套发布模板 | [version-targets.json](version-targets.json) | `.github/desktop-version-targets.json` |

多应用仓库分别核对工作目录、缓存、锁文件、版本来源、平台和产物路径。把示例命令换成实际的 lint、测试和构建命令，按[工作流检查](ci-traps.md)验证。既有项目保留发布渠道、审批和安装身份。Tauri 模板在临时 Linux runner 上以管理员权限安装系统依赖。

## 发布验收

先确认公开授权。下表按随包默认模板列出成功后的结果，手动选择同一版本标签也有发布风险。

| 模板 | 推送 v* 标签 | 在标签上手动运行 |
| --- | --- | --- |
| 本技能 Electron 与 Tauri | 自动公开 | 自动公开 |
| nextjs-to-electron | 自动公开 | 仅产出构件 |
| nextjs-to-tauri | 留草稿 | 仅产出构件 |

只验证时用只读 CI 或隔离构建。多平台共写更新源须串行，或分开产出后由单一任务汇总核验。

只在可信发布任务中提供签名和写权限。核对 tag、源码 SHA 和草稿归属后再重跑，已公开版本发新版修复。稳定版、预发布和旧维护线分别核实 Latest 与更新源。公开后回读实际下载并[按包型验收](verification-performance.md)。

离线或手动升级产品须先确认没有历史客户端依赖更新服务，再一起移除 updater、权限、feed 和专属检查，保留包与摘要验证。
