# Makefile 模板（CLI：通用 6 组合，只出归档）

复制下面整段，保存为项目根目录的 `Makefile`。recipe 行是 Tab 缩进，整段复制会原样保留。

```make
# GoReleaser 打包 Makefile 示例（CLI：linux / darwin / windows 各 amd64 + arm64，只出归档）。
#
# 适配方式：
#   1. 把 <APP> 替换成项目主程序名。
#   2. 版本变量块（§3.4）原样保留：变量名、sed 规则、语义都不得改动。
#   3. 架构清单写在 .goreleaser.yaml 的各 builds 条目；这里只传版本变量。

APP_NAME ?= <APP>

# ===== §3.4 版本变量块（原样复制，不要改）=====

# 版本信息（支持外部传入）：VERSION=v1.2.3 make goreleaser-release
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

# ===== UPX 压缩（默认开启）=====
# GORELEASER_UPX_LINUX_ENABLED / GORELEASER_UPX_WINDOWS_ENABLED / GORELEASER_UPX_DARWIN_ENABLED 分别控制平台：
# linux / windows 默认开启，darwin 出于稳定与安全考虑默认关闭。
# GORELEASER_UPX_COMPRESS=auto|default|1|9|best（默认 auto）：auto 下 snapshot 目标与
# tag 含 -nightly. 的版本用 1（快），其余用 default（UPX 官方默认，省略 compress）；
# 显式赋值优先，snapshot 目标也不覆盖显式值。
GORELEASER_UPX_LINUX_ENABLED ?= true
GORELEASER_UPX_WINDOWS_ENABLED ?= true
GORELEASER_UPX_DARWIN_ENABLED ?= false
GORELEASER_UPX_COMPRESS ?= auto
GORELEASER_UPX_AUTO_LEVEL = $(if $(findstring -nightly.,$(GORELEASER_RAW_VERSION)),1,default)
GORELEASER_UPX_LEVEL = $(if $(filter auto,$(GORELEASER_UPX_COMPRESS)),$(GORELEASER_UPX_AUTO_LEVEL),$(GORELEASER_UPX_COMPRESS))
GORELEASER_UPX_WINDOWS_LEVEL = $(GORELEASER_UPX_LEVEL)
GORELEASER_UPX_DARWIN_LEVEL = $(GORELEASER_UPX_LEVEL)

# 传给 goreleaser 及其 before hook 的版本变量。
GORELEASER_ENV = GORELEASER_CURRENT_TAG='$(GORELEASER_CURRENT_TAG)' RAW_VERSION='$(GORELEASER_RAW_VERSION)' UPX_LINUX_ENABLED='$(GORELEASER_UPX_LINUX_ENABLED)' UPX_LEVEL='$(GORELEASER_UPX_LEVEL)' UPX_WINDOWS_ENABLED='$(GORELEASER_UPX_WINDOWS_ENABLED)' UPX_WINDOWS_LEVEL='$(GORELEASER_UPX_WINDOWS_LEVEL)' UPX_DARWIN_ENABLED='$(GORELEASER_UPX_DARWIN_ENABLED)' UPX_DARWIN_LEVEL='$(GORELEASER_UPX_DARWIN_LEVEL)'

# ===== 扩展点：注入参数 =====
# GORELEASER_EXTRA_ENV   以 KEY='value' 形式注入额外环境变量，同时作用于 goreleaser 与其 before hook。
# GORELEASER_EXTRA_ARGS  追加到 goreleaser 命令的 CLI 参数，如 --parallelism 4、额外 --skip。
GORELEASER_EXTRA_ENV ?=
GORELEASER_EXTRA_ARGS ?=

# ===== 打包目标 =====
# --skip=validate：tag 创建前构建需跳过 validate。归档就是产物，不能跳过 archive。

.PHONY: goreleaser-snapshot goreleaser-release

# 快照构建（无需 tag）
goreleaser-snapshot: GORELEASER_UPX_AUTO_LEVEL = 1
goreleaser-snapshot:
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) APP_NAME='$(APP_NAME)' goreleaser release --snapshot --clean --skip=validate $(GORELEASER_EXTRA_ARGS)

# 发布构建（CI 需传 GORELEASER_CURRENT_TAG 或 VERSION）
goreleaser-release:
	$(GORELEASER_ENV) $(GORELEASER_EXTRA_ENV) APP_NAME='$(APP_NAME)' goreleaser release --clean --skip=validate $(GORELEASER_EXTRA_ARGS)
```
