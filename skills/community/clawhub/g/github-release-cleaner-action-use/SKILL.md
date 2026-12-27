---

name: github-release-cleaner-action-use

slug: github-release-cleaner-action-use

displayName: GitHub Release / Tag 清理 Action 使用

version: '1.3.5'

summary: 配置、预演和排障 GitHub Release Cleaner Action。

license: MIT

description: "帮助用户在 GitHub Actions 中直接配置 dtapps/release-cleaner-action，按数量、天数、数量与天数或正则预演和清理 Release，并可独立清理 Git Tag。适用于 with 参数选择、工作流配置、预演核对、真实删除确认及权限和删除失败排障。"

---

# GitHub Release Cleaner Action 使用

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub Release / Tag 清理 Action 使用（github-release-cleaner-action-use）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

帮助终端用户在已有 GitHub 项目中直接使用 Action：

`dtapps/release-cleaner-action@main`

只处理 Action 配置和使用，不涉及源码构建或插件开发。生产环境建议将 `@main` 替换为已验证的版本 Tag 或 commit SHA。

## Go 库引用

本 skill 只覆盖 Action 的配置与使用。如果需要在自有 Go 项目中直接调用清理逻辑，改用 `github.com/dtapps/release-cleaner-action/pkg/cleaner` 的 `cleaner.Run`；参数与 Action 的 `mode` / `keep` / `days` / `regex` / `protect` / `prefix` / `delete_git_tag` / `dry_run` 一一对应，详见 README 的「作为 Go 库使用」。

## 配置前确认

- 确认目标仓库和要清理的 Release 范围。
- 确认使用 `by_count`、`by_days`、`by_count_days` 还是 `regex`。
- 确认 `protect` 能覆盖正式版、`latest`、`stable` 等必须保留的版本。
- 仓库存在多个子项目版本时，确认是否需要用 `prefix` 限定清理范围。
- 默认只清理 Release；只有用户明确要求时才设置 `delete_git_tag: true`。
- 首次运行和每次修改规则后，都先设置 `dry_run: true`。

## 权限

- 在 Workflow 或 Job 中声明 `contents: write`。
- 默认使用平台注入的 `${{ github.token }}`，不要写进 YAML 或日志。
- 默认 Token 受仓库策略限制时，可通过 Secret 传入具备写权限的 PAT。

```yaml
permissions:
  contents: write
```

## 参数

| 参数             | 默认值                | 说明                                                                 |
|------------------|-----------------------|----------------------------------------------------------------------|
| `token`          | `${{ github.token }}` | 具有 `contents: write` 权限的 GitHub Token                           |
| `cli_version`    | `latest`              | 要执行的 CLI 版本（Release tag，如 `v1.2.3`），`latest` 为最新正式版 |
| `mode`           | `by_count`            | 清理模式：`by_count` / `by_days` / `by_count_days` / `regex`         |
| `config_file`    | 自动读取              | YAML 配置文件路径（仅 `.yml` / `.yaml`），未传入时读取默认配置文件   |
| `keep`           | `5`                   | `by_count` / `by_count_days` 下保留最近多少个未受保护版本，非负整数  |
| `days`           | `30`                  | `by_days` / `by_count_days` 下保留多少天内的版本，非负整数           |
| `regex`          | 空                    | `regex` 模式下必填，匹配要删除的版本名                               |
| `protect`        | 见下方                | 保护名单正则，匹配的版本不会删除                                     |
| `prefix`         | 空                    | 版本名称前缀，非空时只处理该前缀的 Release / Tag                     |
| `delete_git_tag` | `false`               | 是否同时独立清理 Git Tag                                             |
| `dry_run`        | `true`                | 是否只输出计划、不执行删除                                           |

默认保护正则：

```yaml
protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
```

布尔值使用 `true` / `false`。正则默认按子串匹配，需要完整匹配时使用 `^` 和 `$`。不要把 `protect` 留空作为关闭保护的方法；空值会使用默认保护正则。

## 配置文件

可选使用 YAML 配置文件（未传 `config_file` 时读取 `.github/release-cleaner.yml`，不存在再读取 `.github/release-cleaner.yaml`，也可用 `config_file` 指定，仅支持 `.yml` / `.yaml`）：

- 全局配置直接写在顶层；`modes` 下按 `by_count` / `by_days` / `by_count_days` / `regex` 细分，覆盖全局同名参数。
- 优先级：with 参数 > `modes` 中当前模式 > 全局配置 > 内置默认值。
- 可配置项：`keep`、`days`、`regex`、`protect`、`prefix`、`delete_git_tag`、`dry_run`；`prefix` 只支持全局配置，写在 `modes` 下会报错。
- 配置文件可选：文件不存在时按内置默认值运行，不报错。
- 未知字段和未知模式名会报错；执行日志会标注每个参数的实际来源。

## 清理规则

- `by_count`：保留最近 N 个未受保护版本，删除更早版本；受保护版本不占用保留名额。
- `by_days`：保留 N 天内的未受保护版本，删除更早版本。
- `by_count_days`：同时设置 `keep` 和 `days`，只有既超出最近 N 个名额、又早于 D 天的未受保护版本才删除；满足任一条件就保留，比单独用 `by_count` / `by_days` 删得更少。
- `regex`：删除名称匹配 `regex` 且未命中 `protect` 的版本，不依赖版本时间。
- `prefix`：非空时只处理该前缀的 Release 和 Git Tag（如 `lib-`），且 `protect` 与 `regex` 匹配去掉前缀后的名称部分；`by_count` / `by_days` / `by_count_days` 只统计前缀内的版本，前缀外的版本缺时间不会报错。prefix 为空时，`by_count` / `by_days` / `by_count_days` 自动跳过「前缀-v版本号」形式的子项目版本（如 `lib-v1.0.0`）并在日志标注；`regex` 模式按显式正则匹配、不跳过。
- `protect` 始终优先，匹配的 Release 和 Tag 都不会删除。
- Release 与 Git Tag 分别筛选，先删 Release 再删 Git Tag。
- 同名 Release 删除失败时，对应 Git Tag 会跳过删除并在日志中标注，避免留下 Release 还在、Tag 已删的不一致状态；其余 Tag 不受影响。
- 同名 Release 刚删除成功时，Tag 删除失败会自动重试（最多 2 次，间隔 3 秒）；重试仍失败才计入失败项。
- 开启 Tag 清理后，没有对应 Release 的 Tag 也会参与判断。
- `by_days` 和 `by_count_days` 优先使用 `TZ` 指定时区，未设置时使用运行环境本地时区，无法获取时回退 UTC。

## 输出

执行前会把解析后的输入参数打印到标准错误输出（Token 已脱敏为 `******`，每个参数标注来源），便于核对配置是否按预期优先级生效。

## 配置示例

各模式的完整示例（预演 → 真实删除、同时清理 Tag、配置文件写法、排障）见 `examples/` 目录。使用时将 Step 合并到项目现有 Job 的 `steps` 中，不要覆盖其他步骤，并确保 Job 已有 `contents: write` 权限。

- [examples/by_count.md](examples/by_count.md)：按数量保留
- [examples/by_days.md](examples/by_days.md)：按天数保留
- [examples/by_count_days.md](examples/by_count_days.md)：数量与天数同时满足才删
- [examples/regex.md](examples/regex.md)：按正则匹配

`by_count_days` 同时受 `keep` 与 `days` 约束，示例：

```yaml
with:
  mode: by_count_days
  keep: 5
  days: 30
  protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
  delete_git_tag: false
  dry_run: true
```

## 预演与真实删除

1. 使用 `dry_run: true` 运行工作流。
2. 先核对日志开头的入参回显（每个参数标注来源：ci / mode 配置 / 全局配置 / 默认值），确认 `mode`、`keep`/`days`、`protect`、`prefix`、`delete_git_tag` 和 `dry_run` 是否按预期优先级生效。
3. 查看日志中的“共发现”和“计划删除”，核对每个候选 Release 和 Tag。
4. 向用户展示候选清单，确认目标仓库、规则和是否删除 Tag。
5. 用户明确确认后，仅将 `dry_run` 改为 `false`，不要同时修改其他参数。
6. 检查最终“成功 / 失败”计数；有失败时修正问题并重新预演。

## 排障

### 没有删除任何版本

检查：

1. `dry_run` 是否为 `true`。
2. 版本是否全部命中 `protect`。
3. 仓库中是否存在符合规则的版本。
4. 是否想清理 Tag，但 `delete_git_tag` 仍为 `false`。

### 403 Forbidden

检查 Workflow 或 Job 的 `permissions: contents: write`，确认 Token 属于目标仓库且具备写权限；默认 Token 受限时改用 PAT。

### Git Tag 缺少有效时间

`by_count`、`by_days` 和 `by_count_days` 需要版本时间。检查同名 Release 创建时间或 Tag 关联提交时间；如果版本命名明确，也可改用精确的 `regex` 模式。

### 部分删除失败

Action 会继续处理其余候选，但最终返回失败。同名 Release 删除失败时，对应 Git Tag 会跳过删除并在日志中标注“跳过”。根据日志定位失败的 Release 或 Tag，检查权限和资源状态；不要用 `continue-on-error: true` 掩盖失败。
