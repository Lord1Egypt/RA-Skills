"""Collect read-only GitHub.com PR context. Run from a trusted directory."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# -I omits the script directory. Import only from this trusted installation.
ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))
from coverage import validate
from process_policy import capture, checked, profile, MIB

URL = r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/pull/[1-9][0-9]*"
FIELDS = "headRefOid,baseRefOid,title,body,changedFiles,files,additions,deletions"
WORKFLOW_SHA256 = "06be1f22d558c8f9ce74f81bf6f9a1b6997a1e33ce039e1d1b89177eac0aa49c"
STAGES = ("metadata", "patch", "summaries", "verified")


def gh(cli, *args):
    exe, config, nested = cli
    # No caller cwd, general gh configuration, aliases or extensions.
    with tempfile.TemporaryDirectory(prefix="review-gh-", dir="/tmp") as home:
        cfg = Path(home) / "gh"
        cfg.mkdir(mode=0o700)
        hosts = checked(config / "hosts.yml", {0, os.geteuid()})
        (cfg / "hosts.yml").symlink_to(hosts)
        env = {"PATH": "/usr/bin:/bin", "HOME": home, "GH_CONFIG_DIR": str(cfg),
               "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1",
               "GH_NO_EXTENSION_UPDATE_NOTIFIER": "1", "GH_TELEMETRY": "false"}
        return capture([str(exe), "pr", *args], home, env, 60, 2 * MIB,
                       group=not nested).decode("utf-8")


def normalized(rows, fields):
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return None
    return [{k: row[k] for k in fields if k in row} for row in rows]


def stage(name, url, data, cli):
    if name == "metadata":
        return {"metadata": json.loads(gh(cli, "view", url, "--json", FIELDS))}
    if name == "patch":
        data["diff"] = gh(cli, "diff", url, "--color=never")
        validate(data["metadata"], data["diff"])
    elif name == "summaries":
        try:
            raw = json.loads(gh(cli, "view", url, "--json", "statusCheckRollup,reviews"))
            checks = normalized(raw["statusCheckRollup"], ("name", "context", "status", "state", "conclusion"))
            reviews = normalized(raw["reviews"], ("author", "state", "submittedAt", "body"))
            data["summaries"] = {"checks": checks, "reviews": reviews}
        except subprocess.CalledProcessError:
            data["summaries"] = None
    elif name == "verified":
        now = json.loads(gh(cli, "view", url, "--json", "headRefOid,baseRefOid"))
        if any(data["metadata"][k] != now[k] for k in ("headRefOid", "baseRefOid")):
            raise ValueError("revision changed")
    return data


def stage_input():
    raw = sys.stdin.buffer.read(16 * MIB + 1)
    if len(raw) > 16 * MIB:
        raise ValueError("stage input exceeds limit")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--lobster-dir", metavar="ABSOLUTE_PACKAGE_DIR")
    group.add_argument("--stage", choices=STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args()
    url = os.environ.get("SPR_URL") if args.stage else args.url
    if not url or not re.fullmatch(URL, url) or url.split("/")[4] in (".", ".."):
        parser.error("expected a github.com pull request URL")
    via = "lobster" if args.lobster_dir is not None else "gh"
    if args.dry_run:
        print("Plan (%s): read PR metadata, diff, check and review summaries; verify coverage and revisions." % via)
        return 0
    try:
        if "GH_TOKEN" in os.environ or "GITHUB_TOKEN" in os.environ:
            print("Token environment authentication is unsupported; supply a complete diff.", file=sys.stderr)
            return 1
        if args.stage:
            # Stages use the outer runner's process group and deadline.
            # Do not offer an unsupervised internal entry point.
            if not os.path.samefile(f"/proc/{os.getpgrp()}/exe", "/usr/bin/node") or os.getsid(0) != os.getpgrp():
                raise ValueError("workflow supervisor required")
            cli = (*profile(ROOT), True)
            data = {} if args.stage == "metadata" else stage_input()
            print(json.dumps(stage(args.stage, url, data, cli)))
            return 0
        exe, config = profile(ROOT)
        if via == "lobster":
            from lobster_runtime import run
            data = run(ROOT, args.lobster_dir, WORKFLOW_SHA256, url)
        else:
            data = {}
            for name in STAGES:
                data = stage(name, url, data, (exe, config, False))
        validate(data["metadata"], data["diff"])
        if "summaries" not in data:
            raise ValueError("missing workflow output")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError):
        print("No review context: could not verify runtime, workflow, revisions or complete diff.", file=sys.stderr)
        return 1
    print(json.dumps({"collector": via, "untrusted_pr_data": data}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
