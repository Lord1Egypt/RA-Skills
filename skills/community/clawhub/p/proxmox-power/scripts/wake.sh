#!/usr/bin/env bash
# Wake the server with a Wake-on-LAN magic packet, then wait for it to answer.
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/lib.sh"
if [ -z "${WOL_MACS:-}" ]; then echo "ERROR: WOL_MACS is not set in $CONFIG_FILE."; exit 3; fi
if is_up 1; then echo "Server '$SERVER_NAME' is already up ($SERVER_HOST responds)."; exit 0; fi

sender="$WOL_SENDER"
if [ "$sender" = auto ]; then
  if grep -qi microsoft /proc/version 2>/dev/null; then sender=windows; else sender=linux; fi
fi

if [ "$sender" = windows ]; then
  # WSL's NAT network can't broadcast onto the LAN, so send from Windows.
  PS=/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
  [ -x "$PS" ] || { echo "ERROR: powershell.exe not found; set WOL_SENDER=linux."; exit 4; }
  out=$("$PS" -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w "$DIR/wol.ps1")" \
        -Macs "${WOL_MACS// /,}" -Targets "${WOL_BROADCASTS// /,}" 2>&1 | tr -d '\r')
else
  out=$(python3 "$DIR/wol.py" $WOL_MACS -- $WOL_BROADCASTS 2>&1)
fi
rc=$?
if [ $rc -ne 0 ] || ! echo "$out" | grep -q "Magic packet sent"; then
  echo "ERROR: failed to send magic packet ($sender): $out"; exit 4
fi

echo "Magic packet sent via $sender. Waiting up to ${WAKE_TIMEOUT}s for $SERVER_HOST..."
start=$(date +%s)
while [ $(( $(date +%s) - start )) -lt "$WAKE_TIMEOUT" ]; do
  if is_up 1; then echo "Server '$SERVER_NAME' is up after $(( $(date +%s) - start ))s."; exit 0; fi
  sleep 5
done
echo "No response after ${WAKE_TIMEOUT}s. Check the sender is on the server's LAN, the cable is in the WoL-enabled NIC, WoL is enabled in BIOS/OS, and the server has power."
exit 1
