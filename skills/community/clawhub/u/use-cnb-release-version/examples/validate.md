# validate 模式示例

校验具体版本号与 Git Tag：检查重复 Tag、正式版新旧关系，并输出提交信息。`version` 必须是 `parse` 已展开的具体 Tag，不接受裸 `nightly`；需要可访问的 Git 仓库。

## 校验正式版

```yaml
- name: 校验版本号与 Tag
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: validate
    version: ${INTERIOR_VERSION}
    fetch_tags: true
  exports:
    validated: VERSION_VALIDATED
    latest_stable: LATEST_STABLE
```

- 同名正式版 / `rc` / `beta` / `alpha` Tag 已存在时失败，避免重复发布。
- 正式版按 major / minor / patch 数值比较；比已有正式版旧时失败。
- 预发布版本跳过正式版新旧比较，例如已有 `v2.0.0` 时仍可发布 `v1.0.0-rc.1`。

## 校验 nightly（允许同日重跑覆盖）

```yaml
- name: 校验 nightly
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: validate
    version: ${NIGHTLY_TAG}
    fetch_tags: true
    allow_existing_nightly: true
```

`allow_existing_nightly: true` 仅用于需要覆盖同日 nightly Tag 的发布流程；插件本身不会删除或重建 Release/Tag，覆盖动作由后续发布步骤负责。

## 离线校验

```yaml
- name: 离线校验
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: validate
    version: v1.2.4
    fetch_tags: false
```

没有远端或离线时设置 `fetch_tags: false`；本地 Tag 不完整时校验结果可能不完整。

## 输出

仅在校验通过时输出：

| 输出            | 说明                                                |
|-----------------|-----------------------------------------------------|
| `validated`     | 固定为 `true`                                       |
| `tag`           | 归一化后的 Tag                                      |
| `prerelease`    | `true` / `false`                                    |
| `tag_exists`    | 同名 Tag 是否存在；允许覆盖的 nightly 场景为 `true` |
| `latest_stable` | 数值最大的严格正式版 Tag；没有时为 `""`             |
| `tag_commit`    | 同名 Tag 指向的完整提交 SHA；Tag 不存在时为 `""`    |
| `head_commit`   | 当前 `HEAD` 的完整提交 SHA                          |

## 注意事项

- `fetch_tags` 是尽力执行，失败只告警，继续使用本地 Tag。
- 校验通过后把 `tag` 输出交给后续发布步骤；校验失败以非零退出码结束。
