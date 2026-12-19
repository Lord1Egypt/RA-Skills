---

name: github-release-announce-action-use

slug: github-release-announce-action-use

displayName: GitHub Release 公告发布 Action 使用

version: '1.3.0'

summary: 配置、发布、清理和排障 GitHub Release Announce Action。

license: MIT

description: "帮助用户在 GitHub Actions 中直接配置 dtapps/release-announce-action，把 release-changelog 生成的发布内容按标题幂等发布到 Issue 或 Discussions，并可用 close_issue / close_discussions / delete_issue / delete_discussions 模式按保留天数关闭或删除过期公告。适用于 mode 选择、标题模板、标签与讨论分类配置、权限声明、过期公告清理及重复公告排障。"

---

# GitHub Release Announce Action 使用

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub Release 公告发布 Action 使用（github-release-announce-action-use）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

帮助终端用户在已有 GitHub 项目中直接使用 Action：

`dtapps/release-announce-action@main`

只处理 Action 配置和使用，不涉及源码构建或插件开发。生产环境建议将 `@main` 替换为已验证的版本 Tag 或 commit SHA。

## Go 库引用

本 skill 只覆盖 Action 的配置与使用。如果需要在自有 Go 项目中直接调用发布逻辑，改用 `github.com/dtapps/release-announce-action/pkg/announce` 的 `announce.Run`；参数与 Action 的 `mode` / `version` / `previous_tag` / `body_file` / `title` / `labels` / `category` / `category_id` 一一对应，清理过期公告用 `Mode: announce.ModeCloseIssue` / `ModeCloseDiscussions`（关闭）或 `ModeDeleteIssue` / `ModeDeleteDiscussions`（删除）加 `Days`，详见 README 的「作为 Go 库使用」。

## 配置前确认

- 确认运行模式：发布公告用 `issue` / `discussions`，清理过期公告用 `close_issue` / `close_discussions`（关闭）或 `delete_issue` / `delete_discussions`（删除，不可恢复）。
- 确认正文已由 `dtapps/release-changelog-action` 的 `issue` 或 `discussions` 模式生成（清理模式不需要正文）。
- 确认 `title` 模板包含 `{{VERSION}}`，否则不同版本会命中同一条公告。
- 发布到 Discussions 时，确认仓库已开启 Discussions，并选定分类。
- 清理过期公告时，确认清理目标（Issue 或 Discussions）、保留天数 `days`，以及 `title` 与发布公告时用的一致；使用删除模式前提醒用户删除不可恢复，建议先用较大的 `days` 或先用关闭模式确认范围。

## 权限

Issue 模式（含 `close_issue` / `delete_issue`）：

```yaml
permissions:
  contents: read
  issues: write
```

Discussions 模式（含 `close_discussions` / `delete_discussions`）：

```yaml
permissions:
  contents: read
  discussions: write
```

默认使用平台注入的 `${{ github.token }}`，不要写进 YAML 或日志。默认 Token 读不到 Discussions 时，可通过 Secret 传入具备 `Discussions: Read and write` 权限的 PAT。

## 参数

| 参数            | 默认值                                                                    | 说明                                                                                                                                             |
|-----------------|---------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| `mode`          | 必填                                                                      | 运行模式：`issue` / `discussions` 发布公告；`close_issue` / `close_discussions` 关闭过期公告；`delete_issue` / `delete_discussions` 删除过期公告 |
| `token`         | `${{ github.token }}`                                                     | 具有 Issue 或 Discussions 写权限的 Token                                                                                                         |
| `cli_version`   | `latest`                                                                  | 要执行的 CLI 版本（Release tag，如 `v1.2.3`），`latest` 为最新正式版                                                                             |
| `version`       | 发布模式必填                                                              | 本次发布版本号，通常取 release-changelog 的 `version` 输出                                                                                       |
| `previous_tag`  | 空                                                                        | 上一个对比 tag，通常取 `previous_tag` 输出                                                                                                       |
| `body_file`     | `release_body.md`                                                         | 公告正文文件，通常取 `body_file` 输出                                                                                                            |
| `title`         | `[发版公告] {{VERSION}}`                                                  | 标题模板，决定唯一性；清理模式按它识别公告                                                                                                       |
| `labels`        | `发版公告`                                                                | `issue` 模式创建时的标签，逗号分隔                                                                                                               |
| `category`      | `General`                                                                 | `discussions` 模式的讨论分类名                                                                                                                   |
| `category_id`   | 空                                                                        | `discussions` 模式的分类 node id，填了跳过分类查询                                                                                               |
| `skip_versions` | 空                                                                        | 逗号分隔的版本跳过正则；版本命中任一则跳过公告（正常退出不报错），如 `nightly`                                                                   |
| `days`          | `30`                                                                      | 清理模式的保留天数：创建时间超过它的 open 公告会被关闭或删除，`0` 表示全部处理                                                                   |
| `config_file`   | 依次尝试 `.github/release-announce.yml` / `.github/release-announce.yaml` | YAML 配置文件路径，只支持 `.yml` / `.yaml`                                                                                                       |

`title` 支持 `{{VERSION}}`、`{{PREVIOUS_TAG}}`、`{{REPOSLUG}}` 三个占位符；这是插件模板语法，不是 Actions 表达式。

## 配置文件

可选使用 YAML 配置文件（只支持 `.yml` / `.yaml`；不传 `config_file` 时依次尝试 `.github/release-announce.yml`、`.github/release-announce.yaml`，也可用 `config_file` 指定）：

- 全局配置直接写在顶层；`issue` / `discussions` / `close_issue` / `close_discussions` / `delete_issue` / `delete_discussions` 下按模式细分，覆盖全局同名参数。
- 优先级：with 参数 > 配置文件当前模式段 > 配置文件全局 > 内置默认值。
- `mode` 只能通过 with 参数传入，写进配置文件会报未知字段。
- 可配置项：`body_file`、`title`、`labels`、`category`、`category_id`、`skip_versions`、`days`。
- 模式段只能写该模式用到的键：`issue` 段支持 `body_file`、`title`、`labels`、`skip_versions`；`discussions` 段支持 `body_file`、`title`、`category`、`category_id`、`skip_versions`；四个清理段（`close_issue` / `close_discussions` / `delete_issue` / `delete_discussions`）只支持 `title`、`days`，写别的键会报错。
- 配置文件不是必需的：文件不存在（默认路径或显式指定）时直接忽略、不报错。
- 文件存在但解析失败（含未知字段、模式段缩进错误）会报错；执行日志会标注每个参数的实际来源，`config_file` 未读取到时显示 `(未使用)` 或 `<路径>(未找到)`。

## 唯一性与幂等

- 以渲染后的标题为唯一键，精确匹配。
- Issue 在 open / closed 两种状态下列出，排除 Pull Request；Discussion 分页列出全部讨论。
- 命中一条或多条时更新全部命中项，`action=updated`，`number` 取编号最小的一条。
- 没有命中时创建，`action=created`。
- 修改 `title` 模板会改变唯一键，新版本会新建公告，历史公告不会自动迁移。
- `skip_versions` 是逗号分隔的正则，版本命中任一则跳过公告（`action=skipped`，正常退出，不报错）。子串匹配不锚定首尾，`nightly` 即可命中 `v20261205000000-nightly.v1.2.0` 这类时间戳 nightly 版本。

## 版本过滤

`skip_versions` 典型场景是过滤 nightly（每天一个 tag），避免 Issue / Discussions 被刷成日报：

```yaml
- name: 发布发版公告
  uses: dtapps/release-announce-action@main
  with:
    mode: issue
    version: ${{ steps.changelog.outputs.version }}
    body_file: ${{ steps.changelog.outputs.body_file }}
    skip_versions: nightly
```

也可以用锚定写法精确控制，如 `^v\d+-rc\.` 只跳过 rc 版本，或 `nightly|.*-beta\..*` 组合多个条件。

## 清理过期公告

发版公告会随版本累积。`mode: close_issue` / `close_discussions` 关闭创建时间超过 `days` 天的发版公告，`mode: delete_issue` / `delete_discussions` 把它们直接删除；只需要 `mode` 和 `days`，不需要 `version` 和 `body_file`，适合单独放进定时流水线：

```yaml
- name: 清理过期发版公告
  uses: dtapps/release-announce-action@main
  with:
    mode: close_discussions
    days: 30
```

- **识别规则**：只处理 open 状态、且标题与 `title` 模板匹配的 Issue / Discussion。模板含占位符时取第一个占位符之前的固定文本作为前缀（`[发版公告] {{VERSION}}` 的前缀是 `[发版公告]`），标题以它开头的都算发版公告；模板不含占位符时要求标题完全一致。其它 Issue / Discussion 不会被关闭或删除。
- **过期规则**：按创建时间计算，早于「当前时间减 `days` 天」即被关闭或删除；`days: 0` 表示处理全部 open 公告。
- **`title` 模板必须以固定文本开头**：以占位符开头的模板无法可靠识别公告，会直接报错。
- **关闭不是删除**：关闭模式下过期公告只是被关闭，仍可重新打开；`issue` / `discussions` 模式按标题匹配时仍会命中已关闭的公告并更新，不会重复新建。
- **删除不可恢复**：删除模式下公告（Discussion 连同全部回复）被永久删除；GitHub 只在 GraphQL 提供删除接口，Action 内部已处理，使用方无需关心。
- **失败处理**：单条关闭 / 删除不中断其余公告，结束后汇总失败并非零退出；创建时间无法识别的公告跳过并告警。
- 修改过 `title` 模板时，前缀不同的历史公告不会被识别，也就不会被清理。

完整配置与排障见 [examples/close.md](examples/close.md)（关闭）和 [examples/delete.md](examples/delete.md)（删除）。

## 输出

执行前会把解析后的输入参数打印到标准错误输出（Token 已脱敏为 `******`，每个参数标注来源；只打印当前模式会用到的参数）；结果写入 `GITHUB_OUTPUT`：

| 输出              | 说明                                                                                               |
|-------------------|----------------------------------------------------------------------------------------------------|
| `number`          | `issue` / `discussions` 模式：本次创建或更新的 Issue / Discussion 编号                             |
| `action`          | `issue` / `discussions` 模式：`created`、`updated` 或 `skipped`（版本命中 `skip_versions` 时跳过） |
| `url`             | `issue` / `discussions` 模式：本次创建或更新的公告地址                                             |
| `closed_count`    | `close_issue` / `close_discussions` 模式：本次关闭的过期公告数量                                   |
| `closed_numbers`  | `close_issue` / `close_discussions` 模式：关闭的公告编号，逗号分隔、升序                           |
| `deleted_count`   | `delete_issue` / `delete_discussions` 模式：本次删除的过期公告数量                                 |
| `deleted_numbers` | `delete_issue` / `delete_discussions` 模式：删除的公告编号，逗号分隔、升序                         |

发布模式只写 `number` / `action` / `url`，关闭模式只写 `closed_count` / `closed_numbers`，删除模式只写 `deleted_count` / `deleted_numbers`，未写入的输出为空。

## 示例

按模式划分的完整 Workflow 示例见 `examples/` 目录：

- `examples/issue.md`：`mode: issue` 发布到 Issue，含自定义标题标签、skip_versions、配置文件、输出变量用法。
- `examples/discussions.md`：`mode: discussions` 发布到 Discussions，含 category_id、自定义 Token、skip_versions、配置文件用法。
- `examples/close.md`：`mode: close_issue` / `close_discussions` 按保留天数关闭过期公告，含定时清理、自定义标题模板与排障。
- `examples/delete.md`：`mode: delete_issue` / `delete_discussions` 按保留天数删除过期公告，含不可恢复提醒、定时删除与排障。

## 排障

### 403 Forbidden

检查 Workflow 或 Job 的 `permissions` 是否包含对应写权限；使用自定义令牌时确认令牌属于目标仓库且有 Issue / Discussions 权限。

### Discussions 返回 404

仓库没开启 Discussions，或令牌没有 Discussions 权限。先开启 Discussions，再确认令牌权限；仍失败时配置 `category_id` 跳过分类查询。

### 没有创建新公告，只更新了旧的

这是预期行为：标题相同即视为同一条公告。需要按版本区分时，确认 `title` 模板包含 `{{VERSION}}`。

### Labels 没有生效

GitHub 会忽略不存在的标签。先在仓库创建同名标签，或把 `labels` 改成已存在的标签。

### 正文为空或读取失败

确认 `body_file` 指向 release-changelog 已生成的文件，且路径相对 `GITHUB_WORKSPACE` 正确。

### 清理过期公告没有关闭 / 删除任何 Issue / Discussion

检查 `mode` 是否为 `close_issue` / `close_discussions` / `delete_issue` / `delete_discussions`、`days` 是否小于公告已存在的天数、`title` 是否与发布公告时一致（只认当前模板的固定前缀），以及日志里的「发现 N 个过期公告」和创建时间无法识别的告警。

### 报错：title 模板必须以固定文本开头

清理模式靠 `title` 模板第一个占位符之前的固定文本识别公告。模板以占位符开头时无法识别，改成带固定前缀的写法即可，如 `[发版公告] {{VERSION}}`。

### 关闭 / 删除失败

日志里每条失败的公告都带原因。多半是令牌权限不足：确认 `permissions` 包含 `issues: write` 或 `discussions: write`，自定义令牌具备对应目标的写权限。
