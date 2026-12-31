"""Read-only checks for the private MinIO instance created by ocp-lab.sh."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

from ocp import require

# Use the original pinned mc binary on the storage host. Never send its secrets
# back, log CLI errors containing URLs or configure an alias on disk.
REMOTE = r'''
set -euo pipefail
cd "$HOME/ocp-test"
source minio.env
export MC_HOST_lab="http://$MINIO_ROOT_USER:$MINIO_ROOT_PASSWORD@$1:9000"
case "$2" in
    list) exec ./usr/bin/mc ls --recursive --json "lab/$3/" ;;
    read) exec ./usr/bin/mc cat --tail 64 "lab/$3" ;;
    *) exit 2 ;;
esac
'''


def ssh(ip):
    return ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'UserKnownHostsFile=' + str(Path.home() / '.ssh/known_hosts'),
            '-o', 'IdentitiesOnly=yes', '-o', 'ForwardAgent=no',
            '-i', str(Path.home() / '.ssh/ocp_test'), ip]


def mc(ip, operation, path):
    args = ' '.join(shlex.quote(x) for x in (ip, operation, path))
    command = ssh(ip) + ['bash -se -- ' + args]
    p = subprocess.run(command, input=REMOTE.encode(), stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=120)
    require(p.returncode == 0, 'MinIO 只读核对失败，请检查原服务、SSH 与对象目录')
    return p.stdout


def inventory(cfg, kind):
    ip = cfg['zones'][2]['ip']
    path = cfg[kind]['object_path']
    require(cfg['storage']['endpoint'] == 'http://' + ip + ':9000', '联测存储地址不符')
    rows = []
    for line in mc(ip, 'list', path).splitlines():
        obj = json.loads(line)
        require(obj['status'] == 'success', '无法列举原对象')
        if obj['type'] == 'file':
            rows.append((obj['key'], obj['size'], obj['etag']))
    rows.sort()
    files = [key for key, size, _ in rows if size > 0]
    require(files, '原对象目录为空，停止操作')
    key = files[0]
    require(key and not key.startswith('/') and '..' not in key.split('/'), '对象名异常')
    sample = mc(ip, 'read', path + '/' + key)
    require(0 < len(sample) <= 64, '原对象抽样回读失败')
    result = dict(count=len(rows), manifest=hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                  sample=hashlib.sha256(sample).hexdigest())
    print('MinIO', path, 'objects', len(rows), 'manifest', result['manifest'], 'sample GET OK', flush=True)
    return result
