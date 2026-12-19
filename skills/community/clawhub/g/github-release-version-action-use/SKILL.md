---

name: github-release-version-action-use

slug: github-release-version-action-use

displayName: GitHub Release 处理版本 Action 使用

version: '1.2.2'

summary: 在 GitHub Actions 中解析发版版本号（含 lib-v1.2.3 等名称前缀形式）、空版本自动生成时间戳、推导 nightly，并校验版本号与 Git Tag。

license: MIT

description: "帮助用户在 GitHub Actions 中配置 dtapps/release-version-action，解析正式版和 rc、beta、alpha、nightly 版本，支持「名称-版本」形式的名称前缀版本号（parse-prefix / validate-prefix，nightly 推导与新旧比较只看同前缀 Tag），空版本按本地时区生成 vYYYYMMDDHHmmss 时间戳版本号，推导 nightly 版本号，并校验版本号与 Git Tag。适用于 with 参数选择、空版本默认策略、步骤输出映射、nightly 基版本与回退策略配置、重复 Tag 校验及权限和 Git 失败排障。"

---

# 使用 GitHub Release Version Action

## 模板标识

本 SKILL 对应的配置模板名为：**GitHub Release 处理版本 Action 使用（github-release-version-action-use）{{version}}**。项目落地时必须在生成的配置片段头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成配置片段）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 适用范围

在已有 GitHub 项目中使用 Action：

`dtapps/release-version-action@main`

- `mode: parse`：归一化版本号、识别预发布渠道、推导 nightly，并输出版本和提交信息；`version` 为空时自动生成时间戳版本号。
- `mode: validate`：校验具体版本号与 Git Tag，检查重复 Tag 和正式版新旧关系。
- `mode: parse-prefix` / `mode: validate-prefix`：按「名称-版本」形式（如 `lib-v1.2.3`）解析或校验，nightly 推导与新旧比较只看同前缀（`lib-*`）Tag；`version` 为空直接报错。

只处理 Action 配置和使用，不涉及源码构建。生产环境建议将 `@main` 替换为已验证的版本 Tag 或 commit SHA。

## 配置前确认

- 确认目标仓库、版本号来源和发布渠道。
- 可选配置文件（不传 `config_file` 时依次探测 `.github/release-version.yml`、`.github/release-version.yaml`；只支持 `.yml` / `.yaml`）：全局参数放顶层，`parse:` / `validate:` 分段按模式细分；优先级为 with 参数 > mode 分段 > 全局段 > 默认值。文件不存在不算错误。
- monorepo / 子项目场景确认是否使用 `parse-prefix` / `validate-prefix`；此时 `version` 必须是「名称-版本」形式（如 `lib-v1.2.3`），`lib-nightly` 也合法。
- `version` 为空或全是空白时：默认（`default_nightly: false`）按本地时区生成 `vYYYYMMDDHHmmss`；设置 `default_nightly: true` 则推导 nightly（等价于显式传 `version: nightly`）。
- 自动推导 nightly 前，确认使用最近正式版 Tag，还是显式指定 `nightly_base_version`。
- 没有正式版 Tag 时，确认 `nightly_fallback` 策略；不确定基准时使用 `error`。
- `validate` 必须接收 `parse` 输出的具体 Tag，不能直接传裸 `nightly`。
- 只有需要同日重跑并覆盖同名 nightly Tag 时，才设置 `allow_existing_nightly: true`。
- Action 不会执行 `git checkout`，也不会创建、删除或移动 Release / Tag；这些动作由调用方工作流负责。

## 权限与安全

- 声明 `permissions: contents: read`，不要授予不必要的写权限。
- 建议先使用 `actions/checkout@v4`，并设置 `fetch-depth: 0`。
- `fetch_tags: true` 使用检出仓库的 Git 凭据拉取远端 Tag；离线或没有远端时设置为 `false`。
- `validate` 和自动推导 nightly 需要可访问的 Git 仓库，运行环境必须安装 `git`。
- Action 自动设置 `safe.directory` 和 `GIT_TERMINAL_PROMPT=0`，避免容器属主差异和交互式认证阻塞。
- Git 参数通过参数数组传递，不把版本号拼接进 shell 命令。

```yaml
permissions:
  contents: read
```

## 参数

GitHub Actions 会将 `with` 参数注入为 `INPUT_*` 环境变量。布尔值使用 `true` / `false`。

| 参数                     | 类型    | 默认值              | 说明                                                                                                                                                                                                                                           |
|--------------------------|---------|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `cli_version`            | string  | `latest`            | 要执行的 CLI 版本（Release tag，如 `v1.2.3`）；`latest` 表示最新正式版                                                                                                                                                                         |
| `mode`                   | string  | 无，必填            | `parse` / `parse-prefix` / `validate` / `validate-prefix`                                                                                                                                                                                      |
| `version`                | string  | 自动生成            | 待解析或校验的版本号；为空或全是空白时：`default_nightly: false`（默认）按本地时区生成 `vYYYYMMDDHHmmss`（如 `v20260407144938`）；`default_nightly: true` 推导 nightly（等价于显式传 `nightly`）。前缀模式（`*-prefix`）不接受空版本，直接报错 |
| `commit`                 | string  | `${{ github.sha }}` | 仅 `parse`：只接受 40 位小写十六进制 SHA；非法值按空字符串输出                                                                                                                                                                                 |
| `default_nightly`        | boolean | `false`             | 仅影响空版本：为 `true` 时空版本等价于显式设置 `version: nightly`；版本号非空时原样解析，不受该开关影响                                                                                                                                        |
| `nightly_base_version`   | string  | `""`                | nightly 基版本 `X.Y.Z`；设置后不再读取 Git Tag，并在补丁号上加一                                                                                                                                                                               |
| `nightly_date`           | string  | `""`                | 覆盖 nightly 日期，格式 `YYYYMMDD`；未设置时取 `nightly.YYYYMMDD` 中的日期，再回退到当天                                                                                                                                                       |
| `nightly_fallback`       | string  | `zero`              | 找不到正式版 Tag 时的策略，见下文                                                                                                                                                                                                              |
| `fetch_tags`             | boolean | `true`              | 是否尽力执行 `git fetch --tags --quiet --force`；失败只告警，继续使用本地 Tag                                                                                                                                                                  |
| `allow_existing_nightly` | boolean | `false`             | 校验时是否允许同名 nightly Tag 已存在；对其他渠道无效                                                                                                                                                                                          |
| `config_file`            | string  | `""`                | 配置文件路径，只支持 `.yml` / `.yaml`；未传入时依次读取 `.github/release-version.yml`、`.github/release-version.yaml`；文件不存在时按默认值继续，存在但内容非法时失败                                                                          |

### 配置文件

不传 `config_file` 时依次探测 `.github/release-version.yml`、`.github/release-version.yaml`，取第一个存在的文件；传了 `config_file` 时只读该路径，且扩展名必须是 `.yml` / `.yaml`。无论探测还是指定，文件不存在都不报错，按默认值继续（配置文件不是必需的）；存在但内容非法（未知键、无法解析的行）时直接失败。配置内容分两层：顶层为全局参数，`parse:` / `validate:` 分段只对对应模式生效，键名与全局一致。

优先级（从高到低，逐级覆盖）：with 参数 > 配置文件 `mode` 分段 > 配置文件全局段 > 内置默认值。前缀模式沿用同名分段：`parse-prefix` 读 `parse:`，`validate-prefix` 读 `validate:`。

支持的键与 `with` 参数一致：`version`、`commit`、`default_nightly`、`nightly_base_version`、`nightly_date`、`nightly_fallback`、`fetch_tags`、`allow_existing_nightly`；`mode` 不能在配置文件中设置，Git 仓库路径由 `actions/checkout` 检出位置决定，不支持 `workspace` 键。Action 仓库根目录提供了三个示例：`release-version.example.yml`（全量参数）、`release-version.nightly.example.yml`（定时 nightly）、`release-version.timestamp.example.yml`（空版本时间戳）。

```yaml
# .github/release-version.yml
default_nightly: true
fetch_tags: true

parse:
  fetch_tags: true

validate:
  allow_existing_nightly: true
```

### nightly_fallback

仅在未设置 `nightly_base_version`，且仓库找不到严格匹配 `vX.Y.Z` / `VX.Y.Z` 的正式版 Tag 时生效：

| 值                   | 行为                                                                                       |
|----------------------|--------------------------------------------------------------------------------------------|
| `zero`               | 从 `0.0.0` 开始，补丁号加一，生成 `v0.0.1-nightly.YYYYMMDD`                                |
| `prerelease`         | 取数值最大的预发布版本核心，不增加补丁号；没有预发布 Tag 时回退到 `zero`                   |
| `prerelease_bump`    | 取数值最大的预发布版本核心，并增加补丁号；没有预发布 Tag 时回退到 `zero`                   |
| `prerelease_or_zero` | 优先取数值最大的预发布版本核心且不增加补丁号；没有预发布 Tag 时使用 `0.0.0` 且不增加补丁号 |
| `error`              | 直接失败，避免缺少正式版基准时生成错误的 nightly 版本                                      |

## 版本号规则

- 删除输入中的所有空白字符；删除后为空时：`default_nightly: false`（默认）按本地时区生成 `vYYYYMMDDHHmmss`，`default_nightly: true` 推导 nightly。
- `default_nightly` 只影响空版本；版本号非空时原样解析，不受该开关影响。
- 只允许字母、数字以及 `.`、`_`、`+`、`-`。
- 输入不以 `v` 或 `V` 开头时补充小写 `v`；已有大写 `V` 会保留。
- 根据末尾的 `-rc`、`-beta`、`-alpha`、`-nightly` 识别渠道，大小写不敏感。
- 未命中上述后缀的版本按正式版处理，例如 `v1.2.3-hotfix` 的 `channel` 为 `stable`。
- 这是兼容现有发布脚本的白名单规则，不是严格的 SemVer 校验器。

| 输入                      | 输出 Tag                  | prerelease | channel    |
|---------------------------|---------------------------|------------|------------|
| 空或全是空白              | 见 `default_nightly` 说明 | 视开关而定 | 视开关而定 |
| `1.2.3`                   | `v1.2.3`                  | `false`    | `stable`   |
| `V1.2.3-RC.1`             | `V1.2.3-RC.1`             | `true`     | `rc`       |
| `v1.2.3-beta.2`           | `v1.2.3-beta.2`           | `true`     | `beta`     |
| `v1.2.3-alpha.1.2`        | `v1.2.3-alpha.1.2`        | `true`     | `alpha`    |
| `v1.2.3-nightly.20261128` | `v1.2.3-nightly.20261128` | `true`     | `nightly`  |
| `v1.2.3-hotfix`           | `v1.2.3-hotfix`           | `false`    | `stable`   |
| `nightly`                 | 自动推导                  | `true`     | `nightly`  |
| `nightly.20261128`        | 使用指定日期自动推导      | `true`     | `nightly`  |

普通版本解析不需要 Git 仓库。只有输入为 `nightly` / `nightly.YYYYMMDD` 且未设置 `nightly_base_version` 时，才会读取仓库 Tag。未指定 nightly 日期时，优先使用 `TZ`，其次使用运行环境本地时区，均不可用时回退 UTC。`head_commit` / `commit_full` / `commit_short` 是尽力输出：读取 Git HEAD 失败时省略，不影响普通版本解析。

## parse-prefix 模式

`parse-prefix` 与 `parse` 的逻辑、输出规则一致，额外支持「名称-版本」形式版本号，用于子项目 / monorepo 场景。`version` 为空直接报错。

- 输入必须能拆成「名称-版本」：版本部分为 `[vV]X.Y.Z` 或 `X.Y.Z`（至少两段数字），可带 `-rc.1` / `+build` 等后缀；名称只允许字母、数字以及 `.`、`_`、`+`、`-`。
- 版本部分不以 `v` / `V` 开头时补充小写 `v`；已有大写 `V` 会保留。
- `名称-nightly` / `名称-nightly.YYYYMMDD` 按 `parse` 的 nightly 规则推导，但基版本只从同前缀（`名称-vX.Y.Z`）的 Tag 中查找，产出的 Tag 也带上前缀；`nightly_base_version` 仍传裸版本 `X.Y.Z`。

| 输入                   | 输出 Tag                  | prerelease | channel   | name     |
|------------------------|---------------------------|------------|-----------|----------|
| `lib-v1.2.3`           | `lib-v1.2.3`              | `false`    | `stable`  | `lib`    |
| `lib-1.2.3`            | `lib-v1.2.3`              | `false`    | `stable`  | `lib`    |
| `lib-1.2.3-rc.1`       | `lib-v1.2.3-rc.1`         | `true`     | `rc`      | `lib`    |
| `my-app-v1.2.3`        | `my-app-v1.2.3`           | `false`    | `stable`  | `my-app` |
| `lib-nightly`          | 自动推导（只看 `lib-v*`） | `true`     | `nightly` | `lib`    |
| `lib-nightly.20261128` | 指定日期自动推导          | `true`     | `nightly` | `lib`    |

`tag` 输出保留完整的前缀 Tag；`version` / `version_base` / `version_pkg` 只含版本部分。仓库同时有 `lib-v1.2.3` 和 `app-v5.0.0` 时，`lib-nightly` 推导出的基版本是 `1.2.4`，不受 `app-v5.0.0` 影响。`validate-prefix` 的重复 Tag 检测与正式版新旧比较同样只看同前缀 Tag，输出不带 `name`（前缀已包含在 `tag` 中）。

## 输出

通过 `${{ steps.<step-id>.outputs.<output-name> }}` 读取。

执行前会把解析后的输入参数打印到标准错误输出（含 `config_file` 及其加载状态），便于核对 `with` 注入的配置；标准输出只用于解析或校验结果。空版本会显示为解析后的默认值（时间戳或 `nightly`）。

### parse

| 输出           | 说明                                                          |
|----------------|---------------------------------------------------------------|
| `tag`          | 归一化后的 Git Tag / Release 版本号                           |
| `version`      | 去掉 `v` / `V` 前缀的版本号                                   |
| `prerelease`   | `true` / `false`                                              |
| `version_type` | `正式版` / `预发布`                                           |
| `channel`      | `stable` / `rc` / `beta` / `alpha` / `nightly`                |
| `version_base` | 三段数字打包基版本                                            |
| `version_pkg`  | 将 `-` 替换为 `~` 的打包版本                                  |
| `pre_note`     | 人类可读的版本摘要，与日志中的摘要一致                        |
| `commit`       | 上游 `commit` 输入；只接受 40 位小写十六进制 SHA，否则为 `""` |
| `head_commit`  | 当前 `HEAD` 的完整提交 SHA；仅在工作区可读取 Git HEAD 时输出  |
| `commit_full`  | 同 `head_commit`，用于兼容需要全量 SHA 的工作流               |
| `commit_short` | 当前 `HEAD` 的短提交 SHA；仅在工作区可读取 Git HEAD 时输出    |
| `nightly_base` | 仅自动推导 nightly 时输出，表示加一后的基版本，例如 `1.2.10`  |
| `name`         | 仅 `parse-prefix`：名称前缀，例如 `lib-v1.2.3` 输出 `lib`     |

### validate

仅在校验通过时输出：

| 输出            | 说明                                                |
|-----------------|-----------------------------------------------------|
| `validated`     | 固定为 `true`                                       |
| `tag`           | 归一化后的 Tag                                      |
| `prerelease`    | `true` / `false`                                    |
| `tag_exists`    | 同名 Tag 是否存在；允许覆盖的 nightly 场景为 `true` |
| `latest_stable` | 数值最大的严格正式版 Tag；没有时为 `""`             |
| `tag_commit`    | 同名 Tag 指向的完整提交 SHA；Tag 不存在时为 `""`    |
| `head_commit`   | 当前 `HEAD` 的完整提交 SHA                          |

## 配置示例

按模式划分的完整配置示例见 [examples/](examples/) 目录：`parse.md`、`validate.md`、`parse-prefix.md`、`validate-prefix.md`。

## 校验规则

- 同名正式版、`rc`、`beta`、`alpha` Tag 已存在时失败，避免重复发布或移动历史 Tag。
- 同名 nightly Tag 已存在时，只有 `allow_existing_nightly: true` 才通过。
- 正式版按 major / minor / patch 数值比较，不使用字符串排序。
- “最近正式版”只认严格的 `vX.Y.Z` / `VX.Y.Z` Tag，忽略预发布、四段版本及格式不完整的历史 Tag。
- 预发布版本不与正式版比较新旧，例如已有 `v2.0.0` 时仍可发布 `v1.0.0-rc.1`。
- 自动生成的时间戳版本按正式版处理；它不是严格的 `vX.Y.Z`，因此不与最近正式版做新旧比较。
- 参数非法、Git 命令失败、Tag 重复或正式版版本过旧都会以非零退出码结束。

## 排障

### 空版本报“找不到任何正式版 tag，推不出 nightly 版本号”

空版本默认（`default_nightly: false`）生成 `vYYYYMMDDHHmmss`；只有 `default_nightly: true` 或显式传 `version: nightly` 才会推导 nightly。出现该错误说明推导 nightly 时仓库没有严格正式版 Tag。请设置 `nightly_base_version`、调整 `nightly_fallback`，或改回时间戳版本号策略。校验阶段应传 `parse` 输出的 tag，不要继续留空，否则会再次走空版本逻辑。

### 解析 nightly 提示需要 Git 仓库或基版本

自动推导 nightly 需要最近正式版 Tag。检查工作区是否是 Git 仓库，或显式设置 `nightly_base_version`。设置后不再读取仓库 Tag。

### 拉取 Tag 失败

`fetch_tags` 是尽力执行，失败后继续使用本地 Tag，并输出提示。如果本地 Tag 不完整，校验结果可能不完整；需要完整基准时应确保检出仓库、Git 凭据和远端访问正常，离线场景可设置 `fetch_tags: false`。

### 校验 nightly 提示不能重复发布

`allow_existing_nightly` 默认是 `false`。只有需要同日重跑并覆盖同名 nightly Tag 时，才显式设置为 `true`，并确认后续步骤会删除并重建同名 Release / Tag。

### 正式版提示比已有版本旧

数值比较发现待发布版本小于本地最近正式版。预发布渠道不会执行这项比较；如果确实需要回退正式版，应人工确认历史版本策略，而不是绕过校验。

### 仓库没有正式版 Tag

`nightly_fallback` 默认按 `zero` 策略生成 `v0.0.1-nightly.YYYYMMDD`。可改为 `prerelease` 使用最近预发布核心，或改为 `error` 明确失败。

### 403 Forbidden

检查 Workflow 或 Job 的 `permissions: contents: read`，并确认默认 Token 可以访问目标仓库。拉取私有仓库 Tag 还需要有效的检出凭据。
