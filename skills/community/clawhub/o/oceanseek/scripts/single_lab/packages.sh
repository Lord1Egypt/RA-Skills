set -euo pipefail
umask 077
mkdir -m 700 "$HOME/oceanseek-lab"
cd "$HOME/oceanseek-lab"
sudo -n mkdir -m 755 /data/1/oceanseek
echo "Installing OS dependencies (packages.log)"
trap 'echo "OS package installation failed. See ~/oceanseek-lab/packages.log" >&2' ERR
# Skip the large updates metadata when all required tools are in the base repos.
installed=false
for repos in alinux3-os,alinux3-module default; do
    opts=()
    if [[ $repos != default ]]; then opts=(--disablerepo='*' --enablerepo="$repos"); fi
    if sudo -n timeout 1800 dnf -y "${opts[@]}" \
        --setopt=max_parallel_downloads=8 install jq mariadb tar gzip iproute iptables cpio \
        >>packages.log 2>&1; then installed=true; break; fi
done
[[ $installed == true ]]
mysql --version
jq --version
for name in rpm2cpio cpio iptables tar gzip python3; do command -v "$name" >/dev/null; done
