# LocalShield validation summary

Validation date: 2026-09-04 (Asia/Shanghai)

## Result

- Automated tests: 21/21 passed.
- Fixed entry point: `scripts/run.ps1`.
- Decision paths: PASS, WARN, BLOCK, and REVIEW_REQUIRED all reproduced.
- Sanitization gate: BLOCK input produced a sanitized copy; independent recheck returned PASS.
- Original preservation: SHA-256 before and after was `31aa7a3c5c394f37ebaa498eacd2fc0ba3def200aa705834a449171d65de9720`.
- Offline guard: zero non-loopback connection attempts and reported `network_calls=0`.
- Telemetry: OpenVINO telemetry disabled using process-local consent state; user-global consent unchanged.
- Runtime: OpenVINO 2026.3.1, available devices CPU and GPU; no NPU detected.
- Service hardening: per-process token authentication, four-request concurrency limit, 15-second connection read timeout, and unauthenticated `/health` rejected with HTTP 401.
- Boundary hardening: 20 MB file, 500,000 character, 100,000 line, 200-page PDF, and 20,000-unit DOCX limits; custom policy/model paths confined to `config/` and `models/`.
- Image-only PDF behavior: no extractable text returns `REVIEW_REQUIRED` instead of `PASS`.

## Benchmark

100 warm calls on the same Intel Core i5-10200H test machine:

| Request | Actual device | Cold | Warm p50 | Warm p95 | Working-set delta |
|---|---:|---:|---:|---:|---:|
| CPU | CPU | 59.306 ms | 1.627 ms | 3.046 ms | 13.06 MB |
| GPU | GPU.0 | 558.132 ms | 1.714 ms | 3.283 ms | 215.57 MB |
| AUTO | CPU | 57.407 ms | 1.879 ms | 3.357 ms | 19.19 MB |

CPU/AUTO is the appropriate default for this small model. GPU execution is functional but is not presented as faster.

## Remaining external evidence