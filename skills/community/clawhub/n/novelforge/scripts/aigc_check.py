#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Optional AIGC detector (Tencent Zhuque through EdgeOne Makers).

The command is always safe to execute. When the detector is not configured it
returns ``SKIPPED`` without issuing a single network request and without writing
an evidence file, so a gate that reads evidence can never mistake "not measured"
for "passed".

Detector verdicts are advisory by default. A project profile may set
``aigc_check.mode`` to ``blocking`` to make ``check`` exit 1 on ``FAIL``; the
verdict remains diagnostic evidence and does not intercept ``review apply``.
"""

import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

from novelforge_engine.io import append_jsonl, read_json, write_json_atomic
from novelforge_engine.pipeline import find_project_root

SCHEMA = 1
STATE_VERSION = 1
PROVIDER = "tencent-zhuque-text@makers"
DEFAULT_ENDPOINT = "https://ai-gateway.edgeone.link/v1/providers/zhuque-text/classify"
SETUP_HINT = "python3 scripts/aigc_check.py setup"
ENV_KEY = "MAKERS_MODELS_KEY"

DEFAULT_THRESHOLDS = {
    "fail_softmax": 0.80,
    "fail_ai_share": 0.50,
    "warn_softmax": 0.60,
    "warn_ai_share": 0.20,
}
DEFAULT_SEGMENT = {"min_conf": 0.70, "labels": [1, 2]}
DEFAULT_POLICY = {
    "mode": "advisory",
    "on_missing": "skip",
    "sample": "every_chapter",
    "is_merge": False,
    "max_chars": 1500,
    "timeout": 35,
    "retries": 3,
}
EXIT = {"PASS": 0, "FAIL": 1, "SKIPPED": 0, "UNAVAILABLE": 2, "ERROR": 2}
LABEL_NAMES = {0: "human", 1: "ai", 2: "suspected-ai"}


# --------------------------------------------------------------------------
# paths
# --------------------------------------------------------------------------


def aigc_dir(root):
    return Path(root) / ".novelforge" / "aigc"


def state_path(root):
    return aigc_dir(root) / "state.json"


def credentials_path(root):
    return aigc_dir(root) / "credentials.json"


def diagnostics_dir(root):
    return Path(root) / ".novelforge" / "diagnostics"


def evidence_path(root, chapter):
    return diagnostics_dir(root) / (chapter + "-aigc.json")


# --------------------------------------------------------------------------
# detection status (pure decision, no network)
# --------------------------------------------------------------------------


def _skip(reason, hint=""):
    return {
        "configured": False,
        "reason": reason,
        "hint": hint,
        "key": None,
        "key_source": "none",
        "state": None,
    }


def _file_mode(path):
    try:
        return os.stat(str(path)).st_mode
    except OSError:
        return 0


def resolve_key(root, env=None):
    """Resolve the API key: environment wins over the project credential file."""
    env = os.environ if env is None else env
    value = str(env.get(ENV_KEY) or "").strip()
    if value:
        return value, "env"
    path = credentials_path(root)
    if path.is_file() and not path.is_symlink():
        try:
            document = read_json(path)
        except (OSError, ValueError):
            return None, "none"
        if isinstance(document, dict):
            key = str(document.get("api_key") or "").strip()
            if key:
                return key, "file"
    return None, "none"


def detector_status(root, env=None):
    """Decide whether detection can run. Never performs network I/O."""
    root = Path(root).resolve()
    if not (root / ".novelforge" / "state" / "project.json").is_file():
        return _skip("not_initialized", "python3 scripts/novelforgectl.py project init <root>")
    path = state_path(root)
    if not path.is_file():
        return _skip("not_configured", SETUP_HINT)
    try:
        state = read_json(path)
    except (OSError, ValueError):
        return _skip("state_outdated", SETUP_HINT + " --check")
    if (
        not isinstance(state, dict)
        or state.get("schema") != SCHEMA
        or state.get("state_version") != STATE_VERSION
    ):
        return _skip("state_outdated", SETUP_HINT + " --check")
    if state.get("project_root") and str(state["project_root"]) != str(root):
        return _skip("state_foreign", SETUP_HINT)
    if state.get("disabled_at"):
        return _skip("disabled", "python3 scripts/aigc_check.py enable")
    credentials = credentials_path(root)
    if credentials.is_symlink():
        return _skip("insecure_permissions", "凭证文件不得为符号链接：" + str(credentials))
    key, source = resolve_key(root, env)
    if not key:
        return _skip("not_configured", SETUP_HINT)
    if source == "file" and (_file_mode(credentials) & 0o077):
        return _skip("insecure_permissions", "chmod 600 " + str(credentials))
    return {
        "configured": True,
        "reason": "ok",
        "hint": "",
        "key": key,
        "key_source": source,
        "state": state,
    }


def _project_aigc(root):
    """Read the project-level ``aigc_check`` block."""
    path = Path(root) / ".novelforge" / "state" / "project.json"
    try:
        project = read_json(path)
    except (OSError, ValueError):
        return {}
    raw = project.get("aigc_check") if isinstance(project, dict) else None
    return raw if isinstance(raw, dict) else {}


def _number(value):
    """Parse a threshold in [0, 1]; return None when invalid."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number < 0.0 or number > 1.0:
        return None
    return number


def _state_document(root):
    try:
        document = read_json(state_path(root))
    except (OSError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def effective_thresholds(root):
    """Baseline -> calibrated -> project override, with the winning source."""
    project = _project_aigc(root).get("thresholds") or {}
    calibrated = _state_document(root).get("thresholds") or {}
    report = {}
    for key, default in DEFAULT_THRESHOLDS.items():
        if isinstance(project, dict) and key in project and _number(project[key]) is not None:
            report[key] = {"value": _number(project[key]), "source": "project"}
        elif isinstance(calibrated, dict) and key in calibrated and _number(calibrated[key]) is not None:
            report[key] = {"value": _number(calibrated[key]), "source": "calibrated"}
        else:
            report[key] = {"value": float(default), "source": "baseline"}
    return report


def project_policy(root):
    """Read the project-level detector policy. Defaults are advisory."""
    raw = _project_aigc(root)
    policy = dict(DEFAULT_POLICY)
    for name in ("mode", "on_missing", "sample", "is_merge", "max_chars", "timeout", "retries"):
        if raw.get(name) is not None:
            policy[name] = raw[name]
    policy["thresholds"] = {key: item["value"] for key, item in effective_thresholds(root).items()}
    policy["segment"] = {**DEFAULT_SEGMENT, **(raw.get("segment") or {})}
    return policy


def _sample_hit(chapter_path, sample):
    """Whether this chapter is sampled. Unparseable values never skip."""
    text = str(sample or "every_chapter")
    if not text.startswith("every_n:"):
        return True
    try:
        step = int(text.split(":", 1)[1])
    except (IndexError, ValueError):
        return True
    if step <= 1:
        return True
    chapter = Path(chapter_path)
    names = sorted(
        item.name for item in chapter.parent.iterdir() if item.is_file() and item.suffix == chapter.suffix
    )
    try:
        ordinal = names.index(chapter.name)
    except ValueError:
        return True
    return ordinal % step == 0


# --------------------------------------------------------------------------
# response parsing and scoring (pure)
# --------------------------------------------------------------------------


def parse_response(payload):
    """Normalise a sync or async Zhuque payload; raise on anything unusable."""
    if not isinstance(payload, dict):
        raise ValueError("unexpected response type: {}".format(type(payload).__name__))
    body = payload
    if "Output" in payload:
        status = payload.get("Status")
        if status is not None and status != "SUCCEEDED":
            raise ValueError("task status: {}".format(status))
        output = payload.get("Output")
        if isinstance(output, str):
            try:
                body = json.loads(output)
            except ValueError as exc:
                raise ValueError("invalid Output JSON: {}".format(exc)) from exc
        elif isinstance(output, dict):
            body = output
        else:
            raise ValueError("Output must be a JSON string or object")
    if not isinstance(body, dict):
        raise ValueError("response body must be an object")
    if body.get("status") != "success":
        raise ValueError(
            "inference status {!r} msg {!r}".format(body.get("status"), body.get("msg"))
        )
    for field in ("softmax_confidence", "labels_ratio", "segment_labels"):
        if field not in body:
            raise ValueError("response missing field: " + field)
    return body


def labels_ratio(body):
    raw = body.get("labels_ratio") or {}
    if not isinstance(raw, dict):
        return {}
    result = {}
    for key, value in raw.items():
        try:
            result[str(key)] = float(value)
        except (TypeError, ValueError):
            continue
    return result


def ai_share(body):
    ratio = labels_ratio(body)
    return float(ratio.get("1", 0.0)) + float(ratio.get("2", 0.0))


def map_positions_to_lines(text, positions):
    """Map character offsets to 1-based line numbers."""
    starts = [0]
    for index, character in enumerate(text):
        if character == "\n":
            starts.append(index + 1)
    lines = []
    for position in positions:
        try:
            start = int(position[0])
        except (TypeError, ValueError, IndexError):
            start = 0
        lines.append(bisect_right(starts, start))
    return lines


def derive(chunks, text, segment=None):
    """Aggregate chunk bodies into one deterministic derivation.

    ``chunks`` is a list of ``{"body": dict, "offset": int, "length": int}``.
    Overall softmax is the worst chunk; ``ai_share`` is character-weighted.
    """
    segment = {**DEFAULT_SEGMENT, **(segment or {})}
    labels = {int(value) for value in segment.get("labels", [1, 2])}
    min_conf = float(segment.get("min_conf", 0.70))
    softmax = 0.0
    total = 0
    weighted = 0.0
    flagged = []
    for chunk in chunks:
        body = chunk.get("body") or {}
        offset = int(chunk.get("offset") or 0)
        length = int(chunk.get("length") or 0)
        try:
            softmax = max(softmax, float(body.get("softmax_confidence") or 0.0))
        except (TypeError, ValueError):
            pass
        total += length
        weighted += ai_share(body) * length
        for item in body.get("segment_labels") or []:
            if not isinstance(item, dict):
                continue
            try:
                label = int(item.get("label"))
                confidence = float(item.get("conf") or 0.0)
            except (TypeError, ValueError):
                continue
            if label not in labels or confidence < min_conf:
                continue
            # position 是 [起点, 长度]，不是 [起点, 终点]：文档示例 [0, 11] 两种
            # 解释切片相同，无法区分；实测同块内起点首尾相接，故按长度处理。
            position = item.get("position") or [0, 0]
            try:
                start = int(position[0]) + offset
                length = int(position[1])
            except (TypeError, ValueError, IndexError):
                start = offset
                length = 0
            end = start + max(0, length)
            excerpt = _excerpt(text, start, end)
            flagged.append(
                {
                    "order": item.get("order"),
                    "line": map_positions_to_lines(text, [(start, end)])[0],
                    "label": label,
                    "conf": round(confidence, 4),
                    "excerpt": excerpt,
                }
            )
    flagged.sort(key=lambda entry: (-entry["conf"], entry["line"]))
    return {
        "softmax": round(softmax, 4),
        "ai_share": round(weighted / total, 4) if total else 0.0,
        "flagged_segments": flagged,
    }


def judge(derived_values, thresholds=None):
    """Measurement only: PASS / WARNING / FAIL. Policy decides the gate."""
    limits = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    softmax = float(derived_values.get("softmax") or 0.0)
    share = float(derived_values.get("ai_share") or 0.0)
    if softmax >= float(limits["fail_softmax"]) or share >= float(limits["fail_ai_share"]):
        return "FAIL"
    if softmax >= float(limits["warn_softmax"]) or share >= float(limits["warn_ai_share"]):
        return "WARNING"
    return "PASS"


def gate_status(verdict, mode):
    """Advisory mode reports FAIL without closing the gate."""
    if verdict == "FAIL" and str(mode) == "blocking":
        return "FAIL"
    return "PASS"


def _paragraph_spans(text):
    """Spans that end right after a blank line. Never splits a paragraph."""
    spans = []
    start = 0
    for match in re.finditer(r"\n[ \t]*\n", text):
        spans.append((start, match.end()))
        start = match.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def _sentence_spans(text, start, end):
    """Split one oversized paragraph at sentence terminators."""
    spans = []
    cursor = start
    for match in re.finditer(r"[。！？!?…]+[”’\"』」]*", text[start:end]):
        spans.append((cursor, start + match.end()))
        cursor = start + match.end()
    if cursor < end:
        spans.append((cursor, end))
    return spans


def _hard_spans(start, end, limit):
    return [(index, min(index + limit, end)) for index in range(start, end, limit)]


def _rebalance_tail(text, spans, limit, min_tail):
    """避免块尾只剩几个字：从上一块末尾搬自然段过来。"""
    while len(spans) > 1 and spans[-1][1] - spans[-1][0] < min_tail:
        previous_start, previous_end = spans[-2]
        cut = text.rfind("\n\n", previous_start, previous_end - 1)
        if cut < 0 or cut + 2 <= previous_start:
            break
        if spans[-1][1] - (cut + 2) > limit:
            break
        spans[-2] = (previous_start, cut + 2)
        spans[-1] = (cut + 2, spans[-1][1])
    return spans


def _excerpt(text, start, end, width=80, min_len=12):
    """摘录对齐自然段；过短的对话段向后续段扩展，保证有上下文。"""
    begin = text.rfind("\n\n", 0, start)
    begin = 0 if begin < 0 else begin + 2
    finish = text.find("\n\n", start)
    finish = len(text) if finish < 0 else finish
    while finish - begin < min_len:
        previous = text.rfind("\n\n", 0, max(0, begin - 2))
        if previous >= 0:
            begin = previous + 2
            continue
        following = text.find("\n\n", finish + 2)
        if following < 0:
            finish = len(text)
            break
        finish = following
    excerpt = text[begin:finish].strip().replace("\n", " ")
    if not excerpt:
        excerpt = text[start:end].strip().replace("\n", " ")
    return excerpt[:width]


def chunk_text(text, limit=1500):
    """Pack whole paragraphs up to ``limit`` without changing any character.

    Paragraphs are separated by blank lines. An oversized paragraph falls back
    to sentence terminators, and a single oversized sentence to a hard cut, so
    a chunk boundary never lands inside a sentence.
    """
    limit = max(200, int(limit or 1500))
    if len(text) <= limit:
        return [(0, text)]
    spans = []
    current = None
    for start, end in _paragraph_spans(text):
        pieces = _sentence_spans(text, start, end) if end - start > limit else [(start, end)]
        for piece_start, piece_end in pieces:
            if piece_end - piece_start > limit:
                piece_spans = _hard_spans(piece_start, piece_end, limit)
            else:
                piece_spans = [(piece_start, piece_end)]
            for span_start, span_end in piece_spans:
                if current is None:
                    current = (span_start, span_end)
                elif span_end - current[0] <= limit:
                    current = (current[0], span_end)
                else:
                    spans.append(current)
                    current = (span_start, span_end)
    if current is not None:
        spans.append(current)
    spans = _rebalance_tail(text, spans, limit, min(200, max(60, limit // 4)))
    return [(start, text[start:end]) for start, end in spans]


# --------------------------------------------------------------------------
# evidence
# --------------------------------------------------------------------------


def _now():
    return datetime.now(timezone.utc).isoformat()


def _month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def text_hash(text):
    from novelforge_engine.io import sha256_text

    return sha256_text(text)


def read_evidence(root, chapter):
    path = evidence_path(root, chapter)
    if not path.is_file():
        return None
    try:
        document = read_json(path)
    except (OSError, ValueError):
        return None
    return document if isinstance(document, dict) else None


def evidence_is_fresh(evidence, text):
    return bool(evidence) and evidence.get("text_sha256") == text_hash(text)


def build_evidence(chapter, text, chunks, bodies, policy, derived, verdict, latency_ms, usage):
    return {
        "schema": SCHEMA,
        "kind": "aigc",
        "chapter": chapter,
        "text_sha256": text_hash(text),
        "text_chars": len(text),
        "provider": PROVIDER,
        "endpoint": policy.get("endpoint") or DEFAULT_ENDPOINT,
        "request": {
            "is_merge": bool(policy.get("is_merge", False)),
            "chunks": [{"offset": offset, "length": len(body)} for offset, body in chunks],
        },
        "raw": bodies,
        "derived": derived,
        "verdict": verdict,
        "status": gate_status(verdict, policy.get("mode", "advisory")),
        "policy_snapshot": {
            "mode": policy.get("mode", "advisory"),
            "thresholds": policy.get("thresholds") or DEFAULT_THRESHOLDS,
            "segment": policy.get("segment") or DEFAULT_SEGMENT,
        },
        "usage": {"makers_models_usage": int(usage or 0)},
        "fetched_at": _now(),
        "latency_ms": int(latency_ms or 0),
    }


# --------------------------------------------------------------------------
# transport
# --------------------------------------------------------------------------


def post(endpoint, key, payload, timeout=35, retries=3):
    """POST one classify request with backoff. Returns the parsed body."""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    attempts = max(0, int(retries))
    last_error = None
    for attempt in range(attempts + 1):
        request = urllib.request.Request(
            endpoint,
            data=data,
            method="POST",
            headers={
                "Authorization": "Bearer " + str(key),
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return parse_response(json.loads(response.read().decode("utf-8")))
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise ValueError("invalid api key（新建 Key 需等 1–2 分钟生效）") from exc
            if exc.code == 403:
                raise ValueError("provider_not_allowed：provider 应为 zhuque-text") from exc
            if exc.code == 429 or 500 <= exc.code < 600:
                last_error = exc
                if attempt < attempts:
                    time.sleep(min(2 ** attempt, 8) + random.random())
                    continue
            raise
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(min(2 ** attempt, 8) + random.random())
                continue
            raise
    raise last_error if last_error else RuntimeError("request failed")


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------


def _emit(result, code=None):
    if code is None:
        code = EXIT.get(str(result.get("status")), 2)
    if _JSON:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        # 跳过/不可用/错误必须始终可见，否则“未配置”会退化成“静默通过”。
        if str(result.get("status")) in ("SKIPPED", "UNAVAILABLE", "ERROR"):
            _print_human(result)
    else:
        _print_human(result)
    return code


def _print_human(result):
    status = str(result.get("status") or "")
    if status == "SKIPPED":
        print("[aigc-check] 已跳过：{}".format(result.get("reason")), file=sys.stderr)
        if result.get("hint"):
            print("[aigc-check] 配置：{}".format(result["hint"]), file=sys.stderr)
        return
    if status == "UNAVAILABLE":
        print("[aigc-check] 检测不可用：{}".format(result.get("reason")), file=sys.stderr)
        return
    if status == "ERROR":
        print("[aigc-check] 错误：{}".format(result.get("reason")), file=sys.stderr)
        if result.get("hint"):
            print("[aigc-check] 修复：{}".format(result["hint"]), file=sys.stderr)
        return
    if result.get("verdict") is None:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    derived = result.get("derived") or {}
    print(
        "[aigc] {}  {}  softmax={:.2f}  ai_share={:.2f}  ({} 字 / {} 块 / {}ms)".format(
            result.get("chapter"),
            result.get("verdict"),
            float(derived.get("softmax") or 0.0),
            float(derived.get("ai_share") or 0.0),
            result.get("text_chars") or 0,
            len((result.get("request") or {}).get("chunks") or []),
            result.get("latency_ms") or 0,
        )
    )
    for item in (derived.get("flagged_segments") or [])[:10]:
        print(
            "  第 {} 行  label={}  conf={:.2f}  「{}」".format(
                item.get("line"), item.get("label"), float(item.get("conf") or 0.0), item.get("excerpt")
            )
        )
    if result.get("verdict") == "FAIL" and str(result.get("status")) != "FAIL":
        print("  （advisory 模式：不阻塞交付）")


def _report(evidence, source="live"):
    return {
        "status": evidence.get("status", "PASS"),
        "verdict": evidence.get("verdict"),
        "chapter": evidence.get("chapter"),
        "source": source,
        "derived": evidence.get("derived") or {},
        "request": evidence.get("request") or {},
        "text_chars": evidence.get("text_chars"),
        "latency_ms": evidence.get("latency_ms"),
        "hint": "",
    }


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------


def _ensure_gitignore(root):
    root = Path(root)
    if not (root / ".git").exists():
        return "skipped"
    path = root / ".gitignore"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if any(line.strip() in (".novelforge/", ".novelforge") for line in text.splitlines()):
        return "unchanged"
    addition = "" if not text or text.endswith("\n") else "\n"
    path.write_text(text + addition + ".novelforge/\n", encoding="utf-8")
    return "appended"


def _write_credentials(root, key):
    path = credentials_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("凭证文件不得为符号链接：" + str(path))
    document = {
        "schema": SCHEMA,
        "api_key": key,
        "key_masked": key[:3] + "…" + key[-4:] if len(key) > 8 else "…",
        "created_at": _now(),
    }
    write_json_atomic(path, document)
    os.chmod(str(path), 0o600)
    return path


def cmd_setup(args):
    root = Path(args.root or Path.cwd()).resolve()
    if not (root / ".novelforge" / "state" / "project.json").is_file():
        return _emit(
            {
                "status": "ERROR",
                "reason": "not_initialized",
                "hint": "python3 scripts/novelforgectl.py project init " + str(root),
            },
            2,
        )
    env = os.environ
    key = str(args.key or "").strip()
    source = "file" if key else "env"
    if not key:
        key = str(env.get(ENV_KEY) or "").strip()
        if not key:
            return _emit(
                {
                    "status": "ERROR",
                    "reason": "missing_key",
                    "hint": "使用 --key 或 export {} = ...".format(ENV_KEY),
                },
                2,
            )
    if source == "file" and args.no_gitignore:
        return _emit(
            {
                "status": "ERROR",
                "reason": "gitignore_required",
                "hint": "改用 export {}=... 或去掉 --no-gitignore".format(ENV_KEY),
            },
            2,
        )
    verification = {"ok": False, "latency_ms": 0}
    if not args.no_verify:
        started = time.time()
        try:
            post(DEFAULT_ENDPOINT, key, {"text": "hello world", "is_merge": True}, timeout=30, retries=1)
        except (ValueError, urllib.error.URLError, TimeoutError, OSError) as exc:
            return _emit({"status": "ERROR", "reason": "verify_failed", "hint": str(exc)}, 2)
        verification = {"ok": True, "latency_ms": int((time.time() - started) * 1000)}
    gitignore = _ensure_gitignore(root)
    if source == "file":
        _write_credentials(root, key)
    write_json_atomic(
        state_path(root),
        {
            "schema": SCHEMA,
            "state_version": STATE_VERSION,
            "provider": PROVIDER,
            "endpoint": DEFAULT_ENDPOINT,
            "project_root": str(root),
            "configured": True,
            "key_source": source,
            "key_masked": (key[:3] + "…" + key[-4:]) if len(key) > 8 else "…",
            "verified_at": _now() if verification["ok"] else None,
            "verify": verification,
            "calibrated": False,
            "thresholds": None,
            "disabled_at": None,
            "usage": {"month": _month(), "total_tokens": 0},
        },
    )
    return _emit(
        {
            "status": "PASS",
            "configured": True,
            "key_source": source,
            "gitignore": gitignore,
            "verify": verification,
            "state": str(state_path(root)),
            "hint": "下一步（可选）: python3 scripts/aigc_check.py calibrate --human a.md --ai x.md",
        },
        0,
    )


def cmd_status(args):
    root = Path(args.root or Path.cwd()).resolve()
    detection = detector_status(root)
    report = {
        "status": "PASS",
        "configured": detection["configured"],
        "reason": detection["reason"],
        "hint": detection["hint"],
        "project_root": str(root),
    }
    state = detection["state"] or {}
    if state:
        report.update(
            {
                "key_source": state.get("key_source"),
                "key_masked": state.get("key_masked"),
                "verified_at": state.get("verified_at"),
                "verify": state.get("verify"),
                "calibrated": bool(state.get("calibrated")),
                "usage": state.get("usage"),
                "disabled_at": state.get("disabled_at"),
            }
        )
    return _emit(report, 0)


def _detect(root, chapter_path, detection, policy):
    text = Path(chapter_path).read_text(encoding="utf-8")
    pieces = chunk_text(text, policy.get("max_chars", 1500))
    endpoint = str((detection.get("state") or {}).get("endpoint") or DEFAULT_ENDPOINT)
    bodies = []
    started = time.time()
    usage = 0
    for _offset, piece in pieces:
        body = post(
            endpoint,
            detection["key"],
            {"text": piece, "is_merge": bool(policy.get("is_merge", False))},
            timeout=policy.get("timeout", 35),
            retries=policy.get("retries", 3),
        )
        bodies.append(body)
        counted = body.get("makers_models_usage")
        if isinstance(counted, dict):
            usage += int(counted.get("total_tokens") or 0)
    latency = int((time.time() - started) * 1000)
    chunks = [{"body": body, "offset": offset, "length": len(piece)} for (offset, piece), body in zip(pieces, bodies)]
    derived = derive(chunks, text, policy.get("segment"))
    verdict = judge(derived, policy.get("thresholds"))
    evidence = build_evidence(
        Path(chapter_path).stem, text, pieces, bodies, policy, derived, verdict, latency, usage
    )
    return evidence, usage


def _accumulate_usage(root, state, usage):
    if not usage:
        return
    current = _month()
    previous = (state or {}).get("usage") or {}
    total = int(previous.get("total_tokens") or 0) if previous.get("month") == current else 0
    document = dict(state or {})
    document["usage"] = {"month": current, "total_tokens": total + int(usage)}
    write_json_atomic(state_path(root), document)


def cmd_check(args):
    chapter_path = Path(args.chapter)
    chapter = chapter_path.stem
    if not chapter_path.is_file():
        return _emit(
            {"status": "ERROR", "reason": "missing_file", "hint": str(chapter_path), "chapter": chapter}, 2
        )
    root = Path(find_project_root(chapter_path)).resolve()
    detection = detector_status(root)
    if not detection["configured"]:
        return _emit({"status": "SKIPPED", "chapter": chapter, **detection}, EXIT["SKIPPED"])
    policy = project_policy(root)
    if not _sample_hit(chapter_path, policy.get("sample")):
        return _emit(
            {
                "status": "SKIPPED",
                "chapter": chapter,
                "reason": "sample_miss",
                "hint": "sample={}".format(policy.get("sample")),
                "configured": True,
                "key_source": detection["key_source"],
            },
            EXIT["SKIPPED"],
        )
    text = chapter_path.read_text(encoding="utf-8")
    if not args.refresh:
        cached = read_evidence(root, chapter)
        if cached is not None and evidence_is_fresh(cached, text):
            return _emit(_report(cached, source="cache"), EXIT.get(str(cached.get("status")), 0))
    if args.dry_run:
        pieces = chunk_text(text, policy.get("max_chars", 1500))
        return _emit(
            {
                "status": "PASS",
                "chapter": chapter,
                "source": "dry-run",
                "text_chars": len(text),
                "chunks": len(pieces),
                "endpoint": (detection.get("state") or {}).get("endpoint") or DEFAULT_ENDPOINT,
            },
            0,
        )
    try:
        evidence, usage = _detect(root, chapter_path, detection, policy)
    except ValueError as exc:
        return _emit({"status": "ERROR", "chapter": chapter, "reason": str(exc), "hint": "检查 Key / provider"}, 2)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return _emit(
            {"status": "UNAVAILABLE", "chapter": chapter, "reason": str(exc), "hint": "稍后重试；不阻塞交付"},
            EXIT["UNAVAILABLE"],
        )
    write_json_atomic(evidence_path(root, chapter), evidence)
    _accumulate_usage(root, detection.get("state") or {}, usage)
    append_jsonl(
        Path(root) / ".novelforge" / "audit.jsonl",
        {
            "event": "aigc_checked",
            "chapter": chapter,
            "verdict": evidence["verdict"],
            "status": evidence["status"],
            "source_hash": evidence["text_sha256"],
            "at": _now(),
        },
    )
    result = _report(evidence)
    result["evidence"] = str(evidence_path(root, chapter))
    return _emit(result, EXIT.get(str(evidence["status"]), 0))


def cmd_rejudge(args):
    """Recompute the verdict from stored raw bodies. Never touches the network."""
    chapter_path = Path(args.chapter)
    chapter = chapter_path.stem
    root = Path(find_project_root(chapter_path)).resolve()
    evidence = read_evidence(root, chapter)
    if evidence is None:
        return _emit(
            {"status": "ERROR", "chapter": chapter, "reason": "missing_evidence", "hint": SETUP_HINT}, 2
        )
    text = chapter_path.read_text(encoding="utf-8")
    if not evidence_is_fresh(evidence, text):
        return _emit(
            {
                "status": "ERROR",
                "chapter": chapter,
                "reason": "stale_evidence",
                "hint": "正文已改动，请重新 check --refresh",
            },
            2,
        )
    policy = project_policy(root)
    request = evidence.get("request") or {}
    meta = [item for item in request.get("chunks") or [] if isinstance(item, dict)]
    offsets = [int(item.get("offset") or 0) for item in meta]
    lengths = [int(item.get("length") or 0) for item in meta]
    bodies = evidence.get("raw") or []
    chunks = [
        {"body": body, "offset": offset, "length": length}
        for body, offset, length in zip(bodies, offsets, lengths)
    ]
    derived = derive(chunks, text, policy.get("segment"))
    verdict = judge(derived, policy.get("thresholds"))
    evidence["derived"] = derived
    evidence["verdict"] = verdict
    evidence["status"] = gate_status(verdict, policy.get("mode", "advisory"))
    write_json_atomic(evidence_path(root, chapter), evidence)
    result = _report(evidence, source="rejudge")
    result["evidence"] = str(evidence_path(root, chapter))
    return _emit(result, EXIT.get(str(evidence["status"]), 0))


def cmd_disable(args):
    root = Path(args.root or Path.cwd()).resolve()
    detection = detector_status(root)
    if not detection["configured"] and detection["reason"] != "disabled":
        return _emit({"status": "SKIPPED", "reason": detection["reason"], "hint": detection["hint"]}, 0)
    document = dict(detection["state"] or {})
    document["disabled_at"] = _now()
    write_json_atomic(state_path(root), document)
    return _emit({"status": "PASS", "disabled_at": document["disabled_at"]}, 0)


def cmd_enable(args):
    root = Path(args.root or Path.cwd()).resolve()
    path = state_path(root)
    if not path.is_file():
        return _emit({"status": "SKIPPED", "reason": "not_configured", "hint": SETUP_HINT}, 0)
    document = read_json(path)
    document["disabled_at"] = None
    write_json_atomic(path, document)
    return _emit({"status": "PASS", "disabled_at": None}, 0)


def cmd_budget(args):
    root = Path(args.root or Path.cwd()).resolve()
    path = state_path(root)
    if not path.is_file():
        return _emit({"status": "SKIPPED", "reason": "not_configured", "hint": SETUP_HINT}, 0)
    document = read_json(path)
    usage = document.get("usage") or {}
    return _emit(
        {
            "status": "PASS",
            "month": usage.get("month"),
            "total_tokens": int(usage.get("total_tokens") or 0),
            "monthly_quota": 500000,
            "remaining_tokens": max(0, 500000 - int(usage.get("total_tokens") or 0)),
            "calibrated": bool(document.get("calibrated")),
        },
        0,
    )


def _measure_file(root, path, detection, policy):
    evidence, _usage = _detect(root, path, detection, policy)
    return evidence["derived"]


def cmd_thresholds(args):
    """Inspect or change the baseline judgement values."""
    root = Path(args.root or Path.cwd()).resolve()
    project_file = Path(root) / ".novelforge" / "state" / "project.json"
    if not project_file.is_file():
        return _emit(
            {"status": "ERROR", "reason": "not_initialized",
             "hint": "python3 scripts/novelforgectl.py project init " + str(root)},
            2,
        )
    project = read_json(project_file)
    if not isinstance(project, dict):
        project = {}
    section = project.get("aigc_check")
    if not isinstance(section, dict):
        section = {}
        project["aigc_check"] = section

    if args.reset:
        section.pop("thresholds", None)
        write_json_atomic(project_file, project)
        return _emit({"status": "PASS", "reset": True,
                      "thresholds": effective_thresholds(root)}, 0)

    if args.set:
        current = dict(section.get("thresholds") or {})
        for item in args.set:
            if "=" not in item:
                return _emit({"status": "ERROR", "reason": "invalid_assignment",
                              "hint": "--set key=value"}, 2)
            name, value = item.split("=", 1)
            name = name.strip()
            if name not in DEFAULT_THRESHOLDS:
                return _emit({"status": "ERROR", "reason": "unknown_threshold",
                              "hint": ", ".join(DEFAULT_THRESHOLDS)}, 2)
            number = _number(value)
            if number is None:
                return _emit({"status": "ERROR", "reason": "out_of_range",
                              "hint": "{} 必须为 [0, 1] 内的数字".format(name)}, 2)
            current[name] = number
        merged = {key: item["value"] for key, item in effective_thresholds(root).items()}
        merged.update(current)
        problems = []
        if merged["warn_softmax"] > merged["fail_softmax"]:
            problems.append("warn_softmax 不得大于 fail_softmax")
        if merged["warn_ai_share"] > merged["fail_ai_share"]:
            problems.append("warn_ai_share 不得大于 fail_ai_share")
        if problems:
            return _emit({"status": "ERROR", "reason": "inconsistent",
                          "hint": "；".join(problems)}, 2)
        section["thresholds"] = current
        write_json_atomic(project_file, project)

    return _emit({"status": "PASS", "thresholds": effective_thresholds(root)}, 0)


def cmd_calibrate(args):
    root = Path(args.root or Path.cwd()).resolve()
    detection = detector_status(root)
    if not detection["configured"]:
        return _emit({"status": "SKIPPED", "reason": detection["reason"], "hint": detection["hint"]}, 0)
    policy = project_policy(root)
    human = [Path(item) for item in str(args.human or "").split(",") if item.strip()]
    synthetic = [Path(item) for item in str(args.ai or "").split(",") if item.strip()]
    if not human or not synthetic:
        return _emit(
            {"status": "ERROR", "reason": "missing_samples", "hint": "--human a.md,b.md --ai x.md,y.md"}, 2
        )
    try:
        human_scores = [_measure_file(root, path, detection, policy)["softmax"] for path in human]
        synthetic_scores = [_measure_file(root, path, detection, policy)["softmax"] for path in synthetic]
    except (ValueError, urllib.error.URLError, TimeoutError, OSError) as exc:
        return _emit({"status": "UNAVAILABLE", "reason": str(exc), "hint": "稍后重试"}, EXIT["UNAVAILABLE"])
    low = max(human_scores)
    high = min(synthetic_scores)
    separation = high - low
    suggested = {
        "warn_softmax": round(max(0.0, min(1.0, low + separation / 3)), 2),
        "fail_softmax": round(max(0.0, min(1.0, low + separation * 2 / 3)), 2),
    }
    result = {
        "status": "PASS" if separation > 0 else "WARNING",
        "human_softmax": human_scores,
        "ai_softmax": synthetic_scores,
        "separation": round(separation, 4),
        "suggested": suggested,
    }
    if args.write:
        document = dict(detection["state"] or {})
        document["calibrated"] = True
        document["thresholds"] = suggested
        write_json_atomic(state_path(root), document)
        result["written"] = str(state_path(root))
    return _emit(result, 0)


# --------------------------------------------------------------------------
# cli
# --------------------------------------------------------------------------


def build_parser():
    parser = argparse.ArgumentParser(prog="aigc_check", description="可选 AIGC 检测（腾讯朱雀）")
    sub = parser.add_subparsers(dest="command")

    setup = sub.add_parser("setup", help="一键配置检测器")
    setup.add_argument("--root", default="")
    setup.add_argument("--key", default="")
    setup.add_argument("--no-verify", action="store_true")
    setup.add_argument("--no-gitignore", action="store_true")

    status = sub.add_parser("status", help="查看配置与用量")
    status.add_argument("--root", default="")

    check = sub.add_parser("check", help="检测章节正文")
    check.add_argument("chapter")
    check.add_argument("--refresh", action="store_true")
    check.add_argument("--dry-run", action="store_true")

    rejudge = sub.add_parser("rejudge", help="零请求重判既有证据")
    rejudge.add_argument("chapter")

    disable = sub.add_parser("disable", help="关闭检测")
    disable.add_argument("--root", default="")

    enable = sub.add_parser("enable", help="重新开启检测")
    enable.add_argument("--root", default="")

    budget = sub.add_parser("budget", help="本月用量")
    budget.add_argument("--root", default="")

    thresholds = sub.add_parser("thresholds", help="查看/修改基础判定值")
    thresholds.add_argument("--root", default="")
    thresholds.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    thresholds.add_argument("--reset", action="store_true")

    calibrate = sub.add_parser("calibrate", help="阈值标定")
    calibrate.add_argument("--root", default="")
    calibrate.add_argument("--human", default="")
    calibrate.add_argument("--ai", default="")
    calibrate.add_argument("--write", action="store_true")

    for item in (setup, status, check, rejudge, disable, enable, budget, thresholds, calibrate):
        item.add_argument("--json", action="store_true", dest="as_json")
    return parser


def main(argv=None):
    global _JSON
    parser = build_parser()
    args = parser.parse_args(argv)
    _JSON = bool(getattr(args, "as_json", False))
    handlers = {
        "setup": cmd_setup,
        "status": cmd_status,
        "check": cmd_check,
        "rejudge": cmd_rejudge,
        "disable": cmd_disable,
        "enable": cmd_enable,
        "budget": cmd_budget,
        "thresholds": cmd_thresholds,
        "calibrate": cmd_calibrate,
    }
    handler = handlers.get(args.command)
    if handler is None:
        parser.error("a command is required")
    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
