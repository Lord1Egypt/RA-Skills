"""One offline end-to-end example. Only explicit mock agents."""

import json
from pathlib import Path
import subprocess
import sys


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -I demo.py NEW_DIRECTORY")
    home = Path(sys.argv[1]).resolve()
    home.mkdir(parents=True, exist_ok=False)
    cli = Path(__file__).with_name("agentcrew.py")

    def run(*args):
        raw = subprocess.check_output(
            [sys.executable, "-I", str(cli), "--home", str(home), *map(str, args)],
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return json.loads(raw.splitlines()[-1])

    run("init")
    run(
        "add",
        "sample",
        "整理活动报名表（编号 A、A、B、C），去掉重复记录后统计实际人数 [ask] [bad]",
        "--agent",
        "mock",
        "--peer",
        "mock-peer",
        "--json-object",
    )
    run("run")
    q = run("show", "sample")
    if q["state"] != "waiting":
        raise RuntimeError("question missing")
    run("answer", "sample", q["events"][-1]["seq"], "按唯一编号去重统计（by ID）")
    run("run")
    if run("show", "sample")["state"] != "failed":
        raise RuntimeError("bad output accepted")
    run("reject", "sample", "上次提交格式不规范，请按要求重新输出去重后的总人数")
    run("run")
    run("review", "sample")
    report = run("run")
    j = run("show", "sample")
    result = json.loads((home / j["artifact"]).read_text(encoding="utf-8"))
    if (
        result != {"total": len(set("AABC"))}
        or not j["reviewed"]
        or report["policy"]["used"]
    ):
        raise RuntimeError("offline check failed")
    run("approve", "sample", j["hash"], "人工复核 A、B、C 共 3 人，人数与去重规则一致")
    final = run("show", "sample")
    print(
        json.dumps(
            {
                "simulation": True,
                "events": [e["kind"] for e in final["events"]],
                "state": final["state"],
                "result": result,
                "live_launches": report["policy"]["used"],
            }
        )
    )


if __name__ == "__main__":
    main()
