# discussions 模式示例

生成 GitHub Discussions 正文：发布信息 + 完整更新内容，与 `issue` 模式完全一致，只是用于发布到 Discussions。输出格式见 [../references/issue-mode.md](../references/issue-mode.md)。

## 基本用法

```yaml
permissions:
  contents: read

jobs:
  discussions:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: 生成 discussions 正文
        id: discussions
        uses: dtapps/release-changelog-action@main
        with:
          mode: discussions
          version: ${{ github.ref_name }}
          fetch_tags: false

      - name: 查看结果
        env:
          BODY_FILE: ${{ steps.discussions.outputs.body_file }}
        run: cat "$BODY_FILE"
```

- 正文结构与 `issue` 模式相同：先发布信息，再完整更新内容。
- 不读取产物目录，`artifact_count` 输出为 `0`。

## 发布到 Discussions

先在仓库 Discussions 中创建一个分类（如「发布公告 / Announcements」），然后：

```yaml
      - name: 发布到 Discussions
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          BODY_FILE: ${{ steps.discussions.outputs.body_file }}
          VERSION: ${{ steps.discussions.outputs.version }}
          CATEGORY_ID: ${{ vars.ANNOUNCE_CATEGORY_ID }}
        run: |
          gh api graphql -f query='
            mutation($repo: String!, $owner: String!, $categoryId: ID!, $title: String!, $body: String!) {
              createDiscussion(input: {
                repositoryId: $repo, categoryId: $categoryId,
                title: $title, body: $body
              }) { discussion { url } }
            }' -F owner="${GITHUB_REPOSITORY_OWNER}" \
              -F repo="$(gh api repos/$GITHUB_REPOSITORY --jq .node_id)" \
              -F categoryId="$CATEGORY_ID" \
              -f title="🚀 $VERSION 发布公告" \
              -F body="$(cat "$BODY_FILE")"
```

- `CATEGORY_ID` 是 Discussions 分类的 GraphQL `node_id`，可通过 `gh api graphql -f query='query{repository(owner:"OWNER",name:"REPO"){discussionCategories(first:10){nodes{id name}}}}'` 查询后存入仓库 Variables。
- 标题使用 `version` 输出拼接，重复运行时建议先查询同名 Discussion 再更新，避免重复发布公告。

## 输出联动

`discussions` 模式与 `issue` 模式输出完全一致，可用 `body_file`、`version`、`previous_tag`、`commit_count` 组装发布流程；标题、幂等查询的做法参考 [issue-mode.md](issue-mode.md)。
