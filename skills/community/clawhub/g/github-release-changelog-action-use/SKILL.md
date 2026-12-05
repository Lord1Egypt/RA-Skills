---

name: github-release-changelog-action-use

slug: github-release-changelog-action-use

displayName: GitHub Release 生成正文 Action 使用

version: '1.0.14'

summary: 在 GitHub Actions 中生成 Markdown 更新内容、GitHub Release 正文和 issue / discussions 正文。

license: MIT

description: "帮助用户配置 dtapps/release-changelog-action，选择 changelog、release、issue 或 discussions 模式，生成更新内容、Release 正文与 issue / discussions 正文，配置产物目录、下载链接、步骤输出以及 Git 拉取和排障选项。"

---

# 使用 GitHub Release 更新内容生成 Action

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

| 参数              | 类型    | 默认值                                   | 说明                                                                                                                                         |
|-------------------|---------|------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| `mode`            | string  | 无，必填                                 | 输出模式：`changelog`（仅变更内容）/ `release`（完整 Release 正文）/ `issue`（发布信息 + 变更内容）/ `discussions`（同 `issue`）             |
| `version`         | string  | 无，必填                                 | 当前版本，接受 `vX.Y.Z`、`vX.Y.Z-rc.N`、`vX.Y.Z-beta.N`、`vX.Y.Z-alpha.N`、`vX.Y.Z-nightly.YYYYMMDD`、`vYYYYMMDDHHmmss`；省略 `v` 时自动补齐 |
| `config_file`     | string  | `.github/release-changelog.yml`          | 配置文件路径，相对 `workspace`；默认路径不存在时静默跳过，显式指定但不存在时失败                                                             |
| `workspace`       | string  | `GITHUB_WORKSPACE`                       | Git 仓库目录                                                                                                                                 |
| `out_file`        | string  | `release_body.md`                        | 正文输出文件，相对路径基于 `workspace`                                                                                                       |
| `repo_url`        | string  | `GITHUB_SERVER_URL/GITHUB_REPOSITORY`    | 仓库页面地址                                                                                                                                 |
| `download_base`   | string  | `{repo_url}/releases/download/{version}` | 附件下载地址前缀                                                                                                                             |
| `stable_url`      | string  | `{repo_url}/releases`                    | 最新正式版页面地址                                                                                                                           |
| `commit_url`      | string  | `{repo_url}/commit`                      | 提交详情页地址前缀                                                                                                                           |
| `commit`          | string  | `GITHUB_SHA`                             | 40 位小写十六进制提交 SHA                                                                                                                    |
| `build_time`      | string  | 当前本地时区；无法获取时 UTC             | 构建时间；支持 RFC3339、`YYYY-MM-DD HH:mm:ss`、`YYYY-MM-DD`，正文统一输出 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`                              |
| `artifact_dir`    | string  | `dist`                                   | 发布产物目录                                                                                                                                 |
| `artifact_layout` | string  | `single`                                 | 产物表格布局：`single`（单组件）/ `triplet`（多组件，文件名第一段作为组件名）                                                                |
| `changelog_limit` | integer | `50`                                     | 每个分组最多展示的提交数，`0` 表示不展示具体条目                                                                                             |
| `first_release`   | string  | 内置「首次发布」文案                     | 首次发布（没有更早的基准 Tag）时的正文文案，支持多行文本；留空使用内置文案                                                                   |
| `fetch_tags`      | boolean | `true`                                   | 是否尽力拉取远端 Tag                                                                                                                         |
| `fetch_history`   | boolean | `true`                                   | 浅克隆时是否尽力补全历史                                                                                                                     |

`repo_url` 默认从 GitHub 环境变量生成，兼容 GitHub.com 和 GitHub Enterprise。离线渲染 Release 正文时，可不设置 `repo_url`，但必须同时提供 `download_base` 和 `commit_url`。

## 配置文件

除 `with` 参数外，Action 支持 YAML 配置文件，默认路径 `.github/release-changelog.yml`，可通过 `config_file` 参数指定其它路径。

- 顶层键为全局配置，对所有模式生效；`changelog` / `release` / `issue` / `discussions` 为模式细分配置，只在对应模式下生效。
- 优先级：`with` 参数 > 配置文件的 mode 细分 > 配置文件全局 > 内置默认值。
- 可配置项与参数表一致；`mode`、`version`、`workspace`、`config_file` 只能通过 `with` 传入。
- 未知键会解析失败；完整示例见仓库根目录 `release-changelog.example.yml`。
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

错误用法：`/github/workspace/release_body.md`。这是 Docker Action 容器内的绝对路径，Runner 上的后续步骤无法访问；也不要把 `body_file` 当成容器路径去读取。

## 变更内容格式

`changelog` / `release` / `issue` / `discussions` 共用同一套变更内容渲染：按 Conventional Commits 类型分组，每条记录为 `- [[`短SHA`](提交链接)] **- scope:** 描述 (作者)`，并自动链接 `#123` / `PR-URL: #123` 引用、汇总 `BREAKING CHANGE` 说明。

格式细节与渲染示例见 [references/changelog-mode.md](references/changelog-mode.md)（changelog 模式）、[references/release-mode.md](references/release-mode.md)（release 模式完整正文结构）和 [references/issue-mode.md](references/issue-mode.md)（issue / discussions 模式正文结构）。

## 配置示例

### 生成更新内容

```yaml
- name: 生成更新内容
  id: changelog
  uses: dtapps/release-changelog-action@main
  with:
    mode: changelog
    version: ${{ github.ref_name }}
    fetch_tags: false

- name: 读取更新内容
  env:
    BODY_FILE: ${{ steps.changelog.outputs.body_file }}
    PREVIOUS_TAG: ${{ steps.changelog.outputs.previous_tag }}
    COMMIT_COUNT: ${{ steps.changelog.outputs.commit_count }}
  run: |
    printf 'previous_tag=%s\n' "$PREVIOUS_TAG"
    printf 'commit_count=%s\n' "$COMMIT_COUNT"
    cat "$BODY_FILE"
```

### 生成 Release 正文

```yaml
- name: 生成 Release 正文
  id: release
  uses: dtapps/release-changelog-action@main
  with:
    mode: release
    version: ${{ github.ref_name }}
    artifact_dir: dist
    artifact_layout: single
    changelog_limit: 50
    fetch_tags: false

- name: 上传正文附件
  uses: actions/upload-artifact@v4
  with:
    name: release-body
    path: ${{ steps.release.outputs.body_file }}
```

### 多组件产物

```yaml
- name: 生成多组件 Release 正文
  uses: dtapps/release-changelog-action@main
  with:
    mode: release
    version: v1.2.3
    artifact_dir: dist
    artifact_layout: triplet
```

文件名第一段作为组件名，例如 `backend-linux-amd64.tar.gz`、`frontend-windows-amd64.exe.zip`。

## 版本与产物规则

- 版本号可省略 `v` 前缀，输出统一使用小写 `v`。
- 支持正式版、`vYYYYMMDDHHmmss` 时间戳版本和 `rc`、`beta`、`alpha`、`nightly` 预发布版本。
- `vYYYYMMDDHHmmss`（如 `v20261202164234`）按正式版处理，并按 14 位时间戳数值参与基准 Tag 选择；可与历史三段版本共存。
- `version` 必须是具体版本号，不会自动推导 nightly 日期。
- 更新内容优先使用同渠道的上一个 Tag；找不到同渠道基准时，预发布版本按渠道阶梯回退，依次尝试更低的预发布渠道，再兜底更早的 `nightly`，最后回退正式版（`rc` → `beta` → `alpha` → `nightly` → 正式版，`nightly` → `rc` → `beta` → `alpha` → 正式版），同级取版本最大。正式版没有更早正式版时兜底到更早的 `nightly`。同核心 `nightly` 比同核心 `rc` / `beta` / `alpha` 更新，不能作为它们的基准。
- `release` 模式支持 `.pkg.tar.zst`、`.exe.zip`、`.tar.gz`、`.AppImage`、`.deb`、`.rpm`、`.apk`、`.ipk`、`.fpk`、`.zip`、`.exe`。
- 产物目录存在 `SHA256SUMS` 时，正文会追加校验命令。
- 没有可识别产物时，`release` 模式失败；`changelog` 模式不需要产物目录。

## 排障

### 提示版本号非法

检查 `version` 是否为 `vX.Y.Z`、`vYYYYMMDDHHmmss` 或受支持的预发布版本。不要传入裸 `nightly`，应传入类似 `v1.2.3-nightly.20261128` 的具体版本；时间戳版本必须是 14 位数字，例如 `v20261202164234`。

### 提示找不到更早基准

仓库存在其它有效版本 Tag，但没有早于当前版本的可用基准（同渠道、更低预发布渠道、正式版和 nightly 都已尝试）。检查 Tag 是否完整、版本格式是否受支持，并确认当前版本是否应当发布。浅克隆场景保持 `fetch_history: true`。

### 提示没有可发布产物

检查 `artifact_dir` 路径和文件扩展名。相对路径基于 `workspace`，默认读取 `dist`。

### 更新内容不完整

使用 `actions/checkout@v4` 并设置 `fetch-depth: 0`。确认 `fetch_tags` 和 `fetch_history` 未被禁用，并检查 Git 凭据和远端访问。

### 无法写入步骤输出

确认运行环境提供 `GITHUB_OUTPUT`。本地运行时需要显式设置该变量为输出文件路径。

### 403 Forbidden

检查 Workflow 或 Job 的 `permissions: contents: read`，并确认 Token 可以访问目标仓库。私有仓库拉取 Tag 还需要有效的检出凭据。
