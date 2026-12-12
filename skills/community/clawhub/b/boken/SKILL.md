---
name: boken
description: Make and update the person's Boken, the one public page that shows their work (projects, jobs, links, photos, shows) at boken.to/their-name. Use when they ask to set up, change, reorder or undo something on their Boken, link in bio or portfolio page.
homepage: https://boken.to/connect
---

# Boken

Boken is one page that shows a person's work. Its MCP server, `https://boken.to/mcp`, makes that page and changes it.

## Connect once

If you don't have Boken's tools (`start_here`, `get_profile`), read https://boken.to/connect.md. It has the steps for your app. The person signs in and presses Allow in their own browser; passwords never go in the chat.

## Use it

- Set up or redo a Boken: call `start_here` and follow it.
- A small change: call `get_profile` first and use the ids it gives.
- Only write what the person told you or pages they pointed you to. Never invent jobs, dates, links or numbers.
- Changes are public at once. Afterwards say what changed and give the address. `undo_change` takes back any of the last 30 days.
