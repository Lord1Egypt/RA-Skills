"""Run after OCP is live, immediately before OBD submits the takeover."""

import subprocess
import sys
import time
from contextlib import redirect_stdout

from api import Path, base, call, cfg, conf, ocp, secret, s


def upload(prefix):
    (rpm,) = Path("rpm").glob(prefix + "*.rpm")
    # Stream large files. Never put the OCP password into argv.
    result = subprocess.run(
        [
            "curl",
            "-fsS",
            "--noproxy",
            "*",
            "-K",
            "-",
            "-H",
            "Accept-Language: en-US",
            "-F",
            "file=@" + str(rpm),
            base + "/api/v2/software-packages",
        ],
        input=('user = "admin:' + secret + '"\n').encode(),
        stdout=subprocess.PIPE,
        timeout=900,
        check=True,
    )
    import json

    data = json.loads(result.stdout)
    if not data.get("successful"):
        raise RuntimeError("Upload failed: " + rpm.name)
    print("Uploaded", rpm.name, data["data"]["id"])


def lookup(path, name, **fields):
    rows = call(path)
    for item in rows["contents"] if isinstance(rows, dict) else rows:
        if item["name"] == name:
            return item["id"]
    return call(path, "POST", json=dict(name=name, **fields))["id"]


def set_user():
    key = "ocp.operation.default.os.user"
    path = "/api/v2/config/properties"
    user = conf["run_user"]
    for i in range(61):
        (prop,) = [
            r for r in call(path + "?keyLike=" + key + "&size=100")["contents"] if r["key"] == key
        ]
        if prop["runningValue"] == prop["value"] == user:
            return
        if not i:
            ocp.require(prop["runningValue"] == prop["value"] == "admin", "Unexpected site account")
            call(path + "/" + str(prop["id"]), "PUT", params={"newValue": user})
        time.sleep(5)
    raise RuntimeError("OS user not active")


def prepare():
    ui = s.get(base + "/", timeout=15)
    ocp.require(ui.ok and b"<html" in ui.content.lower(), "OCP UI unavailable")
    info = call("/api/v2/info")
    ocp.require(
        info["buildVersion"] == conf["build"] and info["edition"] == "COMMUNITY", "Wrong OCP build"
    )
    c = "/api/v2/compute/"
    ocp.require(
        not call(c + "hosts")["contents"] and not call("/api/v2/ob/clusters")["contents"],
        "Site in use",
    )
    set_user()
    upload("ocp-agent-ce")
    zone = inspect_meta(False)
    reg = lookup(c + "regions", zone["regionName"])
    idc = lookup(c + "idcs", zone["idcName"], regionId=reg)
    typ = lookup(c + "hostTypes", "lab8c")
    cred = lookup(
        "/api/v2/profiles/me/credentials",
        "trialnode",
        targetType="HOST",
        sshCredentialProperty=dict(
            type="PRIVATE_KEY",
            allowSudo=True,
            username=conf["run_user"],
            passphrase=(Path.home() / ".ssh/ocp_test").read_text(),
        ),
    )
    ips = cfg["oceanbase-ce"]["servers"] + [z["ip"] for z in conf["zones"]]
    body = dict(
        hostBasicDataList=[{"innerIpAddress": i} for i in ips],
        sshPort=22,
        kind="DEDICATED_ECS",
        idcId=idc,
        typeId=typ,
        credentialId=cred,
    )
    tasks = call(c + "hosts/batchCreate", "POST", json=body)["contents"]
    ocp.require(len(tasks) == 4, "Expected four host tasks")
    client = ocp.OCP(conf, secret)
    for task in tasks:
        ocp.task(client, task["id"], timeout=600)
    for _ in range(60):
        rows = call(c + "hosts?size=100")["contents"]
        good = {
            h["innerIpAddress"]
            for h in rows
            if h["status"] in ("AVAILABLE", "ONLINE") and h["hostAgentStatus"] == "AVAILABLE"
        }
        if good == set(ips):
            break
        time.sleep(5)
    else:
        raise RuntimeError("Hosts not ready")
    inspect_meta(True)
    print("Host, Agent and SSH prerequisites passed")


def packages():
    keys = dict(line.split("=", 1) for line in Path("minio.env").read_text().splitlines())
    body = dict(
        conf["storage"],
        objectStorageType="S3",
        accessKeyId=keys["MINIO_ROOT_USER"],
        accessKeySecret=keys["MINIO_ROOT_PASSWORD"],
    )
    path = "/api/v2/integration/objectStorage"
    result = call(path + "/validate", "POST", json=body)
    ocp.require(result is not None and result != False, "Storage validation failed")
    ocp.require(call(path, "POST", json=body), "Storage registration failed")
    for prefix in ["oblogservice-ce", "oceanseek-4", "oceanseek-libs", "oceanseek-utils"]:
        upload(prefix)


def inspect_meta(expected_host):
    spec = cfg["oceanbase-ce"]
    (ip,) = spec["servers"]
    g = spec["global"]
    params = dict(
        address=ip,
        port=g["mysql_port"],
        rootSysPassword=g["root_password"],
        proxyroPassword=g["proxyro_password"],
        connectionMode="direct",
    )
    d = call("/api/v2/ob/clusters/takeOverPreCheck", "POST", json=params)
    assert d and d["clusterName"] == g["appname"] and d["obClusterId"] == g["cluster_id"], (
        "wrong MetaDB"
    )
    (row,) = d["servers"]
    assert row["ip"] == ip and row["sqlPort"] == g["mysql_port"] and row["status"] == "ACTIVE"
    zone = row["zone"]
    assert zone["zoneName"] == g["zone"] and zone["idcName"] and zone["regionName"]
    print(
        "MetaDB precheck",
        d["clusterName"],
        d["obClusterId"],
        ip,
        zone,
        "valid",
        d["result"]["valid"],
        flush=True,
    )
    if expected_host:
        assert d["result"]["valid"] and row["result"]["valid"], row["result"].get("messages")
        h = row["host"]
        assert (
            h["regionName"] == zone["regionName"]
            and h["idcName"] == zone["idcName"]
            and h["hostAgentStatus"] == "AVAILABLE"
        )
    else:
        assert not row.get("host") and not call("/api/v2/ob/clusters")["contents"]
    return zone


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        with open("prereq.log", "x") as log, redirect_stdout(log):
            prepare()
    elif sys.argv[1] == "packages":
        packages()
    else:
        sys.exit(2)
