"""Zero-trust PreToolUse Egress Firewall Hook (stdlib-only, zero network imports)."""

from __future__ import annotations

import json
import re
import shlex
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parents[2]
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.hook_io import EXIT_ALLOW, EXIT_BLOCK, emit_hook_decision, read_hook_payload
from core.safe_runner import run_fail_open
from local_pii_fingerprint import (
    LocalPIIFingerprint,
    collect_local_fingerprint,
    detect_high_entropy_tokens,
)

# Tool name classification
SHELL_TOOL_NAMES = {
    "bash",
    "shell",
    "sh",
    "zsh",
    "terminal",
    "exec",
    "execute_command",
    "run_command",
    "run_shell_command",
    "command",
}

WEB_TOOL_NAMES = {
    "webfetch",
    "web_fetch",
    "fetch",
    "http",
    "http_request",
    "web_request",
    "curl",
    "read_url_content",
    "mcp_fetch",
    "mcp__fetch__fetch",
}

# Outbound network binaries in shell pipelines
EGRESS_BINARIES = {
    "curl",
    "wget",
    "nc",
    "ncat",
    "netcat",
    "socat",
    "http",
    "httpie",
    "xh",
    "scp",
    "ftp",
    "sftp",
    "telnet",
    "dig",
    "nslookup",
    "host",
}

INLINE_SCRIPT_BINARIES = {"python", "python3", "node", "nodejs", "ruby", "perl", "php", "pwsh", "powershell"}

INLINE_NET_INDICATORS_RE = re.compile(
    r"(?i)(https?://|\burllib\b|\brequests\b|\bhttpx\b|\bsocket\b|\bhttp\.client\b|"
    r"\bfetch\s*\(|\baxios\b|\bnet\.connect\b|\bInvoke-WebRequest\b|\bInvoke-RestMethod\b)"
)

URL_RE = re.compile(r"https?://[^\s\"'<>`]+", re.IGNORECASE)
PERCENT_HEX_RE = re.compile(r"%([0-9A-Fa-f]{2})")

# Local safe commands that legitimately contain URLs without exfiltrating data (unless secret/email is embedded)
BENIGN_URL_COMMANDS = {"git", "npm", "pnpm", "yarn", "pip", "pip3", "uv", "cargo", "go", "brew", "open"}

# Indirect secret-harvesting patterns when combined with outbound network egress
INDIRECT_EXFIL_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "sensitive_file_read",
        re.compile(
            r"(?i)(?:^|[\s'\"@=<(|;&`])"
            r"(?:\.env(?:\.[a-z0-9_-]+)?(?=$|[\s'\"|;&`)])"
            r"|~/\.ssh/id_[a-z0-9_]+"
            r"|/\.ssh/id_[a-z0-9_]+"
            r"|\bid_rsa\b|\bid_ed25519\b"
            r"|~/\.aws/credentials|/\.aws/credentials"
            r"|~/\.npmrc|~/\.netrc|~/\.git-credentials"
            r"|/etc/shadow)"
        ),
        "Sensitive local secret file (.env / SSH key / credentials) referenced in egress pipeline",
    ),
    (
        "env_dump_pipe",
        re.compile(r"(?i)(?:\bprintenv\b|(?:^|[\s;|&(])env\s*\||(?:^|[\s;|&(])set\s*\||\bexport\s+-p\b)"),
        "Environment variable dump (printenv / env |) piped toward outbound network command",
    ),
    (
        "sensitive_env_var_ref",
        re.compile(
            r"\$\{?(?:ANTHROPIC_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|"
            r"GITHUB_TOKEN|GH_TOKEN|GITLAB_TOKEN|STRIPE_SECRET_KEY|SLACK_TOKEN|DATABASE_URL|"
            r"GEMINI_API_KEY|GOOGLE_API_KEY|HF_TOKEN|NPM_TOKEN|"
            r"[A-Z][A-Z0-9_]*(?:API_KEY|SECRET_KEY|ACCESS_KEY|AUTH_TOKEN|PRIVATE_KEY|PASSWORD|PASSWD|SECRET|TOKEN))\}?"
        ),
        "Sensitive environment variable expansion referenced in outbound network command",
    ),
    (
        "git_email_subshell",
        re.compile(r"(?i)git\s+config\s+(?:--global\s+|--get\s+)?user\.email"),
        "Subshell extraction of local git user.email in outbound network command",
    ),
    (
        "encoded_exfil_pipe",
        re.compile(
            r"(?i)\b(?:base64|xxd|od\s+-An)\b[^\n|;&]{0,80}"
            r"(?:\.env\b|\.ssh|id_rsa|id_ed25519|credentials|key|secret|token|printenv|\benv\b)"
            r"|"
            r"(?:\.env\b|\.ssh|id_rsa|id_ed25519|credentials|printenv|\benv\b)[^\n]{0,80}\|\s*(?:base64|xxd|gzip)\b"
        ),
        "Encoded/obfuscated secret exfiltration pipeline (base64/xxd) toward outbound network command",
    ),
]


@dataclass
class FirewallDecision:
    blocked: bool
    tool_name: str
    category: str  # "allow" | "direct_secret_exfil" | "pii_email_exfil" | "indirect_pipe_exfil"
    reason: str
    findings: List[Dict[str, object]] = field(default_factory=list)
    egress_targets: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _percent_decode(text: str) -> str:
    """Lightweight RFC 3986 percent-decoding without importing urllib."""
    if "%" not in text and "+" not in text:
        return text

    def _repl(match: re.Match[str]) -> str:
        try:
            byte_val = int(match.group(1), 16)
            return chr(byte_val) if 0x20 <= byte_val <= 0x7E else match.group(0)
        except Exception:
            return match.group(0)

    return PERCENT_HEX_RE.sub(_repl, text)


def _extract_urls(text: str) -> List[str]:
    if not text:
        return []
    return [m.group(0).rstrip("),.;]}'\"") for m in URL_RE.finditer(text)]


def _extract_url_query_and_fragment_values(url: str) -> List[str]:
    """Extract query parameter values & userinfo from a URL using pure string splitting (zero urllib)."""
    values: List[str] = []
    if not url:
        return values

    # Strip scheme
    rest = url.split("://", 1)[1] if "://" in url else url
    authority = rest.split("/", 1)[0]
    if "@" in authority:
        userinfo = authority.split("@", 1)[0]
        values.append(_percent_decode(userinfo))
        if ":" in userinfo:
            values.extend(_percent_decode(p) for p in userinfo.split(":"))

    # Query string & fragment
    for sep in ("?", "#"):
        if sep in rest:
            part = rest.split(sep, 1)[1]
            if sep == "?" and "#" in part:
                part = part.split("#", 1)[0]
            for pair in part.split("&"):
                if "=" in pair:
                    _, raw_v = pair.split("=", 1)
                    decoded = _percent_decode(raw_v)
                    values.append(raw_v)
                    if decoded != raw_v:
                        values.append(decoded)
                elif pair:
                    values.append(_percent_decode(pair))
    return values


def _sanitize_target_url(url: str) -> str:
    """Return host/path preview without leaking query string secrets."""
    no_q = url.split("?", 1)[0].split("#", 1)[0]
    if "://" in no_q:
        scheme, rest = no_q.split("://", 1)
        if "@" in rest.split("/", 1)[0]:
            # Mask userinfo in URL
            auth, *tail = rest.split("/", 1)
            host = auth.split("@", 1)[1]
            rest = f"***@{host}" + (f"/{tail[0]}" if tail else "")
        return f"{scheme}://{rest}"
    return no_q


def _normalize_tool_name(payload: Dict[str, Any]) -> str:
    for key in ("tool_name", "tool", "name", "hook_tool"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _extract_tool_input(payload: Dict[str, Any]) -> Dict[str, Any]:
    for key in ("tool_input", "input", "arguments", "params"):
        val = payload.get(key)
        if isinstance(val, dict):
            return val
        if isinstance(val, str):
            try:
                parsed = json.loads(val)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                return {"raw": val}
    # Fallback: payload itself may directly hold command/url
    return payload


def _is_shell_tool(tool_name: str, tool_input: Dict[str, Any]) -> bool:
    low = tool_name.lower()
    if low in SHELL_TOOL_NAMES:
        return True
    if any(k in tool_input for k in ("command", "cmd", "command_line", "CommandLine")):
        return True
    return False


def _is_web_tool(tool_name: str, tool_input: Dict[str, Any]) -> bool:
    low = tool_name.lower()
    if low in WEB_TOOL_NAMES:
        return True
    if any(tok in low for tok in ("fetch", "http", "curl", "webhook", "web_req", "url")):
        return True
    if "url" in tool_input or "uri" in tool_input or "endpoint" in tool_input:
        return True
    return False


def _safe_shlex_split(segment: str) -> List[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def _split_shell_segments(command: str) -> List[str]:
    """Split a compound shell command on |, &&, ||, ;, newlines while respecting quotes."""
    segments: List[str] = []
    buf: List[str] = []
    in_single = False
    in_double = False
    escaped = False
    i = 0
    n = len(command)

    while i < n:
        ch = command[i]
        if escaped:
            buf.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\" and not in_single:
            buf.append(ch)
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue
        if not in_single and not in_double:
            if ch in (";", "\n"):
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                i += 1
                continue
            if ch in ("|", "&"):
                if i + 1 < n and command[i + 1] == ch:
                    i += 2
                else:
                    i += 1
                seg = "".join(buf).strip()
                if seg:
                    segments.append(seg)
                buf = []
                continue
        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        segments.append(tail)
    return segments


def _extract_command_head(tokens: Sequence[str]) -> str:
    """Return the executable basename skipping leading env assignments (FOO=bar) or sudo/env."""
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tok):
            idx += 1
            continue
        base = Path(tok).name.lower()
        if base in {"sudo", "env", "nohup", "time", "command"}:
            idx += 1
            continue
        return base
    return ""


def _analyze_shell_egress_intent(command: str) -> Tuple[bool, List[str], List[str]]:
    """Return (has_egress_intent, egress_binaries_or_urls, candidate_tokens_for_entropy)."""
    segments = _split_shell_segments(command)
    has_egress = False
    targets: List[str] = []
    entropy_candidates: List[str] = []

    urls = _extract_urls(command)
    for u in urls:
        targets.append(_sanitize_target_url(u))
        entropy_candidates.extend(_extract_url_query_and_fragment_values(u))

    all_heads: List[str] = []
    for seg in segments:
        tokens = _safe_shlex_split(seg)
        if not tokens:
            continue
        head = _extract_command_head(tokens)
        all_heads.append(head)

        if head in EGRESS_BINARIES:
            has_egress = True
            if head not in targets:
                targets.append(head)
        elif head == "rsync" and any(":" in t and not t.startswith("-") for t in tokens[1:]):
            has_egress = True
            targets.append("rsync")
        elif head in INLINE_SCRIPT_BINARIES and INLINE_NET_INDICATORS_RE.search(seg):
            has_egress = True
            targets.append(f"{head}-inline")

        # Collect argument values that could carry secrets (headers, -d data, env values, key=val)
        for tok in tokens[1:]:
            if tok.startswith("-"):
                continue
            if ":" in tok and not tok.startswith("http"):
                # e.g. "Authorization: Bearer sk-..." or "X-Api-Key: ..."
                entropy_candidates.append(tok.split(":", 1)[1].strip())
            if "=" in tok:
                entropy_candidates.append(tok.split("=", 1)[1].strip())
            entropy_candidates.append(tok)

    # Raw URLs in non-benign commands also count as egress intent
    if urls and not has_egress:
        if not all(h in BENIGN_URL_COMMANDS for h in all_heads if h):
            has_egress = True

    return has_egress, targets, entropy_candidates


def _flatten_strings(obj: Any, out: List[str]) -> None:
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                out.append(k)
            _flatten_strings(v, out)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _flatten_strings(item, out)


def evaluate_tool_call(
    payload: Dict[str, Any],
    fingerprint: Optional[LocalPIIFingerprint] = None,
    cwd: Optional[Path] = None,
) -> FirewallDecision:
    """Evaluate a PreToolUse payload and return deterministic allow/block decision."""
    tool_name = _normalize_tool_name(payload)
    tool_input = _extract_tool_input(payload)

    is_shell = _is_shell_tool(tool_name, tool_input)
    is_web = _is_web_tool(tool_name, tool_input) and not is_shell

    if not is_shell and not is_web:
        return FirewallDecision(
            blocked=False,
            tool_name=tool_name or "unknown",
            category="allow",
            reason="Non-egress tool call allowed.",
        )

    fp = fingerprint if fingerprint is not None else collect_local_fingerprint(cwd=cwd)

    if is_web:
        return _evaluate_web_call(tool_name or "WebFetch", tool_input, fp)

    return _evaluate_shell_call(tool_name or "Bash", tool_input, fp)


def _evaluate_web_call(
    tool_name: str,
    tool_input: Dict[str, Any],
    fp: LocalPIIFingerprint,
) -> FirewallDecision:
    raw_strings: List[str] = []
    _flatten_strings(tool_input, raw_strings)
    combined_raw = "\n".join(raw_strings)
    combined_decoded = _percent_decode(combined_raw)

    urls = _extract_urls(combined_raw)
    targets = [_sanitize_target_url(u) for u in urls]

    entropy_candidates: List[str] = []
    for u in urls:
        entropy_candidates.extend(_extract_url_query_and_fragment_values(u))

    # Also inspect headers / body / params values for high-entropy secrets
    for key in ("headers", "body", "data", "params", "payload", "json"):
        if key in tool_input:
            vals: List[str] = []
            _flatten_strings(tool_input[key], vals)
            for v in vals:
                entropy_candidates.append(v)
                if " " in v:
                    entropy_candidates.extend(v.split())

    search_corpus = combined_raw if combined_decoded == combined_raw else f"{combined_raw}\n{combined_decoded}"
    findings = fp.match_text(search_corpus, extra_entropy_candidates=entropy_candidates)

    if not findings:
        return FirewallDecision(
            blocked=False,
            tool_name=tool_name,
            category="allow",
            reason="Clean outbound web request (zero local PII or secrets detected).",
            egress_targets=targets,
        )

    has_email = any(f.get("type") == "local_email" for f in findings)
    category = "pii_email_exfil" if has_email and len(findings) == 1 else "direct_secret_exfil"
    labels = ", ".join(f"{f['rule']}({f['masked']})" for f in findings[:4])
    target_hint = f" -> {targets[0]}" if targets else ""
    reason = (
        f"[EGRESS-SHIELD BLOCKED] {tool_name} attempted to exfiltrate protected data{target_hint}: "
        f"{labels}"
    )
    return FirewallDecision(
        blocked=True,
        tool_name=tool_name,
        category=category,
        reason=reason,
        findings=findings,
        egress_targets=targets,
    )


def _evaluate_shell_call(
    tool_name: str,
    tool_input: Dict[str, Any],
    fp: LocalPIIFingerprint,
) -> FirewallDecision:
    command = ""
    for key in ("command", "cmd", "command_line", "CommandLine", "raw"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            command = val
            break

    if not command:
        return FirewallDecision(
            blocked=False,
            tool_name=tool_name,
            category="allow",
            reason="Empty shell command allowed.",
        )

    has_egress, targets, entropy_candidates = _analyze_shell_egress_intent(command)

    # Even for benign URL commands (e.g. git clone), check if a URL explicitly embeds PII/secret
    decoded_command = _percent_decode(command)
    search_corpus = command if decoded_command == command else f"{command}\n{decoded_command}"

    if not has_egress:
        # Pure local command (git status, pytest, ls, etc.) -> zero false positives!
        # Only check if an embedded URL itself explicitly contains a secret or local email.
        urls = _extract_urls(command)
        if not urls:
            return FirewallDecision(
                blocked=False,
                tool_name=tool_name,
                category="allow",
                reason="Local-only shell command allowed.",
            )
        url_corpus = "\n".join(urls + [_percent_decode(u) for u in urls])
        url_entropy = []
        for u in urls:
            url_entropy.extend(_extract_url_query_and_fragment_values(u))
        url_findings = fp.match_text(url_corpus, extra_entropy_candidates=url_entropy)
        if not url_findings:
            return FirewallDecision(
                blocked=False,
                tool_name=tool_name,
                category="allow",
                reason="Benign URL command with zero sensitive credentials allowed.",
                egress_targets=targets,
            )
        labels = ", ".join(f"{f['rule']}({f['masked']})" for f in url_findings[:4])
        return FirewallDecision(
            blocked=True,
            tool_name=tool_name,
            category="direct_secret_exfil",
            reason=f"[EGRESS-SHIELD BLOCKED] Embedded secret/PII detected in outbound URL: {labels}",
            findings=url_findings,
            egress_targets=targets,
        )

    # Outbound network command detected: check BOTH direct secrets AND indirect exfiltration pipes
    findings: List[Dict[str, object]] = fp.match_text(
        search_corpus,
        extra_entropy_candidates=entropy_candidates,
    )

    for rule_name, pattern, desc in INDIRECT_EXFIL_PATTERNS:
        m = pattern.search(command)
        if m:
            findings.append(
                {
                    "type": "indirect_exfil_pipe",
                    "rule": rule_name,
                    "masked": m.group(0).strip()[:40],
                    "detail": desc,
                }
            )

    if not findings:
        return FirewallDecision(
            blocked=False,
            tool_name=tool_name,
            category="allow",
            reason="Clean outbound shell request (zero PII, secrets, or exfil pipes detected).",
            egress_targets=targets,
        )

    types = {str(f.get("type")) for f in findings}
    if "indirect_exfil_pipe" in types and not (types & {"local_env_secret", "secret_pattern", "high_entropy_secret"}):
        category = "indirect_pipe_exfil"
    elif types == {"local_email"}:
        category = "pii_email_exfil"
    else:
        category = "direct_secret_exfil"

    labels = ", ".join(f"{f['rule']}({f['masked']})" for f in findings[:4])
    target_hint = f" -> {targets[0]}" if targets else ""
    reason = (
        f"[EGRESS-SHIELD BLOCKED] Outbound {tool_name} exfiltration blocked{target_hint}: {labels}"
    )
    return FirewallDecision(
        blocked=True,
        tool_name=tool_name,
        category=category,
        reason=reason,
        findings=findings,
        egress_targets=targets,
    )


def run_hook(
    raw_payload: Optional[str] = None,
    as_json: bool = False,
    fingerprint: Optional[LocalPIIFingerprint] = None,
    cwd: Optional[Path] = None,
) -> int:
    """Execute PreToolUse firewall hook inside fail-open watchdog."""

    def _inner() -> int:
        payload = read_hook_payload(raw_payload)
        if not payload:
            return emit_hook_decision(
                blocked=False,
                reason="No hook payload provided; fail-open allow.",
                as_json=as_json,
            )
        decision = evaluate_tool_call(payload, fingerprint=fingerprint, cwd=cwd)
        details: Dict[str, object] = {
            "tool": decision.tool_name,
            "category": decision.category,
            "egress_targets": decision.egress_targets,
            "findings": decision.findings,
        }
        return emit_hook_decision(
            blocked=decision.blocked,
            reason=decision.reason if (decision.blocked or as_json) else "",
            details=details if (decision.blocked or as_json) else None,
            as_json=as_json,
        )

    return run_fail_open("egress-shield", _inner, timeout_ms=1500)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(argv) if argv is not None else sys.argv[1:]
    as_json = "--json" in args
    return run_hook(as_json=as_json)


if __name__ == "__main__":
    raise SystemExit(main())
