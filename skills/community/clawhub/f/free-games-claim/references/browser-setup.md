# Browser setup for free-games-claim

Claims run in an OpenClaw browser profile that is **headed** (a real window) and **signed in** to each store.
Epic Games Store sits behind Cloudflare; a headless managed browser stays on "Just a moment..." and never reaches the product page.

## 1. Create a headed profile

Suggested name `games`. Pick a free CDP port.

```bash
openclaw config set browser.profiles.games '{"cdpPort":18803,"headless":false}' --strict-json --merge
openclaw config validate
```

Restart the Gateway to load it. Keep your default `openclaw` profile as it is.

## 2. Give the Gateway a display (Linux only)

OpenClaw refuses to start a headed profile when neither `DISPLAY` nor `WAYLAND_DISPLAY` is set in the Gateway process.
A Gateway started by systemd usually has neither, even on a desktop.

- **Desktop Linux / WSL2 with WSLg:** add a systemd drop-in, then `systemctl --user daemon-reload` and restart the Gateway.

  ```ini
  # ~/.config/systemd/user/openclaw-gateway.service.d/display.conf
  [Service]
  Environment=DISPLAY=:0
  Environment=WAYLAND_DISPLAY=wayland-0
  Environment=XDG_RUNTIME_DIR=/run/user/1000
  ```

  Check the values with `echo $DISPLAY $WAYLAND_DISPLAY $XDG_RUNTIME_DIR` in a desktop terminal (on WSLg `xdpyinfo -display :0` should answer).
- **Server without a screen:** run Xvfb (`Xvfb :99 &`) and set `DISPLAY=:99` the same way. You will need a VNC viewer or the Control UI Browser panel for the one-time sign-in.
- **macOS / Windows:** a headed profile opens a normal window; nothing extra.

Confirm with `browser action=doctor profile=games`: the headless check should say headed, and opening an Epic product page should show its real title, not "Just a moment...".

## 3. Sign in once

Open these in the `games` profile and sign in by hand (Control UI Browser panel **Take control**, or the window itself):

- `https://store.epicgames.com/`
- `https://store.steampowered.com/login/`
- `https://www.gog.com/`

The logins persist in the profile's user-data directory. Never paste store passwords into chat.

## 4. Alternatives

- `profile="user"` (existing-session, your everyday Chrome) also works, but needs you present to approve the attach and the browser must be running.
- A remote headed Chrome via `cdpUrl` (e.g. Windows Chrome from a WSL2 Gateway) works the same way; see OpenClaw's WSL2 + Windows remote CDP guide.
