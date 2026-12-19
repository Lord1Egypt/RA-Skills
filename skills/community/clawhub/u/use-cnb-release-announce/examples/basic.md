# 基础发布示例

最小可用配置：只发布公告 Issue，不追加评论。参数说明与全部占位符见 [SKILL.md](../SKILL.md)。

`mode` 不传时默认是 `issue`（发布公告）；按保留天数关闭过期公告见 [close-issue.md](close-issue.md)。

## 前置条件

- `version` 必填（`issue` 模式）：通常取 `release-version` 的 `tag` 输出或 `release-changelog` 的 `version` 输出。
- `body_file` 指向的正文文件需要提前生成；通常由 `release-changelog` 的 `issue` 模式产出（见 [with-changelog.md](with-changelog.md)）。

## 只发布公告，不评论

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${PREVIOUS_TAG}
    body_file: announcement_body.md
    comment: false
  exports:
    issue_number: ANNOUNCEMENT_ISSUE_NUMBER
    issue_action: ANNOUNCEMENT_ISSUE_ACTION
```

- `comment: false` 是默认值，可省略；省略后无评论相关输出。
- `previous_tag` 可为空：为空时评论占位符替换为「（首个版本，无对比基准）」，公告本身不受影响。

## 自定义标题与标签

标题模板决定 Issue 唯一性：同标题视为同一条公告，存在就更新。需要按版本各建一条公告时，把 `{{VERSION}}` 写进标题。

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    body_file: announcement_body.md
    title: '发版公告 / {{VERSION}} / {{REPOSLUG}}'
    labels: 发版公告,release
```

- `labels` 为逗号分隔，标签不存在时自动创建；创建失败时公告仍会发布，仅告警。
- 修改 `title` 模板会改变唯一键：新版本按新标题新建公告，历史公告不会自动迁移。

## 输出

`issue` 模式的输出：

| 输出            | 说明                                       |
|-----------------|--------------------------------------------|
| `issue_number`  | 本次创建或更新的公告 Issue 编号             |
| `issue_action`  | `created`（新建）或 `updated`（更新已有）   |
| `comment_status`| `posted` / `skipped` / `disabled`；未开启评论时为 `disabled` |

`close_issue` 模式输出 `closed_count` 和 `closed_issues`，见 [close-issue.md](close-issue.md)。

## 幂等行为

- 以渲染后的标题为唯一键，在 open 与 closed 两种状态下精确匹配。
- 已存在时更新全部同标题公告（`issue_action=updated`，`issue_number` 取编号最小的一条）；不存在时创建。
- 已关闭的同标题公告也会更新，不会因为关闭过就再建一条。
