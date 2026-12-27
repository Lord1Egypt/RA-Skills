---
name: moonlight-doctor
description: Free read-only diagnostic for Sunshine/Apollo + Moonlight game streaming on Windows — black screens, disconnects, low fps, dead controller, duplicate game instances, Plex upload saturation, and DPI supersampling. Use when a Moonlight stream goes black, lags, drops, or the controller stops responding.
version: 1.0.1
permissions:
  filesystem: readOnly
---

# Moonlight Doctor

Moonlight stream black-screening every few minutes? Stuck at low fps with a controller that won't respond? This free diagnostic walks the causes in the order that actually finds them, and includes a read-only PowerShell script that gathers the evidence on your Windows host. It changes nothing on your machine.

Built from a real failure: black screens, 18 fps, and a dead controller in the same session, caused by a duplicate game instance, Plex saturating the upload, and DPI supersampling — all three at once.

## Try it in 30 seconds

Install:

```
clawhub install moonlight-doctor
```

Then describe your symptom:

```
Use moonlight-doctor — my Moonlight stream keeps going black and the game is slow.
```

```
Use moonlight-doctor — the stream looks fine but my controller does nothing.
```

## What it checks, in order

1. **Duplicate game instances.** Some games run under two executable names (for example `bg3` and `bg3_dx11`). A hidden second copy can halve your GPU. Check both names, not just the one you launched.
2. **Upload saturation.** Remote Plex can use 10–20 Mbps and Moonlight another 15. Against a typical ~35 Mbps cable upload, that leaves almost no headroom — and saturation looks like black screens. If headroom is under 10 Mbps, drop Moonlight to 10–12 Mbps and enable router SQM/QoS.
3. **Client settings for remote play.** Native resolution, 60 fps (not 120), 15 Mbps, HEVC, HDR off, Balanced pacing, Optimize off.
4. **DPI supersampling.** If the game renders wider than the stream (for example 4194 px into a 2796 px stream), the virtual display scale is not 100%.
5. **Controller not responding.** The game must be the foreground window. Press A or move the left stick first; never tap the touchscreen to wake it.
6. **Black or white bars / cropped picture.** The game window may be stuck at 1920x1080 on the virtual display. Resize it to fill, and launch through the game app rather than the generic Virtual Display entry.

## Get evidence from your Windows host

The included `Moonlight-Doctor.ps1` checks duplicate instances, GPU, displays and DPI scaling, Sunshine/Apollo host status, and upload headroom. Run it on the Windows host:

```
powershell -ExecutionPolicy Bypass -File .\Moonlight-Doctor.ps1 -UploadMbps 35
```

Replace `35` with your plan's upload speed. No install, no admin rights.

## Honest limits

- Diagnosis only. It tells you what is wrong and what to change; it does not change settings, kill processes, or edit your config for you.
- Windows host with Sunshine or Apollo, streaming to a Moonlight client. It is not a general network or router troubleshooter.
- Bitrate math is only as good as the upload speed you give it. Measure yours if you don't know it.

## Permissions

- Read-only. The skill and the script inspect and report; neither writes, uploads, or modifies anything.
