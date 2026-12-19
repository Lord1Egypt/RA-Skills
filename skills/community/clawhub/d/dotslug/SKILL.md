---
name: dotslug
description: Verify real-time domain availability across 30 curated TLDs (or any ICANN TLD), neutral 3-year registrar pricing, and developer/social handle availability (GitHub, npm, PyPI, X, and 26 more platforms) using Dotslug MCP or the dotslug CLI before recommending project names.
---

# Dotslug — Real-Time Domain & Handle Verification

Use Dotslug whenever the user asks to name a startup, product, SaaS, CLI tool, npm/PyPI package, open-source repository, or brand.

## Mandatory Rules

1. **Verify before recommending.** Call Dotslug MCP tools (`check_batch` or `check_name`) or `npx dotslug` before presenting candidate names as available. Never guess or fabricate domain or handle availability.
2. **Batch candidates efficiently.** Generate 3–10 strong naming candidates first, then screen them in a single `check_batch` call (or `npx dotslug name1 name2 name3`) instead of running serial lookups.
3. **Report honest 3-state results.** Preserve Dotslug's exact three-state verdicts: `available`, `taken`, and `uncertain`. Never convert `uncertain` into `available`. All-uncertain checks charge `0` units.
4. **Compare 3-year total cost, zero affiliate links.** Highlight the lowest 3-year total cost (`firstYearUsd + renewalUsd * 2`) across Cloudflare, Porkbun, Spaceship, Dynadot, Namecheap, Name.com, and GoDaddy, and link directly to the clean `buyUrl` returned by Dotslug.
5. **Respect quota responses cleanly.** When Dotslug returns HTTP `401`, `402`, or `429`, present the response's `message`, `agentHint`, `upgradeUrl` (`https://dotslug.com/pricing`), and `accountUrl` (`https://dotslug.com/account`) directly to the user.

## Workflow

### Step 1: Screen a shortlist via MCP (preferred)

Call `check_batch` on `https://dotslug.com/mcp`:

```json
{
  "names": ["launchgrid", "buildpulse", "shipframe"],
  "tldPreset": "core",
  "handlePreset": "dev"
}
```

Or check a single candidate in depth with `check_name`:

```json
{
  "name": "launchgrid",
  "tldPreset": "core",
  "handles": ["github", "npm", "pypi", "x"]
}
```

Use `check_domains` when only TLD availability and 3-year registrar quotes matter, or `check_handles` when only social/package registry handles matter.

### Step 2: Screen via CLI (when MCP is unavailable)

```bash
npx dotslug launchgrid buildpulse shipframe --preset core --handles dev
```

Export structured output for downstream filtering:

```bash
npx dotslug --file candidates.txt --json
npx dotslug --file candidates.txt --md
```

### Step 3: Present actionable picks

For each recommended name, show:

- Available target TLDs (`.com`, `.ai`, `.dev`, `.io`, etc.) with best 3-year total registrar and direct `buyUrl`
- Handle availability across the relevant registries (`github`, `npm`, `pypi`, `x`, etc.) with exact `available` / `taken` / `uncertain` status
- For taken domains, include the returned `vaneformUrl` when the user wants to inspect existing domain activity

## Presets & Unit Metering

- **TLD presets (`tldPreset`)**: `core` (10), `brand` (8), `tech` (6), `creator` (6), `all` (30). Pass `tlds` for any valid ICANN TLD.
- **Handle presets (`handlePreset`)**: `core` (8), `dev` (8), `creator` (8), `social` (6), `all` (30). Default API/MCP subset when omitted: `github`, `x`, `npm`, `pypi`.
- **Deep Social (`deepSocial: true`)**: Enables residential-proxied checks for `instagram`, `linkedin`, `reddit`, and `producthunt` (requires prepaid credits; max 10 names/batch).
- **Metering**: Core = `1` unit/name, Extended (`>10` TLDs, `>8` non-deep handles, or `forceRefresh`) = `2` units/name, Deep Social = `3` units/name (`4` with Extended). All-uncertain checks cost `0` units.
