# issue / discussions 模式

输出可直接作为 GitHub Issue 或 Discussion 正文的内容：先输出发布信息，再拼接 `changelog` 模式的完整更新内容。不包含预发布提示、下载和校验部分，不要求发布产物。`discussions` 模式与 `issue` 完全一致。模式选择与参数见 [SKILL.md](../SKILL.md)。

## 正文结构示例

```markdown
## 发布信息

| 项目 | 内容 |
| --- | --- |
| 版本号 | v1.1.0 |
| 发布类型 | ✅ 正式发布版本 (Stable) |
| 提交 | [a1b2c3d](https://github.com/o/r/commit/<SHA>) |
| 构建时间 | 2026-11-28 13:11:46 +08:00 (Asia/Shanghai) |

### Features

- [[`a1b2c3d`](https://github.com/o/r/commit/<SHA>)] **- api:** 添加登录页 (张三) [#123](https://github.com/o/r/issues/123)

### BREAKING CHANGES

* **api:** 旧版本配置参数已废弃
```

## 说明

- 内容顺序固定为：发布信息 → 完整更新内容。
- `discussions` 模式与 `issue` 完全一致，正文结构相同。
- 发布信息与 `release` 模式的 `## 发布信息` 部分一致；更新内容与 `changelog` 模式完全一致，详见 [changelog-mode.md](changelog-mode.md)。
- 不读取产物目录，不生成预发布提示、下载表格和校验说明；`artifact_count` 输出为 `0`。
- 构建时间格式为 `YYYY-MM-DD HH:mm:ss ±HH:MM (时区名)`，可用 `build_time` 显式指定。
