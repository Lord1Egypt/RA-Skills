#!/usr/bin/env bash
# Only on an isolated, dedicated test network. No existing MinIO required.
set -euo pipefail
set +x
umask 077
if [[ $# != 2 || $1 != --dedicated-host || $(id -u) == 0 ]]; then
    echo 'Usage: bash scripts/lab-vault.sh --dedicated-host PRIVATE_IPV4' >&2
    exit 2
fi
python3 - "$2" <<'CHECK'
import ipaddress,sys
a=ipaddress.IPv4Address(sys.argv[1])
if not any(a in ipaddress.IPv4Network(c) for c in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
    sys.exit('Requires an isolated private IP')
CHECK
ip -4 -o addr | awk '{print $4}' | cut -d/ -f1 | grep -Fxq "$2"
mkdir -m700 ~/vault
cd ~/vault
d=549924c620ae1c6822e9b3541ec0261bec9f87fc214d6ca2b00f12dddc33697f
for i in {1..4};do
curl -qfsSL --max-time 600 --proto '=https' --proto-redir '=https' -C - -o layer "https://quay.io/v2/oceanbase/minio/blobs/sha256:$d" && break
done
echo "$d  layer"|sha256sum -c -
tar -xf layer usr/bin/minio usr/bin/mc
MINIO_ROOT_USER=$(openssl rand -hex 12)
MINIO_ROOT_PASSWORD=$(openssl rand -hex 22)
if ! [[ $MINIO_ROOT_USER =~ ^[0-9a-f]{24}$ && $MINIO_ROOT_PASSWORD =~ ^[0-9a-f]{44}$ ]]; then
    echo 'Invalid generated MinIO credentials' >&2
    exit 1
fi
export MINIO_ROOT_USER MINIO_ROOT_PASSWORD
export host="$2:19920"
nohup ./usr/bin/minio server --address "$host" --console-address 127.0.0.1:19921 "$HOME/vault/storage" >log 2>&1 </dev/null &
pid=$!
echo "$pid" >pid
for i in {1..60};do kill -0 "$pid"; if curl -qfs --noproxy '*' "http://$host/minio/health/ready";then break;fi;sleep 1;done
kill -0 "$pid"
export MC_HOST_lab="http://$MINIO_ROOT_USER:$MINIO_ROOT_PASSWORD@$host"
./usr/bin/mc mb lab/osrecovery
python3 - <<'PY'
import json, os
e=os.environ
json.dump(dict(endpoint='http://'+e['host'],bucket='osrecovery',access_id=e['MINIO_ROOT_USER'],access_key=e['MINIO_ROOT_PASSWORD']), open('vault.json','x'))
PY
echo "Backup store ready, private config $HOME/vault/vault.json"
