# Linear Native Node Changelog

Full historical changelog for `linear-native-node`. SKILL.md intentionally keeps only the two latest version entries inline.

- `1.0.43`: Clarify that an empty filtered issue list does not validate team/state spelling or case; documentation only, 2026-12-02.

- `1.0.42`: Add offline request-shape checks and reject explicitly blank team/state filters and required create/comment text before requests, 2026-12-02.

- `1.0.41`: Verify empty optional create descriptions and scoped issue-list team coherence; suppress returned state names in lookup errors; clarify invocation and write uncertainty, 2026-12-02.

- `1.0.40`: Narrow the direct-endpoint assurance to the initial request and retain the HTTP redirect caveat; documentation only, 2026-12-02.

- `1.0.39`: Complete the full historical changelog with the previously omitted 1.0.38 entry; documentation only, 2026-12-02.

- `1.0.38`: Remove a duplicate historical 1.0.35 changelog entry; documentation only, 2026-12-02.

- `1.0.37`: Reject mismatched team lookup results before scoped project output; add offline explicit/default team regressions, 2026-12-02.

- `1.0.36`: Verify exact lookup targets before writes and returned create/comment targets and values before reporting success; add offline regressions, 2026-12-02.

- `1.0.35`: Verify returned target identity and requested value before status/priority success; add offline mismatch regressions, 2026-12-02.

- `1.0.34`: Omit untrusted HTTP reason phrases from non-auth diagnostics; add offline read and mutation regressions, 2026-12-02.

- `1.0.33`: Reject non-array GraphQL errors envelopes before trusting data; extend offline read and mutation regressions, 2026-12-02.

- `1.0.32`: Validate existing read, resolution, and mutation response shapes before output; expand offline malformed-success regressions, 2026-12-02.

- `1.0.31`: Reject empty GraphQL data objects with the same credential-safe diagnostic; extend offline read and mutation regressions, 2026-12-02.

- `1.0.30`: Reject missing or non-object GraphQL data with a credential-safe diagnostic; add offline malformed-200 read and mutation regressions, 2026-12-02.

- `1.0.29`: Clarify write uncertainty, literal arguments, explicit teams, output/flag guidance and endpoint limits; align key URL and samples; harden metadata test, 2026-12-02.

- `1.0.28`: Clarify current personal-key scopes/settings, resolved-team approval, uncertain-write stop/verify/reapproval, and list limits; documentation only, no runtime or test changes, 2026-12-02.

- `1.0.27`: Suppress response-body read exceptions through the existing credential-safe transport diagnostic and add an offline fake-key leak regression; no new commands or features, 2026-12-02.

- `1.0.26`: Reject malformed raw API keys before fetch, suppress transport exception details, add offline credential-leak and execute-tripwire regressions, and clarify untrusted output, command scope, and description examples; no new commands or live API evidence, 2026-12-02.

- `1.0.25`: Use the standard `<your-key>` placeholder consistently in setup examples; no Linear API, command, or test behavior change, 2026-12-02.

- `1.0.24`: Narrow the documented updatedAt ordering guarantee to issue-list and standup queries; no runtime or test behavior change, 2026-12-02.

- `1.0.23`: Isolate test child environments and fail closed before fetch with an offline tripwire and regression probe. No runtime Linear behavior change or new functionality; no publish authority, 2026-12-02.

- `1.0.22`: Frontmatter wording hygiene: clarify that the skill has no third-party intermediary/proxy service while still calling Linear's own GraphQL API directly. No runtime Linear behavior change and no ClawHub/public publish authority.

- `1.0.21`: Test/source-review hygiene: construct the fake Linear API key sentinel in `tests.mjs` instead of embedding a credential-looking literal, so source-attached review packaging can scan the test harness without weakening secret gates. No runtime Linear behavior change and no ClawHub/public publish authority.

- `1.0.20`: Public-clear packaging polish: exclude `dry-runs/` review evidence from ClawHub packages, move current dry-run evidence out of the skill source tree, and extend package leak tests to scan expected packaged files for Windows path variants and review/evidence inventory markers. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.19`: Source polish: remove remaining direct/direct wording, make global flags prefix-only so positional text equal to `--execute`/`--json` is not consumed as a global flag, omit workspace-sensitive Linear response bodies/details from non-auth HTTP/GraphQL errors, and clarify write/JSON examples. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.0.18`: Metadata wording hygiene: remove "Direct" from the description; no runtime behavior change.

- `1.0.17`: Superseded local listing-topic experiment removed before final retest; no runtime behavior change.

- `1.0.16`: Public-wording hygiene patch: remove ambiguous current publishability/public-readiness language from the body/changelog so source text cannot be mistaken for standing ClawHub/public approval; no runtime behavior change.

- `1.0.15`: Version refresh after prior packaging/public-readiness review; no runtime behavior change and no standing publish approval implied.

- `1.0.14`: Reject extra positional arguments for single/two-argument commands, including write commands, to prevent truncated operator intent.

- `1.0.13`: Add cross-platform missing-key hints, clarify 401/403 proxy-vs-auth diagnostics, guard mutually exclusive state filters, and expand offline gate tests.

- `1.0.12`: Clarify that `--execute` is a script-level flag gate while mutation appropriateness remains an operator/agent approval-policy requirement.

- `1.0.11`: Tighten public docs for Linear key permissions, team/default-team behavior, write approval wording, pagination/rate-limit behavior, help support, sample-output scanability, and consistent `--limit` validation.

- `1.0.10`: Add sanitized sample outputs for eval review, rename the write-gate helper for clearer fail-closed call sites, and keep local test harness excluded from ClawHub packages.

- `1.0.9`: Security/audit polish: document the write-command approval gate and expected static-analysis warning for env-var + fixed Linear endpoint usage. No functional API behavior change.

- `1.0.8`: Add fail-closed `--execute` gate for Linear write commands and align setup examples.

- `1.0.7`: Package metadata cleanup: restore display name and tags after package-only cleanup.

- `1.0.6`: Package-only cleanup: publish runtime files plus packaging metadata (`SKILL.md`, `.clawhubignore`, and `scripts/linear.mjs`) and keep the local test harness out of the public archive.

- `1.0.5`: Fix GraphQL variable construction in issue list queries (`issues`, `my-issues`, `my-todos`, `urgent`, `standup`) so only actually used variables are declared and passed.

Changelog tracked here from `1.0.5` onward.
