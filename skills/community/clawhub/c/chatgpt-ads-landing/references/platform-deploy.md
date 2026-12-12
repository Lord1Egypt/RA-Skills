# Deploying ChatGPT Ads Static Landing Pages

Every page builds into a self-contained static directory at `dist/<slug>/` (`index.html`, `robots.txt`, `sitemap.xml`, `assets/*`). It has zero runtime server dependencies and deploys cleanly to any static host.

## Recommended Hosting Options

### 1. Cloudflare Pages (recommended, free global CDN)
Install Wrangler locally (`pnpm add -D wrangler` or globally) before deploying.

1. First deploy (if you do not yet know the assigned public URL):
   ```bash
   node scripts/build.js
   wrangler pages deploy dist/<slug> --project-name <project-name>
   ```
2. Copy the assigned HTTPS root URL (for example `https://<project-name>.pages.dev/` or your custom domain, with a trailing slash) into `pages/<slug>/page.json` under `"url"`.
3. Rebuild, verify all 26 offline checks pass with no placeholders, and redeploy:
   ```bash
   node scripts/build.js && node scripts/check.js <slug>
   wrangler pages deploy dist/<slug> --project-name <project-name>
   ```
4. **WAF check**: If using a custom domain behind Cloudflare Proxy, ensure Bot Fight Mode / Managed Rules do not challenge `OAI-AdsBot` (see [Cloudflare WAF guide](https://chatgpt-ads-checker.pages.dev/guides/cloudflare-waf-oai-adsbot?ref=clawhub)).

### 2. Vercel
Install Vercel CLI (`pnpm add -D vercel` or globally):
```bash
node scripts/build.js
vercel deploy dist/<slug> --prod
```
Backfill `"url"` in `pages/<slug>/page.json`, run `node scripts/build.js && node scripts/check.js <slug>`, and run `vercel deploy dist/<slug> --prod` once more.

### 3. Netlify
Install Netlify CLI (`pnpm add -D netlify-cli` or globally):
```bash
node scripts/build.js
netlify deploy --prod --dir=dist/<slug>
```
Backfill `"url"`, run `node scripts/build.js && node scripts/check.js <slug>`, and deploy final production assets.

### 4. Static ZIP Upload (`scripts/package.js`)
Use this for any drag-and-drop static hosting panel or CDN bucket:
- `package.js` zips the *contents* of `dist/<slug>/` directly (never wrapping an outer folder) and strips `__MACOSX/` and dotfiles.
- Output path: `out/<slug>-<yyyymmdd-hhmm>.zip` (UTC timestamp).
- First deploy (before `"url"` is known): `node scripts/package.js <slug> --force` → upload zip with `index.html` as entry and public access enabled (OpenAI's crawler requires public unauthenticated access) → backfill `"url"` in `page.json` → run `node scripts/package.js <slug>` (must pass without `--force`) → upload the newest zip.

**Why URL backfill matters:** `"url"` populates `<link rel="canonical">`, `og:image`, `robots.txt` (`Sitemap:`), and `sitemap.xml`. Always re-run `build.js` + `check.js` after setting `"url"`, and always verify live files match `dist/<slug>` with `verify.mjs <url> --dist dist/<slug>`.

## Post-Deploy Verification Checklist
1. **Zero-setup cloud crawler check** *(sends only the public URL you pass to `https://chatgpt-ads-checker.pages.dev/api/skill-check`; do not pass confidential URLs or tokens)*:
   ```bash
   node <skill>/scripts/cloud-check.mjs https://<your-live-url>/
   ```
2. **Full local Chrome check (live == build, Pixel 202, Geo, Consent)**:
   ```bash
   node <skill>/scripts/verify.mjs https://<your-live-url>/ --dist dist/<slug>
   ```
