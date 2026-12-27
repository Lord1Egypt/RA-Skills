# changelog 模式

只输出分组后的提交变更，适合把变更日志导出为变量或写入独立文件。模式选择与参数见 [SKILL.md](../SKILL.md)。

## 输出示例

例如提交 `a1b2c3d` 的信息为：

```text
feat(api): 添加登录页 #123

BREAKING CHANGE: 旧版本配置参数已废弃
```

`changelog` 模式输出的正文就是：

```markdown
### Features

- [[`a1b2c3d`](https://cnb.cool/o/r/-/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://cnb.cool/o/r/-/issues/123)

### BREAKING CHANGES

* **api:** 旧版本配置参数已废弃
```

## 渲染规则

- 分组名与 angular preset 一致：`Features`、`Bug Fixes`、`Performance Improvements`、`Reverts`、`Documentation`、`Styles`、`Code Refactoring`、`Tests`、`Build System`、`Continuous Integration`；无类型前缀提交（含 `feat!:`）归入 `Others`，`chore` 和未识别类型以类型名作分组名。
- 标题和正文中的 `#123` 识别为 issue 链接，`PR-URL: #123` 识别为 PR 链接（`/-/pulls/123`），PR 引用排在 issue 引用前面。
- footer 中的 `BREAKING CHANGE: 说明` 汇总到末尾的 `### BREAKING CHANGES` 分组（不识别 `BREAKING-CHANGE`）。
- 分组按名称排序（ASCII 大小写不敏感），组内先无 scope 提交、再按 scope 和描述排序。
- 超出 `changelog_limit` 的提交汇总为未列出数量，并在存在仓库地址时附上完整提交历史链接，格式为 `${repo_url}/-/compare/<基准Tag>..<当前版本Tag>`（CNB 两点对比页，固定对比本次发布的两个版本）。
- 首次发布（没有更早的基准 Tag）时不渲染分组，直接输出 `first_release` 配置的文案；留空使用内置「首次发布」。

`release` 与 `issue` 模式使用同一套渲染规则，并分别嵌入完整 Release 正文或「发布信息 + 变更内容」，见 [release-mode.md](release-mode.md)、[issue-mode.md](issue-mode.md)。
