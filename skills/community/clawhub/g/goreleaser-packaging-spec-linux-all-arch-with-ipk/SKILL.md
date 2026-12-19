---

name: goreleaser-packaging-spec-linux-all-arch-with-ipk

slug: goreleaser-packaging-spec-linux-all-arch-with-ipk

displayName: GoReleaser 打包规范（仅 Linux，全部架构，含 ipk）

version: '1.2.9'

summary: 面向 Golang 项目、仅覆盖 Linux 全部 Go 架构并包含 ipk 的 GoReleaser 产物命名、版本与校验规格。

license: MIT

description: "面向 Golang 项目，定义仅 Linux 平台、覆盖 Go 工具链支持的全部 Linux 架构的 GoReleaser 打包产物命名模板、版本写法、包内元数据与完整性校验，作为对外契约；覆盖归档、deb、rpm、apk、pkg.tar.zst 与 ipk。"

display_name: "GoReleaser 打包规范（仅 Linux，全部架构，含 ipk）"

display_name_en: "GoReleaser Packaging Spec (Linux Only, All Architectures, with ipk)"

description_zh: "覆盖全部 Linux 架构并包含 ipk（opkg）格式的 GoReleaser 打包命名、版本与校验约定。"

description_en: "Covers all Linux architectures plus the ipk (opkg) format, defining GoReleaser artifact naming, versioning, and checksums."

---

# GoReleaser 打包规范（仅 Linux，全部架构，含 ipk）

> 适用范围：本规范**仅用于 Golang（Go）项目**，不是通用打包规范；非 Go 项目不适用。
>
> 本文档为打包产物的实现规格。任何 AI 在实现或修改打包流程前，必须先完整读取本文档，并严格遵循其中的命名、版本与校验规则。偏离即视为错误实现。

## 模板标识

本 SKILL 对应的 `goreleaser.yaml` 模板名为：**GoReleaser 打包规范（仅 Linux，全部架构，含 ipk）（goreleaser-packaging-spec-linux-all-arch-with-ipk）{{version}}**。项目落地时必须在 `.goreleaser.yaml` 头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成 `.goreleaser.yaml`）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 附带资源

以下文件是**可直接套用的模板**，用前按项目替换 `<APP>` 即可。

- `scripts/postinstall.sh` / `scripts/preremove.sh`：deb 安装后 / 卸载前脚本，由 `nfpms` 的 deb 条目引用。替换 `<APP>`、按需增删 systemd 段后即可用；ipk 条目不挂这两个脚本。
- `references/goreleaser.yaml`：GoReleaser 配置模板，`goos: [linux]` 且 `goarch` 列出全部 13 个 Linux 架构（§2.1）；含归档（`archives`）、deb / rpm / apk（`nfpms` 同一条目）、ipk（独立 `nfpms` 条目）与 `checksum`。pkg.tar.zst 的架构范围由 GoReleaser 按上游白名单过滤，见 §4.1。替换 `<APP>` 与 `main`/`ldflags` 的包路径后即可用。
- `references/Makefile.md`：Makefile 模板，开头一段即完整文件，整段复制成项目根目录的 `Makefile` 即可用；含 §3.4 版本变量块（必须原样保留，含 `GORELEASER_LINUX_IPK_VERSION`）与 `goreleaser-snapshot` / `goreleaser-release` 目标。替换 `APP_NAME` 后即可用。扩展点：`GORELEASER_EXTRA_ENV` 以 `KEY='value'` 注入额外环境变量、`GORELEASER_EXTRA_ARGS` 追加 goreleaser CLI 参数；新增包格式按 deb 写法加 `GORELEASER_LINUX_<FORMAT>_VERSION` 并加入 `GORELEASER_ENV`。
- 两者需保持口径一致：归档文件名版本只来自 `GORELEASER_RAW_VERSION`，deb / rpm / apk / ipk 的文件名版本分别只来自 `GORELEASER_LINUX_DEB_VERSION` / `GORELEASER_LINUX_RPM_VERSION` / `GORELEASER_LINUX_APK_VERSION` / `GORELEASER_LINUX_IPK_VERSION`；产物前缀与 `APP_NAME` 一致。

## 1. 范围与约束

1.1 本规范定义打包产物的命名模板、版本写法、包内元数据与校验要求，作为对外契约。

1.2 实现必须使用 GoReleaser 完成构建与归档，不得引入其他发布框架替代。

1.3 命名模板、目录结构、版本写法属于契约内容，不得调整。

1.4 产物数量是**派生值**，不属于契约内容：它由本次发布的平台集合（§2）与格式集合（§4）取积得出，因此不同发布之间可以不同；只有命名模板恒定。

1.5 未纳入本次发布目标的平台或格式，不产出产物，也不构成产物缺失。

1.6 校验文件的覆盖范围按本次实际产出的产物计算（§5）。

1.7 文档中不出现具体产品名：`<APP>` 表示主程序名，实现时由项目名替换。主程序产物形如：

- `<APP>-<RawVersion>-linux-amd64.tar.gz`

本规范只覆盖 Linux，升级沿用归档或对应系统的包。

## 2. 平台矩阵

2.1 平台以 (OS, Arch) 组合标识，完整矩阵共 13 个组合（只有 Linux，覆盖 Go 工具链支持的全部 Linux `GOARCH`）：

| OS    | Arch                                                                                            | 允许的产物类别                        |
|-------|-------------------------------------------------------------------------------------------------|---------------------------------------|
| linux | 386, amd64, arm, arm64, loong64, mips, mipsle, mips64, mips64le, ppc64, ppc64le, riscv64, s390x | 归档、deb、rpm、apk、pkg.tar.zst、ipk |

2.2 一次发布声明平台集合 P（P ⊆ 完整矩阵），产物只在 P 上生成。

2.3 “全部架构”指 13 个 `GOARCH` 全覆盖；`GOARM` / `GOMIPS` / `GOAMD64` 等 ABI 变体默认各取一个值（`goarm: 7`、`gomips: hardfloat`、`goamd64: v1`），保证每个 `GOARCH` 只产出一份同名文件。需要同时发布多个 ABI 变体时，必须把变体标识写进文件名模板（`{{ .Arm }}` / `{{ .Mips }}` / `{{ .Amd64 }}`），并同步调整 §4 的产物计数与 `SHA256SUMS` 覆盖范围。

2.4 包格式依赖 nfpm 的 `GOARCH` → 发行版架构名映射：未在映射表中的组合（例如 deb 的 `loong64` / `mips`、rpm 的 `ppc64le` / `s390x`、apk 的 `mips` / `ppc64`、ipk 的 `loong64` / `mips` / `ppc64`），包内 `Architecture` 会回退为原始 `GOARCH`，目标包管理器可能不识别。ipk 另有子架构问题：nfpm 把 `amd64` 映射成 `x86_64`、`arm64` 映射成 `arm64`，而 OpenWrt 的 aarch64 目标常用 `aarch64_generic` / `aarch64_cortex-a53`，opkg 会判定架构不符；GoReleaser 与 nfpm 均不提供包架构覆盖字段，这类目标需在设备侧放开架构校验或改用 OpenWrt 官方打包流程。归档不依赖该映射，始终覆盖全部 13 个架构；这类平台优先提供归档，或按发行版实际支持的架构裁剪 P。archlinux 由 GoReleaser 按上游白名单过滤，白名单外的架构直接不产出（不回退）。

2.5 产物集合按声明取，不补齐、不生成占位文件。

## 3. 版本规则（重点，勿“统一”）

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

### 3.2 版本写法：按格式分叉，不可合并

版本串分三类，实现时**不得**只做一种全局替换：

- **RawVersion**：tag 去掉 `v` 的原始串，连字符保留，如 `1.2.3`、`1.2.3-rc.1`、`1.2.3-nightly.20260101`、`20260101123456`。用于归档、校验文件与二进制的版本信息。
- **文件名版本**：出现在 `<APP>-<...>-linux-<arch>` 里的串，每个格式一个变量（见下表与 §3.4）。
- **包内版本**：写进包元数据的串，由打包工具从 `RawVersion` 自行转换，实现方不手写 `~`。

| 格式        | 文件名版本   | 变量                              | 包内字段       | 依据                                                                                                                                  |
|-------------|--------------|-----------------------------------|----------------|---------------------------------------------------------------------------------------------------------------------------------------|
| deb         | `1.2.3.rc.1` | `GORELEASER_LINUX_DEB_VERSION`    | `1.2.3~rc.1`   | dpkg 接受 `-`，但会当成 `debian_revision`，预发布反排在正式版之后；`~` 排在空串之前，排序正确                                         |
| rpm         | `1.2.3.rc.1` | `GORELEASER_LINUX_RPM_VERSION`    | `1.2.3~rc.1`   | Version 里的 `-` 是 NEVRA 分隔符，原生禁止；nfpm 自动把 `-` 转 `~`                                                                    |
| apk         | `1.2.3_rc1`  | `GORELEASER_LINUX_APK_VERSION`    | 由 nfpm 生成   | apk 版本串的 `_` 后缀只认字母词 + 数字，写不下 `rc.1`；`-` 更是原生禁止，故单独一条规则                                               |
| pkg.tar.zst | `1.2.3rc1`   | `GORELEASER_LINUX_PACMAN_VERSION` | `1:1.2.3rc.1`  | pkgver 禁止 `-`；nfpm 在 epoch 为空时会丢弃预发布段，故 `overrides.archlinux` 固定 `epoch: '1'`，预发布段保留且 vercmp 判定低于正式版 |
| ipk         | `1.2.3.rc.1` | `GORELEASER_LINUX_IPK_VERSION`    | `1.2.3~rc.1-1` | opkg 的 `-` 是 version-release 分隔符，`1.2.3-rc.1` 会被当成「版本 1.2.3、release rc.1」而排在正式版之后；`~` 排在空串之前，排序正确  |

- 文件名里一律不出现 `~`（便于下载、比对、排错）；`~` 只出现在 deb / rpm / ipk 的包内字段。
- 任何格式都不允许在配置或脚本里另写一套 `replace` / `tr` 规则，文件名版本只从 §3.4 的变量取。

### 3.3 各形态的取值

| 形态     | tag                       | RawVersion               | deb / rpm 文件名         | deb / rpm 包内           | apk 文件名          | ipk 文件名               | ipk 包内                   | pkg.tar.zst            |
|----------|---------------------------|--------------------------|--------------------------|--------------------------|---------------------|--------------------------|----------------------------|------------------------|
| 正式版   | `v1.2.3`                  | `1.2.3`                  | `1.2.3`                  | `1.2.3`                  | `1.2.3`             | `1.2.3`                  | `1.2.3-1`                  | `1.2.3`                |
| RC       | `v1.2.3-rc.1`             | `1.2.3-rc.1`             | `1.2.3.rc.1`             | `1.2.3~rc.1`             | `1.2.3_rc1`         | `1.2.3.rc.1`             | `1.2.3~rc.1-1`             | `1.2.3rc1`             |
| Beta     | `v1.2.3-beta.1`           | `1.2.3-beta.1`           | `1.2.3.beta.1`           | `1.2.3~beta.1`           | `1.2.3_beta1`       | `1.2.3.beta.1`           | `1.2.3~beta.1-1`           | `1.2.3beta1`           |
| Alpha    | `v1.2.3-alpha.1`          | `1.2.3-alpha.1`          | `1.2.3.alpha.1`          | `1.2.3~alpha.1`          | `1.2.3_alpha1`      | `1.2.3.alpha.1`          | `1.2.3~alpha.1-1`          | `1.2.3alpha1`          |
| nightly  | `v1.2.3-nightly.20260101` | `1.2.3-nightly.20260101` | `1.2.3.nightly.20260101` | `1.2.3~nightly.20260101` | `1.2.3_pre20260101` | `1.2.3.nightly.20260101` | `1.2.3~nightly.20260101-1` | `1.2.3nightly20260101` |
| 时间戳版 | `v20260101123456`         | `20260101123456`         | `20260101123456`         | `20260101123456`         | `20260101123456`    | `20260101123456`         | `20260101123456.0.0-1`     | `20260101123456`       |

规则：

- rc / beta / alpha / nightly 走同一套规则，nightly 不是例外。
- 表中 `pkg.tar.zst` 列是**文件名**版本（`1.2.3rc1`）；包内 pkgver 另带 epoch，形如 `1:1.2.3rc.1-1`，见 §4.1。
- 时间戳版没有连字符，文件名侧任何替换都不生效，各格式文件名原样透传；ipk 包内版本会被 nfpm 补齐成 semver 三段（`20260101123456` → `20260101123456.0.0-1`）。
- 归档不参与分叉：它的文件名版本就是 `RawVersion`，`1.2.3-rc.1` 原样写进文件名。
- apk 与 deb / rpm 在同一个 `nfpms` 条目，但**文件名模板不共用**：apk 走 `overrides.apk.file_name_template`，版本取 `GORELEASER_LINUX_APK_VERSION`（`1.2.3_rc1`）；包内 pkgver 仍由 nfpm 按 tag 生成，见 §4.1 的说明。
- ipk 使用**独立的** `nfpms` 条目：文件名模板直接写 `{{ .Env.LINUX_IPK_VERSION }}`，不挂 deb 的 `postinstall` / `preremove`（那是 systemd 脚本，不适用于 opkg）。不依赖 `overrides.ipk`，避免与 deb / apk 共用模板时串用版本变量。

### 3.4 实现要求：版本变量必须复制

版本串只允许有一份定义。实现方必须在自己的 Makefile 里**原样复制**下面的变量块（变量名、sed 规则、语义都不得改动），其余位置只读取变量：

```make

# 版本信息（支持外部传入）
# 注意：若本地存在形如 refs/tags/vX.Y.Z 的异常标签，git describe 会返回带路径前缀的
# 版本号（如 refs/tags/v0.0.32-...），此处统一剥离该前缀，避免污染包版本号与 sed 替换。
VERSION ?= $(shell v=$$(git describe --tags --always --dirty 2>/dev/null | sed 's|^refs/tags/||'); [ -n "$$v" ] && echo "$$v" || echo "dev")

# 构建时注入的版本名：流水线在 tag 创建前构建，用 GORELEASER_CURRENT_TAG 覆盖当前 tag；
# 本仓库的 tag 可能被 git describe 识别成 refs/tags/...，这里统一剥掉前缀。
GORELEASER_CURRENT_TAG = $(patsubst refs/tags/%,%,$(VERSION))

# RawVersion：去掉 tag 的 v 前缀，连字符原样保留。六种 tag 形态都在这里：
#   1.2.3 / 1.2.3-rc.1 / 1.2.3-beta.1 / 1.2.3-alpha.1 / 1.2.3-nightly.20260101 / 20260101123456
# 二进制 buildinfo、归档文件名、以及按 RawVersion 命名的产物都用它。
GORELEASER_RAW_VERSION = $(shell printf '%s' '$(GORELEASER_CURRENT_TAG)' | sed -E 's/^[vV]//')

# 各格式的包版本，规则集中写在这里，下游直接用变量：
#   deb / rpm / ipk：- 换成 .。1.2.3-rc.1 → 1.2.3.rc.1，1.2.3-nightly.20260101 → 1.2.3.nightly.20260101
#                    deb / rpm 包内字段的 ~ 由 nfpm 从 .Version 自己转；
#                    ipk 包内的 ~ 与 -1 release 也由 nfpm 生成，这里只给文件名用的写法
#   apk            ：_ 后缀只能是字母词 + 数字，点号只能跟在数字后。1.2.3-rc.1 → 1.2.3_rc1；
#                    nightly 用预发布词 pre 承接日期，1.2.3-nightly.20260101 → 1.2.3_pre20260101
#   pkg.tar.zst    ：文件名版本不能有 -，也不能带点号后缀，写成粘连形式 1.2.3rc1 / 1.2.3nightly20260101
# 时间戳版（v20260101123456）没有连字符，上面三条规则都不会改它，各格式文件名原样透传 20260101123456
# LINUX_PACMAN_VERSION 供 archlinux（pkg.tar.zst）用（架构范围见 spec §4.1）。
GORELEASER_LINUX_DEB_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E 's/-/./g')
GORELEASER_LINUX_RPM_VERSION = $(GORELEASER_LINUX_DEB_VERSION)
GORELEASER_LINUX_APK_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E -e 's/-nightly\.([0-9]+)$$/_pre\1/' -e 's/-(alpha|beta|rc)\.([0-9]+)$$/_\1\2/')
GORELEASER_LINUX_PACMAN_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E -e 's/-([A-Za-z]+)\.([0-9]+)$$/\1\2/' -e 's/-([A-Za-z]+)$$/\1/')
GORELEASER_LINUX_IPK_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E 's/-/./g')

# 传给 goreleaser 及其 before hook 的版本变量。
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' LINUX_DEB_VERSION='$(GORELEASER_LINUX_DEB_VERSION)' LINUX_RPM_VERSION='$(GORELEASER_LINUX_RPM_VERSION)' LINUX_APK_VERSION='$(GORELEASER_LINUX_APK_VERSION)' LINUX_PACMAN_VERSION='$(GORELEASER_LINUX_PACMAN_VERSION)' LINUX_IPK_VERSION='$(GORELEASER_LINUX_IPK_VERSION)'

```

使用要求：

- 上面整段（含 `VERSION`）都要复制。`VERSION` 支持外部传入（`VERSION=v1.2.3 make ...`），流水线在 tag 创建前就靠它构建；未传入时回退 `git describe`。
- 以命令前缀方式传递：`$(GORELEASER_ENV) goreleaser release ...`，不要 `export`，避免污染 make 的全局环境。
- 归档的文件名模板只做拼接：`<APP>-{{ .Env.RAW_VERSION }}-linux-{{ .Arch }}`（`.Env` 自 GoReleaser v2.3 起可用），不做任何替换。
- deb 的文件名模板：`<APP>-{{ .Env.LINUX_DEB_VERSION }}-linux-{{ .Arch }}`；rpm / archlinux / apk 分别用 `overrides.rpm` / `overrides.archlinux` / `overrides.apk` 配 `{{ .Env.LINUX_RPM_VERSION }}` / `{{ .Env.LINUX_PACMAN_VERSION }}` / `{{ .Env.LINUX_APK_VERSION }}` 各给一条，格式差异只能落在这一层。
- ipk 的文件名模板：`<APP>-{{ .Env.LINUX_IPK_VERSION }}-linux-{{ .Arch }}`，写在独立的 `<APP>-linux-ipk` 条目里。
- `.Env` 取的是**环境变量名**，不是 make 变量名：`GORELEASER_LINUX_IPK_VERSION` 经 `GORELEASER_ENV` 注入后叫 `LINUX_IPK_VERSION`，模板里必须写后者，写错会在渲染时报 `map has no entry for key`。
- 打包脚本读取同名环境变量（如 `LINUX_DEB_VERSION`）；变量缺失时按 §3.3 兜底，不得另立规则。
- 示例已在 deb / rpm / apk / archlinux 条目里开启 `formats: [deb, rpm, apk, archlinux]`，在 ipk 条目里开启 `formats: [ipk]`；两者共用构建产物，但文件名模板与安装脚本彼此独立。
- 客户端按 tag 现拼下载文件名时，结果必须与 §3.3 的「文件名」列逐字一致，否则下载 404。

## 4. 产物清单（完整矩阵 70 项）

本节给出完整矩阵（P 为 §2.1 的 13 个架构、6 类产物全开；pkg.tar.zst 按 GoReleaser 上游白名单计 4 个架构）下的产物全集，共 70 项：69 项产物 + 1 项 `SHA256SUMS`。各节标题括号内的条数即该全集下的数量。

当发布声明的 P 或格式为子集时，产物集合按同一套命名模板裁剪：模板不变，数量减少（§1.4）。核对时以本次声明为基准，不以 70 为基准。

条目按系统组织：Linux 的发行版归属列在 §4.1 的「系统」列。下表的 `{全部架构}` 指 §2.1 的 13 个 `GOARCH`，每个条目在每个架构各产出一份。

### 4.1 Linux（完整矩阵 69 项）

发行版专属的包格式**不可合并、不可互换**，各自只服务一类系统；通用归档不绑定发行版。包格式的架构元数据限制见 §2.4。

| 产物               | 系统                        | 文件名模板                                           | 版本          | 产出方式                                                   |
|--------------------|-----------------------------|------------------------------------------------------|---------------|------------------------------------------------------------|
| 主程序归档         | 通用（发行版无关）          | `<APP>-<RawVersion>-linux-{全部架构}.tar.gz`         | RawVersion    | `archives`                                                 |
| 主程序 deb         | Debian / Ubuntu 系          | `<APP>-<DebVersion>-linux-{全部架构}.deb`            | DebVersion    | `nfpms` 的 deb 格式，带 `postinstall` / `preremove`        |
| 主程序 rpm         | RHEL / Fedora / openSUSE 系 | `<APP>-<RpmVersion>-linux-{全部架构}.rpm`            | RpmVersion    | `nfpms` 的 rpm 格式，与 deb 同一条目、文件名用 `overrides` |
| 主程序 apk         | Alpine Linux 系             | `<APP>-<ApkVersion>-linux-{全部架构}.apk`            | ApkVersion    | `nfpms` 的 apk 格式，与 deb 同一条目、文件名用 `overrides` |
| 主程序 pkg.tar.zst | Arch Linux 系               | `<APP>-<PacmanVersion>-linux-{全部架构}.pkg.tar.zst` | PacmanVersion | `nfpms` 的 archlinux 格式，与 deb 同一条目                 |
| 主程序 ipk         | OpenWrt / opkg 系           | `<APP>-<IpkVersion>-linux-{全部架构}.ipk`            | IpkVersion    | `nfpms` 的 ipk 格式，独立条目、不挂 deb 脚本               |

- 表中 `DebVersion` / `RpmVersion` / `ApkVersion` / `PacmanVersion` / `IpkVersion` 即 §3.4 的 `GORELEASER_LINUX_DEB_VERSION` / `GORELEASER_LINUX_RPM_VERSION` / `GORELEASER_LINUX_APK_VERSION` / `GORELEASER_LINUX_PACMAN_VERSION` / `GORELEASER_LINUX_IPK_VERSION`。
- deb / rpm 的包内版本由 nfpm 把 tag 的 `-` 转成 `~`（`1.2.3-rc.1` → `1.2.3~rc.1-1`），与文件名不字面相同；pkg.tar.zst（`.PKGINFO`）的 pkgver 带固定 epoch：`1:1.2.3rc.1-1`（epoch `1` + semver 主版本 + 预发布段，pkgrel 固定 `1`），预发布段保留、vercmp 判定低于正式版 `1:1.2.3-1`，字面与文件名不同。
- `nfpms.scripts` 只有一组（`preinstall` / `postinstall` / `preremove` / `postremove`），默认对 `formats` 里每个格式都生效：同一份文件分别写进 deb 的 `postinst` / `prerm`、rpm 的 `%post` / `%preun`、apk 的 `.post-install`、archlinux 的 `.INSTALL`（包装成 `post_install` 函数）。「共用」是默认行为而非可选项，代价是一份脚本要同时满足四家调用约定（deb 传 `configure`，rpm / apk 传升级前的旧版本号，arch 被包装成函数），并自行保证可重复执行。官方文档只把 `scripts` 标为 `(overridable)`，未声明跨格式共用、也未推荐 override；要让某个格式用独立脚本，用 `overrides.<format>.scripts`——它整体替换该格式的 `scripts` 块，不与 base 合并。
- archlinux（`pkg.tar.zst`）已开启，面向用 pacman 的 Arch 系发行版（Arch / Manjaro / EndeavourOS 等）；架构范围由 GoReleaser 按上游白名单过滤（Arch 官方仅 x86_64），本模板下产出 386 / amd64 / arm / arm64 四个架构，其余架构自动跳过、不报错；`overrides.archlinux` 固定 `epoch: '1'`，否则 nfpm 在 epoch 为空时会丢弃预发布段、使 RC 与正式版包内版本相同；epoch 恒定不可移除，否则新版本会被判定为降级。文件名走 `overrides.archlinux` 的 `LINUX_PACMAN_VERSION`。
- ipk 包内 `Version` 由 nfpm 生成：正式版 `1.2.3-1`；预发布把 `-` 转成 `~`（`1.2.3~rc.1-1`），opkg 按「`~` 排在空串之前」比较，预发布正确低于正式版；时间戳版被补成 `20260101123456.0.0-1`。
- apk 包内 pkgver 由 nfpm 从 tag 生成：正式版为 `1.2.3-r1`；预发布为 `1.2.3_rc.1-r1`，`_rc` 后带点号不符合 apk 版本语法（`_` 后缀后只能跟数字），apk 不校验包自身版本、仍可安装，但排序与比较语义不可靠。文件名已按 §3.3 修正为合法写法（`1.2.3_rc1`），问题只存在于包内 pkgver。

### 4.2 校验文件（1）

```
SHA256SUMS
```

必须覆盖本次产出的全部产物（完整矩阵下为除自身外的 69 项）。

## 5. 完整性校验

- `SHA256SUMS` 必须产出，且必须覆盖本次产出的全部产物（完整矩阵下为除自身外的 69 项）。
- 签名文件（若有）独立于产物计数，不计入总数。
- 判定发布是否完整，以本次声明的平台集合 P 与格式集合为基准（§1.4、§2、§4），不以完整矩阵为基准。

## 6. UPX 压缩（可选）

6.1 UPX 默认关闭：`GORELEASER_UPX_LINUX_ENABLED ?= false`。开启用 `make goreleaser-release GORELEASER_UPX_LINUX_ENABLED=true`；关闭时产物与未压缩构建一致。

6.2 `GORELEASER_UPX_COMPRESS` 只接受 `auto`（默认）、`default`、`1`、`9`、`best`。`auto` 按发布类型算等级：snapshot 目标与 tag 含 `-nightly.` 的版本取 1（快），其余取 `default`；`default` 让 GoReleaser 省略 `compress`，由 UPX 按官方默认选择（小于 512 KiB 用 `-8`，否则 `-7`）；显式赋值优先，snapshot 目标也不覆盖显式值。

6.3 平台范围与开关：本变体只构建 Linux，对应 `GORELEASER_UPX_LINUX_ENABLED`；UPX 只覆盖 `386` / `amd64` / `arm` / `arm64`，其余架构以及 darwin / windows 不在本模板范围内。GoReleaser 在 PATH 中找不到 `upx` 时会自动跳过（不算失败）；开启前必须验证压缩后的二进制在目标系统可运行。

6.4 等级变量与校验：等级由 Makefile 计算后注入 `GORELEASER_ENV`：`UPX_LINUX_ENABLED` / `UPX_LEVEL`（去掉 `GORELEASER_` 前缀）；配置里按档位用固定 `compress` 条目，`default` 条目省略 `compress`，靠 `enabled` 模板选择。模板里只能写 `.Env.UPX_LINUX_ENABLED` / `.Env.UPX_LEVEL`，不得写带 `GORELEASER_` 前缀的名字；改完必须核对 `GORELEASER_ENV` 的 `KEY=` 集合与所有 `.Env.<KEY>` 引用的差集为 0。

## 7. 多版本号升级对比规则

7.1 版本先后统一按 SemVer 2.0.0 判定，实现推荐直接用 `golang.org/x/mod/semver`，不要自写字符串或按点 split 比较：给两侧版本统一补 `v` 前缀后调用 `semver.Compare(a, b)`，`semver.IsValid` 为 false 的版本不参与升级判断。

7.2 可解析形态为 `MAJOR[.MINOR[.PATCH]][-PRERELEASE][+METADATA]`；省略的 minor / patch 按 0 处理，`+元数据` 忽略，`v` 前缀有无等价。主版本、次版本、补丁号逐段作数值比较。

7.3 无预发布高于有预发布；预发布按点分段逐段比：数字段按数值、字母段按字典序，数字段低于字母段，前缀相同则段数多的更高。据此，§3.1 四类形态在同一 base 下的顺序是 `rc` > `nightly` > `beta` > `alpha`，同类再按序号 / `YYYYMMDD` 数值比。

7.4 时间戳版 `YYYYMMDDHHmmss`（§3.1）会被解析成 `<时间戳>.0.0`，仍是合法版本；主版本号是 14 位数字，高于任何常规 `X.Y.Z`，两个时间戳版之间按数值比、后生成的更高。一旦升级到时间戳版就不会自动降回常规版本：需要持续自动升级的发布应使用 `X.Y.Z` 形态，时间戳版只作一次性构建标识。

7.5 升级侧只在候选版本严格高于当前版本时替换（`semver.Compare > 0`），相等或更低跳过，不做降级；被策略跳过的版本记为已是最新。

7.6 对比只决定是否升级，不参与产物命名或包内版本分叉。下载与安装仍按 §4 的文件名逐字拼装；§3.2 / §3.3 的各包格式版本转换只影响包元数据，不改变 SemVer 比较结果。
