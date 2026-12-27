---
name: keygeo-geo-audit
version: 0.3.1
description: Run local Chinese GEO (Generative Engine Optimization) checks with keygeo-cli — 32-item website AI readability audit + unified 8-item China SEO & content supplemental checks (Baidu RSA/ECDSA TLS with dual-cert fallback, Baidu verification 404 conflict, content layer depth, display-width title CTR guidance, dateUpdate, entity schema completeness, analytics tracking, llms.txt/sitemap drift) + Baidu Spider HTML rules (large iframe P0, placeholder/duplicate title, URL hygiene, early charset), offline --file HTML check, internal link scanning (keygeo links), actionableIssues repair confirmation protocol, err_class(user/system) error classification, multi-engine IndexNow + Baidu API push, 13-item Chinese community anti-rejection draft review, and streaming Nginx/Cloudflare AI crawler & AI referrer log analysis.
display_name: "KeyGEO 中文 GEO 与官网 AI 可读性体检｜青禾创想"
display_name_en: "KeyGEO Chinese GEO & Website AI Readability Audit"
description_zh: "免费开源的中文 GEO / AI SEO 检测技能（MIT 协议，纯本地运行）：32 项官网 AI 可读性排查、robots/llms.txt/百度抓取规则检查、离线 HTML 体检、中文社区发稿自检与 Nginx/Cloudflare AI 爬虫日志分析。由上海青禾创想科技有限公司（青禾创想 KeyGEO）开源维护。"
description_en: "Free open-source MIT CLI skill for Chinese GEO (Generative Engine Optimization) & AI SEO audits: 32 website AI readability checks, robots/llms.txt/Baidu Spider rules, offline HTML check, community draft review, and streaming Nginx/Cloudflare AI crawler log analysis. By Qinghe Chuangxiang KeyGEO."
---


# KeyGEO Local GEO Skill (`keygeo-cli` v0.3.1)

Open-sourced under the MIT License by **青禾创想 KeyGEO（上海青禾创想科技有限公司）** · https://www.keygeo.cn · https://github.com/wanshan9000/keygeo-cli

## How to Run the CLI

- If installed via ZIP (`https://www.keygeo.cn/downloads/keygeo-skill.zip`) inside `<skills目录>/keygeo/`: run `node <skills目录>/keygeo/dist/cli.mjs <command>` (requires Node.js >= 20).
- If installed via npm / GitHub (`https://github.com/wanshan9000/keygeo-cli`): run `npx -y --package=keygeo-cli@0.3.1 keygeo <command>`.

## When to Use This Skill

1. **Before deploying a generated or updated static HTML page**: run `keygeo check --file ./dist/index.html --base https://example.com/ --json` (zero network requests) to catch large `iframe` blockers, `noindex`, CSR empty shells, placeholder/overlong `<title>`, missing `description`/`canonical`/`viewport`, dirty URLs, `<meta name="dateUpdate">`, and `<meta charset>` outside the first 1024 bytes.
2. **After deploying or auditing a live website**: run `keygeo check https://example.com --pages 5 --json` (or MCP `keygeo_check_website`) to run all 32 AI readability checks + Baidu RSA TLS check + multi-page duplicate `<title>` check + `llms.txt` / `sitemap.xml` drift checks.
3. **To inspect or export internal links before submission**: run `keygeo links <file.html|url> --base https://example.com/ --out ./urls.txt` (or MCP `keygeo_extract_links`) to separate same-site links, cross-site links, and non-canonical URLs (uppercase paths / tracking parameters).
4. **After deploying a release**: run `keygeo push https://example.com/sitemap.xml --indexnow --baidu` (dry-run by default; add `--submit` ONLY after explicit user confirmation).
5. **Before publishing articles to Chinese communities** (知乎 / CSDN / 掘金 / 微信公众号 / 小红书): run `keygeo review ./draft.md --brand "<品牌名>"` (advisory only, never blocks publishing).
6. **When diagnosing AI crawler 403 blocks or AI referrer traffic**: run `keygeo logs ./access.log --top 10`.

## Confirmation-First Repair Protocol (`actionableIssues`)

When `keygeo check --json` returns items in `actionableIssues[]` (`rule / severity / source / url / desc / fix / impact / autoFixScope`):

1. **Never silently rewrite code without confirmation.** Group findings by priority (`P0` → `P1` → `optional`) and present them clearly to the user:
   > 发现 {N} 处可优化项，请先确认修改范围：
   > - **[{severity}] {rule}**：{desc}
   >   - 建议改法：{fix}
   >   - 改动影响：{impact}（范围：`{autoFixScope}`）
   > 回复「确认」逐条修改、「跳过」保持原样，或「全部确认」由我一次性修完并复检。
2. **Respect `autoFixScope` strictly**:
   - `head_meta_only`: edit ONLY `<head>` metadata (`<title>`, `<meta>`, `<link rel="canonical">`, JSON-LD). **Never** alter business logic, CSS styles, or interactive JS scripts.
   - `dom_structure`: warn the user that layout/DOM changes require functional regression testing after editing.
   - `server_config`: explain the exact Caddy/Nginx/WAF/301 change clearly; never run remote server or production deployment commands without explicit authorization.
   - `manifest_sync`: sync `llms.txt` / `sitemap.xml` / `feed.xml` dates and copy together.
3. **Verify zero regressions**: after applying approved edits, re-run `keygeo check` (`--file` or URL) and confirm the targeted issues are resolved.

## Error Handling Protocol (`err_class`)

All CLI `--json` errors and MCP `tools/call` errors carry structured `err_class`:
- **`err_class: "user"`**: user-fixable input, missing file, SSRF boundary, bad token, or quota issue. Relay `message` and `hint` directly to the user; do **not** fabricate workarounds or bypass SSRF rules.
- **`err_class: "system"`**: upstream timeout, remote 5xx, or unexpected internal failure. Relay `message`, `hint`, and `error_id` verbatim; do **not** guess root causes or loop-retry indefinitely.

## Command Reference

### 1. Website & Offline HTML Audit (`keygeo check`)

```bash
# Offline static HTML audit (zero network requests)
keygeo check --file ./dist/index.html --base https://example.com/ --json

# Live public site (single page or core 5 pages + cross-page duplicate title check)
keygeo check https://example.com --pages 5

# Local dev server (explicitly opt in to localhost)
keygeo check http://localhost:3000 --pages 5 --allow-localhost

# CI gate: exit code 2 only on P0 blockers (HTTP errors, WAF 403, CSR shell, large iframe, noindex)
keygeo check https://example.com --pages 5 --fail-on p0
```

Severity guide (anti-anxiety):
- **P0 blockers**: homepage/subpage unreachable, WAF/robots blocking real-time crawlers, accidental `noindex`, CSR empty shell, or large main-content `<iframe>` (`>60%` / `100%` with `<240` chars body text; `<noscript>` does not count).
- **P1 important**: ECDSA-only TLS certificate (Baidu verification handshake failure, with TLS 1.2 RSA dual-cert fallback), conflicting Baidu site verification codes with 404 verify files, thin content layer (sitemap ≤10 URLs & ≤1 content page), placeholder `<title>` (`Untitled`/`未命名`/`index`...), 3× repeated title phrases, multi-page duplicate `<title>`, `meta keywords` stuffing (>10 terms), `<title>`/`<h1>` mismatch, non-canonical URLs (uppercase paths / tracking params), or `llms.txt`/`sitemap.xml` drift.
- **optional notes**: `<title>` display width over 64/72 display bytes (ASCII=1, CJK=2; mixed CJK+English within 64 display bytes passes without false positives; no indexing/ranking penalty, CTR display guidance only), `<meta name="dateUpdate">` (Chinese pages), `Organization` entity schema completeness & `Article.author` attribution, analytics/telemetry script detection, `<meta charset>` inside first 1024 bytes, `<meta name="applicable-device" content="pc,mobile">`, decorative small `<iframe>`, `llms.txt` / `ai_discovery` hints.

### 2. Internal Link Scanner (`keygeo links`)

```bash
# Scan local HTML file and export clean same-site URLs
keygeo links ./dist/index.html --base https://example.com/ --out ./urls.txt

# Scan live URL
keygeo links https://example.com/ --json
```

### 3. Multi-Engine Active Push (`keygeo push`)

```bash
# Dry-run preview first (zero external POSTs)
keygeo push https://example.com/sitemap.xml --indexnow --baidu

# Real POST only after explicit user confirmation (tokens stay in env vars and are redacted)
INDEXNOW_KEY=<key> BAIDU_PUSH_TOKEN=<token> \
  keygeo push https://example.com/sitemap.xml --indexnow --baidu --submit
```

### 4. 13-Item Chinese Community Draft Review (`keygeo review`, Advisory Only)

```bash
keygeo review ./draft.md \
  --brand "品牌规范名" \
  --identity community_personal \
  --compare \
  --queries "核心选型检索词1,核心选型检索词2"
```

### 5. Streaming AI Crawler & Referrer Log Analysis (`keygeo logs`)

```bash
keygeo logs ./access.log --top 10
```

### 6. One-Click Skill Install Prompt (`keygeo skill-prompt`)

```bash
keygeo skill-prompt
```

## Local Zero-Config MCP Mode

Start stdio MCP with:

```bash
keygeo mcp
```

Exposed 5 local stateless tools (no account required):
- `keygeo_check_website` (supports `url` or offline `filePath` + optional `baseUrl`)
- `keygeo_extract_links` (supports `url` or `filePath` + optional `baseUrl` / `outFile`)
- `keygeo_push_urls`
- `keygeo_review_draft`
- `keygeo_analyze_logs`
