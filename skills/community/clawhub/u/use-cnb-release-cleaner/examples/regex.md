# regex 模式示例

正则匹配：删除名称匹配 `regex` 且未命中 `protect` 的版本，不依赖版本时间。`regex` 模式下 `regex` 参数必填。

## 流水线配置

```yaml
# .cnb.yml
main:
  push:
    - stages:
        - name: 预演测试 Release 清理
          image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
          settings:
            mode: regex
            regex: '^test-'
            protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
            delete_git_tag: false
            dry_run: true
```

## 清理 nightly / rc 等预发布版本

```yaml
- name: 预演预发布 Release 清理
  image: docker.cnb.cool/dtapp/plugins/release-cleaner:latest
  settings:
    mode: regex
    regex: '-(nightly|rc|beta|alpha)\.'
    protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
    delete_git_tag: false
    dry_run: true
```

## 配置文件写法

```yaml
# .cnb/release-cleaner.yml
modes:
  regex:
    regex: '^test-'
    protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
    dry_run: true
```

## 说明

- 正则按 Release 名称匹配，建议加 `^` / `$` 锚定，避免误匹配。
- `protect` 始终优先：命中 `protect` 的版本即使匹配 `regex` 也不会删除。
- `regex` 模式不依赖版本时间，孤儿 Tag 也能参与清理，无 `by_count` / `by_days` 的时间限制。
- 正则书写不当可能扩大删除范围，务必先 `dry_run: true` 预演并逐条核对候选清单。

## 上线步骤

1. 保持 `dry_run: true` 运行，核对日志中的参数来源与「共发现 / 计划删除」清单。
2. 确认无误后仅将 `dry_run` 改为 `false`，不要同时修改其他参数。
3. 检查最终「成功 / 失败」计数，有失败时修正后重新预演。
