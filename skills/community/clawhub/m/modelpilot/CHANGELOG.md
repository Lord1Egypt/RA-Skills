# Changelog

## 1.6.0

- Add read-only Ollama preflight and experimental oMLX catalog checks.
- Add separate two-round workflow acceptance for synthetic assistant and reader tasks, with manual rollback guidance.
- Preserve the Ollama benchmark and its report format. Use the loopback API and reject unknown or remote-backed models rather than invoking a CLI that can pull a model.
- No automatic deployment, deletion, cloud fallback or uploads. Model discovery does not attest to server identity or network isolation.
