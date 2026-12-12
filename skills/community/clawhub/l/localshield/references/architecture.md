# LocalShield architecture

## Boundary

The host Agent interprets user intent and decides that a file or text is about to leave the local boundary. LocalShield is called as a preflight Skill. It does not claim system-level network interception.

## Runtime components

```text
Host Agent
  -> scripts/run.ps1
  -> scripts/client.py (short-lived JSON client)
  -> 127.0.0.1:8765 /inspect
  -> scripts/server.py (long-lived service)
  -> localshield_core.py
       -> parser
       -> deterministic rules (including DOCX/PDF table key-value context)
       -> trained local logistic-regression semantic model
            -> OpenVINO graph when installed
            -> Python CPU baseline otherwise
       -> policy evaluation
       -> redactor + audit writer
```

The localhost service is deliberately bound to `127.0.0.1`. The client starts it on demand and reuses the warm process for subsequent calls. Each process receives a cryptographically random token through `LOCALSHIELD_SERVER_TOKEN`; the client stores it in `.runtime/server.token` with a best-effort owner-only permission and sends it in `X-LocalShield-Token`. `/health` and `/inspect` both require the token. The service limits request bodies to 2 MB, applies a 15-second connection read timeout, and processes at most four inspections concurrently.

Runtime files are not product data: `.runtime/server.token`, `.runtime/server.log`, `outputs/`, and Python caches must be excluded from release archives. Inspection artifacts are written to `outputs/<request_id>/` using atomic replacement, so a retry or concurrent request cannot overwrite another request's audit or sanitized file.

## Decision model

```text
risk_score = sum(severity_weight * confidence * action_factor * destination_factor)

critical finding or score >= block_score -> BLOCK
score >= warn_score                      -> WARN
otherwise                                -> PASS
```

`audit` mode reports the computed decision as `decision` but exposes `effective_decision=\"AUDIT\"`. `gate` is the default submission mode.

## Local model contract

`models/context-risk-v2.json` is a trained bilingual logistic-regression classifier using word and character n-grams. The included 100-record synthetic training set and deterministic training script reproduce the artifact. Its held-out metrics are accuracy 0.90, precision 0.8333, recall 1.00, and F1 0.9091. It adds contextual evidence when a line includes confidential business language that a regular expression cannot confidently classify. The policy threshold `semantic_min_probability` (default `0.85`) prevents low-confidence semantic noise from becoming findings. Semantic-only findings are non-redacting by default (`semantic_auto_redact=false`) and require manual review; enabling that policy switch explicitly allows full-unit masking. `openvino_semantic.py` constructs an OpenVINO graph for the classifier when OpenVINO is installed; otherwise it executes the same weights with the Python CPU baseline.

Use `AUTO` by default. The response must disclose `openvino_installed`, `available_devices`, `requested_device`, `selected_device`, `device_fallback`, and any runtime error. Never infer NPU availability from the machine marketing name; use the OpenVINO device list and the hardware probe.

## Privacy invariants

- The original file is read-only from LocalShield's perspective.
- Raw matched values are masked before they enter response or audit JSON.
- No network client exists in the core module.
- OpenVINO telemetry is forced off through process-local consent state; the user's global OpenVINO consent file is not changed.
- Both client and server reject non-loopback addresses.
- Failed parsing, missing policy, missing model, or service errors produce `REVIEW_REQUIRED`.

Input and configuration boundaries are enforced before analysis. Files are read through one open handle and capped at 20 MB; text is capped at 500,000 characters and 100,000 lines; PDFs at 200 pages; and DOCX at 20,000 text units. A caller-supplied policy must resolve below `config/`, and a caller-supplied model below `models/`. Image-only or otherwise non-extractable PDFs raise `PDF_TEXT_UNAVAILABLE` and fail closed as `REVIEW_REQUIRED`.

For a sanitized artifact, LocalShield replaces each sensitive range with `*` characters equal to the original character count, then performs an independent second scan and a finding/output consistency check. The deterministic layer includes bank accounts, unified social credit codes, and certificate identifiers. Text-like outputs keep their input extension. DOCX output remains a valid Office document and preserves paragraph/table/header/footer structure plus run formatting where python-docx exposes it. DOCX and text-PDF extraction retain table field-label and value context so values can be redacted without destroying labels. Policy keywords redact only their matched span; structural table labels are retained. PDF output remains a PDF with the original pages and dimensions as the base; redaction is performed against the original page text and fails closed if a finding cannot be located reliably. The artifact is marked `usable` only for a `PASS`; any unresolved non-redacting semantic finding, failed redaction target, or residual post-sanitization finding forces `REVIEW_REQUIRED`. The JSON `analysis_metrics` separates original-input counts/scores from post-sanitization counts/scores, while `finding_output_consistency` records per-finding removal status without raw values. The JSON `coverage` object records detector counts and known blind spots; `PASS` is explicitly limited to the implemented coverage.

The optional `scripts/render_result.py` renderer converts a saved LocalShield decision JSON into a self-contained HTML evidence panel. `run.ps1 -RenderHtml` invokes the same renderer after the inspection and adds `artifacts.result_panel_html` to the returned JSON. The renderer HTML-escapes untrusted fields, shows file names rather than local paths, uses no external resources, and never reconstructs original content; it must be presented as an auxiliary evidence view rather than a native host interface.

## Measured runtime

The development PC exposes OpenVINO `CPU` and `GPU`; no NPU was detected. On 100 warm calls, CPU p50 was 1.627 ms and p95 was 3.046 ms. GPU p50 was 1.714 ms and p95 was 3.283 ms, with substantially higher cold-start time and memory. `AUTO` selected CPU. For this small linear model, CPU/AUTO is therefore the recommended production default; GPU compatibility is retained for larger future models.