"""Report only allowlisted unc metadata. Never relay CLI output or errors."""
import argparse
import json
import re
import subprocess

DOMAINS = "app ctl docker download file network photo search storage taskmgr video".split()
CHECKS = {"cli", "auth", "nas", "firmware", "gateway", "components", "methods", "warnings"}


def call(*args):
    try:
        result = subprocess.run(["unc", *args], capture_output=True, timeout=30,
                                stdin=subprocess.DEVNULL, check=True)
        return result.stdout.decode("utf-8-sig")
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


def query(*args):
    try:
        obj = json.loads(call(*args, "--format", "json"))
    except ValueError:
        return {}
    return obj if isinstance(obj, dict) and obj.get("success") is not False else {}


def status(value):
    return value if value in ("ok", "warn", "error", "fail", "pass", "skip") else "unknown"


def probe(online=False):
    version = query("version").get("version")
    if not isinstance(version, str) or not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", version):
        return {"error": "unc_version_unavailable"}, 2
    help_text = call("--help")
    commands = re.findall(r"^  ([a-z]+)[ \t]+", help_text, re.M)
    auth = query("auth", "status")
    valid = auth.get("token_valid")
    ready = auth.get("authenticated") is True and ("token_valid" not in auth or valid is True)
    report = {"version": version, "entrypoints": sorted(set(commands).intersection(DOMAINS)),
              "auth_ready": ready, "token_valid": valid if type(valid) is bool else None}
    if not ready:
        return report, 3
    if not report["entrypoints"]:
        return report, 2
    if online:
        doc = query("doctor")
        report["overall"] = status(doc.get("overall_status"))
        checks = doc.get("checks")
        report["checks"] = {row["name"]: status(row.get("status"))
                            for row in (checks if isinstance(checks, list) else [])
                            if isinstance(row, dict) and isinstance(row.get("name"), str)
                            and row["name"] in CHECKS}
        if report["overall"] != "ok" or not report["checks"]:
            return report, 4
    return report, 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doctor", action="store_true", help="Run online NAS diagnostics")
    data, code = probe(parser.parse_args().doctor)
    print(json.dumps(data, indent=2))
    raise SystemExit(code)
