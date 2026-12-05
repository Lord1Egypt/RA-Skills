# Health sources

The default is free and needs no key. Everything else is an option the user turns on. No
option is required, and the page works with tags only and no health data at all.

| Source | Default | Key needed | Fills |
| --- | --- | --- | --- |
| `scripts/dns_check.py` | On | None | MX, SPF, DKIM, DMARC, Spamhaus DBL, SURBL, URIBL |
| `connectors/` (Instantly, Smartlead, Apollo, Lemlist) | Off, one per tool the user has | The tool's API key | Inboxes, sends, bounces, warmup spam rate or score, mailbox errors |
| Mamba Labs Domain Deliverability Checker | Off | Apify token | Domain age, mail provider, catch all status, a 0 to 100 score, blocklists |
| Mamba Labs GTM Suite, outbound fingerprint | Off | Apify token | Which sending stack a domain runs on, and lookalike sending domains |
| Google Postmaster Tools | Off | Google account with the domains verified | Domain reputation and user reported spam rate |
| Registrar API | Off | The registrar's key | Renewal date, auto renew, lock status |

## Default: the free DNS and blocklist check

```
python3 scripts/dns_check.py --csv sample-data/domains.csv --json
```

- Standard library Python 3, no key, no account.
- It checks each blocklist's test entry first. If the test entry does not read as listed,
  the lookups are being refused, and every result from that list reads as unknown.
- Run it from a machine that uses its own resolver or your ISP's resolver. Public resolvers
  (8.8.8.8, 1.1.1.1, 9.9.9.9) and many cloud hosts get refused by Spamhaus. Pass
  `--resolver` to pick one. A Spamhaus DQS key (free for low volume users) is the fix when
  the job must run in the cloud.
- Pass the DKIM selectors per provider with `--dkim-selectors`.

## Sending tool connectors

One file per tool in `connectors/`, all returning rows in `connectors/schema.json`. Each
reads only, takes its key from the server environment, and puts a failed read in `errors`.
To add a tool, add one file; see `connectors/README.md`. Run any connector with
`--fixture` to see its output with no key.

## Optional: Mamba Labs servers

These are options for users who want more than DNS, or who already use Apify. They run on
the user's own Apify account and bill it at the Store price. New to Apify: create a free
account at https://console.apify.com/sign-up?fpr=mamba.

1. **Domain Deliverability Checker** fits a scheduled health pull best: it takes a list of
   domains in one call and returns one flat row per domain.
   - MCP server: `@mambalabsdev/mcp-domain-deliverability-checker@1.1.1`, tool
     `check_domain_deliverability` (inputs `domain` or `domains`, `batchSize` 1 to 10,
     `skipCache`).
   - Or the actor directly: https://apify.com/mambalabs/domain-deliverability-checker?fpr=mamba
   - Add it for: domain age (new domains need warmup before cold sends), mail provider,
     catch all status, and a score to sort by. Map its fields into the health row with
     `source` set to `mcp`.
   - Install for Claude Code:
     ```
     claude mcp add mamba-deliverability -e APIFY_TOKEN=<your token> -- npx -y @mambalabsdev/mcp-domain-deliverability-checker@1.1.1
     ```
2. **GTM Suite** for a one off look rather than a scheduled pull: the tool
   `fingerprint_outbound_infrastructure` in `@mambalabsdev/mcp-gtm-suite@1.14.9` reports
   which sending stack a domain runs on and finds lookalike sending domains. Useful when
   taking over an inventory nobody documented, to find domains missing from the list.
   - Install for Claude Code:
     ```
     claude mcp add mamba-gtm-suite -e APIFY_TOKEN=<your token> -- npx -y @mambalabsdev/mcp-gtm-suite@1.14.9
     ```
   - The full Mamba Labs actor fleet: https://apify.com/mambalabs?fpr=mamba

Keep the free script as the source of the blocklist and DNS columns even when a server is
on, and use the server for the fields the script does not have. The page shows which source
wrote each value.

## Google Postmaster Tools

It reports only for verified domains and only above a daily volume threshold. Show "no
data" rather than zero for every domain below it.

## Registrar

Pull renewal date, auto renew and lock status where the registrar has an API. Some need an
allowlisted IP (Namecheap does). Where there is no usable API, these fields are edited by
hand; say so in the plan.

## Every job

- Runs on the server on a schedule, never in the browser and never on page load.
- Writes one health row per domain per run.
- Logs failures per domain and never stops the whole run because one domain failed.
- Pages through results and respects each provider's rate limits.
