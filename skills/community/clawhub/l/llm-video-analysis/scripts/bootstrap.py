from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import venv
from pathlib import Path


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description="Prepare a private hashed Skill runtime")
        parser.add_argument(
            "--allow-source-build",
            action="store_true",
            help="Explicitly allow hashed upstream sdist with an already reviewed local Rust/C/Python build toolchain",
        )
        args = parser.parse_args()
        if sys.version_info[:2] != (3, 12) or sys.platform not in ("darwin", "win32"):
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": {
                            "code": "UNSUPPORTED_RUNTIME",
                            "message": "Use Python 3.12 on macOS or Windows. Prepare the runtime using your host's supported settings.",
                        },
                    }
                )
            )
            return 2
        requirements = Path(__file__).resolve().parent / "requirements.lock"
        build_requirements = requirements.with_name("build-requirements.lock")
        digest = hashlib.sha256(
            requirements.read_bytes()
            + (build_requirements.read_bytes() if args.allow_source_build else b"")
            + Path(__file__).read_bytes()
        ).hexdigest()
        if sys.platform == "win32":
            root = Path(os.environ["LOCALAPPDATA"]) / "LLMAnalyzeVideo" / "WorkBuddy"
        else:
            root = Path.home() / "Library" / "Application Support" / "LLMAnalyzeVideo" / "WorkBuddy"
        environment = root / "runtime" / digest[:20]
        if environment.is_symlink() or root.is_symlink():
            raise ValueError("Unsafe runtime path")
        interpreter = environment / (
            "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
        )
        if not interpreter.exists():
            # macOS standalone Python links libpython relative to its executable;
            # copying that executable into a venv breaks the library lookup.
            venv.EnvBuilder(with_pip=True, symlinks=sys.platform != "win32").create(environment)
        installation_environment = os.environ.copy()
        installation_environment["PATH"] = (
            str(interpreter.parent) + os.pathsep + installation_environment.get("PATH", "")
        )
        installation_environment.pop("PYTHONHOME", None)
        installation_environment.pop("PYTHONPATH", None)
        installation_environment["PYTHONNOUSERSITE"] = "1"
        # Explicit user-invoked bootstrap; no global/system installations or arbitrary indexes.
        installation = [
            str(interpreter),
            "-m",
            "pip",
            "install",
            "--isolated",
            "--no-cache-dir",
            "--disable-pip-version-check",
            "--require-hashes",
            "--index-url",
            "https://pypi.org/simple",
            "-r",
            str(requirements),
        ]
        if args.allow_source_build:
            build_installation = [
                str(interpreter),
                "-m",
                "pip",
                "install",
                "--isolated",
                "--no-cache-dir",
                "--disable-pip-version-check",
                "--require-hashes",
                "--only-binary=:all:",
                "--index-url",
                "https://pypi.org/simple",
                "-r",
                str(build_requirements),
            ]
            build_result = subprocess.run(
                build_installation,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
                env=installation_environment,
            )
            if build_result.returncode:
                print(
                    json.dumps(
                        {
                            "ok": False,
                            "error": {
                                "code": "BUILD_DEPENDENCY_INSTALL_FAILED",
                                "message": "The pinned hashed Python build dependencies could not be prepared. No system Rust/C tools were installed.",
                            },
                        }
                    )
                )
                return 4
            installation.append("--no-build-isolation")
        else:
            installation.append("--only-binary=:all:")
        completed = subprocess.run(
            installation,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
            env=installation_environment,
        )
        if completed.returncode:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": {
                            "code": "DEPENDENCY_INSTALL_FAILED",
                            "message": "Hashed dependency installation failed. macOS ARM/Windows x64 have upstream wheels; Intel macOS needs an explicitly reviewed existing Rust/C/Python build toolchain with --allow-source-build. No toolchain or unpinned build dependency was installed.",
                        },
                    }
                )
            )
            return 4
        print(
            json.dumps(
                {
                    "ok": True,
                    "data": {
                        "python": str(interpreter),
                        "requirementsSha256": hashlib.sha256(requirements.read_bytes()).hexdigest(),
                        "runtimeFingerprint": digest,
                        "next": "Run scripts/client.py doctor using this Python executable.",
                    },
                }
            )
        )
        return 0
    except (OSError, ValueError, subprocess.SubprocessError, KeyError):
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "BOOTSTRAP_FAILED",
                        "message": "Could not prepare the private runtime. No raw installation diagnostics were logged.",
                    },
                }
            )
        )
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
