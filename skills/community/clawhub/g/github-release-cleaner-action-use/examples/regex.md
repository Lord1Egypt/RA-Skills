# regex 模式示例

按正则清理：删除名称匹配 `regex` 且未命中 `protect` 的版本，不依赖版本时间。

## 参数

| 参数      | 默认值  | 说明                             |
|-----------|---------|----------------------------------|
| `mode`    | `regex` | 固定为 `regex`                   |
| `regex`   | 空      | 必填，匹配要删除的版本名         |
| `protect` | 见默认  | 保护名单正则，匹配的版本不会删除 |

正则默认按子串匹配，需要完整匹配时使用 `^` 和 `$`。`protect` 始终优先，匹配的 Release 和 Tag 都不会删除；不要把 `protect` 留空作为关闭保护的方法，空值会使用默认保护正则。

## 第一步：预演

```yaml
permissions:
  contents: write

jobs:
  clean:
    runs-on: ubuntu-latest
    steps:
      - name: 预演测试 Release 清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: regex
          regex: '^test-'
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: false
          dry_run: true
```

核对日志：

1. 入参回显中 `regex`、`protect` 的实际值和来源。
2. 「共发现」和「计划删除」清单，确认只命中目标版本。

## 第二步：真实删除

用户确认候选清单后，仅将 `dry_run` 改为 `false`，不要同时修改其他参数：

```yaml
      - name: 清理测试 Release
        uses: dtapps/release-cleaner-action@main
        with:
          mode: regex
          regex: '^test-'
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: false
          dry_run: false
```

## 常见正则写法

| 场景             | regex              |
|------------------|--------------------|
| test 前缀版本    | `^test-`           |
| rc / beta 预发布 | `-(rc              |
| nightly 版本     | `-nightly$`        |
| 指定日期快照     | `^snapshot-\d{8}$` |

## 同时清理 Git Tag

开启后没有对应 Release 的 Tag 也会参与判断。Git Tag 删除不可恢复，仅在明确要求时开启，并先预演：

```yaml
      - name: 预演 Release 与 Git Tag 清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: regex
          regex: '^test-'
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: true
          dry_run: true
```

## 按前缀清理子项目

仓库里同时存在多个子项目的版本时，用 `prefix` 限定范围，`regex` 匹配去掉前缀后的名称；注意 regex 模式不会自动跳过带前缀版本：

```yaml
      - name: 预演子项目测试版本清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: regex
          prefix: 'lib-'
          regex: '^test-'
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: false
          dry_run: true
```

## 使用配置文件

`config_file` 未传入时读取 `.github/release-cleaner.yml`：

```yaml
# .github/release-cleaner.yml
protect: '^(v\d+\.\d+\.\d+|latest|stable)$'

modes:
  regex:
    regex: '^test-'
```

优先级：with 参数 > `modes.regex` > 全局配置 > 内置默认值。

## 排障

- 没有删除任何版本：确认 `dry_run` 是否仍为 `true`、正则是否真的匹配到版本名（子串匹配 vs 完整匹配）、版本是否全部命中 `protect`。
- 误删风险：先用 `dry_run: true` 核对清单，正则尽量加 `^` / `$` 锚定。
