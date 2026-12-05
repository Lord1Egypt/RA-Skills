---

name: github-release-announce-action-use

slug: github-release-announce-action-use

displayName: GitHub Release 公告发布 Action 使用

version: '1.0.2'

summary: 配置、发布和排障 GitHub Release Announce Action。

license: MIT

description: "帮助用户在 GitHub Actions 中直接配置 dtapps/release-announce-action，把 release-changelog 生成的发布内容按标题幂等发布到 Issue 或 Discussions。适用于 mode 选择、标题模板、标签与讨论分类配置、权限声明及重复公告排障。"

---

# GitHub Release Announce Action 使用

## 适用范围

帮助终端用户在已有 GitHub 项目中直接使用 Action：

`dtapps/release-announce-action@main`

只处理 Action 配置和使用，不涉及源码构建或插件开发。生产环境建议将 `@main` 替换为已验证的版本 Tag 或 commit SHA。

## Go 库引用

本 skill 只覆盖 Action 的配置与使用。如果需要在自有 Go 项目中直接调用发布逻辑，改用 `github.com/dtapps/release-announce-action/pkg/announce` 的 `announce.Run`；参数与 Action 的 `mode` / `version` / `previous_tag` / `body_file` / `title` / `labels` / `category` / `category_id` 一一对应，详见 README 的「作为 Go 库使用」。

## 配置前确认

- 确认发布目标是 Issue 还是 Discussions。
- 确认正文已由 `dtapps/release-changelog-action` 的 `issue` 或 `discussions` 模式生成。
- 确认 `title` 模板包含 `{{VERSION}}`，否则不同版本会命中同一条公告。
- 发布到 Discussions 时，确认仓库已开启 Discussions，并选定分类。

## 权限

Issue 模式：

```yaml
permissions:
  contents: read
  issues: write
```

Discussions 模式：

```yaml
permissions:
  contents: read
  discussions: write
```

默认使用平台注入的 `${{ github.token }}`，不要写进 YAML 或日志。默认 Token 读不到 Discussions 时，可通过 Secret 传入具备 `Discussions: Read and write` 权限的 PAT。

## 参数

| 参数            | 默认值                         | 说明                                                                           |
|-----------------|--------------------------------|--------------------------------------------------------------------------------|
| `mode`          | 必填                           | `issue` / `discussions`                                                        |
| `token`         | `${{ github.token }}`          | 具有 Issue 或 Discussions 写权限的 Token                                       |
| `version`       | 必填                           | 本次发布版本号，通常取 release-changelog 的 `version` 输出                     |
| `previous_tag`  | 空                             | 上一个对比 tag，通常取 `previous_tag` 输出                                     |
| `body_file`     | `release_body.md`              | 公告正文文件，通常取 `body_file` 输出                                          |
| `title`         | `[发版公告] {{VERSION}}`       | 标题模板，决定唯一性                                                           |
| `labels`        | `发版公告`                     | `issue` 模式创建时的标签，逗号分隔                                             |
| `category`      | `General`                      | `discussions` 模式的讨论分类名                                                 |
| `category_id`   | 空                             | `discussions` 模式的分类 node id，填了跳过分类查询                             |
| `skip_versions` | 空                             | 逗号分隔的版本跳过正则；版本命中任一则跳过公告（正常退出不报错），如 `nightly` |
| `config_file`   | `.github/release-announce.yml` | YAML 配置文件路径                                                              |

`title` 支持 `{{VERSION}}`、`{{PREVIOUS_TAG}}`、`{{REPOSLUG}}` 三个占位符；这是插件模板语法，不是 Actions 表达式。

## 配置文件

可选使用 YAML 配置文件（默认 `.github/release-announce.yml`，可用 `config_file` 指定）：

- 全局配置直接写在顶层；`issue` / `discussions` 下按模式细分，覆盖全局同名参数。
- 优先级：with 参数 > 对应 mode 细分配置 > 全局配置 > 内置默认值。
- 可配置项：`body_file`、`title`、`labels`、`category`、`category_id`、`skip_versions`。
- 显式指定的文件不存在会报错；默认路径不存在则忽略。
- 未知字段会报错；执行日志会标注每个参数的实际来源。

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
  uses: dtapps/release-announce-action@v1
  with:
    mode: issue
    version: ${{ steps.changelog.outputs.version }}
    body_file: ${{ steps.changelog.outputs.body_file }}
    skip_versions: nightly
```

也可以用锚定写法精确控制，如 `^v\d+-rc\.` 只跳过 rc 版本，或 `nightly|.*-beta\..*` 组合多个条件。

## 输出

执行前会把解析后的输入参数打印到标准错误输出（Token 已脱敏为 `******`，每个参数标注来源）；发布结果写入 `GITHUB_OUTPUT`：

| 输出     | 说明                                                                 |
|----------|----------------------------------------------------------------------|
| `number` | 本次创建或更新的 Issue / Discussion 编号                             |
| `action` | `created`、`updated` 或 `skipped`（版本命中 `skip_versions` 时跳过） |
| `url`    | 本次创建或更新的公告地址                                             |

## 配置示例

### 发布到 Issue

```yaml
- name: 生成发版公告正文
  id: changelog
  uses: dtapps/release-changelog-action@v1
  with:
    mode: issue
    version: ${{ github.ref_name }}
    out_file: announcement_body.md

- name: 发布发版公告
  id: announce
  uses: dtapps/release-announce-action@main
  with:
    mode: issue
    version: ${{ steps.changelog.outputs.version }}
    previous_tag: ${{ steps.changelog.outputs.previous_tag }}
    body_file: ${{ steps.changelog.outputs.body_file }}
```

### 发布到 Discussions

```yaml
- name: 生成发版公告正文
  id: changelog
  uses: dtapps/release-changelog-action@v1
  with:
    mode: discussions
    version: ${{ github.ref_name }}
    out_file: announcement_body.md

- name: 发布发版公告
  id: announce
  uses: dtapps/release-announce-action@main
  with:
    mode: discussions
    version: ${{ steps.changelog.outputs.version }}
    previous_tag: ${{ steps.changelog.outputs.previous_tag }}
    body_file: ${{ steps.changelog.outputs.body_file }}
    category: General
```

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
