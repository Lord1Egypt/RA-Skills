# Documentation Skill Model

Start with `scripts/create-docs-skill.sh` in the builder. The output folder
contains the refresh script `scripts/generate-docs-skill.sh`. Running that
script creates the installable `skills/<skill-name>/SKILL.md` and its
`references/` directory.

The installable skill is only navigation plus mirrored references. Keep the
generator in the source bundle. The default source mode is the latest default
branch; pinned refs, release tags, package versions, and local checkouts are
explicit offline or reproducibility exceptions.

## Runtime Distribution

OpenClaw's [native skill installer](https://docs.openclaw.ai/cli/skills) accepts
a local directory containing `SKILL.md`. Set `SKILL_DIR` to that directory.

```bash
openclaw skills install "$SKILL_DIR" --agent main
openclaw skills list --agent main
openclaw skills check --agent main
```

The default destination is the selected agent's workspace `skills/` folder.
`--global` targets `~/.openclaw/skills`, shared by local agents, and cannot be
combined with `--agent`. Verify discovery in the target agent after install;
copying files is not discovery proof. Respect OpenClaw install-policy warnings
and blocks.

OpenClaw and Codex installations are separate. ClawHub publication is a third,
independent action and requires authority for the destination and reviewed
content. Keep generated docs local unless that authority is explicit.

## Codex installation

For a Codex target, put the generated skill in the selected
`CODEX_HOME/skills/<skill-name>` or use the native Codex skill installer.
Verify that the selected Codex context can discover it.
