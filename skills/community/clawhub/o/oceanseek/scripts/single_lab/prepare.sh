#!/usr/bin/env bash
set -euo pipefail
umask 077
mode=$1
export PATH=/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin
fail() { echo "Preflight failed: $*" >&2; exit 1; }
source /etc/os-release
is_alinux3=false
# Official images normally expose ID=alinux and VERSION_ID=3.  Some Alibaba
# Cloud Linux 3 pool images leave those two fields empty (or put the kernel
# build in ID), while retaining the canonical NAME/PRETTY_NAME and anolis
# compatibility marker.  Accept only that exact fallback identity.
if [[ ${ID:-} == alinux && ${VERSION_ID:-} == 3* ]]; then
    is_alinux3=true
elif [[ ${NAME:-} == "Alibaba Cloud Linux" &&
        ${PRETTY_NAME:-} == "Alibaba Cloud Linux 3"* &&
        ${ID_LIKE:-} == *anolis* ]]; then
    is_alinux3=true
fi
[[ $is_alinux3 == true && $(uname -m) == x86_64 ]] || fail "Alibaba Cloud Linux 3 AMD64 required"
[[ $(id -u) != 0 ]] && sudo -n true || fail "use a non-root account with passwordless sudo"
[[ $(ps -p 1 -o comm=) == systemd ]] || fail "systemd required"
mountpoint -q /data/1 || fail "mount a dedicated disk on /data/1"
# An empty 24 GiB ext4 test disk provided 23.44 GiB after formatting.
minimum=23
cpus=2
ports='32881|32886'
if [[ $mode == helm ]]; then
    minimum=350
    cpus=16
    ports='6443|10250|12883'
    (( $(awk '/MemTotal/{print $2}' /proc/meminfo) >= 30*1024*1024 )) || fail "insufficient RAM"
else
    available=$(awk '/^MemAvailable:/ {print int($2/1048576)}' /proc/meminfo)
    [[ $available =~ ^[0-9]+$ ]] || fail "invalid MemAvailable"
    (( available >= 6 )) || fail "need 6 GiB minimum, available ${available} GiB, short by $((6-available)) GiB"
    echo "COMPOSE_AVAILABLE_GIB=$available"
fi
(( $(nproc) >= cpus )) || fail "insufficient CPU"
data_free=$(df -B1 --output=avail /data/1 | tail -1)
(( data_free >= minimum*1024**3 )) || fail "need at least $minimum GiB free on /data/1"
if [[ $mode == compose ]] && (( data_free < 250*1024**3 )); then
    echo "WARNING: /data/1 has $((data_free/1024**3)) GiB free, below the 250 GiB disk recommendation. Monitor MinIO, logs and data file growth." >&2
fi
(( $(df -B1 --output=avail "$HOME" | tail -1) >= 16*1024**3 )) || fail "need 16 GiB free under HOME"
listeners=$(ss -H -lnt)
if grep -Eq ":($ports)[[:space:]]" <<<"$listeners"; then fail "ports in use"; fi
for cmd in docker dockerd containerd k3s kubelet kubectl helm; do
    if command -v "$cmd" >/dev/null; then fail "existing runtime: $cmd"; fi
done
for f in /data/1/oceanseek /var/lib/{docker,containerd,kubelet,rancher} /etc/{docker,rancher,kubernetes} \
         /run/{docker.sock,k3s,containerd} /etc/systemd/system/oceanseek-{k3s,docker}.service \
         /usr/local/lib/docker/cli-plugins/docker-compose "$HOME/oceanseek-lab"; do
    if sudo -n test -e "$f" || sudo -n test -L "$f"; then fail "already exists: $f"; fi
done
printf 'Preflight passed: %s, %s vCPU, %s\n' "$PRETTY_NAME" "$(nproc)" "$mode"
