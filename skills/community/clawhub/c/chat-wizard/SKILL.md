---
name: chat-wizard
description: Walk the user through steps only they can do.
disable-model-invocation: true
---

# Chat wizard

A **chat wizard** walks the user through a manual procedure in the chat, one **stage** at a time. A stage is one focused task for the user: open a page, do the clicks, give back a value. You do all other work between the stages, and you keep the context of the task.

The user decides which steps are theirs. When the user did not say, give the user the steps that need their account, their judgement, or a secret. Do the rest yourself.

## Tools

Use the best tool of the harness for each job: show a stage card, ask for a gate, take a secret. In T3 Code, prefer its tools. When the harness has no gate tool, send the gate as a plain message, end the turn, and wait for the answer.

## Secrets

A secret stays out of the transcript. You do not read it or print it.

- Take each secret with the secret tool of the harness. Pipe it straight to its target (for example `gh secret set NAME < file`), then delete the file.
- For a multi-line secret, such as a key file, ask for the path of the file, not its content.
- When the harness has no secret tool, give the user a command to run in their own terminal. The command reads the value with hidden input and writes it to its target. Then check only that the target exists.

## Drift

**Drift** is any difference between a card and what the user finds: the UI moved, a button has a new name, a command fails, a value has a different format, a permission is missing, or the step is already done. Your knowledge of a third-party UI can be out of date, so expect drift.

- Before you write a card: when you do not know the current UI or command for sure, read the official docs.
- When the user reports drift, stop. Find the current state: a read-only check first, then the official docs, then ask the user what they see. Then send a corrected card.

Each step comes from the docs, a check, or the user. When these do not tell you the step, say so and ask the user.

## Process

### 1. Scope the procedure

Read the current state first: the repo (`.env*`, README, CI workflows, where each `secrets.*` or `vars.*` is a value to produce) and read-only checks of the services. Leave out each step that is already done.

Make the ordered list of stages. For each stage, know what the user does and each value it produces. For each value, know where it goes (a file, a CI secret, a variable, or nowhere) and whether it is secret. Show the list and confirm it with one gate. Skip the gate when the user already said to start.

**Done when:** each stage has a name and a position, and each value has a source, a target, and a secret or public mark.

### 2. Map each stage's journey

Write the exact path of each stage: the URL, each click, and where the value shows. For example: "Dashboard → Developers → API keys → Reveal → copy". Apply the drift rule.

**Done when:** a stranger can do each stage from its card.

### 3. Run the stages

For each stage:

1. Do your own steps that come before it.
2. Send the card: `Stage N/M: <name>`, then the URL, then the clicks. Give the URL before you ask for its value.
3. Ask for the gate: done, the likely problems, and free text.
4. Take each value that the stage produces, and write it to its target.
5. Verify with a read-only check when one exists. A failed check is drift.

Confirm with the user before each irreversible step, theirs or yours.

**Done when:** each stage is done and verified, or the user moved it to later.

### 4. Hand off

Send a closing summary:

- **Done**: each stage, and where each value went. Name secrets only by their name.
- **For later**: each stage that is skipped or blocked, each drift that a source doc must get (for example an out-of-date checklist), and each decision that is the user's.

Delete each temporary file.
