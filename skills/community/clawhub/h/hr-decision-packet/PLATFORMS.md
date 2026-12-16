# Cross-platform editions

The canonical methodology is maintained once in this directory and packaged for three surfaces.

- ClawHub: https://clawhub.ai/mwclaw/hr-decision-packet
- ChatGPT: configuration and portable instructions are in `platforms/chatgpt/`. The creator account test on 2026-08-16 covered an earlier version and offered private sharing only. Version 1.2.0 portable instructions have not been run in that account; current sharing eligibility has not been rechecked. Review current platform requirements before use.
- Claude: installation instructions are in `platforms/claude/`; use the uploadable ZIP from the GitHub release matching the skill version. Older release assets are historical and may contain an earlier skill version. The package includes its MIT-0 `LICENSE`.

Platform adapters may change packaging, field names, and conversation starters. They must not weaken the invariant, evidence distinctions, privacy boundaries, human-only decision boundary, stop condition, or adversarial evals in the canonical skill.
