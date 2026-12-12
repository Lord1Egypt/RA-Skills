# Changelog

## 2.1.0 — 2026-08-22

- Renamed the skill to `local-doc-desensitize` per the official
  `local-<function>` directory convention.
- Added OpenVINO device selection (`--device auto|cpu|gpu|npu`,
  `DESENSITIZE_OCR_DEVICE`): `auto` requests OpenVINO AUTO so AI PC runs
  prefer NPU/GPU; failed device requests fall back to engine defaults.
- Doctor, serve health check and detection JSON now record requested device,
  effective device and `devices_available` evidence.
- Aligned `info.json`/`meta.json` with the local-ai-skill-authoring schema
  (`venv_name`, `python_version`, `mem_need_gb`, `server_alive_timeout`,
  `models[]`; `display_description`, `detail_describe`, `icon`, `author`).
- Added `install-env.ps1` and a bootstrapping `run.ps1`: venv under
  `%USERPROFILE%\.openvino\venv\`, uv preferred, mirror-first pip install
  with public PyPI fallback and OpenVINO→ONNX profile fallback.
- Added `assets/icon.svg`, metadata/contract tests, exit-code mapping and the
  HTTP-vs-named-pipe architecture note in README.

## 2.0.0 — 2026-08-22

- Migrated OCR integration to the maintained unified RapidOCR API.
- Added OpenVINO-first, ONNX Runtime fallback and text-only fallback profiles.
- Added per-image OpenVINO quality fallback when ONNX recovers otherwise empty results.
- Added runtime diagnostics and actual OCR backend evidence.
- Added localhost-only privacy defaults for LLM and OCR endpoints.
- Added OCR confidence routing, Chinese ID checksum and Luhn validation.
- Added source SHA-256 binding and safe temporary-directory cleanup.
- Replaced editable PowerPoint image overlays with source-pixel replacement.
- Replaced incremental PDF saves with full garbage-collected rewrites.
- Added automatic residual verification and structured exit codes.
- Added safe multi-document uncertain-item confirmation maps.
- Added unified Agent entry points, metadata, tests and evaluation cases.