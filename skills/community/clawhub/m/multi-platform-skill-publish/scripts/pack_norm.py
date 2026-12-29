# -*- coding: utf-8 -*-
"""规范化打包：UTF-8 无 BOM + LF 换行 + 跨平台 ZIP 预检。

用法:
  python pack_norm.py <skill_dir> <out.zip> [--name <slug>]

规则：
  · 单一顶层目录（与 frontmatter name 一致）
  · 顶层目录下唯一 SKILL.md
  · 文本文件统一 UTF-8 无 BOM、LF 换行
  · 无 __MACOSX / .DS_Store 等噪声
  · 体积与文件数符合千帆 / 火山 / ADP 限制
"""
import json
import re
import sys
import zipfile
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TEXT_EXT = (".md", ".py", ".json", ".txt", ".yaml", ".yml", ".svg", ".csv", ".css", ".js")
NOISE = {"__MACOSX", ".DS_Store", "Thumbs.db"}


def preflight(files: dict, zip_size: int) -> dict:
    names = list(files)
    roots = {n.split("/")[0] for n in names}
    root = next(iter(roots)) if len(roots) == 1 else ""
    md = f"{root}/SKILL.md"
    fm = {}
    if md in files:
        t = files[md].decode("utf-8")
        if t.startswith("---"):
            for line in t.split("---", 2)[1].splitlines():
                m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
                if m:
                    fm[m.group(1)] = m.group(2).strip()

    checks = [
        ("单一顶层目录", len(roots) == 1, root),
        ("顶层目录下唯一 SKILL.md", md in files and sum(1 for n in names if n.endswith("/SKILL.md") or n == "SKILL.md") == 1, md),
        ("文件数 <= 100 (千帆)", len(names) <= 100, str(len(names))),
        ("ZIP <= 10MB (千帆/ADP)", zip_size <= 10 * 1024 * 1024, f"{zip_size} B"),
        ("解压总量 <= 120MiB (火山)", sum(len(b) for b in files.values()) <= 120 * 1024 * 1024, "ok"),
        ("单文件 <= 10MiB", max((len(b) for b in files.values()), default=0) <= 10 * 1024 * 1024, "ok"),
        ("无打包噪声", not any(x in names or any(x in n for n in names) for x in NOISE), "ok"),
        ("SKILL.md 无 BOM UTF-8", md in files and not files[md].startswith(b"\xef\xbb\xbf"), "ok"),
        ("frontmatter 使用 LF", md in files and "\r" not in files[md].decode("utf-8").split("---", 2)[1], "ok"),
        ("全包 LF 换行", all(b"\r" not in b for n, b in files.items() if n.endswith(TEXT_EXT)), "ok"),
        ("name 合规", bool(fm.get("name") and NAME_RE.match(fm["name"])), fm.get("name", "")),
        ("description 非空", bool(fm.get("description")), f"{len(fm.get('description', ''))} chars"),
        ("name 与顶层目录一致", fm.get("name") == root, f"{fm.get('name')} / {root}"),
    ]
    return {"checks": [{"item": a, "ok": b, "detail": c} for a, b, c in checks],
            "passed": all(b for _, b, _ in checks), "root": root, "frontmatter": fm}


def pack(src: Path, out: Path, name: str | None = None) -> dict:
    root_name = name or src.name
    files = {}
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src).as_posix()
        if any(x in rel.split("/") for x in NOISE) or "__pycache__" in rel:
            continue
        data = p.read_bytes()
        if p.suffix.lower() in TEXT_EXT:
            data = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
        files[f"{root_name}/{rel}"] = data

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)
    res = preflight(files, out.stat().st_size)
    res["zip"] = str(out)
    res["size_bytes"] = out.stat().st_size
    return res


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: python pack_norm.py <skill_dir> <out.zip> [--name <slug>]")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    name = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--name" else None
    r = pack(src, out, name)
    for c in r["checks"]:
        print(f"[{'PASS' if c['ok'] else 'FAIL'}] {c['item']}: {c['detail']}")
    print("ZIP:", r["zip"], r["size_bytes"], "bytes; passed =", r["passed"])
    sys.exit(0 if r["passed"] else 1)
