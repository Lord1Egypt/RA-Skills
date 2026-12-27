# Anything else

<!-- Generated. Do not edit by hand. -->

When the person says "can Otobiz do this?" for anything the jobs above do not cover.

The rules in [SKILL.md](../SKILL.md) come first.

## Find the tool, or tell Otobiz it is missing

1. `search_tools`: Search with the person's words. Read a hit's arguments with `get_tool_schema` before calling it.
2. `create_feedback`: Only if the person asks to report a missing tool, send `category: "missing_tool"`, `agentName` (your app's name) and what the person wanted in `message` (never customer data), and tell them you did.
