---

name: goreleaser-packaging-spec-all-arch-cli

slug: goreleaser-packaging-spec-all-arch-cli

displayName: GoReleaser 打包规范（全部架构 CLI）

version: '1.2.9'

summary: 面向 Golang CLI 项目、覆盖 Go 工具链支持全部架构的 GoReleaser 归档产物命名、版本与校验规格。

license: MIT

description: "面向 Golang CLI 项目，定义 GoReleaser 打包产物的命名模板、版本写法与完整性校验，作为对外契约；覆盖 linux、darwin、windows 全部受支持架构，只产出归档。"

display_name: "GoReleaser 打包规范（全部架构 CLI）"

display_name_en: "GoReleaser Packaging Spec (All-Arch CLI)"

description_zh: "面向 Golang CLI 项目，覆盖 Go 工具链支持的全部 linux/darwin/windows 架构，只产出归档与 SHA256SUMS。"

description_en: "For Go CLI projects: covers every supported linux/darwin/windows architecture, producing archives and SHA256SUMS only."

---

# GoReleaser 打包规范（全部架构 CLI）

> 适用范围：本规范**仅用于 Golang（Go）CLI 项目**，不是通用打包规范；非 Go 项目不适用。
>
> 本文档为打包产物的实现规格。任何 AI 在实现或修改打包流程前，必须先完整读取本文档，并严格遵循其中的命名、版本与校验规则。偏离即视为错误实现。

## 模板标识

本 SKILL 对应的 `goreleaser.yaml` 模板名为：**GoReleaser 打包规范（全部架构 CLI）（goreleaser-packaging-spec-all-arch-cli）{{version}}**。项目落地时必须在 `.goreleaser.yaml` 头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成 `.goreleaser.yaml`）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 附带资源

以下文件是**可直接套用的模板**，用前按项目替换 `<APP>` 即可。

- `references/goreleaser.yaml`：GoReleaser 配置模板，按 OS 分成 3 个 `builds` 条目，各自列出该 OS 支持的全部架构（§2.1）；含主程序归档（`archives`）与 `checksum`。替换 `<APP>` 与 `main`/`ldflags` 的包路径后即可用。
- `references/Makefile.md`：Makefile 模板，开头一段即完整文件，整段复制成项目根目录的 `Makefile` 即可用；含 §3.4 版本变量块（必须原样保留）与 `goreleaser-snapshot` / `goreleaser-release` 目标。替换 `APP_NAME` 后即可用。扩展点：`GORELEASER_EXTRA_ENV` 以 `KEY='value'` 注入额外环境变量、`GORELEASER_EXTRA_ARGS` 追加 goreleaser CLI 参数。
- 两者需保持口径一致：归档的文件名版本只来自 `GORELEASER_RAW_VERSION`，配置都不得另做替换；产物前缀与 `APP_NAME` 一致。

## 1. 范围与约束

1.1 本规范定义打包产物的命名模板、版本写法与校验要求，作为对外契约。

1.2 实现必须使用 GoReleaser 完成构建与归档，不得引入其他发布框架替代。

1.3 命名模板、目录结构、版本写法属于契约内容，不得调整。

1.4 产物数量是**派生值**，不属于契约内容：它由本次发布的平台集合（§2）得出，因此不同发布之间可以不同；只有命名模板恒定。

1.5 未纳入本次发布目标的平台，不产出产物，也不构成产物缺失。

1.6 校验文件的覆盖范围按本次实际产出的产物计算（§5）。

1.7 文档中不出现具体产品名：`<APP>` 表示主程序名，实现时由项目名替换。产物文件名一律以 `<APP>` 开头，例如 `<APP>-<RawVersion>-linux-amd64.tar.gz`。

1.8 CLI 的分发单位是「归档 + 可直接执行的二进制」：用户下载后解压，把二进制放到 PATH 即可。

## 2. 平台矩阵

2.1 平台以 (OS, Arch) 组合标识，完整矩阵共 18 个组合（基于 Go 1.27 的 `go tool dist list`）：

| OS      | Arch                                                                                            | 允许的产物类别 |
|---------|-------------------------------------------------------------------------------------------------|----------------|
| linux   | 386, amd64, arm, arm64, loong64, mips, mipsle, mips64, mips64le, ppc64, ppc64le, riscv64, s390x | 归档           |
| darwin  | amd64, arm64                                                                                    | 归档           |
| windows | 386, amd64, arm64                                                                               | 归档           |

2.2 一次发布声明平台集合 P（P ⊆ 完整矩阵），产物只在 P 上生成。

2.3 “全部架构”指每个 OS 取其全部受支持 `GOARCH`，**不是**把 13 个 Linux 架构交叉到 darwin / windows。配置模板按 OS 拆成独立 `builds` 条目，禁止用单一 `goarch` 列表跑所有 `goos`。

2.4 ABI 变体默认各取一个值（`goarm: 7`、`gomips: hardfloat`、`goamd64: v1`），保证每个 (OS, Arch) 只产出一份同名文件。需要同时发布多个 ABI 变体时，必须把变体标识写进文件名模板（`{{ .Arm }}` / `{{ .Mips }}` / `{{ .Amd64 }}`），并同步调整 §4 的产物计数与 `SHA256SUMS` 覆盖范围。

2.5 架构清单随 Go 版本变化。以 `go tool dist list | grep -E '^(linux|darwin|windows)/'` 的实际输出为准；升级 Go 后按该输出复核 §2.1，再决定是否调整模板与计数。

2.6 产物集合按声明取，不补齐、不生成占位文件。

## 3. 版本规则

### 3.1 版本形态

发布 tag 一律带 `v` 前缀，后接下列任一形态：

| 形态     | 示例 tag                  | 说明                                             |
|----------|---------------------------|--------------------------------------------------|
| 正式版   | `v1.2.3`                  | 形如 `X.Y.Z`                                     |
| RC       | `v1.2.3-rc.1`             | 预发布，序号从 1 开始                            |
| Beta     | `v1.2.3-beta.1`           | 预发布，序号从 1 开始                            |
| Alpha    | `v1.2.3-alpha.1`          | 预发布，序号从 1 开始                            |
| nightly  | `v1.2.3-nightly.20260101` | 预发布段的日期固定为 `YYYYMMDD`                  |
| 时间戳版 | `v20260101123456`         | 未提供版本号时生成，`YYYYMMDDHHmmss`，按本地时区 |

产物文件名一律去掉 `v` 前缀；`v` 只出现在 tag 上。

### 3.2 版本写法：只有一种，不做分叉

CLI 变体只产出归档，因此**不存在按格式分叉**：

| 产物类别 | 文件名版本   | 变量                     |
|----------|--------------|--------------------------|
| 归档     | `1.2.3-rc.1` | `GORELEASER_RAW_VERSION` |

- **RawVersion**：tag 去掉 `v` 的原始串，连字符保留，如 `1.2.3`、`1.2.3-rc.1`、`1.2.3-nightly.20260101`、`20260101123456`。归档的文件名、校验文件、二进制的版本信息全部用它。
- 归档后缀（`.tar.gz` / `.zip`）对 `-` 没有限制，`-` 与 `.` 都可直接出现，因此这里**不做任何替换**，RawVersion 原样写进文件名。
- 归档文件名一律从 `GORELEASER_RAW_VERSION` 取，不得就地改写。

### 3.3 各形态的取值

| 形态     | tag                       | RawVersion               | 归档文件名               |
|----------|---------------------------|--------------------------|--------------------------|
| 正式版   | `v1.2.3`                  | `1.2.3`                  | `1.2.3`                  |
| RC       | `v1.2.3-rc.1`             | `1.2.3-rc.1`             | `1.2.3-rc.1`             |
| Beta     | `v1.2.3-beta.1`           | `1.2.3-beta.1`           | `1.2.3-beta.1`           |
| Alpha    | `v1.2.3-alpha.1`          | `1.2.3-alpha.1`          | `1.2.3-alpha.1`          |
| nightly  | `v1.2.3-nightly.20260101` | `1.2.3-nightly.20260101` | `1.2.3-nightly.20260101` |
| 时间戳版 | `v20260101123456`         | `20260101123456`         | `20260101123456`         |

规则：

- 六种形态一视同仁：都原样透传，没有例外分支。
- 文件名里出现 `-` 是正常的，不需要也不允许转成 `.` 或 `_`。

### 3.4 实现要求：版本变量必须复制

版本串只允许有一份定义。实现方必须在自己的 Makefile 里**原样复制**下面的变量块（变量名、sed 规则、语义都不得改动），其余位置只读取变量：

```make

# 版本信息（支持外部传入）
# 注意：若本地存在形如 refs/tags/vX.Y.Z 的异常标签，git describe 会返回带路径前缀的
# 版本号（如 refs/tags/v0.0.32-...），此处统一剥离该前缀，避免污染版本号。
VERSION ?= $(shell v=$$(git describe --tags --always --dirty 2>/dev/null | sed 's|^refs/tags/||'); [ -n "$$v" ] && echo "$$v" || echo "dev")

# 构建时注入的版本名：流水线在 tag 创建前构建，用 GORELEASER_CURRENT_TAG 覆盖当前 tag；
# 本仓库的 tag 可能被 git describe 识别成 refs/tags/...，这里统一剥掉前缀。
GORELEASER_CURRENT_TAG = $(patsubst refs/tags/%,%,$(VERSION))

# RawVersion：去掉 tag 的 v 前缀，连字符原样保留。六种 tag 形态都在这里：
#   1.2.3 / 1.2.3-rc.1 / 1.2.3-beta.1 / 1.2.3-alpha.1 / 1.2.3-nightly.20260101 / 20260101123456
# 归档的文件名、二进制 buildinfo、校验文件都用它，不做任何替换。
GORELEASER_RAW_VERSION = $(shell printf '%s' '$(GORELEASER_CURRENT_TAG)' | sed -E 's/^[vV]//')

# ===== UPX 压缩（默认关闭）=====
# GORELEASER_UPX_LINUX_ENABLED / GORELEASER_UPX_WINDOWS_ENABLED / GORELEASER_UPX_DARWIN_ENABLED 分别控制平台：
# 三个平台均默认关闭。
# GORELEASER_UPX_COMPRESS=auto|default|1|9|best（默认 auto）：auto 下 snapshot 目标与
# tag 含 -nightly. 的版本用 1（快），其余用 default（UPX 官方默认，省略 compress）；
# 显式赋值优先，snapshot 目标也不覆盖显式值。
GORELEASER_UPX_LINUX_ENABLED ?= false
GORELEASER_UPX_WINDOWS_ENABLED ?= false
GORELEASER_UPX_DARWIN_ENABLED ?= false
GORELEASER_UPX_COMPRESS ?= auto
GORELEASER_UPX_AUTO_LEVEL = $(if $(findstring -nightly.,$(GORELEASER_RAW_VERSION)),1,default)
GORELEASER_UPX_LEVEL = $(if $(filter auto,$(GORELEASER_UPX_COMPRESS)),$(GORELEASER_UPX_AUTO_LEVEL),$(GORELEASER_UPX_COMPRESS))
GORELEASER_UPX_WINDOWS_LEVEL = $(GORELEASER_UPX_LEVEL)
GORELEASER_UPX_DARWIN_LEVEL = $(GORELEASER_UPX_LEVEL)

# 传给 goreleaser 及其 before hook 的版本变量。
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' UPX_LINUX_ENABLED='$(GORELEASER_UPX_LINUX_ENABLED)' UPX_LEVEL='$(GORELEASER_UPX_LEVEL)' UPX_WINDOWS_ENABLED='$(GORELEASER_UPX_WINDOWS_ENABLED)' UPX_WINDOWS_LEVEL='$(GORELEASER_UPX_WINDOWS_LEVEL)' UPX_DARWIN_ENABLED='$(GORELEASER_UPX_DARWIN_ENABLED)' UPX_DARWIN_LEVEL='$(GORELEASER_UPX_DARWIN_LEVEL)'

```

使用要求：

- 上面整段（含 `VERSION`）都要复制。`VERSION` 支持外部传入（`VERSION=v1.2.3 make ...`），流水线在 tag 创建前就靠它构建；未传入时回退 `git describe`。
- 以命令前缀方式传递：`$(GORELEASER_ENV) goreleaser release ...`，不要 `export`，避免污染 make 的全局环境。
- 归档的文件名模板只做拼接：Linux 用 `<APP>-{{ .Env.RAW_VERSION }}-linux-{{ .Arch }}`，darwin / windows 用 `<APP>-{{ .Env.RAW_VERSION }}-{{ .Os }}-{{ .Arch }}`（`.Env` 自 GoReleaser v2.3 起可用），都不做替换。
- `.Env` 取的是**环境变量名**，不是 make 变量名：`GORELEASER_RAW_VERSION` 经 `GORELEASER_ENV` 注入后叫 `RAW_VERSION`，模板里必须写后者，写错会在渲染时报 `map has no entry for key`。
- 客户端按 tag 现拼下载文件名时，结果必须与 §3.3 的「归档文件名」列逐字一致，否则下载 404。

## 4. 产物清单（完整矩阵 19 项）

本节给出完整矩阵（P 为 §2.1 的 18 个组合）下的产物全集，共 19 项：18 项归档 + 1 项 `SHA256SUMS`。各节标题括号内的条数即该全集下的数量。

当发布声明的 P 为子集时，产物集合按同一套命名模板裁剪：模板不变，数量减少（§1.4）。核对时以本次声明为基准，不以 19 为基准。

`{全部Linux架构}` 指 §2.1 的 13 个 Linux `GOARCH`，`{386,amd64,arm64}` 为 windows 的 3 个架构，每个条目在每个架构各产出一份。

### 4.1 Linux（完整矩阵 13 项）

| 产物       | 文件名模板                                        | 版本       |
|------------|---------------------------------------------------|------------|
| 主程序归档 | `<APP>-<RawVersion>-linux-{全部Linux架构}.tar.gz` | RawVersion |

### 4.2 darwin（完整矩阵 2 项）

| 产物       | 文件名模板                                    | 版本       |
|------------|-----------------------------------------------|------------|
| 主程序归档 | `<APP>-<RawVersion>-darwin-{amd64,arm64}.zip` | RawVersion |

### 4.3 windows（完整矩阵 3 项）

| 产物       | 文件名模板                                         | 版本       |
|------------|----------------------------------------------------|------------|
| 主程序归档 | `<APP>-<RawVersion>-windows-{386,amd64,arm64}.zip` | RawVersion |

### 4.4 校验文件（1）

```
SHA256SUMS
```

必须覆盖本次产出的全部产物（完整矩阵下为除自身外的 18 项）。

## 5. 完整性校验

- `SHA256SUMS` 必须产出，且必须覆盖本次产出的全部产物（完整矩阵下为除自身外的 18 项）。
- 签名文件（若有）独立于产物计数，不计入总数。
- 判定发布是否完整，以本次声明的平台集合 P 为基准（§1.4、§2、§4），不以完整矩阵为基准。

## 6. UPX 压缩（可选）

6.1 UPX 默认关闭：`GORELEASER_UPX_LINUX_ENABLED`、`GORELEASER_UPX_WINDOWS_ENABLED`、`GORELEASER_UPX_DARWIN_ENABLED` 均默认 false。按平台单独开启，例如 `make goreleaser-release GORELEASER_UPX_LINUX_ENABLED=true`；关闭的平台不执行 UPX。

6.2 `GORELEASER_UPX_COMPRESS` 只接受 `auto`（默认）、`default`、`1`、`9`、`best`。`auto` 按发布类型算等级：snapshot 目标与 tag 含 `-nightly.` 的版本取 1（快），其余取 `default`；`default` 让 GoReleaser 省略 `compress`，由 UPX 按官方默认选择（小于 512 KiB 用 `-8`，否则 `-7`）；显式赋值优先，snapshot 目标也不覆盖显式值。

6.3 平台范围与开关：本变体覆盖 linux / darwin / windows，三个平台分别由 `GORELEASER_UPX_LINUX_ENABLED`、`GORELEASER_UPX_WINDOWS_ENABLED`、`GORELEASER_UPX_DARWIN_ENABLED` 控制；darwin 出于稳定与安全考虑默认关闭，确认目标 macOS 可运行后再开启。`auto` 等级按 6.2 统一解析。GoReleaser 在 PATH 中找不到 `upx` 时会自动跳过（不算失败）；开启前必须验证压缩后的二进制在目标系统可运行。

6.4 等级变量与校验：等级由 Makefile 计算后注入 `GORELEASER_ENV`：`UPX_LINUX_ENABLED` / `UPX_LEVEL` / `UPX_WINDOWS_ENABLED` / `UPX_WINDOWS_LEVEL` / `UPX_DARWIN_ENABLED` / `UPX_DARWIN_LEVEL`（去掉 `GORELEASER_` 前缀；linux 用不带平台名的 `UPX_LEVEL`）；配置里按档位用固定 `compress` 条目，`default` 条目省略 `compress`，靠 `enabled` 模板选择。模板里只能写 `.Env.UPX_LINUX_ENABLED` / `.Env.UPX_LEVEL` / `.Env.UPX_WINDOWS_ENABLED` / `.Env.UPX_WINDOWS_LEVEL` / `.Env.UPX_DARWIN_ENABLED` / `.Env.UPX_DARWIN_LEVEL`，不得写带 `GORELEASER_` 前缀的名字；改完必须核对 `GORELEASER_ENV` 的 `KEY=` 集合与所有 `.Env.<KEY>` 引用的差集为 0。

## 7. 多版本号升级对比规则

7.1 版本先后统一按 SemVer 2.0.0 判定，实现推荐直接用 `golang.org/x/mod/semver`，不要自写字符串或按点 split 比较：给两侧版本统一补 `v` 前缀后调用 `semver.Compare(a, b)`，`semver.IsValid` 为 false 的版本不参与升级判断。

7.2 可解析形态为 `MAJOR[.MINOR[.PATCH]][-PRERELEASE][+METADATA]`；省略的 minor / patch 按 0 处理，`+元数据` 忽略，`v` 前缀有无等价。主版本、次版本、补丁号逐段作数值比较。

7.3 无预发布高于有预发布；预发布按点分段逐段比：数字段按数值、字母段按字典序，数字段低于字母段，前缀相同则段数多的更高。据此，§3.1 四类形态在同一 base 下的顺序是 `rc` > `nightly` > `beta` > `alpha`，同类再按序号 / `YYYYMMDD` 数值比。

7.4 时间戳版 `YYYYMMDDHHmmss`（§3.1）会被解析成 `<时间戳>.0.0`，仍是合法版本；主版本号是 14 位数字，高于任何常规 `X.Y.Z`，两个时间戳版之间按数值比、后生成的更高。一旦升级到时间戳版就不会自动降回常规版本：需要持续自动升级的发布应使用 `X.Y.Z` 形态，时间戳版只作一次性构建标识。

7.5 升级侧只在候选版本严格高于当前版本时替换（`semver.Compare > 0`），相等或更低跳过，不做降级；被策略跳过的版本记为已是最新。

7.6 对比只决定是否升级，不参与产物命名。下载仍按 §4 的文件名逐字拼装；§3.2 / §3.3 的版本写法不改变 SemVer 比较结果。
