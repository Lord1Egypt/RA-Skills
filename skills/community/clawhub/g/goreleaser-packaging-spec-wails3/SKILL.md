---

name: goreleaser-packaging-spec-wails3

slug: goreleaser-packaging-spec-wails3

displayName: Wails3（Wake）+ GoReleaser 打包规范

version: '1.1.8'

summary: 面向 Wails v3 + Wake 桌面应用，把 build.output 里的安装包按契约名复制到 release/ 的规格。

license: MIT

description: "Wake 编译并用 wails.yaml 的 formats 把安装包发布到 build.output；GoReleaser 只按契约名复制这些文件到 release/ 并生成 SHA256SUMS。"

display_name: "Wails3（Wake）+ GoReleaser 打包规范"

display_name_en: "Wails3 Wake Packaging Spec"

description_zh: "定义 Wake 安装包的文件名契约，以及从 build.output 按契约名复制到 release/、生成校验清单的规则。"

description_en: "Defines installer naming and copy-to-release rules for Wails v3 Wake builds."

---

# Wails3（Wake）+ GoReleaser 打包规范

## 模板标识

本 SKILL 对应的 `goreleaser.yaml` 模板名为：**Wails3（Wake）+ GoReleaser 打包规范（goreleaser-packaging-spec-wails3）**。项目落地时必须在 `.goreleaser.yaml` 头部注释原样保留该名字，格式为 `displayName（name/slug）`；不得省略，否则后续无法追溯原始模板。

## 附带资源

以下文件是**可直接套用的模板**，用前按项目替换 `<APP>` 即可。

- `references/goreleaser.yaml`：GoReleaser 配置模板，含 `before.hooks` 复制到 `release/` 的条目与 `checksum.extra_files`；只把 `<WAKE_OUTPUT>/<os>-<arch>/` 下 Wake 已产出的安装包按契约名复制为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`，并生成 `dist/SHA256SUMS`。构建由 Makefile 的 `wake-build` 调用 `wails3 build` 完成，GoReleaser 配置本身不参与构建。
- `references/Makefile.md`：完整 Makefile 模板，开头一段即完整文件，整段复制成项目根目录的 `Makefile` 即可用；含版本变量块（必须原样保留）与 `wake-build` / `goreleaser-snapshot` / `goreleaser-release` 目标。替换 `<APP>` 后即可用。扩展点：`WAILS3_LDFLAGS` 注入链接期 `-X`、`GORELEASER_EXTRA_ENV` 以 `KEY='value'` 注入额外环境变量、`GORELEASER_EXTRA_ARGS` 追加 goreleaser CLI 参数。
- `scripts/sync-wails3-version.sh`：把 `RAW_VERSION` 写入 `wails.yaml` 的 `project.version`，由 `wake-build` 在 `wails3 build` 之前调用；放到项目的 `scripts/` 下。
- `scripts/sync-wails3-ldflags.sh`：把 `WAILS3_LDFLAGS` 写进 `wails.yaml` 顶格 `build:` 下的 `build.ldflags`，同样由 `wake-build` 在 `wails3 build` 之前调用；`WAILS3_LDFLAGS` 为空时只打印跳过、不改文件。只动 `build.ldflags`，`targets.<os>/<arch>.ldflags` 与 `binaries.*.ldflags` 原样保留。
- 两者需保持口径一致：产物文件名只从 `APP_NAME` 与 `RAW_VERSION` 取，系统 / 架构写死在 `before.hooks` 的十六条复制到 `release/` 命令里；不生成 `manifest.json`，复制的是 Wake 产出的安装包，不改 `<WAKE_OUTPUT>`。

## 1. 范围与约束

1.1 本规范定义 Wails v3 + Wake 安装包复制到 `release/` 的文件名模板、版本写法与校验要求，作为对外契约。

1.2 **编译与安装包由 Wake 完成**：`WAILS_EXP_USE_WAKE=1 wails3 build setup`（`setup` 是 Makefile 的 `WAKE_PROFILE ?= setup` 默认值）根据 `wails.yaml` 的 `formats` 把安装包发布到 `build.output` 下的 `<os>-<arch>/` 目录。Makefile 用 `WAKE_OUTPUT ?= bin` 指定同一目录并注入给 GoReleaser；改目录时 `WAKE_OUTPUT` 必须与 `wails.yaml` 的 `build.output` 一致。

1.3 **GoReleaser 只复制现有文件并按契约名落到 `release/`**：把 `<WAKE_OUTPUT>/<os>-<arch>/` 里的安装包复制为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`，并生成 `dist/SHA256SUMS`。不编译、不用 `nfpms`、不在 `before.hooks` 跑任何 `wails3` 命令、不处理 macOS `.app` 或主程序、不读 `.wails/`。

1.4 命名模板、目录结构、版本写法属于契约内容，不得调整。

1.5 产物数量是**派生值**，不属于契约内容：它由本次声明的平台集合（§2）与各 profile 的 `formats` 决定；未声明的平台或格式不产出，也不构成产物缺失。

1.6 校验文件的覆盖范围按本次实际产出的文件计算（§5）。

1.7 文档中不出现具体产品名：`<APP>` 表示主程序名，实现时由项目名替换。产物文件名一律以 `<APP>` 开头，例如 `<APP>-<RawVersion>-linux-amd64.deb`。

## 2. 平台矩阵

2.1 平台以 (OS, Arch) 组合标识，完整矩阵共 6 个组合：

| OS      | Arch         | 允许的 `formats`                                  |
|---------|--------------|---------------------------------------------------|
| linux   | amd64, arm64 | `appimage` / `deb` / `rpm` / `archlinux` / `void` |
| darwin  | amd64, arm64 | `dmg`                                             |
| windows | amd64, arm64 | `nsis` / `msix`                                   |

2.2 一次发布声明平台集合 P（P ⊆ 完整矩阵），产物只在 P 上生成。发布 job 可按 (os, arch) 拆；若拆 job，每个 job 使用只含该目标的具名 profile（如 `release-linux-amd64`）。移动端不在本规范范围。

2.3 `formats` 决定 `<WAKE_OUTPUT>/<os>-<arch>/` 下的文件名与要求：

| `formats`   | 平台    | `<WAKE_OUTPUT>/<os>-<arch>/` 下的文件名                          | 要求                                                        |
|-------------|---------|------------------------------------------------------------------|-------------------------------------------------------------|
| `deb`       | linux   | `<APP>_<version>_<arch>.deb`                                     | 签名用 `linux.signing`                                      |
| `rpm`       | linux   | `<APP>-<version>.<arch>.rpm`                                     | 签名同上                                                    |
| `archlinux` | linux   | `<APP>-<version>-<arch>.pkg.tar.zst`                             | 无额外工具                                                  |
| `void`      | linux   | `<APP>-<version>_1.<x86_64/aarch64>.xbps`（版本里的 `-` 变 `~`） | 无内置签名                                                  |
| `appimage`  | linux   | `<APP>-<arch>.AppImage`                                          | 需目标运行时；跨平台必须给 `packages.appimage.runtime_root` |
| `dmg`       | darwin  | `<APP>.dmg`                                                      | 签名 / 公证走 `darwin.signing` / `darwin.notarization`      |
| `nsis`      | windows | `<APP>-installer.exe`                                            | 需 `makensis`                                               |
| `msix`      | windows | `<APP>.msix`                                                     | 纯 Go 写入，无需 Windows SDK                                |

2.4 `WAILS_EXP_USE_WAKE=1` **存在**即启用（设为 `0` 或空字符串不会关闭），每个新终端 / CI job 都要重设。Makefile 用 `WAKE_ENV ?= WAILS_EXP_USE_WAKE=1` 注入。

2.5 启用 Wake 后 `wails.yaml` 是唯一构建配置，`Taskfile` 被忽略。本模板固定调用 `wails3 build setup`，`setup` 是 Makefile 默认 profile（`WAKE_PROFILE ?= setup`）。具名 profile 是完整构建请求，不能再叠加 `--targets` / `--formats`；按 (os, arch) 拆 job 时，应使用只含该目标的具名 profile（如 `release-linux-amd64`）。Wake 也支持不指定 profile 的匿名请求配合 `--targets` / `--formats`，但该形式不在本模板范围内。向导生成的 `profiles.setup` 可当聚合 profile 用，会构建其中声明的全部目标。

2.6 **PureGo 与 Wake 是两个独立开关**（见 https://wails.io/zh-cn/experimental/#-cgo-purego）：`WAILS_PUREGO=1` 用于追加 `purego` tag，不替代 `WAILS_EXP_USE_WAKE`。Wake 中调用方或 `build.environment` 的 `CGO_ENABLED=0` 会让 macOS/Linux GUI 自动追加 `purego` tag；显式选择 `purego` tag 且未显式给出 `CGO_ENABLED=1` 时，CGO 默认为关闭。PureGo 免除编译期 C 工具链，可从任意桌面宿主交叉编译 macOS/Linux；不解除 Linux 运行时 GTK/WebKit 依赖，也不免除 NSIS 等打包工具与签名要求。清单写法为 `build.tags: [purego]` + `build.environment.CGO_ENABLED: "0"`；若某个 `targets.<os>/<arch>.environment` 已声明，它会整体替换 `build.environment`，该目标必须重新写入 `CGO_ENABLED: "0"`（`tags` 是追加，不需要因继承而重复）。直接用 `go build` 时只设 `CGO_ENABLED=0` 而不加 `-tags purego` 才会报 `undefined: requires_CGO_ENABLED_1_or_build_tag_purego`，这不是 Wake 构建的错误。

2.7 产物集合按声明取，不补齐、不生成占位文件。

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

### 3.2 版本写法：统一 RawVersion，不做格式分叉

版本串只有一种：**RawVersion**，即 tag 去掉 `v` 的原始串，连字符保留，如 `1.2.3`、`1.2.3-rc.1`、`1.2.3-nightly.20260101`、`20260101123456`。

- `v` 只出现在 tag 上；`wails.yaml` 的 `project.version`、Wake 产出的安装包文件名、`release/` 下的产物文件名与 `SHA256SUMS` 覆盖范围都只用 RawVersion。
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
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' VERSION='$(GORELEASER_WAILS3_VERSION)' APP_NAME='$(APP_NAME)' WAKE_OUTPUT='$(WAKE_OUTPUT)'
```

使用要求：

- 上面整段（含 `VERSION`）都要复制。`VERSION` 支持外部传入（`VERSION=v1.2.3 make ...`），流水线在 tag 创建前就靠它构建；未传入时回退 `git describe`。
- 以命令前缀方式传递：`$(GORELEASER_ENV) goreleaser release ...`，不要 `export`，避免污染 make 的全局环境。
- `.Env` 取的是**环境变量名**，不是 make 变量名：`GORELEASER_RAW_VERSION` 经 `GORELEASER_ENV` 注入后叫 `RAW_VERSION`，模板里必须写 `{{ .Env.RAW_VERSION }}`，写错会在渲染时报 `map has no entry for key`。
- 版本必须以字面量写在 `wails.yaml` 的 `project.version`；**不用** `version_file` / `version_symbol`。`scripts/sync-wails3-version.sh` 在构建前写入，只改 `project:` 块下的那行，顶格 schema `version: 3` 不动。
- 需要把版本 / 构建时间等值注入到二进制里时，只能走 `wails.yaml` 的 `build.ldflags`：`wails3 build` 没有 `-ldflags` 参数，具名 profile 还会拒绝 `-tags` 这类覆盖（`named profile "setup" is a complete build request and does not accept artifact-affecting overrides`）。用 `WAILS3_LDFLAGS` 交给 `scripts/sync-wails3-ldflags.sh` 写进去，整串就是一个 `-ldflags` 参数，多个 `-X` 用空格分隔、值里不要带空格：

```make
WAILS3_LDFLAGS = -X main.version=$(GORELEASER_RAW_VERSION) -X main.channel=stable
```

也可以临时从命令行覆盖：`make goreleaser-release WAILS3_LDFLAGS='-X main.version=1.2.3 -X main.channel=beta'`。它是整体替换，`wails.yaml` 里手写的 `build.ldflags` 会被覆盖，不要两边都写；不设就完全不动原文。`project.commit_symbol` 由 Wake 自动注入 git revision，不需要写进 `WAILS3_LDFLAGS`。

## 4. 产物清单（完整矩阵 17 项）

本节给出完整矩阵（P 为 6 个组合，Linux 格式全开）下的产物全集，共 17 项：16 个复制到 `release/` 的安装包 + 1 项 `SHA256SUMS`。各节标题括号内的条数即该全集下的数量。

当发布声明的 P 或 `formats` 为子集时，产物集合按同一套文件名模板裁剪：模板不变，数量减少（§1.5）。核对时以本次声明为基准，不以 17 为基准。

条目按系统组织。`{amd64,arm64}` 表示架构位，每个条目在两个架构各产出一份；`源文件名` 列是 `<WAKE_OUTPUT>/<os>-<arch>/` 下 Wake 产出的文件名示例。

### 4.1 Linux（完整矩阵 10 项）

| 产物        | 源文件名（示例）                                                | 产物文件名                                           |
|-------------|-----------------------------------------------------------------|------------------------------------------------------|
| appimage    | `<APP>-{amd64,arm64}.AppImage`                                  | `<APP>-<RawVersion>-linux-{amd64,arm64}.AppImage`    |
| deb         | `<APP>_<RawVersion>_{amd64,arm64}.deb`                          | `<APP>-<RawVersion>-linux-{amd64,arm64}.deb`         |
| rpm         | `<APP>-<RawVersion>.{amd64,arm64}.rpm`                          | `<APP>-<RawVersion>-linux-{amd64,arm64}.rpm`         |
| pkg.tar.zst | `<APP>-<RawVersion>-{amd64,arm64}.pkg.tar.zst`                  | `<APP>-<RawVersion>-linux-{amd64,arm64}.pkg.tar.zst` |
| xbps        | `<APP>-<version-with-dashes-as-tildes>_1.{x86_64,aarch64}.xbps` | `<APP>-<RawVersion>-linux-{amd64,arm64}.xbps`        |

Linux 各 `formats` 的要求见 §2.3；未声明的格式不产出，也不补占位文件。`xbps` 的源版本把 `-` 改写为 `~`，源架构名按 `amd64 → x86_64`、`arm64 → aarch64` 映射，产物文件名仍统一用 `RawVersion` 与 `amd64` / `arm64`。

### 4.2 darwin（完整矩阵 2 项）

| 产物 | 源文件名（示例）                                       | 产物文件名                                    |
|------|--------------------------------------------------------|-----------------------------------------------|
| dmg  | `<WAKE_OUTPUT>/darwin-{amd64,arm64}/` 下的 `<APP>.dmg` | `<APP>-<RawVersion>-darwin-{amd64,arm64}.dmg` |

### 4.3 windows（完整矩阵 4 项）

| 产物 | 源文件名（示例）                                                  | 产物文件名                                               |
|------|-------------------------------------------------------------------|----------------------------------------------------------|
| exe  | `<WAKE_OUTPUT>/windows-{amd64,arm64}/` 下的 `<APP>-installer.exe` | `<APP>-<RawVersion>-windows-{amd64,arm64}-installer.exe` |
| msix | `<WAKE_OUTPUT>/windows-{amd64,arm64}/` 下的 `<APP>.msix`          | `<APP>-<RawVersion>-windows-{amd64,arm64}.msix`          |

### 4.4 校验文件（1）

```
SHA256SUMS
```

必须覆盖本次产出的全部文件（完整矩阵下为除自身外的 16 项）。

## 5. 完整性校验

- `SHA256SUMS` 必须产出，且必须覆盖本次产出的全部文件（完整矩阵下为除自身外的 16 项）。
- 签名文件（若有）独立于产物计数，不计入总数。
- 判定发布是否完整，以本次声明的平台集合 P 与 `formats` 为基准（§1.5、§2、§4），不以完整矩阵为基准。
- 未声明的平台或格式不补占位文件。

## 6. 复制到 release/ 流程

```sh
VERSION=<tag> make goreleaser-release
```

1. **构建**：`wake-build` 先跑 `scripts/sync-wails3-version.sh` 写 `project.version`，再跑 `scripts/sync-wails3-ldflags.sh` 把 `WAILS3_LDFLAGS` 写进 `build.ldflags`（为空则不改），最后 `WAILS_EXP_USE_WAKE=1 wails3 build setup`，安装包由 Wake 发布到 `<WAKE_OUTPUT>/<os>-<arch>/`。
2. **复制**：GoReleaser 的 `before.hooks` 先清空并重建 `release/`，再用 `cp` 把 `<WAKE_OUTPUT>/<os>-<arch>/` 下的安装包复制为 `release/<APP>-<RawVersion>-<os>-<arch>.<ext>`；Wake 的 `<WAKE_OUTPUT>` 保持原样。
3. **校验**：`checksum.extra_files` 只选中 `release/` 里的文件，生成 `dist/SHA256SUMS`。GoReleaser 2.20.2 在 `before.hooks` 后仍要求 `dist/` 为空，所以产物不写入 `dist/`；`--clean` 只清空 `dist/`，必须在构建之后跑。
4. 每个系统把自己的 `release/` 产物与 `dist/SHA256SUMS` 上传为 CI artifact。
