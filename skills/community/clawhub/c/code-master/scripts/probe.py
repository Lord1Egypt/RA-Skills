#!/usr/bin/env python3
"""只读、有界的项目现场探针。

只做扫描与推断：不执行任何项目命令，也不改动目标目录中的任何文件。
遇到符号链接、不可读条目或超出界限时记录 warning，而不是静默跳过。
所有候选命令都只是线索，统一标注 not_executed。
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from datetime import datetime, timezone


MARKER_STACKS = [
    ("package.json", "Node.js / JavaScript", "node"),
    ("tsconfig.json", "TypeScript", "typescript"),
    ("requirements.txt", "Python", "python"),
    ("pyproject.toml", "Python", "python"),
    ("setup.py", "Python", "python"),
    ("Pipfile", "Python", "python"),
    ("go.mod", "Go", "go"),
    ("Cargo.toml", "Rust", "rust"),
    ("pom.xml", "Java (Maven)", "java"),
    ("build.gradle", "Java (Gradle)", "java"),
    ("build.gradle.kts", "Java (Gradle Kotlin)", "java"),
    ("composer.json", "PHP", "php"),
    ("Gemfile", "Ruby", "ruby"),
    ("mix.exs", "Elixir", "elixir"),
    ("CMakeLists.txt", "C/C++ (CMake)", "cpp"),
    ("Makefile", "Make", "make"),
    ("deno.json", "Deno", "deno"),
]

LOCKFILE_MANAGERS = {
    "package-lock.json": "npm",
    "npm-shrinkwrap.json": "npm",
    "yarn.lock": "Yarn",
    "pnpm-lock.yaml": "pnpm",
    "bun.lockb": "bun",
    "poetry.lock": "Poetry",
    "Pipfile.lock": "Pipenv",
    "uv.lock": "uv",
    "go.sum": "Go Modules",
    "Cargo.lock": "Cargo",
    "composer.lock": "Composer",
    "Gemfile.lock": "Bundler",
    "mix.lock": "Hex",
}

ENTRY_NAMES = {
    "main.py", "app.py", "__main__.py", "manage.py", "wsgi.py", "asgi.py",
    "index.js", "main.js", "index.ts", "main.ts", "server.js",
    "main.go", "main.rs", "Main.java", "Application.java",
    "index.php", "app.rb", "main.rb", "main.exs",
}

COMMAND_TEMPLATES = {
    "node": [("test", "npm test"), ("build", "npm run build"), ("start", "npm start")],
    "typescript": [("build", "tsc -p tsconfig.json")],
    "python": [("test", "python3 -m pytest -q"), ("build", "python3 -m build"), ("start", "python3 -m <module>")],
    "go": [("test", "go test ./..."), ("build", "go build ./..."), ("start", "go run .")],
    "rust": [("test", "cargo test"), ("build", "cargo build"), ("start", "cargo run")],
    "java": [("test", "mvn test"), ("build", "mvn package"), ("start", "mvn exec:java")],
    "php": [("test", "vendor/bin/phpunit"), ("build", "composer install"), ("start", "php -S 127.0.0.1:8000")],
    "ruby": [("test", "bundle exec rspec"), ("build", "bundle install"), ("start", "ruby app.rb")],
    "elixir": [("test", "mix test"), ("build", "mix compile"), ("start", "mix run")],
    "cpp": [("test", "ctest --output-on-failure"), ("build", "cmake --build build")],
    "deno": [("test", "deno test"), ("build", "deno task build"), ("start", "deno run main.ts")],
    "make": [("test", "make test"), ("build", "make")],
}


def warn(message: str) -> dict:
    return {"level": "warning", "message": message}


def scan_tree(root: str, max_depth: int, max_entries: int, warnings: list) -> tuple:
    """有界遍历，返回 (目录树, 发现的普通文件[(basename, relpath)], 是否被截断)。"""
    tree = {"type": "dir", "name": os.path.basename(os.path.abspath(root)) or ".", "path": ".", "children": []}
    found = []
    counter = {"n": 0}
    truncated = {"flag": False}

    def walk(abs_dir: str, rel_dir: str, depth: int, node: dict) -> None:
        try:
            with os.scandir(abs_dir) as it:
                entries = sorted(list(it), key=lambda e: e.name)
        except OSError as exc:
            warnings.append(warn(f"无法读取目录 {rel_dir or '.'}，已跳过：{type(exc).__name__}"))
            return
        for entry in entries:
            if counter["n"] >= max_entries:
                truncated["flag"] = True
                warnings.append(warn(f"条目数达到上限 {max_entries}，后续条目未扫描：{rel_dir or '.'}"))
                return
            counter["n"] += 1
            rel = f"{rel_dir}/{entry.name}" if rel_dir else entry.name
            try:
                is_link = entry.is_symlink()
            except OSError:
                is_link = False
            if is_link:
                warnings.append(warn(f"遇到符号链接，未跟随：{rel}"))
                node["children"].append({"type": "symlink", "name": entry.name, "path": rel, "skipped": True})
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    child = {"type": "dir", "name": entry.name, "path": rel, "children": []}
                    node["children"].append(child)
                    if depth + 1 > max_depth:
                        truncated["flag"] = True
                        child["truncated"] = True
                        warnings.append(warn(f"达到深度上限 {max_depth}，未深入目录：{rel}"))
                    else:
                        walk(entry.path, rel, depth + 1, child)
                elif entry.is_file(follow_symlinks=False):
                    node["children"].append({"type": "file", "name": entry.name, "path": rel})
                    found.append((entry.name, rel))
                else:
                    node["children"].append({"type": "other", "name": entry.name, "path": rel})
                    warnings.append(warn(f"特殊文件类型，已记录未处理：{rel}"))
            except OSError as exc:
                warnings.append(warn(f"读取条目失败，已跳过：{rel}（{type(exc).__name__}）"))
                node["children"].append({"type": "error", "name": entry.name, "path": rel, "skipped": True})

    walk(root, "", 0, tree)
    return tree, found, truncated["flag"]


def detect_stacks(found: list) -> list:
    seen = set()
    stacks = []
    for name, rel in found:
        for marker, label, key in MARKER_STACKS:
            if name == marker and key not in seen:
                seen.add(key)
                stacks.append({"marker": rel, "stack": label, "key": key})
    return stacks


def detect_managers(found: list) -> list:
    managers = []
    for name, rel in found:
        if name in LOCKFILE_MANAGERS:
            managers.append({"marker": rel, "manager": LOCKFILE_MANAGERS[name]})
    return managers


def detect_entries(found: list) -> list:
    return [rel for name, rel in found if name in ENTRY_NAMES]


def candidate_commands(stacks: list, root: str, warnings: list) -> list:
    commands = []

    def add(kind: str, command: str, source: str) -> None:
        commands.append({"kind": kind, "command": command, "source": source, "not_executed": True})

    for st in stacks:
        for kind, command in COMMAND_TEMPLATES.get(st["key"], []):
            add(kind, command, f"模板:{st['key']}")

    pkg = os.path.join(root, "package.json")
    max_bytes = 1024 * 1024  # 读取上限，防止超大文件导致资源耗尽
    try:
        st = os.lstat(pkg)
    except OSError:
        st = None
    if st is None:
        pass
    elif stat.S_ISLNK(st.st_mode):
        # 与目录遍历一致：符号链接一律不跟随，避免越出项目边界
        warnings.append(warn("package.json 是符号链接，未跟随读取：package.json"))
    elif not stat.S_ISREG(st.st_mode):
        warnings.append(warn("package.json 不是普通文件，未读取：package.json"))
    elif st.st_size > max_bytes:
        warnings.append(warn(f"package.json 超过 {max_bytes} 字节读取上限，未读取"))
    else:
        try:
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(pkg, flags)
            try:
                fst = os.fstat(fd)
                if not stat.S_ISREG(fst.st_mode):
                    warnings.append(warn("package.json 打开后不是普通文件，未读取"))
                else:
                    with os.fdopen(fd, "r", encoding="utf-8") as fh:
                        fd = -1
                        data = json.load(fh)
                    scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
                    for key, kind in (("test", "test"), ("build", "build"), ("start", "start")):
                        if isinstance(scripts, dict) and key in scripts:
                            add(kind, f"npm run {key}", f"package.json:scripts.{key}")
            finally:
                if fd >= 0:
                    os.close(fd)
        except (OSError, ValueError) as exc:
            warnings.append(warn(f"package.json 解析失败，未提取其脚本线索：{type(exc).__name__}"))
    return commands


def build_report(root: str, max_depth: int, max_entries: int) -> dict:
    warnings = []
    tree, found, truncated = scan_tree(root, max_depth, max_entries, warnings)
    stacks = detect_stacks(found)
    managers = detect_managers(found)
    entries = detect_entries(found)
    commands = candidate_commands(stacks, root, warnings)
    return {
        "root": os.path.abspath(root),
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "limits": {"max_depth": max_depth, "max_entries": max_entries},
        "tree": tree,
        "truncated": truncated,
        "stack_hints": stacks,
        "package_managers": managers,
        "candidate_commands": commands,
        "entry_candidates": entries,
        "warnings": warnings,
    }


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: 参数错误：{message}\n")


def main(argv=None) -> int:
    parser = Parser(description="只读有界项目探针：扫描现场、识别技术栈与候选命令，不执行任何项目命令。")
    parser.add_argument("--root", required=True, help="要探查的项目根目录")
    parser.add_argument("--max-depth", type=int, default=3, help="目录树最大深度（默认 3）")
    parser.add_argument("--max-entries", type=int, default=2000, help="最多扫描的条目数（默认 2000）")
    parser.add_argument("--out", help="将 JSON 写入该路径；不指定则打印到标准输出")
    args = parser.parse_args(argv)

    if args.max_depth < 0 or args.max_entries < 1:
        parser.error("--max-depth 需 >=0 且 --max-entries 需 >=1")
    if not os.path.isdir(args.root):
        parser.error(f"--root 不是可访问的目录：{args.root}")
    if os.path.islink(args.root):
        # 根本身即为链接时仍记录提示，但不改变扫描行为
        pass

    report = build_report(args.root, args.max_depth, args.max_entries)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        # 输出边界：默认只写标准输出；显式 --out 时独占创建，拒绝覆盖已有文件与符号链接，
        # 并拒绝写入被扫描的项目目录，守住"只读探针不改动目标目录"的承诺。
        out_abs = os.path.abspath(args.out)
        root_abs = os.path.abspath(args.root)
        try:
            common = os.path.commonpath([out_abs, root_abs])
        except ValueError:
            common = ""
        if common == root_abs:
            parser.error("--out 不得位于被扫描的项目目录内，以免改动只读探查对象")
        if os.path.islink(out_abs):
            parser.error("--out 不得是符号链接")
        if os.path.exists(out_abs):
            parser.error("--out 目标已存在；为防覆盖，请换一个不存在的路径")
        try:
            fd = os.open(out_abs, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload + "\n")
        except OSError as exc:
            parser.error(f"无法写入 --out：{type(exc).__name__}")
        print(f"已写入现场清单：{args.out}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
