# parse-prefix 模式示例

解析带名称前缀的子项目版本号（monorepo / 子项目场景），输入为「名称-版本」形式（如 `lib-v1.2.3`）。除支持前缀外，逻辑与输出规则和 `parse` 一致；`version` 为空直接报错，不会生成时间戳或 `nightly`。

## 解析子项目正式版 / 预发布版本

```yaml
- name: 解析子项目版本号
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: parse-prefix
    version: lib-v1.2.3
    fetch_tags: false
  exports:
    tag: INTERIOR_VERSION
    name: INTERIOR_NAME
    version: INTERIOR_VERSION_BARE
    prerelease: INTERIOR_PRERELEASE
    version_base: INTERIOR_VERSION_BASE
    version_pkg: INTERIOR_VERSION_PKG
```

| 输入             | tag 输出              | version 输出 | name 输出 |
|------------------|-----------------------|--------------|-----------|
| `lib-v1.2.3`     | `lib-v1.2.3`          | `1.2.3`      | `lib`     |
| `lib-1.2.3`      | `lib-v1.2.3`（补 v）  | `1.2.3`      | `lib`     |
| `lib-1.2.3-rc.1` | `lib-v1.2.3-rc.1`     | `1.2.3-rc.1` | `lib`     |
| `my-app-v1.2.3`  | `my-app-v1.2.3`       | `1.2.3`      | `my-app`  |

`tag` 保留完整前缀 Tag；`version` / `version_base` / `version_pkg` 只含版本部分（去掉名称与 `v` 前缀）。

## 推导子项目 nightly

```yaml
- name: 解析子项目 nightly
  image: docker.cnb.cool/dtapp/plugins/release-version:latest
  settings:
    mode: parse-prefix
    version: lib-nightly
    fetch_tags: true
  exports:
    tag: NIGHTLY_TAG
    name: NIGHTLY_NAME
    nightly_base: NIGHTLY_BASE
```

- 基版本只从同前缀（`lib-vX.Y.Z`）的 Tag 中查找：仓库同时有 `lib-v1.2.3` 和 `app-v5.0.0` 时，推导出的基版本是 `1.2.4`，不受 `app-v5.0.0` 影响。
- `lib-nightly.20261127` 可指定日期；`nightly_base_version` 仍传裸版本 `X.Y.Z`，与前缀无关。
- 仓库最近 `lib-v1.2.9` 输出 `lib-v1.2.10-nightly.20261127`。

## 输出

在 `parse` 模式全部输出的基础上增加：

| 输出   | 说明                                   |
|--------|----------------------------------------|
| `name` | 名称前缀，例如 `lib-v1.2.3` 输出 `lib` |

## 注意事项

- 输入必须能拆成「名称-版本」两部分：版本部分为 `[vV]X.Y.Z` 或 `X.Y.Z`（至少两段数字），可带 `-rc.1` / `+build` 等后缀。
- 名称只允许字母、数字以及 `.`、`_`、`+`、`-`。
- 后续校验使用 `parse-prefix` 输出的完整 Tag（`lib-v1.2.3`），搭配 `validate-prefix` 模式。
