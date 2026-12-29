# Changelog and release notes
Use when: changelogs, release notes, upgrade and migration guides, deprecation notices and release announcements.

## Specific checks
- User-visible changes first, breaking changes at the very top, then migration steps, dates and versions.
- What can people do now, who gets it, when, and what must they do? For a fix, name what the user saw: "Invoices with two tax rates now add up." "Various improvements and bug fixes" says nothing, so list them or ask.
- A price rise, a removed feature or a deprecation goes at the top in plain words, with the date it takes effect.
- Migration guide: who is affected, what changed, deadline or version, a before/after example or command, rollback, and what happens if nothing changes. Never call a breaking change "seamless".
- Keep version numbers, release dates, deprecation deadlines, flags, commands, paths and links exact.
- A vague release claim ("meningkatkan keandalan sistem secara signifikan") should not vanish silently: keep a plainer version and ask for the number, or turn it into `[fill in: ...]`.
- Keep internal file tours and ticket numbers nobody outside the team can use out, and do not call a real change "minor".

## Avoid
- "Various improvements and bug fixes", "minor changes", "seamless upgrade", "production-ready", "several bug fixes and performance improvements".
- Hiding a breaking change under "Other changes" or calling a removal an "improvement".
- Version numbers or dates guessed from the draft's title.

## Example
Before: "## v2.4.0 — Various improvements\n- Improved reliability significantly\n- Updated dependencies\n- Fixed some bugs"
After: "## 2.4.0 — 12 March 2026\n### Breaking\n- The `--legacy-auth` flag is removed. Use `--token` instead; see the migration guide.\n### Fixed\n- Invoices with two tax rates now add up.\n- CSV export no longer drops rows where the customer name starts with a space. [fill in: which dependency updates matter to users?]"
