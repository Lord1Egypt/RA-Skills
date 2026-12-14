# Check an OpenClaw skill

Write the trigger in the single-line `description` of `SKILL.md`. Keep the
`name` stable across the published slug, installation command and chat example.
Use a real task as the example, such as `/skill writing-for-astra Tighten this project guide.`

## Decide who can start it

- For normal discovery, describe when to use the skill and what to produce.
- For an explicit command only, set `user-invocable: true` and
  `disable-model-invocation: true` in the frontmatter. This keeps the command
  available while withholding the skill from automatic model selection.
- For an internal skill, `user-invocable: false` hides the user command.
  Invocation settings never grant tools or access to data.

Use OpenClaw frontmatter for these decisions. A companion `agents/openai.yaml`
can serve another client, but cannot set OpenClaw invocation policy.

## Check the runtime

Use `{baseDir}` for bundled resources, for example `"{baseDir}/scripts/check.py"`.
Resolve task inputs and outputs in the authorized workspace. In a sandbox,
check the files and dependencies there. Declare mandatory binaries with
`metadata.openclaw.requires.bins` on a single JSON line. OpenClaw checks binaries
on the host at load time. Test actual access inside any sandbox. Keep optional
dependencies with the step that needs them.

Inspect the intended agent, substituting its ID and the candidate name.

```sh
openclaw skills info writing-for-astra --agent main --json
openclaw skills check --agent main --json
```

Look at the resolved path. A workspace copy can shadow a managed installation.
Check eligibility and command and model visibility separately. In a fresh
session, test the intended invocation on a harmless example. A menu entry
alone does not demonstrate that the task ran.

[OpenClaw skills](https://docs.openclaw.ai/tools/skills) · [Chat commands](https://docs.openclaw.ai/tools/slash-commands)
