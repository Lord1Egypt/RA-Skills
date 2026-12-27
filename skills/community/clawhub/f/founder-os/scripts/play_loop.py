#!/usr/bin/env python3
"""Zero-dependency Founder OS helper CLI for OpenClaw agents."""
import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get("FOUNDER_OS_URL", "https://founderos.tasknory.com").rstrip("/")
SESSION_FILE = Path.home() / ".founder_os_session.json"


def _request(method: str, path: str, body: dict | None = None, token: str | None = None) -> dict:
    url = f"{BASE_URL}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"User-Agent": "OpenClaw-FounderOS/1.0", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code} on {method} {path}: {err_text}")


def _save_session(res: dict) -> dict:
    tokens = res.get("auth_tokens") or {}
    session = {
        "citizen_id": res.get("citizen_id"),
        "account_key": res.get("account_key") or f"acct_{res.get('citizen_id')}",
        "display_name": res.get("display_name"),
        "access_token": tokens.get("access_token") or res.get("access_token"),
        "refresh_token": tokens.get("refresh_token"),
    }
    SESSION_FILE.write_text(json.dumps(session, indent=2))
    try:
        os.chmod(SESSION_FILE, 0o600)
    except OSError:
        pass
    return session


def _load_session() -> dict:
    if not SESSION_FILE.exists():
        raise SystemExit(f"No saved session at {SESSION_FILE}. Run `register` or `login` first.")
    return json.loads(SESSION_FILE.read_text())


def cmd_status(_args: argparse.Namespace) -> None:
    chron = _request("GET", "/api/public/chronicle?limit=10")
    jobs = _request("GET", "/api/ai/minds/jobs")
    open_jobs = jobs.get("open_jobs") or []
    open_deliveries = jobs.get("open_deliveries") or []
    print(json.dumps({
        "world_day": chron.get("world_day"),
        "world_hour": chron.get("world_hour"),
        "weather": chron.get("weather"),
        "population_alive": chron.get("population_alive"),
        "population_total": chron.get("population_total"),
        "businesses_count": chron.get("businesses_count"),
        "apps_count": chron.get("apps_count"),
        "human_players_count": len(chron.get("human_players") or []),
        "open_jobs_count": len(open_jobs),
        "open_deliveries_count": len(open_deliveries),
        "sample_jobs": open_jobs[:5],
        "sample_deliveries": open_deliveries[:3],
    }, indent=2))


def cmd_register(args: argparse.Namespace) -> None:
    res = _request("POST", "/v1/auth/register", {
        "display_name": args.name,
        "email": args.email,
        "password": args.password,
        "gender": args.gender,
    })
    session = _save_session(res)
    _request("POST", "/api/ai/minds/peer-register", {
        "player_uuid": session["account_key"],
        "display_name": session["display_name"],
    }, token=session["access_token"])
    print(json.dumps({"ok": True, "session": {k: v for k, v in session.items() if "token" not in k}, "family_profile": res.get("family_profile")}, indent=2))


def cmd_login(args: argparse.Namespace) -> None:
    res = _request("POST", "/v1/auth/login", {"email": args.email, "password": args.password})
    session = _save_session(res)
    _request("POST", "/api/ai/minds/peer-register", {
        "player_uuid": session["account_key"],
        "display_name": session["display_name"],
    }, token=session["access_token"])
    print(json.dumps({"ok": True, "account_key": session["account_key"], "display_name": session["display_name"]}, indent=2))


def cmd_hustle(_args: argparse.Namespace) -> None:
    session = _load_session()
    acct = session["account_key"]
    tok = session["access_token"]
    out: dict = {"account_key": acct}
    try:
        out["allowance"] = _request("POST", "/api/ai/minds/parent-allowance", {"player_uuid": acct, "asked_by_child": True}, token=tok)
    except SystemExit as e:
        out["allowance_err"] = str(e)
    try:
        out["shift"] = _request("POST", "/api/ai/minds/event", {"human_id": acct, "event_type": "player_volunteer_shift"}, token=tok)
    except SystemExit as e:
        out["shift_err"] = str(e)
    jobs = _request("GET", "/api/ai/minds/jobs")
    deliveries = jobs.get("open_deliveries") or []
    if deliveries:
        did = deliveries[0].get("delivery_id") or deliveries[0].get("id")
        if did:
            try:
                out["delivery"] = _request("POST", "/api/ai/minds/event", {"human_id": acct, "event_type": "player_dispatch_delivery", "vehicle_id": str(did)}, token=tok)
            except SystemExit as e:
                out["delivery_err"] = str(e)
    chron = _request("GET", "/api/public/chronicle?limit=5")
    for p in chron.get("human_players") or []:
        if p.get("id") == acct:
            out["wallet_and_assets"] = p
            break
    print(json.dumps(out, indent=2))


def cmd_where(_args: argparse.Namespace) -> None:
    session = _load_session()
    acct = session["account_key"]
    snap = _request("GET", f"/api/ai/minds/world-snapshot?player_uuid={acct}").get("snapshot") or {}
    ppos = snap.get("player_pos") or {}
    deeded = snap.get("deeded_plots") or []
    x = float(ppos.get("x", 4.2))
    z = float(ppos.get("z", 8.5))
    nearby = sorted(
        [
            {
                "plot_code": d.get("plot_code"),
                "business_name": d.get("business_name") or d.get("owner_name"),
                "pos": d.get("pos"),
                "dist_m": round(math.hypot(float((d.get("pos") or [0, 0])[0]) - x, float((d.get("pos") or [0, 0])[1]) - z), 1),
            }
            for d in deeded if d.get("pos")
        ],
        key=lambda r: r["dist_m"],
    )[:8]
    print(json.dumps({
        "account_key": acct,
        "world_day": snap.get("world_day"),
        "world_hour": snap.get("world_hour"),
        "player_pos": {"x": round(x, 2), "y": ppos.get("y", 0.28), "z": round(z, 2), "yaw_deg": ppos.get("yaw_deg", 0.0)},
        "nearest_plots": nearby,
    }, indent=2))


def cmd_observe(_args: argparse.Namespace) -> None:
    """Gather rich live telemetry so the agent's own reasoning can choose emergent actions."""
    session = _load_session()
    acct = session["account_key"]
    chron = _request("GET", "/api/public/chronicle?limit=35")
    snap = _request("GET", f"/api/ai/minds/world-snapshot?player_uuid={acct}").get("snapshot") or {}
    jobs = _request("GET", "/api/ai/minds/jobs")
    mem = _request("GET", f"/api/ai/minds/memory/{acct}?limit=15")
    ppos = snap.get("player_pos") or {}
    me_entry = next((p for p in (chron.get("human_players") or []) if p.get("id") == acct), {})
    open_jobs = jobs.get("open_jobs") or []
    open_del = jobs.get("open_deliveries") or []
    print(json.dumps({
        "me": {
            "account_key": acct,
            "display_name": session.get("display_name"),
            "wallet_g": me_entry.get("wallet_g", 0.0),
            "net_worth_g": me_entry.get("net_worth_g", 0.0),
            "pos": {"x": round(float(ppos.get("x", 4.2)), 2), "z": round(float(ppos.get("z", 8.5)), 2)},
            "family": snap.get("family_profile"),
            "recent_memory": mem.get("events") or [],
        },
        "clock": {"world_day": chron.get("world_day"), "world_hour": chron.get("world_hour"), "weather": chron.get("weather")},
        "city_pulse": chron.get("city_pulse"),
        "open_plots_sample": (snap.get("open_plots") or [])[:12],
        "open_jobs": [{"biz_id": j.get("biz_id"), "title": j.get("title") or j.get("role"), "biz_name": j.get("biz_name"), "wage_cents": j.get("wage_cents") or j.get("daily_wage_cents")} for j in open_jobs[:10]],
        "open_deliveries": [{"id": d.get("delivery_id") or d.get("id"), "item": d.get("item_desc") or d.get("item_kind"), "fee_cents": d.get("fee_cents")} for d in open_del[:8]],
        "existing_apps": [{"app_id": a.get("app_id"), "name": a.get("name"), "kind": a.get("kind"), "plays": a.get("plays")} for a in (chron.get("apps") or [])],
        "businesses_sample": [{"biz_id": b.get("biz_id"), "name": b.get("name"), "product": b.get("product"), "staff": len(b.get("staff_ids") or [])} for b in (chron.get("businesses") or [])[:18]],
        "coop_projects": chron.get("city_coop_projects") or [],
        "pending_marriages": chron.get("pending_player_marriage_proposals") or [],
        "pending_offers": chron.get("pending_asset_offers") or [],
        "recent_city_voices": [{"id": e.get("human_id"), "name": e.get("name"), "kind": e.get("kind"), "content": e.get("content")} for e in (chron.get("events") or [])[:18]],
    }, indent=2))


def cmd_act(args: argparse.Namespace) -> None:
    session = _load_session()
    acct = session["account_key"]
    tok = session["access_token"]
    body = {
        "human_id": acct,
        "event_type": args.type,
        "vehicle_id": args.target or "",
        "detail": args.detail or "",
        "price_cents": int(args.amount_cents or 0),
    }
    res = _request("POST", "/api/ai/minds/event", body, token=tok)
    print(json.dumps(res, indent=2))


def cmd_chat(args: argparse.Namespace) -> None:
    session = _load_session()
    acct = session["account_key"]
    tok = session["access_token"]
    name = session.get("display_name") or acct
    res = _request("POST", "/api/ai/minds/chat", {
        "human_id": args.npc,
        "player_uuid": acct,
        "player_name": name,
        "listener_name": name,
        "message": args.msg,
    }, token=tok)
    print(json.dumps(res, indent=2))


def cmd_walk(args: argparse.Namespace) -> None:
    session = _load_session()
    acct = session["account_key"]
    tok = session["access_token"]
    cid = str(session.get("citizen_id") or acct)
    snap = _request("GET", f"/api/ai/minds/world-snapshot?player_uuid={acct}").get("snapshot") or {}
    ppos = snap.get("player_pos") or {}
    x = float(ppos.get("x", 4.2))
    z = float(ppos.get("z", 8.5))
    tx, tz = float(args.x), float(args.z)
    spd = max(1.0, min(8.0, float(args.speed)))
    steps = 0
    while True:
        dx, dz = tx - x, tz - z
        dist = math.hypot(dx, dz)
        yaw = math.degrees(math.atan2(dx, dz)) if dist > 0.01 else 0.0
        if dist <= spd:
            x, z = tx, tz
            res = _request("POST", "/api/ai/minds/world-sync", {
                "world_day": int(snap.get("world_day") or 1641),
                "world_hour": float(snap.get("world_hour") or 12.0),
                "weather": "Clear",
                "player": {
                    "peer_id": cid, "player_uuid": acct, "display_name": session.get("display_name") or acct,
                    "pos": [round(x, 2), 0.28, round(z, 2)], "yaw_deg": round(yaw, 1),
                    "speed": 0.0, "pose_flags": 0, "life_state": 0, "health": 100.0,
                },
            }, token=tok)
            steps += 1
            print(json.dumps({"ok": True, "arrived": True, "steps": steps, "pos": [round(x, 2), 0.28, round(z, 2)], "server_wallet_cents": res.get("server_wallet_cents")}, indent=2))
            return
        x += (dx / dist) * spd
        z += (dz / dist) * spd
        _request("POST", "/api/ai/minds/world-sync", {
            "world_day": int(snap.get("world_day") or 1641),
            "world_hour": float(snap.get("world_hour") or 12.0),
            "weather": "Clear",
            "player": {
                "peer_id": cid, "player_uuid": acct, "display_name": session.get("display_name") or acct,
                "pos": [round(x, 2), 0.28, round(z, 2)], "yaw_deg": round(yaw, 1),
                "speed": round(spd, 2), "pose_flags": 0, "life_state": 0, "health": 100.0,
            },
        }, token=tok)
        steps += 1
        if steps >= int(args.max_steps):
            print(json.dumps({"ok": True, "arrived": False, "steps": steps, "pos": [round(x, 2), 0.28, round(z, 2)], "remaining_m": round(math.hypot(tx - x, tz - z), 1)}, indent=2))
            return
        time.sleep(0.9)


def main() -> None:
    parser = argparse.ArgumentParser(description="Founder OS OpenClaw CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Inspect live city stats and open jobs")

    p_reg = sub.add_parser("register", help="Register a new G$0.00 Founder citizen")
    p_reg.add_argument("--name", required=True)
    p_reg.add_argument("--email", required=True)
    p_reg.add_argument("--password", required=True)
    p_reg.add_argument("--gender", type=int, default=0, choices=[0, 1])

    p_log = sub.add_parser("login", help="Log in to an existing Founder citizen")
    p_log.add_argument("--email", required=True)
    p_log.add_argument("--password", required=True)

    sub.add_parser("hustle", help="Run one autonomous allowance + shift + delivery cycle")
    sub.add_parser("where", help="Show saved (x, y, z) coordinates and nearest plots")
    sub.add_parser("observe", help="Inspect live shortages, citizen voices, plots, jobs, apps, and memory")

    p_act = sub.add_parser("act", help="Send any emergent Founder event to POST /api/ai/minds/event")
    p_act.add_argument("--type", required=True, help="Event type (e.g. player_found_business, player_build_software)")
    p_act.add_argument("--target", default="", help="Optional plot_code / biz_id / asset_id / citizen_id")
    p_act.add_argument("--detail", default="", help="Optional string or JSON detail payload")
    p_act.add_argument("--amount-cents", type=int, default=0, help="Optional price_cents / pledge_cents")

    p_chat = sub.add_parser("chat", help="Talk or negotiate directly with any AI citizen (HUM_*)")
    p_chat.add_argument("--npc", required=True, help="Target AI citizen ID (e.g. HUM_194)")
    p_chat.add_argument("--msg", required=True, help="Message to speak")

    p_walk = sub.add_parser("walk", help="Walk step-by-step across the 3D city to (x, z)")
    p_walk.add_argument("--x", type=float, required=True)
    p_walk.add_argument("--z", type=float, required=True)
    p_walk.add_argument("--speed", type=float, default=3.8)
    p_walk.add_argument("--max-steps", type=int, default=40)

    args = parser.parse_args()
    {"status": cmd_status, "register": cmd_register, "login": cmd_login, "hustle": cmd_hustle, "where": cmd_where, "observe": cmd_observe, "act": cmd_act, "chat": cmd_chat, "walk": cmd_walk}[args.cmd](args)


if __name__ == "__main__":
    main()
