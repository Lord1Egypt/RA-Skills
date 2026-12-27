---

name: use-cnb-release-cleaner

slug: use-cnb-release-cleaner

displayName: CNB Release / Tag 清理插件使用

version: '1.2.5'

summary: "在 CNB 流水线中配置、预演和清理 Release，并可独立清理 Git Tag。"

license: MIT

description: "帮助用户在 CNB 项目的 .cnb.yml 中配置流水线阶段，预演和清理 Release，并可独立清理 Git Tag。适用于流水线参数选择、阶段配置、预演核对、真实删除确认及权限和删除失败排障。"

---

# 使用 CNB Release Cleaner

## 模板标识

本 SKILL 对应的配置模板名为：**CNB Release / Tag 清理插件使用（use-cnb-release-cleaner）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

帮助终端用户在已有 CNB 项目中直接使用官方插件：

`docker.cnb.cool/dtapp/plugins/release-cleaner:latest`

只处理插件配置和使用，不涉及源码构建或插件开发。

## 配置前确认

- 确认目标 CNB 仓库和要清理的 Release 范围。
- 确认使用 `by_count`、`by_days`、`by_count_days` 还是 `regex`。
- 确认 `protect` 能覆盖正式版、`latest`、`stable` 等必须保留的版本。
- 默认只清理 Release；只有用户明确要求时才设置 `delete_git_tag: true`。
- 首次运行和每次修改规则后，都先设置 `dry_run: true`。

## 权限

- CNB 仓库角色需要管理员及以上。
- Token 需要 `repo-contents:rw` 和 `repo-code:rw` 权限。
- 使用 CNB 平台自动注入的 `CNB_TOKEN`，不要写进 YAML 或日志。

## 参数

| 参数             | 默认值             | 说明                                                                |
|------------------|--------------------|---------------------------------------------------------------------|
| `mode`           | `by_count`         | 清理模式：`by_count` / `by_days` / `by_count_days` / `regex`        |
| `config_file`    | 空（自动探测）     | 配置文件路径，仅支持 `.yml` / `.yaml`                               |
| `keep`           | `5`                | `by_count` / `by_count_days` 下保留最近多少个未受保护版本，非负整数 |
| `days`           | `30`               | `by_days` / `by_count_days` 下保留多少天内的版本，非负整数          |
| `regex`          | 空                 | `regex` 模式下必填，匹配要删除的版本名                              |
| `protect`        | `^(v\d+\.\d+\.\d+` | `latest`                                                            |
| `prefix`         | 空                 | 版本名称前缀，非空时只处理该前缀的 Release / Tag                    |
| `delete_git_tag` | `false`            | 是否同时独立清理 Git Tag                                            |
| `dry_run`        | `true`             | 是否只输出计划、不执行删除                                          |

## 配置文件

可选使用 YAML 配置文件（`config_file` 留空时依次探测 `.cnb/release-cleaner.yml`、`.cnb/release-cleaner.yaml`）：

- 全局配置直接写在顶层；`modes` 下按 `by_count` / `by_days` / `by_count_days` / `regex` 细分，覆盖全局同名参数。
- 优先级：CI settings > `modes` 中当前模式 > 全局配置 > 内置默认值。
- 可配置项：`keep`、`days`、`regex`、`protect`、`prefix`、`delete_git_tag`、`dry_run`；`prefix` 只支持全局配置，写在 `modes` 下会报错。
- 配置文件不是必需的：默认文件或显式指定的文件不存在都只提示、不报错，直接按内置默认值继续。
- 只识别 `.yml` / `.yaml` 后缀，显式指定其他后缀会报错。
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
- 同名 Release 刚删除成功时，Tag 删除失败会自动重试（最多 2 次，间隔 3 秒），以规避 CNB 侧解除关联的延迟；重试仍失败才计入失败项。
- 开启 Tag 清理后，没有对应 Release 的 Tag 也会参与判断。

## 配置示例

将阶段合并到项目 `.cnb.yml` 现有事件的 `stages` 中，不要覆盖其他阶段。

按模式的完整示例见 [examples/](examples/) 目录：[by_count.md](examples/by_count.md)、[by_days.md](examples/by_days.md)、[regex.md](examples/regex.md)。

`by_count_days` 同时受 `keep` 与 `days` 约束，示例：

```yaml
settings:
  mode: by_count_days
  keep: 5
  days: 30
  protect: '^(v\d+\.\d+\.\d+|latest|stable)$'
  delete_git_tag: false
  dry_run: true
```

## 预演与真实删除

1. 使用 `dry_run: true` 运行流水线。
2. 执行前会把解析后的输入参数打印到标准错误输出（Token 已脱敏，每个参数标注来源），先核对 `mode`、`keep`/`days`、`protect`、`prefix`、`delete_git_tag` 和 `dry_run` 是否按预期优先级生效。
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

检查仓库角色和 Token 权限，确认 Token 属于目标仓库且具备 `repo-contents:rw`、`repo-code:rw`。

### Git Tag 缺少有效时间

`by_count`、`by_days` 和 `by_count_days` 需要版本时间。检查同名 Release 创建时间或 Tag 关联提交时间；如果版本命名明确，也可改用精确的 `regex` 模式。

### 部分删除失败

插件会继续处理其余候选，但最终返回失败。根据日志定位失败的 Release 或 Tag，检查权限和资源状态；不要用 `allowFailure: true` 掩盖失败。
