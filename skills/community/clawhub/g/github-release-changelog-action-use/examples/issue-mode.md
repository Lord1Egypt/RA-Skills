# issue 模式示例

生成可直接作为 GitHub Issue 正文的内容：发布信息 + 完整更新内容，不包含下载和校验部分，不要求发布产物。输出格式见 [../references/issue-mode.md](../references/issue-mode.md)。

## 基本用法

```yaml
permissions:
  contents: read

jobs:
  issue:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: 生成 issue 正文
        id: issue
        uses: dtapps/release-changelog-action@main
        with:
          mode: issue
          version: ${{ github.ref_name }}
          fetch_tags: false
```

- 不读取产物目录，离线（如 `fetch_tags: false`）也能运行。
- 提供仓库地址时会自动推导提交链接和稳定版地址，无需额外配置。
- `artifact_count` 输出为 `0`。

## 创建发布公告 Issue

```yaml
      - name: 创建发布公告 Issue
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BODY_FILE: ${{ steps.issue.outputs.body_file }}
          VERSION: ${{ steps.issue.outputs.version }}
        run: |
          gh issue create \
            --title "🚀 $VERSION 发布公告" \
            --body-file "$BODY_FILE" \
            --label release-note
```

- 标题使用 `version` 输出（如 `🚀 v1.2.3 发布公告`），便于按版本检索。
- `discussions` 模式与此完全一致，只需把 `mode` 改为 `discussions`，正文结构相同。

## 幂等发布（先查后建）

```yaml
      - name: 创建或复用发布公告 Issue
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BODY_FILE: ${{ steps.issue.outputs.body_file }}
          VERSION: ${{ steps.issue.outputs.version }}
        run: |
          existing=$(gh issue list --state open --label release-note \
            --search "🚀 $VERSION 发布公告 in:title" --json number --jq '.[0].number')
          if [ -n "$existing" ]; then
            gh issue edit "$existing" --body-file "$BODY_FILE"
          else
            gh issue create \
              --title "🚀 $VERSION 发布公告" \
              --body-file "$BODY_FILE" \
              --label release-note
          fi
```

重复运行工作流时先按标题查找已有 Issue，存在则更新正文，避免重复发布公告。

## 输出联动

| 输出           | 用途                                   |
|----------------|----------------------------------------|
| `body_file`    | 直接传给 `gh issue create --body-file` |
| `version`      | 拼接 Issue 标题                        |
| `previous_tag` | 记录本次公告覆盖的版本范围             |
| `commit_count` | 公告中的提交数量，可用于校验           |
