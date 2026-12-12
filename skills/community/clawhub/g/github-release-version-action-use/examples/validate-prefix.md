# validate-prefix 模式示例

`mode: validate-prefix`：按「名称-版本」形式校验，重复 Tag 检测与正式版新旧比较只看同前缀 Tag。输入必须是解析后的具体 Tag（如 `lib-v1.2.4`），不能传裸 `lib-nightly`。

## 校验子项目版本号

```yaml
- name: 校验子项目版本号与 Tag
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate-prefix
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
```

校验范围限定在同前缀：`lib-v9.9.9` 只与 `lib-vX.Y.Z` 比较，`app-v*` 等其他前缀 Tag 不参与。校验输出不带 `name`，前缀已包含在 `tag` 中。

## 校验带前缀的 nightly（同日重跑）

```yaml
- name: 校验子项目 nightly
  id: validate
  uses: dtapps/release-version-action@main
  with:
    mode: validate-prefix
    version: ${{ steps.resolve.outputs.tag }}
    fetch_tags: true
    allow_existing_nightly: true
```

只允许 `lib-vX.Y.Z-nightly.YYYYMMDD` 形式的同名 nightly Tag 已存在时通过；其他渠道重复 Tag 一律失败。

## 校验失败的典型场景

- 仓库已有 `lib-v1.2.3`，再校验 `lib-v1.2.3` → 失败：`tag lib-v1.2.3 已存在，不能重复发布`。
- 仓库已有 `lib-v1.10.0`，再校验 `lib-v0.9.0` → 失败：`版本号 lib-v0.9.0 比已有的正式版 lib-v1.10.0 旧`（即使 `app-v0.0.1` 存在也不影响比较）。
- 输入 `lib-nightly` → 失败：裸 nightly 不能直接校验，先用 `parse-prefix` 推导出具体 Tag。
