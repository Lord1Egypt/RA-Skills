---
name: gogcli-mcp-adsense
description: Use when the user asks about their Google AdSense account — earnings reports, payments, ad clients, ad units, channels, sites, alerts or policy issues. Read-only. Requires gogcli (`gog`) installed and authorised for the `adsense` service.
---

# gogcli-mcp-adsense

Google AdSense MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + read-only AdSense accounts, ad units, channels, payments and reports.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services adsense`
- Node.js 22 or later

Needs an AdSense account. `adsense` is an opt-in service (read-only scope), so name it explicitly in `--services`.

## Setup

```json
{
  "mcpServers": {
    "gogcli-adsense": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-adsense"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (34)

### Auth (8)

| Tool | Description |
|------|-------------|
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |

### AdSense (26)

All read-only (AdSense Management API v2, `adsense.readonly` scope). Account-level tools take `adsenseAccount` (`pub-…` or `accounts/pub-…`; find it with `gog_adsense_accounts_list`); the `account` param is the Google account email, as on every gog tool. Everything below an account is addressed by its full resource name (`accounts/pub-…/adclients/ca-pub-…/…`).

| Tool | Description |
|------|-------------|
| `gog_adsense_run` | Run any gog adsense subcommand (escape hatch) |
| `gog_adsense_accounts_list` | List the AdSense accounts the signed-in user can access |
| `gog_adsense_accounts_get` | Get one AdSense account (display name, time zone, state, creation time) |
| `gog_adsense_accounts_children` | List the child accounts of an AdSense manager (multiple customer management) account |
| `gog_adsense_adclients_list` | List the ad clients (product-level containers such as AFC, ca-pub-…) of an AdSense account |
| `gog_adsense_adclients_get` | Get one AdSense ad client by resource name |
| `gog_adsense_adclients_adcode` | Get the auto-ads site-level ad code (the site-wide script snippet) for an AdSense ad client |
| `gog_adsense_adunits_list` | List the ad units of an AdSense ad client |
| `gog_adsense_adunits_get` | Get one AdSense ad unit (display name, state, content ad settings) |
| `gog_adsense_adunits_adcode` | Get the embeddable ad code (HTML snippet) for one AdSense ad unit |
| `gog_adsense_adunits_linked_custom_channels` | List the custom channels an AdSense ad unit belongs to |
| `gog_adsense_customchannels_list` | List the custom channels (ad unit groupings used for reporting) of an AdSense ad client |
| `gog_adsense_customchannels_get` | Get one AdSense custom channel by resource name |
| `gog_adsense_customchannels_linked_adunits` | List the ad units in an AdSense custom channel |
| `gog_adsense_payments_list` | List an AdSense account's payments: past payouts and the current unpaid earnings balance |
| `gog_adsense_policyissues_list` | List the policy issues (violations that restrict or disable ad serving) on an AdSense account |
| `gog_adsense_policyissues_get` | Get one AdSense policy issue: the affected site/page, the action taken and the deadline to fix it |
| `gog_adsense_reports_saved_list` | List the saved reports defined in an AdSense account (run one with gog_adsense_reports_saved_query) |
| `gog_adsense_reports_saved_get` | Get a saved AdSense report's metadata (title and resource name) |
| `gog_adsense_sites_list` | List the sites added to an AdSense account, with their approval state |
| `gog_adsense_sites_get` | Get one AdSense site (domain, approval state, auto-ads setting) |
| `gog_adsense_urlchannels_list` | List the URL channels (URL-pattern groupings used for reporting) of an AdSense ad client |
| `gog_adsense_urlchannels_get` | Get one AdSense URL channel by resource name |
| `gog_adsense_alerts_list` | List an AdSense account's alerts (account-level warnings such as payment holds or site issues) |
| `gog_adsense_reports_query` | Run an ad-hoc AdSense report for an account |
| `gog_adsense_reports_saved_query` | Run a saved AdSense report (see gog_adsense_reports_saved_list) over a date range |
