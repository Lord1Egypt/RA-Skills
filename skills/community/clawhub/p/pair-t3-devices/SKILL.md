---
name: pair-t3-devices
description: >-
  Makes every T3 Code desktop app show every one of your machines' sessions, driven from a single device, by
  pairing each app with each other machine (an app-level connection, the only kind that lists another machine's
  projects and threads in the sidebar) and proving each one from the host's own session list. States the
  prerequisites up front: agent links are not among them unless a machine has no SSH. Use this skill whenever
  the user says "pair my devices", "connect the Mac app to the PC", "I can't see the sessions / threads from
  other devices", "see all my machines' threads in every app", "do the same setup on the other machine", "mint
  the pairing links from here", or "/pair-t3-devices" — even if they don't name the skill. Not for agent links
  between machines ("link environments so agents can delegate across machines").
---

# Pair T3 Devices

Pairs every T3 Code app with every machine from one device (the hub), hands each connection's one click to the user, and proves each connection from the host's own session list. The **host** is the machine being viewed; the **viewer** is the app that should show its sessions.

## Which connection the user needs

T3 Code has two unrelated kinds of connection, and only one shows sessions:

| | App connection (this skill) | Agent link |
|---|---|---|
| Created by | a pairing link minted on the host (`t3 pair`), opened in the viewer's app (`t3code://pair?pairingUrl=…`), then **Add the backend at `<origin>`?** | `t3 environment link <origin> --pairing-code <code> --access <mode>` |
| Gives | that app lists the host's projects and threads | agents on the hub can start, message and delegate threads on the host |
| Shows sessions in the sidebar | **yes** | **no** |
| Evidence on the host (`t3 auth session list`) | a `desktop` or `mobile` client from the viewer's address | a `T3 Code · <label> \| bot` session |
| Lifetime | stays signed in while used; pair again after 30 days unused | expires after 30 days |

Users say "link" or "connect" for both. "See sessions in my app" means an app connection; "let agents work there" means an agent link. Ask only when neither reading fits.

## Prerequisites

An agent link is not needed to see sessions. What each pairing needs, with the check that proves it, is in [references/prerequisites.md](references/prerequisites.md); run those checks before pairing. In short:

1. The host runs T3 Code and has an origin the viewer can reach: Tailscale Serve HTTPS, or a LAN port with Network access on.
2. The viewer's T3 Code desktop app is running with a person at its screen.
3. The hub can run one command on the viewer over SSH. Without SSH, the viewer needs an agent link that already exists, and the user's OK for a pairing link to pass through an agent thread ([references/no-ssh-machine.md](references/no-ssh-machine.md)).

## Workflow

1. **Inventory.** Run `& <skill-dir>/scripts/t3-app-matrix.ps1 -Remote 'mac=mac-air', 'linux=linux-box' -LocalName pc`, with one `name=ssh-alias` per machine you can SSH to. Rows are apps and columns are machines. `app: <client>` is a working pairing, `local` is the machine itself, `agent-link` or `-` is a missing pairing, and `?` is a machine that could not be reached (also listed on the `not reached:` line). An app under a raw address can be named with `-Names 'address=label'`. A machine you cannot SSH to gets no column: read its `t3 auth session list` by agent or by hand. `t3 environment list --json` on the hub says which machines an agent can reach.

   If every cell is filled and sessions are still missing, it is the sidebar filter (Projects → All environments), not a pairing.

2. **For each missing viewer → host:**
   - Viewer reachable over SSH: `& <skill-dir>/scripts/t3-pair.ps1 -MintOn <local|host-alias> -Origin <origin> -OpenOn <viewer-alias> -ViewerOs <macos|linux|windows>`. `-MintOn local` mints on the hub and `-OpenOn local` opens on the hub.
   - Host has no SSH: "As the host" in [references/no-ssh-machine.md](references/no-ssh-machine.md).
   - Viewer has no SSH: "As the viewer" in the same file, after the user's OK.
   - No agent link to that machine either: the user does it by hand. On the host, Settings → Sharing & access → Create link; in the viewer's app, Settings → Environments, paste it.

   Mint only when the user is ready to click, because a link is single-use and short-lived. The app queues links, so several prompts on one viewer wait their turn.

3. **Hand over.** Tell the user, per viewer, the exact prompt (`Add the backend at <origin>?`), to click **Add**, and the expiry time from the `minted:` line. The click is theirs: don't drive it with a GUI tool.

4. **Verify two facts for each pairing.**
   - Delivered: the viewer's `~/.t3/userdata/logs/desktop.trace.ndjson` gained a `DesktopWebLinks.receive` line. The opener's exit code is not evidence, since `xdg-open` exits 0 even when the app failed to start.
   - Connected: the host's `t3 auth session list` shows a `desktop` or `mobile` client from the viewer's address. A `bot` session is an agent link.

5. **Re-run the matrix and report** in these slots: `Matrix` (before → after), `Delivered` (per viewer), `Connected` (per host), `Not run`, `Hand-offs` (what the user still has to click, with its expiry). Add one line on lifetime: pairings last while used and are redone after 30 days unused. A check you did not observe goes under `Not run`.

## Limits

- **A pairing link is a password.** Never print a link or code in the chat, a log or a commit. `t3-pair.ps1` mints and opens in one step so the link stays inside the process.
- **Don't run `t3 pair --tailscale`** on a host whose Tailscale Serve port 443 serves something else, because it republishes on 443. Combine the code with the existing origin instead.

## What the scripts guarantee

`t3-pair.ps1` exits 0 when the link was opened, 2 on bad arguments or a failed mint, 3 when the link could not be opened. It prints `minted:`, `opened:`, `next:` and `verify:` lines and never the link. `-Ttl` defaults to `15m`, and `-DryRun` touches nothing. It refuses a placeholder origin, a remote Windows viewer, and a label with quotes.

`t3-app-matrix.ps1` is read-only. It exits 0 when printed, 1 when a machine could not be reached, 2 on bad arguments. Neither script writes files.

## Notes

- Verified on Windows (the hub) and macOS (a viewer over SSH). A Linux viewer over SSH and a Windows viewer are `not run`. T3 Code changes often; the reference is https://t3.codes/docs/remote-access.
- For a symptom, see [references/troubleshooting.md](references/troubleshooting.md). A failure it cannot explain goes to the `diagnose` skill if installed; otherwise reproduce once, quote the error, change one thing, retry once, then stop and report.
- Close with `tidy-up` if installed; otherwise delete the throwaway files you created and name what you kept.
