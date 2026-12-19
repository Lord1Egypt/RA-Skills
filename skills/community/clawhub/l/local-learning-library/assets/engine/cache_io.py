"""Read original JSON or its byte-identical gzip representation."""
from pathlib import Path
import gzip,json

def compressed(path):return Path(str(path)+'.gz')
def exists(path):return path.exists() or compressed(path).exists()
def read(path):
    payload=path.read_bytes() if path.exists() else gzip.decompress(compressed(path).read_bytes())
    return json.loads(payload)
def write(path,value):
    payload=json.dumps(value,ensure_ascii=False).encode()
    if compressed(path).exists():
        compressed(path).write_bytes(gzip.compress(payload,compresslevel=9,mtime=0))
        if path.exists():path.unlink()
    else:path.write_bytes(payload)
