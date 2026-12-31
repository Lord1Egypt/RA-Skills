"""Fetch the locked public Quay content without login or local registry state."""
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import time

CURL = ['curl', '-q', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
        '--connect-timeout', '15', '--speed-time', '40', '--speed-limit', '1024']
ACCEPT = ','.join(('application/vnd.oci.image.index.v1+json',
                   'application/vnd.oci.image.manifest.v1+json',
                   'application/vnd.docker.distribution.manifest.list.v2+json',
                   'application/vnd.docker.distribution.manifest.v2+json'))
STRIDE = 8 * 1024 * 1024


def key(digest):
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
        raise ValueError('Invalid digest')
    return digest[7:]


def manifest(url, digest, dest):
    key(digest)
    for attempt in range(4):
        process = subprocess.run(CURL + ['--max-time', '90', '-H', 'Accept: ' + ACCEPT,
                                         url + '/manifests/' + digest], stdout=subprocess.PIPE)
        if process.returncode == 0:
            if hashlib.sha256(process.stdout).hexdigest() != digest[7:]:
                raise RuntimeError('Registry manifest digest mismatch')
            dest.write_bytes(process.stdout)
            return json.loads(process.stdout)
        time.sleep(2 ** attempt)
    raise RuntimeError('Manifest unavailable ' + digest)


def segment(url, dest, start, end, size):
    part = dest.with_suffix('.part' + str(start))
    for attempt in range(5):
        result = subprocess.run(CURL + ['--max-time', '240', '--range', '%d-%d' % (start, end-1),
                                '--output', str(part), '-w', '%{http_code}', url], stdout=subprocess.PIPE)
        if not result.returncode and part.stat().st_size == end-start:
            if result.stdout == b'206' or (result.stdout == b'200' and start == 0 and end == size):
                return part
        time.sleep(2 ** attempt)
    raise RuntimeError('Failed range %s %d-%d' % (dest.name, start, end-1))


def fetch(folder, ref, root):
    repo = ref.split('@')[0].split(':')[0]
    if not re.fullmatch(r'quay\.io/[a-z0-9._-]+/[a-z0-9._-]+', repo):
        raise ValueError('Only pinned public Quay repositories supported')
    url = 'https://quay.io/v2/' + repo.split('/', 1)[1]
    folder.mkdir()
    child = root
    doc = manifest(url, root, folder / key(root))
    if 'manifests' in doc:
        child, = [item['digest'] for item in doc['manifests']
                  if item.get('platform', {}).get('architecture') == 'amd64'
                  and item['platform'].get('os') == 'linux']
        doc = manifest(url, child, folder / key(child))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for layer in [doc['config']] + doc['layers']:
            dest = folder / key(layer['digest'])
            if dest.exists():
                continue
            size = layer['size']
            jobs = [pool.submit(segment, url + '/blobs/' + layer['digest'], dest, start,
                                min(start + STRIDE, size), size) for start in range(0, size, STRIDE)]
            with dest.open('wb') as out:
                for job in jobs:
                    part = job.result()
                    with part.open('rb') as src:
                        shutil.copyfileobj(src, out, 1024 * 1024)
                    part.unlink()
    # build.image verifies every blob before it writes an archive.
    return child, doc
