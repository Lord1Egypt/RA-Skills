set -euo pipefail
trap 'echo "Preflight failed on $1 at line $LINENO" >&2' ERR
test "$(id -un)" = "$2"
test "$HOME" = "/home/$2"
test "$(uname -m)" = x86_64
grep -q 'Alibaba Cloud Linux 3' /etc/os-release
# Validate the interface actually used inside the site, including multi-NIC hosts.
ip -o -4 addr show up | awk -v addr="$1" '{split($4, a, "/"); if (a[1]==addr) found=1} END {exit !found}'
test "$#" -eq 6
for peer in "${@:3}"; do
    [[ $peer == "$1" ]] && continue
    src=$(ip -4 route get "$peer" | awk '{for(i=1;i<=NF;i++) if($i=="src"){print $(i+1);exit}}')
    [[ $src == "$1" ]] || { echo "Route to $peer uses $src instead of $1" >&2; exit 1; }
done
sudo -n true
test "$(nproc)" -ge 8
awk '/MemTotal/ {exit ($2 < 48*1024*1024)}' /proc/meminfo
for path in /data/1 /data/log; do
    test -w "$path"
    test "$(df -Pk "$path" | awk 'END {print $4}')" -ge 41943040
done
test "$(df -Pk /data/1 | awk 'END {print $4}')" -ge 125829120
test "$(df -Pk "$HOME" | awk 'END {print $4}')" -ge 20971520
for path in ~/ocp-test ~/.obd ~/logservice ~/oceanbase ~/ocp_agent /data/1/obd-resources/ocpfinal \
            /data/1/oseek20 /data/1/minio /data/log/logservice; do
    if [[ -e $path || -L $path ]]; then echo "Already exists: $path" >&2; exit 1; fi
done
listeners=$(ss -ltnH)
if grep -Eq ':(8080|288[1-46]|789[01]|9000|9901|6288[89]) ' <<<"$listeners"; then
    echo 'Deployment port in use' >&2
    exit 1
fi
rpm -q iputils libaio net-tools sysstat openssl >/dev/null
