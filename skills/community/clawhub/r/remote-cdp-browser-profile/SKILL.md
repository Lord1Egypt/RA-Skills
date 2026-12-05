---
name: remote-cdp-browser-profile
description: "A fleet box should browse: drive its Chrome as an OpenClaw browser profile via forwarded CDP and an ssrfPolicy allowlist, then prove control."
---

# Remote CDP browser profile

Point an OpenClaw browser profile at a Chrome that is already running on a different machine, so agent browsing happens on that box's screen instead of the gateway host.

## 0. Check whether the box is already provisioned

Read `openclaw config get browser.profiles` and `browser.ssrfPolicy` before building anything. If a
profile for the box already exists and its host is in `allowedHostnames`, skip the registration
steps: the only work is reviving the browser and the forwarder. Prove liveness from the gateway
first (`curl -s --max-time 6 http://<host>:<forward-port>/json/version`); an empty body means the
processes died, not that the profile is misconfigured. A listening forwarder does not mean a
listening browser: check the upstream on the box before touching policy or the forwarder —
`ss -ltnp | grep -E '9222|9223'` plus `pgrep -af 'chrome --kiosk'`. A forwarder holding 9223 with
nothing behind it on 9222 produces the same "not reachable" message as an SSRF block, and the fix
is relaunching the kiosk, not reconfiguring the profile. Reuse the forwarder script already on the
box (typically `~/cdp-forward.py`) instead of writing another.

### Reviving a closed or misplaced kiosk window

Kill the old browser by exact process name, never by `pkill -f "<pattern>"`: the ssh or
`exec host=node` command string is itself a process, so a full-command pattern matches your own
shell and the call dies as SIGTERM with no output and no browser relaunched. Bracketing one
pattern does not help when another pattern in the same command is literal.

```bash
pkill -x chrome && sleep 3                    # exact comm, cannot match the shell
DISPLAY=:0 wmctrl -l                          # expect no Chrome window left
rm -f ~/.openclaw-kiosk/Singleton{Lock,Socket,Cookie}
cd ~ && DISPLAY=:0 setsid nohup ./kiosk.sh "<url>" >/tmp/kiosk.log 2>&1 </dev/null &
# (kiosk.sh = your launcher; the §1 command is all it needs to run)
sleep 12; DISPLAY=:0 wmctrl -l; curl -s --max-time 4 http://127.0.0.1:9222/json/version | head -c 120
```

Over ssh, run the launch with `ssh -n` and verify from the box in a second call
(`ss -ltn | grep 9222`, `DISPLAY=:0 wmctrl -l`, `curl -s http://127.0.0.1:9222/json/version`). The
call can still stay open after the browser is already up, because the remote shell's background job
holds the channel. A running handle is unknown state, never a failed launch: never relaunch to
"retry", because a second Chrome fights the first over the profile Singleton lock and the window
reverts to a blank session. Verify the page from the box, then kill the stuck session with
`process` action=kill. On a box that also serves a remote-desktop session, confirm that session's
processes are still running after the kill.

Pass the URL the owner should be looking at: a fresh kiosk opens exactly that page, so reviving is also how you restore the task in progress.

`exec host=node` runs synchronously with no continuation session, so the launch must be `setsid nohup ... &` with a `sleep` in the same command; a bare background job dies with the shell that started it.

Confirm the window reports desktop `0`. If it landed elsewhere, `wmctrl -s 0` switches and `wmctrl -r "<title>" -t 0` moves it — the owner sees the workspace that is active, not the one you think you launched into. If `xdotool` is absent, `wmctrl` and `xwininfo` usually cover the same ground.

A revived window that renders signed out is not a corrupt profile. Read the cookie store before concluding anything: `python3` with `sqlite3` on `<profile>/Default/Cookies`, `select name,is_persistent,expires_utc from cookies where host_key like '%<site>%'`. Site rows with no session cookie (e.g. `substack.sid`) mean the login is gone, not damaged. Re-authenticate through the site's own email-code flow and read the code from the owner's mailbox with whatever mail access you have; an owner-domain address can land in a different authenticated mailbox than the one you expect. After signing in, the session row reads `persistent=1` and a reload still shows you signed in — that pair is the proof, not the rendered page.

Stop the repeat instead of re-authenticating next time. Chrome writes session cookies to disk only when `session.restore_on_startup` is `1`, and it owns Preferences while running, so the value has to be set pre-launch: write the preference atomically (0600) into the profile before Chrome starts, and skip the write when Chrome already holds the profile — a small helper called from your launcher before `exec google-chrome` does it. It arms at the next launch, not the next close, so say that instead of implying the running window is protected. Test the write path on a scratch copy of the profile (key count +1, `restore_on_startup: 1`, a second run reports already armed); the live write is refused while the browser is up.

## 1. Start the remote Chrome with a dedicated profile

Launch it under the remote box's real display, not the node's inherited `DISPLAY`:

```bash
setsid env DISPLAY=:0 nohup google-chrome --kiosk \
  --user-data-dir="$HOME/.openclaw-kiosk" --remote-debugging-port=9222 \
  --remote-allow-origins='*' --no-first-run about:blank \
  > /tmp/kiosk.log 2>&1 < /dev/null &
```

`--remote-allow-origins='*'` is required or the DevTools WebSocket handshake from a non-localhost origin is rejected. `--user-data-dir` must be dedicated so the profile never shares cookies with anything else.

Resolve the display first: a node host often inherits a dummy `DISPLAY=:20` while the physical seat is `:0`. Confirm with `who` (the tty/`:N` column) and `ps -eo args | grep '[X]org'`.

When relaunching, never `pkill -f "<pattern>"` if the pattern appears in your own command line — it kills the shell running the request and the whole call dies as SIGTERM. Use `pkill -f "[p]attern"`, or take the pid from `ss -ltnp | grep <port>` and `kill` it.

## 2. Forward loopback to the LAN

Chrome 136 and later binds DevTools to `127.0.0.1` regardless of `--remote-debugging-address` (older builds honoured the flag), so on a current Chrome the port is not reachable from another host. Check the bind, then forward:

```bash
ss -ltnp | grep 9222
```

If it reads `127.0.0.1:9222`, run a TCP forwarder on the remote box from `0.0.0.0:9223` to `127.0.0.1:9222`. `socat` is often absent on a minimal box; a ~40-line python3 threaded socket relay is enough and python3 is present on Linux Mint.

Prove it from the gateway host before touching config:

```bash
curl -s --max-time 6 http://<remote-lan-ip>:9223/json/version
```

A JSON body with `Browser` and `Protocol-Version` means steps 1-2 are done. Do not proceed on a `curl` failure.

## 3. Register the profile by cdpUrl, not cdpPort

```bash
cp ~/.openclaw/openclaw.json ~/.openclaw/openclaw.json.bak-$(date +%Y%m%d-%H%M%S)
openclaw config set browser.profiles.<name> "{\"cdpUrl\":\"http://<remote-lan-ip>:9223\",\"headless\":false}" --strict-json --merge
openclaw config validate
```

`cdpPort` describes a browser the gateway launches locally; a remote endpoint needs `cdpUrl` with the forwarder port. `--merge` preserves the rest of the browser block.

## 4. Allowlist the host in ssrfPolicy before believing any reachability error

This step is the one that decides whether the work takes minutes or hours. After registering the profile, `browser action="tabs"` or `navigate` fails with:

```
Remote CDP for profile "<name>" is not reachable at http://<ip>:<port>.
```

That message is emitted by the CDP reachability policy, which is derived from `browser.ssrfPolicy`. A private-range IP is rejected as an SSRF target and the failure is reported as a network error.

Prove which cause you have: fetch the identical URL from the gateway process host.

```bash
node -e 'fetch("http://<remote-lan-ip>:9223/json/version").then(r=>r.text()).then(x=>console.log("OK",x.slice(0,80))).catch(e=>console.log("FAIL",e.cause&&e.cause.code))'
```

`OK` while the tool says unreachable means policy, not network. Fix with the narrow allowlist:

```bash
openclaw config set browser.ssrfPolicy.allowedHostnames '["<remote-lan-ip>","<meshnet-ip>"]' --strict-json --merge
```

Use `allowedHostnames` for the specific addresses; reserve `dangerouslyAllowPrivateNetwork` for when model-selected URLs are trusted deployment-wide. The browser service hot-reloads on this key, so no gateway restart is needed.

## 5. Prove the panel is lit, then prove control

A rendered page is not evidence the owner can see it. Check the panel first:

```bash
DISPLAY=:0 xset q | grep -A2 "DPMS is"
```

If it reads `Monitor is Off`, a display policy blanked the screen — not a power fault and not Chrome. `xset dpms force on` is re-asserted to off within seconds by that policy, so it is not a fix. Use the policy's own override:

```bash
# if the box runs a display policy, use that policy's documented override
sleep 4 && DISPLAY=:0 xset q | grep -A2 "DPMS is"
# and confirm from that policy's own state that the override is active
```

Clear the override when the task ends so the policy's normal schedule (it may be hard-off outside its active hours) resumes.

Then prove control from the gateway:

```
browser action="navigate"   profile=<name> url=https://example.com
browser action="screenshot" profile=<name>
```

Navigate to a **public** URL. The CDP allowlist does not extend to navigation: aiming the remote browser at another private address returns `browser navigation blocked by policy` even though the profile is connected. Add that hostname to `allowedHostnames` when LAN targets are genuinely wanted.

A returned `targetId`, a rendered screenshot, and a lit panel are the proof. Report the page URL, not the fact that the panel opened.

## 6. Make it survive a reboot

The forwarder and the kiosk are background processes and die with the machine. Say so explicitly when handing over, then install them as your init system's user units (systemd shown here; a root unit for the kiosk if it must own `:0`) so the browser role comes back unattended.

## Standing preferences

- One profile per machine, named for the box, so a later request can route to it without rediscovery.
- Remote browsing exists so the agent acts on a machine the owner can watch; target the physical `:0` seat, never a dummy display.
- Report the verified page URL and a screenshot. "The profile registered" is not evidence the browser is drivable.
