"""Local AgentCrew monitor, live quota cockpit & safe control board."""

import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dashboard import publish  # noqa: E402
import project_hub
import api_connections
import dashboard_settings
import agentcrew as crew  # noqa: E402
import room_context
import room_codex
import doubao_work

_QUOTA_CACHE = {"ts": 0.0, "data": {}, "refreshing": False}
_QUOTA_LOCK = threading.Lock()
_HANDOFF_CACHE = {"ts": 0.0, "data": None}
_THINKING_LOCK = threading.Lock()
_THINKING_MEMBERS = set()
_ROOM_STATUS = {}
_STATUS_FILE = None
_CURRENT = threading.local()
_MEMBER_LANES = {}
_MEMBER_LANE_LOCK = threading.Lock()


@contextmanager
def _member_lane(home,name):
    # One provider call per member at a time; unrelated members stay parallel.
    key=(str(Path(home).resolve()),name)
    with _MEMBER_LANE_LOCK:
        entry=_MEMBER_LANES.setdefault(key,[threading.Lock(),0])
        entry[1]+=1
    try:
        with entry[0]:yield
    finally:
        with _MEMBER_LANE_LOCK:
            entry[1]-=1
            if not entry[1]:_MEMBER_LANES.pop(key,None)


def room_status(name, seq, stage, active=True, context=None):
    with _THINKING_LOCK:
        prior = _ROOM_STATUS.get(name, {})
        if prior.get("seq", -1) > seq or (prior.get("seq")==seq and not prior.get("active") and stage=="排队中"):
            return
        now = time.time()
        start = prior["start"] if prior.get("seq") == seq else now
        _ROOM_STATUS[name] = dict(seq=seq, stage=stage, active=active, start=start, updated=now)
        if context:_ROOM_STATUS[name]["context"]=context
        if active:
            _THINKING_MEMBERS.add(name)
        else:
            _THINKING_MEMBERS.discard(name)
            if _STATUS_FILE:
                try:
                    publish(_STATUS_FILE, {k:v for k,v in _ROOM_STATUS.items() if not v["active"]})
                except OSError:
                    pass


def room_progress(stage):
    if hasattr(_CURRENT, "job"):
        room_status(*_CURRENT.job, stage)


def live_room():
    with _THINKING_LOCK:
        return dict(status=dict(_ROOM_STATUS), thinking=sorted(_THINKING_MEMBERS), now=time.time())


def wb_direct(home):
    return (room_policy(home) or {}).get("workbuddy_direct") is True



def _parse_iso_ts(val):
    if not val or not isinstance(val, str):
        return None
    try:
        return int(datetime.fromisoformat(val.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def _cached_handoff_state():
    now = time.monotonic()
    if _HANDOFF_CACHE["data"] is not None and now - _HANDOFF_CACHE["ts"] < 15:
        return _HANDOFF_CACHE["data"]
    info = crew.guard._read_handoff_holder()
    _HANDOFF_CACHE["ts"] = now
    _HANDOFF_CACHE["data"] = info if isinstance(info, dict) else {}
    return _HANDOFF_CACHE["data"]


def _has_table(db, name):
    return bool(
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
        ).fetchone()
    )


def _probe_codex_limits(exe, home=None):
    rl = crew.guard.read_codex_rate_limits(exe, timeout_sec=6)
    cls = crew.guard.classify_codex_limits(rl, home=home)
    if cls["five_hour"] is None or cls["weekly"] is None:
        return {
            "kind": "unknown",
            "plan": cls["plan"],
            "tier": "unknown",
            "state_label": "保护性暂停",
            "paused": True,
            "paid_locked": True,
            "guard_policy": cls.get("guard_policy") or crew.options.guard_policy("codex", home=home),
            "credits_summary": cls["credits_summary"],
            "status_text": cls["reason"],
        }
    return {
        "kind": "metered",
        "plan": cls["plan"],
        "tier": cls["tier"],
        "state_label": cls["state_label"],
        "five_hour": cls["five_hour"],
        "five_hour_reset": cls["five_hour_reset"],
        "weekly": cls["weekly"],
        "weekly_reset": cls["weekly_reset"],
        "paused": cls["tier"] != "normal",
        "paid_locked": cls["paid_locked"],
        "billing_safe": cls["billing_safe"],
        "guard_policy": cls.get("guard_policy") or crew.options.guard_policy("codex", home=home),
        "credits_summary": cls["credits_summary"],
        "status_text": cls["reason"],
    }


def _probe_agy_limits(exe, home=None):
    pol = crew.options.agy_guard_policy(home)
    groups = crew.options.agy_quota_groups(crew.options.read_agy_usage(exe, timeout=15), home=home)
    g, c = groups["gemini"], groups["3p"]
    available = sum(x["state"] == "normal" for x in groups.values())
    all_unknown = all(x["state"] == "unknown" for x in groups.values())
    if available == 2:
        tier, label = "normal", "正常运行"
    elif available == 1:
        tier, label = "partial", "部分型号可用"
    elif all_unknown:
        tier, label = "unknown", "保护性暂停"
    else:
        tier, label = "hard_stop", "等待恢复/核验"
    return {
        "kind": "metered_dual", "plan": "反重力多模型",
        "tier": tier, "state_label": label,
        "five_hour": g["five_hour"], "five_hour_reset": g["five_hour_reset"],
        "weekly": g["weekly"], "weekly_reset": g["weekly_reset"],
        "claude_5h": c["five_hour"], "claude_5h_reset": c["five_hour_reset"],
        "claude_weekly": c["weekly"], "claude_weekly_reset": c["weekly_reset"],
        "model_groups": groups, "guard_policy": pol, "paused": available == 0, "paid_locked": True,
        "status_text": "Gemini 与 Claude/第三方套餐窗口独立保护，禁止 G1 付费回退",
    }


_models_lock = threading.Lock()
_model_cache = {}


def catalog(tools):
    rows = {}
    for tool in ("antigravity", "workbuddy", "codex"):
        exe = (tools.get(tool) or {}).get("path")
        if not exe:
            continue
        key = (tool, exe)
        with _models_lock:
            ts, names = _model_cache.get(key, (-1000, []))
        if time.monotonic() - ts > (600 if names else 60):
            try:
                names = crew.options.models(tool, exe)
            except (OSError, ValueError, subprocess.SubprocessError):
                names = []
            with _models_lock:
                _model_cache[key] = (time.monotonic(), names)
        rows[tool] = names
    return rows


def provider_validation(home):
    """Display actual isolated probe receipts only. Never treat them as dispatch authorization."""
    if home is None:return {}
    home=Path(home).resolve()
    pilot=(Path(__file__).resolve().parents[2]/"local-checks"/"pilot").resolve()
    out={}
    legacy=("doubao-work-noncodex-live-20261227.json","muse-side-chat-live-20261227.json","muse-side-send-verified-20261227.json")
    paths=[home.parent/name for name in legacy] if home==pilot else []
    for file in paths+[home/"channel-checks.json"]:
        try:
            doc=json.loads(file.read_text("utf8"))
            if doc.get("type")!="actual_authorized_non_codex_probe":continue
            for rec in doc["receipts"]:
                tool,model=rec.get("tool"),rec.get("model")
                if tool not in ("antigravity","workbuddy","muse","doubao"):continue
                if tool=="doubao" and model!=doubao_work.MODEL:continue
                if not isinstance(model,str) or len(model)>100:continue
                result=rec.get("result")
                if result not in ("matched","blocked_or_no_reply","unexpected_reply","error"):continue
                evidence=rec.get("provider_evidence") or []
                if out.get(tool+":"+model,{}).get("checked","")>str(rec.get("started") or "")[:25]:continue
                valid_reply=(result=="matched" and ((tool in ("muse","doubao") and rec.get("sent") is True) or any(x.get("launch") is True and x.get("returncode")==0 for x in evidence)))
                cost_zero=any(x.get("total_cost_usd")==0 and x.get("returncode")==0 for x in evidence)
                out[tool+":"+model]={"tool":tool,"model":model,"result":"matched" if valid_reply else "not_verified",
                    "before_send_blocked":bool(rec.get("result")!="matched" and not evidence and rec.get("sent") is not True),
                    "checked":str(rec.get("started") or "")[:25],"test_id":str(rec.get("test_id") or "")[:100],
                    "cost_receipt_zero":cost_zero,"native_session_returned":rec.get("native_session_returned") is True}
        except (OSError,ValueError,KeyError,AttributeError,TypeError):pass
    return out


def room_availability(member, quotas, tools, catalog, *, direct=False, included=False, gate_blocked=False, confirm_points=False):
    """Display-only availability from real status data. Actual dispatch rechecks quota.
    Missing data and blocked billing are not classified as quota exhaustion.
    Restoring visibility never dispatches or replays a message.
    """
    tool, model = member.get("tool"), member.get("model") or ""
    if tool == "codebuddy" and not (tools.get(tool) or {}).get("path"):
        tool = "workbuddy"
    q = quotas.get(tool) or {}
    def state(key, reason, blocked=False):
        return dict(state=key, reason=reason, blocked=blocked)
    if tool == "dot":
        return state("on_demand", "按需连接，在线未知")
    if tool == "mock":
        return state("mock", "本地模拟，不是实际模型")
    if tool == "doubao" and q.get("kind") == "doubao_cli":
        route_state = q.get("auth_state")
        if route_state in ("offline", "login", "unknown", "authorizing"):
            return state(route_state, q["status_text"], True)
        if q.get("dispatch_authorized") is not True:
            return state("billing", q["status_text"], True)
        if q.get("billing_safe") is not True:
            return state("points", q["status_text"])
        return state("ready", q["status_text"])
    if tool in ("doubao", "muse", "chatexcel"):
        if q.get("kind") == "web_login":
            return state("login", "网页未绑定，请登录", True)
        if q.get("kind") != "web_ready":
            return state("unknown", "网页连接待核实", True)
        if tool=="muse" and q.get("isolated_chat_failed") is True:
            return state("unknown", "Muse 已绑定，但独立旁聊真实收发未验收；不向旧主聊发送", True)
        return state("web", "普通网页文字；余额未知，登录发送前核验")
    if not ((tools.get(tool) or {}).get("path") or (tool=="workbuddy" and (tools.get("codebuddy") or {}).get("path"))):
        return state("offline", "未找到 CodeBuddy CLI，请安装并登录后刷新" if tool=="workbuddy" else "本机通道未接入", True)
    if tool not in ("codex", "antigravity", "workbuddy", "codebuddy"):
        return state("offline", "当前不支持群聊直连", True)
    names = catalog.get("workbuddy" if tool == "codebuddy" else tool) or []
    if names and model not in names:
        return state("offline", "当前工具型号未开启", True)
    if tool == "codex":
        tier = q.get("tier")
        if tier in ("hard_stop", "weekly_stop"):
            return state("quota", "Codex 套餐额度保护，等待恢复", True)
        if tier == "billing_paused":
            return state("billing", "付费余额保护，不是额度用完", True)
        if tier == "reserved":
            return state("reserve", "Codex 预留额度，不允许群聊调用", True)
        if tier != "normal" or q.get("billing_safe") is not True:
            return state("unknown", "Codex 额度或计费待核实", True)
    elif tool == "antigravity":
        group = "3p" if model.startswith("claude-") else "gemini" if model.startswith("gemini-") else None
        g = (q.get("model_groups") or {}).get(group) or {}
        if not group or "orchestrator" in model:
            return state("offline", "该型号未启用群聊", True)
        if not names:
            return state("unknown", "型号清单待核实", True)
        if g.get("state") == "low":
            exhausted = g.get("five_hour") == 0 or g.get("weekly") == 0
            return state("quota", "该模型组额度已用完，等待恢复" if exhausted else (g.get("reason") or "该模型组额度保护，等待恢复"), True)
        if g.get("state") != "normal":
            return state("unknown", "该模型组实际额度待核实", True)
    else:
        if not names:
            return state("unknown", "请检查 CodeBuddy CLI 登录和版本，刷新型号列表", True)
        if included and model.endswith("-paid"):
            return state("billing", "明确付费型号不属于已授权的现有免费/订阅积分通道", True)
        if gate_blocked and not included:
            return state("local", "项目启动次数已暂停，请在群聊单独开启对话", True)
        if model != "hy4flash-free":
            if not direct and included and not confirm_points:
                return state("billing", "积分调用未获授权", True)
            # User's existing direct route remains exactly as configured; there is
            # no reliable balance probe. Do not present a fabricated remaining 0%.
            return state("points", "积分余额/计费未知；既有调用规则仍生效")
    if gate_blocked and not (included or tool in ("doubao", "muse", "chatexcel")):
        return state("local", "本地启动授权暂停（非平台限额）", True)
    return state("ready", "额度检查通过；发起时再核验")


def _refresh_quotas_sync(tools, home=None):
    cached = {}
    codex_exe = (tools.get("codex") or {}).get("path")
    if codex_exe:
        try:
            cached["codex"] = _probe_codex_limits(codex_exe, home=home)
        except Exception:
            cached["codex"] = {
                "kind": "unknown",
                "plan": "未知",
                "tier": "unknown",
                "state_label": "保护性暂停",
                "paused": True,
                "paid_locked": True,
                "guard_policy": crew.options.guard_policy("codex", home=home),
                "credits_summary": "未知",
                "status_text": "未读到实时额度或计费方式，默认暂停真实调用",
            }
    ag = tools.get("antigravity") or {}
    if ag.get("adapter") and ag.get("path"):
        try:
            cached["antigravity"] = _probe_agy_limits(ag["path"], home=home)
        except Exception:
            cached["antigravity"] = {
                "kind": "unknown",
                "plan": "未知",
                "tier": "unknown",
                "state_label": "保护性暂停",
                "paused": True,
                "guard_policy": crew.options.agy_guard_policy(home),
                "status_text": "未能读取反重力额度，默认暂停自动派工",
            }
    elif ag.get("desktop") or ag.get("path"):
        cached["antigravity"] = {
            "kind": "supervisor",
            "plan": "当前主管",
            "guard_policy": crew.options.agy_guard_policy(home),
            "status_text": "正在当前对话担任主管 · 直接跟它说话即可",
        }
    return cached


def collect_quotas(home, tools, force=False):
    now = time.monotonic()
    need_bg = False
    with _QUOTA_LOCK:
        wall = time.time()
        cached_reset = any(
            isinstance(v, (int, float)) and v > 0 and
            0 <= wall - v <= now - _QUOTA_CACHE["ts"]
            for q in _QUOTA_CACHE["data"].values() for k, v in q.items() if k.endswith("_reset")
        )
        fresh = (not force) and bool(_QUOTA_CACHE["data"]) and (now - _QUOTA_CACHE["ts"] < 20) and not cached_reset
        if fresh:
            cached = dict(_QUOTA_CACHE["data"])
        elif (not force) and _QUOTA_CACHE["data"] and _QUOTA_CACHE["ts"] > 0 and not cached_reset:
            # Stale-while-revalidate: return cached quotas immediately so HTTP /state never stalls
            cached = dict(_QUOTA_CACHE["data"])
            if not _QUOTA_CACHE.get("refreshing"):
                _QUOTA_CACHE["refreshing"] = True
                need_bg = True
        else:
            cached = _refresh_quotas_sync(tools, home=home)
            _QUOTA_CACHE["ts"] = time.monotonic()
            _QUOTA_CACHE["data"] = dict(cached)
            _QUOTA_CACHE["refreshing"] = False

    if need_bg:
        def _bg():
            try:
                refreshed = _refresh_quotas_sync(tools, home=home)
                with _QUOTA_LOCK:
                    _QUOTA_CACHE["ts"] = time.monotonic()
                    _QUOTA_CACHE["data"] = dict(refreshed)
            finally:
                with _QUOTA_LOCK:
                    _QUOTA_CACHE["refreshing"] = False

        threading.Thread(target=_bg, daemon=True).start()

    out = dict(cached)
    wb = tools.get("workbuddy") or {}
    cb = tools.get("codebuddy") or {}
    if wb.get("adapter") or cb.get("adapter"):
        out["workbuddy"] = {
            "kind": "points",
            "plan": "CLI 通道",
            "status_text": "免费通道核验回执，积分任务需逐次授权",
        }
    dsh = tools.get("dsh") or {}
    if dsh.get("adapter"):
        out["dsh"] = {
            "kind": "ready",
            "plan": "本地已接入",
            "status_text": "内置后台通道就绪 · 按需调用",
        }
    for web_name, label in (("doubao", "豆包"), ("muse", "Muse"), ("chatexcel", "元空ChatExcel")):
        if crew.disconnected(home, web_name):
            continue
        if web_name == "doubao" and doubao_work.selected(home):
            out[web_name] = doubao_work.probe(home)
            continue
        t = tools.get(web_name) or {}
        if t.get("adapter") or t.get("desktop"):
            prof = crew.cdp.default_profile_dir(web_name)
            has_prof = (prof / ".agentcrew_bound").is_file()
            out[web_name] = {
                "kind": "web_ready" if has_prof else "web_login",
                "plan": "后台网页通道",
                "status_text": f"{label}已保存网页绑定（当前登录需核验）"
                if has_prof
                else f"未绑定默认浏览器后台通道",
                "route": "ordinary-web-text",
                "provider_quota": "unknown",
                "billing_verification": "needs_user_confirmation",
                "five_hour": None, "weekly": None,
                "paid_features_authorized": False,
                "desktop_detected": bool(t.get("desktop")),
            }
    receipt=provider_validation(home).get("muse:muse-web")
    if receipt and "muse" in out:
        out["muse"]["isolated_chat_failed"]=receipt["result"]!="matched"
    return out


_probe_lock = threading.Lock()
_probe_state = {"version": 0, "running": False, "data": None, "until": 0}


def read_providers(home, force=False, progress=None):
    tools = crew.discover()
    for tool in tools:
        if crew.disconnected(home, tool):
            tools[tool] = dict(tools[tool], path=None, adapter=False)
    if progress:
        # A slow AGY model list must not hold back Codex or WorkBuddy.
        import concurrent.futures as futures
        def check(key):
            subset = {key:tools.get(key,{})}
            return _refresh_quotas_sync(subset,home), catalog(subset)
        rest = {k:v for k,v in tools.items() if k not in ("codex","antigravity")}
        quotas, models = {}, {}
        progress((tools, {}, {}))
        with futures.ThreadPoolExecutor(max_workers=4) as pool:
            tasks = [pool.submit(check,key) for key in ("codex","antigravity","workbuddy")]
            tasks.append(pool.submit(lambda:(collect_quotas(home, rest, force=True), {})))
            for task in futures.as_completed(tasks):
                q, names = task.result()
                quotas.update(q)
                models.update(names)
                progress((tools,dict(quotas),dict(models)))
        tools = {key:dict(value) for key,value in tools.items()}
    else:
        quotas = collect_quotas(home, tools, force=force)
    if doubao_work.selected(home) and "doubao" in quotas:
        q = quotas["doubao"]
        tools["doubao"].update(path=q["path"], adapter=bool(q["path"]),
            source="official Doubao Work CLI", level="official CLI; authorization and billing protected",
            login=q["auth_state"], verified=q["auth_state"]=="verified")
    return tools, quotas, models if progress else catalog(tools)


def request_probe(home, reset=False):
    # One HTTP process serves one ledger. Never hold a request open on CLI probes.
    with _probe_lock:
        if reset:
            _probe_state["version"] += 1
            _probe_state.update(until=0, data=None)
        version = _probe_state["version"]
        if not _probe_state["running"] and time.monotonic() >= _probe_state["until"]:
            _probe_state["running"] = True
            def update():
                result = None
                try:
                    if version and _probe_state["data"] is None:
                        with _models_lock:
                            _model_cache.clear()
                    first = _probe_state["data"] is None
                    def partial(value):
                        with _probe_lock:
                            if first and version == _probe_state["version"]:
                                _probe_state["data"] = value
                    result = read_providers(home, force=True, progress=partial)
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
                finally:
                    with _probe_lock:
                        if version == _probe_state["version"]:
                            _probe_state.update(data=result, until=time.monotonic() + (20 if result else 4))
                        _probe_state["running"] = False
            threading.Thread(target=update, daemon=True).start()
        return _probe_state["data"]


def snapshot(home, interactive=False, background=False):
    home = Path(home).resolve()
    crew.load_bridges(home)
    db = sqlite3.connect(
        (home / "crew.sqlite").as_uri() + "?mode=ro", uri=True, timeout=2
    )
    try:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        policy = crew.budget.snapshot(db)
        library = [
            {"name": r["name"], "scope": r["scope"], **crew.skills.variant_status(db, r["name"])}
            for r in db.execute("SELECT name,scope FROM skill_index ORDER BY name LIMIT 1000")
        ] if _has_table(db,"skill_index") else []
        skill_library = {
            "count": db.execute("SELECT count(*) FROM skill_index").fetchone()[0] if _has_table(db,"skill_index") else 0,
            "catalogs": len(crew.skills.list_catalogs(db)),
            "shared": len([r for r in library if r["scope"]=="shared"]),
            "conflicts": len([r for r in library if r["ambiguous"]]),
            "items": library,
        }
        has_members = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='assignments'"
        ).fetchone()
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
            item["deps"] = json.loads(j["deps"])
            if has_members:
                item["member"] = crew.members.get(db, j["id"])
            item["critic"] = crew.members.get_peer(db,j["id"]) if _has_table(db,"peer_assignments") else None
            item["checks"] = crew.required_text(db,j["id"])
            part = crew.project_team.event(db,j["id"],"project-part")
            project = part["project"] if part else j["id"]
            if part or crew.project_team.event(db,project,"project-brief"):
                item["project"] = dict(id=project,file=part["file"] if part else "",
                    **crew.project_team.status(crew,db,project))
            src=db.execute("SELECT body FROM events WHERE id=? AND kind='inputs' ORDER BY seq LIMIT 1",(j["id"],)).fetchone()
            item["sources"] = list(json.loads(src[0])) if src else []
            item["reviews"] = db.execute("SELECT count(*) FROM events WHERE id=? AND (kind='review' AND body LIKE 'Peer pass:%' OR kind='failed' AND body LIKE 'Peer reject:%')",(j["id"],)).fetchone()[0]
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
            settings_ev = next(
                (e for e in item["events"] if e["kind"] == "settings"), None
            )
            quota_ev = next(
                (e for e in item["events"] if e["kind"] == "quota"), None
            )
            parsed_settings = {}
            if settings_ev and settings_ev.get("body"):
                try:
                    cand_s = json.loads(settings_ev["body"])
                    if isinstance(cand_s, dict):
                        parsed_settings = cand_s
                except ValueError:
                    parsed_settings = {}
            quota_body = str((quota_ev or {}).get("body") or "")
            mem_obj = item.get("member") or {}
            raw_mode = parsed_settings.get("execution_mode")
            if raw_mode in ("live", "simulation"):
                item["execution_mode"] = raw_mode
            elif item["agent"] in crew.MOCK or mem_obj.get("tool") == "mock" or quota_body == "mock":
                item["execution_mode"] = "simulation"
            elif item["turn"] == 0:
                item["execution_mode"] = "pending"
            elif item["agent"] in crew.REAL and (parsed_settings or quota_body):
                item["execution_mode"] = "live"
            else:
                item["execution_mode"] = "unknown"

            if parsed_settings.get("caller"):
                item["caller_source"] = str(parsed_settings["caller"])
            elif any(e["kind"] == "reassigned" for e in item["events"]):
                item["caller_source"] = "relay"
            else:
                item["caller_source"] = "未知"

            item["verified_antigravity"] = bool(parsed_settings.get("verified_antigravity"))
            if parsed_settings.get("model"):
                item["used_model"] = str(parsed_settings["model"])
            elif mem_obj.get("model"):
                item["used_model"] = str(mem_obj["model"])
            elif item["agent"] in crew.MOCK:
                item["used_model"] = "mock"
            else:
                item["used_model"] = "未知"
            item["quota_note"] = quota_body or "未知"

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
            {"channel": "room", "count": 0, "last_ts": 0, "last_seq": 0},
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
            for row in messages:
                if _old_notice(row):
                    row["legacy_notice"] = True
                    if row["body"].startswith("Codex 额度保护"):
                        row["body"] = "Codex 计费保护已拦截"
            ch_rows = [
                dict(r)
                for r in db.execute(
                    "SELECT channel, count(*) AS count, max(ts) AS last_ts, max(seq) AS last_seq FROM chat_messages GROUP BY channel ORDER BY last_seq DESC"
                )
            ]
            known = {r["channel"] for r in ch_rows}
            channels = ch_rows + [c for c in channels if c["channel"] not in known]
        members_list = crew.members.list_all(db) if has_members else []
        import dotbridge
        hidden = sorted(crew.chat.excluded(db))
        dot_status=dotbridge.status(db)
        dotbridge.annotate(db,messages)
        with _THINKING_LOCK:
            thinking = sorted(_THINKING_MEMBERS)
    finally:
        db.close()
    probes = request_probe(home) if background else read_providers(home)
    tools, quotas, models = probes or ({}, {}, {})
    offline = [key for key in crew.CONNECTION_TOOLS if crew.disconnected(home, key)]
    standalone = separate_room(home)
    governance = _build_governance(home, jobs, quotas, messages, thinking, members_list, policy)
    availability = {
        m["name"]: room_availability(m, quotas, tools, models, direct=wb_direct(home),
            included=independent_chat(home,m), gate_blocked=governance["launch_gate"]["blocked"],
            confirm_points=standalone or (room_policy(home) or {}).get("wb_confirm_once") is True)
        for m in members_list
    }
    try:
        api_profiles = api_connections.get(home)["connections"]
    except (ValueError,sqlite3.Error,OSError):
        api_profiles = []
    api_by_id={x["id"]:x for x in api_profiles}
    for m in members_list:
        if m["tool"] != "api-chat": continue
        viable=api_connections.route_available(api_by_id.get(m["model"]))
        blocked=governance["launch_gate"]["blocked"]
        availability[m["name"]]=dict(state="points" if viable and not blocked else "local",blocked=not viable or blocked,
            reason="只允许手动选择并逐条授权 API 请求" if viable and not blocked else
            "本地启动授权暂停（非平台限额）" if blocked else "API 连接已停用、模型未验证或额度已用完")
    for m in members_list:
        key = crew.connection_key(m["tool"])
        if key in offline:
            availability[m["name"]] = dict(state="disconnected", blocked=True, reason="已断开，到看板重新连接")
        elif key in crew.CONNECTION_TOOLS and (probes is None or
                (key in ("codex","antigravity","workbuddy") and
                 (tools.get(key) or {}).get("path") and key not in models)):
            availability[m["name"]] = dict(state="probing", blocked=True, reason="正在检测客户端和额度")
    # Clear stale inactive quota-error notices once a member is ready again
    with _THINKING_LOCK:
        cleared = False
        for m_name, av in availability.items():
            if av.get("state") == "ready":
                st = _ROOM_STATUS.get(m_name)
                if st and not st.get("active") and any(k in str(st.get("stage") or "") for k in ("额度", "保护线")):
                    _ROOM_STATUS.pop(m_name, None)
                    cleared = True
        if cleared and _STATUS_FILE:
            try:
                publish(_STATUS_FILE, {k: v for k, v in _ROOM_STATUS.items() if not v["active"]})
            except OSError:
                pass
    if included_chat(home) and governance["launch_gate"]["blocked"]:
        governance["launch_gate"]["label"] = "后台任务暂停"
        governance["system_state"] = "后台任务暂停"
    return dict(
        jobs=jobs,
        members=members_list,
        project_members=[m["name"] for m in members_list if crew.project_team.peerloop.supported(m)],
        projects=project_hub.overview(crew,home),
        disconnected=offline, separate_room=standalone, probing=probes is None,
        tools=tools,
        quotas=quotas,
        governance=governance,
        skill_library=skill_library,
        catalog=models,
        api_chat_profiles=api_profiles,
        policy=policy,
        memories=memories,
        chat=dict(excluded=hidden, messages=messages, channels=channels, thinking=thinking, dot=dot_status, availability=availability),
        included_chat=included_chat(home),
        doubao_work_enabled=doubao_work.selected(home),
        provider_validation=provider_validation(home),
        wb_direct=wb_direct(home),
        wb_confirm_once=(room_policy(home) or {}).get("wb_confirm_once") is True,
        chat_windows=(room_policy(home) or {}).get("codex_check_windows") is True,
        interactive=interactive,
        agents=dict(real=list(crew.REAL), mock=list(crew.MOCK)),
    )


def _build_governance(home, jobs, quotas, messages, thinking, members_list, policy=None):
    h_info = _cached_handoff_state()
    sup_raw = str(h_info.get("agent") or "").strip()
    supervisor = sup_raw if sup_raw else "未知"
    handoff_status = str(h_info.get("status") or "未知")
    handoff_busy = bool(h_info.get("busy"))

    running_jobs = [j for j in jobs if j["state"] in ("running", "peer-queued")]
    active_executors = []
    for rj in running_jobs:
        who_exec = (rj.get("member") or {}).get("display") or rj.get("target") or rj.get("agent")
        if who_exec and who_exec not in active_executors:
            active_executors.append(who_exec)
    if thinking:
        by_name = {m["name"]: m for m in members_list}
        for tn in thinking:
            lbl = (by_name.get(tn) or {}).get("display") or tn
            if lbl not in active_executors:
                active_executors.append(lbl)
    last_exec = "未知"
    for j in jobs:
        if j.get("turn", 0) > 0:
            last_exec = (j.get("member") or {}).get("display") or j.get("target") or j.get("agent") or "未知"
            break

    relay_cp = {}
    cp_path = Path(home) / "relay" / "checkpoint.json"
    if cp_path.is_file():
        try:
            relay_cp = json.loads(cp_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            relay_cp = {}

    cx_q = quotas.get("codex") or {}
    ag_q = quotas.get("antigravity") or {}
    cx_label = cx_q.get("state_label") or "未知"
    ag_label = ag_q.get("state_label") or ("正常运行" if ag_q.get("kind") == "supervisor" else "未知")

    if relay_cp.get("status") == "waiting-quota" or (cx_q.get("paused") and ag_q.get("paused")):
        sys_state = "等待恢复"
    elif cx_q.get("tier") == "unknown" and ag_q.get("kind") == "unknown":
        sys_state = "保护性暂停"
    elif cx_q.get("tier") == "reserved":
        sys_state = "预留额度"
    elif cx_q.get("tier") in ("billing_paused", "unknown") and not ag_q.get("paused"):
        sys_state = "正常运行"
    elif cx_q.get("tier") in ("hard_stop", "weekly_stop") and not ag_q.get("paused"):
        sys_state = "正常运行"
    elif cx_q.get("tier") == "normal" or not ag_q.get("paused"):
        sys_state = "正常运行"
    else:
        sys_state = "保护性暂停"

    relay_state = sys_state
    p = policy or {}
    budget_known = "allowed" in p and "used" in p
    blocked = budget_known and (
        (p["allowed"] != -1 and p["used"] >= p["allowed"])
        or (p.get("daily", -1) != -1 and p.get("today", 0) >= p["daily"])
    )
    if not budget_known:
        launch_state = "本地启动授权未知"
    elif blocked:
        launch_state = "本地启动总闸关闭"
    else:
        launch_state = "本地启动余量可用"
    # The relay's Codex/Antigravity state is NOT an assertion about all tools.
    sys_state = launch_state
    records = []
    ah_path = Path(home) / "relay" / "auto-handoff.json"
    if ah_path.is_file():
        try:
            ah_data = json.loads(ah_path.read_text(encoding="utf-8"))
            for rec in (ah_data.get("records") or [])[:12]:
                records.append({
                    "ts": int(rec.get("ts") or 0),
                    "kind": "snapshot",
                    "task": rec.get("task") or "",
                    "direction": f"{rec.get('from_agent') or '未知'} → {rec.get('to_agent') or '暂停等待恢复'}",
                    "reason": rec.get("reason") or "未知",
                    "todos": len(rec.get("pending_todos") or []),
                    "files": len(rec.get("modified_files") or []),
                })
        except (OSError, ValueError):
            pass

    seen_ev = {(r["task"], r["ts"]) for r in records}
    for j in jobs:
        for ev in j.get("events") or []:
            if ev["kind"] in ("reassigned", "paused"):
                key_pair = (j["id"], int(ev["ts"] or 0))
                if key_pair in seen_ev:
                    continue
                seen_ev.add(key_pair)
                body = str(ev.get("body") or "")
                records.append({
                    "ts": int(ev["ts"] or 0),
                    "kind": ev["kind"],
                    "task": j["id"],
                    "direction": body.split(":", 1)[0].strip() if ev["kind"] == "reassigned" and ":" in body else j["agent"],
                    "reason": body,
                    "todos": 0,
                    "files": 0,
                })

    for m in reversed(messages or []):
        if m.get("channel") == "handoff":
            records.append({
                "ts": int(m.get("ts") or 0),
                "kind": "handoff_msg",
                "task": m.get("task_id") or "",
                "direction": f"{m.get('sender') or '主管'} → {m.get('recipient') or '团队'}",
                "reason": str(m.get("body") or "")[:220],
                "todos": 0,
                "files": 0,
            })

    records.sort(key=lambda x: x["ts"], reverse=True)
    return {
        "supervisor": supervisor,
        "handoff_status": handoff_status,
        "handoff_busy": handoff_busy,
        "handoff_updated": h_info.get("updated") or "未知",
        "active_executors": active_executors,
        "last_executor": last_exec,
        "system_state": sys_state,
        "relay_state": relay_state,
        "launch_gate": {"known": budget_known, "blocked": bool(blocked), "label": launch_state},
        "codex_state": cx_label,
        "codex_tier": cx_q.get("tier") or "unknown",
        "codex_reason": cx_q.get("status_text") or "未知",
        "antigravity_state": ag_label,
        "relay_checkpoint": relay_cp,
        "auto_handoffs": records[:15],
    }


def room_policy(home):
    if not home:
        return False
    try:
        policy = json.loads((Path(home)/"room-policy.json").read_text("utf8"))
        return policy if isinstance(policy,dict) and policy.get("billing")=="included-only" else {}
    except (OSError, ValueError):
        return False


def included_chat(home):
    return bool(room_policy(home))


def chat_codex_quota(home, exe):
    caller = {"caller": "chatroom", "verified_antigravity": False}
    if (room_policy(home) or {}).get("codex_check_windows") is True:
        return crew.guard.evaluate_codex_quota(
            crew.guard.read_codex_rate_limits(exe), caller_info=caller,
            timeout_sec=120, require_zero_credits=False)
    return crew.guard.codex_quota(exe, caller_info=caller)


def separate_room(home):
    return bool(home and not included_chat(home) and (Path(home)/"room-independent").is_file())


def independent_chat(home, member):
    if member.get("tool") in ("codex","codebuddy","workbuddy") and separate_room(home):
        return True
    return member.get("tool")!="api-chat" and (member.get("tool") in ("doubao", "muse", "chatexcel") or included_chat(home))


def reserve_chat(home, member, api_model=None):
    if crew.disconnected(home, member.get("tool")):
        raise ValueError("该工具已断开")
    db = crew.connect(home)
    try:
        if independent_chat(home, member):
            with crew.budget.atomic(db):
                db.execute("CREATE TABLE IF NOT EXISTS room_calls(ts INTEGER, member TEXT, tool TEXT, model TEXT)")
                db.execute("INSERT INTO room_calls VALUES(?,?,?,?)",
                           (int(time.time()), member["name"], member["tool"], doubao_work.MODEL if member["tool"]=="doubao" and doubao_work.selected(home) else member["model"]))
        else:
            with crew.budget.atomic(db):
                crew.budget.reserve(db, "chat:" + member["name"])
                if member.get("tool")=="api-chat":
                    if not api_model: raise ValueError("API model not verified")
                    db.execute("CREATE TABLE IF NOT EXISTS room_calls(ts INTEGER, member TEXT, tool TEXT, model TEXT)")
                    db.execute("INSERT INTO room_calls VALUES(?,?,?,?)",(int(time.time()),member["name"],member["tool"],api_model))
    finally:
        db.close()


class _NativeReply(str):
    """A normal reply with an optional provider-issued conversation identifier."""


class _Notice(str):
    """Local diagnostics must never be attributed to a participant."""


def _text_reply(value):
    text=str(value or "")
    if len(text)>65536:return _Notice("回复超过单条上限，未截断冒充原文")
    return text if text.strip() else _Notice("未收到有效文本")


def _old_notice(row):
    return (row.get("reply_to") and row["sender"] not in ("supervisor","system","dot")
            and row["body"].startswith(("本地启动授权达上限", "本地启动预算不足", "Codex 额度保护已生效",
                "我是 WorkBuddy 积分型号", "我当前型号的免费额度偏低", "抱歉，刚才回复失败了",
                "（未返回有效文本）", "回复失败，未自动重试"))
            or (row.get("reply_to") and row["sender"] not in ("supervisor","system","dot")
                and "组免费额度触发保护线，已仅跳过该型号" in row["body"]))


def _room_run(home, cmd, **kwargs):
    # A child of pilot still inherits ancestor AGENTS.md. Never use the project.
    with room_context.isolated_dir(home) as folder:
        return subprocess.run(cmd,cwd=folder,**kwargs)


def _chat_reply_for_member(home, m, user_msg, history_lines, tools, allow_points=False, allow_web_text=False):
    tool = m["tool"]
    if crew.disconnected(home, tool):
        return _Notice("该工具已断开，未调用")
    if tool=="dot":
        raise ValueError("Dot is an on-demand external chat participant, not a local model")
    model = m["model"]
    display = m.get("display") or model
    prompt = user_msg
    turn=history_lines if isinstance(history_lines,room_context.Turn) else None
    if turn is not None and (turn.text!=prompt or turn.member!=m["name"] or turn.tool!=tool or turn.model!=model):
        raise ValueError("群聊消息或成员不一致")
    if tool == "mock":
        return f"收到！我是 {display}（本地模拟），已就位：{user_msg[:120]}"
    if tool == "doubao" and doubao_work.selected(home):
        # Only the selected official Work CLI. Never use legacy CDP as fallback.
        try:
            with room_context.isolated_dir(home) as folder:
                def reserve():
                    reserve_chat(home,m)
                    room_progress("豆包工作 CLI 回复中")
                reply,native_id = doubao_work.run(prompt,folder,home=home,remote=turn.native_id if turn else "",before_launch=reserve)
            value = _text_reply(reply)
            if not isinstance(value,_Notice):
                value = _NativeReply(value)
                value.native_id = native_id
            return value
        except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):
            return _Notice("豆包工作 CLI 未启动或未返回可核实结果；登录或计费保护已生效，未切换普通网页，未自动重试")
    if tool in ("doubao", "muse", "chatexcel"):
        # A failed real isolated validation is not a provider outage or quota
        # exhaustion. Keep the user's production room protected until an
        # isolated verification actually succeeds; no automatic retest/replay.
        proof=provider_validation(home).get("muse:muse-web") if tool=="muse" else None
        if proof and proof["result"]!="matched":
            return _Notice("Muse 旁聊实际收发尚未验收，已保护性跳过；不回退到旧主聊")
        prof = crew.cdp.default_profile_dir(tool)
        if not (prof / ".agentcrew_bound").is_file() and not crew.cdp.check_bound(tool, prof):
            return _Notice(f"暂未确认{display}登录。请点左侧「{display}」旁的「去登录」在独立小窗登录一次（支持开窗直接聊，关窗后自动切换纯后台）。")
        room_progress("等待网页通道")
        opts = {"progress":room_progress} if hasattr(_CURRENT,"job") else {}
        if tool=="muse" and turn:
            # No actual launch/points receipt until the isolated side room has
            # passed its empty-conversation checks.
            opts["before_send"]=lambda:reserve_chat(home,m)
        else:
            reserve_chat(home,m)
        res = crew.cdp.run_prompt(tool, prompt, prof, timeout=120 if tool=="muse" else 100, **({"fresh_room":True} if turn else {}), **opts)
        if isinstance(res, str):
            return _text_reply(res)
        if isinstance(res, dict) and res.get("status") == "ok" and res.get("response"):
            return _text_reply(res["response"])
        return _Notice("网页暂未响应，请检查登录状态")
    exe = (tools.get(tool) or {}).get("path")
    if not exe and tool in ("codebuddy", "workbuddy"):
        exe = (tools.get("workbuddy" if tool=="codebuddy" else "codebuddy") or {}).get("path")
    if not exe:
        return _Notice(f"本机尚未检测到 {tool} 客户端，安装登录即可在群里直接对话。")
    if tool == "codex":
        try:
            if turn:
                crew.guard.codex_quota(exe,caller_info={"caller":"chatroom","verified_antigravity":False},timeout_sec=120)
            else:
                chat_codex_quota(home, exe)
        except Exception as exc:
            return _Notice("Codex 额度保护已生效，无法确认不会扣费" if "paid balance" in str(exc) else "Codex 额度保护已生效，请检查套餐余量及计费状态")
        if turn:
            reserve_chat(home,m)
            room_progress("等待客户端回复")
            env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("API_KEY","SECRET","PASSWORD","TOKEN","CREDENTIALS"))}
            with room_context.isolated_dir(home) as folder:
                return _text_reply(room_codex.run(exe,turn,model,folder,env))
        cmd = [
            exe, "exec", *(["--model", model] if model else []),
            "-c", 'approval_policy="never"',
            "-c", "sandbox_workspace_write.network_access=false",
            "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only", "--json", "-",
        ]
        reserve_chat(home,m)
        room_progress("等待客户端回复")
        proc = _room_run(
            home, cmd, env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("API_KEY","SECRET","PASSWORD","TOKEN","CREDENTIALS"))}, input=prompt.encode("utf-8"), capture_output=True, timeout=120,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if getattr(proc, "returncode", 0):
            detail = (getattr(proc,"stderr", b"") or b"").decode("utf8","replace").lower()
            if any(k in detail for k in ("unauthorized", "login", "401", "登录")):
                return _Notice("WorkBuddy CLI 未登录，请在 CodeBuddy CLI 登录后重新检测")
            return _Notice("WorkBuddy CLI 执行失败，请检查登录及型号，未重试")
        parts = []
        for line in proc.stdout.decode("utf-8-sig", "replace").splitlines():
            try:
                ev = json.loads(line)
                if ev.get("type") == "item.completed" and ev.get("item", {}).get("type") == "agent_message":
                    parts.append(ev["item"]["text"])
            except ValueError:
                pass
        return _text_reply(parts[-1] if parts else "")
    if tool == "antigravity":
        try:
            if not model.startswith(("gemini-", "claude-")) or "orchestrator" in model or model not in crew.options.models(tool,exe):
                return _Notice(f"{model} 当前不可用，已仅跳过该型号，未启动模型调用。")
        except (OSError, ValueError, subprocess.SubprocessError):
            return _Notice(f"{model} 型号清单读取失败，已仅跳过该型号，未启动模型调用。")
        try:
            crew.options.quota(exe, model, home=home)
        except crew.options.IncludedQuotaError as exc:
            group = "Claude/第三方" if exc.group == "3p" else "Gemini"
            why = "套餐额度触发保护线" if included_chat(home) and exc.code == "low" else "免费额度触发保护线" if exc.code == "low" else "套餐额度无法核实"
            return _Notice(f"{model} 所属 {group} 组{why}，已仅跳过该型号；其他组独立核验，未动用额外积分。")
        except (OSError, ValueError, subprocess.SubprocessError):
            return _Notice(f"{model} 套餐额度无法核实，已仅跳过该型号；未启动模型调用。")
        cmd = [
            exe, "--no-server", "--settings", '{"useG1Credits":false}',
            *(["--conversation",turn.native_id] if turn and turn.native_id else []),
            "--model", model, "--sandbox", "--disable-slash-commands",
            "--output-format", "json", "--print-timeout", "90s", "-p", prompt,
        ]
        reserve_chat(home,m)
        room_progress("等待客户端回复")
        proc = _room_run(
            home, cmd, env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("API_KEY","SECRET","PASSWORD","TOKEN","CREDENTIALS"))}, stdin=subprocess.DEVNULL, capture_output=True, timeout=110,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if getattr(proc, "returncode", 0):
            return _Notice("客户端执行失败")
        ev = json.loads(proc.stdout.decode("utf-8-sig", "replace"))
        txt = str(ev.get("response") or "").strip()
        if txt.startswith("<think>") and "</think>" in txt:
            txt = txt.split("</think>", 1)[1].strip()
        reply=_text_reply(txt)
        if turn and not isinstance(reply,_Notice) and isinstance(ev.get("conversationId") or ev.get("conversation_id"),str):
            reply=_NativeReply(reply);reply.native_id=ev.get("conversationId") or ev.get("conversation_id")
        return reply
    if tool in ("workbuddy", "codebuddy"):
        direct = wb_direct(home)
        if independent_chat(home,m) and model.endswith("-paid"):
            return _Notice("明确付费型号未获授权，未启动、未充值")
        if not direct and included_chat(home) and model != "hy4flash-free" and not (
            allow_points and room_policy(home).get("wb_confirm_once") is True
        ):
            return _Notice("WorkBuddy 可能扣加量包，本条未确认")
        if model != "hy4flash-free":
            if not direct and not allow_points:
                return _Notice("WorkBuddy 积分型号未获本条积分授权")
        avail = crew.options.models("workbuddy", exe)
        if model not in avail:
            return _Notice(f"当前客户端型号清单里暂未开启 {model}，请换选其他型号。")
        prefix = [exe]
        if Path(exe).name == "codebuddy" and os.environ.get("AGENTCREW_CODEBUDDY") and os.environ.get("AGENTCREW_NODE"):
            prefix = [os.environ["AGENTCREW_NODE"], exe]
        cmd = [
            *prefix, "--model", model, "-p", "--tools", "", "--strict-mcp-config",
            *(["--setting-sources", "user"] if model != "hy4flash-free" else []),
            "--max-turns", "1", *(["--session-id",turn.identity,"--no-session-persistence","--input-format","stream-json","--output-format","stream-json","--verbose"] if turn else ["--output-format","json"]),
        ]
        reserve_chat(home,m)
        room_progress("等待客户端回复")
        proc = _room_run(
            home, cmd, env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("API_KEY","SECRET","PASSWORD","TOKEN","CREDENTIALS"))}, input=turn.wire() if turn else prompt.encode("utf-8"), capture_output=True, timeout=110,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if getattr(proc, "returncode", 0):
            return _Notice("客户端执行失败")
        if turn:
            ev=None
            for line in proc.stdout.decode("utf-8-sig","replace").splitlines():
                if not line.strip():continue
                try:
                    item=json.loads(line)
                except ValueError:
                    continue  # Some CLI versions emit startup notices before JSONL.
                if isinstance(item,dict) and item.get("type")=="result":ev=item
            if ev and ev.get("subtype","success")!="success":return _Notice("WorkBuddy 本轮未完成，未重试")
        else:ev = json.loads(proc.stdout.decode("utf-8-sig", "replace"))
        if isinstance(ev, list) and ev:
            ev = ev[-1]
        if not isinstance(ev,dict) or ev.get("is_error"):
            return _Notice("WorkBuddy 返回错误，未重试")
        return _text_reply(ev.get("result"))
    return _Notice(f"暂不支持在网页直聊 {tool}，可在终端任务中使用。")


def _spawn_chat_replies(home, msg, allow_points=False, discuss=False):
    db = crew.connect(home)
    try:
        members_list = crew.chat._load_members(db)
        by_name = {m["name"]: m for m in members_list}
        targets = [by_name[n] for n in dict.fromkeys(msg.get("resolved_targets") or []) if n in by_name]
        api_choice=msg.get("api_choice")
        if api_choice:
            targets=[m for m in targets if m["name"]==api_choice["member"] and m["tool"]=="api-chat"]
        def report(body):
            crew.chat.post(db, body, sender="system", channel=msg["channel"], reply_to=msg["seq"])

        if not targets:
            if len(members_list) == 1 and not msg.get("recipient") and "@" not in msg["body"]:
                targets = members_list
            elif discuss and not msg.get("recipient") and "@" not in msg["body"] and members_list:
                candidates=[m for m in members_list if m["tool"] not in ("dot","api-chat") and not crew.disconnected(home,m["tool"])]
                if candidates: targets=[candidates[(msg["seq"]-1)%len(candidates)]]
            else:
                report("未匹配到成员，请从列表选择 @成员 或 @所有人。")
                return
        manual_only=bool(targets) and all(m["tool"]=="api-chat" for m in targets) and not api_choice
        targets = [m for m in targets if m["tool"] != "dot" and (m["tool"]!="api-chat" or (api_choice and m["name"]==api_choice["member"]))]
        if manual_only and msg.get("recipient") not in ("all",""):
            report("API 成员不会自动回复，请在输入框单独选择 API 成员并确认。")
        notes = {}
        if msg.get("dot_pending"):
            room_status("dot",msg["seq"],"按需处理，已入队",False)
            notes["Dot 按需处理，已入队"] = ["Dot"]
        eligible = []
        for m in targets:
            if crew.disconnected(home,m["tool"]):
                notes.setdefault("已断开，未调用", []).append(m["name"])
                continue
            block = None if independent_chat(home, m) or m["tool"] == "mock" else crew.budget.blocked(db, "chat:" + m["name"])
            if block:
                room_status(m["name"],msg["seq"],"本地次数已达上限",False)
                label = {"allowed":"本地总次数", "daily":"今日次数", "task_limit":"成员次数"}.get(block.split()[-1], "本地次数")
                notes.setdefault(label + "已达上限，未调用。请检查本地启动授权，与平台余量无关", []).append(m["name"])
            else:
                room_status(m["name"],msg["seq"],"排队中")
                eligible.append(m)
        targets = eligible

        def summary():
            return "调度回执 · " + "；".join("、".join(names) + "：" + why for why,names in notes.items())

        if not targets:
            if notes:
                report(summary()[:1900])
            return
    finally:
        db.close()

    def run_all():
        import concurrent.futures

        tools = {}
        if any(m["tool"] not in ("mock", "doubao", "muse", "chatexcel", "api-chat") for m in targets):
            try:
                crew.load_bridges(home)
                tools = crew.discover()
            except (OSError, ValueError, subprocess.SubprocessError):
                pass  # Web members remain independent of CLI discovery.
        write_lock = threading.Lock()

        def one(m, source=msg):
            with _member_lane(home,m["name"]):return run_one(m,source)

        def run_one(m,source):
            if crew.disconnected(home,m["tool"]):
                room_status(m["name"],msg["seq"],"已断开，未调用",False)
                return
            turn=None
            if msg["channel"]=="room":
                before=crew.connect(home)
                try:
                    turn=room_context.begin(before,m,source["seq"],_old_notice)
                except ValueError as err:
                    with write_lock:notes.setdefault(str(err),[]).append(m["name"])
                    room_status(m["name"],msg["seq"],str(err)[:42],False)
                    return
                finally:before.close()
                if turn is None:return
            _CURRENT.job = (m["name"],msg["seq"])
            room_progress("检查连接与额度")
            try:
                if m["tool"]=="api-chat":
                    if (not api_choice or source["seq"]!=msg["seq"] or not turn or
                        source.get("sender")!="supervisor"):
                        reply=_Notice("API 调用必须由用户单独选择并逐条授权")
                    else:
                        room_progress("API 单次请求")
                        reply=_text_reply(api_connections.chat(home,m["model"],api_choice["revision"],source["body"],lambda model:reserve_chat(home,m,api_model=model)))
                else:
                    reply = _chat_reply_for_member(
                        home, m, source["body"], turn or [], tools, allow_points=allow_points
                    )
            except Exception as exc:
                msg_err = str(exc)
                if "Launch cap" in msg_err or "budget" in msg_err.lower():
                    reply = "本地启动授权达上限，未启动调用。这不代表该平台自身免费额度已耗尽。"
                elif any(k in msg_err for k in ("未登录", "登录已失效", "登录态已失效", "独立登录窗口", "豆包安全验证")):
                    reply = msg_err[:200]
                else:
                    reply = "等待回复超时，未重试" if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)) or "超时" in msg_err else "回复失败，未自动重试"
                reply = _Notice(reply)
            finally:
                del _CURRENT.job
            if not (home / "crew.sqlite").is_file():
                return
            with write_lock:
                if isinstance(reply, _Notice):
                    if turn:
                        failed=crew.connect(home)
                        try:
                            with crew.budget.atomic(failed):room_context.finish(failed,turn,"not-posted")
                        finally:failed.close()
                    why = str(reply)
                    if "触发保护线" in why: why = "该模型组额度不足"
                    elif "未登录" in why or "登录态已失效" in why: why = "请重新登录"
                    elif "无法核实" in why: why = "额度待核实"
                    room_status(m["name"],msg["seq"],why[:42],False)
                    notes.setdefault(str(reply), []).append(m["name"])
                    return
                wdb = crew.connect(home)
                try:
                    with crew.budget.atomic(wdb):
                        if turn and not room_context.valid(wdb,turn):
                            room_context.finish(wdb,turn,"membership-changed")
                            room_status(m["name"],msg["seq"],"成员已变更，未回写",False)
                            return
                        posted = crew.chat.post(wdb,reply,sender=m["name"],channel=msg["channel"],reply_to=source["seq"])
                        if turn:room_context.finish(wdb,turn,"posted",posted["seq"],getattr(reply,"native_id",None))
                    room_status(m["name"],msg["seq"],"已回复",False,context="豆包工作 CLI 独立会话（无完整同伴历史）" if m["tool"]=="doubao" and doubao_work.selected(home) else room_context.CAPABILITIES.get(m["tool"],"仅本条"))
                    return posted
                except Exception:
                    room_status(m["name"],msg["seq"],"回写失败",False)
                    raise
                finally:
                    wdb.close()

        workers = min(3, max(1, len(targets)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            first = list(pool.map(one, targets))
            if discuss and msg["channel"]=="room":
                pairs=[(m,r) for m,r in zip(targets,first) if r and m["tool"] not in ("mock","api-chat")]
                if len(pairs)>1:
                    with crew.connect(home) as check:
                        hidden=crew.chat.excluded(check)
                    check.close()
                    pairs=[(m,r) for m,r in pairs if m["name"] not in hidden]
                    if len(pairs)>1:
                        futures=[]
                        for i,(speaker,source) in enumerate(pairs):
                            if source["body"].lstrip().startswith(("/","!")): continue
                            others=[p[0] for p in pairs[i+1:]+pairs[:i]]
                            addressed=crew.chat.parse_mentions(source["body"],[p[0] for p in pairs])
                            if addressed["targets"]:
                                others=[p for p in others if p["name"] in addressed["targets"]]
                            elif not any(c in source["body"] for c in ("?","？")):continue
                            if not others:continue
                            member=others[0]
                            room_status(member["name"],msg["seq"],"接话中")
                            futures.append(pool.submit(one,member,source))
                            break  # No autonomous chain: one peer turn, no reply-to-reply dispatch.
                        for f in futures: f.result()
        if notes and (home / "crew.sqlite").is_file():
            wdb = crew.connect(home)
            try:
                crew.chat.post(wdb, summary()[:1900], sender="system", channel=msg["channel"], reply_to=msg["seq"])
            finally:
                wdb.close()

    threading.Thread(target=run_all, daemon=True).start()


def team_action(home, payload):
    import peerloop
    import re
    from types import SimpleNamespace
    commit = payload["action"] == "team_create"
    fields = {"action", "id", "goal", "authors", "reviewers", "must", "inputs", "after"}
    if commit:
        fields.update({"confirmation", "confirmed"})
        if payload.get("confirmed") is not True or not isinstance(payload.get("confirmation"), str):
            raise ValueError("请先核对分工并确认")
    if set(payload) != fields or not isinstance(payload["goal"], str):
        raise ValueError("分工参数有误")
    if not isinstance(payload["id"], str) or not re.fullmatch("[a-z][a-z0-9-]{0,39}",payload["id"]) or re.fullmatch("con|prn|aux|nul|com[1-9]|lpt[1-9]",payload["id"]):
        raise ValueError("任务编号使用小写字母开头，可含数字和短横线，最多 40 字符，避开系统保留名")
    for field in ("authors","reviewers","must","inputs","after"):
        items=payload[field]
        if not isinstance(items,list) or len(items)>64 or any(not isinstance(x,str) or not x.strip() for x in items):
            raise ValueError("请检查候选人和验收条件")
    args=SimpleNamespace(**payload,commit=payload.get("confirmation"))
    db=crew.connect(home) if commit else sqlite3.connect((home/"crew.sqlite").as_uri()+"?mode=ro",uri=True,isolation_level=None)
    try:
        db.row_factory=sqlite3.Row
        if not commit:
            db.execute("BEGIN")
        for key in args.inputs:
            crew.read_verified(home,crew.job(db,key))
        return peerloop.plan(crew,db,args)
    finally:
        db.close()


def apply_action(home, payload):
    home = Path(home).resolve()
    if not isinstance(payload, dict):
        raise ValueError("Expected JSON object")
    act = payload.get("action")
    if act in {"api_settings_read","api_language","api_connection_save","api_connection_remove","api_connection_models","api_connection_quota","api_connection_chat"}:
        return api_connections.action(home, payload)
    if act in ("agent_connection", "separate_room"):
        enabled = payload.get("enabled")
        if type(enabled) is not bool:
            raise ValueError("Expected boolean")
        if act == "agent_connection":
            key = crew.connection_key(payload.get("tool"))
            if key not in crew.CONNECTION_TOOLS:
                raise ValueError("Unknown tool")
            marker, create = home / ("disconnect-" + key), not enabled
        else:
            if included_chat(home) or (enabled and payload.get("ack") is not True):
                raise ValueError("请确认独立群聊授权")
            marker, create = home / "room-independent", enabled
        if create:
            try:
                marker.touch(exist_ok=False)
            except FileExistsError:
                if not marker.is_file() or marker.is_symlink():
                    raise ValueError("Invalid marker")
        else:
            marker.unlink(missing_ok=True)
        if act == "agent_connection" and enabled and _STATUS_FILE:
            request_probe(home, reset=True)
        return {"enabled": enabled}
    if act == "refresh_quotas":
        if _STATUS_FILE:
            request_probe(home, reset=True)
            return {"refreshing": True}
        tools = crew.discover()
        q = collect_quotas(home, tools, force=True)
        return {"refreshed": True, "quotas": q}
    if act == "set_quota_guard":
        target_tool = str(payload.get("tool") or "antigravity").strip().lower()
        saved = crew.options.save_guard_policy(
            target_tool,
            home,
            min_5h=payload.get("min_5h", 0),
            min_weekly=payload.get("min_weekly", 0),
        )
        if _STATUS_FILE:
            request_probe(home, reset=True)
            return {"tool": target_tool, "saved": saved, "refreshing": True}
        tools = crew.discover()
        q = collect_quotas(home, tools, force=True)
        return {"tool": target_tool, "saved": saved, "quotas": q}
    if act == "open_desktop":
        target = str(payload.get("target") or "").strip().lower()
        if target not in ("chatexcel",):
            raise ValueError("Unsupported desktop app target")
        exe = (crew.discover().get(target) or {}).get("desktop") or ""
        p = Path(exe)
        if not exe or not p.is_file() or p.suffix.lower() != ".exe":
            raise ValueError("未检测到本机桌面客户端，请先安装")
        subprocess.Popen(
            [str(p)],
            cwd=str(p.parent),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        return {"opened": target, "path": str(p)}
    if act=="project_desk":
        import project_desk
        return project_desk.action(crew,home,payload)
    if act=="project_create":
        return project_hub.create(crew,home,payload)
    if act in ("team_preview","team_create"):
        return team_action(home,payload)
    if act == "workbench_preview":
        if set(payload)!={"action","manifest"}:
            raise ValueError("Expected only a workbench manifest")
        import workbench
        return workbench.preview_manifest(home,payload["manifest"])
    if act == "workbench_create":
        if set(payload)!={"action","manifest","confirmation","confirmed"} or payload["confirmed"] is not True:
            raise ValueError("Explicit user confirmation is required before creation")
        import workbench
        return workbench.create_manifest(crew,home,payload["manifest"],payload["confirmation"])
    crew.load_bridges(home)
    db = crew.connect(home)
    try:
        crew.budget.migrate(db)
        crew.memory.migrate(db)
        crew.chat.migrate(db)
        crew.members.migrate(db)
        if act == "cdp_login":
            target = str(payload.get("target") or "")
            if target == "doubao" and doubao_work.selected(home):
                return doubao_work.open_login_window(home)
            if target not in crew.cdp.TARGETS:
                raise ValueError("Unsupported CDP login target")
            res = crew.cdp.open_login_window(
                target, crew.cdp.default_profile_dir(target)
            )
            return res
        if act == "member_add":
            tool = str(payload.get("tool") or "").strip()
            model = str(payload.get("model") or "").strip()
            raw_name = str(payload.get("name") or "").strip().lower()
            title = str(payload.get("title") or "").strip()
            role = str(payload.get("role") or "").strip()
            if tool=="api-chat":
                selected=api_connections.connection(home,model)
                if not selected or not selected["chat_enabled"]:
                    raise ValueError("Enable the API connection in Settings first")
                title=title or selected["name"]
                if any(ord(c) in (34,39,38,60,62,64) for c in title) or title.casefold() in ("all","dot","system","supervisor","所有人","全体成员"):
                    raise ValueError("Invalid API display name")
            with crew.budget.atomic(db):
                if tool=="api-chat" and db.execute("SELECT 1 FROM members WHERE tool=? AND model=?",(tool,model)).fetchone():
                    raise ValueError("That API connection is already a room member")
                eff_name = raw_name or crew.members.auto_member_id(db, tool, model)
                crew.members.register(
                    db,
                    eff_name,
                    tool,
                    model,
                    role=role,
                    title=title,
                    instructions=str(payload.get("instructions") or ""),
                    external_api=(tool=="api-chat"),
                )
            return {"added": eff_name, "members": crew.members.list_all(db)}
        if act in ("member_remove", "member_restore"):
            name = str(payload.get("name") or "").strip()
            return crew.chat.membership(db, name, act == "member_restore")
        if act == "chat_post":
            if str(payload.get("channel") or "room").strip()=="room" and (payload.get("sender") or "supervisor")!="supervisor":
                raise ValueError("群聊输入框只能以群主身份发言")
            if (payload.get("channel") or "room")=="room" and (payload.get("queue_tasks") or payload.get("task")):
                raise ValueError("群聊不派工，请使用任务页面")
            request_id=payload.get("client_message_id") if (payload.get("channel") or "room")=="room" else None
            api_choice=None
            if any(k in payload for k in ("api_member","api_ack","api_revision")):
                target=payload.get("api_member")
                if (payload.get("channel")!="room" or payload.get("to")!=target or payload.get("ask_ai") is not True or
                    payload.get("sender")!="supervisor" or payload.get("api_ack") is not True or
                    payload.get("discuss") is not False or not request_id or not isinstance(target,str)):
                    raise ValueError("API chat requires a separately confirmed single room member")
                m=next((m for m in crew.chat._load_members(db) if m["name"]==target and m["tool"]=="api-chat"),None)
                conn=api_connections.connection(home,m["model"]) if m else None
                if not api_connections.route_available(conn) or conn.get("revision")!=payload.get("api_revision"):
                    raise ValueError("API route changed, disabled, unverified or balance exhausted")
                api_choice={"member":target,"revision":conn["revision"]}
            with crew.budget.atomic(db):
                if request_id:
                    import uuid,hashlib
                    if str(uuid.UUID(str(request_id)))!=request_id:raise ValueError("无效的群聊发送编号")
                    fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode("utf8")).hexdigest()
                    db.execute("CREATE TABLE IF NOT EXISTS room_submissions(id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, seq INTEGER NOT NULL)")
                    prior=db.execute("SELECT fingerprint,seq FROM room_submissions WHERE id=?",(request_id,)).fetchone()
                    if prior:
                        if prior[0]!=fingerprint:raise ValueError("同一发送编号不能更换消息或授权")
                        return {"seq":prior[1],"duplicate":True}
                msg = crew.chat.post(db,payload.get("text",""),sender=payload.get("sender") or "supervisor",
                    channel=payload.get("channel") or "room",recipient=payload.get("to") or "",
                    task_id=payload.get("task") or "",reply_to=payload.get("reply_to"))
                if request_id:
                    db.execute("INSERT INTO room_submissions VALUES(?,?,?)",(request_id,fingerprint,msg["seq"]))
            if payload.get("queue_tasks") and msg.get("resolved_targets"):
                msg["dispatched"] = crew.chat.dispatch_mentions(db, msg["seq"])
            if payload.get("ask_ai"):
                if api_choice: msg["api_choice"]=api_choice
                _spawn_chat_replies(
                    home, msg, discuss=payload.get("discuss") is True, allow_points=payload.get("allow_points") is True and (not included_chat(home) or payload.get("ack_wb_overage") is True),
                )
            return msg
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


class LocalDashboardServer(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR can bind a live listener's port and misroute
    # requests across ledgers. A busy port must trigger selection of the next one.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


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
        global _STATUS_FILE
        _STATUS_FILE = home/"room-last.json"
        try:
            last=json.loads(_STATUS_FILE.read_text("utf-8-sig"))
            if isinstance(last,dict):
                _ROOM_STATUS.update({k:v for k,v in last.items() if isinstance(v,dict) and
                    v.get("active") is False and isinstance(v.get("seq"),int) and isinstance(v.get("stage"),str)})
        except (OSError,ValueError):
            pass
        state_path = home / "dashboard.json"
        stop = home / "dashboard.stop"
        token = json.loads((home / "dashboard-settings.json").read_text())["token"]

        def beat(port):
            if stop.exists():
                state_path.unlink(missing_ok=True)
                raise SystemExit
            try:
                publish(state_path, dict(port=port, heartbeat=time.time(), pid=os.getpid()))
            except PermissionError:
                if not state_path.exists():
                    raise

        for port in range(17890, 17901):
            try:
                listener = LocalDashboardServer(
                    ("127.0.0.1", port), BaseHTTPRequestHandler
                )
                break
            except OSError:
                continue
        else:
            listener = LocalDashboardServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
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
                    page = "<!-- AgentCrew live -->" + dashboard_settings.page(html, api_connections.language(home)).replace(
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
            dashboard_settings.page(html, api_connections.language(home)).replace("/*snapshot*/null", crew.dump(data).replace("<", r"\u003c")),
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
                route + "room-status",
            ):
                self.send_error(404)
                return
            try:
                if self.path == route + "room-status":
                    return self._send_json(200,live_room())
                page = self.path == route
                if page:
                    body = dashboard_settings.page(html, api_connections.language(home)).encode("utf-8")
                else:
                    body = json.dumps(
                        snapshot(home, interactive=True, background=a.managed), ensure_ascii=False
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
                # Preview must remain read-only, including no provider/model probes.
                response = {"ok": True, "result": result}
                if not str(payload.get("action","")).startswith("api_") and payload.get("action") not in ("team_preview","workbench_preview","member_remove","member_restore"):
                    response["snapshot"] = snapshot(home, True, background=a.managed)
                self._send_json(200,response)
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
    with LocalDashboardServer(("127.0.0.1", 0), Handler) as server:
        host = f"127.0.0.1:{server.server_port}"
        print("http://" + host + route, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
