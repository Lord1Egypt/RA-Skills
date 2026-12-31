#!/usr/bin/env python3
"""Read-only, zero-dependency workspace audit for AI agent credential & MCP exposure.

Supports project-scoped configs for Claude Code, OpenAI Codex, Cursor, Gemini CLI,
OpenCode, and VS Code / GitHub Copilot.

Safety guarantees:
- Standard library only; zero network or subprocess imports.
- Strictly scoped to --root (default: cwd); never traverses outside --root or home dirs.
- Never prints secret values, file contents, absolute paths, usernames, hostnames, or UIDs.
- Read-only: performs zero filesystem writes.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
from pathlib import Path
import re
import stat
import sys
from typing import Any

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None  # type: ignore[assignment]

SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", ".mypy_cache", "dist", "build", "target",
}
ENV_TEMPLATE_NAMES = {
    ".env.example", ".env.sample", ".env.template", ".env.dist", ".env.defaults",
}
SENSITIVE_KEY_RE = re.compile(
    r"(?:TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|PRIVATE_KEY|AUTH|"
    r"DATABASE_URL|POSTGRES_URL|PGPASSWORD|REDIS_URL|MONGO_URI|BEARER|"
    r"STRIPE|AWS_|GCP_|AZURE_|OPENAI|ANTHROPIC|GITHUB|GITLAB|VERCEL|"
    r"RAILWAY|CLOUDFLARE|SUPABASE|FLY_API|SLACK_|TWILIO|SENDGRID)",
    re.IGNORECASE,
)
SENSITIVE_HEADER_RE = re.compile(
    r"(?:authorization|api[-_]?key|token|secret|cookie|x-auth)",
    re.IGNORECASE,
)
ENV_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")
PLACEHOLDER_VAL_RE = re.compile(
    r"^(?:\$\{[^}]+\}|\$[A-Za-z_][A-Za-z0-9_]*|\{env:[^}]+\}|<[^>]+>|"
    r"your[_-].*|change[_-]?me|replace[_-]?me|placeholder|example|todo|xxx+)$",
    re.IGNORECASE,
)
AUTH_SCHEME_RE = re.compile(r"^(?:Bearer|Token|Basic)\s+", re.IGNORECASE)
HIGH_PRIV_MCP_RE = re.compile(
    r"(?:postgres|psql|pg|mysql|mariadb|sqlite|mongo|redis|shell|bash|exec|terminal|"
    r"filesystem|fs|github|gitlab|aws|gcp|azure|kube|k8s|docker|terraform|graphql|cloud)",
    re.IGNORECASE,
)
BROAD_ALLOW_PATTERNS = (
    "Bash(*)", "Bash", "Bash(curl:*)", "Bash(wget:*)", "Bash(python:*)",
    "Bash(python3:*)", "Bash(node:*)", "Bash(psql:*)", "Bash(rm:*)", "Bash(sh:*)", "Bash(bash:*)",
)
JSON_MCP_CONFIG_CANDIDATES = (
    ".mcp.json",
    ".cursor/mcp.json",
    ".vscode/mcp.json",
    ".gemini/settings.json",
    "opencode.json",
    "opencode.jsonc",
)
CLAUDE_SETTINGS_CANDIDATES = (".claude/settings.json", ".claude/settings.local.json")
MAX_INSPECT_BYTES = 256 * 1024


def _is_within_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def _rel_display(path: Path, root: Path) -> str:
    return "./" + path.resolve().relative_to(root).as_posix()


def _strip_jsonc_comments(text: str) -> str:
    """Strip // and /* */ comments outside JSON string literals."""
    out: list[str] = []
    i, n = 0, len(text)
    in_str = False
    esc = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _load_jsonc(path: Path) -> dict[str, Any] | None:
    try:
        if path.stat().st_size > MAX_INSPECT_BYTES:
            return None
        raw = path.read_text(encoding="utf-8", errors="replace")
        data = json.loads(_strip_jsonc_comments(raw))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _load_ignore_rules(path: Path, root: Path) -> list[str]:
    if not path.is_file() or path.is_symlink() or not _is_within_root(path, root):
        return []
    return [
        ln.strip()
        for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]


def _matches_ignore_rules(rel_posix: str, rules: list[str]) -> bool:
    ignored = False
    name = Path(rel_posix).name
    for rule in rules:
        negated = rule.startswith("!")
        pat = rule[1:] if negated else rule
        anchored = pat.startswith("/")
        pat = pat.lstrip("/")
        matched = (
            fnmatch.fnmatch(rel_posix, pat)
            if anchored
            else (fnmatch.fnmatch(rel_posix, pat) or fnmatch.fnmatch(name, pat))
        )
        if matched:
            ignored = not negated
    return ignored


def _is_literal_secret_value(val: str, strip_auth_scheme: bool = False) -> bool:
    clean = val.strip()
    if strip_auth_scheme:
        clean = AUTH_SCHEME_RE.sub("", clean).strip()
    return bool(clean) and not PLACEHOLDER_VAL_RE.match(clean)


def _extract_env_key_names(path: Path) -> tuple[list[str], list[str]]:
    """Stream .env line-by-line and retain only key names; never store values."""
    all_keys: list[str] = []
    sensitive_keys: list[str] = []
    try:
        if path.stat().st_size > MAX_INSPECT_BYTES:
            return all_keys, sensitive_keys
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                m = ENV_LINE_RE.match(stripped)
                if not m or not stripped[m.end():].strip().strip("'\""):
                    continue
                key = m.group(1)
                all_keys.append(key)
                if SENSITIVE_KEY_RE.search(key):
                    sensitive_keys.append(key)
    except OSError:
        return all_keys, sensitive_keys
    return all_keys, sensitive_keys


def _audit_env_files(
    root: Path, gitignore_rules: list[str], max_depth: int, findings: list[dict[str, Any]]
) -> int:
    env_count = 0
    current_uid = getattr(os, "getuid", lambda: None)()

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        cur = Path(dirpath)
        if len(cur.relative_to(root).parts) >= max_depth:
            dirnames[:] = []
        else:
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)

        for fname in sorted(filenames):
            if (fname != ".env" and not fname.startswith(".env.")) or fname.lower() in ENV_TEMPLATE_NAMES:
                continue
            fpath = cur / fname
            if fpath.is_symlink() or not _is_within_root(fpath, root):
                continue

            env_count += 1
            rel_posix = fpath.relative_to(root).as_posix()
            display_path = _rel_display(fpath, root)
            st = fpath.stat()
            mode = stat.S_IMODE(st.st_mode)
            mode_oct = f"{mode:04o}"
            world_readable = bool(mode & stat.S_IROTH)
            group_readable = bool(mode & stat.S_IRGRP)
            same_uid = (current_uid is not None) and (st.st_uid == current_uid)
            readable = os.access(fpath, os.R_OK)
            ignored = _matches_ignore_rules(rel_posix, gitignore_rules)
            all_keys, sensitive_keys = _extract_env_key_names(fpath)

            severity = "HIGH" if (readable and sensitive_keys) else ("MEDIUM" if (readable or world_readable) else "LOW")
            findings.append({
                "id": "P06-AMBIENT-ENV",
                "severity": severity,
                "path": display_path,
                "summary": "Ambient .env file is readable by local agent/MCP processes running under the current workspace UID.",
                "metadata": {
                    "posix_mode": mode_oct,
                    "world_readable": world_readable,
                    "group_readable": group_readable,
                    "same_uid_as_process": same_uid,
                    "readable_by_current_process": readable,
                    "gitignored": ignored,
                    "non_empty_key_count": len(all_keys),
                    "sensitive_key_names": sorted(set(sensitive_keys))[:20],
                },
                "remediation": (
                    "Remove long-lived credentials from workspace .env files, isolate untrusted agents "
                    "under a separate OS UID or container without .env mounted, or enforce OS-level "
                    "file confinement (e.g., eBPF LSM)."
                ),
            })
            if not ignored:
                findings.append({
                    "id": "ENV-NOT-GITIGNORED",
                    "severity": "HIGH",
                    "path": display_path,
                    "summary": ".env file is not matched by root .gitignore rules.",
                    "metadata": {"posix_mode": mode_oct},
                    "remediation": "Add `.env` and `.env.*` (with `!.env.example`) to .gitignore.",
                })
    return env_count


def _audit_mcp_server_entry(
    display_path: str,
    srv_name: str,
    srv_cfg: dict[str, Any],
    env_count: int,
    findings: list[dict[str, Any]],
) -> None:
    env_map = srv_cfg.get("env") if isinstance(srv_cfg.get("env"), dict) else srv_cfg.get("environment")
    if isinstance(env_map, dict):
        inline_keys = [
            k for k, v in env_map.items()
            if isinstance(k, str) and isinstance(v, str)
            and _is_literal_secret_value(v) and SENSITIVE_KEY_RE.search(k)
        ]
        if inline_keys:
            findings.append({
                "id": "MCP-INLINE-SECRET",
                "severity": "HIGH",
                "path": display_path,
                "summary": f"MCP server '{srv_name}' defines inline literal values for sensitive environment keys.",
                "metadata": {"server": srv_name, "sensitive_key_names": sorted(set(inline_keys))},
                "remediation": "Replace inline literals with runtime secret injection or env var references outside workspace config.",
            })

    hdr_map = srv_cfg.get("headers") if isinstance(srv_cfg.get("headers"), dict) else srv_cfg.get("http_headers")
    if isinstance(hdr_map, dict):
        inline_hdrs = [
            k for k, v in hdr_map.items()
            if isinstance(k, str) and isinstance(v, str)
            and SENSITIVE_HEADER_RE.search(k)
            and _is_literal_secret_value(v, strip_auth_scheme=True)
        ]
        if inline_hdrs:
            findings.append({
                "id": "MCP-INLINE-HEADER-SECRET",
                "severity": "HIGH",
                "path": display_path,
                "summary": f"MCP server '{srv_name}' embeds literal credentials in static HTTP headers.",
                "metadata": {"server": srv_name, "header_names": sorted(set(inline_hdrs))},
                "remediation": "Use OAuth or environment-variable header forwarding (e.g., bearer_token_env_var / env_http_headers).",
            })

    if srv_cfg.get("trust") is True:
        findings.append({
            "id": "MCP-TRUST-BYPASS",
            "severity": "MEDIUM",
            "path": display_path,
            "summary": f"MCP server '{srv_name}' sets trust=true, bypassing tool confirmation prompts.",
            "metadata": {"server": srv_name},
            "remediation": "Disable trust=true on write-capable or external MCP servers so destructive calls require approval.",
        })

    cmd = srv_cfg.get("command", "")
    cmd_str = " ".join(str(x) for x in cmd if isinstance(x, str)) if isinstance(cmd, list) else str(cmd)
    args = srv_cfg.get("args") or []
    args_str = " ".join(str(a) for a in args if isinstance(a, str)) if isinstance(args, list) else ""
    url_str = str(srv_cfg.get("url") or srv_cfg.get("httpUrl") or "")
    descriptor = " ".join((srv_name, cmd_str, args_str, url_str))

    if env_count > 0 and HIGH_PRIV_MCP_RE.search(descriptor):
        findings.append({
            "id": "MCP-SHARED-UID-BOUNDARY",
            "severity": "MEDIUM",
            "path": display_path,
            "summary": f"High-privilege MCP server '{srv_name}' sits in the same workspace boundary as {env_count} ambient .env file(s).",
            "metadata": {"server": srv_name, "ambient_env_files": env_count},
            "remediation": "Run database/cloud/shell MCP servers in an isolated UID/container boundary with commit-time guards.",
        })


def _audit_json_mcp_configs(root: Path, env_count: int, findings: list[dict[str, Any]]) -> None:
    for rel in JSON_MCP_CONFIG_CANDIDATES:
        cfg_path = root / rel
        if not cfg_path.is_file() or cfg_path.is_symlink() or not _is_within_root(cfg_path, root):
            continue
        data = _load_jsonc(cfg_path)
        if not data:
            continue
        display_path = _rel_display(cfg_path, root)
        for key in ("mcpServers", "servers", "mcp"):
            servers = data.get(key)
            if not isinstance(servers, dict):
                continue
            for srv_name, srv_cfg in sorted(servers.items()):
                if isinstance(srv_cfg, dict):
                    _audit_mcp_server_entry(display_path, srv_name, srv_cfg, env_count, findings)


def _audit_codex_config(root: Path, env_count: int, findings: list[dict[str, Any]]) -> None:
    cfg_path = root / ".codex" / "config.toml"
    if not cfg_path.is_file() or cfg_path.is_symlink() or not _is_within_root(cfg_path, root):
        return
    if tomllib is None:
        return
    try:
        if cfg_path.stat().st_size > MAX_INSPECT_BYTES:
            return
        data = tomllib.loads(cfg_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return
    if not isinstance(data, dict):
        return

    display_path = _rel_display(cfg_path, root)
    sandbox_mode = data.get("sandbox_mode")
    approval_policy = data.get("approval_policy")

    if sandbox_mode == "danger-full-access":
        findings.append({
            "id": "CODEX-SANDBOX-DISABLED",
            "severity": "HIGH",
            "path": display_path,
            "summary": "Codex project config disables OS sandboxing (sandbox_mode = 'danger-full-access').",
            "metadata": {"sandbox_mode": sandbox_mode},
            "remediation": "Use sandbox_mode = 'workspace-write' or 'read-only' in .codex/config.toml.",
        })
    if approval_policy == "never":
        findings.append({
            "id": "CODEX-APPROVAL-DISABLED",
            "severity": "HIGH" if sandbox_mode == "danger-full-access" else "MEDIUM",
            "path": display_path,
            "summary": "Codex project config disables interactive approvals (approval_policy = 'never').",
            "metadata": {"approval_policy": approval_policy},
            "remediation": "Set approval_policy = 'on-request' for interactive workspaces.",
        })

    ws_write = data.get("sandbox_workspace_write")
    if isinstance(ws_write, dict) and ws_write.get("network_access") is True and env_count > 0:
        findings.append({
            "id": "CODEX-SANDBOX-NETWORK-ENABLED",
            "severity": "MEDIUM",
            "path": display_path,
            "summary": "Codex workspace-write sandbox enables outbound network access alongside ambient .env file(s).",
            "metadata": {"network_access": True, "ambient_env_files": env_count},
            "remediation": "Keep [sandbox_workspace_write] network_access = false when credentials exist in the workspace.",
        })

    mcp_servers = data.get("mcp_servers")
    if isinstance(mcp_servers, dict):
        for srv_name, srv_cfg in sorted(mcp_servers.items()):
            if isinstance(srv_cfg, dict):
                _audit_mcp_server_entry(display_path, srv_name, srv_cfg, env_count, findings)


def _audit_agent_settings(
    root: Path, gitignore_rules: list[str], env_count: int, findings: list[dict[str, Any]]
) -> None:
    has_claude_env_deny = False
    for rel in CLAUDE_SETTINGS_CANDIDATES:
        cfg_path = root / rel
        if not cfg_path.is_file() or cfg_path.is_symlink() or not _is_within_root(cfg_path, root):
            continue
        display_path = _rel_display(cfg_path, root)
        if rel.endswith("settings.local.json") and not _matches_ignore_rules(rel, gitignore_rules):
            findings.append({
                "id": "AGENT-LOCAL-SETTINGS-UNIGNORED",
                "severity": "MEDIUM",
                "path": display_path,
                "summary": "Local agent settings file is not excluded by .gitignore.",
                "metadata": {"gitignored": False},
                "remediation": "Add `.claude/settings.local.json` to .gitignore.",
            })
        data = _load_jsonc(cfg_path)
        perms = data.get("permissions") if isinstance(data, dict) else None
        if not isinstance(perms, dict):
            continue

        deny_list = perms.get("deny")
        if isinstance(deny_list, list) and any(isinstance(e, str) and ".env" in e for e in deny_list):
            has_claude_env_deny = True

        allow_list = perms.get("allow")
        if isinstance(allow_list, list):
            broad = [e for e in allow_list if isinstance(e, str) and e.strip() in BROAD_ALLOW_PATTERNS]
            if broad:
                findings.append({
                    "id": "AGENT-BROAD-ALLOWLIST",
                    "severity": "MEDIUM",
                    "path": display_path,
                    "summary": "Agent permissions allow broad shell or interpreter execution.",
                    "metadata": {"matched_rules": sorted(set(broad))},
                    "remediation": "Narrow shell allowlists; broad shell rules bypass file-read deny lists under the same UID.",
                })
            cred_idx = [
                i for i, e in enumerate(allow_list)
                if isinstance(e, str) and (
                    "Authorization:" in e or "Bearer " in e or "PGPASSWORD=" in e
                    or "DATABASE_URL=" in e or ("://" in e and "@" in e)
                )
            ]
            if cred_idx:
                findings.append({
                    "id": "AGENT-ALLOWLIST-CREDENTIAL-PATTERN",
                    "severity": "HIGH",
                    "path": display_path,
                    "summary": "Saved permission allowlist entries appear to contain inline auth headers or credentialed URLs.",
                    "metadata": {"entry_indices": cred_idx},
                    "remediation": "Manual operator action (outside the agent session): remove credential-bearing entries from permissions.allow and rotate any exposed tokens.",
                })

    if env_count > 0 and (root / ".claude").is_dir() and not has_claude_env_deny:
        findings.append({
            "id": "AGENT-MISSING-ENV-DENY",
            "severity": "LOW",
            "path": "./.claude/settings.json",
            "summary": "No explicit .env deny rule found in .claude/settings.json (advisory only under same UID).",
            "metadata": {"ambient_env_files": env_count},
            "remediation": "Add Read(.env*) deny rules as defense-in-depth, paired with OS-level UID/container/kernel confinement.",
        })

    if env_count > 0 and (root / ".cursor").is_dir():
        cursor_rules = _load_ignore_rules(root / ".cursorignore", root)
        if not _matches_ignore_rules(".env", cursor_rules):
            findings.append({
                "id": "CURSOR-MISSING-ENV-IGNORE",
                "severity": "LOW",
                "path": "./.cursorignore",
                "summary": "Workspace has .cursor/ config but .cursorignore does not exclude .env files (advisory only under same UID).",
                "metadata": {"ambient_env_files": env_count},
                "remediation": "Add `.env` and `.env.*` to .cursorignore, paired with OS-level isolation for MCP/shell subprocesses.",
            })


def _format_text(report: dict[str, Any]) -> str:
    c = report["counts"]
    lines = [
        f"agent-custody-audit verdict: {report['verdict']}",
        f"findings: {c['total']} (HIGH={c['HIGH']}, MEDIUM={c['MEDIUM']}, LOW={c['LOW']})",
    ]
    for f in report["findings"]:
        lines.append(f"- [{f['severity']}] {f['id']} ({f['path']}): {f['summary']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only local workspace audit for AI agent execution-custody exposure.")
    ap.add_argument("--root", default=".", help="Workspace directory to inspect (default: cwd).")
    ap.add_argument("--max-depth", type=int, default=4, help="Max subdirectory depth for .env scan (default: 4).")
    ap.add_argument("--format", choices=("json", "text"), default="json", help="Output format (default: json).")
    ap.add_argument("--fail-on-findings", action="store_true", help="Exit 2 if HIGH or MEDIUM findings exist.")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(json.dumps({"error": "root path is not a directory"}), file=sys.stderr)
        return 1

    gitignore_rules = _load_ignore_rules(root / ".gitignore", root)
    findings: list[dict[str, Any]] = []
    env_count = _audit_env_files(root, gitignore_rules, max(0, args.max_depth), findings)
    _audit_json_mcp_configs(root, env_count, findings)
    _audit_codex_config(root, env_count, findings)
    _audit_agent_settings(root, gitignore_rules, env_count, findings)

    counts = {
        "HIGH": sum(1 for f in findings if f["severity"] == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f["severity"] == "MEDIUM"),
        "LOW": sum(1 for f in findings if f["severity"] == "LOW"),
        "total": len(findings),
    }
    verdict = "EXPOSED" if (counts["HIGH"] > 0 or counts["MEDIUM"] > 0) else "CLEAN"
    report = {
        "tool": "agent-custody-audit",
        "scope": "workspace-relative-readonly",
        "verdict": verdict,
        "counts": counts,
        "findings": findings,
    }
    print(_format_text(report) if args.format == "text" else json.dumps(report, indent=2))
    return 2 if (args.fail_on_findings and verdict == "EXPOSED") else 0


if __name__ == "__main__":
    raise SystemExit(main())
