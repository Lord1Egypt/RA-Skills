# by_days 模式示例

按天数保留：保留 N 天内的未受保护版本，删除更早版本。

## 流水线配置

```yaml
# .cnb.yml
main:
  push:
    - stages:
        - name: 预演 Release 清理
          image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
          settings:
            mode: by_days
            days: 90
            protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
            delete_git_tag: false
            dry_run: true
```

## 同时清理 Git Tag

Git Tag 删除不可恢复，仅在明确需要时开启，并先预演：

```yaml
- name: 预演 Release 与 Git Tag 清理
  image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
  settings:
    mode: by_days
    days: 30
    protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
    delete_git_tag: true
    dry_run: true
```

## 配置文件写法

```yaml
# .cnb/release-cleaner.yml
days: 90
protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
dry_run: true
```

## 只清理某个子项目（prefix）

```yaml
# .cnb.yml
- name: 预演子项目 Release 清理
  image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
  settings:
    mode: by_days
    days: 90
    prefix: 'lib-'
    protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
    dry_run: true
```

## 说明

- `days` 必须是非负整数，默认 `30`。
- `by_days` 需要版本时间：同名 Tag 优先使用 Release 创建时间，孤儿 Tag 使用关联提交时间（优先 committer 时间，缺失时使用 author 时间）；取不到有效时间时任务报错停止。
- `protect` 命中的 Release 和 Tag 永不删除。
- 设置 `prefix`（如 `lib-`）后只处理该前缀内的版本，`protect` 匹配去掉前缀后的名称（`lib-v1.0.0` 对应 `v1.0.0`）；前缀外的版本缺时间也不报错。
- `prefix` 为空时，`by_days` 会自动跳过「前缀-v版本号」形式的子项目版本（如 `lib-v1.0.0`），日志标注跳过数量。

## 上线步骤

1. 保持 `dry_run: true` 运行，核对日志中的参数来源与「共发现 / 计划删除」清单。
2. 确认无误后仅将 `dry_run` 改为 `false`，不要同时修改其他参数。
3. 检查最终「成功 / 失败」计数，有失败时修正后重新预演。
