from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ensure_python_env as mod  # noqa: E402


class TestEnsurePythonEnv(unittest.TestCase):
    def test_validate_python_version_strict(self) -> None:
        self.assertEqual(mod.validate_python_version("3.11"), "3.11")
        self.assertEqual(mod.validate_python_version("3.12.4"), "3.12.4")

        for bad in ("../3.11", "3.11/../../etc", "3.11;id", "python3.11", "2.7", "", "3.11 "):
            if bad == "3.11 ":
                # Trailing space is stripped cleanly
                self.assertEqual(mod.validate_python_version(bad), "3.11")
                continue
            with self.assertRaises(ValueError):
                mod.validate_python_version(bad)

    def test_validate_env_name_and_containment(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / ".python_env"
            base.mkdir()

            shared = mod.resolve_env_dir("3.11", env_base=base)
            self.assertEqual(shared, (base / "3.11").resolve())

            isolated = mod.resolve_env_dir("3.11", env_name="my-skill_1", env_base=base)
            self.assertEqual(isolated, (base / "3.11" / "my-skill_1").resolve())

            for bad_name in ("../escape", "a/b", r"a\b", ".hidden", ""):
                with self.assertRaises(ValueError):
                    mod.resolve_env_dir("3.11", env_name=bad_name, env_base=base)

    def test_validate_packages_blocks_flags_urls_and_paths(self) -> None:
        valid = mod.validate_packages(
            ["requests==2.32.3", "httpx>=0.27,<1", "uvicorn[standard]~=0.30.0", "pillow"]
        )
        self.assertEqual(
            valid,
            ["requests==2.32.3", "httpx>=0.27,<1", "uvicorn[standard]~=0.30.0", "pillow"],
        )

        for bad_pkg in (
            "--index-url=https://evil.example/simple",
            "-e",
            "https://evil.example/pkg.whl",
            "git+https://evil.example/repo.git",
            "pkg @ https://evil.example/pkg.whl",
            "../local_pkg",
            "requests;whoami",
        ):
            with self.assertRaises(ValueError):
                mod.validate_packages([bad_pkg])

    def test_require_uv_fails_closed_without_remote_install(self) -> None:
        with patch.object(mod, "find_uv", return_value=None):
            with self.assertRaises(SystemExit) as ctx:
                mod.require_uv()
            self.assertEqual(ctx.exception.code, 1)

    def test_ensure_env_refuses_silent_delete_unless_recreate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / ".python_env"
            env_dir = base / "3.11" / "demo"
            env_dir.mkdir(parents=True)
            marker = env_dir / "partial.txt"
            marker.write_text("keep", encoding="utf-8")

            # Without --recreate, incomplete directory must NOT be deleted
            with self.assertRaises(SystemExit) as ctx:
                mod.ensure_env("uv", env_dir, "3.11", env_base=base, recreate=False)
            self.assertEqual(ctx.exception.code, 1)
            self.assertTrue(marker.exists())

            # With --recreate, cleans and invokes uv venv
            ok_proc = MagicMock(returncode=0)
            with patch("subprocess.run", return_value=ok_proc) as mock_run:
                mod.ensure_env("uv", env_dir, "3.11", env_base=base, recreate=True)
                self.assertFalse(marker.exists())
                args, kwargs = mock_run.call_args
                self.assertEqual(args[0][:3], ["uv", "venv", str(env_dir.resolve())])
                self.assertIs(kwargs["shell"], False)

    def test_install_packages_uses_double_dash_and_shell_false(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            env_dir = Path(td) / "3.11"
            env_dir.mkdir()
            ok_proc = MagicMock(returncode=0)
            with patch("subprocess.run", return_value=ok_proc) as mock_run:
                mod.install_packages("uv", env_dir, ["requests==2.32.3"])
                args, kwargs = mock_run.call_args
                self.assertEqual(
                    args[0],
                    ["uv", "pip", "install", "--python", str(env_dir.resolve()), "--", "requests==2.32.3"],
                )
                self.assertIs(kwargs["shell"], False)

    def test_bundle_has_no_remote_bootstrap_or_unsafe_reset_patterns(self) -> None:
        py_src = (SCRIPTS_DIR / "ensure_python_env.py").read_text(encoding="utf-8")
        sh_src = (SCRIPTS_DIR / "ensure_python_env.sh").read_text(encoding="utf-8")
        md_src = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")

        for text in (py_src, sh_src, md_src):
            self.assertNotIn("astral.sh/uv/install", text)
            self.assertNotIn("| " + "sh", text)
            self.assertNotIn("| " + "iex", text)
            self.assertNotIn("rm -rf " + "~", text)
        self.assertNotIn("python -m my_skill", md_src)

    def test_dangling_symlinks_are_rejected_unconditionally(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / ".python_env"
            # Simulate dangling root symlink (exists() is False, is_symlink() is True)
            with patch.object(Path, "exists", return_value=False), patch.object(
                Path, "is_symlink", autospec=True, side_effect=lambda p: p == base
            ):
                with self.assertRaises(ValueError):
                    mod.resolve_env_dir("3.11", env_base=base)

            # Simulate dangling version-directory symlink
            base.mkdir()
            version_dir = base.resolve() / "3.11"
            with patch.object(
                Path, "is_symlink", autospec=True, side_effect=lambda p: p == version_dir
            ):
                with self.assertRaises(ValueError):
                    mod.resolve_env_dir("3.11", env_name="app", env_base=base)

            # Simulate dangling target-directory symlink
            target_dir = version_dir / "app"
            with patch.object(
                Path, "is_symlink", autospec=True, side_effect=lambda p: p == target_dir
            ):
                with self.assertRaises(ValueError):
                    mod.resolve_env_dir("3.11", env_name="app", env_base=base)


if __name__ == "__main__":
    unittest.main()
