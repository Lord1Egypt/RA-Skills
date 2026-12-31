if not __debug__:
    raise SystemExit("Disable Python optimization")
import requests, yaml, sys, os, json
from pathlib import Path

os.umask(0o077)
cfg = yaml.safe_load(Path("config.yaml").read_text())
user = "admin"
secret = cfg["ocp-server-ce"]["global"]["admin_password"]
base = "http://127.0.0.1:8080"
s = requests.Session()
s.trust_env = False
s.auth = user, secret
s.headers.update(
    {"Accept-Language": "en-US", "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
)


def call(path, method="GET", **kwargs):
    r = s.request(method, base + path, timeout=kwargs.pop("timeout", 180), **kwargs)
    print(method, path, r.status_code, end=" ")
    try:
        d = r.json()
    except ValueError:
        print(r.headers.get("Content-Type"), len(r.content))
        return
    if not r.ok or not d.get("successful", True):
        e = d.get("error") or {}
        print(
            str(e.get("code", ""))[:50],
            str(e.get("message", "")).replace(secret, "[redacted]")[:150],
        )
        return
    print("OK")
    return d.get("data", d)


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ocp

conf = json.loads(Path("instance/config.json").read_text())
