# 示例模板

按「运行方式 × 技术栈」选取，复制成目标仓库的 `.github/renovate.json5` 后按项目替换依赖文件、提交前缀与特殊规则。

| 文件                            | 运行方式                | 技术栈           | 适用                          |
|---------------------------------|-------------------------|------------------|-------------------------------|
| `github-app-go.json5`           | GitHub App（Mend 托管） | 纯 Go + Actions  | 只有 `go.mod` 与 workflows    |
| `github-app-go-npm.json5`       | GitHub App              | Go + 前端 pnpm   | Wails / 前后端同仓            |
| `github-app-web.json5`          | GitHub App              | 纯 Web / Node    | 只有 `package.json`           |
| `github-app-python.json5`       | GitHub App              | Python + Actions | `requirements*.txt` / HA 集成 |
| `github-app-actions-only.json5` | GitHub App              | 只有 workflows   | 模板 / 配置仓库               |
| `self-hosted-go.json5`          | 自托管（CLI / CI）      | Go + Actions     | 仓库内有 renovate workflow    |

## 通用替换项

- 头部注释的 `{{version}}`：**实现时**读取 `../SKILL.md` frontmatter 的 `version` 字段，把真实值填进去（例如 `1.0.0`），最终 `renovate.json5` 里不得保留 `{{version}}` 字面量，也不得写死一个与 frontmatter 不符的版本号。
- `commitMessagePrefix`：与 `.github/dependabot.yml` 的 `commit-message.prefix` 一致。
- `enabledManagers`：删掉项目没有对应依赖文件的 manager。
- `minimumReleaseAge`：**每个启用的 manager 都必须写**，且值等于 `dependabot.yml` 中该生态的 `cooldown.default-days`（gomod / actions / pip / dockerfile 为 `"0 days"`，npm 为 `"1 day"`，N>1 为 `"N days"`）。写在 `packageRules` 对应 manager 的规则里，不放顶层。模板里的值来自常见配置，落地前按目标仓库的 `dependabot.yml` 逐生态核对。
- `packageRules`：删掉用不到的特殊规则，保留每个启用 manager 的「标签规则 + 非 major 分组」两条。

## 不要改动

- 第 2 节固定 5 项及其注释（见 `../SKILL.md`）。
- `extends` 的徽章策略：App 版不含 `mergeConfidence:*`，自托管版含 `mergeConfidence:all-badges`；均不含 `age-confidence-badges`。
