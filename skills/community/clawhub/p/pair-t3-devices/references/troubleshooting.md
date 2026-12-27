# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| No "Add the backend" prompt; the trace log gained no `DesktopWebLinks.receive` line | the link never reached the app | macOS over SSH needs the same user logged in at the console, then `open` works from the SSH session. Linux needs a GUI session in that shell: `t3-pair.ps1` imports it (`systemctl --user show-environment`, `DISPLAY`, `DBUS_SESSION_BUS_ADDRESS`); if that still fails, have the user open the link there by hand |
| `Cannot find module '…/t3code:/pair?…'` and a `Node.js v…` line (Linux) | `ELECTRON_RUN_AS_NODE=1` inherited from a shell the T3 Code server spawned | `env -u ELECTRON_RUN_AS_NODE xdg-open '<app link>'` |
| `xdg-open: no method is available for opening 't3code:…'` | no handler for the `t3code` scheme for that user | start the desktop app once as that user (it registers the handler); check with `xdg-mime query default x-scheme-handler/t3code`; set it with `xdg-mime default <app>.desktop x-scheme-handler/t3code` |
| The prompt appears but Add fails ("Could not add backend") | the link expired, or the viewer cannot reach the origin | compare with the `Expires:` time; from the viewer run `curl -s -o /dev/null -w "%{http_code}" <origin>/` (`200` expected); mint again |
| `t3 pair` prints a `127.0.0.1` pairing URL | the server is on loopback (normal behind Tailscale Serve) | ignore the printed address and pass `-Origin <the tailnet or LAN origin>`: the code is not tied to the address |
| Paired, but threads are still missing | the sidebar filter | Projects → All environments; hides are remembered per device |
| A machine lists the same app twice under Settings → Sharing & access | paired twice; each pairing is one session | revoke one there, or `t3 auth session revoke <id>` |
| A `T3 Code · <machine> \| bot` session exists and no sessions show | that is an agent link, not an app connection | pair the app (this skill); agent links never list sessions |
| `t3 status` says `LAN off` / `T3 Connect off` although pairing works | that command reflects the `t3 up` CLI and service only | ignore it here; `tailscale serve status` and `server-runtime.json` are the truth |
| `t3 environment list` shows a link as `expired` | agent links last 30 days | `t3 pair` on the target, then `t3 environment link <origin> --pairing-code <code> --access <mode>` on the hub |
| An app stopped seeing a machine after some weeks | a paired session unused for 30 days must be paired again | run this skill for that pair |
| `-ViewerOs` guesses wrong for a machine | the OS of the **viewer's** app, not of the hub | `macos` for a Mac desktop app, `linux` for a Linux desktop app, `windows` only with `-OpenOn local` on that Windows machine |
