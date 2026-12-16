# by_count 模式示例

按数量保留：保留最近 N 个未受保护版本，删除更早版本；受保护版本不占用保留名额。

## 流水线配置

```yaml
# .cnb.yml
main:
  push:
    - stages:
        - name: 预演 Release 数量清理
          image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
          settings:
            mode: by_count
            keep: 5
            protect: '^(v\d+\.\d+\.\d+|latest|stable|release-.*)$'
            delete_git_tag: false
            dry_run: true
```

## 配置文件写法

`config_file` 留空时插件自动探测 `.cnb/release-cleaner.yml`：

```yaml
# .cnb/release-cleaner.yml
keep: 5
protect: '^(v\d+\.\d+\.\d+|latest|stable|release-.*)$'
dry_run: true
```

## 只清理某个子项目（prefix）

仓库里混着多个子项目的版本时，用 `prefix` 只清理指定前缀：

```yaml
# .cnb.yml
- name: 预演子项目 Release 数量清理
  image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
  settings:
    mode: by_count
    keep: 3
    prefix: 'lib-'
    protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
    dry_run: true
```

## 说明

- `keep` 必须是非负整数，默认 `5`。
- `protect` 命中的 Release 和 Tag 永不删除，且不占用保留名额。
- 开启 `delete_git_tag: true` 后，Git Tag 按相同数量独立保留，不与 Release 按下标配对。
- `by_count` 需要版本时间：同名 Tag 优先使用 Release 创建时间，孤儿 Tag 使用关联提交时间；取不到有效时间时任务报错停止，避免误删。
- 设置 `prefix`（如 `lib-`）后只统计该前缀内的版本，`protect` 匹配去掉前缀后的名称（`lib-v1.0.0` 对应 `v1.0.0`）；前缀外的版本完全不参与，缺时间也不报错。
- `prefix` 为空时，`by_count` 会自动跳过「前缀-v版本号」形式的子项目版本（如 `lib-v1.0.0`），日志标注跳过数量，避免误删子项目。

## 上线步骤

1. 保持 `dry_run: true` 运行，核对日志中的参数来源与「共发现 / 计划删除」清单。
2. 确认无误后仅将 `dry_run` 改为 `false`，不要同时修改其他参数。
3. 检查最终「成功 / 失败」计数，有失败时修正后重新预演。
