# release 模式

输出完整 CNB Release 正文：发布信息、下载表格、校验说明，以及用 [changelog-mode.md](changelog-mode.md) 同一套规则渲染的变更内容（嵌入「## 更新内容」）。模式选择与参数见 [SKILL.md](../SKILL.md)。

## 正文结构示例

```markdown
## ⚠️ 预发布版本                      ← 仅预发布版本有此节

> 这是预发布版本，可能包含未充分测试的功能，不建议用于生产环境。
> 如需稳定版本，请使用 [最新正式版](https://cnb.cool/o/r/-/releases)。

## 发布信息

| 项目 | 内容 |
| --- | --- |
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 提交 | [a1b2c3d](https://cnb.cool/o/r/-/commit/<SHA>) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |

## 下载                                  ← 末尾图标列仅开启 download_icons 时有

| 平台 | 架构 | 文件 | 大小 | 安全扫描 | 说明 |
| --- | --- | --- | --- | --- | --- |
| Linux | x86_64 | [App-linux-amd64.tar.gz](下载地址) | 2K | [![VirusTotal](https://img.shields.io/endpoint?url=https%3A%2F%2Fdl-stats.dtapp.net%2Fvt%2F<SHA-256>.json&style=flat-square&logo=virustotal&label=)](https://www.virustotal.com/gui/file/<SHA-256>) | Linux 通用包（tar.gz，解压即用） |

## 校验                              ← 仅存在 SHA256SUMS 时有此节

附件含 `SHA256SUMS`（`sha256sum` 标准格式，每行「哈希 + 两个空格 + 文件名」）。

把 `SHA256SUMS` 和压缩包下载到同一目录，然后按平台执行：

- **Linux**：`sha256sum -c SHA256SUMS`
- **macOS**：`shasum -a 256 -c SHA256SUMS`
- **Windows（PowerShell）**：`Get-FileHash .\App-windows-amd64.exe.zip -Algorithm SHA256`

## 更新内容

### Features

- [[`a1b2c3d`](https://cnb.cool/o/r/-/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://cnb.cool/o/r/-/issues/123)

### BREAKING CHANGES

* **api:** 旧版本配置参数已废弃
```

## 说明

- `triplet` 布局的下载表格为「组件 / 平台 / 架构」六列；无制品时「## 下载」下显示「本次未产出可下载的附件」。
- `download_icons` 默认为空，不显示图标列；设为 `virustotal` 时在「说明」列前追加 `安全扫描` 列，按文件名从 `artifact_dir/SHA256SUMS` 读取 SHA-256，渲染 `https://img.shields.io/endpoint?url=https%3A%2F%2Fdl-stats.dtapp.net%2Fvt%2F<SHA-256>.json&style=flat-square&logo=virustotal&label=` 徽章并链接到 `https://www.virustotal.com/gui/file/<SHA-256>`，无有效哈希时单元格留空。多个图标用英文逗号分隔，未知值报错；插件不上传产物到 VirusTotal。
- `artifact_exclude` 按完整文件名精确排除，`artifact_exclude_prefix` 按文件名前缀排除，多个值用英文逗号分隔；规则只影响下载表格，不删除文件，全部排除时 `release` 模式报错。
- 默认排除 `SHA256SUMS`、`BUILD_TIME`、`GIT_COMMIT` 和以 `updater-` 开头的文件；未配置或配置为空时使用默认值，显式配置整体替换默认值。
- 校验命令只列出实际存在的平台：Linux（含 fnOS）用 `sha256sum`，macOS 用 `shasum`，Windows 按文件列出 `Get-FileHash`；没有对应制品时不会出现该系统。
- 构建时间格式为 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，默认北京时间。
- 变更内容的渲染规则与 `changelog` 模式完全一致，详见 [changelog-mode.md](changelog-mode.md)。
