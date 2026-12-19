---
name: plunko
description: Find Norwegian companies, save them as tables in Plunko, follow company events and enrich rows with company data. Use when the user asks about Norwegian companies, leads, org.nr., industries or municipalities in Norway.
---

# Plunko

Plunko gives you every company in Norway, with data from many sources (public registers, company websites and more), and lets you keep lists of them as tables in your Plunko workspace. Answers are in Norwegian.

When you connect, you choose what the agent may do:

- **Read**: search companies, look up one company, see your tables, signals and credit balance.
- **Write**: create tables, add rows and follow signals. Nothing is deleted.
- **Enrich**: fill table rows with company data. Plunko shows the cost in credits first, and nothing runs until the user says yes.

## Without the MCP server

Use the Plunko tools from the MCP server when they are connected. If they are not, and you can run shell commands, the `plunko` command line tool has the same tools with the same names:

```sh
npx plunko kommandoer --json
npx plunko sok-selskaper --kommune Bodø --per-side 5
npx plunko hent-selskap --orgnr 976240391
```

- Answers are JSON on stdout. Errors go to stderr with exit code 1.
- If it says the user is not signed in, ask them to run `npx plunko login` themselves. Never ask for a key or token in the chat.
- `foresla-berikelse` shows the cost in credits. Run `bekreft` only after the user has said yes to that cost.

## Try

1. "Finn IT-selskaper i Tromsø med mer enn 20 ansatte"
2. "Hvem sitter i styret i Equinor ASA?"
3. "Lag en tabell med regnskapsbyråer i Bodø"

To disconnect, go to Settings → Connected apps in Plunko (plunko.no).
