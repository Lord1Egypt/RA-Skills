# issue 模式示例

按使用场景给出 `issue` 模式的完整流水线配置和对应正文。模式说明与全部参数见 [SKILL.md](../SKILL.md)，正文结构见 [issue-mode.md](../references/issue-mode.md)。

## 场景一：发布发版 Issue

生成「发布信息 + 变更内容」，配合 Issue 创建步骤自动发公告；不需要产物目录。

```yaml
- name: 生成 Issue 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: issue
    version: ${INTERIOR_VERSION}
    out_file: issue_body.md
  exports:
    body_file: ISSUE_BODY_FILE
    previous_tag: PREVIOUS_TAG
    commit_count: ISSUE_COMMIT_COUNT
```

输出正文：

```markdown
## 发布信息

| 项目 | 内容 |
| --- | --- |
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 提交 | [a1b2c3d](https://cnb.cool/o/r/-/commit/<SHA>) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |

### Features

- [[`a1b2c3d`](https://cnb.cool/o/r/-/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://cnb.cool/o/r/-/issues/123)

### Bug Fixes

- [[`b2c3d4e`](https://cnb.cool/o/r/-/commit/<SHA>)] **- web:** 修复设置页崩溃 (李四)
```

与 `release` 模式的区别：没有「## ⚠️ 预发布版本」「## 下载」「## 校验」，变更内容直接跟在发布信息后面，不插入「## 更新内容」标题。

## 场景二：预发布版本

`version` 为 `1.1.0-rc.1` 时，「发布类型」显示 🚧 预发布版本 (Pre-release)；与 `release` 模式不同，不会输出预发布提醒块。

```yaml
- name: 生成 Issue 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: issue
    version: ${INTERIOR_VERSION}
    out_file: issue_body.md
```

发布信息表格变为：

```markdown
| 版本号 | v1.1.0-rc.1 |
| 发布类型 | 🚧 预发布版本 (Pre-release) |
```

## 场景三：不带提交链接

`issue` 模式 `repo_url` 可选；不提供时省略「提交」行。

```yaml
- name: 生成 Issue 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: issue
    version: ${INTERIOR_VERSION}
    out_file: issue_body.md
    repo_url: ""
```

发布信息表格只有三行：

```markdown
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |
```

变更内容中的提交也会退化为无链接形式：`- [a1b2c3d] **- api:** 添加登录页 (张三)`。

## 场景四：自定义构建时间

复用构建阶段记录的时间，而不是使用插件运行时的当前时间。

```yaml
- name: 生成 Issue 正文
  image: docker.cnb.cool/dtapp/plugins/release-changelog:latest
  settings:
    mode: issue
    version: ${INTERIOR_VERSION}
    out_file: issue_body.md
    build_time: 2026-11-28T05:11:46Z
```

「构建时间」统一输出为：

```markdown
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |
```

同时通过 `##[set-output build_time=...]` 和 `##[set-output build_date=2026-11-28]` 输出，供后续步骤引用。
