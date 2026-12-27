"""Offline deterministic worker. No subprocesses, network or model access."""

import sys
import time
import json

turn, retry, peer = map(int, sys.argv[1:])
task = sys.stdin.buffer.read().decode()
if "[slow]" in task:
    time.sleep(4)
if "[empty]" in task:
    sys.exit(0)
kind, text = "result", '{"total":3}'
if peer:
    kind, text = (
        ("pass", "total verified") if '"total":3' in task else ("reject", "wrong total")
    )
elif "[repeat]" in task or ("[ask]" in task and not turn):
    kind, text = "question", "Count by ID?"
elif (
    "[ask]" in task
    and "by ID" not in task.split("Supervisor input: ")[-1]
    and not retry
):
    kind, text = "result", '{"total":0}'
elif "[bad]" in task and not retry:
    text = "wrong"
print(json.dumps({"kind": kind, "text": text}))
