# NPC 评论示例

公告发布后在公告 Issue 下追加一条评论，评论里 @ NPC 角色让它整理用户友好的更新日志。评论默认关闭，只有明确开启才追加。

## 默认 NPC 评论

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${ANNOUNCEMENT_PREVIOUS_TAG}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
    comment: true
  exports:
    comment_status: ANNOUNCEMENT_COMMENT_STATUS
```

默认评论内容（`{{REPOSLUG}}` 是插件仓库，发版日志助手 NPC 定义在那里）：

```text
@dtapp/plugins/release-announce(发版日志助手) 请对比标签 v1.2.2 和 v1.2.3 的差异。
```

## 使用方仓库导入 NPC 角色

`@插件仓库(角色名)` 要能触发，使用方仓库必须通过 `npc.imports` 导入角色所在的插件仓库（`.cnb/settings.yml`）：

```yaml
npc:
  imports:
    list:
      - dtapp/plugins/release-announce # 发布公告插件，提供发版日志助手
```

## 自定义评论模板与角色名

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${ANNOUNCEMENT_PREVIOUS_TAG}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
    comment: true
    npc_name: 发版日志助手
    comment_text: '@{{REPOSLUG}}({{NPC_NAME}}) 请对比 {{PREVIOUS_TAG}} 到 {{VERSION}} 的变更并整理更新日志。'
```

- `comment_text` 支持全部占位符：`{{VERSION}}`、`{{PREVIOUS_TAG}}`、`{{REPOSLUG}}`、`{{CURRENT_REPO}}`、`{{NPC_NAME}}`。
- `{{REPOSLUG}}` 始终是插件仓库（角色所在仓库）；想 @ 使用方仓库自己定义的角色，换成 `{{CURRENT_REPO}}`。

## 不触发 NPC 的纯文本评论

把 `comment_text` 改成不带 `@` 的纯文本，评论照发但不调用任何 NPC：

```yaml
    comment: true
    comment_text: '本次发布 {{VERSION}}，对比基准 {{PREVIOUS_TAG}}。'
```

## 输出

| 输出             | 说明                                                             |
|------------------|------------------------------------------------------------------|
| `comment_status` | `posted`（已追加）/ `skipped`（幂等跳过）/ `disabled`（未开启）  |

## 评论幂等

评论以首行为幂等标记：公告下已有相同首行的评论时跳过（`comment_status=skipped`），不会重复追加。

## 排障：评论没有触发 NPC

按顺序检查：

1. `comment` 是否为 `true`；
2. 使用方仓库 `.cnb/settings.yml` 是否通过 `npc.imports` 导入了插件仓库（默认评论 @ 插件仓库的「发版日志助手」）；
3. 评论首行是否已存在（幂等跳过）；
4. 仓库是否启用 NPC。
