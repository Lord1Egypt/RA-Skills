# Changelog

All notable changes to this skill.

## 0.1.4

- Require a verified Codex binary and explicit approval for workspace writes.
- Use ephemeral sessions and keep logs and output inside the target repository.
- Remove unrestricted execution and the repository-check bypass.

## 0.1.3 and earlier

### Added
- Initial release of codex-delegate skill
- Wrapper script with sandbox support (read-only, workspace-write, danger-full-access)
- JSON event logging
- Piped stdin support for test output and other context
- Prompt file and stdin-file support
- Ephemeral session mode
- Git repo check bypass
- Comprehensive safety rules (no API key passthrough, no auth.json access)
- Integration with OpenClaw agent routing
