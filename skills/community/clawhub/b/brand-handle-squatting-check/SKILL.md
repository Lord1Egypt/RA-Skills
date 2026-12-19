---
name: brand-handle-squatting-check
description: Audit domain availability across 30 curated TLDs (or any ICANN TLD) and 30 developer, creator, and social handles in parallel batches to detect brand squatting, lookalike domains, and defensive registration costs via Dotslug MCP or CLI.
---

# Brand & 30-Handle Batch Squatting Check

Use this skill when a user wants to audit an existing brand, product name, or shortlist against lookalike domains and username squatting across developer registries, creator platforms, and social networks.

## Mandatory Rules

1. **Preserve honest 3-state verdicts.** Report `available`, `taken`, and `uncertain` exactly as returned. Never mark `uncertain` as `available` or `taken`. All-uncertain responses charge `0` units.
2. **Batch instead of polling one by one.** Send up to `50` names per `check_batch` request (`10` max when `deepSocial: true`) or pipe a list file into `npx dotslug --file`.
3. **Never fabricate squatting claims.** For `taken` domains, provide the returned `vaneformUrl` so the user can inspect whether a domain hosts an active site rather than guessing intent.
4. **Compare 3-year total cost for defensive picks.** Rank registrars by `firstYearUsd + renewalUsd * 2` across Cloudflare, Porkbun, Spaceship, Dynadot, Namecheap, Name.com, and GoDaddy using the clean non-affiliate `buyUrl`.
5. **Surface quota responses verbatim.** On HTTP `401`, `402`, or `429`, show `error.message`, `error.agentHint`, `upgradeUrl` (`https://dotslug.com/pricing`), and `accountUrl` (`https://dotslug.com/account`).

## Workflow

### Step 1: Build a focused variant list

Start from the canonical brand slug (for example `launchgrid`) and add only high-signal defensive variants:

- Common prefix/suffix variants: `getlaunchgrid`, `launchgridhq`, `launchgridapp`, `launchgridlabs`, `uselaunchgrid`, `trylaunchgrid`
- Hyphenated or shortened forms if relevant (`launch-grid`)
- Keep anonymous trial batches to `<= 3` names (`Core`), free API key batches to `<= 5` names, and prepaid pack batches to `<= 50` names (`<= 10` with `deepSocial: true`).

### Step 2: Run the batch audit via Dotslug MCP (`https://dotslug.com/mcp`)

Screen all 30 curated TLDs and all 30 handles across standard platforms (`2` units/name, requires `Authorization: Bearer dsl_live_...`):

```json
{
  "names": ["launchgrid", "getlaunchgrid", "launchgridhq", "launchgridapp"],
  "tldPreset": "all",
  "handlePreset": "all"
}
```

Include Deep Social (`instagram`, `linkedin`, `reddit`, `producthunt`) when checking consumer/brand impersonation risk (prepaid credits required, `3` units/name or `4` with Extended, max `10` names/batch):

```json
{
  "names": ["launchgrid", "getlaunchgrid", "launchgridhq"],
  "tldPreset": "core",
  "handlePreset": "social",
  "deepSocial": true
}
```

Use `check_handles` (`includeDomains: false`) for handle-only monitoring, or `check_domains` (`includeHandles: false`) for TLD defensive sweeps.

### Step 3: Or run via CLI (`npx dotslug`)

```bash
export DOTSLUG_API_KEY="dsl_live_..."
npx dotslug --file brand-variants.txt --preset all --handles all --csv > audit.csv
```

With Deep Social and Markdown output:

```bash
npx dotslug launchgrid getlaunchgrid launchgridhq --preset core --handles social --deep-social --md
```

### Step 4: Present an actionable squatting matrix

Group findings clearly for the user:

1. **Taken targets (`taken`)** — List occupied domains (with `vaneformUrl`) and occupied social/registry handles (`profileUrl`) so the team can verify legitimate overlap vs. impersonation.
2. **Defensive registrations (`available`)** — List unowned high-risk TLDs (`.com`, `.ai`, `.dev`, `.io`, `.app`, `.org`) with the lowest 3-year total registrar quote and direct `buyUrl`, plus unowned handles (`github`, `npm`, `pypi`, `x`, `huggingface`, `dockerhub`, etc.) to claim.
3. **Unresolved targets (`uncertain`)** — List separately with the returned `reason` for manual verification or a targeted `forceRefresh: true` retry (`2` units/name).

## Platform Coverage (30 Handles)

- **Core / Dev**: `x`, `github`, `npm`, `pypi`, `gitlab`, `huggingface`, `dockerhub`, `crates`, `rubygems`, `homebrew`, `devto`, `hackernews`, `youtube`, `bluesky`, `telegram`, `discord`
- **Creator**: `substack`, `medium`, `figma`, `dribbble`, `gumroad`, `linktree`, `buymeacoffee`, `producthunt` (`deepSocial`)
- **Social**: `tiktok`, `twitch`, `pinterest`, plus `instagram`, `reddit`, `linkedin` (`deepSocial`)

Docs: `https://dotslug.com/docs` · Remote MCP: `https://dotslug.com/mcp-server` · Pricing: `https://dotslug.com/pricing`
