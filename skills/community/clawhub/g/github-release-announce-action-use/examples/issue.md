# Issue 模式示例

`mode: issue` 把发布公告发布到仓库 Issue。按标题幂等：标题相同即更新已有 Issue，否则新建。

按保留天数关闭过期的 Issue 公告（`mode: close_issue`）见 [close.md](close.md)。

## 最小示例

```yaml
name: 发布发版公告
on:
  release:
    types: [published]

permissions:
  contents: read
  issues: write

jobs:
  announce:
    runs-on: ubuntu-latest
    steps:
      - name: 生成发版公告正文
        id: changelog
        uses: dtapps/release-changelog-action@main
        with:
          mode: issue
          version: ${{ github.ref_name }}
          out_file: announcement_body.md

      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: issue
          version: ${{ steps.changelog.outputs.version }}
          previous_tag: ${{ steps.changelog.outputs.previous_tag }}
          body_file: ${{ steps.changelog.outputs.body_file }}
```

## 自定义标题与标签

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: issue
          version: ${{ steps.changelog.outputs.version }}
          previous_tag: ${{ steps.changelog.outputs.previous_tag }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          title: '[Release] {{VERSION}}'
          labels: 发版公告,更新日志
```

- `title` 支持 `{{VERSION}}`、`{{PREVIOUS_TAG}}`、`{{REPOSLUG}}` 占位符（插件模板语法，不是 Actions 表达式）。
- 标签需在仓库已存在，不存在的标签会被 GitHub 忽略。

## 过滤 nightly 版本

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: issue
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          skip_versions: nightly
```

- `skip_versions` 为逗号分隔的正则，子串匹配不锚定首尾，`nightly` 可命中 `v20261205000000-nightly.v1.2.0`。
- 命中时跳过公告，`action` 输出 `skipped`，正常退出不报错。
- 锚定写法示例：`^v\d+-rc\.` 只跳过 rc 版本；`nightly|.*-beta\..*` 组合多个条件。

## 使用配置文件

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: issue
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}
          config_file: .github/release-announce.yml
```

对应 `.github/release-announce.yml`：

```yaml
title: '[发版公告] {{VERSION}}'

issue:
  labels:
    - 发版公告
    - 更新日志
```

优先级：with 参数 > 对应 mode 细分配置 > 全局配置 > 内置默认值。

## 使用输出变量

```yaml
      - name: 发布发版公告
        id: announce
        uses: dtapps/release-announce-action@main
        with:
          mode: issue
          version: ${{ steps.changelog.outputs.version }}
          body_file: ${{ steps.changelog.outputs.body_file }}

      - name: 公告地址
        run: echo "公告 ${{ steps.announce.outputs.number }} -> ${{ steps.announce.outputs.url }} (action=${{ steps.announce.outputs.action }})"
```

## 排障要点

- 403 Forbidden：确认 `permissions` 包含 `issues: write`。
- 只更新旧公告不新建：标题相同即视为同一条，需要按版本区分时确认 `title` 包含 `{{VERSION}}`。
- 标签没生效：先在仓库创建同名标签。
