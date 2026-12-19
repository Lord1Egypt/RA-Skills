# Makefile 模板

复制下面整段，保存为项目根目录的 `Makefile`。recipe 行是 Tab 缩进，整段复制会原样保留。

```make
# Wails3（Wake）+ GoReleaser 打包 Makefile。
#
# 适配方式：
#   1. 把 <APP> 替换成项目主程序名。
#   2. 版本变量块原样保留：变量名、sed 规则、语义都不得改动。
#   3. 项目根目录必须有 wails.yaml：project 块配置 version_file / version_symbol / commit_symbol，且包含全部发布目标的 profile；
#      Makefile 的 WAKE_VERSION_FILE / WAKE_VERSION_SYMBOL 需与 version_file / version_symbol 保持一致。
#   4. references/goreleaser.yaml 落地为 .goreleaser.yaml；单目标时 references/goreleaser-single.yaml 落地为 .goreleaser-single.yaml。
#   5. scripts/package-{linux,darwin,windows}.go 放到项目 scripts/ 或 scripts/goreleaser/ 下（两种情况 before.hooks 都能找到）。
#   6. 需安装 wails3-wake-cli（见 wails3-wake-cli skill）：wake-build 用它按 wails.yaml 的
#      version_file / version_symbol 写版本到 Go 变量、把 WAILS3_LDFLAGS 写进 build.ldflags；本模板不再依赖同步脚本。

APP_NAME ?= <APP>

# Wake 开关：变量存在即启用，值为 0 或空字符串不会关闭。
WAKE_ENV ?= WAILS_EXP_USE_WAKE=1

# wails.yaml 里包含全部发布目标的 profile（向导生成的 setup 可直接用）。
WAKE_PROFILE ?= setup

# Wake 工作区根目录。
WAKE_BUILD_DIR ?= .wails/build

# 与 wails.yaml 的 build.output 保持一致；GoReleaser 从这个目录取安装包。
WAKE_OUTPUT ?= bin

# 与 wails.yaml 的 project.version_file / project.version_symbol 保持一致。
WAKE_VERSION_FILE ?= internal/buildinfo/version.go
WAKE_VERSION_SYMBOL ?= Version

# ===== 版本变量块（原样复制，不要改）=====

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

# ===== 扩展点：注入参数 =====
# WAILS3_LDFLAGS        写入 wails.yaml 的 build.ldflags，整串就是一个 -ldflags 参数，多个 -X
#                       用空格分隔，值里不要带空格；留空则不改。例：-X main.version=$(GORELEASER_RAW_VERSION) -X main.channel=stable
# GORELEASER_EXTRA_ENV   以 KEY='value' 形式注入额外环境变量，同时作用于 goreleaser 与其 before hook。
# GORELEASER_EXTRA_ARGS  追加到 goreleaser 命令的 CLI 参数，如 --parallelism 4、额外 --skip。
WAILS3_LDFLAGS ?=
GORELEASER_EXTRA_ENV ?=
GORELEASER_EXTRA_ARGS ?=

# ===== 打包目标 =====

.PHONY: wake-build goreleaser-release goreleaser-snapshot goreleaser-single-release goreleaser-single-snapshot

# 1) 把 RawVersion 写进 version_file 的 version_symbol Go 变量（Wake 构建时读取它作为应用版本）；
# 2) WAILS3_LDFLAGS 非空时写 build.ldflags；3) Wake 编译并把安装包发布到 $(WAKE_OUTPUT)
# （聚合 profile 在 <os>-<arch>/ 下，单目标 profile 平铺）。
wake-build:
	wails3-wake-cli govar set '$(WAKE_VERSION_FILE)' '$(WAKE_VERSION_SYMBOL)=$(GORELEASER_RAW_VERSION)'
	@if [ -n '$(WAILS3_LDFLAGS)' ]; then \
		wails3-wake-cli set build.ldflags="['$(WAILS3_LDFLAGS)']" --check; \
	else \
		printf '%s\n' '没有 WAILS3_LDFLAGS，跳过 build.ldflags'; \
	fi
	$(WAKE_ENV) wails3 build '$(WAKE_PROFILE)'

# 快照构建（无需 tag）
goreleaser-snapshot: wake-build
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) goreleaser release --snapshot --clean --skip=validate $(GORELEASER_EXTRA_ARGS)

# 发布构建（CI 需传 GORELEASER_CURRENT_TAG 或 VERSION）
goreleaser-release: wake-build
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) goreleaser release --clean --skip=validate $(GORELEASER_EXTRA_ARGS)

# 单目标快照构建（配 WAKE_PROFILE=<os>-<arch> 与 .goreleaser-single.yaml）
goreleaser-single-snapshot: wake-build
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) goreleaser release --snapshot --clean --skip=validate --config .goreleaser-single.yaml $(GORELEASER_EXTRA_ARGS)

# 单目标发布构建（CI 需传 WAKE_PROFILE 与 GORELEASER_CURRENT_TAG 或 VERSION）
goreleaser-single-release: wake-build
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) goreleaser release --clean --skip=validate --config .goreleaser-single.yaml $(GORELEASER_EXTRA_ARGS)
```
