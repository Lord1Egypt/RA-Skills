"""Version-aware cleanup of two dedicated buckets. The caller owns the terminal gate."""
import hashlib
import json
import subprocess


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def run_mc(command, *args):
    result = subprocess.run(command + list(args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=600)
    check(result.returncode == 0, 'MinIO 请求失败，检查权限、保留策略和实际清单，禁止强删')
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    check(all(row.get('status') == 'success' for row in rows), 'MinIO 返回错误')
    return rows


def buckets(mc):
    return sorted(row['key'].rstrip('/') for row in mc('ls', 'lab/'))


def manifest(mc, bucket, prefix):
    path = 'lab/' + bucket + '/'
    check(not mc('ls', '--recursive', '--incomplete', path), '存在未完成的分段上传')
    rows = mc('ls', '--recursive', '--versions', path)
    check(all(row['key'].startswith(prefix) for row in rows), '存在目标前缀外的对象或版本')
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return [len(rows), sum(row.get('size', 0) for row in rows), digest]


def preview(mc, paths):
    check(len(paths) == 2 and buckets(mc) == sorted(paths), '存在额外的桶或原桶缺失')
    result = {}
    for bucket, prefix in sorted(paths.items()):
        result[bucket] = manifest(mc, bucket, prefix)
        print('永久删除桶', bucket, '及全部版本，条目和字节数', *result[bucket][:2], flush=True)
    return result


def erase(mc, paths, expected, recheck):
    names = sorted(paths)
    for index, bucket in enumerate(names):
        recheck()
        check(buckets(mc) == names[index:], '桶清单已变化')
        current = manifest(mc, bucket, paths[bucket])
        check(current == expected[bucket], '对象或版本清单已变化')
        path = 'lab/' + bucket
        if current[0]:
            mc('rm', '--recursive', '--force', '--versions', path + '/')
        check(manifest(mc, bucket, paths[bucket])[0] == 0, '桶内仍有数据或历史版本')
        mc('rb', path)
        check(buckets(mc) == names[index + 1:], '删除桶后复核失败')
        print('已核验桶及全部对象已删除', bucket, flush=True)
