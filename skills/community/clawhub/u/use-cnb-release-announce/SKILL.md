---

name: use-cnb-release-announce

slug: use-cnb-release-announce

displayName: CNB 发版公告插件使用

version: '1.2.0'

summary: "在 CNB 流水线中把 Release 更新内容发布到 Issue，并按需追加触发 NPC 的评论，也可按保留天数关闭过期公告。"

license: MIT

description: "帮助用户在 CNB 项目的 .cnb.yml 中配置 release-announce 插件，把 release-changelog 的 issue 模式输出发布成发版公告，按标题幂等创建或更新，并可选追加 @ NPC 的评论；也可用 close_issue 模式按保留天数关闭过期的发版公告。适用于参数配置、标题与占位符设计、NPC 角色联动、幂等核对、过期公告清理和失败排障。"

---

# 使用 CNB Release Announce

## 模板标识

本 SKILL 对应的配置模板名为：**CNB 发版公告插件使用（use-cnb-release-announce）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

帮助终端用户在已有 CNB 项目中直接使用官方插件：

`docker.cnb.cool/dtapp/plugins/release-announce:latest`

插件有两种运行模式：

- `issue`（默认，`mode` 可省略）：把 release-changelog 的 issue 模式输出发布成发版公告。
- `close_issue`：按保留天数关闭过期的发版公告。

只处理插件配置和使用，不涉及源码构建或插件开发。

## 配置前确认

- 确认运行模式：发布公告用 `issue`（默认），清理过期公告用 `close_issue`。
- 确认目标 CNB 仓库，以及公告 Issue 使用的标题模板。
- 确认公告正文来源：通常先用 `release-changelog` 的 `issue` 模式生成正文。
- 确认是否需要评论；默认关闭，只有用户明确要求时才设 `comment: true`。
- 如果要触发 NPC，确认 `.cnb/settings.yml` 的 `npc.roles` 里存在 `npc_name` 对应的角色。
- 用 `close_issue` 清理时，确认保留天数 `days`，以及 `title` 与发布公告时用的一致。

## 权限

- CNB 仓库角色需要管理员及以上。
- 平台自动注入的 `CNB_TOKEN` 在 `web_trigger` / `api_trigger` 等可信事件下默认带 `repo-issue:rw`。
- 若使用自定义令牌，需要补齐 Issue 读写与标签读写权限。
- `close_issue` 模式只关闭 Issue，需要 Issue 写权限，不需要标签权限。
- 不要把令牌写进 YAML 或日志。

## 参数

| 参数            | 默认值                                                                            | 说明                                                                               |
|-----------------|-----------------------------------------------------------------------------------|------------------------------------------------------------------------------------|
| `mode`          | `issue`                                                                           | 运行模式：`issue` 发布公告，`close_issue` 关闭过期公告；只能通过 CI settings 传入  |
| `version`       | 空                                                                                | `issue` 模式必填，发布版本号                                                       |
| `previous_tag`  | 空                                                                                | 上一个对比 tag，可为空                                                             |
| `body_file`     | `release_body.md`                                                                 | `issue` 模式使用的公告正文文件                                                     |
| `title`         | `[发版公告] {{VERSION}}`                                                          | 标题模板，决定唯一性；`close_issue` 模式按它识别公告                               |
| `labels`        | `发版公告`                                                                        | 逗号分隔的标签名，不存在时自动创建                                                 |
| `comment`       | `false`                                                                           | 是否追加评论                                                                       |
| `comment_text`  | `@{{REPOSLUG}}({{NPC_NAME}}) 请对比标签 {{PREVIOUS_TAG}} 和 {{VERSION}} 的差异。` | 评论模板                                                                           |
| `npc_name`      | `发版日志助手`                                                                    | 评论里 @ 的 NPC 角色名                                                             |
| `skip_versions` | 空                                                                                | 逗号分隔的版本跳过正则；版本命中任一则跳过公告（正常退出不报错），如 `nightly`     |
| `days`          | `30`                                                                              | `close_issue` 模式的保留天数：创建时间超过它的 open 公告会被关闭，`0` 表示全部关闭 |
| `config_file`   | `.cnb/release-announce.yml`                                                       | 配置文件路径，仅支持 `.yml` / `.yaml`；未传时探测默认路径                          |

## 占位符

标题与评论模板都支持：

- `{{VERSION}}`：本次发布版本号
- `{{PREVIOUS_TAG}}`：上一个对比 tag；评论里为空时替换成「（首个版本，无对比基准）」
- `{{REPOSLUG}}`：插件仓库标识，默认从构建信息推导为 `dtapp/plugins/release-announce`，可用 `PLUGIN_NPC_REPO_SLUG` 覆盖；发版日志助手 NPC 定义在这里，@ 导入角色必须用它
- `{{CURRENT_REPO}}`：当前流水线仓库标识（`CNB_REPO_SLUG`），如 `dtapp/certflow`
- `{{NPC_NAME}}`：`npc_name` 配置的角色名

## 配置文件

配置文件不是必须的，默认按顺序探测 `.cnb/release-announce.yml`、`.cnb/release-announce.yaml`，也可用 `config_file` 指定（只支持 `.yml` / `.yaml`）：

- 可配置项：`body_file`、`title`、`labels`、`comment`、`comment_text`、`npc_name`、`skip_versions`、`days`。
- 顶层键是全局配置；`issue` 段是发布公告的细化配置，`close_issue` 段是关闭过期公告的细化配置，都优先于全局。
- 模式段只能写该模式用到的键：`issue` 段支持 `body_file`、`title`、`labels`、`comment`、`comment_text`、`npc_name`、`skip_versions`；`close_issue` 段只支持 `title`、`days`，写别的键会报错。
- `mode` 只能通过 CI settings 传入，写进配置文件会报未知字段。
- 优先级：CI settings > 配置文件当前模式段 > 配置文件全局 > 内置默认值。
- 文件不存在不报错（配置文件不是必须的）；文件存在但解析失败（含未知字段）才报错。
- 执行日志会标注每个参数的实际来源，未读取到配置文件时显示 `(未使用)`。

## 配置示例

按使用场景拆分的完整流水线配置见 [examples/](examples/) 目录：

- [examples/basic.md](examples/basic.md)：基础发布，只发布公告不评论；自定义标题与标签、输出与幂等行为
- [examples/with-changelog.md](examples/with-changelog.md)：与 release-changelog 串联，取上游输出；按渠道分标题、nightly 渠道跳过
- [examples/npc-comment.md](examples/npc-comment.md)：NPC 评论，npc.imports 导入角色、自定义评论模板、纯文本评论与幂等
- [examples/skip-versions.md](examples/skip-versions.md)：skip_versions 正则跳过 nightly / beta，与渠道 `if` 判断的取舍
- [examples/config-file.md](examples/config-file.md)：配置文件两层结构（全局 + 模式段）、显式指定与覆盖示例
- [examples/close-issue.md](examples/close-issue.md)：close_issue 模式按保留天数关闭过期公告；识别规则、定时清理与排障

使用方式：将示例中的 stage 合并到项目 `.cnb.yml` 现有事件的 `stages` 中，不要覆盖其他阶段。

## 清理过期公告

发版公告会随版本累积。`mode: close_issue` 关闭创建时间超过 `days` 天的发版公告，只需要 `mode` 和 `days`，不需要 `version` 和 `body_file`，适合单独放进定时流水线：

```yaml
- name: 关闭过期发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    mode: close_issue
    days: 30
  exports:
    closed_count: CLOSED_COUNT
    closed_issues: CLOSED_ISSUES
```

- **识别规则**：只处理 open 状态、且标题与 `title` 模板匹配的 Issue。模板含占位符时取第一个占位符之前的固定文本作为前缀（`[发版公告] {{VERSION}}` 的前缀是 `[发版公告]`），标题以它开头的都算发版公告；模板不含占位符时要求标题完全一致。其它 Issue 不会被关闭。
- **过期规则**：按 Issue 创建时间计算，早于「当前时间减 `days` 天」即关闭；`days: 0` 表示关闭全部 open 公告。
- **`title` 模板必须以固定文本开头**：以占位符开头的模板无法可靠识别公告，会直接报错。
- **关闭不是删除**：CNB 开放 API 不支持删除 Issue，过期公告只是被关闭，仍可重新打开；`issue` 模式按标题匹配时仍会命中已关闭的公告并更新，不会重复新建。
- **失败处理**：单条关闭失败不中断其余公告，结束后汇总失败并非零退出；创建时间无法识别的 Issue 跳过并告警。
- 修改过 `title` 模板时，前缀不同的历史公告不会被识别，也就不会被清理。

完整配置与排障见 [examples/close-issue.md](examples/close-issue.md)。

## 唯一性与幂等

- 以渲染后的标题为唯一键，在 open 与 closed 两种状态下精确匹配。
- 已存在时更新全部同标题公告，`issue_action=updated`；不存在时创建，`issue_action=created`。
- 已关闭的同标题公告也会更新，不会因为关闭过就再建一条。
- 修改 `title` 模板会改变唯一键，历史公告不会自动迁移。
- 评论以首行为幂等标记：公告下已有相同首行的评论时跳过。

## NPC 评论

开启 `comment: true` 后，公告发布完成会追加一条评论，默认内容 @ **插件仓库**的发版日志助手 NPC（角色定义在插件仓库的 `.cnb/settings.yml`，默认 `dtapp/plugins/release-announce`，从构建信息自动推导，fork 后无需改动，也可用 `PLUGIN_NPC_REPO_SLUG` 覆盖）。

使用方仓库需要通过 `npc.imports` 导入该角色，`@插件仓库(角色名)` 才能触发；`{{REPOSLUG}}` 始终是插件仓库（角色所在仓库），`{{CURRENT_REPO}}` 才是当前流水线仓库。若想 @ 使用方仓库自己定义的角色，把 `comment_text` 里的 `{{REPOSLUG}}` 换成 `{{CURRENT_REPO}}`；不触发 NPC 时可改成不带 `@` 的纯文本。

评论模板、角色导入与纯文本评论的完整配置见 [examples/npc-comment.md](examples/npc-comment.md)。

## 排障

### 403 Forbidden

检查仓库角色和令牌权限。平台注入的 `CNB_TOKEN` 在可信事件下默认带 `repo-issue:rw`；自定义令牌需要补齐 Issue 与标签权限。

### 只更新了旧公告

标题相同即视为同一条公告。需要按版本区分时，确认 `title` 模板包含 `{{VERSION}}`。

### 评论没有触发 NPC

检查 `comment` 是否为 `true`、使用方仓库是否通过 `npc.imports` 导入了插件仓库（默认评论 @ 插件仓库的「发版日志助手」）、评论首行是否已存在（幂等跳过）、仓库是否启用 NPC。

### 标签创建失败

公告仍会不带标签创建，日志会告警。需要标签时补齐标签写权限，或手动创建同名标签。

### 清理过期公告没有关闭任何 Issue

检查 `mode` 是否为 `close_issue`、`days` 是否小于公告已存在的天数、`title` 是否与发布公告时一致（只认当前模板的固定前缀），以及日志里的「发现 N 个过期公告」和创建时间无法识别的告警。

### 报错：title 模板必须以固定文本开头

`close_issue` 模式靠 `title` 模板第一个占位符之前的固定文本识别公告。模板以占位符开头时无法识别，改成带固定前缀的写法即可，如 `[发版公告] {{VERSION}}`。
