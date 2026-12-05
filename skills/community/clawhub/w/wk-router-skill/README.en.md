# Router · Skill selection advisor

[简体中文](README.md) · [Pair with Govern](https://github.com/WuWorks/wk-govern-skill) · [Download](https://github.com/WuWorks/wk-router-skill/releases/tag/v0.1.0-beta.2)

Choose installed skills for your goals and constraints, and map multi-stage tasks to skills and handoffs.

**We strongly recommend using both.** Govern organizes your skill library and provides an index. Router selects and combines skills for your task. Each skill can also be used on its own.

## Installation and requirements

Download the release ZIP. Extract the `wk-router-skill-beta2` directory into the host's configured skill root. Refresh skill discovery or start a new session as required by the host, then invoke `wk-router-skill-beta2`. Router uses the skills available in the current host and needs no additional interpreter.

## Quick example

> Use wk-router-skill-beta2 to choose installed skills for cleaning a CSV, analyzing trends, and making an editable PPTX. List the skill for each stage and flag gaps.

Example output using fictional skill names:

1. Clean data → `example-data` (clean CSV)
2. Analyze trends → `example-data` (findings and data)
3. Build the presentation → `example-slides` (editable PPTX)

## How it works

Router breaks down the task using the original goal and constraints, checks a small set of relevant skill descriptions, and reviews the whole route and each handoff. It flags unconfirmed capabilities and hands off to a verified ecosystem entry point when appropriate. A known Govern index is an optional reference. The selected skills or execution workflow produce the deliverables.

## Verification and feedback

This is a public preview. Targeted comparisons cover multi-stage selection, handoff constraints, and ecosystem boundaries, with results limited to the cases tested. Available skills and capabilities depend on the current host. See the [regression scenarios](references/regression.md) or give feedback in [Issues](https://github.com/WuWorks/wk-router-skill/issues).
