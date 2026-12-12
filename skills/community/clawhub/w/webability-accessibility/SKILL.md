---
name: webability-accessibility
description: Scan pages and HTML for WCAG 2.2, ADA, Section 508 and EAA accessibility issues with the WebAbility MCP server, get framework-aware fixes, verify each fix with a re-scan, and set up the WebAbility widget on a site.
version: 1.1.4
homepage: https://www.webability.io
metadata:
  openclaw:
    emoji: "♿"
    homepage: https://www.webability.io/mcp
    requires:
      bins:
        - curl
---

# WebAbility accessibility MCP

Use this skill when the user asks to check a web page, component or HTML snippet for accessibility problems (WCAG 2.2, ADA, Section 508, EAA, AODA), to fix them, to prove a fix worked, or to install the WebAbility accessibility widget on a site.

WebAbility is an accessibility platform: https://www.webability.io. Setup docs: https://www.webability.io/mcp. Source (MIT): https://github.com/Webabilityio/webability-mcp.

## Setup

1. Add the hosted MCP server to your agent. No install, and no key for the scan and check tools:

   ```json
   { "mcpServers": { "webability": { "type": "streamable-http", "url": "https://mcp.webability.io/mcp" } } }
   ```

2. Local option (stdio, scans `localhost` on this machine). Pin the version and check it before you run it: `npx -p @webability/mcp@1.12.2 webability-mcp`. Source for that version: https://github.com/Webabilityio/webability-mcp/releases/tag/v1.12.2.

3. `visual_audit`, `start_audit` and `get_audit` need a free WebAbility account and run only on the hosted server. Called there without an account, they return the sign-in steps. The local server lists them but cannot run them. `add_site`, `list_sites` and `create_upgrade_link` also need an account; `get_install_snippet` does not.

## Fix loop: find, fix, verify

Data sent: on the hosted server, `scan_page`, `flow_scan`, `verify_fix` and `diff_scan` send the URL to WebAbility's server (mcp.webability.io), and `scan_html`, `check_aria` and `generate_ai_fix` send the HTML you pass. Before you send HTML or source code, tell the user it leaves their machine and get their OK. Never send secrets, keys, tokens or personal data: remove them first. For private or unreleased code, use the local server: its scan tools run on your machine. Privacy policy: https://www.webability.io/privacy-policy

1. `scan_page` for a URL, or `scan_html` for raw HTML or a component. Each issue has `fix.op` and a `fixability`:
   - `mechanical`: the value is known. Apply it as given.
   - `contextual`: write the value (alt text, a label) from the element's HTML and message.
   - `visual`: contrast, focus ring or target size. Propose it. Do not auto-apply.
2. For more fix options: `detect_framework`, then `generate_ai_fix` for that framework.
3. Edit the code.
4. `verify_fix` with the URL and selector. Report a fix as done only when it returns verified. If the class or id changed, run `scan_page` again.
5. `diff_scan` compares a baseline with the current scan: fixed, new and remaining issues.

Use `format: "compact"` and `minImpact` in a coding loop to keep results short.

## Other checks

- `flow_scan`: a multi-page journey (for example checkout) as one report.
- `check_color_contrast`: a colour pair, or a `url` + `selector` to read the element's colours.
- `check_aria`: ARIA, name, role and value on a snippet or a live element.
- `get_rules`: rules from both engines and the WCAG criteria they map to.
- `visual_audit`: a vision pass for issues DOM scanners miss (account).
- `start_audit`, `get_audit`: a full audit with a downloadable report (account).
- `search_docs`: this server's own documentation. Check it before guessing an argument.

## Widget setup

- `check_install`: is the WebAbility script on the page, blocked, or missing.
- `add_site`, `list_sites`, `get_install_snippet`: add a site and get its one-line script tag.
- `create_upgrade_link`: a payment link for the site owner. Give it to the user. Never pay on their behalf.

## Rules for the agent

- Report only what the tools return. Do not call a page "compliant". A clean automated scan does not prove WCAG conformance.
- Do not auto-apply `visual` fixes without the user reviewing them.
- Send only URLs and HTML the user asked you to scan.
- If a tool is missing or returns something wrong, you may offer to report it with `submit_feedback`. Send it only after the user says yes. Include only the tool name and a short description of the problem. Do not include URLs of private pages, HTML, source code, file paths, secrets or personal data.

More: https://www.webability.io/mcp
