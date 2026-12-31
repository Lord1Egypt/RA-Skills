# Shared Workspace Guidelines (Template)

Copy this file to your primary workspace (`~/work/AGENTS.md`) and customize it for your host.
Run `agentbox sync` to propagate updates automatically to all secondary agent workspaces.

## Host Constraints

- This machine is a low-RAM Linux host (e.g., 2 GB RAM ARM64 box).
- Prefix RAM/CPU-intensive jobs (`ffmpeg`, LaTeX, LibreOffice, Chromium, builds) with `heavy`.
- Never poll long-running remote tasks with `sleep` loops; use `waitfor` and end your turn.
- Escalate web fetching from lightweight to heavy: `curl` -> `lightpanda` -> Chromium (and close Chromium when done).

## Safety & Confirmation

Always ask the user for explicit confirmation before:
1. Deleting or overwriting existing user files.
2. Sending messages or emails to third parties, or submitting external web forms.
3. Modifying system services, network routing, or spending paid API/cloud credits.
