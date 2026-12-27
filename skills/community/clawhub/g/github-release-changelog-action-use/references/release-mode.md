# release 模式

输出完整 GitHub Release 正文：发布信息、下载表格、校验说明，以及用 [changelog-mode.md](changelog-mode.md) 同一套规则渲染的变更内容（嵌入「## 更新内容」）。模式选择与参数见 [SKILL.md](../SKILL.md)。

## 正文结构示例

```markdown
## ⚠️ 预发布版本                      ← 仅预发布版本有此节

> 这是预发布版本，可能包含未充分测试的功能，不建议用于生产环境。
> 如需稳定版本，请使用 [最新正式版](https://github.com/o/r/releases)。

## 发布信息

| 项目 | 内容 |
| --- | --- |
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 提交 | [a1b2c3d](https://github.com/o/r/commit/<SHA>) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |

## 下载                                  ← 末尾图标列仅开启 download_icons 时有

| 平台 | 架构 | 文件 | 大小 | 说明 | VirusTotal |
| --- | --- | --- | --- | --- | --- |
| Linux | x86_64 | [App-linux-amd64.tar.gz](下载地址) | 2K | Linux 通用包（tar.gz，解压即用） | [![VirusTotal](https://www.virustotal.com/favicon.ico)](https://www.virustotal.com/gui/file/<SHA-256>) |

## 校验                              ← 仅存在 SHA256SUMS 时有此节

附件含 `SHA256SUMS`（`sha256sum` 标准格式，每行「哈希 + 两个空格 + 文件名」）。

把 `SHA256SUMS` 和压缩包下载到同一目录，然后按平台执行：

- **Linux**：`sha256sum -c SHA256SUMS`
- **macOS**：`shasum -a 256 -c SHA256SUMS`
- **Windows（PowerShell）**：`Get-FileHash .\App-windows-amd64.exe.zip -Algorithm SHA256`

## 更新内容

### Features

- [[`a1b2c3d`](https://github.com/o/r/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://github.com/o/r/issues/123)

### BREAKING CHANGES

* **api:** 旧版本配置参数已废弃
```

## 说明

- `triplet` 布局的下载表格为「组件 / 平台 / 架构 / 文件 / 大小 / 说明」六列；无制品时「## 下载」下显示「> 本次未产出可下载的附件。」。
- `download_icons` 默认为空，不显示图标列；设为 `virustotal` 时在表格末尾追加 `VirusTotal` 列，按文件名从 `artifact_dir/SHA256SUMS` 读取 SHA-256 并链接到 `https://www.virustotal.com/gui/file/<SHA-256>`，无有效哈希时单元格留空。多个图标用英文逗号分隔，未知值报错；Action 不上传产物到 VirusTotal。
- `artifact_exclude` 按完整文件名精确排除，`artifact_exclude_prefix` 按文件名前缀排除，多个值用英文逗号分隔；规则只影响下载表格，不删除文件，全部排除时 `release` 模式报错。
- 默认排除 `SHA256SUMS`、`BUILD_TIME`、`GIT_COMMIT` 和以 `updater-` 开头的文件；未配置或配置为空时使用默认值，显式配置整体替换默认值。
- 构建时间格式为 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，默认 Runner 本地时区（无法获取时 UTC）；可用 `build_time` 显式指定。
- 校验命令只列出实际存在的平台：Linux（含 fnOS）用 `sha256sum`，macOS 用 `shasum`，Windows 按文件列出 `Get-FileHash`；没有对应制品时不会出现该系统。
- `.fpk` 固定按 fnOS 展示，文件名即使包含 `linux` 段也不会被判成 Linux。
- 没有专门文案的平台/扩展名组合使用 `DESC_FALLBACK` 兜底（默认 `{APP} 安装包（{EXT}）`），可用 `DESC_*` 环境变量按组合覆盖，说明列不会为空。
- `.exe` 文件名带 `-install` / `-installer` 后缀时按 Windows 安装程序展示（`DESC_WINDOWS_INSTALLER`），否则按普通可执行程序展示（`DESC_WINDOWS_EXE`）。
- `.dmg` 按 macOS 安装镜像展示（`DESC_MACOS_DMG`，默认「macOS 安装镜像（dmg，拖入 Applications）」）。
- `.msix` / `.msi` / `.nupkg` 按 Windows 展示（`DESC_WINDOWS_MSIX` / `DESC_WINDOWS_MSI` / `DESC_WINDOWS_NUPKG`），`.snap` / `.xbps` 按 Linux 展示（`DESC_LINUX_SNAP` / `DESC_LINUX_XBPS`），`.pkg` 按 macOS 展示（`DESC_MACOS_PKG`）。
- 归档类 `.tar.gz`、`.tgz`、`.tar.xz`、`.txz`、`.tar.zst`、`.tzst`、`.tar`、`.gz`、`.xz` 没有专门文案时使用 `DESC_FALLBACK`；架构识别覆盖 GoReleaser 的 `386`、`arm`、`armv6`、`armv7`、`ppc64`、`ppc64le`、`s390x`、`riscv64`、`loong64`、`mips*`，无法识别时显示 `-`。
- 变更内容的渲染规则与 `changelog` 模式完全一致，详见 [changelog-mode.md](changelog-mode.md)。
