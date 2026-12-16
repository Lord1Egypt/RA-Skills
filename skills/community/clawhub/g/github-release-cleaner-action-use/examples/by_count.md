# by_count 模式示例

按数量清理：保留最近 N 个未受保护版本，删除更早版本；受保护版本不占用保留名额。

## 参数

| 参数      | 默认值     | 说明                                 |
|-----------|------------|--------------------------------------|
| `mode`    | `by_count` | 固定为 `by_count`                    |
| `keep`    | `5`        | 保留最近多少个未受保护版本，非负整数 |
| `protect` | 见默认     | 保护名单正则，匹配的版本不会删除     |

## 第一步：预演

```yaml
permissions:
  contents: write

jobs:
  clean:
    runs-on: ubuntu-latest
    steps:
      - name: 预演 Release 数量清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: by_count
          keep: 5
          protect: '^(v\d+\.\d+\.\d+|latest|stable|release-.*)$'
          delete_git_tag: false
          dry_run: true
```

核对日志：

1. 入参回显中 `keep`、`protect` 的实际值和来源。
2. 「共发现」和「计划删除」清单，确认受保护版本不在删除名单内。

## 第二步：真实删除

用户确认候选清单后，仅将 `dry_run` 改为 `false`，不要同时修改其他参数：

```yaml
      - name: 清理 Release
        uses: dtapps/release-cleaner-action@main
        with:
          mode: by_count
          keep: 5
          protect: '^(v\d+\.\d+\.\d+|latest|stable|release-.*)$'
          delete_git_tag: false
          dry_run: false
```

## 同时清理 Git Tag

Git Tag 删除不可恢复，仅在明确要求时开启，并先预演：

```yaml
      - name: 预演 Release 与 Git Tag 清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: by_count
          keep: 5
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: true
          dry_run: true
```

## 按前缀清理子项目

仓库同时存在多个子项目版本（如 `lib-v1.0.0`、`cli-v2.0.0`）时，用 `prefix` 只清理指定前缀的版本，`keep` 也只统计前缀内的版本；`protect` 匹配去掉前缀后的名称：

```yaml
      - name: 预演子项目 Release 清理
        uses: dtapps/release-cleaner-action@main
        with:
          mode: by_count
          keep: 5
          prefix: 'lib-'
          protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
          delete_git_tag: false
          dry_run: true
```

`prefix` 为空时，`by_count` 会自动跳过「前缀-v版本号」形式的子项目版本（如 `lib-v1.0.0`），日志会标注跳过数量。

## 使用配置文件

`config_file` 未传入时读取 `.github/release-cleaner.yml`：

```yaml
# .github/release-cleaner.yml
keep: 5
protect: '^(v\d+\.\d+\.\d+|latest|stable)$'

modes:
  by_count:
    keep: 10
```

优先级：with 参数 > `modes.by_count` > 全局配置 > 内置默认值。

## 排障

- 没有删除任何版本：确认 `dry_run` 是否仍为 `true`、版本是否全部命中 `protect`、仓库中是否有超出 `keep` 数量的版本。
- Git Tag 缺少有效时间：`by_count` 需要版本时间（同名 Release 创建时间或 Tag 关联提交时间），缺失时可改用 `regex` 模式。
