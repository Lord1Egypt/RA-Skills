"""Operate only on the dedicated standalone MinIO in the single-host Helm lab."""
import json
import subprocess

POD = 'oceanseek-minio-0'
CLAIM = 'oceanseek-minio-data'
BUCKETS = ('oceanseek-data', 'oceanseek-logs')
IMAGE = 'quay.io/oceanbase/minio:RELEASE.2025-10-15T17-29-55Z'
# The root credentials stay inside the original container. Never configure an
# alias on disk, pass credentials through kubectl arguments or log mc errors.
MC = r'''
set -eu
export MC_HOST_lab="http://${MINIO_ROOT_USER}:${MINIO_ROOT_PASSWORD}@127.0.0.1:9000"
exec mc --json "$@"
'''


def check_server(get, protected):
    data = get('configmap', 'oceanseek-storage-identity')['data']
    pod = get('pod', POD)
    owner = pod['metadata']['ownerReferences']
    containers = pod['spec']['containers']
    volumes = {v['name']: v.get('persistentVolumeClaim', {}).get('claimName')
               for v in pod['spec']['volumes']}
    if not (data['endpoint'] == 'http://oceanseek-minio.oceanseek.svc:9000'
            and 'externalDatabaseEndpoint' not in data
            and (data['dataBucket'], data['logBucket']) == BUCKETS
            and len(owner) == 1 and owner[0]['uid'] == protected['StatefulSet/oceanseek-minio']
            and not pod['metadata'].get('deletionTimestamp')
            and len(containers) == 1 and containers[0]['image'] == IMAGE
            and containers[0]['args'] == ['server', '/data', '--console-address', ':9001']
            and any(m['mountPath'] == '/data' and volumes[m['name']] == CLAIM
                    for m in containers[0]['volumeMounts'])
            and get('statefulset', 'oceanseek-minio')['spec']['replicas'] == 1):
        raise SystemExit('只能销毁原单机部署独占的内置 MinIO，存储身份或挂载不符')
    return pod['metadata']['uid']


def mc(k, *args):
    cmd = k + ['exec', POD, '-c', 'minio', '--', 'sh', '-ec', MC, 'mc', *args]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=600)
    if result.returncode:
        raise SystemExit('MinIO 操作失败，请检查桶、对象版本、保留策略和访问权限')
    for line in result.stdout.splitlines():
        row = json.loads(line)
        if row.get('status') != 'success':
            raise SystemExit('MinIO 未返回成功，停止销毁')
        yield row


def buckets(k):
    return sorted(row['key'].rstrip('/') for row in mc(k, 'ls', 'lab/'))


def objects(k, bucket):
    return list(mc(k, 'ls', '--recursive', '--versions', 'lab/' + bucket + '/'))


def preview(k):
    if buckets(k) != list(BUCKETS):
        raise SystemExit('桶清单与原部署不符，禁止删除共享或未知数据')
    for bucket in BUCKETS:
        rows = objects(k, bucket)
        print('永久删除桶', bucket, '及全部对象和版本，当前条目数', len(rows),
              '总字节数', sum(row.get('size', 0) for row in rows))


def empty_store(k, recheck):
    for index, bucket in enumerate(BUCKETS):
        recheck()
        if buckets(k) != list(BUCKETS[index:]):
            raise SystemExit('桶清单已变化，停止销毁')
        path = 'lab/' + bucket
        if objects(k, bucket):
            list(mc(k, 'rm', '--recursive', '--force', '--versions', path + '/'))
        if objects(k, bucket):
            raise SystemExit('桶内仍有对象或历史版本 ' + bucket)
        list(mc(k, 'rb', path))
        if buckets(k) != list(BUCKETS[index + 1:]):
            raise SystemExit('无法确认桶已删除 ' + bucket)
        print('已核验桶及全部对象已删除', bucket)
