"""Build a Linux/amd64 lab distribution without a local container daemon."""
import concurrent.futures
import hashlib
import io
import json
import gzip
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def download(dest, expected, *urls):
    # Retry network failures across public mirrors. Never fall through on bad bytes.
    source = None
    for attempt in range(3):
        for url in urls:
            result = subprocess.run(['curl', '-q', '-fsSL', '--proto', '=https',
                                     '--proto-redir', '=https', '--connect-timeout', '15',
                                     '--max-time', '600', '-o', dest, url])
            if result.returncode == 0:
                source = url
                break
        if source:
            break
        if attempt < 2:
            time.sleep(2 ** attempt)
    if not source:
        raise RuntimeError('Public download failed for %s: %s' % (dest.name, ', '.join(urls)))
    if sha(dest) != expected:
        raise RuntimeError('SHA-256 mismatch: ' + dest.name + ' from ' + source)
    print('Verified', dest.name, expected, 'from', source, flush=True)


def add_json(tar, name, data):
    raw = json.dumps(data).encode()
    info = tarfile.TarInfo(name)
    info.size = len(raw)
    tar.addfile(info, io.BytesIO(raw))


def docker_archive(tar, ref, data, folder):
    # Expand one layer at a time on the selected disk, never in /var/tmp.
    cfg = data['config']['digest'][7:]
    tar.add(folder / cfg, cfg + '.json')
    layers = []
    for layer in data['layers']:
        key = layer['digest'][7:]
        name = key + '/layer.tar'
        if name not in layers:
            if layer['mediaType'].endswith('.tar'):
                tar.add(folder / key, name)
            elif layer['mediaType'].endswith('gzip'):
                expanded = folder / 'layer.tar'
                with gzip.open(folder / key) as src, expanded.open('wb') as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                tar.add(expanded, name)
                expanded.unlink()
            else:
                raise RuntimeError('Unsupported layer type for ' + ref + ': ' + layer['mediaType'])
        layers.append(name)
    add_json(tar, 'manifest.json', [dict(Config=cfg+'.json', RepoTags=[ref], Layers=layers)])


def image(dest, ref, digest, mode, transport='skopeo'):
    print('Fetching', ref, flush=True)
    repo = 'docker://' + ref.split('@')[0].split(':')[0] + '@'
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "content"
        root = child = digest
        if transport == 'https':
            from .registry import fetch
            child, data = fetch(folder, ref, root)
        else:
            # Preserve the original multi-arch index for cert-manager digest references.
            if '@' in ref:
                raw = subprocess.check_output(['skopeo', 'inspect', '--no-creds', '--retry-times', '3', '--raw', repo+root], timeout=180)
                index = json.loads(raw)
                child, = [x['digest'] for x in index['manifests']
                          if x['platform'].get('architecture') == 'amd64' and x['platform'].get('os') == 'linux']
            subprocess.run(['skopeo', '--tmpdir', tmp, '--override-os', 'linux', '--override-arch',
                            'amd64', 'copy', '--src-no-creds', '--retry-times', '3', '--preserve-digests',
                            repo+child, 'dir:'+str(folder)], stdout=subprocess.DEVNULL, check=True, timeout=1800)
            if root != child:
                (folder/root[7:]).write_bytes(raw)
            manifest = folder / 'manifest.json'
            data = json.loads(manifest.read_bytes())
            manifest.rename(folder/child[7:])
        blobs = {child, root, data['config']['digest']} | {x['digest'] for x in data['layers']}
        for key in blobs:
            if not key.startswith('sha256:') or sha(folder/key[7:]) != key[7:]:
                raise RuntimeError('Image digest mismatch: ' + ref)
        with tarfile.open(dest, 'w') as tar:
            if mode == 'compose':
                docker_archive(tar, ref, data, folder)
                return
            top = folder/root[7:]
            desc = dict(digest=root, mediaType=json.loads(top.read_bytes())['mediaType'],
                        size=top.stat().st_size, annotations={'io.containerd.image.name': ref,
                        'org.opencontainers.image.ref.name': ref})
            add_json(tar, 'oci-layout', {'imageLayoutVersion': '1.0.0'})
            add_json(tar, 'index.json', dict(schemaVersion=2, manifests=[desc]))
            for key in sorted(blobs):
                tar.add(folder/key[7:], 'blobs/sha256/'+key[7:])


def build(mode, folder, transport='https', memory_gib=None):
    if mode == 'compose':
        from .memory import OVERLAY, render
        if memory_gib is None:
            raise ValueError('Resolve the Compose budget on the target before building')
        (folder / OVERLAY).write_text(render(memory_gib))
        shutil.copyfile(HERE / 'memory.py', folder / 'memory.py')
        print('Compose budget: %d GiB including monitoring and initialization' % memory_gib, flush=True)
    elif memory_gib is not None:
        raise ValueError('Compose memory cannot be applied to Helm')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs = []
        for line in (HERE / 'files.lock').read_text().splitlines():
            kind, name, digest, *urls = line.split()
            if kind == mode:
                jobs.append(pool.submit(download, folder / name, digest, *urls))
        with (folder / 'images.list').open('w') as manifest:
            for i, line in enumerate((HERE / 'images.lock').read_text().splitlines()):
                kind, ref, digest, config = line.split()
                if kind in (mode, 'both'):
                    name = 'image-%02d.tar' % i
                    jobs.append(pool.submit(image, folder / name, ref, digest, mode, transport))
                    print(name, ref, config, file=manifest)
        for job in concurrent.futures.as_completed(jobs):
            job.result()
    for name in ('install.sh', 'sql.sh', mode + '.sh', 'images.lock', 'files.lock'):
        shutil.copyfile(HERE / name, folder / name)
    write_sums(folder)


def write_sums(folder):
    with (folder / 'SHA256SUMS').open('w') as sums:
        for f in sorted(folder.iterdir()):
            if f.name != 'SHA256SUMS':
                print(sha(f), ' ' + f.name, file=sums)
