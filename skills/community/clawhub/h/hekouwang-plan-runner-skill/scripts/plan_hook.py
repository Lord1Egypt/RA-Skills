#!/usr/bin/env python3
"""Plan Runner 宿主 Hook 处理器（方案 B，配合 plan_check.py 使用）。

只拦截带 `<!-- plan-runner: v0.5-strict -->` 标记的 Plan 文件；旧格式历史计划一律放行。
整体 fail-open：任何内部异常或脚本缺失都不阻塞宿主会话；只有「确认存在 strict Plan 校验错误且未触发熔断」才返回阻断/纠错反馈。
状态文件：默认写入系统临时目录（可用 --state-dir 指定），文件名 sess-<sha256前24位>.json（0600），内容含触碰过的 Plan 路径与错误指纹计数，不含 Plan 正文或提示词；仅在本工具状态文件超过 200 个时清理 48 小时前的旧状态文件，不删除目录内其他文件。

用法：
  python3 plan_hook.py post --host <kimi|codebuddy|qwen|cursor|grok|codex> [--state-dir DIR] [--max-blocks N]
  python3 plan_hook.py stop --host <...> [--state-dir DIR] [--max-blocks N]

协议依据（均已从官方文档或本机二进制核实）：
  kimi       : settings 来自 ~/.kimi-code/config.toml [[hooks]]；PostToolUse 用 updatedToolOutput；Stop 用 exit 2 + stderr（stop_hook_active 原生防循环）
  codebuddy  : settings.json hooks；PostToolUse 用 hookSpecificOutput.additionalContext；Stop 用 {"decision":"block","reason":...}
  qwen       : ~/.qwen/settings.json hooks；PostToolUse 用 additionalContext；Stop 基类判定 decision=="deny"，reason 取 stopReason||reason
  cursor     : ~/.cursor/hooks.json（version 1，扁平 {command, loop_limit}）；postToolUse 用 additional_context；stop 用 {"followup_message":...}，loop_limit 原生限制
  grok       : ~/.grok/hooks/*.json（PostToolUse 无阻断，用 additionalContext；Stop 支持 decision:"block" + reason）
  codex      : ~/.codex/hooks.json；PostToolUse 与 Stop 均支持 {"decision":"block","reason":...}（官方文档确认）
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_check  # noqa: E402

HOSTS = ("kimi", "codebuddy", "qwen", "cursor", "grok", "codex")
PATCH_PATH_RE = re.compile(r"(?:\*{3}\s*(?:Add|Update)\s+File:\s*|\*{3}\s*Move\s+to:\s*)([^\n\r]+)")
PLAN_PATH_TOKEN_RE = re.compile(r"[^\s'\"`<>]*\.plan-runner/[^\s'\"`<>]*\.md")
STATE_FILE_RE = re.compile(r"^sess-[0-9a-f]{24}(?:\.json|\.tmp\.\d+)$")


def read_payload() -> dict:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


def normalize_path_candidate(raw: str, bases: list[str]) -> list[Path]:
    s = raw.strip().strip('"\'')
    if not s or s.startswith("-"):
        return []
    if s.startswith("file://"):
        s = s[len("file://"):]
    s = os.path.expanduser(s)
    out = []
    if os.path.isabs(s):
        out.append(Path(s))
    else:
        for b in bases:
            if b:
                out.append(Path(b) / s)
    return out


def extract_plan_paths(payload: dict) -> list[Path]:
    cwd = payload.get("cwd") or payload.get("workspaceRoot") or payload.get("workspace_root") or os.getcwd()
    bases = [cwd, payload.get("workspaceRoot"), os.getcwd()]
    ti = payload.get("tool_input")
    if not isinstance(ti, dict):
        ti = payload.get("toolInput") if isinstance(payload.get("toolInput"), dict) else {}

    raw_candidates = []
    for key in ("file_path", "filePath", "path", "target_file"):
        v = ti.get(key)
        if isinstance(v, str):
            raw_candidates.append(v)
    for key in ("resolvedPath", "file_path"):
        v = payload.get(key)
        if isinstance(v, str):
            raw_candidates.append(v)

    # apply_patch 文本 / Bash 命令里的 .plan-runner/*.md 路径
    cmd_parts = []
    for key in ("command", "patch"):
        v = ti.get(key)
        if isinstance(v, str):
            cmd_parts.append(v)
    for text in cmd_parts:
        for m in PATCH_PATH_RE.finditer(text):
            raw_candidates.append(m.group(1).strip())
        for m in PLAN_PATH_TOKEN_RE.finditer(text):
            # 去掉 shell 重定向尾随标点
            token = m.group(0).rstrip(";,)")
            raw_candidates.append(token)

    found = []
    seen = set()
    for rc in raw_candidates:
        for cand in normalize_path_candidate(rc, bases):
            try:
                resolved = Path(os.path.abspath(str(cand)))
            except OSError:
                continue
            key = str(resolved)
            if key in seen:
                continue
            seen.add(key)
            if ".plan-runner" in resolved.parts and resolved.suffix == ".md":
                found.append(resolved)
    return found


def read_strict_text(p: Path) -> str | None:
    try:
        if not p.is_file() or not plan_check.is_strict_plan_path(p):
            return None
        text = p.read_text(encoding="utf-8")
        if not plan_check.has_strict_tag(text):
            return None
        return text
    except (OSError, UnicodeError):
        return None


def check_files(paths: list[Path]) -> tuple[list, list]:
    """返回 (错误 Finding 列表, 实际检查的文件路径列表)。按 path:code:line 排序便于指纹稳定。"""
    errors = []
    checked = []
    for p in paths:
        text = read_strict_text(p)
        if text is None:
            continue
        analysis = plan_check.parse_text(text, str(p))
        checked.append(p)
        for f in analysis.findings:
            if f.severity == "error":
                errors.append(f)
    errors.sort(key=lambda f: (f.file, f.code, f.line))
    return errors, checked


def format_message(errors: list, max_items: int = 12) -> str:
    lines = [
        "[plan-runner 门禁] Plan 一致性校验未通过。请先修复以下问题再继续执行或结束汇报，不要在错误未消除时宣称 Plan 已同步：",
    ]
    for f in errors[:max_items]:
        loc = Path(f.file).name if f.file else "<plan>"
        pos = f":{f.line}" if f.line else ""
        lines.append(f"- {f.code} {loc}{pos}：{f.message}")
    if len(errors) > max_items:
        lines.append(f"- 其余 {len(errors) - max_items} 条错误请运行下方只读命令查看完整列表")
    script_dir = Path(__file__).resolve().parent
    sample_files = sorted({f.file for f in errors if f.file})[:1]
    target = sample_files[0] if sample_files else ".plan-runner"
    lines.append(f"自检命令：python3 \"{script_dir / 'plan_check.py'}\" check \"{target}\" --json")
    if any(f.code == "PR004" for f in errors):
        lines.append(
            f"PR004 修复方法：整段重写 ## Agent 执行 Prompt 的代码块全文（禁止只改几行），然后运行 python3 \"{script_dir / 'plan_check.py'}\" refresh-hash \"{target}\""
        )
    msg = "\n".join(lines)
    return msg[:3600]


def find_workspace_plan_runner(payload: dict) -> Path | None:
    start = payload.get("cwd") or payload.get("workspaceRoot") or os.getcwd()
    cur = Path(start)
    for _ in range(10):
        candidate = cur / ".plan-runner"
        if candidate.is_dir():
            return candidate
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


class SessionState:
    def __init__(self, payload: dict, state_dir: Path | None):
        sid = str(payload.get("session_id") or payload.get("sessionId") or f"ppid-{os.getppid()}")
        cwd = str(payload.get("cwd") or payload.get("workspaceRoot") or os.getcwd())
        key = hashlib.sha256(f"{sid}|{cwd}".encode("utf-8")).hexdigest()[:24]
        self.dir = state_dir or (Path(tempfile.gettempdir()) / "hekouwang-plan-runner-gate")
        self.path = self.dir / f"sess-{key}.json"
        self.data = {"touched": [], "last_fp": "", "blocks": 0, "released": False}

    def load(self):
        try:
            if self.path.is_file():
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.data.update(data)
        except (OSError, ValueError):
            pass
        return self

    def save(self):
        try:
            if not self.dir.exists():
                self.dir.mkdir(parents=True, mode=0o700)
                os.chmod(self.dir, 0o700)
            self.data["ts"] = time.time()
            tmp = self.path.with_suffix(f".tmp.{os.getpid()}")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except OSError:
            pass
        self.cleanup_old()

    def cleanup_old(self):
        """只清理本工具自己创建的旧状态文件 sess-<24位哈希>.json（含 .tmp.<pid>）；目录内其他文件与目录一律不碰。"""
        try:
            now = time.time()
            cutoff = now - 48 * 3600
            owned = []
            for e in self.dir.iterdir():
                if not STATE_FILE_RE.match(e.name):
                    continue
                try:
                    if e.is_symlink() or not e.is_file():
                        continue
                    owned.append((e.stat().st_mtime, e))
                except OSError:
                    continue
            if len(owned) <= 200:
                return
            for mtime, e in sorted(owned, key=lambda x: x[0])[:300]:
                if mtime < cutoff:
                    try:
                        e.unlink()
                    except OSError:
                        pass
        except OSError:
            pass

    def add_touched(self, paths: list[Path]):
        cur = [p for p in self.data.get("touched", []) if isinstance(p, str)]
        for p in paths:
            s = str(p)
            if s not in cur:
                cur.append(s)
        self.data["touched"] = cur[-40:]


def emit_post(host: str, msg: str, payload: dict):
    if host == "kimi":
        orig = payload.get("tool_response")
        orig_text = orig if isinstance(orig, str) else ("工具已执行（结果非纯文本）")
        if len(orig_text) > 4000:
            orig_text = orig_text[:4000] + "\n…（原输出过长已截断）"
        out = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": f"{orig_text}\n\n{msg}"}}
    elif host == "cursor":
        out = {"additional_context": msg}
    elif host == "codex":
        out = {"decision": "block", "reason": msg}
    else:
        # codebuddy / qwen / grok 均支持 additionalContext（已从二进制/内嵌文档确认）
        out = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}
    print(json.dumps(out, ensure_ascii=False))


def emit_stop_block(host: str, msg: str):
    if host == "kimi":
        print(msg, file=sys.stderr)
        sys.exit(2)
    if host == "qwen":
        out = {"decision": "deny", "reason": msg}
    elif host == "cursor":
        out = {"followup_message": msg}
    else:
        # codebuddy / grok / codex 均验证支持 decision: "block" + reason
        out = {"decision": "block", "reason": msg}
    print(json.dumps(out, ensure_ascii=False))


def error_fingerprint(errors: list) -> str:
    return hashlib.sha256(
        json.dumps([[f.file, f.code, f.line, f.message] for f in errors], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def should_block(state: "SessionState", errors: list, max_blocks: int) -> bool:
    """PostToolUse 与 Stop 共用同一错误指纹计数：同一指纹最多反馈/拦截 max_blocks 次，之后熔断放行直到错误集合变化。"""
    fp = error_fingerprint(errors)
    if state.data.get("released") and state.data.get("last_fp") == fp:
        return False
    blocks = (state.data.get("blocks", 0) + 1) if state.data.get("last_fp") == fp else 1
    if blocks > max_blocks:
        # 同一错误指纹已达到上限仍未消除：熔断放行，防止会话死循环
        state.data.update({"last_fp": fp, "blocks": blocks, "released": True})
        state.save()
        return False
    state.data.update({"last_fp": fp, "blocks": blocks, "released": False})
    state.save()
    return True


def handle_post(payload: dict, host: str, state_dir: Path | None, max_blocks: int):
    candidates = extract_plan_paths(payload)
    if not candidates:
        return 0
    # 先过滤出 strict 文件再记录，非 strict 文件不写状态
    strict_paths = [p for p in candidates if read_strict_text(p) is not None]
    if not strict_paths:
        return 0
    state = SessionState(payload, state_dir).load()
    state.add_touched(strict_paths)
    state.save()

    errors, _ = check_files(strict_paths)
    if not errors:
        state.data.update({"last_fp": "", "blocks": 0, "released": False})
        state.save()
        return 0
    if should_block(state, errors, max_blocks):
        emit_post(host, format_message(errors), payload)
    return 0


def handle_stop(payload: dict, host: str, state_dir: Path | None, max_blocks: int):
    # 原生/显式防循环信号优先放行
    if payload.get("stop_hook_active") is True:
        return 0
    loop_count = payload.get("loop_count", payload.get("loopCount"))
    if isinstance(loop_count, (int, float)) and loop_count >= max_blocks:
        return 0

    state = SessionState(payload, state_dir).load()
    paths = [Path(p) for p in state.data.get("touched", []) if isinstance(p, str)]
    if not paths:
        # 兼容子代理/非文件工具修改：只兜底查最近 20 分钟改过的 strict 计划，不翻历史旧文件
        runner = find_workspace_plan_runner(payload)
        if runner is not None and (runner / "plans").is_dir():
            cutoff = time.time() - 20 * 60
            for pf in sorted((runner / "plans").glob("*.md"))[:40]:
                try:
                    if pf.stat().st_mtime >= cutoff and read_strict_text(pf) is not None:
                        paths.append(pf)
                except OSError:
                    continue
                if len(paths) >= 10:
                    break

    if not paths:
        return 0
    errors, checked = check_files(paths)
    if not errors:
        state.data.update({"touched": [], "last_fp": "", "blocks": 0, "released": False})
        state.save()
        return 0

    if should_block(state, errors, max_blocks):
        emit_stop_block(host, format_message(errors))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan Runner 宿主 Hook 处理器（fail-open，仅约束 strict 标记 Plan）")
    parser.add_argument("event", choices=["post", "stop"])
    parser.add_argument("--host", required=True, choices=list(HOSTS))
    parser.add_argument(
        "--state-dir",
        default=None,
        help="会话状态目录（默认系统临时目录下；仅存会话哈希文件名、触碰过的 Plan 路径与计数；仅当本工具 sess-<hash>.json 状态文件超过 200 个时清理 48 小时前的旧状态文件，不删目录内其他文件；勿指向含其他数据的共享目录）",
    )
    parser.add_argument("--max-blocks", type=int, default=2, help="同一错误指纹在 Stop 阶段的最大拦截次数，超过后熔断放行")
    args = parser.parse_args(argv)

    try:
        payload = read_payload()
        state_dir = Path(args.state_dir) if args.state_dir else None
        if args.event == "post":
            return handle_post(payload, args.host, state_dir, max(1, args.max_blocks))
        return handle_stop(payload, args.host, state_dir, max(1, args.max_blocks))
    except Exception:
        # 整体 fail-open：Hook 自身错误绝不阻塞宿主会话；调试可显式开 PLAN_HOOK_DEBUG=1
        if os.environ.get("PLAN_HOOK_DEBUG") == "1":
            import traceback

            traceback.print_exc()
        return 0


if __name__ == "__main__":
    sys.exit(main())
