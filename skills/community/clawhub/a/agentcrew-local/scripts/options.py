"""Per-ledger CLI settings. No permissions or credentials are persisted."""

import json
import os
import re
import subprocess
from pathlib import Path

DEFAULT = {
    "antigravity": "gemini-4-hydrogen-medium",
    "codebuddy": "hy4flash-free",
    "workbuddy": "hy4flash-free",
}
FIELDS = ("model", "easy_model", "hard_model", "timeout", "idle_timeout")


def flags(p, settings=False):
    p.add_argument("--model")
    p.add_argument("--timeout", type=int)
    p.add_argument("--idle-timeout", type=int)
    if settings:
        p.add_argument("--easy-model")
        p.add_argument("--hard-model")
        p.add_argument("--reset", action="store_true")
    else:
        p.add_argument(
            "--difficulty", choices=["auto", "easy", "normal", "hard"], default="auto"
        )
        p.add_argument("--confirm-included", action="store_true")
        p.add_argument("--workspace", type=Path)
        p.add_argument(
            "--permission",
            choices=["read-only", "workspace", "authorized"],
            default="read-only",
        )
        p.add_argument("--authorize", metavar="TASK_ID")
        p.add_argument("--no-memory", action="store_true")
        p.add_argument("--global-memory", action="store_true")
        p.add_argument("--session")


def check(agent, d):
    for k, v in d.items():
        if k in ("timeout", "idle_timeout"):
            if type(v) is not int or not 0 <= v <= 86400:
                raise ValueError("Timeout must be 0..86400")
        elif (
            agent in ("dsh", "doubao", "muse")
            or not isinstance(v, str)
            or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._:/-]{0,126}", v)
        ):
            raise ValueError(
                "Invalid or unsupported model; DSH/CDP targets use their active profile"
            )
    if d.get("timeout") == 0 and not d.get("idle_timeout"):
        raise ValueError("Set an idle timeout for rolling mode")


def prefs(db, agent, update=None):
    row = db.execute(
        "SELECT config FROM preferences WHERE agent=?", (agent,)
    ).fetchone()
    d = json.loads(row[0]) if row else {}
    if update:
        if update.reset:
            d = {}
        d.update(
            {
                k: getattr(update, k)
                for k in FIELDS
                if getattr(update, k, None) is not None
            }
        )
        check(agent, d)
        db.execute(
            "INSERT OR REPLACE INTO preferences VALUES (?,?)", (agent, json.dumps(d))
        )
    return d


def models(agent, exe):
    items = []
    if agent == "codex":
        for f in Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").glob(
            "models_cache*.json"
        ):
            try:
                items.extend(
                    x["slug"]
                    for x in json.loads(f.read_text(encoding="utf-8-sig"))["models"]
                    if x.get("visibility") != "hide"
                )
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
    elif agent in ("antigravity", "codebuddy", "workbuddy") and exe:
        if agent == "antigravity" and Path(exe).name.lower() not in ("agy", "agy.exe"):
            return []
        result = subprocess.run(
            [exe, "models" if agent == "antigravity" else "--help"],
            capture_output=True,
            timeout=30,
            check=True,
        )
        s = result.stdout.decode("utf-8", "replace")
        if agent == "antigravity":
            items = re.findall(r"(?m)^([a-zA-Z0-9_.-]+)\t", s)
        else:
            match = re.search(r"--model <model>.*?supported:\s*\(([^)]+)", s, re.S)
            if match:
                items = [x.strip() for x in match[1].split(",")]
    return sorted(set(items))


def prepare(db, home, a, j, target, peer=False):
    cfg = prefs(db, target)
    a.timeout = a.timeout if a.timeout is not None else cfg.get("timeout", 600)
    a.idle_timeout = (
        a.idle_timeout if a.idle_timeout is not None else cfg.get("idle_timeout", 0)
    )
    sess = getattr(a, "session", None)
    if sess is not None and not re.fullmatch(r"[A-Za-z0-9_.:@-]{1,48}", sess):
        raise ValueError("Invalid session key")
    difficulty = a.difficulty
    if difficulty == "auto":
        difficulty = (
            "hard"
            if len(j["goal"]) > 350
            or re.search("复杂|批量|多.?sku|跨文件|重构|multi.?file", j["goal"], re.I)
            else "easy"
            if len(j["goal"]) < 70
            else "normal"
        )
    preset = (
        {"easy": "gemini-4-hydrogen-low", "hard": "gemini-4-neon-medium"}.get(
            difficulty
        )
        if target == "antigravity"
        else None
    )
    a.model = (
        a.model
        or cfg.get(difficulty + "_model")
        or cfg.get("model")
        or preset
        or DEFAULT.get(target)
    )
    check(
        target,
        dict(
            timeout=a.timeout,
            idle_timeout=a.idle_timeout,
            **({"model": a.model} if a.model else {}),
        ),
    )
    if a.live and a.exe and any(ch in str(a.exe) for ch in '&|<>^%!"\r\n'):
        raise ValueError("Invalid executable")
    if a.live and a.live not in ("codex", "antigravity") and not a.confirm_included:
        raise ValueError(
            "Paused: confirm included quota and disabled paid fallback first"
        )
    if a.live and a.live not in ("doubao", "muse") and any(
        os.getenv(k)
        for k in (
            "OPENAI_API_KEY",
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
            "GOOGLE_GENAI_USE_VERTEXAI",
            "ANTHROPIC_API_KEY",
            "CODEBUDDY_API_KEY",
            "DEEPSEEK_API_KEY",
        )
    ):
        raise ValueError("Paid API environment detected; paused")
    if target == "antigravity":
        if not a.model.startswith(("gemini-", "claude-")) or a.model not in models(
            target, a.exe
        ):
            raise ValueError("Choose an installed Gemini or Claude model from models")
    if a.workspace or a.permission != "read-only":
        if (
            target != "codex"
            or peer
            or not a.workspace
            or not a.workspace.is_absolute()
        ):
            raise ValueError(
                "Only a Codex primary task may use an explicit absolute workspace"
            )
        path = a.workspace.resolve(strict=True)
        if (
            not path.is_dir()
            or path == path.parent
            or path == Path.home()
            or home.is_relative_to(path)
            or path.is_relative_to(home)
        ):
            raise ValueError("Choose a dedicated project outside the ledger")
        if a.permission != "read-only" and (
            a.authorize != j["id"] or a.command != "run"
        ):
            raise ValueError("Write access requires manual --authorize TASK_ID")
        a.workspace = path

    if target in ("codebuddy", "workbuddy") and a.model != "hy4flash-free":
        raise ValueError("No verified free route for this CodeBuddy model")
    a.zero_cost = True


def quota(exe, model):
    info = subprocess.run(
        [exe, "usage", "--json"], capture_output=True, timeout=30, check=True
    )
    try:
        groups = json.loads(info.stdout)["command"]["data"]["groups"]
        balances = {
            b["id"]: b["remaining_fraction"] for g in groups for b in g["buckets"]
        }
        group = "3p" if model.startswith("claude-") else "gemini"
        week, window = balances[group + "-weekly"], balances[group + "-5h"]
        if (
            not all(type(v) in (int, float) and 0 <= v <= 1 for v in (week, window))
            or week < 0.25
            or window <= 0.1
        ):
            raise ValueError()
    except (TypeError, KeyError, ValueError) as exc:
        raise ValueError("Paused: insufficient or unknown included quota") from exc
    return f"{group} weekly / 5h: {week:.0%} / {window:.0%}"
