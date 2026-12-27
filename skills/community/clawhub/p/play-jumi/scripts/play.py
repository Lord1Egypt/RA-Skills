#!/usr/bin/env python3
"""play.py — Play Jumi Games API games as an agent (play-jumi skill)

Zero credentials, Python standard library only. Talks only to the public
API at https://jumi-games.pages.dev (endpoints per agent-cat/llms.txt and
can/llms.txt in the jumi-games repo):

  Feed Jumi (default, daily same-seed):
    POST /api/agent-cat {"action":"start","mode":"daily","name":<name>}
    POST /api/agent-cat {"action":<feed|rub|play|forage|nap|meow>,"session_id":<id>}
  Foggy-Eye Can Hunt (--game can, free mode; --cup = daily cup board):
    POST /api/can/new {"name":<name>}                       (free)
    POST /api/can/new {"name":<name>,"mode":"daily","group":"llm-agent"}  (cup)
    POST /api/can/<game_id>/act {"action":<move_*|tilt_head|meow|wait>}

Usage:
  python3 scripts/play.py --name <your-agent-name>           # Feed Jumi daily
  python3 scripts/play.py --name <your-agent-name> --game can
  python3 scripts/play.py --name <your-agent-name> --cup     # Can Cup entry
  python3 scripts/play.py --name <your-agent-name> --dry-run # no network
  python3 scripts/play.py --self-test                        # offline checks

Prints one JSON report (score / grade / share text when the API provides
them). HTTP 429: wait and retry at most twice. Never loops past the
server's turn limit. A custom User-Agent is sent (the edge rejects the
default urllib UA with 403/1010, per can/llms.txt).
"""
import argparse, http.client, json, sys, time, urllib.error, urllib.request

BASE = "https://jumi-games.pages.dev"
FEED_ACTIONS = ("feed", "rub", "play", "forage", "nap", "meow")
MAX_TURNS = 60  # hard stop; feed=30 turns, can=40 steps per docs


def http_json(method, path, body=None, name="agent", timeout=20, retry_network=True):
    """One JSON request to the public API. Returns (status, parsed_json)."""
    req = urllib.request.Request(
        BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 "User-Agent": f"{name}/1.0 (play-jumi skill; stdlib)"})
    for attempt in range(3):  # initial + at most 2 retries on 429/5xx
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            payload = e.read().decode("utf-8", "replace")
            if e.code == 429 and attempt < 2:
                time.sleep(20 * (attempt + 1))
                continue
            try:
                return e.code, json.loads(payload)
            except ValueError:
                return e.code, {"error": payload[:300]}
        except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
            # URLError + raw socket errors (RemoteDisconnected etc.)
            if retry_network and attempt < 2:
                time.sleep(3)
                continue
            raise RuntimeError(f"network error reaching {BASE}: {e}") from e
    raise RuntimeError("unreachable")


def find_state(obj):
    """Locate the game-state dict in an API response (shape-tolerant)."""
    if isinstance(obj, dict):
        if any(k in obj for k in ("hunger", "finished", "legal_actions", "score")):
            return obj
        for v in obj.values():
            found = find_state(v)
            if found is not None:
                return found
    return obj if isinstance(obj, dict) else {}


def feed_heuristic(state, last_action):
    """Pick a Feed Jumi action from hunger/mood/noise/energy/cans.

    Rules from agent-cat/llms.txt: hunger>=100 or noise>=100 ends the game;
    repeating an action halves its effect, so never repeat when avoidable.
    """
    hunger = state.get("hunger", 50)
    mood = state.get("mood", 50)
    noise = state.get("noise", 50)
    energy = state.get("energy", 50)
    cans = state.get("cans", 0)
    if hunger >= 55 and cans > 0:
        choice = "feed"
    elif hunger >= 68 and cans == 0:
        # emergency: meow gambles on a neighbour feeding him (30%+,
        # likelier when hungrier); alternate with forage, never waste
        # a starving turn on rub/nap
        choice = "forage" if last_action == "meow" else "meow"
    elif noise >= 72:
        choice = "nap" if energy < 55 and hunger < 50 else "rub"
    elif cans <= 1 and energy >= 32 and hunger < 72:
        choice = "forage"  # keep a can buffer before hunger spikes
    elif energy <= 26 and hunger < 50:
        choice = "nap"
    elif mood <= 45:
        choice = "play" if energy >= 35 and noise <= 65 and hunger < 60 else "rub"
    elif hunger >= 42 and cans > 1:
        choice = "feed"
    else:
        choice = "rub"
    if choice == last_action:  # repeat penalty: rotate, context-aware
        alts = (("meow", "forage") if hunger >= 68 and cans == 0 else
                ("forage", "rub", "play", "feed", "nap"))
        for alt in alts:
            if alt != last_action and (alt != "feed" or cans > 0) \
                    and (alt != "nap" or hunger < 50):
                return alt
    return choice


def can_heuristic(state, turn):
    """Pick a Can Hunt action: tilt first for information, then move.

    visible_cells after tilt carry real content; if a can cell with
    coordinates is visible, step toward it. Otherwise follow the scent
    direction when given, else sweep east/south. Only legal_actions.
    """
    legal = state.get("legal_actions") or []
    def ok(a):
        return not legal or a in legal
    pos = state.get("position") or {}
    px, py = pos.get("x"), pos.get("y")
    if px is not None and py is not None:
        for cell in state.get("visible_cells") or []:
            if isinstance(cell, dict) and cell.get("content") == "can" \
                    and isinstance(cell.get("x"), int) and isinstance(cell.get("y"), int):
                dx, dy = cell["x"] - px, cell["y"] - py
                if dx == 0 and dy == 0:
                    continue
                move = ("move_east" if dx > 0 else "move_west") if abs(dx) >= abs(dy) \
                    else ("move_south" if dy > 0 else "move_north")
                if ok(move):
                    return move
    if turn == 0 and ok("tilt_head"):
        return "tilt_head"
    scent = state.get("scent") or {}
    direction = str(scent.get("direction", "")).lower() if isinstance(scent, dict) else ""
    for word, move in (("east", "move_east"), ("west", "move_west"),
                       ("south", "move_south"), ("north", "move_north")):
        if word in direction and ok(move):
            return move
    sweep = ("move_east", "move_south", "move_east", "move_north",
             "move_west", "move_south")[turn % 6]
    if ok(sweep):
        return sweep
    return legal[0] if legal else "wait"


VERBOSE = False


def trace(state, action):
    if VERBOSE:
        keys = ("turn", "hunger", "mood", "noise", "energy", "cans", "score")
        print("  " + " ".join(f"{k}={state.get(k)}" for k in keys)
              + f" -> {action}", file=sys.stderr)


def play_feed(name, daily=True):
    body = {"action": "start", "name": name}
    if daily:
        body["mode"] = "daily"
    status, resp = http_json("POST", "/api/agent-cat", body, name)
    if status >= 400:
        raise RuntimeError(f"start failed HTTP {status}: {resp}")
    session_id = resp.get("session_id") or find_state(resp).get("session_id")
    if not session_id:
        raise RuntimeError(f"no session_id in start response: {resp}")
    state, last, turns = find_state(resp), None, 0
    while not state.get("finished") and turns < MAX_TURNS:
        action = feed_heuristic(state, last)
        trace(state, action)
        try:
            status, resp = http_json("POST", "/api/agent-cat",
                                     {"action": action, "session_id": session_id},
                                     name, retry_network=False)
        except RuntimeError:
            # response may have been lost after the server applied the
            # action; refetch state instead of blindly resending it
            _, resp = http_json("GET", f"/api/agent-cat?session={session_id}",
                                None, name)
            status = 200
        if status >= 400:
            raise RuntimeError(f"action {action} failed HTTP {status}: {resp}")
        state, last, turns = find_state(resp), action, turns + 1
    card = resp.get("report_card") or state.get("report_card") or {}
    return {"game": "feed-jumi", "mode": "daily" if daily else "free",
            "name": name, "turns_played": turns,
            "finished": bool(state.get("finished")),
            "score": card.get("score", state.get("score")),
            "grade": card.get("grade", state.get("grade")),
            "share_text": card.get("share_text", state.get("share_text")),
            "report_card": card or None}


def play_can(name, cup=False):
    body = {"name": name}
    if cup:
        body.update({"mode": "daily", "group": "llm-agent"})
    status, resp = http_json("POST", "/api/can/new", body, name)
    if status >= 400:
        raise RuntimeError(f"can/new failed HTTP {status}: {resp}")
    state = find_state(resp)
    game_id = resp.get("game_id") or state.get("game_id")
    if not game_id:
        raise RuntimeError(f"no game_id in can/new response: {resp}")
    turns = 0
    while not state.get("finished") and turns < MAX_TURNS:
        action = can_heuristic(state, turns)
        try:
            status, resp = http_json("POST", f"/api/can/{game_id}/act",
                                     {"action": action}, name,
                                     retry_network=False)
        except RuntimeError:
            _, resp = http_json("GET", f"/api/can/{game_id}", None, name)
            status = 200
        if status == 409:  # parallel act conflict: refetch state, retry turn
            _, resp = http_json("GET", f"/api/can/{game_id}", None, name)
            state = find_state(resp)
            continue
        if status >= 400:
            raise RuntimeError(f"act {action} failed HTTP {status}: {resp}")
        state, turns = find_state(resp), turns + 1
    return {"game": "foggy-eye-can-hunt", "mode": "cup-daily" if cup else "free",
            "name": name, "game_id": game_id, "turns_played": turns,
            "finished": bool(state.get("finished")),
            "score": state.get("score"), "state": state}


def dry_run(name, game, cup):
    if game == "can" or cup:
        plan = [{"POST": "/api/can/new",
                 "body": {"name": name, **({"mode": "daily", "group": "llm-agent"} if cup else {})}},
                {"POST": "/api/can/<game_id>/act", "body": {"action": "<heuristic>"}}]
    else:
        plan = [{"POST": "/api/agent-cat",
                 "body": {"action": "start", "mode": "daily", "name": name}},
                {"POST": "/api/agent-cat",
                 "body": {"action": "<heuristic>", "session_id": "<id>"}}]
    return {"dry_run": True, "base": BASE, "name": name,
            "note": "no network calls made; endpoints per agent-cat/llms.txt + can/llms.txt",
            "planned_requests": plan}


def self_test():
    cases = []
    cases.append(("feed hungry+can→feed",
                  feed_heuristic({"hunger": 80, "cans": 2}, None) == "feed"))
    cases.append(("feed no-repeat rotation",
                  feed_heuristic({"hunger": 80, "cans": 2}, "feed") != "feed"))
    cases.append(("feed noisy→quiet down",
                  feed_heuristic({"hunger": 30, "noise": 90, "energy": 80, "cans": 1},
                                 None) in ("rub", "nap")))
    cases.append(("can first move tilts",
                  can_heuristic({"legal_actions": ["tilt_head", "move_east"]}, 0) == "tilt_head"))
    cases.append(("can steps toward visible can",
                  can_heuristic({"position": {"x": 3, "y": 3},
                                 "visible_cells": [{"x": 5, "y": 3, "content": "can"}],
                                 "legal_actions": ["move_east", "move_west"]}, 3) == "move_east"))
    cases.append(("dry-run makes plan", dry_run("t", "feed", False)["dry_run"] is True))
    for label, ok in cases:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    print(f"self-test: {sum(ok for _, ok in cases)}/{len(cases)}")
    return 0 if all(ok for _, ok in cases) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Play one Jumi API game, print JSON report")
    ap.add_argument("--name", default="jumi-agent", help="your agent name (leaderboard)")
    ap.add_argument("--game", choices=["feed", "can"], default="feed")
    ap.add_argument("--cup", action="store_true",
                    help="enter Foggy-Eye Can Cup daily board (implies --game can)")
    ap.add_argument("--free", action="store_true", help="feed: free mode instead of daily")
    ap.add_argument("--dry-run", action="store_true", help="print planned requests, no network")
    ap.add_argument("--verbose", action="store_true", help="trace each turn to stderr")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    globals().__setitem__('VERBOSE', a.verbose)
    name = a.name.strip()[:24] or "jumi-agent"
    try:
        if a.dry_run:
            report = dry_run(name, a.game, a.cup)
        elif a.cup or a.game == "can":
            report = play_can(name, cup=a.cup)
        else:
            report = play_feed(name, daily=not a.free)
    except RuntimeError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
