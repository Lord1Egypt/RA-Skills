---

name: use-cnb-release-changelog

slug: use-cnb-release-changelog

displayName: CNB Release 生成正文插件使用

version: '1.2.4'

summary: "在 CNB 流水线中生成分组变更日志、Issue 正文或完整 Release 正文。"

license: MIT

description: "帮助用户在 CNB 流水线中配置 release-changelog 插件，按版本渠道生成变更日志、Issue 正文（发布信息 + 变更内容）或包含发布信息、下载表格、校验说明和更新内容的完整 Release 正文。适用于模式选择、制品目录与布局、URL 覆盖、输出映射及 Git 历史排障。"

---

# 使用 CNB Release 正文插件

## 模板标识

本 SKILL 对应的配置模板名为：**CNB Release 生成正文插件使用（use-cnb-release-changelog）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

在已有 CNB 项目中使用：

`docker.cnb.cool/dtapp/plugins/release-changelog:latest`

- `mode: changelog`：只生成分组提交变更。
- `mode: release`：生成完整 CNB Release 正文，包括发布信息、下载表格、校验说明和变更日志。
- `mode: issue`：生成「发布信息 + 变更内容」，顺序为先发布信息后变更内容，不含下载表格和校验说明。

插件只生成正文，不创建或删除 Release/Tag，不上传制品，也不调用 CNB OpenAPI。

## 配置前确认

- 确认当前版本、发布渠道和产物目录。
- 只需要提交变更时使用 `changelog`。
- 需要下载表格时使用 `release`，并确保 `artifact_dir` 至少包含一个可识别制品。
- 需要发布信息但不带下载/校验（例如作为 Issue 正文）时使用 `issue`。
- 多组件项目设置 `artifact_layout: triplet`。
- CNB 默认提供 `CNB_REPO_URL_HTTPS`，通常无需手动设置 URL。
- 制品不在 CNB 当前 Release 下时，显式设置 `download_base`。
- 浅克隆需要完整历史时保持 `fetch_history: true`；离线场景关闭 `fetch_tags`。
- 保留调用方原有的版本门禁、提交检出、Release 标题和发布步骤。
- 后续 `git:release` 的 `descriptionFromFile` 必须写与 `out_file` 相同的相对路径；插件导出的 `body_file` 是绝对路径，不能直接复用。

## 参数

CNB 会将 `settings` 转换为大写、带 `PLUGIN_` 前缀的环境变量。布尔值常用 `true` / `false`。

| 参数                      | 默认值                                                               | 说明                                                                                                                                                                         |
|---------------------------|----------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `mode`                    | 无，必填                                                             | 输出模式：`changelog`（仅变更内容）/ `release`（完整正文）/ `issue`（发布信息 + 变更内容），详见「配置前确认」                                                               |
| `version`                 | 无，必填                                                             | `vX.Y.Z` 或 `vX.Y.Z-rc.N`、`-beta.N`、`-alpha.N`、`-nightly.YYYYMMDD`、`vYYYYMMDDHHmmss`；可省略 `v`                                                                         |
| `config_file`             | 依次查找 `.cnb/release-changelog.yml`、`.cnb/release-changelog.yaml` | 配置文件路径，相对 `workspace`，只支持 `.yml` / `.yaml`；文件不存在按没有配置处理，不报错                                                                                    |
| `workspace`               | `.`                                                                  | Git 仓库路径；相对产物路径和输出文件相对于该路径                                                                                                                             |
| `out_file`                | `release_body.md`                                                    | 正文文件路径，可为绝对路径                                                                                                                                                   |
| `repo_url`                | `CNB_REPO_URL_HTTPS`                                                 | CNB 仓库地址，用于生成提交、下载和稳定版链接                                                                                                                                 |
| `download_base`           | 自动生成                                                             | 制品下载基础地址，默认 `${repo_url}/-/releases/download/${version}`                                                                                                          |
| `stable_url`              | 自动生成                                                             | 预发布正文的稳定版入口，默认 `${repo_url}/-/releases`                                                                                                                        |
| `commit_url`              | 自动生成                                                             | 提交链接基础地址，默认 `${repo_url}/-/commit`                                                                                                                                |
| `commit`                  | `""`                                                                 | 正文显示的 40 位小写提交 SHA；未设置时读取 HEAD                                                                                                                              |
| `build_time`              | 当前本地时间（默认北京时间）                                         | 构建时间；支持 RFC3339 或本地日期时间，统一输出 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，例如 `2026-11-28 13:11:46 +08:00 (Asia/Shanghai)`、`2026-11-28 05:11:46 +00:00 (UTC)` |
| `artifact_dir`            | `dist`                                                               | `release` 模式的制品目录，只读取第一层文件                                                                                                                                   |
| `artifact_layout`         | `single`                                                             | `single` 或 `triplet`                                                                                                                                                        |
| `artifact_exclude`        | `SHA256SUMS,BUILD_TIME,GIT_COMMIT`                                   | 不进下载表格的完整文件名，多个用英文逗号分隔；只做精确匹配，未配置或为空时使用默认值                                                                                         |
| `artifact_exclude_prefix` | `updater-`                                                           | 不进下载表格的文件名前缀，多个用英文逗号分隔；文件名以任一项开头即排除，未配置或为空时使用默认值                                                                             |
| `download_icons`          | `""`                                                                 | 下载表格启用的图标列，多个用英文逗号分隔；目前仅支持 `virustotal`，未配置或为空时不显示图标列                                                                               |
| `changelog_limit`         | `50`                                                                 | 每组最多列出的提交数；`0` 表示不限制                                                                                                                                         |
| `first_release`           | `首次发布`                                                           | 首次发布（没有更早的基准 Tag）时的正文文案，支持多行文本；留空使用内置「首次发布」                                                                                           |
| `fetch_tags`              | `true`                                                               | 是否尽力拉取远端 Tag，失败只告警                                                                                                                                             |
| `fetch_history`           | `true`                                                               | 是否尽力补全浅克隆历史                                                                                                                                                       |

`release` 模式需要 `repo_url`，或者同时提供 `download_base` 和 `commit_url`。`issue` 模式不读取产物目录，`repo_url` 可选（用于生成提交与稳定版链接）。

## 配置文件

除 `settings` 参数外，插件支持 YAML 配置文件。未传 `config_file` 时依次查找 `.cnb/release-changelog.yml`、`.cnb/release-changelog.yaml`，也可通过 `config_file` 指定其它路径（只支持 `.yml` / `.yaml` 后缀）。配置文件不是必需的：候选文件都不存在时直接使用内置默认值，不报错。

- 顶层键为全局配置，对所有模式生效；`changelog` / `release` / `issue` 为模式细分配置，只在对应模式下生效。
- 优先级：CI `settings` 参数 > 配置文件的 mode 细分 > 配置文件全局 > 内置默认值。
- 可配置项与参数表一致；`mode`、`version`、`workspace`、`config_file` 只能通过 `settings` 传入。
- 未知键会解析失败；完整示例见仓库根目录 `release-changelog.example.yml`。
- 实际使用的配置文件路径会打印在开始执行前的 `config_file=` 行中，为空表示没有读取配置文件。

`vYYYYMMDDHHmmss`（例如 `v20261202164234`）按正式版处理，并按 14 位时间戳数值参与基准 Tag 选择。

预发布版优先选择同渠道的更早 Tag；找不到同渠道基准时，按渠道阶梯回退，依次尝试更低的预发布渠道，再兜底更早的 `nightly`，最后回退正式版（`rc` → `beta` → `alpha` → `nightly` → 正式版，`nightly` → `rc` → `beta` → `alpha` → 正式版），同级取版本最大。同核心 `nightly` 比同核心 `rc` / `beta` / `alpha` 更新，不能作为它们的基准。

正式版优先与更早的正式版比较；仓库里没有更早的正式版时，依次回退到更早的 `nightly` → `rc` → `beta` → `alpha`，因此 `v1.0.0` 可以直接以 `v1.0.0-rc.2` 作为基准，不会因为「没有更早的正式版」而报错。

## 输出

执行前会把解析后的输入参数打印到标准错误输出，便于核对流水线注入的配置；标准输出只用于正文和 `##[set-output ...]` 协议。

| 输出             | 说明                                                                        |
|------------------|-----------------------------------------------------------------------------|
| `body_file`      | 正文文件的绝对路径；`git:release` 的 `descriptionFromFile` 不要直接复用该值 |
| `version`        | 变更内容的结束版本（当前版本号）                                            |
| `previous_tag`   | 变更内容的开始版本（基准 Tag）；首次发布时为空                              |
| `commit_count`   | 基准范围内提交总数，未按分组截断                                            |
| `artifact_count` | 识别到的制品数；`changelog` / `issue` 模式为 `0`                            |
| `build_time`     | 仅 `release` / `issue`：正文使用的构建时间，带数值偏移和时区名              |
| `build_date`     | 仅 `release` / `issue`：按 `pkg/changelog` 的时区规则生成的构建日期         |

`version` 与 `previous_tag` 分别是变更内容的结束/开始版本；首次发布没有开始版本，`previous_tag` 为空。

正文中的“构建时间”与 `build_time` 输出一致，按 `LocalLocation()` 的时区规则生成，格式为 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`：`TZ=Asia/Shanghai` 时为 `2026-11-28 13:11:46 +08:00 (Asia/Shanghai)`，`TZ=UTC` 时为 `2026-11-28 05:11:46 +00:00 (UTC)`；`build_date` 仍是 `YYYY-MM-DD`。

正文同时写入文件和标准输出，并通过 `##[set-output name=value]` 输出上述值。

## 变更内容格式

`changelog` / `release` / `issue` 三种模式共用同一套变更内容渲染：按 Conventional Commits 类型分组，每条记录为 `- [[`短SHA`](提交链接)] **- scope:** 描述 (作者)`，并自动链接 `#123` / `PR-URL: #123` 引用、汇总 `BREAKING CHANGE` 说明。超出 `changelog_limit` 的提交汇总为未列出数量，并附上 CNB 两点对比链接 `${repo_url}/-/compare/<基准Tag>..<当前版本Tag>` 查看本次发布的完整提交历史。

格式细节与渲染示例见 [references/changelog-mode.md](references/changelog-mode.md)（changelog 模式）、[references/release-mode.md](references/release-mode.md)（release 模式完整正文结构）和 [references/issue-mode.md](references/issue-mode.md)（issue 模式：发布信息 + 变更内容）。

## 配置示例

各模式的完整流水线配置与输出示例见 [examples/](examples/) 目录：

- [examples/changelog-mode.md](examples/changelog-mode.md)：changelog 模式，含导出文件、首次发布、浅克隆、配置文件等场景
- [examples/release-mode.md](examples/release-mode.md)：release 模式，含标准发布、预发布、triplet 多组件、排除制品、覆盖下载地址等场景
- [examples/issue-mode.md](examples/issue-mode.md)：issue 模式，含发布 Issue、预发布、无提交链接、自定义构建时间等场景

使用方式：将示例中的 stage 合并到项目 `.cnb.yml` 现有事件的 `stages` 中，不要覆盖其他阶段。

## 制品命名

归档：`.tar`、`.tar.gz` / `.tgz`、`.tar.xz` / `.txz`、`.tar.zst` / `.tzst`、`.tar.bz2` / `.tbz2`、`.tar.br`、`.tar.lz4`、`.zip`、`.app.zip`、`.exe.zip`；Linux 包：`.deb`、`.rpm`、`.srpm`、`.apk`、`.ipk`、`.pkg.tar.zst`、`.AppImage`、`.snap`、`.xbps`；macOS：`.dmg`、`.pkg`、`.app.zip`；Windows：`.exe`、`.msi`、`.msix`；fnOS：`.fpk`

推荐命名：

```text
App-linux-amd64.tar.gz
App-linux-arm64.tar.gz
App-windows-amd64.exe.zip
App-windows-amd64-install.exe
App-windows-amd64-installer.exe
App-windows-amd64.exe
App-darwin-arm64.zip
App-darwin-arm64.app.zip
App-darwin-arm64.dmg
App-arm64.fpk
backend-linux-amd64.tar.gz
```

`SHA256SUMS` 不进入下载表格；存在时正文会按实际存在的平台追加校验命令（Linux 含 fnOS、macOS、Windows），插件只检测其是否存在，不验证哈希内容。

`.fpk` 一律识别为 fnOS 应用包并显示 `fnOS` 平台，即使文件名写的是 `linux`；`.dmg` 识别为 macOS 平台；`.app.zip`（如 Wake 编译输出的 `App-1.0.0-darwin-amd64.app.zip`）按 macOS 应用包展示且正常识别 darwin 架构段，文案可用 `DESC_MACOS_ZIP` 覆盖；`.exe` 带 `-install` / `-installer` 后缀识别为安装程序，裸 `.exe` 为可直接运行的可执行程序。没有专门文案的平台/扩展名组合使用 `DESC_FALLBACK` 兜底，说明列不会为空。

需要隐藏部分产物时用 `artifact_exclude`（完整文件名，精确匹配）或 `artifact_exclude_prefix`（文件名前缀），多个值用英文逗号分隔：

```yaml
settings:
  artifact_exclude: App-linux-amd64.tar.gz
  artifact_exclude_prefix: App-debug,App-internal-
```

排除规则只影响下载表格，不会删除或移动制品；全部产物都被排除时 `release` 模式会报错。

默认 `artifact_exclude` 为 `SHA256SUMS,BUILD_TIME,GIT_COMMIT`，默认 `artifact_exclude_prefix` 为 `updater-`；未配置或配置为空时自动使用，显式配置会整体替换默认值。

下载表格图标列通过 `download_icons` 按需开启，多个用英文逗号分隔，默认关闭、未知图标名报错。当前仅支持 `virustotal`：开启后在「说明」列前追加 `安全扫描` 列，按文件名从 `artifact_dir/SHA256SUMS` 取 SHA-256，渲染 `https://img.shields.io/endpoint?url=https%3A%2F%2Fdl-stats.dtapp.net%2Fvt%2F<SHA-256>.json&style=flat-square&logo=virustotal&label=` 徽章并链接到 `https://www.virustotal.com/gui/file/<SHA-256>`；缺少文件或有效哈希时该单元格留空。插件不上传产物，需流水线先完成 VirusTotal 上传；以后新增图标只需扩展该参数的支持项与渲染器。

## 上线前检查

- `version` 能解析为支持的三段版本或 `vYYYYMMDDHHmmss` 时间戳版本。
- `release` 模式的 `artifact_dir` 存在且包含可识别制品。
- `download_base` 指向本次 Release 实际可下载的地址。
- `artifact_layout` 与项目产物结构一致。
- 需要完整提交历史时没有关闭 `fetch_history`。
- 后续 Release 参数引用的 `descriptionFromFile` 与 `out_file` 完全一致且为相对路径（如 `release_body.md` / `LATEST_CHANGELOG.md`），不要填 `body_file` 导出的绝对路径。
- 原有 `preRelease`、标题和删除旧 Release/Tag 的步骤仍然保留。

## 排障

### 提示没有可发布制品

检查 `artifact_dir` 和文件名。`release` 模式至少需要一个支持的制品；若提示被 `artifact_exclude` / `artifact_exclude_prefix` 全部排除，减少或调整排除规则；只生成变更日志时改用 `changelog`，只需发布信息时改用 `issue`。

### 提示找不到更早基准

仓库存在其它版本 Tag，但没有早于当前版本的可用基准（同渠道、更低预发布渠道、正式版和 nightly 都已尝试）。检查 Tag 是否完整、版本格式是否受支持，并确认当前版本是否应当发布。浅克隆场景保持 `fetch_history: true`。

### 拉取 Tag 失败

插件继续使用本地 Tag 并输出提示。检查 Git 凭据和远端访问；离线场景设置 `fetch_tags: false`。

### 更新内容只有少量提交

可能是浅克隆历史未补全。保持 `fetch_history: true`，确认流水线允许执行 `git fetch --unshallow` 或 `git fetch --depth 1000`。

### 下载链接不正确

显式设置 `download_base`。默认地址只适用于制品上传到当前 CNB Release 的场景。

### 输出文件路径不符合预期

- 相对 `out_file` 和 `artifact_dir` 均相对于 `workspace` 解析；插件导出的 `body_file` 是解析后的绝对路径。
- `git:release` 的 `descriptionFromFile` 会再拼到工作区目录，必须写与 `out_file` 相同的相对路径（例如 `release_body.md` / `LATEST_CHANGELOG.md`），不能填 `${RELEASE_BODY_FILE}`。
- 需要排查时可打印 `${RELEASE_BODY_FILE}`，但发布参数里仍写相对路径。
