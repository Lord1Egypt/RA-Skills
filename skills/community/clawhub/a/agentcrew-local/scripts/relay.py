"""Opt-in bounded CLI relay with shared-center mutex, bidirectional quota handoff, and safe recovery.

Capabilities:
1. Auto-saves project progress, modified files, test results, and pending todos when Codex hits <= 7%
   (or when Antigravity pauses on low quota).
2. Bidirectional takeover between Codex (> 7% + zero paid risk) and Antigravity.
3. Verified Antigravity reserved-quota Codex dispatch (2% < remaining <= 7%) for small dev, checks,
   peer review, and rework tasks without piercing the <= 2% hard stop floor.
4. Zero-model-token local periodic recovery polling when both sides lack quota, auto-resuming eligible
   authorized tasks once quota recovers.
5. Loop & concurrency protection: MAX_AUTO_HANDOFFS per task, shared-center write lock check, local
   relay directory lock, and non-replay of interrupted workspace-write turns.
"""

from contextlib import closing
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentcrew as c  # noqa: E402
import dashboard  # noqa: E402

TOOLS = ("codex", "antigravity")
MODEL = "gemini-4-hydrogen-low"
AG_FALLBACKS = ("gemini-4-hydrogen-low", "gemini-4-neon-low")
DEFAULT_HANDOFF_SCRIPT = c.guard.DEFAULT_HANDOFF_SCRIPT
MAX_AUTO_HANDOFFS = 2


def pick(current, available):
    for tool in (current, *[x for x in TOOLS if x != current]):
        if available(tool):
            return tool
    return None


def pick_ag_model(exe, preferred=MODEL):
    if not exe:
        return None
    candidates = [preferred, *[m for m in AG_FALLBACKS if m != preferred]]
    try:
        listed = c.options.models("antigravity", exe)
    except Exception:
        listed = []
    for m in candidates:
        if listed and m not in listed:
            continue
        try:
            c.options.quota(exe, m, relay=True)
            return m
        except Exception:
            continue
    return None


def ready(tools, tool, ag_model=MODEL, allow_reserved=False, task=None, caller_info=None):
    try:
        exe = (tools.get(tool) or {}).get("path")
        if not exe:
            return False
        if tool == "codex":
            c.guard.codex_quota(
                exe,
                relay=True,
                allow_reserved=allow_reserved,
                task=task,
                caller_info=caller_info,
            )
            return True
        c.options.quota(exe, ag_model, relay=True)
        return True
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError):
        return False


def pid_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        r = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return str(pid).encode("ascii") in (r.stdout or b"")
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def handoff_busy(project_id, self_agent=None, handoff_script=None, caller_info=None):
    """Fail closed on unknown lock state; a CLI self-name cannot authorize an active lease."""
    if not project_id:
        return None
    script = Path(handoff_script) if handoff_script else DEFAULT_HANDOFF_SCRIPT
    if not script or not script.is_absolute() or not script.is_file():
        return "unknown-handoff"
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), "show", project_id],
            capture_output=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode != 0:
            return "unknown-handoff"
        info = json.loads(proc.stdout.decode("utf-8", "replace"))
        if not isinstance(info, dict) or type(info.get("busy")) is not bool:
            return "unknown-handoff"
    except (OSError, ValueError, subprocess.SubprocessError):
        return "unknown-handoff"
    if not info["busy"]:
        return None

    holder = str(info.get("agent") or "").casefold()
    claimed = str(self_agent or "").casefold()
    caller = caller_info or c.guard.detect_caller_identity(check_handoff=True)
    trusted = (
        holder == claimed
        and (
            (holder == "antigravity" and caller.get("verified_antigravity") is True)
            or (holder == "codex" and caller.get("caller") == "codex")
        )
    )
    return None if trusted else (info.get("agent") or "unknown-handoff")


def count_task_handoffs(db, key):
    row = db.execute(
        "SELECT count(*) FROM events WHERE id=? AND kind='reassigned'", (key,)
    ).fetchone()
    return int(row[0] or 0) if row else 0


def collect_project_progress_snapshot(
    db,
    home,
    from_agent,
    to_agent,
    reason,
    active_task,
    task_keys=None,
    workspace=None,
):
    """Save project progress, modified files, test results, and pending todos without consuming tokens."""
    home = Path(home).resolve()
    lockdir = home / "relay"
    lockdir.mkdir(exist_ok=True)
    now_ts = int(time.time())

    rows = [
        dict(r)
        for r in db.execute(
            "SELECT id, agent, state, turn, retries, note, artifact FROM jobs ORDER BY rowid DESC LIMIT 60"
        )
    ]
    completed = [
        {"id": r["id"], "agent": r["agent"], "state": r["state"], "note": (r["note"] or "")[:160]}
        for r in rows
        if r["state"] in ("accepted", "review")
    ]
    pending_todos = [
        {"id": r["id"], "agent": r["agent"], "state": r["state"], "note": (r["note"] or "")[:160]}
        for r in rows
        if r["state"] in ("queued", "peer-queued", "waiting")
    ]
    if task_keys:
        existing_ids = {p["id"] for p in pending_todos}
        for k in task_keys:
            if k not in existing_ids:
                jr = next((r for r in rows if r["id"] == k), None)
                if jr and jr["state"] not in ("accepted",):
                    pending_todos.append(
                        {"id": k, "agent": jr["agent"], "state": jr["state"], "note": (jr["note"] or "")[:160]}
                    )

    test_events = [
        dict(r)
        for r in db.execute(
            "SELECT id, ts, kind, body FROM events WHERE kind IN ('accepted','review','failed','paused') ORDER BY seq DESC LIMIT 12"
        )
    ]
    test_results = [
        f"{e['id']} [{e['kind']}]: {str(e['body'] or '')[:140]}" for e in test_events
    ]

    modified_files = []
    for r in rows:
        if r.get("artifact"):
            modified_files.append(str(r["artifact"]))
    if workspace:
        ws = Path(workspace)
        if ws.is_dir():
            cutoff = now_ts - 7200
            for p in sorted(ws.rglob("*")):
                if len(modified_files) >= 30:
                    break
                if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
                    try:
                        if p.stat().st_mtime >= cutoff:
                            modified_files.append(str(p.relative_to(ws)))
                    except OSError:
                        pass

    entry = {
        "ts": now_ts,
        "task": active_task,
        "from_agent": from_agent,
        "to_agent": to_agent or "waiting-quota",
        "reason": str(reason)[:240],
        "completed_progress": completed[:15],
        "modified_files": modified_files[:25],
        "test_results": test_results[:10],
        "pending_todos": pending_todos[:20],
    }

    hist_path = lockdir / "auto-handoff.json"
    history = []
    if hist_path.is_file():
        try:
            old = json.loads(hist_path.read_text(encoding="utf-8"))
            if isinstance(old, dict) and isinstance(old.get("records"), list):
                history = old["records"]
        except (OSError, ValueError):
            history = []
    history = ([entry] + history)[:30]
    dashboard.publish(hist_path, {"latest": entry, "records": history})

    md_lines = [
        "# AgentCrew 自动额度保护与交接快照",
        f"- 时间戳：{now_ts}",
        f"- 触发任务：`{active_task}`",
        f"- 交接方向：`{from_agent}` -> `{to_agent or '暂停等待额度恢复'}`",
        f"- 触发原因：{entry['reason']}",
        "",
        "## 已完成/待审进度",
        *([f"- `{x['id']}` ({x['state']}, {x['agent']}): {x['note']}" for x in entry["completed_progress"]] or ["- 暂无"]),
        "",
        "## 修改/产物文件",
        *([f"- `{f}`" for f in entry["modified_files"]] or ["- 暂无新增产物记录"]),
        "",
        "## 最近校验与测试结果",
        *([f"- {t}" for t in entry["test_results"]] or ["- 暂无"]),
        "",
        "## 待办事项 (Pending TODOs)",
        *([f"- `{t['id']}` ({t['state']}, {t['agent']}): {t['note']}" for t in entry["pending_todos"]] or ["- 无剩余待办"]),
        "",
    ]
    (lockdir / "AUTO-HANDOFF.md").write_text("\n".join(md_lines), encoding="utf-8")
    return entry


def recover_if_safe(db, home, j, recover_readonly=False):
    """Safely clean up dead-PID running tasks and optionally requeue read-only timeouts/interrupts."""
    state = j["state"]
    key = j["id"]
    if state in ("running", "stopping"):
        if pid_alive(j.get("owner")):
            return j
        with c.budget.atomic(db):
            c.control(
                db,
                home,
                SimpleNamespace(command="recover", id=key, checked=True),
            )
        j = c.job(db, key)
        state = j["state"]
    if recover_readonly and state in ("interrupted", "timeout"):
        mode = db.execute("SELECT mode FROM policy").fetchone()[0]
        if j["retries"] < c.MODES[mode][1]:
            with c.budget.atomic(db):
                c.retry(db, j, f"Relay safe read-only recovery from {state}")
            return c.job(db, key)
    return j


def load_checkpoint(home):
    record = Path(home).resolve() / "relay" / "checkpoint.json"
    if not record.is_file():
        raise ValueError("No relay checkpoint found to resume")
    data = json.loads(record.read_text(encoding="utf-8"))
    tasks = data.get("tasks") or []
    if not tasks or not isinstance(tasks, list):
        raise ValueError("Checkpoint contains no task list")
    return data


def run(
    home,
    keys=None,
    interval=300,
    once=False,
    resume=False,
    recover_readonly=False,
    allow_reserved=False,
    handoff_id=None,
    self_agent=None,
    handoff_script=None,
    workspace=None,
):
    home = Path(home).resolve()
    if not (home / "crew.sqlite").is_file():
        raise ValueError("Missing project")
    if resume and not keys:
        keys = load_checkpoint(home)["tasks"]
    if not keys:
        raise ValueError("Provide task IDs or --resume")
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate task")

    caller_info = c.guard.detect_caller_identity(check_handoff=True)
    if allow_reserved and not caller_info.get("verified_antigravity"):
        raise ValueError(
            f"Reserved Codex quota (2%~7%) requires OS-verified Antigravity caller (got {caller_info.get('caller')})"
        )

    lockdir = home / "relay"
    lockdir.mkdir(exist_ok=True)
    with dashboard.lock(lockdir), closing(c.connect(home)) as db:
        c.load_bridges(home)
        c.chat.migrate(db)
        tools = c.discover()
        record = lockdir / "checkpoint.json"

        def save(status, key, owner, detail="", extra=None):
            payload = dict(
                status=status,
                task=key,
                agent=owner,
                updated=int(time.time()),
                tasks=list(keys),
                caller=caller_info.get("caller") or "unknown",
                verified_antigravity=bool(caller_info.get("verified_antigravity")),
            )
            if detail:
                payload["detail"] = detail[:240]
            if isinstance(extra, dict):
                payload.update(extra)
            dashboard.publish(record, payload)

        holder = handoff_busy(handoff_id, self_agent=self_agent, handoff_script=handoff_script)
        if holder:
            save("handoff-busy", keys[0], holder, f"Locked by {holder}")
            return

        previous = None
        for key in keys:
            while True:
                holder = handoff_busy(
                    handoff_id, self_agent=self_agent, handoff_script=handoff_script
                )
                if holder:
                    save("handoff-busy", key, holder, f"Locked by {holder}")
                    return

                j = recover_if_safe(db, home, c.job(db, key), recover_readonly=recover_readonly)
                if j["state"] == "accepted":
                    previous = j
                    break

                is_peer_turn = j["state"] == "peer-queued" and allow_reserved and j.get("peer") == "codex"
                if not is_peer_turn and (
                    j["state"] != "queued"
                    or j["agent"] not in TOOLS
                    or j["peer"]
                    or c.members.get(db, key)
                ):
                    save("manual-check", key, j["agent"], f"state={j['state']}")
                    return
                if (lockdir / "stop").exists() or c.budget.blocked(db, key):
                    save("stopped", key, j["agent"], c.budget.blocked(db, key) or "stop flag")
                    return
                if any(c.job(db, d)["state"] != "accepted" for d in json.loads(j["deps"])):
                    save("dependency", key, j["agent"])
                    return

                chosen_ag_model = MODEL
                desired_agent = "codex" if is_peer_turn else j["agent"]

                def _avail(t):
                    nonlocal chosen_ag_model
                    if t == "antigravity":
                        if is_peer_turn:
                            return False
                        if ready(tools, t, MODEL):
                            chosen_ag_model = MODEL
                            return True
                        alt = pick_ag_model((tools.get("antigravity") or {}).get("path"))
                        if alt:
                            chosen_ag_model = alt
                            return True
                        return False
                    if allow_reserved:
                        return ready(
                            tools,
                            t,
                            allow_reserved=True,
                            task=j,
                            caller_info=caller_info,
                        )
                    return ready(tools, t)

                owner = pick(desired_agent, _avail)
                if not owner:
                    reason = (
                        "Codex reserved quota exhausted (<=2%) or task exceeds reserved floor"
                        if is_peer_turn
                        else "All free quota thresholds reached (Codex <=7% & Antigravity low); local script polling for recovery (0 tokens)"
                    )
                    collect_project_progress_snapshot(
                        db,
                        home,
                        desired_agent,
                        None,
                        reason,
                        key,
                        task_keys=keys,
                        workspace=workspace,
                    )
                    save(
                        "waiting-quota",
                        key,
                        desired_agent,
                        "All free quota thresholds reached",
                        extra={"next_check_ts": int(time.time()) + max(60, int(interval))},
                    )
                    if once:
                        return
                    time.sleep(max(60, interval))
                    continue

                if owner != desired_agent:
                    prev_handoffs = count_task_handoffs(db, key)
                    if prev_handoffs >= MAX_AUTO_HANDOFFS:
                        loop_msg = (
                            f"Handoff loop guard: task {key} already reassigned {prev_handoffs} times"
                        )
                        collect_project_progress_snapshot(
                            db,
                            home,
                            desired_agent,
                            None,
                            loop_msg,
                            key,
                            task_keys=keys,
                            workspace=workspace,
                        )
                        save("handoff-loop-guard", key, desired_agent, loop_msg)
                        return

                with c.budget.atomic(db):
                    if (
                        c.job(db, key) != j
                        or c.budget.blocked(db, key)
                        or (lockdir / "stop").exists()
                    ):
                        save("manual-check", key, desired_agent)
                        return
                    if owner != desired_agent:
                        old_agent = j["agent"]
                        reason_txt = (
                            "Codex 5h 额度进入 ≤7% 保护区（或计费保护），自动保存进度并由 Antigravity 接替"
                            if old_agent == "codex"
                            else "Antigravity 额度不足，经核验 Codex 额度 ＞7% 且无付费风险，自动由 Codex 接替"
                        )
                        db.execute("UPDATE jobs SET agent=? WHERE id=?", (owner, key))
                        c.log(db, key, "reassigned", f"{old_agent} -> {owner} : quota ({reason_txt})")
                        c.chat.post(
                            db,
                            f"[自动交接] 任务 {key}：{old_agent} -> {owner}；{reason_txt}（禁付费回退）。",
                            sender="relay",
                            channel="handoff",
                            recipient=owner,
                            task_id=key,
                        )
                        collect_project_progress_snapshot(
                            db,
                            home,
                            old_agent,
                            owner,
                            reason_txt,
                            key,
                            task_keys=keys,
                            workspace=workspace,
                        )
                    if previous and not is_peer_turn:
                        c.control(
                            db,
                            home,
                            SimpleNamespace(
                                command="send",
                                id=previous["id"],
                                to=key,
                                text=c.read_verified(home, previous)[:780],
                            ),
                        )
                save("launching", key, owner)
                cmd = [
                    sys.executable,
                    "-I",
                    "-B",
                    c.__file__,
                    "--home",
                    str(home),
                    "run",
                    "--only",
                    key,
                    "--live",
                    owner,
                    "--exe",
                    tools[owner]["path"],
                    "--timeout",
                    "180" if allow_reserved else "300",
                ]
                if owner == "antigravity":
                    cmd += ["--model", chosen_ag_model]
                run_env = dict(os.environ, AGENTCREW_RELAY="1")
                if allow_reserved and owner == "codex":
                    run_env["AGENTCREW_ALLOW_RESERVED"] = "1"
                r = subprocess.run(
                    cmd,
                    env=run_env,
                    capture_output=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                result = c.job(db, key)
                if r.returncode or result["state"] != "review" or result["turn"] != j["turn"] + 1:
                    save("manual-check", key, owner, f"rc={r.returncode}, state={result['state']}")
                    return
                if is_peer_turn:
                    previous = result
                    save("checkpoint", key, owner, "Peer review completed on reserved quota")
                    break
                with c.budget.atomic(db):
                    if not json.loads(result["rule"])[0]:
                        save("await-review", key, owner)
                        return
                    body = c.read_verified(home, result)
                    if json.loads(result["rule"])[0] not in body:
                        save("manual-check", key, owner, "Required substring missing")
                        return
                    c.control(
                        db,
                        home,
                        SimpleNamespace(
                            command="approve",
                            id=key,
                            hash=result["hash"],
                            text="Relay: required text and hash verified",
                        ),
                    )
                previous = c.job(db, key)
                save("checkpoint", key, owner)
                break
        if previous:
            save("complete", keys[-1], previous["agent"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--home", type=Path, required=True)
    p.add_argument("--once", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--recover-readonly", action="store_true")
    p.add_argument("--allow-reserved", action="store_true")
    p.add_argument("--handoff-id")
    p.add_argument("--agent", dest="self_agent")
    p.add_argument("--workspace", type=Path)
    p.add_argument("tasks", nargs="*")
    a = p.parse_args()
    run(
        a.home,
        a.tasks,
        once=a.once,
        resume=a.resume,
        recover_readonly=a.recover_readonly,
        allow_reserved=a.allow_reserved,
        handoff_id=a.handoff_id,
        self_agent=a.self_agent,
        workspace=a.workspace,
    )
