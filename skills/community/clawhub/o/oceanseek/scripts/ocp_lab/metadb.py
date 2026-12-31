from api import cfg, secret, conf, ocp, Path
import re, subprocess

ob = cfg["oceanbase-ce"]
(ip,) = ob["servers"]
name = ob["global"]["appname"]
client = ocp.OCP(conf, secret)
ids = re.findall(
    r"takeover task successfully submitted to ocp.*?/task/(\d+)",
    Path("start.log").read_text(errors="replace"),
)
assert len(ids) == 1, "OBD did not submit exactly one takeover"
tid = int(ids[0])
ocp.task(client, tid, timeout=1200)
t = client.call("tasks/instances/" + str(tid))
assert t["name"] == "Take over primary OB cluster" and t["cluster"]["name"] == name
m = ocp.unique(
    client.items("ob/clusters"), "MetaDB", name=name, id=t["cluster"]["id"], status="RUNNING"
)
host = ocp.unique(
    client.items("compute/hosts"), "MetaDB host", innerIpAddress=ip, hostAgentStatus="AVAILABLE"
)
assert host["status"] in ("AVAILABLE", "ONLINE")
(zone,) = m["zones"]
(svr,) = zone["servers"]
assert (
    svr["ip"] == ip
    and svr["hostId"] == host["id"]
    and svr["status"] == "RUNNING"
    and svr["sqlPort"] == ob["global"]["mysql_port"]
)
print(
    "MetaDB",
    name,
    m["id"],
    m["status"],
    m["minObBuildVersion"],
    ip,
    svr["sqlPort"],
    "host",
    host["id"],
    host["hostAgentStatus"],
)
cnf = Path("instance/meta.cnf")
cnf.write_text('[client]\nuser=root@sys\npassword="' + ob["global"]["root_password"] + '"\n')
sql = [
    "mysql",
    "--defaults-file=" + str(cnf),
    "--protocol=TCP",
    "-h" + ip,
    "-P2881",
    "--batch",
    "-N",
    "--connect-timeout=10",
    "-e",
]


def query(q):
    return subprocess.check_output(sql + [q], timeout=30).decode().strip()


rows = query(
    "select tenant_name,status from oceanbase.dba_ob_tenants where tenant_name in ('ocp_meta','ocp_monitor') order by tenant_name"
)
print(rows)
assert rows == "ocp_meta\tNORMAL\nocp_monitor\tNORMAL"
assert query("select svr_ip,status from oceanbase.dba_ob_servers") == ip + "\tACTIVE"
print("MetaDB SQL ACTIVE, tenant status NORMAL")
print("PASS MetaDB takeover", tid)
