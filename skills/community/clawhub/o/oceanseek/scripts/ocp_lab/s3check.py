import sys, os, hashlib, hmac, datetime, json, urllib.request
from pathlib import Path


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sign(k, msg):
    return hmac.new(k, msg.encode(), hashlib.sha256).digest()


if len(sys.argv) > 1:
    env = dict(line.split("=", 1) for line in Path("minio.env").read_text().splitlines())
    key = env["MINIO_ROOT_USER"]
    stamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    day = stamp[:8]
    scope = day + "/us-east-1/s3/aws4_request"
    secret = ("AWS4" + env["MINIO_ROOT_PASSWORD"]).encode()
    for a in scope.split("/"):
        secret = sign(secret, a)
    host = sys.argv[1] + ":9000"
    for bucket in ("skill-ocp-log", "skill-ocp-data"):
        uri = "/" + bucket + "/probe-" + sys.argv[2] + "-" + os.urandom(6).hex()
        for method in ("PUT", "GET", "DELETE"):
            payload = sha(b"oceanseek-probe" if method == "PUT" else b"")
            hdr = {"host": host, "x-amz-content-sha256": payload, "x-amz-date": stamp}
            signed = ";".join(sorted(hdr))
            canonical = "\n".join(
                [
                    method,
                    uri,
                    "",
                    "".join(k + ":" + hdr[k] + "\n" for k in sorted(hdr)),
                    signed,
                    payload,
                ]
            )
            algo = "AWS4-HMAC-SHA256"
            sig = sign(secret, "\n".join([algo, stamp, scope, sha(canonical.encode())])).hex()
            hdr["Authorization"] = (
                algo
                + " Credential="
                + key
                + "/"
                + scope
                + ", SignedHeaders="
                + signed
                + ", Signature="
                + sig
            )
            print(json.dumps([bucket, method, "http://" + host + uri, hdr]))
else:
    for line in sys.stdin:
        bucket, method, url, headers = json.loads(line)
        r = urllib.request.Request(
            url,
            headers=headers,
            method=method,
            data=b"oceanseek-probe" if method == "PUT" else None,
        )
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as f:
            data = f.read()
            assert f.status in (200, 204)
            if method == "GET":
                assert data == b"oceanseek-probe"
            print(bucket, method, f.status)
