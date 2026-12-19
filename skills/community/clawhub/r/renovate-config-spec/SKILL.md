---

name: renovate-config-spec

slug: renovate-config-spec

displayName: Renovate 配置规范

version: '1.2.5'

summary: 面向 .github/renovate.json5 的 Renovate 配置规范，固定徽章策略、面板文案与标签。

license: MIT

description: "面向 .github/renovate.json5，定义 Merge Confidence 徽章按运行方式的取舍、不可删改的固定配置项与注释，以及按技术栈选择 enabledManagers 与 packageRules 的写法。"

display_name: "Renovate 配置规范"

display_name_en: "Renovate Config Spec"

description_zh: "定义 renovate.json5 的徽章策略、固定面板文案与标签，以及按技术栈选择 manager 与 packageRules 的规范。"

description_en: "Defines Renovate config: merge-confidence badges by runtime, immutable dashboard fields and labels, and per-stack manager/packageRules recipes."

---

# Renovate 配置规范

> 适用范围：本规范仅用于仓库根目录 `.github/renovate.json5`（Renovate 依赖更新机器人配置），与 `.github/dependabot.yml` 并用。
>
> 本文档为配置实现的强制规格。任何 AI 在创建或修改 `renovate.json5` 前，必须先完整读取本文档，严格遵循「第一步」「第 1 节」「第 2 节」；偏离即视为错误实现。

## 模板标识

本 SKILL 对应的 `renovate.json5` 模板名为：**Renovate 配置规范（renovate-config-spec）{{version}}**。项目落地时必须在 `.github/renovate.json5` 头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成 `renovate.json5`）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 第一步：确定运行方式（必须先做，不能猜）

Merge Confidence 徽章的配置**完全取决于 Renovate 的运行方式**，写配置前必须先确认：

1. **GitHub App（Mend 托管 / Community Cloud）**：仓库内没有 `renovate` 的 workflow，靠 App 自动运行。
2. **自托管（CLI / CI 自行运行）**：仓库内有调用 `renovate`/`renovatebot` 的 workflow 或脚本，自带 token。

判断依据：搜索 `.github/workflows/` 中是否存在 `renovatebot/github-action`、`renovate` CLI 调用或 `RENOVATE_TOKEN`；存在即为自托管，否则为 GitHub App。

**无法确定运行方式时，先询问用户，不要写死任一分支。**

## 1. Merge Confidence 徽章（硬性规则）

| 运行方式                | `extends` 写法                                                  | 说明                                                      |
|-------------------------|-----------------------------------------------------------------|-----------------------------------------------------------|
| GitHub App（Mend 托管） | `extends: ["config:recommended"]`                               | **不要**加 `mergeConfidence:all-badges`，徽章默认开启     |
| 自托管（CLI / CI）      | `extends: ["config:recommended", "mergeConfidence:all-badges"]` | **必须**显式加 `mergeConfidence:all-badges`，否则徽章不出 |

**任何情况下都禁止使用 `mergeConfidence:age-confidence-badges`。**

`config:recommended` 是所有运行方式的公共基座，不得省略。除上表规定的徽章项外，不在 `extends` 里塞其他预设。

## 2. 固定配置项（不得删改，注释一并保留）

下列 5 项及其注释是**契约**，创建或修改配置时必须原样写入，不得删除、改写、合并或用等价对象形式替代：

```json5
  // 自动创建 PR，与 Dependabot 同时生效（不再等待 Dashboard 人工勾选）。
  dependencyDashboardApproval: false,
  dependencyDashboardTitle: "依赖更新面板（Renovate）",
  dependencyDashboardHeader: "Dependabot 与 Renovate 同时生效；本面板集中查看 Renovate 待处理的依赖更新。",
  dependencyDashboardFooter: "Renovate 会在满足与 dependabot.yml 相同的冷却时间后自动创建 PR。",
  // dependencies 与 dependabot.yml 同名（同一套标签）；renovate 用来区分来源，
  // 两个机器人同时生效时按这个标签能单独筛出 Renovate 开的 PR。
  labels: ["dependencies", "renovate"],
```

约束细则：

- `dependencyDashboardTitle` / `dependencyDashboardHeader` / `dependencyDashboardFooter` 必须是**顶层平铺字段**。禁止改写成 `dependencyDashboard: { enabled: true, title: ..., header: ..., footer: ... }` 的对象形式。
- `dependencyDashboard: true` 仍单独保留（开启面板），它不替代上述三个文案字段。
- `labels` 必须**同时**含 `dependencies` 与 `renovate`，顺序固定；禁止只写 `["dependencies"]`，也不要追加与来源无关的固定标签（按 manager 追加的标签写在 `packageRules[].addLabels`）。

## 3. 标准骨架

固定项之外，字段按下列顺序书写，保持各仓库配置可读、可比对：

```json5
{
  $schema: "https://docs.renovatebot.com/renovate-schema.json",
  // 定位与运行方式写在文件头注释里，说明与 dependabot 并存关系、是否托管、扫描范围。
  extends: ["config:recommended"], // 自托管时改为 ["config:recommended", "mergeConfidence:all-badges"]
  timezone: "Asia/Shanghai",
  schedule: ["at any time"], // 调度由托管端决定时也要显式写，表明不额外限时段
  prConcurrentLimit: 5,
  prHourlyLimit: 2,
  // 与仓库提交风格保持一致；config:recommended 默认开语义化提交，显式禁用后前缀才稳定生效。
  semanticCommits: "disabled",
  commitMessagePrefix: "build(deps):", // 或 "chore(deps):"，跟随 dependabot.yml
  commitMessageAction: "bump",
  separateMajorMinor: true,
  separateMinorPatch: false,
  dependencyDashboard: true,
  // 以下 5 项为第 2 节固定项，原样保留：
  // 自动创建 PR，与 Dependabot 同时生效（不再等待 Dashboard 人工勾选）。
  dependencyDashboardApproval: false,
  dependencyDashboardTitle: "依赖更新面板（Renovate）",
  dependencyDashboardHeader: "Dependabot 与 Renovate 同时生效；本面板集中查看 Renovate 待处理的依赖更新。",
  dependencyDashboardFooter: "Renovate 会在满足与 dependabot.yml 相同的冷却时间后自动创建 PR。",
  // dependencies 与 dependabot.yml 同名（同一套标签）；renovate 用来区分来源，
  // 两个机器人同时生效时按这个标签能单独筛出 Renovate 开的 PR。
  labels: ["dependencies", "renovate"],
  enabledManagers: ["gomod", "github-actions"], // 按第 4 节选择
  automerge: false,
  packageRules: [
    // 按第 5 节组织；每个 manager 的规则里都必须写 minimumReleaseAge（见第 6 节）
  ],
}
```

字段取值约定：

- `$schema` 固定为 `https://docs.renovatebot.com/renovate-schema.json`。
- `timezone: "Asia/Shanghai"`、`schedule: ["at any time"]`、`prConcurrentLimit: 5`、`prHourlyLimit: 2` 为默认值，不因项目规模删改。
- `semanticCommits: "disabled"` 与 `commitMessagePrefix` 成对出现；前缀取 `build(deps):` 或 `chore(deps):`，**必须与 `dependabot.yml` 的提交前缀一致**（前端 devDependencies 的规则例外，见 `references/manager-recipes.md`）。
- `separateMajorMinor: true` + `separateMinorPatch: false`：major 单独 PR 便于评估破坏性变更，minor/patch 分组。
- `automerge: false`：所有更新 PR 人工确认后合并，不自动合并。

## 4. enabledManagers 选择（按项目实际存在的依赖）

只启用项目真正使用的 manager，不启用没有对应文件的 manager。`enabledManagers` 是**白名单**：列进去的才扫描，其余全部关闭。判定依据是仓库里实际存在的依赖文件，不是语言「应该」用什么。

`github-actions` 几乎所有仓库都要开（只要有 `.github/workflows`）。其余按语言/生态从下表取对应 manager 的**标识符**（必须用官方 ID，如 Java 是 `maven` 不是 `java`、`gradle` 不是 `groovy`）。完整官方列表见 `references/config-reference.md` 的「语言 → manager 对照表」。

| 语言 / 生态           | 判定依据（依赖文件）                                       | 常用 manager 标识符                      |
|-----------------------|------------------------------------------------------------|------------------------------------------|
| Go                    | `go.mod`                                                   | `gomod`                                  |
| Node.js / JS / TS     | `package.json` + lockfile                                  | `npm`（含 npm/yarn/pnpm）、`bun`、`deno` |
| Python                | `requirements*.txt`                                        | `pip_requirements`                       |
| Python                | `pyproject.toml` 的 PEP 621 依赖                           | `pep621`                                 |
| Python                | `poetry.lock` / `uv.lock` / `Pipfile`                      | `poetry` / `pixi`(uv) / `pipenv`         |
| Java                  | `pom.xml`                                                  | `maven`                                  |
| Java / Kotlin / Scala | `build.gradle*`                                            | `gradle`、`gradle-wrapper`               |
| Scala                 | `build.sbt`                                                | `sbt`                                    |
| Rust                  | `Cargo.toml` / `Cargo.lock`                                | `cargo`、`rust-toolchain`                |
| Ruby                  | `Gemfile` / `*.gemspec`                                    | `bundler`、`gemspec`                     |
| PHP                   | `composer.json`                                            | `composer`                               |
| .NET / C#             | `*.csproj` / `packages.lock.json`                          | `nuget`                                  |
| Dart / Flutter        | `pubspec.yaml`                                             | `pub`、`fvm`                             |
| Elixir                | `mix.exs` / `mix.lock`                                     | `mix`                                    |
| Erlang                | `rebar.config`                                             | `rebar`                                  |
| Swift / iOS           | `Package.swift` / `Podfile`                                | `swift`、`cocoapods`                     |
| C / C++               | `conanfile*`                                               | `conan`                                  |
| Haskell               | `*.cabal` / `stack.yaml`                                   | `haskell-cabal`                          |
| Julia                 | `Project.toml`                                             | `julia`                                  |
| Perl                  | `cpanfile`                                                 | `cpanfile`                               |
| Elm                   | `elm.json`                                                 | `elm`                                    |
| Terraform / IaC       | `*.tf`                                                     | `terraform`、`terragrunt`                |
| Helm / K8s            | `Chart.yaml` / k8s manifests                               | `helm-values`、`helmfile`、`kubernetes`  |
| Docker                | `Dockerfile` / `docker-compose.yml`                        | `dockerfile`、`docker-compose`           |
| CI/CD                 | `.github/workflows` / `.gitlab-ci.yml`                     | `github-actions`、`gitlabci`、`circleci` |
| 其它工具              | `.pre-commit-config.yaml` / `flake.nix` / `.tool-versions` | `pre-commit`、`nix`、`asdf`、`mise`      |

组合示例：`["gomod", "npm", "github-actions"]`、`["maven", "gradle", "github-actions"]`、`["cargo", "dockerfile", "github-actions"]`。

**不在表内的语言**：先用官方列表确认标识符（见 `references/config-reference.md`），不要凭语言名猜 manager ID。若某语言没有现成 manager，可用 `regex` 自定义 manager（需配 `managerFilePatterns` + `matchStrings`，见官方 regex manager 文档）。

私有仓库镜像（如 `docker.cnb.cool/...`）需要凭据时，不开对应扫描或用 `packageRules` 的 `enabled: false` 跳过，并在注释里说明凭据由 dependabot.yml 的 `registries` 提供。

## 5. packageRules 组织

按 manager 分段，每段用 `// ---------- <生态> ----------` 注释分隔，顺序与 `enabledManagers` 一致。每段至少两条规则：

1. **标签 / 更新后处理**：`addLabels` + （按生态）`postUpdateOptions`。
2. **冷却时间（强制）**：`minimumReleaseAge`，值**必须等于 `dependabot.yml` 中该生态 `cooldown.default-days`**；放在该 manager 的标签规则里，不写顶层。
3. **非 major 分组**：`matchUpdateTypes: ["minor", "patch", "digest"]` + `groupName: "<生态>依赖（非 major）"`（Go 的 digest 不适用，用 `["minor", "patch"]`）。

按需追加特殊规则（家族分组、禁用项、PR 备注）：同一家族的依赖要合并到一个 PR 一起更新，覆盖云厂商 SDK（阿里云/腾讯云/华为云/火山引擎/AWS 等）、AI 引擎 SDK / Agent 框架（OpenAI/Anthropic/GenAI/ADK/Genkit/Eino/TRPC-Agent/LangChainGo/Agent-Framework-Go 等）、Git 平台 SDK（GitHub go-github / CNB go-cnb / Gitea / GitLab / Gitee / GitCode）、GUI 框架（Wails/fnpack/fyne/mygo/gio/nsgo/viva/asuka/ENERGY 等）——框架 Go SDK 与其前端 runtime 同版本升级。**家族 `matchPackageNames` 必须写 `go.mod` 的 module path，不是 GitHub 仓库 URL**（如 `google/adk-go` → `google.golang.org/adk`、`genkit-ai/genkit` → `github.com/firebase/genkit`、`trpc-agent-go` → `trpc.group/trpc-go/trpc-agent-go`），写错会静默失效；带 major 版本的 module（`go-github/**`、`client-go/**`）必须用 `**` 通配。完整清单与示例见 `references/manager-recipes.md` 的「家族依赖分组（一起更新）」。

禁止事项：

- 不在 `packageRules` 里重复设置顶层 `labels` 已含的 `dependencies` / `renovate`。
- 不写 `matchUpdateTypes: ["major"]` 的自动合并规则（`automerge: false` 为契约）。
- 不引入 `extends` 里的第三方预设来替代显式 `packageRules`。

## 6. 与 dependabot.yml 对齐

两套机器人并存时，Renovate 的以下项要与 `.github/dependabot.yml` 对齐（读取该文件后再定）：

- **提交前缀**：`commitMessagePrefix` 与 dependabot 的 `commit-message.prefix` 一致；devDependencies 用 `build(deps-dev):`。
- **冷却时间（强制对齐）**：`packageRules` 里每个 manager 的 `minimumReleaseAge` **必须等于 `dependabot.yml` 里对应 `package-ecosystem` 的 `cooldown.default-days`**。先读 `dependabot.yml`，按生态逐条取值，不要写一个全局值：

  | dependabot 生态 | `cooldown.default-days` | Renovate 该 manager 的 `minimumReleaseAge` |
  |-----------------|-------------------------|--------------------------------------------|
  | gomod           | 0                       | `"0 days"`                                 |
  | npm             | 1                       | `"1 day"`（1 用单数 day，>1 用 days）      |
  | github-actions  | 0                       | `"0 days"`                                 |
  | pip / pep621    | 0                       | `"0 days"`                                 |
  | dockerfile      | 0                       | `"0 days"`                                 |

  换算规则：`default-days: N` → `"N day"`（N=1）或 `"N days"`（N=0 或 N>1）。写在**该 manager 的 `packageRules` 规则内**，禁止只写顶层 `minimumReleaseAge` 或写与 dependabot 不同的值。0 天也要显式写 `"0 days"`，便于与 dependabot 对照。
- **标签**：dependabot 的标签名放进顶层 `labels`（第 2 节固定项），`renovate` 用于区分来源。
- **无需去重**：两者可能对同一依赖各开一个 PR，靠分支前缀与 `renovate` 标签区分即可，不为去重而关闭其中一个。

## 7. 校验清单（写完逐条核对）

1. `extends` 与运行方式匹配：GitHub App 无 `mergeConfidence:*`，自托管含 `mergeConfidence:all-badges`。
2. 全文搜索 `age-confidence-badges`，在**生成的 renovate.json5 配置**中结果必须为 0（本文档与 references 反例表里的禁止说明不算）。
3. 第 2 节 5 项原样存在，注释完整，`labels` 为 `["dependencies", "renovate"]`。
4. 无 `dependencyDashboard: { ... }` 对象形式；三个文案字段为顶层字段。
5. `enabledManagers` 中的每一项都能在项目里找到对应依赖文件。
6. 每个启用的 manager 在 `packageRules` 里都有「标签规则 + 非 major 分组」两条规则。
7. `commitMessagePrefix` 与 `dependabot.yml` 前缀一致；`automerge: false`。
8. `packageRules` 里每个启用的 manager 都有 `minimumReleaseAge`，且值等于该生态在 `dependabot.yml` 的 `cooldown.default-days`（gomod / actions / pip / dockerfile 为 `"0 days"`，npm 为 `"1 day"`）；没有只写在顶层的 `minimumReleaseAge`。
9. JSON5 语法有效（注释与尾逗号合法），可被 Renovate 解析。

## 附带资源

- `references/manager-recipes.md`：各 manager 的 `packageRules` 配方（gomod / npm / github-actions / dockerfile / pip）、同步升级组与禁用项写法、冷却时间对齐示例。需要写 `packageRules` 时读取。
- `references/config-reference.md`：全部字段的取值来源、常见组合与反例，以及从 17 份真实配置归纳出的写法差异。需要判断某个字段该不该写时读取。
- `examples/`：按运行方式与技术栈划分的可直接套用模板（GitHub App / 自托管 × Go / Web / Python / 全栈）；`examples/README.md` 说明选用方式。复制后按项目替换 manager、前缀与特殊规则。
