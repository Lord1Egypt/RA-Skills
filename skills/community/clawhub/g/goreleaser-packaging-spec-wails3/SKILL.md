---

name: goreleaser-packaging-spec-wails3

slug: goreleaser-packaging-spec-wails3

displayName: Wails3（Wake）+ GoReleaser 打包规范

version: '1.6.6'

summary: 面向 Wails v3 + Wake 桌面应用，复制安装包并把升级器载荷打包成 tar.gz / zip 到 release/ 的规格。

license: MIT

description: "Wake 编译并用 wails.yaml 的 formats 把安装包发布到 build.output，升级器载荷留在 Wake 工作区；GoReleaser 复制安装包并用 before.hooks 内联打包载荷到 release/，生成 SHA256SUMS。"

display_name: "Wails3（Wake）+ GoReleaser 打包规范"

display_name_en: "Wails3 Wake Packaging Spec"

description_zh: "定义 Wake 安装包与升级器载荷的命名、tar.gz / zip 打包及校验清单规则。"

description_en: "Defines naming, tar.gz/zip packaging and checksum rules for Wails v3 Wake installers and updater payloads."

---

# Wails3（Wake）+ GoReleaser 打包规范

## 模板标识

本 SKILL 对应的 `goreleaser.yaml` 模板名为：**Wails3（Wake）+ GoReleaser 打包规范（goreleaser-packaging-spec-wails3）{{version}}**。项目落地时必须在 `.goreleaser.yaml` 头部注释原样保留该名字，格式为 `displayName（name/slug）<version>`。

`{{version}}` 是**动态占位**，不是字面量：**实现本模板（生成 `.goreleaser.yaml` / `.goreleaser-single.yaml`）时，读取本 SKILL frontmatter 的 `version` 字段，把它的真实值拼入头部注释**。既不得在文档/配置里写死某个具体版本号，也不得把 `{{version}}` 字样留在最终产物里。模板名或该注释缺失会导致无法追溯原始模板。

## 附带资源

以下文件是**可直接套用的模板**，用前按项目替换 `<APP>` 即可。

- `references/goreleaser.yaml`：聚合 profile（`setup`）用的 GoReleaser 配置模板，含 `before.hooks` 复制 / 打包到 `release/` 的条目与 `checksum.extra_files`；把 `<WAKE_OUTPUT>/<os>-<arch>/` 下 Wake 已产出的安装包按契约名复制为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`（兼容签名 / 未签名两种文件名，见 §2.9），并由 `before.hooks` 调用 `scripts/package-*.go` 把 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/` 下的升级器载荷做成 `release/updater-<APP>-<RawVersion>-<os>-<arch>.<ext>`；darwin 再把同一份 `<APP>.app` 压成可分发安装包 `release/<APP>-<RawVersion>-darwin-<arch>.app.zip`（裸 `.app` 是目录，GitHub / CNB 只收文件），最后生成 `dist/SHA256SUMS`。构建由 Makefile 的 `wake-build` 调用 `wails3 build` 完成，GoReleaser 配置本身不参与构建。
- `references/goreleaser-single.yaml`：单目标 profile 用的 GoReleaser 配置模板，产物名与 `goreleaser.yaml` 完全一致；安装包从平铺的 `<WAKE_OUTPUT>/` 读取，升级器载荷仍从 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/` 读取，用 `--config .goreleaser-single.yaml` 与 `goreleaser-single-*` 目标配合具名单目标 profile 使用。
- `references/Makefile.md`：完整 Makefile 模板，开头一段即完整文件，整段复制成项目根目录的 `Makefile` 即可用；含版本变量块（必须原样保留）与 `wake-build` / `goreleaser-snapshot` / `goreleaser-release` 目标，以及使用 `.goreleaser-single.yaml` 的单目标目标 `goreleaser-single-snapshot` / `goreleaser-single-release`。`WAKE_PROFILE`（默认 `setup`）、`WAKE_BUILD_DIR`（默认 `.wails/build`）、`WAKE_OUTPUT`（默认 `bin`）经 `GORELEASER_ENV` 注入模板；`WAKE_VERSION_FILE`（默认 `internal/buildinfo/version.go`）/ `WAKE_VERSION_SYMBOL`（默认 `Version`）须与 `wails.yaml` 的 `project.version_file` / `project.version_symbol` 一致。替换 `<APP>` 后即可用。扩展点：`WAILS3_LDFLAGS` 注入链接期 `-X`、`GORELEASER_EXTRA_ENV` 以 `KEY='value'` 注入额外环境变量、`GORELEASER_EXTRA_ARGS` 追加 goreleaser CLI 参数。
- `scripts/package-linux.go` / `scripts/package-darwin.go` / `scripts/package-windows.go`：安装包复制与载荷打包脚本，放到项目的 `scripts/` 或 `scripts/goreleaser/` 下（两种路径 `before.hooks` 都支持），由两个 `goreleaser*.yaml` 的 `before.hooks` 用 `go run` 调用。参数固定为 `<multi|single> <app> <raw_version> <wake_output> <wake_profile> <wake_build_dir>`；只用 Go 标准库 `archive/tar`、`archive/zip`，不依赖系统的 `zip` / `7z` / PowerShell，macOS / Linux / Windows 的 CI 与本地环境一致可跑。
- 前置工具 `wails3-wake-cli`（安装与用法见 `wails3-wake-cli` skill）：`wake-build` 在 `wails3 build` 之前用它原地改写 `wails.yaml`，本 skill 不再附带任何同步脚本。
  - `wails3-wake-cli govar set <version_file> <version_symbol>=<RawVersion>`：路径和变量名以 `wails.yaml` 的 `project.version_file` / `project.version_symbol` 为准，不写死；`wake-build` 先用 `wails3-wake-cli get` 读取这两个字段，再把 RawVersion 写入该 Go 源文件的静态字符串变量，Wake 构建时从该变量读取应用版本。
  - `wails3-wake-cli set build.ldflags="['<WAILS3_LDFLAGS>']"`：只改顶格 `build.ldflags`，写成单元素列表（Wake 要求数组），整串就是一个 `-ldflags` 参数；`WAILS3_LDFLAGS` 为空时跳过，`targets.<os>/<arch>.ldflags` 与 `binaries.*.ldflags` 原样保留。值里不要带单引号。Version / GitCommit 不走这里，而是由 `wails.yaml` 的 `project.version_file` / `project.version_symbol` / `project.commit_symbol` 交给 Wake 自动处理。
  - 可用 `wails3-wake-cli check` 离线校验 `wails.yaml`，不需要启用 Wake。
- 以上文件需保持口径一致：产物文件名只从 `APP_NAME` 与 `RAW_VERSION` 取，系统 / 架构写死在 `scripts/package-*.go` 里；安装包目录、工作区目录与 profile 分别由 `WAKE_OUTPUT` / `WAKE_BUILD_DIR` / `WAKE_PROFILE` 注入，模板与脚本不写死。`before.hooks` 按平台调用三个脚本，`goreleaser.yaml` 传 `multi`、`goreleaser-single.yaml` 传 `single`。

## 1. 范围与约束

1.1 本规范定义 Wails v3 + Wake 安装包与升级器载荷复制到 `release/` 的文件名模板、版本写法与校验要求，作为对外契约。

1.2 **编译与安装包由 Wake 完成**：`WAILS_EXP_USE_WAKE=1 wails3 build <WAKE_PROFILE>`（`WAKE_PROFILE ?= setup` 是默认聚合 profile）根据 `wails.yaml` 的 `formats` 把安装包发布到 `build.output`：聚合 profile 在 `<os>-<arch>/` 子目录下，单目标 profile 直接平铺在根目录。Makefile 用 `WAKE_OUTPUT ?= bin` 指定同一目录并注入给 GoReleaser；改目录时 `WAKE_OUTPUT` 必须与 `wails.yaml` 的 `build.output` 一致。

1.3 **GoReleaser 只复制现有文件并把载荷打包后落到 `release/`**：把 `<WAKE_OUTPUT>/<os>-<arch>/`（单目标 profile 为平铺的 `<WAKE_OUTPUT>/`）里的安装包复制为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`（签名 / 未签名都适配，见 §2.9），由 `before.hooks` 通过 `go run` 调用 `scripts/package-{linux,darwin,windows}.go`，把 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/` 里的升级器载荷打成 `release/updater-<APP>-<RawVersion>-<os>-<arch>.<ext>`，并把 darwin 的 `<APP>.app` 再压一份 `release/<APP>-<RawVersion>-darwin-<arch>.app.zip` 作为可分发安装包，最后生成 `dist/SHA256SUMS`。不编译、不用 `nfpms`、不在 `before.hooks` 跑任何 `wails3` 命令；唯一读取 `<WAKE_BUILD_DIR>` 工作区的地方是升级器载荷与 darwin `.app` 分发包。

1.4 命名模板、目录结构、版本写法属于契约内容，不得调整。

1.5 产物数量是**派生值**，不属于契约内容：它由本次声明的平台集合（§2）与各 profile 的 `formats` 决定；升级器载荷与 darwin `.app` 分发包随平台集合产出，与 `formats` 无关。未声明的平台或格式不产出，也不构成产物缺失。

1.6 校验文件的覆盖范围按本次实际产出的文件计算（§5）。

1.7 文档中不出现具体产品名：`<APP>` 表示主程序名，实现时由项目名替换。安装包文件名以 `<APP>` 开头，例如 `<APP>-<RawVersion>-linux-amd64.deb`；升级器载荷文件名以 `updater-` 开头，例如 `updater-<APP>-<RawVersion>-linux-amd64.tar.gz`。

## 2. 平台矩阵

2.1 平台以 (OS, Arch) 组合标识，完整矩阵共 6 个组合：

| OS      | Arch         | 允许的 `formats`                                  |
|---------|--------------|---------------------------------------------------|
| linux   | amd64, arm64 | `appimage` / `deb` / `rpm` / `archlinux` / `void` |
| darwin  | amd64, arm64 | `dmg`                                             |
| windows | amd64, arm64 | `nsis` / `msix`                                   |

darwin 额外产出可分发 `.app` 包：`<APP>.app` 是 Wake 的默认 GUI 输出（bundle 目录），不是 `formats` 值；它除作升级器载荷（§2.8）外，还压成 `<APP>-<RawVersion>-darwin-<arch>.app.zip` 随 Release 发布。GitHub Releases 与 CNB Release 附件都只接受文件，裸 `.app` 目录无法上传，因此必须压缩。

2.2 一次发布声明平台集合 P（P ⊆ 完整矩阵），产物只在 P 上生成。发布 job 可按 (os, arch) 拆；若拆 job，每个 job 使用只含该目标的具名 profile（如 `release-linux-amd64`），配 `WAKE_PROFILE=<profile>` 与 `goreleaser-single.yaml`（`make goreleaser-single-release`）。移动端不在本规范范围。

2.3 `formats` 决定 `<WAKE_OUTPUT>` 下的文件名与要求（聚合 profile 在 `<os>-<arch>/` 子目录下，单目标 profile 平铺在 `<WAKE_OUTPUT>/`）：

| `formats`   | 平台    | `<WAKE_OUTPUT>` 下的文件名                                       | 要求                                                        |
|-------------|---------|------------------------------------------------------------------|-------------------------------------------------------------|
| `deb`       | linux   | `<APP>_<version>_<arch>.deb`                                     | 签名用 `linux.signing`                                      |
| `rpm`       | linux   | `<APP>-<version>.<arch>.rpm`                                     | 签名同上                                                    |
| `archlinux` | linux   | `<APP>-<version>-<arch>.pkg.tar.zst`                             | 无额外工具                                                  |
| `void`      | linux   | `<APP>-<version>_1.<x86_64/aarch64>.xbps`（版本里的 `-` 变 `~`） | 无内置签名                                                  |
| `appimage`  | linux   | `<APP>-<arch>.AppImage`                                          | 需目标运行时；跨平台必须给 `packages.appimage.runtime_root` |
| `dmg`       | darwin  | `<APP>.dmg`                                                      | 签名 / 公证走 `darwin.signing` / `darwin.notarization`      |
| `nsis`      | windows | `<APP>-installer.exe`                                            | 需 `makensis`                                               |
| `msix`      | windows | `<APP>.msix`                                                     | 纯 Go 写入，无需 Windows SDK                                |

`app` 不是 `formats` 值：Wake 默认输出 macOS GUI 的 `<APP>.app` bundle。模板从 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/<APP>.app` 取同一份 bundle，额外压出 `release/<APP>-<RawVersion>-darwin-<arch>.app.zip` 作为可分发安装包；签名 / 公证后的 bundle 同样适用，包内只有 `<APP>.app` 一个顶层条目。

2.4 `WAILS_EXP_USE_WAKE=1` **存在**即启用（设为 `0` 或空字符串不会关闭），每个新终端 / CI job 都要重设。Makefile 用 `WAKE_ENV ?= WAILS_EXP_USE_WAKE=1` 注入。

2.5 启用 Wake 后 `wails.yaml` 是唯一构建配置，`Taskfile` 被忽略。Makefile 调用 `wails3 build <WAKE_PROFILE>`，默认 `setup`（聚合 profile）；按 (os, arch) 拆 job 时传只含该目标的具名 profile（如 `WAKE_PROFILE=release-linux-amd64`）并改用 `goreleaser-single.yaml`。具名 profile 是完整构建请求，不能再叠加 `--targets` / `--formats`。Wake 也支持不指定 profile 的匿名请求配合 `--targets` / `--formats`，但该形式不在本模板范围内。向导生成的 `profiles.setup` 可当聚合 profile 用，会构建其中声明的全部目标。

2.6 **PureGo 与 Wake 是两个独立开关**（见 https://wails.io/zh-cn/experimental/#-cgo-purego）：`WAILS_PUREGO=1` 用于追加 `purego` tag，不替代 `WAILS_EXP_USE_WAKE`。Wake 中调用方或 `build.environment` 的 `CGO_ENABLED=0` 会让 macOS/Linux GUI 自动追加 `purego` tag；显式选择 `purego` tag 且未显式给出 `CGO_ENABLED=1` 时，CGO 默认为关闭。PureGo 免除编译期 C 工具链，可从任意桌面宿主交叉编译 macOS/Linux；不解除 Linux 运行时 GTK/WebKit 依赖，也不免除 NSIS 等打包工具与签名要求。清单写法为 `build.tags: [purego]` + `build.environment.CGO_ENABLED: "0"`；若某个 `targets.<os>/<arch>.environment` 已声明，它会整体替换 `build.environment`，该目标必须重新写入 `CGO_ENABLED: "0"`（`tags` 是追加，不需要因继承而重复）。直接用 `go build` 时只设 `CGO_ENABLED=0` 而不加 `-tags purego` 才会报 `undefined: requires_CGO_ENABLED_1_or_build_tag_purego`，这不是 Wake 构建的错误。

2.7 产物集合按声明取，不补齐、不生成占位文件。

2.8 升级器载荷由 Wake 写到 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/`，与 `formats` 无关：linux 为无扩展名主程序 `<APP>`，darwin 为 `<APP>.app` 目录，windows 为 `<APP>.exe`。hook 直接从该目录打包，包内只有载荷一个顶层条目：linux → `updater-<APP>-<RawVersion>-linux-<arch>.tar.gz`（内含 `<APP>`），darwin → `.zip`（内含 `<APP>.app`），windows → `.zip`（内含 `<APP>.exe`）。darwin 的 `<APP>.app` 还额外压一份 `<APP>-<RawVersion>-darwin-<arch>.app.zip` 作为可分发安装包（同样只含 `<APP>.app` 一个顶层条目），与升级器载荷共用源 bundle。载荷不存在时对应 hook 跳过，不补占位文件；路径由 `WAKE_BUILD_DIR`（默认 `.wails/build`）与 `WAKE_PROFILE`（默认 `setup`）注入，换 profile 或工作区目录只改 Makefile 变量。

2.9 **安装包复制兼容签名 / 未签名两种文件名**：§2.3 表格给的是未签名形态；开启签名后 Wake 写进 `<WAKE_OUTPUT>`（聚合 profile 为 `<os>-<arch>/` 子目录，单目标 profile 平铺）的文件名会变，`scripts/package-*.go` 按「签名版 → 未签名版」的顺序挑第一个存在的文件，统一复制成 §4 的契约名；签不签名都不需要改模板。

| `formats`   | 未签名（§2.3 形态）   | 签名后的候选形态（按优先级）                                   |
|-------------|------------------------|----------------------------------------------------------------|
| `deb`       | `<name>.deb`           | `<name>.deb.signed` → `<name>.signed.deb`                     |
| `rpm`       | `<name>.rpm`           | `<name>.rpm.signed` → `<name>.signed.rpm`                     |
| `archlinux` | `<name>.pkg.tar.zst`   | `<name>.pkg.tar.zst.signed` → `<name>.signed.pkg.tar.zst`     |
| `void`      | `<name>.xbps`          | `<name>.xbps.signed` → `<name>.signed.xbps`                   |
| `appimage`  | `<name>.AppImage`      | `<name>.AppImage.signed` → `<name>.signed.AppImage`           |
| `dmg`       | `<name>.dmg`           | `<name>.signed.dmg` → `<name>.dmg.signed`                     |
| `nsis`      | `<name>-installer.exe` | `<name>-installer.signed.exe` → `<name>-installer.exe.signed` |
| `msix`      | `<name>.msix`          | `<name>.msix.signed` → `<name>.signed.msix`                   |

- 签名版和未签名版同时存在时**取签名版**，未签名原件不会进 `release/`；只有未签名版时回退到未签名；两者都没有则跳过、不报错、不生成占位文件（§2.7）。
- 签名版有多种命名写法（后缀 `.signed` 或插在扩展名前）时上表已覆盖常见的两种；签名脚本若产出别的形态，需要同步改模板里对应的候选 glob。
- 复制目标名与未签名时完全一致：`release/<APP>-<RawVersion>-<os>-<arch>.<ext>`，不含 `.signed`；`SHA256SUMS` 也按契约名覆盖（§4.4）。
- 独立的分离签名文件（如 `*.pkg.tar.zst.sig`）不参与复制，不计入产物数量（§5）。升级器载荷读的是裸二进制 / `.app` / `.exe`，不受签名影响。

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

时间戳版在 SemVer 下会被解释为 `YYYYMMDDHHmmss.0.0`（主版本号极大），更新器会把它排在所有常规 `X.Y.Z` 之上（见 §7.4）。

### 3.2 版本写法：统一 RawVersion，不做格式分叉

版本串只有一种：**RawVersion**，即 tag 去掉 `v` 的原始串，连字符保留，如 `1.2.3`、`1.2.3-rc.1`、`1.2.3-nightly.20260101`、`20260101123456`。

- `v` 只出现在 tag 上；Go 版本变量（`project.version_file` / `project.version_symbol`）、Wake 产出的安装包文件名、`release/` 下的产物文件名与 `SHA256SUMS` 覆盖范围都只用 RawVersion。
- 各 `formats` 的版本写法由 Wake 自行处理，GoReleaser 不做任何 `replace` / `tr`，也不按格式另立版本变量。
- 客户端按 tag 拼下载文件名时，结果必须与 §4 的产物文件名逐字一致，否则下载 404。

### 3.3 各形态的取值

产物文件名以 `<APP>-<RawVersion>-linux-amd64.deb` 为例：

| 形态     | tag                       | RawVersion               | 产物文件名                                     |
|----------|---------------------------|--------------------------|------------------------------------------------|
| 正式版   | `v1.2.3`                  | `1.2.3`                  | `<APP>-1.2.3-linux-amd64.deb`                  |
| RC       | `v1.2.3-rc.1`             | `1.2.3-rc.1`             | `<APP>-1.2.3-rc.1-linux-amd64.deb`             |
| Beta     | `v1.2.3-beta.1`           | `1.2.3-beta.1`           | `<APP>-1.2.3-beta.1-linux-amd64.deb`           |
| Alpha    | `v1.2.3-alpha.1`          | `1.2.3-alpha.1`          | `<APP>-1.2.3-alpha.1-linux-amd64.deb`          |
| nightly  | `v1.2.3-nightly.20260101` | `1.2.3-nightly.20260101` | `<APP>-1.2.3-nightly.20260101-linux-amd64.deb` |
| 时间戳版 | `v20260101123456`         | `20260101123456`         | `<APP>-20260101123456-linux-amd64.deb`         |

### 3.4 实现要求：版本变量必须复制

版本串只允许有一份定义。实现方必须在自己的 Makefile 里**原样复制**下面的变量块（变量名、sed 规则、语义都不得改动），其余位置只读取变量：

```make
# 版本信息（支持外部传入）：VERSION=v1.2.3 make goreleaser-release
# 注意：若本地存在形如 refs/tags/vX.Y.Z 的异常标签，git describe 会返回带路径前缀的
# 版本号（如 refs/tags/v0.0.32-...），此处统一剥离该前缀，避免污染产物名。
VERSION ?= $(shell v=$$(git describe --tags --always --dirty 2>/dev/null | sed 's|^refs/tags/||'); [ -n "$$v" ] && echo "$$v" || echo "dev")

# 构建时注入的版本名：流水线在 tag 创建前构建，用 GORELEASER_CURRENT_TAG 覆盖当前 tag；
# 本仓库的 tag 可能被 git describe 识别成 refs/tags/...，这里统一剥掉前缀。
GORELEASER_CURRENT_TAG = $(patsubst refs/tags/%,%,$(VERSION))

# RawVersion：去掉 tag 的 v 前缀，连字符原样保留。六种 tag 形态都在这里：
#   1.2.3 / 1.2.3-rc.1 / 1.2.3-beta.1 / 1.2.3-alpha.1 / 1.2.3-nightly.20260101 / 20260101123456
GORELEASER_RAW_VERSION = $(shell printf '%s' '$(GORELEASER_CURRENT_TAG)' | sed -E 's/^[vV]//')

# 额外注入的 VERSION，取值与 GORELEASER_CURRENT_TAG 一致。
GORELEASER_WAILS3_VERSION = $(GORELEASER_CURRENT_TAG)

# 传给 goreleaser 与版本脚本的环境变量（.Env 只认真实环境变量名）。
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' VERSION='$(GORELEASER_WAILS3_VERSION)' APP_NAME='$(APP_NAME)' WAKE_OUTPUT='$(WAKE_OUTPUT)' WAKE_PROFILE='$(WAKE_PROFILE)' WAKE_BUILD_DIR='$(WAKE_BUILD_DIR)'
```

使用要求：

- 上面整段（含 `VERSION`）都要复制。`VERSION` 支持外部传入（`VERSION=v1.2.3 make ...`），流水线在 tag 创建前就靠它构建；未传入时回退 `git describe`。
- 以命令前缀方式传递：`$(GORELEASER_ENV) goreleaser release ...`，不要 `export`，避免污染 make 的全局环境。
- `.Env` 取的是**环境变量名**，不是 make 变量名：`GORELEASER_RAW_VERSION` 经 `GORELEASER_ENV` 注入后叫 `RAW_VERSION`，模板里必须写 `{{ .Env.RAW_VERSION }}`，写错会在渲染时报 `map has no entry for key`。`WAKE_OUTPUT` / `WAKE_PROFILE` / `WAKE_BUILD_DIR` 注入后同名，模板里直接写 `{{ .Env.WAKE_OUTPUT }}` / `{{ .Env.WAKE_PROFILE }}` / `{{ .Env.WAKE_BUILD_DIR }}`。
- Version 与 GitCommit 由 Wake 自动处理，配置在 `wails.yaml` 的 `project` 块：

```yaml
project:
  # Wake 自动处理
  version_file: internal/buildinfo/version.go
  version_symbol: Version
  commit_symbol: <module>/internal/buildinfo.GitCommit
```

`version_file` 指向声明应用版本的 Go 文件，`version_symbol` 是该文件里的静态字符串变量名，`commit_symbol` 是接收 git commit 的完整符号路径（`<module>/<包路径>.<变量>`）。Wake 构建时从 `version_file` 的 `version_symbol` 读取版本，并自动把仓库 revision 通过链接器注入 `commit_symbol`。构建前由 `wake-build` 更新该 Go 变量，命令形如：

```sh
wails3-wake-cli govar set <version_file> <version_symbol>='$(GORELEASER_RAW_VERSION)'
# 例如 wails3-wake-cli govar set internal/buildinfo/version.go Version='$(GORELEASER_RAW_VERSION)'
```
- `WAILS3_LDFLAGS`（写入 `build.ldflags`）只用于除 Version / GitCommit 之外的额外 `-X` 符号（如 `main.channel`），Version / GitCommit 不要重复写到这里。`wails3 build` 没有 `-ldflags` 参数，具名 profile 还会拒绝 `-tags` 这类覆盖（`named profile "setup" is a complete build request and does not accept artifact-affecting overrides`）。用 `WAILS3_LDFLAGS` 交给 `wails3-wake-cli set build.ldflags="['<WAILS3_LDFLAGS>']"` 写进去，整串就是一个 `-ldflags` 参数，多个 `-X` 用空格分隔、值里不要带空格和单引号：

```make
WAILS3_LDFLAGS = -X main.channel=$(GORELEASER_RAW_VERSION)
```

也可以临时从命令行覆盖：`make goreleaser-release WAILS3_LDFLAGS='-X main.channel=beta'`。它是整体替换，`wails.yaml` 里手写的 `build.ldflags` 会被覆盖，不要两边都写；不设就完全不动原文。

## 4. 产物清单（完整矩阵 25 项）

本节给出完整矩阵（P 为 6 个组合，Linux 格式全开）下的产物全集，共 25 项：18 个复制到 `release/` 的安装包 / 应用包（16 个 Wake 安装包 + 2 个 darwin `.app.zip` 分发包）+ 6 个升级器载荷 + 1 项 `SHA256SUMS`。各节标题括号内的条数即该全集下的数量。

当发布声明的 P 或 `formats` 为子集时，产物集合按同一套文件名模板裁剪：模板不变，数量减少（§1.5）。核对时以本次声明为基准，不以 25 为基准。

条目按系统组织。`{amd64,arm64}` 表示架构位，每个条目在两个架构各产出一份；安装包行的 `源文件名` 列是 `<WAKE_OUTPUT>/<os>-<arch>/`（单目标 profile 平铺在 `<WAKE_OUTPUT>/`）下 Wake 产出的**未签名**文件名示例，签名后的候选形态见 §2.9，产物名不变；升级器载荷行的源路径在 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/` 下。

### 4.1 Linux（完整矩阵 12 项）

| 产物        | 源文件名（示例）                                                      | 产物文件名                                              |
|-------------|-----------------------------------------------------------------------|---------------------------------------------------------|
| appimage    | `<APP>-{amd64,arm64}.AppImage`                                        | `<APP>-<RawVersion>-linux-{amd64,arm64}.AppImage`       |
| deb         | `<APP>_<RawVersion>_{amd64,arm64}.deb`                                | `<APP>-<RawVersion>-linux-{amd64,arm64}.deb`            |
| rpm         | `<APP>-<RawVersion>.{amd64,arm64}.rpm`                                | `<APP>-<RawVersion>-linux-{amd64,arm64}.rpm`            |
| pkg.tar.zst | `<APP>-<RawVersion>-{amd64,arm64}.pkg.tar.zst`                        | `<APP>-<RawVersion>-linux-{amd64,arm64}.pkg.tar.zst`    |
| xbps        | `<APP>-<version-with-dashes-as-tildes>_1.{x86_64,aarch64}.xbps`       | `<APP>-<RawVersion>-linux-{amd64,arm64}.xbps`           |
| 升级器载荷  | `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/linux-{amd64,arm64}/artifacts/<APP>` | `updater-<APP>-<RawVersion>-linux-{amd64,arm64}.tar.gz` |

Linux 各 `formats` 的要求见 §2.3；未声明的格式不产出，也不补占位文件。`xbps` 的源版本把 `-` 改写为 `~`，源架构名按 `amd64 → x86_64`、`arm64 → aarch64` 映射，产物文件名仍统一用 `RawVersion` 与 `amd64` / `arm64`。

### 4.2 darwin（完整矩阵 6 项）

| 产物       | 源文件名（示例）                                                           | 产物文件名                                            |
|------------|----------------------------------------------------------------------------|-------------------------------------------------------|
| dmg        | `<WAKE_OUTPUT>/darwin-{amd64,arm64}/` 下的 `<APP>.dmg`                     | `<APP>-<RawVersion>-darwin-{amd64,arm64}.dmg`         |
| app 包     | `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/darwin-{amd64,arm64}/artifacts/<APP>.app` | `<APP>-<RawVersion>-darwin-{amd64,arm64}.app.zip`     |
| 升级器载荷 | `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/darwin-{amd64,arm64}/artifacts/<APP>.app` | `updater-<APP>-<RawVersion>-darwin-{amd64,arm64}.zip` |

`.app` 是 bundle 目录，GitHub Releases / CNB Release 附件只接受文件，因此分发包必须是 `.app.zip`，包内保留 `<APP>.app` 单一顶层条目。`.app.zip` 与 windows `.exe` 的 zip 均由 `scripts/package-darwin.go` / `scripts/package-windows.go` 用 Go 标准库 `archive/zip` 生成，不依赖宿主的 `zip` / `7z` / PowerShell。

### 4.3 windows（完整矩阵 6 项）

| 产物       | 源文件名（示例）                                                            | 产物文件名                                               |
|------------|-----------------------------------------------------------------------------|----------------------------------------------------------|
| exe        | `<WAKE_OUTPUT>/windows-{amd64,arm64}/` 下的 `<APP>-installer.exe`           | `<APP>-<RawVersion>-windows-{amd64,arm64}-installer.exe` |
| msix       | `<WAKE_OUTPUT>/windows-{amd64,arm64}/` 下的 `<APP>.msix`                    | `<APP>-<RawVersion>-windows-{amd64,arm64}.msix`          |
| 升级器载荷 | `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/windows-{amd64,arm64}/artifacts/<APP>.exe` | `updater-<APP>-<RawVersion>-windows-{amd64,arm64}.zip`   |

### 4.4 校验文件（1）

```
SHA256SUMS
```

必须覆盖本次产出的全部文件（完整矩阵下为除自身外的 24 项）。

升级器载荷已打包为单个 `.tar.gz` / `.zip` 文件，`release/updater-*` 在 `SHA256SUMS` 里逐包占一行，不存在目录展开或同名内部条目互相覆盖的问题。

## 5. 完整性校验

- `SHA256SUMS` 必须产出，且必须覆盖本次产出的全部文件（完整矩阵下为除自身外的 24 项）。
- 签名文件（若有）独立于产物计数，不计入总数。
- 判定发布是否完整，以本次声明的平台集合 P 与 `formats` 为基准（§1.5、§2、§4），不以完整矩阵为基准。
- 未声明的平台或格式不补占位文件。

## 6. 复制到 release/ 流程

```sh
# 聚合 profile
VERSION=<tag> make goreleaser-release
# 单目标 profile（按 (os, arch) 拆 job）
VERSION=<tag> make goreleaser-single-release WAKE_PROFILE=<os>-<arch>
```

1. **构建**：`wake-build` 先从 `wails.yaml` 读取 `project.version_file` / `project.version_symbol`，用 `wails3-wake-cli govar set <version_file> <version_symbol>=<RawVersion>` 把 RawVersion 写进对应 Go 变量；再用 `wails3-wake-cli set build.ldflags="['<WAILS3_LDFLAGS>']"` 写额外的 `build.ldflags`（`WAILS3_LDFLAGS` 为空则跳过）。`Version` 由 Wake 从 `version_file` / `version_symbol` 读取，`GitCommit` 由 Wake 按 `project.commit_symbol` 自动注入，都不走 `WAILS3_LDFLAGS`。最后 `WAILS_EXP_USE_WAKE=1 wails3 build $(WAKE_PROFILE)`，安装包由 Wake 发布到 `<WAKE_OUTPUT>`（聚合 profile 在 `<os>-<arch>/` 子目录，单目标 profile 平铺）。
2. **复制与打包**：GoReleaser 的 `before.hooks` 先清空并重建 `release/`，再用 `go run` 依次调用 `scripts/package-linux.go`、`scripts/package-darwin.go`、`scripts/package-windows.go`（聚合 profile 传 `multi`，单目标 profile 传 `single`）。脚本按 §2.9 的「签名版优先、未签名版回退」从 `<WAKE_OUTPUT>/<os>-<arch>/`（单目标 profile 为平铺 `<WAKE_OUTPUT>/`）复制安装包为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`（目标名不含 `.signed`），并把 `<WAKE_BUILD_DIR>/<WAKE_PROFILE>/<os>-<arch>/artifacts/` 下的载荷打成 `release/updater-<APP>-<RawVersion>-<os>-<arch>.<ext>`；darwin 再从同一 `<APP>.app` 压出 `release/<APP>-<RawVersion>-darwin-<arch>.app.zip` 分发包；Wake 的 `<WAKE_OUTPUT>` 与 `<WAKE_BUILD_DIR>` 工作区均保持原样。
3. **校验**：`checksum.extra_files` 只选中 `release/` 里的文件（安装包三类 glob 加 `release/updater-*` 一条；darwin glob 同时覆盖 `.dmg` 与 `.app.zip`），生成 `dist/SHA256SUMS`。GoReleaser 2.20.2 在 `before.hooks` 后仍要求 `dist/` 为空，所以产物不写入 `dist/`；`--clean` 只清空 `dist/`，必须在构建之后跑。
4. 每个系统把自己的 `release/` 产物与 `dist/SHA256SUMS` 上传为 CI artifact。

## 7. 多版本号升级对比规则

7.1 对比由更新器提供程序完成，不是扫描 `updater-*` 文件挑最高版本：它用本次 release 的 tag 与客户端 `CurrentVersion` 调 `semver.IsNewer(tag, CurrentVersion)`。本模板的 `CurrentVersion` 必须传 RawVersion（tag 去掉 `v`）；tag 的 `v` 前缀由提供程序统一处理，`updater-` 前缀、平台、架构、扩展名都不参与对比。

7.2 同一次发布的 6 个 `updater-*` 必须全部对应同一个 tag / RawVersion。提供程序按平台 + 架构匹配资产，一个 Release 里混放不同版本的载荷会让它选错包；旧版本留在旧 Release 里，不要混进本次发布，也不要改写版本号。

7.3 版本先后按 SemVer 2.0.0（`golang.org/x/mod/semver`）优先级：

1. 合法版本形如 `MAJOR[.MINOR[.PATCH]]`，可带 `-预发布` 与 `+元数据`；省略的段按 0 处理，元数据忽略，`v` 前缀有无等价。
2. 主版本、次版本、补丁号逐段作数值比较。
3. 无预发布高于有预发布。
4. 预发布按点分段逐段比：数字段按数值、字母段按字典序，数字段低于字母段，前缀相同则段数多的更高。因此 §3.1 四类预发布的实际顺序是 `rc` > `nightly` > `beta` > `alpha`，同类再按序号 / 日期数值比。

7.4 时间戳版 `YYYYMMDDHHmmss`（§3.1）会被 `x/mod/semver` 解析成 `<时间戳>.0.0`，仍是合法版本。因为主版本号是 14 位数字，它高于任何常规 `X.Y.Z`；两个时间戳版之间按数值比较，后生成的更高。因此一旦从常规版本升级到时间戳版，就不会再自动降回常规版本。需要持续自动升级的发布应始终用 `X.Y.Z` 形态（含预发布），时间戳版只用于一次性构建标识。

7.5 预发布还受提供程序配置约束：默认 `Prerelease: false` 只查 `/releases/latest`，完全看不到 rc / beta / alpha / nightly；要升级到预发布必须设 `Prerelease: true`，此时它取 releases 列表里第一个非 draft 项（按 API 顺序，不保证是 semver 最高），发布流程必须保证目标预发布位于列表首项。

7.6 `IsNewer` 严格大于才更新，相等或更小返回「无更新」，不做降级；`SkipVersion` 指定的版本视为已是最新。

7.7 对比只决定是否下载，不参与文件名拼接。下载文件名必须用 §4 的模板逐字拼出 `updater-<APP>-<RawVersion>-<os>-<arch>.<ext>`，否则 404。

## 8. UPX 压缩（默认关闭）

8.1 UPX 由 Wake 在构建阶段处理，配置在 `wails.yaml`，不走 GoReleaser 的 `upx:` 块（本 skill 的 GoReleaser 只复制 Wake 已产出的安装包，不编译二进制）。涉及两个 key：

| key                              | 类型    | 取值                  | 说明                                               |
|----------------------------------|---------|-----------------------|----------------------------------------------------|
| `project.upx_level`              | integer | `0`（默认）/ `1`–`9` | 全局强度；`0` 表示禁用，默认 `0` 即关闭            |
| `binaries["<binary>"].upx_level` | integer | `0` / `1`–`9`        | 单个二进制强度，覆盖 `project.upx_level`；`0` 禁用 |

8.2 **默认关闭**：`project.upx_level` 保持默认 `0`（不写或写 `0` 均可），且不要在 `binaries["<binary>"].upx_level` 设为 `1`–`9`。`1`–`9` 才是压缩等级，仅在明确需要时显式设置；按平台 / 二进制单独写入即可，未声明的沿用全局值。

8.3 macOS 与开发环境（dev）会跳过 UPX，即使设了 `1`–`9` 也不压缩；其余平台按上述 value 执行。关闭时产物与未压缩构建一致，本 skill 的文件名与 §4 校验规则不受影响。
