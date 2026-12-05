# Security and review notes

This distribution contains instructions and documentation only. No executable files, install scripts, network clients, API keys or credentials are included.

## Files
- SKILL.md: greeting, address and language instructions; suggests remembering only confirmed preferences if supported by the host.
- README.md: installation, examples and limitations; external links are documentation, not automatic requests.
- CHANGELOG.md: source commit and release provenance.
- LICENSE: original MIT license and copyright.
- .clawhubignore: publication exclusions.
- .clawhubsafe: locally generated SHA-256 integrity manifest, not a registry security approval.

The source was reviewed for executable behavior and common credential patterns. No matching credentials were found. This is not a guarantee of all possible safety or behavior outcomes. Registry moderation and scanner results are separate from this review.

The skill does not itself persist data. Any host-provided memory must follow user permissions. Name-based gender and inferred age are fallible; personal preferences should override defaults.

Report concerns at https://github.com/Asif2BD/Asif-Bhaiya-Skill/issues without including secrets or private conversations.
