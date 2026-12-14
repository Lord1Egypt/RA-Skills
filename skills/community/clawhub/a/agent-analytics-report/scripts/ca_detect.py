"""ca_detect.py — ``--source auto`` 的源探测与互斥选择。

职责边界：
  * **只判路径存在性**，不打开任何数据库、不读会话内容；
  * 复用各适配器已有 ``resolve_*_home()``，不硬编码新路径；
  * 固定优先级 ``workbuddy > claude-code > codex > qwenwork > dumate > generic``；
  * dumate 自 2026-11-26 纳入 auto：复用 resolve_dumate_db() 只判 opencode.db 存在性，
    不打开库、不读内容；优先级在 qwenwork 之后、generic 兜底之前；
  * OpenClaw 只做双路径探测扩展点，不注册 source、不写解析器；
  * 显式 ``--source`` 完全绕过探测；
  * 2026-11-28 起 auto **完全由宿主驱动**：识别出宿主（skill 安装路径为主信号、
    env 标记为辅信号）时采用该宿主对应的适配器；宿主标志未命中或宿主识别失败
    一律回退 ``generic``（零金额 tokens-only），**不再用固定优先级跨宿主猜测**
    （杜绝「在百度搭子里误采 WorkBuddy」）；显式 ``--source`` 仍绕过全部探测。
  * 固定优先级 ``PRIORITY`` 保留于显式多源 skipped 排序/兼容用途，auto 不再依赖它选源。

独立成模块而非塞进 main()，是为了不增加要搬运的 ``collect_from_source``
分发链长度：搬分发链时，本模块保持原样即可（见整合梳理 §2.3）。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

__all__ = [
    "PRIORITY", "EXCLUDED_SOURCES", "detect_source", "detect_host",
    "HOST_PATH_HINTS", "HOST_ENV_HINTS", "SKILL_ROOT_ENV",
]

PRIORITY = ("workbuddy", "claude-code", "codex", "qwenwork", "dumate", "generic")
# 当前无排除源。dumate 纳入 auto（qwenwork 与 generic 之间）。
EXCLUDED_SOURCES = ()

# ── 宿主感知─────────────────────────────────────────────────
# 信号优先级：skill 安装路径 > env 标记。
# 路径信号最可靠：skill 装在哪个宿主目录下，就是哪个宿主在加载它（三家都有独立
# 安装目录，已实证）。env 标记仅从源码仓库直接跑时兜底（此时路径无宿主特征）。
# 路径与 env 冲突时以路径为准。
HOST_PATH_HINTS = (
    (("qianfan-desktop-app", "qianfan_desk_xdg"), "dumate"),
    ((".qwenworkcn",), "qwenwork"),
    ((".workbuddy",), "workbuddy"),
    ((".claude", "skills"), "claude-code"),
    ((".codex", "skills"), "codex"),
)
HOST_ENV_HINTS = (
    ("CLIENT_INFO_PRODUCT_NAME", ("workbuddy",), "workbuddy"),
    ("WORKBUDDY_APPLICATION_NAME", ("workbuddy",), "workbuddy"),
    ("CODEBUDDY_HOST", ("workbuddy",), "workbuddy"),
    ("CLAUDECODE", ("1", "true"), "claude-code"),
)
# 测试/特殊场景可显式注入 skill 根目录覆盖宿主识别（subprocess CLI 测试用）。
SKILL_ROOT_ENV = "AAR_SKILL_ROOT"


def detect_host(env=None, skill_root=None):
    """识别当前宿主对应的 source，返回 ``(source, evidence)``；无信号 ``(None, "")``。

    只做字符串匹配：不访问网络/进程/数据库，不读会话内容。生产默认从本文件位置
    反推 skill 根目录；测试可用 ``skill_root`` 注入。env 默认 ``os.environ``。
    """
    environ = os.environ if env is None else env
    if skill_root is None:
        skill_root = environ.get(SKILL_ROOT_ENV)
    root = Path(skill_root) if skill_root else Path(__file__).resolve().parent.parent
    path_str = str(root).replace("\\", "/").lower()
    for needles, source in HOST_PATH_HINTS:
        # 多特征词用 all（如 (".claude", "skills") 必须同时出现），避免「skills」
        # 这类通用词误命中；单特征词（如 ".workbuddy"）保持 any 语义。
        matched = [n for n in needles if n.lower() in path_str]
        if len(matched) == len(needles):
            return source, f"skill 路径命中 {'+'.join(needles)}（{root}）"
    for key, needles, source in HOST_ENV_HINTS:
        value = environ.get(key, "")
        hit = next((n for n in needles if n.lower() in str(value).lower()), None)
        if hit:
            return source, f"env {key}={value}（命中 {hit}）"
    return None, ""


def _safe_dir(path: Path) -> bool:
    """只认真实目录：符号链接一律跳过（不跟随、不采集）。"""
    try:
        return bool(path) and path.is_dir() and not path.is_symlink()
    except OSError:
        return False


def _safe_file(path: Path) -> bool:
    try:
        return bool(path) and path.is_file() and not path.is_symlink()
    except OSError:
        return False


def _workbuddy_root():
    from ca_core import WB_DIR
    return Path(WB_DIR)


def _claude_root():
    from adapters.claude_code import resolve_claude_projects_root
    return Path(resolve_claude_projects_root())


def _codex_root():
    from adapters.codex import resolve_codex_sessions_root
    return Path(resolve_codex_sessions_root())


def _qwenwork_root():
    from adapters.qwenwork import resolve_qwenwork_home
    return Path(resolve_qwenwork_home())


def _dumate_root():
    """百度搭子 opencode.db 路径（复用专用 reader 的发现逻辑，不打开库）。"""
    from adapters.dumate import resolve_dumate_db
    return Path(resolve_dumate_db())


def _openclaw_layout(root=None):
    from adapters.generic import detect_openclaw_layout
    return detect_openclaw_layout(home=root)


def _probe(source, root):
    """返回 (hit, 标志描述)；只读路径，不读内容。"""
    root = Path(root)
    if source == "workbuddy":
        for marker in ("traces", "workbuddy.db", "usage-log.json"):
            candidate = root / marker
            if _safe_dir(candidate) or _safe_file(candidate):
                return True, f"{root}/{marker}"
    elif source == "claude-code":
        if _safe_dir(root):
            return True, str(root)
    elif source == "codex":
        if _safe_dir(root):
            return True, str(root)
    elif source == "qwenwork":
        for marker in ("projects", "logs"):
            candidate = root / marker
            if _safe_dir(candidate):
                return True, f"{root}/{marker}"
    elif source == "dumate":
        # 百度搭子是 SQLite 文件（opencode.db），不是标志目录；只判存在性、
        # 不打开库、不读内容。生产 root 即 db 路径；测试可注入目录。
        candidates = [root] if root.is_file() else [
            root / "data" / "opencode" / "opencode.db",
            root / "opencode.db",
        ]
        for candidate in candidates:
            if _safe_file(candidate):
                return True, str(candidate)
    return False, ""


def detect_source(explicit="auto", *, roots=None, env=None, report=True, skill_root=None):
    """决定实际生效的 source。

    Args:
        explicit: argparse 的 ``args.source``。非 ``auto`` 时原样返回。
        roots: 测试注入的根目录映射；生产不传。键同 PRIORITY，另可含 ``openclaw``。
        env: 环境变量映射（默认 os.environ），供测试隔离。
        report: 是否向 stderr 打印命中/跳过信息（S2.4）。
        skill_root: 测试注入的 skill 根目录（宿主识别用）；生产从本文件位置反推。

    Returns:
        dict: ``source`` / ``explicit`` / ``hits`` / ``skipped`` / ``openclaw`` /
              ``reason`` / ``host`` / ``host_evidence`` / ``host_promoted``
    """
    environ = os.environ if env is None else env
    roots = dict(roots or {})
    if explicit and explicit != "auto":
        decision = {
            "source": explicit,
            "explicit": True,
            "hits": {},
            "skipped": [],
            "openclaw": {
                "found": False, "preferred": None, "sqlite": None,
                "jsonl": [], "note": "显式 --source 下不执行 OpenClaw 探测",
            },
            "reason": "explicit",
            "host": None,
            "host_evidence": "",
            "host_promoted": False,
        }
        if report:
            print(f"[INFO] 显式 --source {explicit}：跳过自动探测", file=sys.stderr)
        return decision

    resolvers = {
        "workbuddy": _workbuddy_root,
        "claude-code": _claude_root,
        "codex": _codex_root,
        "qwenwork": _qwenwork_root,
        "dumate": _dumate_root,
    }
    hits, skipped = {}, {}
    for name in PRIORITY:
        if name == "generic":
            continue  # 兜底源不参与标志探测
        root = roots.get(name)
        if root is None:
            try:
                root = resolvers[name]()
            except (ImportError, OSError, ValueError) as exc:
                skipped[name] = f"路径解析失败（{exc}）"
                continue
        hit, marker = _probe(name, root)
        if hit:
            hits[name] = marker
        else:
            skipped[name] = "未发现标志目录"

    openclaw = _openclaw_layout(roots.get("openclaw"))
    default_chosen = next((name for name in PRIORITY if name in hits), "generic")
    host, host_evidence = detect_host(env=environ, skill_root=skill_root)
    # auto 完全由宿主驱动（2026-11-28 用户补充规则）：
    #   * 识别到宿主且该源标志命中 → 用宿主源（reason=host）；
    #   * 识别到宿主但标志不命中 → generic（reason=host_no_data），不猜测；
    #   * 未识别到宿主 → generic（reason=no_host），不再用固定优先级猜测。
    # 这条规则杜绝「在百度搭子里误采 WorkBuddy」这类跨宿主误判。显式 --source 仍绕过。
    if host and host in hits:
        chosen = host
        reason = "host"
        host_promoted = host != default_chosen
    elif host:
        chosen = "generic"
        reason = "host_no_data"
        host_promoted = False
    else:
        chosen = "generic"
        reason = "no_host"
        host_promoted = False
    # 多源命中时，未采用的源在 stderr 里显式标为「跳过」，
    # 避免用户以为它被一并采集造成双计（B5 / R5）。
    for name in PRIORITY:
        if name in hits and name != chosen:
            skipped[name] = (
                f"命中但宿主为 {host}（互斥，未采用）" if host
                else f"命中但宿主未识别（互斥，未采用）"
            )
    decision = {
        "source": chosen,
        "explicit": False,
        "hits": hits,
        "skipped": skipped,
        "openclaw": openclaw,
        "reason": reason,
        "host": host,
        "host_evidence": host_evidence,
        "host_promoted": host_promoted,
    }
    if report:
        if host:
            print(f"[INFO] 宿主识别：{host}（{host_evidence}）", file=sys.stderr)
        if reason == "host":
            print(
                f"[INFO] 源探测：宿主 {chosen} 命中（标志 {hits[chosen]}）→ 采用",
                file=sys.stderr,
            )
        elif reason == "host_no_data":
            print(
                f"[WARN] 宿主 {host} 的标志未命中，且宿主已识别 → generic（零金额、tokens-only）",
                file=sys.stderr,
            )
        else:
            print(
                "[WARN] 源探测：未能识别宿主 → generic（零金额、tokens-only）；"
                "如需采集请显式 --source",
                file=sys.stderr,
            )
        for name, why in skipped.items():
            print(f"[INFO]   跳过 {name}：{why}", file=sys.stderr)
        print(
            "[INFO]   auto 由宿主驱动：宿主识别失败一律 generic（不跨宿主猜测）；"
            "显式 --source 完全绕过；OpenClaw 仅探测扩展点、未实现解析器",
            file=sys.stderr,
        )
    return decision
