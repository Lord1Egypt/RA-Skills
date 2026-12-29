#!/usr/bin/env python3
"""Run self-test cases through zzrPostman and collect JumpServer logs on failure."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SKILLS = Path.home() / ".cursor" / "skills"
POSTMAN = SKILLS / "zzrPostman调用" / "scripts" / "zzr-postman.js"
JUMP = SKILLS / "zzrJumpServer" / "scripts" / "zzr_jumpserver.py"


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = (proc.stdout or "").strip()
    try:
        data = json.loads(text) if text else {}
    except json.JSONDecodeError:
        data = {"ok": False, "error": text or proc.stderr.strip() or f"exit {proc.returncode}"}
    if proc.returncode and data.get("ok") is not False:
        data["ok"] = False
    return data


def check():
    postman = run(["node", str(POSTMAN), "status"])
    jumpserver = run([sys.executable, str(JUMP), "status"])
    return {
        "ok": bool(postman.get("ok") and jumpserver.get("ok")),
        "postman": {
            "ok": postman.get("ok"),
            "env": postman.get("env"),
            "gray": postman.get("gray"),
            "auth": {
                name: {"configured": item.get("configured"), "session": bool(item.get("session"))}
                for name, item in (postman.get("auth") or {}).items()
            },
        },
        "jumpserver": {
            "ok": jumpserver.get("ok"),
            "configured": jumpserver.get("configured"),
            "session": jumpserver.get("session"),
        },
    }


def judge(case, result):
    expect = case.get("expect") or {}
    response = result.get("response") or {}
    problems = []
    if expect.get("http") is not None and response.get("status") != expect["http"]:
        problems.append(f"HTTP 期望 {expect['http']}，实际 {response.get('status')}")
    if expect.get("code") is not None and str(response.get("code")) != str(expect["code"]):
        problems.append(f"业务码期望 {expect['code']}，实际 {response.get('code')}")
    if not expect and not result.get("ok"):
        problems.append(result.get("error") or response.get("errMsg") or "接口返回失败")
    return problems


def fetch_logs(plan, case, result):
    trace = ((result.get("response") or {}).get("traceId")) or case.get("traceId")
    env = case.get("logEnv") or plan.get("logEnv")
    if not trace or not env:
        return None
    cmd = [sys.executable, str(JUMP), "logs", "--env", env, "--trace", trace, "--limit", "80"]
    service = case.get("logService") or plan.get("logService")
    tag = case.get("logTag") or plan.get("logTag")
    if service:
        cmd.extend(["--service", service])
    if tag:
        cmd.extend(["--tag", tag])
    return run(cmd)


def run_plan(plan):
    cases = plan.get("cases") or []
    rows = []
    for case in cases:
        request = dict(case.get("request") or {})
        if plan.get("gray") and "gray" not in request:
            request["gray"] = plan["gray"]
        tmp = Path(plan.get("workDir") or ".") / ".zzr-case-request.json"
        tmp.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
        result = run(["node", str(POSTMAN), "call", "--request", str(tmp)])
        problems = judge(case, result)
        item = {
            "name": case.get("name") or request.get("path"),
            "ok": not problems,
            "problems": problems,
            "request": result.get("request"),
            "response": {
                "status": (result.get("response") or {}).get("status"),
                "code": (result.get("response") or {}).get("code"),
                "errMsg": (result.get("response") or {}).get("errMsg"),
                "ms": (result.get("response") or {}).get("ms"),
                "traceId": (result.get("response") or {}).get("traceId"),
            },
            "error": result.get("error"),
        }
        if problems:
            logs = fetch_logs(plan, case, result)
            if logs:
                item["logs"] = {
                    "ok": logs.get("ok"),
                    "dir": logs.get("dir"),
                    "matched": logs.get("matched"),
                    "error": logs.get("error"),
                    "lines": (logs.get("lines") or [])[:20],
                }
        rows.append(item)
    if tmp.exists():
        tmp.unlink()
    return {"ok": all(row["ok"] for row in rows), "total": len(rows), "passed": sum(1 for row in rows if row["ok"]), "cases": rows}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--plan", required=True)
    run_parser.add_argument("--out")
    args = parser.parse_args()
    if args.cmd == "check":
        result = check()
    else:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
        result = run_plan(plan)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if getattr(args, "out", None):
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
