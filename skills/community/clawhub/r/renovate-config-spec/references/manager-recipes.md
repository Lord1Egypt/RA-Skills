# packageRules 配方（按 manager）

从 17 份真实 `renovate.json5` 归纳。写 `packageRules` 时读取本文件，按项目启用的 manager 取对应段落，按需拼接。每段以 `// ---------- <生态> ----------` 注释分隔，顺序与 `enabledManagers` 一致。

**通用三条规则**（每个 manager 都要有）：

1. 标签 / 更新后处理规则。
2. **冷却规则**：`minimumReleaseAge` 写在同一段的标签规则里，值必须等于 `dependabot.yml` 中该生态的 `cooldown.default-days`（换算见下表）。
3. 非 major 分组规则。

**`minimumReleaseAge` 强制对齐 dependabot**（每个 manager 都要写，不写顶层）：

| dependabot 生态 | `cooldown.default-days` | `minimumReleaseAge` |
|-----------------|-------------------------|---------------------|
| gomod           | 0                       | `"0 days"`          |
| npm             | 1                       | `"1 day"`           |
| github-actions  | 0                       | `"0 days"`          |
| pip / pep621    | 0                       | `"0 days"`          |
| dockerfile      | 0                       | `"0 days"`          |

换算：`default-days: N` → N=1 写 `"1 day"`，N=0 或 N>1 写 `"N days"`。先读 `dependabot.yml` 逐生态取值；上表是 17 份真实配置的常见值，不是可照抄的固定常量——以目标仓库的 `cooldown.default-days` 为准。

## 家族依赖分组（一起更新）

同一家族的依赖要合并到**同一个 PR** 一起更新，避免版本错配或一次刷屏多份 PR。用 `groupName` 实现，家族内每个包都要命中（用前缀 glob 覆盖整套包），家族名单按项目实际依赖取：

| 家族                                     | 典型包（glob）                                                                                                                                                                                                                                      | groupName 示例                    |
|------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------|
| 云厂商 SDK                               | `github.com/alibabacloud-go/**`、`github.com/tencentcloud/**`、`github.com/huaweicloud/**`、`github.com/volcengine/**`、`github.com/aws/**`、`github.com/aliyun/**`、`github.com/baidubce/**`、`github.com/cloudflare/**`、`github.com/qiniu/**` 等 | `Go 云厂商 SDK（非 major）`       |
| AI 引擎 SDK / Agent 框架                 | 见下方「AI SDK 清单」                                                                                                                                                                                                                               | `Go AI 引擎 SDK（非 major）`      |
| Git 平台 SDK                             | 见下方「Git SDK 清单」                                                                                                                                                                                                                              | `Go Git 平台 SDK（非 major）`     |
| GUI 框架（Go SDK + 前端 runtime 同版本） | 见下方框架清单                                                                                                                                                                                                                                      | `<框架> 运行时与 SDK（同步升级）` |

**AI SDK / Agent 框架清单**（出现时并入「Go AI 引擎 SDK（非 major）」组；`matchPackageNames` 必须用下表的 **Go module path**，不是 GitHub 仓库 URL）：

| 项目（GitHub 仓库）          | Go module path（写进 matchPackageNames）  |
|------------------------------|-------------------------------------------|
| OpenAI Go SDK                | `github.com/openai/openai-go/**`          |
| Anthropic Go SDK             | `github.com/anthropics/anthropic-sdk-go`  |
| Google GenAI                 | `google.golang.org/genai`                 |
| google/adk-go                | `google.golang.org/adk/**`                |
| genkit-ai/genkit             | `github.com/firebase/genkit/**`           |
| cloudwego/eino               | `github.com/cloudwego/eino`               |
| trpc-group/trpc-agent-go     | `trpc.group/trpc-go/trpc-agent-go`        |
| tmc/langchaingo              | `github.com/tmc/langchaingo`              |
| microsoft/agent-framework-go | `github.com/microsoft/agent-framework-go` |

**关键陷阱：GitHub 仓库 URL ≠ Go module path**。`matchPackageNames` 匹配的是 `go.mod` 里 `module` 声明的路径，很多项目两者不同：

- `google/adk-go` 仓库 → module 是 `google.golang.org/adk/v2`
- `genkit-ai/genkit` 仓库（组织已迁移）→ module 仍是 `github.com/firebase/genkit/go`
- `trpc-group/trpc-agent-go` 仓库 → module 是 `trpc.group/trpc-go/trpc-agent-go`

写规则前必须打开该仓库的 `go.mod` 看 `module` 行，照抄真实路径；用仓库 URL 猜会静默失效（规则匹配不到，依赖不会进组）。

```json5
    // 家族依赖一起更新：AI SDK 非 major 更新合并为一个 PR。
    // 包名是 go.mod 的 module path，不是 GitHub 仓库 URL。
    {
      matchManagers: ["gomod"],
      matchPackageNames: [
        "github.com/openai/openai-go/**",
        "github.com/anthropics/anthropic-sdk-go",
        "google.golang.org/genai",
        "google.golang.org/adk/**",
        "github.com/firebase/genkit/**",
        "github.com/cloudwego/eino",
        "trpc.group/trpc-go/trpc-agent-go",
        "github.com/tmc/langchaingo",
        "github.com/microsoft/agent-framework-go",
      ],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "Go AI 引擎 SDK（非 major）",
    },
```

**Git 平台 SDK 清单**（出现时并入「Go Git 平台 SDK（非 major）」组；同样必须用 `go.mod` 的 module path，且多数带 major 版本后缀）：

| 平台    | Go module path（写进 matchPackageNames）                               | 备注                                                                                                 |
|---------|------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| GitHub  | `github.com/google/go-github/**`                                       | 实际 module 带 major（如 `/v93`），必须用 `**` 通配覆盖，写死 `github.com/google/go-github` 匹配不到 |
| CNB     | `cnb.cool/cnb/sdk/go-cnb`                                              | 仓库地址与 module 一致                                                                               |
| Gitea   | `code.gitea.io/sdk/gitea`、`gitea.dev/sdk`                             | 新 SDK module 已迁到 `gitea.dev/sdk`，两个都列以兼容迁移期                                           |
| GitLab  | `gitlab.com/gitlab-org/api/client-go/**`、`github.com/xanzy/go-gitlab` | 新路径带 major（`client-go/v3`），用 `**`；旧 `xanzy/go-gitlab` 已弃用但仍在用则保留                 |
| Gitee   | `github.com/gitee-go/**` 等                                            | 无单一官方 SDK，按项目 `go.mod` 实际依赖填写                                                         |
| GitCode | `github.com/yi-nology/gitcode_api`、`gitcode.com/gitcode-cli/**`       | 无官方 SDK，均为社区实现，按实际依赖填写                                                             |

```json5
    // 家族依赖一起更新：Git 平台 SDK 非 major 更新合并为一个 PR。
    // go-github / client-go 必须带 ** 通配，否则匹配不到带 major 版本的 module path。
    {
      matchManagers: ["gomod"],
      matchPackageNames: [
        "github.com/google/go-github/**",
        "cnb.cool/cnb/sdk/go-cnb",
        "code.gitea.io/sdk/gitea",
        "gitea.dev/sdk",
        "gitlab.com/gitlab-org/api/client-go/**",
        "github.com/xanzy/go-gitlab",
      ],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "Go Git 平台 SDK（非 major）",
    },
```

注意：`github.com/google/go-github` 与 `github.com/google/go-querystring` 是联动依赖（go-github 依赖 go-querystring），需要同版本升级时把它俩放进同一条 `groupName` 规则（见现有 release-action 配置的写法）。

**GUI 框架清单**（出现时按家族分组，Go SDK 与其前端 runtime / 配套包必须同版本升级，放进同一个 PR）：

- `wails`（`github.com/wailsapp/wails/**` + `@wailsio/runtime`）
- `fnpack` / `fyne` / `mygo` / `gio` / `nsgo` / `viva` / `asuka` / `ENERGY`

框架包名写法：Go SDK 用模块前缀 glob（如 `github.com/wailsapp/wails/**`），前端 runtime 用 npm 包名（如 `@wailsio/runtime`），两者写进同一条规则的 `matchPackageNames`，并让规则同时匹配 `gomod` 与 `npm`。

```json5
    // 框架 Go SDK 与前端 runtime 必须同版本升级，合并到同一个 PR。
    // matchPackageNames 用实际模块前缀，不要只写框架名。
    {
      matchManagers: ["gomod", "npm"],
      matchPackageNames: ["github.com/wailsapp/wails/**", "@wailsio/runtime"],
      groupName: "Wails 运行时与 SDK（同步升级）",
    },
```

注意：

- 框架家族分组规则**没有** `matchUpdateTypes` 限制，覆盖 major 在内的所有更新类型，确保 SDK 与 runtime 不出现版本错配。
- `fnpack` / `nsgo` / `viva` / `asuka` / `ENERGY` 等框架的真实 module path 需从项目 `go.mod` / `package.json` 读取后再套用上表写法；不要凭框架名猜包名。
- 若某框架的 major 升级涉及破坏性变更需人工评估，另加 `matchUpdateTypes: ["major"], enabled: false` 规则禁用（见下方 Wails major 例子）。
- 家族分组与「非 major 分组」可以共存：非 major 分组按生态聚合，家族分组按 SDK 家族聚合，两者命中同一依赖时 Renovate 会按 groupName 合并。

## Go（gomod）

```json5
    // ---------- Go ----------
    {
      matchManagers: ["gomod"],
      postUpdateOptions: ["gomodTidy"],
      addLabels: ["go"],
      // 与 dependabot.yml gomod 的 cooldown.default-days: 0 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["gomod"],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "Go 依赖（非 major）",
    },
```

- `postUpdateOptions: ["gomodTidy"]` 固定，更新后跑 `go mod tidy`。
- Go 分组只含 `minor`、`patch`，**不含 digest**（gomod 无 digest 更新类型）。
- 常见追加规则：
  - Go 工具链随统一 CI 镜像冻结，禁止单独改 `go.mod`：

    ```json5
    {matchManagers: ["gomod"], matchDepTypes: ["golang", "toolchain"], enabled: false},
    ```
  - 发版频繁的 SDK 合并为一个 PR（避免刷屏），按 `go.mod` 实际依赖列白名单：

    ```json5
    {
      matchManagers: ["gomod"],
      matchPackageNames: [
        "github.com/alibabacloud-go/**",
        "github.com/tencentcloud/**",
        "go.dtapp.net/**",
      ],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "SDK 依赖（非 major）",
    },
    ```
  - 必须同版本联动的依赖（如 Wails Go SDK + 前端 runtime、go-github + go-querystring）合并到同一 PR：

    ```json5
    {
      matchManagers: ["gomod", "npm"],
      matchPackageNames: ["github.com/wailsapp/wails/v3", "@wailsio/runtime"],
      groupName: "Wails 运行时与 SDK（同步升级）",
    },
    ```
  - 人工钉死的依赖（replace / exclude / alias）用 `{matchManagers: ["gomod"], matchPackageNames: ["..."], enabled: false}` 禁用，并在注释里写清原因。

## 前端 npm / pnpm（npm）

```json5
    // ---------- 前端（pnpm） ----------
    {
      matchManagers: ["npm"],
      postUpdateOptions: ["pnpmDedupe"],
      addLabels: ["frontend"],
      // 与 dependabot.yml 的 cooldown.default-days 对齐：1 天则写 "1 day"，0 天可省略
      minimumReleaseAge: "1 day",
    },
    {
      matchManagers: ["npm"],
      matchUpdateTypes: ["minor", "patch", "digest"],
      groupName: "前端依赖（非 major）",
    },
```

- `postUpdateOptions: ["pnpmDedupe"]` 固定；`minimumReleaseAge` 取 dependabot.yml npm 的 `cooldown.default-days`（常见 1 天 → `"1 day"`），不是全局固定值。
- npm 分组含 `digest`。
- 依赖全在 devDependencies 时，提交前缀跟随 dependabot：

  ```json5
  {
    matchManagers: ["npm"],
    matchDepTypes: ["devDependencies"],
    commitMessagePrefix: "build(deps-dev):",
  },
  ```
- 人工管理的工具（如 `pnpm` 的 `packageManager` 字段由统一 CI 镜像提供）用 `enabled: false` 禁用。
- npm alias（如 `typescript` 指向 `typescript-native-bridge`）：把 alias 键名与目标包名一起写进 `matchPackageNames` 并合并到一个组，避免只升一边导致类型检查失败。

## GitHub Actions（github-actions）

```json5
    // ---------- GitHub Actions ----------
    {
      matchManagers: ["github-actions"],
      addLabels: ["github-actions"],
      // 与 dependabot.yml github-actions 的 cooldown.default-days: 0 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["github-actions"],
      matchUpdateTypes: ["minor", "patch", "digest"],
      groupName: "GitHub Actions（非 major）",
    },
```

- 同时接管 workflow 里 `container:` 引用的镜像版本。
- digest 更新按 `["minor", "patch", "digest"]` 分组，不单独出 PR。

## 自定义 Action 的 with 版本（custom.regex）

`github-actions` manager 只内置支持官方白名单 Action 的 `with:` 输入（名单见 `action-version-table.md`）。自定义 composite Action（如 `dtapps/ci-templates/actions/*`）的 `version` 输入**默认不会被 Renovate 检测或更新**——`uses: ...@<ref>` 会更新，但 `with.version` 不会动。要让固定版本随上游发版自动更新，用 `custom.regex` + workflow 注释标注数据源：

```yaml
- uses: dtapps/ci-templates/actions/wails3@<ref>
  with:
    # renovate: datasource=github-tags depName=wails3 packageName=wailsapp/wails versioning=semver
    version: 'v3.1.0'
```

顶层 `customManagers`（与 `enabledManagers` 同级）：

```json5
  customManagers: [
    {
      customType: "regex",
      managerFilePatterns: ["/^\\.github\\/workflows\\/.+\\.ya?ml$/"],
      matchStrings: [
        // RE2 不支持前后断言；^ / $ 只匹配整个文件首尾，不要用行首锚点
        "# renovate: datasource=(?<datasource>\\S+) depName=(?<depName>\\S+)(?: packageName=(?<packageName>\\S+))?(?: versioning=(?<versioning>\\S+))?\\s+[\\w-]*version:\\s*['\"]?(?<currentValue>[^'\"\\s]+)['\"]?",
      ],
    },
  ],
```

- `enabledManagers` 是白名单：写了它就必须补 `"custom.regex"`，否则自定义 manager 不运行；没写 `enabledManagers` 则无需加。
- `depName` 是给 Renovate 看的别名，`packageName` 才是真正查询数据源的仓库/模块路径；两者不同时可在 `packageRules` 里用 `matchDepNames` 精确约束，不影响同仓库的其它主版本。
- `packageRules` 按本规范的两条式结构补齐（冷却值取 `dependabot.yml` 中 `github-actions` 的 `cooldown.default-days`）：

```json5
    // ---------- 自定义 Action 工具版本（custom.regex） ----------
    {
      matchManagers: ["custom.regex"],
      addLabels: ["github-actions"],
      // 与 dependabot.yml github-actions 的 cooldown.default-days: 0 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["custom.regex"],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "自定义 Action 工具版本（非 major）",
    },
    // wailsapp/wails 同一仓库混放 v2 / v3 tag，按 depName 别名限定主版本，避免串版。
    {
      matchManagers: ["custom.regex"],
      matchDepNames: ["wails3"],
      allowedVersions: "^3.0.0",
    },
    {
      matchManagers: ["custom.regex"],
      matchDepNames: ["wails"],
      allowedVersions: "^2.0.0",
    },
```

### custom datasource：NSIS（SourceForge）

`nsis-dev/setup-nsis` 的 `version` 来自 SourceForge `best_release.json`，Renovate 无现成 datasource，用 `custom` datasource 提取 `release.filename`（如 `/NSIS 3/3.13/nsis-3.13-setup.exe`）里的版本号。顶层配置：

```json5
  customDatasources: {
    nsis: {
      defaultRegistryUrlTemplate: "https://sourceforge.net/projects/nsis/best_release.json",
      format: "json",
      transformTemplates: [
        "{\"releases\":[{\"version\": $split($split(release.filename, \"/\")[2], \"-\")[0]}]}",
      ],
    },
  },
```

workflow 里固定具体版本并按表补注释：

```yaml
- uses: nsis-dev/setup-nsis@v1.2.1
  with:
    # renovate: datasource=custom.nsis depName=nsis versioning=semver
    version: '3.13'
```

### 名单表格

官方白名单、需 `custom.regex` 的 Action 数据源对照表与无版本输入清单，统一维护在 `references/action-version-table.md`；新增 `dtapps/ci-templates/actions/<name>` 或引入新的 setup Action 时同步登记。

注意：

- `customManagers` 的匹配是**按文件**进行的，RE2 不支持 lookahead / 反向引用，正则不要依赖行首行尾锚点；注释锚定法只匹配带 `# renovate:` 的版本行，不会误伤 workflow 里其它 `version:` 字段。
- 没有需要自动更新的自定义 Action 时，整段 `customManagers` 与 `"custom.regex"` 一律不写，避免空转。

## Docker（dockerfile）

```json5
    // ---------- Docker ----------
    {
      matchManagers: ["dockerfile"],
      addLabels: ["docker"],
      // 与 dependabot.yml dockerfile 的 cooldown.default-days: 0 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["dockerfile"],
      matchUpdateTypes: ["minor", "patch", "digest"],
      groupName: "Docker 基础镜像（非 major）",
    },
```

- 私有 registry（如 `docker.cnb.cool/...`、`docker.cnb.build/...`）的镜像无凭据会拉取失败刷错误：**先提问用户是否已在 Mend Host Rules 配置该 registry**（见 `SKILL.md` 第 7 节）；已配置则什么都不加，既不写 `hostRules` 也不加跳过规则。
  - 未配置且暂不配凭据：用 `matchFileNames` + `enabled: false` 跳过，注释说明凭据由 dependabot.yml 的 `registries` 提供：

    ```json5
    {
      matchManagers: ["dockerfile"],
      matchFileNames: [".cnb/docker/**"],
      enabled: false,
    },
    ```
  - 仅确需仓库级自定义（Mend Host Rules 未覆盖、平台侧已配 secret、且仅本仓库使用）：按 `SKILL.md` 第 7 节在**顶层**写 `hostRules`，让 Renovate 用 secret 拉取，此时不再需要上面的跳过规则。App 模式 secret 在 `developer.mend.io` → Org Settings → Credentials 配；自托管在 bot `config.js` / 环境变量配，仓库配置里只放 `{{ secrets.NAME }}` 引用，不放明文。
- 需要两处 Dockerfile 版本一致时，用 `prBodyNotes` 提醒同步：

  ```json5
  {
    matchManagers: ["dockerfile"],
    matchPackageNames: ["ghcr.io/dtapps/alpine"],
    prBodyNotes: ["请同步把 .cnb/docker/Dockerfile.backend 的基础镜像升到同一版本。"],
  },
  ```
- Go 基础镜像需与 `go.mod` / CI 镜像同步时，禁用单独升级：

  ```json5
  {
    matchManagers: ["dockerfile"],
    matchPackageNames: ["golang"],
    enabled: false,
  },
  ```

## Python（pip_requirements / pep621）

```json5
    // ---------- Python ----------
    {
      matchManagers: ["pip_requirements", "pep621"],
      addLabels: ["python"],
      // 与 dependabot.yml pip 的 cooldown.default-days: 0 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["pip_requirements", "pep621"],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "Python 依赖（非 major）",
    },
```

- `pip_requirements` 覆盖 `requirements*.txt`；`pep621` 覆盖 `pyproject.toml` 的 PEP 621 依赖声明。只启用项目实际有的那类。
- Python 分组只含 `minor`、`patch`。
- 钉死版本、升级需人工评估兼容性的包（如 `pytest-homeassistant-custom-component`）不放进非 major 组，单独 PR。
- `minimumReleaseAge` 写 `"0 days"`（与 dependabot pip 的 `cooldown.default-days: 0` 对齐），不省略。

## 其它语言（通用配方）

Go / npm / Python / GitHub Actions / Docker 用上面各节的专属配方。其余语言（Java `maven`/`gradle`、Rust `cargo`、Ruby `bundler`、PHP `composer`、.NET `nuget`、Dart `pub`、Elixir `mix`、Swift `swift`、Terraform `terraform` 等）套用同一套两段式结构，只替换 manager 标识符与标签名：

```json5
    // ---------- <生态名>（如 Java / Rust / PHP） ----------
    {
      matchManagers: ["maven"],                 // 换成实际 manager ID
      addLabels: ["java"],                      // 与 dependabot.yml 该生态标签一致
      // 与 dependabot.yml 该生态的 cooldown.default-days 对齐。
      minimumReleaseAge: "0 days",
    },
    {
      matchManagers: ["maven"],
      matchUpdateTypes: ["minor", "patch"],
      groupName: "Java 依赖（非 major）",
    },
```

生态标签速查（与 dependabot 常见命名一致）：`java`、`kotlin`、`scala`、`rust`、`ruby`、`php`、`dotnet`、`dart`、`elixir`、`swift`、`terraform`、`kubernetes`。

语言特有注意：

- **Java / Gradle**：`gradle-wrapper`（`gradle-wrapper.properties`）与 `gradle`（`build.gradle`）分开；wrapper 版本需与项目 JDK/CI 镜像一致时可 `enabled: false`。
- **Rust**：`cargo` 与 `rust-toolchain` 分开；toolchain 由统一镜像提供时禁用 `rust-toolchain`。
- **Python 多 manager**：`poetry` / `pipenv` / `pixi` 分别对应 poetry / Pipfile / uv 锁文件，不要和 `pip_requirements` 混用同一段（各自 `addLabels` 都是 `python` 可以合并）。
- **Terraform / Helm**：provider 与 module 可能需分组；`kubernetes` manager 无默认文件匹配，需在 `packageRules` 外用 `kubernetes: { managerFilePatterns: [...] }` 开启。
- **postUpdateOptions 按生态选**：Go=`gomodTidy`、npm=`pnpmDedupe`，其它生态不要照搬；Java/Rust 等一般不需要 `postUpdateOptions`，留空即可。
- **分组 digest**：只有镜像类（dockerfile、github-actions）和 npm 默认带 `digest`；包管理器依赖（maven/cargo/pip 等）用 `["minor", "patch"]`。

## 冷却时间与过滤（跨 manager）

- `minimumReleaseAge` 是**强制项**：每个启用的 manager 都要写，值等于 dependabot.yml 对应生态的 `cooldown.default-days`。必须放在该 manager 的 `packageRules` 规则里，禁止只写顶层全局值。换算：`default-days: 0` → `"0 days"`、`1` → `"1 day"`、`N>1` → `"N days"`。
- `internalChecksFilter: "strict"`：让冷却未满的更新直接不提 PR，而不是先建分支挂 pending。仅当项目要求与 dependabot 严格对齐冷却时使用，放在顶层；它不替代 `minimumReleaseAge`。
- 禁用规则的注释必须写清「为什么禁」，不能只写 `enabled: false`。
