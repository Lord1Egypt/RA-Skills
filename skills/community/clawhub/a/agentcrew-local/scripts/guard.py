"""Codex 5-hour & weekly quota protection, billing verification, and OS kernel caller authentication.

Tiers for Codex 5-hour remaining quota:
- > 7%: normal development and dispatch (subject to weekly > 15% and zero-paid-overage confirmation).
- 2% < remaining <= 7%: Codex autonomous development paused; ONLY OS-kernel-verified Antigravity
  small tasks (whose estimated burn stays >= 2% floor) are permitted.
- <= 2%: ALL new Codex calls strictly forbidden (including retry, peer review, rework, chat, relay).
- Unreadable, expired, or unconfirmed billing/paid-balance state: default pause.
"""

import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

NORMAL_PAUSE_PCT = 7.0
HARD_STOP_PCT = 2.0
WEEKLY_STOP_PCT = 15.0
DEFAULT_HANDOFF_SCRIPT = Path(os.environ["AGENTCREW_HANDOFF_SCRIPT"]) if os.getenv("AGENTCREW_HANDOFF_SCRIPT") else None
DEFAULT_HANDOFF_ID = os.getenv("AGENTCREW_HANDOFF_ID")


def _os_process_ancestors(start_pid=None):
    """Walk the live OS kernel parent-PID chain. Cannot be spoofed by env vars or CLI flags."""
    pid = int(start_pid or os.getpid())
    chain = []
    if os.name == "nt":
        import ctypes.wintypes as wt

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        TH32CS_SNAPPROCESS = 0x00000002
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wt.DWORD),
                ("cntUsage", wt.DWORD),
                ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260),
            ]

        snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snap == ctypes.c_void_p(-1).value:
            return chain
        procs = {}
        try:
            pe = PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            if k32.Process32FirstW(snap, ctypes.byref(pe)):
                while True:
                    cur_id = int(pe.th32ProcessID)
                    img = ""
                    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, cur_id)
                    if h:
                        try:
                            buf = ctypes.create_unicode_buffer(1024)
                            sz = wt.DWORD(1024)
                            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz)):
                                img = buf.value
                        finally:
                            k32.CloseHandle(h)
                    procs[cur_id] = (int(pe.th32ParentProcessID), str(pe.szExeFile), img)
                    if not k32.Process32NextW(snap, ctypes.byref(pe)):
                        break
        finally:
            k32.CloseHandle(snap)

        cur = pid
        seen = set()
        while cur and cur in procs and cur not in seen:
            seen.add(cur)
            ppid, name, img = procs[cur]
            chain.append((cur, name, img))
            cur = ppid
        return chain

    # POSIX fallback via /proc
    cur = pid
    seen = set()
    while cur > 1 and cur not in seen:
        seen.add(cur)
        stat_p = Path(f"/proc/{cur}/stat")
        if not stat_p.is_file():
            break
        try:
            raw = stat_p.read_text(encoding="utf-8", errors="replace")
            rparen = raw.rfind(")")
            name = raw[raw.find("(") + 1 : rparen]
            ppid = int(raw[rparen + 2 :].split()[1])
            exe_p = Path(f"/proc/{cur}/exe")
            img = str(exe_p.resolve()) if exe_p.exists() else name
            chain.append((cur, name, img))
            cur = ppid
        except (OSError, ValueError, IndexError):
            break
    return chain


def _read_handoff_holder(handoff_script=None, project_id=DEFAULT_HANDOFF_ID):
    import sqlite3

    script = Path(handoff_script) if handoff_script else DEFAULT_HANDOFF_SCRIPT
    if not project_id or not script or not script.is_absolute():
        return None
    db_path = script.parent / "projects.db"
    if not db_path.is_file():
        return None
    try:
        db = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            row = db.execute(
                "SELECT record FROM history WHERE id=? ORDER BY seq DESC LIMIT 1",
                (project_id,),
            ).fetchone()
            if not row:
                return None
            rec = json.loads(row[0])
            if isinstance(rec, dict):
                rec["busy"] = float(rec.get("until") or 0) > time.time()
                return rec
            return None
        finally:
            db.close()
    except (OSError, ValueError, sqlite3.Error):
        return None


def detect_caller_identity(ancestors=None, handoff_state=None, check_handoff=False):
    """Identify the true OS process caller without trusting environment variables or CLI flags."""
    chain = ancestors if ancestors is not None else _os_process_ancestors()
    has_codex = False
    has_ag = False
    ag_evidence = ""
    cx_evidence = ""
    for _, name, img in chain:
        low_name = (name or "").lower()
        low_img = (img or "").lower().replace("/", "\\")
        if (
            low_name in (
                "codex.exe",
                "codex",
                "codex-code-mode-host.exe",
                "codex-windows-sandbox-service.exe",
                "codex-computer-use-swift.exe",
            )
            or "\\openai\\codex\\" in low_img
            or "\\.codex\\" in low_img
        ):
            has_codex = True
            cx_evidence = img or name
        # The kernel must report the executable image path, not merely a name.
        # Unrecognized install paths cannot use the reserve until explicitly adapted.
        if low_img and (
            (low_name == "antigravity.exe" and low_img.endswith("\\programs\\antigravity\\antigravity.exe"))
            or (low_name == "language_server.exe" and low_img.endswith("\\programs\\antigravity\\resources\\bin\\language_server.exe"))
        ):
            has_ag = True
            ag_evidence = img or name

    if has_codex:
        return {
            "caller": "codex",
            "verified_antigravity": False,
            "evidence": cx_evidence or "codex-process-tree",
        }

    if has_ag:
        h_info = handoff_state
        if h_info is None and check_handoff:
            h_info = _read_handoff_holder()
        if check_handoff or handoff_state is not None:
            if not (
                isinstance(h_info, dict)
                and h_info.get("busy") is True
                and str(h_info.get("agent") or "").casefold() == "antigravity"
            ):
                return {
                    "caller": "antigravity",
                    "verified_antigravity": False,
                    "evidence": "No verified active Antigravity handoff",
                }
        return {
            "caller": "antigravity",
            "verified_antigravity": True,
            "evidence": ag_evidence or "antigravity-process-tree",
        }

    return {
        "caller": "local-cli",
        "verified_antigravity": False,
        "evidence": chain[1][1] if len(chain) > 1 else "unknown-parent",
    }


def estimate_task_burn_pct(task=None, timeout_sec=None):
    """Conservative single-task 5-hour quota consumption estimate (in percentage points)."""
    goal_len = len(str((task or {}).get("goal") or ""))
    retries = int((task or {}).get("retries") or 0)
    t_sec = int(timeout_sec or 0)
    if goal_len > 3500 or t_sec > 420:
        return 3.0
    if goal_len > 2500 or t_sec > 240 or retries >= 2:
        return 2.0
    return 1.0


def read_codex_rate_limits(exe, timeout_sec=15):
    requests = [
        {
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "agentcrew", "version": "0.6.0"}},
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
        timer = threading.Timer(timeout_sec, p.kill)
        timer.start()
        try:
            msg = None
            for req in requests:
                p.stdin.write(json.dumps(req).encode("utf-8") + b"\n")
                p.stdin.flush()
                if "id" in req:
                    for line in p.stdout:
                        cand = json.loads(line)
                        if cand.get("id") == req["id"]:
                            if "error" in cand:
                                raise ValueError("Codex quota RPC failed")
                            msg = cand
                            break
                    else:
                        raise ValueError("Codex quota unavailable")
            if not isinstance(msg, dict):
                raise ValueError("Codex quota empty response")
            rl = msg.get("result", {}).get("rateLimits")
            if not isinstance(rl, dict):
                raise ValueError("Codex rateLimits missing")
            return rl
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


def verify_billing_safe(data, require_zero_credits=True):
    """Ensure subscription rate-limit structure is confirmed and zero paid credits can be consumed."""
    if not isinstance(data, dict):
        raise ValueError("Codex quota payload missing")
    if (
        data.get("limitId") not in ("codex", None)
        or data.get("rateLimitReachedType")
        or data.get("spendControlReached")
    ):
        raise ValueError("Codex rate limit or spend control reached")
    credits = data.get("credits")
    if not isinstance(credits, dict):
        raise ValueError("Codex billing/credits status unconfirmed")
    if credits.get("unlimited") is not False:
        raise ValueError("Codex unlimited paid billing active")
    has_credits = credits.get("hasCredits")
    bal = credits.get("balance")
    zero_bal = (has_credits is False) and (bal in (0, 0.0, "0", "0.0", "0.00", None, ""))
    if require_zero_credits and not zero_bal:
        raise ValueError(
            "Codex paid balance present; overage protection unconfirmed"
        )
    return zero_bal


def classify_codex_limits(data, now=None, home=None):
    """Non-throwing structured classifier for dashboard & relay recovery checks."""
    ts_now = float(time.time() if now is None else now)
    import options as _opt
    pol = _opt.guard_policy("codex", home=home)
    eff_5h = float(pol["min_5h"])
    eff_week = float(pol["min_weekly"])
    eff_hard = min(HARD_STOP_PCT, eff_5h) if eff_5h > 0 else 0.0
    if not isinstance(data, dict):
        return {
            "tier": "unknown",
            "state_label": "保护性暂停",
            "five_hour": None,
            "five_hour_reset": 0,
            "weekly": None,
            "weekly_reset": 0,
            "plan": "未知",
            "billing_safe": False,
            "paid_locked": True,
            "guard_policy": pol,
            "credits_summary": "未知",
            "reason": "未读取到额度数据，已默认暂停真实调用",
        }
    plan = str(data.get("planType") or "").upper() or "未知"
    windows = {}
    resets = {}
    window_valid = True
    for k in ("primary", "secondary"):
        b = data.get(k)
        if not isinstance(b, dict):
            window_valid = False
            continue
        u = b.get("usedPercent")
        rst = b.get("resetsAt")
        dur = b.get("windowDurationMins")
        if (
            type(u) not in (int, float)
            or not 0 <= u <= 100
            or type(rst) not in (int, float)
            or dur not in (300, 10080)
        ):
            window_valid = False
            continue
        if rst <= ts_now:
            window_valid = False
            continue
        windows[dur] = round(100.0 - float(u), 2)
        resets[dur] = int(rst)

    rem_5h = windows.get(300)
    rem_week = windows.get(10080)
    if rem_5h is None or rem_week is None:
        window_valid = False

    credits = data.get("credits")
    has_credits = None
    bal = None
    unlimited = None
    billing_safe = False
    if isinstance(credits, dict):
        has_credits = credits.get("hasCredits")
        bal = credits.get("balance")
        unlimited = credits.get("unlimited")
        billing_safe = (
            unlimited is False
            and has_credits is False
            and bal in (0, 0.0, "0", "0.0", "0.00", None, "")
        )
        if unlimited is True:
            credits_summary = "开启了无限额计费（已拦截）"
        elif has_credits is True or bal not in (0, 0.0, "0", "0.0", "0.00", None, ""):
            credits_summary = f"存在账户余额({bal if bal is not None else '有'}) · 禁自动扣费"
        elif has_credits is False:
            credits_summary = "无付费余额 · 纯套餐安全"
        else:
            credits_summary = "计费状态未知"
    else:
        credits_summary = "计费状态未知"

    reached = bool(
        data.get("limitId") not in ("codex", None)
        or data.get("rateLimitReachedType")
        or data.get("spendControlReached")
    )

    if not window_valid or not isinstance(credits, dict):
        tier = "unknown"
        label = "保护性暂停"
        reason = "额度窗口已过期或计费方式未确认，默认暂停真实调用"
    elif reached or rem_5h <= eff_hard:
        tier = "hard_stop"
        label = "等待恢复"
        reason = (
            f"5小时剩余 {rem_5h:g}% 已用完，禁止 Codex 新调用"
            if eff_hard <= 0
            else f"5小时剩余 {rem_5h:g}% ≤ {eff_hard:g}% 硬止损线，禁止一切 Codex 新调用（含重试/审查/返工）"
        )
    elif (eff_week > 0 and rem_week <= eff_week) or rem_week <= 0:
        tier = "weekly_stop"
        label = "等待恢复"
        reason = (
            f"周剩余 {rem_week:g}% 已用完，暂停 Codex 调用等待恢复"
            if eff_week <= 0
            else f"周剩余 {rem_week:g}% ≤ {eff_week:g}% 周保护线，暂停 Codex 调用等待恢复"
        )
    elif not billing_safe:
        tier = "billing_paused"
        label = "保护性暂停"
        reason = f"检测到付费余额或计费未确认（{credits_summary}），默认暂停防误扣"
    elif eff_5h > 0 and rem_5h <= eff_5h:
        tier = "reserved"
        label = "预留额度"
        reason = f"5小时剩余 {rem_5h:g}%（{eff_hard:g}%~{eff_5h:g}% 预留区）：Codex 自主开发已暂停，仅限经内核核实的 Antigravity 发起小型调度"
    else:
        tier = "normal"
        label = "正常运行"
        reason = f"5小时剩余 {rem_5h:g}%，周剩余 {rem_week:g}%，无付费余额风险"

    return {
        "tier": tier,
        "state_label": label,
        "five_hour": rem_5h,
        "five_hour_reset": resets.get(300, 0),
        "weekly": rem_week,
        "weekly_reset": resets.get(10080, 0),
        "plan": plan,
        "billing_safe": billing_safe,
        "paid_locked": not billing_safe,
        "has_credits": has_credits,
        "credits_balance": bal,
        "credits_summary": credits_summary,
        "guard_policy": pol,
        "reason": reason,
    }


def evaluate_codex_quota(
    data,
    now=None,
    caller_info=None,
    task=None,
    timeout_sec=None,
    relay=False,
    allow_reserved=False,
    require_zero_credits=True,
):
    """Evaluate Codex 5-hour (7% / 2%) & weekly (15%) & paid-balance protection rules."""
    ts_now = float(time.time() if now is None else now)
    zero_bal = verify_billing_safe(data, require_zero_credits=require_zero_credits)

    windows = {}
    resets = {}
    for k in ("primary", "secondary"):
        b = data.get(k)
        if not isinstance(b, dict):
            raise ValueError(f"Missing quota window: {k}")
        u = b.get("usedPercent")
        rst = b.get("resetsAt")
        dur = b.get("windowDurationMins")
        if (
            type(u) not in (int, float)
            or not 0 <= u <= 100
            or type(rst) not in (int, float)
            or not rst > ts_now
            or dur not in (300, 10080)
        ):
            raise ValueError("Invalid or expired Codex quota window")
        windows[dur] = round(100.0 - float(u), 2)
        resets[dur] = int(rst)

    if 300 not in windows or 10080 not in windows:
        raise ValueError("Incomplete 5h/weekly quota windows")

    rem_5h = windows[300]
    rem_week = windows[10080]
    caller = caller_info or detect_caller_identity(check_handoff=(rem_5h <= NORMAL_PAUSE_PCT))
    est_burn = estimate_task_burn_pct(task=task, timeout_sec=timeout_sec)

    # 1. Hard <= 2% 5h floor: forbid ALL Codex calls (including retry, review, rework, Antigravity)
    if rem_5h <= HARD_STOP_PCT:
        raise ValueError(
            f"Codex 5h {rem_5h:g}% <= 2% [hard_stop]: all Codex calls forbidden"
        )

    # 2. Weekly <= 15% floor
    if rem_week <= WEEKLY_STOP_PCT:
        raise ValueError(
            f"Codex week {rem_week:g}% <= 15% [weekly_stop]: weekly protection active"
        )

    # Relay's existing 20% weekly reserve applies in EVERY five-hour tier.
    if relay and rem_week <= 20.0:
        raise ValueError(f"Codex week {rem_week:g}% <= 20% [relay_reserve]")

    # 3. Single-task pre-emptive consumption guard: never let a task breach the 2% hard floor
    if rem_5h - est_burn < HARD_STOP_PCT:
        raise ValueError(
            f"Codex 5h {rem_5h:g}% (est burn {est_burn:g}%) [preemptive_stop]: would breach 2% floor"
        )

    # 4. Reserved zone: 2% < rem_5h <= 7%
    if rem_5h <= NORMAL_PAUSE_PCT:
        if relay and not allow_reserved:
            raise ValueError(
                f"Codex 5h {rem_5h:g}% <= 7% [reserved]: autonomous relay paused for handoff"
            )
        if not caller.get("verified_antigravity"):
            raise ValueError(
                f"Codex 5h {rem_5h:g}% <= 7% [reserved]: autonomous Codex paused; verified Antigravity required (caller={caller.get('caller')})"
            )
        if est_burn > 2.0:
            raise ValueError(
                f"Codex 5h {rem_5h:g}% [reserved_oversize]: reserved quota allows small tasks only"
            )
        tier = "reserved"
    else:
        if (
            (not caller.get("verified_antigravity") or (relay and not allow_reserved))
            and rem_5h - est_burn < NORMAL_PAUSE_PCT
        ):
            raise ValueError(
                f"Codex 5h {rem_5h:g}% (est burn {est_burn:g}%) [preemptive_stop]: protect 7% reserve"
            )
        tier = "normal"

    plan = str(data.get("planType") or "SUBSCRIPTION").upper()
    note = (
        f"Codex 5h {rem_5h:g}% / week {rem_week:g}% "
        f"[{tier}; caller={caller.get('caller')}; est={est_burn:g}%]"
    )
    return {
        "tier": tier,
        "five_hour": rem_5h,
        "five_hour_reset": resets[300],
        "weekly": rem_week,
        "weekly_reset": resets[10080],
        "est_burn": est_burn,
        "caller": caller.get("caller"),
        "verified_antigravity": bool(caller.get("verified_antigravity")),
        "evidence": caller.get("evidence") or "",
        "plan": plan,
        "zero_credits": zero_bal,
        "note": note,
    }


def check(data, caller_info=None, task=None, timeout_sec=None):
    return evaluate_codex_quota(
        data,
        caller_info=caller_info,
        task=task,
        timeout_sec=timeout_sec,
        relay=False,
        allow_reserved=False,
        require_zero_credits=True,
    )["note"]


def safe_relay(data, caller_info=None, task=None, allow_reserved=False):
    eff_caller = caller_info or (
        detect_caller_identity(check_handoff=True)
        if allow_reserved
        else {"caller": "relay", "verified_antigravity": False}
    )
    return evaluate_codex_quota(
        data,
        caller_info=eff_caller,
        task=task,
        relay=True,
        allow_reserved=allow_reserved,
        require_zero_credits=True,
    )["note"]


def codex_quota(
    exe,
    relay=False,
    task=None,
    timeout_sec=None,
    caller_info=None,
    allow_reserved=False,
):
    try:
        rl = read_codex_rate_limits(exe)
        eff_caller = caller_info
        if eff_caller is None:
            if relay and not allow_reserved:
                eff_caller = {"caller": "relay", "verified_antigravity": False}
            else:
                eff_caller = detect_caller_identity(check_handoff=True)
        res = evaluate_codex_quota(
            rl,
            caller_info=eff_caller,
            task=task,
            timeout_sec=timeout_sec,
            relay=relay,
            allow_reserved=allow_reserved,
            require_zero_credits=True,
        )
        return res["note"]
    except (KeyError, TypeError, OSError, ValueError, subprocess.SubprocessError) as e:
        msg = str(e)
        if msg.startswith("Paused: "):
            raise ValueError(msg[:200]) from e
        raise ValueError("Paused: " + msg[:180]) from e
