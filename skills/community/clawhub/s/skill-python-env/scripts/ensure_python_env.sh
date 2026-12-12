#!/usr/bin/env bash
# ensure_python_env.sh
#
# [OpenClaw Internal Tool Script]
# Prepare a validated Python virtual environment under ~/.python_env/<version>
# (or isolated under ~/.python_env/<version>/<env_name>) using a preinstalled `uv`.
#
# Security guarantees:
# - Fail-closed when `uv` is missing (never downloads or pipes remote installers).
# - Strictly validates python_version, optional --env-name, and PyPI package specifiers.
# - Refuses symlinks and destructive deletion unless --recreate is explicitly provided.
#
# Usage:
#   ensure_python_env.sh <python_version> [--env-name NAME] [--recreate] [packages...]
#
# Machine-readable stdout lines:
#   PYTHON_ENV_ACTIVATE:/path/to/activate
#   PYTHON_ENV_DIR:/path/to/env
#   PYTHON_ENV_VERSION:3.11

set -euo pipefail

log_info()  { echo "[skill-python-env] $*"; }
log_ok()    { echo "[skill-python-env] ✓ $*"; }
log_warn()  { echo "[skill-python-env] ⚠ $*" >&2; }
log_error() { echo "[skill-python-env] ✗ $*" >&2; }

PYTHON_VERSION=""
ENV_NAME=""
RECREATE=false
PACKAGES=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --env-name)
            if [[ $# -lt 2 || -z "${2:-}" ]]; then
                log_error "--env-name 需要提供非空环境名称"
                exit 1
            fi
            ENV_NAME="$2"
            shift 2
            ;;
        --recreate)
            RECREATE=true
            shift
            ;;
        -h|--help)
            echo "用法: ensure_python_env.sh <python_version> [--env-name NAME] [--recreate] [packages...]"
            exit 0
            ;;
        -*)
            log_error "未知或不安全的选项：$1"
            exit 1
            ;;
        *)
            if [[ -z "$PYTHON_VERSION" ]]; then
                PYTHON_VERSION="$1"
            else
                PACKAGES+=("$1")
            fi
            shift
            ;;
    esac
done

# ── 1. 严格校验输入参数 ──────────────────────────────────
if [[ ! "$PYTHON_VERSION" =~ ^3\.[0-9]{1,2}(\.[0-9]{1,2})?$ ]]; then
    log_error "无效的 Python 版本号 '${PYTHON_VERSION}'。仅允许纯版本号如 3.11、3.12 或 3.11.9。"
    exit 1
fi

if [[ -n "$ENV_NAME" ]]; then
    if [[ "$ENV_NAME" == *".."* || ! "$ENV_NAME" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]]; then
        log_error "无效的环境名称 '${ENV_NAME}'。仅允许字母、数字、点、下划线和连字符，且不能包含 '..'。"
        exit 1
    fi
fi

PKG_REGEX='^[A-Za-z0-9][A-Za-z0-9._-]{0,127}(\[[A-Za-z0-9,._-]+\])?((==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+_!-]+(,(==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+_!-]+)*)?$'
for pkg in "${PACKAGES[@]}"; do
    if [[ "$pkg" == -* || "$pkg" == *"://"* || "$pkg" == *"@"* || "$pkg" == *"/"* || "$pkg" == *"\\"* || "$pkg" == *".."* || ! "$pkg" =~ $PKG_REGEX ]]; then
        log_error "拒绝不安全的依赖包参数 '${pkg}'。仅允许标准 PyPI 包名及版本约束（例如 requests==2.32.3）。"
        exit 1
    fi
done

ENV_BASE="$HOME/.python_env"
if [[ -L "$ENV_BASE" ]]; then
    log_error "拒绝使用符号链接作为环境根目录：$ENV_BASE"
    exit 1
fi

VERSION_DIR="$ENV_BASE/$PYTHON_VERSION"
if [[ -L "$VERSION_DIR" ]]; then
    log_error "拒绝操作符号链接目录：$VERSION_DIR"
    exit 1
fi

if [[ -n "$ENV_NAME" ]]; then
    ENV_DIR="$VERSION_DIR/$ENV_NAME"
else
    ENV_DIR="$VERSION_DIR"
fi

if [[ -L "$ENV_DIR" ]]; then
    log_error "拒绝操作符号链接目录：$ENV_DIR"
    exit 1
fi

if [[ "${OSTYPE:-}" == msys* || "${OSTYPE:-}" == cygwin* || "${OSTYPE:-}" == win32* ]]; then
    IS_WINDOWS=true
    ACTIVATE_PATH="$ENV_DIR/Scripts/activate"
else
    IS_WINDOWS=false
    ACTIVATE_PATH="$ENV_DIR/bin/activate"
fi

# ── 2. 检查预装 uv（Fail Closed，绝不自动下载执行远端脚本） ──
require_uv() {
    if command -v uv >/dev/null 2>&1; then
        UV_VERSION=$(uv --version 2>&1 | head -n 1)
        log_ok "uv 已就绪：$UV_VERSION"
        return 0
    fi

    for candidate in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
        if [[ -x "$candidate" && ! -L "$candidate" ]]; then
            export PATH="$(dirname "$candidate"):$PATH"
            UV_VERSION=$("$candidate" --version 2>&1 | head -n 1)
            log_ok "uv 已找到：$UV_VERSION"
            return 0
        fi
    done

    log_error "未检测到预装的 uv。出于安全原因，本脚本不会自动下载并执行远端安装脚本。"
    log_error "请通过受信任的包管理器或官方说明手动安装 uv 后重试："
    log_error "  官方文档：https://docs.astral.sh/uv/getting-started/installation/"
    log_error "  macOS/Linux: brew install uv  或  pipx install uv"
    log_error "  Windows:     winget install --id=astral-sh.uv -e"
    exit 1
}

# ── 3. 检查/创建虚拟环境 ──────────────────────────────────
ensure_env() {
    mkdir -p "$ENV_BASE"

    if [[ -d "$ENV_DIR" && -f "$ACTIVATE_PATH" && "$RECREATE" == false ]]; then
        log_ok "Python $PYTHON_VERSION 环境已存在：$ENV_DIR"
        return 0
    fi

    if [[ -e "$ENV_DIR" ]]; then
        if [[ "$RECREATE" != true ]]; then
            log_error "目录 $ENV_DIR 已存在但缺少激活脚本（环境可能不完整）。默认拒绝自动删除；请核实后显式传入 --recreate 重建。"
            exit 1
        fi
        log_warn "已指定 --recreate，正在清理并重建受控环境目录：$ENV_DIR"
        # Double-check prefix containment before cleanup
        case "$ENV_DIR" in
            "$ENV_BASE"/*)
                rm -r -- "$ENV_DIR"
                ;;
            *)
                log_error "安全校验失败：目标路径不在 $ENV_BASE 之下"
                exit 1
                ;;
        esac
    fi

    log_info "创建 Python $PYTHON_VERSION 虚拟环境：$ENV_DIR"
    mkdir -p "$(dirname "$ENV_DIR")"

    if uv venv "$ENV_DIR" --python "$PYTHON_VERSION"; then
        log_ok "虚拟环境创建成功"
    else
        log_error "虚拟环境创建失败（Python $PYTHON_VERSION）"
        exit 1
    fi
}

# ── 4. 安装已校验依赖包 ───────────────────────────────────
install_packages() {
    if [[ ${#PACKAGES[@]} -eq 0 ]]; then
        return 0
    fi

    log_info "安装已校验依赖包：${PACKAGES[*]}"
    if uv pip install --python "$ENV_DIR" -- "${PACKAGES[@]}"; then
        log_ok "依赖包安装成功"
    else
        log_error "依赖包安装失败：${PACKAGES[*]}"
        exit 1
    fi
}

# ── 5. 输出机器可读结果 ───────────────────────────────────
print_result() {
    echo ""
    echo "[skill-python-env] ── 环境就绪 ──────────────────────────────"
    echo "[skill-python-env] Python 版本：$PYTHON_VERSION"
    echo "[skill-python-env] 环境路径：$ENV_DIR"
    if [[ "$IS_WINDOWS" == true ]]; then
        echo "[skill-python-env] 激活（bash）：source \"$ACTIVATE_PATH\""
        echo "[skill-python-env] 激活（PS）  ：& \"$ENV_DIR\\Scripts\\Activate.ps1\""
    else
        echo "[skill-python-env] 激活命令：source \"$ACTIVATE_PATH\""
    fi
    echo "[skill-python-env] ─────────────────────────────────────────"
    echo "PYTHON_ENV_ACTIVATE:$ACTIVATE_PATH"
    echo "PYTHON_ENV_DIR:$ENV_DIR"
    echo "PYTHON_ENV_VERSION:$PYTHON_VERSION"
}

main() {
    log_info "检查 Python $PYTHON_VERSION 虚拟环境：$ENV_DIR"
    require_uv
    ensure_env
    install_packages
    print_result
}

main
