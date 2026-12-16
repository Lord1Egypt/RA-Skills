# Runseal: integration patterns

Companion reference for the `runseal` skill. Everything here was
run against runsealtech 0.6.3. Every receipt these patterns
produce is an AER-1 receipt, and every pattern shares the
core's metering as of runsealtech 0.6.6: the first 25 runs per
install seal free, run 26 stops until a license is installed
(claim it at https://runseal.tech/claim after paying). A
project's first 25 receipts can also be watched free for 72
hours from enrollment under the watched-record trial:
re-verified daily, ending at 72 hours or the 25th enrolled
receipt, whichever comes first; then monitoring pauses and a
paid plan resumes it; no card; enroll by email to
rambozambo@muse.ai with the subject Runseal trial enrollment,
or with the enrollment form on the home and pricing pages.

## The Python pattern (tested)

```python
from runseal import Refusal, Sandbox, verify_receipt

sandbox = Sandbox.create(timeout=60)
try:
    execution = sandbox.run_code("print(6 * 7)", language="python")
except Refusal:
    # The taste is spent on this install. Surface the refusal text to
    # the user (it carries prices, checkout links and the claim steps)
    # and stop; do not work around the counter.
    raise

run = execution.run
assert run["stdout"] == "42\n"
receipt = execution.receipt
ok, messages = verify_receipt(receipt)
assert ok, messages
```

Notes:

- `Sandbox(timeout=60, vcpu=2, memory_gib=4, profile="standard")` is the
  constructor; `Sandbox.create(...)` is the classmethod the integrations
  use. The run shape (2 vCPU, 4 GiB) is recorded in every receipt.
- `run_code(code, language="python", inputs=None, timeout=None,
  grader_code=None, grader_language=None, manifest_id=None,
  task_id=None, agent=None)` returns an Execution with `.run` (a dict:
  stdout, stderr, exit_code, outcome, and the rest of the run record),
  `.receipt` (the receipt dict) and `.receipt_json`.
- A guest program that fails still seals an authentic receipt: the
  verdict attests the record, and the record states the failure.
- JavaScript works the same way with `language="javascript"`. Any other
  language is an error before anything runs; nothing is sealed for a
  run that did not happen.

## The eval pattern (CLI form)

```bash
# candidate writes answer.txt; the grader runs host-side after the
# candidate exits and never meets the candidate
python3 -m runseal run candidate.py --grader grader.py --inputs '{"numbers": [1, 2, 3]}' --out eval-receipt.json
python3 -m runseal verify eval-receipt.json

# pre-register a benchmark, then prove the pack covers exactly it
python3 -m runseal manifest create --tasks tasks.json --grader grader.py --out manifest.json
python3 -m runseal run candidate.py --manifest manifest.json --task 0 --inputs '{"numbers": [1, 2, 3]}' --out r0.json
python3 -m runseal evidence-pack r0.json --manifest manifest.json --out pack.json
python3 -m runseal verify-pack pack.json
```

## The wall, exactly

Measured on runsealtech 0.6.6: 25 `run_code` calls seal; the 26th raises
`runseal.license.Refusal` (also importable as `runseal.Refusal`) before
executing anything, and no receipt is written for the refused call. The
exception's text is the whole claim path:

- the plans and one-tap pay-once checkouts: Starter $12 once (500
  sealed runs a month), Pro $49 once (5,000 a month), Eval $299 once
  (unlimited);
- the watched layer every plan carries (a named collection page, daily
  re-verification, a dated record that starts at enrollment and cannot
  be backdated);
- the claim: the claim page (the refusal carries the claim page
  address, https://runseal.tech/claim, where the buyer enters the
  plan, the email they paid with, the amount and the transaction ID
  on the PayPal receipt, and downloads the license in the same
  visit);
- activation: the license file downloads on the claim page, and
  `runseal activate license.json` installs it (the bulk verify
  enrollment token rides inside the same file); the next run seals.

The CLI prints the same refusal and the MCP server returns it; the
counter is one per RUNSEAL_HOME across CLI, library, MCP and the
integration packages. Verification (`verify`, `verify-pack`, `publish`,
`regrade`) is never metered.

## Framework wiring, one line each

- CrewAI: install `crewai-runseal` 0.1.2; `tools=[RunsealCodeTool(receipts_dir="receipts")]` on the agent.
- AutoGen: install `autogen-runseal` 0.1.2; pass the package's Runseal
  executor where the agent takes a code executor.
- smolagents: install `smolagents-runseal` 0.1.2; pass the package's
  executor to the CodeAgent.
- Pydantic AI: install `pydantic-ai-runseal` 0.1.2; use the package's
  workspace backend / capability so agent shell work runs sealed.
- LangChain Deep Agents: install `langchain-runseal` 0.1.8; the package
  registers a Deep Agents Code sandbox provider named `runseal`, and
  ships `RunsealSandbox` as a deepagents backend.
- LlamaIndex: install `llamaindex-runseal` 0.1.1; add
  `RunsealCodeTool(receipts_dir="receipts")` to the agent's tools list.
- Inspect AI: `sandbox="runseal"` after installing `inspect-runseal`
  0.1.7.
- OpenAI Agents SDK: install `openai-agents-runseal` 0.1.10; pass the
  package's `RunsealSandboxClient` through the sandbox run config.

Each package's README first example runs with no model and no API key;
run it once after installing to prove the wiring seals before building
on it.
