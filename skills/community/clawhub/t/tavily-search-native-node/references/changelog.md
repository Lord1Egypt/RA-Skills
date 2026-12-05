# Tavily Search Native Node Changelog

Full historical changelog for `tavily-search-native-node`; the two latest entries are inline in SKILL.md.

- `1.0.47`: Pin non-default news days and zero-fetch rejection of invalid test endpoints; describe domain scoping as intended rather than trusted. Tests/documentation only; runtime and functionality unchanged.

- `1.0.46`: Clarify generic network-error troubleshooting and installation-directory placeholders; move two request-handler assertions into parent tests and pin existing answer/default-topic request fields. Documentation/tests only; runtime and functionality unchanged.

- `1.0.45`: Pin general-topic days omission, exact request credential/shape assertions, and offline containment of the invalid-timeout test; clarify untrusted stderr and valid-only general days handling. Five agreed test/documentation fixes only; runtime unchanged.

- `1.0.44`: Clarify that `--days` is silently ignored for general searches and requires `--topic news` for a date window. Documentation only; runtime, tests, and functionality unchanged.

- `1.0.43`: Clarify exact option/positional parsing and stop-on-option-like-query handling, JSON display safety, formatter limits, endpoint assumptions, help alias, and conditional dates; add focused offline parser/request regression cases. Runtime and functionality unchanged.

- `1.0.42`: Clarify consumed option values versus help, whole-query argv handling, empty/repeated domain filters, exact URL output, and failed/empty-result evidence; scope file-writing claims to the production script. Documentation only; runtime, tests, and functionality unchanged.

- `1.0.41`: Document numeric-value conversion and blank-timeout defaults, option-looking queries and help-as-non-result behavior, and rejected-argument disclosure on stderr. Documentation only; runtime, tests, and functionality unchanged.

- `1.0.40`: Limit the query-echo guarantee to human output and clarify that JSON output is the provider response, which may omit or echo request text. Documentation only; runtime, tests, and functionality unchanged.

- `1.0.39`: Clarify untrusted-query argv handling, lossy human output, verified offline-test baseline and fixture effects, conditional Pro references, and provider-limit caveats. Documentation only; runtime, tests, and search functionality unchanged.

- `1.0.38`: Qualify JSON redaction as parsed-response exact-key replacement with serialization and replacement-marker limitations. Documentation only; runtime, tests, and credential policy unchanged.

- `1.0.37`: Redact exact keys again after human-output and diagnostic normalization so altered echoes cannot reconstruct them. Add focused offline regressions; search parameters unchanged.

- `1.0.36`: Flatten untrusted human-output fields to single lines and reject malformed success response shapes consistently in both output modes. Add focused regressions and clarify credential/output safety; search parameters unchanged.

- `1.0.35`: Validate the raw environment key before trimming, rejecting boundary control characters before requests. Extend zero-fetch malformed-key regressions; search parameters unchanged.

- `1.0.34`: Reject malformed keys before requests, redact and bound single-line error diagnostics, and preserve nested error details. Add offline regression coverage; search parameters unchanged.

- `1.0.33`: Clarify usage, offline checks, dated pricing guidance, and historical change descriptions; simplify test assertion messages. Runtime and test coverage unchanged.

- `1.0.32`: Clarify descriptions of documentation and credential-safety changes. Runtime and tests unchanged.

- `1.0.31`: Align description regression coverage and restrict loopback tests to explicit dummy-key forms with rejection coverage. No new search functionality.

- `1.0.30`: Add regression coverage that mechanically asserts the frontmatter name, description, and risk class. No runtime behavior change.

- `1.0.29`: Strengthen offline redirect-containment regression coverage to assert the redirected origin receives no request at all, not just no forwarded POST body. No runtime behavior change.

- `1.0.28`: Refuse HTTP redirects instead of following them, add offline redirect-containment regression coverage, and document the effective outbound destination boundary. No intended direct Tavily search behavior change.

- `1.0.27`: Polish Retry-After error display so it does not imply every header value is seconds-only. No Tavily API behavior change.

- `1.0.26`: Redact Retry-After response-header values before stderr output, add regression coverage for credential echo through that header, and clarify privacy approval applies to all outbound Tavily request fields.

- `1.0.25`: Strengthen metacharacter query regression coverage to assert exact stdout echo as argv data. No runtime behavior change.

- `1.0.24`: Clarify historical documentation change descriptions. No runtime behavior change.

- `1.0.23`: Simplify historical documentation change descriptions. No runtime behavior change.

- `1.0.22`: Clarify the previous update’s invocation and privacy guidance. No runtime behavior change.

- `1.0.21`: Define a non-shell argv invocation contract, add metacharacter-query regression coverage, make secrets categorically non-sendable, reconcile privacy guidance, expand risk classification for invocation-boundary risk, and soften “real-time data” wording. No production Tavily behavior change.

- `1.0.20`: Soften timeout troubleshooting from “transient” to “may be transient” to avoid overclaiming provider/network causes. No runtime behavior change.

- `1.0.19`: Clarify timeout retry/backoff/escalation guidance. No runtime behavior change.

- `1.0.18`: Clarify documentation: risk class now names query privacy/externalization, JSON/sample output clarify stderr vs stdout behavior, troubleshooting covers 403/5xx cases, and dated pricing text includes a reminder to check current limits. No runtime behavior change.

- `1.0.17`: Add regression coverage that CLI help advertises `--json` as redacted JSON output. No runtime behavior change.

- `1.0.16`: Align CLI/help docs to describe `--json` as redacted JSON output rather than raw/as-is output. No runtime behavior change.

- `1.0.15`: Redact the exact API key from successful JSON object keys as well as values, explicitly redact the human-mode API timing field, add success-response regressions for JSON key echoes and timing-field echoes, and move untrusted external-content guidance into the agent usage body. No intended production search behavior change.

- `1.0.14`: Fail closed when `TAVILY_TEST_ENDPOINT` is paired with a non-dummy-looking API key, redact the exact API key from successful human and JSON output, add 200-success echo regressions for both output modes, clarify frontmatter citation wording, and add untrusted external-content guidance. No intended production search behavior change.

- `1.0.13`: Clarify `TAVILY_TEST_ENDPOINT` must use dummy/local test keys because it receives the Authorization header, and redact the exact API key if a response/error body echoes it. No intended search behavior change.

- `1.0.12`: Clarify package scope, declare `TAVILY_API_KEY` in OpenClaw metadata, add delayed response-body timeout regression coverage, and normalize final line endings; no runtime behavior change.

- `1.0.11`: Refresh public package version metadata; no runtime behavior change.

- `1.0.10`: Clarify that production network calls go only to `api.tavily.com` while tests may use local `127.0.0.1` loopback via `TAVILY_TEST_ENDPOINT`; no runtime behavior change.

- `1.0.9`: Extend timeout coverage through response body reads, document Node.js 18+ runtime requirement, and add populated-key non-leak regression coverage.

- `1.0.8`: Add offline tests, bounded `TAVILY_TIMEOUT_MS` network timeout, and stronger sensitive-query privacy guidance.

- `1.0.7`: Clarify Tavily free-tier wording as API credits/month rather than searches/month.

- `1.0.6`: Reject unknown flags instead of folding them into the query, wrap top-level async failures, handle response-read errors cleanly, and clarify stdout query visibility vs. no file logging.

- `1.0.5`: Add frontmatter version metadata, clarify env-key status wording, and include sanitized representative success output.

- `1.0.4`: Clarify public package wording and metadata; no runtime behavior change.
