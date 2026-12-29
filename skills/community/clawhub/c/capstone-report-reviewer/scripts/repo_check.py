#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""代码仓可复现性与交付卫生离线核查器（纯标准库、只读、绝不执行仓库内任何脚本）。

用途：毕业设计代码交付（Software & Documentation）自查——README 是否讲清安装与运行、
依赖是否声明、是否有硬编码本机路径、是否泄露硬编码密钥/密码、是否有 .gitignore。

退出码约定：
  0  无 FAIL（默认 WARN 也返回 0；加 --strict 时有 WARN 返回 1）
  1  存在疑似密钥/密码硬编码 FAIL（或 --strict 下存在 WARN）
  2  输入/用法错误（目录不存在或不是目录）；不抛 traceback
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile

DEFAULT_LANG = "en"

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "venv", ".venv", "__pycache__", "dist", "build",
             ".tox", ".mypy_cache", ".pytest_cache", "target", ".idea", ".vscode"}
TEXT_EXT = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".cc", ".h", ".hpp", ".cs", ".go",
            ".rs", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".md", ".txt", ".sh", ".sql"}
DEP_FILES = ("requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "package.json",
             "environment.yml", "environment.yaml", "Cargo.toml", "go.mod", "pom.xml",
             "build.gradle", "build.gradle.kts", "CMakeLists.txt")

SECRET_PATTERNS = [
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("API secret key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
]
PWD_ASSIGN_RX = re.compile(r"(?i)\b(?:password|passwd|secret_key|api_key|private_key)\s*=\s*['\"]([^'\"\r\n]{6,})['\"]")
PWD_PLACEHOLDER = ("your", "example", "changeme", "change_me", "replace", "dummy", "test", "xxx", "<", "placeholder", "sample", "pass123")
ABS_PATH_RX = re.compile(r"(?:[A-Za-z]:\\Users\\([^\\/'\"\s]+)|/Users/([^/'\"\s]+)|/home/([^/'\"\s]+))")
GENERIC_USERNAMES = {"user", "username", "yourname", "your_name", "name", "admin", "student"}

L = {
    "zh": {
        "title": "代码仓可复现性与交付卫生核查报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "repo": "代码仓",
        "summary": "汇总：FAIL {fail} / WARN {warn} / INFO {info}（扫描文件 {scanned} 个，跳过目录 {skipped_dirs} 个）",
        "no_dir": "目录不存在或不是目录：{p}",
        "REPO_SECRET_LEAK": "疑似硬编码密钥/密码（提交或开源前必须移除并改用环境变量，高校评分常为一票否决项）",
        "REPO_LOCAL_ABS_PATH": "疑似写死本机用户目录绝对路径（换电脑运行会失败，建议改相对路径或配置文件）",
        "REPO_NO_README": "根目录缺少 README 说明文件",
        "REPO_README_SECTIONS": "README 缺少明确的安装依赖或运行使用说明小节",
        "REPO_NO_DEP_MANIFEST": "根目录未发现依赖声明文件（如 requirements.txt / package.json / pyproject.toml）",
        "REPO_NO_GITIGNORE": "根目录缺少 .gitignore（容易把虚拟环境、缓存或 .env 密钥文件一并提交）",
        "REPO_GITIGNORE_HINT": ".gitignore 建议补充忽略 .env 或虚拟环境目录",
        "REPO_OK": "README 安装与运行说明、依赖声明、路径与密钥静态检查均未发现阻断问题",
        "ok_install": "安装说明",
        "ok_run": "运行说明",
    },
    "en": {
        "title": "Repository Reproducibility & Delivery Hygiene Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "repo": "Repository",
        "summary": "Summary: FAIL {fail} / WARN {warn} / INFO {info} (scanned {scanned} files, skipped {skipped_dirs} dirs)",
        "no_dir": "Directory does not exist or is not a directory: {p}",
        "REPO_SECRET_LEAK": "Possible hardcoded secret/password (remove before submission and use environment variables; often an automatic rubric penalty)",
        "REPO_LOCAL_ABS_PATH": "Hardcoded local user home path detected (breaks on another machine; use relative paths or config files)",
        "REPO_NO_README": "No README file found at repository root",
        "REPO_README_SECTIONS": "README lacks clear installation or run/usage instructions",
        "REPO_NO_DEP_MANIFEST": "No dependency manifest found at root (e.g., requirements.txt / package.json / pyproject.toml)",
        "REPO_NO_GITIGNORE": "No .gitignore at root (risk of committing virtualenvs, caches or .env secrets)",
        "REPO_GITIGNORE_HINT": "Consider ignoring .env or virtual environment folders in .gitignore",
        "REPO_OK": "README install/run sections, dependency manifest, path and secret static checks passed",
        "ok_install": "install instructions",
        "ok_run": "run/usage instructions",
    },
}

INSTALL_RX = re.compile(r"(install|安装|pip\s+install|npm\s+(?:ci|install)|requirements|pyproject|依赖环境|环境配置|搭建环境|setup environment)", re.I)
RUN_RX = re.compile(r"(usage|quick\s*start|getting\s*started|\brun\b|\brunning\b|运行|启动|使用说明|执行方式|python\s+\w+\.py|npm\s+(?:run\s+)?start)", re.I)


def disp_label(repo_dir):
    return os.path.basename(os.path.abspath(repo_dir).rstrip("/\\")) or "repo"


def _is_text_file(fname):
    low = fname.lower()
    return os.path.splitext(low)[1] in TEXT_EXT


def _has_install(txt):
    return bool(INSTALL_RX.search(txt))


def _has_run(txt):
    return bool(RUN_RX.search(txt))


def evaluate_repo(repo_dir, lang=DEFAULT_LANG):
    if not os.path.isdir(repo_dir):
        raise ValueError(lang)
    T = L[lang]
    issues = []  # list of (level, code, msg)
    issues_detail = []  # (level, code, list_of_strings)

    entries = os.listdir(repo_dir)
    low_entries = {e.lower(): e for e in entries}
    readme_name = None
    for cand in ("readme.md", "readme.rst", "readme.txt", "readme"):
        if cand in low_entries:
            readme_name = low_entries[cand]
            break

    # README checks
    if not readme_name:
        issues_detail.append(("WARN", "REPO_NO_README", []))
    else:
        with open(os.path.join(repo_dir, readme_name), "rb") as f:
            raw = f.read()
        try:
            rtxt = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            rtxt = raw.decode("gb18030", "replace")
        missing = []
        if not _has_install(rtxt):
            missing.append(T["ok_install"])
        if not _has_run(rtxt):
            missing.append(T["ok_run"])
        if missing:
            issues_detail.append(("WARN", "REPO_README_SECTIONS", [", ".join(missing)]))

    # dependency manifest & gitignore
    if not any(os.path.isfile(os.path.join(repo_dir, f)) for f in DEP_FILES):
        issues_detail.append(("WARN", "REPO_NO_DEP_MANIFEST", []))
    gi_path = os.path.join(repo_dir, ".gitignore")
    if not os.path.isfile(gi_path):
        issues_detail.append(("WARN", "REPO_NO_GITIGNORE", []))
    else:
        with open(gi_path, "rb") as f:
            gi = f.read().decode("utf-8", "ignore")
        if ".env" not in gi and "venv" not in gi and "node_modules" not in gi:
            issues_detail.append(("INFO", "REPO_GITIGNORE_HINT", []))

    # walk and scan text files
    scanned = 0
    skipped_dirs = 0
    secret_hits = []
    path_hits = []
    for root, dirs, files in os.walk(repo_dir):
        before = len(dirs)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".git"))
        skipped_dirs += before - len(dirs)
        for fn in sorted(files):
            if scanned >= 300:
                break
            if not _is_text_file(fn):
                continue
            fp = os.path.join(root, fn)
            try:
                sz = os.path.getsize(fp)
            except OSError:
                continue
            if sz > 256 * 1024:
                continue
            rel = os.path.relpath(fp, repo_dir).replace("\\", "/")
            try:
                with open(fp, "rb") as f:
                    txt = f.read().decode("utf-8", "ignore")
            except OSError:
                continue
            scanned += 1
            for lno, line in enumerate(txt.splitlines(), 1):
                for sname, srx in SECRET_PATTERNS:
                    m = srx.search(line)
                    if m:
                        tok = m.group(0)
                        secret_hits.append(f"{rel}:{lno} ({sname} {tok[:6]}...{tok[-3:]})")
                pm = PWD_ASSIGN_RX.search(line)
                if pm:
                    val = pm.group(1).strip().lower()
                    if not any(k in val for k in PWD_PLACEHOLDER):
                        secret_hits.append(f"{rel}:{lno} (hardcoded credential assignment)")
                for am in ABS_PATH_RX.finditer(line):
                    u = next(g for g in am.groups() if g)
                    if u.lower() not in GENERIC_USERNAMES and not u.lower().startswith("your"):
                        path_hits.append(f"{rel}:{lno} ({am.group(0)[:48]})")
                        break

    if secret_hits:
        issues_detail.append(("FAIL", "REPO_SECRET_LEAK", secret_hits[:10]))
    if path_hits:
        issues_detail.append(("WARN", "REPO_LOCAL_ABS_PATH", path_hits[:10]))

    nf = sum(1 for x in issues_detail if x[0] == "FAIL")
    nw = sum(1 for x in issues_detail if x[0] == "WARN")
    ni = sum(1 for x in issues_detail if x[0] == "INFO")
    if nf == 0 and nw == 0:
        issues_detail.append(("INFO", "REPO_OK", []))
        ni += 1
    summary = {"fail": nf, "warn": nw, "info": ni, "scannedFiles": scanned, "skippedDirs": skipped_dirs}
    return summary, issues_detail


def format_text(repo_dir, summary, issues_detail, lang):
    T = L[lang]
    sep = "：" if lang == "zh" else ": "
    lines = [f"# {T['title']}", "", f"- {T['repo']}: {disp_label(repo_dir)}"]
    for lv, code, detail in issues_detail:
        lines.append(f"- [{lv}][{code}] {T.get(code, code)}")
        for d in detail:
            lines.append(f"  - {d}")
    lines.append(T["summary"].format(fail=summary["fail"], warn=summary["warn"], info=summary["info"],
                                     scanned=summary["scannedFiles"], skipped_dirs=summary["skippedDirs"]))
    return "\n".join(lines) + "\n"


def make_demo_repo(root):
    os.makedirs(os.path.join(root, "src"), exist_ok=True)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Demo Sensor Monitor\n\n## Install\nRun `pip install -r requirements.txt`.\n\n## Usage\nRun `python src/app.py`.\n")
    with open(os.path.join(root, "requirements.txt"), "w", encoding="utf-8") as f:
        f.write("requests>=2.31\n")
    with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("__pycache__/\nvenv/\n.env\n")
    with open(os.path.join(root, "src", "app.py"), "w", encoding="utf-8") as f:
        f.write('import os\nPASSWORD = os.environ.get("APP_PASSWORD")\nprint("running")\n')


class RepoError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


def _canon_path(p):
    return os.path.normcase(os.path.normpath(os.path.realpath(os.path.abspath(p))))


def _same_path(a, b):
    if not a or not b:
        return False
    if _canon_path(a) == _canon_path(b):
        return True
    try:
        return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def _guard_out(out_path, inputs=(), force=False, protected_dirs=(), err_cls=ValueError):
    if not out_path:
        return
    for src in inputs:
        if src and _same_path(out_path, src):
            raise err_cls("out_source", out_path)
    for d in protected_dirs:
        if d:
            cp, cd = _canon_path(out_path), _canon_path(d)
            if cp == cd or cp.startswith(cd + os.sep):
                raise err_cls("out_source", out_path)
    if os.path.exists(out_path) and not force:
        raise err_cls("out_exists", out_path)


def atomic_write(path, content):
    ap = os.path.abspath(path)
    d = os.path.dirname(ap)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".out-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, ap)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description="代码仓可复现性与交付卫生离线核查 / Repository reproducibility checker (stdlib only, read-only)")
    ap.add_argument("repo", nargs="?", default="", help="代码仓目录路径（只读静态检查，绝不执行仓库代码）")
    ap.add_argument("--demo", action="store_true", help="在临时合成示例仓库上运行一遍（退出码 0）")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="存在 WARN 时也返回退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="输入异常时打印完整堆栈")
    args = ap.parse_args(argv)
    T = L[args.lang]
    tmp = None
    try:
        if args.demo:
            tmp = tempfile.mkdtemp(prefix="repo_demo_")
            make_demo_repo(tmp)
            target_dir = tmp
        else:
            target_dir = args.repo
            if not target_dir or not os.path.isdir(target_dir):
                sys.stderr.write("[ERROR] " + T["no_dir"].format(p=target_dir or "-") + "\n")
                return 2
        _guard_out(args.out, [], args.force, protected_dirs=[target_dir], err_cls=RepoError)
        summary, issues_detail = evaluate_repo(target_dir, args.lang)
        rc = 1 if (summary["fail"] > 0 or (args.strict and summary["warn"] > 0)) else 0
        if args.format == "json":
            text = json.dumps({"summary": summary,
                               "issues": [{"level": a, "code": b, "msg": T.get(b, b), "detail": c} for a, b, c in issues_detail]},
                              ensure_ascii=False, indent=2) + "\n"
        else:
            text = format_text(target_dir, summary, issues_detail, args.lang)
        if args.out:
            atomic_write(args.out, text)
            if args.format != "json":
                text += f"\n[OUT] {os.path.abspath(args.out)}\n"
        sys.stdout.write(text)
        return rc
    except RepoError as e:
        if args.debug:
            raise
        sys.stderr.write('[ERROR][' + e.kind + '] ' + T.get(e.kind, T['no_dir']).format(p=e.detail) + '\n')
        return 2
    except Exception as e:  # noqa: BLE001
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n")
        return 2
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
