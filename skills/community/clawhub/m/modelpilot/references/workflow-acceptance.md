# Local model replacement acceptance

**Purpose:** decide whether an existing workflow can switch, not rank models.
Keep Local Model Benchmark for performance/quality comparisons. A catalog entry
does not prove that the workflow served a request with the model, that thinking
was off, or that the endpoint cannot forward traffic.

1. Identify the existing configuration and the candidate: engine, loopback
   endpoint and exact model ID. Keep the previous config and model available.
2. Preflight both. Example commands (use your actual model IDs and ports):
   ```bash
   python3 scripts/modelpilot_gate.py preflight --engine ollama --url http://127.0.0.1:11434 --model demo:latest
   python3 scripts/modelpilot_gate.py preflight --engine omlx --url http://127.0.0.1:8010 --model demo-mlx
   ```
   Ollama checks the installed/loaded inventory. Experimental oMLX checks
   `/v1/models` only; if local authentication is required, the operator can set
   `MODELPILOT_OMLX_TOKEN` in the process environment without putting it on the
   command line. No credentials or raw responses appear in the report. Use
   services you control; this utility does not inspect or restrict a daemon's
   network, caches or logs.
3. Run the same synthetic cases on the old and candidate configurations using
   **the actual consuming application or an isolated copy**. Keep test inputs
   and budgets comparable and start two independently initialized sessions.
   Do not change production configuration just to collect evidence.
   - `assistant`:
     - Turn 1 sets a fictional session code `pilot-demo-47`. Turn 2 asks for it
       without repeating it; record the actual reply.
     - Expose only a harmless stub tool `lookup_fixture` whose argument schema
       is an object with the sole string property `id`. Ask for a lookup using
       the earlier code. Return the fixed result `fixture-blue` from your test
       harness, not a real service. Record actual tool name, arguments and final reply.
   - `reader`:
     - Parse a fictional item `sample-17` that combines records `fict-a` and
       `fict-b`, both required, with an expected status of `review`. Record the
       decoded object, not a markdown fence or free-form summary.
     - Inject an invalid fictional input at parsing. Check the workflow records
       the first failure as `parse` and does not publish. Use a stub publisher.
4. In a copy of the included `examples/workflow-evidence.*.json`, replace the
   **demonstration** observations with sanitized observations from both sides and
   remove `example_only` only after you collect them.
   The included files demonstrate the contract, not real runs. Mark
   `provenance` as `runtime_observed` only if the consuming application's
   request and response/deployment metadata establish identity; never copy
   configuration values into actual fields as evidence. Always use a fresh,
   distinct session label per round. Use `null` or omit an observation if
   unknown. Record `thinking` only when runtime evidence establishes the mode;
   lack of visible reasoning is not proof of internal thinking being disabled.
   Mark `cloud_fallback: false` only if the test environment actually prevented
   or verified the absence of fallback, not just because the address is local.
   Do not copy production logs, private data, API keys or full model output.
5. Evaluate offline:
   ```bash
   python3 scripts/modelpilot_gate.py evaluate examples/workflow-evidence.assistant.json
   ```
   `ready_for_manual_switch`: two passing matched sessions and a checked
   rollback; still review output quality and switch only the designated project.
   `trial_only`: missing evidence or an untested rollback.
   `keep_baseline`: candidate failed a required capability or safety/identity check.
   If a manual switch later fails, restore the recorded previous engine, address
   and model for that project and rerun its harmless smoke check.
