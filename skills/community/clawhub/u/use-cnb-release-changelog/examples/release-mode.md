# release 模式示例

按使用场景给出 `release` 模式的完整流水线配置和对应正文。模式说明与全部参数见 [SKILL.md](../SKILL.md)，正文结构与说明见 [release-mode.md](../references/release-mode.md)。

## 场景一：标准发布（single 布局）

最常见的用法：构建产物之后、`git:release` 之前生成正文。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
    artifact_layout: single
    out_file: release_body.md
  exports:
    body_file: RELEASE_BODY_FILE
    previous_tag: PREVIOUS_TAG
    commit_count: RELEASE_COMMIT_COUNT
    artifact_count: RELEASE_ARTIFACT_COUNT
```

`dist` 目录内容：

```text
App-1.1.0-linux-amd64.tar.gz
App-1.1.0-linux-arm64.tar.gz
App-1.1.0-windows-amd64.exe.zip
App-1.1.0-darwin-arm64.zip
SHA256SUMS
```

输出正文：

```markdown
## 发布信息

| 项目 | 内容 |
| --- | --- |
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 提交 | [a1b2c3d](https://cnb.cool/o/r/-/commit/<SHA>) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |

## 下载

| 平台 | 架构 | 文件 | 大小 | 说明 |
| --- | --- | --- | --- | --- |
| Linux | x86_64 | [App-1.1.0-linux-amd64.tar.gz](https://cnb.cool/o/r/-/releases/download/v1.1.0/App-1.1.0-linux-amd64.tar.gz) | 16M | Linux 通用包（tar.gz，解压即用） |
| Linux | ARM64 | [App-1.1.0-linux-arm64.tar.gz](https://cnb.cool/o/r/-/releases/download/v1.1.0/App-1.1.0-linux-arm64.tar.gz) | 15M | Linux 通用包（tar.gz，解压即用） |
| Windows | x86_64 | [App-1.1.0-windows-amd64.exe.zip](https://cnb.cool/o/r/-/releases/download/v1.1.0/App-1.1.0-windows-amd64.exe.zip) | 18M | Windows 可执行程序包（zip，解压运行 .exe） |
| macOS | ARM64 | [App-1.1.0-darwin-arm64.zip](https://cnb.cool/o/r/-/releases/download/v1.1.0/App-1.1.0-darwin-arm64.zip) | 17M | macOS 应用包（zip，解压得到 App.app） |

## 校验

附件含 `SHA256SUMS`（`sha256sum` 标准格式，每行「哈希 + 两个空格 + 文件名」）。

把 `SHA256SUMS` 和压缩包下载到同一目录，然后按平台执行：

- **Linux**：`sha256sum -c SHA256SUMS`
- **macOS**：`shasum -a 256 -c SHA256SUMS`
- **Windows（PowerShell）**：`Get-FileHash .\App-1.1.0-windows-amd64.exe.zip -Algorithm SHA256`

## 更新内容

### Features

- [[`a1b2c3d`](https://cnb.cool/o/r/-/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://cnb.cool/o/r/-/issues/123)
```

后续 `git:release` 的 `descriptionFromFile` 必须写 `release_body.md`（相对路径），不要填 `${RELEASE_BODY_FILE}`。

## 场景二：预发布版本

`version` 为 `1.1.0-rc.1` 时自动增加预发布提醒，稳定版链接默认指向 `${repo_url}/-/releases`。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
```

正文开头多出：

```markdown
## ⚠️ 预发布版本

> 这是预发布版本，可能包含未充分测试的功能，不建议用于生产环境。
> 如需稳定版本，请使用 [最新正式版](https://cnb.cool/o/r/-/releases)。
```

「发布类型」显示 🚧 预发布版本 (Pre-release)，下载地址仍带版本号（`.../download/v1.1.0-rc.1/...`）。

## 场景三：多组件产物（triplet 布局）

多组件仓库把组件名写在文件名首段，启用 `artifact_layout: triplet`。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
    artifact_layout: triplet
```

`dist` 目录含 `backend-linux-amd64.tar.gz`、`reporter-linux-amd64.tar.gz` 时，下载表格为：

```markdown
| 组件 | 平台 | 架构 | 文件 | 大小 | 说明 |
| --- | --- | --- | --- | --- | --- |
| backend | Linux | x86_64 | [backend-linux-amd64.tar.gz](下载地址) | 16M | Linux 通用包（tar.gz，解压即用） |
| reporter | Linux | x86_64 | [reporter-linux-amd64.tar.gz](下载地址) | 8M | Linux 通用包（tar.gz，解压即用） |
```

## 场景四：排除部分制品

默认已排除 `SHA256SUMS`、`BUILD_TIME`、`GIT_COMMIT` 和 `updater-` 前缀文件；还需要隐藏其它制品时追加规则。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
    artifact_exclude: App-debug-linux-amd64.tar.gz
    artifact_exclude_prefix: App-internal-,App-nightly-
```

`dist` 目录里的 `App-debug-linux-amd64.tar.gz`（精确匹配）、`App-internal-tools-linux-amd64.tar.gz`、`App-nightly-linux-amd64.tar.gz`（前缀匹配）都不会出现在下载表格；文件本身不受影响。

## 场景五：覆盖下载地址

制品不上传到当前 CNB Release（如发布到自有下载站）时，显式指定 `download_base`。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
    repo_url: ${CNB_REPO_URL_HTTPS}
    download_base: https://downloads.example.com/${INTERIOR_VERSION}
```

下载链接变为：

```markdown
| Linux | x86_64 | [App-1.1.0-linux-amd64.tar.gz](https://downloads.example.com/v1.1.0/App-1.1.0-linux-amd64.tar.gz) | 16M | Linux 通用包（tar.gz，解压即用） |
```

离线渲染（本地没有 Git 仓库）时，`repo_url` 不可用，需要同时提供 `download_base` 和 `commit_url`。

## 场景六：开启 VirusTotal 图标列

流水线先上传产物到 VirusTotal，再通过 `download_icons: virustotal` 在下载表格的「说明」列前显示 `安全扫描` 列（内容为 VirusTotal 徽章）。图标链接由 `dist/SHA256SUMS` 中对应文件的 SHA-256 生成，无需传哈希参数。

```yaml
- name: 生成 Release 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: release
    version: ${INTERIOR_VERSION}
    artifact_dir: dist
    download_icons: virustotal
```

`dist/SHA256SUMS` 含 `<64位SHA-256>  App-linux-amd64.tar.gz` 时，下载表格为：

```markdown
| 平台 | 架构 | 文件 | 大小 | 安全扫描 | 说明 |
| --- | --- | --- | --- | --- | --- |
| Linux | x86_64 | [App-1.1.0-linux-amd64.tar.gz](下载地址) | 16M | [![VirusTotal](https://img.shields.io/endpoint?url=https%3A%2F%2Fdl-stats.dtapp.net%2Fvt%2F<SHA-256>.json&style=flat-square&logo=virustotal&label=)](https://www.virustotal.com/gui/file/<SHA-256>) | Linux 通用包（tar.gz，解压即用） |
```

未开启 `download_icons` 或 `SHA256SUMS` 中缺少该制品的有效哈希时，不渲染图标；后续新增图标也通过 `download_icons` 逗号列表开启，不新增参数。
