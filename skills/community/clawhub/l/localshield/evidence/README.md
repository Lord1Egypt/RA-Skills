# Validation evidence

This directory contains machine-generated local evidence used by the technical article:

- `device_probe.json`: detected CPU, GPU, NPU, and OpenVINO devices.
- `benchmark_openvino.json`: cold and warm CPU/GPU/AUTO measurements.
- `offline_smoke.json`: application-level non-loopback socket guard result.
- `gate_result.json`: fixed scenario decision, masked findings, runtime backend, and sanitized recheck.
- `gate_artifacts/`: sanitized file and masked audit JSON produced through the fixed entry point.
- `validation_summary.md`: concise interpretation and test coverage.

These files do not replace the competition's required production-Agent evidence. Before publication, add real WorkBuddy screenshots or recording showing the prompt, generated Skill call, decision, sanitized artifact, and WorkBuddy's next action. Never fabricate host screenshots.