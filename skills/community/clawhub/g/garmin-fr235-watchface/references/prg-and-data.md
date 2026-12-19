# PRG format, app identification, and FIT data notes

## What a .prg file is

Not ELF, not a plain binary. It is Garmin's private Monkey C bytecode container.
Observable structure from `scripts/analyze_prg.py`:
- Header magic markers `D0 00 D0 00`, `60 60 C0 DE`, plus a "BA BE" style token
  and a 32-byte signature block.
- Body holds compiled class/method names, resource tables, and settings keys as
  ASCII strings — so an app can often be identified by its strings even though
  source is not recoverable.
- Companion settings files under `APPS/SETTINGS/*.SET` start with `AB CD AB CD`.

Identifying the six pre-existing PRGs on one FR235 (2026-12-16):
- `7BDE4949.PRG` → SDK sample watch face Simplicitime (strings: drawHourHand).
- `E1SE3805/5536/5605.PRG` → Garmin official faces (gauges / multi-timezone /
  themed background).
- `E1SE5509.PRG` → third-party self-made face (`NewProjectView.mc`, French
  low-battery string) — direct proof the watch accepts manually sideloaded prg.
- `E1SA0334.PRG` → 0-byte junk.

## Sideload safety

- Back up `APPS` before writing anything (`scripts/sideload.ps1` does this with a
  timestamped copy of the target file).
- Verify the copy with SHA256 on both ends — a matching hash proves a clean write.
- Enable on-watch: eject the drive, then on the watch Settings → Watch Face →
  select the new face (named per `strings.xml` AppName / manifest name).
- Rollback: delete `D:\GARMIN\APPS\<NAME>.PRG`, or copy the backed-up file back.
- Risk statement to repeat to the user: compilation success + format match +
  hash-match prove the file is written correctly, but only the real watch can
  confirm rendering. No screen capture is available in this environment.

## Reading activity data (optional capability)

- `scripts/garmin_read.py` parses `ACTIVITY/*.FIT` with `fitdecode` and writes
  `garmin_data.json`; also dumps SETTINGS/TOTALS/RECORDS/DEVICE frames. Read-only.
- `TOTALS.FIT` shows lifetime cumulative stats (all-time activities/distance),
  while `ACTIVITY/*.FIT` holds only recently stored sessions — the watch rolls
  these files over. Treat them as two different datasets, not a discrepancy.
- Timestamps: FIT times are UTC; `local_timestamp` in the activity message gives
  local start. FR235 here is configured UTC+8.
