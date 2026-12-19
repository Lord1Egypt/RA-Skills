---
name: xps-plex
category: ops
description: >
  Project a page or Plex live TV on a second Hyprland machine over SSH.
  Use for channel changes, fullscreen video, silent or frozen playback,
  remote browser status and v2rayN startup.
---

# Project Plex on a second screen

Use the commands below from the skill directory. The MCP server calls the same script. Never forward arbitrary shell commands.

## Choose a command

| Command | Purpose |
|---|---|
| `scripts/xps-plex.sh status` | Check the proxy listener, process counts and window titles. |
| `scripts/xps-plex.sh start-proxy` | Start v2rayN if necessary. |
| `scripts/xps-plex.sh open` | Open the configured page in Firefox. |
| `scripts/xps-plex.sh open --browser brave --windowed` | Open a Brave window without requesting fullscreen. |
| `scripts/xps-plex.sh change-channel reuters` | Request a channel in Firefox and sample playback. |
| `scripts/xps-plex.sh playback-status` | Check the focused Firefox Plex window without sending keys. |
| `scripts/xps-plex.sh player-fullscreen` | Send `f` once when the Plex guide is visible. |
| `scripts/xps-plex.sh unmute` | Send `m` once when the player shows a crossed-out speaker and Firefox has no audio stream. |

Use a lowercase Plex channel slug or an alias. Reject arbitrary URLs in channel requests.

| Alias | Plex slug |
|---|---|
| `reuters` | `the-reuters-60` |
| `cops` | `cops-2` |
| `euronews-it` | `euronews-italiano` |
| `movieitaly` | `movieitaly-channel` |
| `newsworld` | `newsworld` |

Channel availability varies by region. For another channel, check its `watchUrl` in the Plex guide through the active proxy.

## Check playback

1. Check `status` before launching a browser.
2. For a channel request, use `change-channel` even when a Plex window exists.
3. Compare `requested` with `media channel`. If they differ, report the mismatch.
4. Check `playback` and `Firefox audio` separately.
5. If the player is loading, repeat `playback-status` after the page settles.

One Firefox window can contain several tabs. The media session can belong to a background tab. A matching title or media channel alone cannot confirm the visible channel.

The script compares two samples three seconds apart. It hashes the center of the fullscreen window on the remote host. It discards the pixels there. A static scene can resemble frozen video. Animated controls can resemble moving video.

| Evidence | Interpretation |
|---|---|
| Clock advances and pixels change | Playback likely. Check the channel and audio separately. |
| Clock advances and pixels stay identical | Possible frozen video, background tab or static scene. |
| `Playing` with a stationary clock and identical pixels | Possible buffering. Check again before reporting recovery. |
| `Paused` with changing pixels | Conflicting evidence. Report playback as unverified. |
| Missing player metadata or unavailable capture | Report the missing evidence. |

## Check fullscreen and sound

Hyprland mode `2` describes the browser window. The guide can still surround the video. Mode `1` means maximize. Verify that the guide disappears before reporting fullscreen video.

Both player keys toggle state. Never repeat either key blindly. The script targets the focused Plex window by address with `hl.dsp.send_shortcut`. It requires the dedicated Firefox profile. It needs no `wtype`.

1. Check the default sink with `pactl get-sink-mute @DEFAULT_SINK@`.
2. Check the audio route with `wpctl status`. A display named `DP-1` can carry HDMI audio.
3. If Firefox has an existing stream, check its mute, volume and `Corked` fields with `pactl list sink-inputs`.
4. If no stream exists, check playback progress and the speaker icon.
5. After `unmute`, confirm that the Firefox stream becomes active on the intended sink.

An absent stream can indicate muted playback, buffering or a stalled player. A corked stream has stopped delivering audio. Never raise the sink volume without approval.

## Launch and recovery

Firefox reads proxy preferences from `~/.mozilla/firefox/plex-proxy/user.js` at startup. The script requests current-tab navigation for external URLs. An existing session may open another tab until Firefox restarts. If the profile or window is ambiguous, stop. Never kill Firefox manually.

Brave accepts `--proxy-server` at launch. The launcher can restart Brave if it lacks that flag. Check for unrelated work first.

v2rayN needs the XWayland display number. The launcher reads it from the XWayland command line. Keep the proxy window separate from the playback workspace.

After a router restart, verify the SSH alias and host key. Compare peer and gateway latency over IPv4 and IPv6. Test the proxy separately. HTTP 200 alone cannot establish sustained throughput. Without comparable earlier samples, report current performance only.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `XPS_SSH_HOST` | `xps` | Trusted SSH alias |
| `XPS_URL` | `https://watch.plex.tv/live-tv/channel/newsworld` | Default page for `open` |
| `XPS_PROXY_URL` | `http://127.0.0.1:10808` | Brave proxy |
| `XPS_PROXY_ADDR` | `127.0.0.1:10808` | Listener check |
| `XPS_V2RAY_DIR` | `$HOME/pool/Downloads/rog_drive/v2rayN-linux-64` | Remote binary directory |
| `XPS_PROXY_WORKSPACE` | `2` | Preferred proxy workspace |

Firefox uses the loopback HTTP proxy on port `10808`. If the proxy is unavailable, `open` can still launch the browser. Report proxy failure separately.

Background: [Projecting a Page Onto Another Machine](https://github.com/j3ffyang/ai-thoughts/blob/main/docs/261110-projecting-a-page-onto-another-machine.md) and [A Skill or an MCP Server?](https://github.com/j3ffyang/ai-thoughts/blob/main/docs/261111-skill-vs-mcp.md).
