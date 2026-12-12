#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""
ensure_python_env.py  [OpenClaw Internal Tool Script]

Prepare a validated Python virtual environment under ~/.python_env/<version>
(or isolated under ~/.python_env/<version>/<env_name>) using a preinstalled `uv`.

Security guarantees:
- Fail-closed when `uv` is missing (never downloads or pipes remote installer scripts).
- Strictly validates `python_version`, optional `--env-name`, and package specifiers.
- Enforces path containment inside ~/.python_env/ and refuses symlinks.
- Refuses destructive removal of incomplete directories unless `--recreate` is explicitly passed.

Usage:
    python3 ensure_python_env.py <python_version> [--env-name NAME] [--recreate] [--packages SPEC ...]
    uv run ensure_python_env.py 3.11 --env-name my-skill --packages requests==2.32.3

Machine-readable stdout lines:
    PYTHON_ENV_ACTIVATE:/path/to/activate
    PYTHON_ENV_DIR:/path/to/env
    PYTHON_ENV_VERSION:3.11
"""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

PYTHON_VERSION_PATTERN = re.compile(r"^3\.[0-9]{1,2}(?:\.[0-9]{1,2})?$")
ENV_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
PACKAGE_SPEC_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}"
    r"(?:\[[A-Za-z0-9,._-]+\])?"
    r"(?:(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+_!-]+"
    r"(?:,(?:==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+_!-]+)*)?$"
)
UV_INSTALL_DOCS = "https://docs.astral.sh/uv/getting-started/installation/"


def log_info(msg: str) -> None:
    print(f"[skill-python-env] {msg}")


def log_ok(msg: str) -> None:
    print(f"[skill-python-env] ✓ {msg}")


def log_warn(msg: str) -> None:
    print(f"[skill-python-env] ⚠ {msg}", file=sys.stderr)


def log_error(msg: str) -> None:
    print(f"[skill-python-env] ✗ {msg}", file=sys.stderr)


def is_windows() -> bool:
    return platform.system() == "Windows"


def get_activate_path(env_dir: Path) -> Path:
    if is_windows():
        return env_dir / "Scripts" / "activate"
    return env_dir / "bin" / "activate"


def validate_python_version(version: str) -> str:
    """Allow only plain Python 3.x / 3.x.y version strings."""
    cleaned = (version or "").strip()
    if not PYTHON_VERSION_PATTERN.fullmatch(cleaned):
        raise ValueError(
            f"无效的 Python 版本号 '{version}'。仅允许纯版本号如 3.11、3.12 或 3.11.9。"
        )
    return cleaned


def validate_env_name(env_name: str | None) -> str | None:
    """Validate optional per-skill environment isolation name."""
    if env_name is None:
        return None
    cleaned = env_name.strip()
    if not cleaned:
        raise ValueError("--env-name 不能为空。")
    if ".." in cleaned or not ENV_NAME_PATTERN.fullmatch(cleaned):
        raise ValueError(
            f"无效的环境名称 '{env_name}'。仅允许字母、数字、点、下划线和连字符，且不能包含 '..'。"
        )
    return cleaned


def validate_packages(packages: list[str]) -> list[str]:
    """Allow only standard PyPI package specifiers (no flags, URLs, VCS, or paths)."""
    validated: list[str] = []
    for raw in packages:
        spec = (raw or "").strip()
        if not spec:
            continue
        if (
            spec.startswith("-")
            or "://" in spec
            or "@" in spec
            or "/" in spec
            or "\\" in spec
            or ".." in spec
            or not PACKAGE_SPEC_PATTERN.fullmatch(spec)
        ):
            raise ValueError(
                f"拒绝不安全的依赖包参数 '{raw}'。仅允许标准 PyPI 包名及版本约束（例如 requests==2.32.3），"
                "禁止命令行选项、URL、VCS 或本地路径。"
            )
        validated.append(spec)
    return validated


def resolve_env_dir(
    python_version: str,
    env_name: str | None = None,
    env_base: Path | None = None,
) -> Path:
    """Resolve and strictly contain the target environment directory inside ~/.python_env/."""
    valid_version = validate_python_version(python_version)
    valid_name = validate_env_name(env_name)

    base = env_base if env_base is not None else (Path.home() / ".python_env")
    # Check is_symlink() unconditionally so dangling symlinks are also rejected.
    if base.is_symlink():
        raise ValueError(f"拒绝使用符号链接作为环境根目录：{base}")
    base_resolved = base.resolve()

    version_dir = base_resolved / valid_version
    if version_dir.is_symlink():
        raise ValueError(f"拒绝操作符号链接目录：{version_dir}")

    target = version_dir / valid_name if valid_name else version_dir
    if target.is_symlink():
        raise ValueError(f"拒绝操作符号链接目录：{target}")

    resolved_target = target.resolve()
    if not resolved_target.is_relative_to(base_resolved) or resolved_target == base_resolved:
        raise ValueError(f"解析后的环境目录超出允许范围：{resolved_target}")
    return resolved_target


def find_uv() -> str | None:
    """Locate a preinstalled `uv` binary without downloading remote installers."""
    found = shutil.which("uv")
    if found:
        return found
    candidates: list[Path] = [
        Path.home() / ".local" / "bin" / "uv",
        Path.home() / ".cargo" / "bin" / "uv",
    ]
    if is_windows():
        up = os.environ.get("USERPROFILE", "")
        la = os.environ.get("LOCALAPPDATA", "")
        if up:
            candidates.append(Path(up) / ".local" / "bin" / "uv.exe")
        if la:
            candidates.append(Path(la) / "uv" / "uv.exe")
    for candidate in candidates:
        if not candidate.is_symlink() and candidate.is_file():
            extra = str(candidate.parent)
            os.environ["PATH"] = extra + os.pathsep + os.environ.get("PATH", "")
            return str(candidate)
    return None


def require_uv() -> str:
    """Verify `uv` is preinstalled; fail closed with manual install instructions if absent."""
    uv_path = find_uv()
    if not uv_path:
        log_error("未检测到预装的 uv。出于安全原因，本脚本不会自动下载并执行远端安装脚本。")
        log_error("请通过受信任的包管理器或官方说明手动安装 uv 后重试：")
        log_error(f"  官方文档：{UV_INSTALL_DOCS}")
        log_error("  macOS/Linux: brew install uv  或  pipx install uv")
        log_error("  Windows:     winget install --id=astral-sh.uv -e")
        sys.exit(1)

    result = subprocess.run(
        [uv_path, "--version"],
        capture_output=True,
        text=True,
        check=False,
        shell=False,
    )
    if result.returncode != 0:
        log_error("无法执行 uv --version，请检查 uv 安装是否完整。")
        sys.exit(1)
    version = (result.stdout or "").strip().splitlines()[0] if result.stdout else "unknown"
    log_ok(f"uv 已就绪：{version}")
    return uv_path


def ensure_env(
    uv_path: str,
    env_dir: Path,
    python_version: str,
    *,
    env_base: Path,
    recreate: bool = False,
) -> None:
    """Create or verify the virtual environment with containment and recreate safeguards."""
    if env_base.is_symlink():
        raise ValueError(f"拒绝使用符号链接作为环境根目录：{env_base}")
    if env_dir.parent.is_symlink():
        raise ValueError(f"拒绝操作符号链接目录：{env_dir.parent}")
    if env_dir.is_symlink():
        raise ValueError(f"拒绝操作符号链接目录：{env_dir}")

    base_resolved = env_base.resolve()
    resolved_target = env_dir.resolve()
    if not resolved_target.is_relative_to(base_resolved) or resolved_target == base_resolved:
        raise ValueError(f"拒绝在允许范围之外操作目录：{resolved_target}")

    activate = get_activate_path(env_dir)
    if env_dir.exists() and activate.exists() and not recreate:
        log_ok(f"Python {python_version} 环境已存在：{env_dir}")
        return

    if env_dir.exists():
        if not recreate:
            log_error(
                f"目录 {env_dir} 已存在但缺少激活脚本（环境可能不完整）。"
                "默认拒绝自动删除已有目录；请核实目录内容后显式传入 --recreate 重建。"
            )
            sys.exit(1)
        log_warn(f"已指定 --recreate，正在清理并重建受控环境目录：{env_dir}")
        shutil.rmtree(resolved_target)

    log_info(f"创建 Python {python_version} 虚拟环境：{env_dir}")
    env_dir.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        [uv_path, "venv", str(resolved_target), "--python", python_version],
        check=False,
        shell=False,
    )
    if result.returncode != 0:
        log_error(f"虚拟环境创建失败（Python {python_version}）")
        sys.exit(1)
    log_ok("虚拟环境创建成功")


def install_packages(uv_path: str, env_dir: Path, packages: list[str]) -> None:
    """Install validated PyPI packages into the target virtual environment."""
    validated = validate_packages(packages)
    if not validated:
        return
    log_info(f"安装已校验依赖包：{' '.join(validated)}")
    result = subprocess.run(
        [uv_path, "pip", "install", "--python", str(env_dir.resolve()), "--", *validated],
        check=False,
        shell=False,
    )
    if result.returncode != 0:
        log_error(f"依赖包安装失败：{' '.join(validated)}")
        sys.exit(1)
    log_ok("依赖包安装成功")


def print_result(env_dir: Path, python_version: str) -> None:
    activate = get_activate_path(env_dir)
    print()
    print("[skill-python-env] ── 环境就绪 ──────────────────────────────")
    print(f"[skill-python-env] Python 版本：{python_version}")
    print(f"[skill-python-env] 环境路径：{env_dir}")
    if is_windows():
        ps1 = env_dir / "Scripts" / "Activate.ps1"
        print(f'[skill-python-env] 激活（bash）：source "{activate}"')
        print(f'[skill-python-env] 激活（PS）  ：& "{ps1}"')
    else:
        print(f'[skill-python-env] 激活命令：source "{activate}"')
    print("[skill-python-env] ─────────────────────────────────────────")
    print(f"PYTHON_ENV_ACTIVATE:{activate}")
    print(f"PYTHON_ENV_DIR:{env_dir}")
    print(f"PYTHON_ENV_VERSION:{python_version}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "[OpenClaw 内部工具] 使用预装 uv 在 ~/.python_env/ 下创建受控 Python 虚拟环境"
        )
    )
    parser.add_argument(
        "python_version",
        help="纯 Python 3 版本号，如 3.11、3.12、3.11.9",
    )
    parser.add_argument(
        "--env-name",
        default=None,
        help="可选的按 skill 隔离环境名（保存于 ~/.python_env/<version>/<env-name>）",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="显式允许清理并重建 ~/.python_env/ 下已存在或不完整的目标环境目录",
    )
    parser.add_argument(
        "--packages",
        nargs="*",
        default=[],
        help="需要安装的标准 PyPI 包名及版本约束（推荐精确版本如 requests==2.32.3）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        python_version = validate_python_version(args.python_version)
        validated_packages = validate_packages(args.packages or [])
        env_base = Path.home() / ".python_env"
        env_dir = resolve_env_dir(python_version, env_name=args.env_name, env_base=env_base)
    except ValueError as exc:
        log_error(str(exc))
        return 1

    log_info(f"检查 Python {python_version} 虚拟环境：{env_dir}")
    uv_path = require_uv()
    try:
        ensure_env(uv_path, env_dir, python_version, env_base=env_base, recreate=args.recreate)
        install_packages(uv_path, env_dir, validated_packages)
    except ValueError as exc:
        log_error(str(exc))
        return 1

    print_result(env_dir, python_version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
