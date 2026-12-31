---
name: gatebykey-check
description: Check whether a Python text-chat project can use GateByKey without moving its API key or changing its files. Use for offline compatibility questions.
metadata: {"openclaw":{"requires":{"bins":["git"],"anyBins":["python3","python","py"]}}}
---

# GateByKey compatibility check

Example request “Can I connect this Python app to GateByKey without moving its API key?”

1. Use the user's stopped development checkout or source-only copy. Identify the application root. Keep the GateByKey checkout outside it. Use [the public GateByKey VDS repository](https://github.com/anshin000/gatebykey-vds) and follow [the plan-only instructions](https://github.com/anshin000/gatebykey-vds/blob/main/CLAUDE.md#one-prompt-from-the-app-directory). Review the checkout, record its Git commit and use Python 3.12 or newer.
2. With normal tool approvals, run only `python3 -ISB <reviewed-checkout>/integrate.py --project <app-directory>`. Use `python` or `py -3.12` on Windows if that is how you launch Python 3.12 or newer. Check the interpreter version and quote both paths. Keep the application tree intact. Skip project execution, environment and secret reads, file edits, registration, SSH, MCP migration and model calls. The planner uses no environment values or provider credentials.
3. Report the checked revision, outcome, and file and call counts when available. Stop on `review_required` and report its reason. A supported plan confirms source compatibility. Registration and live connectivity require separate checks.
