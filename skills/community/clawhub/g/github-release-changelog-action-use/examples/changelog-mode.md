# changelog 模式示例

只生成分组后的更新内容，适合写入独立文件、导出为变量或作为其它发布步骤的输入。输出格式与渲染规则见 [../references/changelog-mode.md](../references/changelog-mode.md)。

## 基本用法

```yaml
permissions:
  contents: read

jobs:
  changelog:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: 生成更新内容
        id: changelog
        uses: dtapps/release-changelog-action@main
        with:
          mode: changelog
          version: ${{ github.ref_name }}
          fetch_tags: false

      - name: 查看结果
        env:
          BODY_FILE: ${{ steps.changelog.outputs.body_file }}
          PREVIOUS_TAG: ${{ steps.changelog.outputs.previous_tag }}
          COMMIT_COUNT: ${{ steps.changelog.outputs.commit_count }}
        run: |
          printf '基准 Tag: %s，提交数: %s\n' "$PREVIOUS_TAG" "$COMMIT_COUNT"
          cat "$BODY_FILE"
```

- `body_file` 默认是工作区内的 `release_body.md`，可直接 `cat` 或传给后续步骤。
- `previous_tag` 首次发布时为空；本地已检出完整历史时可以设置 `fetch_tags: false` 跳过拉取 Tag。

## 输出到固定文件

```yaml
- name: 生成 LATEST_CHANGELOG.md
  id: changelog
  uses: dtapps/release-changelog-action@main
  with:
    mode: changelog
    version: ${{ github.ref_name }}
    out_file: LATEST_CHANGELOG.md
    changelog_limit: 20
    fetch_tags: false

- name: 上传变更日志
  uses: actions/upload-artifact@v4
  with:
    name: latest-changelog
    path: ${{ steps.changelog.outputs.body_file }}
```

## 自定义首次发布文案

```yaml
- name: 生成更新内容
  uses: dtapps/release-changelog-action@main
  with:
    mode: changelog
    version: ${{ github.ref_name }}
    first_release: |
      🎉 这是第一个版本，感谢支持！
      安装方式见 README。
    fetch_tags: false
```

没有更早基准 Tag 时输出 `first_release` 的文案，不再渲染分组；留空使用内置「首次发布」。

## 与配置文件配合

```yaml
- name: 生成更新内容
  uses: dtapps/release-changelog-action@main
  with:
    mode: changelog
    version: ${{ github.ref_name }}
    config_file: .github/release-changelog.yml
```

配置文件示例见仓库根目录 `release-changelog.changelog.example.yml`、`release-changelog.example.yml`。
