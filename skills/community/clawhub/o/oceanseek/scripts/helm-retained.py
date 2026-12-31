"""Verify Helm removal and guard the separate business-volume and full-destroy operations."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

import helm_minio as minio
from manual_confirm import confirm

K = ['kubectl', '--kubeconfig', str(Path.cwd() / 'kubeconfig'), '--context', 'default',
     '--request-timeout=45s', '-n', 'oceanseek']
RECORD = Path('.original-resources.json')
PROTECTED = {
    'StatefulSet': ('oceanseek-minio',),
    'Service': ('oceanseek-minio',),
    'PersistentVolumeClaim': ('oceanseek-minio-data',),
    'ConfigMap': ('oceanseek-minio-identity', 'oceanseek-storage-identity'),
    'Secret': ('oceanseek-storage', 'oceanseek-minio-root'),
    'ServiceAccount': ('oceanseek-workload',),
}
PVC = re.compile(r'oceanseek-(?:ob-[0-9]+-[a-z0-9]+-[a-z0-9]+-(?:data-file|log)|'
                 r'ls-zone[123]-[a-z0-9]+-(?:store|log))')


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def get(*args):
    return json.loads(subprocess.check_output(K + ['get', *args, '-o', 'json']))


def storage():
    result = {}
    for kind, names in PROTECTED.items():
        for name in names:
            obj = get(kind.lower(), name)
            meta = obj['metadata']
            annotations = meta['annotations']
            require(not meta.get('deletionTimestamp') and
                    annotations.get('helm.sh/resource-policy') == 'keep' and
                    annotations.get('meta.helm.sh/release-name') == 'oceanseek' and
                    annotations.get('meta.helm.sh/release-namespace') == 'oceanseek',
                    'Cannot verify retention: ' + name)
            result[kind + '/' + name] = meta['uid']
            if kind == 'PersistentVolumeClaim':
                require(obj['status']['phase'] == 'Bound', 'MinIO PVC not bound')
                result['volume'] = obj['spec']['volumeName']
    return result


def snapshot():
    rows = []
    for item in get('pvc')['items']:
        m = item['metadata']
        name = m['name']
        if not PVC.fullmatch(name):
            continue
        spec = item['spec']
        require(spec['storageClassName'] == 'local-path' and spec.get('volumeName'),
                'Unexpected or unbound PVC')
        rows.append([name, m['uid'], spec['volumeName']])
    return sorted(rows)


HELM = ['helm', '--kubeconfig', str(Path.cwd() / 'kubeconfig'), '--kube-context', 'default',
        '-n', 'oceanseek']
WORKLOADS = 'obclusters,oblogserviceclusters,observers,oblogservicenodes,deployments'
KINDS = {
    'StatefulSet': ('/apis/apps/v1', 'statefulsets'),
    'Service': ('/api/v1', 'services'),
    'PersistentVolumeClaim': ('/api/v1', 'persistentvolumeclaims'),
    'Secret': ('/api/v1', 'secrets'),
    'ConfigMap': ('/api/v1', 'configmaps'),
    'ServiceAccount': ('/api/v1', 'serviceaccounts'),
}


def inventory():
    return dict(ns=get('namespace', 'oceanseek')['metadata']['uid'], rows=snapshot(), storage=storage())


def show(before):
    for name, uid, volume in before['rows']:
        print('业务 PVC', name, 'UID', uid, 'PV', volume)
    print('内置 MinIO PVC', minio.CLAIM, 'PV', before['storage']['volume'])


def phase(obj):
    if not obj:
        return '已删除'
    state = obj.get('status', {}).get('phase', 'Unknown')
    return state + (' (Terminating)' if obj['metadata'].get('deletionTimestamp') else '')


def remaining_volumes(before, include_minio=False):
    # Keep checking the original PV even after Kubernetes has removed its claim.
    claims = {x['metadata']['name']: x for x in get('pvc')['items']}
    pvs = {x['metadata']['name']: x for x in get('pv')['items']}
    pairs = {(name, volume) for name, _, volume in before['rows']}
    if include_minio:
        pairs.add((minio.CLAIM, before['storage']['volume']))
    for name, item in claims.items():
        if PVC.fullmatch(name):
            pairs.add((name, item['spec'].get('volumeName') or '-'))
    for volume, item in pvs.items():
        ref = item['spec'].get('claimRef') or {}
        if ref.get('namespace') == 'oceanseek' and PVC.fullmatch(ref.get('name', '')):
            pairs.add((ref['name'], volume))
    leftovers = [(name, volume) for name, volume in sorted(pairs) if name in claims or volume in pvs]
    for name, volume in leftovers:
        print('卸载未完成  PVC', name, phase(claims.get(name)), 'PV', volume, phase(pvs.get(volume)),
              file=sys.stderr)
    return leftovers


def verify_volumes(before, include_minio=False):
    require(not remaining_volumes(before, include_minio), '卸载未完成，请核对以上残留 PVC/PV')


@contextmanager
def report_failure(before, include_minio=False):
    try:
        yield
    except (SystemExit, subprocess.SubprocessError, OSError, ValueError, KeyError, KeyboardInterrupt) as exc:
        if not str(exc).startswith('卸载未完成'):
            print('卸载未完成，请先核对剩余资源，切勿强制重试', file=sys.stderr)
            remaining_volumes(before, include_minio)
        raise


def check_pv(name, uid, volume):
    pv = get('pv', volume)
    spec = pv['spec']
    ref = spec['claimRef']
    require(not pv['metadata'].get('deletionTimestamp') and pv['status']['phase'] == 'Bound'
            and spec['storageClassName'] == 'local-path' and ref['namespace'] == 'oceanseek'
            and ref['name'] == name and ref['uid'] == uid and spec['persistentVolumeReclaimPolicy'] == 'Delete',
            'PV 绑定或回收策略异常 ' + volume)
    return pv['metadata']['uid']


def remove(kind, name, uid):
    prefix, plural = KINDS[kind]
    uri = prefix + '/namespaces/oceanseek/' + plural + '/' + name
    body = dict(apiVersion='v1', kind='DeleteOptions', preconditions=dict(uid=uid),
                propagationPolicy='Foreground')
    subprocess.run(K + ['delete', '--raw', uri, '-f', '-'],
                   input=json.dumps(body).encode(), check=True, stdout=subprocess.DEVNULL)
    wait_gone(plural + '/' + name)


def wait_gone(resource):
    subprocess.run(K + ['wait', '--for=delete', resource, '--timeout=240s', '--request-timeout=250s'],
                   check=True)


def releases():
    return json.loads(subprocess.check_output(HELM + ['list', '--all', '-o', 'json']))


def retired():
    return (not releases() and not get(WORKLOADS)['items']
            and [p['metadata']['name'] for p in get('pods')['items']] == [minio.POD])


def plan(before):
    current = inventory()
    rows = current['rows']
    require(current['ns'] == before['ns'] and current['storage'] == before['storage']
            and all(row in before['rows'] for row in rows), 'Original resource identity changed')
    require(retired(), 'Expected removed release and only the original MinIO Pod')
    for name, uid, volume in rows:
        require(volume != before['storage']['volume'], 'MinIO volume cannot be discarded')
        check_pv(name, uid, volume)
    return rows, hashlib.sha256(json.dumps([current['ns'], rows]).encode()).hexdigest()


def remove_business(before, rows):
    for name, uid, volume in rows:
        check_pv(name, uid, volume)
        remove('PersistentVolumeClaim', name, uid)
        wait_gone('pv/' + volume)
    verify_volumes(before)


def discard(before, rows, digest):
    require(rows and all(PVC.fullmatch(n) and u and v for n, u, v in rows),
            'Only database and LS volumes may be removed')
    require(plan(before) == (rows, digest), 'Missing or stale disposal plan')
    confirm('purge/helm@' + socket.gethostname() + '/oceanseek/' + digest[:12],
            '仅删除上述旧数据库和 LS 的 PVC 及对应 PV')
    require(plan(before) == (rows, digest), 'Disposal plan changed during confirmation')
    with report_failure(before):
        remove_business(before, rows)
        require(storage() == before['storage'], 'Storage identity changed')


def save(before):
    with RECORD.open('x') as out:
        json.dump(before, out)


def minio_identity(before):
    protected = before['storage']
    require(get('namespace', 'oceanseek')['metadata']['uid'] == before['ns'] and storage() == protected,
            '原命名空间或存储身份已变化')
    volume = protected['volume']
    uid = protected['PersistentVolumeClaim/' + minio.CLAIM]
    return minio.check_server(get, protected), check_pv(minio.CLAIM, uid, volume)


def delete_store(before, identity):
    def recheck():
        require(retired() and minio_identity(before) == identity, '存储目标或工作负载已变化')
        verify_volumes(before)

    recheck()
    minio.empty_store(K, recheck)
    recheck()
    require(not minio.buckets(K), '仍有存储桶，停止销毁')
    protected = before['storage']
    for kind, names in PROTECTED.items():
        for name in names:
            remove(kind, name, protected[kind + '/' + name])
            if kind == 'StatefulSet':
                wait_gone('pod/' + minio.POD)
            if kind == 'PersistentVolumeClaim':
                wait_gone('pv/' + protected['volume'])
    verify_volumes(before, include_minio=True)
    require(not releases() and not get(WORKLOADS + ',pods')['items'], '仍有 release 或工作负载')
    for kind, names in PROTECTED.items():
        for name in names:
            require(not subprocess.check_output(K + ['get', kind, name, '--ignore-not-found', '-o', 'name']),
                    '仍有存储资源 ' + name)
    print('已核验业务资源、PVC/PV 和内置 MinIO 资源均已删除')


def destroy(target, live):
    current = inventory()
    if live:
        require(not RECORD.exists(), 'Prior inventory exists')
        before = current
        active = releases()
        require(len(active) == 1 and active[0]['name'] == 'oceanseek' and active[0]['status'] == 'deployed',
                '无法确认原 Helm release')
        print('删除 Helm release oceanseek，revision', active[0]['revision'])
    else:
        before = json.loads(RECORD.read_text())
        require(plan(before)[0] == current['rows'], '原业务卷已变化')
    claims = {item['metadata']['name'] for item in get('pvc')['items']}
    require(claims == {row[0] for row in current['rows']} | {minio.CLAIM},
            '存在未识别的数据卷，停止销毁')
    identity = minio_identity(before)
    for name, uid, volume in current['rows']:
        check_pv(name, uid, volume)
    show(current)
    for kind, names in PROTECTED.items():
        print('删除', kind, *names)
    minio.preview(K)
    scope = '完整销毁 oceanseek，删除以上业务卷和存储资源'
    if live:
        scope += '，同时卸载 Helm release、AI 和 LogService'
    confirm(target + '/' + before['ns'], scope, destroy_storage=True)
    with report_failure(before, include_minio=True):
        require(inventory() == current and minio_identity(before) == identity
                and minio.buckets(K) == list(minio.BUCKETS), '确认期间资源发生变化')
        if live:
            require(releases() == active, '确认期间 Helm release 已变化')
            save(before)
            subprocess.run(HELM + ['uninstall', 'oceanseek', '--wait', '--timeout', '35m'], check=True)
            for _ in range(120):
                if retired():
                    break
                time.sleep(5)
        rows, _ = plan(before)
        require(all(row in current['rows'] for row in rows), '业务卷清单发生变化')
        print('已核验 Helm release、业务 CR 和 Pod 均已删除')
        remove_business(before, rows)
        delete_store(before, identity)


def main(action, arg=None, flag=None):
    os.umask(0o077)
    require(Path.cwd() == Path.home() / 'oceanseek-lab', 'Use the lab directory')
    target = 'helm@' + socket.gethostname() + '/default/oceanseek/oceanseek'
    if action == 'record':
        require(not RECORD.exists(), 'Prior inventory exists')
        before = inventory()
        show(before)
        confirm('uninstall/' + target + '/' + arg + '/' + before['ns'],
                '卸载 Helm release、AI、LogService 和从属资源，部分业务卷可能随之删除。保留命名空间')
        require(inventory() == before, '确认期间资源发生变化')
        save(before)
        return
    if action == 'destroy':
        require(arg in ('live', 'retired') and flag == '--delete-object-storage',
                '完整销毁需明确指定 --delete-object-storage')
        destroy('destroy/' + target, arg == 'live')
        return
    before = json.loads(RECORD.read_text())
    require(get('namespace', 'oceanseek')['metadata']['uid'] == before['ns']
            and storage() == before['storage'], 'Storage identity changed')
    if action == 'verify-storage':
        require(retired(), '卸载未完成，仍有部署资源或原 MinIO Pod 不可用')
        print('已核验 MinIO 资源保留')
        return
    if action == 'verify-volumes':
        verify_volumes(before)
        return
    if Path('.replacement-uid').exists():
        replacement = Path('.replacement-uid').read_text().strip()
        require(replacement and get('namespace', 'oceanseek-restored')['metadata']['uid'] == replacement,
                'Replacement identity changed')
    rows, expected = plan(before)
    for row in rows:
        print('PersistentVolumeClaim', *row)
    if action == 'plan-retained':
        print('Discard plan SHA256', expected)
        return
    require(action == 'purge-retained' and rows and (not arg or arg == expected), 'Missing or stale disposal plan')
    discard(before, rows, expected)


if __name__ == '__main__':
    main(*sys.argv[1:])
