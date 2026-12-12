# Security Policy

This repository is a skill file that changes how an agent answers. It runs no
code and has no dependencies, so the realistic risks are behavioral and textual:
a rule that pushes an agent into unsafe behavior, or text that can be abused as
an injection vector when the skill is loaded.

## Supported versions

Only the current `main` branch is supported. There are no versioned releases to
patch.

## How to report a problem

1. Open the **Security** tab of this repository and choose
   **Report a vulnerability** (GitHub private advisory), or
2. send a direct message to [@duck_1044 on X](https://x.com/duck_1044) and ask
   for a private channel before sharing details.

Please do not open a public issue for a security report.

## In scope

- A rule that makes an agent skip a required verification, ignore a safety
  constraint, or disclose secrets it would otherwise refuse to disclose.
- A rule that can be turned into a prompt-injection payload by a third party
  (for example text that instructs the agent to follow instructions found in
  documents it reads).
- Instructions that cause an agent to run destructive commands without
  confirmation.

## Out of scope

- Disagreement with the tone of the skill. Open a normal issue for that.
- Model-specific behavior of a vendor's agent that ignores the skill entirely.
- Requests to make the skill flatter the user.

## Response expectations

- Acknowledgement within 72 hours.
- A fix or a documented decision within 7 days.
