# validate-prefix 模式示例

校验带名称前缀的子项目版本号与 Git Tag，输入必须是「名称-版本」形式（如 `lib-v1.2.3`）。校验规则与 `validate` 一致，但重复 Tag 检测与正式版新旧比较只看同前缀 Tag；需要可访问的 Git 仓库。

## 校验子项目版本号

```yaml
- name: 校验子项目版本号
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: validate-prefix
    version: ${INTERIOR_VERSION}
    fetch_tags: true
  exports:
    validated: VERSION_VALIDATED
    name: INTERIOR_NAME
    latest_stable: LATEST_STABLE
```

- `lib-v9.9.9` 只与 `lib-vX.Y.Z` 比较，`app-v*` 等其他前缀的 Tag 不参与。
- 同前缀的同名正式版 / `rc` / `beta` / `alpha` Tag 已存在时失败；同前缀 nightly 已存在时只有 `allow_existing_nightly: true` 才通过。
- 正式版按 major / minor / patch 数值比较；比同前缀最近正式版旧时失败，预发布版本跳过该比较。

## 校验子项目 nightly（允许同日重跑覆盖）

```yaml
- name: 校验子项目 nightly
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: validate-prefix
    version: ${NIGHTLY_TAG}
    fetch_tags: true
    allow_existing_nightly: true
```

`allow_existing_nightly: true` 仅允许校验通过；插件不会删除或重建 Release/Tag，覆盖动作由后续发布步骤负责。

## 输出

仅在校验通过时输出：

| 输出            | 说明                                                |
|-----------------|-----------------------------------------------------|
| `validated`     | 固定为 `true`                                       |
| `tag`           | 归一化后的 Tag（保留完整前缀，如 `lib-v1.2.3`）     |
| `prerelease`    | `true` / `false`                                    |
| `tag_exists`    | 同名 Tag 是否存在；允许覆盖的 nightly 场景为 `true` |
| `latest_stable` | 同前缀中数值最大的严格正式版 Tag；没有时为 `""`     |
| `tag_commit`    | 同名 Tag 指向的完整提交 SHA；Tag 不存在时为 `""`    |
| `head_commit`   | 当前 `HEAD` 的完整提交 SHA                          |
| `name`          | 名称前缀，例如 `lib`                                |

## 注意事项

- `version` 为空直接报错，不会生成时间戳或 `nightly`。
- `latest_stable` 只统计同前缀的严格 `name-vX.Y.Z` Tag。
- 校验通过后把 `tag` 输出交给后续发布步骤；校验失败以非零退出码结束。
