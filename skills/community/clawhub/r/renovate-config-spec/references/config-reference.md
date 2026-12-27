# 配置字段参考与反例

从 `WorkProject/*`、`PythonProject/*`、`WebProject/*`、`GolandProject/*` 下 17 份 `.github/renovate.json5` 归纳。判断某字段该不该写时读取本文件。

## 字段取值来源

| 字段                                             | 取值                                                                               | 来源 / 判断依据                                                                                                                                                                             |
|--------------------------------------------------|------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `$schema`                                        | `https://docs.renovatebot.com/renovate-schema.json`                                | 全部 17 份一致，固定                                                                                                                                                                        |
| `extends`                                        | `["config:recommended"]`（App）；加 `mergeConfidence:all-badges`（自托管）         | 取决于运行方式；17 份均为 App，故都没有 mergeConfidence 项                                                                                                                                  |
| `timezone`                                       | `"Asia/Shanghai"`                                                                  | 全部一致，固定                                                                                                                                                                              |
| `schedule`                                       | `["at any time"]`                                                                  | 调度由托管端控制时不限时段，显式声明意图                                                                                                                                                    |
| `prConcurrentLimit` / `prHourlyLimit`            | `5` / `2`                                                                          | 全部一致，限速避免刷屏                                                                                                                                                                      |
| `semanticCommits`                                | `"disabled"`                                                                       | `config:recommended` 默认开语义化提交，显式关闭以让自定义前缀稳定生效                                                                                                                       |
| `commitMessagePrefix`                            | `"build(deps):"` 或 `"chore(deps):"`                                               | 跟随 `dependabot.yml` 的提交前缀；前端 devDependencies 另有规则                                                                                                                             |
| `commitMessageAction`                            | `"bump"`                                                                           | 全部一致                                                                                                                                                                                    |
| `separateMajorMinor` / `separateMinorPatch`      | `true` / `false`                                                                   | 全部一致（少数未显式写 `separateMinorPatch`，默认即 false，显式写更清晰）                                                                                                                   |
| `dependencyDashboard`                            | `true`                                                                             | 开面板；部分旧配置用对象形式，本规范改为顶层三字段                                                                                                                                          |
| `dependencyDashboardApproval`                    | `false`                                                                            | 固定项，自动建 PR                                                                                                                                                                           |
| `dependencyDashboardTitle` / `Header` / `Footer` | 见 SKILL.md 第 2 节                                                                | 固定项，顶层平铺                                                                                                                                                                            |
| `labels`                                         | `["dependencies", "renovate"]`                                                     | 固定项；Python 旧配置有只写 `["dependencies"]` 的，不合规                                                                                                                                   |
| `enabledManagers`                                | 按项目依赖文件选取的官方 manager ID                                                | 见 SKILL.md 第 4 节与下方「语言 → manager 对照表」；必须用官方 ID（如 `maven` 不是 `java`），白名单语义：只扫列出的                                                                         |
| `automerge`                                      | `false`                                                                            | 全部一致，人工确认后合并                                                                                                                                                                    |
| `packageRules`                                   | 按 manager 分段                                                                    | 见 `manager-recipes.md`                                                                                                                                                                     |
| `minimumReleaseAge`                              | `"0 days"` / `"1 day"` / `"N days"`                                                | **强制写在 `packageRules` 的每个 manager 规则里**，值等于 dependabot 对应生态的 `cooldown.default-days`：gomod/actions/pip/dockerfile 为 0 → `"0 days"`，npm 为 1 → `"1 day"`；不写顶层     |
| `internalChecksFilter`                           | `"strict"`（可选）                                                                 | 严格按冷却过滤，冷却未满不建分支                                                                                                                                                            |
| `hostRules`（可选）                              | `matchHost` + `hostType: "docker"` + `username` / `password: "{{ secrets.NAME }}"` | 先提问是否已在 Mend Host Rules 配置；已配置则不要重复写。仅确需仓库级自定义时写；App 模式 secret 在 developer.mend.io Credentials，自托管在 bot `config.js` / 环境变量，见 SKILL.md 第 7 节 |

## 语言 → manager 对照表（官方 ID）

来源：Renovate 官方文档 `https://docs.renovatebot.com/modules/manager/`。`enabledManagers` 里必须填下表的**标识符**，不是语言名。`enabledManagers` 是白名单：只扫列出的 manager，其余全部关闭。多数 manager 默认启用，实验性的需单独 `enabled: true`。

| 语言 / 类别       | 官方 manager 标识符                                                                                                                                                                             |
|-------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Go                | `gomod`、`ocb`                                                                                                                                                                                  |
| JavaScript        | `npm`、`bun`、`bun-version`、`deno`、`meteor`、`nodenv`、`nvm`                                                                                                                                  |
| Python            | `pip_requirements`、`pip_setup`、`pip-compile`、`pep621`、`pep723`、`poetry`、`pipenv`、`pixi`、`pdm`、`copier`、`setup-cfg`、`pyenv`、`runtime-version`、`homeassistant-manifest`              |
| Java              | `maven`、`maven-wrapper`、`gradle`、`gradle-wrapper`、`ant`、`osgi`                                                                                                                             |
| Kotlin / Scala    | `kotlin-script`、`sbt`、`scalafmt`、`deps-edn`                                                                                                                                                  |
| Rust              | `cargo`、`rust-toolchain`                                                                                                                                                                       |
| Ruby              | `bundler`、`gemspec`、`ruby-version`                                                                                                                                                            |
| PHP               | `composer`                                                                                                                                                                                      |
| .NET              | `nuget`、`cake`、`paket`、`unity3d`                                                                                                                                                             |
| Dart / Flutter    | `pub`、`fvm`                                                                                                                                                                                    |
| Elixir / Gleam    | `mix`、`gleam`                                                                                                                                                                                  |
| Elm               | `elm`                                                                                                                                                                                           |
| Erlang            | `rebar`                                                                                                                                                                                         |
| Swift / iOS       | `swift`、`cocoapods`、`mint`、`xcodegen`                                                                                                                                                        |
| C / C++           | `conan`                                                                                                                                                                                         |
| Haskell           | `haskell-cabal`                                                                                                                                                                                 |
| Julia             | `julia`                                                                                                                                                                                         |
| Perl              | `cpanfile`                                                                                                                                                                                      |
| Terraform / IaC   | `terraform`、`terraform-version`、`terragrunt`、`terragrunt-version`、`tflint-plugin`、`bicep`、`puppet`、`crossplane`                                                                          |
| Helm / Kubernetes | `helm-values`、`helm-requirements`、`helmfile`、`helmsman`、`helmv3`、`kubernetes`、`kustomize`、`vendir`、`flux`、`argocd`、`fleet`、`glasskube`、`sveltos`                                    |
| Docker            | `dockerfile`、`docker-compose`、`devcontainer`、`quadlet`、`buildpacks`                                                                                                                         |
| CI/CD             | `github-actions`、`gitlabci`、`gitlabci-include`、`circleci`、`travis`、`drone`、`buildkite`、`jenkins`、`azure-pipelines`、`bitbucket-pipelines`、`bitrise`、`woodpecker`、`tekton`、`droneci` |
| 其它工具          | `pre-commit`、`nix`、`devbox`、`asdf`、`mise`、`homebrew`、`git-submodules`、`hermit`、`proto`、`typst`、`apm`、`regex`、`jsonata`、`bazel`、`bazel-module`、`bazelisk`、`batect`               |

注意：

- Java 的类别 ID 是 `java`，但 `enabledManagers` 里要写具体 manager（`maven` / `gradle`），不能写 `java`。
- `regex` / `jsonata` 是自定义 manager，**默认关闭且无文件匹配规则**，要用必须配 `managerFilePatterns` + `matchStrings`，否则不生效。在 `enabledManagers` 白名单里对应的标识符是 `"custom.regex"`（不是 `"regex"`），且必须同时在顶层写 `customManagers`。典型用途是让自定义 composite Action 的 `with.version` 随上游发版自动更新，名单表格见 `action-version-table.md`，配置配方见 `manager-recipes.md`「自定义 Action 的 with 版本（custom.regex）」。
- 前端 npm/yarn/pnpm 统一用 `npm` 一个 manager，不按 lockfile 拆分。

## 从 17 份配置归纳的写法差异（不要照抄差异）

以下差异是项目演进痕迹，**新配置一律按本规范统一**，不要沿用旧写法：

1. **徽章**：17 份都由 Mend 托管 App 运行，都没有 `mergeConfidence:all-badges`（App 默认开启）。若项目改为自托管，必须显式加该 extend；反之 App 项目不得加。
2. **Dashboard 文案形式**：Python 项目 `cn_minute_rain` 用 `dependencyDashboard: { enabled, title, header, footer }` 对象形式，其余用顶层字段。本规范要求顶层平铺字段（见 SKILL.md 第 2 节）。
3. **标签**：Python 三份（cn_minute_rain / ha_ikuai_connect / ha_tianyuan_calendar）用 `labels: ["dependencies"]`，缺 `renovate`。本规范要求两种标签都写。
4. **提交前缀**：Go/Web 项目多为 `build(deps):`，Python 项目多为 `chore(deps):`。以目标仓库 `dependabot.yml` 为准，不按语言猜。
5. **`separateMinorPatch`**：部分配置未显式写。本规范要求显式写 `false`。
6. **`schedule`**：`ikuai` 未写 `schedule`。本规范要求显式写 `["at any time"]`。
7. **`postUpdateOptions`**：Go 用 `gomodTidy`，前端用 `pnpmDedupe`，这是两套固定搭配，不要互换或省略。

## 反例（必须避免）

| 反例                                                                        | 问题                                                 | 正确写法                                                                                     |
|-----------------------------------------------------------------------------|------------------------------------------------------|----------------------------------------------------------------------------------------------|
| `extends: ["config:recommended", "mergeConfidence:all-badges"]`（App 项目） | App 已默认开启，重复且不符合契约                     | App 项目只写 `config:recommended`                                                            |
| `extends: [..., "mergeConfidence:age-confidence-badges"]`                   | 规范明确禁止                                         | 删除，用 `all-badges` 或不加                                                                 |
| 自托管项目 `extends: ["config:recommended"]` 无徽章 extend                  | 徽章不会显示                                         | 加 `mergeConfidence:all-badges`                                                              |
| `dependencyDashboard: { title: "...", header: "..." }`                      | 文案字段非顶层，不符合契约                           | 顶层写 `dependencyDashboardTitle` / `Header` / `Footer`                                      |
| `labels: ["dependencies"]`                                                  | 缺 `renovate`，无法区分两个机器人的 PR               | `labels: ["dependencies", "renovate"]`                                                       |
| 依赖不存在却写 `enabledManagers: ["dockerfile"]`                            | 扫描空 manager，无意义且可能报错                     | 只启用项目实际存在的依赖类型                                                                 |
| `automerge: true` 或加 major 自动合并规则                                   | 违反人工确认契约                                     | `automerge: false`，无自动合并规则                                                           |
| 在 `packageRules` 里再写 `labels: ["dependencies", "renovate"]`             | 与顶层固定项重复                                     | 用 `addLabels` 只加生态标签（go / frontend / docker / github-actions）                       |
| 禁用规则无注释                                                              | 无法追溯原因                                         | 每条 `enabled: false` 写清「为什么禁、何时解禁」                                             |
| 顶层写 `minimumReleaseAge: "1 day"`，各 manager 规则里不写                  | 值与 dependabot 的逐生态冷却不一致，且位置不符合契约 | 删顶层字段，在每个 manager 的 `packageRules` 规则里写该生态的 `cooldown.default-days` 对应值 |
| gomod / actions 的 `minimumReleaseAge` 写 `"1 day"` 或省略                  | 与 dependabot 的 `default-days: 0` 不一致            | `"0 days"`（显式写，便于对照）                                                               |
| npm 写 `"0 days"` 而 dependabot npm 是 `default-days: 1`                    | 冷却不一致，两套机器人行为不同                       | npm 写 `"1 day"`                                                                             |
| 写 `"1 days"`（复数）                                                       | Renovate 单复数写法不规范                            | 1 用 `"1 day"`，0 和 >1 用 `"N days"`                                                        |
| Mend Host Rules 已配置仍在 `renovate.json5` 写 `hostRules`                  | 重复配置，可能覆盖组织级凭据或引入错误 secret        | 不写 `hostRules`，也不加 `enabled: false` 跳过规则                                           |
| 自定义 Action 写死 `with.version`，指望 `github-actions` manager 自动更新   | 只支持官方白名单内的 `with:` 输入，默认不更新        | 查 `action-version-table.md` 的官方名单链接，不在则配 `customManagers` + `# renovate:` 注释  |
| 写了 `customManagers` 但 `enabledManagers` 白名单里没有 `"custom.regex"`    | 白名单关闭了自定义 manager，配置空转                 | 在 `enabledManagers` 中补 `"custom.regex"`（标识符不是 `"regex"`）                           |
| 给静态文件分发的工具（如 `fnpack`）硬配 `github-releases` / `go` datasource | 数据源不存在，永不产生更新或误报                     | 没有可查询版本列表的工具手工维护，不配无效 manager                                           |

## 运行方式判断速查

- `grep -R "renovatebot/github-action\|RENOVATE_TOKEN\|npx renovate\|renovate --" .github/` 有结果 → 自托管。
- GitHub App 在 `Settings → Apps` 或 `developer.mend.io` 可见，仓库内无 workflow → App 托管。
- 两者都判断不出 → **先问用户**，不要默认任一分支。
