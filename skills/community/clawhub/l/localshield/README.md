# LocalShield

LocalShield is a Windows local AI Skill that checks files and text immediately before a production Agent uploads, sends, shares, publishes, or commits them. It returns a machine-readable decision and, when possible, a sanitized copy that is checked again before use.

## Quick start

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1 `
  -InputPath .\examples\risky_contract.md `
  -Action send `
  -Destination external_partner `
  -Mode gate `
  -Policy workbuddy_contract_policy `
  -Device AUTO
```

Use only `scripts\run.ps1` as the Agent entry point. The service binds to a loopback address, refuses remote service URLs, and requires a per-process token in `.runtime\server.token`. The token is sent only in the local `X-LocalShield-Token` header. The first setup needs package access; model inference and document processing run locally after setup.

## Outputs

- `PASS`: continue with the original input.
- `WARN`: explain the risk and request confirmation.
- `BLOCK`: stop the original action and use only a sanitized copy whose recheck is `PASS`.
- `REVIEW_REQUIRED`: stop and request manual review.

Audit and sanitized files are written to `outputs\<request_id>\` by default and never replace the original. Sensitive ranges are replaced with `*` characters equal to the original character count. Text-like inputs keep their original extension, DOCX sanitization produces a valid new DOCX while preserving structure and run formatting where supported, and PDF sanitization produces a new PDF with the original page count and layout as the base. DOCX tables use adjacent field labels and first-row column headers, so supplier/customer names, quote IDs, sensitive dates, and monetary values in cells are checked even when the label and value are on different lines. Findings include an unambiguous DOCX `part` such as `body.table1.row2.cell4.paragraph1`.

The semantic model is a secondary signal. The default policy reports only predictions at or above `semantic_min_probability=0.85`; `semantic_auto_redact=false` keeps ambiguous model-only text for manual review instead of masking a whole paragraph. A model-only finding therefore makes a generated copy non-usable until a human reviews it. A scanned or image-only PDF with no extractable text returns `REVIEW_REQUIRED` so it cannot silently pass; a text PDF that cannot be located reliably during redaction also fails closed. A sanitized copy is usable only when `artifacts.sanitized_recheck.usable=true`; otherwise the effective result is `REVIEW_REQUIRED`. The result's `coverage` object reports deterministic/semantic counts and known limitations. `PASS` means the covered-rule recheck passed, not that every possible sensitive entity was proven absent. OpenVINO telemetry is disabled with process-local consent state, without changing the user's global setting.

Use `-RenderHtml` on `scripts\run.ps1` to also generate a self-contained `decision_result.html` evidence panel. To render a previously saved result, run `python scripts\render_result.py path\to\决策结果.json`; without `--output`, the panel is written beside the JSON file. The panel displays only decision summaries, paths by basename, and already masked evidence. It is an auxiliary evidence view, not a host-native UI.

Custom `--policy-path` values are restricted to this Skill's `config\` directory and custom `--model-path` values to `models\`. The parser enforces 20 MB files, 500,000 characters, 100,000 lines, 200 PDF pages, and 20,000 DOCX text units. The service handles at most four inspections concurrently and fails closed on malformed requests or local dependency errors. `.runtime\` (including `server.token` and `server.log`), `outputs\`, and Python caches are runtime-only and must not be included in a release archive.

## Validation

```powershell
.\tests\test.ps1
.\.runtime\venv\Scripts\python.exe .\tests\benchmark_local.py --calls 100
.\.runtime\venv\Scripts\python.exe .\tests\offline_smoke.py
.\.runtime\venv\Scripts\python.exe .\tests\generate_gate_evidence.py
```

See `references\workbuddy_integration.md` for the WorkBuddy prompt and evidence sequence. The competition submission must include real host screenshots or recording; command-line tests are not a substitute.

## License

Apache License 2.0. See `LICENSE`.