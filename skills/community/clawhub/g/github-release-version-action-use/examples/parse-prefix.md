# parse-prefix 模式示例

`mode: parse-prefix`：按「名称-版本」形式（如 `lib-v1.2.3`）解析，用于子项目 / monorepo 场景。`version` 为空直接报错，不会生成时间戳或 nightly。nightly 推导只看同前缀 Tag。

## 解析并校验带前缀的子项目版本号

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0

- name: 解析子项目版本号
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse-prefix
    version: lib-nightly
    fetch_tags: true

- name: 校验子项目版本号与 Tag
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate-prefix
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
```

仓库同时有 `lib-v1.2.3` 和 `app-v5.0.0` 时，`lib-nightly` 推导出 `lib-v1.2.4-nightly.YYYYMMDD`，`name` 输出 `lib`；`app-v*` 等其他前缀 Tag 不参与。

## 显式前缀版本号

```yaml
- name: 解析子项目版本号
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse-prefix
    version: lib-1.2.3-rc.1
    fetch_tags: false
```

输出对照：

| 输入             | tag               | version      | name     |
|------------------|-------------------|--------------|----------|
| `lib-v1.2.3`     | `lib-v1.2.3`      | `1.2.3`      | `lib`    |
| `lib-1.2.3`      | `lib-v1.2.3`      | `1.2.3`      | `lib`    |
| `lib-1.2.3-rc.1` | `lib-v1.2.3-rc.1` | `1.2.3-rc.1` | `lib`    |
| `my-app-v1.2.3`  | `my-app-v1.2.3`   | `1.2.3`      | `my-app` |

`tag` 保留完整前缀 Tag；`version` / `version_base` / `version_pkg` 只含版本部分。

## 固定基版本的带前缀 nightly

```yaml
- name: 解析子项目 nightly
  id: resolve
  uses: dtapps/release-version-action@main
  with:
    mode: parse-prefix
    version: lib-nightly
    nightly_base_version: '1.2.9'
    nightly_date: '20261128'
    fetch_tags: false
```

输出 `lib-v1.2.10-nightly.20261128`，`nightly_base` 为 `1.2.10`。`nightly_base_version` 仍传裸版本 `X.Y.Z`，与前缀无关。
