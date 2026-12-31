"""Sent over the original SSH connection to worker 3. No OCP access on the worker."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time

ROOT = Path.home() / 'ocp-test'
DATA = Path('/data/1/minio')
ENV = ROOT / 'minio.env'


def check(ok):
    if not ok:
        raise SystemExit('专用 MinIO 主机核对失败')


def identity(ip):
    check(ROOT.resolve() == ROOT and ENV.resolve() == ENV and ENV.is_file()
          and not ENV.stat().st_mode & 0o077 and DATA.resolve() == DATA
          and DATA.stat().st_uid == os.getuid() and not DATA.stat().st_mode & 0o077)
    check(hashlib.sha256((ROOT / 'usr/bin/minio').read_bytes()).hexdigest()
          == 'b33de92fab8f58c5059a8dfdd3327975e9d5fce74188a1018e34547455e8803b'
          and hashlib.sha256((ROOT / 'usr/bin/mc').read_bytes()).hexdigest()
          == 'bb51d398e0ff11e18a169a07e9adec6a7f8e558b054e66cef273836afe36e76e')
    check(all(line.split()[4] != str(DATA) and not line.split()[4].startswith(str(DATA) + '/')
              for line in Path('/proc/self/mountinfo').read_text().splitlines()))
    check((DATA / '.minio.sys').is_dir() and not (DATA / '.minio.sys').is_symlink()
          and set(os.listdir(str(DATA))) <= {'.minio.sys', 'skill-ocp-data', 'skill-ocp-log'})
    command = ['./usr/bin/minio', 'server', '--address', ip + ':9000',
               '--console-address', '127.0.0.1:9901', str(DATA)]
    matches = []
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid != os.getuid() or (proc / 'cmdline').read_bytes() != (
                    '\0'.join(command) + '\0').encode():
                continue
            check((proc / 'exe').resolve() == ROOT / 'usr/bin/minio'
                  and (proc / 'cwd').resolve() == ROOT)
            matches.append([int(proc.name), (proc / 'stat').read_text().split()[21]])
        except FileNotFoundError:
            continue
    check(len(matches) == 1)
    return matches[0] + [DATA.stat().st_dev, DATA.stat().st_ino,
                         hashlib.sha256(ENV.read_bytes()).hexdigest()]


def retire(ip, original):
    check(identity(ip) == original and os.listdir(str(DATA)) == ['.minio.sys'])
    pid = original[0]
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        if not Path('/proc/{}'.format(pid)).exists():
            break
        time.sleep(1)
    check(not Path('/proc/{}'.format(pid)).exists() and DATA.resolve() == DATA
          and [DATA.stat().st_dev, DATA.stat().st_ino] == original[2:4]
          and os.listdir(str(DATA)) == ['.minio.sys'] and shutil.rmtree.avoids_symlink_attacks)
    shutil.rmtree(str(DATA / '.minio.sys'))
    DATA.rmdir()
    check(hashlib.sha256(ENV.read_bytes()).hexdigest() == original[-1])
    ENV.unlink()
    check(not os.path.lexists(str(DATA)) and not os.path.lexists(str(ENV)))


if __name__ == '__main__':
    ip, action = sys.argv[1:3]
    if action == 'inspect':
        print(json.dumps(identity(ip)))
    elif action == 'retire':
        retire(ip, json.loads(sys.argv[3]))
        print('true')
    else:
        sys.exit(2)
