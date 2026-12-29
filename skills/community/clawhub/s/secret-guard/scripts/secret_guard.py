#!/usr/bin/env python3
"""secret-guard: keep API keys, tokens and passwords out of agent memory files.

It finds secrets in text files, moves each one into the operating system's
secret store (macOS Keychain, Linux libsecret, 1Password, or an encrypted file)
and leaves a pointer such as

    [secret in Keychain: secret-guard/openai-key-1]

in the file. Nothing is lost: `secret_guard.py get --for-pipe openai-key-1` prints the
value again, on purpose.

Commands:
  scan    <paths...>            report findings (values masked); exit 1 if any
  redact  <paths...> [--apply]  dry run by default; --apply stores and rewrites
  get     <account>             print one stored value (needs --for-pipe off a terminal, --show on one)
  list                          accounts this tool stored (names only)
  delete  <account> --yes       remove one stored secret
  hook                          print or install a git pre-commit hook,
                                or run a one-shot sweep of a folder

Python 3.9+, standard library only. No network calls.
"""
from __future__ import annotations

import argparse
import base64
import bisect
import collections
import fnmatch
import getpass
import hashlib
import hmac
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zlib

VERSION = "0.1.4"
DEFAULT_SERVICE = "secret-guard"
IGNORE_MARK = "secret-guard:ignore"
IGNORE_NEXT_MARK = "secret-guard:ignore-next-line"
HOOK_MARK = "# secret-guard pre-commit hook v1"

EXIT_OK, EXIT_FOUND, EXIT_ERROR, EXIT_NOT_FOUND = 0, 1, 2, 3

# Matches a pointer this tool wrote, so a second run never touches it.
POINTER_RE = re.compile(
    r"\[secret in (?P<vault>[A-Za-z0-9 ._-]+): "
    r"(?P<service>[A-Za-z0-9._-]+)/(?P<account>[A-Za-z0-9._-]+)\]"
)

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", ".venv", "venv",
             "__pycache__", ".tox", ".mypy_cache", ".pytest_cache"}
MAX_FILE_BYTES = 2_000_000


class GuardError(Exception):
    """A problem the user can act on. Printed without a traceback."""


class VaultError(GuardError):
    pass


# --------------------------------------------------------------------------
# Detection helpers
# --------------------------------------------------------------------------

def shannon(s: str) -> float:
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in collections.Counter(s).values())


def diversity(s: str) -> int:
    """How many of lower / upper / digit / symbol the string uses."""
    return sum([
        any(c.islower() for c in s),
        any(c.isupper() for c in s),
        any(c.isdigit() for c in s),
        any(not c.isalnum() for c in s),
    ])


_PLACEHOLDER_SUBSTR = (
    "xxxx", "your", "example", "placeholder", "changeme", "change-me",
    "change_me", "replace", "dummy", "sample", "redacted", "insert", "<", ">",
    "{{", "${", "$(", "****", "...", "\u2026", "[secret in", "todo", "fixme",
    "1234567890", "0123456789", "abcdefghij", "fedcba98", "9876543210",
)
_PLACEHOLDER_EXACT = {
    "password", "passwd", "secret", "token", "apikey", "api_key", "api-key",
    "admin", "root", "test", "testing", "changeme", "letmein", "qwerty",
    "123456", "12345678", "undefined", "none", "null", "string",
    "password123", "yourpassword",
}
_UUID_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_HEX40_RE = re.compile(r"[0-9a-fA-F]{40}")
_CONST_RE = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+")          # KEY_PASSWORD: a constant's name
_WORD_RE = re.compile(r"[A-Z]?[a-z]+")                              # Incorrect: an ordinary word
_REF_RE = re.compile(r"(?:env|file|op|vault|secret|secrets|exec|ssm|keychain|ref|aws|gcp|azure)(?::|://)|"
                     r"os\.environ|process\.env|getenv|\bENV\[", re.I)             # a reference, not the value
_CAMEL_RE = re.compile(r"(?:[A-Z][a-z]+(?:[A-Z][a-z]+)+|[a-z]+(?:[A-Z][a-z]+)+)")      # SecretInput, serviceAccountFile
_PATHISH_RE = re.compile(r"[A-Za-z][A-Za-z._-]*(?:/[A-Za-z][A-Za-z._-]*)+")            # providers/openai/proxyKey
CODE_EXTS = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".map", ".css", ".json5")
MINIFIED_LINE = 400
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")


def strong_diversity(s: str) -> int:
    """Like diversity(), but - _ . # / : do not count as a symbol class (they join words)."""
    return sum([
        any(c.islower() for c in s),
        any(c.isupper() for c in s),
        any(c.isdigit() for c in s),
        any(not c.isalnum() and c not in "-_.#/:" for c in s),
    ])


def is_placeholder(value: str) -> bool:
    v = value.strip().lower()
    if v in _PLACEHOLDER_EXACT:
        return True
    if any(w in v for w in _PLACEHOLDER_SUBSTR):
        return True
    if re.search(r"(.)\1{7,}", v):
        return True
    body = re.sub(r"[^a-z0-9]", "", v)
    if body and len(set(body)) < 6:
        return True
    return False


# --------------------------------------------------------------------------
# Rules
# --------------------------------------------------------------------------

class Rule:
    def __init__(self, kind, label, pattern, group=0, min_entropy=2.8, check=None, flags=0):
        self.kind = kind
        self.label = label
        self.pattern = re.compile(pattern, flags)
        self.group = group
        self.min_entropy = min_entropy
        self.check = check

    def accept(self, value: str) -> bool:
        if is_placeholder(value):
            return False
        if shannon(value) < self.min_entropy:
            return False
        if self.check and not self.check(value):
            return False
        return True


def _pem_ok(value: str) -> bool:
    body = re.sub(r"-----[^-]+-----", "", value)
    body = re.sub(r"\\n|\s", "", body)
    return len(body) >= 40


def _bearer_ok(value: str) -> bool:
    return diversity(value) >= 2


def _discord_ok(value: str) -> bool:
    return any(c.isdigit() for c in value) and diversity(value) >= 2


def _url_pw_ok(value: str) -> bool:
    return diversity(value) >= 2


B = r"(?<![A-Za-z0-9_-])"   # not in the middle of a longer token

RULES = [
    Rule("private-key", "private key (PEM)",
         r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----[\s\S]{20,}?"
         r"-----END (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----",
         min_entropy=0.0, check=_pem_ok),
    Rule("anthropic-key", "Anthropic API key", B + r"sk-ant-[A-Za-z0-9_-]{20,}"),
    Rule("openai-key", "OpenAI API key",
         B + r"sk-(?:(?:proj|svcacct|admin)-[A-Za-z0-9_-]{30,}|[A-Za-z0-9]{32,})"),
    Rule("github-token", "GitHub token",
         r"(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})"),
    Rule("gitlab-token", "GitLab token", B + r"glpat-[A-Za-z0-9_-]{20,}"),
    Rule("slack-token", "Slack token",
         r"(?<![A-Za-z0-9])(?:xox[abeprs]-[A-Za-z0-9-]{10,}|xapp-\d-[A-Za-z0-9-]{20,})"),
    Rule("slack-webhook", "Slack webhook URL",
         r"https://hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{20,}"),
    Rule("aws-access-key", "AWS access key id",
         r"(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Z0-9])"),
    Rule("google-api-key", "Google API key", B + r"AIza[0-9A-Za-z_-]{35}(?![A-Za-z0-9_-])"),
    Rule("stripe-key", "Stripe live key", r"(?<![A-Za-z0-9_])(?:sk|rk)_live_[A-Za-z0-9]{20,}"),
    Rule("stripe-webhook", "Stripe webhook secret", r"(?<![A-Za-z0-9_])whsec_[A-Za-z0-9]{24,}"),
    Rule("discord-token", "Discord bot token",
         r"(?<![A-Za-z0-9_-])[MNO][A-Za-z0-9_-]{23,25}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27,38}(?![A-Za-z0-9_-])",
         min_entropy=3.5, check=_discord_ok),
    Rule("jwt", "JSON Web Token",
         r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    Rule("npm-token", "npm token", r"(?<![A-Za-z0-9_])npm_[A-Za-z0-9]{36}"),
    Rule("huggingface-token", "Hugging Face token", r"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{30,}"),
    Rule("sendgrid-key", "SendGrid API key",
         r"(?<![A-Za-z0-9_.])SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}"),
    Rule("telegram-token", "Telegram bot token",
         r"(?<![0-9])[0-9]{8,10}:AA[A-Za-z0-9_-]{33}(?![A-Za-z0-9_-])"),
    Rule("bearer-token", "Bearer token",
         r"\bBearer[ \t]+([A-Za-z0-9._~+/=-]{24,})", group=1, min_entropy=3.5, check=_bearer_ok,
         flags=re.I),
    Rule("url-password", "password in a URL",
         r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s:/@\"'<>]+:([^\s@/\"'<>]{6,})@",
         group=1, min_entropy=2.2, check=_url_pw_ok),
]

AWS_SECRET_RE = re.compile(r"(?<![A-Za-z0-9/+=])[A-Za-z0-9/+=]{40}(?![A-Za-z0-9/+=])")

GENERIC_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?P<key>[A-Za-z0-9_.-]*"
    r"(?:password|passwd|passphrase|pwd|secret|token|api[_ -]?key|apikey|access[_-]?key|"
    r"private[_-]?key|credentials?)[A-Za-z0-9_.-]*)"
    r"[\"'`*\]]*[ \t]*(?:=>|:=|[:=])[ \t]*"
    r"(?:\"(?P<dq>(?:[^\"\\\n]|\\.){6,})\"|'(?P<sq>(?:[^'\\\n]|\\.){6,})'|`(?P<bq>[^`\n]{6,})`"
    r"|\*{0,2}[ \t]*(?P<raw>[^\s\"'`,;#*<>(){}\[\]]{8,}))",
    re.I,
)
PROSE_RE = re.compile(
    r"\b(?:password|passphrase|passcode)[ \t]+(?:is|was|will be|changed to)[ \t]+[\"'`]?"
    r"(?P<v>[^\s\"'`,;]{8,})",
    re.I,
)
_KEY_SKIP_RE = re.compile(
    r"(?:^|[_.-])(?:path|file|url|uri|id|name|type|count|limit|dir|env|var|length|ttl|label|"
    r"header|endpoint|prompt|hint|regex|pattern|min|max|help|text|message|msg|placeholder|"
    r"required|format|field|policy|expiry|expires|status|version|cmd|command)$"
    r"|tokens|tokenizer",
    re.I,
)
_PW_KEY_RE = re.compile(r"pass(?:word|wd|phrase)|pwd", re.I)


def _generic_kind(key: str) -> str:
    k = key.lower()
    if _PW_KEY_RE.search(k):
        return "password"
    if "token" in k:
        return "token"
    if re.search(r"api[_ -]?key|apikey", k):
        return "api-key"
    return "secret"


def _generic_ok(key: str, value: str, next_char: str) -> bool:
    if _KEY_SKIP_RE.search(key.lower()):
        return False
    if next_char and next_char in "([":
        return False                       # a function call or index, not a value
    if value[:1] in "$%@" or value.lower().startswith(("http://", "https://", "file://")):
        return False
    if is_placeholder(value) or _UUID_RE.fullmatch(value) or _HEX40_RE.fullmatch(value):
        return False
    if value.isdigit() or _IDENT_RE.fullmatch(value) or _CONST_RE.fullmatch(value):
        return False
    if re.search(r"\?\.|\?\?|=>|&&|\|\|", value) or (value.startswith("__") and value.endswith("__")):
        return False                       # code, not a value
    if _REF_RE.match(value) or _CAMEL_RE.fullmatch(value) or _PATHISH_RE.fullmatch(value):
        return False
    if re.fullmatch(r"[a-z_][a-z0-9_]*", value):
        return False                       # a snake_case name, not a secret
    if value.startswith(("/", "./", "../", "~")):
        return False
    is_pw = bool(_PW_KEY_RE.search(key))
    if re.search(r"\s", value):
        return is_pw and len(value) >= 8 and (any(c.isdigit() for c in value) or
                                              any(not c.isalnum() and not c.isspace() for c in value))
    d = diversity(value)
    if is_pw:
        if _WORD_RE.fullmatch(value) or len(value) < 8 or d < 2:
            return False
        e = shannon(value)
        return e >= 2.5 and (strong_diversity(value) >= 2 or (len(value) >= 20 and e >= 3.3))
    e = shannon(value)
    return len(value) >= 16 and d >= 2 and e >= 3.2 and (strong_diversity(value) >= 2 or e >= 3.8)


class Cand:
    __slots__ = ("pri", "start", "end", "kind", "label", "value")

    def __init__(self, pri, start, end, kind, label, value):
        self.pri, self.start, self.end = pri, start, end
        self.kind, self.label, self.value = kind, label, value


class Finding:
    def __init__(self, kind, label, start, end, value, line, path=""):
        self.kind, self.label = kind, label
        self.start, self.end = start, end
        self.value = value
        self.line = line
        self.path = path

    @property
    def masked(self) -> str:
        n = len(self.value)
        keep = 4 if n >= 12 else 2
        return f"{self.value[:keep]}...(len {n})"

    def as_dict(self) -> dict:
        """Safe to print: never includes the value."""
        return {"path": self.path, "line": self.line, "type": self.kind,
                "description": self.label, "masked": self.masked}


class LineIndex:
    def __init__(self, text: str):
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]
        self.text = text

    def line_of(self, offset: int) -> int:
        return bisect.bisect_right(self.starts, offset)      # 1-based

    def line_text(self, line: int) -> str:
        if line < 1 or line > len(self.starts):
            return ""
        s = self.starts[line - 1]
        e = self.text.find("\n", s)
        return self.text[s:] if e < 0 else self.text[s:e]

    def window(self, line: int, radius: int):
        lo = self.starts[max(0, line - 1 - radius)]
        hi_line = min(len(self.starts), line + radius)
        hi = self.starts[hi_line] if hi_line < len(self.starts) else len(self.text)
        return lo, hi


class Allowlist:
    """Lines of .secret-guardignore:
         path-glob            skip matching files (e.g. tests/fixtures/*)
         regex:<pattern>      ignore any value the pattern matches
         sha256:<hex prefix>  ignore one exact value (the file never holds the secret)
    """

    def __init__(self, path_globs=(), value_regexes=(), sha_prefixes=()):
        self.path_globs = list(path_globs)
        self.value_regexes = [re.compile(r) for r in value_regexes]
        self.sha_prefixes = [s.lower() for s in sha_prefixes]

    @classmethod
    def load(cls, path: str) -> "Allowlist":
        globs, regexes, shas = [], [], []
        with open(path, encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("regex:"):
                    regexes.append(line[6:].strip())
                elif line.startswith("sha256:"):
                    shas.append(line[7:].strip())
                else:
                    globs.append(line)
        return cls(globs, regexes, shas)

    def path_ignored(self, path: str) -> bool:
        p = path.replace(os.sep, "/")
        return any(fnmatch.fnmatch(p, g) or fnmatch.fnmatch(os.path.basename(p), g)
                   for g in self.path_globs)

    def value_ignored(self, value: str) -> bool:
        if any(r.search(value) for r in self.value_regexes):
            return True
        if self.sha_prefixes:
            digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
            return any(digest.startswith(p) for p in self.sha_prefixes)
        return False


def find_secrets(text: str, allow: "Allowlist | None" = None, path: str = "") -> list:
    """Return Findings (ignored ones removed), sorted by position."""
    if not text:
        return []
    pointers = [m.span() for m in POINTER_RE.finditer(text)]

    def in_pointer(s, e):
        return any(s < pe and e > ps for ps, pe in pointers)

    cands = []
    lines = LineIndex(text)
    for pri, rule in enumerate(RULES):
        for m in rule.pattern.finditer(text):
            v = m.group(rule.group)
            if not v:
                continue
            s, e = m.span(rule.group)
            if in_pointer(s, e) or not rule.accept(v):
                continue
            cands.append(Cand(pri, s, e, rule.kind, rule.label, v))

    # AWS secret keys: a 40 char base64 string within 3 lines of an access key id.
    base_pri = len(RULES)
    for c in [c for c in cands if c.kind == "aws-access-key"]:
        lo, hi = lines.window(lines.line_of(c.start), 3)
        for m in AWS_SECRET_RE.finditer(text, lo, hi):
            v = m.group(0)
            if (not re.fullmatch(r"[0-9a-fA-F]+", v) and diversity(v) >= 3
                    and shannon(v) >= 4.0 and not is_placeholder(v)
                    and not in_pointer(*m.span())):
                cands.append(Cand(base_pri, m.start(), m.end(), "aws-secret-key",
                                  "AWS secret access key", v))

    code_file = path.lower().endswith(CODE_EXTS)
    for m in GENERIC_RE.finditer(text):
        if code_file and len(lines.line_text(lines.line_of(m.start()))) > MINIFIED_LINE:
            continue                       # minified bundle: every identifier looks like `token:`
        for g in ("dq", "sq", "bq", "raw"):
            v = m.group(g)
            if v is None:
                continue
            s, e = m.span(g)
            nxt = text[e:e + 1]
            if not in_pointer(s, e) and _generic_ok(m.group("key"), v, nxt):
                cands.append(Cand(base_pri + 1, s, e, _generic_kind(m.group("key")),
                                  "secret assigned to " + m.group("key")[:40], v))
            break
    for m in PROSE_RE.finditer(text):
        v = m.group("v").rstrip(".)")
        s = m.start("v")
        e = s + len(v)
        if (len(v) >= 8 and not in_pointer(s, e) and not is_placeholder(v)
                and any(c.isdigit() for c in v) and diversity(v) >= 2 and shannon(v) >= 2.5):
            cands.append(Cand(base_pri + 2, s, e, "password", "password written in a sentence", v))

    # Most specific rule wins when spans overlap.
    accepted = []
    for c in sorted(cands, key=lambda c: (c.pri, -(c.end - c.start), c.start)):
        if not any(c.start < a.end and c.end > a.start for a in accepted):
            accepted.append(c)
    accepted.sort(key=lambda c: c.start)

    out = []
    for c in accepted:
        ln = lines.line_of(c.start)
        if IGNORE_MARK in lines.line_text(ln) or IGNORE_NEXT_MARK in lines.line_text(ln - 1):
            continue
        if allow and allow.value_ignored(c.value):
            continue
        out.append(Finding(c.kind, c.label, c.start, c.end, c.value, ln, path))
    return out


# --------------------------------------------------------------------------
# Value encoding (shared by every backend)
# --------------------------------------------------------------------------

_PLAIN_RE = re.compile(r"[\x21-\x7e](?:[\x20-\x7e]*[\x21-\x7e])?")


def encode_value(value: str) -> str:
    """Plain printable single-line values are stored as is. Anything else (a PEM
    block, non-ASCII text, trailing spaces) is stored as b64:<base64>, or as
    z64:<base64 of zlib> when that is shorter (a 4096-bit RSA key needs it to fit
    macOS `security -i`, which truncates lines near 4000 characters)."""
    if _PLAIN_RE.fullmatch(value) and not value.startswith(("b64:", "z64:")):
        return value
    raw = value.encode("utf-8")
    plain = "b64:" + base64.b64encode(raw).decode("ascii")
    packed = "z64:" + base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    return packed if len(packed) < len(plain) else plain


def decode_value(stored: str) -> str:
    if stored.startswith("b64:"):
        return base64.b64decode(stored[4:]).decode("utf-8")
    if stored.startswith("z64:"):
        return zlib.decompress(base64.b64decode(stored[4:])).decode("utf-8")
    return stored


# --------------------------------------------------------------------------
# Vault backends
# --------------------------------------------------------------------------

class Vault:
    name = "vault"       # value for --vault
    label = "Vault"      # shown in the pointer

    def available(self):
        """Return (True, '') or (False, reason)."""
        raise NotImplementedError

    def set(self, service, account, value, kind):
        raise NotImplementedError

    def get(self, service, account):
        raise NotImplementedError

    def delete(self, service, account):
        raise NotImplementedError

    def exists(self, service, account):
        return self.get(service, account) is not None


def _run(cmd, input_text=None):
    try:
        return subprocess.run(cmd, input=input_text, capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise VaultError(f"command not found: {cmd[0]}")
    except subprocess.TimeoutExpired:
        raise VaultError(f"{cmd[0]} timed out (is it waiting for a prompt?)")


def _dq(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


KEYCHAIN_MAX_CHARS = 3900


class KeychainVault(Vault):
    """macOS Keychain. Values go to `security -i` on stdin, never on argv."""
    name = "keychain"
    label = "Keychain"

    def available(self):
        if sys.platform != "darwin":
            return False, "not macOS"
        if not shutil.which("security"):
            return False, "`security` command not found"
        return True, ""

    def set(self, service, account, value, kind):
        enc = encode_value(value)
        if len(enc) > KEYCHAIN_MAX_CHARS:
            raise VaultError(f"this value is too long for the macOS `security -i` input line "
                             f"({len(enc)} characters after encoding, limit about {KEYCHAIN_MAX_CHARS}); "
                             "use --vault file or 1password for it. The file was not changed.")
        line = ("add-generic-password -U -s {s} -a {a} -l {l} -w {w}\n".format(
            s=_dq(service), a=_dq(account), l=_dq("secret-guard: " + kind), w=_dq(enc)))
        p = _run(["security", "-i"], line)
        if p.returncode != 0:
            raise VaultError("Keychain refused the write (exit %d)" % p.returncode)
        # `security -i` can exit 0 on an error; the caller reads the value back to be sure.

    def get(self, service, account):
        p = _run(["security", "find-generic-password", "-s", service, "-a", account, "-w"])
        if p.returncode != 0:
            return None
        out = p.stdout[:-1] if p.stdout.endswith("\n") else p.stdout
        return decode_value(out)

    def exists(self, service, account):
        return _run(["security", "find-generic-password", "-s", service, "-a", account]).returncode == 0

    def delete(self, service, account):
        return _run(["security", "delete-generic-password", "-s", service, "-a", account]).returncode == 0


class LibsecretVault(Vault):
    """Linux Secret Service via `secret-tool`. The value goes in on stdin."""
    name = "libsecret"
    label = "libsecret"

    def available(self):
        if not shutil.which("secret-tool"):
            return False, "`secret-tool` not found (install libsecret-tools)"
        if not (os.environ.get("DBUS_SESSION_BUS_ADDRESS") or os.environ.get("XDG_RUNTIME_DIR")):
            return False, "no desktop session bus (DBUS_SESSION_BUS_ADDRESS is not set)"
        return True, ""

    def set(self, service, account, value, kind):
        p = _run(["secret-tool", "store", "--label", f"secret-guard: {kind}",
                  "service", service, "account", account], encode_value(value))
        if p.returncode != 0:
            raise VaultError("secret-tool refused the write (exit %d)" % p.returncode)

    def get(self, service, account):
        p = _run(["secret-tool", "lookup", "service", service, "account", account])
        if p.returncode != 0 or not p.stdout:
            return None
        return decode_value(p.stdout)

    def delete(self, service, account):
        return _run(["secret-tool", "clear", "service", service, "account", account]).returncode == 0


class OnePasswordVault(Vault):
    """1Password CLI (`op`). The item JSON goes in on stdin, so the value is
    not on argv. Set SECRET_GUARD_OP_VAULT to pick a vault."""
    name = "1password"
    label = "1Password"

    def available(self):
        if not shutil.which("op"):
            return False, "`op` (1Password CLI) not found"
        try:
            if _run(["op", "whoami"]).returncode != 0:
                return False, "1Password CLI is not signed in (run `op signin`)"
        except VaultError as exc:
            return False, str(exc)
        return True, ""

    @staticmethod
    def _vault_args():
        v = os.environ.get("SECRET_GUARD_OP_VAULT")
        return ["--vault", v] if v else []

    def set(self, service, account, value, kind):
        item = {"title": f"{service}/{account}", "category": "PASSWORD",
                "fields": [{"id": "password", "type": "CONCEALED", "purpose": "PASSWORD",
                            "label": "password", "value": encode_value(value)}]}
        p = _run(["op", "item", "create", "--format", "json"] + self._vault_args(), json.dumps(item))
        if p.returncode != 0:
            raise VaultError("1Password refused the write (exit %d)" % p.returncode)

    def get(self, service, account):
        p = _run(["op", "item", "get", f"{service}/{account}", "--fields", "label=password",
                  "--format", "json", "--reveal"] + self._vault_args())
        if p.returncode != 0:
            return None
        try:
            return decode_value(json.loads(p.stdout)["value"])
        except (ValueError, KeyError, TypeError):
            return None

    def delete(self, service, account):
        return _run(["op", "item", "delete", f"{service}/{account}"] + self._vault_args()).returncode == 0


class EncryptedFileVault(Vault):
    """Last resort: one scrypt + Fernet encrypted file. Needs `cryptography`
    and a passphrase in SECRET_GUARD_PASSPHRASE (or typed at a prompt)."""
    name = "file"
    label = "Encrypted file"

    def __init__(self, home: str):
        self.path = os.path.join(home, "vault.enc")
        self._data = None
        self._salt = None
        self._fernet = None

    def available(self):
        try:
            import cryptography.fernet  # noqa: F401
        except ImportError:
            return False, ("no OS secret store found and the `cryptography` package is not installed, "
                           "so secret-guard will not store secrets in a file. Install it "
                           "(`pip install cryptography`) or install libsecret-tools / the 1Password CLI")
        return True, ""

    def _passphrase(self):
        pw = os.environ.get("SECRET_GUARD_PASSPHRASE")
        if pw:
            return pw
        if sys.stdin.isatty():
            return getpass.getpass("secret-guard vault passphrase: ")
        raise VaultError("encrypted-file vault needs SECRET_GUARD_PASSPHRASE (no terminal to ask on)")

    def _open(self):
        if self._data is not None:
            return
        from cryptography.fernet import Fernet, InvalidToken
        pw = self._passphrase().encode("utf-8")
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                doc = json.load(fh)
            self._salt = base64.b64decode(doc["salt"])
            self._fernet = Fernet(self._derive(pw, self._salt))
            try:
                self._data = json.loads(self._fernet.decrypt(doc["data"].encode("ascii")))
            except InvalidToken:
                raise VaultError("wrong passphrase for the encrypted vault")
        else:
            self._salt = os.urandom(16)
            self._fernet = Fernet(self._derive(pw, self._salt))
            self._data = {}

    @staticmethod
    def _derive(pw: bytes, salt: bytes) -> bytes:
        return base64.urlsafe_b64encode(hashlib.scrypt(pw, salt=salt, n=2 ** 15, r=8, p=1,
                                                       maxmem=64 * 1024 * 1024, dklen=32))

    def _save(self):
        token = self._fernet.encrypt(json.dumps(self._data).encode("utf-8")).decode("ascii")
        doc = {"v": 1, "kdf": "scrypt", "salt": base64.b64encode(self._salt).decode("ascii"), "data": token}
        _atomic_write(self.path, json.dumps(doc), mode=0o600)

    def set(self, service, account, value, kind):
        self._open()
        self._data[f"{service}/{account}"] = value
        self._save()

    def get(self, service, account):
        self._open()
        return self._data.get(f"{service}/{account}")

    def delete(self, service, account):
        self._open()
        if self._data.pop(f"{service}/{account}", None) is None:
            return False
        self._save()
        return True


VAULT_NAMES = ("auto", "keychain", "libsecret", "1password", "file")


def choose_vault(name: str, home: str) -> Vault:
    makers = {"keychain": KeychainVault, "libsecret": LibsecretVault,
              "1password": OnePasswordVault, "file": lambda: EncryptedFileVault(home)}
    if name != "auto":
        v = makers[name]()
        ok, why = v.available()
        if not ok:
            raise VaultError(f"vault '{name}' is not available: {why}")
        return v
    reasons = []
    for n in ("keychain", "libsecret", "1password", "file"):
        v = makers[n]()
        ok, why = v.available()
        if ok:
            return v
        reasons.append(f"{n}: {why}")
    raise VaultError("no vault available. " + "; ".join(reasons) +
                     ". Nothing was written (secret-guard never stores secrets in plain text).")


# --------------------------------------------------------------------------
# State: which accounts this tool stored (names and a salted fingerprint only)
# --------------------------------------------------------------------------

def default_home() -> str:
    if os.environ.get("SECRET_GUARD_HOME"):
        return os.environ["SECRET_GUARD_HOME"]
    base = os.environ.get("XDG_CONFIG_HOME") or (
        os.environ.get("APPDATA") if os.name == "nt" else os.path.join(os.path.expanduser("~"), ".config"))
    return os.path.join(base or os.path.expanduser("~"), "secret-guard")


def _atomic_write(path: str, data, mode=None):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".sg-tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(data)
        if mode is None:
            try:
                mode = stat.S_IMODE(os.stat(path).st_mode)
            except FileNotFoundError:
                mode = 0o600
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


class Index:
    def __init__(self, home: str):
        self.home = home
        self.path = os.path.join(home, "index.json")
        self.data = {"version": 1, "salt": os.urandom(16).hex(), "entries": {}, "sweeps": {}, "trash": {}}
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as fh:
                    self.data.update(json.load(fh))
            except ValueError:
                raise GuardError(f"{self.path} is not valid JSON; move it aside to start fresh")

    def fingerprint(self, value: str) -> str:
        return hmac.new(bytes.fromhex(self.data["salt"]), value.encode("utf-8"),
                        hashlib.sha256).hexdigest()[:16]

    def find(self, service, vault_name, fp):
        for key, e in self.data["entries"].items():
            if key.split("/", 1)[0] == service and e.get("vault") == vault_name and e.get("fp") == fp:
                return key.split("/", 1)[1]
        return None

    def has(self, service, account):
        return f"{service}/{account}" in self.data["entries"]

    def add(self, service, account, kind, vault_name, fp):
        self.data["entries"][f"{service}/{account}"] = {
            "kind": kind, "vault": vault_name, "fp": fp,
            "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")}

    def remove(self, service, account):
        return self.data["entries"].pop(f"{service}/{account}", None) is not None

    def save(self):
        os.makedirs(self.home, mode=0o700, exist_ok=True)
        _atomic_write(self.path, json.dumps(self.data, indent=2, sort_keys=True), mode=0o600)


# --------------------------------------------------------------------------
# Redaction engine
# --------------------------------------------------------------------------

class Replacement:
    def __init__(self, finding, account, is_new, pointer, repeat=False):
        self.finding, self.account, self.is_new, self.pointer = finding, account, is_new, pointer
        self.repeat = repeat       # dry run: same value was already planned earlier in this run


class Guard:
    def __init__(self, vault: Vault, service: str, index: Index, allow: "Allowlist | None" = None):
        self.vault, self.service, self.index, self.allow = vault, service, index, allow
        self._planned = {}      # fingerprint -> account (dry run bookkeeping)

    def pointer(self, account: str) -> str:
        return f"[secret in {self.vault.label}: {self.service}/{account}]"

    def _next_account(self, kind: str, check_vault: bool) -> str:
        n = 1
        while True:
            acct = f"{kind}-{n}"
            taken = (self.index.has(self.service, acct)
                     or acct in self._planned.values()
                     or (check_vault and self.vault.exists(self.service, acct)))
            if not taken:
                return acct
            n += 1

    def _write_verified(self, acct: str, finding: Finding):
        """Write, read back, compare. On any failure remove the half-written entry."""
        try:
            self.vault.set(self.service, acct, finding.value, finding.kind)
            ok = self.vault.get(self.service, acct) == finding.value
        except VaultError:
            ok = False
            self.vault.delete(self.service, acct)
            raise
        if not ok:
            self.vault.delete(self.service, acct)
            raise VaultError(f"read-back check failed for {acct}; the file was not changed")

    def _store(self, finding: Finding, fp: str):
        """Make sure the value is in the vault. Returns (account, is_new)."""
        acct = self.index.find(self.service, self.vault.name, fp)
        if acct:
            cur = self.vault.get(self.service, acct)
            if cur == finding.value:
                return acct, False
            if cur is None:                      # entry vanished from the vault: put it back
                self._write_verified(acct, finding)
                return acct, True
        acct = self._next_account(finding.kind, True)
        self._write_verified(acct, finding)
        self.index.add(self.service, acct, finding.kind, self.vault.name, fp)
        self.index.save()
        return acct, True

    def redact_text(self, text: str, apply: bool, path: str = ""):
        """Return (new_text, [Replacement]). Without apply nothing is written anywhere."""
        findings = find_secrets(text, self.allow, path)
        reps = []
        for f in findings:
            fp = self.index.fingerprint(f.value)
            if apply:
                acct, new = self._store(f, fp)
            else:
                repeat = fp in self._planned
                acct = self._planned.get(fp) or self.index.find(self.service, self.vault.name, fp)
                new = acct is None
                if acct is None:
                    acct = self._next_account(f.kind, False)
                    self._planned[fp] = acct
            reps.append(Replacement(f, acct, new, self.pointer(acct), repeat if not apply else False))
        out = text
        for r in sorted(reps, key=lambda r: -r.finding.start):
            out = out[:r.finding.start] + r.pointer + out[r.finding.end:]
        return out, reps


# --------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------

def read_text(path: str):
    """Return the file text, or None if it is binary, too big or unreadable."""
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    if b"\x00" in raw[:8192]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def iter_files(paths, allow=None, since=None):
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(root, d)))
                for name in sorted(files):
                    fp = os.path.join(root, name)
                    if os.path.islink(fp) or (allow and allow.path_ignored(fp)):
                        continue
                    if since is not None and os.path.getmtime(fp) <= since:
                        continue
                    yield fp
        elif os.path.isfile(p):
            if not (allow and allow.path_ignored(p)):
                yield p
        else:
            raise GuardError(f"no such file or folder: {p}")


def staged_files():
    p = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
                       capture_output=True)
    if p.returncode != 0:
        raise GuardError("--staged needs to run inside a git repository")
    return [n for n in p.stdout.decode("utf-8", "replace").split("\0") if n]


def staged_text(path: str):
    p = subprocess.run(["git", "show", f":{path}"], capture_output=True)
    if p.returncode != 0 or b"\x00" in p.stdout[:8192] or len(p.stdout) > MAX_FILE_BYTES:
        return None
    try:
        return p.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return None


def load_allowlist(explicit):
    path = explicit or (".secret-guardignore" if os.path.exists(".secret-guardignore") else None)
    if explicit and not os.path.exists(explicit):
        raise GuardError(f"allowlist file not found: {explicit}")
    return Allowlist.load(path) if path else Allowlist()


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def _print_findings(findings, as_json, out):
    if as_json:
        print(json.dumps([f.as_dict() for f in findings], indent=2), file=out)
        return
    for f in findings:
        print(f"{f.path}:{f.line}  {f.kind}  {f.masked}", file=out)


def _gather(args, allow, since=None):
    """Yield (display_path, text, real_path or None)."""
    if getattr(args, "staged", False):
        for name in staged_files():
            if allow.path_ignored(name):
                continue
            t = staged_text(name)
            if t is not None:
                yield name, t, None
        return
    for p in args.paths:
        if p == "-":
            yield "<stdin>", sys.stdin.read(), None
            continue
        for fp in iter_files([p], allow, since):
            t = read_text(fp)
            if t is not None:
                yield fp, t, fp


def cmd_scan(args, vault=None):
    allow = load_allowlist(args.allowlist)
    if not args.paths and not args.staged:
        raise GuardError("scan needs at least one path (or --staged)")
    findings, files = [], set()
    for disp, text, _ in _gather(args, allow):
        for f in find_secrets(text, allow, disp):
            findings.append(f)
            files.add(disp)
    if args.json:
        _print_findings(findings, True, sys.stdout)
    elif findings:
        _print_findings(findings, False, sys.stdout if not args.quiet else sys.stderr)
    if findings:
        if not args.json:
            tail = ("secret-guard: %d possible secret(s) in %d file(s). Values are masked above.\n"
                    "Fix: python3 %s redact <files> --apply   (or add `%s` to a line that is fine)"
                    % (len(findings), len(files), os.path.abspath(__file__), IGNORE_MARK))
            print(tail, file=sys.stderr if args.quiet else sys.stdout)
        return EXIT_FOUND
    if not args.json and not args.quiet:
        print("No secrets found.")
    return EXIT_OK


def cmd_redact(args, vault=None):
    allow = load_allowlist(args.allowlist)
    home = args.home or default_home()
    if not args.paths:
        raise GuardError("redact needs at least one path (or - for stdin)")
    vault = vault or choose_vault(args.vault, home)
    guard = Guard(vault, args.service, Index(home), allow)
    total, changed_files = 0, 0
    for disp, text, real in _gather(args, allow):
        new_text, reps = guard.redact_text(text, args.apply, disp)
        if disp == "<stdin>":
            if not args.apply:
                # Dry run never echoes the input: a masked report goes to stderr, stdout stays empty.
                for r in reps:
                    print(f"<stdin>:{r.finding.line}  {r.finding.kind}  {r.finding.masked}  would be stored as "
                          f"{r.account}", file=sys.stderr)
                print("Dry run: nothing was printed to stdout and nothing was stored. "
                      "Use --apply to store the secret(s) and get the redacted text.", file=sys.stderr)
            else:
                sys.stdout.write(new_text)
            total += len(reps)
            continue
        if not reps:
            continue
        total += len(reps)
        changed_files += 1
        if not args.apply:
            for r in reps:
                state = ("same value as above, one entry" if r.repeat
                         else "new" if r.is_new else "already stored")
                print(f"{disp}:{r.finding.line}  {r.finding.kind}  {r.finding.masked}  ->  "
                      f"{r.account} ({state})")
            continue
        if args.backup:
            bak = real + ".bak"
            with open(real, "rb") as src:
                original = src.read()
            if os.path.lexists(bak):
                os.unlink(bak)               # so the new file is born 0600, never wider
            fd = os.open(bak, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "wb") as out:
                out.write(original)
        _atomic_write(real, new_text)
        print(f"rewrote {disp}: {len(reps)} secret(s) moved to {vault.label}")
    if not args.apply:
        print(f"Dry run: {total} secret(s) in {changed_files} file(s) would be moved. Nothing was changed. "
              f"Re-run with --apply.", file=sys.stderr if args.paths == ["-"] else sys.stdout)
    else:
        where = "from stdin" if args.paths == ["-"] else f"in {changed_files} file(s)"
        msg = f"Done: {total} secret(s) {where} moved to {vault.label} (service '{args.service}')."
        if args.backup and changed_files:
            msg += " .bak copies still hold the old plain text: delete them once you checked the result."
        print(msg, file=sys.stderr if args.paths == ["-"] else sys.stdout)
    return EXIT_OK


def parse_ref(ref: str, default_service: str):
    m = POINTER_RE.fullmatch(ref.strip())
    if m:
        return m.group("service"), m.group("account")
    if "/" in ref:
        s, a = ref.split("/", 1)
        return s, a
    return default_service, ref


def cmd_get(args, vault=None):
    home = args.home or default_home()
    service, account = parse_ref(args.account, args.service)
    if sys.stdout.isatty():
        if not args.show:
            raise GuardError("refusing to print a secret to a terminal (it would land in your scrollback "
                             "or the chat). Pipe it into the command that needs it with --for-pipe, "
                             "or add --show if you are the user and want to see it.")
    elif not args.for_pipe:
        raise GuardError("refusing to print a secret: stdout is not a terminal, so this looks like a tool call "
                         "or a script. Add --for-pipe only when the value goes straight into the program that "
                         "needs it, for example: get --for-pipe <account> | program")
    if vault is None:
        entry = Index(home).data["entries"].get(f"{service}/{account}")
        name = args.vault if args.vault != "auto" else (entry or {}).get("vault", "auto")
        vault = choose_vault(name, home)
    value = vault.get(service, account)
    if value is None:
        print(f"secret-guard: no secret named {service}/{account} in {vault.label}", file=sys.stderr)
        return EXIT_NOT_FOUND
    sys.stdout.write(value + ("\n" if sys.stdout.isatty() else ""))
    return EXIT_OK


def cmd_list(args, vault=None):
    index = Index(args.home or default_home())
    if args.trash:
        for k, e in sorted(index.data["trash"].items()):
            print(f"{k}  from {e.get('from', '')}  {e.get('vault', '')}  deleted {e.get('deleted', '')[:10]}")
        if not index.data["trash"]:
            print("(quarantine is empty)", file=sys.stderr)
        return EXIT_OK
    rows = [(k, e) for k, e in sorted(index.data["entries"].items())
            if args.all or k.split("/", 1)[0] == args.service]
    if args.json:
        print(json.dumps([{"name": k, **{x: e[x] for x in ("kind", "vault", "created") if x in e}}
                          for k, e in rows], indent=2))
    else:
        for k, e in rows:
            print(f"{k}  {e.get('kind', '')}  {e.get('vault', '')}  {e.get('created', '')[:10]}")
        if not rows:
            print("(empty)", file=sys.stderr)
    return EXIT_OK


TRASH_SUFFIX = ".trash"
ACCOUNT_RE = re.compile(r"[A-Za-z0-9._-]{1,80}")


def _own_service(service: str) -> bool:
    return service == DEFAULT_SERVICE or service.startswith(DEFAULT_SERVICE + ".") \
        or service.startswith(DEFAULT_SERVICE + "-")


def _vault_for(args, home, entry, vault):
    if vault is not None:
        return vault
    name = args.vault if args.vault != "auto" else (entry or {}).get("vault", "auto")
    return choose_vault(name, home)


def cmd_delete(args, vault=None):
    """Move one secret into a quarantine entry in the same vault. Nothing is destroyed."""
    if not args.yes:
        raise GuardError("delete moves the secret to quarantine (it can be restored). Re-run with --yes to confirm.")
    home = args.home or default_home()
    index = Index(home)
    service, account = parse_ref(args.account, args.service)
    if service.endswith(TRASH_SUFFIX):
        raise GuardError(f"{service} is the quarantine area: this tool never deletes from it. "
                         "To remove a quarantined secret for good, delete it by hand in your vault "
                         "(Keychain Access, `secret-tool clear`, or 1Password).")
    if not _own_service(service) and not args.any_service:
        raise GuardError(f"'{service}' is not a secret-guard service (only '{DEFAULT_SERVICE}*' can be deleted). "
                         "If you really mean it, add --any-service.")
    entry = index.data["entries"].get(f"{service}/{account}")
    vault = _vault_for(args, home, entry, vault)
    value = vault.get(service, account)
    if value is None:
        if index.remove(service, account):
            index.save()
            print(f"{service}/{account} was already gone from {vault.label}; removed it from the index.")
            return EXIT_OK
        print(f"secret-guard: nothing named {service}/{account}", file=sys.stderr)
        return EXIT_NOT_FOUND
    tservice = service + TRASH_SUFFIX
    stamp = time.strftime("%Y%m%dT%H%M%S")
    taccount, n = f"{account}.{stamp}", 1
    while vault.exists(tservice, taccount) or f"{tservice}/{taccount}" in index.data["trash"]:
        n += 1
        taccount = f"{account}.{stamp}-{n}"
    vault.set(tservice, taccount, value, "quarantined")
    if vault.get(tservice, taccount) != value:
        vault.delete(tservice, taccount)
        raise VaultError("could not write the quarantine copy, so nothing was deleted")
    index.data["trash"][f"{tservice}/{taccount}"] = {
        "from": f"{service}/{account}", "kind": (entry or {}).get("kind", ""),
        "vault": vault.name, "fp": (entry or {}).get("fp") or index.fingerprint(value),
        "deleted": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    vault.delete(service, account)
    index.remove(service, account)
    index.save()
    print(f"moved {service}/{account} to quarantine as {tservice}/{taccount} (not destroyed).")
    print(f"Restore it with: python3 secret_guard.py restore {tservice}/{taccount}")
    return EXIT_OK


def cmd_restore(args, vault=None):
    home = args.home or default_home()
    index = Index(home)
    ref = args.account
    key = ref if "/" in ref else f"{args.service}{TRASH_SUFFIX}/{ref}"
    meta = index.data["trash"].get(key)
    if not meta:
        raise GuardError(f"no quarantined secret named {key}. `list --trash` shows what can be restored.")
    tservice, taccount = key.split("/", 1)
    service, account = meta["from"].split("/", 1)
    vault = _vault_for(args, home, meta, vault)
    if vault.exists(service, account) and not args.replace:
        raise GuardError(f"{service}/{account} exists again. Add --replace to overwrite it with the quarantined value.")
    value = vault.get(tservice, taccount)
    if value is None:
        raise GuardError(f"the quarantine entry {key} is no longer in {vault.label}; cannot restore")
    vault.set(service, account, value, meta.get("kind") or "restored")
    if vault.get(service, account) != value:
        raise VaultError("read-back check failed; the quarantine copy was kept")
    index.add(service, account, meta.get("kind", ""), vault.name, meta.get("fp") or index.fingerprint(value))
    index.data["trash"].pop(key, None)
    index.save()
    vault.delete(tservice, taccount)         # the value is verified back in place; drop the duplicate
    print(f"restored {service}/{account}")
    return EXIT_OK


def _read_clipboard() -> str:
    for cmd in (["pbpaste"], ["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"],
                ["xsel", "--clipboard", "--output"]):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0:
            return r.stdout
    raise GuardError("no clipboard tool found (pbpaste, wl-paste, xclip or xsel)")


def _clear_clipboard():
    for cmd in (["pbcopy"], ["wl-copy", "--clear"], ["xclip", "-selection", "clipboard", "-i"],
                ["xsel", "--clipboard", "--input"]):
        try:
            if subprocess.run(cmd, input="", capture_output=True, text=True, timeout=10).returncode == 0:
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return False


def _prompt_secret(label: str) -> str:
    """Hidden prompt on the user's own terminal. Never stdin, never argv."""
    if not (sys.stdin.isatty() and sys.stderr.isatty()):
        raise GuardError("capture needs you at a terminal: it asks for the value in a hidden prompt. "
                         "Run it yourself in your own terminal window. It will not read the value from "
                         "stdin, a heredoc or the command line, so an agent cannot feed it one.")
    return getpass.getpass(f"Value for {label} (hidden, press Enter when done): ")


def cmd_capture(args, vault=None):
    """Store a secret the USER types or copies. The agent only ever passes the name."""
    if not ACCOUNT_RE.fullmatch(args.name):
        raise GuardError("--name may only use letters, digits, '.', '_' and '-' (max 80 characters)")
    if args.from_env and args.from_clipboard:
        raise GuardError("choose one of --from-env and --from-clipboard (or neither for a hidden prompt)")
    home = args.home or default_home()
    if args.from_env:
        value = os.environ.get(args.from_env)
        if not value:
            raise GuardError(f"environment variable {args.from_env} is not set or is empty")
    elif args.from_clipboard:
        value = _read_clipboard().rstrip("\r\n")
    else:
        value = _prompt_secret(f"{args.service}/{args.name}")
    if not value:
        raise GuardError("empty value; nothing was stored")
    vault = vault or choose_vault(args.vault, home)
    index = Index(home)
    if (index.has(args.service, args.name) or vault.exists(args.service, args.name)) and not args.replace:
        raise GuardError(f"{args.service}/{args.name} already exists. Pick another --name or add --replace.")
    vault.set(args.service, args.name, value, "manual")
    if vault.get(args.service, args.name) != value:
        vault.delete(args.service, args.name)
        raise VaultError("read-back check failed; nothing was stored")
    index.add(args.service, args.name, "manual", vault.name, index.fingerprint(value))
    index.save()
    if args.from_clipboard and args.clear_clipboard:
        print("clipboard cleared." if _clear_clipboard() else "could not clear the clipboard; clear it yourself.",
              file=sys.stderr)
    print(f"stored. Pointer for notes: [secret in {vault.label}: {args.service}/{args.name}]")
    return EXIT_OK


HOOK_BODY = """#!/bin/sh
%(mark)s
# Blocks a commit when staged files hold keys, tokens or passwords.
# Bypass once with: git commit --no-verify
if [ ! -f "%(script)s" ]; then
  echo "secret-guard: pre-commit hook skipped, %(script)s is missing (re-run 'hook --install' or delete .git/hooks/pre-commit)" >&2
  exit 0
fi
exec "%(python)s" "%(script)s" scan --staged --quiet
"""


def cmd_hook(args, vault=None):
    script = os.path.abspath(__file__)
    body = HOOK_BODY % {"mark": HOOK_MARK, "python": "python3", "script": script}
    if args.watch_once:
        return _watch_once(args, vault)
    if not args.install:
        sys.stdout.write(body)
        return EXIT_OK
    p = subprocess.run(["git", "-C", args.repo, "rev-parse", "--git-path", "hooks"],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise GuardError(f"{args.repo} is not a git repository")
    hooks_dir = p.stdout.strip()
    if not os.path.isabs(hooks_dir):
        hooks_dir = os.path.join(args.repo, hooks_dir)
    target = os.path.join(hooks_dir, "pre-commit")
    if os.path.exists(target):
        with open(target, encoding="utf-8", errors="replace") as fh:
            existing = fh.read()
        if HOOK_MARK not in existing:
            if not args.force:
                raise GuardError(f"{target} already exists and is not ours. Add this line to it instead:\n"
                                 f'  "python3" "{script}" scan --staged --quiet || exit 1\n'
                                 "or re-run with --force to replace it (the old one is kept as pre-commit.old).")
            shutil.copyfile(target, target + ".old")
    os.makedirs(hooks_dir, exist_ok=True)
    _atomic_write(target, body, mode=0o755)
    print(f"installed pre-commit hook: {target}")
    return EXIT_OK


def _watch_once(args, vault):
    """One pass over a folder: files changed since the last --apply pass. For cron,
    launchd or a heartbeat. No daemon."""
    folder = os.path.abspath(args.watch_once)
    if not os.path.isdir(folder):
        raise GuardError(f"not a folder: {args.watch_once}")
    home = args.home or default_home()
    index = Index(home)
    since = index.data["sweeps"].get(folder)
    started = time.time()
    sub = argparse.Namespace(**vars(args))
    sub.paths = [folder]
    sub.staged = False
    sub.backup = False
    sub.json = False
    sub.quiet = False
    if args.apply:
        allow = load_allowlist(args.allowlist)
        vault = vault or choose_vault(args.vault, home)
        guard = Guard(vault, args.service, index, allow)
        n = 0
        for disp, text, real in _gather(sub, allow, since):
            new_text, reps = guard.redact_text(text, True, disp)
            if reps:
                _atomic_write(real, new_text)
                n += len(reps)
                print(f"rewrote {disp}: {len(reps)} secret(s) moved to {vault.label}")
        index.data["sweeps"][folder] = started
        index.save()
        print(f"sweep done: {n} secret(s) moved" + ("" if since is None else " (changed files only)"))
        return EXIT_OK
    allow = load_allowlist(args.allowlist)
    found = 0
    for disp, text, _ in _gather(sub, allow, since):
        for f in find_secrets(text, allow, disp):
            print(f"{f.path}:{f.line}  {f.kind}  {f.masked}")
            found += 1
    print(f"sweep (report only): {found} possible secret(s). Add --apply to move them.")
    return EXIT_FOUND if found else EXIT_OK


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--vault", choices=VAULT_NAMES, default="auto",
                        help="where to store secrets (default: auto-pick)")
    common.add_argument("--service", default=os.environ.get("SECRET_GUARD_SERVICE", DEFAULT_SERVICE),
                        help="vault service / namespace (default: %(default)s)")
    common.add_argument("--home", help="state folder (default: $SECRET_GUARD_HOME or ~/.config/secret-guard)")
    common.add_argument("--allowlist", help="allowlist file (default: ./.secret-guardignore if present)")

    p = argparse.ArgumentParser(
        prog="secret_guard.py",
        description="Move API keys, tokens and passwords out of text files and into the OS secret store.",
        epilog="Exit codes: 0 ok, 1 secrets found (scan/hook), 2 error, 3 not found. "
               "Values are never printed except by `get`.")
    p.add_argument("--version", action="version", version="secret-guard " + VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", parents=[common], help="report findings (masked); exit 1 if any")
    s.add_argument("paths", nargs="*", help="files or folders ('-' reads stdin)")
    s.add_argument("--staged", action="store_true", help="scan files staged in git (for pre-commit)")
    s.add_argument("--json", action="store_true", help="machine-readable output (still masked)")
    s.add_argument("--quiet", action="store_true", help="print nothing on success")
    s.set_defaults(func=cmd_scan)

    r = sub.add_parser("redact", parents=[common], help="move secrets to the vault, leave pointers")
    r.add_argument("paths", nargs="*",
                   help="files or folders ('-' filters stdin to stdout; without --apply nothing is "
                        "printed to stdout, only a masked report to stderr)")
    r.add_argument("--apply", action="store_true", help="really store and rewrite (default is a dry run)")
    r.add_argument("--backup", action="store_true", help="keep file.bak (it still holds the plain text)")
    r.set_defaults(func=cmd_redact, staged=False)

    g = sub.add_parser("get", parents=[common], help="print one stored secret (for scripts)")
    g.add_argument("account", help="account name, service/account, or a full [secret in ...] pointer")
    g.add_argument("--show", action="store_true", help="allow printing to a terminal")
    g.add_argument("--for-pipe", action="store_true",
                   help="required when stdout is not a terminal: the value is going straight into a program")
    g.set_defaults(func=cmd_get)

    l = sub.add_parser("list", parents=[common], help="accounts this tool stored (names only)")
    l.add_argument("--all", action="store_true", help="all services, not just --service")
    l.add_argument("--json", action="store_true")
    l.add_argument("--trash", action="store_true", help="show quarantined (deleted) secrets that can be restored")
    l.set_defaults(func=cmd_list)

    d = sub.add_parser("delete", parents=[common],
                       help="move one stored secret to quarantine (restorable); needs --yes")
    d.add_argument("account")
    d.add_argument("--yes", action="store_true", help="confirm")
    d.add_argument("--any-service", action="store_true",
                   help=f"allow a service that does not start with '{DEFAULT_SERVICE}'")
    d.set_defaults(func=cmd_delete)

    rs = sub.add_parser("restore", parents=[common], help="bring a quarantined secret back")
    rs.add_argument("account", help="quarantine name from `delete` / `list --trash`")
    rs.add_argument("--replace", action="store_true", help="overwrite the original name if it exists again")
    rs.set_defaults(func=cmd_restore)

    c = sub.add_parser("capture", parents=[common],
                       help="USER runs this: store a secret typed at a hidden prompt (or from the clipboard)")
    c.add_argument("--name", required=True, help="account name for the new secret, e.g. staging-db-password")
    c.add_argument("--from-clipboard", action="store_true", help="read the value from the clipboard")
    c.add_argument("--clear-clipboard", action="store_true", help="with --from-clipboard: clear it afterwards")
    c.add_argument("--from-env", metavar="VAR", help="read the value from this environment variable (name only)")
    c.add_argument("--replace", action="store_true", help="overwrite an existing secret with this name")
    c.set_defaults(func=cmd_capture)

    h = sub.add_parser("hook", parents=[common],
                       help="print/install a git pre-commit hook, or sweep a folder once")
    h.add_argument("--install", action="store_true", help="write .git/hooks/pre-commit")
    h.add_argument("--repo", default=".", help="repository for --install (default: .)")
    h.add_argument("--force", action="store_true", help="replace a pre-commit hook that is not ours")
    h.add_argument("--watch-once", metavar="FOLDER",
                   help="one pass over files changed since the last pass (run it from cron/launchd)")
    h.add_argument("--apply", action="store_true", help="with --watch-once: redact instead of report")
    h.set_defaults(func=cmd_hook)
    return p


def main(argv=None, vault=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args, vault)
    except GuardError as exc:
        print(f"secret-guard: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except BrokenPipeError:
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
