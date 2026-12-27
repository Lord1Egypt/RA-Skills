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
- 私有 Docker 镜像（可选）：先提问是否已在 Mend Host Rules 配置该 registry；已配置则 `.github/renovate.json5` 不写 `hostRules`、也不跳过扫描。未配置且暂不配凭据时用 `packageRules` 的 `enabled: false` 跳过；仅确需仓库级自定义时才按 `../SKILL.md` 第 7 节在顶层加 `hostRules`（App 用 `{{ secrets.CNB_DOCKER_TOKEN }}`），不要重复配置。
- `packageRules`：删掉用不到的特殊规则，保留每个启用 manager 的「标签规则 + 非 major 分组」两条。
- 版本输入为 `latest` 或省略时：命中 `../references/action-version-table.md` 或官方名单的 `with:` 版本输入（`version` / `wake-cli-version` / `sqlc-version` 等），若未指定 `go-version-file`，先提问用户是否改成当前最新版本号，等确认后再改，不要擅自修改。
- 自定义 Action 的 `with.version`（如 `dtapps/ci-templates/actions/*`）：`github-actions` manager 默认不更新这些输入；落地 workflow 时凡 `uses` 命中 `../references/action-version-table.md`「需 `custom.regex`」表且带版本输入（排除 `datasource` 为「无」的行），必须主动按表在版本行上方补 `# renovate:` 注释，并补 `customManagers`、给 `enabledManagers` 加 `"custom.regex"`、为 `custom.regex` 补 `packageRules` 两段式规则。用不到则整段不加。

## 不要改动

- 第 2 节固定 5 项及其注释（见 `../SKILL.md`）。
- `extends` 的徽章策略：App 版不含 `mergeConfidence:*`，自托管版含 `mergeConfidence:all-badges`；均不含 `age-confidence-badges`。
