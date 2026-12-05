#!/usr/bin/env bash
# mac_health.sh — read-only health report for a macOS host, in ONE ssh round trip.
#
# Every probe runs inside a single remote bash, so the cost is one TCP+RTT
# instead of one per probe. That matters: the LAN path jitters 22-109 ms, and
# the tunnel path crosses two oceans twice.
#
# Nothing here writes, installs, kills or needs sudo. If a probe is missing or
# slow, it degrades to a line of text; it never aborts the report.
#
# Usage:
#   mac_health.sh [host]           # fast tier; host from the argument or $MAC_HOST
#   mac_health.sh --full [host]    # adds log scan, update check, hardware profile
#
# Aliases come from ~/.ssh/config, so nothing here is address-specific. Pass the
# alias or export MAC_HOST. A machine reached two ways has two aliases; prefer
# the LAN one when on the same network, since the tunnel costs ~2x the RTT.

set -uo pipefail

full=0
target=""
case "${1:-}" in
	--full) full=1; target="${2:-}" ;;
	-h|--help) sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
	"") ;;
	*) target="$1" ;;
esac
: "${target:=${MAC_HOST:?set MAC_HOST or pass a host as the first argument}}"

start=$(date +%s)

ssh -o BatchMode=yes -o ConnectTimeout=15 "$target" "FULL=$full bash -s" <<'EOS'
say() { printf '\n=== %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }

say "host"
printf 'name      %s\n' "$(hostname)"
printf 'model     %s (%s)\n' "$(sysctl -n hw.model 2>/dev/null)" "$(uname -m)"
printf 'os        %s %s\n' "$(sw_vers -productName)" "$(sw_vers -productVersion)"
printf 'build     %s\n' "$(sw_vers -buildVersion)"
printf 'cpu       %s (%s cores)\n' "$(sysctl -n machdep.cpu.brand_string 2>/dev/null)" "$(sysctl -n hw.ncpu)"
printf 'memory    %s GB\n' "$(( $(sysctl -n hw.memsize) / 1073741824 ))"
printf 'booted    %s\n' "$(sysctl -n kern.boottime | sed 's/.*} //')"
printf 'uptime    %s\n' "$(uptime | sed 's/^ *//')"
printf 'console   %s\n' "$(stat -f %Su /dev/console 2>/dev/null)"

say "load and memory pressure"
printf 'loadavg   %s\n' "$(sysctl -n vm.loadavg | tr -d '{}')"
printf 'swap      %s\n' "$(sysctl -n vm.swapusage)"
have memory_pressure && memory_pressure 2>/dev/null | tail -3

say "disk"
df -h / /System/Volumes/Data 2>/dev/null | sed 's/^/  /'
if [ "$FULL" = 1 ]; then
	have diskutil && diskutil list 2>/dev/null | grep -E '^/dev/disk|APFS Volume|GUID_partition' | head -20 | sed 's/^/  /'
fi

say "top by cpu"
ps -Ao pcpu=,pid=,comm= -r 2>/dev/null | head -6 | sed 's/^/  /'

say "top by memory"
ps -Ao rss=,pid=,comm= -m 2>/dev/null | head -6 | awk '{printf "  %8.1f MB  %-6s %s\n", $1/1024, $2, $3}'

say "power"
pmset -g batt 2>/dev/null | sed 's/^/  /'
pmset -g therm 2>/dev/null | grep -iE 'cpu_speed_limit|thermal' | sed 's/^/  /'
printf 'sleep     %s\n' "$(pmset -g 2>/dev/null | awk '/^ *sleep /{print $2" min"}' | head -1)"

say "security posture"
printf 'filevault %s\n' "$(fdesetup status 2>/dev/null)"
printf 'sip       %s\n' "$(csrutil status 2>/dev/null)"
printf 'gatekeeper %s\n' "$(spctl --status 2>/dev/null)"
printf 'firewall  %s\n' "$(/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate 2>/dev/null | sed 's/^.*: //')"

say "backup"
printf 'latest    %s\n' "$(tmutil latestbackup 2>/dev/null || echo 'none')"
tmutil destinationinfo 2>/dev/null | grep -E 'Name|Kind|Mount Point' | sed 's/^/  /'

say "network"
for i in en0 en1; do
	addr=$(ipconfig getifaddr "$i" 2>/dev/null) && printf '%-9s %s\n' "$i" "$addr"
done
route -n get default 2>/dev/null | grep -E 'gateway|interface' | sed 's/^/  /'
ifconfig 2>/dev/null | awk '/inet6 [23]/{print "  inet6 " $2}' | head -3

if [ "$FULL" = 1 ]; then
	say "recent errors (last 30 min)"
	log show --last 30m --predicate 'messageType == "error"' --style compact 2>/dev/null \
		| tail -15 | sed 's/^/  /'
	say "software updates available"
	softwareupdate -l 2>&1 | grep -vE '^Software Update Tool|^$' | head -10 | sed 's/^/  /'
	say "hardware profile"
	system_profiler SPHardwareDataType 2>/dev/null \
		| grep -E 'Model Name|Model Identifier|Chip|Processor|Memory|Serial|Hardware UUID' \
		| sed -E 's/(Serial Number \(system\): ).*(.{4})$/\1****\2/; s/(Hardware UUID: ).*/\1(masked)/' \
		| sed 's/^/  /'
fi
EOS

printf '\n--- report took %ss\n' "$(( $(date +%s) - start ))"
