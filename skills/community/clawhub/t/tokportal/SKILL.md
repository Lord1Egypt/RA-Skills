---
name: tokportal
description: Schedule posts and track results on TikTok and Instagram accounts operated by human managers.
version: 1.3.1
homepage: https://developers.tokportal.com/mcp
# prettier-ignore
metadata: {"openclaw":{"emoji":"🎵","homepage":"https://developers.tokportal.com/mcp","requires":{"env":["TOKPORTAL_API_KEY"]},"primaryEnv":"TOKPORTAL_API_KEY"}}
---

# TokPortal

Schedule posts and track results on TikTok and Instagram accounts operated by human managers. Connect to the [hosted MCP server](https://app.tokportal.com/api/ext/mcp) with OAuth or use the local setup below.

## Setup

### 1. Get your API key

Sign up at [tokportal.com](https://tokportal.com) and generate an API key at [app.tokportal.com/developer/api-keys](https://app.tokportal.com/developer/api-keys).

### 2. Install the MCP server

The recommended way to use TokPortal with OpenClaw is via the MCP server:

```bash
npm install -g tokportal-mcp
```

### 3. Configure OpenClaw

Add to your `~/.openclaw/openclaw.json`:

```json
{
  "skills": {
    "entries": {
      "tokportal": {
        "enabled": true,
        "apiKey": "sk_your_key_here"
      }
    }
  }
}
```

Or set the environment variable:

```bash
export TOKPORTAL_API_KEY="sk_your_key_here"
```

### 4. Add MCP server config

Add to your MCP configuration (Cursor `.cursor/mcp.json` or Claude Desktop `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "tokportal": {
      "command": "npx",
      "args": ["-y", "tokportal-mcp"],
      "env": {
        "TOKPORTAL_API_KEY": "sk_your_key_here"
      }
    }
  }
}
```

## Core tools

List tools on the connected server to see which operations are available in the authorized workspace. Every canonical tool name starts with `tokportal_`. MCP tool discovery and the generated OpenAPI catalogue are authoritative; do not invent or reuse unprefixed legacy aliases.

Frequently used tools:

- Workspace and pricing: `tokportal_get_current_user`, `tokportal_get_credit_balance`, `tokportal_list_credit_transactions`, `tokportal_list_countries`, `tokportal_list_platforms`, `tokportal_get_credit_costs`
- Bundles: `tokportal_create_bundle`, `tokportal_create_bundles_bulk`, `tokportal_list_bundles`, `tokportal_get_bundle`, `tokportal_publish_bundle`, `tokportal_unpublish_bundle`, `tokportal_add_video_slots`, `tokportal_add_edit_slots`
- Account setup: `tokportal_get_bundle_account`, `tokportal_configure_bundle_account`, `tokportal_request_bundle_account_corrections`, `tokportal_finalize_bundle_account`
- Videos: `tokportal_list_bundle_videos`, `tokportal_configure_bundle_video`, `tokportal_batch_configure_bundle_videos`, `tokportal_request_bundle_video_corrections`, `tokportal_finalize_bundle_video`, `tokportal_unschedule_bundle_video`, `tokportal_reset_bundle_video`
- Delivered accounts: `tokportal_list_accounts`, `tokportal_get_account`, `tokportal_list_account_bundles`, `tokportal_reveal_account_credentials`, `tokportal_retrieve_account_verification_code`
- TokPortal Coverage: `tokportal_get_account_managed_subscription`, `tokportal_reactivate_account_managed_subscription`, `tokportal_cancel_account_managed_subscription`
- Account work: `tokportal_create_account_edit_request`, `tokportal_get_account_edit_request`, `tokportal_rewarm_account`
- Analytics: `tokportal_get_analytics_dashboard`, `tokportal_get_analytics_account`, `tokportal_get_account_analytics`, `tokportal_get_analytics_series`, `tokportal_get_analytics_contract`, `tokportal_get_video_analytics`, `tokportal_get_comment_pulse`
- Uploads: `tokportal_upload_video`, `tokportal_upload_video_direct`, `tokportal_upload_image`, `tokportal_upload_image_direct`, `tokportal_upload_image_from_url`

## Important Rules

1. **Use `tokportal_create_bundle` for one bundle.** Use `tokportal_create_bundles_bulk` only when the user explicitly requests multiple accounts or bundles.
2. **Confirm before creating bundles.** State the exact bundle count and total credit cost, then wait for explicit confirmation.
3. **Use live references.** Read country codes with `tokportal_list_countries` and the authenticated workspace price with `tokportal_get_credit_costs`.
4. **Bulk creation multiplies.** Total bundles equal `accounts_count` multiplied by the number of platforms.
5. **TokPortal Coverage belongs to the saved account.** Additional bundles never duplicate it. Read the current Coverage period and workspace-specific renewal quote with `tokportal_get_account_managed_subscription`.
6. **Paused Coverage blocks account work.** Use the dedicated read endpoint to show the exact arrears and reactivation price before asking for payment confirmation.
7. **Credential and verification-code reveal are the same permanent event.** Show the exact disclosure, effective price, and `policy_version`; retry only after explicit acceptance.
8. **Refunds are item-specific.** Coverage periods are never refunded. Eligible flows may restore only unused video slots, eligible warming, and the initial account setup charge.
9. **Commenting is separate from bundle creation.** The former bundle moderation add-on is unavailable. Read the workspace price before confirming a comment task.
10. **Eligible ban restoration has strict boundaries.** Coverage must have been active at the ban occurrence, the account must never have been revealed, and the claim must be opened within 15 days under the Ban and Replacement Policy. Eligible restored credits expire after 60 days.

## Example Workflows

### Create a TikTok account with five videos

Call `tokportal_get_credit_costs`, show the exact preview, then call `tokportal_create_bundle` only after confirmation.

### Check account analytics

Call `tokportal_list_accounts`, then `tokportal_get_account_analytics` for the selected accounts.

### Bulk video distribution

Confirm the multiplied bundle count and price, then call `tokportal_create_bundles_bulk`.

## API Reference

- **Base URL:** `https://app.tokportal.com/api/ext`
- **Auth:** `X-API-Key` header
- **Rate limits:** Follow the current API documentation and any retry instructions returned by the service.
- **Full docs:** [developers.tokportal.com](https://developers.tokportal.com)

## Credits and pricing

Use `tokportal_get_credit_costs` for current workspace prices and `tokportal_get_credit_balance` for the available service credits. Before an operation that spends credits, show the user the current quote for the requested quantities and obtain approval. An eligible workspace can also have a separate AI wallet.

## Support

- Documentation: [developers.tokportal.com](https://developers.tokportal.com)
- Support: [Contact TokPortal](https://www.tokportal.com/contact)
- npm package: [tokportal-mcp](https://www.npmjs.com/package/tokportal-mcp)
