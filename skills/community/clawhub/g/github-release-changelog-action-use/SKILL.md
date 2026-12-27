---

name: github-release-changelog-action-use

slug: github-release-changelog-action-use

displayName: GitHub Release 生成正文 Action 使用

version: '1.2.8'

summary: 在 GitHub Actions 中生成 Markdown 更新内容、GitHub Release 正文和 issue / discussions 正文。

license: MIT

description: "帮助用户配置 dtapps/release-changelog-action，选择 changelog、release、issue 或 discussions 模式，生成更新内容、Release 正文与 issue / discussions 正文，配置产物目录、下载链接、步骤输出以及 Git 拉取和排障选项。"

---

# 使用 GitHub Release 更新内容生成 Action

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub Release 生成正文 Action 使用（github-release-changelog-action-use）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

在已有 GitHub 项目中使用 Action：

`dtapps/release-changelog-action@main`

- `mode: changelog`：根据 Git Tag 和提交记录生成 Markdown 更新内容。
- `mode: release`：生成包含版本、提交、构建时间、下载附件和校验说明的 Release 正文。
- `mode: issue`：生成 issue 正文，先输出发布信息（版本、发布类型、提交、构建时间），再拼接完整更新内容，不包含下载和校验部分。
- `mode: discussions`：与 `issue` 完全一致，用于生成 GitHub Discussions 正文。

Action 只生成正文文件，不创建、删除或移动 Release / Git Tag。生产环境建议将 `@main` 替换为已验证的版本 Tag 或 commit SHA。

## 配置前确认

- 确认版本号来源和目标发布渠道。
- 生成更新内容前，确认仓库 Tag 和提交历史完整。
- 生成 Release 正文前，确认发布产物已放入产物目录。
- 多组件项目使用 `artifact_layout: triplet`。
- 需要离线或使用本地 Tag 时，设置 `fetch_tags: false`。
- 声明 `permissions: contents: read`，不要授予不必要的写权限。

## 权限与检出

```yaml
permissions:
  contents: read

steps:
  - uses: actions/checkout@v4
    with:
      fetch-depth: 0
```

`fetch_tags: true` 会使用检出仓库的 Git 凭据拉取远端 Tag。浅克隆时，`fetch_history: true` 会尽力补全历史。两项操作失败都只告警，继续使用本地数据。

## 参数

GitHub Actions 会将 `with` 参数注入为 `INPUT_*` 环境变量。布尔值使用 `true` / `false`。

| 参数                      | 类型    | 默认值                                   | 说明                                                                                                                                         |
|---------------------------|---------|------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| `mode`                    | string  | 无，必填                                 | 输出模式：`changelog`（仅变更内容）/ `release`（完整 Release 正文）/ `issue`（发布信息 + 变更内容）/ `discussions`（同 `issue`）             |
| `version`                 | string  | 无，必填                                 | 当前版本，接受 `vX.Y.Z`、`vX.Y.Z-rc.N`、`vX.Y.Z-beta.N`、`vX.Y.Z-alpha.N`、`vX.Y.Z-nightly.YYYYMMDD`、`vYYYYMMDDHHmmss`；省略 `v` 时自动补齐 |
| `cli_version`             | string  | `latest`                                 | 要执行的 CLI 版本（Release tag，如 `v1.2.3`），`latest` 为最新正式版                                                                         |
| `config_file`             | string  | `.github/release-changelog.{yml,yaml}`   | 配置文件路径，相对 `workspace`，只支持 `.yml` / `.yaml`；未传值时依次尝试默认 `.yml`、`.yaml`，都不存在则静默跳过；显式指定但不存在时失败    |
| `workspace`               | string  | `GITHUB_WORKSPACE`                       | Git 仓库目录                                                                                                                                 |
| `out_file`                | string  | `release_body.md`                        | 正文输出文件，相对路径基于 `workspace`                                                                                                       |
| `repo_url`                | string  | `GITHUB_SERVER_URL/GITHUB_REPOSITORY`    | 仓库页面地址                                                                                                                                 |
| `download_base`           | string  | `{repo_url}/releases/download/{version}` | 附件下载地址前缀                                                                                                                             |
| `stable_url`              | string  | `{repo_url}/releases`                    | 最新正式版页面地址                                                                                                                           |
| `commit_url`              | string  | `{repo_url}/commit`                      | 提交详情页地址前缀                                                                                                                           |
| `commit`                  | string  | `GITHUB_SHA`                             | 40 位小写十六进制提交 SHA                                                                                                                    |
| `build_time`              | string  | 当前本地时区；无法获取时 UTC             | 构建时间；支持 RFC3339、`YYYY-MM-DD HH:mm:ss`、`YYYY-MM-DD`，正文统一输出 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`                              |
| `artifact_dir`            | string  | `dist`                                   | 发布产物目录                                                                                                                                 |
| `artifact_layout`         | string  | `single`                                 | 产物表格布局：`single`（单组件）/ `triplet`（多组件，文件名第一段作为组件名）                                                                |
| `artifact_exclude`        | string  | `SHA256SUMS,BUILD_TIME,GIT_COMMIT`       | 不进下载表格的完整文件名，多个用英文逗号分隔；只做精确匹配，未配置或为空时使用默认值                                                         |
| `artifact_exclude_prefix` | string  | `updater-`                               | 不进下载表格的文件名前缀，多个用英文逗号分隔；文件名以任一项开头即排除，未配置或为空时使用默认值                                             |
| `download_icons`          | string  | `""`                                     | 下载表格启用的图标列，多个用英文逗号分隔；目前仅支持 `virustotal`，未配置或为空时不显示图标列                                                |
| `changelog_limit`         | integer | `50`                                     | 每个分组最多展示的提交数，`0` 表示不展示具体条目                                                                                             |
| `first_release`           | string  | 内置「首次发布」文案                     | 首次发布（没有更早的基准 Tag）时的正文文案，支持多行文本；留空使用内置文案                                                                   |
| `fetch_tags`              | boolean | `true`                                   | 是否尽力拉取远端 Tag                                                                                                                         |
| `fetch_history`           | boolean | `true`                                   | 浅克隆时是否尽力补全历史                                                                                                                     |

`repo_url` 默认从 GitHub 环境变量生成，兼容 GitHub.com 和 GitHub Enterprise。离线渲染 Release 正文时，可不设置 `repo_url`，但必须同时提供 `download_base` 和 `commit_url`。

## 配置文件

除 `with` 参数外，Action 支持 YAML 配置文件（只支持 `.yml` / `.yaml`）。`config_file` 未传值时依次尝试默认路径 `.github/release-changelog.yml`、`.github/release-changelog.yaml`，都不存在就跳过；也可以通过 `config_file` 指定其它路径。

- 顶层键为全局配置，对所有模式生效；`changelog` / `release` / `issue` / `discussions` 为模式细分配置，只在对应模式下生效。
- 优先级：`with` 参数 > 配置文件的 mode 细分 > 配置文件全局 > 内置默认值。
- 可配置项与参数表一致；`mode`、`version`、`workspace`、`config_file` 只能通过 `with` 传入。
- 未知键会解析失败；完整示例见仓库根目录 `release-changelog.example.yml`。
- 配置文件不是必需的：两个默认扩展名都不存在、文件为空或只有注释时都按未配置处理，回落到内置默认值。
- 实际使用的配置文件路径会打印在开始执行前的 `config_file=` 行中，为空表示没有读取配置文件。

## 输出

执行前会把解析后的输入参数打印到标准错误输出，便于核对注入的配置；标准输出只用于正文。

通过 `${{ steps.<step-id>.outputs.<output-name> }}` 读取。

| 输出             | 模式                                | 说明                                                                |
|------------------|-------------------------------------|---------------------------------------------------------------------|
| `body_file`      | 全部                                | 生成的 Markdown 文件路径；工作区内为相对 `GITHUB_WORKSPACE` 的路径  |
| `version`        | 全部                                | 变更内容的结束版本（当前版本号）                                    |
| `previous_tag`   | 全部                                | 变更内容的开始版本（选中的基准 Tag）；首次发布时为空                |
| `commit_count`   | 全部                                | 基准 Tag 到当前提交之间的提交数                                     |
| `artifact_count` | 全部                                | 识别的产物数量；`changelog` / `issue` / `discussions` 模式为 `0`    |
| `build_time`     | `release` / `issue` / `discussions` | 带时区的构建时间，例如 `2026-11-28 13:11:46 +08:00 (Asia/Shanghai)` |
| `build_date`     | `release` / `issue` / `discussions` | 运行时区下的构建日期，格式为 `YYYY-MM-DD`                           |

正文中的 `构建时间` 与 `build_time` 输出使用同一格式：`YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，其中 `±HH:MM` 是相对 UTC 的偏移；UTC 会显示为 `+00:00 (UTC)`。

### `body_file` 路径

`body_file` 返回的是 Runner 工作区内的**相对路径**（使用 `/` 分隔），默认值为 `release_body.md`，即仓库根目录下的 `release_body.md`。设置 `out_file: dist/release_body.md` 时，`body_file` 为 `dist/release_body.md`。

正确用法：直接把步骤输出传给后续步骤，不要手动拼接路径。

```yaml
- uses: softprops/action-gh-release@v2
  with:
    body_path: ${{ steps.release.outputs.body_file }}
```

错误用法：手动拼接绝对路径，例如 `/github/workspace/release_body.md`。`body_file` 已经给出相对工作区的路径，直接使用即可。

## 变更内容格式

`changelog` / `release` / `issue` / `discussions` 共用同一套变更内容渲染：按 Conventional Commits 类型分组，每条记录为 `- [[`短SHA`](提交链接)] **- scope:** 描述 (作者)`，并自动链接 `#123` / `PR-URL: #123` 引用、汇总 `BREAKING CHANGE` 说明；超出分组上限的提交在末尾汇总，并附上 GitHub compare 链接（`<repo_url>/compare/<基准Tag>...<当前版本Tag>`，当前版本为空时回退 `HEAD`）。

格式细节与渲染示例见 [references/changelog-mode.md](references/changelog-mode.md)（changelog 模式）、[references/release-mode.md](references/release-mode.md)（release 模式完整正文结构）和 [references/issue-mode.md](references/issue-mode.md)（issue / discussions 模式正文结构）。

## 配置示例

完整的工作流示例按模式放在 [examples/](examples/) 目录，各覆盖以下内容：

| 模式          | 示例文件                                                     | 覆盖内容                                                                 |
|---------------|--------------------------------------------------------------|--------------------------------------------------------------------------|
| `changelog`   | [examples/changelog-mode.md](examples/changelog-mode.md)     | 基本用法、输出到固定文件、自定义首次发布文案、配置文件配合               |
| `release`     | [examples/release-mode.md](examples/release-mode.md)         | 生成并发布 Release、多组件产物（`triplet`）、`artifact_exclude` 排除制品 |
| `issue`       | [examples/issue-mode.md](examples/issue-mode.md)             | 基本用法、创建发布公告 Issue、按标题幂等更新                             |
| `discussions` | [examples/discussions-mode.md](examples/discussions-mode.md) | 基本用法、GraphQL 发布到 Discussions                                     |

## 版本与产物规则

- 版本号可省略 `v` 前缀，输出统一使用小写 `v`。
- 支持正式版、`vYYYYMMDDHHmmss` 时间戳版本和 `rc`、`beta`、`alpha`、`nightly` 预发布版本。
- `vYYYYMMDDHHmmss`（如 `v20261202164234`）按正式版处理，并按 14 位时间戳数值参与基准 Tag 选择；可与历史三段版本共存。
- `version` 必须是具体版本号，不会自动推导 nightly 日期。
- 更新内容优先使用同渠道的上一个 Tag；找不到同渠道基准时，预发布版本按渠道阶梯回退，依次尝试更低的预发布渠道，再兜底更早的 `nightly`，最后回退正式版（`rc` → `beta` → `alpha` → `nightly` → 正式版，`nightly` → `rc` → `beta` → `alpha` → 正式版），同级取版本最大。正式版没有更早正式版时，依次回退到更早的 `nightly` → `rc` → `beta` → `alpha`，因此 `v1.0.0` 可以直接以 `v1.0.0-rc.2` 作为基准。同核心 `nightly` 比同核心 `rc` / `beta` / `alpha` 更新，不能作为它们的基准。
- `release` 模式支持 GoReleaser / nfpm / Wake 常见格式：归档 `.tar.gz`、`.tgz`、`.tar.xz`、`.txz`、`.tar.zst`、`.tzst`、`.tar`、`.gz`、`.xz`、`.zip`、`.app.zip`、`.exe.zip`；安装包 `.deb`、`.rpm`、`.apk`、`.ipk`、`.pkg.tar.zst`、`.snap`、`.AppImage`、`.xbps`、`.fpk`、`.dmg`、`.pkg`、`.exe`、`.msix`、`.msi`、`.nupkg`。
- `.fpk` 固定按 fnOS 展示，文件名即使包含 `linux` 段（如 `App-0.1.34-linux-amd64.fpk`）也不会被判成 Linux；`.dmg` / `.pkg` / `.app.zip` 按 macOS 展示，`.msix` / `.msi` / `.nupkg` 按 Windows 展示，`.snap` / `.xbps` 按 Linux 展示；`.app.zip`（如 Wake 的 `CertFlow-1.0.0-rc.6-darwin-amd64.app.zip`）按 macOS 应用包展示且正常识别 darwin 架构段，文案可用 `DESC_MACOS_ZIP` 覆盖；架构识别覆盖 GoReleaser 的 `386`、`arm`、`armv6`、`armv7`、`ppc64`、`ppc64le`、`s390x`、`riscv64`、`loong64`、`mips*`，无法识别时显示 `-`；没有专门文案的平台/扩展名组合使用 `DESC_FALLBACK` 兜底，说明列不会为空。
- 产物目录存在 `SHA256SUMS` 时，正文会按实际存在的平台追加校验命令（Linux 含 fnOS、macOS、Windows）。
- 下载表格图标列通过 `download_icons` 按需开启，多个用英文逗号分隔，默认关闭、未知图标名报错。当前仅支持 `virustotal`：开启后追加 `VirusTotal` 列，按文件名从 `artifact_dir/SHA256SUMS` 取 SHA-256 并渲染指向 `https://www.virustotal.com/gui/file/<SHA-256>` 的图标；缺少文件或有效哈希时该单元格留空。Action 不上传产物，需流水线先完成 VirusTotal 上传；以后新增图标只需扩展该参数的支持项与渲染器。
- 需要隐藏部分产物时用 `artifact_exclude`（完整文件名，精确匹配）或 `artifact_exclude_prefix`（文件名前缀），多个值用英文逗号分隔；规则只影响下载表格，不删除文件，全部产物都被排除时 `release` 模式会报错。
- 没有可识别产物时，`release` 模式失败；`changelog` 模式不需要产物目录。

## 排障

### 提示版本号非法

检查 `version` 是否为 `vX.Y.Z`、`vYYYYMMDDHHmmss` 或受支持的预发布版本。不要传入裸 `nightly`，应传入类似 `v1.2.3-nightly.20261128` 的具体版本；时间戳版本必须是 14 位数字，例如 `v20261202164234`。

### 提示找不到更早基准

仓库存在其它有效版本 Tag，但没有早于当前版本的可用基准（同渠道、更低预发布渠道、正式版和 nightly 都已尝试）。检查 Tag 是否完整、版本格式是否受支持，并确认当前版本是否应当发布。浅克隆场景保持 `fetch_history: true`。

### 提示没有可发布产物

检查 `artifact_dir` 路径和文件扩展名。相对路径基于 `workspace`，默认读取 `dist`。若提示被 `artifact_exclude` / `artifact_exclude_prefix` 全部排除，减少或调整排除规则。

### 更新内容不完整

使用 `actions/checkout@v4` 并设置 `fetch-depth: 0`。确认 `fetch_tags` 和 `fetch_history` 未被禁用，并检查 Git 凭据和远端访问。

### 无法写入步骤输出

确认运行环境提供 `GITHUB_OUTPUT`。本地运行时需要显式设置该变量为输出文件路径。

### 403 Forbidden

检查 Workflow 或 Job 的 `permissions: contents: read`，并确认 Token 可以访问目标仓库。私有仓库拉取 Tag 还需要有效的检出凭据。
