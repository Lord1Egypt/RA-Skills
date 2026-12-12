# release 模式示例

生成完整 GitHub Release 正文：发布信息、下载表格、校验说明和更新内容。输出格式与产物规则见 [../references/release-mode.md](../references/release-mode.md)。

## 生成 Release 并发布

```yaml
permissions:
  contents: read

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: 构建产物
        run: ./build.sh && ls -lh dist

      - name: 生成 Release 正文
        id: release
        uses: dtapps/release-changelog-action@main
        with:
          mode: release
          version: ${{ github.ref_name }}
          artifact_dir: dist
          artifact_layout: single
          changelog_limit: 50
          fetch_tags: false

      - name: 发布 Release
        uses: softprops/action-gh-release@v2
        with:
          body_path: ${{ steps.release.outputs.body_file }}
          files: dist/*
```

- `body_path` 直接使用 `body_file` 步骤输出，不要手动拼接路径。
- `artifact_count` 输出为识别到的产物数量，可用于发布前断言：

```yaml
- name: 校验产物数量
  env:
    ARTIFACT_COUNT: ${{ steps.release.outputs.artifact_count }}
  run: test "$ARTIFACT_COUNT" -gt 0
```

## 多组件产物（triplet）

```yaml
- name: 生成多组件 Release 正文
  uses: dtapps/release-changelog-action@main
  with:
    mode: release
    version: ${{ github.ref_name }}
    artifact_dir: dist
    artifact_layout: triplet
    fetch_tags: false
```

文件名第一段作为组件名，例如 `backend-linux-amd64.tar.gz`、`frontend-windows-amd64.exe.zip`，下载表格为「组件 / 平台 / 架构 / 文件 / 大小 / 说明」六列。

## 排除部分制品

```yaml
- name: 生成 Release 正文
  uses: dtapps/release-changelog-action@main
  with:
    mode: release
    version: ${{ github.ref_name }}
    artifact_dir: dist
    artifact_exclude: App-linux-amd64.tar.gz
    artifact_exclude_prefix: App-debug,App-internal-
    fetch_tags: false
```

- `artifact_exclude` 按完整文件名精确排除，`artifact_exclude_prefix` 按文件名前缀排除，多个值用英文逗号分隔。
- 规则只影响下载表格，不删除文件；全部产物被排除时本步骤失败。
- 未配置时默认排除 `SHA256SUMS`、`BUILD_TIME`、`GIT_COMMIT` 和以 `updater-` 开头的文件；显式配置会整体替换默认值。

## 配置文件方式

```yaml
- name: 生成 Release 正文
  uses: dtapps/release-changelog-action@main
  with:
    mode: release
    version: ${{ github.ref_name }}
    config_file: .github/release-changelog.yml
```

配置文件示例见仓库根目录 `release-changelog.release.example.yml`、`release-changelog.example.yml`。
