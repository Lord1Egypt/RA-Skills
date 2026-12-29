---
name: neuralize-a2a-card-check
description: Check a public A2A 0.3 Agent Card offline.
version: 1.0.0
---

# Check a public A2A Agent Card

Use this skill for a user-supplied Agent Card that is intended for public synchronous A2A 0.3 JSON-RPC use. It needs the Neuralize offline validator and a local copy of the card. Use an operator-approved copy of the tool. The tool is available at `https://staging.neuralize.ai/downloads/neuralize-a2a-card-0.3.zip`.

1. Confirm that the card is intended for the validator’s supported profile. Ask the operator for a local copy if one is unavailable.
2. From the unpacked bundle root, use an operator-approved Python environment to run `python -m scripts.validate_a2a_card path/to/agent-card.json`. This check reads a local file.
3. Report the tool version, whether the card passed, and any validation errors. A successful card check establishes that it meets the checked profile. Availability, authentication and actual service compatibility need separate evidence.
