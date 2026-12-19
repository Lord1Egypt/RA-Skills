# Discussions 模式示例

`mode: discussions` 把发布公告发布到仓库 Discussions。按标题幂等：标题相同即更新已有讨论，否则新建。

前置条件：仓库 Settings → General 已开启 Discussions。

按保留天数关闭过期的公告讨论（`mode: close_discussions`）见 [close.md](close.md)。

## 最小示例

```yaml
name: 发布发版公告
on:
  release:
    types: [published]

permissions:
  contents: read
  discussions: write

jobs:
  announce:
    runs-on: ubuntu-latest
    steps:
      - name: 生成发版公告正文
        id: changelog
        uses: dtapps/release-changelog-action@main
        with:
          mode: discussions
          version: ${{ github.ref_name }}
          out_file: announcement_body.md

      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: discussions
          version: ${{ steps.changelog.outputs.version }}
          previous_tag: ${{ steps.changelog.outputs.previous_tag }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          category: General
```

`category` 默认 `General`，按分类名匹配；分类不存在时会报错，改成仓库已有的分类名。

## 使用 category_id 跳过分类查询

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: discussions
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          category_id: DIC_kwDOxxxx
```

填了 `category_id` 直接使用，跳过分类名查询；分类 id 可从分类页面的 URL 或 GraphQL 查询获取。

## 自定义 Token

部分仓库或组织策略下，`GITHUB_TOKEN` 读不到 Discussions（接口返回 404）。用具备 `Discussions: Read and write` 权限的 PAT 覆盖：

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: discussions
          token: ${{ secrets.ANNOUNCE_TOKEN }}
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          category: Announcements
```

Token 走 Secret 传入，不要写进 YAML 或日志。

## 过滤 nightly 版本

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: discussions
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          category: Announcements
          skip_versions: nightly
```

`skip_versions` 为逗号分隔的正则，命中任一则跳过公告（`action=skipped`，正常退出不报错）。

## 使用配置文件

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: discussions
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
```

对应 `.github/release-announce.yml`（不传 `config_file` 时自动尝试默认路径）：

```yaml
title: '[发版公告] {{VERSION}}'

discussions:
  category: Announcements
  # category_id: DIC_kwDOxxxx
```

优先级：with 参数 > 对应 mode 细分配置 > 全局配置 > 内置默认值。

## 排障要点

- Discussions 返回 404：仓库没开启 Discussions，或令牌没有 Discussions 权限；先开启 Discussions，再确认令牌权限，仍失败时配置 `category_id` 跳过分类查询。
- 403 Forbidden：确认 `permissions` 包含 `discussions: write`。
- 只更新旧讨论不新建：标题相同即视为同一条，需要按版本区分时确认 `title` 包含 `{{VERSION}}`。
