"""Internal helper for lab-ops.sh. Sole node and single disposable release only."""
import json
from pathlib import Path
import secrets
import subprocess
import sys
import socket
import time

NODE = 'oceanseek-lab'
K = ['kubectl', '--kubeconfig', str(Path.cwd() / 'kubeconfig'), '--context', 'default',
     '-n', 'oceanseek', '--request-timeout=45s']
PAUSE = Path('.paused-node')
ZONE = Path('.test-zone')


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def kubectl(*args, body=None):
    content = json.dumps(body).encode() if body else None
    return subprocess.check_output(K + list(args), input=content).decode().strip()


def get(*args):
    return json.loads(kubectl('get', *args, '-o', 'json'))


def wait_for(check, message):
    for _ in range(180):
        if check():
            return
        time.sleep(5)
    raise SystemExit(message)


def record(file, value):
    with file.open('x') as stream:
        json.dump(value, stream)


def live():
    return [p for p in get('pods')['items'] if p['status']['phase'] not in ('Succeeded', 'Failed')]


def pause(node):
    require(not node['spec'].get('unschedulable'), 'Node already cordoned')
    pods = live()
    phases = {'ReplicaSet': 0, 'OBServer': 1, 'OBLogServiceNode': 2, 'StatefulSet': 3}

    def order(pod):
        owner, = pod['metadata']['ownerReferences']
        require(owner['name'].startswith('oceanseek-') and owner['kind'] in phases,
                'Unexpected pod owner')
        parent = get(owner['kind'].lower(), owner['name'])
        require(parent['metadata']['uid'] == owner['uid'], 'Owner UID mismatch')
        return phases[owner['kind']]

    require(sorted(map(order, pods)) == [0, 0, 1, 2, 2, 2, 3]
            and all(p['spec'].get('nodeName') == NODE for p in pods),
            'Expected seven baseline pods on a dedicated node')
    require(not [p for p in get('pods', '-A')['items']
                 if p['metadata']['namespace'] not in ('oceanseek', 'kube-system', 'cert-manager', 'oceanbase-system')],
            'Other namespaces have workloads')
    proxy = get('deployment', 'oceanseek-obproxy')
    require(proxy['metadata']['annotations'].get('meta.helm.sh/release-name') == 'oceanseek'
            and proxy['spec']['replicas'] == proxy['status']['readyReplicas'] == 2,
            'Expected two healthy OBProxy replicas')
    record(PAUSE, dict(node=node['metadata']['uid'], namespace=get('namespace', 'oceanseek')['metadata']['uid'],
                       proxy=proxy['metadata']['uid'], replicas=proxy['spec']['replicas']))
    print(kubectl('cordon', NODE), flush=True)
    print(kubectl('scale', 'deployment/oceanseek-obproxy', '--current-replicas=2',
                  '--replicas=0'), flush=True)
    wait_for(lambda: not any(p['metadata']['name'].startswith('oceanseek-obproxy-')
                             for p in live()), 'Proxy shutdown timeout')
    # Keep storage up until the database and log service have drained.
    for pod in sorted((p for p in pods if order(p) != 0), key=order):
        meta = pod['metadata']
        name = meta['name']
        evict = dict(apiVersion='policy/v1', kind='Eviction',
                     metadata=dict(name=name, namespace='oceanseek'),
                     deleteOptions=dict(preconditions=dict(uid=meta['uid'])))
        kubectl('create', '--raw', '/api/v1/namespaces/oceanseek/pods/' + name + '/eviction',
                '-f', '-', body=evict)
        print('Eviction accepted', name, flush=True)
        wait_for(lambda: all(p['metadata']['uid'] != meta['uid'] for p in live()),
                 'Eviction timeout. Use start to recover')
    wait_for(lambda: all(p['status']['phase'] == 'Pending' and not p['spec'].get('nodeName')
                         for p in live()), 'Still scheduled. Use start to recover')


def resume(node):
    require(PAUSE.is_file() and not PAUSE.is_symlink(), 'No owned pause record')
    saved = json.loads(PAUSE.read_text())
    proxy = get('deployment', 'oceanseek-obproxy')
    require(saved['node'] == node['metadata']['uid'] and
            saved['namespace'] == get('namespace', 'oceanseek')['metadata']['uid']
            and saved['proxy'] == proxy['metadata']['uid'] and saved['replicas'] == 2,
            'Node, namespace or proxy changed')
    print(kubectl('uncordon', NODE), flush=True)
    if proxy['spec']['replicas'] != saved['replicas']:
        print(kubectl('scale', 'deployment/oceanseek-obproxy', '--current-replicas=0',
                      '--replicas=' + str(saved['replicas'])), flush=True)
    PAUSE.unlink()


def zone(cluster, adding):
    meta = cluster['metadata']
    if adding:
        name = 'test' + secrets.token_hex(4)
        record(ZONE, [meta['uid'], name])
    else:
        uid, name = json.loads(ZONE.read_text())
        require(uid == meta['uid'], 'Cluster changed')
        original = get('obclusteroperation', 'addzones-' + name)
        require(original['status']['status'] == 'Succeeded'
                and original['spec']['obcluster'] == meta['name']
                and [z['zone'] for z in original['spec']['addZones']] == [name],
                'Missing successful add operation for this zone')
    action = 'AddZones' if adding else 'DeleteZones'
    spec = dict(obcluster=meta['name'], type=action)
    if adding:
        spec['addZones'] = [dict(zone=name, replica=1)]
    else:
        spec['deleteZones'] = [name]
    op = dict(apiVersion=cluster['apiVersion'], kind='OBClusterOperation',
              metadata=dict(namespace='oceanseek', name=action.lower() + '-' + name), spec=spec)
    kubectl('create', '--dry-run=server', '-f', '-', body=op)
    print(kubectl('create', '-f', '-', body=op), flush=True)

    def finished():
        state = get('obclusteroperation', op['metadata']['name']).get('status', {})
        phase = state.get('status', state.get('phase'))
        require(phase not in ('Failed', 'Cancelled', 'Rejected'), 'Operation ' + str(phase))
        return phase == 'Succeeded'
    wait_for(finished, 'Check the original operation before continuing')
    print(action, name, 'Succeeded')
    if not adding:
        ZONE.unlink()


def resize_log(ls, count):
    meta = ls['metadata']
    replicas = ls['spec']['topology']
    previous = 3 - count
    require([r['zone'] for r in replicas] == ['zone1', 'zone2', 'zone3'] and
            [r['replica'] for r in replicas] == [previous, 1, 1], 'Unexpected log topology')
    marker = Path('.log-cycle')
    if count == 1:
        require(json.loads(marker.read_text()) == meta['uid'], 'Missing original scale operation')
    path = '/spec/topology/0/replica'
    ops = [dict(op='test', path='/metadata/uid', value=meta['uid']),
           dict(op='test', path='/spec/topology', value=replicas),
           dict(op='replace', path=path, value=count)]
    command = ['patch', 'oblogservicecluster', meta['name'], '--type=json', '-p', json.dumps(ops)]
    kubectl(*command, '--dry-run=server')
    if count == 2:
        record(marker, meta['uid'])
    print(kubectl(*command), flush=True)

    def done():
        updated = get('oblogservicecluster', meta['name'])
        require(updated['metadata']['uid'] == meta['uid'], 'Log cluster changed')
        nodes = get('oblogservicenodes')['items']
        return (updated['status']['status'] == 'running' and len(nodes) == count+2
                and all(n.get('status', {}).get('status') == 'running'
                        and not n['metadata'].get('deletionTimestamp') for n in nodes))

    wait_for(done, 'Check log node and zone tasks. Do not issue another patch')
    print('LogService nodes running:', count + 2)
    if count == 1:
        marker.unlink()


def main(action):
    require(Path.cwd() == Path.home() / 'oceanseek-lab' and Path('images.verified').exists(),
            'Run through lab-ops.sh on the dedicated lab')
    node, = get('nodes')['items']
    require(node['metadata']['name'] == NODE, 'Not the lab node')
    if action == 'resume':
        return resume(node)
    cluster, = get('obclusters')['items']
    ls, = get('oblogserviceclusters')['items']
    require(all(x['status']['status'] == 'running' and
                x['metadata']['annotations'].get('meta.helm.sh/release-name') == 'oceanseek'
                for x in (cluster, ls)), 'Unexpected cluster ownership or state')
    if action == 'pause':
        require(not PAUSE.exists(), 'Outstanding pause marker, use start')
        try:
            pause(node)
        except (Exception, SystemExit):
            if PAUSE.is_file() and not node['spec'].get('unschedulable'):
                print('Pause incomplete. Restoring scheduling and proxy replicas.', flush=True)
                resume(node)
            raise
    elif action in ('ls-grow', 'ls-shrink'):
        resize_log(ls, 2 if action == 'ls-grow' else 1)
    elif action in ('add', 'remove'):
        zone(cluster, action == 'add')
    else:
        raise SystemExit('Unknown action')


if __name__ == '__main__':
    require(len(sys.argv) == 3 and sys.argv[2] == 'helm@' + socket.gethostname(),
            'Use lab-ops.sh with a confirmed dedicated host')
    main(sys.argv[1])
