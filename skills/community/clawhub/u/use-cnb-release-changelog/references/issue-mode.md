# issue 模式

输出「发布信息 + 变更内容」：先 release 模式的「发布信息」表格，再接 changelog 模式的全部内容。不含预发布提醒、下载表格和校验说明。变更内容与 [changelog-mode.md](changelog-mode.md) 使用同一套渲染规则。模式选择与参数见 [SKILL.md](../SKILL.md)。

## 正文结构示例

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

### BREAKING CHANGES

* **api:** 旧版本配置参数已废弃
```

## 说明

- 顺序固定：先「## 发布信息」表格，后 changelog 全部内容；不会额外插入「## 更新内容」标题。
- 与 `release` 模式相比，`issue` 不含「## ⚠️ 预发布版本」提醒、「## 下载」和「## 校验」；不读取 `artifact_dir`，`artifact_count` 恒为 `0`。
- 预发布版本时，只有「发布类型」显示为 🚧 预发布版本 (Pre-release)，仍不会输出预发布提醒块。
- `repo_url` 可选：提供时生成「提交」链接；未提供时省略「提交」行。
- 构建时间格式为 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，默认北京时间；同样输出 `build_time` 与 `build_date`。
- 变更内容的渲染规则与 `changelog` 模式完全一致，详见 [changelog-mode.md](changelog-mode.md)。
