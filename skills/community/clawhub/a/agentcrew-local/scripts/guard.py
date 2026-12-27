import json, subprocess, threading, time


def codex_quota(exe):
    requests = [
        {
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "agentcrew", "version": "0.4.0"}},
        },
        {"method": "initialized", "params": {}},
        {"id": 2, "method": "account/rateLimits/read", "params": {}},
    ]
    with subprocess.Popen(
        [exe, "app-server", "--stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as p:
        timer = threading.Timer(18, p.kill)
        timer.start()
        try:
            for req in requests:
                p.stdin.write(json.dumps(req).encode() + b"\n")
                p.stdin.flush()
                if "id" in req:
                    for line in p.stdout:
                        msg = json.loads(line)
                        if msg.get("id") == req["id"]:
                            if "error" in msg:
                                raise ValueError("Codex quota RPC failed")
                            break
                    else:
                        raise ValueError("Codex quota unavailable")
            return check(msg["result"]["rateLimits"])
        except (KeyError, TypeError, OSError, ValueError) as e:
            raise ValueError("Paused: " + str(e)[:130]) from e
        finally:
            timer.cancel()
            p.stdin.close()
            if p.poll() is None:
                p.terminate()
            p.wait()


def check(data):
    if (
        data.get("limitId") not in ("codex", None)
        or data.get("rateLimitReachedType")
        or data.get("spendControlReached")
    ):
        raise ValueError("Codex limited")
    result = {}
    for k in ["primary", "secondary"]:
        b = data[k]
        u = b["usedPercent"]
        if (
            type(u) not in (int, float)
            or not 0 <= u <= 100
            or not b["resetsAt"] > time.time()
        ):
            raise ValueError("invalid quota window")
        result[b["windowDurationMins"]] = 100 - u
    window, week = result[300], result[10080]
    note = f"Codex 5h {window}% / week {week}%"
    if window <= 10 or week <= 15:
        raise ValueError(note)
    return note
