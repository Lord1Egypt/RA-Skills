"""Local AgentCrew monitor, live quota cockpit & safe control board."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dashboard import publish  # noqa: E402
import agentcrew as crew  # noqa: E402

_QUOTA_CACHE = {"ts": 0.0, "data": {}}
_QUOTA_LOCK = threading.Lock()


def _has_table(db, name):
    return bool(
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
    )


def _probe_codex_limits(exe):
    reqs = [
        {
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "agentcrew", "version": "0.5.1"}},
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
        timer = threading.Timer(5, p.kill)
        timer.start()
        try:
            msg = {}
            for req in reqs:
                p.stdin.write(json.dumps(req).encode("utf-8") + b"\n")
                p.stdin.flush()
                if "id" in req:
                    for line in p.stdout:
                        cand = json.loads(line)
                        if cand.get("id") == req["id"]:
                            msg = cand
                            break
            rl = msg.get("result", {}).get("rateLimits", {})
            pri = rl.get("primary") or {}
            sec = rl.get("secondary") or {}
            w5 = max(0, min(100, round(100 - float(pri.get("usedPercent", 0)))))
            wk = max(0, min(100, round(100 - float(sec.get("usedPercent", 0)))))
            reached = bool(
                rl.get("rateLimitReachedType")
                or rl.get("spendControlReached")
                or w5 <= 10
                or wk <= 15
            )
            credits = rl.get("credits") or {}
            return {
                "kind": "metered",
                "plan": str(rl.get("planType") or "").upper() or "账号套餐",
                "five_hour": w5,
                "five_hour_reset": int(pri.get("resetsAt") or 0),
                "weekly": wk,
                "weekly_reset": int(sec.get("resetsAt") or 0),
                "paused": reached,
                "paid_locked": bool(credits.get("hasCredits")),
                "status_text": "套餐额度已见底 · 自动锁住付费余额"
                if reached
                else "额度充足 · 可随时派活",
            }
        finally:
            timer.cancel()
            try:
                p.stdin.close()
            except OSError:
                pass
            if p.poll() is None:
                p.terminate()
            try:
                p.wait(2)
            except subprocess.TimeoutExpired:
                p.kill()


def _probe_agy_limits(exe):
    info = subprocess.run(
        [exe, "usage", "--json"],
        capture_output=True,
        timeout=5,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    groups = json.loads(info.stdout)["command"]["data"]["groups"]
    buckets = {b["id"]: b for g in groups for b in g.get("buckets", [])}

    def pct(key):
        v = buckets.get(key, {}).get("remaining_fraction")
        return round(float(v) * 100) if isinstance(v, (int, float)) else None

    g5, gw = pct("gemini-5h"), pct("gemini-weekly")
    c5, cw = pct("3p-5h"), pct("3p-weekly")
    return {
        "kind": "metered_dual",
        "plan": "反重力多模型",
        "five_hour": g5 if g5 is not None else 100,
        "weekly": gw if gw is not None else 100,
        "claude_5h": c5,
        "claude_weekly": cw,
        "paused": bool((g5 is not None and g5 <= 10) or (gw is not None and gw < 25)),
        "paid_locked": True,
        "status_text": "Gemini 组与第三方模型额度实时监控中",
    }


def collect_quotas(home, tools):
    now = time.monotonic()
    with _QUOTA_LOCK:
        if _QUOTA_CACHE["data"] and now - _QUOTA_CACHE["ts"] < 60:
            cached = dict(_QUOTA_CACHE["data"])
        else:
            cached = {}
            codex_exe = (tools.get("codex") or {}).get("path")
            if codex_exe:
                try:
                    cached["codex"] = _probe_codex_limits(codex_exe)
                except Exception:
                    cached["codex"] = {
                        "kind": "unknown",
                        "plan": "Codex",
                        "status_text": "暂未读到实时额度，派活前将自动复查",
                    }
            ag = tools.get("antigravity") or {}
            if ag.get("adapter") and ag.get("path"):
                try:
                    cached["antigravity"] = _probe_agy_limits(ag["path"])
                except Exception:
                    cached["antigravity"] = {
                        "kind": "supervisor",
                        "plan": "主力工作台",
                        "status_text": "已连接桌面端 · 可直接指挥全局",
                    }
            elif ag.get("desktop") or ag.get("path"):
                cached["antigravity"] = {
                    "kind": "supervisor",
                    "plan": "当前主管",
                    "status_text": "正在当前对话担任主管 · 直接跟它说话即可",
                }
            _QUOTA_CACHE["ts"] = now
            _QUOTA_CACHE["data"] = dict(cached)

    out = dict(cached)
    wb = tools.get("workbuddy") or {}
    cb = tools.get("codebuddy") or {}
    if wb.get("adapter") or cb.get("adapter"):
        out["workbuddy"] = {
            "kind": "free",
            "plan": "CLI 通道",
            "status_text": "已接入 CodeBuddy 通道 · 每次执行核验费用回执",
        }
    dsh = tools.get("dsh") or {}
    if dsh.get("adapter"):
        out["dsh"] = {
            "kind": "ready",
            "plan": "本地已接入",
            "status_text": "内置后台通道就绪 · 按需调用",
        }
    for web_name, label in (("doubao", "豆包"), ("muse", "Muse")):
        t = tools.get(web_name) or {}
        if t.get("adapter"):
            prof = crew.cdp.default_profile_dir(web_name)
            has_prof = (prof / ".agentcrew_bound").is_file()
            out[web_name] = {
                "kind": "web_ready" if has_prof else "web_login",
                "plan": "后台网页通道",
                "status_text": f"{label}已接入默认浏览器后台通道"
                if has_prof
                else f"未绑定默认浏览器后台通道",
            }
    return out


def snapshot(home, interactive=False):
    home = Path(home).resolve()
    db = sqlite3.connect(
        (home / "crew.sqlite").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    try:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        policy = crew.budget.snapshot(db)
        jobs = []
        for row in db.execute("select * from jobs order by rowid desc limit 100"):
            j = dict(row)
            item = {
                k: j[k]
                for k in (
                    "id",
                    "agent",
                    "goal",
                    "state",
                    "turn",
                    "retries",
                    "target",
                    "note",
                    "hash",
                    "peer",
                    "reviewed",
                )
            }
            item["events"] = [
                dict(e)
                for e in db.execute(
                    "select seq,ts,kind,body,ref from events where id=? and kind!='stdout_bytes' order by seq desc limit 80",
                    (j["id"],),
                )
            ]
            waiting_ev = next(
                (e for e in item["events"] if e["kind"] == "waiting"), None
            )
            item["waiting_seq"] = waiting_ev["seq"] if waiting_ev else None
            if j["artifact"]:
                try:
                    item["result"] = crew.read_verified(home, j)
                except (OSError, ValueError):
                    item["result"] = "结果文件校验未通过，已隐藏"
            jobs.append(item)
        memories = []
        if _has_table(db, "memories"):
            memories = [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM memories WHERE archived=0 ORDER BY pinned DESC, ts DESC, id DESC LIMIT 120"
                )
            ]
        messages = []
        channels = [
            {"channel": "handoff", "count": 0, "last_ts": 0, "last_seq": 0},
            {"channel": "general", "count": 0, "last_ts": 0, "last_seq": 0},
        ]
        if _has_table(db, "chat_messages"):
            messages = [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM chat_messages ORDER BY seq DESC LIMIT 120"
                )
            ]
            messages.reverse()
            ch_rows = [
                dict(r)
                for r in db.execute(
                    "SELECT channel, count(*) AS count, max(ts) AS last_ts, max(seq) AS last_seq FROM chat_messages GROUP BY channel ORDER BY last_seq DESC"
                )
            ]
            known = {r["channel"] for r in ch_rows}
            channels = ch_rows + [c for c in channels if c["channel"] not in known]
    finally:
        db.close()
    tools = crew.discover()
    quotas = collect_quotas(home, tools)
    return dict(
        jobs=jobs,
        tools=tools,
        quotas=quotas,
        policy=policy,
        memories=memories,
        chat=dict(messages=messages, channels=channels),
        interactive=interactive,
        agents=dict(real=list(crew.REAL), mock=list(crew.MOCK)),
    )


def apply_action(home, payload):
    home = Path(home).resolve()
    if not isinstance(payload, dict):
        raise ValueError("Expected JSON object")
    act = payload.get("action")
    db = crew.connect(home)
    try:
        crew.budget.migrate(db)
        crew.memory.migrate(db)
        crew.chat.migrate(db)
        if act == "cdp_login":
            target = str(payload.get("target") or "")
            if target not in crew.cdp.TARGETS:
                raise ValueError("Unsupported CDP login target")
            return crew.cdp.open_login_window(
                target, crew.cdp.default_profile_dir(target)
            )
        if act == "chat_post":
            return crew.chat.post(
                db,
                payload.get("text", ""),
                sender=payload.get("sender") or "supervisor",
                channel=payload.get("channel") or "general",
                recipient=payload.get("to") or "",
                task_id=payload.get("task") or "",
                reply_to=payload.get("reply_to"),
            )
        if act == "memory_add":
            return crew.memory.add(
                db,
                payload.get("content", ""),
                kind=payload.get("kind") or "fact",
                topic=payload.get("topic") or "",
                source_job=payload.get("source_job") or "",
                pinned=bool(payload.get("pinned")),
            )
        if act == "memory_update":
            mid = payload.get("id")
            if type(mid) is not int:
                raise ValueError("Invalid memory ID")
            return crew.memory.update(
                db,
                mid,
                pinned=payload.get("pinned"),
                archived=payload.get("archived"),
            )
        if act in ("answer", "approve", "reject", "reassign", "cancel"):
            tid = str(payload.get("id") or "")
            db.execute("BEGIN IMMEDIATE")
            try:
                if act == "answer":
                    ref = payload.get("ref")
                    if type(ref) is not int:
                        raise ValueError("Missing question seq")
                    res = crew.control(
                        db,
                        home,
                        NS(
                            command="answer",
                            id=tid,
                            ref=ref,
                            text=str(payload.get("text") or ""),
                        ),
                    )
                elif act == "approve":
                    res = crew.control(
                        db,
                        home,
                        NS(
                            command="approve",
                            id=tid,
                            hash=str(payload.get("hash") or ""),
                            text=str(payload.get("text") or ""),
                        ),
                    )
                elif act == "reject":
                    res = crew.control(
                        db,
                        home,
                        NS(
                            command="reject",
                            id=tid,
                            text=str(payload.get("text") or ""),
                        ),
                    )
                elif act == "reassign":
                    ag = str(payload.get("agent") or "")
                    crew.require(
                        ag in crew.REAL + crew.MOCK, "Unsupported target agent"
                    )
                    res = crew.control(
                        db,
                        home,
                        NS(
                            command="reassign",
                            id=tid,
                            agent=ag,
                            peer=None,
                            note=str(payload.get("note") or ""),
                        ),
                    )
                else:
                    res = crew.control(db, home, NS(command="cancel", id=tid))
                db.commit()
                return res
            except BaseException:
                if db.in_transaction:
                    db.rollback()
                raise
        raise ValueError("Unsupported dashboard action (live process launch forbidden)")
    finally:
        db.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--home", required=True, type=Path)
    p.add_argument("--managed", action="store_true")
    p.add_argument("--preview", type=Path)
    p.add_argument("--watch-file", type=Path)
    a = p.parse_args()
    home = a.home.resolve()
    html = Path(__file__).with_name("monitor.html").read_text(encoding="utf8")
    if a.managed:
        state_path = home / "dashboard.json"
        stop = home / "dashboard.stop"
        token = json.loads((home / "dashboard-settings.json").read_text())["token"]

        def beat(port):
            if stop.exists():
                state_path.unlink(missing_ok=True)
                raise SystemExit
            publish(state_path, dict(port=port, heartbeat=time.time()))

        for port in range(17890, 17901):
            try:
                listener = ThreadingHTTPServer(
                    ("127.0.0.1", port), BaseHTTPRequestHandler
                )
                break
            except OSError:
                continue
        else:
            listener = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
        try:
            listener.socket.settimeout(1.5)
            with socket.create_connection(listener.server_address, timeout=1):
                listener.get_request()[0].close()
            listener.socket.settimeout(None)
        except OSError:
            listener.server_close()
            a.watch_file = home / "dashboard.html"
    if a.watch_file:
        path = a.watch_file.resolve()
        if path.suffix.lower() != ".html" or (
            path.exists()
            and not path.read_bytes().startswith(b"<!-- AgentCrew live -->")
        ):
            p.error("Choose a dedicated new .html path")
        print(path, flush=True)
        state_js = path.with_name(path.stem + "-state.js")
        last_raw = None
        try:
            while True:
                raw = crew.dump(snapshot(home, interactive=False)).replace(
                    "<", r"\u003c"
                )
                if raw != last_raw:
                    last_raw = raw
                    page = "<!-- AgentCrew live -->" + html.replace(
                        "/*live*/0", "1"
                    ).replace("/*snapshot*/null", raw)
                    tmp = path.with_name(
                        path.name + "." + secrets.token_hex(6) + ".tmp"
                    )
                    try:
                        tmp.write_text(page, encoding="utf8")
                        tmp.replace(path)
                    finally:
                        tmp.unlink(missing_ok=True)
                    js_body = f"window.__ac_push&&window.__ac_push({raw});"
                    js_tmp = state_js.with_name(
                        state_js.name + "." + secrets.token_hex(6) + ".tmp"
                    )
                    try:
                        js_tmp.write_text(js_body, encoding="utf8")
                        js_tmp.replace(state_js)
                    finally:
                        js_tmp.unlink(missing_ok=True)
                if a.managed:
                    beat(0)
                time.sleep(3)
        except KeyboardInterrupt:
            return
    if a.preview:
        data = snapshot(home, interactive=False)
        a.preview.write_text(
            html.replace("/*snapshot*/null", crew.dump(data).replace("<", r"\u003c")),
            encoding="utf8",
        )
        return
    route = "/" + (token if a.managed else secrets.token_urlsafe(24)) + "/"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send_json(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path not in (
                route,
                route + "state",
            ):
                self.send_error(404)
                return
            try:
                page = self.path == route
                if page:
                    body = html.encode("utf-8")
                else:
                    body = json.dumps(
                        snapshot(home, interactive=True), ensure_ascii=False
                    ).encode("utf-8")
            except (sqlite3.Error, OSError, ValueError, TypeError):
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header(
                "Content-Type",
                ("text/html" if page else "application/json") + "; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if (
                self.headers.get("Host") != host
                or self.path != route + "action"
                or self.headers.get("X-AgentCrew-Action") != "1"
            ):
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length") or "0")
                if not 1 <= length <= 16384:
                    raise ValueError("Invalid request length")
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                result = apply_action(home, payload)
                self._send_json(
                    200,
                    {"ok": True, "result": result, "snapshot": snapshot(home, True)},
                )
            except (ValueError, sqlite3.Error, OSError) as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})

    if a.managed:
        with listener:
            host = f"127.0.0.1:{listener.server_port}"
            listener.RequestHandlerClass = Handler
            threading.Thread(target=listener.serve_forever, daemon=True).start()
            while True:
                beat(listener.server_port)
                time.sleep(1)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        print("http://" + host + route, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
