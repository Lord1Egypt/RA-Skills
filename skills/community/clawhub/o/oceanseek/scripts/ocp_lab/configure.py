"""Validate the dedicated lab topology and create private per-run configs."""

from ipaddress import IPv4Address
import json
from pathlib import Path
import re
import secrets
import sys

base = Path(__file__).resolve().parent
action, user, control, *workers = sys.argv[1:]
ips = [IPv4Address(x) for x in [control] + workers]
if (
    len(ips) != 4
    or len(set(ips)) != 4
    or any(x.is_unspecified or x.is_loopback or x.is_multicast or x.is_reserved for x in ips)
    or list(map(str, ips)) != [control] + workers
):
    sys.exit("Supply four distinct IPv4 unicast addresses")
if user in ("root", "admin") or not re.fullmatch(r"[a-z_][a-z0-9_.-]{0,31}", user):
    sys.exit("Use a dedicated non-root test account other than admin")
if action == "check":
    sys.exit(0)

import yaml

obd = yaml.safe_load((base / "template.yaml").read_text())
obd["user"].update(username=user, key_file=str(Path.home() / ".ssh/ocp_test"))
for name in ("oceanbase-ce", "obproxy-ce", "ocp-server-ce"):
    service = obd[name]
    service["servers"] = [control]
    for k, v in service["global"].items():
        if v == "PLACEHOLDER":
            service["global"][k] = "Ob9!Gx#2" + secrets.token_hex(10)
obd["oceanbase-ce"]["global"]["local_ip"] = control
ocp = obd["ocp-server-ce"]["global"]
ocp["ocp_site_url"] = "http://" + control + ":8080"
Path("config.yaml").write_text(yaml.safe_dump(obd))

cfg = json.loads((base.parent.parent / "assets/ocp.json").read_text())
cfg["run_user"] = user
for spec in ("logservice", "oceanseek"):
    cfg[spec]["install_path"] = cfg[spec]["install_path"].replace("/home/admin", str(Path.home()))
cfg["storage"].update(name="skillstore20", endpoint="http://" + workers[-1] + ":9000")
for z, ip in zip(cfg["zones"], workers):
    z["ip"] = ip
cfg["logservice"].update(name="finalls20", object_path="skill-ocp-log/finalls20")
cfg["oceanseek"].update(
    name="finalseek20", object_path="skill-ocp-data/finaldb20", local_path="/data/1/oseek20/data"
)
Path("instance").mkdir(mode=0o700)
Path("instance/config.json").write_text(json.dumps(cfg, indent=2))
Path("instance/ocp.pw").write_text(ocp["admin_password"])
password = "Sk7!da#" + secrets.token_hex(9)
Path("instance/db.pw").write_text(password)
Path("instance/client.cnf").write_text('[client]\nuser=root@sys\npassword="' + password + '"\n')
