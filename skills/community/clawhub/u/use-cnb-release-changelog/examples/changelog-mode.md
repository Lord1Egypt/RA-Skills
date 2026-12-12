# changelog 模式示例

按使用场景给出 `changelog` 模式的完整流水线配置和对应输出。模式说明与全部参数见 [SKILL.md](../SKILL.md)，渲染规则见 [changelog-mode.md](../references/changelog-mode.md)。

## 场景一：导出变更日志文件

适合在 CI 中先拿到变更日志，再交给后续步骤使用（如写入 CHANGELOG、发送通知）。

```yaml
- name: 生成变更日志
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: changelog
    version: ${INTERIOR_VERSION}
    out_file: LATEST_CHANGELOG.md
    changelog_limit: 50
  exports:
    body_file: CHANGELOG_FILE
    previous_tag: PREVIOUS_TAG
    commit_count: CHANGELOG_COMMIT_COUNT
```

假设基准范围为 `v1.0.0 → v1.1.0`，包含提交：

```text
feat(api): 添加登录页 #123
fix(web): 修复设置页崩溃
chore: 升级依赖
```

输出（写入 `LATEST_CHANGELOG.md` 并打印到标准输出）：

```markdown
### Features

- [[`a1b2c3d`](https://cnb.cool/o/r/-/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://cnb.cool/o/r/-/issues/123)

### Bug Fixes

- [[`b2c3d4e`](https://cnb.cool/o/r/-/commit/<SHA>)] **- web:** 修复设置页崩溃 (李四)

### chore

- [[`c3d4e5f`](https://cnb.cool/o/r/-/commit/<SHA>)] 升级依赖 (王五)
```

同时输出 `##[set-output ...]`：

```text
##[set-output body_file=/workspace/LATEST_CHANGELOG.md]
##[set-output version=v1.1.0]
##[set-output previous_tag=v1.0.0]
##[set-output commit_count=3]
##[set-output artifact_count=0]
```

## 场景二：首次发布

仓库没有更早的基准 Tag 时，不渲染分组，直接输出 `first_release` 文案。

```yaml
- name: 生成变更日志
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: changelog
    version: v1.0.0
    out_file: LATEST_CHANGELOG.md
    first_release: |
      🎉 这是第一个版本，感谢支持！

      欢迎通过 Issue 反馈问题。
```

输出：

```markdown
🎉 这是第一个版本，感谢支持！

欢迎通过 Issue 反馈问题。
```

`previous_tag` 输出为空，`commit_count` 为 `0`。

## 场景三：浅克隆仓库补全历史

流水线默认浅克隆时，保持 `fetch_history: true`（默认开启）即可自动补全；离线环境关闭拉取 Tag。

```yaml
- name: 生成变更日志
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: changelog
    version: ${INTERIOR_VERSION}
    out_file: LATEST_CHANGELOG.md
    fetch_tags: false
    fetch_history: true
```

执行日志中会看到：

```text
提示：拉取远端 Tag 失败，继续使用本地 Tag
```

不影响正文生成，基准 Tag 从本地已有的 Tag 中选择。

## 场景四：用配置文件管理参数

参数较多时改用 `.cnb/release-changelog.yml`，流水线只保留 `mode` 和 `version`。

```yaml
# .cnb/release-changelog.yml
changelog_limit: 30
changelog:
  out_file: LATEST_CHANGELOG.md
  changelog_limit: 20
```

```yaml
- name: 生成变更日志
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: changelog
    version: ${INTERIOR_VERSION}
```

`changelog` 模式细分优先于全局配置，实际使用 `changelog_limit: 20`；路径会打印在执行日志的 `config_file=` 行。
