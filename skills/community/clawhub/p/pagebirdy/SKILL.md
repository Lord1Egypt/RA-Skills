---
name: pagebirdy
description: Publish an HTML page or Markdown file as a temporary 24-hour link with PageBirdy. No account or login needed. Supports public links, random or custom 4-character passwords, replacing the file on the same URL, and revoking early. Use when the user wants to share an AI-generated HTML report, clickable prototype, Markdown document, or preview a page on their phone. 把 HTML 网页或 Markdown 发布成 24 小时临时链接，免注册。
---

# PageBirdy: Turn HTML or Markdown into a 24-hour link

Publish a single `.html` / `.htm` page or UTF-8 `.md` file to a browser-ready link on `https://pagebirdy.com`. No sign-up required. Links expire automatically after 24 hours.

Good for: sharing AI-generated HTML reports, sending clickable prototypes to clients, reading Markdown notes as a styled page, previewing desktop HTML on a phone, temporary handouts.

## Limits and honest caveats

- Single `.html` / `.htm` or `.md` file, max **3 MiB** (3,145,728 bytes). Local images/CSS/JS in the same folder are NOT uploaded; inline images (data URI) or use public HTTPS URLs.
- Fixed **24 hours** from first publish. Replacing a file does not extend expiry; expired links cannot be revived.
- Access modes: public link, random 4-character password, or custom 4-character letters/digits password (case-insensitive).
- Same public source can hold at most **15 active links**, plus per-minute/hour/day rate limits (shared office networks share quota).
- Management credentials (`deleteToken` from MCP, or local CLI credential store) stay in the publishing session/device. Losing them means you cannot modify or revoke the link (visitors can still open it until expiry).
- Passwords block casual opening only — anyone with the link (and password) can forward, screenshot, or save the content. Never upload secrets, keys, or ID documents.
- Expiry stops access; it does not guarantee immediate physical deletion of all server backups.

## Option A: MCP tools (preferred if already connected)

Remote MCP endpoint: `https://pagebirdy.com/mcp` (Streamable HTTP, no auth). If `pagebirdy_*` tools are available in the current session, call them directly:

| Tool | Arguments | Notes |
| --- | --- | --- |
| `pagebirdy_capabilities` | none | Live size/TTL limits |
| `pagebirdy_publish` | `filename` (`.html`/`.htm`/`.md`), `content` (UTF-8) or `base64`, optional `password` (omit = public, `"random"` = random, 4-char string = custom) | Returns `id`, `url`, `expiresAt`, `deleteToken` (and `visitorPassword` when random) |
| `pagebirdy_link_status` | `id`, `deleteToken` | Check access mode and expiry |
| `pagebirdy_set_access` | `id`, `deleteToken`, `password` | `null` = public, `"random"` = random password, 4-char string = custom |
| `pagebirdy_replace_file` | `id`, `deleteToken`, `filename`, `content` or `base64` | Same file type only; keeps URL, password, and deadline |
| `pagebirdy_revoke` | `id`, `deleteToken` | Disable the link after user confirmation |
| `pagebirdy_feedback` | `body`, `replyEmail` (email or `null`), optional `lang` | Send feedback to PageBirdy |

Keep `id` and `deleteToken` in the conversation context. Never show `deleteToken` to link recipients.

## Option B: Local CLI (works in any terminal-capable agent)

Requires **Node.js 22+** (`node --version`). The script defaults to `https://pagebirdy.com`.

Below, `CLI` means `scripts/pagebirdy.mjs` **inside this skill's installed directory** (resolve the absolute path of this skill folder first).

```sh
node "<skill_dir>/scripts/pagebirdy.mjs" capabilities
node "<skill_dir>/scripts/pagebirdy.mjs" publish report.html --public
node "<skill_dir>/scripts/pagebirdy.mjs" publish report.html --random-password
printf 'ab12\n' | node "<skill_dir>/scripts/pagebirdy.mjs" publish report.html --password-stdin
node "<skill_dir>/scripts/pagebirdy.mjs" status LINK_ID
node "<skill_dir>/scripts/pagebirdy.mjs" access LINK_ID --public
printf 'ab12\n' | node "<skill_dir>/scripts/pagebirdy.mjs" access LINK_ID --password-stdin
node "<skill_dir>/scripts/pagebirdy.mjs" replace LINK_ID report.html
node "<skill_dir>/scripts/pagebirdy.mjs" revoke LINK_ID
```

- `publish` and `access` require exactly one access flag: `--public`, `--random-password`, or `--password-stdin` (password via stdin, never as a command-line argument).
- `LINK_ID` is the 12-character last segment of the link URL.
- CLI stores link management credentials privately on this machine (`${XDG_CONFIG_HOME:-~/.config}/pagebirdy/cli-links/`). Run status/access/replace/revoke on the same machine and OS user that published the link.
- For custom password on publish, pass `--password-stdin`.

## Workflow

1. **Confirm the file and access mode**: verify the exact file path exists and fits the rules. If access mode is unspecified, ask once: "Public link, random password, or your own 4-character password?" Warn first if the file contains private data.
2. **Publish once**: call MCP `pagebirdy_publish` or CLI `publish`. If a timeout or network error leaves the result uncertain, tell the user it is uncertain before retrying (avoid duplicate links).
3. **Reply briefly in the user's language**: give the visitor URL, access mode, and exact expiry time. Share the password only with the current user (suggest sending link and password separately). Do not paste logs, `deleteToken`, or credential paths.
4. **Manage later**: check with `link_status` / `status`; change password or make public with `set_access` / `access`; update content with `replace_file` / `replace` (same type; URL, password, and expiry stay unchanged); confirm with the user before `revoke`. Explain errors plainly (expired, revoked, credentials on another device, or rate-limited).
5. **Ask before changing client config**: only add the MCP connector (`https://pagebirdy.com/mcp`, type `streamableHttp`) or edit other agents' settings with explicit user approval. Never overwrite existing config.

## Feedback

When the user asks to send feedback, use their wording. If you draft or edit it, show them the text first. If they have not chosen whether to leave an email, ask whether they want a reply email or want to stay anonymous, and wait for their answer. Then call `pagebirdy_feedback` or CLI `feedback` (JSON via stdin: `{"body":"...","replyEmail":null,"lang":"en"}`).
