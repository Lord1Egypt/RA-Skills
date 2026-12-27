# A machine without SSH: as the viewer, or as the host

Use this only when `ssh -o BatchMode=yes -o ConnectTimeout=8 <alias> true` fails for that machine. SSH is faster and keeps the pairing link out of agent threads.

## Prerequisite

The hub needs an existing **agent link** to this machine: `t3 environment list --json` on the hub lists its `environmentId`. A delegated agent there (`delegate_task` or a thread send with that `environmentId`) is the only remote shell you have, and without SSH the link cannot be created remotely (see [prerequisites.md](prerequisites.md)). With no agent link, the user does the step by hand on that machine.

## Agree on the rule first

A pairing link is a password, and through a delegated agent it has to appear in that agent's task text or its reply. Ask first:

> The link for `<viewer>` → `<host>` will pass through the agent thread on `<machine>`. It is single-use and expires in 15 minutes. OK?

On a no, or no answer, the user does that step by hand.

## As the viewer: open a link there

1. **Mint on the host** with `t3 pair --label "<viewer> app" --ttl 15m`, over SSH or by hand (`t3-pair.ps1` cannot mint without opening). The code is the text after `token=`.
2. **Build the app link** the way `t3-pair.ps1` does: `t3code://pair?pairingUrl=` followed by the percent-encoded `<origin>/pair#token=<code>` (`[uri]::EscapeDataString(...)` in PowerShell, `encodeURIComponent(...)` elsewhere).
3. **Send the viewer's agent this**, telling it not to click, answer or dismiss the prompt, because the user will:

   ```sh
   env -u ELECTRON_RUN_AS_NODE xdg-open 't3code://pair?pairingUrl=<encoded>'; echo "OPEN_EXIT=$?"
   sleep 8; grep -c 'DesktopWebLinks.receive' ~/.t3/userdata/logs/desktop.trace.ndjson
   ```

   Every shell a T3 Code server spawns inherits `ELECTRON_RUN_AS_NODE=1`. Without `env -u` the desktop binary starts as plain Node and fails with `Cannot find module '…/t3code:/pair?…'`, while `xdg-open` still exits 0.
4. The link is delivered only when the `DesktopWebLinks.receive` count went up. Then hand over and verify as in steps 3 and 4 of `SKILL.md`.

## As the host: mint there

A delegated agent on the **host** runs `~/.t3/bin/t3 pair --label "<viewer> app" --ttl 15m` and replies with only the `Pairing URL:` and `Expires:` lines, so the same OK applies. Build the app link as in step 2 above and open it on the viewer yourself, since `t3-pair.ps1` cannot take a ready-made code. On a macOS viewer over SSH:

```sh
ssh <viewer-alias> "open 't3code://pair?pairingUrl=<encoded>'"
```

Verify as in step 4 of `SKILL.md`, reading the host's session list by agent or by hand.

## No app to prompt

A viewer with no GUI session (a headless server) has no app to prompt. Use a web browser or the phone app with the host's pairing URL instead.
