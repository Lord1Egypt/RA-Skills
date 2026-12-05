# Domain Inventory Dashboard

A free agent skill that builds one page for every sending domain you own: which brand it
belongs to, what it is for, whether it is active, resting, set aside or retired, and
whether it is healthy right now.

![Domain inventory page: summary cards by brand, purpose and status, a filter row, and a table of domains with health on each row. Brands and domains are made up.](assets/reference.png)

## Template image

- `assets/reference.png` is the target look. Every brand and domain in it is made up.
- `assets/template.html` is the same page as one HTML file. Open it in a browser, replace
  the sample brands and domains with yours, and you have a mockup to share before anything
  is built.

## What it does

1. Asks about your setup and tools first: where the page lives, where tags live, your
   brands, purposes and statuses, your domain list, and which tools you have API access to.
2. Lets you pick a setup: a Google Sheet with Apps Script, a team app, or agency mode with
   clients above brands and a read only client login. It never picks one for you.
3. Walks every option with a default you can keep, change or switch off: sending setup,
   status rules, capacity planning, cost, placement testing, migration mode, alerts,
   ownership, compliance per brand and hosting.
4. Proposes a plan and waits for your yes before writing any code.
5. Builds the tags first, shows you the page, then adds health on a schedule.

## What ships in the folder

| Path | What it is |
| --- | --- |
| `SKILL.md` | The instructions the agent follows |
| `references/` | Intake questions, setups, scenario options, stacks, data model, health sources, and the mistakes most teams make |
| `scripts/dns_check.py` | No key check of MX, SPF, DKIM, DMARC and the Spamhaus, SURBL and URIBL lists |
| `connectors/` | Instantly, Smartlead, Apollo and Lemlist readers behind one shared format |
| `templates/nextjs-supabase/` | Starter app for the team and agency setups |
| `templates/google-sheet/` | Apps Script and setup steps for the Sheet setup |
| `sample-data/` | Made up brands and domains, so the page works on day one |
| `tests/` | Test cases with expected results |

## Install

Claude Code, as a plugin from the Mamba Labs marketplace:

```
/plugin marketplace add mambalabsdev/mamba-labs-skills
/plugin install domain-inventory-dashboard@mamba-labs-skills
```

Or copy the `domain-inventory-dashboard` folder into `~/.claude/skills/`, or into
`.claude/skills/` inside your repo. Other agents that read `SKILL.md` (Codex CLI, Cursor,
Gemini CLI) load the same folder.

Then ask your agent: "Build a domain inventory page for our sending domains."

## Try the DNS check

```
python3 scripts/dns_check.py --csv sample-data/domains.csv
python3 scripts/dns_check.py yourdomain.com --dkim-selectors google
```

Run it from your own machine or office network. Spamhaus refuses lookups through public
resolvers and many cloud hosts, and the script reports those as unknown rather than listed.

## Optional live data

The free script covers DNS and blocklists. For domain age, mail provider and a
deliverability score, the Mamba Labs Domain Deliverability Checker runs on your own Apify
account: https://apify.com/mambalabs/domain-deliverability-checker?fpr=mamba. Nothing in
this skill requires it. See `references/health-sources.md`.

## Related

For a deep check of one domain with the exact DNS records to publish, use the free
`domain-health-precheck` skill in the same repo.

## Changelog

- 2026-12-03: first public release.

## License and contact

MIT. Built by Mamba Labs (https://mambabuilt.com). Questions or fixes:
contact@mambabuilt.com.
