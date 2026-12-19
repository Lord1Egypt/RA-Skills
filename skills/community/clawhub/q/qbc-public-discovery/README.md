<!-- SPDX-License-Identifier: MIT-0 -->

# QBC public discovery · 0.1.0

A small read-only resource verifier for operators and agents. It checks four fixed public pages, extracts the HTML title and description, and records HTTP status, UTC observation time, complete-body SHA-256 and a conservative scope label. It supports evidence-backed navigation without treating a web page as permission to act.

Run `python3 scripts/discover.py`. A subset uses `--resource` with the names in SKILL.md. Output is JSON on stdout. No installation, credentials, environment configuration, account, SDK or browser session is required. The executable never writes files.

| Resource | Exact public path | Declared scope |
|---|---|---|
| memory-vault | `/en/memory-vault` | public reading |
| network-models | `/en/network/models` | collaboration model in preparation |
| pizarra | `/en/resolver` | pilot interface in preparation |
| network-discover | `/en/network/discover` | public discovery |

The host is exactly `www.quebolacoin.com`, HTTPS port443. No arbitrary URL, query, redirect, proxy, form, Cookie or Authorization header is accepted. Maximum4 GETs/run, 262144bytes/response, 5seconds/worker and25seconds/run. Each worker is a bounded child process; timeout terminates and joins that process. A timeout remains unverified and is never retried automatically. No private page or endpoint is included.

`body_sha256` covers a complete received body only. Incomplete/oversized results retain a null hash. HTML metadata may be stale or adversarial. Scope labels are conservative package declarations; neither HTTP200 nor text returned by a site establishes identity, eligibility, commercial readiness or permission. Financial execution authority is always false.

Tests run with `python3 -m unittest discover -s tests -v`; they use synthetic HTTP objects and a real local sleeping child for timeout behavior. The separate smoke receipt records the actual public reads. No OpenClaw installation/runtime or ClawHub validation/publishing was performed.

The owner approved MIT-0 solely for the four files in this package: `SKILL.md`, `README.md`, `scripts/discover.py` and `tests/test_discover.py`. No company logo, image or other brand asset is included or licensed by this grant. Version 0.1.0 is prepared for publication; it has not been published or tested in a native OpenClaw runtime. Registry acceptance is not claimed.

## License — MIT No Attribution (MIT-0)

Copyright ©2026 QUE BOLA COIN LLC

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Official format/publication references: [Skill format](https://docs.openclaw.ai/clawhub/skill-format), [Publishing](https://docs.openclaw.ai/clawhub/publishing). These links establish packaging requirements, not endorsement or approval of this package.
