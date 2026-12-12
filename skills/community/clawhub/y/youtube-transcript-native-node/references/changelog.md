# YouTube Transcript Native Node Changelog

Full historical changelog for `youtube-transcript-native-node`. SKILL.md intentionally keeps only the two latest version entries inline.

- `1.1.69`: Clarify GPU-scoped model guidance, CPU fallback cost, requested-language output and dependency prerequisites; simplify public wording. Documentation only; runtime and tests unchanged.

- `1.1.68`: Recommend medium.en explicitly for English drafts using bounded same-audio evidence; retain turbo for speed/multilingual use and clarify model/language selection. Guidance only; runtime and tests unchanged.

- `1.1.67`: Align compatibility/container/padding/device/timing disclosures and remove stale realpath fault injection from argv-spoof tests. Docs/test polish only; no new functionality.

- `1.1.66`: Clarify accepted-container help and JSON duration checks; use loader-owned CLI entry identity with explicit Node requirements and import/linked-entry regressions. No new functionality.

- `1.1.65`: Restrict conversion input demuxers, retain synthetic media/manifest regressions, and align boundary/history documentation. No new transcription functionality.

- `1.1.64`: Restore reference history and add lexical CLI entry fallback when realpath fails, with offline regression. Linked-entry resolution failure remains unverified. No new functionality.

- `1.1.63`: Guard import-time entry resolution, add an offline regression, and clarify damaged-media completeness, wrapper failure propagation and prerequisites. No new functionality.

- `1.1.62`: Fix linked CLI entry and transient scratch-file disappearance; add offline regressions and clarify CPU selection, caller timeout and plain-media boundaries. No new functionality.

- `1.1.61`: Clarify filesystem elapsed-time accounting versus deadline-bounded executable probes; runtime and tests unchanged.

- `1.1.60`: Document optional manual FFmpeg release-full and GGML model acquisition, publisher SHA-256 comparison and filter/backend verification; installation remains outside skill execution.

- `1.1.59`: Enforce final temporary file checks at child close before a failed GPU inference can trigger CPU retry. Add fast nonzero oversized-output regression; keep safety-limit failures ineligible for fallback.

- `1.1.58`: Add bounded GPU-first CPU-second recovery for auto mode after nonzero GPU inference or unconfirmed offload; discard first output, share deadline, disclose retry and never retry safety failures. Remove private host labels; add offline recovery tests.

- `1.1.57`: Add auto/cpu/gpu device policy, positive Vulkan allocation/selection confirmation, explicit-GPU rejection and disclosed auto fallback. Refresh provisional dependencies using full 24:02 CPU/GPU evidence; accuracy remains unverified.

- `1.1.56`: Replace captions with local audio transcription through explicitly supplied yt-dlp, FFmpeg Whisper and GGML model. Add queue-tail zero padding, bounded process/files and draft-text output. Recommend turbo-q5 provisionally; no dependency installation or hosted API.

- `1.1.55`: Document check-only dependencies and explicitly unimplemented local video-to-text route, including FFmpeg 9.1 stable full-build Whisper filter probe. No caption runtime change; model/audio/live proof and fresh source gates pending.

- `1.1.54`: Guard both home-path scrub assertions when home is filesystem root, matching the existing root-scrub policy. Test-only correction; runtime unchanged.

- `1.1.53`: Accept either valid home/temp diagnostic placeholder, require intended rejection diagnostics, and assert temporary-output cleanup after success and failure. Test-only reliability polish; runtime unchanged.

- `1.1.52`: Canonicalize offline CWD assertions while fixture paths exist, isolate ambient test controls, and align language-selection and URL-safety wording. Existing-functionality reliability polish only.

- `1.1.51`: Filter child PATH to retained absolute directories and use the fresh temporary working directory; isolate offline CLI tests and qualify timeout return limits. Existing-functionality correction only.

- `1.1.50`: Resolve the trusted executable only through absolute PATH entries; reject stray non-watch video identities, preserve punctuation-only overlap tokens, strengthen offline argv controls and narrow privacy/identity claims. Existing-functionality polish only.

- `1.1.49`: Tighten URL grammar to prevent playlist expansion, video substitution and generic fallback; reject ambiguous multi-result output and add offline boundary regressions. Refine safety disclosures and synthetic fixtures without new functionality.

- `1.1.48`: Disclose external runtime prerequisites and the checked yt-dlp 2026.11.23 dependency version without bundling or compatibility claims. Documentation only; runtime and test bytes unchanged.

- `1.1.47`: Put partial-success/stderr caveats in output guidance, clarify that URL validation is not shell safety, and label rolling cue-overlap comparison accurately. Documentation only; runtime and test bytes unchanged.

- `1.1.46`: Clarify normalized adjacent-cue collapse, including single-word cues, in the rolling dedup description. Documentation only; runtime and test bytes unchanged.

- `1.1.45`: Clarify auto-caption uncertainty, partial/degraded success, current troubleshooting messages, diagnostic limits, dedup stages and Windows self-test prerequisites. Documentation only; runtime and test bytes unchanged.

- `1.1.44`: Align the remaining VTT-processing description with common WebVTT inline-tag cleanup; documentation only, no runtime change.

- `1.1.43`: Clarify non-shell execution, trusted working directories, user-site install limits and WebVTT tag cleanup; redact rejected hosts, preserve streamed metadata/diagnostic UTF-8 and bound unexpected errors. Add focused offline regressions; no new functionality.

- `1.1.42`: Preserve the literal CLI `--url` value through validation so leading or trailing whitespace is rejected; add focused offline regressions.

- `1.1.41`: Reject repaired/raw-host and command-composition URL shapes before parsing; narrow no-shell guidance, improve bounded diagnostics and caption fidelity, and add offline regressions.

- `1.1.40`: Construct wrapped synthetic credential-URL regression inputs from explicit fixture fields so source is safe for public review; preserve rejection/redaction coverage. No runtime change.

- `1.1.39`: Correct frontmatter `risk_class` to the validator-supported `public-candidate` value; preserve the detailed external-binary, YouTube-network, and third-party-content disclosure. No runtime change.

- `1.1.38`: Align the HTTP 429 CLI hint with provider/dependency-neutral troubleshooting and assert that wording offline; no detection change.

- `1.1.37`: Clarify that an HTTP 429 may reflect provider or dependency rate-limiting, without attributing it to YouTube or an IP. Documentation only.

- `1.1.36`: Fail closed on malformed URL diagnostics, reject ambiguous raw URL syntax, bound stderr diagnostics, refine rate-limit hints, and match caption-language metadata case-insensitively; align offline tests and docs.

- `1.1.35`: Reject non-video URL tokens and explicit ports; harden entry invocation, diagnostics, test limits, and caption input bounds; clarify best-effort behavior.

- `1.1.34`: Clarify accepted-URL disclosure and live dependency/provider limits. Documentation only.

- `1.1.33`: Place the full changelog title and intro before uniform version bullets. No runtime or test change.

- `1.1.32`: Assemble synthetic query canaries from explicit fixture fields; preserve exact negative-case inputs and assertions. No runtime change or new functionality.

- `1.1.31`: Express synthetic credential-redaction test URLs as explicit fixture fields; preserve existing negative cases and assertions. No runtime change or new functionality.

- `1.1.30`: Qualify the caption deduplication description to acknowledge that deliberate repeated phrases may be removed; no runtime behavior change.

- `1.1.29`: Clarify that single-video watch URLs may carry playlist context while `--no-playlist` prevents bulk extraction; no runtime behavior change.

- `1.1.28`: Remove private review-process metadata and consolidate changelog history in the dedicated reference; no runtime behavior change.

- `1.1.27`: Restrict accepted YouTube URLs to single-video shapes and guard local-path scrubbing against root-directory needles that would over-redact diagnostics in minimal/root container environments.

- `1.1.26`: Tighten public-package polish by removing operator-release-process wording from source docs, standardizing local check examples on `<skill-dir>`, rejecting wildcard/bulk `--lang all`-style values, and pointing older compact changelog history to the reference contract.

- `1.1.25`: Remove ambient arbitrary-script self-test redirection from the production `fetch.mjs` path, normalize child PATH handling on Windows, and gate persistent transcript-save guidance behind explicit approved destinations plus safe overwrite behavior.

- `1.1.24`: Fail-closed malformed credential-like URL redaction for multiple-`@` leading-authority shapes, with regression coverage.

- `1.1.23`: Broaden invalid-URL redaction for malformed credential-like URL prefixes, including no-scheme and schemeless authority shapes, with regression coverage.

- `1.1.22`: Harden invalid-URL redaction for long malformed query/fragment inputs by splitting at `?`/`#` before truncation, with long-canary regression coverage.

- `1.1.21`: Redact invalid-URL query and fragment material in CLI error output, with regression coverage for secret-like URL parameters.

- `1.1.20`: Soften missing-dependency help/troubleshooting wording so install/update guidance consistently routes through explicit approval.

- `1.1.19`: Clarify that `--no-plugin-dirs` disables default and added plugin-directory discovery, not only user-level plugin paths.

- `1.1.18`: Tighten oversized child-output handling by scheduling SIGKILL shortly after capture bounds are exceeded if `yt-dlp` ignores SIGTERM.

- `1.1.17`: Add bounded yt-dlp stdout/stderr capture and troubleshooting guidance for older yt-dlp builds that may not support `--no-plugin-dirs`.

- `1.1.16`: Suppress yt-dlp plugin discovery with `--no-plugin-dirs`, document the executable-code boundary, and add regression coverage for the plugin-loading guard.

- `1.1.15`: Final public-readiness wording polish: simplify legacy changelog wording for public release.

- `1.1.14`: Final public-readiness wording polish: simplify recent changelog text for public release.

- `1.1.13`: Public-readiness wording polish: simplify recent changelog text.

- `1.1.12`: Public-readiness wording polish: simplify recent changelog terms.

- `1.1.11`: Public-readiness wording polish: add approval caution to CLI help and use neutral changelog wording.

- `1.1.10`: Public-readiness wording polish: mirror approval/install cautions in the reference contract and simplify recent changelog entries.

- `1.1.9`: Public-release polish: make owner-approval authority explicit in source-level publish/update guidance and simplify historical wording.

- `1.1.8`: Fix final redaction edge case: malformed credential-like URL parse failures now receive bounded credential redaction before error output, with regression coverage.

- `1.1.7`: Credential-redaction polish: redact credentials from invalid-URL errors, assert XDG config/cache blanking in self-test, and clean the inert-hook temp PATH fixture.

- `1.1.6`: Public-readiness hardening: sanitize the `yt-dlp` child environment, pass `--no-cache-dir`, reject URL credentials/non-HTTPS YouTube URLs, add offline argv/env assertions, and document transcript/title content as untrusted third-party data for downstream agents.

- `1.1.5`: Input/docs polish: require `--lang` to begin with an alphanumeric, add POSIX command examples, sync reference changelog, and simplify wording. No categories, topics, topic tags, tags, keywords, or ClawHub catalog metadata added to source.

- `1.1.4`: Version refresh; no runtime behavior change.

- `1.1.3`: Add stubbed offline yt-dlp fixture tests for dependency-missing, nonzero-exit-with-VTT, 429 hint, temp/home path scrubbing, output-size guard, timeout, and output modes; gate self-test hooks behind `YOUTUBE_TRANSCRIPT_SELFTEST=1`; continue when usable VTT subtitles are produced despite nonzero yt-dlp exit; kill active yt-dlp child on SIGINT/SIGTERM; broaden local-path scrubbing and scrub unexpected/read-error paths.

- `1.1.2`: Add offline self-test fixtures, export parser/allowlist helpers for tests, pass `--ignore-config`, remove subtitle conversion postprocessor to avoid ffmpeg ambiguity, scrub temp path from yt-dlp error tails, and surface 429 retry guidance.

- `1.1.1`: Docs cleanup: normalized input/output packet wording, structured handoff wording, and changelog language; no runtime behavior change.

- `1.1.0`: Auto-caption cleanup update: timestamped output now trims 3+ word rolling cue overlap, non-timestamp output retains rolling phrase dedup, docs clarify JSON timestamp behavior/copyright posture/error behavior, and VTT timing parsing accepts short `mm:ss.mmm` cues.

- `1.0.5`: Metadata refresh; no runtime behavior change.

- `1.0.4`: Audit/rescan metadata refresh; no runtime behavior change.

- `1.0.3`: Docs update with explicit `yt-dlp` trust boundary, YouTube host allowlist, temp-file behavior, and update checks.

- `1.0.2`: Runtime hardening: 120-second `yt-dlp` timeout and 2,000,000-character output guard.

- `1.0.1`: Security/audit polish: documented trust boundary, host allowlist, no-shell spawn, language validation.
