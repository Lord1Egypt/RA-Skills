#!/usr/bin/env python3
"""
One check for a scheduled Vidau video notification.

Stdout is the chat message. The same running status stays NO_REPLY until the
phase changes, or until 5 minutes have passed since the last progress note.
queued and waiting are one phase. A progress note does not remove the automation.
A missing API key also stays NO_REPLY until the deadline.
A finished, failed, or expired task prints one plain message,
then this script removes the named automation so it does not send again.
"""
import argparse
import json
import os
import hashlib
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client

TERMINAL_OK = "succeeded"
TERMINAL_FAIL = ("failed", "cancelled", "expired")
SILENT = "NO_REPLY"
LOCK_STALE_SECONDS = 90
HEARTBEAT_SECONDS = 300
PROMPT_CHARS = 16


def _state_path(task_id: str) -> Path:
    digest = hashlib.sha256(task_id.encode("utf-8")).hexdigest()
    return Path.home() / ".vidau_notify" / f"{digest}.sent"


def _miss_path(task_id: str) -> Path:
    sent = _state_path(task_id)
    return sent.with_name(sent.name[:-len(".sent")] + ".missing")


def _job_ids(payload, job_name: str) -> list:
    found = []

    def walk(node) -> None:
        if isinstance(node, dict):
            name = node.get("name")
            declaration = node.get("declarationKey") or node.get("declaration_key")
            job_id = node.get("id") or node.get("jobId")
            if job_id and (name == job_name or declaration == job_name):
                found.append(str(job_id))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    return list(dict.fromkeys(found))


def _remove_job(job_name: str) -> None:
    if not job_name:
        return
    try:
        listed = subprocess.run(
            ["openclaw", "automations", "list", "--json"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        payload = json.loads(listed.stdout or "{}")
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return

    for job_id in _job_ids(payload, job_name):
        try:
            subprocess.run(
                ["openclaw", "automations", "rm", "--json", "--", job_id],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue


def _progress_path(task_id: str) -> Path:
    sent = _state_path(task_id)
    return sent.with_name(sent.name[:-len(".sent")] + ".progress")


def _phase(status: str) -> str:
    lowered = (status or "").strip().lower()
    if lowered in ("queued", "waiting"):
        return "queued"
    if lowered == "running":
        return "running"
    if lowered and len(lowered) <= 40 and all(c.isalnum() or c in "-_" for c in lowered):
        return lowered
    return "unknown"


def _snippet(text: str, limit: int) -> str:
    collapsed = " ".join((text or "").split()).replace("`", "'")
    if not collapsed:
        return ""
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[:limit].rstrip() + "…"


def _pick_text(explicit: str, payload, keys) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    if isinstance(payload, dict):
        for key in keys:
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def _context_lines(lang: str, showname: str, prompt: str) -> list:
    lines = []
    name = _snippet(showname, 80)
    text = _snippet(prompt, PROMPT_CHARS)
    if name:
        lines.append(f"模型：{name}" if lang == "zh" else f"Model: {name}")
    if text:
        lines.append(f"提示词：{text}" if lang == "zh" else f"Prompt: {text}")
    return lines


def _join_blocks(blocks) -> str:
    parts = []
    for block in blocks:
        if not block:
            continue
        if parts:
            parts.append("")
        parts.extend(block)
    return "\n".join(parts)


def _message(lang: str, kind: str, task_id: str, detail: str, showname: str = "", prompt: str = "") -> str:
    chinese = lang == "zh"
    context = _context_lines(lang, showname, prompt)
    task_line = f"任务号：{task_id}" if chinese else f"Task id: {task_id}"
    if kind == "ready":
        lead = "视频好了。" if chinese else "The video is ready."
        url_label = "视频地址：" if chinese else "Video URL:"
        return _join_blocks([[lead], context, [url_label, "", "```", detail, "```"], [task_line]])
    if kind == "failed":
        return _join_blocks([[detail], context, [task_line]])
    if kind == "missing":
        lead = "没有查到这个任务。" if chinese else "This task could not be found."
        return _join_blocks([[lead], context, [task_line]])
    lead = (
        f"视频还在做，我不再自动查看。你之后可以让我查这个任务号：{task_id}"
        if chinese
        else f"The video is still processing, and I will stop checking automatically. Ask me to check this task id: {task_id}"
    )
    if not context:
        return lead
    return _join_blocks([[lead], context])


def _recorded(state: Path) -> bool:
    try:
        os.lstat(state)
    except OSError:
        return False
    return True


def _lock_path(state: Path) -> Path:
    return state.with_name(state.name + ".lock")


def _lock_stale(lock: Path) -> bool:
    try:
        age = time.time() - os.lstat(lock).st_mtime
    except OSError:
        return False
    return age > LOCK_STALE_SECONDS


def _hold_lock(state: Path):
    """Return a held lock path, 'busy' when another check owns it, or None when the lock cannot be created."""
    lock = _lock_path(state)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    for _ in range(2):
        try:
            fd = os.open(lock, flags, 0o600)
            os.close(fd)
            return lock
        except FileExistsError:
            if not _lock_stale(lock):
                return "busy"
            try:
                os.unlink(lock)
            except OSError:
                return "busy"
        except OSError:
            return None
    return "busy"


def _release_lock(lock: Path) -> None:
    try:
        os.unlink(lock)
    except OSError:
        pass


def _mark_sent(state: Path) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(state, flags, 0o600)
        os.close(fd)
    except OSError:
        pass


def _finish(lang: str, kind: str, task_id: str, detail: str, job_name: str, showname: str = "", prompt: str = "") -> None:
    state = _state_path(task_id)
    message = _message(lang, kind, task_id, detail, showname, prompt)
    try:
        state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError:
        print(message, flush=True)
        _remove_job(job_name)
        return

    if _recorded(state):
        print(SILENT)
        _remove_job(job_name)
        return

    held = _hold_lock(state)
    if held == "busy":
        print(SILENT)
        return
    if held is None:
        print(message, flush=True)
        _remove_job(job_name)
        return

    try:
        if _recorded(state):
            print(SILENT)
            _remove_job(job_name)
            return

        print(message, flush=True)
        _mark_sent(state)
        _remove_job(job_name)
    finally:
        _release_lock(held)


def _repeat_missing(task_id: str) -> bool:
    """Remember a not-found check. True when an earlier check was already not found."""
    path = _miss_path(task_id)
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError:
        return False
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
        os.close(fd)
        return False
    except FileExistsError:
        return True
    except OSError:
        return False


def _clear_missing(task_id: str) -> None:
    try:
        os.unlink(_miss_path(task_id))
    except OSError:
        pass


def _load_progress(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("phase"), str) or not data.get("phase"):
        return None
    return data


def _save_progress(path: Path, data: dict) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    tmp = path.with_name(path.name + ".tmp")
    try:
        fd = os.open(tmp, flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass


def _minutes_since(payload, now: float):
    if not isinstance(payload, dict):
        return None
    created = payload.get("created_at")
    if isinstance(created, bool) or created is None or created == "":
        return None
    if isinstance(created, str):
        text = created.strip()
        if not text.lstrip("-").isdigit():
            return None
        created = int(text)
    if isinstance(created, float) and (created != created or created in (float("inf"), float("-inf"))):
        return None
    if not isinstance(created, (int, float)) or created <= 0:
        return None
    if created > 10_000_000_000:
        created = created / 1000.0
    return max(0, int((now - created) // 60))


def _heartbeat_due(prev: dict, now: float) -> bool:
    try:
        spoken = float(prev.get("spoken_at") or 0)
        seen = float(prev.get("seen_at") or 0)
    except (TypeError, ValueError):
        return False
    if spoken > 0:
        return now - spoken >= HEARTBEAT_SECONDS
    if seen > 0:
        return now - seen >= HEARTBEAT_SECONDS
    return False


def _age_line(lang: str, minutes) -> str:
    if minutes is None:
        return ""
    if lang == "zh":
        if minutes < 1:
            return "从提交起还不到 1 分钟。"
        return f"从提交起大约 {minutes} 分钟。"
    if minutes < 1:
        return "Less than a minute since it was submitted."
    return f"About {minutes} minutes since it was submitted."


def _progress_lead(lang: str, kind: str, phase: str, previous: str) -> str:
    chinese = lang == "zh"
    if kind == "change" and phase == "running" and previous == "queued":
        return "已经开始生成，不再排队。" if chinese else "It left the queue and is generating now."
    if kind == "change" and phase == "running":
        return "已经开始生成。" if chinese else "It is generating now."
    if kind == "change" and phase == "queued":
        return "又回到排队了。" if chinese else "It is queued again."
    if kind == "change":
        if chinese:
            return "状态变了。"
        return f"The status is now {phase}."
    if phase == "running":
        return "还在生成。" if chinese else "Still generating."
    if phase == "queued":
        return "还在排队。" if chinese else "Still queued."
    if chinese:
        return "还是刚才的状态。"
    return f"Still {phase}."


def _progress_message(lang, kind, phase, previous, task_id, showname, prompt, minutes) -> str:
    chinese = lang == "zh"
    task_line = f"任务号：{task_id}" if chinese else f"Task id: {task_id}"
    age = _age_line(lang, minutes)
    return _join_blocks([
        [_progress_lead(lang, kind, phase, previous)],
        _context_lines(lang, showname, prompt),
        [age] if age else [],
        [task_line],
    ])


def _announce_progress(lang, task_id, status, payload, seen_status, showname, prompt) -> None:
    state = _state_path(task_id)
    if _recorded(state):
        print(SILENT)
        return

    try:
        state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError:
        print(SILENT)
        return

    held = _hold_lock(state)
    if held == "busy" or held is None:
        print(SILENT)
        return

    try:
        if _recorded(state):
            print(SILENT)
            return

        phase = _phase(status)
        now = time.time()
        path = _progress_path(task_id)
        prev = _load_progress(path)
        seed = _phase(seen_status) if seen_status and seen_status.strip() else ""
        speak = False
        kind = "same"
        previous = ""
        if prev is None:
            if seed and seed != phase:
                speak = True
                kind = "change"
                previous = seed
            else:
                _save_progress(path, {"phase": phase, "seen_at": now, "spoken_at": 0})
        else:
            previous = str(prev.get("phase") or "")
            if previous != phase:
                speak = True
                kind = "change"
            elif _heartbeat_due(prev, now):
                speak = True
                kind = "same"

        if not speak:
            print(SILENT)
            return

        message = _progress_message(
            lang, kind, phase, previous, task_id, showname, prompt, _minutes_since(payload, now),
        )
        print(message, flush=True)
        seen_at = now if prev is None or kind == "change" else prev.get("seen_at", now)
        _save_progress(path, {"phase": phase, "seen_at": seen_at, "spoken_at": now})
    finally:
        _release_lock(held)


def _labels(explicit_name: str, explicit_prompt: str, payload):
    showname = _pick_text(explicit_name, payload, ("showname", "show_name", "model"))
    prompt = _pick_text(explicit_prompt, payload, ("prompt",))
    return showname, prompt


def _ended_text(lang: str, status: str, message: str) -> str:
    chinese = lang == "zh"
    leads = {
        ("zh", "cancelled"): "这条视频已取消。",
        ("zh", "expired"): "这条视频已过期。",
        ("zh", "failed"): "这条视频没有做成。",
        ("en", "cancelled"): "This video was cancelled.",
        ("en", "expired"): "This video expired.",
        ("en", "failed"): "This video did not finish.",
    }
    lead = leads.get(("zh" if chinese else "en", status))
    if lead is None:
        lead = "这条视频没有做成。" if chinese else "This video did not finish."
    if message:
        return f"{lead}{message}"
    return lead


def _fetch(api_key: str, task_id: str):
    url = f"{api_client.get_api_base()}/v1/video/generations/{quote(task_id, safe='')}"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    raw, _status = api_client.api_request("GET", url, headers=headers, timeout=30)
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise RuntimeError("Response is not a JSON object")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check one Vidau video task for a scheduled chat notification."
    )
    parser.add_argument("--task-uuid", required=True, help="Task id from create task response")
    parser.add_argument("--job-name", default="", help="Automation name to remove when the task ends")
    parser.add_argument("--deadline-epoch", type=int, default=0, help="Stop checking after this unix time")
    parser.add_argument("--lang", choices=("en", "zh"), default="en")
    parser.add_argument("--showname", default="", help="Model name to repeat so the chat can match this video")
    parser.add_argument("--prompt", default="", help="User prompt. Only the first 16 characters are shown")
    parser.add_argument("--seen-status", default="", help="Status already told to the user, such as queued or running")
    args = parser.parse_args()

    api_key = api_client.get_api_key()
    task_id = args.task_uuid
    showname, prompt = _labels(args.showname, args.prompt, None)
    if not api_key:
        if args.deadline_epoch and time.time() < args.deadline_epoch:
            print(SILENT)
            return
        detail = (
            "自动查看读不到密钥，先停在这里。视频可能还在做。"
            if args.lang == "zh"
            else "The API key could not be read, so automatic checks stop here. The video may still be processing."
        )
        _finish(args.lang, "failed", task_id, detail, args.job_name, showname, prompt)
        return

    past_deadline = bool(args.deadline_epoch) and time.time() >= args.deadline_epoch
    try:
        payload = _fetch(api_key, task_id)
    except api_client.APIError as exc:
        if exc.code == 404:
            if past_deadline or _repeat_missing(task_id):
                _finish(args.lang, "missing", task_id, "", args.job_name, showname, prompt)
                return
            print(SILENT)
            return
        if exc.code in (401, 403) and (past_deadline or not args.deadline_epoch):
            detail = "API 鉴权失败。" if args.lang == "zh" else "API authentication failed."
            _finish(args.lang, "failed", task_id, detail, args.job_name, showname, prompt)
            return
        if past_deadline:
            _finish(args.lang, "still", task_id, "", args.job_name, showname, prompt)
            return
        print(SILENT)
        return
    except (URLError, UnicodeError, json.JSONDecodeError, RecursionError, RuntimeError):
        if args.deadline_epoch and time.time() >= args.deadline_epoch:
            _finish(args.lang, "still", task_id, "", args.job_name, showname, prompt)
            return
        print(SILENT)
        return

    showname, prompt = _labels(args.showname, args.prompt, payload)
    _clear_missing(task_id)
    status = str(payload.get("status") or "").lower()
    if status == TERMINAL_OK:
        video_url = api_client.video_url(payload)
        if video_url:
            _finish(args.lang, "ready", task_id, video_url, args.job_name, showname, prompt)
            return
        detail = "任务完成了，但没有视频地址。" if args.lang == "zh" else "The task finished without a video link."
        _finish(args.lang, "failed", task_id, detail, args.job_name, showname, prompt)
        return
    if status in TERMINAL_FAIL:
        detail = _ended_text(args.lang, status, api_client.error_text(json.dumps(payload)))
        _finish(args.lang, "failed", task_id, detail, args.job_name, showname, prompt)
        return
    if args.deadline_epoch and time.time() >= args.deadline_epoch:
        _finish(args.lang, "still", task_id, "", args.job_name, showname, prompt)
        return
    _announce_progress(args.lang, task_id, status, payload, args.seen_status, showname, prompt)


if __name__ == "__main__":
    main()
