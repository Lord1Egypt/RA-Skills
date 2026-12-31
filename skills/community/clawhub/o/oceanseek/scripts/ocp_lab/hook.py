"""OBD 4.7.0-3 private, temporary hook for an isolated single-node OCP lab."""

from pathlib import Path
import sys, hashlib, subprocess, os

home = Path.home()
plugin = home / ".obd/plugins/ocp-server/4.2.1/takeover.py"
original = plugin.read_bytes()
assert plugin.resolve() == plugin and plugin.stat().st_uid == os.getuid()
if (
    hashlib.sha256(original).hexdigest()
    != "935b6f08cb170781fa9990079bf87cd6004ee86fd0380f84db2413f83f09c1a0"
):
    sys.exit("OBD plugin does not match pinned release")
where = b"        ssh_config = ssh_client.config\n"
hook = b"""        import subprocess
        env = os.environ.copy()
        env.pop("IO_DEFAULT_CONFIRM", None)
        helper = env.pop("OCP_LAB_PREPARE", "")
        if helper:
            if len(cluster_config.servers) != 1 or cluster_config.servers[0].ip != env["OCP_LAB_IP"]:
                raise ValueError("Unexpected MetaDB target")
            for key in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH", "_MEIPASS2"):
                env.pop(key, None)
            subprocess.check_call(["/usr/libexec/platform-python", helper, "prepare"], cwd=env["OCP_LAB_WORK"], env=env, timeout=1200)
            credential_name = "trialnode"
            host_type = "lab8c"
"""
assert original.count(where) == 1
updated = original.replace(where, where + hook)


def replace(data):
    tmp = plugin.with_suffix(".pending")
    with tmp.open("xb") as f:
        f.write(data)
    tmp.chmod(plugin.stat().st_mode & 0o777)
    tmp.replace(plugin)


env = dict(
    os.environ,
    IO_DEFAULT_CONFIRM="1",
    OCP_LAB_PREPARE=str(Path(__file__).resolve().with_name("prepare.py")),
    OCP_LAB_WORK=str(Path.cwd()),
    OCP_LAB_IP=sys.argv[1],
)
os.umask(0o077)
try:
    replace(updated)
    subprocess.run(
        ["obd", "cluster", "start", "ocpfinal"], env=env, check=True, stdin=subprocess.DEVNULL
    )
finally:
    if plugin.read_bytes() not in (original, updated):
        sys.exit("plugin changed concurrently")
    if plugin.read_bytes() == updated:
        replace(original)
    print("Original OBD plugin restored", flush=True)
