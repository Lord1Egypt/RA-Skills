import re
from pathlib import Path
from collections import Counter

logdir = Path("/data/1/obd-resources/ocpfinal/ocp-logs")
lines = (logdir / "ocp-server.log").read_text(errors="replace").splitlines()
calls = []
for line in lines:
    m = re.search(
        r"API: \[(POST|PUT|DELETE|PATCH) (/api/v2/(?:compute/hosts|config/properties|ob/clusters|ob/logservice/clusters|tasks/instances)[a-zA-Z0-9/_-]*)",
        line,
    )
    if not m:
        continue
    print(line[:23], m[1], m[2])
    calls.append((m[1], m[2]))
for path in (
    "compute/hosts/batchCreate",
    "ob/clusters/takeOver",
    "ob/logservice/clusters",
    "ob/clusters",
):
    assert calls.count(("POST", "/api/v2/" + path)) == 1, path
assert not any("/tasks/instances" in path for method, path in calls)
print(
    "PASS one batch registration, one MetaDB takeover, one LogService and one OceanSeek creation. No task changes."
)
