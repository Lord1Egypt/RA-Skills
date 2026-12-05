#!/usr/bin/env bash
# Run a built K10 firmware in esp32sim and save what its screen shows.
# No board needed. Build first (pio run), then:
#
#   bash scripts/k10-sim.sh ../my-k10-project            # 3 emulated seconds, one PNG
#   bash scripts/k10-sim.sh ../my-k10-project 1.5        # custom duration
#   bash scripts/k10-sim.sh ../my-k10-project --script press.txt
#   bash scripts/k10-sim.sh --demo                       # build+run examples/smiley, 3 frames
#
# Options: --out PNG  --script FILE  --env NAME  --console uart0|usb|both|none  --show-console
#   --light N          ambient light in lux for LTR303ALS (default 500)
#   --temp C           temperature for AHT20 (default 25)
#   --humidity PCT     relative humidity for AHT20 (default 50)
#   --tilt NAME        none|left|right|forward|back|up|down for SC7A20H gesture
#   --shake            one shake pulse on SC7A20H (clears any tilt gesture)
#   --accel X,Y,Z      raw 12-bit signed accelerometer counts, overrides tilt
#   --sensors FILE     KEY=VALUE lines from a file (keys: light temp humidity tilt shake accel)
#
# Script file lines are esp32sim host actions, e.g.
#   1.2 press btnA 200        press A for 200 ms at t=1.2 s
#   3.0 stop
# Sensor values reach the board through K10_SIM_* environment variables. CLI flags win over
# values from --sensors; both win over values already present in the environment.
# Other environment: ESP32SIM=/path/to/esp32sim, ESP32SIM_ROM=/path/to/esp32s3_rev0_rom.elf
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SKILL="$(cd "$HERE/.." && pwd)"
ORIG_PWD="$PWD"
PROJ=""; SECS="3.0"; OUT=""; SCRIPT=""; ENVNAME=""; CONSOLE="uart0"; DEMO=0; SHOW=0
LIGHT=""; TEMP=""; HUMIDITY=""; TILT=""; ACCEL=""; SHAKE=""

read_sensors() {
  local f="$1" line
  f="$(cd "$ORIG_PWD" && cd "$(dirname "$f")" && pwd)/$(basename "$f")"
  [ -f "$f" ] || { printf 'sensor file not found: %s\n' "$1" >&2; exit 2; }
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%%#*}"
    line="$(printf '%s' "$line" | tr -d '[:space:]')"
    [ -n "$line" ] || continue
    case "$line" in
      light=*|K10_SIM_LIGHT=*)       LIGHT="${line#*=}" ;;
      temp=*|K10_SIM_TEMP=*)         TEMP="${line#*=}" ;;
      humidity=*|K10_SIM_HUMIDITY=*) HUMIDITY="${line#*=}" ;;
      tilt=*|K10_SIM_TILT=*)         TILT="${line#*=}" ;;
      shake=*|K10_SIM_SHAKE=*)       SHAKE="${line#*=}" ;;
      accel=*|K10_SIM_ACCEL=*)       ACCEL="${line#*=}" ;;
      *) printf 'unknown sensor key: %s\n' "$line" >&2; exit 2 ;;
    esac
  done < "$f"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --demo)    DEMO=1; shift ;;
    --out)     OUT="$2"; shift 2 ;;
    --script)  SCRIPT="$2"; shift 2 ;;
    --env)     ENVNAME="$2"; shift 2 ;;
    --console) CONSOLE="$2"; shift 2 ;;
    --show-console) SHOW=1; shift ;;
    --light)   LIGHT="$2"; shift 2 ;;
    --temp)    TEMP="$2"; shift 2 ;;
    --humidity) HUMIDITY="$2"; shift 2 ;;
    --tilt)    TILT="$2"; shift 2 ;;
    --accel)   ACCEL="$2"; shift 2 ;;
    --shake)   SHAKE=1; shift ;;
    --sensors) read_sensors "$2"; shift 2 ;;
    -h|--help) sed -n '2,/^# Other environment:/p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*)        printf 'unknown option: %s\n' "$1" >&2; exit 2 ;;
    *)         if [ -z "$PROJ" ]; then PROJ="$1"; else SECS="$1"; fi; shift ;;
  esac
done

case "$TILT" in
  ""|none|flat|left|right|forward|back|up|down|screen-up|screen-down) ;;
  *) printf 'unknown tilt: %s (expected none|left|right|forward|back|up|down)\n' "$TILT" >&2; exit 2 ;;
esac
case "$LIGHT" in ""|*[!0-9]*) [ -z "$LIGHT" ] || { printf 'light must be a non-negative integer\n' >&2; exit 2; } ;; esac
# Only override variables the caller actually supplied; inherited K10_SIM_* still work.
if [ -n "$LIGHT" ]; then export K10_SIM_LIGHT="$LIGHT"; fi
if [ -n "$TEMP" ]; then export K10_SIM_TEMP="$TEMP"; fi
if [ -n "$HUMIDITY" ]; then export K10_SIM_HUMIDITY="$HUMIDITY"; fi
if [ -n "$TILT" ]; then export K10_SIM_TILT="$TILT"; fi
if [ -n "$ACCEL" ]; then export K10_SIM_ACCEL="$ACCEL"; fi
if [ -n "$SHAKE" ]; then export K10_SIM_SHAKE="$SHAKE"; fi

# ---- simulator binary ------------------------------------------------------
SIM="${ESP32SIM:-}"
if [ -z "$SIM" ]; then
  for c in "$HOME/.k10-esp32sim/target/release/esp32sim.exe" \
           "$HOME/.k10-esp32sim/target/release/esp32sim" \
           "$SKILL/../esp32sim-main/target/release/esp32sim.exe" \
           "$SKILL/../esp32sim-main/target/release/esp32sim"; do
    [ -x "$c" ] && SIM="$c" && break
  done
fi
[ -n "$SIM" ] && [ -x "$SIM" ] || {
  printf 'esp32sim not found. Build it once with:\n  bash %s/k10-sim-setup.sh\n' "$HERE" >&2; exit 1; }

# ---- mask ROM ELF ---------------------------------------------------------
ROM="${ESP32SIM_ROM:-}"
if [ -z "$ROM" ]; then
  for c in "$HOME/.platformio/packages/tool-esp-rom-elfs/esp32s3_rev0_rom.elf" \
           "$HOME"/.espressif/tools/esp-rom-elfs/*/esp32s3_rev0_rom.elf; do
    [ -f "$c" ] && ROM="$c" && break
  done
fi
[ -n "$ROM" ] && [ -f "$ROM" ] || {
  printf 'esp32s3_rev0_rom.elf not found. It ships with the K10 PlatformIO packages;\npoint at it with ESP32SIM_ROM=/path/to/esp32s3_rev0_rom.elf\n' >&2; exit 1; }
# The ROM lives outside the project tree, so it keeps an absolute path; a Windows
# esp32sim.exe cannot read an MSYS path like /c/Users/...
case "$SIM" in *.exe) command -v cygpath >/dev/null && ROM="$(cygpath -w "$ROM")" ;; esac

# ---- demo mode ------------------------------------------------------------
if [ "$DEMO" = 1 ]; then
  PROJ="$SKILL/examples/smiley"
  printf '==> building examples/smiley (pio run)\n'
  PIO="$(command -v pio || true)"
  [ -n "$PIO" ] || PIO="$HOME/.platformio/penv/bin/pio"
  [ -x "$PIO" ] || { printf 'PlatformIO not found; expected pio on PATH or %s\n' "$PIO" >&2; exit 1; }
  # cd instead of `pio run -d`: a native Windows pio cannot open an MSYS path like /c/Users/...
  ( cd "$PROJ" && "$PIO" run >/dev/null ) || { printf 'build failed\n' >&2; exit 1; }
  mkdir -p "$PROJ/sim"
  bash "$HERE/k10-sim.sh" "$PROJ" 3.00 --out sim/01-smile.png
  bash "$HERE/k10-sim.sh" "$PROJ" 3.26 --out sim/02-blink.png
  printf '1.2 press btnA 200\n' > "$PROJ/sim/actions.txt"
  bash "$HERE/k10-sim.sh" "$PROJ" 3.00 --out sim/03-laugh.png --script "$PROJ/sim/actions.txt"
  printf '==> frames in %s/sim\n' "$PROJ"
  exit 0
fi

[ -n "$PROJ" ] || { printf 'usage: bash k10-sim.sh <project-dir> [seconds]\n' >&2; exit 2; }

# Run from inside the project and pass relative paths: that works with both the
# native Windows binary and POSIX builds.
cd "$PROJ"

# ---- locate the build -----------------------------------------------------
if [ -n "$ENVNAME" ]; then
  BUILD=".pio/build/$ENVNAME"
else
  BUILD=""
  for d in .pio/build/*/; do
    [ -f "${d}firmware.bin" ] && BUILD="${d%/}" && break
  done
fi
[ -n "$BUILD" ] && [ -f "$BUILD/firmware.bin" ] || {
  printf 'no firmware.bin under %s/.pio/build - run `pio run` first\n' "$PWD" >&2; exit 1; }
for f in bootloader.bin partitions.bin; do
  [ -f "$BUILD/$f" ] || { printf 'missing %s in %s\n' "$f" "$BUILD" >&2; exit 1; }
done

mkdir -p sim
[ -n "$OUT" ] || OUT="sim/sim-${SECS}s.png"
EXTRA=()
if [ -n "$SCRIPT" ]; then
  # Resolve against the caller's directory, then keep a copy inside the project so the
  # emulator only ever sees a path relative to the firmware it is booting.
  sd="$(dirname "$SCRIPT")"; sb="$(basename "$SCRIPT")"
  script_abs="$(cd "$ORIG_PWD" && cd "$sd" && pwd)/$sb"
  [ -f "$script_abs" ] || { printf 'script not found: %s\n' "$SCRIPT" >&2; exit 1; }
  [ "$script_abs" = "$PWD/sim/actions.txt" ] || cp "$script_abs" sim/actions.txt
  EXTRA=(--script sim/actions.txt)
fi

# ---- run ------------------------------------------------------------------
# K10 = ESP32-S3, 16 MB flash, 8 MB PSRAM. The report line is printed at exit.
if [ "$SHOW" = 1 ]; then
  "$SIM" --board unihiker-k10 --boot rom --rom "$ROM" \
    --bootloader "$BUILD/bootloader.bin" --ptable "$BUILD/partitions.bin" \
    --app "$BUILD/firmware.bin" --flash-mb 16 --psram-mb 8 \
    --console "$CONSOLE" --no-dump --max-seconds "$SECS" ${EXTRA[@]+"${EXTRA[@]}"} \
    --tft-png "$OUT" 2>&1
else
  # Default: only the verdict, not the boot log and the "device not found" chatter.
  "$SIM" --board unihiker-k10 --boot rom --rom "$ROM" \
    --bootloader "$BUILD/bootloader.bin" --ptable "$BUILD/partitions.bin" \
    --app "$BUILD/firmware.bin" --flash-mb 16 --psram-mb 8 \
    --console "$CONSOLE" --no-dump --max-seconds "$SECS" ${EXTRA[@]+"${EXTRA[@]}"} \
    --tft-png "$OUT" 2>&1 | grep -E 'k10 tft|\[emu\] stop|panic|assert|Guru Meditation|Backtrace' || true
fi
printf '  -> %s\n' "$PWD/$OUT"
