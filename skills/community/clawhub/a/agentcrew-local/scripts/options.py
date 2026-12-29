"""Per-ledger CLI settings. No permissions or credentials are persisted."""

from datetime import datetime
import time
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
            agent=="dsh" or (agent=="doubao" and v not in ("doubao-web","doubao-work-cli")) or (agent=="muse" and v!="muse-web") or (agent=="chatexcel" and v!="chatexcel-web")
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
        cmd = [exe, "models" if agent == "antigravity" else "--help"]
        if (
            agent != "antigravity"
            and Path(exe).name == "codebuddy"
            and os.getenv("AGENTCREW_CODEBUDDY")
        ):
            node = Path(os.environ.get("AGENTCREW_NODE", ""))
            if (
                not node.is_absolute()
                or node.name not in ("node", "node.exe")
                or not node.is_file()
            ):
                return []
            cmd.insert(0, str(node))
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        s = result.stdout.decode("utf-8", "replace")
        if agent == "antigravity":
            items = re.findall(r"(?m)^([a-zA-Z0-9_.-]+)\t", s)
        else:
            s = re.sub(r"\x1b\[[0-9;]*m", "", s)
            match = re.search(r"--model\s+[<\[]model[>\]].*?(?:supported|choices)\s*:\s*[(\[]([^\])]+)", s, re.I | re.S)
            if match:
                items = [x for x in re.split(r"""[,\s'"]+""", match[1])
                         if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}", x)]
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
    if a.live and a.live not in ("codex", "antigravity") and not a.confirm_included and not (a.live in ("muse","doubao") and getattr(a,"project_text",False)):
        raise ValueError(
            "Paused: confirm included quota and disabled paid fallback first"
        )
    if (
        a.live
        and a.live not in ("doubao", "muse", "chatexcel")
        and any(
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

    if target == "workbuddy" and getattr(a, "member_points", False):
        from members import POINT_MODELS
        if a.model not in POINT_MODELS or a.model not in models(target, a.exe):
            raise ValueError("WorkBuddy model unavailable")
        a.zero_cost = False
        return
    if target in ("codebuddy", "workbuddy"):
        if (
            a.model != "hy4flash-free"
            or not a.exe
            or a.model not in models(target, a.exe)
        ):
            raise ValueError("Paused: verified free model missing; no fallback")
    a.zero_cost = True


class IncludedQuotaError(ValueError):
    def __init__(self, code, group, reason):
        self.code, self.group, self.reason = code, group, reason
        super().__init__(f"Paused: {group}: {reason}")


def _clamp_pct(val):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError("保护线必须是 0 到 95 的整数百分比")
    n = int(round(float(val)))
    if not 0 <= n <= 95:
        raise ValueError("保护线范围应为 0% 到 95%")
    return n


DEFAULT_GUARD_POLICY = {
    "antigravity": {"min_5h": 0, "min_weekly": 0},
    "codex": {"min_5h": 7, "min_weekly": 15},
}


def guard_policy(tool, home=None):
    """Read per-ledger quota protection thresholds for 'antigravity' or 'codex'."""
    if tool not in DEFAULT_GUARD_POLICY:
        raise ValueError("Unsupported guard policy target")
    policy = dict(DEFAULT_GUARD_POLICY[tool])
    if not home:
        return policy
    path = Path(home) / "quota-guard.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        sec = raw.get(tool) if isinstance(raw, dict) else None
        if isinstance(sec, dict):
            if isinstance(sec.get("min_5h"), (int, float)) and not isinstance(sec.get("min_5h"), bool):
                policy["min_5h"] = max(0, min(95, int(round(float(sec["min_5h"])))))
            if isinstance(sec.get("min_weekly"), (int, float)) and not isinstance(sec.get("min_weekly"), bool):
                policy["min_weekly"] = max(0, min(95, int(round(float(sec["min_weekly"])))))
    except (OSError, ValueError, TypeError):
        pass
    return policy


def save_guard_policy(tool, home, *, min_5h=0, min_weekly=0):
    """Persist per-ledger quota protection thresholds (0..95%) for 'antigravity' or 'codex'."""
    if tool not in DEFAULT_GUARD_POLICY:
        raise ValueError("Unsupported guard policy target")
    clean = {"min_5h": _clamp_pct(min_5h), "min_weekly": _clamp_pct(min_weekly)}
    path = Path(home) / "quota-guard.json"
    doc = {}
    try:
        cur = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(cur, dict):
            doc = cur
    except (OSError, ValueError):
        pass
    doc[tool] = clean
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return clean


def agy_guard_policy(home=None):
    return guard_policy("antigravity", home=home)


def save_agy_guard_policy(home, *, min_5h=0, min_weekly=0):
    return save_guard_policy("antigravity", home, min_5h=min_5h, min_weekly=min_weekly)


def read_agy_usage(exe, timeout=30):
    """Read only the provider's published usage buckets; does not invoke a model."""
    info = subprocess.run(
        [exe, "usage", "--json"], capture_output=True, timeout=timeout, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return json.loads(info.stdout)["command"]["data"]["groups"]


def agy_quota_groups(groups, relay=False, now=None, min_5h=None, min_weekly=None, home=None):
    """Classify each actual provider bucket independently; never infer one group from another."""
    now = time.time() if now is None else now
    pol = agy_guard_policy(home)
    eff_5h = pol["min_5h"] if min_5h is None else _clamp_pct(min_5h)
    eff_weekly = pol["min_weekly"] if min_weekly is None else _clamp_pct(min_weekly)
    buckets, duplicates = {}, set()
    for g in groups if isinstance(groups, list) else []:
        for b in g.get("buckets", []) if isinstance(g, dict) and isinstance(g.get("buckets"), list) else []:
            if not isinstance(b, dict) or not isinstance(b.get("id"), str):
                continue
            key = b["id"]
            if key in buckets:
                duplicates.add(key)
            buckets[key] = b

    def value(key):
        b = buckets.get(key, {})
        raw = b.get("remaining_fraction")
        if key in duplicates or type(raw) not in (int, float) or not 0 <= raw <= 1:
            return None, None
        reset = b.get("reset_time")
        ts = None
        if reset is not None:
            try:
                if not isinstance(reset, str):
                    raise ValueError("bad reset")
                d = datetime.fromisoformat(reset.replace("Z", "+00:00"))
                if d.tzinfo is None:
                    raise ValueError("timezone missing")
                ts = int(d.timestamp())
            except (ValueError, TypeError, OverflowError, OSError):
                return None, None
            if ts <= now:
                return None, ts
        return float(raw), ts

    out = {}
    for group, label in (("gemini", "Gemini"), ("3p", "Claude / 第三方")):
        window, wreset = value(group+"-5h")
        week, weekreset = value(group+"-weekly")
        if window is None or week is None:
            state = "unknown"
            reason = "额度数据缺失、异常或已过期，暂不能确认免费窗口"
        elif window <= 0 or week <= 0:
            state = "low"
            reason = "该模型组额度已用完，等待恢复"
        elif (eff_5h > 0 and window <= eff_5h / 100.0) or (eff_weekly > 0 and week < eff_weekly / 100.0):
            state = "low"
            parts = []
            if eff_5h > 0:
                parts.append(f"5小时≤{eff_5h}%")
            if eff_weekly > 0:
                parts.append(f"周<{eff_weekly}%")
            reason = f"该组免费窗口触发保护线（{' / '.join(parts)}）"
        else:
            state = "normal"
            reason = "该组套餐额度通过检查，仍须满足模型和本地启动授权"
        out[group] = dict(label=label, state=state, reason=reason,
                          five_hour=round(window*100, 2) if window is not None else None,
                          weekly=round(week*100, 2) if week is not None else None,
                          five_hour_reset=wreset, weekly_reset=weekreset)
    return out


def quota(exe, model, relay=False, home=None):
    """Check exactly the requested model group. Unknown data is not a low balance."""
    if model.startswith("claude-") and "orchestrator" not in model:
        group = "3p"
    elif model.startswith("gemini-") and "orchestrator" not in model:
        group = "gemini"
    else:
        raise IncludedQuotaError("unsupported", "未知型号", "不支持的模型，未启动调用")
    try:
        result = agy_quota_groups(read_agy_usage(exe), relay=relay, home=home)[group]
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as exc:
        raise IncludedQuotaError("unknown", group, "未能读取该组套餐额度") from exc
    if result["state"] != "normal":
        raise IncludedQuotaError(result["state"], group, result["reason"])
    return f"{group} weekly / 5h: {result['weekly']:.0f}% / {result['five_hour']:.0f}%"
