set -euo pipefail
base=$(dirname "$0")
mkdir rpm
cd rpm
xargs -P4 -n2 bash -ec '
    url=$2; name=${url##*/}
    for delay in 1 2 4 8; do
        curl -qfsSL --proto =https --proto-redir =https --retry 1 --connect-timeout 15 --max-time 900 -C - -o "$name" "$url" && break
        rc=$?
        if (( rc == 33 )); then rm -f -- "$name"; fi
        sleep "$delay"
    done
    echo "$1  $name" | sha256sum -c -
' _ <"$base/manifest"
sudo -n dnf -y --setopt=max_parallel_downloads=8 \
    install ./ob-deploy-*.rpm java-17-openjdk-headless mariadb-connector-c mariadb python3-pyyaml python3-requests
test "$(rpm -q --qf '%{VERSION}-%{RELEASE}' ob-deploy)" = 4.7.0-3.el8
/usr/libexec/platform-python -c 'import yaml, requests'
