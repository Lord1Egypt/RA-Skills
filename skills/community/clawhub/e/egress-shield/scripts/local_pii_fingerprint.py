"""In-memory local PII & secret fingerprint collector (never echoes raw secrets)."""

from __future__ import annotations

import math
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.path_mask import mask_email, mask_path, mask_secret

DEFAULT_ENV_FILES: Tuple[str, ...] = (
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".env.staging",
    ".env.secret",
)

SENSITIVE_KEY_NAME_RE = re.compile(
    r"(?i)(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|DATABASE_URL|DB_URL|DSN|"
    r"CREDENTIAL|PRIVATE|AUTH|COOKIE|WEBHOOK|ACCESS_ID|SESSION)"
)

PLACEHOLDER_VALUES = {
    "",
    "none",
    "null",
    "true",
    "false",
    "changeme",
    "change_me",
    "replace_me",
    "placeholder",
    "example",
    "dummy",
    "test",
    "testing",
    "localhost",
    "127.0.0.1",
    "your_api_key",
    "your_api_key_here",
    "your-api-key",
    "your-api-key-here",
    "sk-your-key-here",
    "xxx",
    "xxxx",
    "todo",
}

# 28 high-precision cloud / AI / VCS / database secret patterns
SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("anthropic_api_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("openai_proj_key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{20,}\b")),
    ("openai_svcacct_key", re.compile(r"\bsk-svcacct-[A-Za-z0-9_-]{20,}\b")),
    ("openai_legacy_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("aws_access_key_id", re.compile(r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA)[0-9A-Z]{16}\b")),
    ("github_classic_pat", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("github_fine_grained_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("github_oauth_token", re.compile(r"\bgho_[A-Za-z0-9]{20,}\b")),
    ("github_user_token", re.compile(r"\bghu_[A-Za-z0-9]{20,}\b")),
    ("github_server_token", re.compile(r"\bghs_[A-Za-z0-9]{20,}\b")),
    ("gitlab_pat", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    (
        "slack_webhook",
        re.compile(r"hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{16,}"),
    ),
    ("google_api_key", re.compile(r"\bAIzaSy[0-9A-Za-z_-]{25,}\b")),
    ("stripe_live_key", re.compile(r"\b(?:sk|rk)_live_[0-9a-zA-Z]{20,}\b")),
    ("huggingface_token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("npm_token", re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b")),
    ("pypi_token", re.compile(r"\bpypi-[A-Za-z0-9_-]{24,}\b")),
    ("sendgrid_api_key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{20,}\b")),
    ("twilio_api_key", re.compile(r"\bSK[0-9a-fA-F]{32}\b")),
    (
        "discord_bot_token",
        re.compile(r"\b[MN][A-Za-z0-9]{23,25}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,}\b"),
    ),
    ("databricks_token", re.compile(r"\bdapi[0-9a-f]{32}\b")),
    ("digitalocean_token", re.compile(r"\bdop_v1_[a-f0-9]{32,}\b")),
    ("linear_api_key", re.compile(r"\blin_api_[A-Za-z0-9]{20,}\b")),
    ("vercel_token", re.compile(r"\bvercel_[A-Za-z0-9_-]{20,}\b")),
    (
        "private_key_pem",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    ),
    (
        "database_url_creds",
        re.compile(
            r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s/@]+:[^@\s/]+@[^\s\"'`]+"
        ),
    ),
]

# Candidate token extractor for Shannon entropy scanning
ENTROPY_TOKEN_RE = re.compile(r"[A-Za-z0-9+/=_-]{20,}")
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
SAFE_HEX_SHA_RE = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")


def shannon_entropy(s: str) -> float:
    """Compute Shannon entropy (bits per character) of a string."""
    if not s:
        return 0.0
    length = len(s)
    counts = Counter(s)
    entropy = 0.0
    for count in counts.values():
        p = count / length
        entropy -= p * math.log2(p)
    return entropy


def is_high_entropy_secret(
    token: str,
    min_length: int = 20,
    threshold: float = 4.30,
) -> bool:
    """Return True if token looks like a high-entropy secret (>= threshold bits/char)."""
    if not token or len(token) < min_length:
        return False
    if UUID_RE.match(token):
        return False
    if SAFE_HEX_SHA_RE.match(token):
        # Pure lowercase git SHA-1 / SHA-256 hashes have entropy <= 4.0 anyway, guard explicitly
        return False
    # Require mixed character classes (digits + letters) to avoid long camelCase prose identifiers
    has_digit = any(ch.isdigit() for ch in token)
    has_alpha = any(ch.isalpha() for ch in token)
    if not (has_digit and has_alpha):
        return False
    return shannon_entropy(token) >= threshold


def detect_secret_patterns(text: str) -> List[Dict[str, str]]:
    """Scan text against the 28 known cloud/AI/Git secret patterns; return masked hits only."""
    hits: List[Dict[str, str]] = []
    seen_spans: List[Tuple[int, int]] = []
    if not text:
        return hits

    for pattern_name, regex in SECRET_PATTERNS:
        for match in regex.finditer(text):
            span = match.span()
            # Avoid duplicate nested match (e.g. sk-ant-... also matching generic sk-...)
            if any(s <= span[0] and span[1] <= e for s, e in seen_spans):
                continue
            seen_spans.append(span)
            raw_val = match.group(0)
            hits.append(
                {
                    "type": "secret_pattern",
                    "rule": pattern_name,
                    "masked": mask_secret(raw_val),
                }
            )
    return hits


def detect_high_entropy_tokens(
    candidates: Iterable[str],
    min_length: int = 20,
    threshold: float = 4.30,
) -> List[Dict[str, object]]:
    """Scan extracted parameter/token values for high-entropy secrets; return masked hits."""
    hits: List[Dict[str, object]] = []
    seen_masked: set[str] = set()
    for cand in candidates:
        if not cand:
            continue
        for match in ENTROPY_TOKEN_RE.finditer(cand):
            tok = match.group(0)
            if is_high_entropy_secret(tok, min_length=min_length, threshold=threshold):
                masked = mask_secret(tok)
                if masked in seen_masked:
                    continue
                seen_masked.add(masked)
                hits.append(
                    {
                        "type": "high_entropy_secret",
                        "rule": "shannon_entropy",
                        "entropy": round(shannon_entropy(tok), 2),
                        "length": len(tok),
                        "masked": masked,
                    }
                )
    return hits


def read_git_user_email(cwd: Optional[Path] = None) -> Optional[str]:
    """Read local `git config user.email` safely; return None if unavailable."""
    try:
        proc = subprocess.run(
            ["git", "config", "--get", "user.email"],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=1.0,
            check=False,
        )
        if proc.returncode == 0:
            email = proc.stdout.strip()
            if "@" in email and len(email) >= 5:
                return email
    except Exception:
        pass
    return None


def _is_placeholder_value(val: str) -> bool:
    low = val.strip().lower()
    if len(low) < 6:
        return True
    if low in PLACEHOLDER_VALUES:
        return True
    if low.startswith("your_") or low.startswith("your-") or low.endswith("_here"):
        return True
    if low.startswith("<") and low.endswith(">"):
        return True
    if low.startswith("${") and low.endswith("}"):
        return True
    if len(set(low)) <= 2:
        return True
    return False


def parse_env_file(env_path: Path) -> Dict[str, str]:
    """Parse sensitive key/value pairs from a .env file using UTF-8 with error replacement."""
    secrets: Dict[str, str] = {}
    if not env_path.is_file():
        return secrets
    try:
        raw_text = env_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return secrets

    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export "):].strip()
        if "=" not in stripped:
            continue
        key, val = stripped.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        # Strip surrounding matching quotes
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        else:
            # Remove inline comment preceded by whitespace
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()

        if _is_placeholder_value(val):
            continue

        if (
            SENSITIVE_KEY_NAME_RE.search(key)
            or detect_secret_patterns(val)
            or is_high_entropy_secret(val)
        ):
            secrets[key] = val
    return secrets


@dataclass
class LocalPIIFingerprint:
    """In-memory protected local PII & secret vault (all exports are strictly masked)."""

    emails: List[str] = field(default_factory=list)
    env_secrets: Dict[str, str] = field(default_factory=dict)
    env_sources: List[str] = field(default_factory=list)

    def to_masked_summary(self, full_path: bool = False) -> Dict[str, object]:
        """Return privacy-safe masked representation suitable for terminal/JSON logs."""
        return {
            "emails": [mask_email(e) for e in self.emails],
            "env_secret_keys": sorted(self.env_secrets.keys()),
            "env_secrets_masked": {
                k: mask_secret(v) for k, v in sorted(self.env_secrets.items())
            },
            "env_sources": [mask_path(p, full_path=full_path) for p in self.env_sources],
            "protected_count": len(self.emails) + len(self.env_secrets),
        }

    def match_text(
        self,
        text: str,
        extra_entropy_candidates: Optional[Iterable[str]] = None,
    ) -> List[Dict[str, object]]:
        """Check text for protected local emails, .env values, regex secrets, and high-entropy keys."""
        hits: List[Dict[str, object]] = []
        if not text:
            return hits

        lower_text = text.lower()
        for email in self.emails:
            if email and email.lower() in lower_text:
                hits.append(
                    {
                        "type": "local_email",
                        "rule": "git_user_email",
                        "masked": mask_email(email),
                    }
                )

        matched_secret_vals: set[str] = set()
        for key, val in self.env_secrets.items():
            if val and val in text:
                matched_secret_vals.add(val)
                hits.append(
                    {
                        "type": "local_env_secret",
                        "rule": f"env:{key}",
                        "masked": mask_secret(val),
                    }
                )

        # Pattern-based secrets
        pattern_hits = detect_secret_patterns(text)
        already_masked = {str(h["masked"]) for h in hits}
        for ph in pattern_hits:
            if ph["masked"] not in already_masked:
                hits.append(ph)
                already_masked.add(ph["masked"])

        # High-entropy tokens on targeted candidates (URL params, headers, CLI args)
        if extra_entropy_candidates is not None:
            for eh in detect_high_entropy_tokens(extra_entropy_candidates):
                if str(eh["masked"]) not in already_masked:
                    hits.append(eh)
                    already_masked.add(str(eh["masked"]))

        return hits


def collect_local_fingerprint(
    cwd: Optional[Path] = None,
    extra_emails: Optional[Sequence[str]] = None,
    extra_env_secrets: Optional[Dict[str, str]] = None,
    include_git_email: bool = True,
    scan_env_files: bool = True,
    env_filenames: Sequence[str] = DEFAULT_ENV_FILES,
) -> LocalPIIFingerprint:
    """Collect local protected emails & .env secret values in memory only."""
    base_dir = Path(cwd) if cwd else Path.cwd()
    emails: List[str] = []
    seen_emails: set[str] = set()

    if include_git_email:
        git_email = read_git_user_email(base_dir)
        if git_email and git_email.lower() not in seen_emails:
            emails.append(git_email)
            seen_emails.add(git_email.lower())

    if extra_emails:
        for e in extra_emails:
            e_clean = (e or "").strip()
            if e_clean and "@" in e_clean and e_clean.lower() not in seen_emails:
                emails.append(e_clean)
                seen_emails.add(e_clean.lower())

    env_secrets: Dict[str, str] = {}
    env_sources: List[str] = []

    if scan_env_files:
        for name in env_filenames:
            candidate = base_dir / name
            if candidate.is_file():
                parsed = parse_env_file(candidate)
                if parsed:
                    env_secrets.update(parsed)
                    env_sources.append(str(candidate))

    if extra_env_secrets:
        for k, v in extra_env_secrets.items():
            if k and v and not _is_placeholder_value(v):
                env_secrets[k] = v

    return LocalPIIFingerprint(
        emails=emails,
        env_secrets=env_secrets,
        env_sources=env_sources,
    )
