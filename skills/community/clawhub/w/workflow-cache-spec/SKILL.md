---

name: workflow-cache-spec

slug: workflow-cache-spec

displayName: 工作流缓存规范

version: '1.3.7'

summary: 定义 GitHub Actions 与 CNB 流水线的依赖缓存写法，覆盖 Go module / Go build / pnpm store / npm / golangci-lint / Wails3 Wake（`.wails` + 用户级 artifacts）及其它生态。GitHub 侧推荐优先使用组合 Action dtapps/ci-templates/actions/cache。

license: MIT

description: "定义 GitHub Actions 与 CNB 流水线的依赖缓存契约：按项目实际用到的工具选择缓存项，缓存目录必须由工具自身给出；GitHub 用 key 与 restore-keys 按 OS / 架构 / 锁文件 hash 组织，CNB 用 docker.volumes 的卷路径表达同样的意图。覆盖 Go module、Go build 缓存、pnpm store、npm、golangci-lint 分析缓存、Wails3 Wake 与其它生态（yarn / bun / pip / uv / cargo / gradle / maven / playwright 等）。GitHub 侧推荐优先使用组合 Action dtapps/ci-templates/actions/cache，手写实现仅作兜底。"

display_name: "工作流缓存规范"

display_name_en: "Workflow Cache Spec"

description_zh: "定义 GitHub Actions 与 CNB 流水线的缓存写法：按工具选缓存项、目录由工具自身给出、key 以系统+架构开头并按锁文件 hash 变化。GitHub 侧推荐优先使用 dtapps/ci-templates/actions/cache。"

description_en: "Defines cache steps for GitHub Actions and CNB pipelines: pick caches by tool, resolve paths from the tool itself, and key on OS and arch plus lockfile hash. Prefer the composite action dtapps/ci-templates/actions/cache on GitHub."

---

# 工作流缓存规范

> 适用范围：GitHub Actions（`actions/cache`）与 CNB 流水线的**依赖缓存**。只缓存「下载成本高、可重建、非敏感」的目录，不缓存构建产物（唯一例外是 Wails3 Wake 的 `.wails`，见 3.8）。
>
> 本文档为配置实现的强制规格。任何 AI 在往 workflow 里加缓存前，必须先按「第 1 节」判定要不要加、加哪几段，再按「第 2 节」核对通用规则。
>
> GitHub 侧**推荐优先使用组合 Action** `dtapps/ci-templates/actions/cache@<ref>`（实现见 `actions/cache/`，ref 填 ci-templates 实际的最新版本号），手写片段仅作兜底与参考；CNB 侧没有对应 Action，按第 4 节的 `docker.volumes` 落地。

## 模板标识

本 SKILL 对应的模板名为：**工作流缓存规范（workflow-cache-spec）{{version}}**。项目落地时必须在插入的缓存片段上方注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成缓存步骤）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 第 1 节：按项目实际用到的工具选择缓存项

只缓存项目里真实存在的东西，没有就不写。判定依据是仓库文件与 workflow 里已有的步骤，不是语言「通常」用什么。

| 缓存项           | 判定依据                                           | 缓存目录                                                                                                                 | key 维度                                                    |
|------------------|----------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------|
| Go module        | 仓库有 `go.mod` / `go.sum`                         | `$(go env GOPATH)/pkg/mod`                                                                                               | `hashFiles('**/go.sum')`                                    |
| Go build 缓存    | 同上                                               | `$(go env GOCACHE)`（Linux 默认 `$HOME/.cache/go-build`）                                                                | `hashFiles('**/go.sum')`                                    |
| pnpm store       | 仓库有 `pnpm-lock.yaml`，或 workflow 里跑 `pnpm`   | `pnpm config get store-dir`（或 `pnpm store path`）                                                                      | 锁文件 hash                                                 |
| npm 缓存         | 仓库有 `package-lock.json` / `npm-shrinkwrap.json` | `npm config get cache`（Linux 默认 `$HOME/.npm`）                                                                        | 锁文件 hash                                                 |
| golangci-lint    | workflow 里有 golangci-lint 步骤                   | `$HOME/.cache/golangci-lint`（可用 `GOLANGCI_LINT_CACHE` 改）                                                            | 矩阵架构（可选）+ `hashFiles('**/go.sum')`                  |
| Wails3 Wake 缓存 | 仓库有 `wails.yaml` 且用 Wake 构建                 | `go tool wails3-wake-cli cache project` 与 `cache system` 输出的两处（`.wails` + `<UserCacheDir>/wails/wake/artifacts`） | （可选矩阵维度）+ `wails.yaml` / `go.sum` / 前端锁文件 hash |

上表所有 key 都以 `${{ runner.os }}-${{ runner.arch }}` 前缀开头（系统 + 架构，`runner.arch` 是 runner 内置上下文，无需 matrix），表中只列额外维度。

其它生态（yarn / bun / pip / uv / cargo / gradle / maven / bundler / playwright / pre-commit / terraform / Docker buildx）的取值命令、key 与实现见 `references/github-extra-caches.yml`，原则同上表。

组合规则：

- Go 项目用 golangci-lint：Go module、Go build、golangci-lint 三段全写。
- Go + 前端（pnpm）同仓：再加 pnpm store 一段，锁文件路径写该前端目录下真实的 `pnpm-lock.yaml`。
- 纯前端仓库：只写 pnpm store（或 npm 缓存）一段，其余全部删除。
- Wails v3 + Wake 桌面应用：依赖缓存照常，另加 Wails3 Wake 一段（`.wails` + 用户级 `artifacts`，见 3.8），这是唯一允许缓存构建中间产物的场景。
- 没有的段一律不保留（不要留注释掉的空壳），避免维护误导。

Go 相关的缓存边界（容易多配或少配）：

- **test 结果缓存与 fuzz corpus 就在 `GOCACHE` 里**，不需要单独加一段；`go test -count=1` 会绕过它。
- **`$(go env GOPATH)/bin` 不要缓存**：`go install` 出来的工具二进制会随版本变化而过期，且编译产物已在 `GOCACHE` 里；工具本身该用 `go get -tool pkg@version`（Go 1.24+）或 action 固定版本。
- **key 前缀统一带架构**：module / build / golangci-lint 与其它缓存同一形态（系统 + 架构开头）。`GOCACHE` 内部按构建参数寻址，带架构前缀会多占一份配额，属可接受代价；交叉编译矩阵（目标架构 ≠ runner 架构）时把 `${{ matrix.goarch }}` 追加在架构之后，golangci-lint 缓存尤其需要。

## 第 2 节：通用规则（两个平台都适用）

> 规则 2～6、9～11 描述的是 GitHub 的 key / restore-keys 机制；CNB 没有 key，靠「卷路径」表达同样的意图（`group` 只在 MR 只读复用主分支缓存时才用，见第 4 节）。规则 1、7、8 两边都成立。

1. **目录由工具自己给出**：`go env GOPATH` / `go env GOCACHE` / `pnpm config get store-dir` / `npm config get cache` / `go tool wails3-wake-cli cache project|system` / golangci-lint 默认 `$HOME/.cache/golangci-lint`。禁止硬编码 `~/go/pkg/mod`、`~/Library/Caches/wails` 这类猜出来的路径，runner 用户、自定义 GOPATH、pnpm store 与缓存根目录在不同环境下都会变。
2. **key 一律以「系统 + 架构」开头**：`${{ runner.os }}-${{ runner.arch }}-<工具段>-...`。`runner.arch` 是 runner 内置上下文（X64 / ARM64），单 job 没有 matrix 也能取到；交叉编译矩阵的目标架构与 runner 不同时，再把 `${{ matrix.goarch }}` / `${{ matrix.profile }}` 追加在架构之后。
3. **key = 固定前缀 + 锁文件 hash**：`${{ runner.os }}-${{ runner.arch }}-go-mod-${{ hashFiles('**/go.sum') }}`、`${{ runner.os }}-${{ runner.arch }}-pnpm-${{ hashFiles('**/pnpm-lock.yaml') }}`。锁文件变了 key 自动变化。
4. **`restore-keys` 必须与 key 同前缀**，只去掉末尾的 hash 段（如 `${{ runner.os }}-${{ runner.arch }}-go-mod-`）。前缀不一致会永远回退不到，等于白配。
5. **缓存步骤必须在 `actions/checkout` 之后**：`hashFiles` 读的是工作区文件，checkout 之前调用返回空字符串，key 退化成固定值，会命中别人的脏缓存。
6. **缓存步骤必须在「下载依赖 / 编译 / 分析」之前**，否则本次构建用不上；`restore-keys` 回退时要接受「缓存版本旧一点」，靠后续 `install` / `mod download` 补齐增量。
7. **不缓存**：`node_modules`、`vendor`、`dist`、安装包、编译产物、任何含凭据或 token 的文件。唯一例外是 Wails3 Wake 的工作区 `.wails`（见 3.8，key 必须由输入文件决定）。
8. **配额与淘汰**：一个仓库缓存总量上限 10 GB（条目数量不限），超出按最近访问时间从旧到新淘汰；**7 天没被访问的条目会被清除**。所以缓存隔几天消失是正常现象，缓存不是正确性保证：命中与未命中都必须能构建成功。
9. **同一缓存只能有一套实现**：`actions/setup-go` / `actions/setup-node` 的内置缓存与手写 `actions/cache` 不要同时开（见第 3 节末）。
10. **GitHub 缓存写一次就不更新**：同名 key 首个写入者生效，后续上传被忽略。所以要靠锁文件 hash 换 key，而不是靠重复上传刷新内容。
11. **作用域按分支**：PR 触发的缓存属于该 PR 的 merge ref，只有该 PR 重跑能用；分支上的缓存可被同仓库同分支复用，默认分支的缓存可被所有分支读到。所以「PR 里永远 miss、合并后才命中」是机制问题，不是配置错。

## 第 3 节：GitHub Actions 实现

**推荐优先使用组合 Action** `dtapps/ci-templates/actions/cache@<ref>`（`@<ref>` 是动态占位，与「模板标识」的 `{{version}}` 同一规则：**实现时**把 dtapps/ci-templates 仓库实际的最新版本号 Git Tag 填入，既不得在规范里写死某个版本号，也不得把 `@<ref>` 字样留在最终 workflow 里）：一个步骤按输入开关（`go` / `golangci-lint` / `pnpm` / `npm` / `pip` / `wails3-wake`，默认全开）覆盖本节全部缓存段，目录取值、key 前缀、文件判定与失败跳过（`::warning::` 提示）都由 Action 统一实现，项目 workflow 不必手写缓存步骤：

```yaml
- name: Cache dependencies
  uses: dtapps/ci-templates/actions/cache@<ref> # 实现时替换为 ci-templates 实际的最新版本号（Git Tag）
  with:
    pnpm: 'false' # 项目用不到的段显式关掉
```

实现细节与输入说明见 `actions/cache/README.md`。只有 Action 覆盖不了的场景（步骤级自定义 key、dedup 跳过条件等）才手写落地：`actions/cache` 主版本跟随仓库现有 workflow，新仓库用 `@v6`。**手写实现的本 SKILL 不放实现代码**，可复制的 steps 都在 `references/` 下的 yml 文件里，落地时替换 `<...>` 占位符与 `frontend/` 这类项目路径。

### 3.1 Go module 与 Go build 缓存

实现见 `references/github-cache.yml` 的 `cache` job（`获取 Go 路径` → `缓存 Go module 目录` → `缓存 Go build 缓存`）。

- module 路径用「获取 Go 路径」导出的 `${{ env.GO_PATH_DIR }}/pkg/mod`；build 与 golangci-lint 用 `${{ format('{0}/.cache/go-build', env.HOME) }}`、`${{ format('{0}/.cache/golangci-lint', env.HOME) }}`。
- 「获取 Go 路径」必须在 Go 可用之后（`setup-go` 或自带 Go 的镜像），否则 `go env` 报错、路径为空。自定义了 `GOCACHE` / `GOLANGCI_LINT_CACHE` 时把 `format(...)` 换成对应环境变量。
- 两段的 key 前缀必须分别是 `go-mod-` 与 `go-build-`，不能合并成一个 key，否则 module 与 build 缓存互相覆盖。

### 3.2 pnpm store 缓存

pnpm 的 store 是项目/系统可配路径（不等于 GOPATH 那种固定位置），必须问 pnpm 自己要。实现见 `references/github-cache.yml` 的 `cache` job（`获取 pnpm store 目录` → `缓存 pnpm store 目录`）。

- 锁文件路径写**实际位置**（yml 里示例是 `frontend/pnpm-lock.yaml`）；前端在仓库根就写 `pnpm-lock.yaml`；不确定就写 `**/pnpm-lock.yaml`。
- key 与 `restore-keys` 都以 `${{ runner.os }}-${{ runner.arch }}-` 开头，工具段紧随其后（`-pnpm-`），和 Go 的 `-go-mod-` / `-go-build-`、lint 的 `-golangci-lint-` 保持同一形态；不要把系统 / 架构放到工具段后面（`pnpm-${{ runner.os }}-`）。
- 顺序：`setup-node` → `pnpm/action-setup`（或 `corepack enable`）→ 获取 store 目录 → 缓存 → `pnpm install`。
- `pnpm config get store-dir` 返回空或 `undefined` 时改用 `pnpm store path`（部分版本 CI 下 store-dir 未显式配置）。
- **Docker / 容器 CI 不配置 `store-dir`**：容器内 HOME 稳定（`/root` 或 `/github/home`）且单文件系统，pnpm 默认全局 store（`$HOME/.local/share/pnpm/store`）就是最优位置，CNB 卷路径与 `pnpm store path` 取值都按它来；只有镜像 HOME 不固定或需要把 store 固定到挂卷路径时才显式配置，「落进项目内 `.pnpm-store`」只在项目与 HOME 跨文件系统时发生，容器里不会出现。
- 缓存的是 store（内容寻址的包仓库），不是 `node_modules`；`install` 仍要建硬链接，命中后 install 变快但不为零。

### 3.3 npm 缓存

npm 的缓存目录同样由 npm 自己给出（`_cacache` 内容寻址仓库），不要写死 `~/.npm`。实现见 `references/github-cache.yml` 的 `cache` job（`获取 npm 缓存目录` → `缓存 npm 缓存目录`）。

- 锁文件用项目实际的那一份：`package-lock.json`（npm）、`npm-shrinkwrap.json`；多个子包就写多行 glob，如 `**/package-lock.json`。
- 缓存的是下载下来的 tarball，不是 `node_modules`；`npm ci` 命中后省的是网络，安装解包照旧。
- yarn / bun / pnpm 的项目不要套用本段：缓存目录与锁文件都不同，按 `references/github-extra-caches.yml` 取对应段。
- `actions/setup-node` 的 `cache: npm` 效果等价，开了就删掉本段。

### 3.4 golangci-lint 分析缓存

实现见 `references/github-cache.yml` 的 `cache` job 里的 `缓存 golangci-lint 缓存` 步骤。

- key 前缀已含 `runner.arch`（单 job 直接可用）；交叉编译矩阵的目标架构与 runner 不同时，把 `${{ matrix.goarch }}` 追加在架构之后，避免不同目标架构写同一份 lint 缓存。
- `if: steps.dedup.outputs.skip != 'true'` 是配合 `dtapps/ci-dedup-action` 的跳过条件。项目里没有该步骤时**整行删掉**，不要照抄，否则表达式取不到值、缓存永远跳过。
- 用了 `GOLANGCI_LINT_CACHE` 改目录的，`path` 要跟着改，不能还写 `${{ format('{0}/.cache/golangci-lint', env.HOME) }}`。

### 3.5 步骤顺序

一个同时有 Go 与 pnpm 的 job，顺序固定为：

1. `actions/checkout`
2. 安装 Go（`setup-go`，需要手写缓存时用 `cache: false`）
3. 获取 Go 路径 → 缓存 Go module 目录 → 缓存 Go build 缓存
4. 缓存 golangci-lint
5. `go mod download`
6. 安装 Node 与 pnpm（`setup-node` + `pnpm/action-setup` / `corepack enable`）
7. 获取 pnpm store 目录（或 npm 缓存目录）→ 缓存 pnpm store 目录（或 npm 缓存目录）
8. `pnpm install`（或 `npm ci`）
9. 运行 golangci-lint

完整可复制版本见 `references/github-cache.yml`。

### 3.6 与 setup-go / setup-node 内置缓存的关系

- `actions/setup-go` 默认 `cache: true`，已经缓存 module 与 build 缓存；此时**不要**再手写 3.1 的两段，否则同内容存两份、白占额度。两者只留一套。
- 需要自定义 key、跨 job 独立控制或使用容器镜像自带 Go 时，用 `cache: false` + 手写 3.1。
- `actions/setup-node` 的 `cache: pnpm` / `cache: npm` / `cache: yarn` 会自己缓存对应的包管理器缓存；开了它就删掉 3.2 / 3.3 的手写段。

### 3.7 其它生态（按需选用）

下面这些是同一套规则的不同生态写法，本项目没用到就不要写。取值命令、key 模板和实现见 `references/github-extra-caches.yml` 里对应的段。

| 生态 / 工具     | 缓存目录（由工具给出）                            | key 里的锁文件            |
|-----------------|---------------------------------------------------|---------------------------|
| yarn（classic） | `yarn cache dir`                                  | `yarn.lock`               |
| yarn（berry）   | `yarn config get cacheFolder`                     | `yarn.lock`               |
| bun             | `~/.bun/install/cache`（`BUN_INSTALL_CACHE_DIR`） | `bun.lock`                |
| pip             | `pip cache dir`                                   | `requirements*.txt`       |
| uv              | `~/.cache/uv`（`UV_CACHE_DIR`）                   | `uv.lock`                 |
| Rust / cargo    | `~/.cargo/registry`、`~/.cargo/git`               | `Cargo.lock`              |
| Gradle          | `~/.gradle/caches`、`~/.gradle/wrapper`           | `**/*.gradle*`            |
| Maven           | `~/.m2/repository`                                | `**/pom.xml`              |
| Bundler         | `bundle config get path` 或 `~/.bundle/cache`     | `Gemfile.lock`            |
| Playwright      | `~/.cache/ms-playwright`                          | 锁文件 + playwright 版本  |
| pre-commit      | `~/.cache/pre-commit`                             | `.pre-commit-config.yaml` |
| Terraform       | `TF_PLUGIN_CACHE_DIR` 指定的目录                  | `.terraform.lock.hcl`     |
| Docker 构建     | buildx 的 `type=gha`（不用 `actions/cache`）      | 由 buildx 自己管          |

规则不变：系统+架构开头、路径由工具给出、锁文件进 key、`restore-keys` 同前缀。单个缓存超过 1～2 GB 时要先量收益再决定（仓库总量只有 10 GB，大缓存会把小缓存挤掉）。

### 3.8 Wails3 / Wake 缓存（`.wails` 与用户级 artifacts 两处）

Wake 把**索引/工作区**和**产物 blob** 分两处存，只缓存其中一处等于没缓存：

| 位置   | 路径                                           | 内容                                                                              |
|--------|------------------------------------------------|-----------------------------------------------------------------------------------|
| 项目级 | `<项目根>/.wails`                              | 构建索引 `wake-index-v2.gob`（旧版 `wake-index.json`）、生成的绑定/输出与 receipt |
| 用户级 | `<UserCacheDir>/wails/wake/artifacts/<digest>` | 内容寻址的产物 blob（`payload`），给索引里的 digest 用                            |

`<UserCacheDir>` 是 Wake 自己用 `os.UserCacheDir()` 算出来的（源码 `internal/wake/cache/cache.go`：`artifactRoot = UserCacheDir()/wails/wake/artifacts`）。这两处路径不要手写、也不要按 OS 猜，用 `go tool wails3-wake-cli cache project` / `go tool wails3-wake-cli cache system` 取；索引里只保存 digest，**blob 不在时 Wake 直接回退成 miss 重建**，全新 runner 上只恢复 `.wails` 拿不到任何产物。

两处**分成两个独立缓存条目**，与 Go 的 module / build 缓存同一风格：各自 key 前缀，互不覆盖、互不拖累。代价是两者可能恢复到不同版本，但 Wake 按 digest 校验，blob 对不上只会回退 miss 重建，不会用错产物。实现见 `references/github-cache.yml` 的 `cache` job（`获取 Wails3 Wake 缓存目录` → 两条 `actions/cache`）。

- 两条 key 只差 `project-` / `artifacts-` 段，`hashFiles` 必须保持一致，避免两条命中不同版本的输入。
- 用 `go tool` 调，版本跟着 `go.mod` 走。`go.mod` 还没有 `tool` 声明时，先加进来（Go 1.24+）：

  ```bash
  go get -tool cnb.cool/dtapp/wails3-wake/cmd/wails3-wake-cli@latest
  ```

  这会在 `go.mod` 写入 `tool cnb.cool/dtapp/wails3-wake/cmd/wails3-wake-cli` 并更新 `go.sum`，之后 `go tool wails3-wake-cli cache project` 直接可用，CI 不必单独安装。
- `cache project` 从当前目录向上找 `wails.yaml`，输出 `<wails.yaml 目录>/.wails` 的绝对路径。缓存步骤在仓库根执行，`wails.yaml` 在子目录时先 `cd` 进去或给该步骤设 `working-directory`。
- `cache system` 输出 `os.UserCacheDir()/wails/wake`，产物 blob 在其下的 `artifacts/`。
- 用带参数的 `cache project` / `cache system` 取值；不带参数的 `cache` 会输出 `project: ...` / `system: ...` 两行带前缀内容，不适合直接塞进变量。
- 保存发生在 job 结束时：首次运行若 `artifacts` 还不存在，该路径会被跳过，不影响构建。
- key 以 `${{ runner.os }}-${{ runner.arch }}-wails3-wake-` 开头，接着是 `project-` / `artifacts-`，最后是输入文件 hash。
- 前缀已含系统与架构；按 Wake 构建 profile 区分缓存时，把 `${{ matrix.profile }}` 追加在架构之后。
- `hashFiles` 必须列全影响 Wake 缓存内容的输入：`wails.yaml`（构建配置与 formats）、`go.sum`、前端锁文件（上例是 `frontend/pnpm-lock.yaml`，前端在别处就换成实际路径）。少列一个就会命中过期产物。
- `restore-keys` 只回退到 profile 段为止，不要再缩到 `${{ runner.os }}-wails3-wake-project-` 之类：不同 profile 的产物不通用。
- 用户级 `artifacts` 是内容寻址的机器级目录（不在仓库里），同一 OS 上跨项目复用安全。
- 前端依赖仍走 3.2 / 3.3 的 pnpm / npm 缓存；Wake 缓存里是构建产物，两者不重复。
- `release/`、`dist/`、安装包（`.exe` / `.dmg` / `.AppImage` / `.deb` 等）一律不进缓存。
- 未命中或恢复失败时必须仍能构建成功（Wake 会自己重建），否则说明有产物被误当成了输入。

## 第 4 节：CNB 流水线实现

CNB 的缓存就是 `docker.volumes`：把构建节点上的目录挂进容器，流水线退出后目录保留、后续构建复用，**节点上按 Git 仓库隔离**。没有 key、没有 `restore-keys`、也没有 `hashFiles`，所以「锁文件变了换 key」这套在这里不存在，能不能安全复用全看目录本身是否内容寻址。

CNB 的配置入口是仓库根的 `.cnb.yml`，可用 `include` 拆到 `.cnb/workflows/*.yml`；每条流水线用 `docker` 声明镜像与 `volumes`，缓存就写在 `docker.volumes` 里。实现见 `references/cnb-cache.yml`。

`volumes` 写法是 `<group>:<path>:<type>` / `<path>:<type>` / `<path>`，`path` 支持绝对路径（`/` 开头）或相对于工作区的 `./` 路径，`type` 缺省 `copy-on-write`：

| type                      | 行为                                                      |
|---------------------------|-----------------------------------------------------------|
| `read-write` / `rw`       | 读写，并发写冲突由使用方处理，适合持久化数据              |
| `read-only` / `ro`        | 只读，写操作直接报错                                      |
| `copy-on-write` / `cow`   | 读写，变更在构建成功后合并，适合一致性缓存                |
| `copy-on-write-read-only` | 只读，变更在构建结束后丢弃（配合 `group` 做 MR 只读复用） |
| `data`                    | 临时数据卷，流水线结束自动清理，只在本次流水线内共享      |

第 1 节的缓存项在 CNB 的对应路径：

| 缓存项             | GitHub 侧                                             | CNB 卷路径                          |
|--------------------|-------------------------------------------------------|-------------------------------------|
| Go module          | `$(go env GOPATH)/pkg/mod`                            | `/go/pkg/mod`（只挂 `pkg/mod`）     |
| Go build 缓存      | `$(go env GOCACHE)`                                   | `/root/.cache/go-build`             |
| golangci-lint      | `$HOME/.cache/golangci-lint`                          | `/root/.cache/golangci-lint`        |
| pnpm store         | `pnpm config get store-dir`                           | `/root/.local/share/pnpm/store`     |
| npm 缓存           | `npm config get cache`                                | `/root/.npm`                        |
| Wails3 Wake 项目级 | `go tool wails3-wake-cli cache project`               | `./.wails`（相对工作区）            |
| Wails3 Wake 用户级 | `go tool wails3-wake-cli cache system` + `/artifacts` | `/root/.cache/wails/wake/artifacts` |

CNB 侧要守的规则：

- **只挂内容寻址目录**：`pkg/mod`、`store`、`go-build`、golangci-lint 缓存、Wake 的 `artifacts` 都按内容哈希分目录，累积才安全。`node_modules`、`vendor`、`dist`、`release` 这类整目录快照不要挂——没有 key 失效机制，旧内容会一直沿用。
- **路径以镜像里工具实际用的为准**：换基础镜像后用 `go env GOMODCACHE` / `go env GOCACHE` / `pnpm config get store-dir` / `npm config get cache` 核对一次。`/go` 或 `/go/bin` 不要整体挂，会盖住镜像预装的工具。
- **不要随便加 `group`**：不写 group 就是本仓库共用一份缓存；只有需要「MR 只读复用主分支缓存、不回写」时才写 `master:<path>:copy-on-write-read-only`，普通流水线保持 `<path>:copy-on-write`。
- **每个卷后面都跟一行注释**，写清它缓存什么、为什么只挂这个路径，方便后来人判断能否删。
- **`type` 按用途选**：需要缓存长大的用 `copy-on-write`；只读复用用 `copy-on-write-read-only`；跨 job 共享临时产物用 `data`（它会把容器内已有内容先复制进卷，不跨流水线保留）。
- **相对路径**以 `./` 开头、相对于工作区，正好用来挂 `.wails` 这种「在工作区里但要跨构建保留」的目录。
- 卷保留在构建节点上、按仓库隔离，不会像 GitHub 缓存那样按 key 或时间过期，体积要自己控制。

## 第 5 节：校验清单（写完逐条核对）

> GitHub 侧使用组合 Action 时，第 2～11 条由 Action 统一保证，只需核对第 1 条；CNB 侧与手写实现仍逐条核对。

1. 只保留了项目真实用到的缓存项：没有 Go 就没有 3.1，没有 pnpm 就没有 3.2，没有 npm 就没有 3.3，没有 golangci-lint 就没有 3.4，不是 Wails3 Wake 就没有 3.8；其它生态按 3.7 从 `references/github-extra-caches.yml` 取，不自己发明路径。
2. `GO_PATH_DIR` / `PNPM_STORE_DIR` / `NPM_CACHE_DIR` 与 Wails3 两处都有「获取 xxx 路径」步骤，且排在对应缓存步骤之前。
3. 所有 `path` 都来自工具自身（`go env`、`pnpm config get store-dir`、`npm config get cache`、`go tool wails3-wake-cli cache system`），没有凭空猜的路径。
4. 每个 key 都以 `${{ runner.os }}-${{ runner.arch }}` 开头；交叉编译矩阵追加了 matrix 维度；没有留下空维度。
5. 每个 `restore-keys` 与对应 key 同前缀（只差末尾 hash）。
6. 缓存步骤都在 `actions/checkout` 之后、「下载依赖 / 编译 / 分析」之前。
7. 没有同时开 `setup-go` / `setup-node` 的内置缓存与手写缓存。
8. 没有缓存 `node_modules`、`$(go env GOPATH)/bin`、`dist`、安装包或含凭据的文件（`.wails` 按 3.8 的受控方式缓存，且 key 里列全了 `wails.yaml` / `go.sum` / 前端锁文件）。
9. 片段头部保留了 `工作流缓存规范（workflow-cache-spec）<真实版本号>` 注释。
10. `actions/cache` 版本与仓库其它 workflow 一致。
11. 单个缓存明显偏大（超过 1～2 GB）时，确认收益大于它对 10 GB 总配额的挤占。
12. CNB 侧只挂内容寻址目录，没有挂 `node_modules` / `vendor` / `dist` / `release`。
13. CNB 卷路径与镜像里工具实际使用的路径一致（`/go/pkg/mod`、`/root/.cache/go-build`、`/root/.cache/golangci-lint`、`/root/.local/share/pnpm/store`、`/root/.npm`）。
14. Wails3 在 CNB 上两处都挂了：`./.wails` 与 `/root/.cache/wails/wake/artifacts`。
15. CNB 的 `volumes` 没有多加 `group` 前缀，每一条后面都有说明注释。

## 排障

### 日志一直 `Cache not found`

key 前缀在两次运行间不一致（比如一处写 `go-mod-`、另一处写 `golangci-`），或 `hashFiles` 在 checkout 之前被调用返回了空串。检查缓存步骤位置与前缀。

### 缓存命中了但依赖还是全量下载

缓存步骤排在 `install` / `go mod download` 之后，本次运行拿不到；把缓存步骤前移。

### `hashFiles(...)` 返回空字符串

文件没检出（缺 `checkout`、`sparse-checkout` 排除）、路径写错、或写成了绝对路径。`hashFiles` 只接受相对仓库根的模式。

### CNB 上依赖还是全量下载

卷路径与镜像里工具实际用的不一致（`GOMODCACHE` 不是 `/go/pkg/mod`、pnpm store 不在 `/root/.local/share/pnpm/store`），或把 `/go` 整体挂载把预装工具盖掉了。用 `go env`、`pnpm config get store-dir` 在该镜像里核对一次。

### CNB 缓存里带进了旧依赖

挂了非内容寻址目录（`node_modules`、`vendor`、`dist`），而 CNB 卷没有 key 失效机制。把该目录从 `volumes` 去掉，再换 `group` 或清理对应数据卷。

### pnpm 缓存命中但 `pnpm install` 仍然慢

缓存的是 store 不是 `node_modules`，命中只省下载，建链接仍要时间，属正常现象；想省链接时间应该用 `--frozen-lockfile` 保证锁文件一致，而不是缓存 `node_modules`。

### npm 缓存命中但 `npm ci` 仍然慢

同理，`_cacache` 里是 tarball，命中只省下载；`npm ci` 每次都要清空 `node_modules` 重新解包，这部分不在缓存范围内。

### 缓存隔几天就消失

GitHub 会清除 7 天未被访问的缓存条目，且仓库总量上限 10 GB、超出按最近访问时间淘汰。大缓存被挤掉是正常现象，不要依赖缓存保证构建正确性。

### PR 上永远 `Cache not found`，合并后才有

PR 触发的缓存属于该 PR 的 merge ref，只有该 PR 重跑能复用；默认分支的缓存才能被所有分支读到。这是 GitHub 的作用域机制，不是 key 写错。

### golangci-lint 缓存步骤一直被跳过

`if` 里引用了不存在的 `steps.<id>.outputs.skip`（典型是从带 `ci-dedup-action` 的仓库抄来的）。删掉该 `if` 或换成项目真实的跳过条件。

### Wake 缓存命中后仍然全量重建

只缓存了项目里的 `.wails`，没缓存用户级 `artifacts`：索引里只有 digest，blob 不在就回退成 miss。两条缓存（`wails3-wake-project` 与 `wails3-wake-artifacts`）都要有，见 3.8。

### Wake 缓存命中后构建报绑定缺失 / 版本不对

`hashFiles` 漏了影响缓存内容的输入（常见是只写 `go.sum`，漏了 `wails.yaml` 或前端锁文件），或 `restore-keys` 缩得太短、跨 profile 回退。补齐输入文件、把回退范围收回到 profile 段即可。

## 附带资源

- `references/github-cache.yml`：GitHub Actions 的缓存实现，单个 `cache` job 内按顺序排好 Go、pnpm、npm、golangci-lint、Wails3 各段缓存步骤。
- `references/github-extra-caches.yml`：其它生态的缓存实现（yarn / bun / pip / uv / cargo / gradle / maven / bundler / playwright / pre-commit / terraform / Docker buildx），按项目技术栈取用。
- `references/cnb-cache.yml`：CNB 的缓存实现，即 `master.push` 流水线里的 `docker.volumes` 清单。
