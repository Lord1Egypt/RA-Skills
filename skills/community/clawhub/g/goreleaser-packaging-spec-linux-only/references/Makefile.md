# Makefile 模板（仅 Linux）

复制下面整段，保存为项目根目录的 `Makefile`。recipe 行是 Tab 缩进，整段复制会原样保留。

```make
# GoReleaser 打包 Makefile 示例（仅 Linux：归档 + deb / apk）。
#
# 适配方式：
#   1. 把 <APP> 替换成项目主程序名。
#   2. 版本变量块（§3.4）原样保留：变量名、sed 规则、语义都不得改动。
#   3. 目标架构写在所用配置的 builds.goarch（.goreleaser.yaml 为 amd64 + arm64；
#      .goreleaser-amd64.yaml / .goreleaser-arm64.yaml 为单架构）。按架构拆分 CI 时
#      直接用 goreleaser-snapshot-amd64 / goreleaser-release-amd64（或 -arm64）目标，
#      也可传 GORELEASER_CONFIG=.goreleaser-<arch>.yaml 给默认目标。

APP_NAME ?= <APP>

# ===== §3.4 版本变量块（原样复制，不要改）=====

# 版本信息（支持外部传入）：VERSION=v1.2.3 make goreleaser-release
# 注意：若本地存在形如 refs/tags/vX.Y.Z 的异常标签，git describe 会返回带路径前缀的
# 版本号（如 refs/tags/v0.0.32-...），此处统一剥离该前缀，避免污染包版本号与 sed 替换。
VERSION ?= $(shell v=$$(git describe --tags --always --dirty 2>/dev/null | sed 's|^refs/tags/||'); [ -n "$$v" ] && echo "$$v" || echo "dev")

# 构建时注入的版本名：流水线在 tag 创建前构建，用 GORELEASER_CURRENT_TAG 覆盖当前 tag；
# 本仓库的 tag 可能被 git describe 识别成 refs/tags/...，这里统一剥掉前缀。
GORELEASER_CURRENT_TAG = $(patsubst refs/tags/%,%,$(VERSION))

# RawVersion：去掉 tag 的 v 前缀，连字符原样保留。六种 tag 形态都在这里：
#   1.2.3 / 1.2.3-rc.1 / 1.2.3-beta.1 / 1.2.3-alpha.1 / 1.2.3-nightly.20260101 / 20260101123456
GORELEASER_RAW_VERSION = $(shell printf '%s' '$(GORELEASER_CURRENT_TAG)' | sed -E 's/^[vV]//')

# 各格式的包版本，规则集中写在这里，下游直接用变量：
#   deb / rpm   ：- 换成 .。1.2.3-rc.1 → 1.2.3.rc.1
#   apk         ：预发布后缀必须带数字，_rc1 / _beta1 / _alpha1；nightly 落成 _pre + 日期
#   pkg.tar.zst ：文件名版本不能有 -，也不能带点号后缀，写成粘连形式 1.2.3rc1
# 时间戳版（v20260101123456）没有连字符，不会被上面规则改写，各格式原样透传。
# 归档用 RawVersion，不参与上面的分叉。
GORELEASER_LINUX_DEB_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E 's/-/./g')
GORELEASER_LINUX_RPM_VERSION = $(GORELEASER_LINUX_DEB_VERSION)
GORELEASER_LINUX_APK_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E -e 's/-nightly\.([0-9]+)$$/_pre\1/' -e 's/-(alpha|beta|rc)\.([0-9]+)$$/_\1\2/')
GORELEASER_LINUX_PACMAN_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E -e 's/-([A-Za-z]+)\.([0-9]+)$$/\1\2/' -e 's/-([A-Za-z]+)$$/\1/')

# ===== 扩展点：新增包格式 =====
# 照 deb 的写法补一个 GORELEASER_LINUX_<FORMAT>_VERSION，规则按该格式的文件名要求写
# （§3.2/§3.3），再把它加进下面的 GORELEASER_ENV，并在 .goreleaser.yaml 的 formats 里启用。
# 例：apk 的预发布后缀必须带数字（_rc1），nightly 用 _pre + 日期：
#   GORELEASER_LINUX_APK_VERSION = $(shell printf '%s' '$(GORELEASER_RAW_VERSION)' | sed -E -e 's/-nightly\.([0-9]+)$$/_pre\1/' -e 's/-(alpha|beta|rc)\.([0-9]+)$$/_\1\2/')
#   然后在 GORELEASER_ENV 末尾追加 LINUX_APK_VERSION='$(GORELEASER_LINUX_APK_VERSION)'

# ===== UPX 压缩（默认关闭）=====
# GORELEASER_UPX_LINUX_ENABLED ?= false：默认关闭 Linux UPX；开启用 GORELEASER_UPX_LINUX_ENABLED=true，关闭时产物与未压缩构建一致。
# GORELEASER_UPX_COMPRESS=auto|default|1|9|best（默认 auto）：auto 下 snapshot 目标与
# tag 含 -nightly. 的版本用 1（快），其余用 default（UPX 官方默认，省略 compress）；
# 显式赋值优先，snapshot 目标也不覆盖显式值。
# 等级在 Makefile 里算好后注入 UPX_LINUX_ENABLED / UPX_LEVEL。
GORELEASER_UPX_LINUX_ENABLED ?= false
GORELEASER_UPX_COMPRESS ?= auto
GORELEASER_UPX_AUTO_LEVEL = $(if $(findstring -nightly.,$(GORELEASER_RAW_VERSION)),1,default)
GORELEASER_UPX_LEVEL = $(if $(filter auto,$(GORELEASER_UPX_COMPRESS)),$(GORELEASER_UPX_AUTO_LEVEL),$(GORELEASER_UPX_COMPRESS))

# 传给 goreleaser 及其 before hook 的版本变量。
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' LINUX_DEB_VERSION='$(GORELEASER_LINUX_DEB_VERSION)' LINUX_RPM_VERSION='$(GORELEASER_LINUX_RPM_VERSION)' LINUX_APK_VERSION='$(GORELEASER_LINUX_APK_VERSION)' LINUX_PACMAN_VERSION='$(GORELEASER_LINUX_PACMAN_VERSION)' UPX_LINUX_ENABLED='$(GORELEASER_UPX_LINUX_ENABLED)' UPX_LEVEL='$(GORELEASER_UPX_LEVEL)'

# ===== 扩展点：注入参数 =====
# GORELEASER_EXTRA_ENV   以 KEY='value' 形式注入额外环境变量，同时作用于 goreleaser 与其 before hook。
# GORELEASER_EXTRA_ARGS  追加到 goreleaser 命令的 CLI 参数，如 --parallelism 4、额外 --skip。
GORELEASER_EXTRA_ENV ?=
GORELEASER_EXTRA_ARGS ?=

# ===== 打包目标 =====
# --skip=validate：tag 创建前构建需跳过 validate。归档与 deb / apk 都是产物，不能跳过。
# GORELEASER_CONFIG：默认双架构 .goreleaser.yaml；单架构 CI 可传 .goreleaser-amd64.yaml 或
# .goreleaser-arm64.yaml，或直接用下面的 goreleaser-*-amd64 / goreleaser-*-arm64 目标。
GORELEASER_CONFIG ?= .goreleaser.yaml

.PHONY: goreleaser-snapshot goreleaser-release \
        goreleaser-snapshot-amd64 goreleaser-release-amd64 \
        goreleaser-snapshot-arm64 goreleaser-release-arm64

# 快照构建（无需 tag）
goreleaser-snapshot: GORELEASER_UPX_AUTO_LEVEL = 1
goreleaser-snapshot:
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) APP_NAME='$(APP_NAME)' goreleaser release --snapshot --clean --skip=validate --config $(GORELEASER_CONFIG) $(GORELEASER_EXTRA_ARGS)

# 发布构建（CI 需传 GORELEASER_CURRENT_TAG 或 VERSION）
goreleaser-release:
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) APP_NAME='$(APP_NAME)' goreleaser release --clean --skip=validate --config $(GORELEASER_CONFIG) $(GORELEASER_EXTRA_ARGS)

# 单架构快捷目标：只构建并打包对应架构，SHA256SUMS 只覆盖该架构产物。
goreleaser-snapshot-amd64: GORELEASER_CONFIG = .goreleaser-amd64.yaml
goreleaser-snapshot-amd64: goreleaser-snapshot

goreleaser-release-amd64: GORELEASER_CONFIG = .goreleaser-amd64.yaml
goreleaser-release-amd64: goreleaser-release

goreleaser-snapshot-arm64: GORELEASER_CONFIG = .goreleaser-arm64.yaml
goreleaser-snapshot-arm64: goreleaser-snapshot

goreleaser-release-arm64: GORELEASER_CONFIG = .goreleaser-arm64.yaml
goreleaser-release-arm64: goreleaser-release
```
