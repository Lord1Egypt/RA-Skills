# Tavily Search Pro Native Node Changelog

Full historical changelog for `tavily-search-pro-native-node`. SKILL.md intentionally keeps only the two latest version entries inline.

- `1.0.67`: Preserve received HTTP 429 and Retry-After when response body reads fail or time out; add offline search/extract retry, exhaustion, no-retry and usage-accounting regressions. Existing reliability fix only; no new functionality.

- `1.0.66`: Require separate exact owner approval for public-registry publish/update/sync and for manual usage.log rotation/deletion. Documentation only; CLI and self-test bytes unchanged, no new functionality.

- `1.0.65`: Separate send approval from local retention for approved unknown-sensitivity requests and classify all outbound fields including include/exclude domains. Documentation regressions only; production CLI unchanged.

- `1.0.64`: Keep partial-failure URL/error fields optional while rejecting wrong present types; validate optional answer, published_date and response_time fields. Add fresh/cache and fallback controls; no new functionality.

- `1.0.63`: Validate usage records before stats aggregation, validate usable result URLs and optional field types on fresh/cache paths, and treat future-dated cache entries as misses. Add focused offline regressions; no new functionality.

- `1.0.62`: Fail closed on cached JSON null, reject hardlinked entries during whole-cache-clear preflight, and keep rejected extract URL diagnostics independent of API-key reads. Add focused offline and real-link regressions; no new functionality.

- `1.0.61`: Give known privacy-typo refusal precedence over search help; preserve non-retryable HTTP status when its response body fails. Add offline combined-flag and search/extract body-failure regressions; clarify existing cache outcomes. No new functionality.

- `1.0.60`: Keep known malformed privacy-flag refusal entirely pre-key by emitting only its fixed diagnostic; guard the existing isolated typo probes against key-property reads. No cache behavior change or new functionality.

- `1.0.59`: Reject the two known single-hyphen privacy typos before search key/state/transport; use content-free malformed-cache diagnostics; narrow URL-userinfo guarantees and declare Node. Add isolated no-spend regressions; no new functionality.

- `1.0.58`: Reject detected hardlinked cache/log paths and write descriptors before overwrite/append; add isolated no-spend link and descriptor-check regressions. Security repair only; no new commands or functionality.

- `1.0.57`: Align both publish-check lead-ins with the existing isolated self-test and identify its existing no-key coverage; remove contradictory requests for separate inspection/smoke commands. Documentation only; production and self-test script bytes unchanged, no new functionality.

- `1.0.56`: Precisely scope the single-hyphen typo warning to search query parsing and note extract URL refusal. Documentation clarification within the approved privacy-flag guidance; production and self-test scripts unchanged, no new functionality.

- `1.0.55`: Warn about mistyped single-hyphen privacy switches, align compact retry guidance with existing network-error/timeout retries, and remove normal-home state-inspection commands from copyable check blocks in favor of the existing isolated self-test. Documentation only; production and self-test script bytes unchanged, no new functionality.

- `1.0.54`: Align local source version wording and add a consistency assertion; disclose best-effort state writes and usage-log hardlink limits. Docs/tests only; production CLI bytes unchanged, no new functionality.

- `1.0.53`: Correct help flag grouping and stats output documentation; disclose platform-dependent directory metadata visibility; use literal test environment names and normalize historical changelog ordering. No production behavior or functionality changes.

- `1.0.52`: Deny unexpected fetch in every self-test subprocess independently of credential/mock validation, while retaining explicit offline fixture transports. Clarify invocation, mock evidence, local version, URL/cache guard limits, retry estimates and Unicode guidance. No production CLI behavior changes.

- `1.0.51`: Qualify possible scanner warnings as findings requiring source review, not clearance; describe cache credit savings as local estimates rather than provider billing. Wording only; no functionality changes.

- `1.0.50`: Intercept transport independently in both invalid-key self-tests and require zero fetch calls while retaining validation-error assertions. Test isolation only; production behavior unchanged.

- `1.0.49`: Correct existing-public posture wording; disclose cache-info state creation and sensitive-URL limits; label credit figures as local estimates. Wording only; no functionality changes.

- `1.0.48`: Require exactly one cache-clear-only `--confirm-cache-clear` opt-in before cache access/deletion; preserve separate human approval procedure, clarify flag limits, and add offline refusal/preservation regressions.

- `1.0.47`: Clarify human approval, safe argv, Node requirements, isolated checks, plaintext state, retry stop rules, estimate/JSON output, and hardlink limits; reject search help flags before key loading or transport and add no-spend regressions.

- `1.0.46`: Clarify mock/cache, path disclosure, approval, local extract estimates and output limits; add isolated partial-clear and honest self-test totals. Runtime changes are version/help text only.

- `1.0.45`: Keep successful active offline mock responses out of ordinary cache and estimated-credit logs; bound cache-clear filesystem-error diagnostics. Failed mock attempts retain existing error logging.

- `1.0.44`: Make `--ttl 0` bypass every cache read, including future-dated entries; mark active offline mock transport on stderr and document the hook.

- `1.0.43`: Isolate cache-hit regressions from network, reject extract URLs with raw control/whitespace, and count malformed 2xx responses as zero-estimate errors; disclose retry estimate limits.

- `1.0.42`: Bound timeout and 429 waits; count network errors, reject trailing-dot localhost, align sensitive-call guidance, and make symlink regressions explicitly skippable.

- `1.0.41`: Make cache inspection fail visibly on unsafe or uninspectable hash-named entries instead of returning a partial summary; add offline regressions.

- `1.0.40`: Reject dangling cache-root symlinks during cache clear; refuse unavailable stats/cache inspection instead of reporting zeros. Add offline regressions.

- `1.0.39`: Reject dangling final-file symlinks for routine cache/log writes, use exclusive creation and no-follow opening where supported, and add offline regressions. Parent-directory races remain outside this guarantee.

- `1.0.38`: Clarify that usage entries apply to search/extract calls with logging enabled; help, stats and cache commands do not log queries. Documentation only; no functionality change.

- `1.0.37`: Port existing Basic safety fixes: refuse redirects, redact exact API-key echoes, validate response containers, retain body-read timeouts, bound search days, and document argv/filter limitations. Preserve Pro search/extract/cache/stats/backoff; no new functionality.

- `1.0.36`: Add runtime help-text polish that explicitly says `search` and `extract` require `TAVILY_API_KEY` and send queries/URLs to Tavily; no behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.35`: Harden routine cache/log reads and writes against symlink-indirected persistent-state directories/files, align security prose with local cache/log reads, and add no-spend regression tests proving normal search cannot redirect `usage.log` or cache-entry writes through pre-existing symlinks. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.34`: Remove the remaining overbroad Windows-indirection wording from the changelog so public source wording matches the symlink-only source/test evidence; no runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.33`: Complete the symlink-only wording alignment by updating the runtime refusal message and changelog; no cache-clear behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.32`: Narrow public `cache clear` documentation from overbroad Windows-indirection wording to symlink-indirection so the wording matches source/test evidence; no runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.31`: Harden `cache clear` with cache-root containment checks, symlink-indirection refusal, hash-named regular cache-file deletion only, non-cache-entry skipping, truthful partial-failure reporting, and temp-home self-test regressions. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.30`: Polish security wording so `--no-log` guidance explicitly applies to approved sensitive external calls, preserving fail-closed handling for unknown/unapproved sensitive material. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.29`: Expand risk metadata/prose to include approval-gated local cache deletion, make `privacy_sensitivity: unknown` fail closed before outbound Tavily search/extract, and add static self-test assertions for those public-candidate safety requirements. No runtime search/extract behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.28`: Sanitize local/private extract URL errors so rejected localhost/private/link-local/ULA URLs are not echoed to stderr/log-support pastes; add path/query no-echo regression coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.27`: Sanitize credential-bearing extract URL errors so rejected username/password userinfo inputs are not echoed to stderr/log-support pastes; add no-echo regression coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.26`: Tighten extract URL validation to reject credential-bearing URLs with username/password userinfo before API key load/Tavily transmission; clarify user-supplied query/URL transmission wording and add regression coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.25`: Tighten extract URL validation to reject raw backslash characters before URL parsing, preventing parser repair of backslash authority/path forms before API key load/Tavily transmission; add regression coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.24`: Tighten extract URL validation to require raw conventional `http://` or `https://` URLs with a host, preventing URL-parser repair of slashless, one-slash, extra-slash, or backslash-ish HTTP(S) inputs before API key load/Tavily transmission; add regression coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.23`: Polish extract validation so malformed or non-HTTP(S) URL arguments fail as invalid before API key load/Tavily transmission, and add no-key regression coverage for malformed HTTP/IPv6 and non-HTTP protocol cases. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.22`: Polish extract URL guard to reject IPv6 unspecified literals (`::` and expanded all-zero form) before API key load/Tavily transmission and add self-test coverage. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.21`: Fix extract URL guard to reject IPv4-mapped IPv6 private/local/link-local addresses before API key load/Tavily transmission, add `0.0.0.0` refusal, and add self-test coverage for mapped loopback/RFC1918/link-local plus mapped public DNS allow-through-to-no-key behavior. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.20`: Add ClawHub/OpenClaw runtime metadata for required `TAVILY_API_KEY`, including `requires.env`, `primaryEnv`, and `envVars`, so declared requirements match the script's env-key behavior. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.19`: Neutralize approval/process wording in header, classification, and changelog notes. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.18`: Normalize prior changelog wording. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.17`: Remove person-specific wording from prior changelog notes. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.16`: Clarify ClawHub candidate posture in the header and document that local/private URL refusal is a best-effort guardrail for obvious mistaken extract targets, not a complete SSRF boundary. No runtime behavior change. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.15`: Input-validation polish: restrict IPv6 ULA `fc00::/7` refusal to actual IPv6 literals so public DNS names beginning with `fc`/`fd` are not overblocked, while retaining ULA and link-local refusal before API key load/Tavily transmission. Adds self-test coverage for ULA and public `fc*`/`fd*` hostnames. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.14`: Input-validation polish: correctly block the full IPv6 link-local `fe80::/10` range (`fe80` through `febf`) before API key load/Tavily transmission and add self-test coverage for boundary examples. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.13`: Input-validation polish: block IPv6 link-local `fe80::/10` extract URLs before API key load/Tavily transmission, add self-test coverage, and align frontmatter description with source wording. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.12`: Polish source wording from “toolkit” to web search, clarify estimated credit labels/docs, document `--ttl 0` cache-read semantics and default `cache` behavior, reject local/private extract URLs before Tavily transmission, and avoid standing publishability wording. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.11`: Version refresh; no runtime behavior change.

- `1.0.10`: Gate `TAVILY_PRO_MOCK_JSON` behind `TAVILY_PRO_SELFTEST=1`, add inert-hook regression, and reject unexpected `cache clear` arguments.

- `1.0.9`: Add request timeout support, strict `stats`/`cache info` argument rejection, and no-spend self-tests.

- `1.0.8`: Tighten public docs for cache-key precision and retry-attempt wording.

- `1.0.7`: Document that cache entries are request-scoped, not API-account-scoped, so shared OS profiles may share cached results.

- `1.0.6`: Add frontmatter version metadata and align reference docs so `cache clear` is consistently marked as local deletion requiring explicit approval.

- `1.0.5`: Public package wording/metadata cleanup; cache/log/security behavior unchanged.
