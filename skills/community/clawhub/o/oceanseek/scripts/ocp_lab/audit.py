from api import call, Path, json
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO


def get(path):
    with redirect_stdout(StringIO()):
        value = call("/api/v2/" + path)
    assert value is not None, path
    return value


def one(path, name):
    (item,) = [x for x in get(path + "?size=100")["contents"] if x["name"] == name]
    return item


rows = get("tasks/instances?page=1&size=100")
assert rows["page"]["totalElements"] == len(rows["contents"])
tasks = []
for x in sorted(rows["contents"], key=lambda x: x["id"]):
    t = get("tasks/instances/" + str(x["id"]))
    row = {k: t[k] for k in ("id", "name", "operation", "status")}
    row["subtasks"] = [
        {k: s[k] for k in ("id", "name", "operation", "status")}
        for s in sorted(t["subtasks"], key=lambda x: x["id"])
    ]
    tasks.append(row)
assert Counter(t["name"] for t in tasks) == {
    "Prepare host": 4,
    "Take over primary OB cluster": 1,
    "Create log service cluster": 1,
    "Create primary OB cluster": 1,
}
steps = [s for t in tasks for s in t["subtasks"]]
print(
    "tasks", [(t["id"], t["name"], t["operation"], t["status"], len(t["subtasks"])) for t in tasks]
)
print("subtasks", Counter((s["operation"], s["status"]) for s in steps))
print("cgroup", [s for s in steps if "cgroup" in s["name"].lower()])
Path("audit.json").write_text(json.dumps(tasks, indent=2, ensure_ascii=False) + "\n")
assert all(t["operation"] == "EXECUTE" and t["status"] == "SUCCESSFUL" for t in tasks + steps)
assert steps and all(s["name"].lower() != "prepare cgroup environment" for s in steps)
assert any(s["name"].lower() == "disable cgroup" for s in steps)
cfg = json.loads(Path("instance/config.json").read_text())
ls = one("ob/logservice/clusters", cfg["logservice"]["name"])
db = one("ob/clusters", cfg["oceanseek"]["name"])
store = one("integration/objectStorage", cfg["storage"]["name"])
meta = one("ob/clusters", "ocpfinal")
ids = dict(
    metadb_id=meta["id"],
    logservice_id=ls["id"],
    cluster_id=db["id"],
    storage_id=store["id"],
    host_ids_by_zone={z["name"]: z["servers"][0]["hostId"] for z in ls["zones"]},
    sql_endpoints=[z["servers"][0]["ip"] + ":2881" for z in db["zones"]],
)
print(ids)
Path("verified.json").write_text(json.dumps(ids, indent=2) + "\n")
