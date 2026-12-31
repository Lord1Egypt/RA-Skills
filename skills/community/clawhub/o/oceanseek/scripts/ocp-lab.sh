#!/usr/bin/env bash
# Single-use installation on four dedicated Alibaba Cloud Linux 3 hosts.
set -euo pipefail
umask 077
exec </dev/null
unset PYTHONOPTIMIZE PYTHONHOME PYTHONPATH
export PYTHONNOUSERSITE=1 PYTHONUNBUFFERED=1
base=$(cd "$(dirname "$0")/ocp_lab" && pwd -P)
py=/usr/libexec/platform-python
if [[ $# != 5 || $1 != --dedicated-site ]]; then
    echo "Usage: bash scripts/ocp-lab.sh --dedicated-site CONTROL WORKER1 WORKER2 WORKER3" >&2
    exit 2
fi
shift
control=$1
store=$4
user=$(id -un)
"$py" "$base/configure.py" check "$user" "$@"
if ! ip -o -4 addr show up | awk -v addr="$control" '{split($4, a, "/"); if (a[1]==addr) found=1} END {exit !found}'; then
    echo "Run on the control host with local address $control" >&2
    exit 2
fi
for path in "$HOME/.ssh/ocp_test" "$HOME/.ssh/ocp_test.pub"; do
    if [[ -e $path || -L $path ]]; then echo "Already exists: $path" >&2; exit 1; fi
done
work="$HOME/ocp-test"
key="$HOME/.ssh/ocp_test"
ssh_opts=(-o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes
          -o UserKnownHostsFile="$HOME/.ssh/known_hosts" -o ForwardAgent=no)
# No installation or key distribution before all four targets pass.
for ip in "$@"; do
    echo "Preflight $ip"
    ssh "${ssh_opts[@]}" "$user@$ip" "bash -se -- $ip $user $*" <"$base/preflight.sh"
done
mkdir -m 700 "$work"
cd "$work"
trap 'echo "Failed at line $LINENO. Inspect $work locally before taking further action." >&2' ERR
echo "Private logs: $work"
ssh-keygen -q -t rsa -b 3072 -m PEM -N '' -f "$key"
for ip in "$@"; do
    ssh "${ssh_opts[@]}" "$user@$ip" 'set -e; umask 077; mkdir -p ~/.ssh; { echo; cat; } >>~/.ssh/authorized_keys' <"$key.pub"
    ssh "${ssh_opts[@]}" -o IdentitiesOnly=yes -i "$key" "$user@$ip" true
done
ssh_opts+=(-o IdentitiesOnly=yes -i "$key")
echo "Installing dependencies and checking package digests"
bash "$base/packages.sh" >packages.log 2>&1
"$py" "$base/configure.py" write "$user" "$@"
for ip in "$2" "$3" "$4"; do
    ssh "${ssh_opts[@]}" "$user@$ip" 'set -e; umask 077; mkdir /data/log/logservice /data/1/oseek20; mkdir /data/1/oseek20/data'
done
echo "Starting MinIO and checking both buckets from every node"
ssh "${ssh_opts[@]}" "$user@$store" 'set -e; umask 077; mkdir -m700 ~/ocp-test; cat >~/ocp-test/registry.py' <"$base/../single_lab/registry.py"
ssh "${ssh_opts[@]}" "$user@$store" "bash -se -- $store" <"$base/minio.sh" >minio.log 2>&1
ssh "${ssh_opts[@]}" "$user@$store" 'cat ~/ocp-test/minio.env' >minio.env
probe=$("$py" -c 'import shlex,sys;print(shlex.quote(open(sys.argv[1]).read()))' "$base/s3check.py")
for ip in "$@"; do
    "$py" "$base/s3check.py" "$store" "$ip" |
        ssh "${ssh_opts[@]}" "$user@$ip" "/usr/libexec/platform-python -c $probe" >"probe-$ip.log"
    test "$(wc -l <"probe-$ip.log")" = 6
done
echo "Deploying MetaDB, OBProxy and OCP"
bash "$base/obd.sh" "$control" 2>&1 | "$py" "$base/redact.py" >deploy.log
grep -q 'Original OBD plugin restored' start.log
grep -q 'Host, Agent and SSH prerequisites passed' prereq.log
"$py" "$base/metadb.py"
"$py" "$base/prepare.py" packages >upload.log 2>&1
ocp=("$py" "$base/../ocp.py" --config instance/config.json --password-file instance/ocp.pw)
"${ocp[@]}" plan >plan.json
"${ocp[@]}" deploy --dedicated-site http://127.0.0.1:8080 \
    --confirm finalls20/finalseek20 --db-password-file instance/db.pw
ssh "${ssh_opts[@]}" "$user@$2" "cd ~/logservice && bin/ls_ctrl -H $2:7891 check cluster" >logservice.log 2>&1
grep -q 'health check for cluster succ' logservice.log
for type in AZ LN; do
    test "$(grep -F "[$type] " logservice.log | grep -Fc 'status: "Active"')" = 3
done
bash "$base/verify-sql" "$2" "$3"
"$py" "$base/metadb.py"
"$py" "$base/audit.py"
"$py" "$base/requests-audit.py"
printf 'SQL login from the control host:\nmysql -h%s -P2881 -uroot@sys -p\n' "$2"
echo 'Database initial password (run privately on the control host): cat "$HOME/ocp-test/instance/db.pw" && echo'
echo 'PASS unattended'
