"""Destroy only the original single-lab Compose project, including its private MinIO."""
import calendar
import json
from pathlib import Path
import subprocess
import sys
import time

from manual_confirm import confirm
from minio_cleanup import buckets, check, erase, preview, run_mc

D = ['sudo', '-n', '/usr/local/bin/docker', '--host', 'unix:///var/run/docker.sock']
DC = ['compose', '-p', 'oceanseek', '--env-file', '.env', '-f', 'compose.yaml', '-f', 'compose.memory.yaml']
LABEL = 'com.docker.compose.'
PROJECT = 'label=' + LABEL + 'project=oceanseek'
KEEP = {'credentials-init', 'minio-init', 'minio'}
STORAGE = {'oceanseek_credentials', 'oceanseek_minio-data'}
NET = 'oceanseek_oceanseek'
PATHS = {'oceanseek-data': '', 'oceanseek-logservice': ''}
MC = '''
set -eu
export MC_HOST_lab="http://$(cat /run/secrets/minio_access_id):$(cat /run/secrets/minio_access_key)@127.0.0.1:9000"
exec mc --json "$@"
'''


def docker(*args):
    return subprocess.check_output(D + list(args), timeout=600).decode().strip()


def resources(kind):
    return set(docker(kind, 'ls', '--filter', PROJECT, '--format', '{{.Name}}').splitlines())


def inspect_project(retired):
    from single_lab.memory import verify
    verify(Path('compose.memory.yaml'))
    config_files = ','.join(str(Path.cwd() / f) for f in ('compose.yaml', 'compose.memory.yaml'))
    model = json.loads(docker(*DC, 'config', '--format', 'json'))
    services = model['services']
    names = {'oceanseek_' + key for key in model['volumes']}
    check(len(services) == 14 and len(names) == 13 and STORAGE <= names
          and all(not v.get('external') and v['name'] == 'oceanseek_' + k
                  for k, v in model['volumes'].items())
          and services['minio-init']['environment'] == {
              'LOGSERVICE_BUCKET': 'oceanseek-logservice', 'SHARED_STORAGE_BUCKET': 'oceanseek-data'},
          '项目配置不符')
    expected = STORAGE if retired else names
    check(resources('volume') == expected and resources('network') == {NET}, '卷或网络清单不符')
    volumes = {}
    for v in json.loads(docker('volume', 'inspect', *sorted(expected))):
        name = v['Name']
        check(v['Driver'] == 'local' and not v.get('Options')
              and 'oceanseek_' + v['Labels'][LABEL + 'volume'] == name, '非原项目本地卷')
        volumes[name] = v['CreatedAt']
    check(set(volumes) == expected, '卷已变化')
    network, = json.loads(docker('network', 'inspect', NET))
    ids = docker('ps', '-aq', '--no-trunc').splitlines()
    check(ids, '未找到原项目')
    containers = {}
    for c in json.loads(docker('inspect', *ids)):
        labels = c['Config']['Labels'] or {}
        mounts = {m['Destination']: m.get('Name') for m in c['Mounts']}
        if labels.get(LABEL + 'project') != 'oceanseek':
            check(not names.intersection(mounts.values()) and NET not in c['NetworkSettings']['Networks'],
                  '卷或网络被其他容器使用')
            continue
        service = labels[LABEL + 'service']
        check(service not in containers and labels[LABEL + 'project.working_dir'] == str(Path.cwd())
              and labels[LABEL + 'project.config_files'] == config_files,
              '项目来源不符或服务重复')
        containers[service] = c['Id']
        if service == 'minio':
            check(c['State']['Health']['Status'] == 'healthy'
                  and c['Image'] == 'sha256:2d51fe6e80dc5efd062f3ae856ed935995870f1e3e1bda1432f480cd825a9254'
                  and mounts == {'/data': 'oceanseek_minio-data', '/run/secrets': 'oceanseek_credentials'}
                  and not c['HostConfig']['PortBindings']
                  and set(c['NetworkSettings']['Networks']) == {NET}, 'MinIO 身份、挂载或网络不符')
            if retired:
                created = calendar.timegm(time.strptime(c['Created'][:19], '%Y-%m-%dT%H:%M:%S'))
                check(created <= Path('.removed').stat().st_mtime, '卸载后 MinIO 已被替换')
    check(set(containers) == (KEEP if retired else set(services))
          and set(network['Containers']) <= set(containers.values())
          and containers['minio'] in network['Containers'], '容器或网络成员不符')
    return containers, volumes, network['Id']


def destroy(retired, target):
    check(Path.cwd() == Path.home() / 'oceanseek-lab' and not Path('.destroyed').exists()
          and not Path('.compose-replacement').exists() and not Path('.removal-history').exists()
          and (not retired or Path('.removed').read_text().strip() == target), '原部署记录不匹配')
    containers, volumes, network = inspect_project(retired)
    server = containers['minio']

    def mc(*args):
        return run_mc(D + ['exec', server, 'sh', '-ec', MC, 'mc'], *args)

    print('容器', sorted(containers.items()), '卷', sorted(volumes), '网络', NET, network)
    original = preview(mc, PATHS)
    confirm(target, '删除原项目容器、命名卷和专用网络，保留 Docker、镜像和机外备份',
            destroy_storage=True)
    check(inspect_project(retired) == (containers, volumes, network), '确认期间资源已变化')
    check(set(PATHS) == set(buckets(mc)), '确认期间桶清单发生变化')
    if not retired:
        business = [containers[k] for k in sorted(set(containers) - KEEP)]
        docker('stop', '-t', '120', *business)
        check(inspect_project(False) == (containers, volumes, network), '停机期间资源已变化')
        docker('rm', *business)
        docker('volume', 'rm', *sorted(set(volumes) - STORAGE))
        Path('.removed').write_text(target + '\n')
    remaining = {k: containers[k] for k in KEEP}
    storage = {k: volumes[k] for k in STORAGE}

    def recheck():
        check(inspect_project(True) == (remaining, storage, network), '原存储或网络发生变化')

    recheck()
    # Observer and LS can flush new objects during shutdown.
    frozen = preview(mc, PATHS)
    check(not retired or original == frozen, '卸载后的对象清单发生变化')
    erase(mc, PATHS, frozen, recheck)
    recheck()
    docker('stop', '-t', '120', server)
    docker('rm', *remaining.values())
    docker('volume', 'rm', *sorted(STORAGE))
    docker('network', 'rm', network)
    check(not docker('ps', '-aq', '--filter', PROJECT) and not resources('volume')
          and not resources('network'), '项目资源仍有残留')


if __name__ == '__main__':
    try:
        check(len(sys.argv) == 4 and sys.argv[1] in ('live', 'retired')
              and sys.argv[3] == '--delete-object-storage', '请使用 lab-ops.sh compose destroy')
        destroy(sys.argv[1] == 'retired', sys.argv[2])
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as exc:
        sys.exit('Compose 销毁未完成，核对原项目与剩余资源 ({})'.format(type(exc).__name__))
