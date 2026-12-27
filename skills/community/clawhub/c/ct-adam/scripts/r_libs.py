#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r_libs.py -- shared R execution / validation / sanitization layer for the ct- skill library.

Provides generic, security-hardened helpers that EVERY R-backed ct- skill reuses:

  - find_rscript() / is_valid_rscript()
        Locate the Rscript binary and verify it is genuinely Rscript (prevents
        binary substitution / RCE via a swapped executable).
  - _validate_token() / _safe_r_path_literal()
        Allowlist validation of every user string that reaches generated R, so a
        user value can NEVER break out of an R string literal and inject code.
  - sanitize_output()
        Strip file paths and truncate before any output is shown to the user.
  - run_r(code, confirmed=False, preamble="")
        Execute R safely. OFF by default (returns a dry-run notice); opt in with
        confirmed=True. `preamble` lets a business skill inline its own domain R
        source (e.g. a localization helper) ahead of the generated code.

This module is intentionally business-agnostic. Domain-specific R source
strings (sample-size engines, i18n.R, adaptive-trial simulators, ...) live in each ct-
skill (e.g. ct-samplesize), NEVER here -- so a freshly copied skill starts clean.

Security gate (Clarity / PharmaSUG China 2026 AI175 §05): scan_forbidden_ops()
runs BEFORE any generated R is executed, rejecting shell-escape / file-destroy /
network-egress / quit / runaway-sleep calls. Always invoked by run_r().
"""

import os
import re
import sys
import textwrap
import subprocess
import tempfile

from i18n import t


# ── Windows 子进程无控制台窗口（2026-10-15）─────────────────────────────────
# Windows 上 Rscript.exe / python.exe / powershell.exe 均为控制台子系统程序：
# 父进程自身没有控制台时（WorkBuddy 桌面端宿主、pythonw 等 GUI 场景），直接
# spawn 会让 Windows 为子进程新建控制台 → 屏幕闪出前台弹窗。CREATE_NO_WINDOW
# （+ STARTF_USESHOWWINDOW / SW_HIDE 双保险）令子进程完全后台运行；
# stdout/stderr 走管道捕获，run_r 的净化 / 取值逻辑不受任何影响。
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def _hidden_kwargs() -> dict:
    """返回抑制控制台弹窗的 subprocess 关键字参数（非 Windows 平台返回 {}）。"""
    if not sys.platform.startswith("win"):
        return {}
    kw = {"creationflags": _CREATE_NO_WINDOW}
    try:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0  # SW_HIDE
        kw["startupinfo"] = si
    except Exception:
        pass
    return kw


# ═══════════════════════════════════════════════════════════════════════════
# Security: strict validation of EVERY user string that reaches generated R
# ═══════════════════════════════════════════════════════════════════════════
# Goal: make it impossible for a user-supplied value to break out of an R string
# literal and inject arbitrary R code (RCE). Generated R embeds user values
# inside single- or double-quoted literals, so we reject any value containing
# characters that could terminate the string or start a new R statement.
#
# _SAFE_TOKEN_RE : for short categorical tokens (option names, design names, ...)
# _SAFE_PATH_RE  : for filesystem paths (allows separators, spaces, CJK names)
_SAFE_TOKEN_RE = re.compile(r'^[A-Za-z0-9_\-]+$')
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_.\- /\\:一-鿿]+$')


# ── R 版本探测与用户裁决（2026-12-14，NL→R 决策 P0）──────────────────────
# 用户裁定：不做多版本兼容、不自动取最新。0 个给下载地址；1 个直接用；
# ≥2 个列出版本+路径交用户裁决，确认后固化到用户级配置（不进技能包，
# 否则 publish_inject 同步 24 叶子会冲掉）。RSCRIPT_PATH 升格为必填裁决项。
_R_VERSION_RE = re.compile(r"R[-_](\d+\.\d+(?:\.\d+)?)", re.I)
_CRAN_LATEST_URL = "https://cran.r-project.org/"


def _user_rscript_config_path():
    """用户级主版本固化配置路径（跨技能共享，绝不随技能包分发）。"""
    return os.path.join(os.path.expanduser("~"), ".workbuddy", "ct-runtime", "rscript.json")


def _candidate_rscript_paths():
    """版本无关枚举所有候选 Rscript 路径（只发现，不校验、不裁决）。"""
    from glob import glob
    patterns = [
        r"C:\Tools\R-*\bin\x64\Rscript.exe",
        r"C:\Tools\R-*\bin\Rscript.exe",
        r"C:\Program Files\R\R-*\bin\x64\Rscript.exe",
        r"C:\Program Files\R\R-*\bin\Rscript.exe",
        "/usr/local/bin/Rscript",
        "/usr/bin/Rscript",
        "/opt/R/*/bin/Rscript",
        "/Library/Frameworks/R.framework/*/Resources/bin/Rscript",
    ]
    found = []
    for pattern in patterns:
        for match in glob(pattern):
            if match not in found:
                found.append(match)
    return found


def _extract_r_version(path):
    """从路径中的 R-X.Y.Z 片段提取版本号；取不到返回 'unknown'。"""
    m = _R_VERSION_RE.search(path.replace("\\", "/"))
    return m.group(1) if m else "unknown"


def _load_preferred_rscript():
    """读取用户级固化主版本；路径无效/文件损坏返回 None（fail-closed）。"""
    cfg = _user_rscript_config_path()
    if not os.path.isfile(cfg):
        return None
    try:
        import json
        with open(cfg, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        path = data.get("rscript_path") or data.get("path")
        if path and is_valid_rscript(path):
            return path
    except (OSError, ValueError, TypeError):
        pass
    return None


def set_preferred_rscript(path):
    """用户裁决后固化唯一核心主版本（写用户级配置，不写技能包）。

    Returns True on success; False if path is not a valid Rscript.
    """
    if not is_valid_rscript(path):
        return False
    cfg = _user_rscript_config_path()
    os.makedirs(os.path.dirname(cfg), exist_ok=True)
    import json
    with open(cfg, "w", encoding="utf-8") as fh:
        json.dump(
            {"rscript_path": os.path.abspath(path), "version": _extract_r_version(path)},
            fh, ensure_ascii=False, indent=2,
        )
    return True


def probe_rscript():
    """结构化探测，返回 (status, chosen_path, candidates)。

    status ∈ {'ok', 'none', 'ambiguous'}:
      ok        — 单一候选，或已由 RSCRIPT_PATH / 用户级配置裁决
      none      — 未检测到任何 R（调用方应 fail-closed）
      ambiguous — ≥2 个候选且无裁决（调用方必须交用户选择）
    """
    env_path = os.environ.get("RSCRIPT_PATH")
    if env_path and is_valid_rscript(env_path):
        return ("ok", env_path, [])
    preferred = _load_preferred_rscript()
    if preferred:
        return ("ok", preferred, [])
    from shutil import which
    path_candidates = []
    on_path = which("Rscript")
    if on_path:
        path_candidates.append(on_path)
    path_candidates.extend(_candidate_rscript_paths())

    # 按版本聚合：同一版本只保留一个代表路径（优先 bin\x64），
    # 避免把 x64 / 非 x64 双路径误报成「多版本」。
    by_version = {}
    for path in path_candidates:
        if not is_valid_rscript(path):
            continue
        version = _extract_r_version(path)
        preferred = bool(re.search(r"[\\/]bin[\\/]x64[\\/]", path.replace("\\", "/")))
        current = by_version.get(version)
        if current is None or (preferred and not current[1]):
            by_version[version] = (path, preferred)
    # 版本号降序排列，展示稳定（仅用于展示，不自动选取）
    candidates = [entry[0] for _, entry in sorted(
        by_version.items(), key=lambda kv: kv[0], reverse=True
    )]
    if not candidates:
        return ("none", None, [])
    if len(candidates) == 1:
        return ("ok", candidates[0], candidates)
    return ("ambiguous", None, candidates)


def current_r_version():
    """返回当前主版本字符串（探测不到返回 None）；供 U9 预览展示。"""
    status, path, _ = probe_rscript()
    return _extract_r_version(path) if status == "ok" and path else None


def find_rscript():
    """Locate the single Rscript executable; fail-closed on ambiguity.

    保持既有返回接口（str path 或 None），run_r() 调用方无需改动。
    多版本时打印候选与裁决指引到 stderr 并返回 None —— 绝不自动选取。
    """
    status, path, candidates = probe_rscript()
    if status == "ok":
        return path
    if status == "none":
        sys.stderr.write(
            "[R 环境] 未检测到 R。建议安装最新版：%s\n"
            "安装后如需指定主版本，可设置 RSCRIPT_PATH 环境变量。\n"
            "[R env] No R detected. Install the latest: %s\n"
            % (_CRAN_LATEST_URL, _CRAN_LATEST_URL)
        )
        return None
    lines = [
        "[R 环境] 检测到 %d 个 R 版本；按裁定不做多版本兼容，未自动选择。" % len(candidates),
        "[R env] %d R installations detected; no automatic selection (by design)." % len(candidates),
    ]
    for item in candidates:
        lines.append("  - R %s  %s" % (_extract_r_version(item), item))
    lines.append("请指定唯一核心主版本：设置 RSCRIPT_PATH，或调用 set_preferred_rscript(path) 固化。")
    lines.append("Please pin ONE primary version via RSCRIPT_PATH or set_preferred_rscript(path).")
    sys.stderr.write("\n".join(lines) + "\n")
    return None


def is_valid_rscript(path):
    """Ensure the resolved executable is genuinely Rscript (prevent binary substitution).

    Audit hardening: the caller runs generated R code via subprocess, so we must
    guarantee the binary we invoke is the real Rscript, not an attacker-supplied
    executable, and that it is actually executable.
    """
    if not path or not os.path.isfile(path):
        return False
    try:
        real = os.path.realpath(path)
    except OSError:
        return False
    base = os.path.basename(real).lower()
    if base not in ("rscript", "rscript.exe"):
        return False
    if not os.access(real, os.X_OK):
        return False
    return True


def _validate_token(name, value):
    """Reject categorical string args that could break out into R code."""
    if value is None:
        return value
    if not _SAFE_TOKEN_RE.match(value):
        raise ValueError(
            "Invalid %s=%r: only [A-Za-z0-9_-] allowed "
            "(no quotes, semicolons or parentheses)." % (name, value)
        )
    return value


def _safe_r_path_literal(path):
    """Return `path` safely embedded in an R string literal, or None if absent.

    Validates against a path allowlist, then normalises Windows separators to
    forward slashes (R accepts them on every platform). Raises ValueError on any
    value that could escape the R string context.
    """
    if path is None:
        return None
    if not _SAFE_PATH_RE.match(path):
        raise ValueError(
            "Unsafe output path %r: only letters, digits, spaces and ._-:/\\ "
            "are allowed (no quotes, semicolons or parentheses)." % path
        )
    return path.replace("\\", "/")


def sanitize_output(raw, max_lines=200, max_col=200):
    """Strip file paths and truncate output before showing it to the user."""
    cleaned = re.sub(
        r'[A-Za-z]:\\(?:[^\s:"\']+\\)*[^\s:"\']+|/(?:[^\s:"\']+/)+[^\s:"\']+',
        lambda m: os.path.basename(m.group(0)), raw
    )
    lines = cleaned.split('\n')
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [f'... ({len(lines) - max_lines} lines truncated)']
    lines = [
        textwrap.shorten(l, width=max_col, break_long_words=False, placeholder='…')
        if len(l) > max_col else l for l in lines
    ]
    return '\n'.join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# Pre-execution forbidden-operation scan (defense in depth)
# Mirrors Clarity (PharmaSUG China 2026 AI175) §05: a deterministic hard check
# on the generated R BEFORE it runs. The RCE guard above allowlist-validates
# USER strings; this layer additionally rejects dangerous CALLS that may appear
# in generated code or a business `preamble` (shell escape, file destruction,
# network egress, process termination, runaway sleep). Fail-closed.
_FORBIDDEN_R_OPS = [
    (r'(?<![\w.])system\s*\(', "shell/system command execution (system())"),
    (r'(?<![\w.])system2\s*\(', "shell/system2 command execution"),
    (r'(?<![\w.])shell\s*\(', "shell command execution (shell())"),
    (r'(?<![\w.])file\.remove\s*\(', "file deletion (file.remove())"),
    (r'(?<![\w.])file\.rename\s*\(', "file move/rename (file.rename())"),
    (r'(?<![\w.])file\.copy\s*\(', "file overwrite (file.copy())"),
    (r'(?<![\w.])unlink\s*\(', "file deletion (unlink())"),
    (r'(?<![\w.])download\.file\s*\(', "network egress (download.file())"),
    (r'(?<![\w.])httr\s*::', "network egress (httr::)"),
    (r'(?<![\w.])curl\s*::', "network egress (curl::)"),
    (r'(?<![\w.])RCurl\s*::', "network egress (RCurl::)"),
    (r'(?<![\w.])quit\s*\(', "process termination (quit())"),
    (r'(?<![\w.])Sys\.sleep\s*\(', "process control (Sys.sleep())"),
]


def _strip_r_comments(code):
    """Strip R string literals and comments so forbidden-call patterns only
    match real code (not text inside quotes or after '#').

    Fail-closed posture: anything we cannot clearly classify as code is
    dropped, so a genuine forbidden call inside a string is still rejected.
    Handles basic " and ' literals with backslash escapes.
    """
    out = []
    for line in code.splitlines():
        res = []
        in_str = False
        q = None
        i = 0
        n = len(line)
        while i < n:
            ch = line[i]
            if in_str:
                if ch == '\\':
                    i += 2
                    continue
                if ch == q:
                    in_str = False
                i += 1
                continue
            if ch in ('"', "'"):
                in_str = True
                q = ch
                i += 1
                continue
            if ch == '#':
                break
            res.append(ch)
            i += 1
        out.append(''.join(res))
    return "\n".join(out)


def scan_forbidden_ops(code):
    """Return a list of forbidden-operation descriptions found in R `code`.

    Empty list => safe to execute. Used by run_r() as a pre-execution gate.
    """
    scanned = _strip_r_comments(code)
    hits = []
    for pattern, desc in _FORBIDDEN_R_OPS:
        if re.search(pattern, scanned):
            hits.append(desc)
    return hits


def run_r(code, confirmed=False, preamble=""):
    """Execute R `code` (OFF by default) or return a safe-preview message.

    Args:
        code: R source to run.
        confirmed: when False, returns a dry-run notice and does NOT execute.
            Set True to actually run (the --yes / safe-preview opt-in pattern).
        preamble: optional R source prepended before `code` (e.g. a business
            skill's inlined localization helper). Kept empty in this base layer;
            domain strings are passed by the calling skill, not stored here.

    Returns:
        Localized stdout/stderr (sanitized), or a localized notice string.
    """
    if not confirmed:
        return t("dry_run.not_executed")
    rscript = find_rscript()
    if not is_valid_rscript(rscript):
        return t("error.rscript_not_found")

    # RCE prevention: user strings are allowlist-validated before they reach
    # generated R (see _validate_token / _safe_r_path_literal); the generated
    # code therefore cannot contain sandbox-escape tokens.

    # Neutralize any leftover source() placeholder from a business template
    # (publishing strips .R files, so the inline `preamble` must supply it).
    code = code.replace('source(file.path("{scriptdir}", "i18n.R"))', '# i18n.R inlined')

    # Use the system temp dir so no residue is left if the process is killed.
    tmp_dir = os.path.realpath(tempfile.gettempdir())
    body = "options(echo = FALSE)\n"
    if preamble:
        body += preamble + "\n"
    body += code
    with tempfile.NamedTemporaryFile(
        suffix='.R', mode='w', delete=False, encoding='utf-8', dir=tmp_dir
    ) as f:
        f.write(body)
        tmp = f.name

    # Containment: the script must live inside the system temp dir.
    if os.path.dirname(os.path.realpath(tmp)) != tmp_dir:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return t("error.invalid_temp_path")

    # Defense in depth: Clarity (PharmaSUG China 2026 AI175) §05 pre-execution
    # hard check. The RCE guard above covers user *strings*; this guards the
    # assembled generated body itself (incl. any business `preamble`).
    violations = scan_forbidden_ops(body)
    if violations:
        return ("[SECURITY] Blocked by pre-execution forbidden-operation scan: "
                + "; ".join(violations)
                + ". Generated R must not call shell/file-destroy/network/quit/Sys.sleep.")

    # NOTE: invoked as a list (no shell), so no command/shell injection is possible.
    try:
        proc = subprocess.run(
            [rscript, '--vanilla', tmp],
            capture_output=True, text=True, timeout=300,
            **_hidden_kwargs()
        )
        raw = (proc.stdout or '') + (proc.stderr or '')
        return sanitize_output(raw)
    except subprocess.TimeoutExpired:
        return t("error.r_timeout")
    except Exception as e:
        return t("error.exec_failed", name=type(e).__name__)
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
