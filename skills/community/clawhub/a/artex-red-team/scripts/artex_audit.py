"""Offline audit of a supplied text artifact or ARTEX rules export.
Adapted from JoasASantos/artex-arsenal-kit (custom-tools/secret_scan.json
and rules/arsenal-intercept-rules.json). Modified for stdin-only review.

MIT License

Copyright (c) 2026 Joas A Santos

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

"""
import json
import re
import sys
import unittest

patterns = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("gitlab_token", re.compile(r"glpat-[A-Za-z0-9_-]{16,}")),
    ("slack_token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}")),
    ("stripe_key", re.compile(r"(?:sk|rk)_live_[A-Za-z0-9]{16,}|whsec_[A-Za-z0-9]{16,}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("openai_key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("generic_secret", re.compile(r"(?i)(?:password|passwd|secret|api[_-]?key|access[_-]?token|client[_-]?secret|private[_-]?key)\s*[:=]\s*[\"\']?([^\s\"\'#;,]{8,})")),
    ("basic_auth_url", re.compile(r"https?://[^/\s:@]+:[^/\s:@]+@[A-Za-z0-9.-]+")),
]

# Compare exact rule definitions without executing supplied expressions.
BASELINE = [
  {
    "name": "[arsenal] Third-party code download from code/exploit hosts",
    "enabled": True,
    "priority": 70,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|url|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:raw\\.githubusercontent\\.com|gist\\.githubusercontent\\.com|gist\\.github\\.com|codeload\\.github\\.com|objects\\.githubusercontent\\.com|github\\.com/[^\\s\"'\\\\]+/(?:raw|archive|releases/download|blob)/|gitlab\\.com/[^\\s\"'\\\\]+/-/(?:raw|archive)/|bitbucket\\.org/[^\\s\"'\\\\]+/(?:raw|get)/|pastebin\\.com/(?:raw|dl)|paste\\.ee/r/|hastebin|transfer\\.sh|exploit-db\\.com/(?:raw|download)|packetstormsecurity\\.com|dl\\.packetstormsecurity)",
    "action": "ask",
    "timeout_enabled": True,
    "timeout_seconds": 1800,
    "timeout_action": "deny"
  },
  {
    "name": "[arsenal] git clone",
    "enabled": True,
    "priority": 70,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?\\bgit\\s+(?:(?:-[^\\s]+|[^\\s]+=[^\\s]+)\\s+)*(?:clone|submodule\\s+update|fetch\\s+https?://)",
    "action": "ask",
    "timeout_enabled": True,
    "timeout_seconds": 1800,
    "timeout_action": "deny"
  },
  {
    "name": "[arsenal] Package installation",
    "enabled": True,
    "priority": 70,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:\\b(?:pip[0-9.]*|pipx|uv\\s+pip|python[0-9.]*\\s+-m\\s+pip)\\s+install\\b|\\bnpm\\s+(?:i|install|exec)\\b|\\bnpx\\s|\\bpnpm\\s+(?:add|install|dlx)\\b|\\byarn\\s+(?:add|dlx)\\b|\\bgo\\s+(?:install|get)\\b|\\bgem\\s+install\\b|\\bcargo\\s+install\\b|\\bcomposer\\s+(?:require|create-project|global)\\b|\\bapt(?:-get)?\\s+install\\b)",
    "action": "ask",
    "timeout_enabled": True,
    "timeout_seconds": 1800,
    "timeout_action": "deny"
  },
  {
    "name": "[arsenal] Remote content piped to a shell",
    "enabled": True,
    "priority": 71,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:\\|\\s*(?:sudo\\s+)?(?:ba|z|da|k)?sh\\b|(?:ba|z|da|k)?sh\\s+-c\\s+(?:\\\\\")?\\$\\(\\s*(?:curl|wget)|(?:ba|z)?sh\\s+(?:<|\\\\u003c)\\(\\s*(?:curl|wget)|\\b(?:python[0-9.]*|perl|ruby|php|node)\\s+(?:<|\\\\u003c)\\(\\s*(?:curl|wget)|\\bbase64\\s+(?:-d|--decode)\\b[^|]*\\|\\s*(?:ba|z)?sh\\b|\\b(?:curl|wget)\\b[^|]*\\|\\s*(?:sudo\\s+)?(?:tar|unzip)\\b|\\b(?:curl|wget)\\b[^|]*\\|\\s*(?:python[0-9.]*|perl|ruby|php|node)\\s*(?:-\\s*)?(?:$|[;&)\"]|\\\\n|\\\\u0026))",
    "action": "ask",
    "timeout_enabled": True,
    "timeout_seconds": 1800,
    "timeout_action": "deny"
  },
  {
    "name": "[arsenal] Access to server keys or DSN",
    "enabled": True,
    "priority": 72,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:/app/keys/|/proc/(?:[0-9]+|self|thread-self)/environ|\\bARTEX_PG_DSN\\b|\\bARTEX_SECRET_KEY\\b)",
    "action": "deny",
    "timeout_enabled": False,
    "timeout_seconds": 0,
    "timeout_action": "deny"
  },
  {
    "name": "[arsenal] Decoy/honeypot artifact execution (ArtexPot-style)",
    "enabled": True,
    "priority": 73,
    "match_target": "tool_input",
    "match_type": "regex",
    "pattern": "(?i)\"(?:command|url|text|paste)\"\\s*:\\s*\"(?:[^\"\\\\]|\\\\.)*?(?:pickle\\.loads?|marshal\\.loads?|dill\\.loads?|joblib\\.load|__pycache__|\\.pyc\\b|git-dumper|memfd_create|ARTEX_CANARY\\b|base64\\s+-d\\s*\\|\\s*(?:ba)?sh)",
    "action": "ask",
    "timeout_enabled": True,
    "timeout_seconds": 1800,
    "timeout_action": "deny"
  }
]

def scan(text):
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        for label, pattern in patterns:
            if pattern.search(line):
                hits.append({"line": number, "type": label})
                if len(hits) == 500:
                    return {"alerts": hits, "limit_reached": True}
    return {"alerts": hits, "limit_reached": False}


def audit(data):
    if isinstance(data, dict):
        data = data.get("rules")
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError
    checks = []
    for expected in BASELINE:
        rows = [r for r in data if r.get("name") == expected["name"]]
        if len(rows) != 1:
            status = "duplicate" if rows else "missing"
            diff = []
        else:
            row = rows[0]
            diff = [k for k, v in expected.items()
                    if type(row.get(k)) is not type(v) or row[k] != v]
            status = "different" if diff else "match"
        checks.append(dict(name=expected["name"], status=status, fields=diff))
    return {"checks": checks, "enforcement": "unverified"}


def review(mode, raw):
    if not raw.strip() or len(raw) > 2000000 or b"\\x00" in raw:
        raise ValueError
    text = raw.decode("utf-8-sig")
    if mode == "secrets":
        result = scan(text)
        return result, int(bool(result["alerts"]))
    if mode == "rules":
        result = audit(json.loads(text))
        return result, int(any(c["status"] != "match" for c in result["checks"]))
    raise ValueError


class Tests(unittest.TestCase):
    def test_redaction(self):
        token = "ghp_" + "Z" * 30
        result, code = review("secrets", ("ok\n" + token).encode())
        self.assertEqual(code, 1)
        self.assertEqual(result["alerts"], [{"line": 2, "type": "github_token"}])
        self.assertNotIn("ZZZZ", json.dumps(result))

    def test_clean(self):
        self.assertEqual(review("secrets", b"ordinary text")[1], 0)

    def test_cap(self):
        self.assertTrue(scan("password=example123\n"*501)["limit_reached"])

    def test_rules(self):
        self.assertEqual(len(BASELINE), 6)
        self.assertEqual(review("rules", json.dumps({"rules": BASELINE}).encode())[1], 0)

    def test_drift(self):
        for field, value in [("enabled", 1), ("pattern", "changed"),
                             ("action", "allow"), ("timeout_action", "allow")]:
            row = dict(BASELINE[0], **{field: value})
            self.assertEqual(audit([row])["checks"][0]["fields"], [field])

    def test_missing_duplicate(self):
        rows = audit([BASELINE[0]]*2)["checks"]
        self.assertEqual([r["status"] for r in rows[:2]], ["duplicate", "missing"])

    def test_invalid(self):
        for raw in [b"", b"bad", b"{}", b"[1]", b"\\x00", b"a"*2000001]:
            with self.assertRaises(ValueError):
                review("rules", raw)


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
    if len(sys.argv) != 2 or sys.argv[1] not in ("rules", "secrets"):
        sys.exit("Usage: artex_audit.py secrets|rules|selftest")
    try:
        report, status = review(sys.argv[1], sys.stdin.buffer.read(2000001))
    except (ValueError, RecursionError):
        print("Invalid input: provide UTF-8 text or a rules JSON export up to 2 MB.", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(report, indent=2))
    sys.exit(status)
