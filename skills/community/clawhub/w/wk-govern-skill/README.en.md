# Govern · Skill library management

[简体中文](README.md) · [Pair with Router](https://github.com/WuWorks/wk-router-skill) · [Download](https://github.com/WuWorks/wk-govern-skill/releases/tag/v0.1.0)

Manage skill libraries across Windows agent hosts. Detect duplicates and drift, update with backups, and sync descriptions.

**We strongly recommend using both.** Govern organizes your skill library and provides an index. Router selects and combines skills for your task. Each skill can also be used on its own.

## Installation and requirements

Use Windows, Python 3.10+, and a host that can load skills. Download the install ZIP from the release page and place the extracted `wk-govern-skill` directory in the host's configured skill root. From the skill directory, install dependencies into your chosen Python environment:

```powershell
python -m pip install -r scripts/requirements.txt
```

Invoke `wk-govern-skill` in the host. On first use, choose the conversation language, description language, and skill roots to manage. Git updates require Git. Junctions require filesystem support.

## Quick example

> Use wk-govern-skill to check example-tool for duplicates or version drift across the configured skill roots. Show me the findings and your recommendation first.

If changes are needed, follow the reviewed plan. After configuring the roots, you can also run `python scripts/govern.py check --skill example-tool`.

## How it works

```text
User requests governance
        |
        v
Agent confirms scope and preferences
        |
        v
Tools inspect selected skills (locations, files, sources, hashes)
        |
        +--> Inspect: report findings and export an index if needed
        |
        +--> Change requested: review the plan and authorization
                               |
                               v
                      Validate -> Back up -> Modify -> Verify
                               |
                               +--> Success: commit the new backup ZIP
                               +--> Failure: recover when applicable and record

Index snapshot -- optional, read-only --> Router
```

Govern keeps one complete backup ZIP per skill location and one quarantine ZIP per original location. Staging, editing, and recovery take place outside skill discovery directories. The user decides the scope.

## Verification and feedback

This release targets Windows. Verify other operating systems and registry listing or installation separately. The [command reference](references/commands.md) covers options and recovery. Report problems in [Issues](https://github.com/WuWorks/wk-govern-skill/issues).
