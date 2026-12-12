# 与 release-changelog 串联示例

先由 `release-changelog` 的 `issue` 模式生成「发布信息 + 变更内容」正文，再交给本插件发布成公告 Issue；`body_file` / `version` / `previous_tag` 都取上游输出，不在本插件重新生成。

## 标准串联

```yaml
- name: 生成发版公告正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: issue
    version: ${INTERIOR_VERSION}
    out_file: announcement_body.md
    fetch_tags: true
    fetch_history: true
  exports:
    body_file: ANNOUNCEMENT_BODY_FILE
    previous_tag: ANNOUNCEMENT_PREVIOUS_TAG

- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${ANNOUNCEMENT_PREVIOUS_TAG}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
  exports:
    issue_number: ANNOUNCEMENT_ISSUE_NUMBER
    issue_action: ANNOUNCEMENT_ISSUE_ACTION
    comment_status: ANNOUNCEMENT_COMMENT_STATUS
```

- `previous_tag` 取 `release-changelog` 的输出：首次发布时为空，公告正文与评论都会按「首个版本」处理。
- 两个阶段放同一 `stages` 列表中即可顺序执行；不需要额外的等待步骤。

## 按 channel 分标题（配合 release-version 输出)

版本门禁产出的 `version_type`（正式版/预发布）与 `channel`（stable/rc/beta/alpha/nightly）可直接拼进标题，让不同渠道的公告互不冲突：

```yaml
- name: 发布发版公告
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${ANNOUNCEMENT_PREVIOUS_TAG}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
    title: '[发版公告] {{VERSION}} · ${INTERIOR_VERSION_TYPE} · ${INTERIOR_CHANNEL}'
    labels: 发版公告,${INTERIOR_CHANNEL}
```

- `${INTERIOR_*}` 是 CNB 流水线变量（来自 `release-version` 的 exports），只在本插件 `settings` 的 YAML 展开层生效；`{{VERSION}}` 等双花括号是插件自己的模板语法，两者不要混写。

## nightly 渠道跳过公告

nightly 每天一个 tag，通常只发 Release 不发公告。可以用步骤级 `if`，也可以用 `skip_versions` 正则（见 [skip-versions.md](skip-versions.md)）。

```yaml
- name: 发布发版公告
  if: '[ "${INTERIOR_CHANNEL}" != "nightly" ]'
  image: docker.cnb.cool/dtapp/plugins/release-announce:latest
  settings:
    version: ${INTERIOR_VERSION}
    previous_tag: ${ANNOUNCEMENT_PREVIOUS_TAG}
    body_file: ${ANNOUNCEMENT_BODY_FILE}
```
