"""Additional, separately authorized step after successful AI and LS removal."""
import hashlib
import json
import socket
from pathlib import Path
import shlex
import subprocess

from manual_confirm import confirm
from minio_cleanup import erase, preview, run_mc
from ocp import DB, LS, require, unique
from ocp_lab.objects import ssh

STORES = 'integration/objectStorage'
PATHS = {'skill-ocp-data': 'finaldb20/', 'skill-ocp-log': 'finalls20/'}
MC = '''
set -eu
cd "$HOME/ocp-test"
source minio.env
export MC_HOST_lab="http://$MINIO_ROOT_USER:$MINIO_ROOT_PASSWORD@$1:9000"
shift
exec ./usr/bin/mc --json "$@"
'''


def worker(ip, action, original=None):
    cmd = '/usr/libexec/platform-python - {} {} {}'.format(
        ip, action, shlex.quote(json.dumps(original)))
    result = subprocess.run(ssh(ip) + [cmd], input=Path(__file__).with_name('minio_host.py').read_bytes(),
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120)
    require(result.returncode == 0, 'MinIO 进程、数据目录或凭据核对失败，请核查工作机 3')
    return json.loads(result.stdout)


def check_absent(removal):
    db = removal.api.items(DB)
    unique(db, '原 MetaDB', id=removal.meta, name='ocpfinal', status='RUNNING')
    require(len(db) == 1 and not removal.api.items(LS) and not removal.api.items(STORES),
            '站点出现新资源或原存储配置仍存在')


def destroy(removal, storage_id, plan=False):
    cfg = removal.cfg
    ip = cfg['zones'][2]['ip']
    env = Path('minio.env')
    require(storage_id == removal.ids['storage_id'] and cfg['storage'] == dict(
        name='skillstore20', endpoint='http://' + ip + ':9000', region='us-east-1')
        and removal.identity['paths'] == ['skill-ocp-data/finaldb20', 'skill-ocp-log/finalls20']
        and not removal.state.get('destroyed') and not removal.state.get('pending'),
        '存储身份不符、已销毁或存在未决操作')

    def inspect():
        removal.verify()
        stores = removal.api.items(STORES)
        unique(stores, '原专用存储', id=storage_id, objectStorageType='S3', **cfg['storage'])
        require(len(stores) == 1 and stores[0].get('credentialUsages') == [],
                '存储仍被引用、引用不明确或存在其他配置')
        host = worker(ip, 'inspect')
        require(env.is_file() and not env.is_symlink() and not env.stat().st_mode & 0o077
                and hashlib.sha256(env.read_bytes()).hexdigest() == host[-1], '两端存储凭据不符')
        return host

    def mc(*args):
        cmd = 'bash -c ' + shlex.quote(MC) + ' mc ' + ip + ' ' + ' '.join(map(shlex.quote, args))
        return run_mc(ssh(ip) + [cmd])

    original = inspect()
    print('待销毁 OCP 存储配置', storage_id, 'skillstore20', ip, 'PID', original[0],
          '目录 /data/1/minio 及两端 minio.env', *removal.identity['paths'], flush=True)
    objects = preview(mc, PATHS)
    if plan:
        return
    confirm('OCP/{}/{}/storage/{}'.format(socket.gethostname(), ip, storage_id),
            '注销 skillstore20 并销毁工作机 3 的专用 MinIO，保留 OCP、MetaDB、Agent 和机外备份',
            destroy_storage=True)
    require(inspect() == original and preview(mc, PATHS) == objects, '确认期间存储或对象发生变化')
    removal.state['pending'] = 'delete-storage'
    removal.state['storage_manifest'] = objects
    removal.save()
    removal.api.call(STORES + '/' + str(storage_id), method='DELETE')

    def recheck():
        check_absent(removal)
        require(worker(ip, 'inspect') == original, '原 MinIO 身份发生变化')

    recheck()
    removal.state['pending'] = 'destroy-minio'
    removal.save()
    erase(mc, PATHS, objects, recheck)
    recheck()
    require(worker(ip, 'retire', original) is True, 'MinIO 清理未完成')
    require(not env.is_symlink() and hashlib.sha256(env.read_bytes()).hexdigest() == original[-1],
            '管理机凭据已变化')
    env.unlink()
    check_absent(removal)
    del removal.state['pending']
    removal.state['destroyed'] = True
    removal.save()
    print('PASS storage registration, buckets, objects, MinIO and credentials removed, MetaDB retained')
